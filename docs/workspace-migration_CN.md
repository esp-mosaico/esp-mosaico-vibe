# 工作区与依赖迁移

[English](workspace-migration.md) | [返回索引](README_CN.md)

移动或克隆整个工作区，包括用户应用的独立 Git 仓库和固定的 utils/BSP 子模块。
游戏运行时改由 Registry 组件提供，Host 与 Board 工具运行 `python mosaico.py game prepare`
下载并校验。旧游戏的 `override_path` 和工具路径按[游戏迁移](game-development_CN.md#registry-运行时与固定版本开发工具)
更新。构建缓存含绝对路径，迁移工作区后使用新的构建目录；此布局不提供单应用独立导出。

已有 Board Manager 生成代码的 `components/gen_bmgr_codes/gen_board_metadata.yaml`
也记录绝对 `board_path`。对已构建的空白/产品游戏，只清理 `build/` 不够；
需先将生成组件备份到 `components/` 外，再让 `game build` 按新路径自动生成。
自定义 Board YAML 仍作为源码保留：

```sh
# 移动整个工作区，并清理旧构建缓存后：
python mosaico.py game prepare
# 仅当此生成目录存在，且仍指向旧位置时执行：
mv projects/my_game/components/gen_bmgr_codes projects/my_game/gen_bmgr_codes.before-move
python mosaico.py game build --project projects/my_game --target native
python mosaico.py game build --project projects/my_game --target iris
```

新 Registry 示例迁移不需要编辑生成路径，也不应添加绝对 Engine `override_path`。
Iris 包装工程按当前源码位置生成，不复用旧包装工程的构建目录或安装包。
主动使用引擎源码 checkout 的旧应用，仍需按游戏指南迁移其源码覆盖配置。

## 当前源码布局

| 所属内容 | 路径 |
| --- | --- |
| 产品入口、模板与构建脚本 | `submodule/esp-mosaico-utils/mosaico-tools/` |
| Vibe Mode 固件包 | 公开多源 Recovery API，按需缓存于 `~/.espressif/esp-mosaico/vibe-mode-firmware/` |
| Recovery 暂存工程 | `submodule/esp-mosaico-utils/mosaico-tools/recovery/` |
| 应用适配组件和 Recovery ABI | `submodule/esp-mosaico-utils/mosaico-tools/` |
| 共享 GSP 获取与 Ideas 资源工具 | `submodule/esp-mosaico-utils/shared/` |
| 产品板级支持与外设示例 | `submodule/esp-mosaico-bsp/` |
| 游戏运行时 | Registry `espressif2022/raylib-lite-engine`（版本固定在 utils 的 `mosaico-tools/raylib-toolchain.json`） |
| Host、空白游戏启动器与 Board 工具 | `game prepare --json` 返回的已校验源码缓存 |
| 发布游戏及其自带启动器/Board 适配器 | `game prepare --example <name> --json` 返回的 Registry 示例缓存 |

Vibe Mode 源码和预编译二进制不随 utils 仓库检出；`mosaico.py recover` 按需从公开多源
Recovery API 下载、校验并缓存已审查固件包（本地离线包可使用 `--recovery-bundle-dir`），
源码构建需显式指定独立固件工程（`--source current --source-path PATH`）。
根据 `submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`
（在线链接见[上游参考文档](README_CN.md#上游参考文档)）
更新 CMake include、组件路径、自动化脚本和测试夹具。Recovery 组件名、命令、协议字段
与 ABI 标识继续保留，不要机械替换所有 `recovery` 字符串。

## 工作区配置与应用

工作区 `.mosaico.json` 使用 `schema_version: 2`，应按已提交配置重新核对路径，
CLI 拒绝 schema 1。模板描述仍使用 schema 1，两者独立。显式选择项目和设备；
创建应用不会改变默认工程。

新工程初始化分支为 `main` 的 Git 仓库并附带共享质量配置，已有工程不会自动改写。
保留其本地修改，再按需要接入组件结构和检查。Hello World 的场景/Host 适配器位于
`components/app_hello/`，显示策略位于 `components/app_display/`；空白游戏拆分
模型与运行时组件。引擎示例副本安装到产品前需要 Iris 适配构建，见[游戏开发](game-development_CN.md)。

### 升级既有 GSP 应用

由旧版模板创建的工程在 `main/idf_component.yml` 中固定了较早版本的
`espressif/esp-gsp`；更新 `submodule/esp-mosaico-utils` 后，会与
`esp_mosaico_gsp_bundle` 和 `esp_mosaico_gsp_iris` 的新版本固定约束冲突。
请按以下流程显式迁移既有应用，不要修改 utils 内组件清单或 `managed_components/`：

1. 将应用 `main/idf_component.yml` 中的 `espressif/esp-gsp` 对齐到
   `submodule/esp-mosaico-utils/mosaico-tools/gsp-toolchain.json` 记录的固定版本
   （与 `mosaico-tools/templates/hello_world/main/idf_component.yml` 一致）。
2. 若旧工程根 `CMakeLists.txt` 在 `include(.../mosaico_idf_project.cmake)` 前
   尚未注册本地 Iris 目录，按
   `submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`
   补充 `MOSAICO_ESP_IRIS_ROOT` 并将其 `components/esp_iris` 加入 `EXTRA_COMPONENT_DIRS`。
3. 检查工程 `.gspc_version`、`GSPC_EXECUTABLE` 环境变量及 CMake 缓存中残留的旧
   `GSPC_EXECUTABLE`（若首次 `reconfigure` 报配置 ABI 不匹配，清除陈旧缓存项后重试），
   重新执行 `idf.py reconfigure` 并编译固件与 MOSGSP 资源。
4. 先通过 `python mosaico.py project sim` 复验 UI 显示与交互；资源镜像发生变化时使用
   `python mosaico.py iris system-update`（而非 `app-update`）更新设备。详细说明见
   `submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`。

## 设备与 Gateway 兼容性

0.2 使用 Gateway API 2、Iris wire version 2、Recovery ABI 2、
`mosaico-retained-test-2m-v2` 布局和 `esp-iris-system-update/0.2` 更新包。
保留分区为 `vibe_mode`（`app/test`），应用分区为 `main_app`（`app/ota_0`）。
不能通过修改版本字符串迁移旧包。旧 0.1 设备/Gateway 须用原环境保存证据并结束操作；
主机状态隔离在 `esp-mosaico/0.2`，旧账户和续传记录不会自动导入。

恢复基础固件前，保存日志、有效 Core Dump 和必要数据，按原工作流释放旧归属，再按
[更新方式](mosaico-cli_CN.md#选择更新方式)操作。对未验证/不兼容基础固件使用
`mosaico.py recover`，随后核对实时身份、Vibe Mode 就绪及重启后的目标应用行为。
不得通过全片擦除或覆盖保留身份/凭据来绕过迁移检查。已有 0.2 Gateway 历史迁移见
[项目存储](project-gateway_CN.md#项目历史与证据)，数据库升级前须独立备份状态与凭据。

精确 ESP-IDF 提交及 Python/芯片目标要求仍以 [AGENTS.md](../AGENTS.md) 为准。
更新源码不会自动替换已审查预构建包，也不会更新已连接设备。
