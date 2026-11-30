# The prompt of a take on Seedance 2.5

Step 2 of the main road (`SKILL.md`). The rules here are the vendor's, each with a quote: the Seedance 2.5 prompt guide
and the vendor's own prompt skill `sd25-pe` (links in `vendor.md`). On top of them: a few decisions about reels and
lessons from paid takes, each backed by a take. Want to add a sentence? First find what to strike: the model does not
perform extra text, it gets lost in it (guide: «If too much content is packed into a given time range, the result may
contain excessive cuts or omit parts of the plot»). What is marked ✓ is checked by `sv lint`; it also catches lines
starting with «#» and a template line left out.
A rare task — singer, cartoon, continuation, ad, animate — keeps its own frame and examples by its own file: where it
differs from this one, it wins (`SKILL.md`, «Other tasks»).

## Contents
- Vendor template
- Frame and place
- Shots
- People and faces
- Time and changes
- Objects
- Sound and lines
- How the model reads text
- Moderation refusals
- Worked examples
- By the 3D draft

## Vendor template

The vendor writes a prompt like this: one sentence "who, where, what happens, style, camera", then the events by
seconds, then what holds for the whole take («One-Sentence Summary: Subject + Location + Event + Genre/Style + Camera
movement»; «Detailed Plot Description»; «Additional Notes»). Its basic template is four sentences: «<Subject>
<performs the main action or event> in <scene and environment>. The visuals present <visual style or mood>. The camera
uses <shot size, camera position, camera movement, or cuts>. The sound includes <dialogue, ambient sound, sound
effects, or music>».

Our template is the same, with a first frame and shots on the scenario's seconds. A take with people starts from a photo
of the whole scene: the picture sets who stands where and how they look, the text sets what moves and where it cuts:

```
Audio: only [scene sounds], [Name]'s lines and the laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad.   ← only in a take with sound
[Who, age as a number] [does what] [where]: [the story in one sentence].
Use Image 1 as the first frame.                                        ← any take with people or with a detail of the place
At the start: [each person relative to a thing that does not move: inside/outside, in front/behind, facing what; the story's things in hand]; [the profile's object].
[Name]: [age as a number], [2–3 visible traits], [clothes].             ← only someone who is not in the first frame
The visuals look like an ordinary phone video: film grain, authentic skin texture, natural lifelike performance, no excessive beautification or skin smoothing.
[Name], the whole take: [a job of the hands with a thing: stirs her coffee].   ← one line for everyone but the hero
Shot 1 | 0-N seconds: [shot size], [angle — where the phone is], [movement]; [who], in natural American English, [delivery], says: {opening line}
Cut to shot 2 | N-M seconds, as [event of shot 1]: [shot size], [angle — where the phone is], [movement]; [one change of the hero].
M-K seconds: …                                                         ← the second stage of the same shot, if there is one
Keep [Name] and [Name]'s positions [relative to a thing] stable. Do not swap [Name] and [Name]'s positions.   ← two people or more
Maintain continuity in [Name]'s and [Name]'s identities and clothing and [the story's things] in every shot.
The sound includes [scene sounds, the line, laughter]. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad. No subtitles.   ← without sound: No audio. No subtitles.
```

**The realism words** in the «The visuals…» line come from the guide's example («Line-art storyboard example», the
«Visual Style» line). Earlier takes used our own «natural colours, unretouched skin»; no take has been shot with the
vendor's words yet. Against a plastic look the same guide also writes a negation: «Strictly exclude: plastic CG,
glossy overexposed CG.» — it may go as the line before the last, the sound line: the template ends on «No
subtitles.» ✓ (a waxy, plastic face is the defect viewers notice first).

**Length** — by the vendor's recommendation: «Recommended prompt length: no more than 500 Chinese characters or 1,000
English words» (API); longer and `sv lint` warns ✓. There is no threshold of our own (the vendor's skill: «Do not
impose a fixed word limit»), but check for repeats, the frame laid out in words, or a negation with neither the vendor
nor a past take behind it.

| Rule | Why |
|---|---|
| Do not write the length, the aspect ratio or the resolution in the text | Vendor skill: «Do not write aspect ratio, total duration, resolution, frame rate, or the sound toggle into the Prompt» — the job sets them. We deviate in one place: a take without sound says «No audio.», as in the guide's «Negative control» example («No audio.») |
| One fact — one sentence, once. The exception is where people stand: «At the start», «Keep … stable» and «Do not swap …» repeat it on purpose, that is the vendor's template | Guide: «Avoid inconsistencies in the prompt». Three phrases about one grandpa's legs gave him a second pair of legs. The `sd25-pe` template: «At the start: <state of people, props, and scene>», «Keep <… spatial directions …> stable», «Do not swap the two characters' appearances, clothing, actions, positions, or dialogue» |
| The other people — one line for the whole take; in the stages only their change, if they have one | Guide: «avoid repeating the same actions». Trial prompts that re-listed all three people in every stage came out at 350–420 words instead of 300 |

## Frame and place

| Rule | Why |
|---|---|
| A shot size for every shot from the scenario (`shots[].size`), by the vendor's word in the shot line: wide shot, medium shot, medium close-up or close-up ✓; if needed — how much of the people is seen: «both from the chest up», «the whole porch and both people head to toe» | Guide: «Basic camera and shot terms can be written directly, such as shot size (extreme wide shot/wide shot/medium shot/medium close-up/close-up)». The model does not compute shares of the frame («upper half», «lower third») ✓: two takes asked for that way were both shot closer than asked |
| A story on a face in a wide shot — send the scenario back: eyebrows and squints read from a medium shot; in a wide shot the reaction is the body's (lowers the mug) | The model shoots what the prompt's events need: with events on a face it comes closer, even when «wide» is written |
| Who stands where — the «At the start:» line, each person relative to a thing that does not move: inside or outside, in front or behind, facing what, how far: «Brian stands outside the SUV at the open trunk, one step from the bumper, facing the trunk». Not relative to another person («behind his left shoulder», «beside him») and not by the edge of the frame | Vendor skill: «Describe inside/outside, front/back, orientation, distance, and separation relative to stable objects such as doors, tables, vehicles, counters, and roads. Do not rely only on screen-left or screen-right». «One step behind his left shoulder» put the wife inside the car in two takes in a row |
| In the place — where the people are and the things something happens to, the profile's object and the light. Leave out set dressing «for the look» (pies, cupboards, wallpaper) | In our prompts, lists of set dressing added 30–60 words. For long prompts the vendor puts other things first: «prioritize subject mappings, asset roles, events, and end states» |
| Any take with people, or with a detail of the place the story needs, is shot from a first frame: a Seedream photo of the whole scene with the people that the user approved (the scenario's «First frame» row), `--first-frame`, the phrase «Use Image 1 as the first frame.» as its own sentence ✓, followed by «At the start: …» — the same layout as on the picture ✓. After that the text is about movement. Do not retell the people's looks or the setting from the picture: a label, the age in the first sentence, the action. People on the picture hold their pose, so each gets a job of the hands with a thing in the text. `--aspect` as the picture's; a first frame and `--ref` do not go together (`sv add-job` refuses) | Guide 2.0: «It is recommended to express spatial relationships through reference images first, reducing complex text descriptions»; guide 2.5: «Prioritize setting the image role through parameters as `first_frame` or `last_frame`»; on an exact picture — «simply state that it should be referenced and avoid repeatedly describing the scene in detail»; the first frame «locks the output video's aspect ratio». Ours: on Flash without a first frame 12 takes of 25 were reshot, with it none of 7; a text review did not predict that defect |
| The phone is in the hand of someone in the scene or in its usual place: a table, a counter, in a car — the dashboard. Where it is goes into each shot's angle, in the words of `shots[].angle`: «eye level, from a phone on the kitchen table»; from shot to shot the point changes as the scenario says | The reels are shot as if on a phone; five phrases about sides put the camera outside the window of a moving truck. The vendor changes the angle from shot to shot: «front angle», «45-degree oblique side angle», «Medium shot, over-the-shoulder shot» (guide, multi-shot examples) |
| The profile's object (e.g. a small flag) — small, in the background, one phrase with its place: «a small American flag on the porch post» ✓ (`--object`) | Which object and why is the project profile's call; lint requires its word in the prompt |

## Shots

As many shots in a take as in the scenario (`shots` in `handoff-cd.json`); their number is the project's decision, it
lives in its profile and in `creative-director`. One continuous shot («one continuous shot», `--shots 1 --rare
one-shot`) is a rare mode: only when the scenario or a rare task's file names it.

**The main take and a rare road.** Without `--rare` lint treats the prompt as the reel's main take: with sound, with
the scenario's opening (`--opening`: the second the opening line ends, or 0 — the song opens the reel), with two shots
or more and with the same lines `{…}` as the scenario — the opening and, with `--line`, the hero's line; otherwise an
error. A rare road names itself: `--rare` and the name of its file in `references/` (`ad`, `animate`, `cartoon`,
`continuation`, `singer`) or `one-shot`; lint accepts no other name — a typo would skip the main take's checks.

| Rule | Why |
|---|---|
| A shot is its own line with seconds: «Shot 1 \| 0-3 seconds: …», then «Cut to shot 2 \| 3-7 seconds, as <event>: …». The seconds come from `shots[].t` and `shots[].end`, back to back without gaps, whole (section «Time and changes»); `--shots` is the scenario's number of shots ✓ | Guide: «Use timestamps or "Shot N" to divide the video into segments, and describe each segment's specific visuals, camera movement, actions, dialogue»; the vendor's example — «Shot 1 \| 0-2s», «4-9s: Cut to facial close-ups…»; «avoid gaps» |
| A cut is on the scenario's event: the second, «Cut to» and after «as» the previous shot's `event`. In the scenario `shots[].event` is what the shot ends on (the last one has «end»), so «Cut to shot N» carries the `event` of shot N−1: that event comes last in the line of shot N−1 and is not repeated in shot N | Guide: «For transition shots, clearly specify both the trigger point and the transition method» |
| The shot line has the shot size, the angle and the movement in the vendor's words (`shots[].size`, `angle`, `move`): wide shot, medium shot, medium close-up, close-up; low angle, overhead shot, first-person perspective; push in, pull out, pan, track, follow, orbit, tilt up; a phone that does not move — «locked-off camera». A rare term — the term and what is seen. «handheld» is not allowed with `--style phone` ✓ | Guide, «Camera language»: «shot size (extreme wide shot/wide shot/medium shot/medium close-up/close-up), camera movement (push in/pull out/pan/track/follow/orbit/dive/pull back/tilt up/handheld shake), and camera angle (low angle/overhead shot/first-person perspective)»; «For overly niche or technical terms, convert them into [term + descriptive explanation]». Camera shake was asked out of the reels |
| One change of the hero per shot, as per stage; a shot longer than one change is split into stages «M-K seconds:» | Guide: «If too much content is packed into a given time range, the result may contain excessive cuts or omit parts of the plot» |
| Several shots — only with a picture: by the 3D draft (section «By the 3D draft») or from a first frame (`sv add-job` refuses without a picture ✓); the picture holds faces, clothes and layout across a cut, the text adds «Keep … stable», «Do not swap …» and «Maintain continuity in … in every shot» | The vendor, in a multi-shot example: «Maintain continuity in the identities, number, appearance, clothing, relative heights, spatial positions, and eyelines of all four characters». Text does not hold a place across a cut: a porch railing came out different on the two sides of a cut |

## People and faces

| Rule | Why |
|---|---|
| Who is on the first frame — a label and an age in the first sentence; the picture gives the looks. Who is not on it — an age as a number, 2–3 visible traits, clothes. One label to the end | An age in words («25 years younger») gave a son of 25; a new word reads to the model as a new person |
| A feeling — 2–3 visible cues in plain words, stated positively: the smile fades, the eyebrows go up, «presses her lips together», not «tries not to laugh» | Vendor skill: «Choose a small number of the clearest cues… Do not pile on every possible microexpression»; guide: «Replace intense emotional language… with more neutral wording» |
| Everything in frame is alive. Every person has, for the whole take, a job of the hands with a thing — the whole hand, not the fingers: stirs coffee, strokes the dog, turns the wheel, holds a mug and drinks tea. Swaying and nodding to the beat ✓, a bitten lip ✓, «rubs her cheeks», «sits and listens», «hides a laugh», «shoulders shaking» do not count as a job, nor does a pose («holds», «stays», «keeps a straight face», «face buried in his arms», «hides her face»): the model does not perform them and the person stands like a picture. Laughing and reacting after a line are fine: that is a change, not a job for the whole take. Where natural, the place has one movement of its own: wind sways the balloons, steam over the mug, cars pass outside the window | A person standing still was the most frequent reason to reject a take. Not performed: «keeps rubbing her cheeks»; a sway and nods — the man stood like a picture 0–17 s; «shoulders shaking» — the girl frozen 0–13 s; even «thumb riffling the stack»; «bobs his head» and «bites her lower lip» on two different video models. The reshoot of the frozen man was cured by «strokes the dog». The vendor brings a place to life the same way: «A light breeze passes through, and sunlight filters through the trees» |
| Whoever turns to the phone or stands up — name whom they look at: «his eyes on Jen» | Standing up, the hero looked into the lens |
| No call in the scene ✓. A phone in hand only to start the song by a touch («presses her thumb on the phone»), its back to the camera; the screen is a row in «Objects» | A video call looked staged in a pilot take. A phone in hand without a touch is not caught by lint — a question for the reviewer |

## Time and changes

| Rule | Why |
|---|---|
| Stages are whole seconds back to back from 0 to `--duration`, which is `take_seconds`: «0-3 seconds:»; the seconds come from the scenario, fractional ones (2.4; 8.84) to the nearest whole. The last stage ends on `take_seconds` even when the scenario's last shot ends earlier (26.2 s at 27): the take is a fraction of a second longer than the reel ✓ | Guide: «Use 1-second intervals as the basic unit», «avoid gaps»; `take_seconds` is the reel length rounded up (`handoff-cd.json`). A last stage that does not end on `--duration` is a lint error: a forgotten length was once billed at the default length |
| One main change of the hero per stage; where the next stage depends on it — how it ended: stood up, sat down, put the mug down | Vendor skill: «Assign only one major state change to each stage and clearly state its end state» |
| An action in general words, without counts and without a beat (a beat ✓ — `unperformable`): «drums both palms on his knees», not «three times», not «to the beat» | Guide: «It is not recommended to use timestamps to control high-frequency actions»; «Give priority to general descriptions» |
| The last stage is an action that lasts to the last frame: «both keep laughing» | A reached pose is played out as a freeze-frame |
| Two whole-body changes in a row, each under 2 s — send the scenario back to creative-director | The body breaks (`motion.md`) |

## Objects

| Rule | Why |
|---|---|
| As many things as the story needs. A thing has one state; a thing that passes from hand to hand — where it is at the end: «at the end the mug is only in her hands» | Vendor skill: «state the ownership change of the single object». A bowl with two states melted into the air |
| No lettering, brands or alcohol in the text | Guide: «Text in the video may be misspelled»; brands — a moderation refusal; alcohol — a project rule (profile). Logos the model draws on clothes by itself were accepted, not reshot |
| Do not name a phone or tablet screen in the text ✓: neither «the screen lights up» nor a player on it. A player on the screen, if needed, is drawn at the edit | Guide: «Text in the video may be misspelled». A take with a player on screen looked like a still picture, not a player; words about the screen lit a light on the phone's back |

## Sound and lines

| Rule | Why |
|---|---|
| A line: language, delivery, who speaks, `{text}`; nothing after `}` | Vendor skill: «language + optional regional variety or accent + delivery + speaker + {dialogue}»; guide: «Avoid repeating dialogue words after a line… These descriptions can trigger subtitle generation» |
| The opening line (`opening` in `handoff-cd.json`) — from the first frame, in the first shot, a stage from 0 s; it ends by `opening.end`, no later than 3.5 s (`--opening`) ✓. A scenario without one (`opening: null`, the song opens the reel) — `--opening 0` ✓. One more line only if the scenario has `line`: the hero's, in a pause of the song (`--line`) ✓. No other lines; without sound nobody speaks or sings ✓ | Whether the reel opens with a line or with the song is the project profile's call; the scenario carries it in `opening`. The song is laid in at the edit; a man «sang along without a voice» in a silent take. Vendor skill for scenes without speech: «characters keep their mouths naturally closed» |
| A take with sound: the music negation as the vendor's list — the first line and in the sound line | Guide, «Background music generated despite "no BGM"»: «Enumerate related terms… Repeat the audio constraint at both the beginning and the end of the prompt» |
| «No subtitles» at the end | Guide: «Negative constraints are supported for subtitles and audio control» |
| Do not describe a song from a speaker or radio in the text: show what is seen — turned, listened | Moderation refusal «output audio may contain sensitive information» |

## How the model reads text

The model draws everything named and holds whatever is said. So:

| Rule | Why |
|---|---|
| Write what is there, not what is not. A negation only where the vendor supports it or gives it as a fix (subtitles, sound, «normal human eyes; no glowing eyes»), and against something that already leaked into a past take of this task | Guide: «Use positive descriptions whenever possible. Negative constraints are supported for subtitles and audio control»; against glowing eyes — «Set "normal human eyes; no glowing eyes" as the highest-priority negative constraint». Vendor skill, principle 8: «Do Not Add Unrequested Constraints» |
| Do not name a thing that must not be in frame, even as «invisible», «imaginary», «mimes»: write the body and empty hands ✓ | «grabs an invisible cord» — a stick grew in his hands |
| One system of sides: a person's side («his left») next to a side of the frame drew a mirrored room ✓ | A paid take |
| A size by a familiar thing: «the size of a grapefruit» ✓ | «as wide as half the house» came out a third |
| No «cinematic», «bokeh», «4K», «handheld», «camera shake», even in a negation ✓ (`--style phone`) | They pull the frame toward film or toward «AI»; camera shake was asked out |

## Moderation refusals

A refusal is free; what to do — step 6 of `SKILL.md`. The vendor: «The generated video may be related to copyright
restrictions. Please replace the input content and try again»; for us the same prompt passed on a second run, so first
one retry. Refusals came from: brands and famous characters; a recognisable look (a red beard and freckles on a dancer);
a song from a speaker described in the text with sound on; a portrait of a real person on the input.

## Worked examples

A prompt shot word for word on Flash 480p from a first frame (the judge accepted it on the first take), one shot with a
line in a pause of the song — the fallback road without a draft. Shots and an opening line by the template are in the
«by the draft» sample below. The people's looks are not in the text — they are on the picture. Where a sample differs
from the template and the tables above (the order of the first lines, the profile's object outside «At the start»), the
template and the tables are right, not the sample.

**Kitchen, two people, a line, medium shot** — shot word for word on Flash 480p from a first frame (29 s take),
judge: OK; the line was planned at 18.6–20.3 s and sounded at 18.5–19.8 s in the take's sound.

<!-- lint: --duration 29 --people 2 --audio --style phone --object flag --rare one-shot -->
```text
Audio: only quiet kitchen sounds, the sponge squeaking on plates, clinking plates, Amy's line and their laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad.
Amy, 38, washes dishes beside her younger brother Nick and bosses him about how he dries, then hides her tears behind one more order and hugs him.
Use Image 1 as the first frame.
At the start: Amy and Nick both stand behind the kitchen island on its far side, facing across it, their eyes on the plates; Amy is behind the steel sink with a white plate and a yellow sponge, Nick is behind the dish rack with a white plate and a checked dish towel. A small grey speaker and a small American flag in a glass jar stand on the windowsill behind them.
The visuals look like an ordinary phone video: natural colours, unretouched skin.
The camera is a medium shot, one continuous shot, from a phone held at chest height on the near side of the island facing the sink; both of them from the waist up the whole take; the picture drifts slightly.
Nick, the whole take until the hug: he keeps drying the white plate with the checked towel, his eyes going between the plate and Amy.
0-7 seconds: Amy scrubs her plate with the sponge over the sink, glances at the plate in Nick's hands, frowns and taps the rim of his plate with the edge of her plate; Nick smirks and keeps drying.
7-10 seconds: Amy laughs and rolls her eyes, still scrubbing her plate.
10-16 seconds: Amy keeps scrubbing; her scrubbing slows down, her smile fades, her eyes drop to her plate.
16-18 seconds: Amy stops scrubbing, her plate and sponge still over the sink, turns her head to Nick, her lips part, her eyes shining; Nick smiles warmly at her, still drying.
18-20 seconds: blinking back tears, Amy taps the rim of Nick's plate with the edge of her plate and, in natural American English, quietly, a little lower than usual, half laughing, says: {You missed a spot.}
20-21 seconds: Nick laughs, his eyes on Amy; Amy lowers her plate and sponge into the sink and lets go.
21-24 seconds: Amy takes a small step toward the dish rack, wraps one arm around Nick's shoulders and leans her head on his shoulder, her face toward the camera, her eyes closed; Nick puts his arm with the towel around her back, his plate still in his other hand over the dish rack.
24-29 seconds: Amy laughs with her eyes closed, her cheek on Nick's shoulder, and squeezes his shoulder; Nick pats her back with the hand holding the towel and laughs, until the last frame.
Keep Amy's and Nick's positions behind the island stable. Do not swap their positions.
Maintain continuity in Amy's and Nick's identities and clothing, Nick's plate and towel, the speaker and the flag on the windowsill.
No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad. No subtitles.
```

## By the 3D draft

The main road: in our side-by-side reviews, takes shot by a grey 3D draft came out clearly better than takes from a
first frame and text alone. Creative-director hands over a grey draft from Blender (`previz/previz-clean.mp4`: coloured
figures, shots and cuts on the scenario's seconds) and a photo of the people. The draft goes in with `--motion` as
Video 1 — the reference for camera, cuts and blocking; the photo goes in with `--ref` as Image 1 — the reference for
the looks. There is no first frame. The `--video-url` link to the draft is an HTTPS link that serves exactly that file:
upload it to any host you control (publishing a file is the user's step or needs their yes — `SKILL.md`, «Money»);
`sv add-job` checks that the link serves the same bytes.

| Rule | Why |
|---|---|
| The second line (after «Audio:») is the vendor's sentence: «Use the 3D clay-model reference video Video 1 as the only reference for the entire video's camera movement, shot rhythm, shot-size changes, subject motion and camera blocking. Strictly preserve the shot order, … Do not change the shot structure or add new shots. Do not reference the visual content of Video 1.» ✓ | Guide, «3D clay-model reference/rendering»: «Refer to the camera movement and motion in [Video 1]…» — name what is taken from the draft. In our draft takes every cut of a 10-shot draft (9 cuts) and of a 5-shot draft (4 cuts) landed within 0.05 s of the draft's cut |
| Each person is mapped to the figure of their colour: «Map Norm, the old man in the plaid trapper hat from Image 1, to the orange model in Video 1» — names and colours from `people` in the draft's record `<reel>/previz/previz-clean.json`; the cold reviewer checks this (lint cannot); a thing without a reference of its own as well: «The blue model in Video 1 is a newer blue pickup truck with its headlights on» | Guide: with reference pictures the mapping is written out («… in [Image 1] … the red model in [Video 1]»). A blue car without a description changed its look from shot to shot |
| The looks — the line «The appearance of … must strictly reference Image 1; maintain continuity in their identities and clothing … in every shot» ✓ (Image 1 named) | Guide: «Even when a 3D clay-model video is provided, describe the desired generated video content in detail for better results»; the input number follows the upload order, «Image 1 / Video 1» |
| Shots and seconds exactly as in the draft (`--shots`, `--duration` = the draft's length ✓): «Shot 1 \| 0-2 seconds: …», «Cut to shot 2 \| 2-4 seconds: …»; in each shot — what everyone in frame does | A figure that does not move in the draft gets an action only from the text |
| No first frame and no continuation words («Continue Video 1», «last frame») ✓ | The draft is a reference, not a take to continue; a first frame serves another task (the vendor keeps the modes apart) |
| Sound, «Keep … Do not swap …», «No subtitles» as in the template ✓; «At the start» is not needed — the draft holds the layout | The same lines of the vendor's template |

**By the draft: a car, two people, 5 shots** — shot on Flash 480p by a 3D draft (25 s take), judge: OK, every cut
within 0.05 s of the draft's cut; 2.07 USD. Removed from the paid prompt since then: what the model did not play and
`sv lint` now catches («bobs his head a little», «bites her lower lip»); the realism line now uses the vendor's words,
and the tap is «presses her left thumb on it»; an overtaking car left the last shot — no more than two events in a shot
(of six actions asked in that shot, the take played three). With these changes it has not been shot again.

<!-- lint: --duration 25 --people 2 --shots 5 --opening 2 --line 22-23 --audio --style phone --object flag --motion previz-clean.mp4 -->
```text
Audio: only the quiet hum of the car and its heater, Katie's line, Norm's line and their laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad.
Use the 3D clay-model reference video Video 1 as the only reference for the entire video's camera movement, shot rhythm, shot-size changes, subject motion and camera blocking. Strictly preserve the shot order, camera position changes, movement patterns and pacing of Video 1. Do not change the shot structure or add new shots. Do not reference the visual content of Video 1.
Map Norm, the old man in the plaid trapper hat from Image 1, to the orange model in Video 1, and map Katie, the red-haired young woman in the cream beanie from Image 1, to the teal model in Video 1. Use the inside of the car from Image 1 as the inside of the dark-red car model in Video 1, and the snowy street behind its rear window as the street in Video 1. The white cylinder in Video 1 is Katie's paper coffee cup; the black slab is her smartphone, its back to the camera.
Norm, 84, drives his old sedan very slowly through the first snow of the year with his granddaughter Katie, 24, beside him; she presses her thumb on her phone, he drives on, then turns to her with raised eyebrows, turns the radio up and they laugh.
The visuals look like live-action footage of real people: film grain, authentic skin texture, natural lifelike performance, no excessive beautification or skin smoothing; flat grey daylight; outside the windows a quiet American suburb in light falling snow slides slowly past.
Norm, the whole take: he steers with small movements of the wheel, leaning toward the windshield.
Katie, the whole take: her right hand, next to her door, keeps the coffee cup on her knee between lifts; her left hand, next to Norm, keeps the phone upright at her chest.
Shot 1 | 0-2 seconds: medium close-up of Katie, eye level, from the middle of the dashboard, locked-off camera; Katie, her head turned to Norm, in natural American English, teasing and half laughing, says: {Grandpa, we're going fifteen.}
2-3 seconds: she looks down at the phone in her left hand, presses her lips together and presses her left thumb on it.
Cut to shot 2 | 3-9 seconds, as her thumb presses the phone: medium shot of both of them, eye level, from the middle of the dashboard, slow push in; Norm squints at the road ahead; the street in the rear window is empty; Katie watches him sideways, lifts the cup to her mouth to hide a grin, then lowers it.
Cut to shot 3 | 9-15 seconds: medium close-up of Norm, eye level, from the middle of the dashboard, slow push in; his eyes on the road, then his eyebrows go up and his mouth opens a little, and he slowly turns his head to Katie, blinking at her.
Cut to shot 4 | 15-18 seconds, as Norm turns to her: medium close-up of Katie, eye level, from the middle of the dashboard, locked-off camera; she bursts out laughing and lifts the coffee cup in front of her mouth, her eyes on Norm.
Cut to shot 5 | 18-22 seconds: medium shot of both of them, eye level, from the middle of the dashboard, locked-off camera; Norm's right hand leaves the wheel, reaches down toward the dashboard, his wrist turning, and returns to the wheel.
22-23 seconds: his eyes on the road, Norm shakes his head and, in natural American English, in a low grumble, says: {He'll learn.}
23-25 seconds: Katie laughs behind her cup, Norm grins at her, and both of them keep laughing until the last frame.
Keep Norm in the driver's seat behind the steering wheel and Katie in the front passenger seat in every shot. Do not swap their positions.
The appearance of Norm and Katie must strictly reference Image 1; maintain continuity in their identities and clothing, the paper cup, the phone, the red shovel on the back seat and the flag sticker in the rear window in every shot.
The sound includes the hum of the car, Katie's line, Katie's laugh, Norm's line, then their laughter. No music, background music, BGM, score, instrumental, melody, synth effects or ambient pad. No subtitles.
```
