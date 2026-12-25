# mosaico.py 命令参考

[English](mosaico-cli.md) | [返回文档索引](README_CN.md)

## 工作区操作入口

在选定的 Vibe 根目录运行命令。上游示例描述各自的开发环境，产品操作遵循下表。

| 目标 | 工作区入口 |
| --- | --- |
| GSP 原生预览 | [首次预览](project-init_CN.md#首次原生预览)，使用 `project sim` |
| 游戏工具与预览 | [游戏指南](game-development_CN.md)，使用 `game prepare` 和 `game sim`，以命令返回的引擎目录为准 |
| 已启动但连接失败 | [连接排查](preview-troubleshooting_CN.md) |
| 设备检查与安装 | [Gateway 归属](device-operations_CN.md)与[更新选择](#选择更新方式)，按条件选择 `iris system-update` 或 `iris app-update` |
| Ideas 交付 | [交付指南](ideas-release_CN.md)，用 `project package` 和 `project validate` 离线打包校验，获准后才上传草稿 |

工作区不直接调用 ESP-Iris 脚本、BSP 原生烧录示例或引擎独立 CLI。

## 命令职责

用 `python mosaico.py --help` 和子命令的 `--help` 查当前参数。
[Utils 命令指南](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/README.md`）维护工具说明。
设备配网见[系统设置](vibe-settings_CN.md)。在 Vibe Mode 下查看 `python mosaico.py iris test recovery-wifi --help` 了解配网方式，不要记录凭据。执行写操作前确认目标和授权。

## Ideas 文件发布

见[发布与预览](ideas-release_CN.md)。

## GSP 版本

从工程清单和依赖锁核对 GSP，工具来源见 [Utils](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md`）。

## 选择工程与设备

`--workspace` 选择工作区，默认向上查找 `.mosaico.json`。`--project` 选择应用及
它所属的 Gateway 会话；更新命令也使用该应用作为构建目标。省略时按当前应用
目录、工作区默认应用、唯一应用候选的顺序选择。

新建工程不会改变默认工程，因此下面的操作显式指定 `--project`：

```sh
python mosaico.py iris list --project projects/my_app
python mosaico.py iris logs --project projects/my_app --timeout 20
python mosaico.py iris memory --project projects/my_app
python mosaico.py iris crash --project projects/my_app --archive
```

只有一块可用 USB 设备时可省略选择器。USB 未发现候选时，也可自动选择唯一在线
且已配对的网络设备。多设备时使用 `--device-id` 或 `--endpoint`。使用实时确认的 Device ID。连接前检查归属，见
[Gateway 设备选择](device-operations_CN.md#设备发现与选择)。

## 选择更新方式

| 场景 | 命令 |
| --- | --- |
| 空白或未经验证的设备，或排查连接后 normal/Vibe Mode 仍均不可达 | `python mosaico.py recover` |
| 新应用，或分区布局、外部资源变化 | `python mosaico.py iris system-update --project projects/my_app` |
| 仅修改应用代码，且完整分区表与设备一致 | `python mosaico.py iris app-update --project projects/my_app` |

## 调试与恢复入口

先检查设备归属、连接和实时状态，再按[设备模式](device-operations_CN.md)选择操作。
