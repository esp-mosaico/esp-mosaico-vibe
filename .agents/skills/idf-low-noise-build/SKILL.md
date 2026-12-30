---
name: idf-low-noise-build
description: Run low-noise ESP-IDF builds while preserving complete logs and extracting bounded compiler, linker, CMake, Ninja, and partition-size diagnostics. Use for 编译固件、构建失败、打测试固件, idf.py build requests, ESP-IDF compilation failures, warning summaries, build artifact verification, or targeted inspection of stored build logs. Do not use for fresh ESP-IDF installation, flashing, serial monitoring, OTA, or device recovery.
---

# IDF Low-Noise Build

Resolve workspace paths from the selected Vibe checkout or `ESP_MOSAICO_VIBE`.
Read bundled references and scripts relative to this skill. Keep an external
application’s path separate and pass it explicitly when using the Vibe CLI.

Use the runner pinned in `submodule/esp-mosaico-utils/mosaico-tools`. Resolve the
utilities submodule from the workspace root and invoke the pinned runner directly.

```text
python3 <workspace>/submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py
```

On Windows, use `python` or `py -3` if `python3` is unavailable.

## Prepare the build

Read the repository's `AGENTS.md` for the ESP-IDF compatibility policy (minimum version,
target support, and recommended CI-verified commit).
Resolve the ESP-IDF installation in this order: explicit `--idf-path`, `IDF_PATH`, active
`idf.py`, then `build/project_description.json`. If resolution is missing or conflicting,
record the unresolved environment as a build prerequisite; do not guess a release or install path.
Run `doctor` before the first build in a workspace to check Python compatibility, support for
the configured target (`esp32s31`), and the declared `dependencies.idf` constraints of the
application and Vibe Mode when included in the build. Do not replace an unsupported target
with a similar chip.

```bash
python3 <runner> --project <project-dir> doctor
```

For CI parity or exact issue reproduction, also compare the checkout revision against the
recommended CI-verified commit in `AGENTS.md`:

```bash
git -C <idf-path> rev-parse HEAD
```

Cached paths, `build/project_description.json`, and `doctor` alone do not prove an exact
commit match when strict CI parity is required.

## Build with bounded output

Run the normal incremental build:

```bash
python3 <runner> --project <project-dir> build
```

The runner exports the selected ESP-IDF environment via `idf_tools.py export --format key-value`
(no manual `export.sh`, `export.bat`, or `export.ps1` activation required) and then invokes the
original `idf.py build`.
It does not replace CMake/Ninja, change job parallelism, or disable ESP-IDF incremental builds.
It redirects combined stdout/stderr to a per-run `raw.log`, writes an ANSI-free `clean.log`,
and prints only a summary. On failure it prints the earliest recognized root-cause excerpt.

Do not run `fullclean` merely to fix connectivity or a routine compile error. Only after explicit
user approval, use:

```bash
python3 <runner> --project <project-dir> build --fullclean
```

## Diagnose progressively

Use only as much stored evidence as necessary:

```bash
# Reproduce the bounded diagnostic from the latest run
python3 <runner> --project <project-dir> inspect --run latest

# Search selected context without dumping the log
python3 <runner> --project <project-dir> inspect --run latest \
  --grep "undefined reference" --context 4

# Read the complete clean log only when bounded evidence is insufficient
python3 <runner> --project <project-dir> inspect --run latest --full
```

Use `analyze --log <path>` to diagnose a pre-existing build log without running ESP-IDF.
Do not use `tee`, a broad `tail`, or raw `idf.py` output as the normal agent path.

## Judge the result

Treat a build as successful only when the runner returns zero and reports
`IDF LOW-NOISE BUILD: OK`.
Report the concise status, warning count, primary `.bin` or `.elf` artifact when present, and
absolute raw-log path. On failure, report the detected category, error, bounded context, and log
path. Preserve the complete run directory under `.codex-runs/idf-low-noise-build/` for later
inspection.
Keep logs outside `build/` so an approved `fullclean` cannot delete the evidence it is producing.

The build workflow ends with artifacts or failure diagnostics. Board configuration,
flashing, monitoring, OTA, crash capture and device recovery are outside its scope.
