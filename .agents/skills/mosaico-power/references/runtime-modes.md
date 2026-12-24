# ESP 电源模式与设置

| 模式 | 怎么设置 | 保留能力 |
| --- | --- | --- |
| 固定高频 | `esp_pm_configure()` 的 min/max 都设 320 MHz | 正常运行，作为功耗对照 |
| DFS | 开启 `CONFIG_PM_ENABLE`，配置 40–320 MHz，`light_sleep_enable=false` | 在线通信、显示和输入；空闲降频 |
| 自动 light sleep | DFS 基础上启用 `CONFIG_FREERTOS_USE_TICKLESS_IDLE`，`light_sleep_enable=true` | 由空闲调度及 PM 锁决定进入；Wi-Fi/USB 需支持对应协同 |
| 手动 light sleep | 排空外设 → 配置唤醒源 → `esp_light_sleep_start()` → 恢复外设 | RAM 和进程保留，函数返回后继续执行 |
| Deep sleep | 持久化必要状态 → 配置唤醒源 → `esp_deep_sleep_start()` | 唤醒重新启动，普通 RAM/任务不保留 |

## DFS 示例

```c
#include "esp_pm.h"

esp_pm_config_t config = {
    .max_freq_mhz = 320,
    .min_freq_mhz = 40,
    .light_sleep_enable = false,
};
ESP_ERROR_CHECK(esp_pm_configure(&config));
```

40 MHz 是本板可用的候选下限；先完成 [显示 DMA 保护](dfs-display.md)。配置下限不等于固定在该频率，20 MHz 尚不作为默认值。需要降频时让空闲任务阻塞，检查 PM 锁是否长期持有。

## Light sleep 进退顺序

1. 停止动画、等待最后一帧及 DMA 完成；按需求保留面板画面或关闭显示。
2. 暂停使用总线的任务；手动睡眠路径先处理 Wi-Fi/USB，见 [外设配置](sleep-peripherals.md)。
3. 仅配置应用需要的唤醒源，核对板级引脚和空闲电平，避免立刻误唤醒。额外启用 IMU 或 `esp_sleep_enable_timer_wakeup()` 时单独验证，不沿用为默认配置。
4. 检查唤醒配置返回值，调用 `esp_light_sleep_start()`；失败走外设恢复路径。
5. 返回后恢复外设、用户亮度和页面，再处理输入。

保留触摸/IMU 唤醒时不能切断对应芯片供电。Deep sleep 的唤醒源需使用目标芯片支持的接口，不能直接照搬 light sleep GPIO 配置。产品息屏时间与 DFS 停动画阈值分别设置。

## Vibe 实现与版本边界

以下为特定固件的历史对照。仅适用于具备 `CONFIG_VIBE_DFS_ENABLE`、`CONFIG_VIBE_LIGHT_SLEEP_ENABLE` 和
`CONFIG_VIBE_USB_WAKEUP` 的 Vibe 固件。找不到对应开关时，按实际实现验证，不能把息屏等同于 MCU 睡眠。工作区按需获取已审查的固件包，
具体开关、阈值和唤醒支持应按安装的固件版本核对。此表不表示其他 App 自动继承这些策略。

| 状态 | 进入与配置 | 显示、通信与退出 |
| --- | --- | --- |
| 正常运行 / DFS | `CONFIG_VIBE_DFS_ENABLE=y`，40–320 MHz，自动 light sleep 关闭 | 随任务与 PM 锁调频，不能按下限推断实际驻留 |
| 在线空闲 | 输入和业务同时安静 15 秒，页面及外设准入通过 | 停动画、AOD 20%、每秒业务轮询；首次触摸执行操作，首次 AI 仅恢复当前页 |
| 待机过渡 | `CONFIG_VIBE_LIGHT_SLEEP_ENABLE=y`；首页 AI 或自动息屏超时 | 约 900 ms 动画后排空最终帧；保留 AOD，USB 主机仍活跃时延后硬件睡眠 |
| 手动 light sleep | 业务、存储、外设和唤醒源准备通过；USB 条件见[外设配置](sleep-peripherals.md#usb) | 停 Wi-Fi，面板保持供电与画面；AI、触摸或 USB host resume 唤醒同一进程，回首页并恢复用户亮度、联网 |

自动息屏默认“永不”，已有 NVS 设置优先；可选 1/2/5/10 分钟。“永不”不禁用在线空闲或首页 AI 手动睡眠。15 秒在线空闲本身不触发硬件睡眠。
此配置不初始化 IMU、不配置运动唤醒或周期定时查电量；睡前挂起未使用的 IMU。触摸维持正常扫描；睡眠唤醒的触摸/AI 消费到释放，避免回首页误操作。
USB 的进入条件与验收项见[外设配置](sleep-peripherals.md#usb)；历史电流不能用于证明所用固件版本的功耗。

## Hello Mosaico 的低功耗实现

以下路径相对于独立的 [Hello Mosaico 参考仓库](../../../../docs/README_CN.md#上游参考文档) 根目录。对照
`components/mosaico_power/factory_power.c` 和 `components/app_display/`。
运行时启用 DFS，最低 40 MHz，最高取工程配置，关闭自动 light sleep。
由应用在外设就绪后主动睡眠。睡眠时钟页在刷新和 MCU 睡眠期间保持面板 Idle/AOD，
稀疏时钟每五秒更新一帧。退出后恢复原亮度与交互，分别测量静止、刷新和唤醒。

该版本在特定 BSP 上用构建期私有副本关闭 PSRAM 直传来规避花屏。
遇到条纹先对比固定频率与 DFS、整帧与分块传输、直传与 SRAM 中转，
核对最后一段 DMA 完成时刻。记录 BSP 版本和面板表现，避免直接改共享 BSP。
