# Repair by content type

Limit edits to authorized findings. Preserve the layout, test inputs and
generated resources. Check the Utils template, partition protection, pins
and NVS ownership against the [acceptance checklist](review-checks.md).

## Optional language selector

Add the app's own selector only when requested and the input is available.
Trace BOOT short presses from the pinned board driver to app dispatch.
If an event disappeared, use the available board interface in the app adapter
without taking over back, pause or system long presses. Follow the
[engine guide](ui-engine-routing.md). Preserve the return path and current
state using the [runtime notes](runtime.md). On failure retain the old
language, report the reason and allow retry.

## Baked text and dynamic text

Trace strings through draw calls, widget bindings and selected atlas frames.
Include splash screens, fallbacks and composed strings. Preserve intentionally
bilingual controls and proper names. Review listing images separately.

For baked text, record the original path and hash. Preserve its pixels. Create
the other language on the same canvas with matching background, geometry and
type. Switch both variants using the same language state, updating references,
atlases and manifests. Do not replace the artwork with runtime labels to
reduce memory. See the [memory guide](bilingual-memory.md).

For dynamic text, refresh cached titles, labels and values together. Keep
readable font sizes. Add licensed fallback glyphs at the actual output size.
Prefer antialiasing or grayscale coverage. For binary alpha, rasterize at
the target size. Check measured widths and baselines. If a packer trims light
borders, reserve at least one transparent black pixel around each source
cell and update crop and draw geometry before packing.

- GSP: verify `bind`, `bind_target: text` and `font_charset_file`. Use
  `bind_target: visible` for image switching. Inspect each font size's
  characters, numbers and punctuation in the current `*.execution.json` under
  `build/esp-idf/main/gsp_gen_bundle/scene*/` where applicable. Check the
  actual simulated layout in addition to the source character list.
- Raylib: compare rendered frame names and generated atlases. Verify glyph
  coverage and count all registered files, live textures, clips and concurrent
  audio channels against the engine configuration.
- Other engines: use their native controls, visibility rules and font mechanisms.
