# ESP-Mosaico 工作区文档

[English](README.md)

- [从开发流程开始](development-workflow_CN.md)
- [硬件集成](hardware-integration_CN.md)
- [独立应用开发](standalone-app_CN.md)
- [应用服务](application-services_CN.md)
- [应用国际化](localization_CN.md)
- [应用参考](examples_CN.md) · [贡献指南](../CONTRIBUTING.md)
- [交付 Idea](ideas-release_CN.md)
- [设备模式：Vibe Mode 与 ROM 下载模式](device-modes_CN.md)
- [工程创建与选择](project-init_CN.md)
- [应用复用 Vibe Mode 设置](vibe-settings_CN.md)
- [编程 Agent 的 Espressif MCP 服务](mcp-servers_CN.md)
- [CLI 与设备操作](mosaico-cli_CN.md)
- [Gateway 与设备归属](project-gateway_CN.md)
- [游戏创建与仿真](game-development_CN.md)
- [仿真预览连接排查](simulator-preview_CN.md)
- [工作区、依赖与 0.2 迁移](workspace-migration_CN.md)

## 上游参考文档

公共实现、API 和协议资料由所属仓库维护（固定提交的 GitHub 在线链接集中在本节维护）：

- [Hello Mosaico](https://github.com/esp-mosaico/mosaico-idea-hello/tree/c6e9a315f4ac117dc1f7e46ac153542a79a17310)
- [utils 命令指南](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/README.md)
- [utils 组件边界](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/docs/component-boundaries.md)
- [应用公共接口](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/application-integration.md)
- [公共 Recovery ABI（mosaico_recovery_contract.h）](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/include/mosaico_recovery_contract.h)
- [Hello World 模板](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/templates/hello_world/README.md)
- [GSP 预览](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/tools/gsp-sim/README.md)
- [基础固件恢复（`recover`）](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/recovery.md)
- [Vibe Mode 固件发布页](https://vibe-mode.mosaico.esp-claw.com/)
- [BSP 示例](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/README.md#examples)
- [Raylib Lite Engine 源码参考（版本见 utils 的 raylib-toolchain.json）](https://github.com/espressif2022/raylib-lite-engine/blob/040b84e75640c325bca45515a4135f4b1640fd82/README.md)

- [Ideas 文件发布](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/mosaico-tools/docs/ideas-file-release/README.md)
- [Gateway 存储与排障](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/ESP-Iris/components/esp_iris/docs/gateway-storage-troubleshooting.md#runtime-and-storage-model)
- [Gateway 公共主机集成](https://github.com/esp-mosaico/esp-mosaico-utils/blob/6dd96954673960832a04c0d0b315a72cff4a69e6/ESP-Iris/components/esp_iris/docs/host-integration.md#background-evidence-exports)
- [BSP 扩展模块：ToF、热成像、继电器、矩阵 LED 与 EEPROM 配置](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/README.md#expansion-modules-and-provisioning)
- [BSP NAND 文件存储](https://github.com/esp-mosaico/esp-mosaico-bsp/blob/92216013548b15d39ee760a7fe7cd3d86a55f2f3/components/mosaico_nand_storage/README.md)

utils/BSP 的本地实现文档与精确组件/工具版本号随固定版本子模块获取（见 `submodule/esp-mosaico-utils` 下的
`mosaico-tools/.gspc_version`、`mosaico-tools/gsp-toolchain.json`、`mosaico-tools/raylib-toolchain.json`
及 `mosaico-tools/product_contract.json`）。Raylib 使用 Registry 组件，
运行 `python mosaico.py game prepare` 获取固定版本 Host 工具与技术文档，
`python mosaico.py game prepare --example <name>` 获取示例。版本对应的技术阅读入口见[游戏开发](game-development_CN.md)；
其他上游链接可能指向默认分支。
