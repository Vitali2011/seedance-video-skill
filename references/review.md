# Cold review of the prompt and the take judge

Steps 4 and 7 of the main road (`SKILL.md`). The main session starts both the reviewer and the judge through the Agent
tool, each one fresh: a fresh subagent does not know the intent and reads the text the way the model will read it, and
the frames the way a viewer will see them. The author cannot: the author sees what was meant.

## Contents
- Cold review: what to give, the brief, the round
- Take judge: frames, what to give, the brief, a reel of several takes

## Cold review

**What to give.** A new subagent gets the paths to `scenario.md`, the prompt, the `sv lint` output,
`references/prompting.md` and the first-frame picture from the scenario's «First frame» row; for a take by the 3D draft,
instead of a first frame — the draft's sheet `<reel>/previz/sheet.jpg`, the people's photo from the «Look» row and the
draft's record `<reel>/previz/previz-clean.json`; for a rare task — also its file: where it differs from `prompting.md`,
it wins. Do not give your own reasoning. One round; a second reviewer only after a stage, the «At the start» line or a
«Map …» line was rewritten (`SKILL.md`, step 4). Give that one also the list of what is settled, from `about.md`: only
facts of the scenario and the first frame, one line per fact («the flag hangs on the wall above the sofa»), so it does
not turn accepted things back. A defect of a past take is never settled: «the wife sits in the car», if the model put
her there and the scenario has her outside, does not go on the list.

**The brief** — copy it, filling in the paths:

```
You are a cold reviewer of a prompt for the Seedance 2.5 video model. The model follows the text literally: it draws
everything named, holds a pose as long as it is told, and does not know the intent. Read <scenario.md> (what must come
out), <prompt.txt> (what the model will get), <lint.txt> (the check's output), the rules in <prompting.md> and the
first-frame picture <first-frame.jpg>, if there is one; for a take by the 3D draft, instead of it — the draft's sheet
<sheet.jpg>, the people's photo <Image 1> and the draft's record <previz-clean.json> (the people with their colours);
for a rare task — also <task file>: where it differs from prompting.md, it wins. Answer four questions:
1. Which two phrases cannot both be true in one frame, or argue with the scenario: where someone stands or sits, where
   their hands and feet are, sides, who does what; which thing has two states, or no stated place at the end? What is
   named although it must not be in frame? A take by the 3D draft: is every person from `people` in the draft's record
   mapped to the figure of their colour («Map <name> from Image 1 to the <colour> model in Video 1») and described the
   way they look on the photo; are there swapped colours, a second mapping of the same person, or a person who is not
   in the record — any of these is a DEFECT.
2. Can everything named in each shot be filmed in the job's format (9:16 by default) at this shot size from this
   phone position? As many shots as in the scenario, cuts on the right events, each shot's size, angle and movement
   named in the vendor's word — the ones the scenario gives that shot? What will the model rather drop, or come closer
   for? Check «At the start» against the first-frame picture: is every person where they stand on the picture (inside
   or outside, in front or behind, facing what), is there an extra or a missing person on the picture, is the hero's
   face visible, is everyone inside the 9:16 frame — a mismatch with the picture is a DEFECT: the model starts from the
   picture and the text pulls it elsewhere. People in frame and no photo in the «First frame» row — a DEFECT: the model
   does not hold a layout from text (prompting.md, «Frame and place»); not for a take by the 3D draft and not for a rare
   task with its own input (a song, references, Video 1): for a take by the draft, check the prompt's shots against the
   draft's sheet. In a take from a first frame, retelling the people's looks and the setting from the picture is STRIKE;
   in a take by the draft the looks in the mapping line are needed — the model finds the person on the photo by them.
3. People and place: who has no job with a thing for the whole take, with the whole hand, not the fingers (stirs
   coffee, strokes the dog, turns the wheel) — who holds a pose («holds», «stays», face in hands) or only sways, nods,
   rubs cheeks, sits and listens, hides a laugh, shakes their shoulders; what in the place stands dead; who turns to
   the phone or stands up without knowing whom to look at; does the take end on an action that lasts?
4. What to strike without changing the frame: repeats of one fact, the frame laid out in words («upper half», «left
   edge»), negations with neither the vendor nor a leak in a past take of this task behind them, set dressing «for the
   look», another person's job repeated in every stage? If lint says the prompt is longer than the vendor's
   recommendation (1,000 words), find what to strike; a shorter prompt need not be cut.
For each lint warning, say whether it is a real problem here.
Format: findings with the question number, a quote from the prompt, what the model will do, and the fix. The fix
replaces words where possible; whatever had to be added, pay for with words struck — the prompt as a whole is no
longer. A mark on each: DEFECT — the model will most likely shoot something other than the scenario, and the viewer
will see it; MINOR — the frame will not change from the wording; STRIKE — words without which the frame is the same.
If there is no DEFECT, the last line of the answer is: «No defects».
```

Behind these questions are paid takes: 1 — a second pair of legs («sits on the porch» + «head to toe in the upper half»
+ «the lower half is the lawn»), a mirrored room, a stick in the hands from an «invisible cord»; 2 — a wide shot shot
as a medium one twice, the wife inside the car twice although the scenario put her outside; 3 — frozen people in three
different reels, a look into the lens; 4 — a prompt that grew to 1,000 words over 14 versions.

**The round.** Fix a DEFECT by replacing words, strike a STRIKE; write a MINOR into `about.md` and leave it: every
change is new text the next reviewer reads afresh. A change to the story (who does what, seconds, a line) is
creative-director's work. Check a word swap the reviewer suggests yourself: its «red flag with one big gold star»
came out as another country's flag. When a second round is needed — `SKILL.md`, step 4.

## Take judge

**Frames — by the script, free.** `<take>` is `<takes folder>/<job>/<n>.mp4`:

```bash
sv sheet <take>                                           # contact sheets, a cuts sheet «before | after», the AUTO line;
                                                          # a take by the 3D draft — also its cuts against the draft
                                                          # and a «draft | take» sheet <take>.draft.jpg
sv faces <take>                                           # faces second by second: gaze and mouth
sv zoom <take> --box x,y,w,h --name <thing>               # a crop of a thing's place; x, y, width, height as shares of the frame
```

**What to give.** One new subagent gets the sheets, the cuts sheet, the crops, the AUTO lines, the prompt, the
first-frame picture (if the take was shot from one) or the «draft | take» sheet (if shot by the draft), the path to
`scenario.md` and the reel's captions as a «t–end s: text» list from `captions` in `handoff-cd.json` (no file — from
the scenario's «On-screen captions» column). Do not give the file itself: it holds the post brief, and the judge looks
like a feed viewer — muted, frames and captions.

**The brief** — copy it, filling in the paths and the take's name:

```
You are the judge of the video take <job>/<n>. Not the author and not its advocate: whatever you miss, the viewer will see.
The reel is watched in a feed with the sound off: frames and on-screen captions. The captions with seconds: <list «t–end s: text»>.
First, without opening the scenario or the prompt, retell from the contact sheets <paths> and the captions what the
viewer sees in each 4-second stretch, and say in one or two sentences what this reel is about: who these people are,
what happened, why they behave this way.
Then read the «The viewer must understand» line in <scenario.md>; the hero is the one it is about. Compare it with
your retelling in three places: what the hero does at the start; how we see that he understood; what he does at the
end. In each place compare one main action — the one that place exists for in the story; it is a movement of the body,
the face or the hands. A caption says what it means (what he understood, what he thinks), but does not replace the
movement: not in the frames — «missing», another movement in the frames — «different», whatever the caption says. What
is only known by ear — what is sung, who sings along or speaks, what got louder — do not compare; the movement itself
(reached for the car radio) you do compare. For each place quote the words of the line and your own words from the
retelling, without looking at the frames again or editing the retelling, and say of the main action:
- «same» — in the retelling you named this action yourself or described it so anyone would recognise it;
- «different» — the retelling has another action, or a general word («dances», «waves his arms») this action cannot be
  recognised from; the viewer does not read the line, and an action you recognised only after reading it is «different»;
- «missing» — the retelling does not have it.
The line's other actions, shown weakly or by a similar gesture, and small things — where he looks, which way he walks,
a second early, stronger or weaker — are not «different»; they go on the list.
Then, from the sheets, the crops <paths>, the prompt <prompt.txt> and the first-frame picture <first-frame.jpg> (if
there is one), answer the five stop questions:
1. Is a person in the wrong place against the first frame and the prompt's «At the start» line — inside instead of
   outside, in front instead of behind, swapped; did an extra person appear (a second pair of legs, an extra child) or
   someone who was there vanish? At every cut (cuts sheet <path .cuts.jpg>, «before | after») — the same face, the
   same clothes and layout on both sides? The prompt has several shots («Shot N») and the take is one shot — also
   «stop»; a different number of shots — on the list with the seconds of the cuts. No first frame — compare with the
   «At the start» line. Shot by the 3D draft — compare with the draft on the «draft | take» sheet <path .draft.jpg>
   and the «cut N: draft …, take …» lines: in each shot the camera from the same side and at the same size, people in
   their figures' places; a draft shot gone, swapped with another or shot from another side — «stop»; a cut more than
   0.5 s from the draft's or «none» — on the list with the seconds. A person who left their place because a stage of
   the prompt says so is not «stop». Is the place the same in every shot and on the photo, and is it possible —
   stairs into the ceiling, a door into a wall: «stop» with the seconds (the room must be the same room throughout).
2. Does the hero stand like a picture: more than three seconds in a row with one pose and one face, like a photograph?
   Takes were rejected for exactly this: «the person stands in place for a long time and does not move… as if it is just
   one picture» — in them the hero holds a ball at his chin and smiles from the first frame; a sleeping husband lies six
   seconds with one and the same smile. Look as a viewer, not by pixels: blinking, breathing, a tremor of the frame, a
   slightly wider smile do not change a pose. Not «stop»: a freeze of about three seconds at the moment the hero
   understands or is surprised (mouth opens, eyebrows go up) — after that he moves; a calm scene in which you see what
   he does or feels — drives, eats, cries, laughs, his face changes. Nods, «rubs cheeks», «hides a laugh», «shoulders
   shaking» with one and the same pose — still a pose; movement is when the whole body sways, the hands work or the
   face changes. A witness who holds one pose for long is not «stop» but goes on the list.
3. Does someone sing or speak without a voice: for several seconds in a row the lips move as in singing or speech, in
   someone who has no line in the prompt, or in the hero beyond his line? A take was rejected for this: «he sort of sings
   along, but you can't hear his voice». Not «stop»: a mouth open without words — laughing, surprise, a deep breath,
   crying, swallowing, eating (the prompt tells which of these was in those seconds); a line from the prompt a few
   seconds early or late — its seconds go on the list. The opening line (in the prompt a {…} in the stage from 0 s) is
   the reverse: the speaker's lips do not say it in the first three seconds — «stop».
4. Is it filmed from where the phone cannot be in this scene (outside a moving car, from inside a wall)?
5. Did a thing in the hero's hands vanish, or appear from nowhere, so that it is no longer clear what he is doing?
The first line of the answer: «<job>/<n>: STOP» if the answer to any question is «yes»; otherwise, if among the three
places there is a «different» or a «missing», or in a close or medium shot a face is smooth like wax or porcelain (a
plastic look; the shot and the name — in the list at the end of the answer), «<job>/<n>: USER» (the user decides, at
once and without a reshoot: a caption may carry the meaning); otherwise «<job>/<n>: OK».
If the prompt has an opening line {…}, the second line is «Opening: <from>–<to> s»: when the speaker's lips say it,
from the face crops <path from sv faces>; not said — «Opening: none». If there is a hero's line {…} later, the next
line is «Line: <from>–<to> s»: when the hero's lips say it, read on the face crops; not said — «Line: none». Then:
the retelling, the three places, the answers with seconds and the file where it shows. At the end — a list of
everything else you noticed: a witness holds one pose or has nothing in the hands, a look into the lens, a phone or a
tripod in frame, a face that changed, food whole again, the profile's object not visible, a detail of the place from
the first frame not visible or gone, garbled letters, a person cut by the edge of the frame, a line off its seconds.
These are not «stop», they go to the user.
```

Behind these questions are paid takes: 1 — the wife in the car (two takes), an extra leg, extra children: a defect in
space never stopped a take until this question existed; cuts — a porch railing different on the two sides of a cut,
and reels of several shots; the opening line in question 3 — the project profile opens reels with a line; 2 — the
first takes of three different reels; 3 — a man mouthing along without a voice; 4 — the camera outside a moving truck;
5 — a bowl that melted, a stick in the hands. «Different» and «missing» in the three places are not «stop» but
«USER»: of 12 takes judges stopped for this, the user kept 6, all for a different main action whose meaning the
captions carried; and a reel the user did not understand (a «lawnmower» move read as just a dance) they see at once
anyway. The judge reads the captions like a feed viewer and like the scenario's viewer at creative-director: without
them a judge stopped 9 takes of 15, and the user kept 5 of those 9. The three seconds in question 2 are our threshold
from the user's decisions: a freeze of surprise of about three seconds and pauses of three seconds were accepted, while
takes where someone stood like a picture longer were reshot. Onto the list for the user, not into «stop», goes what
the user accepted takes with: in one, the wife and daughter hide behind a blanket for eight seconds while the father
walks to the sofa; in another, friends hold napkins to their faces for 17 seconds, a phone on a tripod stands on the
table, and the line came four seconds late — its place in the song's pause is checked by the edit. The AUTO line
measures the whole frame, so it also calls a calm scene on a phone that does not move near-still — the judge decides.

**A reel of several takes** (a singer on stage, a continuation, a cartoon): one take does not carry the whole story.
Instead of the «The viewer must understand» line give the judge the scenario's lines about this take and ask it
to compare only what its prompt orders: a line the prompt did not order goes on the list.
