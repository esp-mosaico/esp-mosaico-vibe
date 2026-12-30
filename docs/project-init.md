# Project creation and selection

[Documentation index](README.md)

A fresh workspace has no pre-created applications. This workspace requires Python 3.10+
and Git 2.28+, even if individual public tools support older versions. In a Git checkout,
initialize the workspace submodules when missing (or only `submodule/esp-mosaico-utils`
if you only want to scaffold without building yet); skip that command in an extracted ZIP.
For an environment check stop after the dry run. When the user wants a project
or an isolated creation test, creating the starter before design approval is fine.
Confirm the design before implementing actual screens, gameplay or setup flows.

```sh
git submodule update --init --recursive
python mosaico.py project init my_app --dry-run
python mosaico.py project init my_app
```

For phone-entered service keys, use `python mosaico.py project init my_app --phone-setup`
instead of the plain creation command. This creates the trusted LAN worker
and device UI and omits remote screenshot capture to protect active codes.
See [phone enrollment](vibe-settings.md#phone-enrollment-example).

The template belongs to `esp-mosaico-utils/mosaico-tools/templates/hello_world/`.
New projects are generated in `projects/my_app` by default. Creation requires no
BSP, engine, ESP-IDF or device, and does not start a Gateway. On failure, it removes
files written by that creation attempt. It refuses to overwrite an existing target
and does not automatically change the default project.

For a battery-powered Idea, check that the generated app starts and displays
[battery protection](hardware-integration.md#battery-protection). Preserve both
when replacing the sample UI or gameplay. Check older templates explicitly.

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
4. An extracted workspace can create independent Git projects without an outer
   `.git`. Keep existing apps. Without outer metadata you cannot inspect gitlinks
   or sync submodules. Use verified sources and retain revision evidence for delivery.
   With Python, Git and complete Utils, `project init` works offline. Blank
   `game create` also needs a verified Raylib Lite cache or a configured Engine
   checkout. Named examples need their source and matching tools. A successful
   dry run does not establish cache readiness. See [game setup](game-development.md).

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
| Build firmware | Compatible IDF (`>=6.2`), target dependencies and assets | Build result, version and image identity |
| Verify hardware | [Selected device](mosaico-cli.md#select-a-project-and-device) and authorization | Live identity, real input/output, sleep or display behavior |

Without hardware, use fixtures for sensor, camera and network input. Mark each
applicable check as passed, failed, unverified or not applicable. Do not claim
physical touch, power, radio or DMA results from simulation. With an empty
cache and no network, identify missing tools and continue available checks.

## Host behavior checks

From the selected Vibe root run the following on trusted Hello-derived source.
The checks compile and execute application C with simulated platform services.
No board, SDK or registry download is required. Keep the generated controller
ABI and scene bindings or adapt an equivalent host test for custom layouts.

```sh
python submodule/esp-mosaico-utils/mosaico-tools/tools/check_app.py --project projects/my_app
python submodule/esp-mosaico-utils/mosaico-tools/tools/check_app.py --project projects/my_app --scenario projects/my_app/interaction.json
```

The first command checks normal start, guard failure, bundle failure and display
failure. The second also exercises warning, countdown and charging cancellation
in both host language modes. Supply an application-specific JSON step array.
The unchanged starter accepts
`[{"expect":{"count":"00"}},{"tap":"say_hello","expect":{"count":"01"}}]`.
After replacing the demo, replace that test too. Each step taps the named
callback, advances simulated milliseconds, then compares actual text or
visibility setter values by binding. All three fields are optional per step.
For example, a countdown with a start/pause callback might use:

```json
[
  {"expect":{"clock":"25:00"}},
  {"tap":"toggle","ms":1000,"expect":{"clock":"24:59"}},
  {"tap":"toggle","ms":2000,"expect":{"clock":"24:59"}},
  {"tap":"toggle","ms":1499000,"expect":{"clock":"05:00"}},
  {"tap":"reset","expect":{"clock":"25:00"}}
]
```

Keep expected values independent of the implementation. Include the user’s
actual success and failure paths. If blocked, report the exact missing proof.
Run the native preview as well for layout, hit testing and rendering.

## First native preview

Activate a compatible ESP-IDF environment (**`>=6.2`** with `esp32s31` support;
recommended CI-verified commit: `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`).
From a fresh workspace root, run the sequence below (skip initialization/creation
if submodules and `my_app` already exist):

```sh
git submodule update --init --recursive
python mosaico.py project init my_app
python submodule/esp-mosaico-utils/mosaico-tools/skills/idf-low-noise-build/scripts/idf_low_noise_build.py --project projects/my_app doctor
idf.py -C projects/my_app --preview -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

The project-level `idf_low_noise_build.py ... doctor` checks Python, `esp32s31`,
and the application's ESP-IDF constraints without requiring the ESP-Iris host
environment (`python mosaico.py doctor` checks ESP-Iris readiness as well, so run
it when preparing live device operations after a successful
`python mosaico.py iris list --project projects/my_app` or `recover` call).

`reconfigure` resolves the app's [ESP-GSP and tool versions](mosaico-cli.md#gsp-versions)
(defined in `submodule/esp-mosaico-utils/mosaico-tools/gsp-toolchain.json` and the
template's `main/idf_component.yml`) and other component dependencies;
it does not compile the firmware. The preview builds the application's native C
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
