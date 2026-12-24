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
