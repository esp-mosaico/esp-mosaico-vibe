# Application localization

[Vibe Mode settings](vibe-settings.md)

For a new Idea with visible text, include **Simplified Chinese (`zh-CN`) and
English (`en`)** in the [design brief](development-workflow.md#editable-design-brief),
implementation and acceptance by default. Do not wait for a language request
or infer a single language from the conversation. Cover setup, missing data,
errors, menus, HUD and results. Text-free screens need no artificial labels.
For a scoped change to an existing app, preserve supported languages and
report gaps outside scope. Honor an explicit request for a different set.

Add other languages only on request. For example, “add French and Spanish”
means `zh-CN`, `en`, `fr` and `es` unless the user narrows the scope.
Verify accents, punctuation, plural forms, formatted values and long labels.
Use the device language by default. Keep `sysmeta/vibe_prefs/lang` strictly `1`
(`en`) or `2` (`zh-CN`); never invent a system language code or maintain a
second copy of the device preference. For a requested locale outside the system
adapter's supported values (such as a trilingual `zh-CN`/`en`/`es` or bilingual
`en`/`vi` Idea), use a two-layer resolution rule:

- Store only an optional app-local `locale_override` in the app's own `nvs`
  namespace (empty or absent means **Follow system**).
- When following the system, read `mosaico_system_language_read()`: use that
  language if the app supports it, or fall back in RAM to the app's documented
  default locale without modifying `vibe_prefs/lang`.
- Selecting a non-system locale writes only `locale_override` (labelled as
  affecting only this app); selecting **Follow system** (or switching back to a
  system-supported language) clears `locale_override`. Document the fallback
  for missing text.

- Record three separate checks for every language. Verify the selected locale
  reaches the renderer, resources cover reachable states, and actual screens
  switch correctly. Exercise both directions and restart. Preserve scene, focus,
  timers and progress. Report host, hardware and unverified results separately.
- Only declare verified in-app languages. [Listing presentations](ideas-release.md)
  and website translation are independent. Keep the required Chinese and English
  device presentations even for a different UI language set. Do not extend
  the release schema with unsupported locales.
- Inventory titles, controls, dynamic values, dialogs, toasts, accessibility
  labels and text baked into images. Translate display labels at render time.
  Keep identifiers, user text and discovered device names intact.
- Use stable message keys and check missing entries in every supported language.
  Verify format conversions and their argument types. In C, a translation
  wrapper may use GCC's `format_arg` attribute to preserve format checking.
- Regenerate font subsets after text changes. Check the actual glyphs at
  each rendered size, including digits and punctuation. Prewarm glyphs only
  if the project has a runtime cache and measurements justify it.
- Measure actual text width. Test line breaks, clipped labels, long numbers,
  embedded text and transient states on native frames. Check memory during
  language switches, including simultaneously resident images.

## Adding a language to an existing app

Start with an inventory of reachable states in the current UI engine. Read
the system language and fall back in memory if unavailable. Stage strings,
fonts and images before saving a device-wide choice via the public adapter.
On failure discard staged resources and keep the original UI usable.
Without a writer, point to Vibe Mode only if it exposes a language editor.
Otherwise keep any language switch session-only and label it accordingly.

Exercise both directions, selection of the current language, failed saves,
restart and a later system language change. A request to **check** localization
ends with findings. A request to **add** localization changes the running app,
independently of listing translation.
