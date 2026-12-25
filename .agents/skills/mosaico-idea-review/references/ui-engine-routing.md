# Verify the existing UI engine

Preserve the original engine, language policy and return path. Use app-owned
or authorized assets. Check text, hit areas and state restoration in the
simulator. Record missing coverage.

| Engine | Checks |
| --- | --- |
| GSP | Inspect bindings, character sets, compiled `*.execution.json` and actual dynamic font sizes. |
| Raylib | Match frame names, atlases and glyphs. Test fallback on failed loads. |
| LVGL or other | Verify native layout, font coverage and language switching without adding another engine. |
