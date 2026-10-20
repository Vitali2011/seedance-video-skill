# Seedance 2.5 — official capabilities and vendor guidance (Volcengine + BytePlus)

Vendor facts only. Quotes collected 2026-10-12 (a few 2026-10-15) from the official Volcengine Ark (火山方舟) and
BytePlus ModelArk docs, plus the ByteDance Feishu template linked from the official guide. Chinese quotes are
verbatim (trimmed with "…"), followed by an English translation. "Not documented" = the vendor is silent.

## Sources

| Code | Page | Updated (per page) |
|---|---|---|
| U1 | Seedance 2.5 提示词指南 (prompt guide) — https://docs.volcengine.com/docs/82379/2607689 (= /docs/ark/seedance-2-5-prompt-guide) | 2026.10.09 |
| U2 | Seedance 2.5 教程 (tutorial) — https://docs.volcengine.com/docs/ark/seedance-2-5?lang=zh | 2026.10.12 |
| U3 | 创建视频生成任务 API — https://docs.volcengine.com/docs/ark/create-video-generation-task-api?lang=zh | 2026.10.08 |
| U4 | 模型价格 (pricing) — https://docs.volcengine.com/docs/ark/model-pricing?lang=zh | 2026.10.10 |
| U5 | Seedance 2.0 提示词指南 — https://docs.volcengine.com/docs/ark/seedance-2-0-prompt-guide?lang=zh. U1: 「主体/运动/音频/风格参考的使用方式与 Seedance 2.0 一致」 (reference usage is the same as 2.0), so 2.0 reference rules apply | — |
| U6 | 便利创作含肖像视频 (portrait assets) — https://docs.volcengine.com/docs/ark/seedance-portrait-asset-guide?lang=zh | 2026.10.08 |
| U7 | Seedance 2.5 提示词撰写指南 (ByteDance Feishu, linked from U1) — https://bytedance.larkoffice.com/docx/OsiUdR1OxoDqvnxsK8LczYx7nPd | 09-21 |
| B1 | Dreamina Seedance 2.5 tutorial — https://docs.byteplus.com/en/docs/modelark/seedance-2-5 | 2026-09-28 |
| B2 | Dreamina Seedance 2.5 prompt guide — https://docs.byteplus.com/en/docs/modelark/seedance-2-5-prompt-guide | 2026-09-28 |
| B3 | ModelArk Pricing — https://docs.byteplus.com/en/docs/modelark/model-pricing | 2026-10-08 |

Model ID: `doubao-seedance-2-5-260628` (Volcengine, U2), `dreamina-seedance-2-5-260628` (BytePlus, B1).
Endpoint: `POST https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks`, poll `GET .../tasks/{id}` (U2, U3).

## 1. Modes

- **Text-to-video.** 「仅传入文本提示词 … ratio / duration 无特殊限制」 — text only, no special ratio/duration limits. (U2)
- **First frame.** 「输入首帧图片 + 文本提示词（可选）」 — first-frame image + optional text. (U3)
- **First + last frame.** 「role 设置为 first_frame / last_frame … ratio 必须为 adaptive」 — ratio must be adaptive. (U2) Alternative: 「也支持设置 role 为 reference_image，在 prompt 中指定具体图片为首帧&尾帧。注意此方式不会锁定输出视频的宽高比」 — pass as reference images and name first/last frame in the prompt; ratio not locked, match is close but not exact. (U1)
- **Exclusive modes.** 「图生视频-首帧、图生视频-首尾帧、全模态参考生视频…为 3 种互斥场景，不可混用」 — first-frame, first+last, omni-reference cannot be mixed. (U3)
- **Subject reference.** 「参考人/物/场景/虚拟角色等主体的外观 ID/声音」 — appearance and voice of a person, object, scene, virtual character. (U1)
- **Reference limits.** 「最多 50 个参考素材 … 图片：最多 30 张 … 视频：最多 10 段…总时长不超过 30s；音频：最多 10 段…总时长不超过 30s」 — ≤50 assets: ≤30 images (≤4K), ≤10 videos ≤30 s total, ≤10 audio ≤30 s total. (U1)
- **Don't max out (2.0).** 「推荐配置（总计 4-5 个素材）… 过多素材会导致模型难以判断特征优先级」 — 4–5 assets; too many and priorities blur. (U5)
- **Motion reference.** 「动作/表情/运镜/创意/特效等运动参考」, e.g. 「参考视频 1 中施法的动作，视频 2 的环绕式运镜」 — action, expression, camera, effects from image/video ("the action from video 1, the orbit from video 2"). (U1)
- **Audio reference, audio-only new in 2.5.** 「Seedance 2.5 新增支持纯音频参考生成视频」 — music, lines, timbre; no image/video needed. (U1, U2)
- **Extend.** 「向前/向后延续输入的视频，可要求画面/音频无缝衔接 … 触发关键词：向前/向后延长、延续、续写」 — forward/backward, seamless; trigger words "extend", "continue". (U1) Cut point: 「以转场切镜的时刻结尾，下一段视频以结尾切镜后的新场景为起始」 — end on a cut; the next clip starts with the new scene. (U5)
- **Video edit.** 「通过文本对视频画面进行增删改编辑，支持输入时间戳 … 删除主体/字幕/水印」 — text edits scoped by timestamps; can remove subjects, subtitles, watermarks. (U1) **Audio edit:** 「增加人声/音乐/音效」 — add/modify/delete voice, music, SFX. (U1)
- **Edit constraints.** 「ratio 必须为 adaptive、duration 必须为 -1 … 参考视频时长必须为 4-30 秒」 (U2); best 「20s 以内」 — under 20 s. (U1)
- **Multi-shot in one take.** 「镜头 1｜0 秒 - 2 秒 … 镜头 8｜11 秒 - 13 秒」; 「踩着节拍硬切（HARD CUT），每次切换双重反差（景别与镜头类型同时改变）」 — hard cut on the beat, each cut changes shot size and type. (U1, U2) Caveat: 「复杂运镜和切镜效果仍会受到模型能力、输入素材及生成随机性的影响」 — complex moves and cuts still depend on model, inputs, randomness. (U7)
- **One take vs. edit (2.0).** 「连续长镜头：适用于单一场景内的"文戏" … 分段拼接：适用于剧情转折或复杂、快速的"武戏"」 — continuous take for single-scene drama; separate clips for plot turns and fast action. (U5)
- **Space as an image (2.0).** 「空间关系建议优先通过参考图表达」 — spatial relations via a reference image, not text. (U5) A scene is a subject: 「主体可以是人物、道具、场景等」 (U5); 2.5 example: 「将图片 7 定义为…参考场景」, 「保持四名角色的身份、数量、外貌、服装、身高关系、空间方位和视线方向连续」 — keep identity, count, looks, clothes, height, position, gaze continuous. (U1)
- **Keyframes.** 「以图片 1 至图片 7 的顺序作为关键帧」 → 「相对严格对齐输入图」 — images in order align relatively strictly. (U1)
- **Storyboard grid.** 「更适用于 15 个以下分镜 … 推荐火柴人/线稿」 — under 15 panels, stick figures/line art. (U1)
- **Grey-box video.** 「输入粗粒度或者细粒度白模视频参考其动态信息、进行渲染」 — blockout as motion skeleton, rendered. (U1)
- **One-click short / seamless bridge.** 「输入多个图/视频生成短片，可添加文字/贴纸/转场」; 「输入两段视频，模型生成补全间隙」. (U1)
- **Draft (2.5 only).** 「draft=true … 仅支持生成 480p … 基于 Draft 视频生成正式视频时，当前仅支持生成 1080p」 — 480p draft, then final at 1080p only, reusing prompt, refs, seed, duration, ratio, audio. (U2)
- **Web search.** 「根据提示词自主判断是否搜索互联网内容」 — the model decides. (U2)
- **Dubbing.** 「按角色提供完整的目标语言台词及时间轴 … 要求逐字同步口型」 — full target-language lines per character with timeline; word-level lip sync. (U1)

## 2. Camera

- **Plain terms.** 「景别（大全景/全景/中景/近景/特写）、运镜（推/拉/摇/移/跟/环绕/俯冲/后拉/上摇/手持晃动）、机位（低角度/俯视/第一人称）」; B2: "push in/pull out/pan/track/follow/orbit/dive/pull back/tilt up/handheld shake". (U1, B2)
- **Named techniques.** 「一镜到底、希区柯克变焦、航拍视角、FPV、子弹时间、手持镜头、回弹变速」 — one-take, dolly zoom, aerial, FPV, bullet time, handheld, speed ramp. (U1, B2)
- **Give moves a target.** 「说明跟拍对象和晃动程度」; 「说明运镜围绕谁、从哪里开始、到哪里结束」 — say whom handheld follows and how much it shakes; who a move centres on, start and end. (U7)
- **Niche terms.** 「转换为 [名词 + 描述性解释]」 — term + plain description. (U1)
- **Transitions.** 「写清触发点与方式 … 第 5s 快速向左横移转场（向左擦除+自然叠化）」 — trigger and method. (U1)
- **One move per shot (2.0).** 「一个镜头里尽量只指定 1 种运镜方式 … 会增加画面的不稳定性」. (U5)
- **Phrasings from official examples.** 「镜头从中景缓慢推进至近景」 (slow push medium to close); 「低机位中远景，轻微手持感，整体基本固定」 (low, slight handheld, mostly fixed); 「稳定、缓慢、克制的电影运镜」 (stable, slow, restrained); 「全景固定镜头，平视三分构图」; 「中景过肩镜头」; 「斯坦尼康…缓缓推进」; 「手持甩镜切入」 (handheld whip-in). (U1, U2)
- **Segmenting.** 「用时间戳或「镜头 N」切分，逐段描述画面具体内容、运镜、动作、台词、音效」; header: 「近景，平视，正面机位，日、内，固定」 — per segment: content, camera, action, lines, SFX; header = size, angle, position, day/int, fixed. (U1)
- **`camera_fixed` not for 2.5.** 「平台会在用户提示词中追加固定摄像头，实际效果不保证 … 模型支持：Seedance 1.0 pro, 1.0 pro fast」. (U3)
- Full camera glossary: not documented.

## 3. Multiple characters

- **Count.** Audio/video refs: 「1-5 主体效果较好；更多可尝试 6-10 主体，但稳定性下降」 (U1, B2). Images: 「1-8 主体效果较好；更多可尝试 9-12 主体」 (U1).
- **Views.** 「超过 5 主体，「单视图」效果较稳定…建议拆分为多张不同视图输入」 — above 5 subjects use single views, one view per image. (U1)
- **Subject audio/video length.** 「5-10s 时长效果较好」. (U1)
- **Bind in text, not on the image.** 「不建议只在图片里呈现映射信息…容易导致多人混淆或重复角色」 — names written on images cause mix-ups and duplicates. (U1)
- **Binding format.** 「img1-2 是人物 1，对应音频 1；img3-4 是人物 2，对应音频 2」 (U1); 「<人物A>对应@图片1，只采用外貌、发型和服装」, 「不要写成"@图片1至@图片4分别定义四名角色"」 — one explicit line per character; never "images 1–4 define the four characters". (U7)
- **Upload order = appearance order.** 「按人物首次出场顺序上传参考素材，并同步调整提示词中的图片、音频编号」. (U1)
- **No clones.** 「禁止生成同款分身、双胞胎效果，同一画面中仅保留单个对应角色」. (U1, U5)
- **No swaps.** 「外貌、服装、动作、站位和台词不互相交换」. (U7)
- **Same label each time (2.0).** 「每次提到主体时，都应使用同一标签」. (U5)
- **Face close-up (2.0).** 「额外准备一张只包含角色头部的人脸特写图 … 越需要精准参考的素材，放在提示词中越靠前」 — most important refs earliest. (U5)
- **More than 4 people (2.0).** 「超过 4 人时…可能出现人物数量不符…或人物重复」. (U5)

## 4. Dialogue and lip sync

- **Markup.** 「音乐用 ()、音效用 <>、台词用 {}、字幕用 【】。非中文台词建议在台词前明确语言」; B1: "Use () for music, <> for sound effects, {} for dialogue, and 【】 for subtitles". State the language before non-Chinese lines. (U2, B1)
- **Line formula.** 「台词语言 + 地区变体或口音 + 表达方式 + 说话人 + {台词内容}」, e.g. 「台词语言：美式英语。女孩用自然、口语化的美式英语说：{I thought you weren't coming.}」. (U7)
- **Tone before the line.** 「避免在台词后复述词语并追加语气、表情、动作等描述，此类描述容易诱发字幕生成 … 按"角色台词（情绪）：内容"的格式」 — notes after a line trigger subtitles. (U1)
- **Quotes work.** 「建议将对话部分置于双引号内以优化音频生成效果」. (U3)
- **Languages.** 「支持中文、英语、西班牙语、印度尼西亚语、马来语、泰语、阿拉伯语、葡萄牙语、越南语、日语、韩语等 11 种语言」. (U2) One language per prompt (2.0): 「避免中英文混用（专有名词除外）」. (U5)
- **Voice-over.** 「（V.O.）说」, 「画外音」. (U1)
- **Several speakers.** Official example: 8 shots, 6 speakers, one line per shot; negatives 「排除错误人物发声、多人同时说话、重复台词、漏词、口型错位和声画不同步」 — wrong speaker, overlap, repeats, dropped words, lip and A/V mismatch. (U1)
- **Voice reference (2.0).** 「补充细致的音色特征描述 … "使用@音频1低厚温润…中年男声的音色说"」 — describe the timbre in words too. (U5)
- Words per line, speech rate: not documented.

## 5. Sound

- **Examples.** 「<远处传来钟声>」 (SFX), 「(背景播放舒缓节奏的钢琴乐)」 (music), 「【第一章：启程】」 (subtitle). (U2, U7) Markup is optional: 「提示词可以直接使用自然语言」. (U7)
- **Per-stem negatives.** 「支持负向控制音频 … 音效、背景音乐（bgm）、对白」: 「无 bgm，只生成环境音和动作音」, 「不要任何声音」. (U1)
- **When "no music" leaks.** 「一次性穷举音乐类同义词（音乐、背景音乐、BGM、配乐、器乐、旋律…）… 将音频约束在提示词的开头与结尾各写一遍」 — list all music synonyms; state the rule at the start and the end. (U1)
- **Bubbling/echo.** 「移除提示词中与水、波浪、回音相关的描述」. (U1)
- **`generate_audio`.** 「默认值 true … 自动生成匹配的人声、音效及背景音乐 … 均为单声道」 — on by default; always mono. (U3)
- **End click with narration (2.0).** 「片尾容易出现突兀咔哒声 … 做音频淡出处理」 — fade out in post. (U5)
- **Extension volume.** 「音量较输入视频可能发生轻微变化」. (U1)

## 6. Timing

- **2.5 follows timestamps.** 「Seedance 2.0 不响应时间戳只响应镜头序号，而 Seedance 2.5 响应整数秒的时间戳」 — integer seconds. (U1, B2)
- **Continuous 1-s intervals.** 「以「1 秒」为单位 … 注意时间轴的连续性，避免出现「0-3 秒...5-6 秒...」」; forms 「0-3 秒...3-7 秒」, 「[1s-4s]....[4s-8s]」. (U1)
- **Point/relative time.** 「第 5s」, 「3 秒后」, 「画面定格 1 秒」. (U1)
- **Budget, not a cut point.** 「时间段表示事件的时间预算，不是精准剪辑点，动作可能在边界附近提前或延后」. (U7)
- **Density.** 「剧情如果较少，模型会进行一定自由发挥。…过多，则会导致过度剪切或剧情遗漏」; 「不建议用时间戳控制频率/频次」 — too little → improvisation; too much → over-cutting, dropped beats. (U1)
- **Stages.** 「普通叙事优先使用"阶段"」; 「每个阶段只安排一个主要状态变化，并写清楚该阶段结束时画面中可以直接看到的状态」 — 1-s timing only for key handoffs/transitions; one change per stage + visible end state. (U7)
- Segment count: not documented (examples: 2 for 8 s, 3 for 14–30 s, 8–9 shots for 13–30 s).

## 7. Duration, resolution, format, prompt limits

- **Duration.** 「默认值 -1；取值范围 [4, 30]」; −1 = model picks integer seconds. (U3, U2) `frames` is 1.0-only. (U3)
- **Resolution.** 「默认值 720p；可选值 480p、720p、1080p」; 「1080p 视频采用 10bit 位深与 H.265/HEVC 编码」 — may not play everywhere. No 4K on 2.5. (U3, U2)
- **Ratios.** 「16:9、4:3、1:1、3:4、9:16、21:9、adaptive」; 「通过控制输入素材的方式支持 [0.4, 2.5] 之间的任意宽高比」 — any 0.4–2.5 via input assets. 9:16 = 480×854, 720×1280, 1080×1920. (U3, U1)
- **FPS.** 「duration = 实际总帧数 / 24」 — 24 fps. (U3)
- **Container.** 「mp4（默认）… mov … 推荐在视频编辑和视频延长场景使用 mov」. (U2)
- **Watermark.** 「false（默认）」; true → 「右下角添加AI生成水印标识」. (U2, U3)
- **Seed.** 「相同的 seed 值，会生成类似的结果，但不保证完全一致 … 模型支持：Seedance 1.0 pro」 — yet the 2.5 Draft reuses seed; 2.5 support unclear. (U3, U2)
- **`return_last_frame`.** 「返回生成视频的尾帧图像 … jpeg … 无水印 … 作为下一个视频任务的首帧」 — supported on 2.5; chain clips. (U3, U2)
- **Prompt length.** 「中文提示词不超过 500 字，英文提示词不超过 1000 词。字数过多…模型可能忽略细节」. (U3) 11 prompt languages. (U3)
- **No params in prompt.** 「生成参数不需要写进提示词」. (U7)
- **Retention.** 「视频 URL：保存 24 小时 … 下载次数上限为 100 次」; tasks 7 days. (U2)
- **Rate limits.** 「最大 RPM 企业 600 / 个人 180；最大并发数 10 / 3」. (U2, B1)
- **Activation (Volcengine).** 「账户余额 > 200 元 … 或 … 资源包」. (U2)

## 8. Prompt structure, style, negatives

- **Structure.** 「素材指代 → 一句话概述（主体 + 地点 + 事件 + 题材/风格 + 特殊运镜）→ 具体情节描述 → 结尾（…机位/运镜，环境/场景，声音，氛围）」 — asset mapping → one-line overview → beats → constant camera/environment/sound/mood. (U1) English: "subject + action/event + scene and environment + visual style + camera movement/shot cuts + sound". (B1, U7)
- **Positive first.** 「尽量使用正向描述」; 「只有素材职责、编辑范围和容易误带入的内容需要明确限制」 — limits only for asset roles, edit scope, likely leaks. (U1, U7) Supported negatives: 「字幕、音频控制，比如「不要字幕」、「不要 bgm」」. (U1)
- **B2 verbatim (2026-10-15):** "Use positive descriptions whenever possible. Negative constraints are supported for subtitles and audio control, such as "no subtitles" and "no BGM.""
- **B2 verbatim (2026-10-15):** "Avoid inconsistencies in the prompt: Make sure the prompt does not contain contradictions or unreasonable camera movement and motion design."
- **Exclusion block in the official example.** 「【排除内容】排除卡通感…手掌穿模、多余手指…字幕、文字、标志和水印」; 2.0: 「不要生成Logo」. (U1, U5)
- **Realism.** 「在光影表现、表演理解与执行、镜头运动上都更接近真实拍摄」. (U1)
- **2.5 vs 2.0 look.** 「美学风格偏好差异较大 … 将 Seedance 2.0 生成的视频作为延长任务的输入，并将输出格式选择为 MOV」 — to keep the 2.0 look, extend a 2.0 clip as mov. (U1)
- **Emotion.** 「建议写描述性语句，减少成语使用」; 「单次情绪转折通常选择 2至4 个最明确的表现」 — 2–4 observable cues. (U1, U7) Extreme words cause glowing eyes: 「改为"惊叹"等常规描述 … "人物为正常人眼、不发光"」. (U1)
- **Actions.** 「优先用概括性描述…不建议重复写相同的动作」 (U1); 2.0: 「优先选用缓慢、轻柔、连贯的细微动作，尽量规避狂奔、大跳、剧烈翻滚」. (U5)
- **No full script (2.0).** 「请勿直接将完整剧本作为提示词使用」. (U5)
- **Point, don't re-describe.** 「当参考素材本身已足够精准时，建议只做「指代」」. (U1)
- **Split complex jobs.** 「将复杂任务拆解为多个简单任务」. (U1)
- **Vendor skill.** `npx --yes skills@latest add "https://arkdocs.tos-cn-beijing.volces.com/skills/" --skill sd25-pe --yes`, then `/sd25-pe <prompt>`. (U1)

## 9. Known limitations and moderation

- **On-screen text.** 「字母被替换、增加或缺失（高频如 E 误写为 A 或 I）… 将单词拆分为独立字母…或将…文字制成图片」 (U1); 「必须完全准确的字幕、公式、标牌、产品参数和帧级时间点，建议通过前期合成好的素材+视频生成+后期制作完成」 — exact text goes into assets and post. (U7)
- **"No subtitles" can fail.** 「仍可能出现字幕。相较 Seedance 2.0，该问题已明显优化 … 确保参考视频本身不含字幕」. (U1) Landscape helps (2.0): 「横屏生成字幕的概率明显低于竖屏」 — crop to vertical later. (U5)
- **Character mix-ups.** 「角色与参考图片、音色或出场顺序发生错位」 — see §3 upload order. (U1)
- **Fingerprint textures.** 「高分辨率 AI 生成图片作为参考素材时…出现指纹或鞋印状纹理 … 使其不超过输出视频的分辨率。输出 1080p 时该问题的出现概率低于 720p」. (U1)
- **Edits ~0.33 s shorter.** 「将输入视频的帧数调整为 8n+1」. (U1)
- **Ratio change by edit.** 「导致原画面内容或时序不一致 → 改用参考生成」. (U1)
- **Hands, fast motion, crowds.** Not documented for 2.5; the official exclusion block lists 「手掌穿模、多余手指、手指粘连、手部畸形」, and 2.0 advises against violent motion and more than 4 people. (U1, U5)
- **Pronunciation (2.0).** 「多音字、生僻字…容易读错 … 替换为发音一致的常用同音字」; English names not documented. (U5)
- **Real faces rejected.** 「Seedance 2.5 不支持直接上传含有真人人脸的参考图/视频」. (U2, B1)
- **Portrait-asset route.** 「本账号下近 30 天内由以下模型生成的含人脸原始产物 … Seedance 2.5、Seedance 2.0 … Seedream 5.0 … 文生图 … 仅信任模型原始产物，二次剪辑或超过有效期后均不可使用」, plus 「预置虚拟人像库」 and 「已授权真人素材」 — trusted: raw face outputs of the same account within 30 days, the preset virtual-human library, and authorised (verified) real-person assets; edited or expired files lose trust. (U6)
- **Output moderation.** 「输出依然有可能因命中方舟安全审核策略而失败」; 「因审核等原因导致生成失败的，不收取费用」 — not billed. (U6, U4) Mid-clip face drift resembling a celebrity gets blocked (2.0): 「人物撞脸明星被审核拦截」. (U5)
- **Licensed IP.** 「单条视频版权费用 = Σ（每个输入 IP 的单价 × 视频时长（秒））」. (U4)

## 10. Pricing

Tokens = (input video s + output s) × width × height × 24 / 1024 (「(输入视频时长+输出视频时长) × 宽 × 高 × 帧率/1024」); price = tokens × rate; only successful tasks billed. (U4, B3)

| Resolution | BytePlus USD / M tokens, no video in / video in (B3) | Volcengine CNY / M tokens (U4) | BytePlus 5 s 16:9 example | Volcengine 5 s example |
|---|---|---|---|---|
| 480p | 10.70 / 6.40 | 70 / 42 | $0.514 | ¥3.36 |
| 720p | 10.70 / 6.40 | 70 / 42 | $1.156 | ¥7.56 |
| 1080p | 11.7 / 7.0 | 77 / 46 | $2.843 | ¥18.71 |

- Offline inference: "Not supported yet" / 「暂不支持」.
- With 2–30 s input video (B3): 480p "0.553-2.152", 720p "1.244-4.838" USD per video.
- **Minimum.** 「当输入包含视频时，存在最低 token 用量限制」 — a token floor applies with video input. (U4, B3)
- **Draft.** 「生成 Draft 视频，按 480p 视频计费 … 按目标分辨率计费」. (U4)
- **Audio.** No audio factor in the formula; a with/without-audio split exists only for 1.5 pro ("Video with audio: 2.4 / Video without audio: 1.2", B3). For 2.5 audio is not priced separately (inferred; no explicit statement).

Worked example (from the formula, not a vendor figure): 20 s 9:16, no input video, BytePlus — 480p ≈ $2.06, 720p ≈ $4.62, 1080p ≈ $11.37.
