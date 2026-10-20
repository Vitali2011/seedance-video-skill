# Motion: what Seedance 2.5 renders and what it turns into stillness

A story that rests on motion breaks not in the wording of the prompt but in **which** motion it asks for. The author
and text checks see the intent; the model draws its own thing. Read this file **before the storyboard** and before the
prompt. Labels: **observed** — seen in paid takes; **vendor** — official docs; **estimate** — our inference.

## The main rule — the model renders a change of pose, not a rhythm

In each time segment the model brings a person into one new **state** and holds it: seated → standing, arms down →
arms overhead, by the sofa → by the camera. A small move repeated in tempo ("nods on every beat", "two jerks every
second", "steps left and right in time") is not performed: the person stands or sits almost still (observed, three takes
in a row). So:

- **The peak and every step of the story is a whole-body change of pose**, readable on a phone without sound: stands
  up, walks to the camera, arms overhead, jumps, sits down, turns away. The model does it fast, in 0.3–0.7 s, on its
  second (±1 s).
- **Rhythm only as a big gesture that reads without the beat**: arms waving overhead, jumping in place. The model plays
  it as "dancing", not on the beat; the beat comes from the edit (lay the music so the pose change lands 0.5–1 s after
  the cue).
- **A segment where "nothing changes" gets scrolled past.** A step the model will not render leaves seconds of
  stillness, so a small step between two big ones is not a "transition" — it is a hole in the clip.

The vendor's 2.0 advice to use slow, small movements (U5, `vendor-volcengine.md`) is about keeping limbs from breaking,
not about small motion being visible. Small rhythmic motion simply disappears.

## Motion log

| Motion (as written) | What came out |
|---|---|
| Sits upright, palms on knees, "goes still, like a statue" | Holds the stillness as long as asked (3 of 3) |
| Gets up from the sofa in one move, arms forward | Rises in 0.3–0.7 s exactly on the asked second; the frame at the moment of rising is smeared ("like a jump") (3 of 3) |
| Walks to the camera, 2–3 big steps, stops | Performed: the figure grows in frame. Three steps over 8 s read as "stands in a pose, the camera pushes in, boring" — fit the steps into 2–3 s |
| Arms overhead, jumps, waves | Performed, big; viewers call it "waving", sometimes "dancing" |
| Arms drop, "a free human dance" (knees, shoulders, hips) | A half-squat and swaying — limp, "shifting from foot to foot" |
| A hand enters from the side and presses a button on a speaker | Performed on its seconds; with the phone 3–4.5 m from the hero the hand is tiny and easy to miss |
| Head nods while seated on every beat / "two jerks every second" | **Not performed** — sits still (2 of 2) |
| Steps left and right in place in time, arms forward | **Barely performed** — stands, swaying slightly (2 of 2) |
| Head tilts slightly toward the speaker | Not visible — just sits |
| Dance by the dishwasher on a line of the song (adult, big arm moves) | Performed, on its second |
| Two people jump on a sofa waving arms overhead; one points at the other with both hands; the other puts palms to chest; both jump down and sit on the rug; a third character in the window: arms up, jump, ducks below the sill and pops up again | All performed on their seconds (±0.5 s). The landing was smeared; the empty window got a dark "frost" oval that reads as a glitch, and a half-transparent figure appeared for a moment |
| "Slowly raises a hand to the face over two seconds" | A jerk in 0.5 s (`prompting.md`, §2) |
| A short end-of-shot action: "eyes go wide", "plops down" (cartoon) | Done in ~1 s, the rest of the shot (~3 s) is a frozen frame; the automatic check flags it as near-still |
| Same, but the shot ends on an action that lasts ("rocking and giggling", "keeps looking") | Moves until the last frame |
| An 8-week-old puppy in a bulky costume, eyes close, "whole body tips over sideways … flops onto his side", then sleeps and breathes (4 s, 480p, phone 40 cm above the floor) | Performed: eyes close 0–1.7 s, tips over in 0.3 s exactly at 2 s, sleeps to the end without a freeze. Falling "toward the right edge" put him half out of frame — say he stays fully in frame |

Not tested (treat as "untested", first time is a pilot): stamping a foot, drumming fingers on a table, tail, ear and
muzzle motion of an animal, a nod standing in close-up, a finger snap. By the rule above — likely stillness (estimate).
If the idea rests on one of them, the pilot rule is in `SKILL.md`, "Money": a 4-s pilot of only that step, and only if
the idea dies without it; otherwise rewrite the step as a change of pose.

## Framing for motion

| What | How to frame |
|---|---|
| A person sits, then stands | Phone ~3 m from the sofa, "framed in full … with space above his head": the standing head stays in frame |
| Stands, walks to the camera, then arms up | Phone ~4.5 m from the sofa, 2–3 steps, stop ~3 m from the camera: whole body in frame, raised fingertips touch the top edge |
| An object a second person's hand touches | Put it closer to the camera than the hero, in the middle third of the frame; a far table at the edge gives a hand nobody notices |

## How to use

1. Write the story in steps; each step is one whole-body change of pose from the log ("performed" rows). A step not in
   the log — rewrite it as a change of pose, or mark it "untested" and decide by `SKILL.md`, "Money".
2. `sv lint` warns about rhythm and small-motion words in segments — one list, `RHYTHM` in `scripts/sv.py`. The warning
   is a reason to rewrite the step, not to add "big". The list is not complete: read the steps against the log.
3. After a take with a motion that is not in the log, add a row here: how it was written, what came out.
4. `sv sheet` first prints "AUTO near-still" — seconds where the picture barely changes, two or more in a row. It catches
   a freeze after a finished action and a lost rhythmic beat; a scene without people may be near-still by design — the
   check warns, the eye decides.
