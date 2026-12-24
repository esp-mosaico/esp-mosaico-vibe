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
- [utils 命令指南](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/README.md)
- [BSP 示例](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/README.md#examples)
- [Raylib Lite Engine 源码参考（版本见 utils 的 raylib-toolchain.json）](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

从锁定的 Utils 与 BSP 入口查阅组件文档和示例。GSP 以工程实际解析的组件为准，游戏参考资料见游戏开发指南。

构建 Hello Mosaico 前先看该仓库的 README 和依赖版本。下列路径相对于该独立仓库根目录。结合
`components/mosaico_power/factory_power.c` 与 `components/app_display/` 追踪睡眠进退，
在高负载和空闲状态下分别检查画面后再复用功耗设置。联网应用优先[复用 Vibe Mode 配网](vibe-settings_CN.md)。
完整示例、素材和构建产物留在各自的应用仓库。
