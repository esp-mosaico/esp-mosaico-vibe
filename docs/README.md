# ESP-Mosaico workspace documentation

[简体中文](README_CN.md)

- [Start with the development workflow](development-workflow.md)
- [Hardware integration](hardware-integration.md)
- [Independent applications](standalone-app.md)
- [Application services](application-services.md)
- [Application localization](localization.md)
- [Application examples](examples.md) · [Contributing](../CONTRIBUTING.md)
- [Deliver an Idea](ideas-release.md)
- [Device modes: Vibe Mode and ROM Download Mode](device-modes.md)
- [Project creation and selection](project-init.md)
- [Reusing Vibe Mode settings](vibe-settings.md)
- [Espressif MCP services for coding agents](mcp-servers.md)
- [CLI and device operations](mosaico-cli.md)
- [Gateways and device ownership](project-gateway.md)
- [Game creation and simulation](game-development.md)
- [Simulator preview troubleshooting](simulator-preview.md)
- [Workspace, dependency and 0.2 migration](workspace-migration.md)

## Upstream references

Public implementations, APIs and protocol documentation are maintained by their
owning repositories (pinned GitHub links are centralized here):

- [Hello Mosaico](https://github.com/esp-mosaico/mosaico-idea-hello/tree/c6e9a315f4ac117dc1f7e46ac153542a79a17310)
- [Utils command guide](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/README.md)
- [Utils component boundaries](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/docs/component-boundaries.md)
- [Public application interfaces](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/application-integration.md)
- [Public Recovery ABI (mosaico_recovery_contract.h)](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/include/mosaico_recovery_contract.h)
- [Hello World template](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/templates/hello_world/README.md)
- [GSP preview](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/tools/gsp-sim/README.md)
- [Base firmware recovery (`recover`)](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/recovery.md)
- [Vibe Mode releases](https://vibe-mode.mosaico.esp-claw.com/)
- [BSP examples](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/README.md#examples)
- [Raylib Lite Engine source reference (pinned in utils' raylib-toolchain.json)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

- [Ideas file releases](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/ideas-file-release/README.md)
- [Gateway storage and troubleshooting](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/ESP-Iris/components/esp_iris/docs/gateway-storage-troubleshooting.md#runtime-and-storage-model)
- [Gateway public host integration](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/ESP-Iris/components/esp_iris/docs/host-integration.md#background-evidence-exports)
- [BSP expansion modules: ToF, thermal camera, relay, matrix LED and EEPROM provisioning](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/README.md#expansion-modules-and-provisioning)
- [BSP NAND file storage](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/components/mosaico_nand_storage/README.md)

Initialize the pinned utils/BSP submodules for their local implementation docs
and exact component/tool versions (`mosaico-tools/.gspc_version`,
`mosaico-tools/gsp-toolchain.json`, `mosaico-tools/raylib-toolchain.json`, and
`mosaico-tools/product_contract.json` inside `submodule/esp-mosaico-utils`).
Raylib uses a Registry component; obtain its pinned Host tools and technical docs
with `python mosaico.py game prepare`, and examples with
`python mosaico.py game prepare --example <name>`. See the [game entry](game-development.md) for the
versioned technical reading path. Other upstream links may follow default branches.
