# ESP-Mosaico 硬件集成

[English](hardware-integration.md) · [固定版本的 BSP、模板与示例](README_CN.md#上游参考文档)

先核对主板版本、模块、槽位及输入输出需求。可行性咨询只给出可行方案、依据和待确认项。

## 按需求查找能力

1. 从[锁定版本的 BSP 索引](README_CN.md#上游参考文档)（`submodule/esp-mosaico-bsp/README.md`）查找组件、公共头文件和示例。
   区分板载和选配硬件，分别确认输入与输出能力。
2. 检查模块变体、接线、总线及引脚归属、供电与调试通道冲突。禁止改写 EEPROM 来识别模块。
   只追问会影响方案的缺失信息。
3. 由板级适配层管理驱动，限制队列长度，及时归还缓冲，避免阻塞 UI。
   失败、拔出和退出时释放资源，验证缺少设备和重试路径。
4. 遵守[共享存储约定](../projects/AGENTS.md#nand-file-storage)，将应用文件隔离在
   `/nand/<app_slug>/` 下，故障时保护用户文件。
   [复用系统设置](vibe-settings_CN.md)，处理离线状态。
5. 扩展槽规则见 `submodule/esp-mosaico-bsp/components/mosaico_module_mgr/README.md`。
   Camera 与 Touch Expansion 仅使用左槽。两个槽共享子板 I2C 总线，活动驱动独占占用槽位。
   模块缺失或热拔出时须降级到明确的界面状态。左槽 Camera 与 USB Serial/JTAG 引脚冲突，
   日志与监视须改用 UART。
6. 多板磁吸拓扑先在主机上用
   `submodule/esp-mosaico-bsp/components/mosaico_wall_layout/README.md` 与
   `submodule/esp-mosaico-bsp/components/mosaico_wall_touch/README.md`
   演练可移植布局和跨屏滑动逻辑，再在实机上用
   `submodule/esp-mosaico-bsp/components/mosaico_wall_link/README.md`
   验证双 BMM150 与 ESP-NOW 对端行为。
7. 复用模块化 USB Host、硬件 JPEG/PPA、音频/DSP 或 C11 画布/字体组件时，查阅
   [上游参考文档](README_CN.md#上游参考文档)。

## 显示与功耗

- CO5300 使用 SPI3 QSPI。局部刷新需要 X 起点和宽度都按 4 像素对齐。例如将左闭右开区间
  [13, 34) 扩展为 [12, 36)，裁剪到 480×480 屏幕内，扩展部分也要正确绘制。
  Utils 的 Hello World 在 `components/app_display/app_display.c` 中配置 GSP 对齐。
- 出现条纹时，对比固定频率和 DFS、PSRAM 直传和 SRAM 中转、整帧和局部刷新、TE 开关。每次只改变一个变量，保留共享 BSP 源码，参考[应用示例](README_CN.md#上游参考文档)。
- 手动浅睡眠前停止接收新的帧构建请求。等待当前构建结束或安全取消，提交最终画面，
  确认所有脏区都已成功提交，再等显示完成和最后一段 DMA 结束，最后释放缓冲与显示 PM 锁。
  刷新请求入队不能证明画面已经显示。超时或失败时暂缓睡眠，保留安全重试路径。
- 暂停相关外设，配置唤醒源，复核休眠请求仍然有效。唤醒或入睡失败时恢复外设、亮度和网络。
  检查唤醒手势是否误触。AOD 可以在 MCU 睡眠时保持画面，仍需单独验证实际睡眠状态与电流。

## 验证证据

先用 [GSP 原生预览](project-init_CN.md#首次原生预览)或[游戏仿真](game-development_CN.md#从空白游戏开始)检查状态与交互。获准上板后验证显示、真实输入、
持久化、网络重连和多次睡眠唤醒。分别报告固件身份、观察结果与未覆盖项。
操作前核对[设备归属](device-operations_CN.md)。
