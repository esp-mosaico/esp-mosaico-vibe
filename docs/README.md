# ESP-Mosaico workspace documentation

[简体中文](README_CN.md)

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

- [Utils command guide](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/README.md)
- [Utils component boundaries](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/docs/component-boundaries.md)
- [Public application interfaces](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/docs/application-integration.md)
- [Public Recovery ABI (mosaico_recovery_contract.h)](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/include/mosaico_recovery_contract.h)
- [Hello World template](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/templates/hello_world/README.md)
- [GSP preview](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/tools/gsp-sim/README.md)
- [Vibe Mode firmware](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/firmware/recovery/manifest.json)
- [BSP examples](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/6077c56952df6faa41f6625a05714333d253275f/README.md#examples)
- [Raylib Lite Engine source reference (pinned in utils' raylib-toolchain.json)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

- [Ideas file releases](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/mosaico-tools/docs/ideas-file-release/README.md)
- [Gateway storage and evidence](https://github.com/esp-mosaico/esp-mosaico-utils/blob/180e78f8b24cf1180232725e32ebeae0a4e99e80/ESP-Iris/components/esp_iris/tools/README.md#runtime-and-storage-model)
- [BSP expansion modules: ToF, thermal camera, relay, matrix LED and EEPROM provisioning](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/6077c56952df6faa41f6625a05714333d253275f/README.md#expansion-modules-and-provisioning)
- [BSP NAND file storage](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/6077c56952df6faa41f6625a05714333d253275f/components/mosaico_nand_storage/README.md)

Initialize the pinned utils/BSP submodules for their local implementation docs
and exact component/tool versions (`mosaico-tools/.gspc_version`,
`mosaico-tools/gsp-toolchain.json`, `mosaico-tools/raylib-toolchain.json`, and
`firmware/recovery/manifest.json` inside `submodule/esp-mosaico-utils`).
Raylib uses a Registry component; obtain its pinned Host tools and technical docs
with `python mosaico.py game prepare`, and examples with
`python mosaico.py game prepare --example <name>`. See the [game entry](game-development.md) for the
versioned technical reading path. Other upstream links may follow default branches.
