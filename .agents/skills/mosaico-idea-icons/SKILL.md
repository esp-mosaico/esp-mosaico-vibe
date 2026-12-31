---
name: mosaico-idea-icons
description: >
  Create or adapt Mosaico launcher icons (应用图标、启动器图标、批量导出).
  Export editable SVG and small PNGs. Excludes web covers, logos and in-app animations.
---

# Mosaico launcher icons

Represent one primary object or action with a silhouette legible at 56 px.
Check existing project icons or render the JSON in `assets/examples/`.
Follow the [style guide](references/style.md) for colors and geometry.

1. Use the light foreground for recognition and one accent for emphasis.
   Avoid tiny digits, captions, screenshots and collages.
2. Keep editable geometry. Use the JSON exporter for supported shapes or the
   project's SVG tools for custom curves. Preserve margins and visual weight.
3. Inspect at 108, 96 and 56 px alongside existing icons. Simplify essential
   gaps below two pixels. Check optical centering, transparent corners, flat
   fills and the smallest silhouette.

## Export

From this directory, using Python with Pillow:

```sh
python3 scripts/render_icon.py assets/examples/focus-timer.json --out ./idea-icons
```

The exporter writes SVG, editable JSON, RGBA PNGs and a SHA-256 manifest
without network, firmware or listing changes. Substitute your own input file.
Use `--sizes 56,64,96,108,512` for additional sizes. Confirm the exact target
before using `--overwrite`.

For generated device resources provide a permitted static source to Utils.
For prebuilt resources, a supplied device icon must be a single-frame,
non-interlaced 64×64 8-bit RGBA PNG up to 64 KiB. Use `--sizes 64,108`
and verify the finished package.

Use a stable lowercase slug independent of the cloud project ID. Integrate
only when requested. Report the concept, accent, source, sizes and integration
status with a side-by-side small preview.

## Project languages

Check the approved `mosaico-locales.json` before adding any lettering.
Prefer a language-neutral symbol. Check glyphs and legibility at device size.
