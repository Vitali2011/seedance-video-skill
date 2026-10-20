#!/usr/bin/env python3
"""sv.py: vendor rules, style pack, project hook, add-job — no network, no ffmpeg.

  python3 -m pytest scripts/test_sv.py -q
"""
import contextlib, io, json, os, sys, tempfile, unittest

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


def ns(**kw):
    base = dict(duration=None, people=None, shots=None, audio=None, style=None, aspect=None, resolution=None, seed=None,
                first_frame=None, last_frame=None, ref=None, first_frame_from=None, extend=None, video_url=None)
    return type("A", (), {**base, **kw})()


def run(text, prof=None, story=None, **kw):
    errs, warns, _ = sv.check(text, "-", None, prof or {}, story or {}, ns(**kw))
    return errs, warns


class Vendor(unittest.TestCase):
    def test_clean_one_take_passes(self):
        self.assertEqual(run(ONE)[0], [])

    def test_segments_must_reach_duration(self):
        errs, _ = run(ONE, duration=30)
        self.assertTrue(any("back to back" in e for e in errs))

    def test_gap_in_segments(self):
        errs, _ = run(ONE.replace("4-12 seconds", "5-12 seconds"))
        self.assertTrue(any("back to back" in e for e in errs))

    def test_brackets_without_sound(self):
        errs, _ = run(ONE.replace("he eats", "he eats {Hm?}"))
        self.assertTrue(any("{}" in e and "no sound" in e for e in errs))

    def test_duration_outside_vendor_range(self):
        errs, _ = run(ONE, duration=40)
        self.assertTrue(any("4-30" in e for e in errs))

    def test_talk_passes(self):
        self.assertEqual(run(TALK, people=2, audio=True)[0], [])

    def test_language_before_line(self):
        errs, _ = run(TALK.replace(" in natural American English", ""), people=2, audio=True)
        self.assertTrue(any("language" in e for e in errs))

    def test_tone_after_line(self):
        errs, _ = run(TALK.replace("{That was me.}", "{That was me.} he whispers."), people=2, audio=True)
        self.assertTrue(any("after a line" in e for e in errs))

    def test_one_no_music_is_not_enough(self):
        text = TALK.replace("No music, no background score, no song, no melody, no humming.\n", "").replace(
            "No music, no song, no melody.", "No music.")
        errs, _ = run(text, people=2, audio=True)
        self.assertTrue(any("no music" in e for e in errs))

    def test_clones_line_for_several_people(self):
        errs, _ = run(TALK.replace("Each person appears once, no clones, no twins. ", ""), people=2, audio=True)
        self.assertTrue(any("clones" in e for e in errs))

    def test_more_than_five_people(self):
        self.assertFalse(any("people —" in e for e in run(TALK, people=5, audio=True)[0]))
        errs, _ = run(TALK, people=6, audio=True)
        self.assertTrue(any("1-5" in e for e in errs))

    def test_profile_line_limits(self):
        errs, _ = run(TALK, prof={"max_lines": 1}, people=2, audio=True)
        self.assertTrue(any("spoken lines" in e for e in errs))

    def test_push_in_needs_end_framing(self):
        errs, _ = run(ONE.replace("she stands still; the framing never moves and", "the camera slowly pushes in and"))
        self.assertTrue(any("end framing" in e for e in errs))
        ok = ONE.replace("she stands still; the framing never moves and",
                         "the camera slowly pushes in from a medium shot to a medium close-up, chest up, and")
        self.assertFalse(any("end framing" in e for e in run(ok)[0]))

    def test_shots(self):
        three = ONE.replace("one continuous take of 20 seconds", "three shots in 20 seconds").replace(
            "the camera never cuts", "each shot holds still").replace(
            "4-12 seconds", "Cut to shot 2, 4-12 seconds").replace("12-20 seconds", "Cut to shot 3, 12-20 seconds")
        self.assertEqual(run(three, shots=3)[0], [])
        errs, _ = run(three.replace("three shots", "a few shots"), shots=3)
        self.assertTrue(any("number of shots" in e for e in errs))
        errs, _ = run(three, shots=1)
        self.assertTrue(any("one continuous take" in e for e in errs))

    def test_brand_and_strong_words(self):
        errs, _ = run(ONE.replace("a plain blue sweater", "a Nike sweater").replace("he smiles", "he is extremely moved and smiles"))
        self.assertTrue(any("brand" in e for e in errs))
        self.assertTrue(any("strong emotion" in e for e in errs))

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
                  "first_frame_from": None, **kw})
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

    def test_replace_refused_after_paid_take(self):
        text = ONE.replace("a shelf", "a shelf and a small speaker")
        self.add(text)
        os.makedirs(os.path.join(self.d, "J1"))
        open(os.path.join(self.d, "J1", "1.json"), "w").write("{}")
        open(self.pf, "w").write(text)
        a = ns(project=self.d, job="J1", prompt=self.pf, about="t", story="r", replace=True, first_frame_from=None)
        with self.assertRaises(SystemExit) as cm:
            sv.cmd_add_job(a)
        self.assertIn("already has a paid take", str(cm.exception.code))

    TWO = """Mark: a 52-year-old White man, stocky, short grey hair, a plain blue sweater.
Vertical 9:16 realistic film, 2 shots in 20 seconds, flat overhead light.
Scene: a plain dining room with a shelf and a small speaker.
Shot 1, 0-10 seconds: wide shot, camera static; he sits at the table and eats.
Cut to shot 2, 10-20 seconds: close shot, camera static; he looks up and smiles.
One person in frame. No subtitles. No audio."""

    def test_several_shots_without_a_reference_image_warn(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.add(self.TWO, people=1, shots=2, duration=20, audio=False, style="plain")
        self.assertIn("no reference image", err.getvalue())

    def test_a_reference_image_keeps_its_place_in_the_order(self):
        pics = []
        for name in ("place.png", "hero.png"):
            pics.append(os.path.join(self.d, name))
            open(pics[-1], "wb").write(b"\x89PNG\r\n\x1a\n")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.add(self.TWO, people=1, shots=2, duration=20, audio=False, style="plain", ref=pics)
        self.assertEqual(json.load(open(self.jobs))["jobs"]["J1"]["refs"], pics)  # --ref order = Image 1, Image 2
        self.assertNotIn("no reference image", err.getvalue())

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


class Brands(unittest.TestCase):
    def test_beats_word_is_not_a_brand(self):
        self.assertFalse(any("brand" in e for e in run(ONE.replace("he eats", "he eats; the story beats land"))[0]))
        self.assertTrue(any("brand" in e for e in run(ONE.replace("a shelf", "a shelf with Beats headphones"))[0]))


class ModelReading(unittest.TestCase):
    """Warnings for what the model misreads (references/prompting.md, "How the model reads text")."""

    def warns_of(self, extra):
        _, warns = run(ONE.replace("Scene: a plain dining room.", "Scene: a plain dining room. " + extra), duration=20)
        return " | ".join(warns)

    def test_sides_in_two_systems(self):
        self.assertIn("two systems", self.warns_of("The camera is to Diane's left; the shelf is at the right edge of the frame."))
        self.assertIn("two systems", self.warns_of("We see her left side; the stove is in the right half of the frame."))
        self.assertNotIn("two systems", self.warns_of("He faces the right edge of the frame; the shelf is at the left edge."))
        self.assertNotIn("two systems", self.warns_of("The camera is to his left."))   # one system only
        # a ring on a hand is not a layout: no clash with frame sides
        self.assertNotIn("two systems", self.warns_of("A ring on his left hand; the cup is in the lower left of the frame."))
        # a good prompt used to warn before forearm/finger/thumb/palm were on the list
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
        # Claude Code replaces $0, $1 … in SKILL.md with the skill's arguments: a price like "$0.10" loses its "$0"
        import re
        text = open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read()
        self.assertEqual(re.findall(r"\$\d", text), [])


class Examples(unittest.TestCase):
    """Every worked prompt in references/examples.md passes lint with its own flags."""

    def test_examples_pass_lint(self):
        import re
        text = open(os.path.join(HERE, "..", "references", "examples.md"), encoding="utf-8").read()
        found = re.findall(r"<!-- lint: (.*?) -->\n```text\n(.*?)```", text, re.S)
        self.assertEqual(len(found), text.count("```text"))   # a block without its lint line fails here
        for flags, body in found:
            with self.subTest(flags=flags, start=body[:60]):
                f = flags.split()
                kw = {"duration": int(f[f.index("--duration") + 1]), "people": int(f[f.index("--people") + 1]),
                      "shots": int(f[f.index("--shots") + 1]), "audio": "--audio" in f}
                style = f[f.index("--style") + 1]
                errs, warns, _ = sv.check(body, "-", None, {}, {"style": style}, ns(**kw))
                self.assertEqual(errs, [])
                # an example is copied as is: it must not carry what the model misreads (prompting.md, "How the model
                # reads text")
                self.assertEqual([w for w in warns if "two systems" in w or "does not compute" in w], [])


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
        sv.cmd_approve(ns(name="ok", usd=3.0, note="t"))
        rid = sv.reserve("ok", 2.5, "t")
        with self.assertRaises(SystemExit):
            sv.reserve("ok", 1.0, "t")       # 2.5 + 1.0 > 3.0
        sv.settle("ok", rid, 2.0, "t")
        sv.reserve("ok", 1.0, "t")           # settled 2.0 + 1.0 fits
        with self.assertRaises(SystemExit):
            sv.cmd_approve(ns(name="ok", usd=5.0, note="t"))   # a name is used once
        sv.cmd_approve(ns(name="tight", usd=1.0, note="t"))
        rid = sv.reserve("tight", 0.5, "t")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            sv.settle("tight", rid, 0.6, "t")                   # cost above its reservation stops the run
        with self.assertRaises(SystemExit):
            sv.reserve("tight", 0.1, "t")                       # and the approval takes no more reservations

    def test_attempt_numbers_and_unsure_posts(self):
        self.assertEqual([sv.next_n(self.out), sv.next_n(self.out)], [1, 2])   # claimed atomically
        sv.write_json(os.path.join(self.out, "1.json"), {"posting": True})
        sv.write_json(os.path.join(self.out, "2.json"), {"posting": True, "id": "x"})
        self.assertEqual(sv.unsure_attempts(self.out), [1])

    def test_dash_segments_are_checked(self):
        bad = ONE.replace("4-12 seconds", "5–12 seconds")
        self.assertTrue(any("back to back" in e for e in run(bad)[0]))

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

    def test_default_outputs_outside_the_repo(self):
        ws = sv.workspace(ns(project=None))
        self.assertTrue(ws["outputs"].startswith(os.path.expanduser("~/seedance-video/")))
        self.assertFalse(ws["jobs_file"].startswith(ws["base"] + os.sep))


class CutPairs(unittest.TestCase):
    """The frames shown around a cut stay inside the clip (a cut in the last 0.1 s used to ask ffmpeg for a frame past
    the end, which writes nothing, and the sheet crashed)."""

    def test_after_frame_inside_the_clip(self):
        before, after = sv.pair_times(19.98, 20.04)
        self.assertAlmostEqual(before, 19.83); self.assertAlmostEqual(after, 19.99)

    def test_ordinary_cut(self):
        before, after = sv.pair_times(11.0, 20.04)
        self.assertAlmostEqual(before, 10.85); self.assertAlmostEqual(after, 11.1)


class Motion(unittest.TestCase):
    """references/motion.md: rhythm and small repeated moves render as stillness."""

    # a paid prompt with two segments that came out as stillness and one that worked
    MUMMY = ("2-7 seconds: the woman's hand withdraws out of the frame; at once Jake's whole upper body starts to jerk in "
             "rhythm while he stays seated: his head and shoulders snap up and down in big stiff wooden jerks, about two "
             "jerks every second, like a wind-up toy, his wrapped hands still on his knees.\n"
             "7-8 seconds: Jake rises from the sofa stiffly in one straight piece, like a plank tilting upright.\n"
             "8-14 seconds: arms straight out in front, Jake does a stiff wooden mummy shuffle in rhythm: he lifts one "
             "foot and plants it a step toward the left edge of the frame, then a step back toward the right edge, one "
             "step every second, his body rigid like a robot.\n")

    def test_the_failed_mummy_take_warns_on_exactly_its_two_still_segments(self):
        w = sv.motion_warnings(self.MUMMY)
        self.assertEqual([x.split("«")[1][:4] for x in w], ["2-7 ", "8-14"])

    def test_changes_of_pose_and_camera_lines_do_not_warn(self):
        text = ("4-5 seconds: he stands up, arms straight out in front.\n"
                "5-13 seconds: he walks slowly toward the camera, three big stiff steps, and stops.\n"
                "13-18 seconds: he throws both arms above his head and jumps up and down.\n"
                "Camera: the framing sways slightly with her hand, never cuts.")
        self.assertEqual(sv.motion_warnings(text), [])

    def test_label_variants_and_wrapped_lines_are_read(self):
        text = ("Shot 2, 4-9 seconds: medium shot; she sits on the porch\n  and taps her foot to the beat.\n"
                "- 0-3 s: he steps left and right in place.\n"
                "(2.5-4 sec) the dog wags its tail.\n"
                "Look: ordinary phone video.\n")
        self.assertEqual(len(sv.motion_warnings(text)), 3)

    def test_lint_reports_it(self):
        _errs, warns, _ = sv.check(ONE.replace("12-20 seconds: ", "12-20 seconds: she nods to the beat; "), "-", None, {},
                                   {}, ns())
        self.assertTrue(any("rests on rhythm" in w for w in warns))
        self.assertFalse(any("rests on rhythm" in w for w in sv.check(ONE, "-", None, {}, {}, ns())[1]))

    def test_examples_carry_no_rhythm_step(self):
        # an example is copied as is: a paid example must not teach a step the model drops
        import re
        text = open(os.path.join(HERE, "..", "references", "examples.md"), encoding="utf-8").read()
        bodies = re.findall(r"```text\n(.*?)```", text, re.S)
        self.assertGreaterEqual(len(bodies), 11)
        for body in bodies:
            with self.subTest(start=body[:60]):
                self.assertEqual(sv.motion_warnings(body), [])


class Extend(unittest.TestCase):
    """Continuation with the previous take as Video 1 (tested through OpenRouter on Seedance 2.5)."""

    OPEN = ("Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the same poses and "
            "facing, the same camera position, framing and light.\n")

    def test_price_with_video_input_matches_the_bill(self):
        # a real bill: 8 s of Video 1 + 8 s out at 854x480 → 16 × 400.3 × 24 tokens at $0.0000064 = $0.983808 (bill)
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
        self.assertEqual(len(sv.extend_errors(self.OPEN + "Replace the cup with a mug.")), 1)
        self.assertEqual(len(sv.extend_errors(self.OPEN + "Use the reference video for the room.")), 1)
        self.assertEqual(sv.extend_errors(self.OPEN + "0-8 seconds: he walks instead of running."), [])  # plain English

    def test_add_job_refuses_a_trimmed_clip(self):
        d = tempfile.mkdtemp()
        clip, pf = os.path.join(d, "c.mp4"), os.path.join(d, "p.txt")
        open(clip, "wb").write(b"ftypmp42 no manifest here")
        open(pf, "w").write(self.OPEN + ONE)
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": d, "jobs_file": os.path.join(d, "jobs.json")}
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            for extra in ({"video_url": None}, {"video_url": "https://x/c.mp4"}):
                with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    sv.cmd_add_job(ns(project=None, job="J1", prompt=pf, about="t", story=None, replace=False,
                                      style="phone", extend=clip, **extra))
        finally:
            sv.workspace = old
        self.assertFalse(os.path.exists(ws["jobs_file"]))

    def test_trimmed_clip_is_refused_for_its_manifest(self):
        d = tempfile.mkdtemp()
        clip, pf = os.path.join(d, "c.mp4"), os.path.join(d, "p.txt")
        open(clip, "wb").write(b"ftypmp42 no manifest here")
        open(pf, "w").write(self.OPEN + ONE)
        ws = {"root": None, "base": d, "prof": {}, "name": "x", "outputs": d, "jobs_file": os.path.join(d, "jobs.json")}
        old, err = sv.workspace, io.StringIO()
        sv.workspace = lambda a: ws
        try:
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
                sv.cmd_add_job(ns(project=None, job="J1", prompt=pf, about="t", story=None, replace=False,
                                  style="phone", extend=clip, video_url="https://x/c.mp4"))
        finally:
            sv.workspace = old
        self.assertIn("no C2PA manifest", str(cm.exception.code))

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


class Takes(unittest.TestCase):
    def test_still_runs(self):
        # per-second change of a take with a 1-s action, then the model holds the picture 6–8 s
        self.assertEqual(sv.still_runs([1.9, 1.8, 2.7, 0.5, 11.0, 3.1, 1.1, 0.6]), [(6, 8)])
        self.assertEqual(sv.still_runs([6.1, 6.8, 6.6, 11.0, 5.4, 4.0, 4.1, 3.7]), [])      # its reshoot with a lasting action
        self.assertEqual(sv.still_runs([2.6, 0.2, 0.2, 0.5, 4.9, 0.4]), [(1, 4)])           # a single still second is not a run

    def test_verdict_and_yield(self):
        out = tempfile.mkdtemp()
        ws = {"root": None, "base": out, "prof": {}, "name": "x", "outputs": out, "jobs_file": os.path.join(out, "j.json")}
        os.makedirs(os.path.join(out, "A"))
        sv.write_json(os.path.join(out, "A", "1.json"), {"status": "completed", "cost": 2.0, "request": {"duration": 20}})
        sv.write_json(os.path.join(out, "A", "2.json"), {"status": "completed", "cost": 2.0, "request": {"duration": 20}})
        old = sv.workspace
        sv.workspace = lambda a: ws
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    sv.cmd_verdict(ns(project=None, job="A", n=1, verdict="keep", note="t", kept=None))  # keep needs --kept
                sv.cmd_verdict(ns(project=None, job="A", n=1, verdict="reroll", note="random hand glitch", kept=None))
                sv.cmd_verdict(ns(project=None, job="A", n=2, verdict="keep", note="t", kept=12))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                sv.cmd_yield(ns(project=None))
        finally:
            sv.workspace = old
        self.assertIn("cost of a usable second $0.33", buf.getvalue())     # $4 for 12 s
        sv.workspace = lambda a: ws
        try:
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                sv.cmd_verdict(ns(project=None, job="A", n=1, verdict="reroll", note="t", kept=5))  # rejected: no seconds
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                sv.cmd_verdict(ns(project=None, job="A", n=2, verdict="keep", note="t", kept=25))   # longer than the take
            with contextlib.redirect_stdout(io.StringIO()):
                sv.cmd_verdict(ns(project=None, job="A", n=2, verdict="stop", note="two approaches failed", kept=None))
            with self.assertRaises(SystemExit) as cm:
                sv.cmd_run(ns(project=None, job="A", approval="any", after_checking=False))
            self.assertIn("verdict «stop»", str(cm.exception.code))                 # refused before any network or money
        finally:
            sv.workspace = old
        self.assertEqual([v["verdict"] for v in sv.verdicts(os.path.join(out, "A"))], ["reroll", "stop"])   # the last verdict of a take wins


if __name__ == "__main__":
    unittest.main()
