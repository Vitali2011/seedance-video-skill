#!/usr/bin/env python3
"""seedance-video: write, check, price, generate and review ByteDance Seedance 2.5 clips — in any project.

  python3 sv.py where [--project DIR]                  workspace: profile (optional), jobs file, outputs, generator
  python3 sv.py lint <prompt.txt> [--story S] [--style phone|plain] [--duration N] [--people N] [--shots N] [--opening END]
                     [--line A-B] [--rare ROAD]   without --rare: the reel's main take (--audio, --opening, 2+ shots)
                     [--audio | --no-audio] [--audio-file song.mp3] [--aspect 9:16] [--object flag]
                                                       mistakes a paid take stands behind + story check;
                                                       --audio-file = a singer lip-syncs our song (sound on)
  python3 sv.py add-job <job> <prompt.txt> --about "…" [same flags] [--aspect 9:16] [--resolution 480p]
                     [--audio-file song.mp3 --audio-url https://…]   a singer lip-syncs our song (Audio 1); sound on
                     [--first-frame IMG] [--last-frame IMG] [--ref IMG …] [--first-frame-from CLIP.mp4] [--seed N]
                     [--extend CLIP.mp4 --video-url https://…]
                     [--motion DRAFT.mp4 --video-url https://… --ref PEOPLE.jpg]   a take by creative-director's 3D draft
                     [--model bytedance/seedance-2.5-flash]
                                                       lint, then write the job into the jobs file
  python3 sv.py price <job> [--attempts N]             free: the exact request, its list / worst-case price and
                                                       the user's yes for N attempts
  python3 sv.py approve <name> <usd> --note "…"        record the user's "yes" to an amount (once per name)
  python3 sv.py spend                                  approvals and what each has spent
  python3 sv.py run <job> --approval <name>            PAID: send, wait (2-5 min), download <outputs>/<job>/<n>.mp4
  python3 sv.py fetch <job> <n>                        finish polling / downloading attempt n — never a new charge
  python3 sv.py checked <job> <n> --charged <usd>      close an attempt the script cannot read itself, with what the user sees in Activity
  python3 sv.py sheet <mp4> [--fps 3] [--at 3,7.5,11] [--draft DRAFT.mp4]
                                                       free checks (length, cuts, near-still seconds, black frames),
                                                       then contact sheets with time stamps, one per 10 s;
                                                       --at = one more sheet <mp4>.at.jpg of frames at these seconds;
                                                       a take by the draft: its cuts against the draft's and
                                                       <mp4>.draft.jpg, the draft and the take a shot a row
  python3 sv.py faces <mp4> / zoom <mp4> --box x,y,w,h face crops and crops of one place, second by second
  python3 sv.py verdict <job|take folder> <n> keep|post|rewrite --note "…" [--judge judge.md] [--user "…"]
                                                       keep rests on the fresh judge's answer; against it or after a
                                                       rejection — on the user's words
  python3 sv.py handoff <job> <n> <reel> [--dir take] [--opening-at T0-T1] [--line-at T0-T1]
                                                       the kept take goes to video-edit: <reel>/handoff-sv.json, the
                                                       lines' seconds measured in its sound under the judge's lips,
                                                       the cuts inside it

Workspace: <project>/.claude/seedance-video/profile.json if there is one (assets/profile.example.json) — it can set
the jobs file, outputs, defaults, style, stories and its own generator commands. Without it: jobs and clips go to
~/Movies/seedance/<project folder>/ (outside git). The built-in generator calls OpenRouter's video API
(openrouter.ai/docs/guides/overview/multimodal/video-generation): POST /videos → poll GET /videos/{id} →
GET /videos/{id}/content. Key OPENROUTER_API_KEY: environment, the project's .env, or "env_file" in
~/.claude/seedance-video/config.json — never printed. Money: every run names an approval; its worst case (list price
× 1.25) is reserved in ~/.claude/seedance-video/spend.jsonl before sending and settled with OpenRouter's usage.cost.
Standard library only; `sheet`, `handoff` of a take with a line, --first-frame-from and --extend need ffmpeg (sheets
with time stamps need Pillow).
What the vendor's pages do not say about OpenRouter: references/vendor.md.
"""
import argparse
import array
import base64
import fcntl
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

PROFILE_REL = os.path.join(".claude", "seedance-video", "profile.json")
MUSIC_NEG = r"\bno (background )?(music|score|song|soundtrack|melody|humming|singing)\b"
# How the model reads words — a catalogue of 86 defects in 34 paid takes (references/prompting.md, «How the model
# reads text»); vendor 2.5: «Avoid inconsistencies in the prompt». Only where a person stands or faces counts as a
# side: a ring «on his left hand» or a handbag «on her left forearm» next to «the left edge of the frame» is no layout
# clash (a paid take had exactly that).
SIDE_OWN = (r"\b(to|on) (his|her|their|[a-z]+['’]s) (left|right)\b(?! ((ring|index|middle|little) )?(hand|arm|forearm|shoulder|wrist|elbow|palm|finger|thumb|hip|cheek|leg|foot|knee|ear|eye)s?\b)|"
            r"\b(his|her|their|[a-z]+['’]s) (left|right) (side|profile)\b")
SIDE_FRAME = r"\b(left|right) (edge|half|third|corner)\b|\b(left|right) (side )?of the frame\b|\b(lower|upper|bottom|top) (left|right)\b"
_NOT_A_BODY = r"(?! of (?:his|her|their|its|the|a) (?!frame\b|picture\b))"   # «the lower half of her face» is no share
FRAME_SHARE = (rf"\b(upper|lower|top|bottom|left|right|middle|centre|center) (half|third|quarter|two[- ]thirds)\b{_NOT_A_BODY}|"
               r"\b(a|one|two) (third|quarter)s? of the (frame|picture|width|height)\b|\bhalf (of )?the frame\b|"
               r"\b\d+ ?% of the frame\b")
SHOT_SIZE = (r"\b(extreme |medium[- ])?(wide|long|full|medium|mid|establishing|two)[- ]?shots?\b|"
             r"\b(extreme |medium )?close[- ]?ups?\b")
RELATIVE = (r"\b\w+ years? (younger|older)\b|\bhalf (his|her|their) age\b|\bas (wide|tall|big|large|long|high) as (half|twice|a third)\b|"
            r"\b(half|twice|a third|a quarter) (the size|the width|the height|as (wide|tall|big|large|long|high))\b|"
            r"\b(half|twice|a third|a quarter) (of )?(its|his|her|their|the \w+['’]s) (own )?(width|height|size|length)\b")

# Style "phone": words that pull an ordinary phone video toward a film or toward «AI» (references/prompting.md,
# «How the model reads text»).
PHONE_MUST_NOT = [
    (r"\bhandheld\b", "the word 'handheld' — pulls big head-and-camera swings; write 'the framing moves slightly with each step'"),
    (r"smoothly|smooth (camera )?move|gimbal|steadicam|\bdolly\b|tracking shot|crane shot|drone", "a smooth glide — looks like a gimbal, not a phone"),
    (r"\bcinematic\b|film look|bokeh|shallow depth|photorealistic|\bultra\b|\b[48]k\b|\bhdr\b|masterpiece",
     "quality words — they pull the look to 'AI' even in a negation"),
    (r"camera shake|shaky|\bshakes\b.*camera", "camera shake — the phone look has no shaking at all"),
]


def die(msg):
    sys.exit(msg)


def find_profile(project=None):
    """→ (project_root, profile dict). Walk up to the first profile from --project (a folder) or the current folder;
    none above = (None, {}): vendor rules only."""
    if project:
        root = os.path.abspath(os.path.expanduser(project))
        if not os.path.isdir(root):
            die(f"--project {project}: no such folder")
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
    if getattr(a, "audio_file", None) or getattr(a, "audio_url", None):
        # The song itself is the input (Audio 1): the singer's lips follow the vocal the model sings, so the clip's
        # sound is part of the mode, not a choice — it is on, and an explicit --no-audio is an error, not a setting.
        d["music_in_clip"] = True
        d["sings"] = True
        d["audio_conflict"] = getattr(a, "audio", None) is False
        d["generate_audio"] = True
    d.setdefault("duration", 20)
    d.setdefault("generate_audio", False)
    d.setdefault("people", 1)
    d.setdefault("shots", 1)
    d["aspect"] = getattr(a, "aspect", None) or prof.get("defaults", {}).get("aspect_ratio") or "9:16"
    d["motion"] = bool(getattr(a, "motion", None))
    return d


def lines_of(text):
    return re.findall(r"\{([^}]*)\}", text)


# The vendor's recommended prompt length (BytePlus, create-video-generation-task API). Our own earlier yardstick
# of 300 words for 8 s and 15 more a second warned on every take of 3 people and 5–6 shots (626–711 words), while both
# such takes were kept: it is gone.
VENDOR_WORDS = 1000

# The rare roads, each named by its file in references/; one-shot — one continuous shot, the mode reels were shot in
# before multi-shot takes (prompting.md, «Worked examples»). A name outside this list is a typo that would let a reel's
# main take skip its checks (found in a code review).
RARE_ROADS = ("ad", "animate", "cartoon", "continuation", "singer", "one-shot")


# A time label in any of the vendor's forms: "0-3 seconds:", "[1s-4s]", "(0s – 5s) |", "Shot 1 | 0-3 seconds",
# "Shot 1 (0-3 s):", "Cut to shot 2, 4-9 seconds", "- 0-3 s:" (references/prompting.md, «Time and changes»).
TIME_LABEL = re.compile(r"^\s*[-•]?\s*(?:cut to )?(?:shot \d+\s*[,:|]?\s*)?[\[(]?\s*(\d+(?:\.\d+)?)\s*s?\s*[-–—]\s*"
                        r"(\d+(?:\.\d+)?)\s*(?:seconds|secs?|s)\b", re.M | re.I)


def singer_sentences(t):
    """Sentences about the one who sings — not about a player told to keep the mouth closed."""
    return [x for x in re.split(r"(?<=[.!?])\s+|\n", t) if re.search(r"\bsing(s|ing|er)?\b|lip-?syncs?", x)
            and not re.search(r"does not sing|do not sing|mouth closed", x)]


def vendor_errors(text, s, prof):
    """Mistakes a paid take stands behind. The reel template's own lines are template_errors' (below); the vendor's
    other forms (stages, length) are not checked: references/prompting.md owns them. → (errors, warnings)."""
    errs, warns = [], []
    t = text.lower()
    # a draft header or a note: the model gets every line — a '# DRAFT' prompt was paid for once
    if any(line.lstrip().startswith("#") for line in text.splitlines()):
        errs.append("a line starting with '#' — a draft header or a note goes to the model too; remove it")
    spoken = lines_of(text)
    mx, mc = prof.get("max_lines"), prof.get("max_line_chars")
    if mx and len(spoken) > mx:
        errs.append(f"{len(spoken)} spoken lines — the profile allows {mx} (assumption of the profile, not a vendor limit)")
    if mc and any(len(x) > mc for x in spoken):
        errs.append(f"a spoken line is longer than {mc} characters (profile assumption): {[x for x in spoken if len(x) > mc]}")
    # A singer lip-syncs our own song given as Audio 1 (references/singer.md).
    if s.get("sings"):
        if s.get("audio_conflict"):
            errs.append("a song on the input needs the clip's sound on — drop --no-audio (the lips follow the vocal the "
                        "model sings; with the sound off there is none)")
        if re.search(MUSIC_NEG, t) or re.search(r"\bstays? silent\b|\bno (vocals?|lyrics|songs?)\b|\bno (audio|sound)\b(?! effects)", t):
            errs.append("a song on the input, yet the text says no music / no song / no singing / silent speakers — the "
                        "lips follow the model's own vocal, so 'do not sing' gives a closed mouth; drop those words")
        if not re.search(r"\baudio 1\b", t):
            errs.append("a song on the input: name it Audio 1 in the text — 'Audio references Audio 1 throughout. The lead "
                        "singer lip-syncs while singing Audio 1' (vendor example: «All subjects lip-sync while singing»)")
        if not re.search(r'"[^"]{12,}"|“[^”]{12,}”', text):
            errs.append('write the sung words verbatim in double quotes ("…nothing added and nothing skipped") — with the '
                        'words the singer sang both lines through in a paid take; without them he stopped after '
                        '2.3 s')
        if not re.search(r"keeps singing|never stops singing|sings .{0,40}from the first frame to the last|"
                         r"from the first frame to the last frame .{0,60}\bsings\b", t):
            errs.append("say that he keeps singing from the first frame to the last frame — the model's own vocal drives the "
                        "lips, and a mouth closed while our song sings cannot be fixed at assembly")
        if any(re.search(r"\bsmil|\bglanc|turns? (his|her) head|looks? (away|down|aside)", x) for x in singer_sentences(t)):
            warns.append("a smile, glance or head turn in a sung segment stopped the singing (a paid take: 'a "
                         "small warm smile between two words' — closed mouth from 2.3 s); keep them for the song's pauses "
                         "or drop them")
        if s["people"] > 1 and not re.search(r"mouth closed|lips (rest|stay|together)|does not sing|do not sing", t):
            warns.append("several people and a song on the input: the vendor's example makes all subjects sing — say who "
                         "keeps the mouth closed and what they keep doing instead ('the drummer keeps playing from the "
                         "first frame to the last, both sticks rising above his shoulders, his mouth closed; he does not "
                         "sing'): a closed mouth alone leaves him sitting like a picture")
    # How the model reads words: warnings, the cold reviewer decides.
    if re.search(SIDE_OWN, t) and re.search(SIDE_FRAME, t):
        warns.append(f"sides in two systems — the person's own ('{re.search(SIDE_OWN, t).group()}') and the frame's "
                     f"('{re.search(SIDE_FRAME, t).group()}'): two paid takes drew a mirrored room. Use one system "
                     "— place people relative to things in the scene ('at the foot of the post', 'her free hand'); the "
                     "vendor: «Do not rely only on screen-left or screen-right» (references/prompting.md, «Frame and place»)")
    if re.search(RELATIVE, t):
        warns.append(f"'{re.search(RELATIVE, t).group()}' — the model does not compute ages or proportions ('25 years "
                     "younger' gave a son of ~25; the bow 'as wide as half the house' came out a third). Give each person "
                     "an age and visible signs of it; a size by a known object ('the size of a coffee mug')")
    # The frame the vendor's way (references/prompting.md, «Frame and place»): a shot size by its word, no shares of the
    # frame. A paid take: «head to toe in the upper half of the frame» + «the lower half of the frame is the
    # lawn» — the camera came close anyway and the man got a second pair of legs.
    if re.search(FRAME_SHARE, t):
        warns.append(f"'{re.search(FRAME_SHARE, t).group()}' — the model does not lay out shares of the frame (a paid take: "
                     "'upper half' + 'lower half is the lawn' gave a second pair of legs). Name the shot size ('wide shot', "
                     "'medium shot') and place people relative to things (references/prompting.md, «Frame and place»)")
    if not re.search(SHOT_SIZE, t):
        warns.append("no shot size — the vendor names it in the camera line: «shot size (extreme wide shot/wide shot/"
                     "medium shot/medium close-up/close-up)» (references/prompting.md, «Frame and place»). With Video 1 "
                     "or a rare task's picture (animate.md) the frame comes from the input: ignore this")
    words = len(text.split())
    if words > VENDOR_WORDS:
        warns.append(f"{words} words — past the vendor's recommended length: «Recommended prompt length: no more than "
                     f"500 Chinese characters or {VENDOR_WORDS:,} English words. Lengthy text will lead to scattered "
                     "information, and the model may ignore details» (references/vendor.md, API): look for a repeated "
                     "fact, the frame laid out in words or an extra negation")
    return errs, warns


def style_errors(text, style):
    if style != "phone":
        return []
    t = text.lower()
    return [f"phone look: {why}" for rx, why in PHONE_MUST_NOT if re.search(rx, t)]


FIRST_FRAME = "Use Image 1 as the first frame."


def template_errors(text, s, style):
    """The reel take's template (references/prompting.md, «Vendor template»): a line left out is found here, for free, not
    by a paid reviewer round. Only the main road — a phone-look take that starts from the first frame; the rare tasks
    keep their own frame by their own files. → (errors, warnings)."""
    if style != "phone" or s.get("sings"):
        return [], []
    if s.get("motion"):                      # the draft holds the frame: the template's lines without «At the start»
        return motion_template_errors(text, s), []
    if FIRST_FRAME not in text:
        if re.search(r"\bImage 1\b[^.\n]*\b(?:is|as) the first frame\b|\b(?:first frame is|start(?:s)? from) Image 1\b",
                     text, re.I):
            return [f"template: the first frame's role is written another way — write «{FIRST_FRAME}» word for word, a "
                    "sentence of its own, then «At the start: …»"], []
        if s["people"] and not re.search(r"\b(Image|Video) \d\b", text):
            return [], ["people in frame and no first frame — a reel take with people starts from the user's photo of "
                        f"the scene: «{FIRST_FRAME}», then «At the start: …» (references/prompting.md, «Frame and place»)"]
        return [], []
    errs, rows = [], [x.strip() for x in text.splitlines() if x.strip()]
    if not re.search(r"(?m)^At the start: \S", text[text.index(FIRST_FRAME):]):
        errs.append(f"template: no «At the start: …» line after «{FIRST_FRAME}» — who is where on the picture, each by a "
                    "thing that does not move")
    if s["generate_audio"] and not rows[0].startswith("Audio:"):
        errs.append("template: the sound is on and the first line is not «Audio: only …. No music, …» — the vendor repeats "
                    "the audio constraint at the beginning and the end")
    if "No subtitles" not in rows[-1]:
        errs.append("template: the last line does not end with «No subtitles.»")
    if not s["generate_audio"] and "No audio." not in rows[-1]:
        errs.append("template: the sound is off and the last line has no «No audio.»")
    if s["people"] > 1:
        whole = len(re.findall(r"(?m)^[A-Z][\w' -]{0,30}, the whole take\b", text))
        if whole < s["people"] - 1:
            errs.append(f"template: {s['people']} people and {whole} «<Name>, the whole take: …» line(s) — everyone but the "
                        "hero has one: what their hands do with a thing")
        if not re.search(r"\bKeep [^.\n]*\bstable\b", text) or "Do not swap" not in text:
            errs.append("template: several people and no «Keep … positions … stable. Do not swap … positions.»")
    return errs, []


def motion_template_errors(text, s):
    """The reel template's lines a take by the draft keeps (references/prompting.md, «By the 3D draft»): the sound
    first and last, «No subtitles», and with several people their seats kept."""
    errs, rows = [], [x.strip() for x in text.splitlines() if x.strip()]
    if s["generate_audio"] and not rows[0].startswith("Audio:"):
        errs.append("template: the sound is on and the first line is not «Audio: only …. No music, …»")
    if "No subtitles" not in rows[-1]:
        errs.append("template: the last line does not end with «No subtitles.»")
    if not s["generate_audio"] and "No audio." not in rows[-1]:
        errs.append("template: the sound is off and the last line has no «No audio.»")
    if s["people"] > 1 and ("Do not swap" not in text or not re.search(r"\bKeep\b", text)):
        errs.append("template: several people and no «Keep <who> in <place> … Do not swap their positions.»")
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


# A segment runs from its time label (TIME_LABEL) to the next label, a blank line or a "Word:" line (Camera:, Look: …).
SECTION_LINE = re.compile(r"^\s*[A-Z][A-Za-z ]{0,30}:")


def segments(text):
    """→ [segment text], each from its time label to the next label, blank line or 'Word:' line."""
    out, cur = [], None
    for line in text.splitlines():
        if TIME_LABEL.match(line):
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


# A call in the scene (references/prompting.md, «People and faces»; a pilot take: Mom on a video call with Grandma, her
# phone screen showed she was filming the TV, the boy grabbed the phone and talked into it — it looked unnatural, so no
# phones in scenes). Only the call is checked here: in the phone look the phone is the camera
# and prompts name it in dozens of ways («nearest the phone», «their backs to the phone»), so a phone in someone's hands
# is a question for the cold review (SKILL.md, step 4), not for a pattern — two pattern designs failed a cold review
# both ways. Any call word is an error, negated or not: the skill's negation names no call («There are no phones,
# tablets or remotes in frame»), and a negation window let «on a video call with Grandma, not looking at him» through.
CALL = re.compile(r"\bvideo[- ]?(call|chat)\w*|\bface ?tim\w*|\b(zoom|phone|facetime) call\w*|\bon a call\b|"
                  r"\bspeakerphone\b|\b(talks?|talking|speaks?|speaking|chats?|chatting) (to [\w'’]+ )?on the phone\b",
                  re.I)


def call_errors(text):
    """A video or phone call named in the prompt (CALL). → errors."""
    m = CALL.search(text)
    if not m:
        return []
    return [f"a call in the scene ('{m.group(0)}'): a video or phone call is not a story device — it looks staged (a "
            "pilot take). Whoever should see the moment is in the room or not in the scene; nobody in frame holds, shows or "
            "talks into a phone or tablet. Do not name the call even to deny it: write what people in the room do "
            "(references/prompting.md, «People and faces»)"]


# Asks the models do not perform (references/motion.md, each row a paid take). One scene shot on two video models:
# «bobs his head a little» and «bites her lower lip» were not played, the old man sat with one
# face for 7.5 s, and «the screen lights her thumb» lit the phone's back. One list for `sv lint` and
# creative-director's `previz.py check` (the shots' events): plain English in, words inside a spoken line do not count.
SAID = re.compile(r"\{[^{}]*\}|\"[^\"\n]*\"|“[^”\n]*”|«[^»\n]*»")   # spoken lines; «…» — sung lines in a shot's event
# Exact phrases only, each from a paid take (references/motion.md): three code-review rounds showed that every looser
# pattern — a verb, forty characters, a word of music — caught a Bob, a beat-up truck, a music box or a step along the
# fence, and every patch let a real ask through. What this list misses the cold reviewer reads; it never refuses plain
# English. A sentence with a dance is left alone: a dance is a job of the whole body.
_PART = r"( (his|her|their) (head|heads|foot|feet|fingers|hands?|shoulders))?"
RHYTHM = re.compile(
    rf"\b(nod|sway|tap|clap|snap|drum)(s|ping|ming|ding|bing|ing)?{_PART} along\b(?! (the|a|an|its|his|her|their)\b)|"
    rf"\b(nod|sway|tap|clap|snap|drum|(?-i:bob|[Bb]obs|[Bb]obbing))(s|ping|ming|ding|ing)?{_PART}( a little| gently| slowly)? "
    r"(to|with) (the|a) (beat|music|song|rhythm|tune)\b(?![- ]up| (box|stand|sheet))|"
    r"\b(to|on) (the|a|every) beat\b(?![- ]up)|\bin time (with|to) the (music|beat|song|rhythm|tune)\b|"
    r"\b(?-i:bob|[Bb]obs|[Bb]obbing) (his|her|their) heads?\b|\bhead[- ]bob\w*|\bnod(s|ding)? in time\b|"
    r"\b(keeps?|kept|starts?|started) nodding\b|\bnodding (along|gently|slowly|in time|(his|her|their) heads?)\b", re.I)
DANCE = re.compile(r"\bdanc\w*", re.I)
BITTEN_LIP = re.compile(r"\bbit(e|es|ing)( down)?( on)? (his|her|their) (lower |bottom |upper )?lips?\b", re.I)
_DEVICE = r"(phone|smartphone|iphone|cell ?phone|tablet|ipad)"
DEVICE_SCREEN = re.compile(rf"\b{_DEVICE}(['’]s)? screen\b(?! (door|porch|window))|\bscreen of (the|his|her|their) {_DEVICE}\b", re.I)
A_SCREEN = re.compile(r"\b(taps?|tapping|presses|pressing|touch(es|ing)?) (on )?(its|the|his|her|their) screen\b(?! (door|porch|window))|"
                      r"\b(its|the|his|her|their) screen (lights|glows|shows|displays)\b", re.I)
BIG_SCREEN = re.compile(r"\b(tv|television|laptop|monitor|projector|cinema|cartoon)\b", re.I)   # their own roads


def unperformable(text):
    """Asks the video models leave unplayed, named in a prompt or in a shot's event → errors, each with its swap. The
    rule's home is seedance-video's references/motion.md; creative-director's previz.py calls it too."""
    plain = re.sub(r"\s+", " ", SAID.sub(" ", text))
    said = re.split(r"(?<=[.!?]) ", plain)
    errs = []
    m = next((m for s in said if not DANCE.search(s) for m in [RHYTHM.search(s)] if m), None)
    if m:
        errs.append(f"'{m.group(0)}' — a move in time with the music is not played: the person stands like a picture "
                    "(seedance-video references/motion.md: nods and sways — a man stood still 0–17 s; the same in a "
                    "scene shot on two models). Give a calm job of the whole hand with a thing — steers, stirs the coffee, strokes the dog — "
                    "and one change when the line is sung («he nods once», «his eyebrows go up»), not a move on its beat")
    m = next((m for s in said for m in [BITTEN_LIP.search(s)] if m), None)
    if m:
        errs.append(f"'{m.group(0)}' — a bitten lip is not played (one scene, two models). Show the feeling by a "
                    "plain cue or a move with a thing: «presses her lips together», lifts the cup to her mouth "
                    "(seedance-video references/prompting.md, «People and faces»)")
    big = False                                   # a TV named earlier owns «its screen» in the sentences that follow
    for s in said:
        big = big or bool(BIG_SCREEN.search(s))
        m = DEVICE_SCREEN.search(s) or (A_SCREEN.search(s) if not big or re.search(rf"\b{_DEVICE}\b", s, re.I) else None)
        if m:
            errs.append(f"'{m.group(0)}' — a phone's screen is not a thing of the picture: the model draws screens and "
                        "letters its own way («the screen lights her thumb» lit the phone's back in a paid take). The "
                        "phone is held with its back to the camera and a touch is fine («presses her thumb on the phone»); "
                        "a player on a screen is drawn at the edit (seedance-video references/prompting.md, «Objects»)")
            break
    return errs


# A thing that must not be there, named: the model draws every noun it reads (references/prompting.md, «How the model
# reads text»). A paid take: «one hand grabs an invisible cord … yanks it up» — from 25.3 s the man held a real
# thin stick down to the floor that came from nowhere.
IMAGINARY = re.compile(r"\binvisible\b(?! to)|\bunseen (?!(behind|by|off|for|until|throughout|the|from|in|to|at|on)\b)\w+|\b(imaginary|make-believe|that is(n['’]t| not) there|"
                       r"(nobody|no one) can see|pantomim\w*|mim(e|es|ed|ing)|pretend(s|ed|ing)?|"
                       r"air[- ](guitars?|drums?|piano|violin|keyboard)|"
                       r"as (if|though) (\w+ ){0,3}(holding|pulling|gripping|pushing|playing|starting|steering))\b", re.I)


def imaginary_errors(text):
    m = IMAGINARY.search(text)
    if not m:
        return []
    return [f"'{m.group(0)}' — the model draws what is named: «an invisible cord» came out as a real stick in a paid "
            "take. Describe only the body and the empty hands («his empty fist yanks up past his shoulder») and do not "
            "name the object at all (references/prompting.md, «How the model reads text»)"]


# Lips without a voice. In a take with its sound off the song or a line is laid on at assembly, so anyone who sings or
# talks in frame moves the lips with no voice of theirs (a paid take: the man «sang along» on a silent take under a
# woman's vocal — it read as singing along with no voice heard). Silent mouthing is the same defect
# with the sound on (prompts like «his lips moving silently as if mouthing words to himself»). Laughing is not
# talking. A singer on our song (--audio-file) is the one who sings — references/singer.md.
SINGING = re.compile(r"\b(sings?|singing|sang|sings along|(hums?|humming) (along|the (tune|song|chorus|melody|words))|"
                     r"raps along|rapping along|(raps?|rapped|rapping) (the|a|his|her|their) (chorus|verse|lyrics|words|song|lines?)|"
                     r"belts out|belting|chants?|chanting)\b", re.I)      # «a fridge hums», «raps his knuckles» are no singing
VOICE = re.compile(r"\b(says|said|saying|asks?|asking|repl(y|ies|ying)|shouts?|shouting|"
                   r"yells?|yelling|whispers?|whispering|calls? (out|in|over|to)|calling (out|in|over|to)|talks?|talking|"
                   r"speaks?|speaking|chats?|chatting|exclaims?|mutters?|murmurs?|mumbles?|mumbling|hollers?|"
                   r"hollering|calls \w+ (over|in))\b", re.I)
MOUTHING = re.compile(r"\b(mouths|mouthing|mouthed|lip-?sync\w*|lips? mov\w* (silently|without a sound|along|with the)|"
                      r"silently (sings?|says|talks?|speaks?)|as if (singing|talking|speaking))\b", re.I)
NOUN_BEFORE = re.compile(r"(\b(their|his|her|its|our|the|both|two|with|over|closed|open)|['’]s?)\s+$", re.I)  # «their mouths»
MOUTHS_NOUN = re.compile(r"\s+(fall|falls|drop|drops|open|opens|hang|hangs|stay|stays|are|closed|wide)\b", re.I)
# Service lines of the skill's own skeleton (references/prompting.md, «Vendor template»): the music negation chain that
# starts with «no music» and the vendor's «只用眼神和表情回应» line — they deny voice, they do not give one. A bare «no
# singing» elsewhere is a person's singing named to deny it, the same defect as «Nobody sings» (found in a review).
_MUSIC_ITEM = (r"(background )?(music|score|songs?|soundtrack|melody|humming|singing)\b"
               r"(?=\s*([,.;:!?]|$|(or|and|nor)\b))")    # the word ends its phrase: «no singing along» is singing
SERVICE_LINES = re.compile(rf"\bno music\b(\s*,?\s*((or|and|nor)\s+)?no\s+{_MUSIC_ITEM}|\s*,?\s+(or|nor)\s+{_MUSIC_ITEM})*|"
                           r"whoever is not acting answers with eyes and face", re.I)   # «and singing» is singing


def _voice_words(rx, text):
    """Every singing or speaking word, negated or not — like the call rule: a negation does not unsay a word for the
    model, and three rounds of negation patterns kept missing new wordings (a code review). The skeleton's service lines
    (SERVICE_LINES: the chain from «no music», «whoever is not acting…») and «their mouths» are no person singing."""
    plain = re.sub(SERVICE_LINES, " ", text)
    return [m.group(0) for m in rx.finditer(plain)
            if not (m.group(0).lower() == "mouths" and (NOUN_BEFORE.search(plain[:m.start()])
                                                       or MOUTHS_NOUN.match(plain[m.end():])))]


def silent_lips_errors(text, s):
    if s.get("sings"):
        return []
    # singing is never ours in a reel take (the song is laid on at assembly); speech is ours only with the sound on
    hits = _voice_words(MOUTHING, text) + _voice_words(SINGING, text) + ([] if s.get("generate_audio") else
                                                                         _voice_words(VOICE, text))
    if not hits:
        return []
    return [f"lips without a voice ({', '.join(sorted(set(h.lower() for h in hits)))}): "
            + ("the sound is off, so whoever sings or talks in frame moves the lips with no voice of theirs — the song "
               "and any line are laid on at assembly. " if not s.get("generate_audio") else "")
            + "Silent mouthing reads as a yawn or confusion (a paid take). Do not name singing or talking even to "
            "deny it: say what the mouth does («his lips together in a grin», «laughing»). People listen, react, dance "
            "and laugh with the mouth closed or in a laugh; a spoken line needs --audio and its own {…} "
            "(references/prompting.md, «Sound and lines»)"]


def object_errors(text, objects):
    """Things the project wants in every take (`--object flag`): named in the prompt and not only to deny it."""
    out = []
    for o in objects or []:
        hits = [m for m in re.finditer(rf"\b{re.escape(o)}(s|es)?\b", text, re.I)]
        if not any(not re.search(r"\bno (\w+ ){0,2}$", text[max(0, m.start() - 30):m.start()], re.I) for m in hits):
            out.append(f"no '{o}' in the prompt — the project wants it seen in the reel, in the background (SKILL.md, "
                       "«Reel rules»): name it with its place, on a wall or a shelf behind the people")
    return out


# Shots inside one take, the vendor's way: «Use timestamps or "Shot N" to divide the video into segments» and «For
# transition shots, clearly specify both the trigger point and the transition method» (prompt guide, «Detailed Plot
# Description», «Camera language»): «Shot 1 | 0-3 seconds: …», «Cut to shot 2 | 3-7 seconds, as …: …». A reel is several
# shots (the project's decision); one continuous shot is the rare mode, --shots 1. --shots is the scenario's count
# (`shots` in handoff-cd.json), and the judge counts the cuts against it.
SHOT_LABEL = re.compile(r"^\s*[-•]?\s*(?:cut to )?shot (\d+)\b", re.M | re.I)
ONE_SHOT = re.compile(r"\bone continuous (shot|take)\b|\bnever cuts\b|\blong take\b|\bone-shot\b|\bwithout (a )?cuts?\b", re.I)


def shots_errors(text, s):
    """The prompt has as many shots as --shots says, and a take of several shots does not also call itself one shot
    (vendor: «Avoid inconsistencies in the prompt»). → errors."""
    n, found = s["shots"], len(set(SHOT_LABEL.findall(text)))
    if n > 1 and found != n:
        return [f"--shots {n} and {found} shot label(s) — write each shot on its own line, «Shot 1 | 0-3 seconds: …», "
                "«Cut to shot 2 | 3-7 seconds, as <the event>: …», as many as the scenario's shots "
                "(references/prompting.md, «Shots»)"]
    if n > 1 and ONE_SHOT.search(text):
        return [f"--shots {n}, yet the text says '{ONE_SHOT.search(text).group()}' — a take of several shots cuts; drop "
                "the words or shoot the rare one-shot mode with --shots 1 --rare one-shot"]
    if n == 1 and (found > 1 or re.search(r"\bcut to\b", text, re.I)):
        return [f"--shots 1, yet the text cuts ({found} shot labels) — give the scenario's count of shots, --shots {max(found, 2)}"]
    return []


def length_errors(text, s):
    """The last stage ends at the take's length: a forgotten --duration bills the default length for a longer prompt
    (found in a code review; vendor: «Pay attention to timeline continuity and avoid gaps»)."""
    ends = [float(m.group(2)) for m in (TIME_LABEL.match(x) for x in segments(text)) if m]
    if ends and abs(max(ends) - s["duration"]) > 0.01:
        return [f"--duration {s['duration']}, yet the last stage ends at {max(ends):g} s — give the take's length "
                "(`take_seconds` of handoff-cd.json), or end the stages there"]
    return []


def opening_errors(text, s, end):
    """The opening line (the project's choice: a person speaks in the first 3 seconds): its {…} is in the stage that
    starts at 0 s, the take keeps its own sound, and it ends by `opening.end` of handoff-cd.json, at most 3.5 s."""
    first = next((x for x in segments(text) if float(TIME_LABEL.match(x).group(1)) == 0), "")
    if end is None:
        # a {…} from 0 s in a take with its own voice is the opening line: without --opening the job keeps no
        # opening, and the take cannot go to the edit (found in a code review). A cartoon or a singer with the song on
        # the input speaks on its own terms (references/cartoon.md, singer.md); a 3D cartoon reel in 9:16 is a reel.
        if "{" in first and s["generate_audio"] and not s.get("sings") and s.get("aspect") != "16:9":
            return ["a line {…} in the stage from 0 s is the opening line — give --opening <second it ends> "
                    "(`opening.end` of handoff-cd.json, at most 3.5; 0 — the reel opens with the song)"]
        return []
    if end == 0:                                  # the song opens the reel: nobody speaks in the first stage
        return ([] if "{" not in first else
                ["--opening 0 and a line {…} in the stage from 0 s: a line said in the first stage is the opening line — "
                 "give --opening <second it ends>, or start the hero's line in a later stage"])
    errs = []
    if not 0 < end <= 3.5:
        errs.append(f"--opening {end:g}: the opening line ends by 3.5 s (`opening.end` of handoff-cd.json)")
    if not s["generate_audio"]:
        errs.append("--opening: the opening line is the take's own voice — it needs --audio")
    if "{" not in first:
        errs.append("--opening: the stage that starts at 0 s has no line {…} — the opening line is said from the first "
                    "frame, in shot 1 (references/prompting.md, «Sound and lines»)")
    return errs


def main_take_errors(s, a):
    """Without --rare the prompt is the reel's main take: its own voice, the opening line (or the song first)
    and several shots. A rare road names itself (--rare cartoon, continuation, singer…), so a forgotten flag costs a
    free lint error, not a paid take the edit refuses."""
    if getattr(a, "rare", None):
        return []
    why = " — the reel's main take (SKILL.md, step 3); a rare road says so with --rare <its file in references/>"
    errs = []
    if not s["generate_audio"]:
        errs.append("no --audio: the main take keeps its own sound — the opening line, the hero's line, the room" + why)
    elif getattr(a, "opening", None) is None:
        errs.append("no --opening: the main take opens with a spoken line — give `opening.end` of handoff-cd.json — or "
                    "with the song: --opening 0 (the start is the project profile's choice)" + why)
    if s["shots"] < 2:
        errs.append(f"--shots {s['shots']}: the main take is several shots, the count of `shots` in handoff-cd.json" + why)
    return errs


def line_errors(text, s, a):
    """The hero's line, --line A-B (seconds the voice sounds) — the same check in `lint`, `add-job` and `sv run`.
    A main take says as many lines {…} as the scenario has: the opening and, with --line, the hero's line."""
    line, errs = getattr(a, "line", None), []
    if line:
        if not s["generate_audio"] or not lines_of(text):
            return ["--line: a spoken line needs the take's own sound (--audio) and the line itself as {…} in the prompt"]
        if len(line) != 1:
            return ["--line: one span — the hero's one line, e.g. 17-19.5"]
        (f, t), = line
        if t > s["duration"] + 1e-9 or t - f > 4 + 1e-9:
            errs.append(f"--line {f:g}-{t:g}: inside the {s['duration']} s take and at most 4 s — the seconds the voice "
                        "sounds, not the whole stage (4 s is our own limit: the edit lays the song's pause around them)")
        seg = [(float(m.group(1)), float(m.group(2))) for m in (TIME_LABEL.match(x) for x in segments(text)
                                                                if "{" in x) if m]
        if seg and not any(a0 - 1 <= f and t <= b0 + 1 for a0, b0 in seg):
            errs.append(f"--line {f:g}-{t:g}: not in the segment that holds the {{…}} "
                        f"({', '.join(f'{x:g}-{y:g} s' for x, y in seg)})")
        if getattr(a, "opening", None) and f < a.opening:
            errs.append(f"--line {f:g}-{t:g}: starts before the opening line ends ({a.opening:g} s) — the hero's line "
                        "sits in a pause of the song, which enters after the opening")
    if not getattr(a, "rare", None) and s["generate_audio"] and getattr(a, "opening", None) is not None:
        want, said = bool(a.opening) + bool(line), len(lines_of(text))
        if said != want:
            names = " and ".join(["the opening line"] * bool(a.opening) + ["the hero’s line, --line"] * bool(line))
            errs.append(f"{said} spoken line(s) {{…}}, the scenario has {want}{f' ({names})' if names else ''} — a "
                        "hero's line in a pause of the song needs --line <its seconds> (`line` of handoff-cd.json); "
                        "no other lines")
    return errs


def check(text, path, root, prof, story, a):
    s = settings(prof, story, a)
    errs, warns = vendor_errors(text, s, prof)
    errs += main_take_errors(s, a)
    errs += line_errors(text, s, a)
    errs += shots_errors(text, s)
    errs += length_errors(text, s)
    errs += opening_errors(text, s, getattr(a, "opening", None))
    errs += call_errors(text)
    if not s.get("sings"):   # a singer's band plays to the song on the input (references/singer.md): its own road
        errs += unperformable(text)
    errs += imaginary_errors(text)
    errs += silent_lips_errors(text, s)
    errs += object_errors(text, getattr(a, "object", None))
    if s["motion"]:
        errs += motion_errors(text, s, len(getattr(a, "ref", None) or []))
        errs += draft_errors(text, os.path.abspath(os.path.expanduser(a.motion)))
    style = story.get("style", prof.get("style"))
    errs += style_errors(text, style)
    te, tw = template_errors(text, s, style)
    errs, warns = errs + te, warns + tw
    if root:
        errs += project_errors(root, story, path)
    return errs, warns, s


# ---------------------------------------------------------------- workspace, money, generator

OR_API = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "bytedance/seedance-2.5"
HOME = os.path.expanduser(os.environ.get("SV_HOME", "~/.claude/seedance-video"))   # ledger + config, all projects
MARGIN = 1.25                        # reservation = list price × MARGIN
POLL_S, POLL_MAX_S = 30, 20 * 60
WAIT_MIN = 20                         # the longest take ran 14, on top of the POST's 3, and a bill shows only once a job ends
CLOSE_ATTEMPT = (f"{WAIT_MIN} min after the start the user reads openrouter.ai/activity: `sv checked {{job}} {{n}} --charged "
                 "<usd>`, 0 if nothing was charged; the reservation stays until then")
# Answers to POST /videos that mean no job exists, so nothing can be billed: the 4xx of bytedance/seedance-2.5/llms.txt plus
# 413 from the OpenAPI schema of POST /videos. A 5xx proves nothing: Cloudflare answers with the same codes in front of
# OpenRouter, and the schema calls a 500 «Unexpected server error». A wrongly closed attempt costs a second take, a wrongly
# open one costs a look at Activity, so 5xx and a cut connection stay open until `sv checked`.
NOT_CREATED = (400, 401, 402, 403, 404, 413, 429)
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def git_root(path):
    r = subprocess.run(["git", "-C", path, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def workspace(a):
    """→ dict(root, prof, jobs_file, outputs). The profile is optional: without it jobs and clips live outside git."""
    project = getattr(a, "project", None)
    root, prof = find_profile(project)
    base = root or (os.path.abspath(os.path.expanduser(project)) if project else None) or git_root(os.getcwd()) \
        or os.getcwd()
    name = prof.get("project") or os.path.basename(base.rstrip("/"))
    outputs = os.path.expanduser(prof.get("outputs") or f"~/Movies/seedance/{name}")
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
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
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
    die(f"{name} is not set. Looked in: environment, {', '.join(files)}. The user puts the key there, or points "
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
        # only a refused POST: a 402 on a later call comes after an accepted job, and a rerun there is a second payment
        hint = (f" — the POST was refused, no job exists. Read `reason` in the reply: in_flight_budget_exhausted passes after "
                f"Retry-After ({e.headers.get('Retry-After') if e.headers else None} s), openrouter_key_limit is the key's own "
                "limit, otherwise the user tops up. Such a refusal has charged nothing (vendor.md, «OpenRouter: "
                "request, errors, money»)"
                if e.code == 402 and method == "POST" else "")
        die(f"{method} /{path}: HTTP {e.code} {e.read()[:600].decode(errors='replace')}{hint}")


def model_info(model):
    data = json.loads(http("GET", "videos/models", timeout=60))
    ms = {m["id"]: m for m in data.get("data", data)}
    return ms.get(model) or die(f"OpenRouter has no video model {model!r}; it has: {', '.join(sorted(ms))}")


def tier_of(w, h):
    """The resolution tier of a size (480p ≈ 0.4 Mpx, 720p ≈ 0.9 Mpx)."""
    return "480p" if w * h < 600_000 else "720p" if w * h < 1_500_000 else "1080p"


def size_of(m, resolution, aspect):
    """The output size OpenRouter lists for this resolution tier and aspect ratio (480p ≈ 0.4 Mpx, 720p ≈ 0.9 Mpx)."""
    aw, ah = (int(x) for x in aspect.split(":"))
    best = None
    for sz in m.get("supported_sizes", []):
        w, h = (int(x) for x in sz.split("x"))
        if tier_of(w, h) == resolution:
            err = abs(w / h - aw / ah)
            if best is None or err < best[0]:
                best = (err, w, h)
    return (best[1], best[2]) if best else die(f"{m['id']}: no size for {resolution} {aspect}")


def billed_seconds(input_s, duration):
    """With a video on the input the vendor bills input + output seconds, but never below its minimum-token table: that
    is ⌈5/3 × output⌉ in every row of the 480p table (4-30 s, all ratios) and in BytePlus's 720p example
    (5 s out = 9 s, $1.244). Below ⌈2/3 × output⌉ s of input a shorter input saves nothing."""
    return max(input_s + duration, math.ceil(duration * 5 / 3))


def list_price(m, resolution, aspect, duration, input_s=0):
    """Seedance bills tokens: width × height × seconds × 24 / 1024 (vendor formula), × the per-token price. With a video
    on the input: billed_seconds() at the lower with-video price (Volcengine 模型价格; matched real continuation
    bills to the cent: 8 s on 8 s = $0.983808)."""
    w, h = size_of(m, resolution, aspect)
    if input_s:
        per = float(m["pricing_skus"].get("video_tokens_with_video_input") or
                    die(f"{m['id']}: no with-video price in the catalogue"))
        return w * h * billed_seconds(input_s, duration) * 24 / 1024 * per
    per = float(m["pricing_skus"]["video_tokens"])
    return w * h * duration * 24 / 1024 * per


def job_price(m, p, job):
    """List price of a built request; a continuation or a take by the draft is priced on the input clip's ratio and
    length (the input video is billed too)."""
    ext = job.get("extend") or job.get("motion") or {}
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


# Continuation with the previous take as Video 1 — tested through OpenRouter on Seedance 2.5 (a cartoon film: four
# continuation takes billed at the with-video rate, seams accepted by the user). Vendor
# rules (Volcengine «视频延长»): faces are trusted only in the model's own untouched output, so the file goes in byte for
# byte (a trimmed copy lost its C2PA manifest and was refused as «may contain real person»); the output ratio follows
# the input video («ratio 必须为 adaptive»), so the request has no aspect_ratio; OpenRouter takes HTTPS links only.
EXTEND_OPENING = "Continue Video 1 after its last frame"
EDIT_WORDS = (r"\b(replace[sd]?|instead of|edit(s|ed)?|remove[sd]? .{0,40}from the (shot|frame|video)|"
              r"(add|insert|delete|modify|change)\w* .{0,40}video 1)\b")
VIDEO_MAX_BYTES = 200 * 1024 * 1024  # vendor: «单个视频不超过 200 MB»


def probe(clip):
    """→ (seconds, width, height) of a clip by ffprobe."""
    if not shutil.which("ffprobe"):
        die("a video input needs ffprobe (ffmpeg)")
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-show_entries", "format=duration", "-of", "json", clip], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        st = d["streams"][0]
        return float(d["format"]["duration"]), int(st["width"]), int(st["height"])
    except (ValueError, KeyError, IndexError):
        die(f"{clip}: ffprobe cannot read it")


def probe_seconds(path):
    """→ seconds of an audio (or any media) file by ffprobe."""
    if not shutil.which("ffprobe"):
        die("--audio-file needs ffprobe (ffmpeg)")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        die(f"{path}: ffprobe cannot read it")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


PHOTO_INDEX = "photos.jsonl"   # in HOME: every Seedream photo photo.py saved, keyed by the sha256 of its bytes
TRUST_DAYS = 30                # vendor U6: own outputs with a face, «近 30 天内», counted from generation


def photo_index():
    """{sha256: record} of every Seedream photo saved on this machine. The bytes are the photo's identity: a copy, a
    link or a moved project folder is the same photo; a path proves nothing (two code-review rounds got around a
    path-based guard). Broken → stop: a lost line could let an insert or an old face through."""
    path, rows = os.path.join(HOME, PHOTO_INDEX), {}
    if not os.path.exists(path):
        return rows
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
            if datetime.fromisoformat(r["created"]).tzinfo is None:
                raise ValueError("created without a time zone")
            if not (isinstance(r["sha256"], str) and isinstance(r["face"], bool) and isinstance(r["insert"], bool)):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            die(f"photo index {path}, line {i} is broken — fix it by hand before a picture goes to Seedance")
        rows[r["sha256"]] = r
    return rows


def index_photo(meta):
    """Add a saved Seedream photo to the index (photo.py run, after the file is written as it came)."""
    os.makedirs(HOME, exist_ok=True)
    with open(os.path.join(HOME, PHOTO_INDEX), "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        _append(f, {k: meta[k] for k in ("sha256", "kind", "face", "insert", "created", "file")})


def photo_of(path):
    """→ (the Seedream record this picture is, whether its bytes changed) or (None, False) for any other picture.
    By its bytes first; else by the record photo.py left beside the real file (`<n>.json`): bytes that differ from
    that record are a re-saved photo. A changed photo copied somewhere else is unknown here — Seedance itself refuses
    an untrusted face at the input, for free."""
    sha = sha256_file(path)
    known = photo_index().get(sha)
    if known:
        return known, False
    try:
        meta = json.load(open(os.path.splitext(os.path.realpath(path))[0] + ".json", encoding="utf-8"))
    except (OSError, ValueError):
        return None, False
    if not isinstance(meta, dict) or meta.get("photo") != "seedream" or not meta.get("sha256"):
        return None, False
    return meta, meta["sha256"] != sha


def face_untrusted(meta, now=None):
    """Why Seedance no longer trusts this Seedream face by its age, or None. Strictly 30 × 24 h from the vendor's
    `created`."""
    age = (now or datetime.now(timezone.utc)) - datetime.fromisoformat(meta["created"])
    if age > timedelta(days=TRUST_DAYS):
        return (f"made {age.days} days ago: Seedance trusts a Seedream face for {TRUST_DAYS} days from generation — "
                "a new face photo from text, shown to the user first")
    return None


def seedance_input_error(path, now=None):
    """Why this picture must not go to Seedance, or None. Only our own Seedream photos are judged: an insert never, a
    face only untouched and within 30 days (references/seedream-photos.md, «Seedance trust»)."""
    meta, changed = photo_of(path)
    if meta is None:
        return None
    if meta.get("insert"):
        return f"{path} is a still insert for the edit (photo.py --kind insert) — it is never a Seedance input"
    if not meta.get("face"):
        return None
    if changed:
        return (f"{path} is a Seedream face photo whose bytes changed (re-saved, cropped or edited) — Seedance trusts "
                "only the file as it came; use the original")
    why = face_untrusted(meta, now)
    return f"{path}: {why}" if why else None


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


def https_only(flag, url):
    if not url.startswith("https://"):
        die(f"{flag}: OpenRouter takes HTTPS links only («Only HTTPS URLs are allowed»)")


def same_file(path, url):
    """→ (sha256 of the file, sha256 of what the link serves or None if unreadable now); a different file is refused."""
    sha, served = sha256_file(path), sha256_url(url)
    if served is not None and served != sha:
        die(f"{url} serves another file than {path} (sha256 differs) — upload exactly that file")
    return sha, served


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
        die(f"{ext['url']} serves another file than {clip} (sha256 differs) — a wrong video would be billed and used; "
            "upload exactly that file")


def nearest_aspect(w, h):
    return min(("16:9", "4:3", "1:1", "3:4", "9:16", "21:9"),
               key=lambda r: abs(w / h - int(r.split(":")[0]) / int(r.split(":")[1])))


def extend_errors(text):
    """The opening sentence the continuation needs, and no edit words (they turn the task into a video edit, which
    OpenRouter does not take: duration -1 and aspect adaptive)."""
    errs = []
    opening = re.split(r"(?<=[.!?])\s+|\n", text.strip())[:4]
    if not any(re.search(r"\bcontinues? video 1\b", x, re.I) and re.search(r"\blast frame\b", x, re.I) for x in opening):
        errs.append(f"a continuation opens with 'Video 1 is the previous shot. {EXTEND_OPENING}: …' — a sentence with "
                    "«Continue Video 1» and «last frame»: «extend forward» is ambiguous for the vendor (向前 = before the "
                    "start), and «reference video» may turn it into a reference (our assumption; references/continuation.md)")
    if re.search(r"\breference video\b", text, re.I):
        errs.append("call the input «Video 1», not «reference video» (our assumption: that word may make the model treat "
                    "the clip as a reference, not as the shot to continue)")
    return errs


# A take shot by a grey 3D draft (creative-director, «3D draft»): the draft goes in as Video 1, the reference of the
# camera, the cuts and the blocking, and the photo of the people as Image 1, the reference of their look — no first frame.
# Vendor: guide «3D clay-model reference/rendering» (references/vendor.md): «Refer to the camera movement and motion in
# [Video 1]…», the image-to-model mapping said explicitly, and the content still described in detail. A paid take by a
# 10-shot draft repeated its 9 cuts within 0.04 s, $2.15 for 26 s in + 26 s out.
MOTION_REF = re.compile(r"\b(?:refer(?:ence)? to|use)\b[^.\n]{0,160}\bvideo 1\b[^.\n]{0,240}\bcamera\b|"
                        r"\bcamera\b[^.\n]{0,160}\b(?:of|in|from) video 1\b", re.I)


def motion_errors(text, s, refs=0):
    """A take by the 3D draft (--motion): the vendor's sentence that names Video 1 the reference of the camera and the
    motion, the photo of their look named Image 1 (who each figure is, is the cold reviewer's), and no continuation
    words (they turn the draft into a shot to continue). → errors."""
    errs = []
    if not MOTION_REF.search(text):
        errs.append("a take by the 3D draft names Video 1 the reference of the camera and the motion — the vendor's form: "
                    "«Refer to the camera movement and motion in Video 1 …» or «Use the 3D clay-model reference video "
                    "Video 1 as the only reference for the entire video's camera movement, shot rhythm, …» "
                    "(references/prompting.md, «By the 3D draft»)")
    if refs and not re.search(r"\bImage 1\b", text):
        errs.append("the photo of the people goes in, and the text does not name it — «The appearance of … must strictly "
                    "reference Image 1»")
    if re.search(r"\bcontinues? video 1\b|\blast frame of video 1\b", text, re.I):
        errs.append("continuation words next to the draft — Video 1 is the reference of the camera and the motion, not a "
                    "shot to continue")
    if FIRST_FRAME in text:
        errs.append(f"«{FIRST_FRAME}» in a take by the draft — the draft holds the frame; the photo is the reference of "
                    "the look, not frame one")
    return errs


DRAFT_SHIFT = 0.6   # s: a prompt's shot starts at whole seconds, the draft's cuts on the song's seconds (e.g. 2.42 → 2)


def draft_record(draft):
    """→ (record, errors): the record creative-director's `previz.py build` writes beside the draft
    (`previz-clean.json`) — READY, the sha256 of these very bytes, the cuts and who each coloured figure is. A draft is
    taken only with it: without one, the user's copy with captions and the song, a stale record after a rebuild and
    people guessed from the prompt's words all reached a paid run (two code-review rounds)."""
    side = os.path.splitext(draft)[0] + ".json"
    try:
        rec = json.load(open(side)) if os.path.exists(side) else None
    except ValueError:
        rec = None
    if not isinstance(rec, dict):
        return {}, [f"{draft}: no record {os.path.basename(side)} beside it — a take is shot only by a draft that "
                    "creative-director's `previz.py build` made READY (previz-clean.mp4, not the user's copy)"]
    errs = []
    if rec.get("ready") is not True:
        errs.append(f"{side}: the draft is not READY — creative-director fixes the scene and builds it again")
    if rec.get("sha256") != sha256_file(draft):
        errs.append(f"{draft}: not the file its record describes (rebuilt or replaced) — build it again")
    if not isinstance(rec.get("cuts"), list) or not isinstance(rec.get("people"), list):
        errs.append(f"{side}: no cuts or people — a record of an older builder; build it again")
    return rec, errs


def draft_errors(text, draft):
    """The prompt against the draft's record: its shots start at the draft's cuts (within DRAFT_SHIFT, the prompt
    counts whole seconds). Who each coloured figure is, is the cold reviewer's (references/review.md): parsing it from
    the prompt's words let swapped colours and an extra person through three code-review rounds. → errors."""
    if not os.path.exists(draft):
        return []                         # lint, add-job and run stop on a missing file themselves
    rec, errs = draft_record(draft)
    if errs:
        return errs
    starts = sorted(float(TIME_LABEL.match(x).group(1)) for x in segments(text)
                    if SHOT_LABEL.match(x) and TIME_LABEL.match(x) and float(TIME_LABEL.match(x).group(1)) > 0)
    cuts = [float(c) for c in rec["cuts"]]
    if len(starts) != len(cuts):
        errs.append(f"the prompt has {len(starts) + 1} shot(s) and the draft {len(cuts) + 1} (cuts at "
                    f"{', '.join(f'{c:g}' for c in cuts) or 'none'} s) — the take repeats the draft: shots and their "
                    "seconds as in the draft, or the right draft")
    else:
        off = [(a, c) for a, c in zip(starts, cuts) if abs(a - c) > DRAFT_SHIFT]
        if off:
            errs.append("shot starts off the draft's cuts: " + ", ".join(f"{a:g} s in the prompt, {c:g} s in the draft"
                                                                           for a, c in off))
    return errs


def extend_warnings(text):
    """The vendor picks the task by the prompt's intent (B1, «Task types and constraints»): edit words next to a video
    input make it a video edit, and an edit needs duration -1, which OpenRouter does not take."""
    if re.search(EDIT_WORDS, text, re.I):
        return ["edit words (replace, instead of, edit, remove … from the shot, add … to Video 1) next to a video input: the "
                "vendor then treats the task as a video edit, which needs duration -1, and OpenRouter takes 4-30 only, so the "
                "take may fail ($0) — write what happens next"]
    return []


def build(ws, name, job, dry):
    """→ the POST /videos payload of one job (dry: images shown as <path>)."""
    d = ws["prof"].get("defaults", {})
    p = {"model": job.get("model", DEFAULT_MODEL), "prompt": job["prompt"],
         "duration": job.get("duration", d.get("duration", 10)),
         "resolution": resolution_ok(ws["prof"], job.get("resolution", d.get("resolution", "480p"))),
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
    vin = job.get("extend") or job.get("motion")
    if vin:   # as in a paid take by the draft: the video first, then the photos, the ratio of the video
        p["input_references"] = [{"type": "video_url", "video_url": {"url": vin["url"]}}] + \
            p.get("input_references", [])
        p.pop("aspect_ratio")
    if job.get("audio"):  # Audio 1: OpenRouter ContentPartAudio — proven by a paid take, no extra charge
        p["input_references"] = p.get("input_references", []) + [{"type": "audio_url",
                                                                  "audio_url": {"url": job["audio"]["url"]}}]
        p["generate_audio"] = True   # the request owns it: the lips follow the vocal the model sings (settings() agrees)
    return p


def check_request(p, m):
    """Refuse values the model does not take before anything is reserved: OpenRouter answers them with a 400 listing the
    supported values («Unsupported values return a 400», OpenRouter cookbook)."""
    for field, allowed in (("resolution", "supported_resolutions"), ("aspect_ratio", "supported_aspect_ratios"),
                           ("duration", "supported_durations")):
        if field in p and p[field] not in m[allowed]:
            die(f"{m['id']}: {field}={p[field]!r} not in {m[allowed]}")
    for f in p.get("frame_images", []):
        if f["frame_type"] not in m.get("supported_frame_images", []):
            die(f"{m['id']}: {f['frame_type']} is not supported")


# Spend gate: an approval is the user's "yes" to an amount, recorded once under a name. Every paid request reserves its
# worst case first and is refused if the approval's charges plus the reservation would cross the amount.

def _usd(x):
    if isinstance(x, bool):
        raise ValueError(x)
    v = float(x)
    if not math.isfinite(v) or v < 0:
        raise ValueError(x)
    return v


def bill_of(x):
    """A cost the vendor sent or the record holds, or None: what is not an amount bills nothing and falls to `sv checked`."""
    try:
        return _usd(x)
    except (ValueError, TypeError):
        return None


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
                rows[r["id"]] = {"approval": r["approval"], "reserved": usd, "charged": usd, "settled": False, "firm": False}
            elif r["kind"] == "settle" and r["id"] in rows and not rows[r["id"]]["settled"]:
                rows[r["id"]].update(charged=usd, settled=True, firm=r.get("firm", usd > 0))   # older rows: a 0 was never a bill
            elif r["kind"] == "correct" and r["id"] in rows and rows[r["id"]]["settled"] and not rows[r["id"]]["firm"]:
                rows[r["id"]].update(charged=usd, firm=r.get("firm", True))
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
        ap = _approvals().get(name) or die(f"approval {name!r} not found — the user's yes is recorded with "
                                           f"`sv approve <name> <usd> --note …`")
        rows = _rows(f)
        if any(r["approval"] == name and r["charged"] > r["reserved"] + 1e-9 for r in rows.values()):
            die(f"approval {name!r} had a cost above its reservation — fix the estimate, record a new yes")
        used = sum(r["charged"] for r in rows.values() if r["approval"] == name)
        # One take per yes; a refusal or a failed generation (both $0) made no take. An older yes without «takes»
        # counts as one.
        made = [r for r in rows.values() if r["approval"] == name and (not r["settled"] or r["charged"] > 0)]
        if len(made) >= ap.get("takes", 1):
            die(f"refusing: approval {name!r} covers {ap.get('takes', 1)} take(s) and {len(made)} already ran — a new "
                "take needs the user's new yes with its amount (SKILL.md, step 5)")
        if used + usd > ap["usd"] + 1e-9:
            die(f"refusing: approval {name!r} is ${ap['usd']:.2f}, already charged ${used:.4f}, this clip's worst case "
                f"${usd:.4f} — ask the user for a new yes with an amount")
        rid = uuid.uuid4().hex
        _append(f, {"kind": "reserve", "id": rid, "approval": name, "usd": round(usd, 6), "what": what})
    return rid


def settle(name, rid, actual, what, firm=True):
    """Once per reservation, and for good at a bill. A sum that is no bill (firm=False: typed by the user, or the 0 assumed
    for a failed job) stays open to the next settle, the user's new sum or the bill `sv fetch` reads. The ledger keeps this,
    not the record: a poll already running writes its own stale copy of the record back."""
    try:
        actual = _usd(actual)
    except (ValueError, TypeError):
        print(f"spend: no cost reported for {what} — its worst case stays reserved", file=sys.stderr)
        return
    with _ledger_lock() as f:
        rows = _rows(f)
        r = rows.get(rid)
        if r is None or r["firm"] or (r["settled"] and not firm and abs(actual - r["charged"]) < 1e-9):
            return
        _append(f, {"kind": "correct" if r["settled"] else "settle", "id": rid, "approval": name, "usd": round(actual, 6),
                    "diff": round(actual - r["reserved"], 6), "firm": firm, "what": what})
    if actual > rows[rid]["reserved"] + 1e-9:
        die(f"STOP: {what} cost ${actual:.4f}, above its reservation — the estimate is wrong; fix before the next run")


def closed_by_a_sum(rid):
    with _ledger_lock() as f:
        r = _rows(f).get(rid)
    return bool(r and r["settled"] and not r["firm"])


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
        takes = getattr(a, "takes", 1)
        if takes < 1:
            die("--takes: 1 or more")
        aps[a.name] = {"usd": a.usd, "takes": takes, "note": a.note,
                       "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        write_json(os.path.join(HOME, "approvals.json"), aps)
    print(f"approval {a.name!r}: ${a.usd:.2f} for {takes} take(s)")


def cmd_spend(a):
    with _ledger_lock() as f:
        rows = _rows(f)
    aps = _approvals()
    if not aps:
        print("no approvals yet")
    for name, ap in sorted(aps.items()):
        used = sum(r["charged"] for r in rows.values() if r["approval"] == name)
        ran = sum(1 for r in rows.values() if r["approval"] == name and (not r["settled"] or r["charged"] > 0))
        takes = f", takes {ap.get('takes', 1)}, ran {ran}"
        print(f"{name}: approved ${ap['usd']:.2f}{takes}, charged ${used:.4f}, left ${ap['usd'] - used:.4f} — "
              f"{ap.get('note', '')}")


def resolution_ok(prof, res):
    """Takes are 480p by default. One gate for add-job, build (price, run) and the default resolution
    handed to a project's own generator."""
    if res != "480p" and prof.get("allow_720p") is not True:
        die(f"{res}: takes are 480p by default — 720p costs several times more, and a small face is solved by framing, "
            "not resolution. A project that needs 720p sets \"allow_720p\": true in its profile after the user's yes")
    return res


def up_cents(x):
    """An amount the user says yes to: rounded UP to the cent, so the yes always covers the reserve."""
    return math.ceil(x * 100 - 1e-9) / 100


def project_cmd(ws, key, **kw):
    tpl = (ws["prof"].get("generator") or {}).get(key)
    return tpl.format(**kw) if tpl else None


def cmd_price(a):
    ws = workspace(a)
    res = resolution_ok(ws["prof"], ws["prof"].get("defaults", {}).get("resolution", "480p"))
    own = project_cmd(ws, "dry_run", job=a.job, resolution=res)
    if own:
        if getattr(a, "attempts", None) is not None:
            print(f"--attempts {a.attempts}: not counted here — this project's own generator counts the amount of the "
                  "user's yes (its own spend ledger)")
        print(f"$ {own}")
        sys.exit(subprocess.run(shlex.split(own), cwd=ws["root"]).returncode)
    job = get_job(ws, a.job)
    p = build(ws, a.job, job, dry=True)
    m = model_info(p["model"])
    check_request(p, m)
    price = job_price(m, p, job)
    print(f"POST {OR_API}/videos\n{json.dumps(p, indent=1, ensure_ascii=False)}")
    ext = job.get("extend") or job.get("motion") or {}
    w, h = size_of(m, p["resolution"], p.get("aspect_ratio") or ext.get("aspect", "9:16"))
    print(f"{a.job}: {p['duration']} s, {w}x{h}, sound {'on' if p['generate_audio'] else 'off'}"
          + (f", {billed_seconds(ext['seconds'], p['duration'])} s billed with Video 1 of {ext['seconds']:.1f} s" if ext else "")
          + " — list price "
          f"${price:.4f}, reserved at run ${up_cents(price * MARGIN):.2f} (OpenRouter /videos/models, today)")
    n = a.attempts if getattr(a, "attempts", None) is not None else 1
    long_ext = bool(job.get("extend")) and p["duration"] > 8
    how = ("every attempt at its reserve: a continuation longer than 8 s came out above its estimate" if long_ext else
           f"{n - 1} × ${price:.4f} + the last attempt's reserve ${price * MARGIN:.4f}")
    print(f"the user's yes for {n} take(s): ${up_cents(attempts_usd(price, n, long_ext)):.2f} ({how}; rounded up "
          f"to the cent) — record it with `sv approve <name> <usd> --takes {n}`")


def attempts_usd(price, n, every_at_reserve=False):
    """The amount of a yes for n attempts: every attempt but the last is charged at about its list price, the last one
    still needs its whole reserve (× MARGIN) to start. A continuation with a video input and an output longer than 8 s
    cost more than its estimate, so there every attempt counts at its reserve."""
    if n < 1:
        die("--attempts: 1 or more")
    return n * price * MARGIN if every_at_reserve else (n - 1) * price + price * MARGIN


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


def open_attempts(folder):
    """Attempts whose reservation is not settled. The ledger alone says that an attempt is undecided: the flags of a record
    were how a job with a broken poll or one that expired without a price let a new run pay twice. A bill settles only once
    the take is on disk, so a paid take that failed to download stays open too: `sv fetch` gets it for free."""
    records = []
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fn.endswith(".json") and fn[:-5].isdigit():
            try:
                records.append((int(fn[:-5]), json.load(open(os.path.join(folder, fn))).get("reservation")))
            except (ValueError, OSError):
                continue
    with _ledger_lock() as f:
        rows = _rows(f)
    return [n for n, rid in records if rid in rows and not rows[rid]["settled"]]


def paid_attempts(folder):
    """Attempts whose prompt is history: all but a refusal at POST, where no job was created and nothing was billed."""
    out = []
    for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if fn.endswith(".json") and fn[:-5].isdigit():
            try:
                meta = json.load(open(os.path.join(folder, fn)))
                if meta.get("status") != "refused" and meta.get("cost") != 0:
                    out.append(fn)
            except (ValueError, OSError):
                out.append(fn)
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
    billed = bill_of((st.get("usage") or {}).get("cost"))
    cost = meta.get("cost") if billed is None else billed    # a repeat fetch never blanks a sum or a bill already known
    assumed = cost is None and meta["status"] == "failed"
    if assumed:
        cost = 0                           # «failed generations are not billed»: the reservation must not stay charged
    meta.update(error=st.get("error"), cost=cost, finished=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    out, record = os.path.join(folder, f"{n}.mp4"), os.path.join(folder, f"{n}.json")
    missing = meta["status"] == "completed" and not (os.path.exists(out) and os.path.getsize(out) > 0)
    # a known price outlives a failed download, and `completed` keeps meaning that the take is on disk
    save_meta(record, {**meta, "status": "billed"} if missing else meta)
    rid = meta.get("reservation")
    if billed is not None and closed_by_a_sum(rid):      # the ledger closed by hand holds nothing until the take is on disk
        settle(meta["approval"], rid, billed, f"{job}/{n}")
    if missing:
        data = http("GET", f"videos/{meta['id']}/content?index=0", key, timeout=300)
        if not data:
            die(f"{job}/{n}: an empty file came back, nothing saved — sv fetch {job} {n}")
        with open(out + ".part", "wb") as f:
            f.write(data)
        os.replace(out + ".part", out)        # a failed repeat fetch never empties a downloaded clip
        save_meta(record, meta)
    if cost is not None and rid and not closed_by_a_sum(rid):   # a bill replaced a sum above; without one the sum stands
        settle(meta["approval"], rid, cost, f"{job}/{n}", firm=not assumed)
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
    folder0 = os.path.join(ws["outputs"], a.job)
    for fn in sorted(os.listdir(folder0)) if os.path.isdir(folder0) else []:
        if fn.endswith(".json") and fn[:-5].isdigit():
            try:
                rec = json.load(open(os.path.join(folder0, fn)))
            except (ValueError, OSError):
                continue
            if rec.get("status") == "completed" and not rec.get("verdict"):
                die(f"{a.job}/{fn[:-5]}: a finished take without a verdict — judge it first (SKILL.md, step 7); an "
                    "unjudged take is not skipped by shooting another")
    twin = " ".join(job_text(ws, a.job).split())
    for other, oj in load_jobs(ws)["jobs"].items():
        fo = os.path.join(ws["outputs"], other)
        if other != a.job and " ".join((oj.get("prompt") or "").split()) == twin and any(
                _rejected(os.path.join(fo, fn)) for fn in (os.listdir(fo) if os.path.isdir(fo) else [])
                if fn.endswith(".json") and fn[:-5].isdigit()):
            die(f"{a.job}: the same prompt as job {other}, whose take failed or was rejected — fix the prompt first")
    stop = [v for v in verdicts(folder0) if v.get("verdict") in REJECTED]
    if stop:
        die(f"{a.job}: verdict «{stop[-1]['verdict']}» on take {stop[-1]['n']} ({stop[-1].get('note', '')}) — a new "
            "attempt needs a fixed prompt, a cold review and the user's yes, under a new job name")
    res = resolution_ok(ws["prof"], ws["prof"].get("defaults", {}).get("resolution", "480p"))
    own = project_cmd(ws, "run", job=a.job, resolution=res, approval=a.approval)
    if own:
        print(f"$ {own}")
        sys.exit(subprocess.run(shlex.split(own), cwd=ws["root"]).returncode)
    job = get_job(ws, a.job)
    if not job.get("model", DEFAULT_MODEL).startswith("bytedance/seedance-"):
        die(f"{job['model']}: the built-in price formula is Seedance's only")
    errs, _, _ = check(job["prompt"], "-", ws["root"], ws["prof"], {**story_of(ws["prof"], job.get("story")),
                       **({"style": job["style"]} if job.get("style") else {})},
                       job_flags(job))
    if errs:
        die("the job's prompt does not pass lint (edited by hand?) — nothing sent:\n  " + "\n  ".join(errs))
    folder = os.path.join(ws["outputs"], a.job)
    opened = open_attempts(folder)
    if opened:
        die(f"{a.job}: attempt(s) {opened} are not settled, and a new run may pay twice. First `sv fetch {a.job} <n>`, free. "
            f"It has no job to read, or the job ended without a bill or a file: {CLOSE_ATTEMPT.format(job=a.job, n='<n>')}")
    if job.get("extend"):
        errs = extend_errors(job["prompt"])
        if errs:
            die("continuation prompt (edited by hand?) — nothing sent:\n  " + "\n  ".join(errs))
        extend_ready(job["extend"])
    if job.get("motion"):
        extend_ready(job["motion"])
        errs = draft_record(job["motion"]["clip"])[1]
        if errs:
            die("the draft (rebuilt since add-job?) — nothing sent:\n  " + "\n  ".join(errs))
    if job.get("audio"):
        served = sha256_url(job["audio"]["url"])
        if served != job["audio"]["sha256"]:
            die(f"{job['audio']['url']} does not serve {job['audio']['file']} ({'unreadable' if served is None else 'another file'}) "
                "— upload exactly that file, then run again")
    dry = build(ws, a.job, job, dry=True)
    m = model_info(dry["model"])
    check_request(dry, m)
    worst = job_price(m, dry, job) * MARGIN
    if a.approval not in _approvals():
        die(f"approval {a.approval!r} not found — nothing sent. Ask the user for a yes with the amount "
            f"(this clip ${worst / MARGIN:.4f}, reserved ${up_cents(worst):.2f}), then `sv approve {a.approval} <usd> --note …`")
    key = api_key(ws)
    p = build(ws, a.job, job, dry=False)
    n = next_n(folder)
    kept = keep_draft(job["motion"]["clip"], folder, n) if job.get("motion") else None   # before any money is reserved
    try:
        rid = reserve(a.approval, worst, f"{ws['name']}/{a.job}/{n} {dry['model']} {dry['duration']}s {dry['resolution']}")
    except SystemExit:                     # refused before sending: the number stays free, no empty n.json is left behind
        os.remove(os.path.join(folder, f"{n}.json"))
        raise
    meta = {"job": a.job, "n": n, "request": {k: v for k, v in dry.items()}, "approval": a.approval, "reservation": rid,
            "people": job.get("people", 1), "objects": job.get("objects"), "line": job.get("line", []),
            "opening": job.get("opening", []), "shots": job.get("shots", 1),
            "sings": bool(job.get("audio")),
            **({"draft": kept,
                "draft_sha256": job["motion"]["sha256"]} if job.get("motion") else {}),
            "reserved": round(worst, 4), "started": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    meta["posting"] = True                 # from here on the request may reach OpenRouter and be charged
    write_json(os.path.join(folder, f"{n}.json"), meta)
    try:
        r = json.loads(http("POST", "videos", key, p))
    except SystemExit as stop:             # http() turned an HTTP error answer into this stop
        code = re.search(r"POST /videos: HTTP (\d{3}) ", str(stop.code))
        if code and int(code.group(1)) in NOT_CREATED:
            settle(a.approval, rid, 0, f"{a.job}/{n} refused at POST, HTTP {code.group(1)}: no job, nothing billed")
            meta.update(posting=False, status="refused", error=str(stop.code)[:600])
            write_json(os.path.join(folder, f"{n}.json"), meta)
            die(f"{stop.code}\n{a.job}/{n}: no job was created, nothing billed, the reservation is released — fix the "
                "cause, then `sv run` again")
        die(f"{stop.code}\n{a.job}/{n}: this answer does not prove there is no job, it MAY have been accepted and charged. "
            + CLOSE_ATTEMPT.format(job=a.job, n=n))
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        die(f"{a.job}/{n}: no answer to the POST ({e}). It MAY have been accepted and charged. "
            + CLOSE_ATTEMPT.format(job=a.job, n=n))
    meta.update(id=r["id"], status=r.get("status"))
    write_json(os.path.join(folder, f"{n}.json"), meta)
    print(f"{a.job}/{n}: submitted {r['id']} (reserved ${worst:.4f}), polling every {POLL_S} s", file=sys.stderr)
    try:
        status = poll(ws, a.job, n, meta, key)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        die(f"{a.job}/{n}: the wait broke ({e}), the job goes on — sv fetch {a.job} {n} (not a new run: that would pay twice)")
    sys.exit(0 if status == "completed" else 1)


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
                f"charged. {CLOSE_ATTEMPT.format(job=a.job, n=a.n)}")
        die(f"{a.job}/{a.n}: no job to fetch ({meta.get('status') or 'stopped before the POST, nothing was sent'})")
    poll(ws, a.job, a.n, meta, api_key(ws))


def cmd_checked(a):
    """What the user read in Activity, for one attempt by number, so that a later one nobody checked cannot pass with it.
    The way out for any attempt `sv fetch` cannot finish, so its one rule is time and not the job's state: rules on the state
    left states with no way out, and the state is what cannot be read here. By WAIT_MIN every job so far has ended and shows
    in Activity. An attempt with a vendor's bill closes at that bill, at once. A sum typed here can be typed again, and a
    bill `sv fetch` reads later replaces it."""
    ws = workspace(a)
    if (ws["prof"].get("generator") or {}).get("run"):
        die("this project runs its own generator with its own spend ledger — close the attempt there")
    path = os.path.join(ws["outputs"], a.job, f"{a.n}.json")
    meta = json.load(open(path)) if os.path.exists(path) else die(f"no {path}")
    with _ledger_lock() as f:
        row = _rows(f).get(meta.get("reservation"))
    if row is None or row["firm"]:
        die(f"{a.job}/{a.n}: not an open attempt, nothing to close")
    bill = None if row["settled"] else bill_of(meta.get("cost"))
    left = datetime.fromisoformat(meta["started"]) + timedelta(minutes=WAIT_MIN) - datetime.now(timezone.utc)
    if bill is None and left.total_seconds() > 0:
        die(f"{a.job}/{a.n}: too early, Activity shows a bill only once a job ends: {math.ceil(left.total_seconds() / 60)} "
            "min more")
    try:
        charged = _usd(a.charged)
    except (ValueError, TypeError):
        die("--charged: a finite amount, 0 or more")
    if bill is not None and abs(charged - bill) > 1e-6:
        die(f"{a.job}/{a.n}: the vendor's bill is ${bill}, and it is what closes this attempt")
    meta.update(posting=False, cost=charged, status=meta.get("status") or "checked")
    write_json(path, meta)
    settle(meta["approval"], meta["reservation"], charged, f"{a.job}/{a.n} checked in Activity", firm=bill is not None)
    print(f"{a.job}/{a.n}: closed at ${charged:.4f}")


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


def job_flags(job):
    """The lint flags a recorded job was checked with — `sv run` checks its prompt again with them."""
    return argparse.Namespace(duration=job.get("duration"), people=job.get("people"), shots=job.get("shots"),
                              opening=(job.get("opening") or [None, None])[1], rare=job.get("rare"),
                              line=job.get("line") or None,
                              audio_url=(job.get("audio") or {}).get("url"), audio=job.get("generate_audio"),
                              object=job.get("objects"), motion=(job.get("motion") or {}).get("clip"),
                              ref=job.get("refs"),
                              aspect=job.get("aspect_ratio") or (job.get("extend") or job.get("motion") or {}).get("aspect"))


def cmd_lint(a):
    root, prof = find_profile(a.project)
    story = story_of(prof, a.story)
    if a.style:
        story = {**story, "style": a.style}
    text = open(a.prompt, encoding="utf-8").read()
    errs, warns, s = check(text, os.path.abspath(a.prompt), root, prof, story, a)
    if getattr(a, "motion", None) and not os.path.exists(os.path.expanduser(a.motion)):
        errs.append(f"--motion {a.motion}: no such draft")
    for w in warns:
        print(f"warning: {w}")
    for e in errs:
        print(e)
    print(f"{len(text.split())} words, {s['duration']} s, sound {'on' if s['generate_audio'] else 'off'}; "
          + ("OK" if not errs else f"{len(errs)} problem(s)"))
    sys.exit(1 if errs else 0)


def job_text(ws, job):
    return (load_jobs(ws)["jobs"].get(job) or {}).get("prompt", "")


def _rejected(record):
    try:
        meta = json.load(open(record))
    except (ValueError, OSError):
        return False
    return (meta.get("verdict") or {}).get("verdict") in REJECTED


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
    if s["shots"] > 1 and not (a.ref or a.first_frame or a.first_frame_from or a.extend or a.motion):
        die(f"--shots {s['shots']} and no picture — text does not hold the place and the people across a cut (a paid take: "
            "the prompt named the porch railings, the wide shot drew a stoop with stair handrails, the shot after the cut "
            "a waist-high railing). A reel take starts from the user's photo of the scene, --first-frame; a rare task "
            "gives a picture of the place or the people as --ref. The two do not mix (references/vendor.md, «What the "
            "model has»)")
    doc = load_jobs(ws)
    if a.job in doc["jobs"] and not a.replace:
        die(f"job {a.job} exists — pick a new name (attempts are history) or --replace before any paid run")
    paid = paid_attempts(os.path.join(ws["outputs"], a.job))
    if a.replace and paid:
        die(f"job {a.job} already has a paid take ({ws['outputs']}/{a.job}/{paid[0]}) — its prompt is history; use a new name")
    d = prof.get("defaults", {})
    res = resolution_ok(prof, a.resolution or d.get("resolution", "480p"))
    model = getattr(a, "model", None) or prof.get("model", DEFAULT_MODEL)
    if getattr(a, "model", None):
        if not model.startswith("bytedance/seedance-"):
            die(f"--model {model}: the built-in price formula is Seedance's only")
        model_info(model)             # the catalogue knows it, or the command stops with the list of video models
    job = {"kind": "video", "model": model, "duration": s["duration"],
           "resolution": res, "aspect_ratio": a.aspect or d.get("aspect_ratio", "9:16"),
           "generate_audio": bool(s["generate_audio"]), "people": s["people"], "shots": s["shots"], "attempts": 1,
           "about": a.about, "story": a.story or "", "prompt": text}
    if getattr(a, "line", None):              # checked by check() → line_errors, the same in lint and here
        job["line"] = a.line
    if getattr(a, "opening", None) is not None:   # [0, 0] = the reel opens with the song: `sv run` lints with it again
        job["opening"] = [0.0, a.opening]           # the planned seconds; the hand-off measures the voice in the take
    if story.get("style"):
        job["style"] = story["style"]
    if getattr(a, "rare", None):
        job["rare"] = a.rare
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
    if a.extend and a.motion:
        die("--extend continues a take, --motion repeats the 3D draft — one video input, pick one")
    for f, u, what in (("extend", "video_url", "--extend CLIP.mp4 and --video-url"),
                       ("motion", "video_url", "--motion DRAFT.mp4 and --video-url"),
                       ("audio_file", "audio_url", "--audio-file song.mp3 and --audio-url")):
        if f == "extend" and a.motion or f == "motion" and a.extend:
            continue
        if bool(getattr(a, f, None)) != bool(getattr(a, u, None)):
            die(f"{what} https://… go together: the file is checked here, the link is what OpenRouter downloads "
                "(HTTPS only)")
    if getattr(a, "audio_file", None):
        if a.first_frame or a.last_frame or a.first_frame_from:
            die("a song on the input goes with reference inputs, not with a first or last frame — the vendor keeps the "
                "modes apart («mutually exclusive scenarios and cannot be mixed», references/vendor.md, «What the "
                "model has») and OpenRouter treats frame images as image-to-video, so the "
                "song would be dropped")
        song = os.path.abspath(os.path.expanduser(a.audio_file))
        if not os.path.exists(song):
            die(f"no {song}")
        https_only("--audio-url", a.audio_url)
        secs = probe_seconds(song)
        if not 2 <= secs <= 30:
            die(f"{song}: {secs:.1f} s — the vendor takes 2–30 s of input audio («音频…总时长不超过30s»)")
        sha, _ = same_file(song, a.audio_url)
        job["audio"] = {"file": song, "url": a.audio_url, "seconds": round(secs, 3), "sha256": sha}
    if a.extend:
        if a.first_frame or a.first_frame_from or a.last_frame:
            die("--extend continues Video 1 from its own last frame — no --first-frame, --first-frame-from or --last-frame")
        clip = os.path.abspath(os.path.expanduser(a.extend))
        if not os.path.exists(clip):
            die(f"no {clip}")
        https_only("--video-url", a.video_url)
        secs, w, h = probe(clip)
        if not 2 <= secs <= 30:
            die(f"{clip}: {secs:.1f} s — the vendor takes 2–30 s of input video")
        if secs > 8.5:
            print(f"warning: Video 1 is {secs:.1f} s — the whole input is billed again (and cannot be trimmed: a trim "
                  "loses the manifest), so links of 6–8 s keep the chain cheap", file=sys.stderr)
        for e in extend_errors(text):
            die("continuation prompt: " + e)
        for warn in extend_warnings(text):
            print(f"warning: {warn}", file=sys.stderr)
        tier = tier_of(w, h)
        if tier != job["resolution"]:
            die(f"Video 1 is {tier} ({w}x{h}), the job {job['resolution']} — continue at the same resolution (the price of "
                "a mixed input is not documented)")
        sha, served = same_file(clip, a.video_url)
        if served is None:
            print(f"warning: {a.video_url} cannot be read yet — `sv run` checks that it serves this exact file before "
                  "sending", file=sys.stderr)
        job["extend"] = {"clip": clip, "url": a.video_url, "seconds": round(secs, 3), "aspect": nearest_aspect(w, h),
                         "sha256": sha}
        job.pop("aspect_ratio", None)
        if a.aspect:
            print("warning: --aspect is ignored — the continuation keeps the ratio of Video 1", file=sys.stderr)
    if a.motion:
        if a.first_frame or a.first_frame_from or a.last_frame:
            die("--motion: the draft holds the frame and the photo of the people goes in as --ref (Image 1, their look) — "
                "no --first-frame, --first-frame-from or --last-frame (references/prompting.md, «By the 3D draft»)")
        clip = os.path.abspath(os.path.expanduser(a.motion))
        if not os.path.exists(clip):
            die(f"no {clip}")
        https_only("--video-url", a.video_url)
        secs, w, h = probe(clip)
        if not 2 <= secs <= 30:
            die(f"{clip}: {secs:.1f} s — the vendor takes 2–30 s of input video")
        if subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of",
                           "csv=p=0", clip], capture_output=True, text=True).stdout.strip():
            die(f"{clip} has a sound track — the draft for the model is the silent previz-clean.mp4 (the user's copy "
                "carries the song and the captions)")
        if abs(secs - s["duration"]) > 0.5:
            die(f"the draft is {secs:.1f} s and the take {s['duration']} s — the take repeats the draft second for second: "
                "--duration is the draft's length (`take_seconds`)")
        want = a.aspect or d.get("aspect_ratio", "9:16")
        if nearest_aspect(w, h) != want:
            die(f"the draft is {w}x{h} ({nearest_aspect(w, h)}), the take {want} — render the draft in the take's format")
        if tier_of(w, h) != job["resolution"]:
            die(f"the draft is {tier_of(w, h)} ({w}x{h}), the job {job['resolution']} — render the draft at the take's "
                "resolution (the price of a mixed input is not documented)")
        if s["people"] and not a.ref:
            print("warning: --motion without --ref — the people's look comes from the text alone; the photo of the people "
                  "goes in as --ref (Image 1)", file=sys.stderr)
        sha, served = same_file(clip, a.video_url)
        if served is None:
            print(f"warning: {a.video_url} cannot be read yet — `sv run` checks that it serves this exact file before "
                  "sending", file=sys.stderr)
        job["motion"] = {"clip": clip, "url": a.video_url, "seconds": round(secs, 3), "aspect": nearest_aspect(w, h),
                         "sha256": sha}
        job.pop("aspect_ratio", None)
    images = len(job.get("refs") or []) + sum(bool(job.get(k)) for k in ("first_frame", "first_frame_clip", "last_frame"))
    errs = input_ref_errors(text, images, 1 if job.get("extend") or job.get("motion") else 0, 1 if job.get("audio") else 0)
    if errs:
        die("prompt names inputs the job does not have:\n  " + "\n  ".join(errs))
    if job.get("refs") and (job.get("first_frame") or job.get("first_frame_clip") or job.get("last_frame")):
        die("--ref with a first or last frame: OpenRouter drops the references («frame_images takes precedence») and the "
            "vendor keeps the modes apart (references/vendor.md, «What the model has»). "
            "Pick one. A first frame: the people are inside that picture itself, made from text (a face photo cannot go "
            "into it — references/seedream-photos.md, «Seedance trust»). Or references (a face, the place) without a "
            "first frame: the place is then only a likeness, and a detail of it may not show (seen in a paid take)")
    if job.get("first_frame") and story.get("style", prof.get("style")) == "phone" and FIRST_FRAME not in text:
        die(f"--first-frame, and the prompt does not say «{FIRST_FRAME}» — the picture's role is named in the text, a "
            "sentence of its own (references/prompting.md, «Frame and place»)")
    if getattr(a, "object", None) and getattr(a, "no_object", False):
        die("--object or --no-object, not both")
    if any(not re.fullmatch(r"[A-Za-z][\w -]*", o or "") for o in getattr(a, "object", None) or []):
        die(f"--object {a.object}: the word the prompt names, e.g. flag")
    if getattr(a, "object", None):
        job["objects"] = a.object
    elif getattr(a, "no_object", False):
        job["objects"] = []
    for other, oj in doc["jobs"].items():
        if other != a.job and " ".join((oj.get("prompt") or "").split()) == " ".join(text.split()):
            folder_o = os.path.join(ws["outputs"], other)
            bad = [fn for fn in (sorted(os.listdir(folder_o)) if os.path.isdir(folder_o) else [])
                   if fn.endswith(".json") and fn[:-5].isdigit() and _rejected(os.path.join(folder_o, fn))]
            if bad:
                die(f"the same prompt as job {other}, whose take {bad[0][:-5]} failed or was rejected — fix the prompt "
                    "first (SKILL.md, step 7)")
    doc["jobs"][a.job] = job
    write_json(ws["jobs_file"], doc)
    print(f"{a.job} saved to {ws['jobs_file']}. Price (free): python3 {__file__} price {a.job}")


def input_ref_errors(text, images, videos, audios):
    """«Image N», «@image N», «@图片N», «Video N», «Audio N» in the text need that many inputs of that kind: the model
    reads a name without its input as nothing, or takes another input for it."""
    errs = []
    for kind, rx, have, flag in (
            ("Image", r"(?:\bImage\s*|@[Ii]mage\s*|@图片\s*)(\d+)(?![0-9A-Za-z])", images,
             "--ref / --first-frame / --last-frame"),
            ("Video", r"(?:\bVideo\s*|@[Vv]ideo\s*|@视频\s*)(\d+)(?![0-9A-Za-z])", videos, "--extend / --motion"),
            ("Audio", r"(?:\bAudio\s*|@[Aa]udio\s*|@音频\s*)(\d+)(?![0-9A-Za-z])", audios, "--audio-file")):
        # the vendor names inputs with a capital or an @ («Image 1», «@image1»); «a video 2 seconds later», «image 3D»
        # and «2000s» are plain words
        named = sorted({int(x) for x in re.findall(rx, text)})
        over = [k for k in named if k > have or k < 1]
        if over:
            errs.append(f"the text names {', '.join(f'{kind} {k}' for k in over)}, the job has {have} "
                        f"{kind.lower()} input(s) ({flag})")
    return errs


VERDICTS = ("keep", "post", "rewrite")     # post = kept, with a fix the edit makes
REJECTED = ("rewrite", "split", "stop")    # the last two are words of older take records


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


def judge_stops(path, job, n):
    """The fresh judge's answer names its take on the first line and says there whether it stops it: «J/1: STOP»,
    «J/1: USER» (the main action differs or a face came out waxy — the user decides) or «J/1: OK» («# J/1: …»
    and «**J/1**: …» are read too). Another take's answer is no evidence for this one. → True when the take is kept
    only on the user's word."""
    if not os.path.isfile(path):
        die(f"--judge {path}: no such file — the verdict rests on the fresh judge's answer (SKILL.md, step 7)")
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        first = next((x.strip() for x in f if x.strip()), "")
    name = re.match(rf"[#*>`\s]*{re.escape(str(job))}/{n}(?!\d)", first)
    if not name:
        die(f"--judge {path}: its first line must start with «{job}/{n}» — the judge's answer names its take")
    # the whole first line is the take's name and one word: a doubt or a second word after OK is no evidence
    word = re.fullmatch(r"[\s:—–*`-]*(STOP|USER|OK)[\s.!*`]*", first[name.end():], re.I)
    if not word:
        die(f"--judge {path}: its first line is the take's name and one word, STOP, USER or OK, nothing else — "
            f"«{job}/{n}: OK»")
    return word.group(1).upper() in ("STOP", "USER")


def spoken(meta):
    """The take speaks a line the edit lays in the song's pause: its prompt holds a {…} and it is not the cartoon for the
    TV screen (16:9, it plays there with its own sound; references/cartoon.md). A 3D cartoon reel in 9:16 speaks like a
    live take (a code review found its opening line never reached the hand-off)."""
    req = meta.get("request") or {}
    return bool(lines_of(req.get("prompt") or "")) and req.get("aspect_ratio") != "16:9"


def opens_with_a_line(rec):
    """The job or the take's record plans an opening line: `opening` [0, its end]. [0, 0] is --opening 0 — the reel
    opens with the song — and no opening line."""
    return bool((rec.get("opening") or [0, 0])[1])


def voices(meta, said=False):
    """→ (opening, line): the take speaks the opening line at its start (the job's --opening, or
    `said`: the judge or the session heard it) and/or the hero's line in a pause of the song (a {…} besides the opening,
    or the job's --line)."""
    if not spoken(meta):
        return False, False
    opening = opens_with_a_line(meta) or bool(said)
    return opening, bool(meta.get("line")) or len(lines_of((meta.get("request") or {}).get("prompt") or "")) > int(opening)


def judge_lips(path, row=1, label="Line"):
    """The judge's line «Line: 17.3–17.7 s» (or «Opening: 0.2–2.4 s» for the opening line) on its own row after the
    first — when the speaker's lips say it, read on the face crops — → [from, to]; «…: none» → "none"; else None."""
    with open(path, encoding="utf-8", errors="replace") as f:
        rows = [x.strip() for x in f if x.strip()]
    rx = rf"^[\s#*>`-]*{label}\**\s*:\s*\**\s*(?:(none|no)\b|(\d+(?:[.,]\d+)?)\s*[–—-]\s*(\d+(?:[.,]\d+)?))"
    m = re.match(rx, rows[row], re.I) if len(rows) > row else None
    if not m:
        return None
    if m.group(1):
        return "none"
    a, b = (float(x.replace(",", ".")) for x in m.group(2, 3))
    return [a, b] if a < b else None


def cmd_verdict(a):
    if os.sep in a.job or a.job.startswith("~"):   # a take folder made elsewhere; a bare name is a job of this project
        folder = os.path.expanduser(a.job)
    else:
        folder = os.path.join(workspace(a)["outputs"], a.job)
    path = os.path.join(folder, f"{a.n}.json")
    meta = json.load(open(path)) if os.path.exists(path) else die(f"no {path}")
    kept = a.verdict in ("keep", "post")
    if kept:
        if meta.get("status") != "completed":
            die(f"{a.job}/{a.n} is {meta.get('status')} — nothing to keep")
        if not a.judge:
            die(f"{a.job}/{a.n}: {a.verdict} needs --judge <file> — the fresh judge's answer on this take (SKILL.md, step 7)")
        was = (meta.get("verdict") or {}).get("verdict")
        why = ("the judge stopped this take or left it to the user" if judge_stops(a.judge, meta.get("job"), a.n) else
               f"it was rejected before (verdict {was})" if was in REJECTED else "")
        if why and not a.user:
            die(f"{a.job}/{a.n}: {why} — it is kept only on the user's word: --user «their words, with the date»")
    heard = judge_lips(a.judge, 1, "Opening") if kept else None
    song_first = bool(meta.get("opening")) and not opens_with_a_line(meta)   # --opening 0: the song opens the reel
    if song_first and isinstance(heard, list):
        die(f"{a.job}/{a.n}: the job says the song opens the reel (--opening 0), and the judge heard an opening line at "
            f"{heard[0]:g}–{heard[1]:g} s — the take speaks first: reject it, or it is another scenario (creative-director)")
    skip = int(song_first and heard == "none")                     # «Opening: none» is the judge agreeing: one row further
    said = heard is not None and not song_first                     # a job without --opening whose take opens with a line
    opening, line = voices(meta, said) if kept else (False, False)
    start = judge_lips(a.judge, 1, "Opening") if opening else None
    if opening and start is None:
        die(f"--judge {a.judge}: the take opens with a spoken line, so the judge's answer says on its second line when "
            "the speaker's lips say it: «Opening: 0.2–2.4 s» or «Opening: none» (references/review.md, «Take judge») — "
            "sv handoff measures the voice there")
    lips = judge_lips(a.judge, 1 + opening + skip) if line else None
    if line and lips is None:
        die(f"--judge {a.judge}: the take's prompt has the hero's line {{…}}, so the judge's answer says on its "
            f"{'third' if opening else 'second'} line when the hero's lips say it: «Line: 17.3–17.7 s» or «Line: "
            "none» (references/review.md, «Take judge») — sv handoff measures the voice there")
    dur = meta.get("request", {}).get("duration") or 30
    meta["verdict"] = {"verdict": a.verdict, "note": a.note,
                       **({"keep": [[0.0, float(dur)]]} if kept else {}),          # a reel take goes to the edit whole
                       **({"judge": os.path.abspath(a.judge)} if a.judge else {}),
                       **({"lips": lips} if lips else {}),
                       **({"opening_lips": start} if start else {}),
                       **({"user": a.user} if a.user else {}),
                       "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    write_json(path, meta)
    print(f"{a.job}/{a.n}: {a.verdict}" + (f", on the user's word: {a.user}" if a.user else ""))


def pair_times(cut, dur):
    """The two seconds shown for a cut: just before it and just after it, never past the end of the clip."""
    after = cut + 0.1 if dur is None else min(cut + 0.1, max(cut, dur - 0.05))
    return max(0.0, cut - 0.15), after


def cut_pairs(video, stem, tmp, Image, ImageDraw):
    """The frame before and after every cut, side by side and large: the place, its layout, the props and where people
    stand must match across the cut (a paid take: a stoop with stair handrails became a porch with a waist-high railing —
    missed on 3-fps thumbnails, obvious side by side). Cuts are found by ffmpeg's scene score (find_cuts)."""
    found = find_cuts(video)
    if found is None:
        print("cut search failed (ffmpeg) — compare the frames around each cut on the sheets")
        return
    cuts, dur = found
    if len(cuts) > 10:                     # a reel has 4–6 shots, a draft-based take up to 10
        print(f"{len(cuts)} scene changes — flicker or a light jump; pairs for the first 10 only")
        cuts = cuts[:10]
    if not cuts:
        print("no cut found by scene score > 0.3 — if the clip has shots, compare the frames around each cut on the sheets")
        return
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
# Calibrated on takes with a known verdict: the model's «freeze» after a done action (a cartoon take at 6–8 s, which the
# user saw as «frozen for a couple of seconds») and a costume dancer's lost beat (1–2 s; another take 1–3 s and
# 11–12 s) are caught; three fixed or good takes stay clean. A scene without people is near-still by
# design — the check warns, the eye decides. ffmpeg's freezedetect missed all of them (sensor-like noise).
# Same level: a take with held poses on a phone on a bench (the user: «stuck for the first three seconds»)
# reads 0.3–0.5 at 0–6 s and is caught (0–6, 7–10, 11–13, 14–17 s); a nap scene at 0–4, 5–20, 26–30 s.
# The measure sees the whole frame, so a calm scene on a fixed phone reads the same as a frozen person: the judge
# decides (a take the user liked most was near-still for 12 s).


def still_note(still):
    """The AUTO line for near-still runs [(start s, end s)]: a hint for the judge, not a verdict."""
    if not still:
        return "AUTO near-still: none"
    return ("AUTO near-still: " + ", ".join(f"{s}–{e} s" for s, e in still)
            + " — a question for the judge: is a person frozen like a picture there, or is the scene calm (a fixed "
              "phone, people listening)?")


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
    print(still_note(still))
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", "blackdetect=d=0.2:pix_th=0.08", "-an", "-f", "null",
                        "-"], capture_output=True, text=True)
    black = re.findall(r"black_start:([\d.]+)", r.stderr)
    print("AUTO black frames: " + (", ".join(f"{float(b):.1f} s" for b in black) if black else "none"))
    return still


def seconds_list(v):
    """'3,7.5,11' → [3.0, 7.5, 11.0] (argparse type of sheet --at)."""
    try:
        out = [float(x) for x in v.split(",") if x.strip()]
    except ValueError:
        raise argparse.ArgumentTypeError(f"{v!r}: seconds separated by commas, e.g. 3,7.5,11")
    if not out or any(not math.isfinite(x) or x < 0 for x in out):
        raise argparse.ArgumentTypeError(f"{v!r}: seconds separated by commas, e.g. 3,7.5,11")
    return out


def at_sheet(video, stem, tmp, times, Image, ImageDraw, W=216):
    """One sheet of the frames at the given seconds (a scene's own check points: start, middle, end of each shot)."""
    shots = []
    for k, t in enumerate(times):
        f = os.path.join(tmp, f"at{k:03d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                        "-vf", f"scale={W}:-2", f], check=True)
        if os.path.exists(f):  # past the last video frame ffmpeg writes nothing
            shots.append((t, Image.open(f)))
    missed = [t for t in times if t not in [s for s, _ in shots]]
    if not shots:
        print(f"--at: no frame at {', '.join(f'{t:g}' for t in times)} s — past the end of the clip?")
        return
    cols, fh = min(len(shots), 10), shots[0][1].height
    sheet = Image.new("RGB", (cols * W, (len(shots) + cols - 1) // cols * fh), "black")
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(shots):
        x, y = (k % cols) * W, (k // cols) * fh
        sheet.paste(im, (x, y))
        d.rectangle((x, y, x + 50, y + 16), fill="black")
        d.text((x + 4, y + 3), f"{t:4.1f}s", fill="yellow")
    out = f"{stem}.at.jpg"
    sheet.save(out, quality=85)
    print(out + (f"  (no frame at {', '.join(f'{t:g}' for t in missed)} s — past the end of the clip)" if missed else ""))


def _same(a, b):
    """Two paths name one file. Compared as strings they differ on macOS, where «1.MP4» is «1.mp4» (a code review)."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def take_or_free(video):
    """A file beside a take record (<n>.json) is evidenced only as the take itself, <n>.mp4: sheets and crops of a cut
    copy named <n>.mov would land under the take's own names (a code review, its last round)."""
    folder, name = os.path.split(os.path.abspath(video))
    n = name.split(".")[0]
    if n.isdigit() and os.path.exists(os.path.join(folder, n + ".json")) and \
            not _same(video, os.path.join(folder, n + ".mp4")):
        stem = os.path.join(folder, n)
        die(f"{video}: a copy beside the take {os.path.basename(stem)}.mp4 — sheets and crops are made from the take "
            "itself; work on a copy in another folder")


def cmd_sheet(a):
    if not os.path.exists(a.video):
        die(f"no {a.video}")
    take_or_free(a.video)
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
        draft = draft_of(a.video, getattr(a, "draft", None))
        if draft:
            rep = draft_report(a.video, draft)
            if rep is None:
                print(f"the draft {draft} or the take could not be read (ffmpeg) — compare them by eye")
            else:
                print("\n".join(rep[0]))
                draft_sheet(a.video, draft, rep[2], stem, tmp, Image, ImageDraw)
        if getattr(a, "at", None):
            at_sheet(a.video, stem, tmp, a.at, Image, ImageDraw)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- the hand-off to the edit


def take_record(job, n, a):
    """→ path of n.json: a bare job name lives in this project's outputs; a path is a take folder made elsewhere."""
    folder = os.path.expanduser(job) if (os.sep in job or job.startswith("~")) else os.path.join(workspace(a)["outputs"], job)
    path = os.path.join(folder, f"{n}.json")
    return path if os.path.exists(path) else die(f"no {path}")


def _frames_at(video, times, tmp, scale=None):
    """→ [(t, png path)] for the seconds that have a frame."""
    out = []
    for k, t in enumerate(times):
        f = os.path.join(tmp, f"g{k:04d}.png")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1"]
        if scale:
            cmd += ["-vf", scale]
        subprocess.run(cmd + [f], check=True)
        if os.path.exists(f):
            out.append((t, f))
    return out


def _span(video, a):
    dur = probe(video)[0]
    start = a.start if a.start is not None else 0.0
    end = min(a.end if a.end is not None else dur, dur - 0.05)
    if end <= start:
        die(f"--from {start} --to {end}: nothing in between (the clip is {dur:.1f} s)")
    return start, end


def cmd_faces(a):
    """Face crops at every step through the take, one row per moment, people ordered left to right: identity, age and
    hair, the eyes (a look into the lens) and the mouth (lips without a voice) read here — on a 216-px sheet a face is 20 px."""
    if not os.path.exists(a.video):
        die(f"no {a.video}")
    take_or_free(a.video)                    # before anything else: a copy beside a take is refused on any machine
    try:
        import cv2
        from PIL import Image, ImageDraw
    except ImportError:
        die("sv faces needs OpenCV (opencv-python) and Pillow")
    start, end = _span(a.video, a)
    times = [round(start + k * a.every, 3) for k in range(int((end - start) / a.every) + 1)]
    front = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    side = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_profileface.xml"))
    tmp, T = tempfile.mkdtemp(), 128
    rows, empty = [], []
    try:
        for t, f in _frames_at(a.video, times, tmp):
            img = cv2.imread(f)
            grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            h, w = grey.shape
            found = list(front.detectMultiScale(grey, 1.1, 5, minSize=(24, 24)))
            found += list(side.detectMultiScale(grey, 1.1, 5, minSize=(24, 24)))
            found += [(w - x - fw, y, fw, fh) for x, y, fw, fh in side.detectMultiScale(cv2.flip(grey, 1), 1.1, 5,
                                                                                         minSize=(24, 24))]
            boxes = []
            for x, y, fw, fh in sorted(found, key=lambda b: -b[2] * b[3]):   # biggest first, drop overlapping repeats
                if all(abs((x + fw / 2) - (bx + bw / 2)) > bw / 2 or abs((y + fh / 2) - (by + bh / 2)) > bh / 2
                       for bx, by, bw, bh in boxes):
                    boxes.append((x, y, fw, fh))
            crops = []
            for x, y, fw, fh in sorted(boxes, key=lambda b: b[0]):
                m = int(fw * 0.4)
                x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(w, x + fw + m), min(h, y + fh + m)
                crops.append(Image.open(f).crop((x0, y0, x1, y1)).resize((T, T)))
            if not crops:
                empty.append(t)
            rows.append((t, crops))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    cols = max([len(c) for _, c in rows] + [1])
    sheet = Image.new("RGB", (60 + cols * T, len(rows) * T), "black")
    d = ImageDraw.Draw(sheet)
    for i, (t, crops) in enumerate(rows):
        d.text((4, i * T + 4), f"{t:5.1f}s", fill="yellow")
        for j, c in enumerate(crops):
            sheet.paste(c, (60 + j * T, i * T))
    whole = a.start is None and a.end is None
    out = f"{os.path.splitext(a.video)[0]}.faces{'' if whole else f'-{start:g}-{end:g}'}.jpg"
    sheet.save(out, quality=88)
    print(out + f"  ({len(rows)} moments, {start:g}–{end:g} s every {a.every:g} s, faces left to right; the detector "
          "also takes a hand or a box for a face now and then — the eye decides)")
    if empty:
        print("no face found at " + ", ".join(f"{t:g}" for t in empty) + " s — a turned head or a small face: look at "
              "those seconds with `sv zoom` on the person")
    record = os.path.splitext(os.path.abspath(a.video))[0] + ".json"
    people = (json.load(open(record)).get("people") if os.path.exists(record) else None) or 0
    fewer = [t for t, crops in rows if 0 < len(crops) < people]
    if fewer:
        print(f"fewer faces than the take's {people} people at " + ", ".join(f"{t:g}" for t in fewer) + " s — "
              "a person missing here is judged on `sv zoom` crops, not skipped")


def crop_name(v):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", v):
        raise argparse.ArgumentTypeError(f"{v!r}: one word, letters, digits, _ (bowl, mouth, flag)")
    return v


def box_of(v):
    """'0.1,0.2,0.3,0.4' → (x, y, w, h) as parts of the frame (argparse type of zoom --box)."""
    try:
        x, y, w, h = (float(p) for p in v.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{v!r}: x,y,w,h as parts of the frame, e.g. 0.3,0.4,0.25,0.2")
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 - x + 1e-9 and 0 < h <= 1 - y + 1e-9):
        raise argparse.ArgumentTypeError(f"{v!r}: x,y,w,h as parts of the frame (0–1), the box inside it")
    return x, y, w, h


def cmd_zoom(a):
    """One part of the frame, enlarged, at --fps between --from and --to: props (a bowl that melts, a cord that becomes a
    stick), a mouth against the voice, eyes against the lens, the flag at the edge."""
    if not os.path.exists(a.video):
        die(f"no {a.video}")
    take_or_free(a.video)
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        die("sv zoom needs Pillow")
    start, end = _span(a.video, a)
    x, y, w, h = a.box
    times = [round(start + k / a.fps, 3) for k in range(int((end - start) * a.fps) + 1)]
    tmp = tempfile.mkdtemp()
    try:
        shots = [(t, Image.open(f).copy()) for t, f in _frames_at(
            a.video, times, tmp, f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},scale=-2:240:flags=lanczos")]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not shots:
        die("no frame in that span")
    W, H, cols = shots[0][1].width, shots[0][1].height, min(len(shots), 8)
    sheet = Image.new("RGB", (cols * W, (len(shots) + cols - 1) // cols * H), "black")
    d = ImageDraw.Draw(sheet)
    for k, (t, im) in enumerate(shots):
        px, py = (k % cols) * W, (k // cols) * H
        sheet.paste(im, (px, py))
        d.rectangle((px, py, px + 50, py + 16), fill="black")
        d.text((px + 4, py + 3), f"{t:5.2f}s", fill="yellow")
    out = f"{os.path.splitext(a.video)[0]}.zoom-{a.name}-{start:g}-{end:g}.jpg"
    sheet.save(out, quality=88)
    print(out + f"  ({len(shots)} frames, {a.fps:g} per second)")


def spans_of(v):
    """'17-19.5' → [[17.0, 19.5]] (argparse type of add-job --line)."""
    try:
        out = [[float(x) for x in part.split("-")] for part in v.split(",") if part.strip()]
    except ValueError:
        out = []
    if not out or any(len(p) != 2 or not 0 <= p[0] < p[1] for p in out):
        raise argparse.ArgumentTypeError(f"{v!r}: take seconds as from-to, comma separated, e.g. 0-27.8")
    return out


def kept_take(record, what):
    """→ meta of a take that may go to the edit: verdict keep or post (`sv verdict`, resting on the judge's answer)."""
    meta = json.load(open(record))
    v = meta.get("verdict") or {}
    if v.get("verdict") not in ("keep", "post") or not v.get("keep"):
        die(f"{what}: verdict {v.get('verdict') or 'none'} — only a take with verdict keep goes to the edit")
    return meta


# The hero's line in the take's own sound. The edit lays the song's pause around these seconds, so they are where the voice
# sounds in this take, not the job's --line written before the shot: in one batch of reels the two differed in every
# reel by −0.5 … +1.15 s, and by ≈ 3 s in one of them. Sound alone cannot tell the line from a witness's chuckle, a knock
# of a thing in someone's hands or laughter running on, so the picture says where: the judge writes when the hero's lips
# say the line («Line: 17.3–17.7 s», references/review.md), and the line is the voice that starts inside those seconds —
# a sound before them is never the line. It may run on past the lips' end by LINE_LIPS_SLACK; a sound still going there
# is not cut in silence: the hand-off stops and the session listens. The take's
# sound holds the scene, the line and the laughter (the prompt bans music), so the level of the voice band is enough.
LINE_BAND = (300, 3400)   # Hz kept: the telephone voice band — speech stays, engine, road and wind rumble go
LINE_FRAME = 0.05         # s per level: a syllable lasts 0.1–0.3 s, so no word falls between two levels
LINE_OVER_FLOOR = 15      # dB a voice stands over the take's quiet (its 10th percentile)
LINE_UNDER_LOUD = 25      # dB under the take's loud (its 95th percentile) a voice still reaches
LINE_EDGE = 15            # dB under the voice threshold a word's soft start or end still belongs to it — never below
                          # halfway to the quiet
LINE_WORD_PAUSE = 0.25    # s: a shorter quiet is a pause between the line's words, a longer one ends the line
LINE_MIN = 0.15           # s: a shorter sound is a click or a clap, not a word
LINE_LIPS_SLACK = 0.6     # s the voice may sound past the lips' end the judge wrote: he reads lips at 5 frames a second,
                          # and in two paid takes the voice ran 0.4–0.6 s past them
RUNS_ON = "runs on"       # line_in_window's answer when the sound is still going at the lips' end + LINE_LIPS_SLACK


def voice_levels(video, sr=16000):
    """dB of the voice band per LINE_FRAME of the take's sound, decoded by ffmpeg; [] when the take has no sound."""
    if not shutil.which("ffmpeg"):
        die("handoff measures the line in the take's sound and needs ffmpeg — or give --line-at T0-T1")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", str(sr), "-af",
                          f"highpass=f={LINE_BAND[0]},lowpass=f={LINE_BAND[1]}", "-f", "s16le", "-"],
                         capture_output=True).stdout
    pcm = array.array("h", raw[:len(raw) // 2 * 2])
    if sys.byteorder == "big":
        pcm.byteswap()
    n = int(sr * LINE_FRAME)
    return [10 * math.log10(sum(x * x for x in pcm[i:i + n]) / n / 32768 ** 2 + 1e-12)
            for i in range(0, len(pcm) - n + 1, n)]


def line_in_window(levels, a0, b0):
    """→ (from s, to s) of the first voice that starts inside the lips window a0–b0; None when none starts there; RUNS_ON
    when that voice is still sounding at b0 + LINE_LIPS_SLACK. The thresholds come from the whole take; the line never
    starts before a0. The voice runs on across pauses between words (LINE_WORD_PAUSE) and ends at the first longer
    quiet."""
    if not levels:
        return None
    s = sorted(levels)
    floor, loud = s[len(s) // 10], s[len(s) * 95 // 100]
    on = max(floor + LINE_OVER_FLOOR, loud - LINE_UNDER_LOUD)
    edge = max(on - LINE_EDGE, (floor + on) / 2)
    i0, i1 = math.ceil(a0 / LINE_FRAME - 1e-9), min(len(levels), math.floor(b0 / LINE_FRAME + 1e-9))
    cap = min(len(levels), math.floor((b0 + LINE_LIPS_SLACK) / LINE_FRAME + 1e-9))
    i = i0
    while i < i1:
        if levels[i] < on:
            i += 1
            continue
        start, end, quiet, ended = i, i + 1, 0, False
        for k in range(i + 1, cap):
            if levels[k] >= on:
                end, quiet = k + 1, 0
            else:
                quiet += 1
                if quiet * LINE_FRAME >= LINE_WORD_PAUSE:
                    ended = True
                    break
        if (end - start) * LINE_FRAME >= LINE_MIN:
            if not ended and end >= cap and cap < len(levels):
                return RUNS_ON
            while start > i0 and levels[start - 1] >= edge:
                start -= 1
            while end < cap and levels[end] >= edge:
                end += 1
            return round(start * LINE_FRAME, 2), round(end * LINE_FRAME, 2)
        i = end
    return None


def voice_in_take(a, video, lips, manual, planned, what, label, name):
    """Where a spoken line sounds in the take: the voice that starts under the judge's lips («Line» / «Opening»),
    or the seconds the session heard itself (--line-at / --opening-at). → {t, end, how}; stops the hand-off when the
    voice cannot be found."""
    flag = f"--{what}-at"
    by_hand = f"hand the take off with {flag} T0-T1 (seconds you heard {name} in the take yourself) — recorded as manual"
    job = f"{a.job}/{a.n}"
    if manual:
        (t0, t1), = manual if len(manual) == 1 else die(f"{flag}: one span — the voice of {name}, e.g. 17.45-18.3")
        found = {"t": t0, "end": t1, "how": "manual"}
    elif lips == "none":
        die(f"{job}: the judge saw no {name} in this take («{label}: none») — a take without it goes back to step 7; if it "
            f"is there after all, {by_hand}")
    elif lips:
        got = line_in_window(voice_levels(video), *lips)
        if not got:
            die(f"{job}: no voice in the take's sound while the judge saw the lips say {name} ({lips[0]:g}–{lips[1]:g} s) "
                f"— the lips move without their voice, or the judge's seconds are off (look at `sv zoom` on the face "
                f"there); if you hear it, {by_hand}")
        if got == RUNS_ON:
            die(f"{job}: the voice that starts under the judge's lips ({lips[0]:g}–{lips[1]:g} s) runs on past them — "
                f"still sounding at {lips[1] + LINE_LIPS_SLACK:g} s (laughter running on?). Listen to the take there and "
                f"{by_hand}")
        found = {"t": got[0], "end": got[1], "how": "measured"}
    else:
        die(f"{job}: the take has {name}, and its verdict has no judge's seconds for it — the voice is measured only where "
            "the judge saw the lips say it. Record the verdict again with the judge's answer that has the line «"
            f"{label}: <from>–<to> s» (references/review.md, «Take judge»), or {by_hand}")
    plan = f"{planned[0]:.2f}–{planned[1]:.2f} s" if planned else f"none (no --{what} in the job)"
    print(f"{what}: planned {plan}; in the take {found['t']:.2f}–{found['end']:.2f} s, {found['how']}"
          + (f" under the judge's lips {lips[0]:g}–{lips[1]:g} s" if found["how"] == "measured" else "")
          + (f" (start {found['t'] - planned[0]:+.2f} s)" if planned else ""))
    return found


def find_cuts(video, level=0.3):
    """→ ([seconds of each cut], clip duration or None) by ffmpeg's scene score > level, a burst of scene changes
    (flicker, a flash) counted once; None when ffmpeg cannot read the clip."""
    if not shutil.which("ffmpeg"):
        return None
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", video, "-vf", f"select='gt(scene,{level})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    if r.returncode:
        return None
    cuts = []
    for c in (float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)):
        if not cuts or c - cuts[-1] >= 0.5:  # flicker or a flash gives a burst of scene changes: one cut per burst
            cuts.append(round(c, 2))
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    return cuts, (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else None)


PLAN_WINDOW, PLAN_SCORE = 0.4, 0.15   # s around a cut the draft has, and the scene score that confirms it there. Measured
# on two takes by the draft: their cuts score 0.24–1.0, every other frame at most 0.094; the cut after the
# blur of a passing car (21.92 s, a take from another model) scores 0.24 and the global 0.3 misses it


SEEK_LEAD = 1.0   # s read before the window: the scene score's first comparisons after a seek have no history and read
#                   0.11–0.15 on a plain frame (found in a code review; a straight pass reads ≤ 0.042 there)


def scene_peak(video, t, window=PLAN_WINDOW):
    """→ (second, scene score) of the biggest frame change within ±window of t, or None if ffmpeg reads nothing."""
    start = max(0.0, t - window - SEEK_LEAD)
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{start:.3f}", "-t", f"{t + window - start:.3f}", "-i", video,
                        "-vf", "select='gte(scene,0)',metadata=print:key=lavfi.scene_score", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    pts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    scores = [float(x) for x in re.findall(r"lavfi\.scene_score=([\d.]+)", r.stderr)]
    pairs = [(start + p, sc) for p, sc in zip(pts, scores) if abs(start + p - t) <= window and start + p - start > 0.3]
    return max(pairs, key=lambda x: x[1]) if pairs else None


def cuts_by_plan(video, planned):
    """The take's cuts (find_cuts), and every cut the draft has that the global score missed, confirmed by a local peak
    over PLAN_SCORE within PLAN_WINDOW of it. → (cuts, confirmed, missing) or None if ffmpeg cannot read the take."""
    found = find_cuts(video)
    if found is None:
        return None
    cuts, confirmed, missing = list(found[0]), [], []
    for t in planned:
        if any(abs(c - t) <= PLAN_WINDOW for c in cuts):
            continue
        peak = scene_peak(video, t)
        if peak and peak[1] >= PLAN_SCORE:
            cuts.append(round(peak[0], 2))
            confirmed.append(round(peak[0], 2))
        else:
            missing.append(t)
    return sorted(cuts), confirmed, missing


DRAFT_LEVEL = 0.1   # a grey draft cuts between flat shapes: its cuts scored 0.20–0.61 when measured, its other frames ≤ 0.03


def draft_cuts(draft):
    """→ (the draft's cuts, its length) — from the builder's record beside it when it describes these bytes
    (draft_record), else by the scene score at DRAFT_LEVEL; None if ffmpeg cannot read it."""
    found = find_cuts(draft, DRAFT_LEVEL)
    rec, errs = draft_record(draft)
    if not errs:
        return [round(float(c), 2) for c in rec["cuts"]], (found or [None, rec.get("seconds")])[1]
    return found                       # an older draft without a binding record: its cuts measured


def draft_report(take, draft):
    """The take against the 3D draft it was shot by, shot by shot: the draft's cuts, the take's cut beside each and
    the shift; a cut missing in the take or one the draft does not have. → (lines, take cuts, draft cuts) or None."""
    d = draft_cuts(draft)
    t = cuts_by_plan(take, d[0]) if d else None
    if not d or t is None:
        return None
    dcuts, (tcuts, confirmed, missing) = d[0], t
    lines = []
    for i, c in enumerate(dcuts, 1):
        near = [x for x in tcuts if abs(x - c) <= PLAN_WINDOW]
        lines.append(f"cut {i}: draft {c:.2f} s, take " + (f"{near[0]:.2f} s ({near[0] - c:+.2f})" +
                     (" — confirmed near the draft's cut" if near[0] in confirmed else "") if near else "— none"))
    extra = [x for x in tcuts if not any(abs(x - c) <= PLAN_WINDOW for c in dcuts)]
    worst = max([abs(x - c) for c in dcuts for x in tcuts if abs(x - c) <= PLAN_WINDOW] or [0])
    lines.append(f"AUTO draft: {len(dcuts) + 1} shots in the draft, {len(tcuts) + 1} in the take"
                 + (f"; missing in the take at {', '.join(f'{m:.2f}' for m in missing)} s" if missing else "")
                 + (f"; not in the draft at {', '.join(f'{x:.2f}' for x in extra)} s" if extra else "")
                 + (f"; every cut within {worst:.2f} s of the draft" if not missing and not extra else ""))
    return lines, tcuts, dcuts


def draft_sheet(take, draft, dcuts, stem, tmp, Image, ImageDraw, W=200):
    """One row a shot: the draft's frame and the take's frame at the middle of the shot — the same camera place, size
    and people's places? (the judge's sheet for a take by the draft)."""
    dur = (draft_cuts(draft) or [None, None])[1] or (dcuts[-1] + 2 if dcuts else 4)
    edges = [0.0] + list(dcuts) + [dur]
    rows = []
    for i, (a0, b0) in enumerate(zip(edges, edges[1:]), 1):
        mid, row = (a0 + b0) / 2, []
        for k, v in enumerate((draft, take)):
            f = os.path.join(tmp, f"draft{i}-{k}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{mid:.2f}", "-i", v, "-frames:v", "1", "-vf",
                            f"scale={W}:-2", f], check=False)
            if os.path.exists(f):
                row.append(Image.open(f))
        if len(row) == 2:
            rows.append((i, mid, row))
    if not rows:
        print("no frames of the draft and the take could be read — compare them on the sheets")
        return
    h = max(max(r[0].height, r[1].height) for _, _, r in rows)
    sheet = Image.new("RGB", (2 * W + 12, len(rows) * (h + 22)), "black")
    dr = ImageDraw.Draw(sheet)
    for j, (i, mid, row) in enumerate(rows):
        y = j * (h + 22)
        dr.text((4, y + 4), f"shot {i} at {mid:.1f}s: draft | take - same camera, size, places?", fill="yellow")
        sheet.paste(row[0], (0, y + 22))
        sheet.paste(row[1], (W + 12, y + 22))
    out = f"{stem}.draft.jpg"
    sheet.save(out, quality=88)
    print(out)


def keep_draft(clip, folder, n):
    """A copy of the draft and its record beside the take (<n>.draft.mp4, <n>.draft.json, ~1 MB): the judge and the
    hand-off compare the take with the draft it was shot by, even after the reel's draft is rebuilt in place."""
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, f"{n}.draft.mp4")
    shutil.copy2(clip, dst)
    side = os.path.splitext(clip)[0] + ".json"
    if os.path.exists(side):
        shutil.copy2(side, os.path.join(folder, f"{n}.draft.json"))
    return dst


def draft_of(video, given=None):
    """The 3D draft a take was shot by: --draft, or the `draft` of its take record (sv run, or another model's runner
    that writes the same record, of a --motion job). A draft rebuilt in place since the take is not the one it was shot by: None, and a line saying so."""
    if given:
        return given
    rec = os.path.splitext(os.path.abspath(video))[0] + ".json"
    try:
        meta = json.load(open(rec)) if os.path.exists(rec) else {}
    except ValueError:
        return None
    draft = meta.get("draft")
    if draft and meta.get("draft_sha256") and (not os.path.exists(draft) or sha256_file(draft) != meta["draft_sha256"]):
        print(f"{draft}: not the draft this take was shot by (changed or gone since) — no comparison with the draft")
        return None
    return draft


def cmd_handoff(a):
    """The take goes to the edit (video-edit reads `<reel>/handoff-sv.json`): the untouched take, its prompt and the
    judge's report in `<reel>/<dir>/`, and the hand-off file naming them,
    the seconds that go into the reel (from the verdict — one source), the opening line and the hero's line where their
    voices sound in the take, the cuts inside it and what it cost. A cartoon for the TV insert is a take of its own and
    passes the same judge and verdict. A voice not found stops the hand-off before anything is written."""
    record = take_record(a.job, a.n, a)
    meta = kept_take(record, f"{a.job}/{a.n}")
    if not os.path.exists(os.path.join(a.reel, "scenario.md")):
        die(f"{a.reel}: no scenario.md — give the reel folder itself (video-edit reads <reel>/handoff-sv.json)")
    video = record[:-5] + ".mp4"
    opening, has_line = voices(meta, meta["verdict"].get("opening_lips") or getattr(a, "opening_at", None))
    planned = (meta.get("line") or [None])[0]               # the job's --line, written before the shot: printed, never handed
    lips = meta["verdict"].get("lips")                      # the judge's «Line: …», kept by sv verdict
    line = voice_in_take(a, video, lips, getattr(a, "line_at", None), planned, "line", "Line", "the hero's line") \
        if lips or getattr(a, "line_at", None) or has_line or planned else None
    start = voice_in_take(a, video, meta["verdict"].get("opening_lips"), getattr(a, "opening_at", None),
                          (meta.get("opening") if opens_with_a_line(meta) else None), "opening", "Opening",
                          "the opening line") if opening else None
    cuts = find_cuts(video)
    draft = draft_of(video)
    if cuts is not None and draft and os.path.exists(draft):   # a take by the draft: its cuts are planned, to the frame
        rep = draft_report(video, draft)
        if rep:
            print("\n".join(rep[0]))
            cuts = (rep[1], cuts[1])
    if cuts is None:
        die(f"{a.job}/{a.n}: the cuts in the take could not be counted (ffmpeg) — video-edit reads them from the hand-off")
    shots = meta.get("shots") or 1
    print(f"cuts: {len(cuts[0])} in the take" + (f" at {', '.join(f'{c:.1f}' for c in cuts[0])} s" if cuts[0] else "")
          + f"; the job planned {shots} shot(s)" + ("" if len(cuts[0]) == shots - 1 else
                                                     " — the judge's sheets decide, the scene score misses soft cuts"))
    folder = os.path.join(a.reel, a.dir)
    os.makedirs(folder, exist_ok=True)

    def place(src, name):
        dst = os.path.join(folder, name)
        if os.path.exists(dst) and sha256_file(dst) != sha256_file(src):
            die(f"{dst} exists and is another file — hand off into a new folder (--dir take-r2, take-r3 …)")
        if not os.path.exists(dst):
            shutil.copy2(src, dst)
        return os.path.join(a.dir, name)

    out = {"take": place(record[:-5] + ".mp4", "take-raw.mp4"), "verdict": meta["verdict"]["verdict"],
           "keep": meta["verdict"]["keep"], "gates": os.path.join(a.dir, "gates.json"),
           "prompt": os.path.join(a.dir, "prompt.txt"),
           "spend_usd": {"take": meta.get("cost"), "approval": meta.get("approval"),
                         # which model was paid: the edit names it in the reel's notes and filters the take's sound by
                         # it (a take from another model was told as Seedance and its room sound cut to silence)
                         "model": meta.get("model") or (meta.get("request") or {}).get("model")}}
    before = 0.0                                           # the job's earlier paid takes: the reel paid for them too
    for fn in paid_attempts(os.path.dirname(record)):
        if fn != os.path.basename(record):
            try:
                before += float(json.load(open(os.path.join(os.path.dirname(record), fn))).get("cost") or 0)
            except (ValueError, OSError, TypeError):
                pass
    if before:
        out["spend_usd"]["takes_before"] = round(before, 4)
    with open(os.path.join(folder, "prompt.txt"), "w", encoding="utf-8") as f:
        f.write((meta.get("request") or {}).get("prompt", ""))
    v = meta["verdict"]                                    # the judge's answer and the user's words travel with the take
    write_json(os.path.join(folder, "gates.json"),
               {"take": os.path.abspath(record[:-5] + ".mp4"), "job": meta.get("job"), "n": meta.get("n"),
                **{k: v[k] for k in ("verdict", "note", "judge", "user", "lips", "opening_lips") if v.get(k)},
                **({"planned_line": planned} if planned else {})})
    if line:                                              # where the voice is in this take — never the planned --line
        out["line_in_take"] = line
    if start:
        out["opening_in_take"] = start
    out["cuts_in_take"] = cuts[0]
    if a.cartoon:
        crec = os.path.splitext(os.path.abspath(os.path.expanduser(a.cartoon)))[0] + ".json"
        if not (os.path.basename(crec)[:-5].isdigit() and os.path.exists(crec)):
            die(f"--cartoon {a.cartoon}: the cartoon is a take of its own — give its <job folder>/<n>.mp4 (its record "
                "n.json beside it)")
        cmeta = kept_take(crec, f"cartoon {a.cartoon}")
        out["cartoon"] = place(crec[:-5] + ".mp4", "cartoon.mp4")
        out["spend_usd"]["cartoon"] = cmeta.get("cost")
    path = os.path.join(a.reel, "handoff-sv.json")
    if os.path.exists(path):
        print(f"replacing {path} (was: {json.load(open(path)).get('take')})")
    write_json(path, out)
    print(f"{path}: {out['take']}, keep {out['keep']} — next: the video-edit skill")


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
        s.add_argument("--shots", type=int, help="shots inside the take, the scenario's count ('Shot 1 | 0-3 seconds', "
                       "'Cut to shot 2 | …'); 1 = the rare one-shot mode")
        s.add_argument("--rare", metavar="ROAD", choices=RARE_ROADS, help="a rare road, named by its file in references/ (cartoon, "
                       "continuation, singer, animate, ad; one-shot — one continuous shot); without it the prompt is the reel's main take: --audio, "
                       "--opening and several shots")
        s.add_argument("--line", type=spans_of, help="take seconds of the hero's one spoken line, at most 4 s, in "
                       "the segment with its {…} (`line` of handoff-cd.json) — handed to the edit")
        s.add_argument("--opening", type=float, help="second the opening line ends (opening.end of handoff-cd.json, "
                       "at most 3.5): it is said from 0 s, in the stage that starts at 0; 0 — no opening line, the "
                       "reel opens with the song")
        g = s.add_mutually_exclusive_group()
        g.add_argument("--audio", dest="audio", action="store_true", default=None, help="the clip keeps its own sound")
        g.add_argument("--no-audio", dest="audio", action="store_false")
        s.add_argument("--object", action="append", help="a thing every take of this reel shows (e.g. flag); repeatable")
        if name == "add-job":
            s.add_argument("--no-object", action="store_true", help="no required object (the default; kept for old commands)")
            s.add_argument("--model", help="a Seedance model of OpenRouter's catalogue, e.g. bytedance/seedance-2.5-flash "
                           "(default: the profile's model, else " + DEFAULT_MODEL + ")")
        s.add_argument("--aspect", choices=["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"],
                       help="frame format (default: the profile's aspect_ratio, else 9:16)")
        if name == "add-job":
            s.add_argument("--about", required=True)
            s.add_argument("--replace", action="store_true")
            s.add_argument("--resolution", choices=["480p", "720p"])
            s.add_argument("--seed", type=int)
            s.add_argument("--first-frame", help="image that becomes frame one (image-to-video)")
            s.add_argument("--last-frame", help="image the clip must end on (with or without --first-frame)")
            s.add_argument("--ref", action="append", help="reference image (character, product, place); repeatable")
            s.add_argument("--first-frame-from", help="an original clip of this model: its last frame starts the new clip")
            s.add_argument("--extend", help="the untouched previous take (mp4 as downloaded): goes in as Video 1, "
                           "the new clip continues after its last frame")
            s.add_argument("--video-url", help="HTTPS link to that same file, --extend's or --motion's (OpenRouter downloads "
                           "it; upload the file to any host you control — publishing a file is the user's step or needs "
                           "their yes)")
        s.add_argument("--audio-file", help="our song (vocal stem, 2–30 s) the singer lip-syncs: goes in as Audio 1")
        s.add_argument("--motion", metavar="DRAFT.mp4", help="the grey 3D draft of creative-director (previz-clean.mp4): goes in "
                       "as Video 1, the reference of the camera, the cuts and the blocking; the photo of the people goes in as "
                       "--ref (Image 1); no first frame (references/prompting.md, «By the 3D draft»)")
        if name == "add-job":
            s.add_argument("--audio-url", help="HTTPS link to that same audio file (OpenRouter downloads it)")
    s = sub.add_parser("price"); s.add_argument("job")
    s.add_argument("--attempts", type=int, help="attempts the user's yes should cover (default 1)")
    s = sub.add_parser("approve"); s.add_argument("name"); s.add_argument("usd", type=float); s.add_argument("--note", required=True)  # noqa: E702
    s.add_argument("--takes", type=int, default=1, help="takes this yes covers (default 1: one take per yes)")
    sub.add_parser("spend")
    s = sub.add_parser("run"); s.add_argument("job"); s.add_argument("--approval", required=True)
    s = sub.add_parser("fetch"); s.add_argument("job"); s.add_argument("n", type=int)
    s = sub.add_parser("checked"); s.add_argument("job"); s.add_argument("n", type=int)
    s.add_argument("--charged", type=float, required=True, help="what the user sees in Activity, 0 if nothing was charged")
    s = sub.add_parser("sheet"); s.add_argument("video"); s.add_argument("--fps", type=float, default=3)
    s.add_argument("--at", type=seconds_list, help="also one sheet of frames at these seconds, e.g. 3,7.5,11")
    s.add_argument("--draft", help="the 3D draft the take was shot by (default: the `draft` of its take record): the "
                   "cuts side by side and a sheet «draft | take» a shot a row, <mp4>.draft.jpg")
    s = sub.add_parser("verdict"); s.add_argument("job"); s.add_argument("n", type=int)
    s.add_argument("verdict", choices=VERDICTS); s.add_argument("--note", required=True)
    s.add_argument("--judge", help="the fresh judge's answer on this take; its first line: «<job>/<n>: OK», «… USER» or «… STOP»; "
                   "keep or post of a take with a line {…}: the second line «Line: 17.3–17.7 s» (its lips) or "
                   "«Line: none»; a rewrite needs none")
    s.add_argument("--user", help="the user's words — needed to keep a take the judge stopped, left to the user or that was rejected")
    for name in ("faces", "zoom"):
        s = sub.add_parser(name)
        s.add_argument("video")
        s.add_argument("--from", dest="start", type=float)
        s.add_argument("--to", dest="end", type=float)
        if name == "faces":
            s.add_argument("--every", type=float, default=1.0, help="seconds between moments")
        else:
            s.add_argument("--box", type=box_of, required=True, help="x,y,w,h as parts of the frame (0-1)")
            s.add_argument("--fps", type=float, default=5)
            s.add_argument("--name", default="box", type=crop_name, help="what the crop shows: bowl, mouth, eyes, flag …")
    s = sub.add_parser("handoff", help="hand a kept take to video-edit: <reel>/handoff-sv.json")
    for arg, kw in (("job", {}), ("n", {"type": int}), ("reel", {"help": "the reel folder (scenario.md is there)"}),
                    ("--dir", {"default": "take", "help": "folder in the reel for this take: take, take-r2 …"}),
                    ("--cartoon", {"help": "the cartoon take <job folder>/<n>.mp4 for a TV-screen insert, judged and "
                                   "kept like any take (references/cartoon.md)"}),
                    ("--line-at", {"type": spans_of, "help": "seconds of the line's voice you heard in the take yourself, "
                                   "e.g. 17.45-18.3 — when the measure under the judge's lips stops; recorded as manual"}),
                    ("--opening-at", {"type": spans_of, "help": "the same for the opening line, e.g. 0.2-2.4"})):
        s.add_argument(arg, **kw)
    a = ap.parse_args(argv)
    {"where": cmd_where, "lint": cmd_lint, "add-job": cmd_add_job, "price": cmd_price, "approve": cmd_approve,
     "spend": cmd_spend, "run": cmd_run, "fetch": cmd_fetch, "checked": cmd_checked, "sheet": cmd_sheet, "verdict": cmd_verdict,
     "faces": cmd_faces, "zoom": cmd_zoom, "handoff": cmd_handoff}[a.cmd](a)


if __name__ == "__main__":
    main()
