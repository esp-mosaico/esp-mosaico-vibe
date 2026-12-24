# Device Operations for Performance Rounds (0.2 Flow)

Use the consuming `esp-mosaico-vibe` workspace's `python3 mosaico.py` and `.agents/skills/mosaico-device-operations` for ownership, target selection, takeover, and recovery.

> **Retired 0.1 scripts/paths (removed):** shared `127.0.0.1:8443` Gateway, `/v1/*` HTTP endpoints, `mosaico.py install`, `gw_private.sh` (`--no-discover-usb`), `install_guarded.sh`, `board_play.py`, `version_snapshot.sh`, and direct `sqlite3` edits on `gateway.sqlite3`.

## 1. Fast Build -> Flash -> Measure Loop

Confirm `IDF_PATH` matches pinned commit `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe` (`git -C "$IDF_PATH" rev-parse HEAD`):

```bash
cd <vibe>

# 1. Inspect ownership passively
python3 mosaico.py iris status --all --json
python3 mosaico.py iris list --details --json

# 2. Build and install (OMIT --skip-build after any source change)
python3 mosaico.py iris system-update --project <project-dir> --device-id <id> --json
# Use `iris app-update` only for code-only changes with an identical full partition table.

# 3. Hold the per-project Gateway across commands (exits after 10 idle seconds otherwise)
python3 mosaico.py iris run --project <project-dir> > gw.log 2>&1 &

# 4. Verify live identity (same Device ID, NEW Boot ID, firmware SHA == ELF SHA-256)
python3 mosaico.py iris device-status --project <project-dir> --json
shasum -a 256 <project-dir>/build/<app>.elf

# 5. Capture retained + current logs and summarize the newest boot only
python3 mosaico.py iris logs --project <project-dir> --snapshot \
  | python3 <skill>/scripts/perf_windows.py
# For same-boot A/B summaries:
python3 mosaico.py iris logs --project <project-dir> --snapshot \
  | PHASES=base,cand BASE=base python3 <skill>/scripts/perf_windows.py ab
```

Set `TAG_PREFIX=<prefix>` (or `--prefix <prefix>`) if your profiler logs use a prefix other than `fy`.

## 2. Offline Bundle Build (Without Flashing)

```bash
idf.py -C <project-dir> build                                  # never fullclean
idf.py -C <project-dir> -B <project-dir>/build \
  -D ESP_IRIS_PYTHON="<esp-iris-runtime-python>" \
  system-update-bundle
```

## 3. Rules That Prevent Fake Performance Numbers

- **A green install is not proof of new code.** `idf.py build` does not refresh `.irisfw`, and `--skip-build` reuses the old bundle. After any edit omit `--skip-build` and confirm `firmware_sha256 == shasum -a 256 build/<app>.elf`.
- **Keep canonical source and generated work copy in sync** (if your app copies into `vibe/projects/<name>`): run `diff -rq` before every build, including after reverts.
- **Exclude screenshot windows from fps.** `mosaico.py iris screenshot out.png --json` pauses/holds the frame pipeline; inspect the saved PNG directly, never a Web Workbench screenshot.
- **Read only the newest boot.** Every log command replays retained history first; `perf_windows.py` splits plain-text logs when uptime resets and filters JSON `events` by the newest `boot_id`.
- **Do not kill another project's Gateway.** If another project owns the board, use `mosaico.py iris takeover start --project <project-dir> --device-id <id>`.
- **On timeout or disconnect**, query `mosaico.py iris operation-status <op-id> --json` before retrying — never start a competing write.
- **Check `CONFIG_APP_PROJECT_VER` and save `build/sdkconfig`.** `build/sdkconfig` retains old values across builds; delete only `build/sdkconfig`, rebuild, and diff before quoting numbers or tagging a checkpoint.
- **Disable the profiler, probes, and A/B switches** before building clean firmware to archive or release (the profiler costs ~3%).
- **Record clean checkpoints in Git** (commit + annotated tag + saved `.irisfw` / `.elf` / `build/sdkconfig` SHA-256 outside the Git source tree).

## 4. Shell Traps

- `ctest | tail` hides failures; capture `$?`, enable `set -o pipefail`, and pass `--no-tests=error` (a misspelled `-R` exits 0 otherwise).
- `grep -c` exits 1 on zero matches; use `|| true` or print counts separately.
- Wrapper scripts must `exit $rc` with the real status (a trailing `echo` returns 0).
- In `zsh`, quote globs (`'--include=*.c'`) and avoid unquoted `echo =====`.
