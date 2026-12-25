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
so every software listing presents comparable facts instead of ad-hoc headings:

1. **Compatibility and versions** (`兼容环境与版本` / `Compatibility and versions`):
   target hardware (`ESP-Mosaico`, `ESP32-S31`), app version, the **Vibe Mode version
   developed and tested against** (plus `minimum_recovery_version` if set, or state
   “no minimum set”), and app UI language (`zh-CN` / `en` / bilingual).
   Keep firmware version strings bare, without a leading `v` or `V`, in
   `PROJECT_VER`, `version.txt` and the `.irisfw` `release` field (for example
   `2.6.0-s31-unified-rc1` or `1.0.0`). `mosaico.ai` prepends `v` when it
   displays firmware versions, so a leading `v` renders as `vv...`.
2. **Peripherals and hardware** (`硬件与外设需求` / `Peripherals and hardware`):
   structured table distinguishing onboard peripherals, required vs. optional
   expansion modules, external accessories (wiring/power), and fallback behavior
   when optional hardware is absent (or explicitly state no extra hardware required).
3. **Required configuration** (`所需配置` / `Required configuration`):
   network requirement (offline vs. Wi-Fi setup), external services/API keys/costs,
   first-run calibration or hardware/in-app settings, USB transport behavior
   (standard ESP-Iris vs. USB-OTG takeover and its tested exit), and the **verified
   return path to Vibe Mode**.

For updates give user-visible changes and preserve unrelated listing settings.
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
or crop controls. Check contrast, glyphs, language, time and navigation. Preview
both the listing card and carousel. Use locale-appropriate covers in each README.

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
prefer English first (or Chinese only for Chinese-only apps). Skip repeat prompts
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
| No Git host or prefers not to use Git | Package a **clean source snapshot** as `website/attachments/<slug>-v<version>-source.zip` (`≤ 20 MiB` per attachment). Exclude `build/`, `managed_components/`, `.gateway/`, credentials, private keys and local absolute paths; keep `LICENSE`, `NOTICE.md` and `README*.md`, and record the archive SHA-256 in `website/README.md`. |
| Wants a public repo but has no account yet | Prepare a sanitized, license-checked repository locally and ask the author to upload it to whichever host they prefer, then paste the URL back. Never register accounts or push to unapproved remotes. |
| Closed-source / firmware-only | Allowed. Do not invent an open-source license; state in `website/README.md` that source is not currently published (firmware only) and still satisfy third-party font/component/media notices. |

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
- When the workspace's `mosaico-ideas.schema.json` supports `project.summary`, set a concise plain-text summary (`<= 500` characters) for listing cards; when `project.summary` is omitted or on older schemas, rely on the opening plain-text prose of `website/README.md`.
- Declare each local image referenced in the README under `website.covers` or `website.resources`. Validate through the same compatible CLI that will package it. Release schema and file limits in the selected workspace at `submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/README.md`

To derive a device font for the current presentation text, run `subset-font` with the licensed source font and destination file.

```sh
python3 "$TOOL" subset-font --project "$PROJECT" \
  --source-font "$OFL_FONT" --output "$DEVICE_FONT"
```
