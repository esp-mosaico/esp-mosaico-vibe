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

## Listing and privacy

Describe verified behavior, controls, hardware, network, external service costs,
API key requirements and the actual return path to Vibe Mode. For updates give
user-visible changes and preserve unrelated listing settings. For USB takeover,
test the documented exit with the release build.

Open the actual images and inspect representative video frames and thumbnails.
Check for Wi-Fi details, identifiers, tokens, QR codes, locations, photos,
notifications and debug overlays. Use demo data or recapture. Inspect metadata
and remove private information before sharing. Automated checks cannot establish
ownership, visual safety, accurate colors or correct framing.

## Cover, gallery and icon

| Destination | Preparation |
| --- | --- |
| Device capture | Preserve the full native 480×480 frame. Keep original captures separate from artwork. |
| Website covers | Prefer a consistent 16:9 layout at 1280×720 or 1920×1080. Other ratios are valid. Keep approved images when they still work. |
| Body illustrations | Use the ratio that keeps detail readable. No widescreen requirement. |
| Generated device icon | Provide a permitted static source. Let Utils scale and pad it. |
| Prebuilt device icon | If present, use a static, non-interlaced 64×64 8-bit RGBA PNG up to 64 KiB. |

Keep important UI, captions and credits visible at thumbnail size. Extend the
scene or add a separate text area around a square capture. Do not stretch the UI
or crop controls. Check contrast, glyphs, language, time and navigation. Preview
both the listing card and carousel. Use locale-appropriate covers in each README.

The pinned Utils validator enforces ZIP rules. The cover array holds 0–9 static
images in display order. Each must be a single-frame JPEG, PNG, GIF or WebP,
up to 10 MiB and 4096 pixels per side. The web editor can have narrower support.
Use PNG or JPEG for cross-channel compatibility. Keep video out of ZIP covers.

## Video and final checks

Offer a [demo video](demo-video-guide.md) for new or substantially changed
experiences when no current clip exists. Skip repeat prompts for small fixes.
After an authorized draft upload, check project identity, version and actual
media order. Use the gallery for video, normally after the first static cover.
Reopen preview and play it. A download link alone does not show inline playback.
Confirm the final credits, privacy and claims before requesting submission.
Treat submission and public availability as separate outcomes.

## Public repository only

Check bilingual READMEs, SPDX and component manifests, source links, dependency
notices, complete font license texts and applicable attribution or relinking
requirements. Keep private data and build outputs out of published history.
Use official vendor links for drivers. For authorized companion releases, provide
checksums and required third-party notices. Report any outstanding source audit
findings separately from platform package validation.

## Modern Agent API metadata

The application config uses `mosaico-ideas/project-release/1`. Choose `project.content_type` and an active integer `category_id` from the target server. The number below is an example.

```json
{
  "schema": "mosaico-ideas/project-release/1",
  "project": {
    "title": "应用名称",
    "content_type": "software",
    "category_id": 29,
    "external_links": [
      {
        "label": "GitHub",
        "url": "https://github.com/owner/repository",
        "platform": "github"
      }
    ]
  },
  "firmware": "build/my_app-system-update.irisfw",
  "website": {
    "readme": "website/README.md",
    "changelog": "website/CHANGELOG.md",
    "covers": ["website/covers/home.png"]
  },
  "device": {
    "default_locale": "zh-CN",
    "presentations": {
      "zh-CN": {
        "mode": "generate",
        "name": "应用名称",
        "description": "简短说明",
        "font": "device/NotoSansSC-Idea.otf",
        "icon": "device/icon.png"
      },
      "en": {
        "mode": "generate",
        "name": "App name",
        "description": "Short description",
        "font": "device/NotoSansSC-Idea.otf",
        "icon": "device/icon.png"
      }
    }
  }
}
```

- The public web editor also provides a dedicated **GitHub project link** field. Use that field when editing a published software listing.
- Add camera, Ethernet, or battery boards only when appropriate for the app. Keep license statements in the project's license and listing documentation. The current schema uses `category_id` in place of the legacy `categories` field.
- Declare each local image referenced in the README under `website.covers` or `website.resources`. Validate through the same compatible CLI that will package it. [Release schema and file limits](https://github.com/esp-mosaico/esp-mosaico-utils/blob/main/mosaico-tools/docs/ideas-file-release/README.md)

To derive a device font for the current presentation text, run `subset-font` with the licensed source font and destination file.

```sh
python3 "$TOOL" subset-font --project "$PROJECT" \
  --source-font "$OFL_FONT" --output "$DEVICE_FONT"
```
