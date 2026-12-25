# ESP-Mosaico workspace documentation

[简体中文](README_CN.md)

## Get started

- [Start with the development workflow](development-workflow.md)
- [Project creation and selection](project-init.md)
- [Independent applications](standalone-app.md)

## Build your application

- [Application services](application-services.md)
- [Reusing Vibe Mode settings](vibe-settings.md)
- [Application localization](localization.md)
- [Hardware integration](hardware-integration.md)
- [Game creation and simulation](game-development.md)

## Test and deliver

- [Simulator preview troubleshooting](preview-troubleshooting.md)
- [Device operations, ownership and recovery](device-operations.md)
- [Deliver an Idea](ideas-release.md)

## Workspace maintenance

- [CLI and device operations](mosaico-cli.md)
- [Espressif MCP services for coding agents](mcp-servers.md)
- [Workspace, dependency and 0.2 migration](workspace-migration.md)
- [Contributing](../CONTRIBUTING.md)

## Upstream references

- [Start a minimal Hello World UI](project-init.md) · [Create a game from an example](game-development.md#start-with-an-engine-example)

- [Hello Mosaico](https://github.com/esp-mosaico/mosaico-idea-hello/tree/c6e9a315f4ac117dc1f7e46ac153542a79a17310)
- [Modular USB Host and media components](https://github.com/esp-mosaico/mosaico-idea-usb-host/tree/ac7ecf1ce53c986551e3c873dfe0775453d12c73) — zero-UI ESP-IDF components for `usbh` USB Host, hardware JPEG/PPA, Opus/MP3/WAV audio, a `/nand` media store, Vibe settings/Wi-Fi, and callback Iris JPEG screenshots.
- [Standalone C11 SDK components](https://github.com/esp-mosaico/mosaico-idea-sdk/tree/f4157393bed39512a567a34959f406cd13bfb864) — host-and-ESP32-S31 C11 components for `mosaico_gfx` 2D rasterization, PSRAM `mosaico_canvas_font`/`mosaico_fonts`, `mosaico_dsp` FFT/YIN, `mosaico_audio`, lunar calendar, QR, and timezone.
- [Utils command guide](https://github.com/esp-mosaico/esp-mosaico-utils/blob/78aa2ebec77587afbedb844868d0e60be9049c77/mosaico-tools/README.md)
- [BSP examples](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/2d083e44e6d78769a91920490341ad3c94c6bf51/README.md#examples)
- [Raylib Lite Engine source reference (pinned in utils' raylib-toolchain.json)](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

Applications can pull individual acyclic components from these pinned references via `idf_component.yml` rather than copying whole repositories or re-implementing codecs and USB stacks.

Use the pinned Utils and BSP indexes for component guides and examples. Read the GSP component resolved by the app and use the game guide for Engine references.

For Hello Mosaico, check its own README and dependency revisions before building.
From the root of that separate repository, trace the sleep transition in `components/mosaico_power/factory_power.c` together with
`components/app_display/`. Compare display output under load and during idle before
reusing power settings. For connected apps, [reuse Vibe Mode Wi-Fi](vibe-settings.md).
Keep example assets and build outputs in the application's own repository.
