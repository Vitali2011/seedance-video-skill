# Seedance 2.5 video skill for Claude Code

**A Claude Code skill (Agent Skill) that shoots one checked take for a short vertical video on ByteDance Seedance 2.5
through OpenRouter — for creators, marketers and small brands who make Reels, TikTok and Shorts with an AI video
generator and want takes that look intended, not random.**

It turns a scenario into a prompt written the way the Seedance prompt guide says, lints it for free, has a fresh
subagent read it cold, shows the exact price before anything is spent, generates only after your yes, and then has a
second fresh subagent judge the frames like a muted feed viewer. Text-to-video, image-to-video, shots cut on a grey 3D
previz, consistent characters from Seedream photos, spoken lines with lip-sync, a singer who sings your own song, 3D
cartoons and product clips for UGC video ads — each with its rules, its reasons and the paid takes behind them.

## Made with this pipeline

Real reels from [Write a Song for Me](https://www.instagram.com/writeasongforme/), a personalized-song gift brand, made
with earlier versions of these three skills: the scenario and the song cut by creative-director, the takes on
Seedance 2.5 by seedance-video, the assembly and captions by video-edit. The previews are 8 silent seconds; click one
to watch the reel with sound on Instagram. All reels: [@writeasongforme](https://www.instagram.com/writeasongforme/).

<table>
<tr>
<td align="center" width="33%"><a href="https://www.instagram.com/reel/Dfz3mNnCI1j/"><img src="https://raw.githubusercontent.com/Vitali2011/video-creative-director-skill/main/docs/examples/grandpa-radio.gif" width="240" alt="Grandpa thinks it's the radio — AI short video made with Claude Code and Seedance 2.5"></a><br><b>Grandpa thinks it's the radio</b><br>A grandson's song for his grandpa's 80th, played in the truck</td>
<td align="center" width="33%"><a href="https://www.instagram.com/reel/Dfim7rbjMKM/"><img src="https://raw.githubusercontent.com/Vitali2011/video-creative-director-skill/main/docs/examples/soldier-home.gif" width="240" alt="Dad doesn't know I'm home — AI short video made with Claude Code and Seedance 2.5"></a><br><b>Dad doesn't know I'm home</b><br>A soldier surprises his dad while a singer performs the song</td>
<td align="center" width="33%"><a href="https://www.instagram.com/reel/DgRKG81o0u5/"><img src="https://raw.githubusercontent.com/Vitali2011/video-creative-director-skill/main/docs/examples/trucker-last-day.gif" width="240" alt="His last day trucking — AI short video made with Claude Code and Seedance 2.5"></a><br><b>His last day trucking</b><br>A son's song for his dad's final run</td>
</tr>
</table>

## Part of a 3-skill AI short-video pipeline

```mermaid
flowchart LR
    CD["creative-director<br/>brief, scenario, song cut,<br/>3D previz, cold review"] -->|handoff-cd.json| SV["seedance-video (this repo)<br/>prompt, lint, price,<br/>Seedance 2.5, frame judge"]
    SV -->|handoff-sv.json| VE["video-edit<br/>assembly, captions, checks,<br/>1080×1920, post copy"]
    VE --> F["final/"]
```

| Skill | What it does |
|---|---|
| [creative-director](https://github.com/Vitali2011/video-creative-director-skill) | Turns a brief into a scenario by seconds, cuts the song, builds a grey 3D previz in Blender and hands the reel folder over |
| [seedance-video](https://github.com/Vitali2011/seedance-video-skill) — **this repo** | Shoots the take on Seedance 2.5: prompt, lint, cold review, price, your yes, generation, frame judge, hand-off |
| [video-edit](https://github.com/Vitali2011/video-edit-skill) | Assembles the reel locally: take plus song, captions in the safe zone, loudness, 1080×1920, post copy |

Each skill works on its own, but the main road of this one expects creative-director's reel folder; without it you
use the rare roads (animate a picture, product ad, cartoon, continuation, singer).

## Install

All three side by side (folder names must match the skill names):

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills
git clone https://github.com/Vitali2011/video-creative-director-skill creative-director
git clone https://github.com/Vitali2011/seedance-video-skill seedance-video
git clone https://github.com/Vitali2011/video-edit-skill video-edit
```

Or with the [skills CLI](https://github.com/vercel-labs/skills), which puts Claude Code skills into `~/.claude/skills/`
(the `git clone` lines above are the route we test):

```bash
npx skills add Vitali2011/video-creative-director-skill -g -a claude-code
npx skills add Vitali2011/seedance-video-skill -g -a claude-code
npx skills add Vitali2011/video-edit-skill -g -a claude-code
```

This skill only:

```bash
git clone https://github.com/Vitali2011/seedance-video-skill ~/.claude/skills/seedance-video
```

For one project only, clone into `<project>/.claude/skills/seedance-video` instead. Claude Code picks skills up from
both places ([Agent Skills in Claude Code](https://code.claude.com/docs/en/skills)).

Requirements:

- Python 3.9+ — the scripts use the standard library only; macOS or Linux (the spend ledger uses `fcntl`).
- `ffmpeg` — contact sheets, cuts, the voice measure at hand-off, continuation.
- Optional: Pillow (time stamps on contact sheets), OpenCV (`sv faces` crops), `pytest` for the tests.
- Blender — only for creative-director's 3D previz, not for this skill.
- An [OpenRouter](https://openrouter.ai) API key with credit: `OPENROUTER_API_KEY` in your environment, in the
  project's `.env`, or in a file named by `~/.claude/seedance-video/config.json` (`{"env_file": "~/path/.env"}`). The
  scripts never print it and nothing in this repo stores it; `.env` is git-ignored.

## Quick start

> Shoot the take for the reel in `reels/grandpa-snow/` — creative-director already made the scenario, the 3D draft
> and the photo of the two of them.

Claude will:

1. Check the reel folder: the scenario, `handoff-cd.json`, the grey draft you watched and the people's photo you
   approved. Anything missing goes back to creative-director with a list.
2. Write `take/prompt-v1.txt` in the vendor's template: the sound line, the vendor's sentence for a 3D clay-model
   reference, each person mapped to a figure colour, shots on the draft's seconds, a job for everyone's hands.
3. Run `sv lint` (free) and record the job; a missing template line or an unplayable ask («bobs his head to the beat»)
   is an error before any money.
4. Start one fresh subagent as a cold reviewer; fix its DEFECT and STRIKE findings.
5. Run `sv price`: «25 s on Flash 480p with a 25 s draft — about 2.07 USD». Ask you for a yes with that amount.
6. Generate, download the mp4 and send it to you at once as a raw take.
7. Build contact sheets, a cuts sheet against the draft and face crops; a fresh judge retells the story from the frames,
   compares it with what the viewer must understand and answers five stop questions: `OK`, `STOP` or `USER`.
8. Record the verdict and hand the take to video-edit: `handoff-sv.json` with the measured seconds of each spoken line
   and the cuts inside the take.

## What it does

- **Text-to-video and image-to-video** on Seedance 2.5 and 2.5 Flash, 4–30 s, 9:16, 16:9, 1:1, 3:4, 4:3, 21:9.
- **Shot by a 3D previz:** the grey Blender draft goes in as Video 1, so cuts land within a fraction of a second of the
  draft's cuts and people keep their places.
- **Consistent characters:** a face photo made on Seedream 5.0 Pro (text→image, the only kind Seedance trusts) goes in as
  a reference; `scripts/photo.py` lints, prices and generates it.
- **Lip-sync:** spoken lines in `{…}` with the language and delivery; a singer road where your own song goes in as
  Audio 1 and the singer sings it word for word.
- **Rare roads:** animate a picture, first frame to last frame, continue a finished take with the previous take as
  Video 1, a 3D cartoon and a cartoon on a TV screen, a product ad.
- **A free linter** for the vendor's prompt rules and the reel template: missing lines, a length or aspect in the text,
  sides in two systems, shares of the frame, asks the model leaves unplayed, imaginary props, a video call in the scene.
- **Money guards:** the exact price from the live catalogue, an approval per take recorded in your words, a reserve of
  list price × 1.25, no second run while an attempt is open, one ledger across projects.
- **Review:** contact sheets with near-still and black-frame detection, cut pairs, a draft-versus-take sheet, face
  crops, a cold prompt review and a frame judge — both fresh subagents.
- **Hand-off:** `handoff-sv.json` for video-edit with the take, the verdict, the cuts and the spoken lines measured in
  the take's own sound.

Commands: `sv where`, `lint`, `add-job`, `price`, `approve`, `spend`, `run`, `fetch`, `checked`, `sheet`, `faces`,
`zoom`, `verdict`, `handoff`; `photo lint`, `add`, `price`, `run`, `checked`, `list`. Only `sv run` and `photo run`
are paid.

## Cost

OpenRouter bills Seedance per video token: `width × height × 24 / 1024` tokens per second of video. Rates from the
[OpenRouter video models API](https://openrouter.ai/api/v1/videos/models), checked 2026-11-30:

| Output | Seedance 2.5 | Seedance 2.5 Flash |
|---|---|---|
| Rate per video token | 0.0000107 USD (1080p: 0.0000117) | 0.000007 USD |
| 480p (480×854), per second | ≈ 0.103 USD | ≈ 0.067 USD |
| 480p, 20 s take | ≈ 2.06 USD | ≈ 1.35 USD |
| 720p (720×1280), per second | ≈ 0.231 USD | ≈ 0.151 USD |
| 1080p (1080×1920), per second | ≈ 0.569 USD | not offered |
| 480p with a video on the input (3D draft or continuation), per input + output second | ≈ 0.061 USD | ≈ 0.041 USD |

A 26 s take shot by a 26 s draft on Flash 480p is 52 billed seconds ≈ 2.15 USD — the same as a real bill. Sound costs
nothing extra, and failed generations and moderation refusals are not billed («failed generations are not billed»,
OpenRouter). Seedream 5.0 Pro photos: 0.045 USD at 1K, 0.09 USD at 2K, plus 0.003 USD per input image
([catalogue](https://openrouter.ai/api/v1/images/models/bytedance-seed/seedream-5-0-pro/endpoints), checked
2026-11-30). Prices change: `sv price` and `photo price` read the live catalogue before every spend.

The cold review and the judge are subagents of your Claude Code session; they use your Claude usage, not OpenRouter.
video-edit is free and local.

## Honest limits

- One take is 4–30 s. A longer scene is a chain of continuation links, and the face drifts from link to link.
- Through OpenRouter: no draft mode, no editing of a finished video, no last-frame export; Flash has no 1080p.
- No exact text: letters, signs and app screens come out garbled — add text at the edit.
- Small rhythmic motion (nods, sways, foot taps) and held poses come out as stillness; a job of the whole hand with a
  thing works.
- A place is not held by text across a cut — it needs a picture (a first frame, a reference or the 3D draft).
- With sound on, the model sometimes adds its own music despite the negation (4 of 9 of our takes with sound); the
  edit lays yyour song over the take's room sound.
- Photos of real people are refused by the vendor. Seedream faces are trusted only untouched and for 30 days; that the
  trust holds through OpenRouter is an assumption each first take checks (a refusal on the input is free).
- `seed` does not make a take repeatable; generation takes 2–5 minutes; OpenRouter keeps the file briefly, so the
  script downloads it at once. Video generation is not eligible for OpenRouter's Zero Data Retention.
- The linter matches phrases; meaning is for the cold reviewer and the judge.
- Written and tested as a Claude Code skill; other agents are not tested.

## Terms

Generated video is subject to the terms of OpenRouter and of the model provider. Read them before commercial use:
[OpenRouter Terms](https://openrouter.ai/terms), [BytePlus Terms of Service](https://www.byteplus.com/en/legal/terms-of-service)
and the provider details on the [model page](https://openrouter.ai/bytedance/seedance-2.5). This skill makes no promise
about commercial rights to the output. Keep the platforms' AI labels on, and never present a generated person as a
real customer.

## How it works

1. **Scenario** — the reel folder from creative-director: scenario, shots, opening line, take length, 3D draft, photo.
2. **Prompt** — the vendor's template, every rule with its quote and the take behind it (`references/prompting.md`).
3. **Lint and job** — `sv lint`, then `sv add-job`; free.
4. **Cold review** — one fresh subagent, four questions; a second round only after a rewritten stage.
5. **Price and yes** — `sv price`, then your yes for that amount, recorded with `sv approve`.
6. **Shooting** — `sv run`, paid, main session only; `sv fetch` after a dropped connection, never a second run.
7. **Judge and verdict** — sheets, crops, one fresh judge, `sv verdict`.
8. **Hand-off** — `sv handoff` writes `handoff-sv.json` for video-edit.

## Files

```
SKILL.md                 the road, money rules, don'ts (loaded when the skill triggers)
references/              prompt rules, reviewer and judge briefs, motion log, vendor links, one file per rare task
scripts/sv.py            lint, price, approve, run, fetch, sheet, faces, zoom, verdict, handoff
scripts/photo.py         Seedream 5.0 Pro photos: lint, price, run, list
scripts/test_sv.py       offline tests: python3 -m pytest scripts -q
scripts/testdata/        prompts the tests lint
assets/                  sample project profile and brand rules (a fictional bakery)
evals/evals.json         test prompts for the skill
```

## FAQ

**How much does a Seedance 2.5 video cost on OpenRouter?**
About 0.10 USD per second at 480p on Seedance 2.5 and about 0.07 USD on Flash (catalogue of 2026-11-30); a 20 s 480p
take is about 2.06 USD or 1.35 USD. `sv price` prints today's exact figure before any spend.

**Can I use it without creative-director and video-edit?**
Yes, partly. The rare roads (animate a picture, product ad, cartoon, continuation, singer) need no reel folder, and the
finished take is a plain mp4. The main reel road expects creative-director's scenario, previz and photo, and the
hand-off file is made for video-edit.

**How do I keep the same character across several takes?**
Make one face photo on Seedream 5.0 Pro from text (`scripts/photo.py`), keep the file untouched, and give it to every
take as a reference or inside the scene's first frame. Image-to-image faces and faces from other generators are not
trusted by Seedance.

**Does it do lip-sync?**
Yes. Spoken lines go in `{…}` with the language and delivery, and the judge reads the seconds of the lips. For a singer,
your own song goes in as Audio 1 and the prompt carries the sung words verbatim; video-edit then fits the picture to
your recording.

**Can I use a photo of a real person?**
No. The vendor refuses real faces on the input. Use a generated face (Seedream, text→image) or a drawn character.

**Why does my take have music or subtitles I did not ask for?**
The model adds them unless the prompt says otherwise in the vendor's way: the music negation as a list at the start and
the end, and «No subtitles» at the end. The template and `sv lint` put both in.

**Does it work with Veo, Kling, Sora or Runway?**
No. The prompt rules, the linter and the prices are Seedance 2.5's. The hand-off file is plain JSON and also accepts
takes from other video models, but this skill does not generate them.

**Is it safe for my money?**
Only `sv run` and `photo run` spend, each under an approval you gave for an amount. The script reserves the worst case
before sending, refuses beyond the amount and will not start a second run while an attempt may still be billed.

## License

MIT — see `LICENSE`. Issues and pull requests are welcome.
