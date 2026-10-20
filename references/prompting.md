# Seedance 2.5 prompts: frame, timing, camera, people, sound, scenarios

Vendor quotes live in `vendor-volcengine.md` (codes U1–U7, B1–B3) and `vendor-dreamina-openrouter.md`. Label on each
scenario: **tested** — a paid take came out well; **untested** — a rule from the docs, the first take is a pilot. Full
prompts for every scenario — `examples.md`.

## Contents
1. The frame
2. Timing and how much happens per segment
3. Camera
4. People, hands, faces
5. Sound and spoken lines
6. Scenarios: one take · several shots · two people talk · continuing a scene · images as input · no people · styles
7. What the model cannot do
8. Moderation refusals

## 1. The frame

Vendor order (U1): who and what is on the reference images → one overview sentence (who + where + what + style +
special camera) → time segments by seconds → at the end, what holds for the whole clip (camera, place, sound, mood).
Dreamina: write the camera before light and mood; contradictions ("locked tripod and aggressive handheld") break the
take.

```text
[Who]: a [age]-year-old [look], [build], [hair], [plain clothes]. [Second person, same pattern, own label.]
[Format]: vertical 9:16 [ordinary phone video / …], [one continuous take of N seconds / three shots in N seconds], filmed by [who] on [his/her] phone.
Scene: [place, 3–5 ordinary unbranded things, what is behind the people]. [Light: one source, stated positively].
[Camera: one move per shot, its start and end framing.]
0-4 seconds: [one main change; visible end state].
4-9 seconds: …
…-N seconds: [an action that lasts until the end].
Keep [what truly stays: the room, the light, each person's face and clothes] the same throughout. [Who is in frame; each person appears once, no clones, no twins.]
[Sound line.] No subtitles.
```

Brackets only for their purpose (U2, B1): `()` music, `<>` sound effects, `{}` spoken lines, `【】` subtitles. Square
brackets in a finished prompt are a forgotten placeholder. An aside in round brackets is read as music — write asides
with commas or semicolons.

**The main thing first.** The model follows the first 2–3 instructions faithfully and loses what comes after ~8
requirements (practitioner observation for 2.5, not measured by us). So the step the clip rests on and the main
service negation open their segment; scene decoration comes after. Emotion — 2–4 visible cues per segment, no strong
words: "extremely", "devastated" give glowing eyes (U1, U7). Split complex stories into several takes (U1).

### How the model reads text

Of two contradicting phrases the model performs either one, and an object named in a negation may get drawn. Vendor:
"Use positive descriptions whenever possible" and "Avoid inconsistencies in the prompt" (B2, full quotes —
`vendor-volcengine.md`, §8). In our review of defects in paid takes, contradictions inside the prompt were the cheapest
class to catch: all of them are found by reading, before any spend (the cold read in `SKILL.md`).

| Rule | How to write | What happened without it |
|---|---|---|
| One fact — one wording | Repeating word for word is fine and useful (light "from the first frame to the last", the place label in every shot, the music negation at start and end). Not fine — the same fact in other words or with another meaning; when you edit a line, reread every line about the same thing. "Keep … the same throughout", "only", "never" — only for what truly does not change | "No window in frame" next to "daylight from a window outside the frame" → a window; "the only red thing" next to red magnets → red magnets; "glances at the filmer" without "just above the phone" next to "never looks into the lens" → looks into the lens; "redness around the eyes" with "no tears" → a tear-stained face |
| Say what is there first | Space is taken by what is described: "the wallpapered wall fills the background from edge to edge". Negating a scene object ("no window", "no cabinets") is only an addition to a positive description, never a replacement; do not name the object anywhere else | Vendor advice; our counts neither prove nor disprove it. A look-alike branded speaker was fixed by describing the shape ("palm-sized … the size of a coffee mug"), not by "unbranded" |
| Service negations — do write them | "No subtitles", "never cuts", "There is no phone in his hands", "no clones, no twins", "only her hands in frame", "no people, no animals in frame" for an empty scene, "normal human eyes, no glowing eyes" (vendor), "never looks into the lens" — together with a gaze target ("at the speaker", "just above the phone"). These held in practically every take. Sound — §5 | — |
| Sides — only in frame terms | Where someone stands and faces: "faces the right edge of the frame", "at the left edge of the frame", "in the lower right of the frame". Not "to her left", "her left side" next to frame sides | Mixing "camera to her left … we see her left side" with "stove in the right half" gave a mirrored room. The vendor's guide author: composition as left/right in frame, always say whose side |
| Age and size — as a number and visible signs | "a 45-year-old man, a few fine lines at the corners of his eyes, short light-brown hair"; size by a familiar object. No arithmetic ("25 years younger than"), no fractions ("as wide as half the house"), no age-pulling words ("greying", "youthful") | "46, greying at the temples" → a son who looks ~60; "twenty-five years younger … youthful" → ~25; "half the house" → a third; "about twelve jars" → ~30 |
| One place in two generations — not by text | Both times of day or both angles of one place — one generation with a cut from the same spot, or a picture of the place as input ("Several shots", §6) | Two takes of "the same kitchen": "similar, but a different kitchen" for every viewer |

`sv lint` warns about two mechanical cases: sides in two systems, and relative age/size arithmetic. The cold read
catches the rest.

## 2. Timing and how much happens per segment

Whole seconds, back to back, from 0 to the length (U1: «注意时间轴的连续性» — "keep the timeline continuous"). A
segment is a time budget, not a cut point: an action may slip by a second (U7). Too little per segment — the model
invents; too much — it cuts or drops things (U1). For ordinary stories — "stages": one main change and a visible end
state (U7). Length 4–30 s is a job parameter; if you write it in the text, the same number.

| Rule | What happened without it |
|---|---|
| 2–3 changes of state per 20 s; the other segments are a living hold: "stays seated, listening; a slow blink, his breathing, a small smile at the corner of his mouth" | Five segments with five changes — nine face changes in 20 s, "acted" |
| A hold is not a freeze. Whoever is not acting keeps doing their small thing and answers with the face. Never write "nothing else moves", "freezes", "holds perfectly still" about live people | Practitioner: "'Hold' never means freeze" — "nothing else in the frame moves" gave "a room of mannequins"; observed too: relatives in the background turned to statues |
| Do not end an action on an accident ("slips", "spills", "catches a sleeve") — the model plays it as deliberate. Write the visible cause and what the person does after | Practitioner: "the model stages it as a deliberate act" |
| Do not write a big gesture "slowly" — the model still jerks. The hand is already at the face when the segment starts and only shifts, or no gesture; emotion is carried by breathing, blinking, swallowing, gaze | "raises hand slowly over two seconds" — hand to the face in 0.5 s |
| The last segment is **an action that lasts to the end**, not a reached state: "keeps rocking and giggling", "keeps walking toward the door", "still looking at the box, her smile growing"; or the camera moves, or someone speaks. Something small and alive lasts, not a big gesture | "eyes go wide", "plops down" done in 1 s, then 3 s of frozen frame; `sv sheet` shows it as "near-still". The reshoot with a lasting action was clean. A big gesture "held to the end" gives a hand on the face in the last second |
| The first segment — the person is already moving "from the very first frame" | Stands like a picture for 0–3 s |
| Timecodes in 2.5 are honoured: cuts land within ±0.4 s (10 of 11 in a pilot). The vendor's 2.0 advice "no exact timecodes" does not apply to 2.5 | — |
| The exact moment of a reaction (to a word of a song, a sound) — by shifting at the edit, not by the prompt | The reaction came at 4 s instead of 9–15 |

## 3. Camera

Vendor vocabulary (U1, B2): shot sizes — extreme wide, wide, medium, close, close-up; moves — push in, pull out, pan,
track, follow, orbit, dive, pull back, tilt up, handheld shake; techniques — one-take, dolly zoom, aerial, FPV, bullet
time, speed ramp. One move per shot (U5). With several people — around whom the move goes, from where to where (U7).

| Move | How to write | Status |
|---|---|---|
| Phone stands still | "the phone leans still against [a fruit bowl]; the framing never moves, never zooms and never cuts" | tested |
| The filmer walks up and stops | "takes a few ordinary uneven steps toward her and stops about one metre away; the framing bobs slightly with each step" | tested |
| Slow push-in | Vendor formula «镜头从中景缓慢推进至近景» ("the camera slowly pushes in from a medium shot to a close shot"): "the camera slowly pushes in from a medium shot to a medium close-up, chest up, [the prop] still in frame". **The end framing is required** | untested; without a stop point — a push-in to a full-frame face |
| Camera in hand | Vendor: "handheld" with no target only gives a "feeling"; say whom it follows and how much it sways (U7). In `phone` style the word "handheld" is banned — it pulls big jerks; instead: "holds the phone by hand at chest height … the framing sways slightly with his hand" | tested |
| The filmer's route | By seconds only: "from about 8 seconds takes a few ordinary uneven steps around the corner of the table toward him and stops about one metre away". Without a route the frame stands still all 20 s | tested |
| Follows the hero | "the camera follows [him] from behind as he walks into the kitchen, keeping his head and shoulders in frame" | untested |
| Orbit, crane, macro (not `phone`) | "the camera slowly orbits a quarter turn clockwise around the mug", "macro close-up", "the camera rises and tilts up to reveal …" — vendor vocabulary (B2, Dreamina) | untested |
| A cut inside the clip | "Cut to shot 2, 5-10 seconds: medium shot, camera static; …" (round brackets are music, U2). Tell neighbouring shots apart by shot size: two identical static shots get merged into one | tested (cartoon) |

## 4. People

1–5 subjects work best, 6–10 possible but unstable (2.5 guide, U1); the script's limit is 5. Name each person with one
label and keep it to the end (U5); say where each stands and whom they look at. Several people — the line "each person
appears once, no clones, no twins" (U1: «禁止生成同款分身、双胞胎效果» — "no identical doubles or twin effect"). The model
"populates" an empty scene — write "no people, no animals in frame".

| Rule | What happened without it |
|---|---|
| Secondary people get their own small action in every segment (eats, pours, fidgets) and are repeated in later segments | Kids at the edges and a partner's hand vanished after ~5 s; relatives in the background froze into statues |
| Hands: "five fingers on each hand", marks (ring, scar), one action per segment | With these lines, no extra fingers across six hands-only takes |
| Objects: 1–3 noticeable ones of different shape and colour. Many identical ones ("a row of jars", "before/after") do not read | ~30 jars instead of ~12, no visible before/after |
| Do not build the story on an object's state ("screen down", "hidden"): the model does not guarantee it | A phone lay screen up with a picture on it |
| Two heroes of the same sex and age — tell apart by clothes and hair colour, or you get doubles | U1 |

**Faces — for everyone in frame, in every segment, to the end.** If a line names only an action, the model invents
the face itself: whoever waits or listens goes blank, and a blank face next to a laughing hero reads as sadness. The
vendor's own model prompt for 2.5 gives a reaction even to the silent: «只用眼神和表情回应» — "answers only with eyes
and expression" (U1). The rule comes from reviewing takes; check the first take for every face.

- In every segment, every person in frame gets one feeling in a plain word, where they look, and one living detail:
  "Mark, warm and amused, eyes on his wife, blinking slowly, a small smile spreading".
- Especially whoever waits while the other acts: eyes on the actor and an answer with the face — a smile, surprise, a nod.
- At most one change of feeling per segment, "from A to B", on a pause, not mid big move; after a cut the face starts
  with the feeling it ended on.
- After the last line or action — what the face does until the end of the clip.
- At the end of the prompt one positive line: "Every face in the frame stays alive the whole time: natural blinks and
  breathing, eyes on whoever is acting, small smiles and reactions." Positive, not "don't freeze": the model does not
  hold visual negations (vendor).
- Plain words: extremes ("in horror", "fanatically") give glowing eyes (U1, U7).

## 5. Sound and spoken lines

**Sound off** (`--no-audio`, music or voice-over goes on at the edit): no brackets, end with "No subtitles. No audio.".

**Sound on** (`--audio`): sound costs nothing extra, always mono (U3).
- Music goes on later — negate music with synonyms **at the start and at the end** of the prompt (U1:
  «一次性穷举音乐类同义词…开头与结尾各写一遍» — "list all music synonyms at once … write them once at the start and once at the
  end"): "no music, no background score, no song, no melody, no humming". A single "No music" was not enough.
- Lines in `{}`, before the line — language, manner and who speaks (U7): "he says quietly in natural American English:
  {Wait... is that me?}". Tone or stage directions after `}` produce subtitles (U1). Voice-over — "(V.O.)" or "off camera".
- Several speakers — one line per shot or segment, speaker named before each (U1). The vendor gives no line-length
  limit; a profile limit is an assumption.
- Scene sound as a line: "[room] sounds only: [cutlery, a chair creak]". Water and echo words add a crackle (U1).
- A song in the scene text with sound on gets refused as "output audio may contain sensitive information": write "the
  speakers stay silent in this recording".

## 6. Scenarios

### One take — tested
One person reacts, a room, the filmer's phone (`examples.md` 1, 3). `--shots 1`: "one continuous take", "never cuts".

### Several shots in one clip — tested (cartoon; live action: the place held in 2 of 3)
2–4 shots, 5–8 s per shot (Dreamina: 6–8 s per beat), the number of shots stated ("3 shots"), each shot one size and
one move, people and place repeated with one label (`examples.md` 5, 6). `--shots 3`.

**The place on both sides of a cut.** Text does not hold a layout: when a later shot is taken from another side or
relies on a detail not visible in the wide shot, the place can change across the cut (e.g. a porch "with white
railings" came out as a stoop with short handrails in the wide shot and a waist-high railing after the cut; "Keep the
house … the same in both shots" did not help). Vendor: space by image, not words; a place is a subject with one label
too (`vendor-volcengine.md`, U5, U1; `vendor-dreamina-openrouter.md`, 2.3). In order of strength:

| Rule | Why |
|---|---|
| One scene, one emotion — one continuous shot (a push-in changes the size); cuts are for a change of scene or action | U5: a long take for single-scene "文戏" (dialogue/emotion), cuts for twists and fast "武戏" (action). No cut — no seam |
| Cuts are needed and a later shot shows another side or a hidden detail — a picture of the place as input: `add-job --ref place.png` and in the text "Use Image N as the consistent location", N = its position among `--ref` (same numbering rule as characters, `examples.md` 5) | U5: space by image; Dreamina template "Use [@reference] as the consistent … location". A people-free drawn or generated picture: a frame from your own take is a processed file and may be refused. With a first frame, OpenRouter may drop reference images (`add-job` warns). Several shots without `--ref` — a warning. Untested |
| The peak does not rest on a place detail that must match across the cut (railings, steps, table): an action with something in hand or something seen big in both shots | The model does not promise the place will match — the meaning must not depend on it |
| The place as a label with its layout in one line, the label in every shot word for word; in a later shot — where the camera stands in the layout already shown | U5: one label; Dreamina: repeat on every beat. Helps, does not guarantee |

Review a clip with cuts by the frame pairs around each cut (`SKILL.md`, step 6).

### Two people talk — tested (cartoon), live action untested
Two in frame, each with a short line, before each — who, how, in which language; lines do not overlap
(`examples.md` 5, 10). `--people 2 --audio`.

### Continuing a scene: the previous take as Video 1 — tested (cartoon)
The main way to make a scene longer than one take without a seam. The new clip continues a video, not a picture: the
model sees the motion, sound and poses of the previous clip. Tested through OpenRouter on 2.5 (billed at the
with-video rate, clean seams). Live-action video with people has not been done this way yet.

```bash
sv add-job part2 p2.txt --about "…" --extend <outputs>/part1/1.mp4 --video-url https://…/part1.mp4 [--ref hero.png]
```

| Rule | Why |
|---|---|
| The input is the **untouched** take file, byte for byte as `sv run` downloaded it. No trimming, joining or re-encoding | The vendor trusts faces only in its own «原始产物» ("original output"); the file carries a signed C2PA manifest that ffmpeg drops — a trimmed tail was refused as "may contain real person", the whole file was accepted. `add-job` checks the manifest |
| HTTPS link only (`--video-url`): the file must be published at a public link and removed after generation | OpenRouter: "Only HTTPS URLs are allowed". Publishing the file is the owner's step or needs their yes |
| No aspect ratio — Video 1 sets it | Otherwise "ratio not valid… extension"; the script drops `aspect_ratio` itself |
| First sentence: "Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the first frame of this clip directly continues the last frame of Video 1 — the same poses and facing, every object exactly where it lies, the same background, the same camera position, framing and light." Call it "Video 1", not "reference video" | "Extend forward" is ambiguous (the vendor's 向前 means toward the start); "reference video" turns the task into a reference. `add-job` refuses without the sentence |
| After it — only what happens **next**: do not repeat the finished action or line of the previous clip; no editing words (replace, edit, instead of, remove … from the shot) | The model repeats a finished beat (practitioners); editing words next to an input video may switch the task to video editing — assumption from an error message, untested |
| The link serves exactly this file: `add-job` and `run` download it for free and compare its sha256 with the file the price was computed on; mismatch or empty link — `run` will not send. Same resolution as the job | Otherwise you pay to continue someone else's clip, and a bill above the reserve stops the approval |
| Price: (input seconds + output seconds) × the with-video rate. The vendor has a minimum token floor for video input (table behind a login): on a short link the bill may be slightly above `sv price`; the ×1.25 reserve covers it. 480p: ≈ $0.0615 per second of input and output together — 8 s on 8 s = $0.98 vs $0.83 without video; 12 s input — $1.48 for 12 s out. `sv price` computes it | Volcengine «模型价格» ("model pricing"); matched real bills to the cent. The input cannot be shortened (trimming loses the manifest), hence **6–8 s links** |
| A chain is 2–3 links, then a new take from the character images, opened with a 1–2 s insert (a detail, another person) | Faces degrade link by link (vendor, for 2.0; not measured for 2.5); breaking a chain without an insert visibly "jumps" |
| A continuation inherits the shot size of the last frame; closer — by a push-in inside the link | Observed |
| End a link at a clean point of motion, not mid-pose; a started state (wet, floury) is repeated in every next link | The next link continues exactly the last frame |
| Reshooting a link means reshooting all later links | A new take changes the last frame |
| Seam at the edit: trim ~6 frames at the end of the old clip and 1 at the start of the new | Without it the end of the previous clip flashed for ~0.25 s. 6/1 is from the vendor's 2.0 guide («对前段视频末尾删减 6 帧，对后段视频开头删减 1 帧» — "trim 6 frames off the end of the earlier clip and 1 frame off the start of the later one"); no number for 2.5 — assumption |

**Fallback — the last frame as a picture** (`--first-frame-from <job>/<n>.mp4`): when the file cannot be published.
Weaker: a frame has no motion or sound, and it is already a new file — a large face may be refused by moderation ($0).
The vendor's own API has `return_last_frame`; OpenRouter does not expose it for 2.5. The first frame sets the aspect ratio.

### Images as input — untested through OpenRouter on 2.5
| Mode | Flag | How to write the text |
|---|---|---|
| Bring a picture to life (first frame) | `--first-frame pic.png` | Only what changes; "keep the person, the clothes, the place … exactly as on the first frame" (`examples.md` 7) |
| First and last frame | `--first-frame a.png --last-frame b.png` | The path between them by seconds (`examples.md` 8) |
| Character, product, place images | `--ref a.png --ref b.png` | "Max is the toddler boy on Image 1: same face…; same outfit all film" (`examples.md` 5); 2–3 portraits per character (Dreamina) |

- **Each image gets one role in words: what to take and what not to.** "Take only the face, hair and clothes from
  Image 1, not the background or the pose"; "Use Image 2 as the consistent location; take its layout and furniture,
  not its light". Without the "not" the model takes everything from the image (practitioners — "what not to copy").
  One element — one file; at most 4–5 images per clip (U5: do not fill the reference budget).
- **The text does not re-describe what is already in the image:** two sources for one element, and the model picks
  either. The text is a label and an action.
- If it does not work — first remove an extra image, do not add text.
- No photos of real people (vendor). Even a generated realistic portrait may be refused as "real person" ($0); a drawn
  one passes.
- A sheet with several angles of one character risks doubles (vendor); each angle a separate image.
- On OpenRouter `frame_images` outrank `input_references`: with a first frame the request is image-to-video and
  reference images may be ignored (OpenRouter video-generation guide). Do not mix without a pilot take.
- The job's aspect ratio — as the image's.
- An image larger than the output resolution gives artefacts; PNG is safer than JPG (2.5 guide).

### No people, or hands only — tested
Hands, objects, a table. `--people 0`, "only her hands in frame, no faces", "five fingers on each hand" (fingers are
the main hand defect; the vendor's own example negates «多余手指、手指粘连» — "extra fingers, fused fingers").

### Styles: phone, film, cartoon
| Style | Flag | Key | Avoid |
|---|---|---|---|
| UGC / phone video | `--style phone` | `phone-look.md` in full | "cinematic", "handheld", "smoothly", "4K" |
| Ad, film, nature | `--style plain` | One style line at the start ("commercial product film, warm natural light"), vendor camera vocabulary, one light "from the first frame to the last" | Contradictions ("locked tripod and aggressive handheld", Dreamina); studio and franchise names |
| 3D cartoon | `--style plain` | "A stylized 3D animated family film … only the characters are stylized 3D animated characters, the world is realistic and beautifully lit"; "same outfit all film"; drawn character images; "Slow, small movements; never runs" | Without naming the style the model drifts to realism (vendor: "style drifting"); realistic portraits as input |

## 7. What the model cannot do or does badly

| What | What to do |
|---|---|
| Exact text in frame | Letters get garbled (U1) — add text at the edit |
| More than 4 people | Split into takes or keep some people at the frame edge |
| Fast stunts, running, jumps | 2.0 recommends slow, small movements (U5); not separately documented for 2.5 |
| 1080p and draft mode through OpenRouter | No: 480p and 720p only (OpenRouter catalogue). Draft 480p → 1080p — vendor API only |
| Subtitles in vertical video | More frequent than in horizontal (U5); keep "No subtitles." and check the frames |
| Audio reference, video editing | Available from the vendor directly; not confirmed for 2.5 through OpenRouter (`vendor-dreamina-openrouter.md`, 3.4). Extending with the previous take works through OpenRouter — §6 |
| Silence with sound on | Music negations are no guarantee: in 4 of 9 takes with sound the model added its own music or humming. Listen and cut to a clean second at the edit; if sound is not needed — `--no-audio` |
| A separate negative-prompt field, `camera_fixed`, seed as a repeat guarantee | Not in 2.5; OpenRouter accepts a seed but does not promise a repeat |

## 8. Moderation refusals

A refusal costs $0 (OpenRouter: "failed generations are not billed"). It is a signal to remove the recognisable thing,
not to hide it.

| In the scene | Refusal | What helped |
|---|---|---|
| Record player, brands, known characters | "may be related to copyright restrictions" | Ordinary unbranded things |
| Candles on a cake + family at the table | "copyright": the model invents singing "Happy Birthday" | No candles, plus "Nobody at the table sings, claps or cheers" |
| A song from speakers in the scene text with sound on | "output audio may contain sensitive information" | "the speakers stay silent in this recording" |
| Realistic portrait as input | "real person" | A drawn portrait |
| A bare list of names (testing how names are voiced) | "output audio may contain sensitive information" | Names only inside scene lines: "Happy birthday, Sam!" |
| A trimmed or joined take as Video 1 | "may contain real person" | The untouched take file (§6, "Continuing a scene") |
