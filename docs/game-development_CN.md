# Mosaico 游戏开发入口

[English](game-development.md) | [返回索引](README_CN.md)

游戏优先使用 **Raylib Lite Engine**（Registry 组件 `espressif2022/raylib-lite-engine`，版本固定在
`submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json`）。完整参考游戏、
运行时、渲染、资源、行为测试和 Host 仿真由引擎维护；BSP 负责产品板级支持与外设示例。
原生引擎示例使用自己的 Board Manager 适配器，原生构建本身不添加 Iris 或保留 Vibe Mode 布局。

## 阅读入口与版本

组件固定版本与提交记录在 `submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json`。配套工具和下列技术资料使用该固定提交，组件不更新也可以使用；不要改工具缓存来维护文档。在线引擎仓库链接集中维护在[上游参考文档](README_CN.md#上游参考文档)；本地可通过 `python mosaico.py game prepare --json` 获取缓存根目录并查看下列路径：

| 你要做什么 | 引擎缓存内路径 |
| --- | --- |
| 组织模型、视图、反馈与模块入口，声明 `game.sim.json` | `docs/game-development.CN.md` |
| 确认线程、生命周期、帧所有权、输入、音频和存档规则 | `API.md` |
| 挑选完整参考游戏 | `examples/README.md` |

## 从空白游戏开始

使用 Python 3.10+、Git 2.28+ 和 Host C 编译器。在运行 `mosaico.py` 的 Python 环境中
安装 Host 依赖，示例资源生成器需要 NumPy。初始化 utils 和 BSP；引擎运行时通过 Registry 获取：

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python -m pip install Pillow numpy
python mosaico.py game prepare
python mosaico.py game create my_game
python mosaico.py game sim --project projects/my_game
python mosaico.py game sim --project projects/my_game --headless --frames 120
# 首次构建自动下载依赖并生成 Board Manager 配置。
python mosaico.py game build --project projects/my_game
```

确认目标设备并获得写入授权后，单独执行安装。

```sh
python mosaico.py iris system-update --project projects/my_game
```

默认的 `game build` 编译固件。对于这个已集成 Iris 的工程，
`iris system-update --project` 生成 `.irisfw` 更新包并安装。

默认 `blank` 模板呈现黑色 480×480 RGB565 画布，包含 Host/设备入口、Iris 服务和
保留分区布局，没有示例玩法、GSP 占位画布、atlas、音频或游戏资源分区。固件使用
工作区固定 ESP-IDF；空白或未验证设备先按[更新方式](mosaico-cli_CN.md#选择更新方式)初始化。

## Registry 运行时与固定版本开发工具

只有开发引擎时，才在 `.mosaico.json` 中设置 `dependencies.raylib` 指向源码 checkout；
显式路径无效会报错，不会偷偷换用缓存。该字段选择 Host/空白模板工具，Registry 示例和固件依赖不随它切换。
需要编译修改后的引擎时，在应用的 Engine 依赖中显式添加 `override_path`。
普通应用保持精确版本依赖。

旧游戏不会被自动重写。迁移时移除 Engine 的 `override_path`、固定为 `raylib-toolchain.json` 记录的精确版本，将
`RAYLIB_LITE_ENGINE_ROOT` 指向准备好的工具目录（优先使用 CLI 传入的环境变量），
并按该路径重新生成 Board Manager 文件。不要为迁移删除源码或清空已有构建；
旧路径阻止重新配置时，改用独立构建目录。

## 从引擎示例开始

用 `python mosaico.py game create --help` 查看当前模板。首次获取示例需准备锁定的 IDF。
在生成的用户副本中开发。引擎原生示例需要 Iris 适配才能交付，详见 [Utils 应用集成](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`）.


```sh
python mosaico.py game create my_platformer --template sky-hop
python mosaico.py game sim --project projects/my_platformer
python mosaico.py game build --project projects/my_platformer --target iris
```

上面的原生示例通过包装工程构建。记录构建输出的 `.irisfw` 绝对路径。
确认目标设备并获得安装授权后，从游戏工程目录安装这个包。不要同时传 `--project` 或 `--skip-build`。

```sh
cd projects/my_platformer
python ../../mosaico.py iris system-update --bundle "/absolute/path/to/my_platformer-system-update.irisfw"
```

## 仿真与设备检查

Host 需要 C 编译器和 Pillow，纹理/资源转换工具还需 NumPy。运行设备共用的 C 模型与 RGB565 绘制，不另写浏览器游戏逻辑。按实际玩法检查输入、计分、碰撞、暂停和重开，必要时用录制回放复验；固定帧数运行成功不能替代交互检查。

浏览器应检查实际点击、键盘和缩放后的坐标；本机/SSH 地址与连接问题见[预览排查](preview-troubleshooting_CN.md)。当前 Host 未覆盖所有 Scene、UI、存档和音频模块；触摸、显示、音频与实际性能按[设备验收](device-operations_CN.md#实时证据与下一步)检查，Host 耗时不作为设备 FPS。

开启 ESP-IDF 环境可能切换 Python。预览时用已安装 Pillow 和 NumPy 的 Host Python
绝对路径执行 `mosaico.py game sim`，不要依赖 SDK 的 Python 环境。
以设备触摸为主要输入，验证缩放后的按下、拖动、松开和取消。旧模板若只接受编号 0，
需核对浏览器实际传入的触点 ID，避免副指松开中断主指。
在 480×480 原生画面按 R60 检查四角，尤其是分数、暂停和返回按钮。
