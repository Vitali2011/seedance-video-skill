# Animate a picture; from the first frame to the last

**When:** someone asks to bring a picture to life («animate this photo», «make a video from this picture») or to film
the way from one picture to another. The main road of `SKILL.md` does not read this file: its first frame is
`prompting.md`, «Frame and place».

**The road** — steps 1–8 of `SKILL.md` with these differences:
- **Step 1.** The input is one picture or two and one sentence from whoever asks about what changes. Instead of a
  scenario you get one line «what changes, by seconds». The picture may be drawn, generated on Seedream
  (`seedream-photos.md`) or a frame of an untouched Seedance take. No photos of real people (`SKILL.md`, «Don't»).
- **Step 2.** The text writes only what changes; do not retell the looks from the picture. Rules — the table below,
  the rest — `prompting.md`.
- **Step 3.** Flags `--first-frame a.png` or `--first-frame a.png --last-frame b.png`; `--aspect` as the picture's;
  `--style plain`: the reel template's lines (`--style phone`) are not needed here.
- **Step 7.** The same judge (`review.md`, «Take judge»). It judges the camera by the prompt: it stands and moves as
  written.
- **Step 8.** A take with the verdict keep goes to whoever asked, as a file. `sv handoff` is only needed if the take
  goes into a reel.

## Pictures on the input

| Rule | Why |
|---|---|
| Each picture has one role: what to take and what not to take («take only her face, hair and clothes; ignore its background and pose») | Without «do not take» the model drags in everything (guide: «If only part of an asset should be referenced, clearly state which part should be used») |
| One picture per hero; numbers in the order of first appearance and `--ref`; not «Images 1–4 are the four heroes», not a name written on the picture | Guide: «this can easily cause character confusion or duplication» |
| The text does not retell an exact picture: a label, 2–3 visible traits, the action | Guide: «simply state that it should be referenced and avoid repeatedly describing the scene in detail» |
| Few inputs; if something does not work, first remove a picture | The more inputs, the more it matters that each is named by its role (guide) |
| A place is a picture without people, without objects that have their own picture, and without what the text puts out of frame; the scene's people come from text, with a job of the hands with a thing to the end | People on a place picture come out as part of the place and stand like a picture |
| Before the first take, check each picture against its prompt for the key details, positions by numbers; a difference is a defect, not a nuance | A screen ordered at 35 % of the height came out drawn at 45 %, and the TV ended up at camera height |
| A first or last frame and `--ref` do not mix: `sv add-job` refuses. With a first frame the people are inside that picture, made from text; a face photo cannot be put into it (`seedream-photos.md`, «Seedance trust»). With references (a face, the place) there is no first frame, and the place is only a likeness: a detail of it may not come out | The modes exclude each other, and OpenRouter drops references in silence (`vendor.md`, «What the model has») |
| The first picture sets the aspect ratio: `--aspect` the same, the last frame in the same format | Guide: the first frame «locks the output video's aspect ratio» |
| A picture no larger than the output resolution. A JPG refused as «invalid image» — `ffmpeg -i a.jpg -pix_fmt yuvj420p b.jpg` or PNG | Guide, sections «Fingerprint-like textures» and «HTTP 400 error with non-standard JPG images» |

First→last frame has been shot: 11 loops of 4 s, 3:4, one picture in both roles (a cartoon project). A first frame
with people and speech is the main road of reels (`prompting.md`, «Worked examples»). The role is its own sentence,
«Use Image 1 as the first frame.», followed by what this frame sets (the vendor's skill, «Keyframe Anchors»).

## 1. Animate a picture — the picture as the first frame

By the canon, not shot as a take. The text writes only what changes.

`sv add-job pic-alive prompt.txt --duration 8 --people 1 --shots 1 --no-audio --style plain --rare animate --first-frame pic.png --aspect 3:4 --about "…"`

<!-- lint: --duration 8 --people 1 --shots 1 --no-audio --style plain --rare animate -->
```text
Use Image 1 as the first frame.
This first frame defines the woman at the window with her cup of tea, her clothes, the room, the light and the camera direction.
A woman at a window with a cup of tea turns to the warm room and smiles; one continuous take in the style of the picture.
0-3 seconds: she steps back from the window and slowly turns to face the room; the curtain beside her stirs in a light breeze.
3-6 seconds: she lowers her cup of tea to the windowsill and a soft smile spreads across her face.
6-8 seconds: she keeps looking around the room, her smile growing, until the end of the clip.
Camera: static; the framing never moves and the camera never cuts.
One person in frame. No subtitles. No audio.
```

## 2. From the first frame to the last

By the canon, not shot as a take. Both pictures in one format, and the same format in the job: OpenRouter does not
take the «adaptive» format, otherwise the last frame gets stretched.

`sv add-job sprout prompt.txt --duration 6 --people 0 --shots 1 --no-audio --style plain --rare animate --first-frame a.png --last-frame b.png --aspect 1:1 --about "…"`

<!-- lint: --duration 6 --people 0 --shots 1 --no-audio --style plain --rare animate -->
```text
Use Image 1 as the first frame.
This first frame defines an empty clay pot of dark soil on a sunny windowsill and the camera direction.
Use Image 2 as the last frame.
This last frame defines the same pot with a leafy plant and two open red flowers and the same camera direction.
A plant grows out of an empty clay pot on a windowsill and blooms, in one continuous time-lapse take.
0-2 seconds: a small green sprout breaks through the soil.
2-5 seconds: the sprout grows into a leafy stem and sets two buds.
5-6 seconds: the buds keep opening into the two red flowers until they match the last frame.
Camera: static; the framing never moves and the camera never cuts. The morning light on the windowsill stays the same from the first frame to the last. No people, no animals in frame. No subtitles. No audio.
```
