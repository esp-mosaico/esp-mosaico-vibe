---
name: mosaico-idea-icons
description: >
  Create or adapt Mosaico launcher icons (应用图标、启动器图标、批量导出).
  Export editable SVG and small PNGs. Excludes web covers, logos and in-app animations.
---

# Mosaico Idea 图标

沿用现有启动器图标语言，先识别应用最核心的一个动作或物件，再画出能在56 px读懂的简洁符号。产品叫Mosaico，但这些图标是平滑的线条/实心图形，**不是主页的点阵动画**。

1. 查看项目已有图标。缺少参考时可用本包 `assets/examples/` 中的 JSON 渲染样例。颜色、尺寸和图形规格见 [style.md](references/style.md)。
2. 设计一个主轮廓，加一个有意义的强调部位。白色承担主体，强调色不承担全部识别信息。不放应用名称、数字小字、截图或多场景拼贴。
3. 优先输出可编辑几何源。可按 `assets/examples/` 写一个 JSON，再运行下方脚本；若题材确需更自由的曲线，可直接画SVG并用项目现有矢量工具导出，保持相同色板、留白和尺寸。不要为适配基础图元而牺牲轮廓。
4. 在108/96/56 px实际尺寸检查，与现有图标并排比较：主体是否居中、视觉重量是否接近、最小尺寸是否仍能识别。小于2 px的关键缝隙应简化。确认透明圆角、纯色无阴影和尺寸后交付。

## 默认导出

`<skill>` 指本 SKILL.md 所在目录。脚本只需 Pillow，不读取应用/字体仓库，不联网、不烧录，也不自动改应用清单。

```sh
python3 <skill>/scripts/render_icon.py idea.json --out ./idea-icons
```

生成 `<id>.svg`、`<id>.icon.json`、56/96/108 px RGBA PNG和带SHA-256的manifest。先检查现有Python环境里的Pillow；复用项目已有环境即可。

- **发布图标**：`generate` 模式提供授权的静态源图，由 Utils 生成设备图标。`prebuilt` 模式使用已完成的设备资源，其中图标为 64×64、8-bit RGBA、非交错静态 PNG（≤64 KiB）。可用 `--sizes 64,108` 生成相应尺寸，再校验完整发布包。
- **需要封面尺寸时**：加 `--sizes 56,64,96,108,512`。已存在的目标文件默认拒绝覆盖；确认更新的是本次图标再用 `--overwrite`。

## 交给 Idea 工程

图标资源与应用ID分开命名：使用稳定的小写英文slug；不要从图标文件名猜云端UUID。参照项目自己的资源清单接入。


交付时说明图形含义、采用的强调色、可编辑源和导出尺寸，并展示小尺寸并排预览。尚未接入固件时如实说明。
