# Device bring-up with the pinned workspace

> Follow the workspace AGENTS.md, docs/mosaico-cli.md and docs/project-gateway.md. Check the installed CLI flags with `--help`. Preserve the selected device identity through reconnection.

## 1. Environment and build

- Target chip: `esp32s31`. Pin `IDF_PATH` to the workspace's required commit (`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`), not arbitrary `master`. Verify with `git -C "$IDF_PATH" rev-parse HEAD`.
- Prefer the pinned low-noise build runner over raw `idf.py` output (keeps `raw.log` / `clean.log` outside `build/`):

```bash
RUNNER="<vibe>/submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py"
python3 "$RUNNER" --project projects/<name> --idf-path "$IDF_PATH" doctor
python3 "$RUNNER" --project projects/<name> --idf-path "$IDF_PATH" build
```

- Never run `idf.py fullclean` (deletes `managed_components/*`) or bare `idf.py flash` (can overwrite Vibe Mode at `0x20000`).
- Cross-check portable C sources with the target RISC-V compiler using `-c` (not `-fsyntax-only`, which skips `-Wformat-truncation` in the optimizer):

```bash
GCC=$(ls -d ~/.espressif/tools/riscv32-esp-elf/*/riscv32-esp-elf/bin/riscv32-esp-elf-gcc | tail -1)
"$GCC" -O3 -Wall -Wextra -Wformat=2 -Werror -I<inc> -c <file.c> -o /dev/null
```

## 2. Ownership and safe writes

Every project runs its own shared Gateway (exits 10 s after its last client). Never kill another session's Gateway or open `/dev/cu.usbmodem*` directly while Gateway owns it.

```bash
cd <vibe>
# Passive host/ownership check (does not start a Gateway or claim a board)
python3 mosaico.py iris status --all --json
python3 mosaico.py iris list --details --json

# New app, partition layout change, or external resource change (ui_apps, etc.)
python3 mosaico.py iris system-update --project projects/<name> --device-id <id> --json

# Code-only update whose full partition table matches the board
python3 mosaico.py iris app-update --project projects/<name> --device-id <id> --json

# Blank/unverified device, or unreachable normal + Vibe Mode (uses reviewed Recovery bundle)
python3 mosaico.py recover --hardware-mac <mac>
```

- Omit `--skip-build` after any source change (`idf.py build` does not refresh an existing `.irisfw`).
- Never suppress `partition_layout_mismatch` by editing the partition table; switch to `iris system-update`.
- On disconnect or wait timeout, inspect `mosaico.py iris operation-status <op-id> --json` (and `operation-reconcile` if supported) before retrying — never fire a competing write while the outcome is unknown.
- Keep an independent foreground client (`python3 mosaico.py iris run --project projects/<name>`) when doing multi-step debugging so the project Gateway retains its device ownership.

## 3. Reading the device

Product builds use High-Speed USB OTG (no default serial console). Keep logs and screenshots on the official CLI:

```bash
python3 mosaico.py iris device-status --project projects/<name> --json
python3 mosaico.py iris logs --project projects/<name> --snapshot > boot.log
python3 mosaico.py iris screenshot device.png --project projects/<name> --json
python3 mosaico.py iris memory --project projects/<name>
python3 mosaico.py iris crash --project projects/<name> --archive
```

- **Every log path replays retained history.** Split on ESP-IDF uptime resets and inspect the newest boot only. Filter out noisy `wifi:(phy)rate:` lines before grepping for `E (`.
- Verify `firmware_sha256` from `iris device-status --json` matches `shasum -a 256 build/<app>.elf`, plus same `device_id` and a new `boot_id` after an actual reboot.
- Inspect the saved `device.png` directly — never screenshot the Web workbench for pixel evidence.
- Note: taking a screenshot pauses/holds the frame path and forces a redraw; never quote fps from a window containing a screenshot.

## 4. ROM Download Mode notes (macOS & recovery fallback)

Manual ROM entry is the last resort (only when `recover` asks for it or the board cannot boot normal/Vibe Mode):
- Power off → hold **BOOT** (left of USB-C) → press **POWER** → release BOOT (black screen is normal).
- On macOS, detect ROM mode with `ioreg -p IOUSB -w0 -l` (`idVendor 12346` / `0x303a`, `idProduct 32` / `0x0020`, serial = MAC) or pyserial `list_ports.comports()`. `system_profiler SPUSBDataType` can return empty in non-interactive shells.
- A board in ROM mode vanishes from normal Iris lists; that is expected, not a Gateway fault.
- Use only `python3 mosaico.py recover` for provisioning or recovery. Follow the reviewed bundle selection in `docs/mosaico-cli.md`.
- Treat an unreadable status query as `UNKNOWN`, never "idle" or "disconnected".

## 5. Essential boot logs and first-run checklist

Emit once at boot (and log + return on init failures instead of `ESP_ERROR_CHECK` aborting into Recovery and erasing the coredump):
- Free internal SRAM + largest contiguous block **after** task creation (radio alone needs ~38 KB).
- Free PSRAM + largest contiguous block, plus which memory each big scratch/buffer actually received.
- GSP render task stack high-water mark (set `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE=16384`).
- Periodic perf window (fps, tick/build avg & max, interval max) — once per ~5 s, never per frame.

First-run checklist:
1. All tasks created with healthy internal SRAM headroom; zero `No free image slot` / `Inflate failed` errors.
2. Finger tap (not injected gesture) gives one clean down/up with small drift; touch comes from the workspace BSP (`lcd.touch`).
3. IMU axes verified against real board orientation (fix sign in Kconfig, not ad-hoc code).
4. Check NVS — saved settings survive every install and can masquerade as bugs.
5. Target-app behavior verified on the panel by a human (upload/reconnect alone is not acceptance).
