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

`project sim` 自动发现组件场景及 Host 后端，也兼容旧工程根目录的 `ui/main.json`
和 `pc/`。在 `project sim` 中，`--scene`、`--scene-only`、`--frames`、`--fps`、
`--dump-ppm` 任一参数都会选择纯场景渲染，不执行应用 C 回调。检查交互或录制动态视频时，
使用下方原生后端并确认真实输入能改变状态。[游戏模拟器](game-development_CN.md)的参数语义不同。

工程选择顺序：显式 `--project`、当前所在工程、用户配置的有效默认工程、
唯一已创建工程。零工程提示创建，多工程要求选择。应用选择排除 Recovery 暂存工程。
显式 `--project` 相对调用目录解析。可从工作区内任意嵌套目录调用入口，
或通过 `--workspace PATH` 指定工作区。

## 工作区与离线依赖

先检查根目录的 `.mosaico.json` 和 `mosaico.py`。只读源码与设计不依赖 CLI。
下方创建命令中的子模块初始化只适用于 Git 工作区。

1. Git 工作区用 `git submodule status` 查看缺失或偏离版本的子模块。
   对已初始化的依赖，用 `git -C <path> status --short` 检查本地修改，
   对比 `git rev-parse HEAD:<path>`、索引和实际 HEAD。保留暂存的指针更新。
2. 仅补当前任务缺失的依赖。已有本地提交时优先使用 `git submodule update --init --no-fetch <path>`。
   完全离线且尚未克隆时只使用已验证的本地仓库。缺少目标提交时报告路径和所需 SHA。
   对齐锁定版本与升级分开处理。遇到冲突，保留用户分支、未提交文件和未跟踪文件，
   在独立目录准备匹配版本。不要自动强制切换、清理或更新到远端最新版。
3. Fork 或本地克隆的相对地址可能指向不存在的同级仓库。检查 `.gitmodules`、
   工作区 origin 和本地子模块 URL。只为当前操作指定已验证来源，完成后复核实际提交。
4. 源码 ZIP 缺少 Git 记录。保留应用，优先使用完整发行包或另建匹配的 Git 工作区。
   未能确认版本时不要拼接不同来源的源码。完整包可供创建工程，正式源码交付仍需 Git 版本证据。

Utils 可用后用 `python mosaico.py project init my_app --dry-run` 验证创建条件。
只检查环境时到此停止。`doctor` 报 SDK 缺失仍可创建工程。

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
本机与 SSH 浏览器访问见[预览排查](preview-troubleshooting_CN.md)。

UI 类应用优先使用 GSP。设计确认后，先在仿真器中暴露并修复布局、裁切、资源显示、
点击反馈、页面切换、计时器和状态变化问题，复验受影响的流程后再进入真机验证。
仿真应运行与设备共用的原生 C UI 和交互逻辑；静态截图不能代替交互验证。
只有依赖真实硬件的问题或仿真器未覆盖的行为才优先在真机排查，并说明验证缺口。


安装与实机验证见[设备模式](device-operations_CN.md)。
