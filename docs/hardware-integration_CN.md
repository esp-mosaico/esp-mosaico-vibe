# ESP-Mosaico 硬件集成

[English](hardware-integration.md) · [固定版本的 BSP、模板与示例](README_CN.md#上游参考文档)

新建和移植应用时，先确认板卡版本、扩展插槽、目标应用和唤醒需求，记录实际测试条件。

| 需要确认的问题 | 核对依据 |
| --- | --- |
| 引脚、总线与驱动 | 当前 BSP 的 `components/esp-mosaico-bsp/include/bsp/esp_mosaico.h` 和模块 README。不同板卡的 LCD 复位、时钟和 I²C 引脚有差异。 |
| 应用可写区域 | 当前 Utils 的 `mosaico-tools/product_contract.json`、应用集成文档和[共享设置职责](vibe-settings_CN.md)。 |
| 实际生效的配置 | 生成的 `sdkconfig`、CMake 缓存和构建日志。区分 Kconfig 默认值与模板覆盖值。 |
| 性能预期 | 在目标工程实测，记录版本、CPU 和总线频率、内存路径、负载及显示模式。案例数据仅供比较。 |

## 按需求查找能力

在 `submodule/esp-mosaico-bsp/examples/` 查看[固定版本的 BSP 示例](README_CN.md#上游参考文档)。
按实际板卡版本核对示例 README 和驱动声明。复用示例的集成方法，设备操作统一走 `mosaico.py`。

| 用户目标 | 需要确认的硬件 | BSP 示例或接口 |
| --- | --- | --- |
| 触屏、AI 或 BOOT 输入 | 板载显示、触摸和按键 | `hmi_demo`、`button_led_test` |
| 倾斜、翻转、晃动 | 板载 IMU | `imu_gesture` |
| 麦克风、扬声器、振动 | 板载 Codec 和马达 | `audio_loopback`、`bsp_motor_set_strength` |
| 保存文件或照片 | 板载 NAND，拍照另需左槽摄像头 | `mosaico_nand_storage`、`camera_photo_app` |
| 摄像头取景 | 左槽摄像头和兼容的通信路径 | `camera_lcd_preview` |
| 靠近或移动检测 | 测距用 ToF，人体感应用带 PIR 的交互模块 | `tof_distance`、`interaction_board_demo` |
| 热成像或点阵灯 | 对应的扩展模块 | `thermal_camera`、`matrix_rgb_led` |
| 识别未知模块 | 实际插槽、描述符与驱动支持 | `module_slot_scan` |
| 多设备互动 | 板卡数量、磁吸布局和设备通信 | `magnetic_interaction_demo`、`espnow_chat` |

矩阵灯板不一定带按键。分别核对行列数、灯光和输入输出映射。不要为了识别模块改写 EEPROM。
缺少设备时记录缺项，用模拟数据验证业务逻辑。相机相册还要覆盖采集失败、空间不足、重试和拔出。

## 显示与功耗

- CO5300 使用 SPI3 QSPI。局部刷新需要 X 起点和宽度都按 4 像素对齐。例如将左闭右开区间
  [13, 34) 扩展为 [12, 36)，裁剪到 480×480 屏幕内，扩展部分也要正确绘制。
  Utils 的 Hello World 在 `components/app_display/app_display.c` 中配置 GSP 对齐。
  自定义绘制路径不能依赖 LVGL 的取整逻辑。
- RGB565 整帧为 460,800 字节。40 MHz 四线总线的纯数据传输约需 23 ms。
  核对 TE、缓冲、旋转与字节序，记录实际帧间隔和最差帧。
- 出现条纹时，分别对比固定频率和 DFS、PSRAM 直传和 SRAM 中转、整帧和局部刷新、
  TE 开关。每次只改变一个变量，保留共享 BSP 源码，参考[应用示例](README_CN.md#上游参考文档)。
- 手动浅睡眠前停止接收新的帧构建请求。等待当前构建结束或安全取消，提交最终画面，
  确认所有脏区都已成功提交，再等显示完成和最后一段 DMA 结束，最后释放缓冲与显示 PM 锁。
  刷新请求入队不能证明画面已经显示。超时或失败时暂缓睡眠，保留安全重试路径。
- 暂停相关外设，配置唤醒源，复核休眠请求仍然有效。唤醒或入睡失败时恢复外设、亮度和网络。
  检查唤醒手势是否误触。AOD 可以在 MCU 睡眠时保持画面，仍需单独验证实际睡眠状态与电流。

## 输入、扩展与反馈

- 触摸和按键使用 BSP 接口。绘制和命中测试采用同一方向变换，避免重复旋转。
  检查圆角、拖动取消、开机时按住的键和页面切换后释放事件。保留 AI 和 BOOT 的系统行为。
- 获取驱动前核对插槽与模块身份。两侧共享 I²C 和复用资源，尊重独占关系。
  检查拔出、缺失与重试。IMU 与磁传感器阈值按整机实测校准。
- 在板级适配层管理 Codec、马达和 LEDC。按 BSP 能力使用 `bsp_motor_init()` 和
  `bsp_motor_set_strength()`，检查 PWM 配置和定时器冲突。合并快速重复反馈，退出时停振，
  验证马达不会反复触发手势。静音和触觉分别控制。
- 在显示、无线和音频同时工作时测量内部 SRAM、PSRAM 的空闲量、最大连续块和任务栈余量。
  按实际 Iris 服务栈与 RPC 消息上限确定分块大小，阻塞操作交给工作任务。

## 摄像头、存储与网络

- 当前 BSP 的摄像头仅支持左槽。按 `mosaico_module_camera` 生命周期使用，重启、停流或关闭前
  归还所有帧。需要保留的内容在归还前复制或编码。部分信号与 USB Serial/JTAG 冲突，
  采集前确认可用的[设备通信路径](mosaico-cli_CN.md)，统一通过 `mosaico.py` 操作设备。
- NAND 使用 SPI2。按[应用存储规则](../projects/AGENTS.md#nand-file-storage)使用 BSP 存储组件。
  关闭文件后再回收空间。写入失败要如实提示并保留恢复入口，禁止自动格式化。
- 联网应用[复用 Vibe Mode 配网](vibe-settings_CN.md)。验证缺键、换网和离线恢复。
  应用自己的覆盖值写入默认 NVS 的独立命名空间。

## 验证证据

先用 [GSP 原生预览](project-init_CN.md#首次原生预览)或[游戏仿真](game-development_CN.md#从空白游戏开始)检查状态与交互。获准上板后验证显示、真实输入、
持久化、网络重连和多次睡眠唤醒。分别报告固件身份、观察结果与未覆盖项。
操作前核对[设备归属](project-gateway_CN.md)。
