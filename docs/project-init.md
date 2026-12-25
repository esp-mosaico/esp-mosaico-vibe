# Project creation and selection

[简体中文](project-init_CN.md) | [Documentation index](README.md)

A fresh workspace has no pre-created applications. This workspace requires Python 3.10+
and Git 2.28+, even if individual public tools support older versions. Initialize only
utils to create an application:

```sh
git submodule update --init submodule/esp-mosaico-utils
python mosaico.py project init my_app --dry-run
python mosaico.py project init my_app
```

The template belongs to `esp-mosaico-utils/mosaico-tools/templates/hello_world/`.
New projects are generated in `projects/my_app` by default. Creation requires no
BSP, engine, ESP-IDF or device, and does not start a Gateway. On failure, it removes
files written by that creation attempt. It refuses to overwrite an existing target
and does not automatically change the default project.

`project sim` discovers the component's scene and Host backend. Older root
`ui/main.json` and `pc/` layouts remain supported. For `project sim` any of `--scene`, `--scene-only`,
`--frames`, `--fps` or `--dump-ppm` selects scene rendering without application
C callbacks. Use these for visual inspection only. For behavior and video,
use the native backend below and verify a real input changes state. The
[game simulator](game-development.md) has different options.

Project selection follows this order: explicit `--project`, the current project,
a valid user-configured default project, then the sole created project. With no
projects, the CLI prompts you to create one; with multiple projects, it requires
a selection. Application selection excludes the Recovery staging project. Explicit `--project` paths
are resolved relative to the calling directory. You can invoke the entry point
from any nested directory in the workspace, or select a workspace with
`--workspace PATH`.

## Workspace and offline dependencies

Locate `.mosaico.json` and `mosaico.py` first. Design and source reading need no CLI.
The submodule initialization below applies only to Git workspaces.

1. Inspect `git submodule status`. For initialized dependencies run
   `git -C <path> status --short` and compare `git rev-parse HEAD:<path>`,
   the index and checkout HEAD. Preserve staged pointer changes.
2. Prepare only required dependencies. For existing local commits prefer
   `git submodule update --init --no-fetch <path>`. Offline, use only verified
   local repositories for missing clones. Report unavailable paths and SHAs.
   Keep pin restoration separate from upgrades. Preserve branches, edits and
   untracked files. Isolate conflicts in a separate checkout. Never force
   checkout, clean files or switch to remote tips as a routine repair.
3. Relative URLs on forks and local clones can resolve to missing siblings.
   Check `.gitmodules`, origin and local submodule URLs. Scope any verified
   source override to the operation and verify the resulting revision.
4. Source ZIPs lack Git metadata. Preserve apps and use a full release archive
   or a matching checkout alongside them. Avoid mixing unverified sources.
   A full archive supports scaffolding. Source delivery still needs Git evidence.

With Utils ready, verify scaffolding via `python mosaico.py project init my_app --dry-run`.
Stop there for diagnostics. Missing SDK checks in doctor do not block scaffolding.

## Select a stage

Reuse the selected project and engine. Resolve ambiguous targets before changes.
Run `python mosaico.py doctor` for host diagnostics when needed. Report the
first missing prerequisite for the requested stage and what still works offline.

| Goal | Minimum path | Evidence |
| --- | --- | --- |
| Agree on design | Reference, mockup or existing design | Approved appearance and interaction, no build claim |
| Create an app | Python, Git and Utils | New project path, no device required |
| Test portable logic | Existing host tests and fixtures | Inputs and expected state, including failure paths |
| Preview GSP | [First native preview](#first-native-preview) below | Native frames and actual callbacks |
| Preview gameplay | [Game guide](game-development.md#start-with-a-blank-game) | Game simulation and browser input |
| Build firmware | Pinned IDF, target dependencies and assets | Build result, version and image identity |
| Verify hardware | [Selected device](mosaico-cli.md#select-a-project-and-device) and authorization | Live identity, real input/output, sleep or display behavior |

Without hardware, use fixtures for sensor, camera and network input. Mark each
applicable check as passed, failed, unverified or not applicable. Do not claim
physical touch, power, radio or DMA results from simulation. With an empty
cache and no network, identify missing tools and continue available checks.

## First native preview

Activate ESP-IDF at exactly `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe` for
`esp32s31`; do not follow the latest `master`. From a fresh workspace root,
the complete sequence is below. Skip creation if `my_app` already exists:

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python mosaico.py project init my_app
git -C "$IDF_PATH" rev-parse HEAD
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

`reconfigure` resolves the app's [ESP-GSP and tool versions](mosaico-cli.md#gsp-versions)
and other dependencies. It does not compile the firmware. The preview builds the application's native C
backend in `build-sim/` and obtains the matching GSP tools automatically. A host C
compiler, CMake and network access for uncached downloads are required. A full
firmware build is needed for device delivery, not for this first preview.
For a bounded smoke run, replace `--interactive` with `--headless --duration 3`.
This runs C callbacks; scene-only rendering is not equivalent.
For local/SSH browser access, see [preview troubleshooting](preview-troubleshooting.md).

Prefer GSP for UI applications. After design confirmation, use the simulator to
find and fix layout, clipping, resource display, click feedback, page transitions,
timers and state changes. Re-run the affected flows before device validation.
Simulation must run the native C UI and interaction logic shared with the device;
static screenshots do not replace interaction checks. Start diagnosis on hardware
only for issues that depend on real hardware or behavior the simulator does not
cover, and state the remaining validation gaps.


For installation and physical checks see [device modes](device-operations.md).
