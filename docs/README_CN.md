# ESP-Mosaico 工作区文档

[English](README.md)

## 开始开发

- [从开发流程开始](development-workflow_CN.md)
- [工程创建与选择](project-init_CN.md)
- [独立应用开发](standalone-app_CN.md)

## 实现应用

- [应用服务](application-services_CN.md)
- [应用复用 Vibe Mode 设置](vibe-settings_CN.md)
- [应用国际化](localization_CN.md)
- [硬件集成](hardware-integration_CN.md)
- [游戏创建与仿真](game-development_CN.md)

## 调试与交付

- [仿真预览连接排查](preview-troubleshooting_CN.md)
- [设备操作、归属与恢复](device-operations_CN.md)
- [交付 Idea](ideas-release_CN.md)

## 工作区维护

- [CLI 与设备操作](mosaico-cli_CN.md)
- [编程 Agent 的 Espressif MCP 服务](mcp-servers_CN.md)
- [工作区、依赖与 0.2 迁移](workspace-migration_CN.md)
- [贡献指南](../CONTRIBUTING.md)

## 上游参考文档

- [从 Hello World 创建最小 UI 应用](project-init_CN.md) · [从引擎示例创建游戏](game-development_CN.md#从引擎示例开始)

- [Hello Mosaico](https://github.com/esp-mosaico/mosaico-idea-hello/tree/c6e9a315f4ac117dc1f7e46ac153542a79a17310)
- [模块化 USB Host 与媒体组件](https://github.com/esp-mosaico/mosaico-idea-usb-host/tree/ac7ecf1ce53c986551e3c873dfe0775453d12c73) — 无 UI 的 ESP-IDF 组件：`usbh` USB Host、硬件 JPEG/PPA、Opus/MP3/WAV 音频、`/nand` 媒体存储、Vibe 设置/Wi-Fi，以及回调式 Iris JPEG 截图。
- [独立 C11 SDK 组件](https://github.com/esp-mosaico/mosaico-idea-sdk/tree/f4157393bed39512a567a34959f406cd13bfb864) — 可在主机与 ESP32-S31 上使用的 C11 组件：`mosaico_gfx` 2D 光栅化、PSRAM 上的 `mosaico_canvas_font`/`mosaico_fonts`、`mosaico_dsp` FFT/YIN、`mosaico_audio`、农历、二维码和时区。
- [utils 命令指南](https://github.com/esp-mosaico/esp-mosaico-utils/blob/78aa2ebec77587afbedb844868d0e60be9049c77/mosaico-tools/README.md)
- [BSP 示例](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/2d083e44e6d78769a91920490341ad3c94c6bf51/README.md#examples)
- [Raylib Lite Engine 源码参考（版本见 utils 的 raylib-toolchain.json）](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

应用可通过 `idf_component.yml` 从这些锁定参考中拉取单个无环组件，无需复制整个仓库，也无需重新实现编解码器和 USB 协议栈。

从锁定的 Utils 与 BSP 入口查阅组件文档和示例。GSP 以工程实际解析的组件为准，游戏参考资料见游戏开发指南。

构建 Hello Mosaico 前先看该仓库的 README 和依赖版本。下列路径相对于该独立仓库根目录。结合
`components/mosaico_power/factory_power.c` 与 `components/app_display/` 追踪睡眠进退，
在高负载和空闲状态下分别检查画面后再复用功耗设置。联网应用优先[复用 Vibe Mode 配网](vibe-settings_CN.md)。
完整示例、素材和构建产物留在各自的应用仓库。
