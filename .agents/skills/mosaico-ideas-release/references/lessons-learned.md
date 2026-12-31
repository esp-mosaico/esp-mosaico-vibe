# Troubleshooting

## Workspace and CLI selection

An older Vibe pin can build firmware while its CLI cannot upload to the current Agent API. Symptoms include `Account response has no stable user ID` and obsolete draft endpoints. Choose a release-capable CLI with the required `category_id` and `/agent/projects` support. The helper checks these capabilities without switching project submodules.

For standalone IDEA repositories pass `--project` for the app and `--workspace` for the Vibe checkout. A missing `.mosaico.json` on the application root is expected in this layout. If the CLI is from a separate utilities checkout, supply `--cli` as well.

## Audit the exact tested file

The compiled partition table reflects actual offsets and detects layout changes that can be easy to miss in CSV defaults. Compare its digest and the bundle SHA-256 with hardware verification evidence. When giving a website upload a descriptive filename, copy the tested `.irisfw` byte for byte. For CLI ZIP archives, the helper changes the outer entry path and verifies that the embedded image is unchanged.

## Browser and approval state

A published listing can be edited from the owner's **My projects** page. The website may accept a same-version attachment into the edit and review workflow. Confirm final eligibility at approval using the public download and device manifest. The Agent API draft upload contract has its own version-conflict check.

If a browser's upload integration lacks file access, use its supported native file picker or hand off the exact verified file path to the user. Follow the browser's own permissions and the publisher's required consent.

## Fonts and rendering tools

- The helper defaults to Python 3.12 through `uv` for the published Pillow and FreeType wheels. On macOS, missing text shaping can require Homebrew `libraqm` (`brew install libraqm`). On Ubuntu 22.04 / older Linux distributions, the system `libraqm0` (0.7.0) lacks `raqm_get_par_resolved_direction` required by Pillow 11+; install `libraqm >= 0.9` and set `LD_LIBRARY_PATH` to its `lib` directory before running `package`. Keep the OFL license alongside a CJK font subset and check its device preview. [Listing and assets checklist](docs-and-assets-checklist.md)
- **Never subset an already pre-subsetted app UI font**: Fonts under `ui/fonts/` are often pruned to in-app strings only; using them for `subset-font` or cover rendering triggers `ValueError: The font does not cover the published text` or tofu glyphs. `ideas_release_tool.py subset-font` now pre-checks coverage and fails fast with the missing characters; download or point `--source-font` at a full SIL OFL 1.1 CJK font (such as `NotoSansCJKsc-Medium.otf`).

- **Pillow RGBA pill contrast bug**: Calling `ImageDraw.Draw(rgba_img).rounded_rectangle(..., fill=(r, g, b, 40))` directly on an `RGBA` canvas **overwrites** pixel alpha without alpha-blending; converting to `RGB` then drops alpha and turns the translucent dark pill into solid bright neon with ~1.5:1 contrast. Always draw translucent pills/panels onto a transparent `RGBA` overlay image and `canvas.alpha_composite(overlay)`, then verify WCAG >= 4.5:1 contrast in visual QA.

## ESP-IDF component manifests, C++ guards & language purity

- When adding `idf_component.yml` to individual `components/<name>/` directories in a modularized repository, always include `version`, `description`, `license`, `url`/`repository`, and `targets`, run a real `idf.py build` afterward, and inspect `git diff dependencies.lock`. Expect `direct_dependencies` and `manifest_hash` to refresh; verify zero package versions drifted before committing.
- **Strict language purity (no mixed titles, switchers, or covers)**: ESP-IDF GitHub repositories split `README.md` (pure English + pure-English covers under `docs/images/en/`) and `README_CN.md` (pure Simplified Chinese + pure-Chinese covers under `website/covers/` + paired `*_CN.md` subdocs). Meanwhile, `website/README.md` and `mosaico-ideas.json` `project.title` for a `zh-CN` listing must stay strictly pure Simplified Chinese—never mix `"中文 · English"` titles, never add an English switcher link inside Chinese `website/README.md`, and never mash Chinese+English labels onto cover graphics. `audit-repo` now enforces all of these automatically.
- **CLI account mismatch (`user_id` drift)**: Cached CLI tokens persist across sessions and may point to a test/secondary account. Always verify `user_id` via `account-status` before uploading; use `mosaico.py account logout` + `account login` (`https://mosaico.ai/device`) to switch accounts cleanly.

## USB-OTG-owning apps (`iris system-update` verification)

- Firmware that owns the board's High-Speed USB-C OTG port (such as USB Device or USB Host) disables USB Iris at runtime. After `mosaico.py iris system-update` writes 100% of the bundle and reboots into the app, the host Gateway cannot observe USB Iris acceptance and exits with `outcome_unknown` after 45 seconds. This is expected—verify success by confirming the board stays enumerated as its own USB class past the 45 s health window (no rollback to Vibe Mode) and passes a live functional test (e.g. USB Audio loopback / HID / MSC).

## GitHub Actions CI & Release pitfalls

- **macOS runner labels**: `macos-14` is retired; use `macos-latest` in GitHub Actions workflows.
- **Universal macOS static `libusb` builds**: Cross-compiling with `CFLAGS="-arch arm64 -arch x86_64"` through autoconf requires `--disable-dependency-tracking` (otherwise Clang rejects `-M` with multiple `-arch` flags).
- **Universal Mach-O `otool -L` dylib verification**: `otool -L` outputs a separate non-indented header line for each architecture slice (`(architecture x86_64):`, `(architecture arm64):`). Using `tail -n +2` falsely flags the second slice header as a non-system dylib; filter actual dylib lines with `awk '/^\t/ {print $1}'`.
- **Relative `--out` paths in packaging scripts**: Capture `CALLER_PWD="$(pwd)"` before `cd "$(dirname "$0")"` so `--out dist` resolves from the caller's working directory (CI artifact paths depend on it).
- **Linux GCC vs macOS Clang**: Ubuntu CI's GCC enforces `-Werror=format-truncation` on `snprintf` buffers that Clang on macOS silently accepts; size destination buffers conservatively (`sizeof(src) + suffix`). Keep Linux CI focused on zero-`managed_components` suites unless IDF component fetch is configured.
- **GitHub auth mismatch**: `gh` CLI's OAuth token (`gh auth status`) and SSH key (`ssh -T git@github.com`) may belong to different GitHub accounts with different org permissions (`viewerPermission`). Verify write access before pushing or triggering releases.
- **Leak-check tests**: Keep hygiene regexes generic (`/Users/|/home/|C:\\Users\\|[a-z0-9.-]+\.espressif\.cn`)—never embed a real username or internal server hostname inside a committed test file.
