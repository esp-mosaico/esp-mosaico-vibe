# Application localization

[简体中文](localization_CN.md) · [Vibe Mode settings](vibe-settings.md)

Start with the project's actual language requirements and UI engine. Follow
the saved system language unless the user chose an app override. Keep that
override in the application's own namespace. Preserve scene, input focus,
timer state and progress when switching. On failure keep the original UI usable.

- Inventory titles, controls, dynamic values, dialogs, toasts, accessibility
  labels and text baked into images. Translate display labels at render time.
  Keep identifiers, user text and discovered device names intact.
- Use stable message keys and check missing entries in both languages.
  Verify format conversions and their argument types. In C, a translation
  wrapper may use GCC's `format_arg` attribute to preserve format checking.
- Regenerate font subsets after text changes. Check the actual glyphs at
  each rendered size, including digits and punctuation. Prewarm glyphs only
  if the project has a runtime cache and measurements justify it.
- Measure actual text width. Test line breaks, clipped labels, long numbers,
  embedded text and transient states on native frames. Check memory during
  language switches, including simultaneously resident images.
- Verify both directions and persistence after restart. Report device-only
  results separately. [Listing presentations](ideas-release.md) are a separate
  artifact and do not prove language support inside the running app.

## Adding a language to an existing app

Start from an inventory of reachable states and the existing UI engine. Read
the app override first, then the system preference, then a documented default.
Keep the UI usable when storage is unavailable. Stage the new strings, fonts
and images before saving. On failure discard the staged resources. Persist
an explicit selection only in the app's namespace. To resume following the
system clear only the app override. Never rewrite the system language.

Exercise both directions, selection of the current language, failed saves,
restart and a later system language change. A request to **check** localization
ends with findings. A request to **add** localization changes the running app,
independently of listing translation.
