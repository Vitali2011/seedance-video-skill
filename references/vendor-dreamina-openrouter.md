# Seedance 2.5: vendor facts from ByteDance Seed, Dreamina and OpenRouter

Sources: ByteDance Seed pages, official Dreamina (CapCut) guides, OpenRouter catalog `/api/v1/videos/models`, the model
page, its `llms.txt`, the Video API guide and the OpenAPI schema. Volcengine/BytePlus docs are covered in a separate file.
Quotes are verbatim and short. All pages checked 2026-10-12 unless another date is given.

**Summary.** On OpenRouter, `bytedance/seedance-2.5` is served by one provider, Seed (BytePlus,
`ark.ap-southeast.bytepluses.com`): 480p and 720p, 4-30 s, six aspect ratios, first and last frame, image references,
audio on/off, seed. Video and audio references and editing a previous job appear only in OpenRouter's generic OpenAPI
schema, not on the model page or guide, so for 2.5 they are **not confirmed**. Exception: extending a previous clip
passed as `video_url` works (see 3.4). No 1080p or 4K for 2.5 on OpenRouter (2.0 has them). ByteDance has published no
tech report or benchmarks for 2.5; 2.0 has only an internal SeedVideoBench-2.0 shown as radar charts without numbers.

---

## 1. ByteDance Seed (seed.bytedance.com)

The 2.5 page is short: three claims and a gallery of examples with prompts. The page data has an empty tech report field
(`full_tech_report_src: ""`) and an empty "Model Performance" block (`seedancePerformance: []`). There is no separate
Seed blog post for 2.5. "Get API" links to BytePlus (`ai.byteplus.com/en/activity/seedance2-5`), "Try now" to Dreamina.

### 1.1. Seedance 2.5 capabilities

Source: https://seed.bytedance.com/en/seedance2_5

| Capability | Quote / fact |
|---|---|
| Model class | "a next-generation audio-video joint generation model, built for 30-second storytelling" |
| Duration and extension | "Create videos up to 30 seconds in a single generation, with the option to extend twice" |
| Reference video | "capturing the intention, framing, and cinematic language to go beyond motion transfer" |
| Audio and visual editing | "responds to a wider range of audio and visual editing requests" |
| Pro modes | "white-model control and green-screen editing, combined with professional camera movement and performance blocking" |
| Number of references | Not documented on Seed (Dreamina says 50, see 2.7) |
| Resolutions | Not stated in text; hero video is 3840x2160, examples 1280x720 (from page data) |
| Speech languages, lip-sync | Not documented; examples include French dialogue and a Chinese line |
| Benchmarks, tech report | Not published (empty fields) |

### 1.2. How Seed writes prompts in its 2.5 examples (syntax, not rules)

Seed gives no prompt rules, but the gallery shows the vendor's own style. Multi-shot is plain text, no special syntax.
Source: https://seed.bytedance.com/en/seedance2_5

| Pattern | Example quote |
|---|---|
| Mode tag at the start | "[Reference to Video]", "[Video Edit]", "[Sound Edit]", "[Video Extension]", "[Reference Generation]" |
| Cuts with "Cut" | "Cut to a medium shot." / "Cut outside: he locks the door and walks away." |
| Character lines | "Barber: "How does that look?" Old man: "Just right. Same as always."" |
| Language stated explicitly | "Dialogue in French: Pharmacist: "Quel âge ?" Mother: "Deux ans."" |
| Singing to own track, several people | "Audio references @Audio 1 throughout. All subjects lip-sync while singing." |
| Asset tags | "@Image 1", "@Video 1", "@Audio 1", "@Clay Render 1" |
| Extension | "Continue from the previous clip. The characters, kitchen space, clothing, and prop positions must remain consistent" |
| Sound edit | "Remove the background music from this video and add narration that fits the visuals." |
| Ambient only | "Keep only the natural seaside ambient sound, emphasizing pauses and eye contact." |
| Shot sizes on a timer | "The video cuts every 2 seconds … extreme wide shot, wide shot, medium shot, medium close-up, close-up, extreme close-up." |
| One take | "one continuous take, smooth camera movement" |
| Storyboard as image | "Image 1 is a nine-panel storyboard reference, used for the overall shot structure, shot sizes, and camera movement rhythm." |

Gallery durations: 10, 11, 12, 14, 15, 20, 25, 30 s; duration is written in the prompt.

### 1.3. Seedance 2.0, the base of 2.5 (official Seed post, 2026-02-12)

Source: https://seed.bytedance.com/en/blog/official-launch-of-seedance-2-0

| Capability | Quote |
|---|---|
| 2.0 inputs | "up to 9 images, 3 video clips, 3 audio clips, plus natural language instructions" |
| Duration, multi-shot | "supports 15-second high-quality multi-shot audio-video output and features dual-channel audio" |
| Audio tracks | "multi-track parallel output for background music, ambient sound effects, and character voiceovers" |
| Camera planning | "prompt-driven camera planning, allowing it to automatically plan camera language" |
| Edit and extend | "targeted modifications to specified clips, characters, actions, and storylines" |
| Singing, dialects | "instruction response accuracy for Chinese dialects, traditional opera, and singing scenarios has markedly improved" |
| Known weakness (vendor) | "still needs to address issues like occasional audio distortion" |
| Reference weaknesses | "room for optimization regarding multi-subject consistency, text rendering accuracy, and complex editing effects" |
| Real faces | "identity verification or prior legal authorization is required" (in practice, photos of real people are rejected) |
| 2.0 benchmark | "results of Seedance 2.0 in internal benchmarks using SeedVideoBench-2.0", radar charts only (https://seed.bytedance.com/en/seedance2_0) |

2.0 examples use the same syntax: "Shot 1: … Shot 2: …", "Cut to close-up", "Single continuous cinematic shot, no music",
"Background music: …", "Audio: …".

Third-party, unofficial: TechNode (2026-07-31) reports a 2.5 limit of "30 images, 10 videos and 10 audio clips" (50 total);
not on the Seed site. https://technode.com/2026/07/31/bytedance-launches-seedance-2-5-video-generation-model/

---

## 2. Dreamina (CapCut) official guides

Dreamina calls itself the official Seedance platform. Numbers below describe the Dreamina app; the 180 s mode,
Multiframes, Upscale, Interpolation and Generate soundtrack are Dreamina tools, not API parameters.
Main source unless noted: https://dreamina.capcut.com/seedance/seedance-2-5-prompt

### 2.1. Prompt formula and template

| Rule | Quote |
|---|---|
| Order of parts | "format → subject → action → environment → camera → look → timing → audio and constraints" |
| Key facts first | "Put the non-negotiable facts first, then describe motion and timing, and finish with audio and constraints." |
| Template | "[Duration, aspect ratio, shot structure]. Use [@reference] as the consistent [character/product/location]. … Audio: [dialogue/ambience/SFX/music]. Preserve [...]. Avoid [...]." |
| Observable actions | ""She turns toward the window and pauses" gives the model something to stage" |
| Prompt length | "Use the shortest prompt that fully specifies the production." |

### 2.2. Camera vocabulary

Dreamina has no formal complete list of camera moves; these are all terms the guides use.

| Rule | Quote |
|---|---|
| Size + move | "name both the shot size—CU, MCU, WS—and the move, like push-in, dolly left, or handheld drift" |
| One move per shot | "Give every shot one camera behavior and every sequence one dominant visual rule." |
| Camera before style | "Put shot size and camera move before lighting and mood; use one move per shot" |
| Transitions | "ask for match cuts or whip pans inside the prompt rather than hoping the model stumbles into them" |
| Other terms | "push-in, tracking, orbit, handheld"; "slow clockwise orbit"; "tripod lock"; "rack focus"; "FPV-style orbit"; "dolly with a slow push-in"; "low-angle orbit shot" (also https://dreamina.capcut.com/seedance/seedance-2-5-vs-seedance-2-0, https://dreamina.capcut.com/seedance/how-to-use-seedance-2-5) |
| Camera negatives | "no cuts, no zoom, no orbit, or no handheld shake—use only the restrictions your shot actually needs" |
| Contradictions | "should not request a locked tripod and aggressive handheld motion, a single continuous take and five cuts" |

### 2.3. Multi-shot, continuity, location

No special cut syntax: shots are written with timecodes inside one prompt. Rows marked * checked 2026-10-15.

| Rule | Quote |
|---|---|
| Beat timecodes | "00–06s setup; 06–18s demonstration; 18–26s payoff; 26–30s hero frame" |
| State shot count | "State single take or exact shot count, then assign time ranges to every beat" |
| Beat length | "6–8 seconds per beat is usually a solid default, with 3–4 seconds saved for the resolution" |
| Cut example | "24–30s: close-up as she hears footsteps behind her and looks off-screen; cut to black on the sound cue" |
| Multiframes (Dreamina tool) | "up to 10 reference frames … each frame's duration from 0 to 8 seconds" (https://dreamina.capcut.com/seedance/seedance-2-5-vs-seedance-2-0) |
| First and last frame | "Start/end frames: give the model both so the full 30 seconds doesn't wander off compositionally." |
| Continuity on the page* | "Rehearse continuity on the page: repeat wardrobe, props, and time of day at each beat so the model drifts less." |
| What to keep across shots* | "For continuity: keep the same face, age, hairstyle, wardrobe, product geometry, and lighting direction across every shot." |
| Seam check* | "Continuity checklist: verify prop placement, wardrobe notes, and light direction before you increase fidelity." |
| Location as an image* | "Location logic: upload stills that show practical light sources so shadows and reflections stay believable."; template "Use [@reference] as the consistent [character/product/location]" |
| Storyboard* | "Storyboard parity: attach beat-by-beat frames and mirror them in the prompt" |

### 2.4. Characters and multiple leads

| Rule | Quote |
|---|---|
| References per lead | "attach two or three portrait stills for each lead and tag them in the prompt (@Image1, @Image2)" |
| Repeat traits | "repeat wardrobe, props, and time of day at each beat so the model drifts less" |
| One primary reference | "Name one primary reference, list fixed traits, and repeat those traits at each major beat" |
| Eyelines, blocking | "call out what each character is looking at and how they're blocked" |
| Bind asset to beat | "Use the @ reference tagging system to bind assets to exact beats (e.g., @Image1 close‑up, @Image2 wide)" |
| Complex scenes via R2V | "Use green screen film or white model references for more precise control of character movement, spatial location, and interactions" (https://dreamina.capcut.com/seedance/seedance-2-5) |
| People per frame | Not documented (a Seed example has 12 models; a Dreamina example uses @Images 6-18 for orchestra, choir, hall) |

### 2.5. Dialogue, lip-sync, languages

| Rule | Quote |
|---|---|
| Line inside a beat | "creator looks into camera and says, "My desk used to look like this by noon,"" |
| Dialogue anchors | "Dialogue anchors: add scratch audio or text timing cues" |
| Languages | "Chinese, English, Spanish, Indonesian, Malay, Thai, Arabic, Portuguese, Vietnamese, Japanese, and Korean" (https://dreamina.capcut.com/seedance/seedance-2-5) |
| No stray subtitles or music | "removes random subtitles and unwanted BGM" (same page) |
| Singing with lip-sync | "All subjects lip-sync while singing." (R2V example with @Audio 1, same page) |
| Line length, number of speakers | Not documented |

Languages are listed for "native-language creation"; lip-sync per language is not stated explicitly.

### 2.6. Audio

| Rule | Quote |
|---|---|
| Audio line at the end | "Audio: rain, distant rail noise, suitcase latch, one sharp footstep." |
| Sound to timecode | "Attach each sound cue to an action or timecode and define whether music rises, holds, or resolves" |
| State audio behavior | "no background music, no dialogue, or ambience only" |
| Audio references | "Audio references (voice, music, SFX)" (https://dreamina.capcut.com/seedance/seedance-2-5-vs-seedance-2-0) |
| In-app sync | "enable audio sync for full audiovisual output" |
| Audio editing | "better localized video and audio editing" (vs page) |

### 2.7. Duration, formats, resolution, price in Dreamina

| Fact | Quote |
|---|---|
| Length | "up to 30 seconds in standard mode or extend them to 180 seconds with the beta long-video mode" (https://dreamina.capcut.com/seedance/seedance-2-5) |
| Long mode range | "extended generation mode up to 180 seconds (5s–180s range)" (https://dreamina.capcut.com/seedance/how-to-use-seedance-2-5) |
| App aspect ratios | "aspect ratio (9:16, 16:9, 1:1)" |
| 4K | "native 4K" (vs page), but the steps say "Upscale to push clarity toward 4K" |
| Frame rate | "Interpolation to raise frame rate to 30/60 FPS" (from 24 FPS) |
| References | "up to 50 assets across text, images, video, and audio" |
| 2.0 vs 2.5 | "Up to 50 multimodal references instead of 12 in Seedance 2.0" (vs page) |
| Subscription price | "Seedance 2.5 from €0.03/sec" (Basic/Standard); "from €0.04/sec" (Ultra) (https://dreamina.capcut.com/seedance/seedance-2-5) |

Dreamina contradicts itself ("native 4K" vs "Upscale toward 4K"; "12 in 2.0" while Seed lists 9+3+3 = 15). These are
marketing articles, not an API reference.

---

## 3. OpenRouter

### 3.1. Catalog `/api/v1/videos/models`, entry `bytedance/seedance-2.5`

```json
{
 "id": "bytedance/seedance-2.5",
 "canonical_slug": "bytedance/seedance-2.5-20260807",
 "supported_resolutions": ["480p", "720p"],
 "supported_aspect_ratios": ["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"],
 "supported_sizes": ["854x480","752x560","640x640","560x752","480x854","992x432","1280x720","1112x834","960x960","834x1112","720x1280","1470x630"],
 "supported_durations": [4, 5, ..., 30],
 "supported_frame_images": ["first_frame", "last_frame"],
 "upscale_factor": null,
 "creativity": null,
 "generate_audio": true,
 "seed": true,
 "pricing_skus": {
  "video_tokens": "0.0000107",
  "video_tokens_without_audio": "0.0000107",
  "video_tokens_with_video_input": "0.0000064"
 },
 "allowed_passthrough_parameters": ["watermark", "req_key", "output_format"]
}
```

Model page description: "It supports first-frame and first-and-last-frame control, up to 50 image, video, and audio
reference assets, optional generated audio, and multilingual audiovisual generation." One provider:
`"provider_name":"Seed"`, `"baseUrl":"https://ark.ap-southeast.bytepluses.com/api/v3"`, `"adapter_name":"BytePlusSeedanceAdapter"`.

### 3.2. Compared with 2.0 (same catalog)

| Model | Resolutions | Duration, s | Extra ratios | Passthrough | `video_tokens`, $ | "Priced from", $/s |
|---|---|---|---|---|---|---|
| seedance-2.5 | 480p, 720p | 4-30 | - | watermark, req_key, output_format | 0.0000107 (video input 0.0000064) | 0.1028 |
| seedance-2.0 | 480p, 720p, 1080p, 4K | 4-15 | 9:21 | watermark, req_key | 0.000007; 1080p 0.0000077; 4K 0.000004 | 0.06726 |
| seedance-2.0-fast | 480p, 720p | 4-15 | 9:21 | watermark, req_key | 0.0000042 | 0.04035 |
| seedance-2.0-mini | 480p, 720p | 4-15 | 9:21 | watermark, req_key, return_last_frame | 0.0000035 | 0.03363 |

All four support first and last frame. "Priced from … per second" comes from the model pages' meta description.

**Price per second for 2.5.** OpenRouter does not document how `video_tokens` are counted. The formula
`width x height x 24 / 1024` tokens per second reproduces the published $0.1028/s at 480p (854x480) and $0.06726/s for 2.0,
and it matched an actual video-input bill to the cent (480p, 8 s input + 8 s output = $0.983808 at the video-input rate).
So 720p (1280x720 or 720x1280) is about **$0.231/s**: 15 s about $3.47, 30 s about $6.93; 480p 15 s about $1.54.
Audio on or off costs the same (`video_tokens_without_audio` = `video_tokens`). Check `usage.cost` on each response.

### 3.3. Video API request fields

Main source: https://openrouter.ai/bytedance/seedance-2.5/llms.txt

| Field | Quote / fact |
|---|---|
| Endpoint | "POST https://openrouter.ai/api/v1/videos", asynchronous; poll `GET /api/v1/videos/{id}` |
| prompt | "optional when frame_images is set, otherwise required" |
| duration | "4 \| 5 \| … \| 30 (optional) — length of the video in seconds" |
| resolution / size / aspect_ratio | "resolution tier; interchangeable with size when paired with aspect_ratio" |
| frame_images | "frame_type is one of "first_frame" \| "last_frame", and the url is an https URL or a base64 data URL" |
| input_references (model page) | "images to guide the generation, as `{ "type": "image_url", … }` entries" |
| input_references (OpenAPI) | "Accepts image, audio, and video references. Audio and video references are only honored by providers that support them (including BytePlus Seedance generation 2 and newer)" (https://openrouter.ai/openapi.json, `VideoGenerationRequest`) |
| Precedence | `frame_images` wins over `input_references`: the request is treated as image-to-video (https://openrouter.ai/docs/guides/overview/multimodal/video-generation) |
| previous_job_id (OpenAPI) | "ID of a completed video job to edit or extend … Only models that support continuation accept this field." |
| generate_audio | "generate audio alongside the video"; defaults to `true` on audio-capable models per the guide |
| seed | "determinism is not guaranteed for every provider" |
| Passthrough | nested under `provider.options.<slug>.parameters`; for 2.5: `watermark`, `req_key`, `output_format` (guide + catalog) |
| Provider refusal | "a listed one can still be refused by whichever provider serves the call" |
| Failed jobs | "failed generations are not billed" |
| ZDR | Video generation is not eligible for Zero Data Retention (guide) |

### 3.4. Which vendor capabilities work through OpenRouter

| Seedance 2.5 capability | Via OpenRouter | Basis |
|---|---|---|
| Text to video | yes | llms.txt Text to Video example |
| First frame; first + last frame | yes | `supported_frame_images` |
| Image references (@Image) | yes | llms.txt `input_references` image_url |
| Video reference (R2V, white-model, green screen) | **not confirmed**: in OpenAPI (`video_url`) and pricing (`video_tokens_with_video_input`), absent from llms.txt and guide | OpenAPI vs llms.txt |
| Audio reference (own track, voice, lip-sync to audio) | **not confirmed**: in OpenAPI (`audio_url`), absent from llms.txt and guide | OpenAPI vs llms.txt |
| Extend with previous clip as input (`input_references` → `video_url`) | **yes, works**: billed at `video_tokens_with_video_input`; HTTPS URL only, no `aspect_ratio`, unmodified source file (see `prompting.md`, section 6) | observed billing |
| Edit a finished job, `previous_job_id` | **not confirmed**: in OpenAPI, not in the 2.5 field list | OpenAPI vs llms.txt |
| Edit an uploaded video | not documented | - |
| Audio on/off | yes, `generate_audio` (same price) | catalog |
| Seed | yes | catalog |
| Watermark | yes, passthrough `watermark` | catalog |
| 1080p / 4K | **no** (480p and 720p only) | catalog |
| 9:21 | **no** (2.0 has it) | catalog |
| 30 s | yes, 4-30 s | catalog |
| 180 s mode, Multiframes, Upscale, Interpolation, Generate soundtrack | no, Dreamina tools | Dreamina guides |
| Separate negative prompt, `camera_fixed` | not documented for 2.5 | catalog |

Cheapest way to test a disputed item: one 4 s 480p request with an `audio_url` or `video_url` reference (about $0.41 by
the formula above; video input is cheaper per token). This spends money, so get approval first.

---

## URLs

- https://seed.bytedance.com/en/seedance2_5
- https://seed.bytedance.com/en/seedance2_0
- https://seed.bytedance.com/en/blog/official-launch-of-seedance-2-0
- https://dreamina.capcut.com/seedance/seedance-2-5-prompt
- https://dreamina.capcut.com/seedance/seedance-2-5
- https://dreamina.capcut.com/seedance/seedance-2-5-vs-seedance-2-0
- https://dreamina.capcut.com/seedance/how-to-use-seedance-2-5
- https://openrouter.ai/api/v1/videos/models
- https://openrouter.ai/bytedance/seedance-2.5
- https://openrouter.ai/bytedance/seedance-2.5/llms.txt
- https://openrouter.ai/bytedance/seedance-2.0
- https://openrouter.ai/docs/guides/overview/multimodal/video-generation
- https://openrouter.ai/openapi.json
- Third-party: https://technode.com/2026/07/31/bytedance-launches-seedance-2-5-video-generation-model/
