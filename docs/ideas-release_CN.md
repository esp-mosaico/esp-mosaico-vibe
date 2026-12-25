# 交付 Idea

[English](ideas-release.md) · [CLI 命令](mosaico-cli_CN.md#ideas-文件发布)

本地打包和校验以工作区 CLI 为准。Agent 助手补充审计与上传前预览。
已有合法 ZIP 无需再次打包。

## 选择交付物

| 需求 | 处理方式 |
| --- | --- |
| 本地测试固件 | 按项目支持的 `system-update-bundle` 目标构建，核对 `.irisfw` 并返回哈希。安装另行处理。 |
| 已有 ZIP | 用 `python mosaico.py project validate dist/release.zip --json` 校验，无需源码、Git 历史或重编。 |
| 首次准备 Ideas ZIP | 根据实际功能准备介绍、素材和双语设备展示。仅有固件无法提供这些资料，按下文流程补齐。 |
| 公开源码 | 另行检查真实许可证、第三方声明、历史与可复现性。仅要求发包不包含推送源码。 |

正式可复现构建先整理资料，获得授权后再做必要的 Git 提交。新建工程默认没有首次提交。
在应用仓库外记录依赖版本，然后构建、核对、打包。本地 ZIP 校验通过不代表已有干净源码和可复现构建证据。

## 选择线上目标

上传前核对实际账号和线上状态，使用目标站点启用的分类 ID，不要猜测分类。

- 仅为新项目创建草稿。已有未提交草稿使用项目公开 ID，不能用六位安装码代替。
  **更新草稿会替换全部元数据**（Agent API 目前无草稿读取或 CAS 接口）。
  只换固件也要先在网站核对原介绍、封面、链接和图库能否保留。
- 已发布的应用走所有者的编辑页，保留未变内容。审核中先查状态，退回时先读反馈。
- 目标不明或上传响应丢失时，先到网站核实结果，避免创建重复项目。预览草稿后，
  按用户明确授权的范围送审或公开发布。

## 准备新的发布包

1. 记录应用提交、工作区依赖和功能验证范围。打包已有工程时保留应用源码和交互。
2. 按[配置样例](templates/mosaico-ideas.json)准备作者清单，按需使用[英文](templates/README.en.template.md)、
   [中文](templates/README_CN.template.md)与[网站](templates/website-README.template.md)模板。
   替换路径、分类、版本与许可信息。上传草稿前也要确认素材授权。
3. 构建普通应用的系统更新包，检查固件版本、分区和资源。排除凭据和维护固件。
4. 在 Vibe 根目录离线打包并校验，记录固件和 ZIP 的哈希。已有 ZIP 只执行校验。
   如果仅要求打包，到此停止。模板没有默认分类，准备上传时先在 `project.category_id` 填入站点有效分类再打包。

```sh
python mosaico.py project package --project projects/my_app --output dist/release.zip
python mosaico.py project validate dist/release.zip --json
```

## 上传前先做本地预览

按[发布环境说明](../.agents/skills/mosaico-ideas-release/references/release-workflow.md)准备 uv 或指定 `MOSAICO_RELEASE_PYTHON`。离线操作前先备好依赖。

在 Vibe 根目录用准备发送的 ZIP 预览。将命令中的应用和 ZIP 路径替换为实际路径。替换草稿时将 `--create` 换成 `--update PUBLIC_ID`。

```sh
python3 .agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py upload --preview --workspace . --project projects/my_app --package "$PWD/dist/release.zip" --create
```

先处理 `blockers`，重新预览取得 `preview_id`。它关联 ZIP、站点、目标和发布类型，线上分类可用性仍要另行确认。
向用户展示目标、哈希、版权和素材提示，解决未确认项。ZIP 或目标变化后重新预览。
得到授权后按[上传流程](../.agents/skills/mosaico-ideas-release/references/release-workflow.md)核对账号和目标，只发送一次。
在网站检查草稿、图库顺序及视频播放。送审和公开发布分别确认。

## 规范来源

协议硬约束由[固定版本的 Utils](README_CN.md#上游参考文档)维护：
[作者配置 Schema](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/mosaico-ideas.schema.json`）、
[ZIP 清单 Schema](README_CN.md#上游参考文档)（`submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/upload-manifest.schema.json`），
以及最小 CLI 上传技能（`submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/`）。
固件另有自己的清单。校验失败时修正输入后重新生成。

本仓库的 `mosaico-ideas-release` 是发布内容规范的唯一入口（统一兼容版本/Vibe Mode 版本、
外设与所需配置章节、图片尺寸/体积建议、中英文单语 16:9 演示视频及非 GitHub 源码发布引导）。
需要独立仓库交付记录时，参阅[技能索引](../.agents/skills/README.md)。在外部工程中使用工作区绝对路径。

## 上传草稿前

直接使用 CLI 上传时也要核对[发布清单](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)。
替换所有 `{{…}}` 标记，删除不适用的示例，并按[网站介绍模板](templates/website-README.template.md)
写明 Vibe Mode 开发与实测版本、硬件与外设需求、所需配置、返回方式、署名及源码获取方式。
源码发布**不依赖 GitHub 登录**：可通过 `project.external_links` 填写任意公开仓库链接
（`github` / `oshwhub` / `makerworld` / `other`），或在 `website.attachments` 附带干净源码压缩包（`≤ 20 MiB`），
或明确标注“源码暂未公开 / 仅分发固件”。不要默认开源，授权凭证留在本地，
上传草稿前确认固件内嵌资源也能分发。

保留 480×480 原始画面。图片与包体积硬限及推荐值（含 16:9 封面推荐 `≤ 2 MiB`、`64×64` RGBA 图标 `≤ 64 KiB`）
以及中英文单语 16:9 演示 MP4 规范统一见[发布清单](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)
和[演示视频指南](../.agents/skills/mosaico-ideas-release/references/demo-video-guide.md)。
检查图片、视频和元数据是否泄露配网信息、密钥、二维码、定位或个人照片；保存草稿后确认图库顺序与视频播放，
小版本更新优先复用仍准确的素材，重点检查变更项。
