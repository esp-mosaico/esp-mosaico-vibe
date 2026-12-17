---
name: mosaico-ideas-release
description: >
  Prepare, validate, upload, or update an ESP-Mosaico IDEA on mosaico.ai.
  Use for .irisfw releases, device presentations, listing metadata, source links,
  and new or existing IDEA submissions.
---

# Release an ESP-Mosaico IDEA

Identify the target project, the exact build to release, and the requested stopping point. Treat offline packaging, saving a draft, submitting for review, and public availability as distinct outcomes. The project build and any device writes follow that project's own instructions and the user's authorization.

## Choose the release path

| Request | Path |
| --- | --- |
| Prepare or validate a release | Inspect the firmware and build a locally validated archive. |
| Create an IDEA or replace an unsubmitted draft | Use the supported Agent API CLI with the confirmed target and release archive. |
| Update a published IDEA | Use the existing project's **Edit** page with its owner or an authorized editor. Update the requested fields and verify the review state. |

Use the ID from the existing project page or an authenticated listing. The project's public ID and the device's six-digit IDEA code serve different purposes. Reuse the existing listing for an update.

## Check `esp-mosaico-vibe` freshness (after commit, before release)

- After committing application changes and **before** packaging or releasing, run `check-vibe` from [ideas_release_tool.py](scripts/ideas_release_tool.py) to confirm `esp-mosaico-vibe` matches upstream and its initialized submodules (including `esp-mosaico-bsp` and `esp-mosaico-utils`) are clean and synced.
- If `esp-mosaico-vibe` is behind or a submodule drifted, **update first and rebuild**: fast-forward `esp-mosaico-vibe` (use a separate `git worktree`/clone if a shared checkout is dirty or busy; bump & commit `deps/esp-mosaico-vibe` if pinned as a submodule), sync/update submodules (`git submodule sync --recursive && git submodule update --recursive`), align `IDF_PATH` if `vibe/AGENTS.md` updated its pinned ESP-IDF SHA, back up and refresh `dependencies.lock` if needed, delete `build/sdkconfig` (not `fullclean`), **rebuild firmware and `.irisfw`**, and re-run verification (`inspect-fw`, `audit-repo`, affected host/sim/hardware checks). Never reuse a pre-update `.irisfw` after updating `vibe`.
- Record the exact `esp-mosaico-vibe`, `esp-mosaico-bsp`, `esp-mosaico-utils`, and `ESP-IDF` SHAs in the release notes/handoff. Skip updating only if the user explicitly waives it to ship an already-frozen historical build, and state that waiver in the report.

## Verify the firmware

- For a release on the latest `esp-mosaico-vibe`, use the freshly rebuilt `.irisfw` (or the already tested `.irisfw` when the user explicitly requests a frozen build). Record its SHA-256, version, and compiled partition-table hash.
- Run `inspect-fw` from [ideas_release_tool.py](scripts/ideas_release_tool.py). Check that the bundle targets ESP32-S31, is unsigned, and contains required built data images. Compare the compiled layout with the tested or supported layout when compatibility matters. Runtime-initialized data partitions may have no image.
- Use an Agent API-compatible `mosaico.py` for platform packaging. Keep the project's pinned build dependencies. Pass the Vibe checkout as `--workspace` for a standalone application. Pass `--cli` if the compatible utilities checkout is separate.
- Use `package` to generate and validate the ZIP with a firmware filename such as `firmware/my-idea-v1.2.3.irisfw`. Use `--expect-sha256` for an already tested build. The helper verifies that the packaged firmware matches the inspected bytes.

## Audit the open-source repository (ESP-IDF conventions)

Before pushing a public GitHub repository or uploading an IDEA that links to it, run `audit-repo` from [ideas_release_tool.py](scripts/ideas_release_tool.py) with `--check-urls` and satisfy ESP-IDF open-source standards:

- **Strict ESP-IDF language separation (zero mixing)**: Follow official `espressif/esp-idf` conventions—keep root `README.md` strictly pure English (`| Supported Targets | ESP32-S31 |` + `* [中文版](./README_CN.md)`, zero other CJK chars, pure-English covers under `docs/images/en/`), keep `README_CN.md` strictly pure Simplified Chinese (`| 支持的芯片 | ESP32-S31 |` + `* [English Version](./README.md)`, paired `*_CN.md` docs like `docs/build_CN.md`, `components/README_CN.md`, `CHANGELOG_CN.md`, pure-Chinese covers under `website/covers/`). Keep `website/README.md`, `website/CHANGELOG.md`, and `mosaico-ideas.json` `project.title` strictly pure in the primary locale (`zh-CN`): **never** mix Chinese+English in titles/headings (`中文 · English`, `中文（English）`), **never** put an English switcher inside Chinese `website/README.md`, **never** embed Chinese covers inside English `README.md`, and avoid decorative emojis (`🌐`, etc.) and redundant English parenthetical glosses in Chinese prose.
- **Complete ESP-IDF components & C++ compatibility**: Every component under `components/<name>/` needs `CMakeLists.txt`, `idf_component.yml` (`version`, `description`, `license`, `url`/`repository`, `targets`, pinned dependencies), `README.md`, `#ifdef __cplusplus extern "C"` guards on all public C headers (`components/*/include/*.h`), and `SPDX-License-Identifier` headers on owned `.c`/`.h` files; multi-component repos also provide `components/README.md` + `components/README_CN.md`. Register `esptool_py_flash_to_partition(flash "ui_apps" ...)` in root `CMakeLists.txt` when building `ui_apps.bin`, and rebuild after adding component manifests so `dependencies.lock` updates cleanly.
- **Zero broken links, leaks, or binary bloat**: Verify every relative Markdown link, `#anchor`, and external URL resolves; remove internal git history, legacy `evidence/` dumps, personal paths, internal hosts, and binary installers or demo videos (`.mp4`/`.mov`/`.webm`) from Git; start public repos cleanly at SemVer `v0.1.0` (`CMakeLists.txt` and `sdkconfig.defaults` synchronized).
- **App UI language check (prompt for English when Chinese-only)**: `audit-repo` inspects actual app UI/source string literals (excluding comments and `ESP_LOG*`, separate from `device.presentations.en`). When it warns that the app UI is Chinese-only, **explicitly prompt the user** to consider adding English UI support (reading `sysmeta/vibe_prefs` `lang`; see `mosaico-demo-port/references/i18n.md`) and proceed as Chinese-only only if the user confirms. Never relabel Chinese copy inside `device.presentations.en`.
- **IP, font, audio & license compliance (mandatory)**: Never trust filenames alone. `audit-repo` inspects embedded OpenType/TrueType `name` tables to catch disguised proprietary/commercial fonts (e.g., macOS `Heiti TC` / SinoType / PingFang / Microsoft / Founder fonts renamed as `NotoSans*.ttf`), checks SIL OFL 1.1 full-text & Reserved Font Name compliance, flags unattributed audio files or `CC-BY-NC` assets, flags `GPL`/`AGPL` conflicts or `LGPL` static-linking missing `THIRD_PARTY_LICENSES.md`, and flags third-party franchise/trademark project names (e.g., LEGO, Nintendo, Disney, Plants vs. Zombies, QQ Pet, Travel Frog). Never mirror third-party binary installers whose redistribution license is unclear—link the official vendor CDN instead.
- **Host drivers & companion apps**: Publish our own desktop companion installers (`.dmg`, `.zip`) in **GitHub Releases** with `SHA256SUMS.txt` and required third-party notices (`LGPL-2.1` for statically linked `libusb`)—never commit binaries to Git—and link official vendor CDNs for third-party Windows drivers.

## Prepare the listing

Use the live category and preserve the existing title, description, assets, attachments, and preferences outside the requested changes. Put the official GitHub repository (and any Releases/driver download link) in `project.external_links`. For apps that take over the board's USB-C OTG port (USB Device / USB Host), place a prominent **Returning to Vibe Mode** callout near the top of the docs. For a new release or changes to covers, text, fonts, or icons, use the [listing and assets checklist](references/docs-and-assets-checklist.md) and run visual QA on generated images. Reuse accepted assets for a firmware-only update.

- **Dynamic demo video (prompt when submitting to `mosaico.ai`)**: For a new IDEA or major UI/feature release without an up-to-date video, **prompt the user** to record a dynamic demo video from the **PC simulator**. **If the IDEA has an English UI, switch it to English before recording and make the submitted video (both on-screen UI and overlay captions) English whenever possible** — even when `default_locale` is `zh-CN` (only record in Chinese if the app has no English UI or the user explicitly requests Chinese). Show real motion and key differentiators — not a static screenshot slideshow (`1280×720 @ 30 fps` H.264 `yuv420p` + `faststart` MP4, ~20–50 s, verified with a keyframe contact sheet). Because `mosaico.ai` rejects `.gif` and the CLI ZIP only allows static images in `website.covers`, keep the MP4 in gitignored `dist/` or `build/` (never commit to Git or `mosaico-ideas.json`) and upload it through the web editor's **Images** gallery (slot 2 behind the static cover). See the [demo video guide](references/demo-video-guide.md).

## Transfer and verify

- Confirm the destination, authorization, and target account **before** any cloud write. Always inspect `account-status` (`user_id`) first; if the cached CLI credential belongs to a different account, run `mosaico.py account logout --server https://mosaico.ai` followed by `mosaico.py account login --server https://mosaico.ai` (device authorization at `https://mosaico.ai/device`) and re-verify `user_id` before uploading. Keep credentials and session data outside artifacts and source control.
- The Agent API creates or replaces a draft. Use the owner's web editor for a published listing. Use the browser capability available in the current host or hand off the page when needed. Follow the host's approval requirements and obtain any required consent before submission.
- Verify the result in the editor after saving or submitting. Report drafts and pending reviews as such. Verify the public link and the device download manifest after release approval before reporting the update as live.

Use the [release workflow](references/release-workflow.md) for CLI examples, published edits, and verification. Read the [troubleshooting notes](references/lessons-learned.md) for observed toolchain and platform issues. The [installation guide](references/install.md) covers all four supported hosts.
