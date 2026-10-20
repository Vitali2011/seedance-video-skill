# Worked Seedance 2.5 prompts — one per clip type

Take the closest example, swap the people, place and actions, keep the frame and the service lines. Every prompt below
passes `sv lint` with the flags in its `lint:` line (`scripts/test_sv.py` checks this, so an edit that breaks lint fails
the tests). **Tested** = a paid take came out well; **untested** = assembled from the vendor docs, so the first take is
a pilot.

The tested prompts are kept as they were paid for, so some of their endings "hold still". The current rule
(`prompting.md`, §2 and §4): with live people the last segment is an action that lasts, and every face stays alive to
the end. When you copy an example, write the ending by that rule; "holds" is fine for hands and objects while something
else moves (a light ring, steam).

## Contents
1. One person reacts, the filmer walks up — tested
2. Hands only, phone propped on a prop — tested
3. In a car, native sound and spoken lines — tested (except silence after ~10 s)
4. Objects without people, a hand enters at the end — tested
5. 3D cartoon, three shots, two characters talk, character images — tested
6. Product ad, three shots, film light — untested
7. Bring a picture to life (image-to-video) — untested
8. From a first frame to a last frame — untested
9. Continue a scene: the previous take as Video 1 — tested (cartoon), live action untested
10. Two people talk on camera, phone video — untested
11. Landscape or city without people, wide shot — untested

---

## 1. One person reacts, the filmer walks up — tested

480p 9:16, 20 s, about $2.06. What makes it work: the key prop sits at the hero's elbow between him and the camera;
the whole face is visible from the first frame; the filmer's route is written by seconds with a stop point; the final
state lasts to the end. What still broke: a cap brim hid the eyes when he looked down (skip caps); a quick hand wipe at
the face came out as a jerk (rule: the hand is already at the face, `prompting.md` §2).

<!-- lint: --duration 20 --people 1 --shots 1 --no-audio --style phone -->
```text
Frank: a 64-year-old Black man, heavier build, short grey hair and a grey beard, a plain faded navy baseball cap, a plaid flannel shirt over a white T-shirt; an ordinary, everyday-looking dad.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 20 seconds, filmed by his grown daughter on her phone. The recording starts a beat early, before anything happens.
Scene: an ordinary, slightly cluttered family kitchen on a Saturday morning: an electric griddle with pancakes on the counter, a carton of eggs, a bowl of batter, a stack of plates, a dish towel over his shoulder, magnets and a child's drawing on the fridge, and a small round Bluetooth speaker on the counter right beside Frank's elbow, at about chest height, with its light ring on. Behind him are the fridge and plain kitchen cabinets. The ceiling light is on and the blinds are closed: flat overhead light only, his face evenly lit from above, no window in frame, no lamps, no dramatic shadows; the exposure is slightly too bright on the ceiling light.
Frank holds only a spatula; there is no phone in his hands. He does not speak or sing and never looks into the lens. His mood starts amused and curious, not sad; his emotions change slowly; no tears before 12 seconds.
0-3 seconds: framed from the waist up, a little off-centre, facing the camera almost straight on, his whole face visible from the first frame, only the top of his hair cut off by the frame edge; music is already playing from the speaker; he stops flipping a pancake on the griddle, lifts his head, raises his eyebrows and grins at the speaker, amused and puzzled.
3-8 seconds: he chuckles, shakes his head, glances at his grown daughter with a questioning half-smile, sets the spatula down and leans toward the speaker, listening.
8-12 seconds: his smile fades into attention; he tilts his head toward the speaker and listens closely, his brows slowly lifting.
12-16 seconds: he hears his name in the song: he goes still, looks down at the counter, his jaw tightens and he swallows; he presses his lips together, his eyes glisten, and he rubs his eyes with his thumb and finger.
16-20 seconds: he laughs softly, shakes his head, and a warm smile spreads across his face: the corners of his mouth lift and his eyes crinkle; he quickly wipes one eye with a knuckle, then drops his hand and keeps smiling at the speaker, his whole face visible, until the end of the clip.
Camera: his grown daughter holds the phone by hand, stands still at first, then from about 8 seconds takes a few ordinary uneven steps toward him and stops about one metre away; the framing bobs slightly with each step; Frank's face, his hands and the speaker stay in frame until the end; the camera follows Frank and never cuts.
Phone behaviour: auto-exposure and focus react once as she walks, then settle; the white balance stays slightly too cool.
Look: ordinary amateur phone video: flat colors, deep focus with everything in focus, the background behind him stays sharp, slightly soft image, faint digital noise, mild compression. Frank's skin is unretouched: visible pores, uneven tone, fine lines around his eyes; normal human eyes, no glowing eyes.
Keep the kitchen, the lighting and Frank's face and clothing the same throughout. One person in frame. No subtitles. No audio.
```

When copying: give every glance a target ("just above the phone, not into the lens") and describe the light without
blinds or a window (`phone-look.md`).

---

## 2. Hands only, phone propped on a prop — tested

480p 9:16, 20 s. Natural hands, five fingers, actions on their seconds. Across six "phone on a prop" takes the frame
held every time and no extra fingers appeared. What makes it work: one prop and "never moves, never zooms and never
cuts"; the key object in the upper middle of the frame; one action per segment; marks on the hands (ring, scar), "five
fingers on each hand".

<!-- lint: --duration 20 --people 0 --shots 1 --no-audio --style phone -->
```text
Rosa: a 62-year-old Latina woman, seen only from the shoulders down: soft hands with a thin gold wedding ring and short unpainted nails, a faded blue cardigan with the sleeves pushed up, a plain apron; an ordinary, everyday-looking mother.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 20 seconds, filmed by her grown daughter on her phone, which leans still against a fruit bowl on the far side of the counter; the framing never moves. The recording starts a beat early, before anything happens.
Scene: an ordinary, slightly cluttered family kitchen on a Sunday morning, seen across the counter: a plain electric griddle with four round pancakes in the upper middle of the frame, a glass bowl of batter with a ladle, a stack of plain white plates, a small glass jug of syrup, a dish towel and a plain white mug of coffee; every object is plain and unbranded. Behind her are plain kitchen cabinets and a tiled backsplash. The ceiling light is on and the blinds are closed: flat overhead light only, no window in frame, no lamps, no dramatic shadows; the exposure is slightly too bright on the ceiling light.
Rosa's face stays out of frame the whole time; only her hands, forearms and apron are seen. There is no phone in her hands. Her movements are calm and practised, unhurried, like every Sunday.
0-3 seconds: framed from her shoulders down, a little off-centre; batter already sizzles on the griddle; she flips the first pancake with a plain spatula.
3-8 seconds: she flips the other three pancakes one by one, then lifts two of them onto the top plate.
8-12 seconds: she ladles four new rounds of batter onto the griddle and wipes a drip from its edge with the dish towel.
12-16 seconds: she slides the plate of pancakes to the front of the counter, toward the camera, and sets the syrup jug beside it.
16-20 seconds: she rests both hands flat on the counter beside the plate for a moment, then picks up the mug of coffee and holds it in both hands, still, until the end of the clip.
Camera: the phone stands still against the fruit bowl the whole time; the framing never moves, never zooms and never cuts.
Phone behaviour: auto-exposure reacts once when steam rises from the griddle, then settles; the white balance stays slightly too cool.
Look: ordinary amateur phone video: flat colors, deep focus with everything in focus, the background behind her stays sharp, slightly soft image, faint digital noise, mild compression. Her hands are unretouched: visible pores, veins, knuckle creases and a small old burn mark; five fingers on each hand.
Keep the kitchen, the lighting and Rosa's hands and clothing the same throughout. Only her hands and apron in frame, no faces. No subtitles. No audio.
```

When copying: drop "the blinds are closed … no window in frame" and describe what fills the background instead
(`phone-look.md`).

---

## 3. In a car, native sound and spoken lines — tested, except silence after ~10 s

480p 9:16, 20 s, the model's own sound on. Emotion without tears: a laugh, a sleeve at the mouth, head down; three
short lines, the speaker named before each. What still broke: from ~10 s the model mixed in its own music despite the
negation, so the take's sound is usable only up to that second. Never mention a song in the scene text: "song plays
from the car's speakers" was refused as "output audio may contain sensitive information" ($0).

<!-- lint: --duration 20 --people 1 --shots 1 --audio --style phone -->
```text
No music, no background score, no song, no melody, no humming.
Elena: a 35-year-old Latina woman, average build, dark brown hair in a loose low ponytail, a plain oatmeal cardigan with long loose sleeves over a white t-shirt, light everyday makeup, a plain gold wedding band on her left hand; an ordinary, everyday-looking wife.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 20 seconds, filmed by her husband on his phone from the driver's seat of their parked car.
Scene: an ordinary, slightly worn mid-size car parked at the curb of a quiet residential street on an overcast afternoon, the engine idling: grey fabric seats, a seatbelt across her cardigan, a plain white paper coffee cup in the cup holder, a phone charger cable hanging from the dashboard; the car's centre display is switched off and black; every object is plain and unbranded. Elena sits in the passenger seat, belted in, turned slightly toward the camera. Behind her are the passenger window and the street outside: bare trees and a plain brick wall. Flat overcast daylight through the windows, no direct sun, no lens flare, her face evenly lit; the exposure is slightly too bright on the windows. The background outside stays sharp.
There is no phone in her hands. She does not sing and never looks into the lens. Her mood is warm and playful, not sad; she feels moved but there are no tears at any point: her emotion shows in laughter, a hand at her mouth and a lowered head.
0-3 seconds: framed from the waist up across the car, a little off-centre, her whole face visible from the first frame in three-quarter view; she is looking ahead out of the windshield, then at once turns her head toward her husband with her brows drawn together, gives him a sideways look just above the phone, not into the lens, and says in natural American English: {Wait... what?}
3-6 seconds: she throws her head back with her mouth open in a loud laugh, then looks at him again, grinning, and says {No way!}
6-9 seconds: her laugh settles into a smile; her husband, off camera, says quietly {Hey... listen.}; she tilts her head toward the windshield and listens closely, still smiling.
9-14 seconds: she hears her name in the song: she pulls the long sleeve of her cardigan down over her left hand, the wedding band still showing at her fingers, presses the hand to her mouth and nose, lowers her head and closes her eyes; she is smiling behind the sleeve and rocks gently back and forth in the seat.
14-20 seconds: she lifts her head and turns her face toward the side window, still in three-quarter view, her lips pressed together, her chin trembling a little, a small smile at the corners of her mouth: the corners of her mouth lift and her eyes crinkle; then she lowers her hands to her lap and keeps smiling, her whole face visible, until the end of the clip.
Camera: her husband holds the phone by hand at chest height about one metre from her and keeps it nearly still; the framing sways slightly with his hand, never zooms and never cuts; Elena's face and hands stay in frame until the end.
Phone behaviour: auto-exposure reacts once when she turns toward him, then settles; the white balance stays slightly too cool.
Look: ordinary amateur phone video: flat colors, deep focus with everything in focus, the background behind her stays sharp, slightly soft image, faint digital noise, mild compression. Elena's skin is unretouched: visible pores, uneven tone, fine lines and laugh lines; normal human eyes, no glowing eyes; five fingers on each hand.
Sound: car interior sounds only: the low hum of the idling engine, the rustle of her cardigan against the seatbelt, her laughter, her two short lines and her husband's quiet line from behind the camera; the car's speakers stay silent in this recording. No music, no singing, no other voices.
Keep the car, the daylight and Elena's face and clothing the same throughout. One person in frame. No subtitles.
```

Compared with the paid text, three untested additions: the music negation at the start (vendor: synonyms at the start
and at the end), the language before the first line, and "the background behind her stays sharp" (required by the
`phone` style).

---

## 4. Objects without people, a hand enters at the end — tested

480p 9:16, 20 s. Even light for the whole clip, the candle goes out at 3.5 s, the hand touches the speaker at
13–14 s. The first attempt failed: the "candle-lit" light jumped to bright at 3 s (reads as a cut) and the speaker came
out looking like a famous brand. The fix: "the light is on from the first frame to the last … never change" and an
exact shape for the object.

<!-- lint: --duration 20 --people 0 --shots 1 --no-audio --style phone -->
```text
Kate: a 44-year-old woman, seen only as her left hand and wrist: a thin gold wedding band, short natural nails, the cuff of a soft beige sweater; an ordinary, everyday-looking wife.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 20 seconds, filmed by her husband on his phone, which stands still on a chair at the end of the dining table; the framing never moves. The recording starts a beat early, before anything happens.
Scene: an ordinary small dining table the morning after an anniversary dinner, seen from one end, everything in focus: in the upper middle of the frame a clear glass vase of red roses past their best, heads drooping, a few dark petals on the white tablecloth; in the middle two dinner plates with crumbs, two forks and two water glasses; a burned-down white candle in a plain holder, its small flame still flickering; on the left side of the table, beside the plates and a little closer to the camera, a small plain unbranded matte white cylindrical Bluetooth speaker about the size of a coffee mug, smooth plastic with no fabric mesh, a thin light ring glowing around its top edge. Behind the table are a plain wall and a plain wooden sideboard. The ceiling light is on from the first frame to the last and the blinds are closed: flat overhead light only, no window in frame, no lamps, no dramatic shadows; the exposure is slightly too bright on the ceiling light. The room is bright the whole time: the candle is only a small flame in a brightly lit room, and the brightness and colour of the light never change.
No people in frame until 12 seconds; after that only Kate's hand, no faces. No phone in anyone's hands.
0-3 seconds: framed from slightly above the table, a little off-centre; one dark petal falls from the drooping roses onto the tablecloth, then a second.
3-8 seconds: the candle flame gutters and goes out; a thin line of smoke rises and drifts to the right.
8-12 seconds: the smoke fades; one rose head bends a little lower; the speaker's light ring pulses softly.
12-16 seconds: Kate's hand enters from the right, reaches past the plates and taps the top of the speaker once; its light ring glows a little brighter.
16-20 seconds: her hand stays resting on the tablecloth beside the speaker, fingers relaxed, until the end of the clip; the speaker's light ring keeps pulsing.
Camera: the phone stands still on the chair the whole time; the framing never moves, never zooms and never cuts; the roses, the plates and the speaker stay in frame until the end.
Phone behaviour: the exposure and the white balance stay the same for the whole clip, slightly too cool; no jump in brightness or colour.
Look: ordinary amateur phone video: flat colors, deep focus with everything in focus, the background stays sharp, slightly soft image, faint digital noise, mild compression. Her hand is unretouched: visible pores, veins and knuckle creases; five fingers.
Keep the table, the lighting and the objects the same throughout. Only one hand in frame, no faces. No subtitles. No audio.
```

When copying: "Keep … the objects the same throughout" is risky while the candle goes out and petals fall — "Keep" only
for what does not change (table, light, vase); and describe the light without blinds (`phone-look.md`).

---

## 5. 3D cartoon, three shots, two characters talk, character images — tested

480p 16:9, 15 s, the model's own sound, two reference images (drawn character portraits), about $1.55. In a pilot of
eleven cuts the model placed ten within ±0.4 s of the timecode. What broke in the pilot: a realistic portrait as input
was refused as "real person" ($0) — a more cartoonish redraw passed; two identical static shots in a row merged into
one — tell neighbouring shots apart by shot size.

<!-- lint: --duration 15 --people 2 --shots 3 --audio --style plain -->
```text
No music, no background score, no song, no melody, no humming. Max is the toddler boy on Image 1: same face, hair, eyes and skin; same outfit all film: plain sage-green T-shirt, a small blue-and-white striped apron, navy shorts, gray socks. Dad is the father on Image 2: same face, hair, eyes and skin; same outfit all film: plain gray shirt with rolled-up sleeves, a plain red apron. Use only the look of the characters from Images 1-2.
A stylized 3D animated family film, 3 shots, warm cinematic light; only the characters are stylized 3D animated characters, the world is realistic and beautifully lit.
Scene: the same family kitchen counter: the bare golden cake on the plain white plate, the big cream ceramic mixing bowl, the white electric hand mixer, the two identical glass jars. Light: the same low golden-hour sun from the window over the sink, sugar dust glowing in the beams, from the first frame to the last.
Shot 1, 0-5 seconds: medium shot, camera static; Dad switches the white electric hand mixer to high in the bowl of powdered sugar while his other hand gently holds Max back by the apron strap; a big soft puff of white sugar rises up over him and the bowl is left almost empty. Dad says, a dad, confident, in natural American English: {Frosting. The fast way.} Sounds: <hand mixer whirring loudly>, <a soft poof>.
Cut to shot 2, 5-10 seconds: medium shot, camera static; Dad, white with powdered sugar from hair to apron, blinks slowly while Max, back on the floor, points one finger straight at him. Dad says, a dad, deadpan, in natural American English: {That's a... snowman.} Sounds: <sugar settling with a soft hiss>.
Cut to shot 3, 10-15 seconds: medium close-up shot, camera static; Dad, white with powdered sugar, licks frosting off his fingertip and his whole face scrunches up; at his knees Max holds up the other glass jar with both hands. Dad says, a dad, through a scrunched face, in natural American English: {Salt. That was salt.}
Keep the place, the light, each person's face and clothes the same throughout. Each person appears once, no clones, no twins. Slow, small movements; Max toddles on short legs and never runs. No music, no background score, no song, no melody, no humming. No subtitles.
```

Job: `sv add-job dinner-shot prompt.txt --duration 15 --people 2 --shots 3 --audio --aspect 16:9 --ref max.png --ref dad.png --about "…"`.
The order of `--ref` = the image number in the text (Image 1, Image 2) — an assumption from upload order; the vendor does
not promise numbering by order.

---

## 6. Product ad, three shots, film light — untested

Frame taken from the vendor's "watch ad" example (Dreamina, seedance-2-5-prompt-guide): macro → camera move around the
product → match cut to life → static ending. No people, scene sound without music (music goes on at the edit), titles
and logo at the edit.

<!-- lint: --duration 15 --people 0 --shots 3 --audio --style plain -->
```text
No music, no background score, no song, no melody, no humming.
Square 1:1 commercial product film, 3 shots in 15 seconds, warm natural light, rich true-to-life colours.
The product: a matte sand-coloured ceramic coffee mug with a thick rounded handle and a thin dark rim, plain and unmarked; the same mug in every shot.
Scene: a light oak kitchen table by a window on an early autumn morning; a linen napkin, a few coffee beans, a small glass jug of milk; every object is plain and unbranded. Light: low soft morning sun from the left from the first frame to the last.
Shot 1, 0-5 seconds: macro close-up, camera static; hot coffee is poured into the mug from above, a thin ribbon of steam rises and curls in the sunlight. Sounds: <coffee pouring>, <a soft clink>.
Cut to shot 2, 5-10 seconds: medium close-up; the camera slowly orbits a quarter turn clockwise around the mug on the table, the steam keeps rising, the sun glints on the rim.
Cut to shot 3, 10-15 seconds: wide shot, camera static; a hand lifts the mug off the table and the table stays empty in the morning light until the end of the clip. Sounds: <birds outside>, <a quiet kitchen>.
Keep the mug, the table and the light the same throughout. Only one hand in frame, no faces. Kitchen sounds and birds outside only. No music, no background score, no song, no melody, no humming. No subtitles.
```

Why: one camera move per shot and camera before light (Dreamina); "orbit" and "macro" are vendor vocabulary; the shot
count is stated ("3 shots"); the static ending leaves room for a title at the edit.

---

## 7. Bring a picture to life (image-to-video) — untested

The picture becomes the first frame (`--first-frame pic.png`). Vendor: with a picture as input the text describes what
changes, not what is already in the picture; face and clothes come from the picture. No photos of real people as input
(the vendor rejects them) — only drawn or generated pictures.

<!-- lint: --duration 8 --people 1 --shots 1 --no-audio --style plain -->
```text
Bring the picture on the first frame to life as one continuous take of 8 seconds; keep the person, the clothes, the place, the colours and the light exactly as on the first frame.
0-3 seconds: the woman at the window slowly turns her head toward the room; the curtain beside her moves slightly in a light breeze.
3-6 seconds: she smiles softly and lowers her cup of tea to the windowsill.
6-8 seconds: she keeps looking around the room, smiling wider, blinking slowly, breathing in the warm air, until the end of the clip.
Camera: static, the framing never moves and the camera never cuts.
One person in frame. No subtitles. No audio.
```

Job: `sv add-job pic-alive prompt.txt --duration 8 --people 1 --shots 1 --no-audio --style plain --first-frame pic.png --aspect 3:4 --about "…"`.
Set the aspect ratio to match the picture, otherwise the model crops or extends the edges (OpenRouter does not document
the mismatch case).

---

## 8. From a first frame to a last frame — untested

Two pictures: where to start and where to end (`--first-frame a.png --last-frame b.png`). The text is only the path
between them. Good for a before/after of one object, a change of time of day, a transformation.

<!-- lint: --duration 6 --people 0 --shots 1 --no-audio --style plain -->
```text
One continuous take of 6 seconds that starts exactly on the first frame and ends exactly on the last frame.
0-2 seconds: the empty clay pot on the windowsill in the morning light; a small green sprout breaks through the soil.
2-5 seconds: the sprout grows into a leafy stem and opens two buds, in a smooth time-lapse.
5-6 seconds: the buds open into the red flowers of the last frame and the plant stays still.
Camera: static, the framing never moves and the camera never cuts. No people, no animals in frame. No subtitles. No audio.
```

---

## 9. Continue a scene: the previous take as Video 1 — tested (cartoon), live action untested

The new clip continues the untouched file of the previous take (`--extend part1/1.mp4 --video-url https://…`), so a
scene runs longer than one take without a seam. Rules, price and the last-frame fallback — `prompting.md`, §6,
"Continuing a scene". The first sentence is a service line; after it, only what happens next — the previous action is
finished. Links of 6–8 s: the input is billed in full.

<!-- lint: --duration 8 --people 1 --shots 1 --no-audio --style phone -->
```text
Video 1 is the previous shot of this film. Continue Video 1 after its last frame: the first frame of this clip directly continues the last frame of Video 1 — the same poses and facing, every object exactly where it lies, the same background behind him, the same camera position, framing and light.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 8 seconds, filmed by his grown daughter on her phone; he already stands at the counter beside the speaker, still smiling; no one comes in and he does not walk anywhere.
0-4 seconds: he looks at his daughter just above the phone, not into the lens, and shakes his head with a laugh, amused, his eyes crinkling.
4-8 seconds: he opens his arms toward her and keeps beckoning her in with both hands, smiling wider, blinking, until the end of the clip.
Camera: she holds the phone still at chest height about one metre from him; the framing never moves and the camera never cuts.
Look: ordinary amateur phone video, deep focus, the background behind him stays sharp; unretouched skin, visible pores; normal human eyes, no glowing eyes; he never looks into the lens.
Keep the kitchen, the light and his face and clothes the same throughout. One person in frame. No subtitles. No audio.
```

---

## 10. Two people talk on camera, phone video — untested

Lines with lip-sync: before each, who speaks, how and in which language; lines do not overlap; no stage direction
after `}` — the vendor says it produces subtitles. Two characters talking is tested in the cartoon (example 5), not yet
in live-action phone video.

<!-- lint: --duration 12 --people 2 --shots 1 --audio --style phone -->
```text
No music, no background score, no song, no melody, no humming.
Anna: a 30-year-old woman, curly dark hair, a plain mustard sweater. Ben: a 32-year-old man, short brown hair, a plain grey hoodie.
Vertical 9:16 ordinary phone video recorded on an older phone, one continuous take of 12 seconds, filmed by a friend on her phone propped on a bookshelf facing the sofa; the framing never moves and the camera never cuts.
Scene: an ordinary small living room in the evening, a grey sofa, a coffee table with two mugs, a plain wall behind them fills the background; flat ceiling light only. Anna sits in the left half of the frame, Ben in the right half, turned toward each other; both faces visible from the first frame.
0-4 seconds: Anna holds up a small wrapped box and says playfully in natural American English: {Guess what's inside.}
4-8 seconds: Ben raises his eyebrows at the box, then says in natural American English: {Please tell me it's not socks again.}
8-12 seconds: they both laugh, Anna hands him the box and they keep smiling until the end of the clip.
Look: ordinary amateur phone video, deep focus, the background behind them stays sharp; unretouched skin, visible pores; normal human eyes, no glowing eyes; they never look into the lens.
Each person appears once, no clones, no twins. Room sounds only: their voices and the rustle of wrapping paper. No music, no background score, no song, no melody, no humming. No subtitles.
```

---

## 11. Landscape or city without people, wide shot — untested

Landscape, city view, an intro shot. The model likes to "populate" an empty scene — say plainly there are no people
and no animals.

<!-- lint: --duration 8 --people 0 --shots 1 --no-audio --style plain -->
```text
Wide aerial landscape film, one continuous take of 8 seconds, 16:9, soft golden-hour light, natural colours.
Scene: a quiet mountain lake at sunrise, pine forest on both shores, thin mist on the water, a small wooden pier on the right.
0-4 seconds: the camera glides forward low over the water toward the pier, the mist drifting slowly.
4-8 seconds: the camera rises and tilts up to reveal the sun coming over the ridge, and holds there until the end of the clip.
Keep the lake, the forest and the light the same throughout; the camera never cuts. No people, no animals, no boats in frame. No subtitles. No audio.
```
