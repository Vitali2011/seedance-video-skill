#!/usr/bin/env python3
"""photo.py: reference photos for Seedance on ByteDance Seedream 5.0 Pro (OpenRouter) — hero faces, places, things.

  python3 photo.py lint <prompt.txt> --kind face|place|thing [--style phone|plain]
                                                       free: vendor limits + the realism rules (references/seedream-photos.md)
  python3 photo.py add <name> <prompt.txt> --kind face|place|thing --about "…" [--aspect 3:4] [--resolution 1K|2K]
                     [--ref IMG …] [--style phone|plain] [--replace]
                                                       lint, then save the photo job (<outputs>/photos/<name>/job.json)
  python3 photo.py price <name> [--attempts N]         free: the exact request, its list / worst-case price, the user's yes
  python3 photo.py run <name> --approval <name>        PAID: one image, saved byte for byte as <outputs>/photos/<name>/<n>.jpg
                                                       and its sha256 added to ~/.claude/seedance-video/photos.jsonl
  python3 photo.py checked <name> <n> --charged <usd>  close an attempt with no answer, with what the user sees in Activity
  python3 photo.py list                                every photo of the project: kind, size, cost, age, trusted or not

The user's yes is recorded and read the same way as for clips: `sv.py approve <name> <usd> --note …`, `sv.py spend` —
one ledger (~/.claude/seedance-video/spend.jsonl) for clips and photos. Reservation = list price × 1.25, settled with
OpenRouter's usage.cost. The key OPENROUTER_API_KEY is found by sv.py (environment, the project's .env, config.json)
and never printed. Request: POST https://openrouter.ai/api/v1/images (openrouter.ai/bytedance-seed/seedream-5-0-pro/
llms.txt). Standard library only. Vendor sources: references/vendor.md, «Seedream 5.0 Pro through OpenRouter».
"""

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sv  # noqa: E402

MODEL = "bytedance-seed/seedream-5-0-pro"
KINDS = (
    "face",
    "place",
    "thing",
    "insert",
)  # face shows / no people / no face / a still for editing, never a Seedance input
ASPECTS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9")
DEFAULT_ASPECT = {"face": "3:4", "place": "9:16", "thing": "9:16", "insert": "9:16"}
MAX_WORDS = 600  # vendor: «英文提示词不超过 600 词»
WORDS = (150, 250)  # our range: the main things first, the model loses details in long prompts
OPENING = "A still frame from an ordinary phone video"

# Words that order a glossy commercial portrait — even negated («no bokeh»): our realism research and prompting.md («How the model reads text»)
QUALITY = re.compile(
    (
        r"\b(photo ?realis\w*|hyper ?realis\w*|ultra ?realis\w*|realistic photo|cinematic|film look|\d+ ?k|hdr|"
        r"masterpiece|ultra ?detailed|highly detailed|best quality|high quality|award winning|professional photo\w*|"
        r"dslr|bokeh|(shallow )?(depth of field|dof)|sharp focus|portrait mode|blurr?(ed|y) background|"
        r"background blur\w*|studio (lit|light\w*|portrait)|soft ?box|rim (lit|light\w*)|back ?lit|back ?light\w*|"
        r"golden hour|warm amber|sun ?tanned|teal and orange|orange and teal|\d+ ?mm\b|f/\d|flawless|perfect skin|"
        r"porcelain|glowing skin|beautiful|handsome|gorgeous|stunning)\b"
    ).replace(" ", r"[- ]"),
    re.I,
)
WEIGHTS = re.compile(r"\(\s*[^():]+:\s*\d+(\.\d+)?\s*\)")  # «(word:1.3)» — Seedream does not read weights
NOT_ENGLISH = re.compile(r"[\u0400-\u04FF\u3040-\u30FF\u3400-\u9FFF]")
IN_FOCUS = re.compile(r"\b(background (is|stays) (in focus|sharp)|in focus too|everything (is|stays) in focus)\b", re.I)
TAIL = re.compile(r"no makeup, no beauty filter, no skin smoothing", re.I)
FLAWS = re.compile(
    r"\b(pores?|scars?|capillar\w+|freckles?|moles?|spots?|stubble|wrinkles?|lines|blemish\w*|"
    r"peeling|sunburn\w*|bags under)\b",
    re.I,
)
PEOPLE = re.compile(
    r"\b(man|woman|men|women|person|people|boy|girl|child|kids?|baby|guy|lady|teen\w*|mom|dad|mother|father|crowd|"
    r"singer|audience|he|she)\b",
    re.I,
)
RESOLUTIONS = ("1K", "2K")


def photo_check(text, kind, style="phone"):
    """→ (errors, warnings) of a Seedream prompt. Errors are rules with a source; warnings — weigh them."""
    errs, warns = [], []
    words = len(text.split())
    if words > MAX_WORDS:
        errs.append(f"{words} words — the vendor takes up to {MAX_WORDS} English words")
    if NOT_ENGLISH.search(text):
        errs.append(
            "not English: we write Seedream prompts in English (the vendor reads Chinese and English; details of "
            "an American scene are named more precisely in English)"
        )
    if WEIGHTS.search(text):
        errs.append(f"weights {WEIGHTS.search(text).group(0)!r}: Seedream does not read «(word:1.3)» — plain sentences")
    if style == "plain":
        return errs, warns
    q = sorted({m.group(0).lower() for m in QUALITY.finditer(text)})
    if q:
        errs.append(
            f"{', '.join(q)}: quality and studio words order the glossy portrait, even negated — name the "
            "device, the light and the flaws instead (references/seedream-photos.md, «Prompt»)"
        )
    if not text.lstrip().startswith(OPENING):
        errs.append(
            f"start with «{OPENING}, recorded by …»: the vendor advises «视频静帧画面» for pictures meant for "
            "video, and the device sets the lens, focus and framing"
        )
    if kind in ("face", "thing", "insert") and not IN_FOCUS.search(text):
        errs.append(
            "say «The background is in focus too: …» with 2–3 ordinary things: a blurred background is the "
            "signature of a portrait lens"
        )
    if kind == "face":
        if not TAIL.search(text):
            errs.append("end with «No makeup, no beauty filter, no skin smoothing»: Seedream has no negative field")
        if len(FLAWS.findall(text)) < 3:
            warns.append(
                "fewer than 3 skin flaws named as things (pores on the nose, a scar through the eyebrow, broken "
                "capillaries): «natural skin texture» comes out an even pattern over the whole face"
            )
        if not re.search(r"normal human eyes", text, re.I):
            warns.append("no «normal human eyes»")
    if kind == "place" and not re.search(r"\bno (people|one)\b", text, re.I):
        warns.append("a place picture has no people: say «No people» (animate.md, «Pictures on the input»)")
    named = PEOPLE.search(re.sub(r"\bno (people|one|person|faces?)\b", "", text, flags=re.I))
    if (
        kind in ("place", "thing")
        and named
        and not re.search(
            r"\b(face is out of the frame|no faces?|faces? out of "
            r"(the )?frame|from the neck down)\b",
            text,
            re.I,
        )
    ):
        warns.append(
            f"«{named.group(0)}» in a picture of kind {kind}: if a face can show, it is kind "
            "face (text only, 1K); otherwise say where the frame cuts («from the neck down»)"
        )
    if not re.search(r"\bLight:", text):
        warns.append(
            "no «Light: …» sentence — name one flat everyday source (overcast daylight, a ceiling tube), or the "
            "model sets a soft side light"
        )
    if not re.search(r"faint digital noise", text, re.I):
        warns.append("no «faint digital noise in the shadows»: a phone frame always has noise in the dark")
    if not re.search(r"muted colou?rs", text, re.I):
        warns.append("no «natural slightly muted colours»")
    if not re.search(r"no text", text, re.I):
        warns.append("no «No text, no logos»")
    lo, hi = WORDS
    if not lo <= words <= hi:
        warns.append(f"{words} words — we write {lo}–{hi}: the main things in the first sentences")
    return errs, warns


def folder_of(ws, name):
    return os.path.join(ws["outputs"], "photos", name)


def load_job(ws, name):
    path = os.path.join(folder_of(ws, name), "job.json")
    return json.load(open(path)) if os.path.exists(path) else sv.die(f"no photo job {name!r} ({path})")


def own_ledger_guard(ws):
    if (ws["prof"].get("generator") or {}).get("run"):
        sv.die(
            "this project runs its own generator with its own spend ledger — `sv approve` refuses here, so photos "
            "have no yes to spend; ask the user where photos of this project are paid"
        )


def endpoint_prices():
    data = json.loads(sv.http("GET", f"images/models/{MODEL}/endpoints", timeout=60))
    eps = data.get("endpoints") or data.get("data", {}).get("endpoints") or []
    return eps[0]["pricing"] if eps else sv.die(f"OpenRouter lists no endpoint for {MODEL}")


def list_price(pricing, resolution, refs):
    """1K = the plain output_image row, 2K = its «high_resolution» variant; each input image has its own row."""
    out = [
        p
        for p in pricing
        if p.get("billable") == "output_image" and (p.get("variant") == "high_resolution") == (resolution == "2K")
    ]
    if len(out) != 1:
        sv.die(f"{MODEL}: cannot read the {resolution} price from the catalogue ({pricing})")
    inp = [p for p in pricing if p.get("billable") == "input_image"]
    if refs and not inp:
        sv.die(f"{MODEL}: no input_image price in the catalogue")
    return float(out[0]["cost_usd"]) + refs * (float(inp[0]["cost_usd"]) if inp else 0)


def job_errors(job):
    """What a hand-edited job.json can break before money: the script prices only what it knows."""
    if (
        job.get("kind") not in KINDS
        or job.get("resolution") not in RESOLUTIONS
        or job.get("aspect_ratio") not in ASPECTS
        or job.get("model") != MODEL
    ):
        return [
            f"job.json has a kind, resolution, aspect or model this script does not price (edited by hand?) — {job}"
        ]
    if job["kind"] == "face" and (job.get("refs") or job["resolution"] != "1K"):
        return ["a face job with a reference or above 1K (edited by hand?)"]
    return ref_errors(job["kind"], job.get("refs") or [])


def ref_errors(kind, refs):
    """A place or thing made from our face photo or an insert would carry that face into a picture Seedance takes
    without a face mark. Known by the reference's bytes (sv.photo_of), so a copy or a link of it is refused too."""
    if kind not in ("place", "thing"):
        return []
    out = []
    for r in refs:
        meta, _ = sv.photo_of(r) if os.path.exists(r) else (None, False)
        if meta and (meta.get("face") or meta.get("insert")):
            out.append(
                f"{r} is our {'face photo' if meta.get('face') else 'insert'} — a {kind} made from it carries the "
                "face into a Seedance input untrusted; give the face to the clip itself (sv.py add-job --ref), or make "
                f"the {kind} from text (references/seedream-photos.md, «Seedance trust»)"
            )
    return out


def request(job, dry):
    body = {
        "model": MODEL,
        "prompt": job["prompt"],
        "aspect_ratio": job["aspect_ratio"],
        "resolution": job["resolution"],
    }
    if job.get("refs"):
        body["input_references"] = [sv.image_part(r, dry) for r in job["refs"]]
    return body


def cmd_lint(a):
    errs, warns = photo_check(open(a.prompt, encoding="utf-8").read(), a.kind, a.style)
    for w in warns:
        print(f"warning: {w}")
    for e in errs:
        print(e)
    text = open(a.prompt, encoding="utf-8").read()
    print(f"{len(text.split())} words, kind {a.kind}; " + ("OK" if not errs else f"{len(errs)} problem(s)"))
    sys.exit(1 if errs else 0)


def cmd_add(a):
    if not re.fullmatch(r"[\w.-]+", a.name):
        sv.die(f"photo name {a.name!r}: letters, digits, '.', '_', '-' only")
    ws = sv.workspace(a)
    text = open(a.prompt, encoding="utf-8").read().strip()
    errs, warns = photo_check(text, a.kind, a.style)
    if errs:
        sv.die("prompt does not pass lint:\n  " + "\n  ".join(errs))
    for w in warns:
        print(f"warning: {w}", file=sys.stderr)
    res = a.resolution or "1K"
    if a.kind == "face":
        if a.ref:
            sv.die(
                "a face is made from text only: Seedance trusts «Seedream 5.0 lite/pro/flash 文生图 得到的含人脸图片» — "
                "text-to-image; image-to-image from a face is not on that list. The same person in another scene is "
                "Seedance's job (the face photo as --ref of the clip), or a new face photo from text, or a picture "
                "with no face (references/seedream-photos.md, «Seedance trust»)"
            )
        if res != "1K":
            sv.die(
                "a face stays at 1K: the smallest Seedream size is already above the clip's frame, and a face picture "
                "cannot be downscaled afterwards without losing Seedance's trust"
            )
    folder = folder_of(ws, a.name)
    if os.path.exists(os.path.join(folder, "job.json")) and not a.replace:
        sv.die(f"photo job {a.name} exists — a new name, or --replace before any paid run")
    if a.replace and sv.paid_attempts(folder):
        sv.die(f"photo job {a.name} already has a paid attempt — its prompt is history; use a new name")
    job = {
        "kind": a.kind,
        "model": MODEL,
        "resolution": res,
        "aspect_ratio": a.aspect or DEFAULT_ASPECT[a.kind],
        "style": a.style,
        "about": a.about,
        "prompt": text,
    }
    if a.ref:
        job["refs"] = [os.path.abspath(os.path.expanduser(r)) for r in a.ref]
        for r in job["refs"]:
            sv.image_part(r, dry=True)
        errs = ref_errors(a.kind, job["refs"])
        if errs:
            sv.die("\n".join(errs))
    sv.write_json(os.path.join(folder, "job.json"), job)
    print(f"{a.name} saved to {folder}/job.json. Price (free): python3 {__file__} price {a.name}")


def cmd_price(a):
    ws = sv.workspace(a)
    job = load_job(ws, a.name)
    errs = job_errors(job)
    if errs:
        sv.die("\n  ".join(errs))
    body = request(job, dry=True)
    price = list_price(endpoint_prices(), job["resolution"], len(job.get("refs") or []))
    n = a.attempts if a.attempts is not None else 1
    print(f"POST {sv.OR_API}/images\n{json.dumps(body, indent=1, ensure_ascii=False)}")
    print(
        f"{a.name}: {job['kind']}, {job['resolution']} {job['aspect_ratio']} — list price ${price:.4f}, reserved at run "
        f"${sv.up_cents(price * sv.MARGIN):.2f} (OpenRouter /images/models, today)"
    )
    print(
        f"the user's yes for {n} attempt(s): ${sv.up_cents(sv.attempts_usd(price, n)):.2f} ({n - 1} × ${price:.4f} + "
        f"the last attempt's reserve ${price * sv.MARGIN:.4f}; rounded up to the cent)"
    )


CLOSE = (
    "{m} min after the start the user reads openrouter.ai/activity: `photo.py checked {name} {n} --charged <usd>`, "
    "0 if nothing was charged; the reservation stays until then"
)


def cmd_run(a):
    if not re.fullmatch(r"[\w.-]+", a.approval):
        sv.die(f"approval name {a.approval!r}: letters, digits, '.', '_', '-' only")
    ws = sv.workspace(a)
    own_ledger_guard(ws)
    job = load_job(ws, a.name)
    errs, _ = photo_check(job["prompt"], job["kind"], job.get("style", "phone"))
    if errs:
        sv.die("the job's prompt does not pass lint (edited by hand?) — nothing sent:\n  " + "\n  ".join(errs))
    errs = job_errors(job)
    if errs:
        sv.die("nothing sent:\n  " + "\n  ".join(errs))
    folder = folder_of(ws, a.name)
    opened = sv.open_attempts(folder)
    if opened:
        sv.die(
            f"{a.name}: attempt(s) {opened} are not settled, and a new run may pay twice: "
            + CLOSE.format(m=sv.WAIT_MIN, name=a.name, n="<n>")
        )
    dry = request(job, dry=True)
    worst = list_price(endpoint_prices(), job["resolution"], len(job.get("refs") or [])) * sv.MARGIN
    if a.approval not in sv._approvals():
        sv.die(
            f"approval {a.approval!r} not found — nothing sent. Ask the user for a yes with the amount (this photo "
            f"${worst / sv.MARGIN:.4f}, reserved ${sv.up_cents(worst):.2f}), then `sv.py approve {a.approval} <usd> "
            "--note …`"
        )
    key = sv.api_key(ws)
    body = request(job, dry=False)
    n = sv.next_n(folder)
    try:
        rid = sv.reserve(a.approval, worst, f"{ws['name']}/photos/{a.name}/{n} {MODEL} {job['resolution']}")
    except SystemExit:
        os.remove(os.path.join(folder, f"{n}.json"))
        raise
    record = os.path.join(folder, f"{n}.json")
    meta = {
        "photo": "seedream",
        "name": a.name,
        "n": n,
        "kind": job["kind"],
        "face": job["kind"] == "face",
        "insert": job["kind"] == "insert",
        "request": {**dry, "prompt": job["prompt"]},
        "approval": a.approval,
        "reservation": rid,
        "reserved": round(worst, 4),
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "posting": True,
    }
    sv.write_json(record, meta)
    print(f"{a.name}/{n}: sending (reserved ${worst:.4f}), usually under a minute, up to 5", file=sys.stderr)
    try:
        r = json.loads(sv.http("POST", "images", key, body, timeout=300))
    except SystemExit as stop:
        code = re.search(r"POST /images: HTTP (\d{3}) ", str(stop.code))
        if code and int(code.group(1)) in sv.NOT_CREATED:
            sv.settle(a.approval, rid, 0, f"photos/{a.name}/{n} refused, HTTP {code.group(1)}: nothing billed")
            meta.update(posting=False, status="refused", cost=0, error=str(stop.code)[:600])
            sv.write_json(record, meta)
            sv.die(
                f"{stop.code}\n{a.name}/{n}: refused, nothing billed, the reservation is released — fix the cause, "
                "then run again"
            )
        sv.die(
            f"{stop.code}\n{a.name}/{n}: this answer does not prove nothing was made, it MAY have been charged. "
            + CLOSE.format(m=sv.WAIT_MIN, name=a.name, n=n)
        )
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        sv.die(
            f"{a.name}/{n}: no answer ({e}). It MAY have been charged. " + CLOSE.format(m=sv.WAIT_MIN, name=a.name, n=n)
        )
    cost = sv.bill_of((r.get("usage") or {}).get("cost"))
    item = (r.get("data") or [{}])[0]
    raw = base64.b64decode(item["b64_json"]) if item.get("b64_json") else None
    if raw is None and item.get("url"):
        try:
            with urllib.request.urlopen(item["url"], timeout=120) as f:
                raw = f.read()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            item = {**item, "download_error": str(e)}
    if not raw:
        # a bill closes the attempt at that bill; an answer we cannot read proves nothing, so it stays reserved
        meta.update(posting=False, status="no image", cost=cost, error=json.dumps({**r, "data": [item]})[:600])
        sv.write_json(record, meta)
        if cost is not None:
            sv.settle(a.approval, rid, cost, f"photos/{a.name}/{n} no image, billed ${cost}")
            sv.die(f"{a.name}/{n}: no image in the answer, billed ${cost} — {meta['error'][:200]}")
        sv.die(
            f"{a.name}/{n}: no image and no cost in the answer ({meta['error'][:200]}) — it MAY have been charged. "
            + CLOSE.format(m=sv.WAIT_MIN, name=a.name, n=n)
        )
    ext = "png" if "png" in (item.get("media_type") or "") else "jpg"
    out = os.path.join(folder, f"{n}.{ext}")
    with open(out + ".part", "wb") as f:  # the vendor's bytes as they came: no re-save, no resize, no metadata strip
        f.write(raw)
    os.replace(out + ".part", out)
    created = r.get("created")
    meta.update(
        posting=False,
        status="completed",
        cost=cost,
        file=out,
        sha256=sv.sha256_file(out),
        c2pa=b"c2pa" in raw[: 4 * 1024 * 1024],
        created=(
            datetime.fromtimestamp(created, timezone.utc)
            if isinstance(created, (int, float))
            else datetime.now(timezone.utc)
        ).isoformat(timespec="seconds"),
    )
    sv.write_json(record, meta)
    try:
        sv.index_photo(meta)  # before the money: settle may stop the script (a bill above the reservation)
    finally:
        if cost is None:
            print(
                f"no cost in the answer — the worst case stays reserved. "
                f"{CLOSE.format(m=sv.WAIT_MIN, name=a.name, n=n)}",
                file=sys.stderr,
            )
        else:
            sv.settle(a.approval, rid, cost, f"photos/{a.name}/{n}")
    print(
        f"{out}\ncost ${cost}. Show it to the user now: what it is and what is not checked yet. "
        f"Never edit or re-save it; in a clip: sv.py add-job … --ref {out}"
    )


def cmd_checked(a):
    sv.cmd_checked(argparse.Namespace(project=a.project, job=os.path.join("photos", a.name), n=a.n, charged=a.charged))


def trust_of(meta, now=None, file=None):
    """What `list` says about a photo (`file`: where it lies now, the record's path by default). The gate itself is
    sv.seedance_input_error, run on every picture of a clip."""
    if meta.get("insert"):
        return "still insert for editing — never a Seedance input"
    if not meta.get("face"):
        return "no face — no trust needed"
    file = file or meta["file"]
    if os.path.exists(file) and sv.sha256_file(file) != meta["sha256"]:
        return "bytes changed since Seedream made it — Seedance will not take this file"
    why = sv.face_untrusted(meta, now)
    if why:
        return why
    days = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(meta["created"])).days
    return f"{days} day(s) old: Seedance trusts it up to {sv.TRUST_DAYS}, untouched, copies and links included"


def cmd_list(a):
    ws = sv.workspace(a)
    root = os.path.join(ws["outputs"], "photos")
    rows = 0
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        folder = os.path.join(root, name)
        for fn in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if fn.endswith(".json") and fn[:-5].isdigit():
                meta = json.load(open(os.path.join(folder, fn)))
                rows += 1
                state = (
                    trust_of(meta, file=os.path.join(folder, os.path.basename(meta["file"])))
                    if meta.get("status") == "completed"
                    else meta.get("status")
                )
                print(f"{name}/{fn[:-5]}: {meta.get('kind')} ${meta.get('cost')} {meta.get('file', '')} — {state}")
    print(f"{rows} photo attempt(s) in {root}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--project", help="project folder with .claude/seedance-video/profile.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("lint", "add"):
        s = sub.add_parser(name)
        if name == "add":
            s.add_argument("name")
        s.add_argument("prompt")
        s.add_argument(
            "--kind",
            choices=KINDS,
            required=True,
            help="face = a face shows (text only, 1K); place = no people; thing = object, clothes, body without a face; "
            "insert = a still the edit shows as is (a face and input images allowed), never a Seedance input",
        )
        s.add_argument(
            "--style",
            choices=["phone", "plain"],
            default="phone",
            help="phone = the realism rules; plain = vendor limits only (a drawn or 3D style)",
        )
        if name == "add":
            s.add_argument("--about", required=True)
            s.add_argument("--aspect", choices=ASPECTS, help="default: face 3:4, place and thing 9:16")
            s.add_argument("--resolution", choices=["1K", "2K"], help="default 1K; a face only 1K")
            s.add_argument("--ref", action="append", help="input image (place and thing only); repeatable")
            s.add_argument("--replace", action="store_true")
    s = sub.add_parser("price")
    s.add_argument("name")
    s.add_argument("--attempts", type=int)
    s = sub.add_parser("run")
    s.add_argument("name")
    s.add_argument("--approval", required=True)
    s = sub.add_parser("checked")
    s.add_argument("name")
    s.add_argument("n", type=int)
    s.add_argument("--charged", type=float, required=True)
    sub.add_parser("list")
    for s in sub.choices.values():  # --project after the command too (an eval: both runs tripped on the order)
        s.add_argument("--project", default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    {"lint": cmd_lint, "add": cmd_add, "price": cmd_price, "run": cmd_run, "checked": cmd_checked, "list": cmd_list}[
        a.cmd
    ](a)


if __name__ == "__main__":
    main()
