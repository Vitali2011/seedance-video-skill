# Seedance 2.5 video skill for Claude Code

**A Claude Code skill (Agent Skill) that turns a plain request into a finished mp4 on ByteDance Seedance 2.5 through
OpenRouter — for creators, marketers and developers who want AI video that looks intended, not random.**

It writes a second-by-second shot plan, turns it into the prompt the way the model actually reads it, lints it for
free, shows the exact price before you spend anything, generates only after your OK, and then reviews the take frame
by frame and tells you whether to keep, fix in the edit, or reshoot.

## Install (30 seconds)

The folder name must match the skill name, `seedance-video`:

```bash
git clone https://github.com/Vitali2011/seedance-video-skill ~/.claude/skills/seedance-video
export OPENROUTER_API_KEY=sk-or-...        # or put it in your project's .env
```

That is a personal skill, available in every project. For one project only, clone into
`<project>/.claude/skills/seedance-video` instead. Claude Code picks it up automatically (docs:
[Agent Skills in Claude Code](https://code.claude.com/docs/en/skills)).

Requirements: Python 3.9+ (standard library only), `ffmpeg` for frame review and scene continuation, Pillow optional
(time stamps on contact sheets), an [OpenRouter](https://openrouter.ai) API key with credit.

## Example

> **You:** Make a 20-second vertical video, like it was shot on a phone: a dad flipping pancakes hears his name in a
> song from the kitchen speaker and smiles. No sound, I'll add the music.

Claude will:

1. Show a screenplay page: `INT. KITCHEN — MORNING (0–20 s)`, what happens on each second, who is in frame.
2. Write the prompt from the closest worked example, run `sv lint` (vendor rules + the phone look), and have a fresh
   subagent "cold read" it for contradictions.
3. Price it: `480p, 9:16, 20 s — 2.06 USD`, say what counts as a good take and how many attempts that covers, and wait
   for your yes.
4. Generate, download `1.mp4`, build contact sheets (3 frames per second), flag frozen seconds automatically, check
   faces, hands, letters and cuts, and give a verdict: `keep`, `post`, `reroll`, `rewrite`, `split` or `stop`.

## Price

OpenRouter bills Seedance 2.5 per video token (`width × height × 24 / 1024` tokens per second):

| Output | Per second | 10 s clip | 20 s clip |
|---|---|---|---|
| 480p (e.g. 480×854) | ≈ 0.103 USD | ≈ 1.03 USD | ≈ 2.06 USD |
| 720p (e.g. 720×1280) | ≈ 0.231 USD | ≈ 2.31 USD | ≈ 4.62 USD |
| 480p with a video input (continuation), input + output seconds | ≈ 0.0615 USD | — | 8 s on 8 s ≈ 0.98 USD |

Sound costs nothing extra; a moderation refusal is not billed. Rates: 0.0000107 USD per video token, 0.0000064 with a
video input — from the [OpenRouter models API](https://openrouter.ai/api/v1/videos/models) and the
[model page](https://openrouter.ai/bytedance/seedance-2.5), checked 2026-10-20. Prices change; `sv price` always
reads the live catalogue before any spend.

## What it does

- Text-to-video, 4–30 s, 480p or 720p, aspect ratios 9:16, 16:9, 1:1, 3:4, 4:3, 21:9
- Image-to-video: animate a picture as the first frame, or go from a first frame to a last frame
- Consistent characters, products and locations from reference images, each with one stated role
- Multi-shot scenes in one generation with timed cuts
- Spoken lines with lip-sync and the model's own sound, with music kept out when you add your own
- Scene continuation: the previous take goes in as Video 1, so a scene runs past 30 s without a visible seam
- Living faces: every person in frame keeps a feeling, a gaze and small reactions, including the ones who just listen
- UGC / "shot on a phone" look, product video ads, film-style and 3D-cartoon styles
- A free linter for the vendor's prompt rules, a motion check (rhythmic micro-moves come out as stillness), an exact
  price before spending, a spend ledger with approvals and a hard cap, contact sheets with automatic near-still and
  cut detection, verdicts and cost per usable second

Commands: `sv where`, `lint`, `add-job`, `price`, `approve`, `spend`, `run`, `fetch`, `sheet`, `verdict`, `yield` —
see `SKILL.md`. The only paid command is `run`.

## Limits of the model (honest list)

- No exact text: letters, signs and app screens come out garbled — add text in the edit.
- 1–5 people work well; more gives doubles and wrong counts.
- Small rhythmic motion (nods, foot taps, steps in place) usually renders as stillness; big pose changes work.
- A place is not held by text across cuts or across separate generations — use a reference image of the location.
- With sound on, the model sometimes adds its own music despite the prompt (4 of 9 of our takes with sound).
- Through OpenRouter: 480p and 720p only (no 1080p, no draft mode); audio references and video editing are not
  confirmed for 2.5.
- Photos of real people as input are rejected by the vendor without identity verification; drawn or generated
  characters work.
- Generation takes 2–5 minutes; OpenRouter keeps the file only briefly (the script downloads it at once).

## Terms

Generated video is subject to the terms of OpenRouter and of the model provider. Read them before commercial use:
[OpenRouter Terms](https://openrouter.ai/terms), [BytePlus Terms of Service](https://www.byteplus.com/en/legal/terms-of-service),
and the provider details on the [model page](https://openrouter.ai/bytedance/seedance-2.5). This skill makes no
promise about commercial rights to the output.

## Layout

```
SKILL.md                    workflow, cheat sheet, money rules (loaded when the skill triggers)
references/                 prompting rules, motion log, phone look, 11 worked prompts, vendor quotes with links
scripts/sv.py               lint, price, generate, review — standard library only
scripts/test_sv.py          offline tests: python3 -m pytest scripts/test_sv.py -q
assets/                     optional project profile and brand rules samples
evals/evals.json            test prompts for the skill
```

Your OpenRouter key stays in your environment or `.env`; it is never stored in this repository or printed.

## License

MIT — see `LICENSE`.
