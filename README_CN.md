# ESP-Mosaico Vibe

[English](README.md)

使用 AI 编程 Agent 开发 ESP-Mosaico 应用和游戏的工作区。仓库提供 `mosaico.py`
CLI 入口、工作区配置、文档和 Agent 技能；utils 与 BSP 通过固定版本子模块接入，
Raylib Lite Engine 通过 ESP 组件市场依赖接入。

本页提供中文快速入门，详细技术指南统一使用英文，见[文档索引](docs/README.md)。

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
无法访问 GitHub 时，先检查本地副本和已配置的可信镜像。详见[工程准备](docs/project-init.md)。

## 用 AI 开始开发

在编程助手中打开这个目录，试着直接描述需求：

- “做一个天气时钟，复用设备已保存的 Wi-Fi，先在电脑上预览。”
- “把我的 HTML 计时器移植到设备，对照原版检查交互。”
- “能不能拍照并保存到 NAND？先帮我确认需要哪些模块。”

游戏、硬件、验证、安装和发布入口见[完整开发流程](docs/development-workflow.md)。
下面是手动创建新应用的步骤。

## 创建应用

环境要求：**Python 3.10+**、**Git 2.28+**，目标芯片 **`esp32s31`**，以及兼容的
ESP-IDF 环境（**`>=6.2`** 且支持 `esp32s31`；推荐 CI 验证提交：
**`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**）。
系统无 `python` 命令时请使用 `python3`。

```sh
git submodule update --init --recursive
python mosaico.py project init my_app
```

> 若使用 Git 镜像或纯 SSH 环境，可在不修改 `.gitmodules` 的前提下临时覆写 `esp-mosaico` 前缀：
> `git -c url.<mirror-or-ssh-prefix>/.insteadOf=https://github.com/esp-mosaico/ submodule update --init --recursive`
> （已有本地仓库拉取 `.gitmodules` 更新后，请先执行 `git submodule sync --recursive`）。

命令会基于 Hello World 模板生成独立的 `projects/my_app` Git 仓库（不修改默认工程）。
创建工程不需要 ESP-IDF 或开发板，详见[工程创建](docs/project-init.md)。

设备安装与维护使用 **Vibe Mode**；仅底层恢复时进入 **ROM Download Mode**。
两者的用途、按键和命令见[设备模式](docs/device-operations.md)。

联网应用默认[复用 Vibe Mode 配网](docs/vibe-settings.md)。用户只需在 Vibe Mode 配网一次，模板读取配置，应用的网络服务负责连接。

## 预览与安装

激活 ESP-IDF 环境后，首次预览前先运行一次 `reconfigure` 解析组件依赖，再在 PC
仿真器中验证原生 C UI，通过后再烧录到硬件：

```sh
idf.py -C projects/my_app --preview -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

GSP 预览编译应用的原生 C 后端，无需先完成固件构建。
详见[首次原生预览](docs/project-init.md#first-native-preview)和[GSP 版本选择](docs/mosaico-cli.md#gsp-versions)。
设计确认后，先在仿真器中发现并修复 UI 显示和交互问题，再做真机验证，
详见[开发流程](docs/project-init.md)。

上板部署统一通过 `python mosaico.py` 执行。空白或未验证设备请先执行 `recover`
初始化 Vibe Mode，再运行 `iris system-update --project projects/my_app` 安装应用：

| 场景 | 命令 |
| --- | --- |
| 空白或未验证设备（先初始化 Vibe Mode） | `python mosaico.py recover` |
| 新应用、分区/资源变化，或不确定是否变化（推荐默认） | `python mosaico.py iris system-update --project projects/my_app` |
| 确认仅修改应用代码且分区表完全一致 | `python mosaico.py iris app-update --project projects/my_app` |

开发游戏优先使用 Raylib Lite Engine（需要 Host C 编译器及 `Pillow` / 示例资源所需的
`numpy`）：依次执行 `python mosaico.py game prepare`、`python mosaico.py game create my_game`，
通过 `python mosaico.py game sim --project projects/my_game` 验证并运行
`python mosaico.py game build --project projects/my_game` 生成 Board Manager 配置与固件，
再执行 `python mosaico.py iris system-update --project projects/my_game` 上板，详见[游戏开发](docs/game-development.md)。

## 工作区职责

| 来源 | 接入方式 | 维护内容 |
| --- | --- | --- |
| 本工作区 | 当前仓库 | CLI 入口、工作区配置、Agent 工作流、消费者集成验证 |
| [utils](docs/README.md#upstream-references) | 固定版本子模块 | CLI、Recovery 固件包拉取、公共应用组件、Hello World 模板 |
| [BSP](docs/README.md#upstream-references) | 固定版本子模块 | 产品板级支持与外设示例 |
| [Raylib Lite Engine](https://github.com/espressif2022/raylib-lite-engine) | 固定版本组件市场依赖（见 utils 的 `raylib-toolchain.json`） | 游戏运行时、参考游戏、Board 适配器、Host 模拟器 |

工作区附带的 [Espressif MCP 配置](docs/mcp-servers.md) 支持 Codex、Claude Code 与
Cursor 接入 ESP Pilot 和组件市场（可选，离线或不可用时可跳过并继续使用本地源码）。

Agent 规则见 [AGENTS.md](AGENTS.md) 与
[技能索引](.agents/skills/README.md)。实时调试与观察运行
`python mosaico.py iris run --project projects/my_app`，打开输出的 Gateway Web
工作台地址；详见 [Gateway 指南](docs/device-operations.md)。
