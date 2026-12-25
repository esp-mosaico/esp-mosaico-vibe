# 设备操作

[English](device-operations.md) | [返回文档索引](README_CN.md)

**Vibe Mode** 是 ESP-Mosaico 内置的应用安装与设备维护模式。它运行 ESP-Iris，
提供应用更新、Wi-Fi 配置和 **Download Ideas**。Download Ideas 通过网络获取应用，
不会使芯片进入 ROM Download Mode。

| 模式 | 运行内容 | 使用场景 |
| --- | --- | --- |
| 正常应用 | 用户应用；集成并启动后可使用 ESP-Iris | 运行、调试和验收应用 |
| Vibe Mode | Flash 的 `vibe_mode`（`app/test`）分区中的保留固件，包含 ESP-Iris | 安装、更新应用和维护设备 |
| ROM Download Mode（ROM 下载模式） | 芯片内置的固件下载程序，不运行 ESP-Iris | 空白设备初始化、基础固件无法工作时恢复 |

Agent 可连接运行 ESP-Iris 的正常应用或 Vibe Mode。离线、握手失败不代表设备
处于 ROM 模式或固件损坏；先检查归属、活动操作及连接，遵循
[实时证据规则](device-operations_CN.md#实时证据与下一步)。

## 只下载到电脑

需要 Vibe Mode 基础固件时，从[发行页](https://vibe-mode.mosaico.esp-claw.com/)选择匹配的完整包。
核对目标与发布校验信息。仅获取文件时不要运行 `recover`，即使 `--dry-run` 也可能访问 Gateway。
六位 Idea 编号用于设备端下载。获取电脑上的源码或 ZIP 时查找作者公开提供的对应文件，
没有公开资源就说明缺项。已有 ZIP 可用 `python mosaico.py project validate <zip>` 离线校验。

## 选择操作

`python mosaico.py iris test enter-recovery` 从可达的正常应用进入已有
Vibe Mode，不安装固件。应用更新命令会自动管理这一切换。

`python mosaico.py recover` 写入基础固件，再验证 Vibe Mode 就绪。
它可从已连接设备开始执行，仅在流程要求时手动进入 ROM。初始化条件及应用
更新方式见[更新方式](mosaico-cli_CN.md#选择更新方式)。Wi-Fi 配置见
[CLI 参考](mosaico-cli_CN.md#命令职责)。

首次 `recover` 安装保留的 Vibe Mode，供桌面更新使用；共享配网在完好时予以保留。
官方开箱或展示 Idea（例如 `100000` 或 `100001`）可随时从 Vibe Mode 的
**Download Ideas** 获取。

应用接管 High-Speed USB OTG（USB Host 或 USB Device）后，运行时会关闭 USB
ESP-Iris，因此 `iris system-update` 在等待 45 秒后报告 `outcome_unknown` 属于预期。
验收时确认开发板在健康窗口之后仍以目标 USB 类别枚举，且未回滚到 Vibe Mode。

## 物理入口

- **Vibe Mode — AI 键（GPIO7）：** 已安装有效的 Mosaico bootloader 和保留固件时，
  按住 AI 键上电，待 Vibe Mode 启动后松开。bootloader 仅为本次启动选择
  `vibe_mode`（`app/test`），不修改 OTA 启动选择。
- **ROM Download Mode — Boot 键（GPIO61）：** 仅当 `recover` 要求手动进入时，
  先关机，按住 USB-C 接口左侧的 Boot 键，再保持按住并开机。
  进入 ROM 下载模式后松开 Boot 键，告知 Agent 物理操作完成，由 Agent
  核实 ROM 连接并继续 `recover`。此时 Vibe Mode 和 ESP-Iris 均不运行。

ROM Download Mode 下，空闲 USB 枚举大约 1–2 分钟后可能掉线。进入 ROM 后尽快启动
`recover`。若枚举掉线，重新进入 ROM，不要把直连线缆误判为 USB 集线器故障。

这是两个不同的按键和启动入口。通过 AI 键临时进入后，松开 AI 键再次重启会沿用
有效的原 OTA 启动选择。应用更新会选择并启动新应用，随后须验收身份、健康状态
和目标行为；ROM 恢复完成后，先确认 Vibe Mode 就绪，再安装目标应用。

## Ideas 与固件维护

Download Ideas 输入六位应用编号，保留开头的零；先查看名称、图标、描述和兼容
版本，再确认下载到 NAND。下载与设为开机应用是两个操作。My Ideas 管理本地
下载；About 提供需要确认的 Vibe Mode 在线固件更新。下载与安装协议见
`submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/README.md`（在线链接见[上游参考文档](README_CN.md#上游参考文档)）。

## 设备发现与选择

集成 USB 时，按实际固件配置核对当前 ESP-Iris 的 [CDC 通信说明](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/ESP-Iris/components/esp_iris/docs/gateway-connections.md`）
和[可选 WebUSB 配置](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/ESP-Iris/components/esp_iris/docs/webusb.md`）。
工作区设备操作仍通过 `python mosaico.py` 执行。

先核对工程和设备。多设备时明确指定目标。其他工程占用时先协调，禁止强停 Gateway 或清除归属。
只查日志时不要重启、安装或修改设备设置。

### 实时证据与下一步

设备操作前先查看主机归属和被动发现结果：

```sh
python mosaico.py iris status --all --json
python mosaico.py iris list --details --json
```

协调归属后，通过 `iris run --project <project>` 或 `iris claim` 建立实时握手。
执行 `python mosaico.py iris device-status --project <project> --json`，读取实时
Device ID、Boot ID、固件模式与 `stale=false`。该命令拒绝将缓存状态当作实时证据。
离线或握手失败时，不能把旧查询结果当成当前状态。

Agent 使用 CLI JSON 获取状态、日志和操作记录；查看已有操作使用
`python mosaico.py iris operation-status <operation-id> --project <project> --json`。
获取设备画面使用 `python mosaico.py iris screenshot device.png --project <project> --json`，
直接查看保存的图像，并保留返回的身份与操作信息。不要通过截取工作台网页获取设备数据或画面。


## 项目历史与证据

写入前确认授权，保存必要的日志和崩溃证据。记录工程、设备与操作 ID。
中断后先查原操作，结果不明时不要重复写入。重启后检查同一设备的新 Boot ID、
固件版本、健康状态和目标功能。结束自己的监控，保留其他客户端会话。

配对、接管和会话管理见 [Utils 设备指南](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/docs/device-operations.md`） · [Recovery](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/docs/recovery.md`）.
