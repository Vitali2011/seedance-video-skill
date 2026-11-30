#!/usr/bin/env python3
"""sv.py: vendor rules, style pack, project hook, add-job — no network, no ffmpeg.

  python3 -m pytest scripts -q     (from the skill's folder)
"""
import unittest.mock
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sv  # noqa: E402

ONE = """Mark: a 52-year-old White man, stocky, short grey hair, a plain blue sweater.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 20 seconds, filmed by his wife on her phone.
Scene: a plain dining room. Behind him are a plain wall and a shelf. Flat overhead light only.
0-4 seconds: he eats, then looks up.
4-12 seconds: he goes still and listens.
12-20 seconds: he smiles, the corners of his mouth lift.
Camera: she stands still; the framing never moves and the camera never cuts.
Look: deep focus, the background behind him stays sharp; unretouched skin, visible pores; normal human eyes, no glowing eyes; he never looks into the lens.
One person in frame. No subtitles. No audio."""

TALK = """No music, no background score, no song, no melody, no humming.
Mark and Ann: a couple at a kitchen table.
Vertical 9:16 ordinary phone video, one continuous take of 20 seconds; the camera never cuts.
0-10 seconds: Ann says softly in natural American English: {Did you hear it?}
10-20 seconds: Mark says quietly in natural American English: {That was me.}
Each person appears once, no clones, no twins. Kitchen sounds only. No music, no song, no melody. No subtitles."""

SING = """Vertical 9:16 ordinary phone video, one continuous take of 10 seconds, filmed by a guest at a table near the stage.
The lead singer: a man in his late thirties with a short dark beard, a plain dark-grey shirt, a light acoustic guitar.
The bass player: a man in his forties in a plain black T-shirt, holding a dark bass guitar, at the right edge of the frame.
Audio references Audio 1 throughout. Audio 1 is the lead singer's voice. The lead singer lip-syncs while singing Audio 1: he sings exactly these words of Audio 1, nothing added and nothing skipped: "I always order a Roy Rogers, and your hand is first in line."
0-10 seconds: from the first frame to the last frame the lead singer keeps singing into the microphone; his jaw opens on the long vowels; he strums the guitar the whole time. The bass player plays with his mouth closed and does not sing.
Camera: held by hand at table height, steady, never cuts, never zooms.
Two people in frame; each person appears once, no clones, no twins. No subtitles."""


def ns(**kw):
    base = dict(duration=None, people=None, shots=None, audio=None, style=None, aspect=None, resolution=None, seed=None,
                first_frame=None, last_frame=None, ref=None, first_frame_from=None, extend=None, video_url=None,
                audio_file=None, audio_url=None, object=None, no_object=True, line=None, model=None, judge=None, user=None,
                motion=None,
                rare="test")   # a test prompt is no reel take; the main take's own tests pass rare=None
    return type("A", (), {**base, **kw})()


def run(text, prof=None, story=None, **kw):
    errs, warns, _ = sv.check(text, "-", None, prof or {}, story or {}, ns(**kw))
    return errs, warns


class Vendor(unittest.TestCase):
    def test_clean_one_take_passes(self):
        self.assertEqual(run(ONE)[0], [])

    def test_talk_passes(self):
        self.assertEqual(run(TALK, people=2, audio=True, opening=2.5)[0], [])

    def test_draft_header_line(self):
        errs, _ = run("# DRAFT — never sent\n" + ONE)
        self.assertTrue(any("'#'" in e for e in errs))

    def test_profile_line_limits(self):
        errs, _ = run(TALK, prof={"max_lines": 1}, people=2, audio=True)
        self.assertTrue(any("spoken lines" in e for e in errs))

    def test_phone_style(self):
        errs, _ = run(ONE.replace("she stands still", "handheld, she moves smoothly"), prof={"style": "phone"})
        self.assertTrue(any("'handheld'" in e for e in errs))
        self.assertTrue(any("gimbal" in e for e in errs))
        self.assertEqual(run(ONE, prof={"style": "phone"})[0], [])


class Project(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, ".claude", "seedance-video"))
        hook = os.path.join(self.d, "hook.py")
        open(hook, "w").write("import sys\nt=open(sys.argv[1]).read()\n"
                              "sys.exit(0) if 'speaker' in t else (print('missing: speaker'), sys.exit(1))\n")
        self.jobs = os.path.join(self.d, "jobs.json")
        json.dump({"jobs": {}}, open(self.jobs, "w"))
        self.prof = {"jobs_file": "jobs.json", "outputs": self.d, "defaults": {"resolution": "480p"},
                     "stories": {"r": {"lint": [sys.executable, hook, "{prompt}"]}}}
        json.dump(self.prof, open(os.path.join(self.d, sv.PROFILE_REL), "w"))
        self.pf = os.path.join(self.d, "p.txt")

    def add(self, text, job="J1", **kw):
        open(self.pf, "w").write(text)
        a = ns(**{"project": self.d, "job": job, "prompt": self.pf, "about": "t", "story": "r", "replace": False,
                  "first_frame_from": None, "no_object": "object" not in kw, **kw})
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_add_job(a)

    def test_project_hook_refuses(self):
        with self.assertRaises(SystemExit) as cm:
            self.add(ONE)
        self.assertIn("project: missing: speaker", str(cm.exception.code))
        self.assertEqual(json.load(open(self.jobs))["jobs"], {})

    def test_add_job_writes(self):
        self.add(ONE.replace("a shelf", "a shelf and a small speaker"))
        job = json.load(open(self.jobs))["jobs"]["J1"]
        self.assertEqual((job["duration"], job["resolution"], job["story"]), (20, "480p", "r"))
        self.assertIs(job["generate_audio"], False)   # vendor default is sound ON — always send it explicitly
        self.assertEqual(job["objects"], [])          # --no-object: an explicit choice

    def test_add_job_without_an_object_and_a_rejected_twin(self):
        text = ONE.replace("a shelf", "a shelf and a small speaker")
        open(self.pf, "w").write(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sv.cmd_add_job(ns(project=self.d, job="J1", prompt=self.pf, about="t", story="r", replace=False,
                              first_frame_from=None))
        os.makedirs(os.path.join(self.d, "J1"))
        sv.write_json(os.path.join(self.d, "J1", "1.json"), {"status": "completed", "verdict": {"verdict": "rewrite"}})
        with self.assertRaises(SystemExit) as cm:
            self.add(text, job="J2")
        self.assertIn("same prompt as job J1", str(cm.exception.code))

    def test_add_job_line_needs_sound_and_the_line(self):
        silent = ONE.replace("a shelf", "a shelf and a small speaker")
        with self.assertRaises(SystemExit) as cm:
            self.add(silent, line=[[10, 12]])
        self.assertIn("--line", str(cm.exception.code))
        talk = ("No music, no background score, no song, no melody, no humming. " + silent.replace(
            "12-20 seconds: he smiles, the corners of his mouth lift.",
            "12-20 seconds: he smiles and in natural American English says quietly: {That was me.}").replace(
            "No audio.", "Kitchen sounds only. No music, no song, no melody, no humming."))
        with contextlib.redirect_stderr(io.StringIO()):
            self.add(talk, line=[[12, 15]], audio=True)
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J1"]["line"], [[12, 15]])

    def test_add_job_line_is_one_short_span_at_the_line(self):
        silent = ONE.replace("a shelf", "a shelf and a small speaker")
        talk = ("No music, no background score, no song, no melody, no humming. " + silent.replace(
            "12-20 seconds: he smiles, the corners of his mouth lift.",
            "12-20 seconds: he smiles and in natural American English says quietly: {That was me.}").replace(
            "No audio.", "Kitchen sounds only. No music, no song, no melody, no humming."))
        for bad in ([[0, 3]], [[12, 20]], [[12, 14], [15, 17]]):   # not at the line; longer than 4 s; two spans
            with self.subTest(line=bad), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                self.add(talk, line=bad, audio=True)

    def test_add_job_keeps_the_reel_object(self):
        # the object gate accepts «na» only for a job without --object: the job must remember it
        self.add(ONE.replace("a shelf", "a shelf with a small speaker and a small American flag in a jar"), object=["flag"])
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J1"]["objects"], ["flag"])

    def test_replace_refused_after_paid_take(self):
        text = ONE.replace("a shelf", "a shelf and a small speaker")
        self.add(text)
        os.makedirs(os.path.join(self.d, "J1"))
        open(os.path.join(self.d, "J1", "1.json"), "w").write("{}")
        open(self.pf, "w").write(text)
        a = ns(project=self.d, job="J1", prompt=self.pf, about="t", story="r", replace=True, first_frame_from=None,
               no_object=True)
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_add_job(a)
        self.assertIn("already has a paid take", str(cm.exception.code))

    def test_replace_allowed_after_a_refusal_at_post(self):
        text = ONE.replace("a shelf", "a shelf and a small speaker")
        self.add(text)
        os.makedirs(os.path.join(self.d, "J1"))
        open(os.path.join(self.d, "J1", "1.json"), "w").write('{"status": "refused"}')    # no job, nothing billed
        open(self.pf, "w").write(text.replace("a shelf", "a low shelf"))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            sv.cmd_add_job(ns(project=self.d, job="J1", prompt=self.pf, about="t", story="r", replace=True,
                              first_frame_from=None, no_object=True))
        self.assertIn("a low shelf", json.load(open(self.jobs))["jobs"]["J1"]["prompt"])

    TWO = """Mark: a 52-year-old White man, stocky, short grey hair, a plain blue sweater.
Vertical 9:16 realistic film, 2 shots in 20 seconds, flat overhead light.
Scene: a plain dining room with a shelf and a small speaker.
Shot 1, 0-10 seconds: wide shot, camera static; he sits at the table and eats.
Cut to shot 2, 10-20 seconds: close shot, camera static; he looks up and smiles.
One person in frame. No subtitles. No audio."""

    def test_several_shots_need_a_picture(self):
        with self.assertRaises(SystemExit) as cm:
            self.add(self.TWO, people=1, shots=2, duration=20, audio=False, style="plain")
        self.assertIn("--shots 2 and no picture", str(cm.exception.code))
        img = os.path.join(self.d, "scene.png")
        open(img, "wb").write(b"\x89PNG\r\n\x1a\n")
        self.add(self.TWO, people=1, shots=2, duration=20, audio=False, style="plain", first_frame=img)
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J1"]["shots"], 2)

    def test_a_reference_image_keeps_its_place_in_the_order(self):
        pics = []
        for name in ("place.png", "hero.png"):
            pics.append(os.path.join(self.d, name))
            open(pics[-1], "wb").write(b"\x89PNG\r\n\x1a\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.add(self.TWO, people=1, shots=2, duration=20, audio=False, style="plain", ref=pics)
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J1"]["refs"], pics)  # --ref order = Image 1, Image 2
        self.assertNotIn("no picture", err.getvalue())

    def test_first_frame_must_be_original_clip(self):
        text = ONE.replace("a shelf", "a shelf and a small speaker")
        with self.assertRaises(SystemExit) as cm:
            self.add(text, first_frame_from=os.path.join(self.d, "frame.png"))
        self.assertIn("original clip", str(cm.exception.code))
        clip = os.path.join(self.d, "1.mp4")
        open(clip, "wb").write(b"x")
        self.add(text, job="J2", first_frame_from=clip)
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J2"]["first_frame_clip"], clip)

    def test_unknown_story(self):
        with self.assertRaises(SystemExit):
            sv.story_of(self.prof, "nope")


MODEL = {"id": "bytedance/seedance-2.5", "supported_resolutions": ["480p", "720p"],
         "supported_aspect_ratios": ["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"],
         "supported_sizes": ["854x480", "752x560", "640x640", "560x752", "480x854", "992x432", "1280x720", "1112x834",
                             "960x960", "834x1112", "720x1280", "1470x630"],
         "supported_durations": list(range(4, 31)), "supported_frame_images": ["first_frame", "last_frame"],
         "pricing_skus": {"video_tokens": "0.0000107", "video_tokens_with_video_input": "0.0000064"}}


class ModelReading(unittest.TestCase):
    """Warnings for what the model misreads (references/prompting.md, «How the model reads text»)."""

    def warns_of(self, extra):
        _, warns = run(ONE.replace("Scene: a plain dining room.", "Scene: a plain dining room. " + extra), duration=20)
        return " | ".join(warns)

    def test_sides_in_two_systems(self):
        self.assertIn("two systems", self.warns_of("The camera is to Diane's left; the shelf is at the right edge of the frame."))
        self.assertIn("two systems", self.warns_of("We see her left side; the stove is in the right half of the frame."))
        self.assertNotIn("two systems", self.warns_of("He faces the right edge of the frame; the shelf is at the left edge."))
        self.assertNotIn("two systems", self.warns_of("The camera is to his left."))   # one system only
        # a ring on a hand is not a layout: no clash with frame sides (paid prompts had it)
        self.assertNotIn("two systems", self.warns_of("A ring on his left hand; the cup is in the lower left of the frame."))
        # a good paid prompt warned before forearm/finger/thumb/palm were on the list
        self.assertNotIn("two systems", self.warns_of("A small handbag on her left forearm; a hand reaches in from the left edge."))
        self.assertNotIn("two systems", self.warns_of("A ring on her left ring finger, a coin on her left palm, a cut on his "
                                                      "right thumb; the cup is at the right edge of the frame."))
        self.assertNotIn("two systems", self.warns_of("A plaster on his right index finger; the cup is at the left edge."))

    def test_relative_age_and_size(self):
        self.assertIn("does not compute", self.warns_of("His son, about twenty-five years younger than Mark, stands by."))
        self.assertIn("does not compute", self.warns_of("His son, about 25 years younger, stands by."))
        self.assertIn("does not compute", self.warns_of("A bow as wide as half the house."))
        self.assertNotIn("does not compute", self.warns_of("The shelf is in the right half of the frame."))
        self.assertNotIn("does not compute", self.warns_of("His son, a 45-year-old man, stands by."))

    def test_skill_md_has_no_argument_placeholders(self):
        # Claude Code replaces $0, $1 … in SKILL.md with the skill's arguments: a price written "$0,103" lost its "$0"
        import re
        text = open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read()
        self.assertEqual(re.findall(r"\$\d", text), [])


SAMPLES = os.path.join(HERE, "testdata")   # canon1–4 prompts from an audit against the vendor's canon


def example_bodies():
    """Every worked Seedance prompt in references/*.md (photo prompts excluded) — for the vendor's length limit."""
    import glob
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, "..", "references", "*.md"))):
        if not path.endswith("seedream-photos.md"):
            out += re.findall(r"```text\n(.*?)```", open(path, encoding="utf-8").read(), re.S)
    return out


def flags_kw(flags):
    """The settings of a `<!-- lint: … -->` line; what it leaves out is the script's default."""
    f = flags.split()

    def val(k, cast=str):
        return cast(f[f.index(k) + 1]) if k in f else None
    return {"duration": val("--duration", int), "people": val("--people", int), "shots": val("--shots", int),
            "opening": val("--opening", float), "rare": val("--rare"),
            "audio": "--audio" in f, "audio_file": val("--audio-file"), "aspect": val("--aspect"),
            "motion": val("--motion"), "line": [[float(x) for x in val("--line").split("-")]] if val("--line") else None,
            "object": [f[i + 1] for i, x in enumerate(f) if x == "--object"] or None}, val("--style")


class Canon(unittest.TestCase):
    """Short prompts written the vendor's way (canon1–4) — no service line is required as an error."""

    def lint_sample(self, name, flags=None):
        path = os.path.join(SAMPLES, name)
        kw, style = flags_kw(flags or open(path + ".flags").read())
        return sv.check(open(path + ".txt").read(), "-", None, {}, {"style": style}, ns(**kw))[:2]

    def test_canon_prompts_pass(self):
        for name in ("canon1", "canon2", "canon3", "canon4"):
            with self.subTest(name=name):
                self.assertEqual(self.lint_sample(name)[0], [])

    def test_canon_and_examples_are_inside_the_vendors_length(self):
        # the vendor's API page: «no more than … 1,000 English words»
        bodies = [open(os.path.join(SAMPLES, f"canon{k}.txt")).read() for k in range(1, 5)] + example_bodies()
        self.assertGreaterEqual(len(bodies), 10)
        for body in bodies:
            with self.subTest(start=body[:60]):
                self.assertLessEqual(len(body.split()), 1000)

    def test_vendor_time_label_forms_are_read(self):
        forms = {"plain": ("0-4 seconds:", "4-12 seconds:", "12-20 seconds:"),
                 "square": ("[0s-4s]", "[4s-12s]", "[12s-20s]"),
                 "round": ("(0s – 4s) |", "(4s – 12s) |", "(12s – 20s) |"),
                 "bar": ("Shot 1 | 0-4 seconds:", "Shot 1 | 4-12 seconds:", "Shot 1 | 12-20 seconds:"),
                 "shot-paren": ("Shot 1 (0-4 s):", "Shot 1 (4-12 s):", "Shot 1 (12-20 s):")}
        for name, (a, b, c) in forms.items():
            text = ONE.replace("0-4 seconds:", a).replace("4-12 seconds:", b).replace("12-20 seconds:", c)
            with self.subTest(form=name):
                self.assertEqual([(x, y) for x, y in sv.TIME_LABEL.findall(text)], [("0", "4"), ("4", "12"), ("12", "20")])
                self.assertEqual(len(sv.segments(text)), 3)                   # add-job --line finds its segment by these
                self.assertEqual(run(text)[0], [])

class Shots(unittest.TestCase):
    """Several shots in one take and the opening line said from its first frame (the reel's main take)."""

    SHOTS = ONE.replace("0-4 seconds:", "Shot 1 | 0-4 seconds:").replace("4-12 seconds:", "Cut to shot 2 | 4-12 seconds, as he looks up:") \
        .replace("12-20 seconds:", "Cut to shot 3 | 12-20 seconds, as he hears it:") \
        .replace("one continuous take of 20 seconds", "three shots").replace("the framing never moves and the camera never cuts",
                                                                            "locked-off camera")

    def test_the_shot_count_is_the_scenarios(self):
        self.assertEqual(run(self.SHOTS, shots=3)[0], [])
        self.assertTrue(any("--shots 4 and 3 shot label(s)" in e for e in run(self.SHOTS, shots=4)[0]))
        self.assertTrue(any("--shots 1, yet the text cuts" in e for e in run(self.SHOTS)[0]))
        self.assertTrue(any("'one continuous shot'" in e for e in
                            run(self.SHOTS.replace("three shots", "one continuous shot"), shots=3)[0]))

    def test_the_opening_line_is_said_in_the_stage_from_0(self):
        talk = self.SHOTS.replace("he eats, then looks up.", "he looks up and, in natural American English, says: {Who made this?}")
        self.assertEqual(run(talk, shots=3, audio=True, opening=2.5)[0], [])
        cases = {"ends by 3.5 s": dict(text=talk, opening=4.0, audio=True),
                 "needs --audio": dict(text=talk, opening=2.5, audio=False),
                 "has no line": dict(text=self.SHOTS, opening=2.5, audio=True)}
        for want, kw in cases.items():
            with self.subTest(want=want):
                errs = run(kw.pop("text"), shots=3, **kw)[0]
                self.assertTrue(any(want in e for e in errs), errs)


    def test_a_forgotten_opening_is_caught_from_the_prompt(self):
        """A {…} from 0 s in a take with its own voice is the opening line: without --opening the job keeps none and
        the paid take cannot go to the edit (found in a code review). The prompt alone decides, not a file beside it."""
        talk = self.SHOTS.replace("he eats, then looks up.", "he looks up and, in natural American English, says: {Who made this?}")
        self.assertTrue(any("is the opening line — give --opening" in e for e in run(talk, shots=3, audio=True)[0]))
        self.assertEqual(run(talk, shots=3, audio=True, opening=2.5)[0], [])
        self.assertFalse(any("opening line" in e for e in run(talk, shots=3, audio=True, aspect="16:9")[0]))  # cartoon
        self.assertTrue(any("--duration 12, yet the last stage ends at 20 s" in e
                            for e in run(talk, shots=3, audio=True, opening=2.5, duration=12)[0]))  # forgotten length

    def test_the_reels_main_take_has_its_voice_its_opening_and_shots(self):
        """Without --rare the prompt is the reel's main take: a forgotten --opening or --shots is a free lint error, not
        a paid take the edit refuses (found in a code review); `sv run` checks it again with the job's own flags."""
        talk = self.SHOTS.replace("he eats, then looks up.", "he looks up and, in natural American English, says: {Who made this?}")
        main = dict(rare=None, audio=True, shots=3, opening=2.5)
        self.assertEqual(run(talk, **main)[0], [])
        cases = {"no --opening: the main take": dict(main, text=self.SHOTS, opening=None),   # no opening line at all
                 "no --audio: the main take": dict(main, text=self.SHOTS, audio=False, opening=None),
                 "--shots 1: the main take": dict(main, text=ONE, shots=None, opening=None, audio=False)}
        for want, kw in cases.items():
            with self.subTest(want=want):
                errs = run(kw.pop("text"), **kw)[0]
                self.assertTrue(any(want in e for e in errs), errs)
        self.assertEqual(run(self.SHOTS, rare="cartoon", audio=True, shots=3)[0], [])       # a rare road says so
        job = {"duration": 20, "people": 1, "shots": 3, "generate_audio": True, "opening": [0.0, 2.5]}
        self.assertEqual(sv.check(talk, "-", None, {}, {}, sv.job_flags(job))[0], [])   # the run's check, not a refusal


    def test_opening_0_is_a_reel_the_song_opens(self):
        """--opening 0: the reel opens with the song and nobody speaks first (the start may alternate —
        the song from the first frame, or a line and then the song; the project's profile says which). No opening line
        is asked, the hero's line is counted alone, and a line no flag names is one too many."""
        main = dict(rare=None, audio=True, shots=3, opening=0.0)
        self.assertEqual(run(self.SHOTS, **main)[0], [])
        hero = self.SHOTS.replace("12-20 seconds, as he hears it: he smiles,",
                                  "12-20 seconds, as he hears it: he smiles and, in natural American English, says: {That was me.}")
        self.assertNotEqual(hero, self.SHOTS)
        self.assertEqual(run(hero, line=[[13.0, 14.5]], **main)[0], [])
        self.assertTrue(any("1 spoken line(s) {…}, the scenario has 0" in e for e in run(hero, **main)[0]))
        self.assertTrue(any("the line itself as {…}" in e for e in run(self.SHOTS, line=[[13.0, 14.5]], **main)[0]))
        two = hero.replace("he eats, then looks up.", "he looks up and, in natural American English, says: {Who made this?}")
        self.assertTrue(any("2 spoken line(s) {…}, the scenario has 1 (the hero’s line, --line)" in e
                            for e in run(two, line=[[13.0, 14.5]], **main)[0]))
        # a line in the stage from 0 s is the opening line, whatever --line says: lint reads it as the judge's brief
        # does (a code review: the judge wrote «Opening: …» and the verdict locked a take lint had passed)
        talk = self.SHOTS.replace("Shot 1 | 0-4 seconds:", "Shot 1 | 0-4 seconds: he, in natural American English, says: {Who made this?}")
        self.assertNotEqual(talk, self.SHOTS)
        first = "--opening 0 and a line {…} in the stage from 0 s"
        self.assertTrue(any(first in e for e in run(talk, **main)[0]))
        self.assertTrue(any(first in e for e in run(talk, line=[[2.5, 3.5]], **main)[0]))
        self.assertTrue(any("ends by 3.5 s" in e for e in run(talk, **{**main, "opening": -1.0})[0]))
        # the forgotten flag names both ways out
        said = run(self.SHOTS, **{**main, "opening": None})[0]
        self.assertTrue(any("no --opening: the main take" in e and "--opening 0" in e for e in said), said)


class Unperformable(unittest.TestCase):
    """Asks the models leave unplayed (references/motion.md): moves in time with the music, a bitten lip, a phone's
    screen as a thing of the picture. One scene shot on two video models: the old man asked
    to «bob his head» sat with one face for 7.5 s, the lip was not bitten, «the screen lights her thumb» lit the phone's
    back. One function for `sv lint` and creative-director's previz.py."""

    # the asks of the paid takes, word for word and in their plain variants
    CAUGHT = {"rhythm": ("Norm drives on, nodding along.", "Norm bobs his head a little, squinting at the road.",
                         "squinting at the road and bobbing his head a little to a beat", "she sways to the music",
                         "he taps his foot in time with the wipers' beat".replace("the wipers' beat", "the music"),
                         "her head starts nodding gently", "Dad drums the wheel to the beat", "they clap along",
                         "he nods along to the radio", "she taps along to the chorus", "He nods in time.",
                         "she taps her foot to the music", "pats the wheel on every beat", "she sways to\nthe music",
                         "Bobs his head.", "Norm moves his head to the beat of the music",
                         "No one speaks; Norm bobs his head.", "he keeps nodding proudly at Brooke"),
              "lip": ("she looks down at the phone, bites her lower lip and presses her thumb on it.",
                      "biting her lip, she watches him", "bites down on her lip", "bites her\nlower lip"),
              "screen": ("she taps its screen with her left thumb.", "The screen lights her thumb brighter.",
                         "the phone's screen glows", "she looks at the tablet screen",
                         "She puts the phone on the TV console and taps the phone's screen.",
                         "The TV is off. Katie picks up her phone and taps its screen.")}
    # plain English that three code-review rounds saw refused by a looser pattern: none of it is an ask
    PLAYED = ("Norm steers with small movements of the wheel, leaning toward the windshield.",
              "he nods once and turns back to the road", "she nods at him and grins", "Norm's nod stops",
              "she presses her lips together and presses her left thumb on the phone.",
              "her left hand keeps the phone upright at her chest, its back to the camera",
              "he drums both palms on his knees", "she walks along the fence", "the balloons sway in the wind",
              "living people who blink, breathe and sway a little with the car",
              "he arrives just in time to see her laugh", "after a beat he turns to her",
              "Chris gets up and dances to the music, both arms out", "they dance to the beat",
              "the song sings «nodding along to the radio» and Norm turns to her",
              "Everything on screen is real: living people",
              "The TV is a large plain black flat-screen high on the far wall; its screen glows one flat, even, pale blue.",
              "he slowly turns back to the TV, his eyes going up to the screen.", "The TV is on. Its screen glows blue.",
              "a window screen rattles in the wind", "she bites into the pie, crumbs on her lips",
              "Bob turns his head to Katie.", "Bob comes along with the cake.", "Stephanie turns with the song sheet",
              "Rocky leans to the music stand", "he nods once on the song's line", "nodding toward the door, he grins",
              "he stops nodding and looks at her", "he presses the play button on the boombox",
              "an old music player on the shelf", "she taps on the screen door", "No subtitles or text on the screen.",
              "with a beat of silence", "Strictly exclude: plastic CG, glossy overexposed CG.",
              "he walks to the beat-up truck", "she taps on the music box", "She steps to the music stand",
              "Grandpa steps into the kitchen just in time for dinner", "He stamps and taps the snow off his feet",
              "Katie lowers the phone and shows Norm the paper cup", "the wipers keep time",
              "Dad claps Ron on the shoulder and they walk along to the garage",
              "Mom steps slowly along, searching.", "Grandpa sits on a rock and hums along.",
              "she sits on the top step, singing along", "the arms sway the sign from side to side",
              "He taps on the tuner knob of the old radio", "Katie nods gently toward the door", "he nods slowly, once",
              "she taps it with her finger, nodding with pride")

    def test_what_is_caught_and_what_is_played(self):
        key = {"rhythm": "in time with the music", "lip": "a bitten lip", "screen": "a phone's screen"}
        for kind, phrases in self.CAUGHT.items():
            for ph in phrases:
                with self.subTest(caught=ph):
                    got = sv.unperformable(ph)
                    self.assertEqual(len(got), 1, got)
                    self.assertIn(key[kind], got[0])
                    self.assertIn("references/", got[0])              # the error names the rule's home
        for ph in self.PLAYED:
            with self.subTest(played=ph):
                self.assertEqual(sv.unperformable(ph), [])

    def test_words_of_a_spoken_line_do_not_count(self):
        for said in ("{Stop nodding along to the beat.}", '"She bites her lip when she lies."',
                     "“Look at the phone screen.”"):
            with self.subTest(said=said):
                self.assertEqual(sv.unperformable(f"Katie, laughing, says: {said}"), [])
        self.assertEqual(len(sv.unperformable("Katie bites her lip and says: {Stop nodding along.}")), 1)

    def test_lint_refuses_them_before_the_money(self):
        for ask, key in (("he eats, nodding along.", "in time with the music"),
                         ("he eats, biting his lip.", "a bitten lip"),
                         ("he eats; the phone's screen lights up.", "a phone's screen")):
            with self.subTest(ask=ask):
                text = ONE.replace("he eats, then looks up.", ask)
                self.assertNotEqual(text, ONE)
                self.assertTrue(any(key in e for e in run(text)[0]))
        self.assertEqual(run(ONE)[0], [])

    def test_the_paid_take_as_it_was_written(self):
        """The two asks of the paid prompt put back into the sample: lint stops both."""
        sample = open(os.path.join(SAMPLES, "motion-car.txt"), encoding="utf-8").read()
        as_shot = sample.replace("presses her lips together and presses", "bites her lower lip and presses") \
            .replace("Norm squints at the road ahead", "Norm bobs his head a little, squinting at the road ahead")
        got = sv.unperformable(as_shot)
        self.assertEqual(sv.unperformable(sample), [])
        self.assertEqual([("bobs his head" in got[0]), ("bites her lower lip" in got[1]), len(got)], [True, True, 2])


class RareAndLine(unittest.TestCase):
    """What the first reel of the multi-shot road and its code review found: a rare road is
    named from a list, the job keeps it and `sv run` checks the prompt with the job's own flags; `lint` knows --line as
    `add-job` does, and a main take says as many lines as the scenario has."""

    TALK = Shots.SHOTS.replace("he eats, then looks up.",
                               "he looks up and, in natural American English, says: {Who made this?}")
    TWO = TALK.replace("12-20 seconds, as he hears it: he smiles,",
                       "12-20 seconds, as he hears it: he smiles and, in natural American English, says: {That was me.}")

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.pf = os.path.join(self.d, "p.txt")
        self.ws = {"root": None, "base": self.d, "prof": {}, "name": "x", "outputs": self.d,
                   "jobs_file": os.path.join(self.d, "jobs.json")}
        self.old = (sv.workspace, sv.open_attempts)
        sv.workspace = lambda a: self.ws

    def tearDown(self):
        sv.workspace, sv.open_attempts = self.old

    def lint(self, text, *flags):
        open(self.pf, "w").write(text)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), self.assertRaises(SystemExit) as cm:
            sv.main(["lint", self.pf, "--duration", "20", "--shots", "3", "--audio", "--opening", "2.5", *flags])
        return cm.exception.code, out.getvalue()

    def test_a_rare_road_is_one_of_the_list(self):
        self.assertEqual(self.lint(self.TALK)[0], 0)
        self.assertEqual(self.lint(self.TALK, "--rare", "cartoon")[0], 0)
        code, out = self.lint(self.TALK, "--rare", "carton")          # a typo would skip the main take's checks
        self.assertEqual(code, 2)
        self.assertIn("invalid choice", out)
        for path in __import__("glob").glob(os.path.join(HERE, "..", "references", "*.md")):
            for flags in re.findall(r"<!-- lint: (.*?) -->", open(path, encoding="utf-8").read()):
                with self.subTest(file=os.path.basename(path), flags=flags):
                    self.assertIn(flags_kw(flags)[0]["rare"], (None, *sv.RARE_ROADS))

    def test_lint_knows_the_heros_line_as_add_job_does(self):
        self.assertEqual(self.lint(self.TWO, "--line", "13-14.5")[0], 0)
        code, out = self.lint(self.TWO)                                # the second line forgotten in the flags
        self.assertEqual(code, 1)
        self.assertIn("2 spoken line(s) {…}, the scenario has 1", out)
        code, out = self.lint(self.TALK, "--line", "13-14.5")          # --line, and the prompt says one line
        self.assertIn("1 spoken line(s) {…}, the scenario has 2", out)
        code, out = self.lint(self.TWO, "--line", "2-3")               # inside the opening
        self.assertIn("starts before the opening line ends", out)
        code, out = self.lint(self.TWO, "--line", "13-19")             # longer than 4 s
        self.assertIn("at most 4 s", out)

    def add(self, text, **kw):
        open(self.pf, "w").write(text)
        base = dict(duration=20, shots=3, audio=True, first_frame=None, ref=[__file__])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                unittest.mock.patch.object(sv, "image_part", lambda *x, **k: None):
            sv.cmd_add_job(ns(project=None, job="J", prompt=self.pf, about="t", story=None, replace=True,
                              **{**base, **kw}))
        return json.load(open(self.ws["jobs_file"]))["jobs"]["J"]

    def run_lint(self):
        """`sv run` up to the first step after its lint: → 'past lint' or the lint's refusal."""
        def past(folder):
            raise SystemExit("past lint")
        sv.open_attempts = past
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                self.assertRaises(SystemExit) as cm:
            sv.cmd_run(ns(project=None, job="J", approval="any"))
        return str(cm.exception.code)

    def test_the_job_keeps_its_road_and_its_line_and_run_checks_with_them(self):
        job = self.add(self.SILENT, rare="cartoon", audio=True, opening=None)
        self.assertEqual(job["rare"], "cartoon")                       # add-job stores the road
        self.assertEqual(self.run_lint(), "past lint")                 # run reads it back (job_flags)
        job = self.add(self.TWO, rare=None, opening=2.5, line=[[13.0, 14.5]])
        self.assertEqual(job["line"], [[13.0, 14.5]])
        self.assertEqual(self.run_lint(), "past lint")                 # the line too: two lines, two in the scenario
        doc = json.load(open(self.ws["jobs_file"]))
        doc["jobs"]["J"].pop("line")                                   # a job edited by hand loses its line
        sv.write_json(self.ws["jobs_file"], doc)
        self.assertIn("does not pass lint", self.run_lint())

    SILENT = Shots.SHOTS     # three shots, no opening line: a rare road, or the main take of a reel the song opens

    def test_a_job_the_song_opens_keeps_its_zero_and_run_checks_with_it(self):
        job = self.add(self.SILENT, rare=None, opening=0.0)
        self.assertEqual(job["opening"], [0.0, 0.0])                   # add-job keeps the zero, not «no flag»
        self.assertEqual(sv.job_flags(job).opening, 0.0)
        self.assertEqual(self.run_lint(), "past lint")
        doc = json.load(open(self.ws["jobs_file"]))
        doc["jobs"]["J"].pop("opening")                                # without it the same job is a forgotten opening
        sv.write_json(self.ws["jobs_file"], doc)
        self.assertIn("no --opening: the main take", self.run_lint())


class Examples(unittest.TestCase):
    """Every worked prompt in references/*.md passes lint with its own flags — the reel example, the task files'
    examples and the history samples alike."""

    def test_examples_pass_lint(self):
        import glob
        refs = os.path.join(HERE, "..", "references")
        total = 0
        for path in sorted(glob.glob(os.path.join(refs, "*.md"))):
            if path.endswith("seedream-photos.md"):                    # photo prompts: photo.py lints those
                continue
            text = open(path, encoding="utf-8").read()
            found = re.findall(r"<!-- lint: (.*?) -->\n```text\n(.*?)```", text, re.S)
            self.assertEqual(len(found), text.count("```text"), path)   # a block without its lint line fails here
            total += len(found)
            for flags, body in found:
                with self.subTest(file=os.path.basename(path), start=body[:60]):
                    kw, style = flags_kw(flags)
                    errs, warns, _ = sv.check(body, "-", None, {}, {"style": style}, ns(**kw))
                    self.assertEqual(errs, [])
                    # an author copies the nearest example, so none carries what the model misreads (prompting.md,
                    # «How the model reads text»)
                    self.assertEqual([w for w in warns if "two systems" in w or "does not compute" in w], [])
                    if style == "phone":     # a reel take is written by prompting.md, whatever file shows it
                        self.assertEqual([w for w in warns if "shares of the frame" in w], [])
                    self.assertEqual([w for w in warns if "recommended length" in w], [])
        self.assertGreaterEqual(total, 6)
        # the reel samples are prompts shot word for word, each named with its take length and the judge's word, so
        # they are not tidied up afterwards: they carry the project's object and a shot size by its word, no warning,
        # and what they hold against «everything in frame is alive» their note names after «Do not copy:»; made silent
        # the way prompting.md says (no {…}, «No audio.») the first still lints (references/prompting.md, «Worked examples»)
        reel = open(os.path.join(refs, "prompting.md"), encoding="utf-8").read()
        samples = re.findall(r"\n\*\*([^*]+)\*\*([^\n]*\n(?:[^\n]+\n)*?)\n<!-- lint: (.*?) -->\n```text\n(.*?)```", reel, re.S)
        self.assertEqual(len(samples), len(re.findall(r"<!-- lint: ", reel)))
        self.assertEqual(len(samples), 2)              # kitchen as shot, one shot; by the draft, five shots
        for title, note, flags, body in samples:
            with self.subTest(sample=title):
                if "not shot yet" not in note:                                         # a shot sample names
                    self.assertRegex(note, r"\(\d+ s take")                             # its take, e.g. (29 s take
                    self.assertRegex(note, r"judge: (OK|STOP)")                         # and the judge's word
                kw, style = flags_kw(flags)
                _, warns, _ = sv.check(body, "-", None, {}, {"style": style}, ns(**kw))
                self.assertIn("--object flag", flags)
                self.assertEqual(warns, [])
                for still in ("holds back a laugh", "shoulders shaking", "lips pressed together", "pressing her lips together",
                              "nodding", "thumb riffling"):
                    if still in body:
                        self.assertRegex(" ".join(note.split()), rf"Do not copy:[^.]*{still}")
        # an example with a first frame names the role in its own sentence, then what the frame sets (vendor «Keyframe Anchors»)
        for name in ("prompting.md", "animate.md"):
            for body in re.findall(r"```text\n(.*?)```", open(os.path.join(refs, name), encoding="utf-8").read(), re.S):
                if "first frame" in "\n".join(body.split("\n")[:2]):
                    self.assertRegex(body, r"(?m)^Use Image 1 as the first frame\.\n(This first frame defines |At the start: )")
        flags, body = re.search(r"<!-- lint: (.*?) -->\n```text\n(.*?)```", reel, re.S).groups()
        silent = re.sub(r",? and,? in natural American English[^{]*\{[^}]*\}", ".", body)
        silent = re.sub(r"(?m)^(Audio:|The sound includes).*$", "", silent) + "No audio. No subtitles.\n"
        self.assertNotIn("{", silent)
        errs, _, _ = sv.check(silent, "-", None, {}, {"style": "phone"},
                              ns(duration=flags_kw(flags)[0]["duration"], audio=False, object=["flag"]))
        self.assertEqual(errs, [])
        for t in ("Nobody at the table sings, claps or cheers",):                # the old moderation advice
            self.assertTrue(sv.silent_lips_errors(t, {"generate_audio": True}))
        self.assertNotIn("Nobody at the table sings", reel)


class Template(unittest.TestCase):
    """A reel take from a first frame: a template line left out is lint's find, not a reviewer round's
    (references/prompting.md, «Vendor template»)."""

    def body(self):
        reel = open(os.path.join(HERE, "..", "references", "prompting.md"), encoding="utf-8").read()
        return re.search(r"<!-- lint: .*? -->\n```text\n(.*?)```", reel, re.S).group(1)

    def errs(self, text, style="phone", **kw):
        kw = {"duration": 29, "people": 2, "audio": True, "object": ["flag"], **kw}
        e, w, _ = sv.check(text, "-", None, {}, {"style": style}, ns(**kw))
        return [x for x in e if x.startswith("template:")], w

    def test_the_sample_is_whole(self):
        self.assertEqual(self.errs(self.body())[0], [])

    def test_each_missing_line_is_named(self):
        b = self.body()
        cuts = {"At the start": re.sub(r"(?m)^At the start:.*\n", "", b),
                "Audio:": re.sub(r"(?m)^Audio:.*\n", "", b),
                "No subtitles": b.replace(" No subtitles.", ""),
                "the whole take": re.sub(r"(?m)^Nick, the whole take.*\n", "", b),
                "Do not swap": re.sub(r"(?m)^Keep Amy.*\n", "", b)}
        for word, text in cuts.items():
            with self.subTest(line=word):
                errs = self.errs(text)[0]
                self.assertEqual(len(errs), 1, errs)
                self.assertIn(word, errs[0])

    def test_a_hyphenated_name_has_its_whole_take_line(self):
        self.assertEqual(self.errs(self.body().replace("Nick", "Mary-Ann"))[0], [])

    def test_only_the_reel_road_is_held_to_it(self):
        b = re.sub(r"(?m)^At the start:.*\n", "", self.body())
        self.assertEqual(self.errs(b, style="plain")[0], [])
        no_frame = self.body().replace("Use Image 1 as the first frame.\n", "")
        errs, warns = self.errs(no_frame)
        self.assertEqual(errs, [])                                   # no refusal: the reviewer and step 1 own the stop
        self.assertTrue([w for w in warns if "no first frame" in w])
        self.assertFalse([w for w in self.errs(no_frame, people=0)[1] if "no first frame" in w])
        for other in ("Use Image 1 as the first frame of the video.", "Image 1 is the first frame.",
                      "The first frame is Image 1.", "Start from Image 1."):
            errs, _ = self.errs(self.body().replace("Use Image 1 as the first frame.", other))
            self.assertEqual(len(errs), 1, errs)                     # the role in other words is not the role
            self.assertIn("word for word", errs[0])
        late = self.body().replace(" No subtitles.", "").replace("Audio: only", "Audio: No subtitles. only")
        self.assertTrue([e for e in self.errs(late)[0] if "last line" in e])   # «No subtitles» closes the prompt
        silent = re.sub(r"(?m)^Audio:.*\n", "", self.body())
        self.assertTrue([e for e in self.errs(silent, audio=False)[0] if "No audio." in e])
        refs = no_frame + "Image 2 is the boy.\n"                    # a task with references keeps its own frame
        self.assertFalse([w for w in self.errs(refs)[1] if "no first frame" in w])


class Generator(unittest.TestCase):
    """Built-in generator without a profile: jobs outside git, price, request, spend gate — no network."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.home = tempfile.mkdtemp()
        self.old = (sv.HOME, os.getcwd())
        sv.HOME = self.home
        os.chdir(self.d)
        self.out = tempfile.mkdtemp()
        self.ws = {"root": None, "base": self.d, "prof": {}, "name": "x", "outputs": self.out,
                   "jobs_file": os.path.join(self.out, "jobs.json")}

    def tearDown(self):
        sv.HOME = self.old[0]
        os.chdir(self.old[1])

    def test_price_formula(self):
        # vendor: w × h × s × 24 / 1024 tokens; 480x854, 20 s → $2.06 at $0.0000107
        self.assertAlmostEqual(sv.list_price(MODEL, "480p", "9:16", 20), 2.057, places=2)
        self.assertEqual(sv.size_of(MODEL, "720p", "16:9"), (1280, 720))
        self.assertEqual(sv.size_of(MODEL, "480p", "1:1"), (640, 640))

    def test_request_with_frames_and_refs(self):
        img = os.path.join(self.d, "a.png")
        open(img, "wb").write(b"\x89PNG")
        job = {"prompt": "p", "duration": 8, "aspect_ratio": "16:9", "first_frame": img, "last_frame": img, "refs": [img]}
        p = sv.build(self.ws, "J", job, dry=False)
        self.assertEqual([f["frame_type"] for f in p["frame_images"]], ["first_frame", "last_frame"])
        self.assertTrue(p["input_references"][0]["image_url"]["url"].startswith("data:image/png;base64,"))
        sv.check_request(p, MODEL)
        with self.assertRaises(SystemExit):
            sv.check_request({**p, "duration": 40}, MODEL)

    def test_spend_gate(self):
        with self.assertRaises(SystemExit):
            sv.reserve("nope", 1.0, "t")
        sv.cmd_approve(ns(name="ok", usd=3.0, note="t", takes=20))
        rid = sv.reserve("ok", 2.5, "t")
        with self.assertRaises(SystemExit):
            sv.reserve("ok", 1.0, "t")       # 2.5 + 1.0 > 3.0
        sv.settle("ok", rid, 2.0, "t")
        sv.reserve("ok", 1.0, "t")           # settled 2.0 + 1.0 fits
        with self.assertRaises(SystemExit):
            sv.cmd_approve(ns(name="ok", usd=5.0, note="t"))   # a name is used once
        sv.cmd_approve(ns(name="tight", usd=1.0, note="t", takes=20))
        rid = sv.reserve("tight", 0.5, "t")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sv.settle("tight", rid, 0.6, "t")                   # cost above its reservation stops the run
        with self.assertRaises(SystemExit):
            sv.reserve("tight", 0.1, "t")                       # and the approval takes no more reservations

    def test_a_video_input_never_bills_below_the_vendor_minimum(self):
        # BytePlus pricing: 480p 16:9, 5 s out on 2-4 s of input — $0.553; the 480p table: 12 s out → 192 150 tokens
        self.assertAlmostEqual(sv.list_price(MODEL, "480p", "16:9", 5, 3), 0.553, places=3)
        self.assertAlmostEqual(sv.list_price(MODEL, "480p", "16:9", 12, 4), 192150 * 0.0000064, places=3)
        self.assertAlmostEqual(sv.list_price(MODEL, "480p", "16:9", 8, 8), 0.983808, places=4)    # our bills: above it
        self.assertEqual([sv.billed_seconds(0, s) for s in (4, 5, 8, 9, 30)], [7, 9, 14, 15, 50])  # the table's rows

    def test_attempt_numbers_are_claimed_atomically(self):
        self.assertEqual([sv.next_n(self.out), sv.next_n(self.out)], [1, 2])

    def test_add_job_without_profile(self):
        pf = os.path.join(self.d, "p.txt")
        open(pf, "w").write(ONE)
        old = sv.workspace
        sv.workspace = lambda a: self.ws
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                sv.cmd_add_job(ns(project=None, job="J1", prompt=pf, about="t", story=None, replace=False, style="phone",
                                  aspect="9:16"))
        finally:
            sv.workspace = old
        job = json.load(open(self.ws["jobs_file"]))["jobs"]["J1"]
        self.assertEqual((job["duration"], job["aspect_ratio"], job["generate_audio"], job["style"]), (20, "9:16", False, "phone"))

    def test_project_folder_without_profile_works_like_no_profile(self):
        d = tempfile.mkdtemp()
        folder = os.path.join(d, "my-film")
        os.makedirs(folder)
        self.assertEqual(sv.find_profile(folder), (None, {}))
        ws = sv.workspace(ns(project=folder))
        self.assertEqual((ws["root"], ws["prof"], ws["name"]), (None, {}, "my-film"))
        self.assertEqual(ws["outputs"], os.path.expanduser("~/Movies/seedance/my-film"))

    def test_default_outputs_outside_the_repo(self):
        ws = sv.workspace(ns(project=None))
        self.assertTrue(ws["outputs"].startswith(os.path.expanduser("~/Movies/seedance/")))
        self.assertFalse(ws["jobs_file"].startswith(ws["base"] + os.sep))


class ModelFlag(unittest.TestCase):
    """`sv add-job --model`: a take on another Seedance model of the catalogue, without editing the jobs file by hand
    (two sessions did that to shoot on the fast model)."""
    CATALOGUE = json.dumps({"data": [{"id": "bytedance/seedance-2.5"}, {"id": "bytedance/seedance-2.5-flash"},
                                     {"id": "google/veo-3.1"}]})

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.pf = os.path.join(self.d, "p.txt")
        open(self.pf, "w").write(ONE)
        self.ws = {"root": None, "base": self.d, "prof": {}, "name": "x", "outputs": self.d,
                   "jobs_file": os.path.join(self.d, "jobs.json")}
        self.asked = []
        self.old = (sv.workspace, sv.http)
        sv.workspace = lambda a: self.ws
        sv.http = lambda method, path, **kw: (self.asked.append((method, path)), self.CATALOGUE)[1]

    def tearDown(self):
        sv.workspace, sv.http = self.old

    def add(self, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_add_job(ns(project=None, job="J", prompt=self.pf, about="t", story=None, replace=True, **kw))
        return json.load(open(self.ws["jobs_file"]))["jobs"]["J"]

    def test_a_model_of_the_catalogue_is_written_into_the_job(self):
        self.assertEqual(self.add(model="bytedance/seedance-2.5-flash")["model"], "bytedance/seedance-2.5-flash")
        self.assertEqual(self.asked, [("GET", "videos/models")])               # the catalogue, nothing paid
        self.assertEqual(sv.build(self.ws, "J", self.add(model="bytedance/seedance-2.5-flash"), dry=True)["model"],
                         "bytedance/seedance-2.5-flash")                       # price and run read the job's model

    def test_without_the_flag_the_default_model_and_no_network(self):
        self.assertEqual(self.add()["model"], sv.DEFAULT_MODEL)
        self.assertEqual(self.asked, [])

    def test_an_unknown_model_is_refused_with_the_list(self):
        with self.assertRaises(SystemExit) as cm:
            self.add(model="bytedance/seedance-9")
        self.assertIn("bytedance/seedance-2.5-flash", str(cm.exception.code))  # what the catalogue has
        self.assertFalse(os.path.exists(self.ws["jobs_file"]))

    def test_a_model_the_price_formula_does_not_know_is_refused(self):
        with self.assertRaises(SystemExit) as cm:
            self.add(model="google/veo-3.1")
        self.assertIn("Seedance", str(cm.exception.code))
        self.assertEqual(self.asked, [])


class PriceAttempts(unittest.TestCase):
    """sv price --attempts N: the amount of the user's yes — catalogue mocked, no network."""

    def price_out(self, job, attempts):
        out = tempfile.mkdtemp()
        ws = {"root": None, "base": out, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "j.json")}
        sv.write_json(ws["jobs_file"], {"jobs": {"J": job}})
        old = (sv.workspace, sv.model_info)
        sv.workspace, sv.model_info = (lambda a: ws), (lambda m: MODEL)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                sv.cmd_price(ns(project=None, job="J", attempts=attempts))
        finally:
            sv.workspace, sv.model_info = old
        return buf.getvalue()

    def test_yes_for_n_attempts(self):
        job = {"prompt": "p", "duration": 20, "aspect_ratio": "9:16"}
        price = sv.list_price(MODEL, "480p", "9:16", 20)
        self.assertIn(f"yes for 1 take(s): ${sv.up_cents(price * 1.25):.2f}", self.price_out(job, None))   # default 1
        self.assertIn(f"yes for 3 take(s): ${sv.up_cents(2 * price + price * 1.25):.2f}", self.price_out(job, 3))

    def yes_of(self, out):
        return float(re.search(r"yes for \d+ take\(s\): \$([\d.]+)", out).group(1))

    def test_yes_never_below_the_reserve(self):
        # 4 s 9:16 480p: list $0.4112, reserve $0.514 — «$0.51» rounded down and the run refused
        job = {"prompt": "p", "duration": 4, "aspect_ratio": "9:16"}
        price = sv.list_price(MODEL, "480p", "9:16", 4)
        out = self.price_out(job, 1)
        self.assertGreaterEqual(self.yes_of(out), price * sv.MARGIN)
        self.assertIn("reserved at run $0.52", out)
        old = sv.model_info
        sv.model_info = lambda m: MODEL
        try:
            for dur in range(4, 31):
                for aspect in ("9:16", "16:9", "1:1"):
                    price = sv.list_price(MODEL, "480p", aspect, dur)
                    for n in (1, 2, 3):
                        with self.subTest(dur=dur, aspect=aspect, n=n):
                            yes = self.yes_of(self.price_out({"prompt": "p", "duration": dur, "aspect_ratio": aspect}, n))
                            self.assertGreaterEqual(yes + 1e-9, (n - 1) * price + price * sv.MARGIN)
        finally:
            sv.model_info = old

    def test_own_generator_says_attempts_are_counted_there(self):
        d = tempfile.mkdtemp()
        ws = {"root": d, "base": d, "prof": {"generator": {"dry_run": "true {job}", "run": "true"}}, "name": "x",
              "outputs": d, "jobs_file": os.path.join(d, "j.json")}
        old = sv.workspace
        sv.workspace = lambda a: ws
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit):
                sv.cmd_price(ns(project=None, job="J", attempts=3))
        finally:
            sv.workspace = old
        self.assertIn("own generator counts the amount", buf.getvalue())

    def test_long_continuation_reserves_every_attempt(self):
        job = {"prompt": "p", "duration": 10,
               "extend": {"clip": "c.mp4", "url": "https://x/c.mp4", "seconds": 8.0, "aspect": "16:9"}}
        price = sv.list_price(MODEL, "480p", "16:9", 10, input_s=8)
        self.assertIn(f"yes for 2 take(s): ${sv.up_cents(2 * price * 1.25):.2f}", self.price_out(job, 2))
        short = {**job, "duration": 8}
        p8 = sv.list_price(MODEL, "480p", "16:9", 8, input_s=8)
        self.assertIn(f"yes for 2 take(s): ${sv.up_cents(p8 + p8 * 1.25):.2f}", self.price_out(short, 2))

    def test_attempts_below_one_refused(self):
        with self.assertRaises(SystemExit):
            sv.attempts_usd(1.0, 0)


class SheetAt(unittest.TestCase):
    """sv sheet --at: one extra sheet of frames at the given seconds (synthetic clip, ffmpeg lavfi)."""

    def test_at_sheet(self):
        import shutil as sh
        if not (sh.which("ffmpeg") and sh.which("ffprobe")):
            self.skipTest("no ffmpeg")
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("no Pillow")
        d = tempfile.mkdtemp()
        self.addCleanup(sh.rmtree, d, True)
        clip = os.path.join(d, "t.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=480x854:rate=24:duration=4",
                        "-pix_fmt", "yuv420p", clip], check=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sv.main(["sheet", clip, "--at", "0.5,2,3.5,9"])
        self.assertTrue(os.path.exists(os.path.join(d, "t.at.jpg")))
        self.assertIn("no frame at 9 s", buf.getvalue())
        from PIL import Image
        self.assertEqual(Image.open(os.path.join(d, "t.at.jpg")).width, 3 * 216)   # three frames inside the clip

    def test_at_parsing(self):
        self.assertEqual(sv.seconds_list("3,7.5,11"), [3.0, 7.5, 11.0])
        for bad in ("a,b", "", "-1"):
            with self.subTest(bad=bad), self.assertRaises(Exception):
                sv.seconds_list(bad)


class SkillFile(unittest.TestCase):
    SKILL = os.path.join(HERE, "..", "SKILL.md")

    def test_description_fits_1024(self):
        import re
        head = open(self.SKILL, encoding="utf-8").read().split("---")[1]
        m = re.search(r"^description:\s*>?-?\s*\n((?:[ \t]+.*\n?)+)", head, re.M)
        desc = " ".join(x.strip() for x in m.group(1).splitlines())
        self.assertLessEqual(len(desc), 1024)

    def test_named_files_exist(self):
        import re
        text = open(self.SKILL, encoding="utf-8").read()
        text = re.sub(r"skills/[\w-]+/\S+", "", text)  # a path inside another skill is that skill's file, not this one's
        named = sorted(set(re.findall(r"\b((?:references/[\w.-]+\.md)|(?:scripts/[\w.-]+\.py))", text)))
        self.assertTrue(named)
        missing = [p for p in named if not os.path.exists(os.path.join(HERE, "..", p))]
        self.assertEqual(missing, [])


class ProfileFormat(unittest.TestCase):
    """The profile format stays as projects wrote it (a cartoon project: jobs_file "", generator without fetch,
    style "3d-family", a story without lint)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.d, ".claude", "seedance-video"))
        self.prof = {"project": "kc", "outputs": os.path.join(self.d, "raw"), "jobs_file": "", "style": "3d-family",
                     "generator": {"dry_run": "true {job}", "run": "true {job} {approval}"},
                     "stories": {"family-film": {"about": "a film", "status": "tested"}}}
        json.dump(self.prof, open(os.path.join(self.d, sv.PROFILE_REL), "w"))

    def test_fields_read_as_before(self):
        ws = sv.workspace(ns(project=self.d))
        self.assertEqual(ws["jobs_file"], os.path.join(self.d, "raw", "jobs.json"))   # "" = not set
        self.assertIsNone(sv.project_cmd(ws, "fetch"))                                # no fetch: built-in fetch
        self.assertEqual(sv.project_cmd(ws, "dry_run", job="J", resolution="480p"), "true J")
        story = sv.story_of(ws["prof"], "family-film")
        self.assertEqual(sv.project_errors(ws["root"], story, "-"), [])                # a story without lint
        errs, _, _ = sv.check(ONE, "-", ws["root"], ws["prof"], story, ns())
        self.assertEqual(errs, [])                                                    # unknown style: no style pack
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            sv.cmd_where(ns(project=self.d))
        self.assertIn("project commands", buf.getvalue())


class CutPairs(unittest.TestCase):
    """The frames shown around a cut stay inside the clip (a cut in the last 0.1 s used to ask ffmpeg for a frame past
    the end, which writes nothing, and the sheet crashed)."""

    def test_after_frame_inside_the_clip(self):
        before, after = sv.pair_times(19.98, 20.04)
        self.assertAlmostEqual(before, 19.83); self.assertAlmostEqual(after, 19.99)

    def test_ordinary_cut(self):
        before, after = sv.pair_times(11.0, 20.04)
        self.assertAlmostEqual(before, 10.85); self.assertAlmostEqual(after, 11.1)


class PilotDefects(unittest.TestCase):
    """Two defects of a pilot room take: phones in frame look
    unnatural; a climb-down and a turn over the shoulder packed into ~2 s broke the boy (prompting.md)."""

    # an excerpt of the paid pilot prompt: its lines with the call and the phone, and the two packed segments
    PILOT_R = (
        "In the evening Dad films from behind the couch: his four-year-old son kneels on it in a toy pilot cap, watching "
        "the TV high on the wall, while Mom kneels by the packed suitcase at the door, on a video call with Grandma; an "
        "ordinary phone video, one continuous wide shot of the whole room.\n"
        "0-4 seconds: from the very first frame the boy is already kneeling on the couch, leaning forward, chin up, "
        "staring up at the TV; Mom holds her phone upright at chest height, its back toward the boy so Grandma can see "
        "him, and watches him on its screen, her eyes down on the phone, smiling.\n"
        "4-6 seconds: suddenly, with a loud gasp, the boy scrambles forward off the seat and hops down onto his feet on "
        "the rug between the couch and the TV, his head well below the TV.\n"
        "6-8 seconds: he twists his head and shoulders back over his left shoulder toward Dad, looking at Dad's face just "
        "to the side of the phone, never into the lens, his face seen three-quarter, and, grinning, shouts in natural "
        "American English: {I'm flying us to Grandma!}\n"
        "8-11 seconds: he runs a few steps to the right past the end of the couch and stops at Mom's side, beside his "
        "suitcase, his whole body inside the frame; Mom holds her phone out to him upright at his chest height, its back "
        "still toward him.\n"
        "11-14 seconds: he takes Mom's phone in both hands and turns to face the TV, holding it low in front of his chest, "
        "elbows bent, its screen toward the TV and its green back toward himself.\n"
        "Sound: living-room sounds only: right after his second shout, a faint tinny laugh of an older woman from the "
        "phone in his hands; nobody else speaks; the TV is muted.\n")
    # an excerpt of its rewrite (not shot): no phone in frame, one whole-body move per segment, no body turn
    PILOT_R2 = (
        "In the evening Dad films from behind the couch: his four-year-old son kneels on it in a toy pilot cap, watching "
        "the TV high on the wall; an ordinary phone video, one continuous wide shot of the whole room.\n"
        "0-3 seconds: from the very first frame the boy is already kneeling on the couch, watching the TV quietly.\n"
        "3-5 seconds: with a loud gasp he sits up tall on his knees and spreads both arms out to the sides like the "
        "wings of a plane, still facing the TV, his back to Dad.\n"
        "5-8 seconds: arms still out like wings, still facing the TV, he shouts happily in natural American English: "
        "{I'm flying us to Grandma!}\n"
        "8-12 seconds: he lowers his arms, sits down on the seat, then slowly slides forward off its front edge, feet "
        "first, the way a small child does, until he stands on the rug in front of the couch's right end, still facing "
        "the TV; the whole climb takes these four seconds.\n"
        "12-16 seconds: he walks at an easy pace to his yellow suitcase by the door, on the right of the frame, and "
        "takes its handle in his right hand.\n"
        "16-18 seconds: holding the suitcase handle, he gently turns only his head toward the TV, his face seen in "
        "profile with a big smile, waves up at the TV with his free hand and calls out in natural American English: "
        "{I'm coming, Grandma!} He keeps waving until the last frame.\n"
        "One person in frame, appears once, no clones, no twins; Dad stays fully behind his phone and is never seen, "
        "not even his hands. There are no phones, tablets or remotes in frame; the boy's hands hold only the couch "
        "seat, then the suitcase handle. No subtitles.\n")

    def test_the_pilot_call_is_an_error(self):
        self.assertEqual(len(sv.call_errors(self.PILOT_R)), 1)
        self.assertIn("'video call'", sv.call_errors(self.PILOT_R)[0])

    def test_each_kind_of_call_is_caught(self):
        for line in ("She is on a video call with Grandpa.", "They FaceTime Grandma.", "a FaceTime call with Nana",
                     "Grandma waves from a video chat.", "She is on a call.", "Grandpa laughs on speakerphone.",
                     "He talks to Grandma on the phone.", "a phone call from Grandpa", "a Zoom call",
                     "Grandma is not in the room, she is on a video call.",
                     "Mom is on a video call with Grandma, not looking at the boy.",
                     "Grandma waves from a video call without sound.", "There is no video call."):
            with self.subTest(line=line):
                self.assertEqual(len(sv.call_errors(line)), 1)

    def test_the_filming_phone_and_the_phone_negation_pass(self):
        for line in ("Mom stands at the back and films her son; an ordinary phone video.",
                     "her husband, who films her on his phone from the driver's seat",
                     "Mom holds the phone level just under her chin, her face right above it.",
                     "There are no phones, tablets or remotes in frame.", "the phone rings once"):
            with self.subTest(line=line):
                self.assertEqual(sv.call_errors(line), [])
        self.assertEqual(sv.call_errors(self.PILOT_R2), [])

class Extend(unittest.TestCase):
    """Continuation with the previous take as Video 1 (tested on a cartoon film)."""

    OPEN = ("Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the same poses and "
            "facing, the same camera position, framing and light.\n")

    # the opening sentence another project's continuation script writes
    OTHER_OPEN = ("Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the first frame of "
               "this clip continues its last frame, picture and sound. What happens in Video 1 is finished and is not "
               "repeated.\n")

    def test_any_opening_with_continue_video_1_and_last_frame(self):
        self.assertEqual(sv.extend_errors(self.OTHER_OPEN + "0-8 seconds: he keeps walking to the door."), [])
        self.assertEqual(sv.extend_errors("No music, no song. " + self.OTHER_OPEN + "0-8 seconds: he walks."), [])
        self.assertEqual(len(sv.extend_errors("Video 1 is the previous shot. Continue Video 1. 0-8 seconds: he walks.")), 1)

    def test_price_with_video_input_matches_the_bill(self):
        # a paid continuation: 8 s of Video 1 + 8 s out at 854x480 → 16 × 400.3 × 24 tokens at $0.0000064 = $0.983808 (bill)
        self.assertAlmostEqual(sv.list_price(MODEL, "480p", "16:9", 8, input_s=8), 0.983808, places=4)

    def test_request_puts_video_first_and_drops_the_ratio(self):
        img = tempfile.mktemp(suffix=".png")
        open(img, "wb").write(b"\x89PNG")
        job = {"prompt": "p", "duration": 8, "refs": [img],
               "extend": {"clip": "c.mp4", "url": "https://x/c.mp4", "seconds": 8.0, "aspect": "16:9"}}
        p = sv.build({"prof": {}, "outputs": "/tmp"}, "J", job, dry=True)
        self.assertNotIn("aspect_ratio", p)          # the ratio follows Video 1 (any other value is an error)
        self.assertEqual(p["input_references"][0], {"type": "video_url", "video_url": {"url": "https://x/c.mp4"}})
        self.assertEqual(len(p["input_references"]), 2)
        sv.check_request(p, MODEL)
        self.assertAlmostEqual(sv.job_price(MODEL, p, job), 0.983808, places=4)

    def test_opening_sentence_and_edit_words(self):
        self.assertEqual(sv.extend_errors(self.OPEN + "0-8 seconds: he keeps walking to the door."), [])
        self.assertEqual(len(sv.extend_errors("0-8 seconds: he keeps walking.")), 1)
        self.assertEqual(sv.extend_errors(self.OPEN + "Replace the cup with a mug."), [])   # edit words: a warning
        self.assertEqual(len(sv.extend_warnings(self.OPEN + "Replace the cup with a mug.")), 1)
        self.assertIn("duration -1", sv.extend_warnings(self.OPEN + "Replace the cup with a mug.")[0])
        self.assertEqual(len(sv.extend_warnings(self.OPEN + "Add two small dogs to Video 1.")), 1)        # vendor's own example
        self.assertEqual(sv.extend_warnings(self.OPEN + "0-8 seconds: she adds sugar to the cup."), [])   # plain English
        self.assertEqual(sv.extend_warnings(self.OPEN + "0-8 seconds: he walks."), [])
        self.assertEqual(len(sv.extend_errors(self.OPEN + "Use the reference video for the room.")), 1)
        self.assertEqual(sv.extend_errors(self.OPEN + "0-8 seconds: he walks instead of running."), [])  # plain English

    def test_the_link_must_serve_the_priced_file(self):
        d = tempfile.mkdtemp()
        clip, other = os.path.join(d, "c.mp4"), os.path.join(d, "o.mp4")
        open(clip, "wb").write(b"c2pa take one")
        open(other, "wb").write(b"c2pa take two")
        ext = {"clip": clip, "url": "file://" + clip, "sha256": sv.sha256_file(clip)}
        sv.extend_ready(ext)                                             # same bytes behind the link: passes
        for bad in ({**ext, "url": "file://" + other},                   # the link serves another take
                    {**ext, "url": "file://" + os.path.join(d, "none")},  # the link serves nothing yet
                    {**ext, "sha256": sv.sha256_file(other)}):            # the local file changed since add-job
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                sv.extend_ready(bad)


class Motion(unittest.TestCase):
    """A take by creative-director's grey 3D draft: Video 1 = the reference of the camera and the motion, Image 1 = the
    look of the people, no first frame (paid takes: the 4 cuts of a 5-shot draft within 0.05 s, $2.07;
    9 cuts of a 10-shot draft within 0.04 s, $2.15). The sample is the paid prompt without
    the asks the model left unplayed (the head bobbing, the bitten lip). The draft is taken only with its READY record
    from previz.py build: its bytes, its cuts, who each figure is."""
    CUTS = [3.2, 8.6, 14.8, 17.8]                                         # the sample's draft, previz-clean.json
    PEOPLE = [{"name": "Norm", "color": "orange"}, {"name": "Katie", "color": "teal"}]
    FLAGS = dict(duration=25, people=2, shots=5, opening=2.0, line=[[22.0, 23.0]], audio=True, object=["flag"],
                 motion="previz-clean.mp4", rare=None)

    def draft(self, seconds=25, name="previz-clean", sound=False, **rec):
        """A grey clip and its builder's record (sha256 of these bytes, READY), as previz.py build writes them."""
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            self.skipTest("no ffmpeg")
        d = getattr(self, "dir", None) or tempfile.mkdtemp()
        self.dir = d
        path = os.path.join(d, name + ".mp4")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=96x170:r=24:d={seconds}"]
        if sound:
            cmd += ["-f", "lavfi", "-i", f"sine=d={seconds}", "-shortest"]
        subprocess.run(cmd + [path], check=True)
        sv.write_json(os.path.join(d, name + ".json"), {"seconds": seconds, "cuts": self.CUTS, "people": self.PEOPLE,
                                                        "ready": True, "sha256": sv.sha256_file(path), **rec})
        return path

    def text(self):
        return open(os.path.join(SAMPLES, "motion-car.txt"), encoding="utf-8").read()

    def errs(self, text, **kw):
        return sv.check(text, "-", None, {}, {"style": "phone"}, ns(**{**self.FLAGS, **kw}))[0]

    def test_the_sample_is_the_one_in_the_reference(self):
        reel = open(os.path.join(HERE, "..", "references", "prompting.md"), encoding="utf-8").read()
        self.assertEqual(re.findall(r"<!-- lint: .*? -->\n```text\n(.*?)```", reel, re.S)[-1], self.text())

    def test_the_sample_passes(self):
        draft = self.draft()                                       # its shots against the draft's real cuts
        self.assertEqual(self.errs(self.text(), motion=draft), [])
        self.assertEqual(self.errs(self.text(), motion=draft, ref=["people.jpg"]), [])

    def test_the_vendors_sentence_and_the_photo_are_required(self):
        no_ref = "\n".join(x for x in self.text().splitlines() if not x.startswith("Use the 3D clay-model"))
        self.assertTrue(any("camera and the motion" in e for e in self.errs(no_ref)))
        no_img = self.text().replace("Image 1", "the photo")
        self.assertTrue(any("Image 1" in e for e in self.errs(no_img, ref=["people.jpg"])))

    def test_no_continuation_and_no_first_frame_next_to_the_draft(self):
        self.assertTrue(any("continuation words" in e for e in
                            self.errs("Continue Video 1 after its last frame.\n" + self.text())))
        lines = self.text().splitlines()
        with_ff = "\n".join(lines[:2] + [sv.FIRST_FRAME] + lines[2:])
        self.assertTrue(any("the draft holds the frame" in e for e in self.errs(with_ff)))

    def test_the_template_lines_are_kept(self):
        lines = self.text().splitlines()
        self.assertTrue(any("first line is not «Audio" in e for e in self.errs("\n".join(lines[1:]))))
        self.assertTrue(any("Do not swap" in e for e in self.errs(self.text().replace(" Do not swap their positions.", ""))))
        self.assertEqual([e for e in self.errs(self.text()) if "At the start" in e], [])   # the draft holds the places

    def test_request_and_price_match_the_bill(self):
        img = tempfile.mktemp(suffix=".jpg")
        open(img, "wb").write(b"\xff\xd8")
        flash = {**MODEL, "id": "bytedance/seedance-2.5-flash",
                 "pricing_skus": {"video_tokens": "0.000007", "video_tokens_with_video_input": "0.0000043"}}
        job = {"prompt": "p", "duration": 26, "generate_audio": True, "refs": [img], "model": flash["id"],
               "motion": {"clip": "d.mp4", "url": "https://x/d.mp4", "seconds": 26.0, "aspect": "9:16", "sha256": "0"}}
        p = sv.build({"prof": {}, "outputs": "/tmp"}, "J", job, dry=True)
        self.assertEqual(p["input_references"][0], {"type": "video_url", "video_url": {"url": "https://x/d.mp4"}})
        self.assertEqual(p["input_references"][1]["type"], "image_url")
        self.assertNotIn("aspect_ratio", p)                       # as in a paid take: the ratio of the draft
        self.assertNotIn("frame_images", p)
        sv.check_request(p, flash)
        # 26 s of the draft in + 26 s out at 480x854: the real bill was $2.149957
        self.assertAlmostEqual(sv.job_price(flash, p, job), 2.15, places=2)
        self.assertEqual(sv.job_flags(job).motion, "d.mp4")       # sv run lints it as a take by the draft again

    def test_add_job_checks_the_draft(self):
        draft = self.draft()
        d = self.dir
        pf = os.path.join(d, "p.txt")
        open(pf, "w").write(self.text())
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": d, "jobs_file": os.path.join(d, "jobs.json")}

        def add(**kw):
            base = dict(project=None, job="J", prompt=pf, about="t", story=None, replace=True, style="phone",
                        ref=[os.path.join(d, "people.jpg")], video_url="file://" + draft, no_object=False, **self.FLAGS)
            base["motion"] = draft
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
                    unittest.mock.patch.object(sv, "workspace", lambda a: ws), \
                    unittest.mock.patch.object(sv, "https_only", lambda *x: None), \
                    unittest.mock.patch.object(sv, "image_part", lambda *x, **k: None):
                sv.cmd_add_job(ns(**{**base, **kw}))
            return json.load(open(ws["jobs_file"]))["jobs"]["J"]

        job = add()
        self.assertEqual((job["motion"]["seconds"], job["motion"]["aspect"]), (25.0, "9:16"))
        self.assertNotIn("aspect_ratio", job)
        short = self.draft(seconds=20, name="short")
        users = self.draft(name="previz-user", sound=True)        # the user's copy: the song and the captions
        for kw, why in ((dict(motion=short, video_url="file://" + short), "second for second"),
                        (dict(motion=users, video_url="file://" + users), "has a sound track"),
                        (dict(first_frame=pf), "no --first-frame"),
                        (dict(aspect="16:9"), "render the draft in the take's format"),
                        (dict(video_url=None), "go together"),
                        (dict(extend=draft), "one video input"),
                        (dict(video_url="file://" + short), "serves another file")):
            with self.subTest(why=why), self.assertRaises(SystemExit) as cm:
                add(**kw)
            with self.subTest(why=why):
                self.assertIn(why, str(cm.exception.code))
        # the draft against its record and the prompt (a code review): no record, a stale record, an uncut or shifted
        # draft, a NOT READY report
        side = os.path.join(d, "previz-clean.json")
        good = json.load(open(side))
        for rec, why in ((None, "no record"), ({**good, "sha256": "0" * 64}, "not the file its record describes"),
                         ({**good, "cuts": []}, "the prompt has 5 shot(s) and the draft 1"),
                         ({**good, "cuts": self.CUTS[:2] + [16.0] + self.CUTS[3:]}, "15 s in the prompt, 16 s"),
                         ({**good, "ready": False}, "not READY"), ({k: v for k, v in good.items() if k != "people"}, "no cuts or people")):
            if rec is None:
                os.remove(side)
            else:
                sv.write_json(side, rec)
            with self.subTest(why=why), self.assertRaises(SystemExit) as cm:
                add()
            with self.subTest(why=why):
                self.assertIn(why, str(cm.exception.code))

    def test_a_seek_does_not_make_a_cut(self):
        # a code review: the scene score's first comparisons after a seek have no history (0.11–0.15 on a plain frame
        # of a real take); a planned cut where there is none must not be «confirmed»
        if not shutil.which("ffmpeg"):
            self.skipTest("no ffmpeg")
        d = tempfile.mkdtemp()
        v = os.path.join(d, "t.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=240x426:rate=25:duration=4", "-f",
                        "lavfi", "-i", "color=c=red:s=240x426:r=25:d=3", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]",
                        "-map", "[v]", "-pix_fmt", "yuv420p", v], check=True)
        for t in (1.0, 2.0, 3.0):
            with self.subTest(t=t):
                self.assertLess(sv.scene_peak(v, t)[1], sv.PLAN_SCORE)
        at, score = sv.scene_peak(v, 4.1)
        self.assertAlmostEqual(at, 4.0, delta=0.05)
        self.assertGreater(score, sv.PLAN_SCORE)

    def test_a_draft_rebuilt_since_the_take_is_not_compared(self):
        d = tempfile.mkdtemp()
        draft, take = os.path.join(d, "previz-clean.mp4"), os.path.join(d, "1.mp4")
        open(draft, "wb").write(b"draft one")
        open(take, "wb").write(b"take")
        sv.write_json(os.path.join(d, "1.json"), {"draft": draft, "draft_sha256": sv.sha256_file(draft)})
        self.assertEqual(sv.draft_of(take), draft)
        open(draft, "wb").write(b"draft two")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(sv.draft_of(take))

    def test_cuts_the_score_misses_are_confirmed_near_the_drafts(self):
        # a take by the draft on another model: the cut after the blur of a passing car, 21.92 s, scored 0.24
        with unittest.mock.patch.object(sv, "find_cuts", lambda v, level=0.3: ([2.44, 19.52], 26.0)), \
                unittest.mock.patch.object(sv, "scene_peak", lambda v, t, window=0.4: (21.92, 0.24) if t > 21 else (7.4, 0.09)):
            self.assertEqual(sv.cuts_by_plan("t.mp4", [2.42, 7.42, 19.58, 22.0]), ([2.44, 19.52, 21.92], [21.92], [7.42]))

    def test_the_drafts_cuts_come_from_the_builders_record(self):
        draft = self.draft(seconds=6)
        sv.write_json(os.path.join(self.dir, "previz-clean.json"), {**json.load(open(os.path.join(self.dir, "previz-clean.json"))),
                                                                    "cuts": [2.4, 3.8]})
        with unittest.mock.patch.object(sv, "find_cuts", lambda v, level=0.3: ([2.42], 6.0)):
            self.assertEqual(sv.draft_cuts(draft), ([2.4, 3.8], 6.0))
            open(draft, "ab").write(b"rebuilt")                   # the record no longer describes the bytes: measured
            self.assertEqual(sv.draft_cuts(draft), ([2.42], 6.0))

class Takes(unittest.TestCase):
    def test_auto_line_is_a_question_for_the_judge(self):
        # the measure sees the whole frame: a calm scene on a fixed phone reads near-still too (a take the user liked
        # most, 0–12 s), so the line asks the judge and fails nothing
        self.assertEqual(sv.still_note([]), "AUTO near-still: none")
        line = sv.still_note([(0, 6), (7, 10)])
        self.assertTrue(line.startswith("AUTO near-still: 0–6 s, 7–10 s — a question for the judge"))
        self.assertNotIn("DEFECT", line)

    def test_still_runs(self):
        # a cartoon take's per-second change: the 1-s «plop», then the model holds the picture 6–8 s
        self.assertEqual(sv.still_runs([1.9, 1.8, 2.7, 0.5, 11.0, 3.1, 1.1, 0.6]), [(6, 8)])
        self.assertEqual(sv.still_runs([6.1, 6.8, 6.6, 11.0, 5.4, 4.0, 4.1, 3.7]), [])      # its reshoot
        self.assertEqual(sv.still_runs([2.6, 0.2, 0.2, 0.5, 4.9, 0.4]), [(1, 4)])           # a single still second is not a run

    def test_verdict_rests_on_the_judge_and_on_the_users_word(self):
        out = tempfile.mkdtemp()
        ws = {"root": None, "base": out, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "j.json")}
        os.makedirs(os.path.join(out, "A"))
        for n in (1, 2, 3):
            sv.write_json(os.path.join(out, "A", f"{n}.json"), {"status": "completed", "cost": 2.0, "job": "A",
                                                                "request": {"duration": 20}})

        def judge(n, first):
            p = os.path.join(out, f"judge{n}.md")
            open(p, "w", encoding="utf-8").write(first + "\nretelling: he drives the car")
            return p

        def verdict(n, v, **kw):
            with contextlib.redirect_stdout(io.StringIO()):
                sv.cmd_verdict(ns(project=None, job="A", n=n, verdict=v, note="t", **kw))

        def record(n):
            return json.load(open(os.path.join(out, "A", f"{n}.json")))["verdict"]

        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            with self.assertRaises(SystemExit) as cm:
                verdict(1, "keep")                                              # no judge, no keep
            self.assertIn("--judge", str(cm.exception.code))
            with self.assertRaises(SystemExit) as cm:
                verdict(1, "keep", judge=judge(1, "A/2: OK"))                   # another take's answer
            self.assertIn("«A/1»", str(cm.exception.code))
            with self.assertRaises(SystemExit) as cm:
                verdict(1, "keep", judge=judge(1, "A/1 — looks fine I guess"))  # says neither word
            self.assertIn("STOP, USER or OK", str(cm.exception.code))
            verdict(1, "keep", judge=judge(1, "# A/1: OK"))                     # a markdown first line is read
            self.assertEqual(record(1)["keep"], [[0.0, 20.0]])                  # a reel take goes to the edit whole
            with self.assertRaises(SystemExit) as cm:
                verdict(2, "keep", judge=judge(2, "A/2: STOP"))                 # the judge stopped it
            self.assertIn("--user", str(cm.exception.code))
            verdict(2, "rewrite")
            with self.assertRaises(SystemExit) as cm:
                verdict(2, "keep", judge=judge(2, "A/2: OK"))                   # rejected before: not kept quietly
            self.assertIn("--user", str(cm.exception.code))
            verdict(2, "keep", judge=judge(2, "A/2: STOP"), user='Anna: "I like it all"')
            self.assertEqual((record(2)["verdict"], record(2)["user"]), ("keep", 'Anna: "I like it all"'))
            for word in ("USER", "user"):                                       # the main action differs: the user decides
                with self.assertRaises(SystemExit) as cm:
                    verdict(3, "keep", judge=judge(3, f"**A/3**: {word}"))
                self.assertIn("--user", str(cm.exception.code))
            for first in ("A/3: NOTOK", "A/3: NOT OK", "A/3: not ok, STOP", "A/3: OK? no, STOP",
                          "A/3: ok, but not good", "A/3: OK/STOP", "A/3: OK?", "A/3: USER, otherwise it would be OK"):
                with self.assertRaises(SystemExit) as cm:                       # the name and one word, nothing else
                    verdict(3, "keep", judge=judge(3, first))
                self.assertIn("STOP, USER or OK", str(cm.exception.code))
            verdict(3, "keep", judge=judge(3, "A/3: USER"), user='Anna: "we keep it"')
            self.assertEqual(record(3)["user"], 'Anna: "we keep it"')
            verdict(2, "rewrite")
            with self.assertRaises(SystemExit) as cm:
                sv.cmd_run(ns(project=None, job="A", approval="any"))
            self.assertIn("verdict «rewrite»", str(cm.exception.code))          # refused before any network or money
        finally:
            sv.workspace = old
        self.assertEqual([v["verdict"] for v in sv.verdicts(os.path.join(out, "A"))], ["keep", "rewrite", "keep"])


MIMED = """24-27 seconds: Chris mimes the classic lawnmower dance move: he bends forward, one hand grabs an invisible cord down by his knee and yanks it up past his shoulder in one big pull."""


class Linear(unittest.TestCase):
    """The checks the linear path of SKILL.md rests on."""

    def lips(self, text, **kw):
        return [e for e in run(text, **kw)[0] if e.startswith("lips without a voice")]

    def test_named_imaginary_prop_is_an_error(self):
        # a paid take: «grabs an invisible cord» → a real stick down to the floor from 25.3 s
        errs = [e for e in run(MIMED)[0] if "draws what is named" in e]
        self.assertEqual(len(errs), 1)
        self.assertIn("mimes", errs[0])
        for bad in ("one hand grabs an invisible cord down by his knee", "he pretends to pull a lawnmower cord",
                    "as if pulling a rope", "she plays air guitar"):
            with self.subTest(bad=bad):
                self.assertTrue([e for e in run(bad)[0] if "draws what is named" in e])
        for ok in ("his empty fist yanks up past his shoulder in one big pull", "Maddie is never seen, not even her hands"):
            self.assertEqual([e for e in run(ok)[0] if "draws what is named" in e], [])

    def test_singing_on_a_silent_take_is_an_error(self):
        # a paid take: the man «sang along» on a take with the sound off, under a woman's vocal
        for bad in ("Chris sings along with his mouth wide open.", "Jen whispers to him and laughs.",
                    "Without stopping, he sings along to the chorus.",             # the negation is another clause's
                    "Nobody looks into the lens while Chris sings along.",
                    "She never stops dancing and sings along.", "She asks Dad where it is.",
                    "His lips move along with the words of the song."):
            with self.subTest(bad=bad):
                self.assertTrue(self.lips(bad, audio=False))
        # a negation does not unsay the word (like the call rule): the prompt says what the mouth does instead
        for denied in ("He does not open his mouth to sing.", "Nobody in the room sings.", "He doesn't sing; he dances.",
                       "Without saying a word Dave sings along.", "No longer shy Dave sings along."):
            with self.subTest(denied=denied):
                self.assertTrue(self.lips(denied, audio=False))
        for ok in ("Jen laughs into her hands, her lips together in a grin.",
                   "both clap a hand over their mouths, grinning with their mouths closed",
                   "No music, no background score, no song, no melody, no humming, no singing.",
                   "She buckles her seat belt."):                                  # «belt» is no singing
            with self.subTest(ok=ok):
                self.assertEqual(self.lips(ok, audio=False), [])

    def test_a_line_with_sound_on_is_fine_but_silent_mouthing_and_singing_are_not(self):
        line = "In natural American English, she says quietly: {Wait.} No subtitles."
        self.assertEqual(self.lips(line, audio=True), [])
        self.assertTrue(self.lips("his lips moving silently as if mouthing words to himself", audio=True))
        self.assertTrue(self.lips("Chris sings along to the radio.", audio=True))   # the song is laid on, not his
        for bad in ("She never stops singing along.", "He can't help singing along.", "they cheer and chant"):
            with self.subTest(bad=bad):
                self.assertTrue(self.lips(bad, audio=False))

    def test_the_singer_mode_owns_singing(self):
        self.assertEqual([e for e in run(SING, duration=10, people=2, audio_url="https://x/a.mp3")[0]
                          if e.startswith("lips without")], [])

    def test_the_frame_the_vendors_way(self):
        # a paid take: shares of the frame gave a second pair of legs; the vendor names a shot size by its word
        base = ONE.replace("0-4 seconds:", "The camera is a medium shot from a phone in her hand.\n0-4 seconds:")
        self.assertFalse([w for w in run(base)[1] if "shot size" in w or "shares of the frame" in w])
        for share in ("the lower half of the frame is the lawn", "Emma sits in the left half of the frame",
                      "the top two-thirds of the frame", "the porch takes half the frame", "the lower 40% of the frame",
                      "a third of the frame"):
            with self.subTest(share=share):
                self.assertTrue([w for w in run(base + share + ".")[1] if "shares of the frame" in w])
        for body in ("the lower half of her face is hidden", "the upper half of the door is glass",
                     "the lower half of his body under the blanket"):
            with self.subTest(body=body):
                self.assertFalse([w for w in run(base + body + ".")[1] if "shares of the frame" in w])
        no_size = base.replace("a medium shot from", "taken from")
        self.assertTrue([w for w in run(no_size)[1] if "no shot size" in w])
        chest = no_size.replace("taken from a phone", "taken from a phone, both from the chest up,")
        self.assertTrue([w for w in run(chest)[1] if "no shot size" in w])        # how far down is no shot size
        for size in ("a mid-shot", "a wide shot", "a medium close-up", "wide shots"):
            with self.subTest(size=size):
                self.assertFalse([w for w in run(no_size.replace("taken from", size + " from"))[1] if "no shot size" in w])
        # the vendor's recommended length, 1,000 English words, whatever the take's seconds; our own yardstick of 300
        # for 8 s warned on every reel of 3 people and 5–6 shots that was then kept
        words = len(base.split())
        at = base + " porch" * (1000 - words)                                     # exactly 1,000 words
        self.assertFalse([w for w in run(at, duration=8)[1] if "recommended length" in w])
        self.assertTrue([w for w in run(at + " porch", duration=8)[1] if "recommended length" in w])
        six_hundred = base + " porch" * (700 - words)                             # a reel of 3 people, 5–6 shots
        self.assertEqual([w for w in run(six_hundred, duration=20)[1] if "words —" in w], [])

    def test_a_fraction_of_its_own_size_warns(self):
        # an «animate a picture» eval: «about half its own width» passed although prompting.md marks fractions ✓
        self.assertTrue(any("does not compute" in w for w in run("a small cloud about half its own width away")[1]))

    def test_a_bare_no_singing_and_rapping_are_named_voice(self):
        # a code review: the service-line strip also ate a bare «no singing», and «raps the chorus» was no singing
        lips = lambda t: sv.silent_lips_errors(t, {"generate_audio": False})   # noqa: E731
        for bad in ("Dave dances, no singing.", "No music, singing along.", "Dave raps the chorus.",
                    "Jen is rapping the lyrics.", "No music and singing fills the room.",
                    "No music, and singing along, Dave dances.", "No music, no singing along, Dave dances.",
                    "No music or humming along.", "No music, no humming the tune, Dave dances."):
            with self.subTest(bad=bad):
                self.assertTrue(lips(bad))
        for ok in ("No music, no background score, no song, no melody, no humming, no singing.",
                   "No music, and no singing.", "No music or singing.", "No music nor singing.",
                   "He raps the table twice."):
            with self.subTest(ok=ok):
                self.assertEqual(lips(ok), [])
    def test_the_take_named_in_another_case_is_the_take(self):
        # a code review: on macOS «1.MP4» is «1.mp4», but the paths compared as strings and the take was «a copy».
        # A case-sensitive runner gets the same two names of one file from a hard link.
        d, ev = self.take()
        upper = os.path.join(d, "1.MP4")
        if not os.path.exists(upper):
            os.link(os.path.join(d, "1.mp4"), upper)
        sv.take_or_free(upper)                                       # no refusal: one file, two names
        open(os.path.join(d, "1.mov"), "wb").write(b"mp4")
        with self.assertRaises(SystemExit):
            sv.take_or_free(os.path.join(d, "1.mov"))                # a copy with the same bytes is still a copy
        # The folder in another case is proven on a case-insensitive disk only (the Mac); Linux has no second name
        # for one folder but a symlink, which the old realpath comparison resolved as well.
        if os.path.exists(d.upper()):
            sv.take_or_free(os.path.join(d.upper(), "1.mp4"))

    def test_ordinary_words_are_no_voice(self):
        lips = lambda t: sv.silent_lips_errors(t, {"generate_audio": False})   # noqa: E731
        for ok in ("He raps his knuckles on the door.", "She answers the door.", "The kids' mouths fall open.",
                   "Jaws drop, mouths open wide.", "No music or singing."):
            with self.subTest(ok=ok):
                self.assertEqual(lips(ok), [])

    def test_new_wordings(self):
        lips = lambda t: sv.silent_lips_errors(t, {"generate_audio": False})   # noqa: E731
        for bad in ("Without a word Dave sings along to the radio.", "Jess hollers at Dave.", "Jess calls Dave over.",
                    "Nobody notices that Jess is humming the tune."):
            with self.subTest(bad=bad):
                self.assertTrue(lips(bad))
        self.assertEqual(sv.imaginary_errors("Mom stays unseen behind the phone"), [])
        self.assertEqual(sv.imaginary_errors("Dad stays unseen the whole time"), [])
        for bad in ("he grabs unseen cords", "pulls on unseen strings"):
            with self.subTest(bad=bad):
                self.assertTrue(sv.imaginary_errors(bad))
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            sv.main(["zoom", "x.mp4", "--box", "0.1,0.1,0.2,0.2", "--name", "left-hand"])   # one word
        for ok in ("the old fridge hums softly", "a fridge hums to itself", "Whoops, the cup slips."):
            with self.subTest(ok=ok):
                self.assertEqual(lips(ok), [])
        for bad in ("yanks an unseen cord", "the starter cord of a lawnmower that is not there", "pulls a cord nobody can see"):
            with self.subTest(bad=bad):
                self.assertTrue(sv.imaginary_errors(bad))

    def test_a_rejected_job_does_not_run_again(self):
        out = tempfile.mkdtemp()
        ws = {"root": None, "base": out, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "j.json")}
        os.makedirs(os.path.join(out, "A"))
        sv.write_json(os.path.join(out, "A", "1.json"), {"status": "completed", "verdict": {"verdict": "rewrite"}})
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            with self.assertRaises(SystemExit) as cm:
                sv.cmd_run(ns(project=None, job="A", approval="any"))
        finally:
            sv.workspace = old
        self.assertIn("rewrite", str(cm.exception.code))

    def test_object_must_be_named(self):
        self.assertTrue(any("no 'flag'" in e for e in run(ONE, object=["flag"])[0]))
        self.assertTrue(any("no 'flag'" in e for e in run(ONE + " There is no flag in the room.", object=["flag"])[0]))
        for ok in (" A small American flag stands in a jar on the shelf.", " Two small American flags stand on the shelf."):
            with self.subTest(ok=ok):
                self.assertFalse(any("no 'flag'" in e for e in run(ONE + ok, object=["flag"])[0]))

    def test_a_yes_recorded_before_takes_counts_as_one(self):
        home, old = tempfile.mkdtemp(), sv.HOME
        sv.HOME = home
        try:
            sv.write_json(os.path.join(home, "approvals.json"), {"old": {"usd": 10.0, "note": "t"}})
            sv.reserve("old", 3.86, "take 1")
            with self.assertRaises(SystemExit):
                sv.reserve("old", 3.86, "take 2")
        finally:
            sv.HOME = old

    def test_one_take_per_yes(self):
        home, old = tempfile.mkdtemp(), sv.HOME
        sv.HOME = home
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                sv.cmd_approve(ns(project=None, name="r", usd=10.0, note="t"))
            rid = sv.reserve("r", 3.86, "take 1")
            sv.settle("r", rid, 3.09, "take 1")
            with self.assertRaises(SystemExit) as cm:
                sv.reserve("r", 3.86, "take 2")                     # money is left, the take is not
            self.assertIn("covers 1 take", str(cm.exception.code))
            with contextlib.redirect_stdout(io.StringIO()):
                sv.cmd_approve(ns(project=None, name="f", usd=10.0, note="t"))
            rid = sv.reserve("f", 3.86, "refused")
            sv.settle("f", rid, 0, "refused at POST")              # a $0 refusal made no take
            sv.reserve("f", 3.86, "take 1")
            with self.assertRaises(SystemExit):
                sv.reserve("f", 3.86, "take 2")                     # an open attempt counts
        finally:
            sv.HOME = old

    def take(self, **meta):
        d = tempfile.mkdtemp()
        sv.write_json(os.path.join(d, "1.json"), {"status": "completed", "request": {"duration": 30, "prompt": "P"},
                                                  "people": 2, "objects": ["flag"], "cost": 3.09, "job": "J", **meta})
        open(os.path.join(d, "1.mp4"), "wb").write(b"mp4")
        ev = os.path.join(d, "1.sheet1.jpg")                         # the take's own sheet
        open(ev, "w").write("x")
        return d, ev

    def judged(self, d, word="OK", lips=None):
        """The fresh judge's answer on the take, its take named on the first line; with lips, «Line: …» on the second."""
        p = os.path.join(d, "judge.md")
        open(p, "w", encoding="utf-8").write(f"J/1: {word}\n" + (f"Line: {lips}\n" if lips else "")
                                             + "retelling: he walks to the fridge")
        return p

    def verdict(self, d, word="OK", user=None, lips=None):
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=self.judged(d, word, lips),
                              user=user))

    def handoff(self, d, cuts=(), **kw):
        """→ what the command printed. A stand-in take (b"mp4", no video) gets `cuts` as its scene cuts."""
        fake = open(os.path.join(d, "1.mp4"), "rb").read() == b"mp4"
        real = sv.find_cuts
        sv.find_cuts = (lambda video: (list(cuts), None)) if fake else real
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                reel = os.path.join(d, "reel")
                os.makedirs(reel, exist_ok=True)
                open(os.path.join(reel, "scenario.md"), "w").write("s")
                sv.cmd_handoff(ns(**{"project": None, "job": d, "n": 1, "reel": reel, "dir": "take-r2", "cartoon": None,
                                     "line_at": None, "opening_at": None, **kw}))
        finally:
            sv.find_cuts = real
        return out.getvalue()

    def test_the_handoff_needs_the_reel_folder(self):
        d, ev = self.take()
        self.verdict(d)
        with self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_handoff(ns(project=None, job=d, n=1, reel=os.path.join(d, "not-a-reel"), dir="take", cartoon=None))
        self.assertIn("scenario.md", str(cm.exception.code))

    def test_no_verdict_no_handoff(self):
        d, ev = self.take()
        with self.assertRaises(SystemExit) as cm:
            self.handoff(d)
        self.assertIn("verdict none", str(cm.exception.code))

    def test_the_handoff_names_what_video_edit_reads(self):
        d, ev = self.take(line=[[17.3, 19.15]])                      # the job's --line, written before the shot
        self.verdict(d, word="STOP", user='Anna: "I like it all"')
        self.handoff(d, line_at=[[17.45, 18.3]])
        reel = os.path.join(d, "reel")
        got = json.load(open(os.path.join(reel, "handoff-sv.json")))
        self.assertEqual(got["take"], "take-r2/take-raw.mp4")
        self.assertEqual((got["verdict"], got["keep"], got["line_in_take"]),
                         ("keep", [[0.0, 30.0]], {"t": 17.45, "end": 18.3, "how": "manual"}))   # the whole take
        report = json.load(open(os.path.join(reel, got["gates"])))          # the judge's answer and the user's words
        self.assertEqual((report["verdict"], report["judge"], report["user"], report["planned_line"]),
                         ("keep", os.path.join(d, "judge.md"), 'Anna: "I like it all"', [17.3, 19.15]))
        self.assertEqual(open(os.path.join(reel, "take-r2", "prompt.txt")).read(), "P")
        self.assertEqual(got["spend_usd"]["take"], 3.09)
        self.assertEqual(sv.spans_of("0-12.5,14-27.8"), [[0.0, 12.5], [14.0, 27.8]])

    def test_the_handoff_names_the_paid_model_and_the_jobs_earlier_takes(self):
        """The edit tells the user what the reel cost and filters the take's sound by its model: a take from another
        model went to the reel's notes as Seedance and lost its room sound to Seedance's hum filter."""
        d, ev = self.take(model="example/other-video-model")
        sv.write_json(os.path.join(d, "2.json"), {"status": "failed", "cost": 0.5})   # an earlier paid try of the job
        sv.write_json(os.path.join(d, "3.json"), {"status": "refused", "cost": 0})    # refused at POST: not paid
        self.verdict(d)
        self.handoff(d)
        spend = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["spend_usd"]
        self.assertEqual((spend["take"], spend["model"], spend["takes_before"]), (3.09, "example/other-video-model", 0.5))
        d, ev = self.take(request={"duration": 30, "prompt": "P", "model": "bytedance/seedance-2.5-flash"})
        self.verdict(d)
        self.handoff(d)
        spend = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["spend_usd"]
        self.assertEqual(spend["model"], "bytedance/seedance-2.5-flash")              # a Seedance take: its request
        self.assertNotIn("takes_before", spend)

    # ---- the line's seconds: the judge's lips, the voice measured under them

    LINE_PROMPT = "0-12 seconds: Dad says: {My move?}"

    def test_line_seconds_verdict_needs_the_lips_on_the_judges_second_line(self):
        d, ev = self.take(request={"duration": 12, "prompt": self.LINE_PROMPT})
        with self.assertRaises(SystemExit) as cm:
            self.verdict(d)                                                  # a take that speaks, a judge without lips
        self.assertIn("Line: 17.3–17.7 s", str(cm.exception.code))         # the message names that line
        self.assertNotIn("verdict", json.load(open(os.path.join(d, "1.json"))))   # refused: nothing recorded
        p = os.path.join(d, "judge3.md")                                   # the line on the third row is not the answer
        open(p, "w", encoding="utf-8").write("J/1: OK\nretelling: he walks\nLine: 6–7 s\n")
        with self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        self.verdict(d, lips="**6,1 – 6,8 s**")                            # markdown and a decimal comma are read
        self.assertEqual(json.load(open(os.path.join(d, "1.json")))["verdict"]["lips"], [6.1, 6.8])   # stored
        self.verdict(d, lips="none")
        self.assertEqual(json.load(open(os.path.join(d, "1.json")))["verdict"]["lips"], "none")
        with contextlib.redirect_stdout(io.StringIO()):                    # a rewrite needs no lips
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="rewrite", note="t"))
        self.assertEqual(json.load(open(os.path.join(d, "1.json")))["verdict"]["verdict"], "rewrite")

    def test_line_seconds_no_line_and_cartoon_takes_need_no_lips(self):
        for req in ({"duration": 12, "prompt": "0-12 seconds: Dad turns the radio up."},          # no {…}
                    {"duration": 12, "prompt": self.LINE_PROMPT, "aspect_ratio": "16:9"}):          # the TV cartoon
            with self.subTest(req=req["prompt"][:30]):
                d, ev = self.take(request=req)
                self.verdict(d)
                self.assertNotIn("lips", json.load(open(os.path.join(d, "1.json")))["verdict"])

    def test_a_3d_cartoon_reel_hands_its_opening_off_like_a_live_take(self):
        """A 3D cartoon in 9:16 is a reel: its opening line reaches handoff-sv.json (a code review: «3D animated»
        hid it, and video-edit refused the take)."""
        prompt = "A stylized 3D animated family film. 0-3 seconds: Leo shouts: {Hello, Moon!}"
        d, ev = self.take(opening=[0.0, 2.5], request={"duration": 12, "aspect_ratio": "9:16", "prompt": prompt})
        p = os.path.join(d, "judge2.md")
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: 0.3–2.2 s\nretelling\n")
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        self.handoff(d, opening_at=[[0.25, 2.3]])
        got = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))
        self.assertEqual(got["opening_in_take"], {"t": 0.25, "end": 2.3, "how": "manual"})
        self.assertNotIn("line_in_take", got)

    def test_line_seconds_review_asks_the_judge_for_the_lips(self):
        review = " ".join(open(os.path.join(HERE, "..", "references", "review.md"), encoding="utf-8").read().split())
        brief = review[review.index("You are the judge of the video take"):]
        self.assertIn("the next line is «Line: <from>–<to> s»", brief)
        self.assertIn("«Line: none»", brief)
        self.assertRegex(brief, r"Line: <from>–<to> s»: when the hero's lips say it, read on the face crops")

    def sounding_take(self, voices, lips, line=(5.0, 6.2), dur=12):
        """A kept take that speaks a line: a quiet hum and hiss with a voice-band tone at known seconds (the line, a
        chuckle, the laughter stand in as tone bursts — the measure reads only the level of the voice band), recorded
        with the judge's «Line: …» seconds of the lips; `line` is the job's planned --line."""
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            self.skipTest("no ffmpeg")
        d, ev = self.take(line=[list(line)], request={"duration": dur, "generate_audio": True, "prompt": self.LINE_PROMPT})
        tone = "+".join(f"0.3*sin(2*PI*700*t)*between(t,{a},{b})" for a, b in voices) or "0"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x112:r=12:d={dur}",
                        "-f", "lavfi", "-i", f"aevalsrc='{tone}+0.02*sin(2*PI*90*t)+0.001*(random(0)-0.5)':s=16000:d={dur}",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", os.path.join(d, "1.mp4")],
                       check=True)
        self.verdict(d, lips=lips)
        return d

    def handed(self, d, **kw):
        """Hand off; → (line_in_take, what the command printed)."""
        said = self.handoff(d, **kw)
        return json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["line_in_take"], said

    def test_line_seconds_the_line_is_the_first_voice_under_the_lips(self):
        # planned 5.0–6.2; the voice came 1.2 s late (a paid take: +1.15). A witness's chuckle before the lips and the
        # laughter after a pause also sound — only the first voice under the judge's lips is the line
        d = self.sounding_take([(4.0, 4.5), (6.2, 6.9), (7.4, 10.0)], lips="5.9–8.0 s")
        got, said = self.handed(d)
        self.assertEqual(sorted(got), ["end", "how", "t"])
        self.assertEqual(got["how"], "measured")
        self.assertAlmostEqual(got["t"], 6.2, delta=0.1)
        self.assertAlmostEqual(got["end"], 6.9, delta=0.1)
        self.assertNotEqual((got["t"], got["end"]), (5.0, 6.2))              # never the planned --line
        self.assertRegex(said, r"planned 5\.00–6\.20 s; in the take 6\.\d\d–6\.\d\d s, measured under the judge's lips "
                               r"5\.9–8 s \(start \+1\.\d\d s\)")

    def test_line_seconds_a_sound_before_the_lips_is_never_the_line(self):
        # a chuckle that runs straight into the line: the line starts where the lips do
        d = self.sounding_take([(4.6, 5.8)], lips="5–6.4 s")
        got, said = self.handed(d)
        self.assertEqual((got["t"], got["how"]), (5.0, "measured"))
        self.assertAlmostEqual(got["end"], 5.8, delta=0.1)

    def test_line_seconds_the_voice_may_end_past_the_lips_but_never_runs_on_silently(self):
        # the judge reads lips at 5 frames a second: the voice ran 0.4–0.6 s past them (two paid takes)
        d = self.sounding_take([(5.2, 6.8)], lips="5–6.4 s")
        got, said = self.handed(d)
        self.assertAlmostEqual(got["t"], 5.2, delta=0.1)
        self.assertAlmostEqual(got["end"], 6.8, delta=0.1)
        # one sound from 5.2 s straight on to 10 s: the line runs into laughter (a paid take) — no silent cut, a stop
        d = self.sounding_take([(5.2, 10.0)], lips="5–6.4 s")
        with self.assertRaises(SystemExit) as cm:
            self.handoff(d)
        self.assertIn("runs on past them — still sounding at 7 s", str(cm.exception.code))
        self.assertIn("--line-at T0-T1", str(cm.exception.code))
        self.assertEqual(os.listdir(os.path.join(d, "reel")), ["scenario.md"])   # nothing written
        self.assertEqual(sv.LINE_LIPS_SLACK, 0.6)

    def test_line_seconds_no_voice_under_the_lips_stops_and_writes_nothing(self):
        d = self.sounding_take([(1.0, 2.0), (6.6, 7.5)], lips="5–6.5 s")    # a knock before, laughter after: nothing there
        for case in ("no voice", "Line: none", "no lips"):
            with self.subTest(case=case):
                if case == "Line: none":
                    self.verdict(d, lips="none")
                if case == "no lips":                                       # a verdict recorded before the judge gave lips
                    rec = json.load(open(os.path.join(d, "1.json")))
                    rec["verdict"].pop("lips", None)
                    sv.write_json(os.path.join(d, "1.json"), rec)
                with self.assertRaises(SystemExit) as cm:
                    self.handoff(d)
                self.assertIn("--line-at T0-T1", str(cm.exception.code))    # the way out is named
                self.assertEqual(os.listdir(os.path.join(d, "reel")), ["scenario.md"])   # nothing written
        got, said = self.handed(d, line_at=[[5.4, 6.0]])
        self.assertEqual(got, {"t": 5.4, "end": 6.0, "how": "manual"})
        self.assertIn("planned 5.00–6.20 s; in the take 5.40–6.00 s, manual", said)

    # ---- several shots and the opening line

    OPEN_PROMPT = "Shot 1 | 0-3 seconds: Amy says: {You call that dry?}\nCut to shot 2 | 3-12 seconds, as he smirks: Dad says: {My move?}"

    def test_an_opening_take_needs_the_judges_start_then_the_line(self):
        d, ev = self.take(opening=[0.0, 2.5], shots=2, request={"duration": 12, "prompt": self.OPEN_PROMPT})
        with self.assertRaises(SystemExit) as cm:
            self.verdict(d, lips="6–7 s")                                     # «Line» where «Opening» belongs
        self.assertIn("Opening: 0.2–2.4 s", str(cm.exception.code))
        p = os.path.join(d, "judge2.md")
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: 0.3–2.2 s\nretelling\n")
        with self.assertRaises(SystemExit) as cm, contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))   # the line's row is missing
        self.assertIn("third", str(cm.exception.code))
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: 0.3–2.2 s\nLine: 6.1–6.8 s\nretelling\n")
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        v = json.load(open(os.path.join(d, "1.json")))["verdict"]
        self.assertEqual((v["opening_lips"], v["lips"]), ([0.3, 2.2], [6.1, 6.8]))
        said = self.handoff(d, cuts=[3.04], opening_at=[[0.25, 2.3]], line_at=[[6.2, 6.9]])
        got = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))
        self.assertEqual((got["opening_in_take"], got["line_in_take"], got["cuts_in_take"]),
                         ({"t": 0.25, "end": 2.3, "how": "manual"}, {"t": 6.2, "end": 6.9, "how": "manual"}, [3.04]))
        self.assertIn("opening: planned 0.00–2.50 s; in the take 0.25–2.30 s, manual", said)
        self.assertIn("cuts: 1 in the take at 3.0 s; the job planned 2 shot(s)\n", said)

    def test_a_take_the_song_opens_has_no_opening_to_hand_off(self):
        """`opening` [0, 0] is --opening 0: the take's one {…} is the hero's line — the judge's second row is «Line»,
        and the hand-off writes no opening_in_take (video-edit would look for a voice in the first 3 s)."""
        meta = {"opening": [0.0, 0.0], "request": {"duration": 12, "prompt": self.LINE_PROMPT}}
        self.assertEqual(sv.voices(meta), (False, True))
        self.assertEqual(sv.voices({**meta, "opening": [0.0, 2.5]}), (True, False))
        self.assertEqual(sv.voices({**meta, "opening": []}), (False, True))
        d, ev = self.take(line=[[5.0, 6.2]], **meta)
        self.verdict(d, lips="6.1–6.8 s")                                   # no «Opening» row is asked
        v = json.load(open(os.path.join(d, "1.json")))["verdict"]
        self.assertEqual((v["lips"], "opening_lips" in v), ([6.1, 6.8], False))
        said = self.handoff(d, line_at=[[5.4, 6.0]])
        got = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))
        self.assertEqual(got["line_in_take"], {"t": 5.4, "end": 6.0, "how": "manual"})
        self.assertNotIn("opening_in_take", got)
        self.assertNotIn("opening:", said)
        # the judge wrote «Opening: none» of his own accord: he agrees, and the hero's line is one row further
        # (a code review: that row locked a good take); a heard opening stops the verdict
        p = os.path.join(d, "judge-none.md")
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: none\nLine: 6.1–6.8 s\nretelling\n")
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        v = json.load(open(os.path.join(d, "1.json")))["verdict"]
        self.assertEqual((v["lips"], "opening_lips" in v), ([6.1, 6.8], False))
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: 0.2–1.4 s\nLine: 6.1–6.8 s\nretelling\n")
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        self.assertIn("the take speaks first", str(cm.exception.code))

    def test_an_opening_alone_asks_no_line_and_a_lost_opening_stops(self):
        d, ev = self.take(opening=[0.0, 2.5], request={"duration": 12, "prompt": "0-3 seconds: Amy says: {Dry?}"})
        p = os.path.join(d, "judge2.md")
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: none\nretelling\n")
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        self.assertNotIn("lips", json.load(open(os.path.join(d, "1.json")))["verdict"])
        with self.assertRaises(SystemExit) as cm:
            self.handoff(d)
        self.assertIn("«Opening: none»", str(cm.exception.code))
        self.assertIn("--opening-at T0-T1", str(cm.exception.code))
        self.assertEqual(os.listdir(os.path.join(d, "reel")), ["scenario.md"])    # nothing written

    def test_an_opening_the_job_lacks_is_taken_from_the_judge_or_the_session_never_dropped(self):
        prompt = {"duration": 12, "prompt": "0-3 seconds: Amy says: {Dry?}"}
        d, ev = self.take(request=prompt)                                   # a job recorded without --opening
        p = os.path.join(d, "judge2.md")
        open(p, "w", encoding="utf-8").write("J/1: OK\nOpening: 0.3–2.2 s\nretelling\n")
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_verdict(ns(project=None, job=d, n=1, verdict="keep", note="t", judge=p))
        self.assertEqual(json.load(open(os.path.join(d, "1.json")))["verdict"]["opening_lips"], [0.3, 2.2])
        self.handoff(d, opening_at=[[0.25, 2.3]])
        got = json.load(open(os.path.join(d, "reel", "handoff-sv.json")))
        self.assertEqual(got["opening_in_take"], {"t": 0.25, "end": 2.3, "how": "manual"})
        self.assertNotIn("line_in_take", got)                               # the one {…} is the opening, not a line

    def test_cuts_are_always_handed_and_the_count_against_the_shots_is_said(self):
        d, ev = self.take(shots=5)
        self.verdict(d)
        said = self.handoff(d, cuts=[3.0, 7.1])
        self.assertEqual(json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["cuts_in_take"], [3.0, 7.1])
        self.assertIn("the job planned 5 shot(s) — the judge's sheets decide", said)
        d, ev = self.take()
        self.verdict(d)
        self.handoff(d)
        self.assertEqual(json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["cuts_in_take"], [])

    def test_the_judge_brief_asks_about_cuts_and_the_opening(self):
        review = " ".join(open(os.path.join(HERE, "..", "references", "review.md"), encoding="utf-8").read().split())
        brief = review[review.index("You are the judge of the video take"):
                       review.index("Behind these questions are paid takes: 1 — the wife in the car")]
        self.assertIn("the second line is «Opening: <from>–<to> s»", brief)
        self.assertIn("cut", brief)
        self.assertEqual(len(re.findall(r"(?<=\s)\d\. ", brief[brief.index("answer the five stop questions"):])), 5)

    def test_a_cartoon_goes_only_as_a_kept_take(self):
        d, ev = self.take()
        self.verdict(d)
        with self.assertRaises(SystemExit):
            self.handoff(d, cartoon=os.path.join(d, "no-such-cartoon.mp4"))
        c, cev = self.take(people=2, objects=[])
        with self.assertRaises(SystemExit) as cm:
            self.handoff(d, cartoon=os.path.join(c, "1.mp4"))       # recorded, but no verdict
        self.assertIn("cartoon", str(cm.exception.code))
        self.verdict(c)
        self.handoff(d, cartoon=os.path.join(c, "1.mp4"))
        self.assertEqual(json.load(open(os.path.join(d, "reel", "handoff-sv.json")))["cartoon"], "take-r2/cartoon.mp4")

    def test_zoom_and_faces_make_sheets(self):
        import shutil as sh
        if not (sh.which("ffmpeg") and sh.which("ffprobe")):
            self.skipTest("no ffmpeg")
        d = tempfile.mkdtemp()
        clip = os.path.join(d, "1.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=480x854:rate=24:duration=3",
                        "-pix_fmt", "yuv420p", clip], check=True)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            sv.main(["zoom", clip, "--box", "0.5,0.5,0.3,0.2", "--from", "1", "--to", "2", "--name", "bowl"])
        self.assertTrue(os.path.exists(os.path.join(d, "1.zoom-bowl-1-2.jpg")), out.getvalue())
        try:
            import cv2  # noqa: F401
        except ImportError:
            return
        with contextlib.redirect_stdout(io.StringIO()) as out:
            sv.main(["faces", clip])
        self.assertTrue(os.path.exists(os.path.join(d, "1.faces.jpg")))
        self.assertIn("no face found", out.getvalue())           # a test pattern has no face: said, not hidden
        with self.assertRaises(SystemExit):
            sv.main(["zoom", clip, "--box", "0.9,0.5,0.3,0.2"])   # the box leaves the frame

ACCEPTED = b'{"id": "gen-vid-1", "status": "pending"}'
DONE = json.dumps({"status": "completed", "usage": {"cost": 0.41}}).encode()


class RunAttempts(unittest.TestCase):
    """What a paid run leaves behind when OpenRouter says no: the real http() and poll() over a fake urlopen, no network."""

    def setUp(self):
        self.d, self.out = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.ws = {"root": None, "base": self.d, "prof": {}, "name": "x", "outputs": self.out,
                   "jobs_file": os.path.join(self.d, "jobs.json")}
        self.olds = (sv.HOME, sv.workspace, sv.model_info, sv.api_key, urllib.request.urlopen, sv.check)
        sv.HOME = tempfile.mkdtemp()
        sv.workspace = lambda a: self.ws
        sv.model_info = lambda model: MODEL
        sv.api_key = lambda ws: "key"
        sv.check = lambda *a: ([], [], {})
        sv.write_json(self.ws["jobs_file"], {"jobs": {"J": {"prompt": "p", "duration": 4, "aspect_ratio": "9:16"}}})
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_approve(ns(project=None, name="yes", usd=5.0, note="t", takes=20))

    def tearDown(self):
        sv.HOME, sv.workspace, sv.model_info, sv.api_key, urllib.request.urlopen, sv.check = self.olds

    def run_job(self, *replies):
        """Each reply: an HTTP status to refuse with, an exception to raise, or the body of the answer."""
        queue = list(replies)

        def fake(req, timeout=None):
            r = queue.pop(0)
            if isinstance(r, int):
                raise urllib.error.HTTPError(req.full_url, r, "no", {}, io.BytesIO(b'{"error":{"code":%d}}' % r))
            if isinstance(r, Exception):
                raise r
            return io.BytesIO(r)
        urllib.request.urlopen = fake
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit) as cm:
            sv.cmd_run(ns(project=None, job="J", approval="yes"))
        return str(cm.exception.code)

    def meta(self, n):
        return json.load(open(os.path.join(self.out, "J", f"{n}.json")))

    def charged(self):
        with sv._ledger_lock() as f:
            return [r["charged"] for r in sv._rows(f).values()]

    def test_an_unjudged_take_or_a_failed_twin_blocks_the_next_run(self):
        os.makedirs(os.path.join(self.out, "J"))
        sv.write_json(os.path.join(self.out, "J", "1.json"), {"status": "completed"})
        self.assertIn("without a verdict", self.run_job(400))
        os.remove(os.path.join(self.out, "J", "1.json"))
        sv.write_json(self.ws["jobs_file"], {"jobs": {"J": {"prompt": "p  q", "duration": 4, "aspect_ratio": "9:16"},
                                                      "K": {"prompt": "p q", "duration": 4, "aspect_ratio": "9:16"}}})
        os.makedirs(os.path.join(self.out, "K"))
        sv.write_json(os.path.join(self.out, "K", "1.json"), {"status": "completed", "verdict": {"verdict": "rewrite"}})
        self.assertIn("same prompt as job K", self.run_job(400))

    def test_the_take_record_carries_people_and_object(self):
        sv.write_json(self.ws["jobs_file"], {"jobs": {"J": {"prompt": "p", "duration": 4, "aspect_ratio": "9:16",
                                                            "people": 3, "objects": ["flag"]}}})
        self.run_job(400)
        self.assertEqual((self.meta(1)["people"], self.meta(1)["objects"]), (3, ["flag"]))

    def test_an_http_refusal_closes_the_attempt(self):
        # two paid takes were refused at POST, $0, yet the reservation stayed and blocked the next run
        msg = self.run_job(402)
        self.assertIn("nothing billed", msg)
        self.assertEqual((self.meta(1)["status"], self.meta(1)["posting"]), ("refused", False))
        self.assertEqual(self.charged(), [0])
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [])
        done = json.dumps({"status": "completed", "usage": {"cost": 0.41}}).encode()
        # a 202 opens with keep-alive whitespace before its JSON (seen on real runs)
        self.assertEqual(self.run_job(b'\n    \n{"id": "gen-vid-1", "status": "pending"}', done, b"mp4"), "0")
        self.assertEqual(self.meta(2)["cost"], 0.41)

    def test_no_answer_stays_open(self):
        # a 5xx may be a gateway's while the job exists; the schema calls a 500 «Unexpected server error»
        for reply, n in ((urllib.error.URLError("reset"), 1), (500, 2), (502, 3), (503, 4), (504, 5)):
            with self.subTest(reply=reply):
                os.path.exists(os.path.join(self.out, "J")) and shutil.rmtree(os.path.join(self.out, "J"))
                self.run_job(reply)
                self.assertTrue(self.meta(1)["posting"])
                self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
                self.assertEqual(len(self.charged()), n)            # both reservations still count

    def test_a_moderation_refusal_closes_the_attempt(self):
        self.assertIn("nothing billed", self.run_job(400))                   # the common real case
        self.assertEqual(self.charged(), [0])

    def age(self, minutes=21):
        then = datetime.now(timezone.utc) - timedelta(minutes=minutes)
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "started": then.isoformat(timespec="seconds")})

    def open_attempt(self):
        self.run_job(502)
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
        self.age()

    def checked(self, n, charged):
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_checked(ns(project=None, job="J", n=n, charged=charged))

    def refused(self, n, charged):
        with self.assertRaises(SystemExit) as cm:
            self.checked(n, charged)
        return str(cm.exception.code)

    def fetch(self, *replies):
        """Each reply as in run_job; nothing given: the job has completed for $0.41 and the file comes."""
        queue = list(replies)

        def fake(req, timeout=None):
            if not replies:
                return io.BytesIO(DONE if "content" not in req.full_url else b"mp4")
            r = queue.pop(0)
            if isinstance(r, int):
                raise urllib.error.HTTPError(req.full_url, r, "no", {}, io.BytesIO(b"{}"))
            return io.BytesIO(r)
        urllib.request.urlopen = fake
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_fetch(ns(project=None, job="J", n=1))

    def test_an_open_attempt_stops_the_next_run_until_it_is_closed(self):
        self.open_attempt()
        self.assertIn("sv checked", self.run_job())                          # an empty queue: any POST would raise
        self.checked(1, 0)
        self.assertEqual(self.charged(), [0])                                # the reservation no longer eats the yes
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [])
        self.assertFalse(self.meta(1)["posting"])
        self.assertIn("sv checked", self.run_job(urllib.error.URLError("reset")))
        self.assertIn("[2]", self.run_job())                                 # closing 1 does not pass the unchecked 2

    def test_a_sum_waits_whatever_the_job_says(self):
        self.run_job(502)
        self.age(19)
        self.assertIn("too early", self.refused(1, 0))
        self.age(21)
        self.checked(1, 0)
        self.assertEqual(self.charged(), [0])

    def test_a_job_that_cannot_be_read_has_a_way_out(self):
        self.assertIn("sv fetch J 1", self.run_job(ACCEPTED, urllib.error.URLError("reset")))
        self.assertIn("too early", self.refused(1, 0))                       # however it stands, nothing goes through at once
        for code in (404, 500):
            with self.assertRaises(SystemExit):
                self.fetch(code)
            self.assertEqual(self.meta(1)["status"], "pending")              # one answer proves nothing about the job
        self.assertIn("[1]", self.run_job())                                 # an empty queue: any POST would raise
        self.age()
        self.checked(1, 0)
        self.assertEqual(self.charged(), [0])

    def test_an_accepted_job_with_a_broken_poll_stops_a_new_run(self):
        msg = self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.assertIn("sv fetch J 1", msg)
        self.assertIn("[1]", self.run_job())                                 # an empty queue: any POST would raise

    def test_a_job_that_expired_without_a_price_stays_open_until_closed(self):
        expired = json.dumps({"status": "expired"}).encode()
        self.assertEqual(self.run_job(ACCEPTED, expired), "1")
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
        self.assertIn("too early", self.refused(1, 0))                       # ended or not, the rule is time
        self.age()
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual(self.meta(1)["status"], "expired")                  # what the vendor said stays
        self.fetch(expired)
        self.assertEqual(self.meta(1)["cost"], 0.41)                         # a later fetch does not blank the sum
        self.assertEqual(self.charged(), [0.41])

    def test_a_take_closed_by_hand_is_still_downloaded_and_billed(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        self.checked(1, 0)                                                   # a wrong zero
        self.fetch()
        self.assertTrue(os.path.exists(os.path.join(self.out, "J", "1.mp4")))
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual(sv.paid_attempts(os.path.join(self.out, "J")), ["1.json"])

    def test_a_poll_running_when_a_sum_is_typed_still_brings_its_bill(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        meta, key = self.meta(1), "key"
        typed = []

        def fake(req, timeout=None):
            if not typed:                                                    # the user closes it between two polls
                typed.append(self.checked(1, 0))
                return io.BytesIO(json.dumps({"status": "in_progress"}).encode())
            return io.BytesIO(DONE if "content" not in req.full_url else b"mp4")
        urllib.request.urlopen, old = fake, sv.POLL_S
        sv.POLL_S = 0
        try:
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                sv.poll(self.ws, "J", 1, meta, key)                          # holds the record from before the close
        finally:
            sv.POLL_S = old
        self.assertEqual(self.charged(), [0.41])
        self.assertIn("not an open attempt", self.refused(1, 0))

    def test_a_sum_stays_open_to_correction_when_the_record_lost_it(self):
        self.open_attempt()
        self.checked(1, 0)
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "cost": None})   # a stale poll wrote it back
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])

    def test_a_broken_ledger_does_not_lose_the_correction(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        self.checked(1, 0)
        path = os.path.join(sv.HOME, "spend.jsonl")
        good = open(path).read()
        open(path, "a").write("{torn\n")
        with self.assertRaises(SystemExit):
            self.fetch()
        open(path, "w").write(good)
        self.fetch()
        self.assertEqual(self.charged(), [0.41])

    def test_a_fetch_without_a_bill_leaves_a_typed_sum_alone(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        self.checked(1, 0.41)
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "cost": 0})        # a stale copy
        self.fetch(json.dumps({"status": "expired"}).encode())
        self.assertEqual(self.charged(), [0.41])
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "cost": None})
        self.fetch(json.dumps({"status": "failed"}).encode())                # and the 0 assumed for a failed job
        self.assertEqual(self.charged(), [0.41])

    def test_a_cost_that_is_no_amount_is_no_bill(self):
        for cost in ("n/a", -0.41):
            with self.subTest(cost=cost):
                shutil.rmtree(os.path.join(self.out, "J"), True)
                self.run_job(ACCEPTED, json.dumps({"status": "completed", "usage": {"cost": cost}}).encode(), b"mp4")
                self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
                self.assertIsNone(self.meta(1)["cost"])
                self.age()
                self.checked(1, 0.41)
                self.assertEqual(self.charged()[-1], 0.41)

    def test_a_cost_left_in_an_old_record_is_no_bill_either(self):
        self.open_attempt()
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "cost": "n/a"})
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])

    def test_a_bill_read_earlier_stays_a_bill(self):
        self.run_job(ACCEPTED, DONE, 503)
        self.fetch(json.dumps({"status": "completed"}).encode(), b"mp4")     # the repeat read comes without usage
        self.assertEqual(self.charged(), [0.41])
        self.age()
        self.assertIn("not an open attempt", self.refused(1, 0))

    def main_ledger(self, usd):
        """A reservation settled by the code on main: no `firm` in the row."""
        with sv._ledger_lock() as f:
            sv._append(f, {"kind": "reserve", "id": "old", "approval": "yes", "usd": 1})
            sv._append(f, {"kind": "settle", "id": "old", "approval": "yes", "usd": usd, "diff": usd - 1, "what": "J/1"})
        sv.write_json(os.path.join(self.out, "J", "1.json"), {"job": "J", "n": 1, "id": "gen-vid-1", "approval": "yes",
                                                              "reservation": "old", "status": "failed", "cost": usd,
                                                              "started": "2026-10-01T00:00:00+00:00"})

    def test_a_zero_written_by_main_still_takes_a_bill(self):
        os.makedirs(os.path.join(self.out, "J"))
        self.main_ledger(0)
        self.fetch(json.dumps({"status": "failed", "usage": {"cost": 0.41}}).encode())
        self.assertEqual(self.charged(), [0.41])

    def test_a_bill_written_by_main_stays_firm(self):
        os.makedirs(os.path.join(self.out, "J"))
        self.main_ledger(0.41)
        self.assertIn("not an open attempt", self.refused(1, 0))

    def test_a_reservation_the_ledger_does_not_know_is_not_closed_here(self):
        self.open_attempt()
        sv.write_json(os.path.join(self.out, "J", "1.json"), {**self.meta(1), "reservation": "other"})
        self.assertIn("not an open attempt", self.refused(1, 0))

    def test_a_correction_cannot_follow_a_bill(self):
        with sv._ledger_lock() as f:
            sv._append(f, {"kind": "reserve", "id": "r", "approval": "yes", "usd": 1})
            sv._append(f, {"kind": "settle", "id": "r", "approval": "yes", "usd": 0.4, "firm": True})
            sv._append(f, {"kind": "correct", "id": "r", "approval": "yes", "usd": 0})
        with self.assertRaises(SystemExit) as cm:
            sv.open_attempts(os.path.join(self.out, "J"))
        self.assertIn("is broken", str(cm.exception.code))

    def test_a_failed_job_billed_later_is_corrected(self):
        self.assertEqual(self.run_job(ACCEPTED, json.dumps({"status": "failed"}).encode()), "1")
        self.assertEqual(self.charged(), [0])
        self.fetch(json.dumps({"status": "failed", "usage": {"cost": 0.41}}).encode())
        self.assertEqual(self.charged(), [0.41])

    def test_an_empty_download_is_not_a_take(self):
        self.run_job(ACCEPTED, DONE, b"")
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
        self.assertFalse(os.path.exists(os.path.join(self.out, "J", "1.mp4")))

    def test_a_take_closed_at_its_bill_without_a_file_cannot_be_kept(self):
        self.run_job(ACCEPTED, DONE, 410)
        self.checked(1, 0.41)
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_verdict(ns(project=None, job="J", n=1, verdict="keep", note="t"))
        self.assertIn("nothing to keep", str(cm.exception.code))

    def test_a_bill_read_after_a_sum_counts_even_if_the_download_fails(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        self.checked(1, 0)
        with self.assertRaises(SystemExit):
            self.fetch(DONE, 503)
        self.assertEqual(self.charged(), [0.41])
        self.assertIn("not an open attempt", self.refused(1, 0))             # the bill is no longer a typed sum

    def test_a_bill_above_its_reservation_cannot_be_typed_away(self):
        self.run_job(ACCEPTED, urllib.error.URLError("reset"))
        self.age()
        self.checked(1, 0)
        with self.assertRaises(SystemExit) as cm:
            self.fetch(json.dumps({"status": "completed", "usage": {"cost": 99}}).encode(), b"mp4")
        self.assertIn("above its reservation", str(cm.exception.code))
        self.assertIn("not an open attempt", self.refused(1, 0))
        self.assertEqual(self.charged(), [99])

    def test_a_finished_take_survives_a_later_404(self):
        self.assertEqual(self.run_job(ACCEPTED, DONE, b"mp4"), "0")
        with self.assertRaises(SystemExit):
            self.fetch(404)
        self.assertEqual((self.meta(1)["status"], self.meta(1)["cost"]), ("completed", 0.41))

    def test_a_repeat_fetch_keeps_the_bill_and_charges_once(self):
        self.assertEqual(self.run_job(ACCEPTED, DONE, b"mp4"), "0")
        self.fetch(json.dumps({"status": "completed"}).encode())
        self.assertEqual(self.meta(1)["cost"], 0.41)
        self.fetch(json.dumps({"status": "completed", "usage": {"cost": 0.30}}).encode())
        self.assertEqual(self.charged(), [0.41])

    def test_a_paid_take_that_failed_to_download_stops_a_new_run(self):
        self.run_job(ACCEPTED, DONE, 410)
        self.assertEqual(self.meta(1)["cost"], 0.41)
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
        self.assertIn("sv fetch", self.run_job())                            # an empty queue: any POST would raise
        self.fetch()
        self.assertTrue(os.path.exists(os.path.join(self.out, "J", "1.mp4")))
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [])

    def test_a_take_gone_for_good_closes_at_its_bill_and_at_nothing_else(self):
        self.run_job(ACCEPTED, DONE, 410)
        self.assertIn("the vendor's bill is $0.41", self.refused(1, 0))      # at once: a bill means the job has ended
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [])
        self.assertEqual(sv.paid_attempts(os.path.join(self.out, "J")), ["1.json"])
        self.assertIn("not an open attempt", self.refused(1, 0))             # and it cannot be typed over afterwards
        self.fetch()                                                         # should the file come back, it is still free
        self.assertTrue(os.path.exists(os.path.join(self.out, "J", "1.mp4")))
        self.assertEqual(self.charged(), [0.41])

    def test_a_take_that_did_not_download_cannot_be_kept(self):
        self.run_job(ACCEPTED, DONE, 410)
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_verdict(ns(project=None, job="J", n=1, verdict="keep", note="t"))
        self.assertIn("is billed — nothing to keep", str(cm.exception.code))

    def test_a_failed_take_cannot_be_kept(self):
        self.assertEqual(self.run_job(ACCEPTED, json.dumps({"status": "failed"}).encode()), "1")
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_verdict(ns(project=None, job="J", n=1, verdict="keep", note="t"))
        self.assertIn("nothing to keep", str(cm.exception.code))

    def test_a_sum_read_wrong_is_corrected(self):
        self.open_attempt()
        self.checked(1, 0)                                                   # looked too early
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual(sv.paid_attempts(os.path.join(self.out, "J")), ["1.json"])
        self.checked(1, 0)
        self.assertEqual(self.charged(), [0])
        self.assertEqual(sv.paid_attempts(os.path.join(self.out, "J")), [])

    def test_a_sum_above_the_reservation_stops_until_it_is_corrected(self):
        self.open_attempt()
        self.assertIn("above its reservation", self.refused(1, 41))
        self.assertIn("a cost above its reservation", self.run_job())
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])

    def test_a_correction_needs_a_settled_reservation(self):
        with sv._ledger_lock() as f:
            sv._append(f, {"kind": "reserve", "id": "r", "approval": "yes", "usd": 1})
            sv._append(f, {"kind": "correct", "id": "r", "approval": "yes", "usd": 0})
        with self.assertRaises(SystemExit) as cm:
            sv.open_attempts(os.path.join(self.out, "J"))
        self.assertIn("is broken", str(cm.exception.code))

    def test_a_charge_cannot_be_nonsense(self):
        self.open_attempt()
        for bad in (-1.0, float("nan"), float("inf")):
            self.refused(1, bad)
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])

    def test_a_charged_attempt_keeps_its_cost_and_blocks_replace(self):
        self.open_attempt()
        self.checked(1, 0.41)
        self.assertEqual(self.charged(), [0.41])
        self.assertEqual((self.meta(1)["status"], self.meta(1)["cost"]), ("checked", 0.41))
        self.assertEqual(sv.paid_attempts(os.path.join(self.out, "J")), ["1.json"])

    def test_only_an_open_attempt_can_be_closed(self):
        self.assertIn("nothing billed", self.run_job(400))
        self.assertIn("not an open attempt", self.refused(1, 0))

    def test_a_project_with_its_own_generator_keeps_its_own_ledger(self):
        self.open_attempt()
        self.ws["prof"] = {"generator": {"run": "own {job}"}}
        self.assertIn("its own spend ledger", self.refused(1, 0))
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [1])

    def test_the_command_line_reaches_it(self):
        self.open_attempt()
        with contextlib.redirect_stdout(io.StringIO()) as out:
            sv.main(["checked", "J", "1", "--charged", "0"])
        self.assertIn("closed at $0.0000", out.getvalue())
        self.assertEqual(self.charged(), [0])

    def test_a_refused_attempt_before_a_paid_one_still_blocks_replace(self):
        folder = os.path.join(self.out, "J")
        os.makedirs(folder)
        sv.write_json(os.path.join(folder, "1.json"), {"status": "refused"})
        sv.write_json(os.path.join(folder, "2.json"), {"status": "completed", "cost": 0.41})
        self.assertEqual(sv.paid_attempts(folder), ["2.json"])
        sv.write_json(os.path.join(folder, "2.json"), {"status": "failed", "cost": 0})
        self.assertEqual(sv.paid_attempts(folder), [])                       # a failed job billed nothing

    def test_a_completed_job_without_a_cost_stays_reserved(self):
        done = json.dumps({"status": "completed"}).encode()
        self.assertEqual(self.run_job(b'{"id": "gen-vid-1", "status": "pending"}', done, b"mp4"), "0")
        self.assertGreater(self.charged()[0], 0)

    def test_a_failed_job_without_a_cost_is_not_left_reserved(self):
        # a paid take: moderation failed the job, usage came empty, the ledger was settled by hand
        fail = json.dumps({"status": "failed", "error": "may be related to copyright restrictions"}).encode()
        self.assertEqual(self.run_job(b'{"id": "gen-vid-1", "status": "pending"}', fail), "1")
        self.assertEqual(self.meta(1)["status"], "failed")
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "J")), [])
        self.assertEqual(self.charged(), [0])

    def test_a_reservation_refused_leaves_no_empty_record(self):
        # three jobs once had an empty 1.json beside the paid 2.json
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_approve(ns(project=None, name="tiny", usd=0.01, note="t"))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            sv.cmd_run(ns(project=None, job="J", approval="tiny"))
        self.assertIn("refusing", str(cm.exception.code))
        self.assertEqual(os.listdir(os.path.join(self.out, "J")), [])


class Singing(unittest.TestCase):
    """A singer lip-syncs our own song given as Audio 1 (two paid probe takes)."""

    def test_clean_singing_prompt_passes(self):
        errs, _ = run(SING, duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertEqual(errs, [])

    def test_words_must_be_in_the_prompt(self):
        errs, _ = run(SING.replace('"I always order a Roy Rogers, and your hand is first in line."', "the song."),
                      duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertTrue(any("verbatim" in e for e in errs))

    def test_audio_1_named_and_continuous(self):
        errs, _ = run(SING.replace("Audio 1", "the song").replace(
                          "from the first frame to the last frame the lead singer keeps singing", "the lead singer sings"),
                      duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertTrue(any("Audio 1" in e for e in errs))
        self.assertTrue(any("first frame to the last" in e for e in errs))

    def test_first_to_last_frame_wording_accepted(self):
        errs, _ = run(SING.replace("the lead singer keeps singing", "the lead singer sings"),
                      duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertEqual(errs, [])

    def test_singer_told_not_to_sing_is_an_error(self):
        bad = "No music, no song, no singing. " + SING + " The speakers stay silent. No music, no song."
        errs, _ = run(bad, duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertTrue(any("closed mouth" in e for e in errs))

    def test_song_file_and_link_go_together_https_only(self):
        d, out = tempfile.mkdtemp(), tempfile.mkdtemp()
        pf = os.path.join(d, "p.txt")
        open(pf, "w").write(SING)
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "jobs.json")}
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            for kw in ({"audio_file": "song.mp3"}, {"audio_url": "https://x/a.mp3"},
                       {"audio_file": pf, "audio_url": "http://x/a.mp3"}):
                with self.subTest(**kw), contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    sv.cmd_add_job(ns(job="S", prompt=pf, about="t", replace=False, story=None, style="plain",
                                      duration=10, people=2, shots=1, audio=True, **kw))
        finally:
            sv.workspace = old

    def test_song_mode_owns_the_sound(self):
        _, _, st = sv.check(SING, "-", None, {}, {}, ns(duration=10, people=2, audio_file="song.mp3"))
        self.assertTrue(st["generate_audio"])                          # no flag: the song turns the sound on
        errs, _ = run(SING, duration=10, people=2, audio=False, audio_file="song.mp3")
        self.assertTrue(any("drop --no-audio" in e for e in errs))       # an explicit --no-audio is an error
        errs, _ = run(SING + " No audio.", duration=10, people=2, audio_file="song.mp3")
        self.assertTrue(any("closed mouth" in e for e in errs))          # and so is 'No audio.' in the text

    def test_request_with_a_song_always_has_sound(self):
        for job_audio in (None, False, 0, "false"):                    # missing or hand-edited job field
            job = {"prompt": "p", "duration": 10, "audio": {"url": "https://x/a.mp3"}}
            if job_audio is not None:
                job["generate_audio"] = job_audio
            with self.subTest(generate_audio=job_audio):
                p = sv.build({"prof": {"defaults": {"generate_audio": False}}}, "J", job, dry=True)
                self.assertIs(p["generate_audio"], True)

    def test_no_lyrics_is_an_error_no_sound_effects_is_not(self):
        errs, _ = run(SING + " No lyrics.", duration=10, people=2, audio_file="song.mp3")
        self.assertTrue(any("closed mouth" in e for e in errs))
        errs, _ = run(SING + " No sound effects.", duration=10, people=2, audio_file="song.mp3")
        self.assertEqual(errs, [])

    def test_does_not_sing_is_not_singing_to_the_end(self):
        bad = SING.replace("the lead singer keeps singing into the microphone", "the lead singer does not sing")
        errs, _ = run(bad, duration=10, people=2, audio_file="song.mp3")
        self.assertTrue(any("first frame to the last" in e for e in errs))
        only_bass = SING.replace("from the first frame to the last frame the lead singer keeps singing into the microphone; ",
                                 "").replace("The bass player plays", "From the first frame to the last frame the bass player plays")
        errs, _ = run(only_bass, duration=10, people=2, audio_file="song.mp3")
        self.assertTrue(any("first frame to the last" in e for e in errs))

    def test_song_with_a_first_frame_refused(self):
        d, out = tempfile.mkdtemp(), tempfile.mkdtemp()
        pf, img = os.path.join(d, "p.txt"), os.path.join(d, "a.png")
        open(pf, "w").write(SING)
        open(img, "wb").write(b"\x89PNG")
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "jobs.json")}
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as e:
                sv.cmd_add_job(ns(job="S", prompt=pf, about="t", replace=False, story=None, style="plain", duration=10,
                                  people=2, shots=1, first_frame=img, audio_file=pf, audio_url="https://x/a.mp3"))
            self.assertIn("first or last frame", str(e.exception.code) + err.getvalue())
        finally:
            sv.workspace = old

    def test_smile_mid_line_warns(self):
        _, warns = run(SING.replace("he strums", "he gives a small smile between two words; he strums"),
                       duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertTrue(any("stopped the singing" in w for w in warns))

    def test_a_neighbour_turning_his_head_does_not_warn(self):
        # the singer example: the man at the next table turns his head, the singer does not
        text = SING.replace("Two people in frame;", "At the left edge, a man at the next table slowly turns his head "
                            "toward the stage. Two people in frame;")
        _, warns = run(text, duration=10, people=2, audio=True, audio_file="song.mp3")
        self.assertFalse(any("stopped the singing" in w for w in warns))

    def test_build_sends_audio_1(self):
        ws = {"prof": {}}
        p = sv.build(ws, "J", {"prompt": "p", "duration": 10, "audio": {"url": "https://x/a.mp3"}}, dry=True)
        self.assertEqual(p["input_references"][-1], {"type": "audio_url", "audio_url": {"url": "https://x/a.mp3"}})


class Resolution(unittest.TestCase):
    """Takes are 480p by default — at add-job and again when a job is built for price or run."""

    def test_built_job_at_720p_refused(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as e:
            sv.build({"prof": {}}, "J", {"prompt": "p", "duration": 10, "resolution": "720p"}, dry=True)
        self.assertIn("480p by default", str(e.exception.code) + err.getvalue())
        for flag in ("true", 1, "yes"):                                  # only a literal true opens it
            with self.subTest(flag=flag), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                sv.build({"prof": {"allow_720p": flag}}, "J", {"prompt": "p", "duration": 10, "resolution": "720p"}, dry=True)
        self.assertEqual(sv.build({"prof": {"allow_720p": True}}, "J", {"prompt": "p", "duration": 10,
                                                                     "resolution": "720p"}, dry=True)["resolution"], "720p")

    def test_720p_refused_at_add_job_without_profile_yes(self):
        d, out = tempfile.mkdtemp(), tempfile.mkdtemp()
        pf = os.path.join(d, "p.txt")
        open(pf, "w").write(ONE)
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "jobs.json")}
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err), \
                    self.assertRaises(SystemExit) as e:
                sv.cmd_add_job(ns(job="J", prompt=pf, about="t", replace=False, story=None, resolution="720p",
                                  duration=20, people=1, shots=1, audio=False))
            self.assertIn("480p by default", str(e.exception.code) + err.getvalue())
            ws["prof"] = {"allow_720p": True}
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                sv.cmd_add_job(ns(job="J", prompt=pf, about="t", replace=False, story=None, resolution="720p",
                                  duration=20, people=1, shots=1, audio=False))
        finally:
            sv.workspace = old



LOCAL_DOCS = ("prompting", "review", "motion", "examples", "history", "animate", "cartoon", "ad", "continuation", "singer",
              "seedream-photos", "vendor", "phone-look")


class DocLinks(unittest.TestCase):
    """Every «<file>.md, «…»» in the scripts, SKILL.md and the references names an existing heading of that file, and
    every references/<file>.md named exists: one rule lives in one place, and a moved rule moves its links."""

    def test_links_match_headings(self):
        import glob
        skill = os.path.join(HERE, "..")
        sources = [os.path.join(HERE, "sv.py"), os.path.join(HERE, "photo.py"), os.path.join(skill, "SKILL.md")] + \
            sorted(glob.glob(os.path.join(skill, "references", "*.md")))
        checked = 0
        for src_path in sources:
            src = open(src_path, encoding="utf-8").read()
            src = re.sub(r'"\s*\n\s*f?"', "", src)          # adjacent string literals joined
            src = re.sub(r"\n\s*#\s*", " ", src)             # comment lines joined
            src = re.sub(r"\n\s*", " ", src)                  # wrapped markdown lines joined
            for doc, title in re.findall(r"\b([a-z][a-z-]*)\.md`?, «([^»]+)»", src):
                if doc in ("SKILL", "CLAUDE"):
                    target = os.path.join(skill, "SKILL.md") if doc == "SKILL" else None
                else:
                    target = os.path.join(skill, "references", doc + ".md")
                if not target:
                    continue
                if not os.path.exists(target):
                    self.assertNotIn(doc, LOCAL_DOCS, f"{os.path.basename(src_path)}: {doc}.md does not exist")
                    continue                                        # another skill's file: its own tests own it
                body = open(target, encoding="utf-8").read()
                heads = re.findall(r"^#{2,3} (?:\d+\. )?(.+)$", body, re.M) + re.findall(r"^#{2,3} (.+)$", body, re.M)
                bold = [b.strip().rstrip(".:") for b in re.findall(r"\*\*([^*]+)\*\*", body)]
                ok = title in heads or title.rstrip(".") in bold                # exact: a heading or a named rule
                self.assertTrue(ok, f"{os.path.basename(src_path)}: {doc}.md has no heading «{title}»")
                checked += 1
            for doc in re.findall(r"(?<![/\w])references/([a-z-]+)\.md", src):     # not another skill's references/
                self.assertTrue(os.path.exists(os.path.join(skill, "references", doc + ".md")),
                                f"{os.path.basename(src_path)}: references/{doc}.md does not exist")
        self.assertGreater(checked, 20)


class Refused402(unittest.TestCase):
    def test_402_says_nothing_was_charged(self):
        # a real run: $1.74 on the balance, a $1.65 take refused with weight_exceeds_budget
        self.assertIn("weight_exceeds_budget", self.refused("POST", "videos"))
        self.assertIn("charged nothing", self.refused("POST", "videos"))

    def test_402_after_an_accepted_post_never_says_rerun(self):
        said = self.refused("GET", "videos/abc")             # the job exists: a rerun would be a second payment
        self.assertIn("HTTP 402", said)
        self.assertNotIn("charged nothing", said)
        self.assertNotIn("rerun", said)

    def refused(self, method, path):
        import urllib.error, urllib.request
        def refuse(req, timeout=None):
            raise urllib.error.HTTPError(req.full_url, 402, "Payment Required", {}, io.BytesIO(b"weight_exceeds_budget"))
        old, urllib.request.urlopen = urllib.request.urlopen, refuse
        try:
            with self.assertRaises(SystemExit) as e:
                sv.http(method, path, "key", None if method == "GET" else {})
        finally:
            urllib.request.urlopen = old
        return str(e.exception.code)


class ReviewFixes(unittest.TestCase):
    """Fixes found in a code review."""

    def setUp(self):
        self.old_home = sv.HOME
        sv.HOME = tempfile.mkdtemp()           # never the real ledger

    def tearDown(self):
        sv.HOME = self.old_home

    def test_project_subfolder_finds_the_profile_above(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, ".claude", "seedance-video"))
        json.dump({"generator": {"run": "true {job}"}}, open(os.path.join(d, sv.PROFILE_REL), "w"))
        sub = os.path.join(d, "films", "ep1")
        os.makedirs(sub)
        ws = sv.workspace(ns(project=sub))
        self.assertEqual(ws["root"], d)
        self.assertEqual(sv.project_cmd(ws, "run", job="J"), "true J")
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_approve(ns(project=sub, name="x", usd=1.0, note="t"))
        self.assertIn("own generator", str(cm.exception.code))
        self.assertFalse(os.path.exists(os.path.join(sv.HOME, "approvals.json")))

    def test_missing_project_folder_is_an_error(self):
        with self.assertRaises(SystemExit) as cm:
            sv.find_profile(os.path.join(tempfile.mkdtemp(), "nope"))
        self.assertIn("no such folder", str(cm.exception.code))

    def test_empty_folder_without_profile_anywhere_above(self):
        d = tempfile.mkdtemp()
        self.assertIsNone(sv.git_root(d))
        self.assertEqual(sv.find_profile(d), (None, {}))

    def test_continuation_opening_after_the_fourth_sentence_is_an_error(self):
        late = "He walks. He stops. He turns. He looks. He waits. Continue Video 1 after its last frame. 0-8 seconds: he sits."
        self.assertEqual(len(sv.extend_errors(late)), 1)

    def test_instead_of_is_an_edit_word(self):
        self.assertEqual(len(sv.extend_warnings("Continue Video 1 after its last frame: a mug instead of the cup.")), 1)

    def add(self, text, **kw):
        d = tempfile.mkdtemp()
        pf = os.path.join(d, "p.txt")
        open(pf, "w").write(text)
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": d, "jobs_file": os.path.join(d, "jobs.json")}
        old, err = sv.workspace, io.StringIO()
        sv.workspace = lambda a: ws
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                sv.cmd_add_job(ns(project=None, job="J", prompt=pf, about="t", story=None, replace=False, **kw))
        finally:
            sv.workspace = old
        return json.load(open(ws["jobs_file"]))["jobs"]["J"], err.getvalue()

    def test_add_job_continuation_with_an_edit_word(self):
        d = tempfile.mkdtemp()
        clip = os.path.join(d, "c.mp4")
        open(clip, "wb").write(b"ftyp c2pa original take")
        olds = (sv.probe, sv.sha256_url)
        sv.probe, sv.sha256_url = (lambda c: (8.0, 854, 480)), (lambda u: None)    # no ffprobe, no network
        try:
            job, err = self.add(Extend.OPEN + ONE.replace("he smiles", "he replaces the cup with a mug and smiles"),
                                style="phone", extend=clip, video_url="https://x/c.mp4", aspect="16:9")
        finally:
            sv.probe, sv.sha256_url = olds
        self.assertEqual(job["extend"]["aspect"], "16:9")
        self.assertIn("edit words", err)

    def test_add_job_refuses_frames_with_references(self):
        # OpenRouter: «frame_images takes precedence»; the vendor: «3 种互斥场景，不可混用» — the refs would vanish in silence
        img = tempfile.mktemp(suffix=".png")
        open(img, "wb").write(b"\x89PNG")
        for kw in ({"first_frame": img}, {"last_frame": img}):
            with self.subTest(kw=kw), self.assertRaises(SystemExit) as cm:
                self.add(ONE, ref=[img], **kw)
            self.assertIn("takes precedence", str(cm.exception.code))
            self.assertIn("made from text", str(cm.exception.code))     # the hint names a path add-job accepts
            self.assertNotIn("one more --ref", str(cm.exception.code))

    def test_input_names_need_their_inputs(self):
        img = tempfile.mktemp(suffix=".png")
        open(img, "wb").write(b"\x89PNG")
        text = ONE.replace("Mark: a 52-year-old", "Image 1 is Mark: a 52-year-old")
        self.add(text, ref=[img])                                                       # Image 1 with one --ref
        self.add(text.replace("Image 1 is Mark", "Image 2 is Mark"), first_frame=img, last_frame=img)   # two frames
        with self.assertRaises(SystemExit) as e:        # a reel take from a first frame says so in its own sentence
            self.add(text.replace("Image 1 is Mark", "Image 1 shows Mark"), first_frame=img, style="phone")
        self.assertIn("does not say «Use Image 1 as the first frame.»", str(e.exception))
        for bad, kw in (("Image 2 is Mark", {"ref": [img]}), ("@image 2 is Mark", {"ref": [img]}),
                        ("@图片2 is Mark", {"ref": [img]}), ("Image 1 is Mark", {}),
                        ("Video 1 shows Mark", {}), ("Audio 1 plays; Mark", {})):
            with self.subTest(bad=bad), self.assertRaises(SystemExit) as cm:
                self.add(ONE.replace("Mark: a 52-year-old", bad + ": a 52-year-old"), **kw)
            self.assertIn("names inputs the job does not have", str(cm.exception.code))


class InputRefWords(unittest.TestCase):
    def test_plain_words_are_not_input_names(self):
        text = "a still image 3D render style, a music video 2000s look; the video 2 seconds later"
        self.assertEqual(sv.input_ref_errors(text, 0, 0, 0), [])

    def test_capital_and_at_names_count(self):
        self.assertTrue(sv.input_ref_errors("Image 2 is the mug.", 1, 0, 0))
        self.assertTrue(sv.input_ref_errors("Continue @video1 after its last frame.", 0, 0, 0))
        self.assertEqual(sv.input_ref_errors("Image 1 is the mug. Audio 1 is the voice.", 1, 0, 1), [])


import photo  # noqa: E402

PHOTO_PRICES = {"id": photo.MODEL, "endpoints": [{"pricing": [
    {"billable": "output_image", "unit": "image", "cost_usd": 0.045},
    {"billable": "output_image", "unit": "image", "cost_usd": 0.09, "variant": "high_resolution"},
    {"billable": "input_image", "unit": "image", "cost_usd": 0.003}]}]}


def photo_examples():
    text = open(os.path.join(HERE, "..", "references", "seedream-photos.md"), encoding="utf-8").read()
    found = re.findall(r"<!-- photo-lint: --kind (\w+) -->\n```text\n(.*?)```", text, re.S)
    return text, found


class PhotoLint(unittest.TestCase):
    """The realism rules of references/seedream-photos.md, «Prompt» (our realism research)."""

    def test_examples_pass(self):
        text, found = photo_examples()
        self.assertEqual(len(found), text.count("```text"))     # every prompt block carries its kind
        self.assertEqual(sorted(k for k, _ in found), ["face", "place", "thing"])
        for kind, body in found:
            with self.subTest(kind=kind):
                self.assertEqual(photo.photo_check(body, kind)[0], [])

    def test_the_glossy_prompt_is_refused(self):
        # the shape of the first glossy («soapy») face prompt of our research
        w1 = ("Photorealistic portrait of a handsome 45-year-old country singer, soft warm stage light from the left, dark "
              "blurred concert background, sharp focus on the eyes, golden hour, natural skin texture, 8K.")
        errs, warns = photo.photo_check(w1, "face")
        self.assertTrue(any("photorealistic" in e and "sharp focus" in e and "8k" in e for e in errs))
        self.assertTrue(any(photo.OPENING in e for e in errs))
        self.assertTrue(any("in focus too" in e for e in errs))
        self.assertTrue(any("no skin smoothing" in e for e in errs))
        self.assertTrue(any("skin flaws" in w for w in warns))

    def test_negated_quality_words_still_fail(self):
        _, found = photo_examples()
        face = dict((k, b) for k, b in found)["face"]
        for word in ("bokeh", "golden-hour", "high-quality", "depth-of-field", "rim-lit", "shallow DOF", "8 K"):
            with self.subTest(word=word):
                errs = photo.photo_check(face.replace("No hat,", f"No {word}, no hat,"), "face")[0]
                self.assertTrue(any(word.lower() in e for e in errs), errs)

    def test_vendor_limits(self):
        _, found = photo_examples()
        face = dict((k, b) for k, b in found)["face"]
        self.assertTrue(any("600" in e for e in photo.photo_check(face + " word" * 400, "face")[0]))
        self.assertTrue(any("not English" in e for e in photo.photo_check(face + " \u0423\u044d\u0439\u0434", "face")[0]))
        self.assertTrue(any("weights" in e for e in photo.photo_check("(rusty pickup:1.3)", "thing", "plain")[0]))
        self.assertEqual(photo.photo_check("A stylized 3D cartoon fox in a red scarf.", "thing", "plain"), ([], []))

    def test_people_in_a_place(self):
        _, found = photo_examples()
        place = dict((k, b) for k, b in found)["place"]
        warns = photo.photo_check(place.replace("No people, ", "A man waves. "), "place")[1]
        self.assertTrue(any("No people" in w for w in warns) and any("kind face" in w for w in warns))


class Photos(unittest.TestCase):
    """photo.py over a fake urlopen: the same ledger and yes as clips, the file kept byte for byte — no network."""

    IMAGE = b"\xff\xd8\xff\xe0 jumbf c2pa manifest " + b"x" * 64

    def setUp(self):
        self.d, self.out = tempfile.mkdtemp(), tempfile.mkdtemp()
        self.ws = {"root": None, "base": self.d, "prof": {}, "name": "x", "outputs": self.out,
                   "jobs_file": os.path.join(self.d, "jobs.json")}
        self.olds = (sv.HOME, sv.workspace, sv.api_key, urllib.request.urlopen)
        sv.HOME = tempfile.mkdtemp()                 # never the real ledger
        sv.workspace = lambda a: self.ws
        sv.api_key = lambda ws: "key"
        _, found = photo_examples()
        self.prompts = {}
        for kind, body in found:
            path = os.path.join(self.d, kind + ".txt")
            open(path, "w").write(body)
            self.prompts[kind] = path
        with contextlib.redirect_stdout(io.StringIO()):
            sv.cmd_approve(ns(project=None, name="yes", usd=0.2, note="t", takes=20))

    def tearDown(self):
        sv.HOME, sv.workspace, sv.api_key, urllib.request.urlopen = self.olds

    def add(self, name, kind, **kw):
        a = argparse_ns(**{"project": None, "name": name, "prompt": self.prompts.get(kind, self.prompts["thing"]), "kind": kind, "style": "phone",
                           "about": "t", "aspect": None, "resolution": None, "ref": None, "replace": False, **kw})
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            photo.cmd_add(a)

    def go(self, name, *replies):
        queue = [json.dumps(PHOTO_PRICES).encode()] + list(replies)
        sent = []

        def fake(req, timeout=None):
            sent.append(req)
            r = queue.pop(0)
            if isinstance(r, int):
                raise urllib.error.HTTPError(req.full_url, r, "no", {}, io.BytesIO(b'{"error":{"code":%d}}' % r))
            if isinstance(r, Exception):
                raise r
            return io.BytesIO(r)
        urllib.request.urlopen = fake
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            try:
                photo.cmd_run(argparse_ns(project=None, name=name, approval="yes"))
            except SystemExit as e:
                code = str(e.code)
        return code, out.getvalue(), sent

    def charged(self):
        with sv._ledger_lock() as f:
            return [r["charged"] for r in sv._rows(f).values()]

    def answer(self, cost=0.045, created=1793750400):
        return json.dumps({"created": created, "data": [{"b64_json": __import__("base64").b64encode(self.IMAGE).decode(),
                           "media_type": "image/jpeg"}], "usage": {"cost": cost}}).encode()

    def test_a_face_is_text_only_and_1k(self):
        ref = os.path.join(self.d, "a.png")
        open(ref, "wb").write(b"png")
        for kw, word in (({"ref": [ref]}, "文生图"), ({"resolution": "2K"}, "1K")):
            with self.subTest(kw=kw), self.assertRaises(SystemExit) as cm:
                a = argparse_ns(project=None, name="f", prompt=self.prompts["face"], kind="face", style="phone",
                                about="t", aspect=None, replace=False, **{"ref": None, "resolution": None, **kw})
                with contextlib.redirect_stderr(io.StringIO()):
                    photo.cmd_add(a)
            self.assertIn(word, str(cm.exception.code))

    def test_prices_from_the_catalogue(self):
        pricing = PHOTO_PRICES["endpoints"][0]["pricing"]
        self.assertEqual(photo.list_price(pricing, "1K", 0), 0.045)
        self.assertEqual(photo.list_price(pricing, "2K", 0), 0.09)
        self.assertAlmostEqual(photo.list_price(pricing, "1K", 2), 0.051)

    def test_a_paid_photo_is_kept_byte_for_byte_and_settled(self):
        self.add("face1", "face")
        code, out, sent = self.go("face1", self.answer())
        self.assertEqual(code, 0)
        body = json.loads(sent[-1].data)
        self.assertEqual((body["model"], body["resolution"], body["aspect_ratio"]), (photo.MODEL, "1K", "3:4"))
        self.assertNotIn("input_references", body)
        path = os.path.join(self.out, "photos", "face1", "1.jpg")
        self.assertEqual(open(path, "rb").read(), self.IMAGE)
        self.assertEqual(self.charged(), [0.045])
        self.assertIn("Show it to the user now", out)
        meta = json.load(open(os.path.join(self.out, "photos", "face1", "1.json")))
        self.assertTrue(meta["face"] and meta["c2pa"])
        self.assertEqual(meta["created"], "2026-11-04T00:00:00+00:00")   # the vendor's time, not ours
        made = datetime.fromisoformat(meta["created"])
        self.assertIn("up to 30", photo.trust_of(meta, now=made + timedelta(days=30)))
        self.assertIn("for 30 days from generation", photo.trust_of(meta, now=made + timedelta(days=31)))

    def test_refusal_is_free_and_no_answer_stays_open(self):
        self.add("face1", "face")
        code, _, _ = self.go("face1", 400)
        self.assertIn("nothing billed", code)
        self.assertEqual(self.charged(), [0])
        import http.client
        code, _, _ = self.go("face1", http.client.RemoteDisconnected("closed"))   # real runs dropped like this
        self.assertIn("MAY have been charged", code)
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "photos", "face1")), [2])
        self.assertEqual(self.charged(), [0, 0.05625])            # the drop counts at its worst case
        code, _, sent = self.go("face1", self.answer())
        self.assertIn("not settled", code)
        self.assertEqual(len(sent), 0)                 # refused before even the price was read

    def test_a_5xx_or_an_unreadable_answer_stays_open(self):
        self.add("face1", "face")
        for n, reply in enumerate((502, json.dumps({"data": [{"image_url": "x"}]}).encode()), 1):
            with self.subTest(reply=reply):
                shutil.rmtree(os.path.join(self.out, "photos", "face1", ), ignore_errors=True)
                self.add("face1", "face")
                code, _, _ = self.go("face1", reply)
                self.assertIn("MAY have been charged", code)
                self.assertEqual(sv.open_attempts(os.path.join(self.out, "photos", "face1")), [1])
                self.assertEqual(len(self.charged()), n)     # each still counts at its worst case

    def test_no_image_with_a_bill_closes_at_the_bill(self):
        self.add("face1", "face")
        code, _, _ = self.go("face1", json.dumps({"data": [], "usage": {"cost": 0.045}}).encode())
        self.assertIn("billed $0.045", code)
        self.assertEqual(self.charged(), [0.045])
        self.assertEqual(sv.open_attempts(os.path.join(self.out, "photos", "face1")), [])

    def test_a_hand_edited_job_is_refused_before_money(self):
        self.add("bar", "place")
        path = os.path.join(self.out, "photos", "bar", "job.json")
        for field, value in (("resolution", "2k"), ("resolution", "4K"), ("kind", "selfie"), ("aspect_ratio", "7:3")):
            with self.subTest(field=field, value=value):
                job = json.load(open(path))
                sv.write_json(path, {**job, field: value})
                code, _, sent = self.go("bar", self.answer())
                self.assertIn("edited by hand", str(code))
                self.assertEqual(len(sent), 0)
                sv.write_json(path, job)
        self.assertEqual(self.charged(), [])

    def test_the_yes_caps_photos_too(self):
        self.add("face1", "face")
        for _ in range(4):
            self.go("face1", self.answer())
        code, _, sent = self.go("face1", self.answer())   # 4 × 0.045 charged + the 5th reserve 0.05625 > the yes of 0.20
        self.assertIn("refusing", str(code))
        self.assertEqual(len(sent), 1)                   # only the free price read, no POST
        self.assertFalse(os.path.exists(os.path.join(self.out, "photos", "face1", "5.json")))
        self.assertEqual(self.charged(), [0.045] * 4)

    def test_an_insert_takes_a_face_reference_and_is_marked(self):
        # a real insert: a sign with a family photo, shown in the edit with a slow zoom
        ref = os.path.join(self.d, "f1.jpg")
        open(ref, "wb").write(b"jpg")
        a = argparse_ns(project=None, name="sign", prompt=self.prompts["thing"], kind="insert", style="phone",
                        about="t", aspect=None, resolution=None, ref=[ref], replace=False)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            photo.cmd_add(a)
        code, _, sent = self.go("sign", self.answer(cost=0.048))
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(sent[-1].data)["input_references"]), 1)
        meta = json.load(open(os.path.join(self.out, "photos", "sign", "1.json")))
        self.assertTrue(meta["insert"] and not meta["face"])
        self.assertIn("never a Seedance input", photo.trust_of(meta))

    def made(self, name, kind, image=None):
        """A paid photo made a minute ago (the trust clock runs from the vendor's `created`)."""
        if image:
            self.IMAGE = image
        self.add(name, kind)
        code, _, _ = self.go(name, self.answer(created=int(datetime.now(timezone.utc).timestamp()) - 60))
        self.assertEqual(code, 0)
        return os.path.join(self.out, "photos", name, "1.jpg")

    def clip(self, **pics):
        """The Seedance request of a clip with these pictures, dry — what price and run build."""
        with contextlib.redirect_stderr(io.StringIO()):
            return sv.build(self.ws, "c", {"prompt": "x", "duration": 5, **pics}, dry=True)

    def test_a_face_is_known_by_its_bytes_wherever_it_lies(self):
        face = self.made("face1", "face")
        made = datetime.fromisoformat(json.load(open(face[:-4] + ".json"))["created"])
        link, copy = os.path.join(self.d, "hero.jpg"), os.path.join(self.d, "copy.png")
        os.symlink(face, link)
        shutil.copy(face, copy)
        moved = os.path.join(tempfile.mkdtemp(), "elsewhere")
        for path in (face, link, copy):
            with self.subTest(path=path):
                self.assertIsNone(sv.seedance_input_error(path, now=made + timedelta(days=30)))
                why = sv.seedance_input_error(path, now=made + timedelta(days=30, seconds=1))
                self.assertIn("30 days from generation", why)
        self.clip(refs=[copy], first_frame=link)          # a fresh face goes through
        shutil.move(self.out, moved)                       # the project folder moved, its records with it
        old = os.path.join(moved, "photos", "face1", "1.jpg")
        self.assertIn("30 days", sv.seedance_input_error(old, now=made + timedelta(days=31)))

    def test_changed_bytes_refuse_a_face_and_not_a_place(self):
        face = self.made("face1", "face")
        place = self.made("hall", "place", image=self.IMAGE + b"place")
        for path in (face, place):
            with open(path, "ab") as f:
                f.write(b" re-saved")
        link = os.path.join(self.d, "hero.jpg")
        os.symlink(face, link)
        for path in (face, link):
            self.assertIn("bytes changed", sv.seedance_input_error(path))
        self.assertIsNone(sv.seedance_input_error(place))
        self.clip(last_frame=link)        # sv sends it: an untrusted face is the vendor's refusal, and that one is free
        self.assertIn("bytes changed", photo.trust_of(json.load(open(face[:-4] + ".json"))))
        os.remove(os.path.join(sv.HOME, sv.PHOTO_INDEX))   # index lost: the record beside the file still knows it
        self.assertIn("bytes changed", sv.seedance_input_error(face))

    def test_a_bill_above_the_reservation_still_indexes_the_photo(self):
        self.add("sign", "insert")
        code, _, _ = self.go("sign", self.answer(cost=0.5, created=int(datetime.now(timezone.utc).timestamp())))
        self.assertIn("above its reservation", code)                 # settle stopped the script
        copy = os.path.join(self.d, "sign-copy.jpg")
        shutil.copy(os.path.join(self.out, "photos", "sign", "1.jpg"), copy)
        self.assertIn("never a Seedance input", sv.seedance_input_error(copy))
        self.assertEqual(self.charged(), [0.5])

    def test_list_reads_the_file_where_the_folder_lies_now(self):
        face = self.made("face1", "face")
        meta = json.load(open(face[:-4] + ".json"))
        moved = os.path.join(tempfile.mkdtemp(), "elsewhere")
        shutil.move(self.out, moved)
        now_at = os.path.join(moved, "photos", "face1", "1.jpg")
        with open(now_at, "ab") as f:
            f.write(b" re-saved")
        self.assertIn("bytes changed", photo.trust_of(meta, file=now_at))

    def test_a_place_or_thing_from_our_face_or_insert_is_refused(self):
        face = self.made("face1", "face")
        sign = self.made("sign", "insert", image=self.IMAGE + b"sign")
        link = os.path.join(self.d, "hero.jpg")
        os.symlink(face, link)
        for kind, ref in (("place", link), ("thing", sign)):
            with self.subTest(kind=kind), self.assertRaises(SystemExit) as cm:
                self.add("laundry", kind, ref=[ref])
            self.assertIn("untrusted", str(cm.exception.code))
        folder = os.path.join(self.out, "photos", "laundry")   # a job.json written by hand gets no further
        sv.write_json(os.path.join(folder, "job.json"), {"kind": "thing", "model": photo.MODEL, "resolution": "1K",
                      "aspect_ratio": "9:16", "style": "phone", "about": "t", "prompt": open(self.prompts["thing"]).read(),
                      "refs": [link]})
        code, _, sent = self.go("laundry")
        self.assertIn("untrusted", code)
        self.assertEqual(len(sent), 0)

    def test_a_broken_index_stops_before_seedance(self):
        pic = os.path.join(self.d, "p.png")
        open(pic, "wb").write(b"png")
        self.assertIsNone(sv.seedance_input_error(pic))      # not ours: no claim either way
        os.makedirs(sv.HOME, exist_ok=True)
        open(os.path.join(sv.HOME, sv.PHOTO_INDEX), "a").write('{"sha256": "x"}\n')
        with self.assertRaises(SystemExit) as cm:
            sv.seedance_input_error(pic)
        self.assertIn("broken", str(cm.exception.code))

    def test_project_flag_after_the_command(self):
        seen = []
        old = photo.cmd_list
        photo.cmd_list = lambda a: seen.append(a.project)
        try:
            photo.main(["list", "--project", "/tmp/p"])
            photo.main(["--project", "/tmp/q", "list"])
        finally:
            photo.cmd_list = old
        self.assertEqual(seen, ["/tmp/p", "/tmp/q"])

    def test_photo_doc_links_match_headings(self):
        src = open(os.path.join(HERE, "photo.py"), encoding="utf-8").read()
        src = re.sub(r'"\s*\n\s*f?"', "", src)
        links = re.findall(r"(vendor|prompting|seedream-photos)\.md, «([^»]+)»", src)
        self.assertGreaterEqual(len(links), 3)
        for doc, title in links:
            heads = re.findall(r"^## (.+)$", open(os.path.join(HERE, "..", "references", doc + ".md"),
                                                    encoding="utf-8").read(), re.M)
            self.assertIn(title, heads, f"{doc}.md has no heading «{title}»")


def argparse_ns(**kw):
    import argparse
    return argparse.Namespace(**kw)


if __name__ == "__main__":
    unittest.main()
