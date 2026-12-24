---
name: mosaico-demo-port
description: >
  Port an existing web demo, desktop C/C++ prototype, or standalone app onto ESP-Mosaico
  (ESP32-S31 / esp-mosaico-vibe) — source analysis, platform mapping, IDF integration traps,
  native 480x480 simulator parity, and board-only runtime pitfalls. Not for greenfield UI
  (use mosaico-ui) or greenfield games (use mosaico-game-development).
---

# Porting an Existing App or Web Demo onto ESP-Mosaico

Port an existing web prototype, desktop app, or third-party board demo into an ESP-Mosaico project under `projects/<name>`, verify behavior in the PC simulator first, and then validate on ESP32-S31 hardware.

```text
source analysis & layout -> device build -> simulator / host parity -> board verify -> (optional) standalone export
           §1                  §2–§3                 §4–§5                  §6–§7                  §8
```

## Scope & Delegation

- **Use this skill when** migrating an existing app (HTML/Canvas/JS, LVGL, desktop C/C++, or another ESP32 board) onto ESP-Mosaico and preserving feature/visual parity.
- **Delegate specialized steps to the owning workspace skills** instead of duplicating them:
  - Greenfield UI design/pages: `mosaico-ui` + `gsp-sim`
  - Greenfield games: `mosaico-game-development`
  - Build diagnostics: `idf-low-noise-build`
  - Device ownership, flashing, logs, recovery: `mosaico-device-operations` (and `docs/project-gateway.md`)
  - Frame rate / stutter / SRAM tuning: `mosaico-frame-perf` (and `mosaico-power` when DFS/sleep is involved)
  - Standalone Idea packaging & mosaico.ai upload (only when requested): `mosaico-ideas-release`

> **Toolchain precedence:** If any command here differs from the target `esp-mosaico-vibe` checkout's `AGENTS.md` or `docs/mosaico-cli.md`, follow the workspace. Legacy 0.1 flows (`mosaico.py install`, shared `127.0.0.1:8443`, `/v1/*` HTTP APIs, `gsp_hello`, `fetch_gspc.py`) are retired.

## §0 Ground Rules

- **Never `idf.py fullclean`** — it wipes `managed_components/*` and forces a network refetch.
- **Develop directly in `projects/<name>` by default.** Create the app with `python3 mosaico.py project init <name>` (or `game create` for games) and never hand-edit workspace framework files or submodules. Only if the user explicitly keeps a separate external upstream repository as the canonical source and syncs a temporary work copy under `projects/<name>` should you maintain dual-path parity (never edit only the work copy, never copy build outputs back, and run `diff -rq` before long builds/installs).
- **Copy without stale mtimes.** When syncing files from an external source tree, `shutil.copytree` / `copy2` preserve mtimes, so Ninja keeps stale `.o` files (silent struct-layout crashes). Use `copy_function=shutil.copy`, and delete `build/esp-idf/<component>` whenever a mismatch is suspected.
- **Never clean or commit unrelated untracked projects** in a shared `vibe` checkout. Stage only your own path and check `git diff --cached --name-only` (prefer a separate repo or `git worktree`).
- **One board per session, identified by `device_id` (not USB port).** Cables and port indices shift. Never kill another session's Gateway or open USB/serial while Gateway owns the device; coordinate through `mosaico.py iris` (see workspace `docs/project-gateway.md`).
- **Sim-first, native 480×480 frames only.** Walk every UI/interaction change through the PC simulator before flashing. Measure pixels and hit rectangles only on the simulator's native 480×480 PNG/RGB565 output — never on a scaled browser-pane screenshot.
- **Turn "feel" requests into metrics** ("倾斜太慢", "指针不跟手", "容易误触"): define a metric + host probe (§4), tune, and report before/after numbers.

## §1 Project Layout & Integration

Use the workspace's pinned Utils template and integration contract. The CLI version, Vibe Mode firmware version and workspace Git revision are independent. Record the workspace commit and submodule revisions. Read the product contract and toolchain manifests from `submodule/esp-mosaico-utils/mosaico-tools/`.

For a new GSP app, follow `docs/project-init.md` and run from the workspace root:

```bash
git submodule update --init submodule/esp-mosaico-utils
python3 mosaico.py project init my_app --dry-run
python3 mosaico.py project init my_app
```

- Preserve the generated CMake integration, SDK defaults, partition prefix and project dependency paths. Port application code into this scaffold. For games, follow `docs/game-development.md` and use `python3 mosaico.py game create`.
- For an existing app, confirm migration before editing. Follow `docs/workspace-migration.md` and compare with `mosaico-tools/templates/hello_world/`. Resolve BSP and Utils from one pinned checkout. Before including `mosaico_idf_project.cmake`, set `MOSAICO_ESP_IRIS_ROOT` to `${MOSAICO_UTILS_ROOT}/ESP-Iris` and append `"${MOSAICO_ESP_IRIS_ROOT}/components/esp_iris"` to `EXTRA_COMPONENT_DIRS`.
- Match the template's ESP-GSP dependency. Preserve lockfiles and review dependency changes. Never patch Utils or managed components to bypass pin conflicts. Reconfigure, rebuild firmware and resources, then verify rendering and input in the simulator before device validation.
- **ESP-GSP version:** Workspace pins `esp-gsp` (read exact pinned versions from `$MOSAICO_UTILS_ROOT/mosaico-tools/gsp-toolchain.json` and `.gspc_version`). A stale `pc/` build dir caches the old `GSPC_EXECUTABLE` (`incompatible GSPC GMD minor`); reconfigure or pass the matching `gspc` after upgrading.

## §2 Five Recurring Package Breakages (Check First)

1. **IDF version range vs reported version.** Pinned ESP-IDF (`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`) may describe itself as `v6.1-dev` in git while reporting **6.2.0** to CMake / Component Manager. Avoid `idf: ">=6.1,<6.2"`; use `>=6.1` and verify on the real toolchain.
2. **Missing `gsp_compiler.cmake` / `mosaico_gsp_add_ui_bundle`** or mismatched cached `GSPC_EXECUTABLE`.
3. **Missing `sdkconfig.application.defaults`** (ESP-Iris role, layout ID, Recovery contract).
4. **Host code meets `-Werror`.** Target GCC treats `int32_t`/`uint32_t` as `long` (use `PRIi32`/`PRIu32`, not `%d`/`%u`), and flags `-Werror=misleading-indentation` and `-Werror=format-truncation` (which host Clang accepts). Fix the line; never suppress per component.
5. **Missing host adapter (`components/<name>/host/` or `pc/`).** Keep board/FreeRTOS/Iris out of portable C UI code; `sim_bridge` links against your host adapter.

For partition-size warnings, check the actual image against the generated application slot. The template reserves `vibe_mode` (app/test) and installs normal apps in `main_app` (app/ota_0). Preserve the immutable prefix.

## §3 Build Environment & Traps

- **Pinned SDK (not latest `master`):** Target `esp32s31`, `Python >= 3.10`, `Git >= 2.28`, ESP-IDF at **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**. Check with `git -C "$IDF_PATH" rev-parse HEAD`.
- **`export.sh` exits 0 even when it fails** to match a venv for the active `python3`. Always verify `command -v idf.py` afterward, and never invoke `$IDF_PATH/tools/idf.py` without sourcing `export.sh` (`ESP_IDF_VERSION` is required).
- **Use the workspace low-noise runner** (keeps full logs outside `build/`):
  ```bash
  python3 <vibe>/submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py \
    --project <project-dir> --idf-path "$IDF_PATH" build
  ```
- **Offline update bundle:** `idf.py -C <project> -B <project>/build -D ESP_IRIS_PYTHON=<iris-python> system-update-bundle` (do not run `iris system-update` just to package).
- **`build/sdkconfig` is sticky and board defaults override project defaults.** Deleting a line from `sdkconfig.defaults` does not revert `build/sdkconfig`, and long-lived build dirs accumulate stray options. Always verify in `build/sdkconfig` (note: many projects put `SDKCONFIG` inside `build/`, not project root). Back up `build/sdkconfig`, delete only that file (never `fullclean`), rebuild, and diff before quoting measurements or versions.
- **Editing `idf_component.yml` re-solves transitive deps.** Back up `dependencies.lock` before `idf.py update-dependencies` (never delete it on failure). Pin versions with `==` and inspect resolved versions in the lock, not the manifest (known breaks on older pins: `espressif/mdns` 1.13.0 `-Werror=stringop-truncation`, `lvgl/lvgl` 9.6.0 with `esp_lvgl_adapter` 0.6.2, `espressif2022/bmi270` requiring `espressif/i2c_bus`).
- **Pre-check portable C with target GCC `-c` (not `-fsyntax-only`):** `-Wformat-truncation` only runs in the optimizer:
  ```bash
  riscv32-esp-elf-gcc -O3 -Wall -Wextra -Wformat=2 -Werror -I... -c <file> -o /dev/null
  ```
- **Custom font env vars** (e.g. `APP_FONT_FILE`): export for *every* `idf.py` call including `update-dependencies`. When subsetting a `.ttc`, select the face by its name table (face 0 is often JP Thin; Noto Sans CJK SC Regular is typically index 27). Rerun subsetting and glyph-warm generators after adding UI strings.
- **zsh tips:** quote globs (`'--include=*.h'`), use arrays (`SRC=(a.c b.c)`), and use `grep -F` for literal filenames (`grep -q "foo.h"` treats `.` as wildcard).

## §4 Verification, Host Probes & Baked Assets

- **Match verification depth to the app:**
  - If the project already has a host test suite, run `ctest --no-tests=error` on every change before building firmware.
  - For standard UI ports without an existing CTest harness, start with the official PC simulator (§5) and add targeted host tests only for complex portable business logic (do not invent a heavy test framework for a simple utility port).
- **Feature & UI parity checklist:** Extract a concise source-to-target feature table (screens, transitions, touch/button mapping, persistence, sensors, unsupported desktop-only features) and compare native 480×480 simulator frames page by page against the source/approved design (glyph spacing, icon silhouette, panel bounds, edge padding, round corners). See `references/ui-parity-and-orientation.md`.
- **Exercise the real input path:** Drive taps, drags, long presses, double taps, and back routes through pointer/console observers — never a test-only state setter. Keep a scripted matrix with pass counts.
- **Orientation as a state machine:** When the app rotates with gravity, map all four buckets (0°/90°/180°/270°) in one table, debounce noisy IMU transitions, verify auto-start/resume without resetting running timers, and test boundary angles + return to Home on both simulator and real IMU.
- **Optional stress audit for dense/mis-tap-prone UIs:** When investigating "误触 / 交互乱" on crowded screens, you can run a noisy-tap Monte Carlo probe (e.g. 400 taps/control at σ = 12 and 20 px on this 12.37 px/mm panel + 100 ms second-tap replay after state transitions); see `references/interaction-audit.md` (not required for simple apps).
- **Make feel-tunables `#ifndef` macros** in one header (write `18.0f`, not `18f`). Compile fast host probes with `-D...` to sweep curves before flashing.
- **Measure real gestures and real crowd density:** Log actual finger speed/direction on device before picking thresholds, isolate the subject first (park/disable distractors), then re-test at production scene density.
- **Diverging from a frozen reference:** Put overrides behind a single integer `#if` build flag in one tuning header (defaulting to the exact reference) so frozen host replays remain bit-exact without re-blessing captures.
- **Never factor a frozen oracle's duplicated primitives into shared code.** Its independent implementation *is* what proves production matches it; mirroring intended struct/constant edits is cheaper than turning tests into tautologies.
- **Check `memcmp`-based oracles & `.map` before "tidying":** Mid-enum art IDs may be indexed by `base + offset`; append new fields to struct tails or caller scratch; A/B any `default y` knob and re-run tail/peak timings before quoting them.
- **Complementary guard predicates:** Any flag disabling a clamp/safety must clear on the exact complement of its recovery predicate, plus a settled/slow escape hatch for boundary rests.
- **Prove the instrument can see a positive** before trusting a negative (e.g. display-list screenshots cannot capture GSP overlay pages; tick counters may keep incrementing while Canvas is suspended; downscaled contact sheets hide small silhouette diffs).
- **Baked text & stamps (host Pillow/numpy):**
  - Always pass `index=` for `.ttc` fonts (check the name table).
  - Keep bakes additive so untouched frozen assets keep identical bytes.
  - Fail if any baked control stamp has all-zero alpha (captured while hidden).
  - Minimum legibility on the 480×480 panel: labels ≥ 16 px.
  - Trial asset-repack layout changes in an isolated copy; stale compiled offsets crash the app.
- **Pixel-exact web ports:** See `references/web-parity-port.md`.

## §5 PC Simulator

- Use the official workspace simulator (see `docs/simulator-preview.md`):
  ```bash
  python3 mosaico.py project sim --project projects/<name> --interactive
  python3 mosaico.py project sim --project projects/<name> --headless --duration 3
  ```
- **Always capture native 480×480 PNG/RGB565 frames** for pixel assertions and hit coordinates. Browser-pane/Web preview captures are scaled and include chrome — use them only for visual observation.
- **Mask the 60 px round corners in simulator only** (radius-60 integer circle, 774 hidden px/corner; keep `?raw=1` unmasked to match device screenshots; verify actual panel bezel R60 vs R82 on the target hardware).
- **Rebuild the simulator native library after every C edit** (`cmake --build <dir>` or fresh dir); wrappers that only build when missing silently test stale code.
- **Loopback console (for custom Canvas apps):** Expose `/input`, `/orientation`, `/gesture`, `/imu`, `/state`, and a 480×480 frame endpoint only as additive diagnostics (never in product UI). Keep socket I/O non-blocking so a 460 KB frame send never stalls the bridge thread and cancels active touches. Confirm what was actually grabbed in `/state` before measuring a gesture.
- **Check for lingering listeners** after stopping a preview (`lsof -nP -iTCP:<port> -sTCP:LISTEN`) and stop only your own process.
- **Bilingual UI & release demo video:** Release `audit-repo` flags Chinese-only app UIs (wire `sysmeta/vibe_prefs` `lang` and `references/i18n.md` early when targeting bilingual releases). For `mosaico.ai` submissions, reuse this simulator to record a dynamic 16:9 MP4 showcase.

## §6 Installing & Verifying on the Board

Follow `docs/mosaico-cli.md` and `docs/project-gateway.md`. Use only `python3 mosaico.py` for device operations, including recovery. Confirm ownership and target identity before connecting. Preserve diagnostic evidence before writes.

| Situation | Command |
| --- | --- |
| Blank / unreachable board | `python3 mosaico.py recover` |
| New app, changed partition layout, UI bundle, or resources | `python3 mosaico.py iris system-update --project projects/<name>` |
| Code-only change, identical full partition table | `python3 mosaico.py iris app-update --project projects/<name>` |
| Enter Vibe Mode from running app (no install) | `python3 mosaico.py iris test enter-recovery` |
| Inspect live identity / status / logs / screenshot | `iris device-status --json`, `iris logs --snapshot`, `iris screenshot out.png --json` |

- **Omit `--skip-build` after any source change** — `idf.py build` does not refresh `.irisfw`, and a green install of a stale bundle proves nothing.
- **Hold the project Gateway** across multi-step sessions with `python3 mosaico.py iris run --project projects/<name>` in the background (it exits after 10 idle seconds when no client remains).
- **Every log path replays earlier boots.** Split `iris logs` text where uptime goes backwards (or filter Gateway `/v2/events` by newest `boot_id`). Exclude `wifi:(phy)rate:` floods before grepping `E (`.
- **Verify `ESP_LOG*` format/argument counts manually:** IDF's `-Werror` does not catch all mismatched `ESP_LOGI` varargs.
- **Use RISC-V tools** (`riscv32-esp-elf-nm`, `riscv32-esp-elf-gdb`) for ELF/coredumps — ESP32-S31 is RISC-V, not Xtensa.
- **Save `build/sdkconfig` + image size alongside every device-validation record** so results stay reproducible.
- **Remote input/screenshot limits:** Pointer RPC (`0x1001/1`) reaches only the Canvas observer (not GSP widgets) and is ~190 ms/point (send `begin` + `end` only for taps so you stay under ~0.6 s tap windows). Screenshots pause GSP and force a full redraw — exclude screenshot windows from fps/tick-gap numbers.
- **Wrapper scripts:** Always `exit $rc` with the real status (a trailing `echo` hides failure), and treat unreadable status queries as `UNKNOWN`, never "busy" or "disconnected".
- Full checklist & ROM detection tips: `references/device-bringup.md`.

## §7 Board-Only Pitfalls (Budget One Round)

- **ESP-Iris RPC stack is 4 KB** (`CONFIG_ESP_IRIS_SERVICE_STACK_SIZE=4096`), max body 1024 B (`CONFIG_ESP_IRIS_RPC_BODY_BYTES`). Never parse large structs inside the handler — copy into a mailbox and wait (≤ 1 s) on the app-state task. Check `-fstack-usage` and watch `crash_count`/`crash_limit` (crash-loop guard).
- **GSP render task stack is tight and GCC inlining grows it.** Set `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE=16384`, keep logs on it static/integer-only, diff `-fstack-usage` after features (use `__attribute__((noinline))` on heavy helpers), and log high-water marks.
- **Internal SRAM, not PSRAM, is the scarce resource.** Log free & largest block for *both* internal SRAM and PSRAM after task creation. Radio startup alone needs ~38 KB internal.
  - `CONFIG_SPIRAM_XIP_FROM_PSRAM=y` copies code, rodata, and embedded assets into PSRAM at boot — every KB of firmware/font reduces free PSRAM.
  - Switching a large baked CJK font to FreeType `DYNAMIC_FONT` saves flash/boot time but costs **~90 KB internal SRAM** (breaks Wi-Fi/I2S). Middle path: bake a corpus-derived subset (e.g. 2000 frequent hanzi, ~790 B/glyph) intersected with the font's actual cmap, or 1 subpixel phase for rare glyphs.
  - Never set global `FREERTOS_PLACE_TASK_STACKS_IN_EXT_RAM` (cache-freeze rule); move specific compute stacks via `xTaskCreateWithCaps(..., MALLOC_CAP_SPIRAM)`.
  - Allocate big PSRAM buffers at boot or in bands (PSRAM fragments).
  - Keep large device buffers allocated in PSRAM on demand rather than as static internal BSS (which silently evicts fast render scratch).
- **Baked fonts render missing glyphs blank.** Gate every UI and runtime-generated string on host against the baked style's glyph set.
- **Boot-path `ESP_ERROR_CHECK` destroys its own coredump** when it aborts into Recovery. Log and return from init failures so ESP-Iris stays reachable.
- **Device-only code in shared input paths needs a host twin** fed repeated-DOWN panel poll sequences (avoids drag/long-tap bugs invisible to host tests).
- **Match touch-stall timeout to slowest legitimate frame** (e.g. > 500 ms cancel if menu transitions take 200–350 ms; clamp app step separately). Keep touch driver/pins in `esp-mosaico-bsp` (`bsp_touch_new`); put other I2C devices on `bsp_i2c_get_handle()`.
- **Knocks & haptics:** BMI270 barely feels finger taps (0.00–0.03 g); detect knocks at touch-down and withdraw on slide/long hold. Time motor pulses with `esp_timer` (not 10 ms `vTaskDelay`), and mask IMU during self-vibration. Only bump the "something changed" generation counter when a sensor sample changes visual state.
- **Runtime image codecs:** Prebuilt `gsp_codec_png` can fail on S31 RGBA icons (`Inflate failed: status=-3`); QOI works (clear `data[13]`). Set `ESP_GSP_FIELD_DEFAULT_DYNAMIC_IMAGE_SLOTS` ≥ materialized runtime row images (`AUTO` counts authored images only).
- **No RTC battery & persistent storage across app switches:** Time survives soft reset, not power-off (provide `settimeofday` + NVS). Reuse Vibe Mode Wi-Fi/shared keys via `mosaico_shared_get()` (`sysmeta/shared`) and system prefs (`brightness`/`lang`/`timeout`/`haptics`) as **`u32`** read-only from `sysmeta/vibe_prefs`. Store small app-owned KV in the default **`nvs` partition (`0x200000`, 64 KB)** under a unique namespace (`≤ 15` chars) and keep `0x200000`/`0x10000` unchanged so data survives reboots and switching Ideas; put large saves/files on **SPI NAND (`/nand/<app>/`)**. **Never erase/format `sysmeta`** (it holds boot intent and ESP-Iris pairing). Also remember NVS survives every install — inspect saved state before debugging odd behavior. Full rules & C example: `references/storage-and-camera.md`.
- **Noisy radios & dual-radio DMA:** Real Wi-Fi scans arrive 1.5–2.5 s apart (use ~10 s "lost" hysteresis and ~2 dB sort hysteresis). Wi-Fi + NimBLE simultaneously exhausts internal DMA — run only the active page's radio, start GSP before radios, place queues in PSRAM, and profile driver NVS costs before changing configuration.
- **Shared I2C bus:** Short timeouts (20 ms) + 20 Hz polling beside touch can wedge I2C (`clear bus failed`); use BSP blocking transfers and avoid tight polling.
- **CO5300 QSPI display constraints:** A 480×480 RGB565 full frame is 460,800 B (~23.0 ms raw wire time at 40 MHz 4-bit QSPI, ~43.4 fps theoretical bus ceiling; under 60 Hz `TE_SYNC` full-frame transfers, actual fps depends on TE pacing, compose buffers, DMA path, partial refresh, and CPU clock — typical full-frame apps measure ~20–30 fps, not a fixed ~25 fps hardware cap). Partial QSPI updates require `x` and `width` to be **4-pixel aligned** (handled by the official `app_display` `render_alignment = {.x_pixels = 4, .width_pixels = 4}`; preserve this if customizing the display path). Raise `CONFIG_ESP_GSP_DIRTY_RECT_CAPACITY` (up to 32) *only* when measurements show the cap triggers full-frame fallback; otherwise more tiny rects can slow `draw_us`.
- **Lazy drivers log on first use, not boot** — search full capture. Log at least the first error on `(void)driver_call()`.

## §8 Optional: Exporting a Standalone Repo & Cutting a Release

Only run this section when the user asks to publish, open-source, or cut a standalone release repository (a local port running in `projects/<name>` does not require exporting a separate repo, CI, or tagging). For `mosaico.ai` packaging/upload, hand off to `mosaico-ideas-release`.

1. **Export cleanly:** Use `git archive <ref> <path> | tar -x` (or `rsync -a --exclude 'build*/' --exclude 'managed_components/'` if untracked; snapshot to a tarball first). Carry over a `.gitignore` covering `build*/`, `managed_components/`, `sdkconfig`, `.gateway/`, `.codex-runs/`.
2. **Prove self-containment outside the workspace:** Host builds do not run IDF. Copy the tree outside the workspace without `build/` and `managed_components/` (hide `~/.cache/esp-mosaico` via `HOME`/`XDG_CACHE_HOME` if testing tool resolvers), run a real device build, and compare `build/config/sdkconfig.h` and `build_components` in `project_description.json`. Explain any image-size delta.
3. **Cut a version (`x.y.z`) when authorized:**
   - Record workspace, Utils, BSP and SDK revisions before building and recheck them before packaging. Keep source and firmware tied to the same commit.
   - Bump `CONFIG_APP_PROJECT_VER` in `sdkconfig.defaults`, `project(<name> VERSION x.y.z)` in `CMakeLists.txt`, and `README` together. Regenerate `build/sdkconfig`, rebuild, and confirm `strings build/<name>.bin | grep -x x.y.z`.
   - Re-run existing host tests (if present), audits, and target build with IDF exported. Diff changed reference screenshots.
   - Commit, tag, and push only when authorized (never `--force` or move a pushed tag). Fresh-clone the tag outside the workspace and verify the build before announcing.
4. **CI & Ideas delivery:** When adding CI, run existing host tests with `--no-tests=error` and leave firmware out unless an ESP32-S31-capable IDF image is configured. For Ideas packaging/upload, use `mosaico-ideas-release` and `docs/mosaico-cli.md`.


## References

- `references/device-bringup.md` — build/install commands, boot-log contract, first-run checklist, ROM detection.
- `references/ui-parity-and-orientation.md` — design-to-native-frame checklist, parity, interaction matrix, IMU orientation.
- `references/interaction-audit.md` — host mis-tap audit, 480×480 layout rules, board tour notes.
- `references/web-parity-port.md` — pixel-exact web page porting.
- `references/i18n.md` — bilingual (ZH/EN) C UI lookup, wrapping, and layout checks.
- `references/audio-haptics.md` — licensed audio sourcing, baking, BSP vibration patterns, host tests.
- `references/storage-and-camera.md` — persistent storage (`sysmeta` Vibe Mode NVS reuse & safety rules, default `nvs` `0x200000`, SPI NAND LittleFS), no auto-format policy, hardware JPEG photo path.
- Performance, stutter, SRAM/PSRAM, PIE/PPA, and RGB565 dithering: profile in the host and device builds.
