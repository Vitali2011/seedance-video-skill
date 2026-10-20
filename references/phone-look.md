# The "shot on a phone" look (`--style phone`)

The clip should look like a video a relative filmed — UGC, not an "AI picture" and not cinema. Every line below comes
from a paid take that went wrong without it. `sv lint --style phone` checks the lines marked ✓.

## What to write

| Phrase | What happened without it |
|---|---|
| ✓ "ordinary phone video recorded on an older phone" | A clean "AI picture" |
| "the exposure is slightly too bright on the ceiling light", "the white balance stays slightly too cool" | Perfect exposure looks staged (white balance: a research tip, not tested by a take) |
| "The ceiling light is on: flat overhead light only, face evenly lit from above", plus what fills the whole background ("Behind her are the fridge and plain cabinets") | "no window light" alone is not enough: the model puts in a bright window and soft side light — a "filmic" frame. Do not write "the blinds are closed": it names a window that should not be there (`prompting.md`, "Say what is there first"). Rule from the vendor's "Use positive descriptions whenever possible"; our counts were too small to prove it (assumption) |
| ✓ "deep focus … the background behind her stays sharp" | A blurred background in close-up — cinema |
| "takes a few ordinary uneven steps … stops about one metre away; the framing bobs slightly with each step" | "One smooth movement" — a gimbal glide; without a stop point — a push-in to a full-frame face |
| ✓ "unretouched skin: visible pores, uneven tone, fine lines" | Glossy skin |
| ✓ "normal human eyes, no glowing eyes" | Strong emotion makes glowing eyes (acknowledged by the vendor, U1) |
| ✓ "never looks into the lens" | Looks into the lens as if talking to the viewer |
| "whole face visible from the first frame, only the top of her hair cut off" | For the first 0.7–1.5 s the face is cut above the nose |
| "a little off-centre", "from the waist up" | Centred and symmetrical — a "staged" room |
| "facing the camera almost straight on" | The hero in profile, face barely visible |
| A "slightly cluttered" room with 3–5 ordinary things without text | "Lived-in" is set-designer language (assumption) |
| "from the very first frame he is already moving … never freezes" | With "The recording starts a beat early" the person stands like a picture for 0–3 s, not blinking |
| "The ceiling light is on from the first frame to the last … the brightness and colour never change" | With a candle, the model started in half-dark and "switched on" the light — reads as a cut |

## What not to write

| Don't | Why |
|---|---|
| ✓ "handheld" | Pulls big head and camera swings |
| ✓ "smoothly", "gimbal", "steadicam", "dolly", "tracking shot", "drone" | A smooth glide is a stabiliser, not a phone |
| ✓ "cinematic", "photorealistic", "4K", "HDR", "bokeh", "masterpiece" — even in a negation | Quality words pull the look toward "AI" |
| ✓ "camera shake", "shaky" | Comes out far too shaky to watch |
| "redness around the eyes", "red nose" | A tear-stained face from the first second |
| "squints" | Played as a painful grimace |
| "a small fading smile" | Never comes out; start the last segment with a laugh and smile cues ("corners of her mouth lift, eyes crinkle") |
| Hands "on the face" at the end with no follow-up | A hand on the face in the last second; write "then lowers her hands and keeps smiling, whole face visible" |
| Newspaper, magazine, crossword, calendar, picture book, box with a logo | The model draws letters on them |
| Appliances with the front panel toward the camera | Scribbled logos even with "plain unbranded" |
| Recognisable items (record player, brands, characters) | Refused as "may be related to copyright restrictions" ($0) |
| A speaker with no size or shape | A tall speaker resembling a famous model. Write "small palm-sized … plain unbranded matte … smooth plastic with no fabric mesh" |
| Tears in close-up | Generated tears look staged; restrained works: hand at the mouth, head down, an exhale, a smile |

## The key object and the gaze

Put the object the hero reacts to (a speaker, a cake, another person's phone) between the hero and the camera, in a
lower corner of the frame: straight in front of the camera the hero looks almost into the lens; to the side the whole
clip is in profile; far and low the hero drifts out of frame. A look at the filmer — "just above the phone, not into
the lens".
