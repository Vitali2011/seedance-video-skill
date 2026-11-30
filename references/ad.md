# A product ad

**When:** someone asks for an ad for a product («a product video», «an ad for this mug»). The main road of `SKILL.md`
does not read this file.

**The road** — steps 1–8 of `SKILL.md` with these differences:
- **Step 1.** The input is a brief from creative-director or from whoever asks: the product, who is with it, what
  changes by seconds, the length and the aspect ratio. A picture of the product on the input is required: the picture
  holds the product, not the text.
- **Step 2.** Style `plain`: the style line in the overview sentence («a warm commercial product film, rich
  true-to-life colours»), the vendor's camera vocabulary (macro, orbit, push in — guide, address in `vendor.md`), one
  camera movement per shot, one light «from the first frame to the last». Not allowed: camera contradictions, studios,
  franchises, «in the style of …». Lettering and the logo — only at the edit (guide: «Text in the video may be
  misspelled»). Other rules — `prompting.md`.
- **Step 3.** `--style plain --ref product.png --shots N`; a shot is 4–8 s, neighbouring shots of different sizes.
- **Step 7.** The same judge (`review.md`, «Take judge»). It judges the camera by the prompt: it stands and moves as
  written. The main question is the fifth: the product is the same in every shot.
- A generated person is never presented as a real customer or author: no name, city or review (FTC 16 CFR 255/465; the
  brand's rules — the project's `brand.md`).

## 1. Product ad, two people and lines

By the canon, not shot as a take: macro → a move around the object → life with the product. The mug is not passed from
hand to hand: Maya slides it across the table (`prompting.md`, «Objects»).

`sv add-job mug-ad prompt.txt --duration 15 --people 2 --shots 3 --audio --style plain --aspect 9:16 --rare ad --ref mug.png --about "…"`

<!-- lint: --duration 15 --people 2 --shots 3 --audio --style plain --rare ad -->
```text
Image 1 is the product, a sand-coloured ceramic coffee mug: take only its shape, colour, glaze and thin dark rim from it, not the background; the same mug in every shot.
A couple shares the first coffee of an autumn morning at a light oak kitchen table, and Sam takes the first sip from the mug from Image 1; a warm commercial product film, 3 shots, rich true-to-life colours.
No music, no background score, no song, no melody, no humming.
Maya: a woman in her early thirties with short curly dark hair and a plain cream knit sweater, sitting on the window side of the table. Sam: a man in his early thirties with short brown hair, light stubble and a plain grey T-shirt, sitting across the table from her.
Scene: a light oak kitchen table by a window with a linen napkin, a few coffee beans and a small glass jug of milk. Light: low soft morning sun from the window, from the first frame to the last.
Shot 1, 0-5 seconds: macro close-up, camera static; hot coffee pours into the mug from above and a thin ribbon of steam curls up in the sunlight. Sounds: <coffee pouring>, <a soft clink>.
Cut to shot 2, 5-10 seconds: medium shot; the camera slowly orbits a quarter turn around the table, from behind Maya toward Sam; Maya slides the mug across the table and Sam wraps both hands around it. Maya says warmly in natural American English: {Careful. It's the good mug.}
Cut to shot 3, 10-15 seconds: medium close-up on Sam, camera static; he takes a slow sip, closes his eyes and smiles as the steam keeps rising past his face. Sam says softly in natural American English: {Okay. Now it's morning.}
The table, the light and the mug stay the same in every shot. Each person appears once, never duplicated or split; whoever is not acting answers with eyes and face. Kitchen sounds and birds outside only. No music, no background score, no song, no melody, no humming. No subtitles.
```
