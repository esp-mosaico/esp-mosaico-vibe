---
name: mosaico-idea-review
description: >
  Evaluate an existing Mosaico application for functional regressions, localization and
  hardware coverage (验收、双语检查、先别改). Review is read-only unless repairs are requested.
  Excludes feature creation, adding a language, packaging and publishing.
---

# 现有应用验收

默认只读。根据工作区 `docs/project-init_CN.md` 选择已有应用。独立安装时以
`ESP_MOSAICO_VIBE` 指向的工作区为公共文档根目录，参阅 `docs/standalone-app_CN.md`。
本目录的 `references/`、`scripts/` 和 `assets/` 可独立使用。

1. 记录应用版本、板型、依赖、目标行为和已有证据。只要求验收时不改文件、不刷机、
   不打包、不操作账号或上传。已有工程不明确时先澄清。
2. 依据[验收清单](references/review-checks.md)检查页面、输入、状态、持久化和外设。
   移植前后逐项比较插槽、方向、按键和输出。识别成功不能证明输出正确。
3. 仅在授权整改时使用[修复指引](references/repair-guide.md)，保留用户改动、原有视觉、
   UI 引擎和按键语义。按产品需求检查语言功能，日常验收不强制新增语言页。
4. 按需检查[引擎适配](references/ui-engine-routing.md)、[资源](references/runtime.md)
   和[内存](references/bilingual-memory.md)。已有检查清单时，在本目录运行
   `python -B scripts/check_ui.py --repo "$PROJECT" --spec "$SPEC"`。
   GSP 已编译字体检查加 `--build "$BUILD"`，图片对比需要 Pillow。保持系统配置只读。
5. 按用户范围检查原生交互。对已修改的界面先验证模拟器行为，包括截断、焦点、
   返回路径和状态恢复。实机操作需有授权，遵循工作区设备规范。
6. 输出工程路径、版本、问题位置、复现步骤、预期行为、修改与剩余风险。
   分列源码、主机、仿真、实机结果。缺少条件时标为未验证。另有发布任务时交接版本与证据。
