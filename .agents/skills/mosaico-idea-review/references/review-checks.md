# Idea acceptance checklist

Apply only the checks in the [requested scope](../SKILL.md). Use the
[repair guide](repair-guide.md) when changes are authorized.

## Application and peripherals

Trace inputs through the application to their outputs. Record slots, pins,
buttons, sensors, display and audio. Verify that first launch stays usable (with
demo data or a clear setup state) when Wi-Fi, external API keys, user NAND media
or optional expansion modules are absent, that active camera/microphone capture
shows a visible indicator, that health/temperature readouts carry a non-medical
disclaimer, and that frame/sensor loops do not repeatedly write NVS or NAND.
Confirm a working return path to Vibe Mode (e.g. `iris_ota_support_enter_recovery()`
or documented hardware entry). After a port compare behavior and failure recovery
against the original. Verify independent buildability only for a standalone handoff.
In the selected Utils checkout, use `mosaico-tools/templates/hello_world/partitions.csv`
and the `product_contract.json` and `raylib-toolchain.json` files under `mosaico-tools/`.

## Battery protection

For battery-powered applications, inspect the selected Utils guard or equivalent
and verify real integration after replacing template code. Check one warning at
20%, critical handling at 5% including valid zero, a visible three-second
countdown after writes finish, and a fresh check before shutdown. Cover invalid
samples, external power at expiry, return above 5% and switch failure. Check
input blocking, save integrity, dimmed screens, both languages and safe recovery.
Check queued preferences and confirmed removals, async stop completion and
physical keys during a failed shutdown. Include a zero-current sample and
late power insertion between gauge reads. Exercise the native template's
`zh:cycle` and `en:cycle` previews when available. Record simulated behavior
separately from physical power evidence.

## Partitions and settings

- Check labels, types, offsets and sizes of `sysmeta`, `vibe_mode` and `nvs`.
  Preserve the immutable prefix and check for overlap and flash bounds.
  App-specific partitions can vary.
- Check the compiled partition table against the `.irisfw` manifest. Expect
  `main_app`, type `app`, subtype `ota_0`, no flags, target `esp32s31`. A normal
  build does not guarantee a current `system-update-bundle`. Confirm the project's
  `ESP_IRIS_PYTHON`. Never move offsets just to satisfy a label check.
- Exercise the approved settings entry, gesture conflicts, language switch,
  cancel and Back. Check state preservation and R60 hit targets in every UI
  language. Accept a mature alternative. Flag duplicate entries or missing
  controls for editable settings. Do not require an empty Settings page.
- Follow `docs/vibe-settings.md`. Verify Wi-Fi, language, volume, brightness,
  timeout and haptics come from device settings where used. Reject raw system
  writes, private copies and startup writes on missing or invalid data. Never
  format `sysmeta`. Keep app-only data in its own namespace.
- For each shared field, report storage, application on launch and UI editability
  separately for each firmware version. With permission, test each supported
  direction and restore the initial value. For Wi-Fi distinguish a saved network
  from a successful lease. After hotspot exit, check STA mode, driver start,
  power policy, IP acquisition and service reachability separately. Retry a
  failed restore and verify the actual state. A success return alone is
  insufficient. For volume check actual output separately. Use
  synthetic fixtures for failure, rollback, forget and credential tests.
  When no writer or confirmed editor exists, accept read-only or explicitly
  temporary controls. Distinguish app-only gain from shared master volume.
  After an interruption require readback of both stores before retrying.
  Do not infer atomic rollback from a successful normal save.
- Check grouping, single entry, back navigation and transient errors. Verify the
  documented hardware return path without requiring a permanent footer button.
  For network lists check long names, scrolling, a single active SSID, open
  network confirmation and masked credential entry.
- For phone setup check a single Settings entry, correct LAN or hotspot SSID
  and an accessible fallback. Reject plaintext LAN credentials and expired
  session requests. The Wi-Fi page manages networks only.
  For the standard Utils form, compare preview and firmware output using
  synthetic sessions. Check the common title, app attribution, supported fields,
  language switching and device-side confirmation. Verify that the selected
  Utils actually provides the helper before recommending migration.
- For apps with user-supplied configuration or service credentials, follow
  `docs/vibe-settings.md`: verify private API keys, tokens and certificates are
  never stored in `sysmeta`/`shared` (flag any README instructions asking users
  to put `*_key`/`*_token` in Vibe Mode Shared Info or source calls reading
  credential keys via `mosaico_shared_get()`) or leaked into logs, screenshots, fixtures
  or release files; verify add does not silently overwrite, replace requires an
  existing entry, blank fields preserve saved values, clear/delete is explicit,
  persistence is verified separately from remote service reachability, and
  missing or invalid credentials leave first launch usable with clear guidance
  without looping retries.
- With synthetic inputs, test incorrect Wi-Fi, an invalid token, cancellation,
  hotspot timeout and rollback of a combined update. Verify normal networking
  resumes. Check active-job refusal and that replaced or removed credentials
  cannot be reused by cached clients or tickets.
- On a disposable authorized target, check interrupted saves, upgrade retention
  and switching apps. Do not interrupt a real user write. Report untested cases.
  Inspect screenshots, video, source attachments and pairing QR codes before
  sharing results. Never include actual secrets in evidence.
- **End-user first-use gate:** verify whether a non-technical user without a PC
  who just downloaded the app from Ideas can complete first-time setup and daily
  use independently. Flag any end-user instructions that require `recover`,
  `iris system-update`, `idf.py`, Python, JSON editing, source modifications or
  USB developer tools unless explicitly justified and unavoidable.

## UI and optional language selection

Follow the [engine checks](ui-engine-routing.md). Only Raylib projects need checks
for the pinned Registry version, stale engine overrides, headers and board paths.
Preserve the initial scene. Check text, status badges, scores and complete touch
hit areas against the `480×480` `R60` (60 px) rounded panel corners. Trace the
chosen selector from the actual input to the handler, prevent touch-through and
preserve application state. On save or load failure keep the old language usable.
Verify restart and both switch directions on hardware before claiming device coverage.

Check the approved language set, defaulting to Simplified Chinese and English
for new Ideas. Include requested additions such as French or Spanish. Record
locale selection, translated resources and observed switching independently.
Inventory titles, hidden states, toasts, overlays, results and dynamic strings
in every supported language. Exclude logs, listing copy and protocol fields.
Inspect original and translated images directly, recording original SHA-256,
dimensions, background, typography, alignment and overflow. Preserve the
original baked-text design. Decorative images need no duplicate.
Verify fonts, licenses and actual rendering at each size. Reuse prior evidence
only for unchanged content. Mark unobserved results explicitly.
