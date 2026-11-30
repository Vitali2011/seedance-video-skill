# Photos of heroes, places and things on Seedream 5.0 Pro

**When:** a reel needs a picture that does not exist yet: the same person in two takes, the project's recurring
character, a place on both sides of a cut, a close-up object, a photo insert for the edit («a photo of the hero», «a
picture of the bar»). The main road of `SKILL.md` does not read this file; the order is the «Workflow» section below.
The goal is a picture for the Seedance input (a face, a place, a thing) that Seedance accepts and that does not look
glossy. The script is `scripts/photo.py` (`photo` below): lint, price, generation, spend in the same ledger as the
takes.

Why Seedream: Seedance 2.5 does not accept faces from other generators or photos of people, but it trusts its own
Seedream 5.0 pictures (section «Seedance trust»). The vendor's pages — `vendor.md`, «Where to read the vendor»; what is
known only about OpenRouter — there too, «Seedream 5.0 Pro through OpenRouter»; this file is how to apply them.

Labels: **official** — ByteDance / BytePlus / Volcengine / OpenRouter documentation; **GitHub** — collections and
skills; **practitioners** — blogs, YouTube, Reddit; **ours** — our files and takes; **assumption** — not checked
anywhere.

## Contents

- Seedance trust
- Prompt
- Template and examples
- Parameters
- Picture size — an open question
- Workflow
- Don't

## Seedance trust

| Rule | Why | Label |
|---|---|---|
| **A face — only text→image.** Any picture where a face is visible is made from text, without `--ref` (`photo add` refuses) | The vendor's trust list names «Seedream 5.0 lite/pro/flash 文生图 得到的含人脸图片»: pictures with a face made from text. Image→image is not on the list | official (faces page) |
| **The same person in another scene** is not a new picture with their face but Seedance: the face photo goes into the take as `--ref`, a picture of the place and the text give the scene. Need the clothes or a pose on stage — a picture **without a face** (a frame «from the neck down»). A whole new look is a new face photo from text, and that is already a different face. Do not give our face photo or an insert as the input of a place or a thing (`photo add` refuses): the result may carry that face — such a photo is made only as an insert | Seedream from a face picture is image→image, no trust; two photos from one description in text give two different people | official; our conclusion |
| **The file as it came**: do not crop, shrink, sharpen, add grain, re-save (an «Export» from a viewer app is a re-save too) or strip metadata. Copy only whole (`cp`) | «仅信任模型原始产物，二次剪辑…均不可使用» (only the model's original output is trusted; secondary edits are not usable); «压缩或转发文件易引发信任失效» (compressing or forwarding files easily breaks trust). Our Seedream files carry a C2PA signature, like Seedance takes; a re-save erases it | official; ours (6 files measured) |
| **30 days from generation.** Older — a new photo from text, and that one also goes to the user first | «近 30 天内…生成的含人脸原始产物» (original outputs with faces generated within the last 30 days), counted «从产物生成时间开始计算» (from the output's generation time) | official |
| **The same account and the same platform** | «仅信任同账号下的产物» (only outputs of the same account); «仅信任方舟平台的产物，不支持跨平台使用» (only outputs of the Ark platform, no cross-platform use). Through OpenRouter both models come from the provider Seed. That Seedream→Seedance trust holds through OpenRouter is **not verified**: the first take with such a face is the check. A refusal on the input is free (`prompting.md`, «Moderation refusals») | official; assumption |
| **Pictures without a face need no trust** — they may be shrunk and edited | «信任仅对命中人脸审核生效，对于不含人脸场景，模型产物不存在受信问题» (trust applies only to face moderation; for scenes without faces there is no trust issue) | official |
| **An insert for the edit** (`--kind insert`) — a frame the reel shows as it is, not through Seedance: a family photo on a card, a framed snapshot, a slow push-in on a photo. It may be image→image with a face (`--ref`) and 2K; never give it to Seedance as an input | Trust is only needed for a Seedance input; an insert goes into the edit (`video-edit`). Prompt rules 1–4, 6 and 7 are the same: an insert must also look shot on a phone; skin flaws and the tail are required by `photo lint` only for a face | our conclusion |
| **Real people — never**: no photo on the input, no name, no «looks like …», no recognisable celebrity | The vendor forbids real faces on the Seedance input; generating «a celebrity look» is the same, only hidden (`SKILL.md`, «Don't») | official |
| Trust is only for the input: moderation may still refuse the take's output with a trusted face | «输出依然有可能因命中方舟安全审核策略而失败» (the output may still fail the platform's safety review) | official |

A photo is recognised by the content of its file (sha256), not by its path: `photo run` records every saved photo in
the shared list `~/.claude/seedance-video/photos.jsonl`, so a copy and a moved folder are the same photo. `photo add`
and `photo run` refuse a place or a thing with our face or an insert on the input; `photo list` shows each photo's kind,
age and whether the file is untouched. `sv` does not check a face's age and integrity before a take: the vendor refuses
an untrusted face itself, for free.

## Prompt

The plastic look of our first photos of a singer came from our prompt, not the model: «Photorealistic», warm stage
light from the side, a blurred dark background, «sharp focus on the eyes». The model leans toward commercial photography
by default, and we pushed it further that way. Three looks made by the rules below came out noticeably more natural
(ours; the user's verdict). What a rule checks mechanically, `photo lint` says itself.

| # | Rule | Why | Label |
|---|---|---|---|
| 1 | **Start with the camera**: «A still frame from an ordinary phone video, recorded by a friend on an older iPhone …»; the phone's place as in the reel (`prompting.md`, «Frame and place») | The vendor advises writing «视频静帧画面» («a still frame from a video») for pictures meant for video; its examples name the device and its poor quality directly («黑白红外线摄像头…低画质有噪点» — a black-and-white infrared camera, low quality and noisy; «监控画质，低清» — CCTV quality, low resolution). Practitioners: «smartphone photo» sets the sensor, lens, focus and framing at once | official (the vendor's «Seedream for Seedance» practice); practitioners (Atlas Cloud blog) |
| 2 | **No quality or «look» words**: photorealistic, cinematic, 8K, ultra-detailed, masterpiece, HDR, bokeh, shallow depth of field, sharp focus, studio lighting, rim light, golden hour, 85mm f/1.8; and flawless, perfect skin, beautiful, handsome — even in a negation | «简洁精确的提示通常优于重复堆叠华丽复杂的词汇» (concise, precise prompts usually beat piles of ornate words); quality spam pulls toward a «generic render look»; in Seedance these words pull toward an AI picture even in a negation | official (Seedream prompt guide); practitioners; ours (`prompting.md`, «How the model reads text») |
| 3 | **One flat everyday light with a source**, stated positively: «Light: flat, even overcast daylight in the shade of the building, no other light», «a plain fluorescent ceiling light overhead». Not «soft light from the left», not «warm amber» | Without an explicit everyday light the model sets a soft side light — that is the «studio»; a mix of «phone + softbox» the model averages | ours; practitioners (Atlas Cloud; GitHub «available light only, no bounce, no fill») |
| 4 | **A sharp, ordinary background**: «The background is in focus too: …» and 2–3 ordinary things without lettering | Bokeh is the signature of a portrait lens; a phone has deep focus | ours |
| 5 | **Skin flaws as things**: large pores on the nose, broken capillaries on the cheeks, a scar in the eyebrow, dry lips, sweat on the forehead, a patchy beard, one eyelid slightly lower than the other | «Natural skin texture» comes out as an even pattern over the whole face (so it did in our first photo); concrete things give unevenness. Practitioners: «realism is imperfection»; faces «too symmetrical or too perfect» fall into the uncanny valley | practitioners (YouTube Zo8KaTs0l6k, 313k views; Krea blog; GitHub `realaman90/ai-film-skills`) |
| 6 | **Colour like a phone's**: «natural, slightly muted colours», «the white balance a little cool», «the exposure slightly too bright on his forehead»; no «sun-tanned», «warm amber», «golden hour» | Orange skin and a teal-orange palette were the main sign of «grading» in our first three photos | ours (saturation measured) |
| 7 | **Noise, not film**: «faint digital noise in the shadows». Film (Portra, 35mm) only if the whole reel is «on film» | Our first three photos had no noise in the shadows at all, while a phone's night frame always has it. Two media at once is a contradiction («避免前后矛盾» — avoid contradictions) | ours (measured); official |
| 8 | **A short tail at the end** of a face: «No makeup, no beauty filter, no skin smoothing», then «no text, no logos» | Seedream 5.0 has no separate negative field. Rules 3–5 still matter most: fighting plastic with negations alone is «Maybe a 15% improvement» (r/comfyui, about other models) | official (API fields); practitioners |
| 9 | **150–250 words** in ordinary sentences, the main things in the first sentences; the vendor's ceiling is 600 English words | «字数过多信息容易分散，模型可能因此忽略细节» (too many words scatter the information, and the model may ignore details) | official (image API) |
| 10 | **In English** | The vendor reads Chinese and English; there is no evidence that Chinese gives more realism; the details of an American scene are more exact in English | official; our conclusion |
| 11 | **A face as a separate head-and-shoulders frame**, in even neutral light outside the scene; the scene, its light and the clothes on stage come from Seedance by the place picture and the text | For an exact face the vendor asks for a separate close-up of the head («额外准备一张只包含角色头部的人脸特写图» — prepare an extra close-up with only the character's head); stage light on the reference face becomes the face's light in every take | official (Seedance 2.0 guide); our conclusion |
| 12 | **Do not spoil the reference itself**: «camcorder», heavy blur, «low quality» — not on a face picture. The take gives softness and compression | The face on the reference must read clearly, or the likeness suffers. One practitioner uses 1K and «a bad camera», but for a final frame, not a reference | our conclusion; practitioners (YouTube 2hJsvDSPWYM, 652k views) |
| 13 | **A place without people**, without objects that have their own picture, and without what the reel's text puts out of frame. **The scene's first frame** — with the people, in their places: that is the `face` kind, 9:16; where the phone stands — without a person («from the left side of the front walk»), and who is in frame — by a number: «Two people are in the picture, Gene and Lily» | `animate.md`, «Pictures on the input»; with «held … by someone standing on the walk» a third person appeared on the walk in 1 attempt of 2; the corrected text has not been shot — an assumption | ours |

Does the «soap» of the picture carry into the take? The look and texture carry: in a Seedance 2.5 example the place
picture is declared «写实彩色实拍质感基准» — the texture reference (official), and a realistic picture pulls a cartoon
toward realism (official, [2.0]). Sharpness in pixels hardly carries: at 480p a medium-shot face is 80–120 px, no pores
show with any reference; skin colour, shine, «retouched-ness» and features carry (our conclusion, an assumption — check
the skin in the first take against the photo).

A drawn or 3D hero: `--style plain` — only the vendor's limits are checked, rules 1–8 are not needed. Name the style in
words in the first sentence: the picture sets the take's style.

## Template and examples

The face template: the camera and where it shoots from → who (a label, an age as a number, who they are) → the frame
(head and shoulders, slightly off-centre, the face almost straight to the camera, looking just above the phone, eyes
open, lips closed, one calm expression) → the face by its flaws as things → hair, beard, eyes, «normal human eyes» →
clothes → «Light: …» → «The background is in focus too: …» → colour, noise, exposure → the tail. A calm expression: a
feeling on the reference becomes the hero's feeling in every take.

**Face** — 3:4, 1K; came out natural (ours; the user's verdict). The text is as it was generated, word for word except
the name; in a new face give the age by visible signs, without «going grey» (`prompting.md`, «People and faces»).

<!-- photo-lint: --kind face -->
```text
A still frame from an ordinary phone video, recorded by a friend on an older iPhone behind a county fairground stage in the late afternoon. Hank, a 46-year-old American country singer, stands close to the phone; his head and shoulders fill most of the frame, a little off-centre, his face turned almost straight to the camera, looking just above the phone, eyes open, lips closed, a tired, kind half-smile. A broad weathered face: large pores on his nose, a few broken red capillaries on his cheeks, smile lines at the eyes, deep lines across the forehead, a small bump on the bridge of his nose from an old break, a thin pale scar on his chin showing through the beard, slightly dry lips, his neck tanned to the collar line. Short dark-blond hair going grey, receding a little at the temples; a short full beard, brown and grey, greyer at the chin, no red tones; warm brown eyes; normal human eyes. A faded light-blue chambray work shirt, sleeves rolled, a plain white T-shirt under it, the collar a little frayed. Light: flat, even overcast daylight in the shade of the stage, no other light. The background is in focus too: unpainted plywood, a coiled orange extension cord on a hook and a folded metal chair. Unretouched skin, natural slightly muted colours, faint digital noise in the shadows, the exposure slightly too bright on his forehead. No hat, no cap, no makeup, no beauty filter, no skin smoothing, no text, no logos.
```

**The look on stage without a face** — from our research, with one change of the background by rule 4; **not shot**.
The clothes, the guitar and the stage are there, the face is not: no trust needed, the picture may be shrunk.

<!-- photo-lint: --kind thing -->
```text
A still frame from an ordinary phone video, filmed from the third row of a small outdoor amphitheater at dusk. A country singer stands on a low wooden stage, seen from the neck down to his knees: the top edge of the frame cuts just below his chin, so his face is out of the frame. He plays a worn sunburst acoustic guitar on a brown leather strap; the guitar body has scuffs and a pale worn patch under the strings, and the headstock has six tuning pegs, three on each side. A plain black microphone on a stand stands in front of him at chin height, its top at the upper edge of the frame. He wears a faded light-blue denim work shirt with the sleeves rolled to the elbows and a sweat mark down the chest, a plain gold wedding ring on his left hand, dark jeans with worn knees, and scuffed brown leather work boots. Light: two plain white spotlights from the front edge of the stage, a little too bright on the shirt. The background is in focus too: the wooden stage floor and a dark wooden back wall behind him. Natural slightly muted colours, faint digital noise in the dark areas, the framing slightly tilted. No text, no logos.
```

**Place** — written by these rules to replace a photo that looked like a 3D render («perfect perspective, even string
lights, the flag»); **not shot**.

<!-- photo-lint: --kind place -->
```text
A still frame from an ordinary phone video, recorded by a fan on an older iPhone from the fifth row of a small outdoor amphitheater in rural Tennessee at dusk, before the show. An empty low wooden stage: scuffed grey-brown planks, one plain black microphone on a stand a little left of centre, a black floor monitor wedge with a strip of silver tape on it, a coiled black cable. Behind the stage, a plain dark wooden back wall and two bare metal light stands. In front of the stage, the backs of three rows of empty wooden benches, the paint worn off the seat edges, a paper cup left on one bench. Light: two plain white work lights at the stage edge and the last flat grey daylight, nothing coloured. Everything is in focus, the back wall too. Natural slightly muted colours, the white balance a little cool, faint digital noise in the dark corners, the framing slightly tilted. No people, no text, no logos, no flags.
```

## Parameters

| Parameter | What to set | Why | Label |
|---|---|---|---|
| Model | `bytedance-seed/seedream-5-0-pro` | Seedance trusts 5.0 lite/pro/flash, not 4.5. Lite gives at least 2K, and practitioners find it worse on people | official; practitioners (r/singularity) |
| `resolution` | **1K** for everything; a face only 1K (the script does not allow more). 2K only without a face, if it will be shrunk later | Through OpenRouter 1K is 921,600 px, Seedream's lower bound («[1280x720（921600）…]») and exactly a 720p frame; 2K costs twice as much and does not cure plastic. The catalogue now also lists 1.5K (`vendor.md`, «Seedream 5.0 Pro through OpenRouter»); not tried | official (image API, OpenRouter catalogue); ours (measured) |
| `aspect_ratio` | a face 3:4, a place and a thing as the reel, 9:16 | The vendor: the picture's format should not differ much from the video's — cropping and distortion (about the first frame; not strict for references) | official (the vendor's «Seedream for Seedance» practice) |
| `input_references` | none for a face; for a thing, a photo of the user's real object is allowed. Do not set it without need: for an insert a photo from text is more reliable, and a snapshot goes on top at the edit (`video-edit`) | Face trust is text→image only. Requests with a picture on the input dropped without an answer through OpenRouter in 6 of 7 cases, while 13 of 13 from text came through. Every drop holds the reserve until the user checks Activity; a blind retry is a second charge | official; ours (measured), cause unknown |
| `seed` | not set | Seedream 5.0's API has no such field, OpenRouter does not guarantee a repeat; the same picture will not come again — keep a good one | official |
| negative | no field | Negations as a short tail in the text (rule 8) | official |
| File format | JPEG ≈ q75, as it came | The script sends no format field; the vendor can do PNG; a re-save removes trust | ours (measured); official |
| Sizes | 1K: 3:4 → 832×1110, 9:16 → 720×1280 | Through OpenRouter smaller than in the vendor's 1K table (864×1152, 800×1424) | ours (measured); official (image API) |
| Prompt enhancer | not controllable | At the vendor it rewrites the prompt by default (`standard`), OpenRouter does not pass the field; whether it «beautifies» the face the documentation does not say | official; assumption |
| Price | `photo price` — from the OpenRouter catalogue on the day of the request; 2K costs twice 1K, a picture on the input costs extra | The script reads the prices from the catalogue | official (OpenRouter catalogue) |

## Picture size — an open question

`animate.md`, «Pictures on the input»: a picture no larger than the output resolution, otherwise a «fingerprint»
pattern on dense textures (official). For Seedream photos that cannot be met: it does not give less than 720×1280, and a
face must not be shrunk — the trust would be lost. A picture without a face may be shrunk (official, «Seedance trust»).
What to do with place pictures is the user's decision. Do not shrink a picture on your own: ask the user and offer the
recommended option — the face at 1K as it came, a place without people shrunk to the take's frame (480×854). In the
first take with a face photo, look at the beard and hair: is there a pattern?

## Workflow

1. **What the reel needs.** From the story — which pictures go on the input and the role of each (`animate.md`,
   «Pictures on the input»): the face of each hero who must match across two takes or the project's recurring
   character; the place, if it is on both sides of a cut or in two takes; the first frame of the whole scene with the
   people in their places — for any take with people or with a detail of the place the story needs (the scenario's
   «First frame» row, `prompting.md`, «Frame and place»); a thing, if it is in close-up and must stay the same; an
   insert, if the edit shows a photo as it is (`--kind insert`, it does not go to Seedance). A ready photo younger than
   30 days — take it (`photo list`). The user sees the first frame before the take and approves the layout by it: who
   stands where, whether everyone is inside the 9:16 frame, whether the hero's face is visible; people stand wrong — a
   new photo, not a new sentence in the take's prompt.
2. **The prompt** — the template and the nearest example above. Write it to a file.
   ```bash
   photo lint face.txt --kind face
   photo add hank-face face.txt --kind face --about "<who, why the reel needs it>"   [--aspect 3:4]
   photo price hank-face --attempts 2
   ```
   A cold read, as for a take (`SKILL.md`, step 4), shorter: a fresh subagent gets only the text and answers — which
   phrases argue (light, place, frame); how old the person will come out; what of the named things will come out glossy;
   what will be beyond the edge of the frame.
3. **Permission — by the project profile's spending rule**, as for a take (`SKILL.md`, step 5): a pool, if the profile
   names one for photos; otherwise a yes with the amount — what we make, why, the price, how many attempts, what counts
   as good. Photos are usually asked for in a batch: a face, a place, a thing — one sum. Record it: `sv approve <name>
   <usd> --takes <N> --note "…"`, where N is how many `photo run` calls this yes covers, attempts for defects included.
4. **Generation** — paid, main session only: `photo run <name> --approval <approval name>`. Usually under a minute; the
   file lands in `<takes folder>/photos/<name>/<n>.jpg`. The script closes a vendor refusal itself, 0 USD. A dropped
   connection or an answer without a picture and without a price — do not run again (the script will not let you): the
   reserve holds, and the script says how to close the attempt by openrouter.ai/activity (`photo checked`). Tell the
   user the attempt may have been charged.
5. **Show the user at once.** Each photo the same minute, with one line: what it is (whose face, which place, for which
   reel) and what is not checked yet (whether Seedance accepted the face; whether it matches the prompt). Do not collect
   a batch: the user may reject the look by the first frame, and the other spends are not needed.
6. **Check against the prompt** before the first take: every key detail, positions by numbers (`animate.md`, «Pictures
   on the input»). A face: age, flaws, no gloss, no orange skin, no bokeh. A defect — a new attempt within the yes and
   after the user's word, as for a take; the scene's first frame the author checks themselves and reshoots within the
   yes without asking (creative-director, step 2).
7. **Into the take** — `sv add-job … --ref <folder>/photos/<name>/<n>.jpg`, the path to the file in the `photos/`
   folder, not to a copy; the scene's first frame — `--first-frame` and the phrase «Use Image 1 as the first frame.»
   (`SKILL.md`, step 3). In the take's text a picture has one role: «Image 1 is Hank's face: take only his face, hair
   and beard from it» (template — `prompting.md`). The first take with a new face is the trust check: a refusal on the
   input is free.

## Don't

| Don't | Why | Label |
|---|---|---|
| Image→image from a face (`input_references` with a face) for Seedance | Only «文生图» (text→image) is on the trust list | official |
| Edit a file with a face: sharpening, grain, upscaling, cropping, re-saving, compression | The trust is lost | official |
| 2K «for sharpness» on a face for a 480p take | A pattern on a picture larger than the frame; double price; does not cure plastic | official; our conclusion |
| Mix two media or two light schemes: «iPhone + Portra + 85 mm», «phone + softbox» | A contradiction, the model averages two physics («避免前后矛盾») | official; practitioners |
| Seedream 4.5 «for the skin» | Seedance does not trust it | official |
| Weights «(word:1.3)» | Seedream 4.0+ does not understand them (per a skill author); the vendor says nothing about weights | GitHub |
| Rely on `seed` | The vendor has no such field; OpenRouter accepts it but does not guarantee a repeat | official |
| A batch of photos without showing them | The user rejects a look by the first frame; rule 5 of the workflow | ours |
