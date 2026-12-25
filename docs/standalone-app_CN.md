# 在工作区外开发独立应用

[English](standalone-app.md) · [工程选择](mosaico-cli_CN.md#选择工程与设备)

## 选择工程布局

| 当前情况 | 建议 |
| --- | --- |
| 在 `projects/` 内生成的应用 | 默认留在原位置。独立 Git 历史不保证相对 CMake 路径可迁移。 |
| 已支持外部 Vibe 依赖的应用 | 保留自己的仓库，明确指定兼容的 Vibe 工作区。 |
| 自带 Utils、BSP 子模块 | 初始化应用声明的依赖，发版前核对与目标工作区的版本差异。 |
| 移动整个工作区 | 参考[工作区迁移](workspace-migration_CN.md)，使用新构建路径。 |

当前没有单应用自动导出。单独迁移时保留源码、未提交修改、输入资源和生成工具。
先检查 CMake、组件清单、生成路径和主机适配层，获得授权后再调整。
在原目录外重新构建验证。仅设置环境变量不会改写相对引用。保留固件分区契约和 SDK 固定版本。

## 同时指定工作区与应用

以下示例适用于已完成环境配置的外部 GSP 工程：

```sh
export ESP_MOSAICO_VIBE=/absolute/path/to/esp-mosaico-vibe
APP=/absolute/path/to/my_app
cd "$ESP_MOSAICO_VIBE"
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python mosaico.py project sim --project "$APP" --interactive
```

先核对[首次预览条件](project-init_CN.md#首次原生预览)。`--project` 相对调用目录解析。
从其他目录运行时，子命令前使用 `python "$ESP_MOSAICO_VIBE/mosaico.py" --workspace "$ESP_MOSAICO_VIBE"`。
应用自身需要支持依赖发现。检查工程实际读取哪些变量，包括 `ESP_MOSAICO_VIBE`、
`MOSAICO_UTILS_ROOT` 和 `MOSAICO_BSP_ROOT`。检查 `build/project_description.json` 中
的 `idf_path` 和 `build_component_paths`。保留工程专用补丁，报告依赖差异。
额外依赖示例见 [Hello Mosaico](README_CN.md#上游参考文档)。

## Agent 支持与跨会话交接

完整工作区提供[技能索引](../.agents/skills/README.md)。独立应用的可选安装包包含移植、
GSP 帧率优化、应用验收、图标和发布五项能力。它不安装 SDK、驱动或全部工作区技能。
在 Vibe 根目录用 `bash install_skills.sh --dry-run` 预演，按需安装并重启客户端。
升级前使用 `--check`，替换有修改或没有安装记录的副本前先备份。

用 `bash install_skills.sh --list` 查看清单。例如只安装 UI 和功耗技能时，
执行 `bash install_skills.sh --skill mosaico-ui --skill mosaico-power`。
检查和升级时重复相同的技能选择与复制模式。安装对当前用户生效，
请用 `ESP_MOSAICO_VIBE` 指定实际工作区。

缺少专项能力时打开完整工作区，或从所选 Vibe 根目录查阅[硬件指南](hardware-integration_CN.md)、
[预览指南](project-init_CN.md#首次原生预览)和[设备操作](mosaico-cli_CN.md)。
换会话时记录应用路径、提交、未提交改动、依赖位置、已确认设计、验证结果、风险和已知的草稿公开 ID。
写入前重新核对线上状态，交接材料不含凭据。
