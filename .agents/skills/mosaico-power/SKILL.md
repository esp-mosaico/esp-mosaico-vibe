---
name: mosaico-power
description: >
  Analyze battery use, DFS-related panel artifacts, AOD, sleep transitions and wake
  failures (续航、低功耗、降频花屏、唤醒黑屏). Start from configuration. Excludes generic logging,
  driver selection and ordinary rendering optimization.
---

# ESP-Mosaico 功耗配置

适用 ESP32-S31、CO5300 OLED、CST9217 触摸（BSP 使用 CST9220 驱动接口）；其他硬件先核对型号与驱动。

| 要查什么 | 入口 |
| --- | --- |
| 运行、DFS、light sleep、deep sleep 怎么设置 | [ESP 电源模式](references/runtime-modes.md) |
| DFS 下显示传输怎么保护 | [DFS 与 DMA](references/dfs-display.md) |
| 显示、触摸、Wi-Fi、USB 怎么省电和恢复 | [外设配置](references/sleep-peripherals.md) |
| 各模式电流、亮度与颜色对照 | [功耗数据](references/measurements.md) |

先核对应用实际依赖的固件版本；[Vibe 模式表](references/runtime-modes.md#vibe-实现与版本边界)说明了配置参考与版本边界，不能据此假定已安装设备支持。再选择需要保留的显示、联网与唤醒能力，配置对应模块。临时调暗或睡眠退出后恢复用户亮度；没有画面变化不提交帧，后台任务尽量等待事件。
遵循工作区固定 SDK、构建和 `mosaico.py` 设备操作规则。

## 按使用场景选策略

先明确可接受的唤醒延迟、画面保留要求和必须保持的网络连接。以下是候选方案，按目标工程验证。

| 场景 | 空闲时 | 进入更深休眠前 |
| --- | --- | --- |
| 时钟 | 时间字段变化才刷新 | 需要保留画面时评估 AOD，按显示精度安排唤醒并验证走时 |
| 电子宠物 | 降低非交互动画频率 | 允许暂停时保留静态画面，触摸后恢复原状态 |
| 天气 | 缓存上次结果，限制重试 | 判断是否允许断网，唤醒后按数据时效刷新 |
| 游戏 | 暂停时停止无效提交 | 保存进度，确认计时和恢复策略 |
| 相册 | 静止时停止解码 | 归还采集帧、关闭文件并释放已占用的外设 |

DFS 后花屏或唤醒黑屏时，先核对工程、板卡、时钟和显示路径。
按工作区 `docs/hardware-integration_CN.md` 检查。没有设备可先核对配置并设计对照，
不能把模拟器结果当作面板稳定性或电流证据。测量时记录供电、亮度、联网状态、采样区间和固件版本。
