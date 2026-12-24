# Idea acceptance checklist

Apply only the checks in the [requested scope](../SKILL.md). Use the
[repair guide](repair-guide.md) when changes are authorized.

## Application and peripherals

Trace inputs through the application to their outputs. Record slots, pins,
buttons, sensors, display and audio. After a port compare behavior and
failure recovery against the original. Verify independent buildability only
for a standalone handoff. In the selected Utils checkout, use
`mosaico-tools/templates/hello_world/partitions.csv` and the
`product_contract.json` and `raylib-toolchain.json` files under `mosaico-tools/`.

## Partitions and settings

- Check labels, types, offsets and sizes of `sysmeta`, `vibe_mode` and `nvs`.
  Preserve the immutable prefix and check for overlap and flash bounds.
  App-specific partitions can vary.
- Check the compiled partition table against the `.irisfw` manifest. Expect
  `main_app`, type `app`, subtype `ota_0`, no flags, target `esp32s31`. A normal
  build does not guarantee a current `system-update-bundle`. Confirm the project's
  `ESP_IRIS_PYTHON`. Never move offsets just to satisfy a label check.
- Reuse Vibe Mode Wi-Fi through `app_config_load_wifi()` or `mosaico_shared_get()`.
  Exercise missing keys, network changes and offline fallback. Omit credentials.
- Never erase or format `sysmeta` or clear other applications' data on NVS errors.
  Store small overrides in a unique app namespace in default NVS.
- When needed, read `vibe_prefs/lang` as a system fallback (1 English, 2 Simplified
  Chinese). On invalid data use the app default without writing it back. Only
  persist explicit choices in app storage.
- If the app owns volume, use a per-app `u32` in 0–100. Missing or invalid values
  return the app default without a write. Save only explicit changes. Skip unused settings.

## UI and optional language selection

Follow the [engine checks](ui-engine-routing.md). Only Raylib projects need checks
for the pinned Registry version, stale engine overrides, headers and board paths.
Preserve the initial scene. Trace the chosen selector from the actual input to
the handler, prevent touch-through and preserve application state. On save or
load failure keep the old language usable. Verify restart and both switch
directions on hardware before claiming device coverage.

For bilingual apps inventory titles, hidden states, toasts, overlays, results
and dynamic strings in both languages. Exclude logs and protocol fields.
Inspect original and translated images directly, recording original SHA-256,
dimensions, background, typography, alignment and overflow. Preserve the
original baked-text design. Decorative images need no duplicate.
Verify fonts, licenses and actual rendering at each size. Reuse prior evidence
only for unchanged content. Mark unobserved results explicitly.
