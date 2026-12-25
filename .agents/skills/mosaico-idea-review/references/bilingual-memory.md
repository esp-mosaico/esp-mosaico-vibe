# Bilingual resource and memory checks

Use these checks when storage or runtime capacity is tight. Registered files
still count when hidden or lazily loaded. Hiding an image does not guarantee
that a texture is released. A decoded 480×480 RGB565 image needs 460,800 bytes.
Two resident images need about 900 KiB before atlas, alignment and buffer costs.
PNG size alone cannot predict peak RAM. Embedded assets can occupy PSRAM at
startup under `CONFIG_SPIRAM_XIP_FROM_PSRAM`.

| Evidence | What to record |
| --- | --- |
| Static | Original hashes, added bytes, font and atlas sizes, partition headroom and live texture count |
| PC simulation | Changed screens and host memory, with unobserved paths listed |
| Authorized hardware | Free, minimum free and largest blocks in internal SRAM and PSRAM, peak switch usage, dropped frames and failed loads |

Record both `heap_caps_get_free_size` and `heap_caps_get_largest_free_block`
on the busiest page and after switching both ways. Do not infer device peaks,
long-term stability or untested scenes from host results.

## Resolve resource pressure

1. Preserve original image hashes, font sizes, coordinates and canvas geometry.
   Keep the other language visually consistent. Retain baked text where used.
2. Check where images are stored, embedded, decoded and cached. Try loading
   only the selected language. Release reconstructible resources when safe,
   retain rollback information, and review packing and cache policy.
3. Measure strings, fonts and glyph tables independently. Subset only with
   full coverage. Warm glyphs only for an actual runtime cache.
4. If still over budget, report partition sizes, both memory classes, largest
   blocks, texture counts and visible differences. Present alternatives with
   comparable costs before making any visual or functional tradeoff.

Rebuild affected firmware inputs. Check hashes and inspect text bounds directly.
Report partition, simulator and hardware results separately. A known overflow,
failed registration, load or allocation prevents a pass. Use actual largest
allocation needs rather than a universal free-memory threshold.
