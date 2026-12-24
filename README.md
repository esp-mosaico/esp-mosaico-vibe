# ESP-Mosaico Vibe

[简体中文](README_CN.md)

A get-started workspace for developing ESP-Mosaico applications with an AI coding
agent. The repository supplies the CLI entry, workspace settings, documentation
and Agent guidance. Utils and BSP use pinned submodules; Raylib Lite Engine uses
a Registry component dependency. Applications are created on demand.

## Start with AI

Open this folder in your coding agent. Try one request:

- “Make a weather clock using my saved Wi-Fi. Show me a PC preview first.”
- “Port my HTML timer to the device and compare the controls with the original.”
- “Can I take photos and save them to NAND? Check the required modules first.”

Choose a [development workflow](docs/development-workflow.md) for games, hardware,
testing, installation or Ideas releases. The manual steps below start a new app.

## Create an application

This workspace requires **Python 3.10+** and **Git 2.28+**. Firmware builds use ESP-IDF `master`
at **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`** for `esp32s31`.
Creation does not require ESP-IDF, a board, BSP or the game engine.
Use `python3` in the commands below if your system has no `python` command.

```sh
git submodule update --init submodule/esp-mosaico-utils
python mosaico.py project init my_app
```

This creates `projects/my_app` from the utils-owned Hello World template without
changing the default project. Each app gets an independent Git repository and
quality-check configuration. `--dry-run` writes nothing; existing targets are
never overwritten. See [project creation](docs/project-init.md).

Use **Vibe Mode** for device installation and maintenance, and **ROM Download Mode**
for low-level flashing. See [device modes](docs/device-modes.md) for their purposes,
buttons and commands.

For connected apps, [configure Wi-Fi once in Vibe Mode](docs/vibe-settings.md).
The template reads the saved credentials. Your network service establishes the connection.

## Preview and install

```sh
git submodule update --init submodule/esp-mosaico-bsp
# Activate the pinned ESP-IDF environment; resolve dependencies for native preview.
git -C "$IDF_PATH" rev-parse HEAD
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

GSP preview builds the shared native C UI using the pinned ESP-GSP version (see `submodule/esp-mosaico-utils/mosaico-tools/gsp-toolchain.json`); it does not require
a complete firmware build. See the [complete first-preview steps](docs/project-init.md#first-native-preview).
After design confirmation, find and fix UI rendering and interaction problems
in the simulator first, then validate on hardware; see [the workflow](docs/project-init.md).
For the first installation on a blank or unverified board, run `python mosaico.py recover`,
then `python mosaico.py iris system-update --project projects/my_app`.
Use `iris app-update` only for code changes with the same complete partition table
and resources. Device operations always go through the product CLI.

## Workspace ownership

| Source | Integration | Maintains |
| --- | --- | --- |
| This workspace | Current repository | Entry, configuration, Agent workflows, consumer integration checks |
| [utils](https://github.com/esp-mosaico/esp-mosaico-utils/tree/6dd96954673960832a04c0d0b315a72cff4a69e6) | Pinned submodule | CLI, Recovery acquisition/staging, shared application components and Hello World template |
| [BSP](https://github.com/esp-mosaico/esp-mosaico-bsp/tree/92216013548b15d39ee760a7fe7cd3d86a55f2f3) | Pinned submodule | Product board support and peripheral examples |
| [Raylib Lite Engine](https://github.com/espressif2022/raylib-lite-engine) | Pinned Registry component (see utils' `raylib-toolchain.json`); Host tools and examples downloaded on demand | Game runtime, complete reference games, Board adapters and Host simulator |

Prefer Raylib Lite Engine for games, create a blank game or an engine example, and validate
visuals and gameplay in its simulator first; see the [game entry](docs/game-development.md).
IDF resolves the Engine runtime component. `python mosaico.py game prepare` downloads
and verifies pinned Host tools; `game prepare --example <name>` downloads Registry examples.
Hello World and blank games use
relative references: move or clone the whole workspace, initialize its pinned
dependencies and rebuild. Single-application export and old workspace path
compatibility are outside this layout. See [migration notes](docs/workspace-migration.md).

Shared [Espressif MCP configuration](docs/mcp-servers.md) connects Codex, Claude Code
and Cursor to ESP Pilot and the ESP Component Registry.

Start with the [documentation index](docs/README.md). Agents follow [AGENTS.md](AGENTS.md)
and the [skill index](.agents/skills/README.md). For ongoing observation,
`python mosaico.py iris run --project projects/my_app` prints the Gateway Web
workbench URL; see the [Gateway guide](docs/project-gateway.md).
