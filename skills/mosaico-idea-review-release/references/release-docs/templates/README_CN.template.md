| 支持的芯片 | ESP32-S31 |
| ---------- | --------- |

# 应用中文名称

* [English Version](./README.md)

![应用中文名称](website/covers/cover-hero.png)

用一段简洁中文说明这款 **ESP-Mosaico（ESP32-S31）** 应用解决什么问题以及核心体验。

当前版本：**v0.1.0**（[Apache License 2.0](LICENSE) · [更新日志](website/CHANGELOG.md)）。

<!-- 若应用未接管高速 USB-C OTG 接口，请删除此提示块。 -->
> **如何返回 Vibe Mode**：运行本应用期间，板载高速 USB-C OTG 口由本应用独占，连接电脑不会枚举为 ESP-Iris 设备。可通过 **设置 -> Vibe Mode** 返回，或在关机后 **按住机身 AI 键开机** 强制进入 Vibe Mode。

## 核心功能

- 功能一（仅描述已验证实现的真实行为）。
- 功能二。

## 硬件要求

- **必需**：ESP-Mosaico（ESP32-S31）。
- **可选**：无（如有扩展板请明确区分）。

## 快速上手

1. 在 `esp-mosaico-vibe` 工作区下使用固定 ESP-IDF 提交 `7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe` 编译。
2. 通过 `python3 mosaico.py iris system-update --project projects/<name>` 安装到设备。

## 操作说明

| 操作 | 效果 |
| --- | --- |
| 点击 | 选择或切换 |
| AI 键 | 自定义功能或返回 |

## 许可证与署名

本项目基于 Apache-2.0 开源。内置字体与第三方素材许可见 [LICENSE](LICENSE) 与 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。
