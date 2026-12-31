# Idea publication checklist

Use this checklist before preparing a package and again before sending files.
Record **errors** (invalid files, leaked secrets or unfinished placeholders),
**review items** (unresolved rights and privacy) and **warnings** (presentation
quality) separately. Keep working offline while questions are open. Before a
draft upload, resolve material doubts about what may be shared. A draft sends
the firmware and assets to a server.

## Scope and attribution

- For a first listing, inventory the code, dependencies, fonts, images, SVGs,
  animation frames, sprite sheets, recordings, music and video. Include assets
  embedded in firmware. For updates, compare with the last reviewed version.
  Reuse accurate credits and visuals. Check additions, replacements and changed terms.
- Inspect LICENSE, NOTICE, THIRD_PARTY_LICENSES, READMEs and asset manifests.
  Record each path or clearly defined group, creator, actual source, terms or
  permission, edits and required credit. Keep private correspondence offline.
  Example entry in an existing notice file:
  `assets/weather/sun.svg | creator | source URL | terms | modified colors | credit`.
- Credit the original work and separate the port author's contributions from
  reused code and artwork. Credit only actual sources. Confirm scope for supplied
  or generated material too. Do not infer permission from filenames, a matching
  keyword, a public repository or the presence of a credit.
- For composite Ideas, keep multi-source attribution separate in `NOTICE.md`
  and in the listing's attribution and license sections: code terms such as
  MIT or Apache-2.0, character or community art under `CC BY-NC-SA`, and
  AI-generated assets with their own provenance. Do not collapse those sources
  into a single license line.
- When a software `.irisfw` Idea has a companion 3D enclosure (`.3mf`) or
  circuit (Gerber) hardware post on `mosaico.ai`, cross-reference it by the
  6-digit Idea number or a related project link in the listing text.
- Treat license indicators, brand names, font metadata, missing provenance and
  phrases such as “仅供本地评估” as review signals. Check context. Do not erase
  restrictions or infer a licensing decision. Confirm that the intended firmware,
  gallery, source and any companion binaries may be distributed. Ask once about
  unresolved items, listing filenames and proposed actions.
- Adapt the workspace templates under `docs/templates/`. Replace every
  `{{…}}` field and remove unused sections. Do not assume an open-source
  license or public source link. Put relevant credits in the website text
  for ZIP-only recipients. Keep required notices with the files they cover.
  Do not add license fields to the platform manifest.

## Listing format and privacy

Use the standardized sections from `docs/templates/website-README.template.md`
(and paired `README.en.template.md` / `README_CN.template.md` for public repos)
so every software listing presents comparable product facts instead of ad-hoc
headings. Keep `website/README.md` focused on **end users** (how to play/use,
required hardware, settings and credits); put developer `idf.py` / `mosaico.py`
build commands in repository `README.md` and `README_CN.md`, and avoid pasting
rich-text inline HTML (`<span style=...>`, `font-family:`):

1. **Title, summary and What's New (`project.title`, `project.summary`, `本次更新`)**:
   keep `project.title` concise (`≤ 30` characters, `≤ 20` CJK characters recommended),
   single-language for the listing locale (no `"中文 / English"` mashups that double
   up under site translation), and **free of version numbers** (`v1.2.0`), outer
   whitespace or repeated exclamation marks; put the one-line value proposition in
   plain-text `project.summary` (`≤ 500` characters). Include user-visible release
   notes on every update (`website/CHANGELOG.md` and `本次更新`), and bump the semantic
   version whenever shipping updated firmware.
2. **Compatibility, Vibe Mode and component stack** (`兼容环境与版本` / `Compatibility and versions`):
   target hardware (`ESP-Mosaico`, `ESP32-S31`, `480×480` `R60`) and **board count**
   (single board vs. `2–4` magnetic tiles), bare firmware version (no leading `v`/`V`
   in `PROJECT_VER`, `version.txt` or `.irisfw` `release`, since `mosaico.ai` prepends
   `v`), the **Vibe Mode version developed and tested against** (plus
   `minimum_recovery_version` if set, or “no minimum set”), the **UI/game engine and
   key BSP/ecosystem components** (`ESP-GSP`, `Raylib Lite`, `LVGL`, `mosaico_nand_storage`,
   `mosaico_wall_*`, etc.), and the **actual in-app UI languages**. Check `zh-CN` and `en` by default
   plus any requested locales. Website translation and device presentations
   cannot establish which languages the running firmware supports.
3. **Peripherals and hardware** (`硬件与外设需求` / `Peripherals and hardware`):
   structured table distinguishing onboard peripherals, required vs. optional
   expansion modules (with slot), external accessories (wiring/power), and the
   graceful fallback or demo behavior when optional hardware is absent (or state
   no extra hardware required).
4. **Required configuration, data/privacy and return path** (`所需配置与数据说明` / `Required configuration and data`):
   network and offline/demo behavior, **reused Vibe Mode settings** (Wi-Fi, language,
   brightness, timeout, haptics), external services/API keys/costs, **data and privacy
   disclosure** (whether microphone/camera/sensor data stays purely local or reaches
   an external service, plus a non-medical disclaimer on temperature/health displays),
   USB transport behavior (standard ESP-Iris vs. USB-OTG takeover and its tested exit),
   and the **verified return path to Vibe Mode** (describe the user-visible button or
   power-on `AI` key sequence in `website/README.md`, and keep raw C API names such
   as `iris_ota_support_enter_recovery()` in developer `README*.md`).

Use `project listing-init` to generate the standard structure. Source audit
reports listing issues and ZIP preflight blocks incomplete software listings,
including missing sections, required table rows, version mismatches, unresolved
placeholders, missing icons, the wrong hero ratio and insufficient distinct
screenshots. Inspect `project listing-preview` and verify each claim against the actual
implementation (for example, whether Wi-Fi is truly optional, how credentials are
configured, what happens offline, and whether captures come from a physical board
or the native PC simulator). Never label simulator captures as physical-device
screenshots, and keep internal publisher workflow notes (such as web-editor gallery
slot instructions) out of player-facing `website/README.md`.

For updates give user-visible changes, preserve unrelated listing settings and
keep demo media version-aligned with the shipped UI (do not leave an outdated
`v0.1.6` demo clip attached to a redesigned `v0.2.0` release).
For USB takeover, test the documented exit with the release build.

Open the actual images and inspect representative video frames and thumbnails.
Check for Wi-Fi details, identifiers, tokens, QR codes, locations, photos,
notifications and debug overlays. Use demo data or recapture. Inspect metadata
and remove private information before sharing. Automated checks cannot establish
ownership, visual safety, accurate colors or correct framing.

## Cover, gallery, video and icon specs

| Destination | Hard limit (validator) | Recommended spec |
| --- | --- | --- |
| Website cover (`website.covers`, 0–9) | Single-frame JPEG/PNG/GIF/WebP; `1–4096 px/side`; **`≤ 10 MiB` each** | `16:9` at **`1280×720`** or **`1920×1080`**, PNG/JPEG, **`≤ 2 MiB`** for fast card loading |
| Body illustrations (`website.resources`, 0–100) | Single-frame JPEG/PNG/GIF/WebP; `1–4096 px/side`; **`≤ 10 MiB`** (non-images `≤ 20 MiB`) | Ratio free; keep native **`480×480`** device captures intact without cropping or stretching |
| Attachments (`website.attachments`, 0–20) | Images same as above (`≤ 10 MiB`, `1–4096 px/side`); others **`≤ 20 MiB`** | Include checksums and required notices |
| Device source icon (`generate` mode) | Single-frame JPEG/PNG/GIF/WebP; `1–4096 px/side`; **`≤ 10 MiB`** | Clean square static artwork; Utils scales and center-pads to `64×64` |
| Prebuilt device icon (`display.icon`) | Exact **`64×64 px`**, `8-bit RGBA PNG`, non-interlaced, non-animated, **`≤ 64 KiB`** (65,536 B) | Export with crisp alpha transparency |
| Package & display budgets | Outer ZIP **`≤ 100 MiB`**; `.irisfw` **`≤ 32 MiB`**; per-locale device set **`≤ 1 MiB`** (bilingual `≤ 2 MiB`); `display.json` **`≤ 32 KiB`** | Keep assets lean; check `covers[].bytes` in `audit-repo` / `upload --preview` |
| Demo video (web editor gallery only) | Not allowed in ZIP; GIF rejected on web upload; no published hard size/duration cap | **`1280×720` (16:9)**, H.264 `yuv420p` `faststart`, `30 fps`, **`20–50 s`**, **`~1–5 MiB`** |

Keep important UI, captions and credits visible at thumbnail size. Extend the
scene or add a separate text area around a square capture. Do not stretch the UI
or crop controls. Show the **app in use**: after the `16:9` hero cover in slot 1,
include **at least two unique `480×480` in-use UI screenshots** (audited across
both `website.covers` and `website.resources` with SHA-256 deduplication—renaming
the same file twice does not count) demonstrating core screens rather than
uploading only promo covers or a single splash screen. Label captures honestly as
**device screenshots** (`实机运行截图`) or **native simulator screenshots**
(`原生模拟器运行截图`). When `audit-repo` or `upload --preview` flags high-contrast
pixels outside the `480×480` `R60` rounded corners, inspect an optional overlay
with `python3 "$TOOL" r60-preview --image <shot.png> --output <preview.png>`.
Check contrast, glyphs, language, time and navigation. Preview both the listing
card and carousel. Use locale-appropriate covers in each README.

### Website card preview

Treat the first `website.covers` image as the listing thumbnail. Recheck after
changing the first image, category or gallery order. These are layout
recommendations, independent of ZIP validation.

1. **Compose for the crop.** Keep the 16:9 gallery master. The current
   [IDEA Center](https://mosaico.ai/zh-hans/software) also displays a centered
   16:10 crop, removing about 5% from each side of a 16:9 image. For 1280×720
   this leaves the middle 1152 pixels. Keep generous side margins.
2. **Leave space for overlays.** The category label occupies the upper left.
   Its width varies with language and can exceed half the card on narrow
   phones. The upper right may show an official badge or a download button.
   Use background or expendable decoration in those corners. Start the title
   near the middle or lower in the frame. Keep logos, faces, main objects,
   key numbers and essential UI clear of both overlays. Do not bake site
   badges into the artwork.
3. **Inspect the actual image.** Open [cover-preview.html](cover-preview.html)
   locally, choose the first cover and enter the category in Chinese and
   English. Toggle overlays on and off at desktop and narrow phone widths.
   Confirm that the full title reads and the subject remains identifiable.
   Report what is hidden and where to move it. If the image was not inspected,
   mark this check unverified. The preview approximates the site and never
   uploads the image. Verify the actual card and carousel when available.

This check applies to artwork used as a website card, including logos placed
inside that artwork. Keep device launcher icons and native screenshots on their
own specifications. If a screenshot is obscured, reposition it in a separate
cover composition and preserve the original capture.

Listing cards on `mosaico.ai` show a short plain-text excerpt. Keep
`project.summary` as clean prose when that field is present: no Markdown table
separator pipes, `![` image links, `[text](http...)` links, `#` headings or
triple-backtick fences. When `project.summary` is omitted, the site truncates
the opening ~350 characters of `website/README.md`. Put a plain-text lead
paragraph before any Markdown table so the card does not show raw table pipes.
`audit-repo` and ZIP preview report these as non-blocking warnings.

The pinned Utils validator enforces ZIP rules. The web editor can have narrower
format support (use PNG or JPEG for cross-channel compatibility). Keep video and
animated GIF/APNG/WebP out of ZIP covers.

## Video and final checks

Recommend a [demo video](demo-video-guide.md) for new or substantially changed
experiences when no current clip exists. For bilingual apps, recommend **separate
single-language Chinese and English 16:9 MP4s** (do not mix Chinese and English
captions on the same frame); if uploading only one clip for a bilingual app,
prefer the agreed media language, or English if no plan exists and supported. Skip repeat prompts
for small fixes. After an authorized draft upload, check project identity,
version and actual media order. Use the gallery for video, normally after the
first static cover (static cover in slot 1, video(s) in slot 2+).
Reopen preview and play it. A download link alone does not show inline playback.
Confirm the final credits, privacy and claims before requesting submission.
Treat submission and public availability as separate outcomes.

## Source sharing (no GitHub login required)

`mosaico.ai` sign-in is independent of where source code lives. When preparing
a release, offer the path that matches the author's preference rather than
assuming GitHub:

| Situation | Recommended path |
| --- | --- |
| Already hosted on GitHub, Gitee, GitLab, GitCode, OSHWHUB, MakerWorld or self-hosted Git | Add the public HTTPS URL in `project.external_links` (`platform`: `github`, `oshwhub`, `makerworld`, or `other` for Gitee/GitLab/GitCode/self-hosted Git) and cite it with the license in `website/README.md`. |
| No Git host or prefers not to use Git | Package a **clean, consumer-verified source archive** as `website/attachments/<slug>-v<version>-source.zip` (`≤ 20 MiB` per attachment). Choose an explicit archive mode below, exclude `build/`, `build-sim/`, `managed_components/`, `dist/`, `.git/`, `.gateway/`, credentials, private keys and local absolute paths, keep `LICENSE`, `NOTICE.md` and `README*.md`, and record the final archive SHA-256 only in the outer `website/README.md` (never inside the archive itself, to avoid circular hashes). |
| Wants a public repo but has no account yet | Prepare a sanitized, license-checked repository locally and ask the author to upload it to whichever host they prefer, then paste the URL back. Never register accounts or push to unapproved remotes. |
| Closed-source / firmware-only | Allowed. Do not invent an open-source license; state in `website/README.md` that source is not currently published (firmware only) and still satisfy third-party font/component/media notices. |

### Source archive modes & 7-step isolated verification

When distributing source as a `website.attachments` archive, choose one of two
explicit archive layouts so a downloader never hits broken images or broken
packaging configs:

- **`complete_project` (re-packageable project snapshot)**: includes full source,
  build manifests, `LICENSE`/`NOTICE.md`, `README*.md`, `website/` covers/resources/changelog,
  a sanitized `website/README.md` (without self-referencing attachment links or
  circular self-SHA-256), and a sanitized `mosaico-ideas.json` with
  `"attachments": []` (never pointing back to the source ZIP itself).
- **`source_only` (pure source snapshot)**: omits `mosaico-ideas.json` and
  removes any `website/...` relative links from `README*.md`, shipping complete
  build and workspace-placement instructions.

Verify every source archive from the **downloader's perspective** (`audit-repo`
and `upload --preview` run these checks automatically):

1. Generate the clean source archive (never recursively embedding `website/attachments/*` or itself).
2. Extract it into an isolated temporary directory (reject symlinks and path traversal).
3. Verify every relative Markdown link and image inside the unpacked `README*.md` resolves.
4. Verify build entry (`CMakeLists.txt`), real source files, matching Vibe/ESP-IDF version notes, and unpacked target path guidance (e.g., `<esp-mosaico-vibe>/projects/<app>/`).
5. Verify every `python mosaico.py ...` CLI command documented in `README*.md` actually exists in the workspace CLI, and keep build, PC preview, and device install clearly separated.
6. Verify zero secrets, private keys, local absolute paths (`/home/...`, `/Users/...`, `C:\Users\...`), build caches, or VCS directories leaked into the archive.
7. For `complete_project`, confirm `mosaico-ideas.json` passes local file & schema checks cleanly; only after the archive is final, compute its SHA-256 and write it into the outer `website/README.md`.

## Public repository only

Check bilingual READMEs, SPDX and component manifests, source links, dependency
notices, complete font license texts and applicable attribution or relinking
requirements. Keep private data and build outputs out of published history.
Use official vendor links for drivers. For authorized companion releases, provide
checksums and required third-party notices. Report any outstanding source audit
findings separately from platform package validation.

## Author metadata

Use `docs/templates/mosaico-ideas.json` in the selected workspace and check
`mosaico-tools/mosaico-ideas.schema.json` in its pinned Utils checkout.
Before packaging for upload, choose an active `project.category_id` for
the specified content type on the target service.

- The public web editor also provides a dedicated **GitHub project link** field. Use that field when editing a published software listing.
- Add camera, Ethernet, or battery boards only when appropriate for the app. Keep license statements in the project's license and listing documentation. The current schema uses `category_id` in place of the legacy `categories` field.
- Set a concise plain-text `project.summary` (`<= 500` Unicode code points) for listing cards; avoid an empty string (`""`, which the server uses verbatim as a blank card summary), or omit `project.summary` only when relying on the opening plain-text prose of `website/README.md`.
- Declare each local image referenced in the README under `website.covers` or `website.resources`. Validate through the same compatible CLI that will package it. Release schema and file limits in the selected workspace at `submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/README.md`

To derive a device font for the current presentation text, run `subset-font` with the licensed source font and destination file.

```sh
python3 "$TOOL" subset-font --project "$PROJECT" \
  --source-font "$OFL_FONT" --output "$DEVICE_FONT"
```
