# ESP-Mosaico Vibe

[English](README.md)

使用 AI 编程 Agent 开发 ESP-Mosaico 应用的入门工作区。仓库提供 CLI 入口、
工作区配置、文档和 Agent 指引。utils 与 BSP 通过固定版本子模块接入；
Raylib Lite Engine 通过 Registry 组件依赖接入。

## 校验完整源码包

维护者可通过 Full workspace source archive 工作流生成 ZIP 和校验文件。
从可信渠道核对 ZIP 的 SHA-256 后，解压到新目录并运行 `python3 tools/workspace_archive.py --verify .`。
清单检查随包文件，不能独立证明来源。包含锁定的 Utils 和 BSP，仍需自备 Python 和 Git。
SDK、Registry 组件和工具缓存另行准备。正式源码交付需要带 Git 历史的工作区。

## 获取工作区

已有工作区可直接打开。首次使用 Git 时执行

```sh
git clone https://github.com/esp-mosaico/esp-mosaico-vibe.git
cd esp-mosaico-vibe
```

GitHub 的 Download ZIP 不含 Git 元数据和子模块。请在旁边克隆，保留原目录中的应用。
若发行页提供 `*-full.zip`，可解压到新目录使用随包源码，跳过子模块初始化。
无法访问 GitHub 时，先检查本地副本和已配置的可信镜像。详见[工程准备](docs/project-init_CN.md)。

## 用 AI 开始开发

在编程助手中打开这个目录，试着直接描述需求：

- “做一个天气时钟，复用设备已保存的 Wi-Fi，先在电脑上预览。”
- “把我的 HTML 计时器移植到设备，对照原版检查交互。”
- “能不能拍照并保存到 NAND？先帮我确认需要哪些模块。”

游戏、硬件、验证、安装和发布入口见[完整开发流程](docs/development-workflow_CN.md)。
下面是手动创建新应用的步骤。

## 创建应用

本工作区要求 **Python 3.10+** 和 **Git 2.28+**。固件构建固定使用 ESP-IDF `master` 的
**`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`** 提交，目标为 `esp32s31`。
创建应用不需要 ESP-IDF、开发板、BSP 或游戏引擎。
系统没有 `python` 命令时，下文使用 `python3`。

```sh
git submodule update --init submodule/esp-mosaico-utils
python mosaico.py project init my_app
```

命令从 utils 维护的 Hello World 模板生成 `projects/my_app`，不修改默认工程，
并初始化独立 Git 仓库和质量检查配置。
`--dry-run` 不写文件，已有目标不会被覆盖。详见[工程创建](docs/project-init_CN.md)。

设备安装与维护使用 **Vibe Mode**；底层烧录使用 **ROM Download Mode**。
两者的用途、按键和命令见[设备模式](docs/device-operations_CN.md)。

联网应用默认[复用 Vibe Mode 配网](docs/vibe-settings_CN.md)。用户只需在 Vibe Mode 配网一次，模板读取配置，应用的网络服务负责连接。

## 预览和安装

```sh
git submodule update --init submodule/esp-mosaico-bsp
# 激活固定提交的 ESP-IDF 环境，为原生预览解析依赖。
git -C "$IDF_PATH" rev-parse HEAD
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

GSP 预览编译应用的原生 C 后端，无需先完成固件构建。
详见[首次原生预览](docs/project-init_CN.md#首次原生预览)和[GSP 版本选择](docs/mosaico-cli_CN.md#gsp-版本)。
设计确认后，先在仿真器中发现并修复 UI 显示和交互问题，再做真机验证，
详见[开发流程](docs/project-init_CN.md)。
空白或未验证设备首次安装时，先执行 `python mosaico.py recover`，再执行
`python mosaico.py iris system-update --project projects/my_app`。
只有完整分区表和资源一致的代码更新才使用 `iris app-update`。
设备操作统一经过产品 CLI。

## 工作区职责

| 来源 | 接入方式 | 维护内容 |
| --- | --- | --- |
| 本工作区 | 当前仓库 | 入口、配置、Agent 工作流、消费者集成验证 |
| [utils](docs/README_CN.md#上游参考文档) | 固定版本子模块 | CLI、Recovery 固件获取与暂存、公共应用组件、Hello World 模板 |
| [BSP](docs/README_CN.md#上游参考文档) | 固定版本子模块 | 产品板级支持和外设示例 |
| [Raylib Lite Engine](https://github.com/espressif2022/raylib-lite-engine) | 固定版本 Registry 组件（见 utils 的 `raylib-toolchain.json`）；Host 工具与示例按需下载 | 游戏运行时、完整参考游戏、Board 适配器和 Host 模拟器 |

游戏优先使用 Raylib Lite Engine，从空白模板或引擎示例创建，先在仿真器中验证
画面和玩法，见[游戏入口](docs/game-development_CN.md)；
IDF 解析引擎运行时组件；`python mosaico.py game prepare` 下载并校验固定版本 Host 工具，
`game prepare --example <name>` 从 Registry 下载示例。Hello World 与空白游戏使用相对引用：移动或重新克隆整个工作区，
初始化固定依赖后重新构建。此布局不提供单应用独立导出或旧工作区路径兼容，
见[迁移说明](docs/workspace-migration_CN.md)。

共享的 [Espressif MCP 配置](docs/mcp-servers_CN.md) 为 Codex、Claude Code 和 Cursor
接入 ESP Pilot 与 ESP Component Registry。

从[文档索引](docs/README_CN.md)开始。Agent 遵循 [AGENTS.md](AGENTS.md) 和
[技能索引](.agents/skills/README.md)。持续观察时，运行
`python mosaico.py iris run --project projects/my_app`，打开输出的 Gateway Web
工作台地址；详见 [Gateway 指南](docs/device-operations_CN.md)。
