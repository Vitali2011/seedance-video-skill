# Seedance through OpenRouter: where to read the vendor, and what its pages do not say

The prompt rules and the model's abilities live on the vendor's own pages; there is no copy of them here. This file
holds the addresses of those pages and what they do not say: how OpenRouter behaves with a request, errors and the
bill. Links checked 2026-11-30.

## Contents
- Where to read the vendor
- What the model has
- OpenRouter: request, errors, money
- Not available or not confirmed through OpenRouter
- Seedream 5.0 Pro through OpenRouter

## Where to read the vendor

Any BytePlus documentation page comes as Markdown if you append `.md` to its address («Append `.md` to any
documentation page URL to get its Markdown version»); the index of all pages is `https://ai.byteplus.com/ark/llms.txt`.

| What | Address |
|---|---|
| Seedance 2.5 and 2.5 flash prompt guide | https://ai.byteplus.com/ark/docs/seedance-2-5-prompt-guide.md |
| The 2.5 tutorial: inputs, modes, limits | https://ai.byteplus.com/ark/docs/seedance-2-5.md |
| Create-task API: fields, prompt length | https://ai.byteplus.com/ark/docs/create-video-generation-task-api.md |
| Error codes, moderation refusals included | https://ai.byteplus.com/ark/docs/error-codes.md |
| Which faces the model accepts as input | https://ai.byteplus.com/ark/docs/seedance-portrait-asset-guide.md |
| Seedream 5.0 pro and flash | https://ai.byteplus.com/ark/docs/seedream-5-0-pro.md, https://ai.byteplus.com/ark/docs/image-generation-api.md |
| OpenRouter video model catalogue: prices, lengths, resolutions | `https://openrouter.ai/api/v1/videos/models` |
| The model page at OpenRouter: fields, errors | `https://openrouter.ai/bytedance/seedance-2.5/llms.txt` |
| OpenRouter's video guide | `https://openrouter.ai/docs/guides/overview/multimodal/video-generation` |

The vendor recommends its own prompt skill: «We strongly recommend using the Seedance 2.5 Skill to optimize your
prompts» (`sd25-pe`, index `https://arkdocs-en.tos-ap-southeast-1.volces.com/skills/.well-known/agent-skills/index.json`).
We do not install it: it tells the agent to update itself through `npx` in every session. Its rules (version 0.1.1,
the archive `…/skills/artifacts/video-generation/sd25-pe/0.1.1/sd25-pe-0.1.1.zip` from the index) are the base of
`prompting.md`: the basic template, places relative to things, negations — by the rule in `prompting.md`, «How the
model reads text».

## What the model has

`sv price` prints the price and the allowed lengths, resolutions and aspect ratios from the catalogue on the day of the
request; there are no numbers here.

| Fact | Source |
|---|---|
| There are two models: `bytedance/seedance-2.5` and the fast `bytedance/seedance-2.5-flash` — «the faster and lower-cost tier of Seedance 2.5» | OpenRouter catalogue |
| They share the prompt rules: the guide is written «for Dreamina Seedance 2.5 and Dreamina Seedance 2.5 flash» | Prompt guide |
| 2.5 through OpenRouter has three resolutions: `"supported_resolutions": ["480p", "720p", "1080p"]`; flash has two: «Seedance 2.5 flash: 480p (8-bit color depth) and 720p (8-bit color depth)» | Catalogue; tutorial |
| Flash takes fewer inputs: «Seedance 2.5 flash: 10 images, 5 videos, and 5 audio clips» against 30, 10 and 10 | Prompt guide |
| Real faces cannot go in: «do not support directly uploading reference images or videos that contain real human faces». The model's own untouched outputs are trusted for 30 days: «Only original model outputs are trusted; they cannot be used after secondary editing or after the validity period has expired» | API; faces page |
| First frame, first and last frame, and references are «mutually exclusive scenarios and cannot be mixed» | API |
| Prompt length: «no more than 500 Chinese characters or 1,000 English words» | API |

Takes are 480p by default; another resolution only with the user's yes (`"allow_720p": true` in the project profile).
Both worked samples in `prompting.md` are Flash 480p takes the judge accepted.

## OpenRouter: request, errors, money

Request: `POST /api/v1/videos` → poll `GET /api/v1/videos/{id}` every 30 seconds («Use a reasonable polling interval
(e.g., 30 seconds)») → the file `GET …/content?index=0` with the key. Seedance has one provider, no fallback.

| What | How OpenRouter behaves | What `sv` does |
|---|---|---|
| Cancel and retry | `POST /videos` has neither a cancel nor an idempotency key (OpenAPI schema) | A new `sv run` does not go until every attempt of the job is closed by a bill or by the sum the user reads (`sv checked`) |
| Bill | `usage.cost` appears when the task is finished | The reserve is closed by `usage.cost` |
| Failure and moderation refusal | «failed generations are not billed»; the task comes back with `status: "failed"` and an error text | The attempt is closed at 0 |
| 400, 401, 402, 403, 404, 413, 429 on sending | There is no task, nothing to pay. A 402 can also be «temporary»: the request's estimate is above the free balance; 403 — the key's limit | The attempt is closed, the reserve released; the message shows the whole answer |
| 500, 502, 503, 504 and a dropped connection | A proxy in front of OpenRouter returns the same codes, and the task may already be queued | The attempt stays open until `sv fetch` or `sv checked` |
| The answer to sending | Blank space (keep-alive) can precede the JSON | Parses the whole answer; parsing by the first byte once cost two takes without a file |
| Download | `unsigned_urls` need the key; the file's lifetime is not stated | Downloads at once; does not print signed links |
| Pictures | `frame_images` win over `input_references`: references are dropped in silence | `sv add-job` refuses a mix |
| Sound and video on the input | `input_references` with `audio_url` and `video_url`; checked against bills: a song on the input costs nothing extra, a video on the input is billed at the `video_tokens_with_video_input` rate | The link must serve exactly the file that was priced |
| Data | «Video generation is not eligible for Zero Data Retention» | Do not turn ZDR on for the key |

Price: tokens = seconds × width × height × 24 / 1024, times the catalogue rate. With a video on the input the vendor
counts input and output together and not below its minimum; by its table the minimum always came out as ⌈5/3 × output⌉
seconds for us — that is our conclusion, not the vendor's formula.

## Not available or not confirmed through OpenRouter

| Vendor feature | Through OpenRouter |
|---|---|
| Draft mode, `return_last_frame`, `omni_reference_task_type`, editing a finished video | No: only `watermark`, `req_key`, `output_format` are allowed |
| A separate field for negations | Neither the vendor nor OpenRouter has one |
| A video on the input as a motion reference | Not checked as a field of its own: it is the same field as for a continuation (the 3D-draft road uses it — `prompting.md`, «By the 3D draft») |
| `mov` output | Not shot by us |
| Sound on the input for flash | No example on the model page; not checked |
| Repeatability by `seed` | «determinism is not guaranteed» |

## Seedream 5.0 Pro through OpenRouter

Face trust rules and prompt advice are on the vendor's pages (table above). What they do not say:

| What | Fact |
|---|---|
| Fields | `prompt`, `resolution`, `aspect_ratio`, `input_references`, `seed`. The catalogue (checked 2026-11-30) now also lists `1.5K` and `output_format` (`png`, `jpeg`); `photo.py` uses only 1K and 2K and has not tried the others |
| Sizes at 1K | 3:4 — 832×1110, 9:16 — 720×1280: smaller than in the vendor's table (our measurement) |
| Trust | Seedance accepted a Seedream face made through OpenRouter (our take) |
| Requests with a picture on the input | Dropped without an answer 6 times of 7; from text 13 of 13 came through. A dropped request holds the reserve until `photo checked` |
| The vendor's prompt enhancer | Not controllable through OpenRouter |
