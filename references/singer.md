# A singer sings your song

**When:** a person in frame sings your song with their lips: the song goes in as Audio 1 (`--audio-file`). The main
road of `SKILL.md` does not read this file.

**The road** — steps 1–8 of `SKILL.md` with these differences:
- **Step 1.** The scenario's «First frame» row says «none» here, even with people in frame: the song goes on the input,
  and there is no first frame with it (`sv add-job` refuses); a face and a place as references hold the layout
  (`animate.md`).
- **Step 2.** Rules — the table below; «Time and changes» and «People and faces» — sections of `prompting.md`.
- **Step 3.** `--audio-file window.mp3 --audio-url https://…`; the take's sound turns on by itself. Publishing the file
  at a link is the user's step or needs their yes (`SKILL.md`, «Money»).
- **Step 7.** The same judge (`review.md`, «Take judge»), but the third question is reversed here: the singer's lips
  sing the whole time the words sound, and the others stay silent. Fitting the lips to our recording is `video-edit`'s
  job.

The song goes in as **Audio 1**, and our recording plays in the reel. The model re-sings the track and the lips follow
its voice, so: shoot it so that it sings our words the whole time, then fit the picture to our recording.

| Step | How | Why |
|---|---|---|
| Window | 2–30 s, whole lines; the take's length = the window's length | Sound on the input is up to 30 s |
| Voice only | The vocal stem of the window, mp3 (the command is in `${CLAUDE_SKILL_DIR}/../video-edit/references/singer-sync.md`, step 1) | With a voice and no music the model sings the whole window |
| Link | `--audio-file window.mp3 --audio-url https://…`; the script checks the rest | The file leaves your machine — `SKILL.md`, «Money» |
| Text | «Audio references Audio 1 throughout. Audio 1 is the lead singer's voice. The lead singer lip-syncs while singing Audio 1: he sings exactly these words of Audio 1, nothing added and nothing skipped: "…"» and «from the first frame to the last frame the lead singer keeps singing …; his jaw opens wide on the long vowels» (example below) | Without the words in the text the model falls silent; `lint` checks |
| No music negations | Neither «no music» nor «silent» — `lint` refuses | The lips follow the model's voice: a negation gives a closed mouth |
| While words sound — only singing | A smile, a glance, a turn — in the pauses or not at all. Singing is the stage's change (`prompting.md`, «Time and changes») | An action in the middle of a line closes the mouth |
| The others are silent and play | A closed mouth together with a job to the end: «the drummer keeps playing from the first frame to the last, both sticks rising above his shoulders, his mouth closed; he does not sing» (`prompting.md`, «Time and changes»); not needed — out of frame; listeners — a separate take | The biggest face picks up the song (in the vendor's example everyone sings — we deviate on purpose); a lone «plays with his mouth closed» left a band standing like a picture |
| Frame | The face large, waist up; the camera at chest height; the microphone «at chin height, just below his lips, so his mouth stays fully visible» | «The whole stage in frame» outweighs the shot size |
| Fitting | The `video-edit` skill, `${CLAUDE_SKILL_DIR}/../video-edit/references/singer-sync.md` (not installed: https://github.com/Vitali2011/video-edit-skill); the goal is a lag of 0…−42 ms | Sound ahead of the lips is noticeable from 45 ms (ITU-R BT.1359) |
| Not fixable | The mouth is closed while the song sings; the lips stand still on a long vowel | Reshoot or take another window of the song |

## Example: a singer sings your song

By the canon; based on a take that, with these lines about Audio 1 and the song's words, sang both lines through. There
is no neighbour in frame, and the bass player plays large to the last frame — those lines were not in the shot take.

`sv add-job singer prompt.txt --duration 10 --people 2 --shots 1 --audio --style plain --aspect 9:16 --rare singer --audio-file window.mp3 --audio-url https://… --object flag --about "…"`

<!-- lint: --duration 10 --people 2 --shots 1 --audio --audio-file window.mp3 --style plain --object flag --rare singer -->
```text
Audio references Audio 1 throughout. Audio 1 is the lead singer's voice. The lead singer lip-syncs while singing Audio 1: he sings exactly these words of Audio 1, nothing added and nothing skipped: "I always order a Roy Rogers, and your hand is first in line."
A bar-band singer sings into the microphone on the small stage of a neighbourhood bar and grill on a Friday evening, filmed by a guest at a table near the stage; an ordinary phone video, one continuous take.
The lead singer: a man in his late thirties with a short dark beard, a plain dark-grey button-up shirt with the sleeves rolled up and a light natural-wood acoustic guitar with a plain headstock. The bass player: a man in his forties in a plain black T-shirt, holding a dark bass guitar, a step behind the singer at the right edge of the frame.
Scene: a small low stage in the corner with a worn red rug, a red brick wall and warm bare bulbs hanging on cords above. The lead singer stands at one plain black microphone on a stand set at chin height, just below his lips, so his mouth stays fully visible above it. At the bottom left corner of the frame, close to the camera and soft, a tall glass of cola with ice on the camera's own table. A small American flag hangs flat on the red brick wall behind the band, above the singer's head, in frame from the first frame to the last.
Framing: about three metres from the stage, the lead singer from the waist up, a little right of centre, his face toward the camera and visible from the first frame; his eyes go to the crowd at the tables just above the phone, never into the lens.
0-10 seconds: from the first frame to the last frame the lead singer keeps singing into the microphone toward the camera's table: his jaw opens wide on the long vowels and on "line", his lips round on "always" and "Roy Rogers", and in the short pause between the two lines he takes a breath through an open mouth; he strums the guitar the whole time. The bass player keeps playing from the first frame to the last, leaning in over the bass and straightening up again, the neck of the bass lifting high, his mouth closed; he does not sing.
Camera: held by hand at the lead singer's chest height, steady with a slight natural sway; it never zooms and never cuts.
Look: ordinary phone video in a warm, dim bar: warm amber light, slightly soft image, faint digital noise, mild compression; unretouched skin with visible pores; normal human eyes.
The stage, the light and the men's faces and clothes stay the same throughout. Each person appears once, never duplicated or split; whoever is not acting answers with eyes and face. No subtitles.
```
