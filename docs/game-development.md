# Mosaico game development entry

[Documentation index](README.md)

Prefer **Raylib Lite Engine** (`espressif2022/raylib-lite-engine`, version pinned in
`submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json`) for games. It owns
complete reference games, runtime, rendering, assets, behavior tests and Host
simulation. BSP owns product board support and peripheral examples. Native engine
examples use their own Board Manager adapters; a native build alone does not add
Iris or the retained Vibe Mode layout.

## Reading path and version

The pinned runtime version and revision live in
`submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json`. Tools and the
technical references below use that pinned revision and remain usable without a
component update. Maintain documentation in its owning repository, not the tool
cache. The online Engine repository reference is linked from the centralized
[documentation index](README.md#upstream-references); locally, `python mosaico.py game prepare --json`
returns the prepared cache root containing these paths:

| Task | Path inside prepared Engine cache |
| --- | --- |
| Structure model/view/feedback/module code and declare `game.sim.json` | `docs/game-development.EN.md` |
| Check threads, lifecycle, frame ownership, input, audio and saves | `API.md` |
| Select a complete reference game | `examples/README.md` |

## Start with a blank game

Skip Git submodule commands in an extracted ZIP. Blank game dry runs do not
fetch the Engine. Creation requires a verified cache, a configured local Engine
or a first download. Without any of these, complete design and preflight only.

Use Python 3.10+, Git 2.28+ and a Host C compiler. Install the Host dependencies
in the Python environment used to run `mosaico.py`; NumPy is needed by example
asset generators. Initialize utils and BSP; the Engine is a Registry dependency:

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python -m pip install Pillow numpy
python mosaico.py game prepare
python mosaico.py game create my_game
python mosaico.py game sim --project projects/my_game
python mosaico.py game sim --project projects/my_game --headless --frames 120
# First builds download dependencies and generate Board Manager configuration automatically.
python mosaico.py game build --project projects/my_game
```

Confirm the target device and obtain write authorization before installing.

```sh
python mosaico.py iris system-update --project projects/my_game
```

The default `game build` compiles the firmware. For this Iris-ready project,
`iris system-update --project` builds the `.irisfw` bundle and installs it.

The default `blank` template starts with a black 480×480 RGB565 surface. It
includes Host/device entry points, Iris services and the retained layout, with
no example gameplay, GSP canvas placeholder, atlas, audio or game resource partition.
Firmware uses a compatible ESP-IDF checkout (`>=6.2`, see [AGENTS.md](../AGENTS.md));
provision a blank or unverified board first as described in
[update selection](mosaico-cli.md#select-an-update-method).

## Registry runtime and pinned development tools

For Engine development only, set `dependencies.raylib` in `.mosaico.json` to your
source checkout; an invalid explicit path is an error, never a fallback. This
selects Host and blank-game tooling, not Registry examples or the firmware runtime. To compile a modified
runtime, explicitly add `override_path` to the app's Engine manifest dependency.
Normal applications retain the exact Registry pin.

Existing games are not rewritten automatically. Remove their Engine
`override_path`, pin the exact version from `raylib-toolchain.json`, point `RAYLIB_LITE_ENGINE_ROOT` at the prepared
toolchain (prefer the CLI's environment value), and regenerate Board Manager
files against that path. Do not erase old builds or source checkouts to migrate;
use a separate build directory if stale paths prevent reconfiguration.

## Start with an engine example

`game create/new` supports `shooter`, `sky-hop`, `tower-defense`, `last-zone`,
`living-worlds` and `neon-rift-rally`, plus `blank` (check
`python mosaico.py game create --help` for current templates). Examples are
downloaded from the pinned Registry version with their private `shared/` launcher
and Board, then copied into the user project. The first download needs a
compatible ESP-IDF environment (`IDF_PATH`, or `--idf-path`, `>=6.2`); a cached
example needs no SDK or network for creation. Both blank and example creation
dry runs do not download anything. Work in the generated user copy; native
examples need an Iris adapter for delivery. See
[Utils application integration](README.md#upstream-references)
(`submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`).
Use `python mosaico.py game prepare --example <name> --json` when you only want
to populate and inspect the versioned Registry example cache without creating a
project copy (`game build <example> --target iris` and named-game simulation
resolve that cache, never a source-tree example).

```sh
python mosaico.py game create my_platformer --template sky-hop
python mosaico.py game sim --project projects/my_platformer
python mosaico.py game build --project projects/my_platformer --target iris
```

The native example uses an Iris wrapper. Record the absolute `.irisfw` path
printed by the build. After confirming the target and obtaining authorization,
install that bundle from the game directory. Omit `--project` and `--skip-build`.

```sh
cd projects/my_platformer
python ../../mosaico.py iris system-update --bundle "/absolute/path/to/my_platformer-system-update.irisfw"
```

## Simulator and device checks

Host needs a C compiler and Pillow; texture/asset conversion tools also need
NumPy. Run the shared C model and RGB565 drawing rather than separate browser
game logic. Exercise relevant input, scoring, collisions, pause and restart;
use recorded input for repeatable checks. A fixed frame count alone does not
establish interactive behavior.

Check actual browser clicks, keyboard input and coordinates at the displayed size.
See [preview troubleshooting](preview-troubleshooting.md) for local/SSH connections.
Host does not cover every Scene, UI, save or audio module. Validate touch,
display, audio and performance through the [device evidence workflow](device-operations.md#live-evidence-and-next-steps);
Host timings are not device FPS.

Activating ESP-IDF may switch Python. Run `mosaico.py game sim` with the
absolute path to the Host Python that has Pillow and NumPy installed.
Design for touch first. Test press, drag, release and cancellation at the
displayed scale. If an older template accepts only track zero, compare the
browser's actual contact IDs and check that a secondary release cannot cancel
the primary contact. Check scores, pause and back controls against the R60
corners of the native 480×480 frame.
