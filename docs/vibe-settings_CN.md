# 应用复用 Vibe Mode 设置

[English](vibe-settings.md) | [返回索引](README_CN.md)

Vibe Mode 保存设置，不代表另一个应用启动后已自动应用。开发 UI 或游戏时，先确认
需要继承哪些设置，再在应用的设备适配层读取；便携模型不直接访问 NVS 或 Wi-Fi 驱动。

## 读取共享凭据与自定义键（公开接口）

对于在 **Vibe Mode > 设置 > Wi-Fi** 中配网保存的 `wifi_ssid` / `wifi_password`，
以及在 **Vibe Mode > 设置 > 共享信息** 中配置的自定义用户键，请直接调用
`esp_mosaico_app_recovery` 提供的公开接口 `mosaico_shared_get()`，不要自行打开
NVS 读取（在组件 CMake 中声明 `esp_mosaico_app_recovery` 与 `mbedtls` 为私有依赖）：

```c
#include "mbedtls/platform_util.h"
#include "mosaico_shared.h"

static esp_err_t use_shared_api_key(void)
{
    /* Max 256 UTF-8 bytes + NUL; oversized values return ESP_ERR_NVS_INVALID_LENGTH.
     * Move buffers >128 bytes off the stack (heap/persistent buffer) on shallow-stack tasks and still zeroize them. */
    char api_key[257] = {0};
    esp_err_t err = mosaico_shared_get("api_key", api_key, sizeof(api_key));
    if (err == ESP_OK) {
        /* Validate and consume api_key here without logging it. */
    }
    mbedtls_platform_zeroize(api_key, sizeof(api_key));
    return err; /* Handle ESP_ERR_NVS_NOT_FOUND or other errors without erasing sysmeta. */
}
```

使用 Hello World 模板创建的工程可直接使用 `components/app_config/` 中的
`app_config_load_wifi()` 读取 `wifi_ssid` / `wifi_password` 成对凭据；详见
`submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`
（在线链接见[上游参考文档](README_CN.md#上游参考文档)）。

## 存储约定与职责

下表说明 Vibe Mode 在 NVS 分区 `MOSAICO_SYSMETA_PARTITION`（定义在
`mosaico_recovery_contract.h`，当前为 `sysmeta`）中的存储约定。`shared` 键请优先使用
`mosaico_shared_get()`；`vibe_prefs` 属于当前 Vibe Mode 固件的存储约定而非稳定公共
ABI，应用设备适配层应集中做只读访问，升级 Vibe Mode 固件时请结合
[上游参考文档](README_CN.md#上游参考文档)中的发布页核对变更（最低支持版本见
`submodule/esp-mosaico-utils/mosaico-tools/product_contract.json`）。

| 内容 | namespace / key | 类型与语义 |
| --- | --- | --- |
| Wi-Fi 名称、密码 | `shared` / `wifi_ssid`、`wifi_password` | NVS 字符串；通过 `mosaico_shared_get()` 读取并校验长度，开放网络的空密码有效 |
| 自定义共享条目 | `shared` / 用户键 | NVS 字符串；通过 `mosaico_shared_get()` 读取，只读应用声明需要的键 |
| 亮度 | `vibe_prefs` / `brightness` | `u32`，有效范围 20–100，缺失/越界默认 80；面板百分比，不是软件 RGB 增益 |
| 语言 | `vibe_prefs` / `lang` | `u32`，1 英文、2 简体中文 |
| 息屏时间 | `vibe_prefs` / `timeout` | `u32`，秒，0 表示不自动息屏；上限 600；缺失/读取失败回退 0，旧值 180 及大于 600 归一化为 120 |
| 触觉反馈 | `vibe_prefs` / `haptics` | `u32` 布尔（0/1），默认开 |

关于 Wi-Fi 命名空间：`sysmeta/shared` 保存供普通应用读取的当前共享 Wi-Fi 凭据；
`sysmeta/wifi` 属于 Vibe Mode 内部保存的已记住网络列表。普通应用只应读取 `shared`，
不要读写 `wifi` 或建立另一套全局凭据。凭据存在不代表当前已联网，连接状态需从应用自己的
网络服务获取。

## 应用适配

- 按需初始化已有 NVS 分区并以 `NVS_READONLY` 打开 `vibe_prefs`。初始化/读取失败时
  关闭句柄、返回可辨识错误并使用应用约定的回退；不能擦除或格式化 `sysmeta` 来修复。
- 用正确的 NVS 类型读取，检查字符串容量、结束符、返回码和数值范围。Wi-Fi 缺失时
  呈现未配置状态，不把错误或超长密码当成开放网络。不要硬编码或输出密码、token，用完
  清理临时凭据缓冲，向 Wi-Fi 驱动传入共享凭据时使用 `WIFI_STORAGE_RAM`。
- 在面板初始化后通过板级亮度接口应用用户百分比。暂时调暗、AOD 或睡眠时保存原值，
  恢复后还原；不要为临时省电覆盖持久设置。息屏超时与停动画/DFS 空闲阈值分别处理。
- 模拟器注入相同含义的设置快照；设备端再验证“Vibe 修改设置 → 启动应用”的继承，
  以及缺失值、范围错误、联网失败和唤醒恢复。验证全局设置保持不变，不以模拟器替代设备验收。

公开 ABI 见 `submodule/esp-mosaico-utils/mosaico-tools/include/mosaico_recovery_contract.h`。
设备配网命令见 [CLI 文档](mosaico-cli_CN.md#命令职责)，设备写入仍仅通过 `mosaico.py`。
