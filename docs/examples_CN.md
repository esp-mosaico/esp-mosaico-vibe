# 应用参考

[English](examples.md) · [固定版本参考](README_CN.md#上游参考文档)

| 目标 | 入口 |
| --- | --- |
| 创建带设备配置的最小 GSP 应用 | [创建 Hello World](project-init_CN.md)，执行 `python mosaico.py project init my_app` |
| 查看传感器、显示和休眠的完整应用 | [Hello Mosaico](README_CN.md#上游参考文档)，独立维护的 Idea |
| 开发支持主机预览的游戏 | [游戏开发指南](game-development_CN.md) |
| 查看外设接线与 NAND 存储示例 | [BSP 示例](README_CN.md#上游参考文档) |

构建 Hello Mosaico 前先看该仓库的 README 和依赖版本。下列路径相对于该独立仓库根目录。结合
`components/mosaico_power/factory_power.c` 与 `components/app_display/` 追踪睡眠进退，
在高负载和空闲状态下分别检查画面后再复用功耗设置。联网应用优先[复用 Vibe Mode 配网](vibe-settings_CN.md)。
完整示例、素材和构建产物留在各自的应用仓库。
