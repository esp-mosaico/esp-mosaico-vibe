# Recording a dynamic demo video (PC simulator)

Use this guide when submitting a new IDEA or publishing a major UI/feature update on `mosaico.ai`.

## When to prompt the user

- Before uploading a new IDEA or submitting a major UI/feature release, **explicitly prompt the user** to record a dynamic demo video from the PC simulator (unless an up-to-date demo video is already attached).
- Do **not** silently skip it, and do **not** spend time recording one for a minor firmware-only patch if the user confirms the existing video is still accurate or declines.

## Observed `mosaico.ai` media rules

- **Upload location only (no Video URL field):** `mosaico.ai` `/publish` has no dedicated Video field, no embed URL input, and no Markdown toolbar uploader. Videos go into the **`Images`** gallery (**Add media** / **添加图片/视频**, `POST /api/v1/upload`), which renders them inline as `<video class="mcarousel__media" controls playsinline>`.
- **GIF is rejected client-side:** Attaching `.gif` triggers `仅支持 JPG / PNG / WebP 图片和 MP4 / WebM / MOV 视频` and is never uploaded. MP4 is also far smaller and sharper (e.g., `1280×720 @ 30 fps` H.264 MP4 is ~1.3–2.3 MiB for 14–30 s and ~1.6 MiB for 52 s, vs ~6 MiB for a 14 s `960×540 @ 15 fps` GIF).
- **Separate from the CLI release ZIP:** The `mosaico-ideas/release/1` archive only allows **single-frame static** images in `website.covers` (no videos, no animated GIFs/APNGs). **Never** list `.mp4`/`.mov`/`.webm` in `mosaico-ideas.json`, and **never** commit video binaries to Git. Save outputs under gitignored `dist/` or `build/` (e.g. `dist/<slug>-v<version>-demo.mp4`).
- **Player aspect ratio:** The listing carousel renders media at **16:9** (non-16:9 frames are letterboxed).
- **Carousel ordering:** The first image becomes the **Cover**. Keep your static hero cover in **slot 1** and drag the MP4 to **slot 2** (unless the user specifies otherwise).
- **Unstated size/duration cap:** The upload form (`<input type="file" multiple accept="">`) and upload rules page do not publish a numeric size or duration ceiling; keep files compact (~1–5 MiB) and confirm `POST 201` + preview playback after upload.

## Language & content rules

- **If the IDEA has an English UI, record the video in English whenever possible:** Whenever the app supports an English interface (English-only or bilingual), **switch the app UI to English before recording** (e.g. via `--lang en`, `sysmeta/vibe_prefs` `lang = 1`, or the in-app language switch) and keep **both the recorded `480×480` screen UI and all overlay titles, subtitles, and event pills in pure English** so international `mosaico.ai` visitors can understand it directly. **Do not** record the Chinese UI merely because the `mosaico.ai` listing uses `default_locale: "zh-CN"` or `website/covers/` are in Chinese.
- **When Chinese is acceptable:** Record in pure Chinese **only** when (1) the app has **no** English UI (after checking and confirming with the user not to add one yet), or (2) the user **explicitly requests** a Chinese video. Even then, keep overlay text **strictly single-language** (never mix Chinese and English captions on the same frame).
- **Brief language-switch beat (bilingual apps):** Inside an English video for a bilingual app, a short 1–2 s chapter demonstrating live `English ↔ 简体中文 → English` switching is fine; keep the rest of the walkthrough in English.
- **Real dynamic motion — NOT a static screenshot slideshow:** Every chapter must show real transitions, animations, or interactive feedback demonstrating the **app's core advantages and differentiators** (e.g., 3D motion/transforms, scrolling, live charts/sensors, camera front/rear flip with live mirror, motion/color tracking, module hot-plug auto-detect, interactive toggles and toasts, low-power mode transitions).
- **Storyboard before recording:** Plan **4–8 focused chapters** (one highlight per chapter). Typical runtime is **~20–50 s** (~30 s for 6–8 crisp scenes; up to ~50 s for a multi-subsystem walkthrough). Play at **1.0× real time** so interactions read naturally; wait for route transitions and animations to settle before firing the next input. Seamless looping is a plus for short showcases.
- **Watch state-order side effects:** Sequence actions so an earlier toggle does not ruin a later beat (for example, show RGB color tracking *before* turning on a bright fill light that washes out blue detection).
- **Prefer the PC simulator over filming a board:** Capturing the real production C/UI code inside the PC simulator yields crisp 1:1 `480×480` frames, deterministic timing, zero glare, and zero privacy risk (no accidental faces/reflections in a live camera feed). Only film a physical device when demonstrating physical-only accessories that cannot be represented in the simulator.

## Capture patterns (PC simulator)

Drive real pointer, key, and sensor/event paths — never fake UI pixels in post:

1. **Native ESP-GSP simulator (`sim_bridge` RPC):** Launch the project simulator backend (`mosaico.py project sim` / `esp-gsp/tools/sim_bridge/rpc_client.py`), wait deterministically for frames and route changes, capture native `480×480` `rgb24` frames into a near-lossless intermediate (`-c:v libx264 -crf 10 -preset ultrafast -pix_fmt yuv444p`) plus a timestamped `meta.jsonl` (chapter, tap coordinates, key presses, hardware events), then resample to exact 1.0× `30 fps` during final composition.
2. **Host C shared library / custom Canvas simulator:** Step the simulation at fixed `dt = 1000/30 ms` (e.g. via `ctypes` calling `step_rgb24(dt)`), send scripted touches/drags/events, and pipe composited `1280×720` `rgb24` frames directly to `ffmpeg` stdin.
3. **Hardware-dependent highlights:** Inject camera flip/magnetometer samples, synthetic moving/colored targets, module hot-plug, IMU tilt, PIR/ALS, and `AI`/`BOOT` button presses through simulator mock/event hooks.

## Recommended 16:9 composition & encoding

- **Layout (`1280×720`):** Embed the sharp **1:1 `480×480`** simulator frame inside a dark rounded-corner bezel (consistent `R60` corner mask; include top `AI` / bottom `BOOT` side-key indicators when relevant). On the companion panel, show a concise chapter eyebrow, title, and subtitle, plus optional **segmented progress bar**, **touch ripples** on taps, **key glow** on button presses, and live **hardware-event pills** (e.g. `FLIP · REAR → FRONT`) so invisible physical triggers are clear.
- **Rendering hygiene:** Composite translucent layers via `Image.alpha_composite` (never draw RGBA directly onto an RGB/RGBA canvas with `ImageDraw`), maintain **WCAG ≥ 4.5:1** text contrast, and render text with a **full SIL OFL 1.1 font** (never a pre-subsetted app font).
- **Audio:** **Silent (no audio track) by default.** Only add BGM/SFX with clear rights (original synthesis, CC0, attributed CC-BY, or user-confirmed AI-generated/licensed audio — never copyrighted music) and encode as AAC.
- **Standard `ffmpeg` encode (pipe `rgb24` at `1280×720 @ 30 fps`):**

```sh
ffmpeg -y -v error \
  -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - \
  -c:v libx264 -profile:v high -level 4.0 -preset medium -crf 21 \
  -pix_fmt yuv420p -movflags +faststart \
  "dist/${SLUG}-v${VERSION}-demo.mp4"
```

- **Verify stream metadata and hash:**

```sh
ffprobe -v error \
  -show_entries format=duration,size,bit_rate:stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_frames \
  -of default=noprint_wrappers=1 \
  "dist/${SLUG}-v${VERSION}-demo.mp4"
shasum -a 256 "dist/${SLUG}-v${VERSION}-demo.mp4"
```

Confirm `codec_name=h264`, `pix_fmt=yuv420p`, `1280×720`, `30/1`, and `faststart` (`moov` atom before `mdat`) for instant browser playback and HTTP 206 seeking.

## Mandatory visual QA before upload

Generate a **keyframe contact sheet** (e.g. 3 frames per chapter: start / peak action / end, or ~24–32 evenly spaced frames) and inspect before uploading:

- **If the app has an English UI, the recorded `480×480` UI and all overlay captions are actually in English** (not accidentally left in Chinese, aside from an optional 1–2 s live language-switch beat), unless the user explicitly requested a Chinese video.
- Zero route-wait timeouts, missed taps, or wrong tap coordinates.
- Every chapter actually moves (no frozen or stuck scenes).
- Zero text clipping, awkward wraps, overlaps, missing-glyph tofu boxes, or low-contrast pills.
- Overlay titles/event pills match the exact `480×480` pixels rendered in that frame.
- Zero privacy leaks (no personal paths, internal hosts, Wi-Fi credentials, or unintended faces if any live camera frame is used).
- Keep one-off recording/composition scripts in session scratch or outside Git (only commit reusable, path-sanitized scripts under `tools/`).

## Upload and verify on `mosaico.ai`

1. First create/update the draft via CLI (or open **Edit** on the published listing in **My projects**).
2. In the **`Images`** gallery, click **Add media** (`添加图片/视频`) and select the `.mp4` from `dist/` (or `build/`). Confirm `POST /api/v1/upload` returns `201`.
3. Keep the static cover in **slot 1**, drag the new MP4 to **slot 2**, and delete any superseded older demo video.
4. Click **Save draft** (`PATCH` `200`). **Do not** tick content consent or click **Submit for review** unless the user explicitly authorized submission.
5. Reload the edit page and open **Preview**: verify the `<video>` slide shows the expected duration, renders cleanly at 16:9, seeks smoothly (HTTP 206), and the `.irisfw` file in **Software Files** remains intact. If the listing is already **Update under review**, the newly uploaded video enters review only when resubmitted.
