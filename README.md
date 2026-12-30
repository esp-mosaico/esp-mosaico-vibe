# ESP-Mosaico Vibe

[简体中文](README_CN.md)

A workspace for developing ESP-Mosaico applications and games with an AI coding
agent. It provides the `mosaico.py` CLI entry, workspace settings, documentation,
and Agent skills. Utils and BSP are pinned submodules; Raylib Lite Engine is
resolved from the ESP Component Registry.

## Quick start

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
only when low-level flashing is required. See [device modes](docs/device-modes.md).

## Preview and install

Activate your ESP-IDF environment, resolve component dependencies once, then preview
the shared native C UI in the PC simulator before flashing hardware:

```sh
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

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
| [utils](https://github.com/esp-mosaico/esp-mosaico-utils/tree/6dd96954673960832a04c0d0b315a72cff4a69e6) | Pinned submodule | CLI, Recovery bundle acquisition, shared application components, Hello World template |
| [BSP](https://github.com/esp-mosaico/esp-mosaico-bsp/tree/92216013548b15d39ee760a7fe7cd3d86a55f2f3) | Pinned submodule | Product board support and peripheral examples |
| [Raylib Lite Engine](https://github.com/espressif2022/raylib-lite-engine) | Pinned Registry component (see `raylib-toolchain.json`) | Game runtime, reference games, Board adapters, Host simulator |

Shared [Espressif MCP configuration](docs/mcp-servers.md) connects Codex, Claude Code,
and Cursor to ESP Pilot and the ESP Component Registry (optional; skip and continue
with local sources when offline or unavailable).

Start with the [documentation index](docs/README.md). Agents follow [AGENTS.md](AGENTS.md)
and the [skill index](.agents/skills/README.md). For live observation, run
`python mosaico.py iris run --project projects/my_app`; see the [Gateway guide](docs/project-gateway.md).
