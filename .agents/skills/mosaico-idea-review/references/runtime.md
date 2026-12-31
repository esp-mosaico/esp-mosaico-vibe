# Optional runtime helpers

Use only the pieces missing from the application. Verify board polarity,
event sources, preference types and asset formats against the selected
dependencies. Copy adapted templates into an app-owned component. Keep build
files independent of the skill directory. Skip language UI and glyphs for
headless projects.

## Return to the current scene

[idea_ui.h](../assets/runtime/idea_ui.h) is engine independent. For each
locally sampled button, zero-initialize an `idea_key_t` and poll
`idea_short_press` with a pressed boolean and monotonic milliseconds.
Use the board's debounce and short-press bounds. The helper suppresses held
startup keys and long presses. Preserve existing press, repeat and long-press
semantics and avoid sampling events the platform already dispatches.

1. Save scene, focus, inputs, animation, timing and pause state when opening
   the selector. Pause only affected interactions and game clocks. Continue
   background sampling, alarms and real-time countdowns where appropriate.
   Consume opening and closing events through release.
2. Use the app's Raylib hit testing or GSP bindings. Serialize
   `idea_choose(&lang, choice, persisted, &ops, ctx)` on the app thread.
   Stage resources, save the choice, then publish only ready state. Discard
   partial loads on failure. Retain the model and information to rebuild
   released textures. Never resume a scene with missing resources.
3. Ignore `IDEA_INVALID`. For `IDEA_RETRY` keep the selector usable and log
   the cause. On `IDEA_APPLIED` or `IDEA_UNCHANGED` reread the active language,
   restore the scene and recompute layout and elapsed time. Exercise repeat
   selection, paused scenes, load and save failures, restart and both directions.
4. For new Ideas use the system adapter in `docs/vibe-settings.md` for
   language and volume. Apply values after successful saves. Use local
   callbacks in simulation. Keep writes out of interrupts and draw loops.
   [idea_prefs.h](../assets/runtime/idea_prefs.h) documents legacy app-local
   overrides for maintenance only. Never promote them automatically.

## Optional Raylib bitmap glyphs (Raylib only; skip for GSP apps)

When native text rendering is insufficient, provide TEXT as a JSON file of
actual characters by size, for example `{"18":"温度 0123456789°C","24":"Settings 设置"}`.
Use a licensed single font covering those characters. For complex shaping,
ligatures and combining marks use native engine shaping instead of this
per-codepoint template.

```sh
python scripts/glyphs.py --font "$FONT" --text "$TEXT" --out "$NEW_DIR"
python scripts/glyphs.py --font "$FONT" --text "$TEXT" --out "$NEW_DIR" --check "$PACKED_ATLAS"
```

Use a new staging directory for the first command. Register `glyphs.png` and
`glyphs.json` as asset sources and include `glyphs.inc` in the component.
Preserve the generator, text inventory, font and license. After packing a
smooth MSA1 atlas without block compression, run the second command to check
frame IDs, metrics, transparent padding and alpha. Use the matching decoder
for other formats. Separate atlases need distinct outputs and symbols and
a revised texture budget.

Include `raylib_lite_raylib.h`, `assets_ids.h` and
[idea_glyph.h](../assets/runtime/idea_glyph.h). Include `glyphs.inc` inside
the initializer of `static const idea_glyph_t table[]`. Pass a decoded Unicode
codepoint and baseline to `idea_draw_glyph`. Use `paint=false` for measurement.
The return value is the advance width. Handle negative values as missing glyphs.

## Resource inventory

Run `python -B scripts/check_ui.py --repo "$REPO" --spec "$SPEC"` for the
applicable pages. Only listed references are checked. Inspect actual draw
sites too. Any engine can supply an `images` array with `original`, `sha256`
and `translation` using repository-relative paths and original hashes.

```json
{"engine":"raylib","frames":{"controls.atlas":["button_up","button_down"]},"capacity":{"textures":[5,8]}}
```

Use the actual peak estimate and configured limit. For GSP, verify bindings
before building. Add `--build "$PROJECT/build"` for current font artifacts.
Adapt field paths and indexes to the actual output. Where a separate font
configuration is used, provide `charset_path` from the source JSON root.
Character sets can be strings or integer codepoint arrays.

```json
{"engine":"gsp","bindings":[{"file":"components/app_ui/ui/main.json","path":["objects",0],"target":"text"}],
 "fonts":[{"execution":"esp-idf/app_ui/gsp_gen_bundle/scene0/main.execution.json","path":["fonts",0],"size_path":["size_px"],"size":18,"chars_path":["charset"],"text":"温度 0123456789°C"}]}
```

For image visibility use `target: visible`. A bindings-only result has
`execution_checked=false` and does not verify compiled font coverage.
