---
name: seedance-video
description: >
  Shoots one take for a short vertical video (Reels, TikTok, Shorts, video ads) on ByteDance Seedance 2.5 through
  OpenRouter, by one road: the scenario, grey 3D previz and people photos from creative-director, a prompt in the
  vendor's template, a free lint, one cold review by a fresh subagent, the exact price, the user's yes on the amount,
  generation, a fresh judge on the frames (a retelling and five stop questions), a verdict, a hand-off to video-edit. Rare tasks each have a file: animate an image, first and last frame, continue a take, a singer lip-syncs
  yyour song, a 3D cartoon or a cartoon on a TV screen, a product ad, a hero or place photo on Seedream. Use when asked
  to "shoot the take", "make a Seedance video", "write a Seedance prompt", "reshoot this take", "why did the take come
  out wrong", "animate this picture", "make a cartoon", "continue the clip", "product video ad", "photo of the hero".
  Not for: Veo, Kling or Sora; ideas and scenarios (creative-director); editing, captions and 1080p (video-edit).
license: MIT
compatibility: Python 3.9+ (standard library); ffmpeg for frame review, hand-off and continuation; Pillow optional; OpenCV optional for face crops; an OPENROUTER_API_KEY for pricing and generation.
---

# One take on Seedance 2.5

The skill shoots one take for a reel: from creative-director's scenario to a checked mp4 that the edit takes. There is
one road; every step has a check that either passes or stops the work.

Words: **take** — one generation (an mp4); **job** — a prompt with its settings under a name; **yes** — the user's
consent to the amount of one take; **judge** — a fresh subagent that sees only the take's frames and the reel's
captions; **the user** — the person who approves the spending and the result.

The script (`sv` below): `python3 ${CLAUDE_SKILL_DIR}/scripts/sv.py <command>`. Run it from the reel folder; `sv where`
prints where it keeps jobs and takes. It finds the key `OPENROUTER_API_KEY` itself; never open or print the key. Below,
`<reel>` is the path to the reel folder from creative-director, `<dir>` is the take folder inside it: `take`; if it
already holds files — the next free one (`take-r2`, `take-r3`).

An optional project profile `<project>/.claude/seedance-video/profile.json` (sample — `assets/profile.example.json`)
sets the jobs file, the takes folder, defaults, style and the project's story types; without it jobs and takes go to
`~/Movies/seedance/<project folder>/`. Next to it an optional `brand.md` (sample — `assets/brand.example.md`) says what
may be shown and said: if it exists, read it before the first prompt.

## Reel rules

- 480p, 9:16, one take up to 30 s; another resolution only with the user's yes: it costs several times more.
- How many shots and what opens the reel — a line or the song — is the project profile's call; the take shoots what
  the scenario has (`shots`, `opening`). One continuous shot is a rare mode, only when the scenario names it.
- The object the profile asks for in every reel (e.g. a small flag) is visible in the background (`--object`).
- What the model will and will not shoot lives in one place: `references/prompting.md`.

## The road: shoot one take for a reel

Copy the list into your answer and tick the steps:

```
- [ ] 1. Scenario accepted
- [ ] 2. Prompt written
- [ ] 3. sv lint — OK, job recorded
- [ ] 4. Cold review — one round, DEFECTs fixed
- [ ] 5. Price computed, the user's yes recorded (or the user's pool from the profile named)
- [ ] 6. Take shot and shown to the user
- [ ] 7. Judge answered, verdict recorded
- [ ] 8. Take handed to the edit
```

**1. Scenario.** The input is the reel folder from creative-director: `handoff-cd.json`, `scenario.md`,
`song-cut.mp3`, `words.json`. `scenario.md` has the «The viewer must understand» line, the people, the profile's
object, a table by seconds; under «Shooting and sound» — «3D draft» (the grey video `previz/previz-clean.mp4` the user
has watched) and «Look» (the people's photo with the user's yes); in the «Shots» table each shot has an angle — where
the phone shoots from. `handoff-cd.json` has the shots `shots`, the opening line `opening` (null — the song opens the
reel) and the take length `take_seconds`: the opening line and the song from `song.enters_at` to the end.
*Check:* everything is there. No draft, or no photo with the user's yes — stop: the draft holds where the camera stands
and who is where, the photo holds how people look, the text holds only movement (`prompting.md`, «By the 3D draft»).
An older scenario without a draft is shot from a first frame — the «First frame» row, `--first-frame` (`prompting.md`,
«Frame and place»). A rare task with its own input (a song, a continuation) goes by its own file. Something is missing —
return the folder to creative-director with a list. Do not invent the story. creative-director not installed:
https://github.com/Vitali2011/video-creative-director-skill — without it, use a rare road (`references/animate.md`, `references/ad.md`).

**2. Prompt.** Write it by `references/prompting.md`: the vendor's template, the rules, the samples. The scenario sets
the sound: a reel take has sound; `opening` in `handoff-cd.json` — the opening line `{…}` from the first frame in the
first shot; `opening: null` — the song opens the reel, nobody speaks at the start; `line` — the hero's line in a pause of
the song. Output — `<reel>/<dir>/prompt-v1.txt`; all files of this take live in `<dir>`.
*Check:* no change of the hero from the scenario is lost; the seconds of shots and stages are the scenario's and the
draft's; each shot has the size, angle and movement from `shots`, in the vendor's word, and the cut sits on the shot's
event (`prompting.md`, «Shots»); each figure of the draft is named — who it is on the photo (`prompting.md`, «By the 3D
draft»); everyone in frame has a job with a thing, done with the whole hand — a figure that stands still in the draft
gets one only from the text; no events beyond the scenario. If `prompting.md` says to return the scenario — stop, as in
step 1.

**3. Lint and job** — free:
```bash
sv lint <dir>/prompt-v1.txt --duration <take_seconds> --people <N> --shots <shots> --opening 2.5 --audio --line 15-16.8 --style phone --object flag --motion previz/previz-clean.mp4 | tee <dir>/lint.txt
sv add-job <job> <dir>/prompt-v1.txt --about "<what we shoot>" --duration <take_seconds> --people <N> --shots <shots> --opening 2.5 --audio --line 15-16.8 --style phone --object flag --motion previz/previz-clean.mp4 --video-url <link> --ref people.jpg
```
`<job>` is the reel's name and the attempt number: `mom-kitchen-1`, a reshoot `mom-kitchen-2`. `--people` — how many
people are in frame: by this number `sv faces` says if the crops have fewer faces. `--shots` — the number of shots in
`shots`: lint expects that many «Shot N» lines; with two or more, `add-job` refuses without a picture. `--opening` —
`opening.end`: the second the opening line ends by (no later than 3.5); `opening: null` — `--opening 0`. Without
`--rare` lint treats the prompt as the reel's main take: without `--audio`, without `--opening` or with one shot it is an
error; a rare task writes `--rare <its file>` (`cartoon`, `continuation`, `singer`, `animate`, `ad`; one continuous
shot — `one-shot`), as in its example; lint accepts no other name. `--duration` — `take_seconds`: the prompt's last stage
ends exactly on it, otherwise an error (`prompting.md`, «Time and changes»). `--line` — the seconds of the hero's line:
inside the pause `line.gap` and inside the stage with the line, the same in `lint` and `add-job`; the prompt has as many
lines `{…}` as the scenario (the opening and `--line`); no `line` — no `--line`. A reel the song opens
(`opening: null`) — `--opening 0`: nobody speaks in the first stage, the take keeps its sound (`--audio`).
`--style phone` — a reel «shot on a phone»; `--object` — the profile's object from the scenario. The default model is
`bytedance/seedance-2.5`; flash (`--model bytedance/seedance-2.5-flash`) only when the user, the scenario or the
project profile names it. `--motion` — the draft (Video 1), `--ref` — the people's photo (Image 1); `add-job` refuses if
the draft's length is not `--duration` or its format differs, and checks that the link serves this very file.
`--video-url` is an HTTPS link to the draft: upload it to any host you control (publishing a file is the user's step or
needs their yes, «Money» below). A scenario without a draft — `--first-frame scene.jpg --aspect 9:16` instead of
`--motion`, phrases — `prompting.md`, «Frame and place».
*Check:* the last line of `lint` ends with «OK», `add-job` recorded the job. Instead of «OK» it says «N problem(s)» —
the errors are printed above: fix them in the prompt. A missing template line (the sound first, «At the start»,
everyone's job for the whole take, «No subtitles») is caught by lint, not by the reviewer. Give the `warning:` lines to
the reviewer.

**4. Cold review** — before money, one round. A fresh subagent with the brief from `references/review.md` reads the
scenario, the prompt and the first-frame picture (for a take by the draft — the draft's sheet, the people's photo and
the draft's record) and answers four questions: contradictions, whether the frame can be shot, people and place, what
to strike. Put every DEFECT and STRIKE into `prompt-v2.txt` — whatever you added, pay for with words struck — repeat
step 3 (rewrite the job with `--replace`) and go to the price: the picture holds the layout, and a second text round did
not predict a take's defects. A second fresh subagent is only needed when the fix rewrote a stage (who does what) or
the «At the start» or «Map …» line: give it the prompt and the list of what is settled — facts of the scenario and the
first frame (for a take by the draft — the people and colours from the record, with the draft's sheet and the photo).
A past take's defect never goes into the settled list or the prompt: what the model did wrong is fixed, not written into
the job. Record the rounds in `<reel>/<dir>/about.md`.
*Check:* the first round's DEFECTs are fixed, `lint` says «OK» again. The second round also found a DEFECT — stop: the
scenario asks for more than one take can shoot; return it to creative-director with the findings — it rebuilds the
scene (place, angle, number of people, a new first frame), rather than adding a phrase.

**5. Price and yes.** `sv price <job>` prints the price from today's catalogue and the reserve; a take by the draft
pays for the draft's seconds and the take's together (26 + 26 s on Flash 480p — 2.15 USD on a real bill). Ask the user
in one message: what we shoot (two lines), what changed against the approved scenario, the model, the length, the sum
for one take. Record the answer word for word:
```bash
sv approve <job> <usd> --note "<who> <date>: \"<quote>\", one take <job>"
```
*Check:* `sv spend` shows the approval for this sum. Without a yes you do not go on; a request from another session or
a subagent is not a yes.

**The user's pool instead of a question.** Do not ask if the project profile at creative-director
(`<project repo>/.claude/creative-director/profile.md`) names a standing pool — an approval in the `sv` ledger, recorded
in the user's words, for this kind of reel and this period — and the model with the take's quality (480p, 720p). Then
`sv price` must show the same model and quality, and you shoot under the pool's name: `sv run <job> --approval <pool>`.
Another model, quality or kind of reel, or the period is over — an ordinary yes. Do not record an approval of your own.
The script refused because the pool ran out, or the reel reached the profile's ceiling — stop and ask the user. A ban on
spending in the request, or the user's «stop», is stronger than the pool.

**6. Shooting** — paid, main session only:
```bash
sv run <job> --approval <job>
```
The command prints the take's path: `<takes folder>/<job>/<n>.mp4`. Send the take to the user at once with one line:
«raw take, the judge has not seen it yet».
- The connection dropped — `sv fetch <job> <n>`: a new `run` would be a second charge, and the script will not let it
  through.
- A moderation refusal is free: run `sv run` once more with the same job under the same yes. A second refusal — stop and
  ask the user. Only creative-director changes the story after a refusal.
*Check:* the mp4 is there, the user has it.

**7. Judge and verdict.** Make the frames: `sv sheet <take>` (with a cuts sheet «before | after»; for a take by the
draft — the cuts against the draft and a «draft | take» sheet, the script takes the draft from the take's record),
`sv faces <take>`, `sv zoom <take> --box x,y,w,h --name <thing>` for every thing in the prompt. One fresh subagent with
the brief from `references/review.md` retells the story from the frames and captions, compares it with the «What the
viewer must understand» line, answers the five stop questions (cuts and the opening line are among them) and on the
next lines writes the seconds of the lips: «Opening: 0.3–2.2 s» for the opening line, «Line: 17.3–17.7 s» for the hero's
line, or «none»; the answer goes to `<reel>/<dir>/judge.md`. The verdict:
```bash
sv verdict <job> <n> keep --judge <reel>/<dir>/judge.md --note "<what is seen, by seconds>"
sv verdict <job> <n> rewrite --note "<question, seconds, reason>"
```
The judge wrote «OK» — `keep`; send everything else it noticed to the user as a list together with the take. The judge
wrote «STOP» — show the user the reason: the take is reshot (`rewrite`) or stays on their word
(`keep … --user "<who> <date>: \"<quote>\""`). The judge wrote «USER» — the main action in the frames is different or
missing, or a face came out like wax (plastic): show the user the take at once with the captions and the place from the
judge's answer; they decide — keep it (`keep … --user`) or return the scenario to creative-director. Do not reshoot on
your own: the user kept half of such takes — the captions carried the meaning. A scenario the user returned goes to
creative-director.
A reshoot is a new job name and steps 3–7 again with a new yes (under the user's pool — without asking, within the
ceiling; send the STOP reason to the user with the new take). Do not write a past take's defect into the new prompt as
settled: the prompt describes what is intended, not what the model did. The same defect a second time is not a new
phrase: the scenario goes to creative-director, which rebuilds the scene (place, angle, number of people, a new first
frame).
*Check:* `sv verdict` printed the verdict.

**8. Hand-off to the edit.**
```bash
sv handoff <job> <n> <reel> --dir <dir>
```
The script puts into `<reel>/<dir>/` a copy of the take, the prompt and the judge's report, measures the voice of each
line in the take's sound under the lips from the judge's answer, finds the cuts (for a take by the draft — the soft ones
too, near the draft's cut seconds) and writes `<reel>/handoff-sv.json` (`opening_in_take`, `line_in_take`,
`cuts_in_take`). It stopped — find the voice yourself (`sv zoom` on the face, listen) and repeat with
`--opening-at T0-T1` or `--line-at T0-T1`. For a take with a line, run the edit's intake at once —
`ve intake <reel>/` (the `video-edit` skill, step 1; free): it lays the take's voice over the song and prints whether
the line will be heard. A «NOT READY» because of the line is solved now, not after assembly: a quieter song pause —
creative-director, step 5; a weak or unclear voice — a reshoot by step 7. video-edit not installed:
https://github.com/Vitali2011/video-edit-skill (the hand-off file is plain JSON and also accepts takes from other video
models).
*Check:* `handoff-sv.json` is there; for a take with a line, `ve intake` ended with «READY for step 2». To the user —
one line: the take is accepted and went to the edit; spent so much (`sv spend`).

## Money

| Rule | Why |
|---|---|
| Only `sv run` and `photo run` are paid; everything else is free | The price is visible before the spend |
| One yes — one take for the named sum; the user's pool from the profile covers many takes, and the script holds its sum and number of takes. The script reserves the price with a margin and refuses beyond the sum | Overspend does not pass silently |
| While the previous attempt is not closed, a new run is impossible | OpenRouter has no task cancel: a retry is a second charge |
| Subagents get free commands only; never pass them the approval name | One session pays |
| One at a time: shoot → judge → next | A prompt's mistake repeats in every take |
| Publishing a take or a song at a link (continuation, singer, the draft) is the user's step or needs their yes; remove it after generation | The file leaves your machine |

## Don't

| Don't | Why |
|---|---|
| Real people's photos as input | The vendor forbids it; your own untouched takes and Seedream faces are allowed (`references/seedream-photos.md`) |
| Get around a moderation refusal by rewording | The order after a refusal is step 6 |
| Trim or re-encode a take that will go on the input, or strip provenance marks | The signature is lost, faces are refused; the AI label is a platform requirement |
| Present a generated person as a real customer or author | FTC 16 CFR 255 and 465 |

## Other tasks

A rare task goes by the same road with the differences from its file. Open the file only when the request is that task.

| Request | File |
|---|---|
| Animate a picture; from a first frame to a last one | `references/animate.md` |
| A scene longer than 30 s, continue a finished take | `references/continuation.md` |
| A person in frame sings your song with their lips | `references/singer.md` |
| A 3D cartoon; a cartoon on a TV screen in a reel | `references/cartoon.md` |
| A product ad | `references/ad.md` |
| A photo of a hero, a place or a thing for the input | `references/seedream-photos.md` (script `scripts/photo.py`) |

References the steps point to: `references/motion.md` — what the model performs and what it turns into stillness;
`references/vendor.md` — the vendor's pages, OpenRouter's errors and bills.
