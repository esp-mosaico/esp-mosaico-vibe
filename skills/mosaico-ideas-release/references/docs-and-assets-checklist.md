# Listing and device assets

## ESP-IDF open-source repository checklist

Apply these rules whenever preparing or updating the public GitHub repository linked from an IDEA:

- **Strict ESP-IDF language separation (zero mixed titles, switchers, or covers)**:
  - Root `README.md`: strictly pure English with official ESP-IDF top table (`| Supported Targets | ESP32-S31 |`), `# <Project Name>`, and `* [中文版](./README_CN.md)` (no decorative `🌐` emoji, zero other CJK characters, and **pure-English** preview images under `docs/images/en/`—never reuse Chinese `website/covers/` inside `README.md`).
  - Root `README_CN.md`: strictly pure Simplified Chinese with `| 支持的芯片 | ESP32-S31 |`, `# <项目名称>`, `* [English Version](./README.md)`, pure-Chinese covers under `website/covers/`, and paired Chinese subdocs (`docs/build_CN.md`, `components/README_CN.md`, `CHANGELOG_CN.md`) instead of linking Chinese readers to English-only docs tagged `（英文）`.
  - Website listing (`mosaico-ideas.json`, `website/README.md`, `website/CHANGELOG.md`): keep `project.title` unified with the device name in a single pure language (e.g. `"USB 主机"`, never `"USB 主机工具箱 · USB Host Workbench"`). Keep Chinese `website/README.md` strictly pure Simplified Chinese—**never** insert an English switcher (`English Documentation`, `English Version`) or a second English manual inside a Chinese listing page, and avoid redundant English parenthetical glosses (e.g. `打字机（Typewriter）`, `设置（Settings）`).
- **Per-component manifests, C++ guards, SPDX & native flash**: Every reusable component under `components/<name>/` should include `CMakeLists.txt`, `idf_component.yml` (`version`, `description`, `license`, `url`, `repository`, `targets`, `idf` constraint, and exact registry dependencies matching `dependencies.lock`), `README.md`, `#ifdef __cplusplus extern "C"` guards on all public headers (`components/*/include/*.h`), and `SPDX-License-Identifier` headers on owned `.c`/`.h` files. Multi-component repos should include `components/README.md` + `components/README_CN.md`. When `partitions.csv` defines `ui_apps` built by `mosaico_gsp_add_ui_bundle`, register `esptool_py_flash_to_partition(flash "ui_apps" "${CMAKE_BINARY_DIR}/ui_apps.bin")` in root `CMakeLists.txt` so native `idf.py flash` write lists stay complete (normal workspace installs still go through `mosaico.py iris system-update`).
- **Clean public history & versioning**: Strip internal lab logs (`evidence/`), stale pre-release comments/codenames, local caches (`.gateway/`, `build-test/`, `.codex-runs/`), and internal remotes before first public push. Start fresh public releases at SemVer `0.1.0` (`v0.1.0`), keeping `CMakeLists.txt` `project(... VERSION ...)` and `sdkconfig.defaults` `CONFIG_APP_PROJECT_VER` identical.
- **Chinese-only app UI check**: `audit-repo` checks actual app UI string literals (ignoring comments and `ESP_LOG*`, independent of `device.presentations.en`). If it flags the UI as Chinese-only with no bilingual switching signal, prompt the user to consider adding English UI support (see `mosaico-demo-port/references/i18n.md` and `sysmeta/vibe_prefs` `lang`); keep single-language Chinese only after confirmation. Also never put Chinese copy inside `device.presentations.en`.
- **Link, anchor, language-purity, and leak gates**: Run `ideas_release_tool.py audit-repo --project "$PROJECT" --check-urls` to verify zero broken relative paths, zero broken `#anchors`, live HTTP 200 external URLs (loopback preview URLs excluded), pure EN/ZH separation, C++ header guards, no personal paths (`/Users/`, `/home/`) or internal domains, and no binary installers committed to Git. Keep leak-test regexes generic—never hardcode personal usernames or internal hostnames inside unit tests.

## IP, copyright, font, audio, and license compliance

Run `audit-repo` and verify every third-party asset before open-sourcing or submitting to Mosaico Ideas:

- **Fonts (never trust filenames)**: Inspect the binary OpenType/TrueType `name` table (`copyright`, `family`, `license`). Reject proprietary OS/commercial fonts (`PingFang`, `Heiti SC/TC` / `Changzhou SinoType`, `STHeiti`, `Songti`, `Microsoft YaHei`, `SimSun`, `Founder`/`方正`, `Hanyi`/`汉仪`, `Monotype`). Use verified SIL OFL 1.1 fonts (`Inter`, `Archivo`, `Doto`, `Noto Sans CJK SC`, `LXGW WenKai`) or Bitstream/DejaVu with their **complete** license text (SIL OFL 1.1 Condition 2 forbids shipping only a short URL summary). If subsetting/modifying a font with a Reserved Font Name (such as `'Source'` in Source Han Sans), rename the family or use `Noto Sans CJK SC`.
- **Audio & SFX**: Every `.wav`/`.mp3`/`.ogg`/`.opus`/`.mid` file must have documented provenance: original synthesis/recording, CC0 (e.g., Kenney.nl), or properly attributed CC-BY (with attribution in `THIRD_PARTY_LICENSES.md` / README). Reject `CC-BY-NC`, `CC-BY-ND`, game rips, copyrighted songs, or TTS audio with commercial/redistribution restrictions.
- **Static-linked LGPL & third-party code**: If a host tool statically links an `LGPL-2.1` library (such as `libusb-1.0.a`), keep the host app source & build script open so users can relink, and bundle `THIRD_PARTY_LICENSES.md` (with LGPL-2.1 notice and upstream source URL) inside the repository, `.app` bundle, `.dmg`, and Release Notes. Reject incompatible `GPL`/`AGPL` snippets inside Apache-2.0 firmware.
- **Third-party Windows/host driver binaries**: Link directly to the official vendor CDN (e.g., Espressif `dl.espressif.com`) rather than re-hosting/mirroring a third-party signed `.exe` inside your GitHub Releases unless its redistribution license explicitly permits mirroring and is bundled alongside it.
- **Trademarks & commercial franchises**: Do not publish projects using third-party brand, game, or film IP (names, characters, logos, sprites, audio)—such as LEGO, Finding Nemo/Disney, Plants vs. Zombies, QQ Pet, Travel Frog, Mario, Pokémon, or Tetris—without explicit licensing.

## Host drivers and companion desktop software

When an IDEA requires host-side drivers or a desktop companion app (for example, a USB vendor secondary display):

- **Never commit `.exe`, `.dmg`, `.pkg`, `.irisfw`, `.p12`, or demo video files (`.mp4`, `.mov`, `.webm`, `.mkv`, `.avi`, `.m4v`) to Git**. Add them to `.gitignore`, distribute companion builds via **GitHub Releases** alongside `SHA256SUMS.txt` and `THIRD_PARTY_LICENSES.md`, and keep demo videos under `dist/` or `build/` for web-editor upload.
- **Windows signed drivers**: Link the official vendor CDN installer directly; avoid re-hosting third-party signed `.exe` binaries unless their redistribution license explicitly allows mirroring with attribution.
- **macOS companion apps**: Build a Universal (`arm64` + `x86_64`) app statically linking third-party libraries (`libusb`, etc.) with zero Homebrew runtime dylibs, packaged as `.dmg` (with `/Applications` symlink) + `.zip`. Support Developer ID signing + `notarytool` notarization when secrets are present, and document the `xattr -dr com.apple.quarantine` unlock command plus Screen Recording / Accessibility permissions for ad-hoc community builds.
- **Surface download links prominently**: Link the GitHub Releases page in `mosaico-ideas.json` `project.external_links` as well as near the top of `README.md`, `README_CN.md`, and `website/README.md`.

## Listing content

For a first release, write a short pitch, a quick-start path, core features, controls, required hardware (clearly separating required vs optional expansion boards), and license or asset attributions. Use authentic previews alongside the features they show. Include a release note with a user-facing summary and only the hardware/host checks actually performed.

- **USB-OTG-owning apps (USB Device / USB Host)**: Put a prominent **Returning to Vibe Mode** notice near the top of `README.md`, `README_CN.md`, and `website/README.md` explaining both the in-app Settings entry and the hardware fallback (hold the **AI key while powering on**), because the USB-C port no longer enumerates as ESP-Iris while the app runs.

For an incremental release, explain the user-visible changes and supported migration path. Retain existing copy, covers, and preferences for a firmware or source-link update. Report results only for the hardware and build actually tested.

## Covers and device icons

- Use existing accepted images when they still describe the app. For new covers, use a real device or simulator frame from the release. A 16:9 preview at 1280 × 720 gives the listing a consistent crop.
- **Run visual QA on every new cover and icon** before packaging: verify zero text clipping, zero overlap, zero missing-glyph tofu boxes, **WCAG >= 4.5:1 text contrast on all pills/badges** (avoid Pillow `ImageDraw.Draw(rgba)` non-blending bugs), strict column right-edge alignment, balanced bezel margins, and **factual consistency between overlay captions and the pixels shown inside the captured screens** (for example, do not label a screenshot "32 MiB" if the simulator frame renders "64.0 MiB", or "5-color paint" if only white strokes appear).
- **Separate pure-language covers (never mix languages on one cover)**: Generate pure-Chinese covers in `website/covers/` (rendered with `--lang zh` OLED screens + pure Chinese titles/pills/captions, zero mixed English labels like `CREATE & CAPTURE` / `TYPEWRITER`) for `website/README.md` and `README_CN.md`, and separate pure-English covers in `docs/images/en/` (rendered with `--lang en` OLED screens + pure English copy, zero CJK characters) for English `README.md`. Never mash Chinese and English captions onto the same cover or embed Chinese covers inside English `README.md`.
- For a new launcher icon, keep an editable source (e.g. `device/icon.svg`) and a `64 × 64` RGBA, non-interlaced PNG (`device/icon.png`) for the device. Use a clear silhouette, balanced margins, and contrast at launcher size.
- Supply `zh-CN` and `en` device presentations when both languages are supported. Always derive CJK subsets and render CJK cover text from a **full SIL OFL 1.1 source font** (such as full `NotoSansCJKsc-Medium.otf`), never from an already pre-subsetted app UI font. Preview the rendered name and description.

## Demo video (PC simulator MP4)

- **Prompt before submission:** For a new IDEA or major UI/feature release without an up-to-date video, prompt the user to record a dynamic demo video from the **PC simulator** (not a static screenshot slideshow).
- **Language & purity (English whenever supported):** **If the IDEA has an English UI, switch the app UI to English and make the submitted video (both screen UI and overlay titles/captions) pure English whenever possible** — even if the `mosaico.ai` listing `default_locale` is `zh-CN` and `website/covers/` are Chinese. Record in pure Chinese only when the app has no English UI (after confirming with the user) or the user explicitly requests Chinese. Never mix CN+EN captions on the same frame.
- **Format & channel:** `1280×720` (16:9) @ `30 fps`, H.264 `yuv420p`, `-movflags +faststart`, typically ~20–50 s, silent by default (verified rights required if adding audio). `mosaico.ai` rejects `.gif` client-side and the CLI release ZIP only accepts single-frame static images in `website.covers` — save the MP4 under gitignored `dist/` or `build/` and upload it via the web editor **Images** gallery (**slot 2**, keeping the static hero cover in **slot 1**).
- **Full workflow & keyframe QA:** See [demo-video-guide.md](demo-video-guide.md).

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
