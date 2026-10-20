#!/usr/bin/env python3
"""seedance-video: write, check, price, generate and review ByteDance Seedance 2.5 clips — in any project.

  python3 sv.py where [--project DIR]                  workspace: profile (optional), jobs file, outputs, generator
  python3 sv.py lint <prompt.txt> [--story S] [--style phone|plain] [--duration N] [--people N] [--shots N]
                     [--audio | --no-audio]            vendor rules + the style pack + the project's story check
  python3 sv.py add-job <job> <prompt.txt> --about "…" [same flags] [--aspect 9:16] [--resolution 480p|720p]
                     [--first-frame IMG] [--last-frame IMG] [--ref IMG …] [--first-frame-from CLIP.mp4] [--seed N]
                     [--extend CLIP.mp4 --video-url https://…]
                                                       lint, then write the job into the jobs file
  python3 sv.py price <job>                            free: the exact request and its list / worst-case price
  python3 sv.py approve <name> <usd> --note "…"        record the owner's "yes" to an amount (once per name)
  python3 sv.py spend                                  approvals and what each has spent
  python3 sv.py run <job> --approval <name>            PAID: send, wait (2-5 min), download <outputs>/<job>/<n>.mp4
  python3 sv.py fetch <job> <n>                        finish polling / downloading attempt n — never a new charge
  python3 sv.py sheet <mp4> [--fps 3]                  free checks (length, cuts, near-still seconds, black frames),
                                                       then contact sheets with time stamps, one per 10 s
  python3 sv.py verdict <job|take folder> <n> keep|post|reroll|rewrite|split|stop --note "…" [--kept S]
                                                       what the take is good for; --kept = seconds that go into the film
  python3 sv.py yield                                  spent on all takes ÷ seconds kept, per project

Workspace: <project>/.claude/seedance-video/profile.json if there is one (assets/profile.example.json) — it can set
the jobs file, outputs, defaults, style, stories and its own generator commands. Without it: jobs and clips go to
~/seedance-video/<project folder>/ (outside git). The built-in generator calls OpenRouter's video API
(openrouter.ai/docs/guides/overview/multimodal/video-generation): POST /videos → poll GET /videos/{id} →
GET /videos/{id}/content. Key OPENROUTER_API_KEY: environment, the project's .env, or "env_file" in
~/.claude/seedance-video/config.json — never printed. Money: every run names an approval; its worst case (list price
× 1.25) is reserved in ~/.claude/seedance-video/spend.jsonl before sending and settled with OpenRouter's usage.cost.
Standard library only; `sheet`, --first-frame-from and --extend need ffmpeg (sheets with time stamps need Pillow).
Vendor sources for every rule: references/vendor-volcengine.md and references/vendor-dreamina-openrouter.md.
"""
import argparse, base64, fcntl, hashlib, json, math, os, re, shlex, shutil, subprocess, sys, tempfile, time, urllib.error, \
    urllib.request, uuid
from contextlib import contextmanager
from datetime import datetime, timezone

PROFILE_REL = os.path.join(".claude", "seedance-video", "profile.json")
MAX_WORDS = 1000                     # vendor: up to 500 Chinese characters or 1 000 English words
VENDOR_DURATIONS = range(4, 31)      # vendor: 4-30 s
MAX_PEOPLE = 5                       # vendor 2.5: 1-5 subjects work best, 6-10 possible but unstable (docs 82379/2607689)

# Vendor tutorial (Volcengine / BytePlus, 2.5): «音乐用 ()、音效用 <>、台词用 {}、字幕用 【】».
BRACKETS = {"()": "music", "<>": "sound effects", "{}": "spoken lines", "【】": "subtitles"}
BRANDS = (r"\b(iphone|ipad|macbook|airpods|homepod|echo dot|alexa|sonos|jbl|beats (headphones|by dre|speaker)|coca[- ]cola|coke|pepsi|sprite|fanta|"
          r"dr\.? pepper|mountain dew|starbucks|mcdonald'?s|nike|adidas|disney|marvel|pixar|lego|barbie|tesla|"
          r"samsung|google pixel|netflix|youtube|instagram|tiktok|facebook)\b")
STRONG = r"\b(sobbing|devastated|hysterical|fanatical|extremely|screams?|wails?)\b"
PRINTED = (r"\b(newspaper|magazine|crossword|calendar|poster|picture book|greeting card|printed|logo|sign that says|"
           r"label reads|banner|t-shirt with)\b")
MUSIC_NEG = r"\bno (background )?(music|score|song|soundtrack|melody|humming|singing)\b"
WATER = r"\b(water|echo|echoing|rain|splash|pool|river|shower)\b"
# How the model reads words (references/prompting.md, "How the model reads text"); vendor 2.5: «Avoid inconsistencies
# in the prompt». Only where a person stands or faces counts as a side: a ring «on his left hand» or a handbag «on her
# left forearm» next to «the left edge of the frame» is no layout clash.
SIDE_OWN = (r"\b(to|on) (his|her|their|[a-z]+['’]s) (left|right)\b(?! ((ring|index|middle|little) )?(hand|arm|forearm|shoulder|wrist|elbow|palm|finger|thumb|hip|cheek|leg|foot|knee|ear|eye)s?\b)|"
            r"\b(his|her|their|[a-z]+['’]s) (left|right) (side|profile)\b")
SIDE_FRAME = r"\b(left|right) (edge|half|third|corner)\b|\b(left|right) (side )?of the frame\b|\b(lower|upper|bottom|top) (left|right)\b"
RELATIVE = (r"\b\w+ years? (younger|older)\b|\bhalf (his|her|their) age\b|\bas (wide|tall|big|large|long|high) as (half|twice|a third)\b|"
            r"\b(half|twice|a third) (the size|the width|the height|as (wide|tall|big|large|long|high))\b")

# Style "phone": an ordinary phone video, not "AI". Every rule cost a take (references/phone-look.md).
PHONE_MUST = [
    (r"phone video|filmed on (a|an|his|her|their) .*phone|recorded on (a|an) .*phone", "say it is an ordinary phone video"),
    (r"background (behind \w+ )?(stays|is) sharp|deep focus|everything in focus", "'the background stays sharp' / deep focus (else the blurred, filmic close-up)"),
]
PHONE_FACE = [
    (r"visible pores|unretouched", "unretouched skin: 'visible pores' (else glossy AI skin)"),
    (r"no glowing eyes", "'normal human eyes, no glowing eyes' (vendor: strong emotion makes eyes glow)"),
    (r"never looks? into the lens|not into the lens", "'never looks into the lens' (looks like talking to the viewer)"),
]
PHONE_MUST_NOT = [
    (r"\bhandheld\b", "the word 'handheld' — pulls big head-and-camera swings; write 'the framing bobs slightly with each step'"),
    (r"smoothly|smooth (camera )?move|gimbal|steadicam|\bdolly\b|tracking shot|crane shot|drone", "a smooth glide — looks like a gimbal, not a phone"),
    (r"\bcinematic\b|film look|bokeh|shallow depth|photorealistic|\bultra\b|\b[48]k\b|\bhdr\b|masterpiece",
     "quality words — they pull the look to 'AI' even in a negation"),
    (r"camera shake|shaky|\bshakes\b.*camera", "camera shake — reads as an unwatchable shaky clip; leave it out completely"),
]


def die(msg):
    sys.exit(msg)


def find_profile(project=None):
    """→ (project_root, profile dict). --project is a folder; else walk up from the current folder."""
    if project:
        root = os.path.abspath(os.path.expanduser(project))
        if not os.path.exists(os.path.join(root, PROFILE_REL)):
            die(f"no {PROFILE_REL} in {root} — copy assets/profile.example.json there and fill it")
    else:
        root = os.getcwd()
        while not os.path.exists(os.path.join(root, PROFILE_REL)):
            up = os.path.dirname(root)
            if up == root:
                return None, {}
            root = up
    with open(os.path.join(root, PROFILE_REL), encoding="utf-8") as f:
        return root, json.load(f)


def story_of(prof, name):
    if not name:
        return {}
    stories = prof.get("stories", {})
    if name not in stories:
        die(f"unknown story {name!r}; the profile has: {', '.join(stories) or 'none'}")
    return stories[name]


def settings(prof, story, a):
    """Flags win over the story, the story over the profile defaults."""
    d = {**prof.get("defaults", {}), **{k: v for k, v in story.items() if k in
                                         ("duration", "generate_audio", "people", "shots", "music_in_clip", "subtitles")}}
    for k in ("duration", "people", "shots"):
        if getattr(a, k, None) is not None:
            d[k] = getattr(a, k)
    if getattr(a, "audio", None) is not None:
        d["generate_audio"] = a.audio
    d.setdefault("duration", 20)
    d.setdefault("generate_audio", False)
    d.setdefault("people", 1)
    d.setdefault("shots", 1)
    return d


def lines_of(text):
    return re.findall(r"\{([^}]*)\}", text)


def vendor_errors(text, s, prof):
    """Rules from the vendor's own guides (references/vendor.md). → (errors, warnings)."""
    errs, warns = [], []
    t = text.lower()
    words = len(text.split())
    if words > MAX_WORDS:
        errs.append(f"{words} words — Seedance 2.5 takes up to {MAX_WORDS}")
    elif words > 0.9 * MAX_WORDS:
        warns.append(f"{words} words — close to the vendor's {MAX_WORDS}; longer prompts drop details (U3), trim repeats")
    if re.search(r"[\[\]]", text):
        errs.append("square brackets — a template placeholder is left in the text")
    # Time structure: integer seconds, back to back, from 0 to the clip length (vendor: «时间段需连续且不重叠», 1 s step).
    dur = s["duration"]
    if dur not in VENDOR_DURATIONS:
        errs.append(f"duration {dur} s — the vendor makes 4-30 s")
    segs = [(int(a), int(b)) for a, b in re.findall(r"^\s*(?:cut to )?(?:shot \d+[,:]?\s*)?(\d+)\s*[-–—]\s*(\d+) ?(?:seconds|s)\b", text, re.M | re.I)]
    if segs:
        if segs[0][0] != 0 or segs[-1][1] != dur or any(segs[k][1] != segs[k + 1][0] for k in range(len(segs) - 1)) \
                or any(b <= a for a, b in segs):
            errs.append(f"time segments must run back to back in whole seconds from 0 to {dur}: got {segs}")
    else:
        warns.append("no time segments ('0-3 seconds: …') — fine for a short clip, but timing of key moments is then up to the model")
    # Sound and brackets.
    used = {k for k in BRACKETS if k[0] in text and k[1] in text}
    if not s["generate_audio"]:
        for k in sorted(used):
            errs.append(f"brackets {k} — the vendor reads them as {BRACKETS[k]}, and this clip has no sound")
        if not re.search(r"\bno audio\b|\bno sound\b", t):
            errs.append("sound is off: end with 'No audio.' (the vendor says negatives work for sound)")
    else:
        if "【】" in used and not s.get("subtitles"):
            errs.append("brackets 【】 — the vendor renders them as subtitles")
        if not s.get("music_in_clip", False):
            if "()" in used:
                errs.append("brackets () — the vendor reads them as music, and music is laid on later")
            negs = re.findall(MUSIC_NEG, t)
            first, last = t[: len(t) // 3], t[-len(t) // 3:]
            if len(negs) < 3 or not re.search(MUSIC_NEG, first) or not re.search(MUSIC_NEG, last):
                errs.append("no music: the vendor fix is to name several music words ('no music, no background score, no song, "
                            "no melody, no humming') near the start AND repeat them at the end — one 'No music' let the "
                            "model add its own track")
        spoken = lines_of(text)
        if spoken:
            before = text[: text.index("{")]
            if not re.search(r"english|spanish|french|german|portuguese|chinese|japanese|korean|dialogue language", before, re.I):
                errs.append("state the language before the first line, e.g. 'says quietly in natural American English: {…}' "
                            "(vendor: «非中文台词建议在台词前明确语言»)")
            if re.search(r"\}\s*,?\s*(he|she|they|\w+)?\s*(says|said|whispers?|adds|mutters|shouts|laughs|sighs)\b|\}\s*[—-]\s*\w+ly\b", text, re.I):
                errs.append("tone or speaker after a line — the vendor says this draws subtitles; put manner and speaker BEFORE {…}")
            mx, mc = prof.get("max_lines"), prof.get("max_line_chars")
            if mx and len(spoken) > mx:
                errs.append(f"{len(spoken)} spoken lines — the profile allows {mx} (assumption of the profile, not a vendor limit)")
            if mc and any(len(x) > mc for x in spoken):
                errs.append(f"a spoken line is longer than {mc} characters (profile assumption): {[x for x in spoken if len(x) > mc]}")
        if re.search(WATER, t):
            warns.append("water or echo words — the vendor says they can add a crackle to the sound")
    if not re.search(r"no subtitles", t) and not s.get("subtitles"):
        errs.append("say 'No subtitles.' — vertical video gets random subtitles more often (vendor)")
    # People.
    n = s["people"]
    if n > MAX_PEOPLE:
        errs.append(f"{n} people — the vendor: 1-5 subjects work best, more gives wrong counts and clones; split into takes "
                    "or keep extra people at the frame edge")
    if n > 1 and not re.search(r"no clones|no twins|no duplicates|appears once", t):
        errs.append("several people: add 'each person appears once, no clones, no twins' (vendor: «禁止生成同款分身、双胞胎效果»)")
    if n == 1 and not re.search(r"one person in frame|only (him|her|them) in frame|no other people|no people in frame|no faces", t):
        warns.append("one person: say 'One person in frame.' — a second person or a double is a common error")
    # Shots.
    k = s["shots"]
    cuts = len(re.findall(r"\bcut to\b", t))
    if k == 1:
        if not re.search(r"one continuous take|single take|one take", t):
            errs.append("one shot: say 'one continuous take' (Dreamina: state single take or the exact number of shots)")
        if not re.search(r"never cuts|no cuts|without (a )?cuts?", t):
            errs.append("one shot: say the camera 'never cuts' — the model may cut on its own")
        if cuts:
            errs.append("'cut to' in a one-shot clip")
    else:
        if cuts != k - 1 and len(re.findall(r"\bshot \d\b", t)) < k:
            errs.append(f"{k} shots: write 'Cut to …' {k - 1} time(s) or label 'Shot 1 … Shot {k}'")
        if not re.search(rf"\b({k}|{['zero','one','two','three','four','five'][k] if k < 6 else k}) shots\b", t):
            errs.append(f"say the number of shots ('{k} shots') — Dreamina: state the exact number of shots")
        if dur / k < 4:
            warns.append(f"{dur / k:.1f} s per shot — Dreamina plans 6-8 s per beat")
    # Camera: a push-in needs its end framing (without a stop point: a full-face close-up, props lost, background blurred).
    if re.search(r"push(es|ing)? in|zooms? in|moves? in closer", t) and not re.search(
            r"push(es|ing)? in[^.]*\bto (a |an )?(medium|close|wide|full|chest|waist|head)", t):
        errs.append("a push-in needs its end framing: 'slowly pushes in from a medium shot to a medium close-up, chest up' "
                    "(vendor phrase «镜头从中景缓慢推进至近景»)")
    if re.search(STRONG, t):
        errs.append("strong emotion words — the vendor: glowing eyes and over-acting; describe 2-4 visible cues instead")
    if re.search(BRANDS, t):
        errs.append(f"a brand or product name ({re.search(BRANDS, t).group()}) — 'copyright restrictions' refusals and ad risk")
    if re.search(PRINTED, t):
        errs.append("things with printed text — the model draws wrong letters; put real text on at assembly")
    # How the model reads words: warnings, the author rereads the prompt and decides.
    if re.search(SIDE_OWN, t) and re.search(SIDE_FRAME, t):
        warns.append(f"sides in two systems — the person's own ('{re.search(SIDE_OWN, t).group()}') and the frame's "
                     f"('{re.search(SIDE_FRAME, t).group()}'): this tends to draw a mirrored room. Use frame terms "
                     "only: 'faces the right edge of the frame', 'at the left edge of the frame', 'her free hand'")
    if re.search(RELATIVE, t):
        warns.append(f"'{re.search(RELATIVE, t).group()}' — the model does not compute ages or proportions (B2: '25 years "
                     "younger' gave a son of ~25; the bow 'as wide as half the house' came out a third). Give each person "
                     "an age and visible signs of it; a size by a known object ('the size of a coffee mug')")
    if re.search(r"@image|@video|@audio|reference image", t):
        warns.append("references named in the text — check the job really sends them (add-job --first-frame-from)")
    return errs, warns


def style_errors(text, style, people):
    if style != "phone":
        return []
    t = text.lower()
    errs = [f"phone look: missing {why}" for rx, why in PHONE_MUST if not re.search(rx, t)]
    if people > 0 and not re.search(r"no faces|no people in frame|face stays out of frame", t):
        errs += [f"phone look: missing {why}" for rx, why in PHONE_FACE if not re.search(rx, t)]
    errs += [f"phone look: {why}" for rx, why in PHONE_MUST_NOT if re.search(rx, t)]
    return errs


def project_errors(root, story, path):
    """The project's own story check: a command in the profile, {prompt} replaced; non-zero exit = problems."""
    cmd = story.get("lint")
    if not cmd:
        return []
    argv = [path if x == "{prompt}" else x for x in cmd]
    r = subprocess.run(argv, cwd=root, capture_output=True, text=True)
    if r.returncode == 0:
        return []
    out = [x for x in (r.stdout + r.stderr).splitlines() if x.strip() and not re.match(r"^\d+ words;", x)]
    return [f"project: {x}" for x in out] or [f"project: {' '.join(argv)} failed ({r.returncode})"]


# Rhythm and small repeated moves inside a time segment: the model renders a change of pose per segment, not a beat
# (references/motion.md: nods and "two jerks every second" come out as stillness, side steps in place as a slight sway).
RHYTHM = re.compile(r"\b(nod(s|ding)?|bob(s|bing)?|tapping|taps (his|her|their|its|one) (foot|feet|fingers|toes)|"
                    r"twitch(es|ing)?|wiggl(e|es|ing)|shuffl(e|es|ing)|sway(s|ing)?|jerk(s|ing)?|"
                    r"drumming|drums (his|her|their) fingers|wag(s|ging)?|swish(es|ing)?|stomp(s|ing)?|claps along|"
                    r"snaps (his|her|their) fingers|keeping time|rocks (from )?side to side|rocks back and forth|"
                    r"steps? (left and right|right and left|from side to side|side to side)|"
                    r"in rhythm|to the beat|on (each|every) beat|(every|per) (half )?second)\b", re.I)
# A segment label as the vendor's time structure is written in the examples and its common variants ("Shot 2, 4-9 seconds",
# "- 0-3 s:", "(2.5-4 sec)"); the segment runs until the next label, a blank line or a "Word:" line (Camera:, Look: …).
SEGMENT_LABEL = re.compile(r"^\s*[-•(]?\s*(?:cut to )?(?:shot \d+[,:]?\s*)?\d+(?:\.\d+)?\s*[-–—]\s*\d+(?:\.\d+)? ?"
                           r"(?:seconds|secs?|s)\b", re.I)
SECTION_LINE = re.compile(r"^\s*[A-Z][A-Za-z ]{0,30}:")


def segments(text):
    """→ [segment text], each from its time label to the next label, blank line or 'Word:' line."""
    out, cur = [], None
    for line in text.splitlines():
        if SEGMENT_LABEL.match(line):
            if cur is not None:
                out.append(cur)
            cur = line
        elif cur is not None and line.strip() and not SECTION_LINE.match(line):
            cur += " " + line.strip()
        elif cur is not None:
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def motion_warnings(text):
    """Segments whose action rests on rhythm or a small repeated move (references/motion.md). → warnings."""
    out = []
    for seg in segments(text):
        hits = sorted({m.group(0).lower() for m in RHYTHM.finditer(seg)})
        if hits:
            out.append(f"segment «{seg.strip()[:60]}…» rests on rhythm or a small repeated move ({', '.join(hits)}): the "
                       "model renders one change of pose per segment, not a beat — this tends to come out as stillness "
                       "(references/motion.md). Rewrite the step as a whole-body change of pose (stands up, walks to the "
                       "camera, arms overhead, jumps), or keep it only where stillness would not empty the clip")
    return out


def check(text, path, root, prof, story, a):
    s = settings(prof, story, a)
    errs, warns = vendor_errors(text, s, prof)
    warns += motion_warnings(text)
    errs += style_errors(text, story.get("style", prof.get("style")), s["people"])
    if root:
        errs += project_errors(root, story, path)
    return errs, warns, s


# ---------------------------------------------------------------- workspace, money, generator

OR_API = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "bytedance/seedance-2.5"
HOME = os.path.expanduser(os.environ.get("SV_HOME", "~/.claude/seedance-video"))   # ledger + config, all projects
MARGIN = 1.25                        # reservation = list price × MARGIN
POLL_S, POLL_MAX_S = 30, 20 * 60
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def git_root(path):
    r = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def workspace(a):
    """→ dict(root, prof, jobs_file, outputs). The profile is optional: without it jobs and clips live outside git."""
    root, prof = find_profile(getattr(a, "project", None))
    base = root or git_root(os.getcwd()) or os.getcwd()
    name = prof.get("project") or os.path.basename(base.rstrip("/"))
    outputs = os.path.expanduser(prof.get("outputs") or f"~/seedance-video/{name}")
    jobs_file = os.path.join(root, prof["jobs_file"]) if root and prof.get("jobs_file") else os.path.join(outputs, "jobs.json")
    return {"root": root, "base": base, "prof": prof, "name": name, "outputs": outputs, "jobs_file": jobs_file}


def load_jobs(ws):
    if not os.path.exists(ws["jobs_file"]):
        return {"jobs": {}}
    with open(ws["jobs_file"], encoding="utf-8") as f:
        doc = json.load(f)
    doc.setdefault("jobs", {})
    return doc


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    os.replace(path + ".tmp", path)


def get_job(ws, job):
    jobs = load_jobs(ws)["jobs"]
    return jobs.get(job) or die(f"no job {job!r} in {ws['jobs_file']}; jobs: {', '.join(jobs) or 'none'}")


def api_key(ws):
    """OPENROUTER_API_KEY from the environment, the project's .env, or config.json "env_file". Never printed."""
    name = "OPENROUTER_API_KEY"
    if os.environ.get(name):
        return os.environ[name]
    cfg = os.path.join(HOME, "config.json")
    extra = json.load(open(cfg)).get("env_file") if os.path.exists(cfg) else None
    files = [os.path.join(ws["base"], ".env")] + ([os.path.expanduser(extra)] if extra else [])
    for path in files:
        if os.path.exists(path):
            for line in open(path, encoding="utf-8", errors="replace"):
                m = re.match(r"\s*(?:export\s+)?([A-Z0-9_]+)\s*=\s*(.*)$", line)
                if m and m.group(1) == name and m.group(2).strip():
                    print(f"{name}: from {path}", file=sys.stderr)
                    return m.group(2).strip().strip('"').strip("'")
    die(f"{name} is not set. Looked in: environment, {', '.join(files)}. The owner puts the key there, or points "
        f"{cfg} at an .env file: {{\"env_file\": \"~/path/.env\"}}")


def http(method, path, key=None, payload=None, timeout=180):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    req = urllib.request.Request(f"{OR_API}/{path}", data=None if payload is None else json.dumps(payload).encode(),
                                 headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        die(f"{method} /{path}: HTTP {e.code} {e.read()[:600].decode(errors='replace')}")


def model_info(model):
    data = json.loads(http("GET", "videos/models", timeout=60))
    ms = {m["id"]: m for m in data.get("data", data)}
    return ms.get(model) or die(f"OpenRouter has no video model {model!r}; it has: {', '.join(sorted(ms))}")


def size_of(m, resolution, aspect):
    """The output size OpenRouter lists for this resolution tier and aspect ratio (480p ≈ 0.4 Mpx, 720p ≈ 0.9 Mpx)."""
    aw, ah = (int(x) for x in aspect.split(":"))
    best = None
    for sz in m.get("supported_sizes", []):
        w, h = (int(x) for x in sz.split("x"))
        tier = "480p" if w * h < 600_000 else "720p" if w * h < 1_500_000 else "1080p"
        if tier == resolution:
            err = abs(w / h - aw / ah)
            if best is None or err < best[0]:
                best = (err, w, h)
    return (best[1], best[2]) if best else die(f"{m['id']}: no size for {resolution} {aspect}")


def list_price(m, resolution, aspect, duration, input_s=0):
    """Seedance bills tokens: width × height × seconds × 24 / 1024 (vendor formula), × the per-token price. With a video
    on the input: (input s + output s) at the lower with-video price (Volcengine 模型价格; matched real
    bills to the cent: 8 s on 8 s at 480p = $0.983808)."""
    w, h = size_of(m, resolution, aspect)
    if input_s:
        per = float(m["pricing_skus"].get("video_tokens_with_video_input") or
                    die(f"{m['id']}: no with-video price in the catalogue"))
        return w * h * (input_s + duration) * 24 / 1024 * per
    per = float(m["pricing_skus"]["video_tokens"])
    return w * h * duration * 24 / 1024 * per


def job_price(m, p, job):
    """List price of a built request; a continuation is priced on the input clip's ratio and length."""
    ext = job.get("extend") or {}
    return list_price(m, p["resolution"], p.get("aspect_ratio") or ext.get("aspect", "9:16"), p["duration"],
                      ext.get("seconds", 0))


def image_part(path, dry):
    ext = os.path.splitext(path)[1].lower()
    if ext not in IMAGE_TYPES:
        die(f"{path}: images must be {', '.join(IMAGE_TYPES)}")
    if not os.path.exists(path):
        die(f"no {path}")
    url = f"<{path}>" if dry else f"data:{IMAGE_TYPES[ext]};base64," + base64.b64encode(open(path, "rb").read()).decode()
    return {"type": "image_url", "image_url": {"url": url}}


def last_frame(clip, out_png):
    """The last frame of an original clip as PNG (continuation). Re-encoded frames may be refused by moderation ($0)."""
    if not shutil.which("ffmpeg"):
        die("--first-frame-from needs ffmpeg")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.2", "-i", clip, "-frames:v", "1", "-update", "1",
                    out_png], check=True)
    return out_png


# Continuation with the previous take as Video 1 — tested through OpenRouter on Seedance 2.5 (billed at the with-video
# rate, clean seams). Vendor
# rules (Volcengine «视频延长»): faces are trusted only in the model's own untouched output, so the file goes in byte for
# byte (a trimmed copy lost its C2PA manifest and was refused as «may contain real person»); the output ratio follows
# the input video («ratio 必须为 adaptive»), so the request has no aspect_ratio; OpenRouter takes HTTPS links only.
EXTEND_OPENING = "Continue Video 1 after its last frame"
EDIT_WORDS = r"\b(replace[sd]?|edit(s|ed)?|remove[sd]? .{0,40}from the (shot|frame|video))\b"
VIDEO_MAX_BYTES = 200 * 1024 * 1024  # vendor: «单个视频不超过 200 MB»


def probe(clip):
    """→ (seconds, width, height) of a clip by ffprobe."""
    if not shutil.which("ffprobe"):
        die("--extend needs ffprobe (ffmpeg)")
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-show_entries", "format=duration", "-of", "json", clip], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        st = d["streams"][0]
        return float(d["format"]["duration"]), int(st["width"]), int(st["height"])
    except (ValueError, KeyError, IndexError):
        die(f"{clip}: ffprobe cannot read it")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_url(url):
    """sha256 of what the link serves (a free GET, not OpenRouter) — None if it cannot be read now."""
    h, size = hashlib.sha256(), 0
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "sv.py"}), timeout=120) as r:
            for chunk in iter(lambda: r.read(1 << 20), b""):
                size += len(chunk)
                if size > VIDEO_MAX_BYTES:
                    return None
                h.update(chunk)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    return h.hexdigest()


def extend_ready(ext):
    """Before money: the local file is still the one priced, and the link serves exactly it (byte for byte). The local
    check alone proves nothing about what OpenRouter downloads."""
    clip = ext["clip"]
    if not os.path.exists(clip) or sha256_file(clip) != ext["sha256"]:
        die(f"{clip}: not the file this job was priced on (missing or changed since add-job) — add the job again")
    got = sha256_url(ext["url"])
    if got is None:
        die(f"{ext['url']}: cannot download it now — the link must serve the file before the run (nothing sent)")
    if got != ext["sha256"]:
        die(f"{ext['url']} serves another file than {clip} (sha256 differs) — a wrong take would be billed and continued; "
            "upload exactly that file")


def untouched(clip):
    """A Seedance original carries its signed C2PA manifest near the start; ffmpeg trims, joins and remuxes drop it.
    A sign, not a proof: other generators and editors that sign their files carry one too."""
    with open(clip, "rb") as f:
        return b"c2pa" in f.read(4 * 1024 * 1024)


def nearest_aspect(w, h):
    return min(("16:9", "4:3", "1:1", "3:4", "9:16", "21:9"),
               key=lambda r: abs(w / h - int(r.split(":")[0]) / int(r.split(":")[1])))


def extend_errors(text):
    """The opening sentence the continuation needs, and no edit words (they turn the task into a video edit, which
    OpenRouter does not take: duration -1 and aspect adaptive)."""
    errs = []
    if EXTEND_OPENING.lower() not in text.lower():
        errs.append(f"a continuation opens with 'Video 1 is the previous shot. {EXTEND_OPENING}: …' — «extend forward» "
                    "is ambiguous for the vendor (向前 = before the start), and «reference video» turns it into a reference")
    if re.search(r"\breference video\b", text, re.I):
        errs.append("call the input «Video 1», not «reference video» (vendor 2.0 guide: that word makes it a reference)")
    if re.search(EDIT_WORDS, text, re.I):
        errs.append("edit words (replace, edit, instead of, remove … from the shot) next to a video input switch the "
                    "model to video editing — write what happens next")
    return errs


def build(ws, name, job, dry):
    """→ the POST /videos payload of one job (dry: images shown as <path>)."""
    d = ws["prof"].get("defaults", {})
    p = {"model": job.get("model", DEFAULT_MODEL), "prompt": job["prompt"],
         "duration": job.get("duration", d.get("duration", 10)),
         "resolution": job.get("resolution", d.get("resolution", "480p")),
         "aspect_ratio": job.get("aspect_ratio", d.get("aspect_ratio", "9:16")),
         "generate_audio": job.get("generate_audio", d.get("generate_audio", False))}
    if job.get("seed") is not None:
        p["seed"] = job["seed"]
    frames = []
    first = job.get("first_frame")
    if job.get("first_frame_clip"):
        first = os.path.join(ws["outputs"], name, "first_frame.png")
        if not dry:
            last_frame(job["first_frame_clip"], first)
        else:
            first = f"last frame of {job['first_frame_clip']}"
    if first:
        frames.append({**(image_part(first, dry) if not first.startswith("last frame") else
                          {"type": "image_url", "image_url": {"url": f"<{first}>"}}), "frame_type": "first_frame"})
    if job.get("last_frame"):
        frames.append({**image_part(job["last_frame"], dry), "frame_type": "last_frame"})
    if frames:
        p["frame_images"] = frames
    if job.get("refs"):
        p["input_references"] = [image_part(r, dry) for r in job["refs"]]
    if job.get("extend"):
        p["input_references"] = [{"type": "video_url", "video_url": {"url": job["extend"]["url"]}}] + \
            p.get("input_references", [])
        p.pop("aspect_ratio")
    return p


def check_request(p, m):
    """Refuse values the model does not take — OpenRouter drops unknown options without an error."""
    for field, allowed in (("resolution", "supported_resolutions"), ("aspect_ratio", "supported_aspect_ratios"),
                           ("duration", "supported_durations")):
        if field in p and p[field] not in m[allowed]:
            die(f"{m['id']}: {field}={p[field]!r} not in {m[allowed]}")
    for f in p.get("frame_images", []):
        if f["frame_type"] not in m.get("supported_frame_images", []):
            die(f"{m['id']}: {f['frame_type']} is not supported")


# Spend gate: an approval is the owner's "yes" to an amount, recorded once under a name. Every paid request reserves its
# worst case first and is refused if the approval's charges plus the reservation would cross the amount.

def _usd(x):
    if isinstance(x, bool):
        raise ValueError(x)
    v = float(x)
    if not math.isfinite(v) or v < 0:
        raise ValueError(x)
    return v


@contextmanager
def _ledger_lock():
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, "spend.jsonl"), "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        yield f


def _approvals():
    path = os.path.join(HOME, "approvals.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def _rows(f):
    rows = {}
    for i, line in enumerate(f.readlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            usd = _usd(r["usd"])
            if r["kind"] == "reserve" and r["id"] not in rows:
                rows[r["id"]] = {"approval": r["approval"], "reserved": usd, "charged": usd, "settled": False}
            elif r["kind"] == "settle" and r["id"] in rows and not rows[r["id"]]["settled"]:
                rows[r["id"]].update(charged=usd, settled=True)
            else:
                raise ValueError(r["kind"])
        except (ValueError, KeyError, TypeError):
            die(f"spend ledger {HOME}/spend.jsonl, line {i} is broken — fix it by hand before any paid call")
    return rows


def _append(f, row):
    f.write(json.dumps({"date": datetime.now(timezone.utc).isoformat(timespec="seconds"), **row}, ensure_ascii=False) + "\n")
    f.flush()
    os.fsync(f.fileno())


def reserve(name, usd, what):
    with _ledger_lock() as f:
        ap = _approvals().get(name) or die(f"approval {name!r} not found — the owner's yes is recorded with "
                                           f"`sv approve <name> <usd> --note …`")
        rows = _rows(f)
        if any(r["approval"] == name and r["charged"] > r["reserved"] + 1e-9 for r in rows.values()):
            die(f"approval {name!r} had a cost above its reservation — fix the estimate, record a new yes")
        used = sum(r["charged"] for r in rows.values() if r["approval"] == name)
        if used + usd > ap["usd"] + 1e-9:
            die(f"refusing: approval {name!r} is ${ap['usd']:.2f}, already charged ${used:.4f}, this clip's worst case "
                f"${usd:.4f} — ask the owner for a new yes with an amount")
        rid = uuid.uuid4().hex
        _append(f, {"kind": "reserve", "id": rid, "approval": name, "usd": round(usd, 6), "what": what})
    return rid


def settle(name, rid, actual, what):
    try:
        actual = _usd(actual)
    except (ValueError, TypeError):
        print(f"spend: no cost reported for {what} — its worst case stays reserved", file=sys.stderr)
        return
    with _ledger_lock() as f:
        rows = _rows(f)
        if rid not in rows or rows[rid]["settled"]:
            return
        _append(f, {"kind": "settle", "id": rid, "approval": name, "usd": round(actual, 6),
                    "diff": round(actual - rows[rid]["reserved"], 6), "what": what})
    if actual > rows[rid]["reserved"] + 1e-9:
        die(f"STOP: {what} cost ${actual:.4f}, above its reservation — the estimate is wrong; fix before the next run")


def cmd_approve(a):
    if not re.fullmatch(r"[\w.-]+", a.name):
        die(f"approval name {a.name!r}: letters, digits, '.', '_', '-' only")
    if (workspace(a)["prof"].get("generator") or {}).get("run"):
        die("this project runs its own generator with its own spend ledger — record the yes there, not here "
            "(one yes goes into one ledger)")
    try:
        if _usd(a.usd) == 0:
            raise ValueError
    except (ValueError, TypeError):
        die("the amount must be a finite number above zero")
    with _ledger_lock():
        aps = _approvals()
        if a.name in aps:
            die(f"approval {a.name!r} already exists (${aps[a.name]['usd']:.2f}); record a new yes under a new name")
        aps[a.name] = {"usd": a.usd, "note": a.note, "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        write_json(os.path.join(HOME, "approvals.json"), aps)
    print(f"approval {a.name!r}: ${a.usd:.2f}")


def cmd_spend(a):
    with _ledger_lock() as f:
        rows = _rows(f)
    aps = _approvals()
    if not aps:
        print("no approvals yet")
    for name, ap in sorted(aps.items()):
        used = sum(r["charged"] for r in rows.values() if r["approval"] == name)
        print(f"{name}: approved ${ap['usd']:.2f}, charged ${used:.4f}, left ${ap['usd'] - used:.4f} — {ap.get('note', '')}")


def project_cmd(ws, key, **kw):
    tpl = (ws["prof"].get("generator") or {}).get(key)
    return tpl.format(**kw) if tpl else None


def cmd_price(a):
    ws = workspace(a)
    res = ws["prof"].get("defaults", {}).get("resolution", "480p")
    own = project_cmd(ws, "dry_run", job=a.job, resolution=res)
    if own:
        print(f"$ {own}")
        sys.exit(subprocess.run(shlex.split(own), cwd=ws["root"]).returncode)
    job = get_job(ws, a.job)
    p = build(ws, a.job, job, dry=True)
    m = model_info(p["model"])
    check_request(p, m)
    price = job_price(m, p, job)
    print(f"POST {OR_API}/videos\n{json.dumps(p, indent=1, ensure_ascii=False)}")
    ext = job.get("extend") or {}
    w, h = size_of(m, p["resolution"], p.get("aspect_ratio") or ext.get("aspect", "9:16"))
    print(f"{a.job}: {p['duration']} s, {w}x{h}, sound {'on' if p['generate_audio'] else 'off'}"
          + (f", Video 1 of {ext['seconds']:.1f} s billed too" if ext else "") + f" — list price "
          f"${price:.2f}, reserved at run ${price * MARGIN:.2f} (OpenRouter /videos/models, today)")


def next_n(folder):
    """Claim the next attempt number atomically: two runs of one job never share n.json / n.mp4."""
    os.makedirs(folder, exist_ok=True)
    n = 1
    while True:
        try:
            os.close(os.open(os.path.join(folder, f"{n}.json"), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return n
        except FileExistsError:
            n += 1


def unsure_attempts(folder):
    """Attempts whose POST may have reached OpenRouter without us learning the id: possibly charged."""
    out = []
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fn.endswith(".json") and fn[:-5].isdigit():
            try:
                meta = json.load(open(os.path.join(folder, fn)))
            except (ValueError, OSError):
                continue
            if meta.get("posting") and not meta.get("id"):
                out.append(int(fn[:-5]))
    return out


def save_meta(path, meta):
    """Write a take's record without losing a verdict written to the file meanwhile (`sv verdict` during polling)."""
    try:
        on_disk = json.load(open(path)).get("verdict")
    except (ValueError, OSError):
        on_disk = None
    if on_disk and not meta.get("verdict"):
        meta["verdict"] = on_disk
    write_json(path, meta)


def poll(ws, job, n, meta, key):
    """Wait, download, settle. Safe to repeat (`fetch`) — it never sends a new request for money."""
    folder = os.path.join(ws["outputs"], job)
    t0 = time.time()
    while True:
        st = json.loads(http("GET", f"videos/{meta['id']}", key))
        meta["status"] = st.get("status")
        if meta["status"] in ("completed", "failed", "cancelled", "expired"):
            break
        if time.time() - t0 > POLL_MAX_S:
            save_meta(os.path.join(folder, f"{n}.json"), meta)
            die(f"{job}/{n}: still {meta['status']} after {POLL_MAX_S // 60} min — later: sv fetch {job} {n} "
                "(not a new run: that would pay twice)")
        print(f"{job}/{n}: {meta['status']} …", file=sys.stderr)
        time.sleep(POLL_S)
    cost = (st.get("usage") or {}).get("cost")
    meta.update(error=st.get("error"), cost=cost, finished=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    out = os.path.join(folder, f"{n}.mp4")
    if meta["status"] == "completed" and not (os.path.exists(out) and os.path.getsize(out) > 0):
        data = http("GET", f"videos/{meta['id']}/content?index=0", key, timeout=300)
        with open(out + ".part", "wb") as f:
            f.write(data)
        os.replace(out + ".part", out)        # a failed repeat fetch never empties a downloaded clip
    save_meta(os.path.join(folder, f"{n}.json"), meta)
    if cost is not None and not meta.get("settled") and meta.get("reservation"):
        settle(meta["approval"], meta["reservation"], cost, f"{job}/{n}")   # settle() ignores a second settle
        meta["settled"] = True
        save_meta(os.path.join(folder, f"{n}.json"), meta)
    if meta["status"] == "completed":
        print(f"{out}\ncost ${cost}. Next: python3 {__file__} sheet {out}")
    else:
        print(f"{job}/{n}: {meta['status']} — {meta.get('error')} (refused or failed generations are not billed: "
              f"check cost {cost})")
    return meta["status"]


def cmd_run(a):
    if not re.fullmatch(r"[\w.-]+", a.approval):
        die(f"approval name {a.approval!r}: letters, digits, '.', '_', '-' only")
    ws = workspace(a)
    stop = [v for v in verdicts(os.path.join(ws["outputs"], a.job)) if v.get("verdict") == "stop"]
    if stop:
        die(f"{a.job}: verdict «stop» on take {stop[-1]['n']} ({stop[-1].get('note', '')}) — a new attempt needs a "
            "new plan and the owner's yes, under a new job name")
    res = ws["prof"].get("defaults", {}).get("resolution", "480p")
    own = project_cmd(ws, "run", job=a.job, resolution=res, approval=a.approval)
    if own:
        print(f"$ {own}")
        sys.exit(subprocess.run(shlex.split(own), cwd=ws["root"]).returncode)
    job = get_job(ws, a.job)
    if not job.get("model", DEFAULT_MODEL).startswith("bytedance/seedance-"):
        die(f"{job['model']}: the built-in price formula is Seedance's only")
    errs, _, _ = check(job["prompt"], "-", ws["root"], ws["prof"], {**story_of(ws["prof"], job.get("story")),
                       **({"style": job["style"]} if job.get("style") else {})},
                       argparse.Namespace(duration=job.get("duration"), people=job.get("people"), shots=job.get("shots"),
                                          audio=job.get("generate_audio")))
    if errs:
        die("the job's prompt does not pass lint (edited by hand?) — nothing sent:\n  " + "\n  ".join(errs))
    folder = os.path.join(ws["outputs"], a.job)
    unsure = unsure_attempts(folder)
    if unsure and not a.after_checking:
        die(f"{a.job}: attempt(s) {unsure} may have been sent and charged without an id coming back. Check "
            "openrouter.ai/activity first; if nothing was charged, rerun with --after-checking")
    if job.get("extend"):
        errs = extend_errors(job["prompt"])
        if errs:
            die("continuation prompt (edited by hand?) — nothing sent:\n  " + "\n  ".join(errs))
        extend_ready(job["extend"])
    dry = build(ws, a.job, job, dry=True)
    m = model_info(dry["model"])
    check_request(dry, m)
    worst = job_price(m, dry, job) * MARGIN
    if a.approval not in _approvals():
        die(f"approval {a.approval!r} not found — nothing sent. Ask the owner for a yes with the amount "
            f"(this clip ${worst / MARGIN:.2f}, reserved ${worst:.2f}), then `sv approve {a.approval} <usd> --note …`")
    key = api_key(ws)
    p = build(ws, a.job, job, dry=False)
    n = next_n(folder)
    rid = reserve(a.approval, worst, f"{ws['name']}/{a.job}/{n} {dry['model']} {dry['duration']}s {dry['resolution']}")
    meta = {"job": a.job, "n": n, "request": {k: v for k, v in dry.items()}, "approval": a.approval, "reservation": rid,
            "reserved": round(worst, 4), "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    meta["posting"] = True                 # from here on the request may reach OpenRouter and be charged
    write_json(os.path.join(folder, f"{n}.json"), meta)
    try:
        r = json.loads(http("POST", "videos", key, p))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        die(f"{a.job}/{n}: no answer to the POST ({e}). It MAY have been accepted and charged: check "
            "openrouter.ai/activity before any new run; its reservation stays in the ledger")
    meta.update(id=r["id"], status=r.get("status"))
    write_json(os.path.join(folder, f"{n}.json"), meta)
    print(f"{a.job}/{n}: submitted {r['id']} (reserved ${worst:.2f}), polling every {POLL_S} s", file=sys.stderr)
    sys.exit(0 if poll(ws, a.job, n, meta, key) == "completed" else 1)


def cmd_fetch(a):
    ws = workspace(a)
    own = project_cmd(ws, "fetch", job=a.job, n=a.n)
    if own:
        sys.exit(subprocess.run(shlex.split(own), cwd=ws["root"]).returncode)
    path = os.path.join(ws["outputs"], a.job, f"{a.n}.json")
    meta = json.load(open(path)) if os.path.exists(path) else die(f"no {path}")
    if not meta.get("id"):
        if meta.get("posting"):
            die(f"{a.job}/{a.n}: the POST got no answer, so there is no id to fetch — it MAY have been accepted and "
                "charged. Check openrouter.ai/activity before any new run; its reservation stays")
        die(f"{a.job}/{a.n}: never submitted (stopped before the POST; nothing was sent)")
    poll(ws, a.job, a.n, meta, api_key(ws))


def cmd_where(a):
    ws = workspace(a)
    prof = ws["prof"]
    print(f"project {ws['name']}: {ws['base']}" + ("" if ws["root"] else "  (no profile: vendor rules only, style plain)"))
    print(f"jobs: {ws['jobs_file']}\noutputs: {ws['outputs']}\nledger: {HOME}")
    if prof:
        print(f"model: {prof.get('model', DEFAULT_MODEL)}  defaults: {prof.get('defaults')}  style: {prof.get('style')}")
    for k, v in prof.get("stories", {}).items():
        print(f"  story {k}: {v.get('about', '')}  [{v.get('status', 'tested')}]")
    gen = prof.get("generator") or {}
    print("generator: " + ("project commands — " + ", ".join(f"{k}: {v}" for k, v in gen.items()) if gen.get("run")
                           else "built-in (OpenRouter)"))


def cmd_lint(a):
    root, prof = find_profile(a.project)
    story = story_of(prof, a.story)
    if a.style:
        story = {**story, "style": a.style}
    text = open(a.prompt, encoding="utf-8").read()
    errs, warns, s = check(text, os.path.abspath(a.prompt), root, prof, story, a)
    for w in warns:
        print(f"warning: {w}")
    for e in errs:
        print(e)
    print(f"{len(text.split())} words, {s['duration']} s, {s['people']} people, {s['shots']} shot(s), "
          f"sound {'on' if s['generate_audio'] else 'off'}; " + ("OK" if not errs else f"{len(errs)} problem(s)"))
    sys.exit(1 if errs else 0)


def cmd_add_job(a):
    ws = workspace(a)
    root, prof = ws["root"], ws["prof"]
    story = story_of(prof, a.story)
    if a.style:
        story = {**story, "style": a.style}
    text = open(a.prompt, encoding="utf-8").read().strip()
    errs, warns, s = check(text, os.path.abspath(a.prompt), root, prof, story, a)
    if errs:
        die("prompt does not pass lint:\n  " + "\n  ".join(errs))
    for w in warns:
        print(f"warning: {w}", file=sys.stderr)
    if s["shots"] > 1 and not a.ref:
        print("warning: several shots and no reference image — text does not hold the layout across a cut (e.g. "
              "the prompt named porch railings, the wide shot drew a stoop with stair handrails, the shot after the "
              "cut a waist-high railing). If a later shot shows the place from another side or a detail the wide shot "
              "hides, add a people-free picture of the place as --ref and name it by its --ref position "
              "(references/prompting.md, 'Several shots')", file=sys.stderr)
    doc = load_jobs(ws)
    if a.job in doc["jobs"] and not a.replace:
        die(f"job {a.job} exists — pick a new name (attempts are history) or --replace before any paid run")
    if a.replace and os.path.exists(os.path.join(ws["outputs"], a.job, "1.json")):
        die(f"job {a.job} already has a paid take ({ws['outputs']}/{a.job}/1.json) — its prompt is history; use a new name")
    d = prof.get("defaults", {})
    job = {"kind": "video", "model": prof.get("model", DEFAULT_MODEL), "duration": s["duration"],
           "resolution": a.resolution or d.get("resolution", "480p"), "aspect_ratio": a.aspect or d.get("aspect_ratio", "9:16"),
           "generate_audio": bool(s["generate_audio"]), "people": s["people"], "shots": s["shots"], "attempts": 1,
           "about": a.about, "story": a.story or "", "prompt": text}
    if story.get("style"):
        job["style"] = story["style"]
    if a.seed is not None:
        job["seed"] = a.seed
    for flag, field in (("first_frame", "first_frame"), ("last_frame", "last_frame")):
        if getattr(a, flag):
            path = os.path.abspath(os.path.expanduser(getattr(a, flag)))
            image_part(path, dry=True)
            job[field] = path
    if a.ref:
        job["refs"] = [os.path.abspath(os.path.expanduser(r)) for r in a.ref]
        for r in job["refs"]:
            image_part(r, dry=True)
    if a.first_frame_from:
        if a.first_frame:
            die("--first-frame and --first-frame-from both set the first frame — pick one")
        clip = os.path.abspath(os.path.expanduser(a.first_frame_from))
        if not os.path.exists(clip) or not clip.endswith(".mp4"):
            die(f"{clip}: the first frame must come from an original clip file of this model (vendor: own Seedance "
                "outputs only, not re-edited or re-compressed)")
        job["first_frame_clip"] = clip
    if bool(a.extend) != bool(a.video_url):
        die("--extend CLIP.mp4 and --video-url https://… go together: the file is checked here, the link is what "
            "OpenRouter downloads (HTTPS only)")
    if a.extend:
        if a.first_frame or a.first_frame_from or a.last_frame:
            die("--extend continues Video 1 from its own last frame — no --first-frame, --first-frame-from or --last-frame")
        clip = os.path.abspath(os.path.expanduser(a.extend))
        if not os.path.exists(clip):
            die(f"no {clip}")
        if not untouched(clip):
            die(f"{clip}: no C2PA manifest — not the untouched Seedance file (trimmed, joined or re-encoded). The vendor "
                "trusts faces only in its own original output; give the file exactly as `sv run` downloaded it")
        if not a.video_url.startswith("https://"):
            die("--video-url: OpenRouter takes HTTPS links only («Only HTTPS URLs are allowed»)")
        secs, w, h = probe(clip)
        if not 2 <= secs <= 30:
            die(f"{clip}: {secs:.1f} s — the vendor takes 2–30 s of input video")
        if secs > 8.5:
            print(f"warning: Video 1 is {secs:.1f} s — the whole input is billed again (and cannot be trimmed: a trim "
                  "loses the manifest), so links of 6–8 s keep the chain cheap", file=sys.stderr)
        for e in extend_errors(text):
            die("continuation prompt: " + e)
        tier = "480p" if w * h < 600_000 else "720p" if w * h < 1_500_000 else "1080p"
        if tier != job["resolution"]:
            die(f"Video 1 is {tier} ({w}x{h}), the job {job['resolution']} — continue at the same resolution (the price of "
                "a mixed input is not documented)")
        sha = sha256_file(clip)
        served = sha256_url(a.video_url)
        if served is not None and served != sha:
            die(f"{a.video_url} serves another file than {clip} (sha256 differs) — upload exactly that file")
        if served is None:
            print(f"warning: {a.video_url} cannot be read yet — `sv run` checks that it serves this exact file before "
                  "sending", file=sys.stderr)
        job["extend"] = {"clip": clip, "url": a.video_url, "seconds": round(secs, 3), "aspect": nearest_aspect(w, h),
                         "sha256": sha}
        job.pop("aspect_ratio", None)
        if a.aspect:
            print("warning: --aspect is ignored — the continuation keeps the ratio of Video 1", file=sys.stderr)
    if job.get("refs") and (job.get("first_frame") or job.get("first_frame_clip") or job.get("last_frame")):
        print("warning: OpenRouter treats a request with frame images as image-to-video; reference images may be "
              "ignored — try one pilot take before relying on both", file=sys.stderr)
    doc["jobs"][a.job] = job
    write_json(ws["jobs_file"], doc)
    print(f"{a.job} saved to {ws['jobs_file']}. Price (free): python3 {__file__} price {a.job}")


VERDICTS = ("keep", "post", "reroll", "rewrite", "split", "stop")


def verdicts(folder):
    out = []
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fn.endswith(".json") and fn[:-5].isdigit():
            try:
                meta = json.load(open(os.path.join(folder, fn)))
            except (ValueError, OSError):
                continue
            if meta.get("verdict"):
                out.append({"n": int(fn[:-5]), **meta["verdict"]})
    return out


def cmd_verdict(a):
    if os.sep in a.job or a.job.startswith("~"):   # a take folder made elsewhere; a bare name is a job of this project
        folder = os.path.expanduser(a.job)
    else:
        folder = os.path.join(workspace(a)["outputs"], a.job)
    path = os.path.join(folder, f"{a.n}.json")
    meta = json.load(open(path)) if os.path.exists(path) else die(f"no {path}")
    if meta.get("status") != "completed" and a.verdict in ("keep", "post"):
        die(f"{a.job}/{a.n} is {meta.get('status')} — nothing to keep")
    if a.kept is not None and not 0 <= a.kept <= (meta.get("request", {}).get("duration") or 30):
        die("--kept: seconds of this take that go into the film, 0 to its length")
    if a.kept and a.verdict not in ("keep", "post"):
        die("--kept is for keep and post: a rejected take puts no seconds into the film")
    if a.verdict in ("keep", "post") and a.kept is None:
        die("--kept S: how many seconds of this take go into the film (for the cost of a usable second)")
    meta["verdict"] = {"verdict": a.verdict, "note": a.note, "kept": a.kept if a.kept is not None else 0,
                       "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    write_json(path, meta)
    print(f"{a.job}/{a.n}: {a.verdict}" + (f", {a.kept:g} s kept" if a.kept else ""))


def cmd_yield(a):
    """Spent on every take (refusals are $0) ÷ seconds that went into films — the number that says if a story pays."""
    ws = workspace(a)
    rows, spent, made, kept, open_ = [], 0.0, 0.0, 0.0, []
    for job in sorted(os.listdir(ws["outputs"])) if os.path.isdir(ws["outputs"]) else []:
        folder = os.path.join(ws["outputs"], job)
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if not (fn.endswith(".json") and fn[:-5].isdigit()):
                continue
            try:
                meta = json.load(open(os.path.join(folder, fn)))
            except (ValueError, OSError):
                continue
            cost = meta.get("cost")
            if cost is None and meta.get("posting") and meta.get("status") not in ("failed", "cancelled", "expired"):
                open_.append(f"{job}/{fn[:-5]} (no cost yet: reserved ${meta.get('reserved', 0):.2f} still counts)")
                cost = meta.get("reserved") or 0
            cost = cost or 0
            v = meta.get("verdict") or {}
            spent += cost
            if meta.get("status") == "completed":
                made += (meta.get("request") or {}).get("duration") or 0
                if not v:
                    open_.append(f"{job}/{fn[:-5]}")
            kept += v.get("kept") or 0
            rows.append(f"  {job}/{fn[:-5]}: ${cost:.2f} {meta.get('status')} {v.get('verdict', '—')}"
                        + (f" {v['kept']:g} s" if v.get("kept") else ""))
    print(f"project {ws['name']}: {len(rows)} attempts, ${spent:.2f} spent, {made:g} s made, {kept:g} s kept")
    print("\n".join(rows))
    if kept:
        print(f"cost of a usable second ${spent / kept:.2f}; made per kept second {made / kept:.1f} "
              "(practitioners report ~3.2)")
    if open_:
        print("no verdict yet: " + ", ".join(open_) + " — `sv verdict <job> <n> …`")


def pair_times(cut, dur):
    """The two seconds shown for a cut: just before it and just after it, never past the end of the clip."""
    after = cut + 0.1 if dur is None else min(cut + 0.1, max(cut, dur - 0.05))
    return max(0.0, cut - 0.15), after


def cut_pairs(video, stem, tmp, Image, ImageDraw):
    """The frame before and after every cut, side by side and large: the place, its layout, the props and where people
    stand must match across the cut (e.g. a stoop with stair handrails becomes a porch with a waist-high railing —
    easy to miss on 3-fps thumbnails, obvious side by side). Cuts are found by ffmpeg's scene score."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    if r.returncode:
        print(f"cut search failed (ffmpeg exit {r.returncode}) — compare the frames around each cut on the sheets")
        return
    cuts = []
    for c in (float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)):
        if not cuts or c - cuts[-1] >= 0.5:  # flicker or a flash gives a burst of scene changes: one pair per burst
            cuts.append(c)
    if len(cuts) > 8:
        print(f"{len(cuts)} scene changes — flicker or a light jump (see 'Light' in the review table); pairs for the first 8 only")
        cuts = cuts[:8]
    if not cuts:
        print("no cut found by scene score > 0.3 — if the clip has shots, compare the frames around each cut on the sheets")
        return
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None
    W = 360
    pairs = []
    for c in cuts:
        row = []
        for k, t in enumerate(pair_times(c, dur)):
            f = os.path.join(tmp, f"cut{c:.2f}-{k}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                            "-vf", f"scale={W}:-2", f], check=True)
            if os.path.exists(f):  # past the last video frame ffmpeg writes nothing (audio can run longer)
                row.append(Image.open(f))
        if len(row) == 2:
            pairs.append((c, row))
    if not pairs:
        print("no frame pair could be read around the cuts — compare them on the sheets")
        return
    h = pairs[0][1][0].height
    sheet = Image.new("RGB", (2 * W + 12, len(pairs) * (h + 24)), "black")
    d = ImageDraw.Draw(sheet)
    for i, (c, row) in enumerate(pairs):
        y = i * (h + 24)
        d.text((4, y + 5), f"cut at {c:.1f}s: before | after - same place, layout, props, people?", fill="yellow")
        sheet.paste(row[0], (0, y + 24))
        sheet.paste(row[1], (W + 12, y + 24))
    out = f"{stem}.cuts.jpg"
    sheet.save(out, quality=88)
    shown = [c for c, _ in pairs]
    missed = [c for c in cuts if c not in shown]
    print(out + "  (cuts at " + ", ".join(f"{c:.1f}" for c in shown) + " s)"
          + (f"; no frame pair for {', '.join(f'{c:.1f}' for c in missed)} s — check those on the sheets" if missed else ""))


STILL_LEVEL, STILL_RUN = 1.2, 2  # mean frame change (0-255 grey, 96 px wide, 6 fps) below this for 2+ s = near-still.
# Calibrated on takes with a known verdict: the model's «freeze» after a finished action and a lost rhythmic beat are
# caught; good takes stay clean. A scene without people can be near-still by design — the check warns, the eye
# decides. ffmpeg's freezedetect missed all of them (sensor-like noise).


def motion_seconds(video, fps=6, width=96):
    """Mean grey-level change between frames, one number per second of the clip."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale={width}:-2,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True).stdout
    _, w, h = probe(video)
    n = width * (round(h * width / w / 2) * 2)
    frames = [raw[i:i + n] for i in range(0, len(raw) - n + 1, n)]
    diff = [sum(abs(x - y) for x, y in zip(f[::3], g[::3])) / (n / 3) for f, g in zip(frames, frames[1:])]
    return [sum(diff[i:i + fps]) / len(diff[i:i + fps]) for i in range(0, len(diff), fps)]


def still_runs(per_second, level=STILL_LEVEL, run=STILL_RUN):
    """→ [(start s, end s)] where the picture barely changes for `run` seconds or more."""
    out, start = [], None
    for i, v in enumerate(per_second + [level + 1]):
        if v < level and start is None:
            start = i
        elif v >= level and start is not None:
            if i - start >= run:
                out.append((start, i))
            start = None
    return out


def auto_checks(video):
    """Free checks before the eye: length and size, near-still seconds, cuts, black frames. They do not see letters,
    hands, faces or music — the sheets and listening do."""
    secs, w, h = probe(video)
    print(f"AUTO {os.path.basename(video)}: {secs:.1f} s, {w}x{h}")
    still = still_runs(motion_seconds(video))
    if still:
        print("AUTO near-still: " + ", ".join(f"{s}–{e} s" for s, e in still) + " — a held state the model froze, or a "
              "planned calm? If the story needs movement there, the line asked for a state, not an action that lasts "
              "(references/motion.md)")
    else:
        print("AUTO near-still: none")
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", "blackdetect=d=0.2:pix_th=0.08", "-an", "-f", "null",
                        "-"], capture_output=True, text=True)
    black = re.findall(r"black_start:([\d.]+)", r.stderr)
    print("AUTO black frames: " + (", ".join(f"{float(b):.1f} s" for b in black) if black else "none"))


def cmd_sheet(a):
    if not os.path.exists(a.video):
        die(f"no {a.video}")
    if not shutil.which("ffmpeg"):
        die("sheet needs ffmpeg")
    auto_checks(a.video)
    tmp = tempfile.mkdtemp()
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps={a.fps},scale=216:-2",
                        os.path.join(tmp, "f%03d.png")], check=True)
        frames = sorted(os.listdir(tmp))
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            die(f"frames are in {tmp} (install Pillow for sheets with time stamps)")
        fh = Image.open(os.path.join(tmp, frames[0])).height
        per, cols = int(10 * a.fps), 10
        stem = os.path.splitext(a.video)[0]
        for part in range(0, len(frames), per):
            chunk = frames[part:part + per]
            rows = (len(chunk) + cols - 1) // cols
            sheet = Image.new("RGB", (cols * 216, rows * fh), "black")
            d = ImageDraw.Draw(sheet)
            for k, fn in enumerate(chunk):
                x, y = (k % cols) * 216, (k // cols) * fh
                sheet.paste(Image.open(os.path.join(tmp, fn)), (x, y))
                d.rectangle((x, y, x + 50, y + 16), fill="black")
                d.text((x + 4, y + 3), f"{(part + k) / a.fps:4.1f}s", fill="yellow")
            out = f"{stem}.sheet{part // per + 1}.jpg"
            sheet.save(out, quality=85)
            print(out)
        cut_pairs(a.video, stem, tmp, Image, ImageDraw)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--project", help="project folder with .claude/seedance-video/profile.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("where")
    for name in ("lint", "add-job"):
        s = sub.add_parser(name)
        if name == "add-job":
            s.add_argument("job")
        s.add_argument("prompt")
        s.add_argument("--story", help="a story of the project profile (its settings and its own check)")
        s.add_argument("--style", choices=["phone", "plain"], help="phone = ordinary phone video look; plain = no style pack")
        s.add_argument("--duration", type=int, help="4-30 s")
        s.add_argument("--people", type=int, help="people in frame, 0 for hands/objects/no people")
        s.add_argument("--shots", type=int, help="1 = one continuous take; 2-4 = shots inside one clip ('Cut to …')")
        g = s.add_mutually_exclusive_group()
        g.add_argument("--audio", dest="audio", action="store_true", default=None, help="the clip keeps its own sound")
        g.add_argument("--no-audio", dest="audio", action="store_false")
        if name == "add-job":
            s.add_argument("--about", required=True)
            s.add_argument("--replace", action="store_true")
            s.add_argument("--aspect", choices=["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"])
            s.add_argument("--resolution", choices=["480p", "720p"])
            s.add_argument("--seed", type=int)
            s.add_argument("--first-frame", help="image that becomes frame one (image-to-video)")
            s.add_argument("--last-frame", help="image the clip must end on (with or without --first-frame)")
            s.add_argument("--ref", action="append", help="reference image (character, product, place); repeatable")
            s.add_argument("--first-frame-from", help="an original clip of this model: its last frame starts the new clip")
            s.add_argument("--extend", help="the untouched previous take (mp4 as downloaded): goes in as Video 1, "
                           "the new clip continues after its last frame")
            s.add_argument("--video-url", help="HTTPS link to that same file (OpenRouter downloads it)")
    s = sub.add_parser("price"); s.add_argument("job")
    s = sub.add_parser("approve"); s.add_argument("name"); s.add_argument("usd", type=float); s.add_argument("--note", required=True)
    sub.add_parser("spend")
    s = sub.add_parser("run"); s.add_argument("job"); s.add_argument("--approval", required=True)
    s.add_argument("--after-checking", action="store_true", help="an earlier unanswered POST was checked: not charged")
    s = sub.add_parser("fetch"); s.add_argument("job"); s.add_argument("n", type=int)
    s = sub.add_parser("sheet"); s.add_argument("video"); s.add_argument("--fps", type=float, default=3)
    s = sub.add_parser("verdict"); s.add_argument("job"); s.add_argument("n", type=int)
    s.add_argument("verdict", choices=VERDICTS); s.add_argument("--note", required=True)
    s.add_argument("--kept", type=float, help="seconds of this take that go into the film")
    sub.add_parser("yield")
    a = ap.parse_args(argv)
    {"where": cmd_where, "lint": cmd_lint, "add-job": cmd_add_job, "price": cmd_price, "approve": cmd_approve,
     "spend": cmd_spend, "run": cmd_run, "fetch": cmd_fetch, "sheet": cmd_sheet, "verdict": cmd_verdict,
     "yield": cmd_yield}[a.cmd](a)


if __name__ == "__main__":
    main()
