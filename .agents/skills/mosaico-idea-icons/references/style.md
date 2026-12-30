# Launcher artwork and editable geometry

Use these guidelines for smooth launcher pictograms. System button glyphs and
the home screen's dot-matrix graphics have different requirements.

| Element | Guidance |
| --- | --- |
| Tile | Solid rounded square `#202326`, transparent corners, no border, shadow or gradient |
| Foreground | `#F0F2F1`, rounded strokes and joins with selective solid fills |
| Accent | Orange `#FF6439` by default. Ice `#A6CFDB` for information or sensing and sand `#E3C17B` for selection or calculation are alternatives. |
| Silhouette | One object or action. Separate parts with negative space. |
| 108 px | Radius 18, typical visible span 76–84 px and stroke 4.5–5.5 px. Adjust optical centering. |
| 96 px | Radius 18. Render at the target size to preserve corner shape. |
| 64 px | Radius about 11. Verify device icon constraints for prebuilt resources. |
| 56 px | Radius 10, key strokes about 2.4–2.8 px. Check at actual size. |
| Other sizes | Scale from 108 units. At 512 px try radius 85. |

## JSON example

```json
{
  "id": "focus-timer",
  "accent": "orange",
  "shapes": [
    {"type":"circle","cx":54,"cy":60,"r":30},
    {"type":"line","points":[[54,42],[54,60]],"stroke":"accent"}
  ]
}
```

Use finite coordinates on a 108×108 grid. Keep the stroke envelope within
4..104 and allow extra margin where possible. The exporter draws the tile
and composites shapes in order using 4× supersampling.

- `line`, `polyline` and `polygon` take `points` pairs. A line needs exactly two.
- `circle` takes `cx/cy/r`, `ellipse` takes `cx/cy/rx/ry`.
- `rect` uses `x/y/w/h/r` with a corner radius.
- Defaults are `fill=none`, `stroke=paper` and `width=4.95`. Available colors
  are `paper`, `accent`, `muted`, `tile` and `none`.

Text, images and scripted SVG are outside the exporter's scope.
See `assets/examples/focus-timer.json` and `assets/examples/smart-plug.json`
for sample round and rectangular silhouettes.
