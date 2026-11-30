# 3D cartoon, and a cartoon on a TV screen

**When:** someone asks for a cartoon («a cartoon», «a 3D animated film») or a reel where a cartoon about the hero plays
on a TV screen in a room. The main road of `SKILL.md` does not read this file.

**A reel with a TV is two jobs:**
1. **The room** — a take by the main road of `SKILL.md` with one difference: instead of a first frame, references of
   the room and the child, as in example 3 (the scenario's «First frame» row says «none»). The screen is blank («the
   screen glows one flat, even, pale cool blue-white» — as in example 3), the whole TV in frame every second. The model
   is example 3 below: the room as a picture, a wide shot by its word, the TV high on the wall above the child's head
   and hands.
2. **The cartoon** — a job by this file: no shorter than the reel (a reel of up to 30 s — a cartoon of the same
   length), 16:9 (the TV screen), with its own sound (`--audio`): that is how `video-edit` expects it.

The cartoon is handed over together with the room: `sv handoff <room> <n> <reel> --dir <dir> --cartoon <takes folder>/<cartoon job>/<n>.mp4`;
the script accepts it only if the cartoon has its own verdict keep. How it goes onto the screen is the `video-edit`
skill's call (screen insert; if it is not installed: https://github.com/Vitali2011/video-edit-skill).

**The cartoon's road** — steps 1–8 of `SKILL.md` with these differences:
- **Step 1.** The input is what happens in the cartoon by seconds: from creative-director in `scenario.md` or from
  whoever asks. The heroes' pictures are drawn (`seedream-photos.md`): moderation refuses a realistic portrait as a
  «real person».
- **Step 2.** The style in one phrase of the overview: «A stylized 3D animated family film … only the characters are
  stylized 3D animated characters, the world is realistic and beautifully lit»; clothes «same outfit all film». Without
  a named style the model slides into realism, all the more with a realistic picture on the input: first turn the
  picture into the target style. Each hero picture gets a role (`animate.md`, «Pictures on the input»). The rules of
  motion and faces are the same (`prompting.md`).
- **Step 3.** `--style plain --aspect 16:9 --audio --ref hero.png …`; the order of `--ref` = the Image number in the
  text.
- **Step 7.** The same judge (`review.md`, «Take judge»). It judges the camera by the prompt: it stands and moves as
  written. Letters always go on the list for the user: lettering on a TV screen is seen.

## 1. 3D cartoon, heroes from pictures, three shots

Shot as a take of a cartoon series. In shot 3 Toby lifts the jar above his head (the shot take had «holds up» — a hold
without an action); this change has not been shot.

`sv add-job C03 prompt.txt --duration 15 --people 2 --shots 3 --audio --style plain --aspect 16:9 --rare cartoon --ref toby.png --ref dad.png --about "…"`

<!-- lint: --duration 15 --people 2 --shots 3 --audio --style plain --aspect 16:9 --rare cartoon -->
```text
Image 1 is Toby, a toddler boy: take only his face, hair, eyes and skin from it, not the background; same outfit all film: a plain sage-green T-shirt, a small blue-and-white striped apron, navy shorts, grey socks. Image 2 is Dad, his father: take only his face, hair, eyes and skin from it, not the background; same outfit all film: a plain grey shirt with rolled-up sleeves, a plain red apron.
Dad tries a fast way to frost a cake at the family kitchen counter while little Toby watches, and it goes wrong twice; a stylized 3D animated family film, 3 shots: only the characters are stylized 3D animated characters, the world is realistic and beautifully lit.
No music, no background score, no song, no melody, no humming.
Scene: the family kitchen counter: a bare golden cake on a plain white plate, a big cream ceramic mixing bowl, a white electric hand mixer and two identical glass jars. Light: low golden-hour sun from the window over the sink, sugar dust glowing in the beams, from the first frame to the last.
Shot 1, 0-5 seconds: medium shot, camera static; Dad switches the hand mixer to high in the bowl of powdered sugar while his other hand holds Toby back by the apron strap; a big soft puff of sugar rises over him and the bowl is left almost empty. Dad says confidently in natural American English: {Frosting. The fast way.} Sounds: <hand mixer whirring loudly>, <a soft poof>.
Cut to shot 2, 5-10 seconds: medium shot, camera static; Dad, white with powdered sugar from hair to apron, blinks slowly while Toby, back on the floor, points one finger straight at him. Dad says deadpan in natural American English: {That's a... snowman.} Sounds: <sugar settling with a soft hiss>.
Cut to shot 3, 10-15 seconds: medium close-up, camera static; Dad licks frosting off his fingertip and his whole face scrunches up; at his knees Toby lifts the other glass jar high above his head with both hands. Dad says through a scrunched face in natural American English: {Salt. That was salt.}
The place, the light and every object stay as they are unless a shot changes them. Each person appears once, never duplicated or split; whoever is not acting answers with eyes and face. No music, no background score, no song, no melody, no humming. No subtitles.
```

## 2. Cartoon: a change inside a shot

Shot as a take and accepted: all three lines on their stretches ±1 s. A change inside a shot is a stretch «same shot»,
without a new cut; everything constant is the «All the time» line.

<!-- lint: --duration 12 --people 2 --shots 3 --audio --style plain --aspect 16:9 --rare cartoon -->
```text
No music, no background score, no song, no melody, no humming.
Image 1 is Max, a four-year-old boy: take his face, hair, skin and his white space suit, not his pose. Not the background.
Image 2 is Daddy, a 35-year-old man with short brown hair and a short brown beard: take his face, hair, skin and his white space suit, not his pose. Not the background.
Image 3 is the rocket: take its shape, its big round glass window and its round side hatch.
Image 4 is the place, the surface of the Moon, empty: take its ground, hills, starry sky and light.
A stylized 3D animated family film on the Moon: four-year-old Max waves hello, plants his flag when Daddy calls from the rocket, then hops back to the rocket; three shots; only the characters are stylized, the Moon is realistic and beautifully lit.
The rocket from Image 3 stands on its three legs in the right half of the frame, as tall as a two-storey house, its round side hatch the size of a front door open toward the middle of the frame, and Daddy stands in the hatch, one gloved hand on its edge, watching Max. From the first frame Max stands on the grey moon dust in the left half of the frame, holding the flag: the American flag, the Stars and Stripes, the size of a pillowcase, on a silver pole as tall as Max.
Shot 1, 0-3 seconds: medium wide shot, camera static. Max, beaming, waves his free arm high over his head at the starry sky. In natural American English, a four-year-old boy's voice, delighted, Max shouts: {Hello, Moon!}
Cut to shot 2, 3-5 seconds: medium two-shot, camera static: Max in the left half of the frame, Daddy in the open hatch in the right half. Daddy leans out of the hatch toward Max. In natural American English, a warm man's voice, proud, Daddy calls: {Captain Max, plant the flag!}
5-8 seconds, same shot: Max pushes the pole into the moon dust with both hands, and the American flag stands up beside him; Max grins up at it, hands on his hips.
Cut to shot 3, 8-10 seconds: wide shot, camera static, the American flag standing on the left of the frame. Daddy, smiling in the hatch, taps his wrist. In natural American English, a warm man's voice, gentle, Daddy says: {Home by bedtime, Captain Max.}
10-12 seconds, same shot: Max bounds toward the rocket in big slow floating moon hops until the end of the clip.
All the time: the Moon from Image 4 with grey dust, small craters and a black sky full of stars; bright white sunlight from the left with short crisp shadows; one rocket only, the one from Image 3. Each person appears once, with five fingers on each hand. Whoever is not acting answers with eyes and face. Sound: Max's and Daddy's voices, soft footsteps in the moon dust, a low soft rumble of the rocket engine; no music, no background score, no song, no melody, no humming. No subtitles.
```

## 3. A room with a blank screen for the cartoon

Based on an accepted take: the whole TV in frame for 16 s, the head below the screen. The text was rewritten by
`prompting.md` afterwards and has not been shot. While the child stomped, the frame shook — the edit cures that
(`video-edit`). Do not copy into an ordinary reel: the wide shot rests on a reference of the room, not on a first frame
(the place is then only a likeness, a detail may not come out), and the boy has nothing in his hands (`prompting.md`,
«People and faces»): here the screen is the point, and the boy changes pose all the time.

`sv add-job room prompt.txt --duration 16 --people 1 --shots 1 --audio --style phone --aspect 9:16 --rare cartoon --ref room.png --ref boy.png --object flag --line 5-8 --about "…"`

<!-- lint: --duration 16 --people 1 --shots 1 --audio --style phone --object flag --rare cartoon -->
```text
Audio: only the living-room sounds, the boy's voice and Mom's laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad.
Image 1 is the living room, empty: take its rug, floor lamp, wall-mounted TV and walls.
Image 2 is the boy: take only his face, hair, eyes and skin from it.
A five-year-old boy sits on the rug and watches the TV high on the living-room wall, filmed on a phone by his mom standing behind him.
The boy sits in the middle of the round cream rug, his back to the phone. The TV is a large plain black flat-screen high on the far wall, well above his head and his raised hands; its screen glows one flat, even, pale cool blue-white from the first frame to the last. A small American flag in a glass jar stands on the low TV console under the screen. Warm light from the floor lamp.
The visuals look like an ordinary phone video: natural colours, unretouched skin.
The camera is a wide shot of the whole room, one continuous shot, from a phone Mom holds level under her chin about three metres behind the boy; the whole TV and the whole rug are in view the whole take.
0-3 seconds: he scoots forward across the rug on his bottom toward the TV, pushing with both hands, watching it.
3-5 seconds: he leans far forward toward the TV, his mouth open in a round "oh".
5-8 seconds: he slowly twists his head and shoulders toward Mom, presses both palms to his chest and, his eyes on Mom's face above the phone, shouts happily in natural American English: {Mom, that's ME!}
8-10 seconds: grinning up at Mom, he throws both arms wide open toward her.
10-13 seconds: he slowly turns back to the TV, his eyes going up to the screen.
13-16 seconds: sitting on the rug, he stretches both arms up toward the TV, roaring like a little dinosaur and grinning, and keeps roaring until the last frame.
The sound includes his shout, his little roars and Mom's warm laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad. No subtitles.
```
