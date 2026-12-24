# 交付 Idea

[English](ideas-release.md) · [CLI 命令](mosaico-cli_CN.md#ideas-文件发布)

1. 记录应用提交、工作区依赖和功能验证范围。打包已有工程时保留应用源码和交互。
2. 按[配置样例](templates/mosaico-ideas.json)准备作者清单，按需使用[英文](templates/README.en.template.md)、
   [中文](templates/README_CN.template.md)与[网站](templates/website-README.template.md)模板。
   替换路径、分类、版本与许可信息。上传草稿前也要确认素材授权。
3. 构建普通应用的系统更新包，检查固件版本、分区和资源。排除凭据和维护固件。
4. 按 CLI 文档离线执行 `project package` 和 `project validate`，记录 ZIP 和已验证固件的哈希。
   如果只要求打包，到这里结束。
5. 获得上传授权后核对账号与目标项目的公开 ID，上传已验证的 ZIP，确认草稿状态、图库顺序和视频播放。
   送审和公开发布分别确认。

## 规范来源

以[固定版本的 Utils 发布协议](README_CN.md#上游参考文档)为准。工作区的
`submodule/esp-mosaico-utils/mosaico-tools/` 下，作者配置使用
`mosaico-ideas.schema.json`，打包结果使用 `docs/ideas-file-release/upload-manifest.schema.json`。
固件另有自己的清单。校验失败时修正输入后重新生成。

需要独立仓库交付记录时，参阅[技能索引](../.agents/skills/README.md)。在外部工程中使用工作区绝对路径。

## 上传草稿前

直接使用 CLI 上传时也要核对[发布清单](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)。
替换所有 `{{…}}` 标记，删除不适用的示例。说明原作与实际改动，按文件或明确的分组记录
代码、图片、字体和音频的作者、来源、许可及署名。不要默认开源。授权凭证留在本地，
上传草稿前确认固件内嵌资源也能分发。仅持有 ZIP 时，无法核实的项目需向提供方确认。

保留 480×480 原始画面。封面和轮播图推荐 16:9（1280×720 或 1920×1080），
可延展背景或在两侧排版，避免拉伸和裁掉关键控件。其他比例仍可打包，正文插图按内容排版。
检查图片、视频和元数据是否泄露配网信息、密钥、二维码、定位或个人照片。
首次发布或功能大改时可在图库首张静态封面后添加视频，保存后重开草稿确认能播放。
小版本更新优先复用仍准确的素材，重点检查变更项。
