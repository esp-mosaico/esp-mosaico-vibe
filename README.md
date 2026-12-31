# ESP-Mosaico Vibe

[简体中文](README_CN.md)

A workspace for developing ESP-Mosaico applications and games with an AI coding
agent. It provides the `mosaico.py` CLI entry, workspace settings, documentation,
and Agent skills. Utils and BSP are pinned submodules; Raylib Lite Engine is
resolved from the ESP Component Registry.

## Verify a full source archive

Maintainers can generate the ZIP and checksum with the Full workspace source archive workflow.
Check the ZIP SHA-256 against a trusted release before extraction. In a new
directory run `python3 tools/workspace_archive.py --verify .` to check the
listed files. The inventory alone cannot authenticate a download. The archive
includes pinned Utils and BSP. Supply Python and Git separately. SDKs, Registry
components and tool caches are separate. Source delivery requires Git history.

## Get the workspace

Open an existing checkout directly. For a fresh Git checkout run

```sh
git clone https://github.com/esp-mosaico/esp-mosaico-vibe.git
cd esp-mosaico-vibe
```

GitHub source ZIPs omit Git metadata and submodule contents. Clone alongside
the extracted tree and preserve user projects. If a release provides a
`*-full.zip`, extract it separately and skip submodule initialization.
When GitHub is unreachable check local copies and configured trusted mirrors.
See [project setup](docs/project-init.md).

## Start with AI

Open this folder in your coding agent. Try one request:

- “Make a weather clock using my saved Wi-Fi. Show me a PC preview first.”
- “Port my HTML timer to the device and compare the controls with the original.”
- “Can I take photos and save them to NAND? Check the required modules first.”

Choose a [development workflow](docs/development-workflow.md) for games, hardware,
testing, installation or Ideas releases. The manual steps below start a new app.

## Create an application

Requirements: **Python 3.10+**, **Git 2.28+**, target **esp32s31**, and a compatible
ESP-IDF checkout (**`>=6.2`** with `esp32s31` support; recommended CI-verified commit:
**`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**).
Use `python3` if your system has no `python` command.

```sh
git submodule update --init --recursive
python mosaico.py project init my_app
```

> Using a Git mirror or SSH-only setup? Override the `esp-mosaico` prefix without editing `.gitmodules`:
> `git -c url.<mirror-or-ssh-prefix>/.insteadOf=https://github.com/esp-mosaico/ submodule update --init --recursive`
> (for an existing checkout after pulling `.gitmodules` updates, run `git submodule sync --recursive` first).

This creates `projects/my_app` (an independent Git repo from the Hello World template)
without changing the default project. Creating a project requires no ESP-IDF, board,
or hardware. See [project creation](docs/project-init.md).

Use **Vibe Mode** for device installation and maintenance, and **ROM Download Mode**
for low-level flashing. See [device modes](docs/device-operations.md) for their purposes,
buttons and commands.

For connected apps, [configure Wi-Fi once in Vibe Mode](docs/vibe-settings.md).
The template reads the saved credentials. Your network service establishes the connection.

## Preview and install

Activate your ESP-IDF environment, resolve component dependencies once, then preview
the shared native C UI in the PC simulator before flashing hardware:

```sh
idf.py -C projects/my_app --preview -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

GSP preview builds the app's native C backend without a complete firmware build.
See [first preview](docs/project-init.md#first-native-preview) and
[GSP version selection](docs/mosaico-cli.md#gsp-versions).
After design confirmation, find and fix UI rendering and interaction problems
in the simulator first, then validate on hardware; see [the workflow](docs/project-init.md).

When ready to run on the board, always go through `python mosaico.py`. On a blank or
unverified board, run `recover` first to provision Vibe Mode, then install the
application with `iris system-update --project projects/my_app`:

| Scenario | Command |
| --- | --- |
| Blank or unverified board (provision Vibe Mode first) | `python mosaico.py recover` |
| Install new app, layout/resource changes, or unsure (safe default) | `python mosaico.py iris system-update --project projects/my_app` |
| Code-only change with identical partition table | `python mosaico.py iris app-update --project projects/my_app` |

For games, prefer Raylib Lite Engine (requires a host C compiler and `Pillow` /
`numpy` for example assets): run `python mosaico.py game prepare` and
`python mosaico.py game create my_game`, validate with
`python mosaico.py game sim --project projects/my_game`, build firmware and
generate Board Manager files with `python mosaico.py game build --project projects/my_game`,
then deploy with `python mosaico.py iris system-update --project projects/my_game`; see
[game development](docs/game-development.md).

## Workspace ownership

| Source | Integration | Maintains |
| --- | --- | --- |
| This workspace | Current repository | CLI entry, configuration, Agent workflows, consumer integration checks |
| [utils](docs/README.md#upstream-references) | Pinned submodule | CLI, Recovery bundle acquisition, shared application components, Hello World template |
| [BSP](docs/README.md#upstream-references) | Pinned submodule | Product board support and peripheral examples |
| [Raylib Lite Engine](https://github.com/espressif2022/raylib-lite-engine) | Pinned Registry component (see utils' `raylib-toolchain.json`) | Game runtime, reference games, Board adapters, Host simulator |

Shared [Espressif MCP configuration](docs/mcp-servers.md) connects Codex, Claude Code,
and Cursor to ESP Pilot and the ESP Component Registry (optional; skip and continue
with local sources when offline or unavailable).

Start with the [documentation index](docs/README.md). Agents follow [AGENTS.md](AGENTS.md)
and the [skill index](.agents/skills/README.md). For ongoing observation,
`python mosaico.py iris run --project projects/my_app` prints the Gateway Web
workbench URL; see the [Gateway guide](docs/device-operations.md).
