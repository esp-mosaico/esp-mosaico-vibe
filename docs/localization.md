# Application localization

[Vibe Mode settings](vibe-settings.md)

## Existing Idea scope

Classify the requested work before editing. For text-bearing products use
the following defaults in the [design brief](development-workflow.md#editable-design-brief),
implementation and acceptance. Honor an explicitly requested language set.
Text-free screens need no artificial labels.

| Work | App UI languages |
| --- | --- |
| New Idea | Simplified Chinese (`zh-CN`) and English (`en`) |
| Port to a new or existing project (`port`) | All source and target languages plus `zh-CN` and `en` |
| Reimplement the whole app (`rebuild`) or redesign its UI (`ui-redesign`) | All original languages plus `zh-CN` and `en` |
| Fix, incremental feature, new page or local styling (`minor`) | Keep the existing set. Localize changed strings for those languages only. |
| Repackage, update a listing, cover or screenshots (`release-only`) | Keep the app unchanged. Verify actual support and report gaps. |

Recompiling firmware, changing a version number or choosing `--release-kind major`
does not mean a full rebuild. Preserve the startup language, saved preferences
and fallback unless a change is requested. Do not infer UI support from the
conversation, a language getter, launcher translations or the store page.

For ports and redesigns, inspect the source before replacing it. Record the
original tags from settings, message catalogs and running screens. Include
the target's existing languages too. Repeat `--original-locale` for each tag.
For example, to port a Spanish/French app into an initialized target:

```sh
python mosaico.py project locale-check --project projects/my_app --scope port --original-locale es --original-locale fr --plan-only --json
```

The command only reports the target set. Save the approved plan before coding,
implement missing languages across menus, setup, errors and results, then rerun
the same command without `--plan-only` to check coverage and acceptance evidence.
Use the same pre-edit inventory for both runs. Without original tags the tool
can only use the current plan and flags the missing baseline for review.
If the user explicitly changes the language set, record that choice and use
ordinary `locale-check` against that approved plan instead of inferring defaults.

For minor work and release-only tasks, do not create a plan just to migrate
a legacy project. If the app has no plan, report the limit of manual verification.
Keep required bilingual device presentations independent of runtime languages.
When development and publication are requested together, finish scoped app
acceptance first. The scope is transient and never changes the release ZIP.

Add other languages on request or as part of the approved design. For a new
Idea, “add French and Spanish” means `zh-CN`, `en`, `fr` and `es` unless the user
narrows the scope. Adding a requested language to an existing app does not
by itself constitute a UI redesign.
Verify accents, punctuation, plural forms, formatted values and long labels.
Use the device language by default. Keep `sysmeta/vibe_prefs/lang` strictly `1`
(`en`) or `2` (`zh-CN`); never invent a system language code or maintain a
second copy of the device preference. For a requested locale outside the system
adapter's supported values (such as a trilingual `zh-CN`/`en`/`es` or bilingual
`en`/`vi` Idea), use a two-layer resolution rule:

- Store only an optional app-local `locale_override` in the app's own `nvs`
  namespace (empty or absent means **Follow system**).
- For a confirmed app-specific startup language, distinguish first use from
  a saved Follow system choice. When following the system, read `mosaico_system_language_read()`: use that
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

## Project language plan

When designing a new Idea or a substantial change, reply in the requester’s
language. If it is a third language, propose it
for the mockup and app alongside the usual Chinese and English UI.
Agree separately on listing text and media languages. For a Spanish audience
propose English copy and authentic Spanish UI captures.
Confirm this **once in the editable design brief**. A conversation language
alone does not change an existing product. If the user delegates the design,
state the choices and proceed. Show the primary mockup in the design language.
Keep translated labels out of fixed backgrounds. Save the approved values in
`mosaico-locales.json` at the app root before implementation. For example:

```json
{
  "design_locale": "es",
  "app_locales": ["zh-CN", "en", "es"],
  "default_locale": "es",
  "fallback_locale": "en",
  "publication_locale": "en",
  "media_locale": "es"
}
```

Use `publication_locale` for the single source language of the website text.
Use `media_locale` for the cover, UI captures and demo. Record what each file
actually shows in `media_locales`. Older plans without `media_locale` inherit
the original publication tag for assets, even if the copy falls back to English.
These settings do not change the launcher. Implement the
confirmed initial choice in the controller. Prefer Follow system unless the
brief specifies an app default for first use. Distinguish that first use from
an explicit Follow system choice on the next boot. Use the fallback for missing
messages. Neither default nor fallback may name an unsupported app language.
Use short BCP 47 tags, optionally with script, region or variants. Reuse the
plan at every stage. Existing projects without this file remain supported.

## Where to switch languages

Use the [approved settings entry](vibe-settings.md#settings-entry-for-the-design-brief).
For a new multilingual UI put Language in App settings by default. When it
is the only preference, the gear may open a small Language sheet. Retain
an established picker unless asked to move it. Check switching during use
and returning without resetting state or changing system preferences.

## Acceptance evidence

Run the real controller and save at least the home and a meaningful second
state per language. Use the simulated language selector or the device settings,
never translate a captured image. Compare each against the confirmed design.
Record the following in `locale-evidence.json` beside the plan. This fragment
shows one language. Include an entry for **every** approved UI language.

```json
{
  "languages": {
    "es": {
      "source": "simulator",
      "screens": ["preview/es/home.png", "preview/es/full.png"],
      "fonts": {"components/app_hello/ui/fonts/UI.otf": "Aforo Entrada Salida ¡Completo! 0123456789 /"},
      "layout_ok": true,
      "switch_ok": true,
      "restart_ok": false
    }
  },
  "media_locales": {"website/covers/hero.png": "es", "website/resources/home.png": "es"}
}
```

Supply actual characters per final font file (including spaces, accents,
punctuation, numerals and every reachable string). Use `"text_free": true`
only for screens without any text. Verify the GSP baked charset too. The
check also reads literal text and explicit `font_charset` values in GSP
`components/*/ui/main.json`. Font coverage alone cannot detect clipping,
shaping or a missing glyph
in a rendered atlas. Inspect screenshots, dialogs, errors, settings and alerts.
Record only observed checks. Unknown restart or switching behavior needs review.
Use `und` for language-neutral artwork. Record actual UI languages independently
from launcher translations. Preserve evidence locally, outside the release ZIP.

Run `python mosaico.py project locale-check --project projects/my_app --json`.
Fix missing captures, glyphs and layout failures, regenerate affected assets
and repeat. The offline release check repeats these checks for planned apps.
Compare the actual launch and action captures with the media locale.
A mismatch needs review and an accurate caption, not a fabricated image.
If low-battery overlays use only English and Chinese, disclose this limitation.
