# Continue with the previous take

**When:** a scene is longer than one take (more than 30 s), or a finished take has to be continued (`--extend`,
`--first-frame-from`). The main road of `SKILL.md` does not read this file: a reel is one take of up to 30 s made of
several shots.

**The road** — steps 1–8 of `SKILL.md` with these differences:
- **Step 2.** The first sentence and the rules of a link are below; the rest — `prompting.md`.
- **Step 3.** `--extend <untouched take> --video-url https://…`. Publishing the file at a link is the user's step or
  needs their yes (`SKILL.md`, «Money»).
- **Step 5.** The price counts input and output together (`vendor.md`, «OpenRouter: request, errors, money») —
  `sv price` shows it. Links longer than 8 s came out more expensive than the estimate.
- **Step 7.** The same judge (`review.md`, «Take judge»); also give it the last frame of Video 1: the face drifts from
  link to link.

A scene longer than one take without a seam: the previous take goes in as Video 1, and the model sees its movement,
sound and poses. From the vendor: extension, the seam «first frame = the input's last frame», trust only in untouched
files, the face degrading from link to link (guide, section «Video extension»; the address is in `vendor.md`); our own
experience is marked.

```bash
sv add-job part2 p2.txt --about "…" --rare continuation --extend <folder>/part1/1.mp4 --video-url https://…/part1.mp4 [--ref hero.png]
```

1. **The input is the untouched take file** (`SKILL.md`, «Don't»). The script checks itself that the link serves
   exactly this file; a changed file is refused by the vendor for free. The vendor advises mov on the input and output
   of an extension; we extend with the untouched mp4 — that is what the bills confirmed (`vendor.md`, «Not available or
   not confirmed through OpenRouter»).
2. **The first sentence** (recommended): «Video 1 is the previous shot of this film. Continue Video 1 after its last
   frame: the first frame of this clip directly continues the last frame of Video 1 — the same poses and facing,
   every object exactly where it lies, the same background, the same camera position, the same camera axis, the same
   framing and light.» The axis and the light are explicit, by the vendor's template. The script accepts any first
   sentence with «Continue Video 1» and «last frame». The video is «Video 1», not «reference video»: otherwise it
   becomes a reference.
3. **Then only what comes after:** do not repeat what is finished, name a state that started (wet, floury) again; no
   editing words (replace, add … to Video 1): the vendor picks the task by the prompt's meaning, and an edit needs the
   length −1, which OpenRouter does not take (vendor tutorial).
4. **The link's first shot continues Video 1** — the same shot size and phone position; after that the link is cut into
   shots like a reel take (`prompting.md`, «Shots»; the vendor's extension changes the shot too: «Then, in a macro
   close-up…»).
5. **A link of 6–8 s, ending at a clean point of a movement** (our experience): the input is billed in full, and on a
   long link the face drifts.
6. **A chain of 2 links; a third is our deviation from the vendor, only if the faces hold** (the vendor: a take up to
   30 s «with the option to extend twice», the vendor's model page), then a new take from pictures, opened by a 1–2 s
   cutaway (a detail, another person).
7. **Reshooting a link reshoots all the following ones:** a new take changes the last frame.
8. **From the input take, the end goes into the reel.** If the start is needed (lips to the song), the project's
   assembly hides the seam.

The fallback without a link is the last frame as a picture (`--first-frame-from <job>/<n>.mp4`): no movement and no
sound, and a large face in the new file may be refused (0 USD).

## Example: continuing with the previous take

By the canon, not shot as a take; the seam technique itself was shot in the takes of a cartoon film. The first sentence
is a service line, then only what comes after. An 8 s link is one shot, continuing the last shot of Video 1, so
`--shots 1` and «never cuts».

`sv add-job part2 prompt.txt --duration 8 --people 1 --shots 1 --no-audio --style phone --rare continuation --extend part1/1.mp4 --video-url https://… --object flag --about "…"`

<!-- lint: --duration 8 --people 1 --shots 1 --no-audio --style phone --object flag --rare continuation -->
```text
Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the first frame of this clip directly continues the last frame of Video 1 — the same poses and facing, every object exactly where it lies, the same background, the same camera position, the same camera axis, the same framing and light.
The grey-bearded dad at the kitchen counter beside the speaker and the small American flag in a jar laughs and waves his grown daughter in for a hug while she films him on her phone; an ordinary phone video, one continuous take.
0-4 seconds: from the very first frame he is already laughing; he leans back against the counter, both hands on its edge, looking just above the phone, his eyes crinkling.
4-8 seconds: he opens his arms wide, steps toward the camera and keeps reaching out for the hug, still laughing, until the end of the clip.
Camera: she holds the phone at chest height about one metre from him; the framing stays steady and never cuts.
Look: ordinary amateur phone video recorded on an older phone: flat colours, deep focus, the background stays sharp, slightly soft image, faint digital noise, mild compression; the exposure runs slightly too bright on the brightest light and the white balance stays slightly too cool.
Faces: unretouched skin with visible pores and fine lines; normal human eyes, no glowing eyes; people in frame never look into the lens.
One person in frame. No subtitles. No audio.
```
