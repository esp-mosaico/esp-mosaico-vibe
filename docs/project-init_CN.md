# 工程创建与选择

[English](project-init.md) | [返回索引](README_CN.md)

全新工作区没有预置应用。本工作区要求 Python 3.10+、Git 2.28+，即使个别公共工具
支持更低版本也须遵守。只初始化 utils 即可创建应用：

```sh
git submodule update --init submodule/esp-mosaico-utils
python mosaico.py project init my_app --dry-run
python mosaico.py project init my_app
```

模板归 `esp-mosaico-utils/mosaico-tools/templates/hello_world/`，新工程默认生成到
`projects/my_app`。创建不需要 BSP、引擎、ESP-IDF 或设备，不启动 Gateway；
失败会清理由此次创建写入的文件，已有目标拒绝覆盖，不自动修改默认工程。

工作区 `.mosaico.json` 使用 `schema_version: 2`，模板描述仍使用 schema 1。
旧工作区见[迁移说明](workspace-migration_CN.md)。`workspace.init_template` 可指向自定义描述；
`workspace.projects_dir` 可修改生成位置，仍须位于工作区内。模板格式及路径变量见
`submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`（或[上游参考文档](README_CN.md#上游参考文档)）。

创建时会初始化分支为 `main` 的独立 Git 仓库，补齐 Git、编辑器和质量检查配置，
保留模板已有设置；不会自动暂存、提交、设置远端或安装 hooks。在生成工程中按照
`tools/quality/README.md` 安装并启用固定版本检查。检查器由 utils 统一维护，
工程只保存策略及相对引用。

Hello World 按职责组织：

| 路径 | 职责 |
| --- | --- |
| `main/main.c` | 设备启动与依赖组装 |
| `components/app_hello/` | 可移植 C UI 控制器与公共接口 |
| `components/app_hello/ui/` | 场景源文件和字体 |
| `components/app_hello/host/` | 复用控制器的原生桌面适配器 |
| `components/app_display/` | BSP 显示与触摸策略 |

`project sim` 自动发现组件场景及 Host 后端，也兼容旧工程根目录的 `ui/main.json`
和 `pc/`。在 `project sim` 中，`--scene`、`--scene-only`、`--frames`、`--fps`、
`--dump-ppm` 任一参数都会选择纯场景渲染，不执行应用 C 回调。检查交互或录制动态视频时，
使用下方原生后端并确认真实输入能改变状态。[游戏模拟器](game-development_CN.md)的参数语义不同。

工程选择顺序：显式 `--project`、当前所在工程、用户配置的有效默认工程、
唯一已创建工程。零工程提示创建，多工程要求选择。应用选择排除 Recovery 暂存工程。
显式 `--project` 相对调用目录解析。可从工作区内任意嵌套目录调用入口，
或通过 `--workspace PATH` 指定工作区。

## 按任务选择环境与证据

沿用已选工程和引擎，目标有歧义时先澄清。按需用 `python mosaico.py doctor` 诊断主机，
报告当前阶段缺少的前置条件和离线仍可完成的工作。

| 目标 | 最小路径 | 验证证据 |
| --- | --- | --- |
| 确认设计 | 参考图、设计稿或已有方案 | 已确认的外观和交互，不能算构建通过 |
| 创建应用 | Python、Git、Utils | 新工程路径，无需设备 |
| 检查业务逻辑 | 已有主机测试与模拟数据 | 输入、预期状态和异常分支 |
| 预览 GSP | 下文[首次原生预览](#首次原生预览) | 原生画面和真实回调 |
| 预览游戏 | [游戏指南](game-development_CN.md#从空白游戏开始) | 游戏仿真与浏览器输入 |
| 构建固件 | 固定 IDF、目标依赖及资源 | 构建结果、版本和镜像标识 |
| 验证硬件 | [选定设备](mosaico-cli_CN.md#选择工程与设备)及相应授权 | 实时身份、真实输入输出、睡眠或显示表现 |

没有设备时，可用模拟数据覆盖传感器、摄像头和网络输入。按项记录通过、失败、未验证或不适用。
实际触摸、功耗、无线和 DMA 行为需要实机证据。断网且缓存不完整时列出缺项，继续可用的检查。

## 首次原生预览

激活 ESP-IDF 固定提交 `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`，
目标为 `esp32s31`；不要直接跟随最新 `master`。从全新工作区根目录执行以下连续命令；
如果 `my_app` 已创建，跳过创建命令：

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python mosaico.py project init my_app
git -C "$IDF_PATH" rev-parse HEAD
idf.py -C projects/my_app -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/my_app --interactive
```

`reconfigure` 解析应用的 [ESP-GSP 及工具版本](mosaico-cli_CN.md#gsp-版本)和其他依赖，不编译固件。
预览会在 `build-sim/` 编译应用的原生 C 后端，并自动获取匹配的 GSP 工具；
需要 Host C 编译器、CMake，缓存未命中时需要联网。首次预览不要求完整固件构建，
设备交付时才构建固件。有限时长冒烟检查可将 `--interactive` 换成
`--headless --duration 3`，此方式执行 C 回调，不等同于纯场景渲染。
本机与 SSH 浏览器访问见[预览排查](simulator-preview_CN.md)。

UI 类应用优先使用 GSP。设计确认后，先在仿真器中暴露并修复布局、裁切、资源显示、
点击反馈、页面切换、计时器和状态变化问题，复验受影响的流程后再进入真机验证。
仿真应运行与设备共用的原生 C UI 和交互逻辑；静态截图不能代替交互验证。
只有依赖真实硬件的问题或仿真器未覆盖的行为才优先在真机排查，并说明验证缺口。

仿真验证完成后，通过产品 CLI 安装，并验证实际屏幕、输入和硬件交互。
当前 Hello World 模板支持 Iris 截图，但未注册可选的指针 RPC；触摸需在设备屏幕上
实测。通用 RPC/input 能力字段不能证明已实现指针处理器：

```sh
python mosaico.py recover
python mosaico.py iris system-update --project projects/my_app
```

`recover` 用于空白或未验证设备首次安装，会写入基础固件；仅进入已有
Vibe Mode 的方式见[设备模式](device-modes_CN.md)。新应用、布局变化或外部资源变化用
`system-update`；完整分区表和资源相同的代码更新才用 `app-update`。

Hello World 生成源码不保存开发机绝对路径。移动或重新克隆整个工作区后，初始化固定版本
依赖并重新构建；旧构建缓存不作为可移植产物。
