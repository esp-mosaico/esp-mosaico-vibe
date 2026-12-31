---
name: mosaico-app-settings
description: >
  Design, implement or explain app onboarding, individual service accounts,
  credential enrollment, network isolation and persistence of shared preferences
  (应用配置、共享音量、系统偏好读写、首次配置、扫码配置、热点配网、API Key、Token、
  客户端证书、邀请码绑定、密钥热更新). Excludes layout-only changes, read-only audits,
  device flashing, base recovery and release packaging.
---

# Mosaico Application Settings

## Settings entry in the design brief

Keep working entry points and any established language picker. Agree on one
route and Back behavior with the UI or game brief. For new navigation prefer
a gear for utilities, a hinted top swipe for clocks and full-screen apps,
Pause → Settings for games, a camera toolbar gear or a compact sheet for
minimal apps. Avoid conflicting gestures. In Vibe consult
`docs/vibe-settings.md#settings-entry-for-the-design-brief` and
`python mosaico.py project settings-plan --help` when available.

Default to Settings → App settings → Language, or a compact language sheet
when it is the only choice. Include Follow system where supported. Keep the
selection app-local. Use one Scan to configure action only for enrollment.
Keep the existing network owner and confirmation flow. Back must preserve
state. Do not create a portal or empty menu for an offline app.

## Phone enrollment

For a new GSP app requiring QR service-key setup on trusted Wi-Fi, check
`python mosaico.py project init --help` and prefer
`python mosaico.py project init <name> --phone-setup` when supported.
Use this at initial creation, including dry runs. Keep app_phone, the setup
entry and overlay, callbacks, polling, battery priority and private storage
when replacing the sample UI. The option omits remote screenshots for privacy.
Run the selected Utils tools/check_app.py with the generated phone_check.json
as well as the app scenario. Keep the app's real feature behavior in its own
test. For existing applications preserve the network owner and port only
needed pieces. Never replace a project to add enrollment.

For QR onboarding, start with the selected Utils
`mosaico-tools/examples/phone_setup/README.md` when present. Run
`python submodule/esp-mosaico-utils/mosaico-tools/examples/phone_setup/demo.py --self-test`
from Vibe for local rehearsal. After confirmation adapt profile.js, enrollment.hpp
and device.hpp in the app. Connect the network worker, QR renderer, review,
physical decision, app-private write, expiry and close. Prove replacement,
rejection and removal. Keep working on this path when AI service access or
the display simulator is unavailable. Explicitly distinguish a reference
self-test, an app integration and a real device save. Never collect a real key
in a rehearsal.

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Read workspace guides only from the selected Vibe checkout or
`ESP_MOSAICO_VIBE`. Check for `docs/vibe-settings.md` there. Resolve `references/` relative to this skill.

**Standalone fallback.** If the checkout or checklist is missing, use the
field table below and the bundled [setup UI reference](references/setup-ui.md).
Continue design from available app sources. Separate app fields and device
preferences, protect secrets and mark unsupported assumptions unverified.
Do not search unrelated checkouts or promise a portal, credential manager
or writable system field without local evidence. Defer only workspace-dependent
steps until the matching checkout is available.

For instructions alone, describe the existing path without connecting a device
or asking for secrets. For a proposed product, label planned behavior and
missing dependencies. Include a walkthrough from installation through first
successful use, replacement and handoff, even if only a dry run is possible.

## Check the selected Tools implementation

Inspect the Utils revision and headers the app actually builds against.
For workspace projects compare the checkout with the gitlink. Report local-only
features separately. In archives inspect the bundled files. Never infer writes
from a reader or a phone portal from a template. Check each operation in
`esp_mosaico_app_recovery/include/mosaico_system_settings.h` if present.
With only the public shared reader, reuse saved Wi-Fi and offer offline retry.
Prefer the optional `esp_mosaico_settings` edit callbacks when available.
For phone setup, check the selected `esp_mosaico_settings_web/page.cmake`
for `mosaico_setup_page` and read that component's README. When available,
prefer the standard page and supply an app profile with localized names,
fields, validation and request encoding. Leave the heading, device identity,
connection state, submission and confirmation flow in Utils. Enable only
system controls backed by the app. Match the firmware parser and validate
again before physical confirmation. A template is not a running server.
If the helper is absent, preserve an existing supported flow or report the
missing capability. Never copy another Idea's page or change dependency pins.
Verify the network owner, transport protection and storage independently.
No USB setup or dedicated certificate manager is implied by ESP-Iris support.

For onboarding design include the proposed entry and recovery path in the
first reply. For a capability question, answer from available evidence without
creating a screen, connecting a device or requesting credentials.

## Separate the three audiences

Keep end-user onboarding separate from developer and device-maintenance workflows:

- **End user (downloaded from Ideas):** assume no PC, no programming skills and
  no USB developer tools. Never put `recover`, `iris system-update`, `idf.py`,
  Python commands, JSON editing or source changes in end-user setup instructions.
- **Application developer:** defines field schemas, validation, setup flows,
  persistence, hot reload and host/device tests.
- **Device maintainer:** handles Vibe Mode provisioning, USB diagnostics,
  firmware installation and recovery through `mosaico.py`.

## 1. Classify every configurable field

Classify each field before choosing storage or an entry point:

| Field class | Examples | Ownership & handling |
| --- | --- | --- |
| System shared network | Wi-Fi SSID & password | Reuse Vibe Mode Wi-Fi first via `app_config_load_wifi()` / `mosaico_shared_get()`. Keep offline fallback. |
| System preference | Language, volume, brightness, timeout, haptics, timezone | Read shared device values on launch (`shared/tz` holds a POSIX TZ string via `mosaico_system_tz_read()`). Use the typed system API only for explicit device-wide changes. Keep `vibe_prefs/lang` strictly `1` (`en`) or `2` (`zh-CN`); store any third-language choice as an app-local `locale_override` (empty = follow system, RAM fallback when unsupported). |
| App ordinary setting | City, units, non-secret server URL, entity IDs | Store in app-owned `nvs`; use `shared` only when cross-app reuse is explicitly intended. Treat URLs with embedded secrets or signed query strings as credentials. |
| App private credential | Personal API key, service token, MQTT password, invite code | Store in app-owned storage only; never put in `shared`, plain imports, CLI args, chat, logs, screenshots or fixtures. Distinguish one-time invite codes from long-lived access tokens. |
| Client certificate & private key | Per-device industrial MQTT CA/cert/key | Require a dedicated security-reviewed enrollment, storage, rotation, revocation and site-migration design; ordinary text configuration cannot cover this. |

## 2. Choose the user entry point & split network isolation

Never ask users to type long keys or tokens on a 480×480 on-screen keyboard, and
never accept plaintext LAN credentials. Check what
the selected template actually provides before promising a ready-made portal.

For new Ideas, ports, full rebuilds and UI redesigns, preserve all original
languages and cover Simplified Chinese and English on both device and phone.
For small changes, use existing languages for validation, confirmation, errors
and receipts without changing language preferences. Add requested
languages without changing the baseline unless explicitly directed. A phone
display preference must not silently change the system language.

For phone setup, use a single **Settings → Scan to configure (扫码配置)**.
Show the current network name and connection method next to the code. Prefer
the LAN when connected. Use the same form on trusted Wi-Fi if Utils provides
`SEALED_LAN` and `mosaico_web::LanKey`. Require encrypted submissions and
device confirmation. HTTP cannot authenticate the page itself. On untrusted
networks require authenticated delivery. Offer hotspot help for unreachable
pages. Start with a temporary hotspot when offline. Put app fields
first and collapse device settings unless Wi-Fi still needs setup. The Wi-Fi
page manages networks only. A service page can show status, test and remove.

Serialize supported system edits in a worker. Explain the device-wide scope,
try a network in RAM through DHCP, verify its SSID, and separately confirm
forgetting a specific network. Only offer operations declared by the selected
adapter. Never silently publish legacy private Wi-Fi.

A shared reader, writer and firmware editor are separate capabilities. Use
a confirmed Vibe Mode menu only for fields it actually edits. With no writer
and no verified editor, hide the control, make it read-only, or clearly label
a RAM-only adjustment as temporary. Never write raw `sysmeta` or persist a
shadow master volume. An explicitly app-only gain can persist independently.

When an app runs in isolated networks (such as dorms or corporate Wi-Fi with
client isolation), explicitly separate two independent reachability layers:

1. **Phone → ESP-Mosaico setup page:** when same-Wi-Fi discovery fails or no
   router is configured, prefer a temporary SoftAP if the hardware, network
   policy and device owner allow it. Use a fresh random password and QR code,
   one client, a portal with a manual address, and on-device confirmation.
   Close on cancel, timeout or completion and restore normal networking.
   If an existing provider authorization flow, managed provisioning or an
   explicit USB-only requirement applies, explain that path and its trade-offs.
   Never assume a hotspot alone authenticates the setup page.
2. **ESP-Mosaico → target server (LAN or cloud):** a temporary hotspot only
   solves layer 1. Reaching a local Home Assistant / MQTT broker or cloud API
   still depends on router policy, firewall rules and server reachability; show
   a clear diagnostic state rather than conflating the two layers.

## 3. Produce the configuration design table before coding

When available, apply `docs/vibe-settings.md#settings-screen-checklist`.
Group app controls and system controls separately. Omit unused groups, persistent
error footers and default maintenance buttons. Distinguish the verified hardware
return path from a product-specific in-app exit. For phone and device details
use the [setup UI reference](references/setup-ui.md).
Show the first-use sequence, successful update and one recovery path.

Whenever an app requires user-supplied fields or credentials, include a concrete
table in the design proposal covering every field:

| Setting | Classification | Where the end user configures it | When unconfigured | After add / replace / clear |
| --- | --- | --- | --- | --- |
| `<field>` | `<class>` | `<concrete non-developer entry>` | `<usable offline/demo/guided state>` | `<hot reload, invalidation or documented restart>` |

## 4. Implement lifecycle, hot reload and failure recovery

Use these rules even when the workspace interaction contract is unavailable.

1. **Never echo stored secrets:** show only configured/missing state, app/device
   identity and connection method.
2. **Explicit CRUD semantics:** adding must not silently overwrite an existing
   value; replacing requires an existing entry; blank fields preserve saved data;
   clearing/removal requires separate explicit confirmation (and explains whether
   local history is preserved when handing a device to another person).
3. **Combined updates & rollback:** trial Wi-Fi in RAM before saving any
   change. Keep storage untouched on trial failure and attempt rollback on
   save errors. Cross-partition writes are not atomic. After interruption or
   uncertain rollback, re-read device and app state, report partial or unknown
   results without secrets and confirm before retrying. Reject conflicting
   writes during active voice calls, key checks or jobs.
4. **Hot reload & safe activation:** prefer hot reload on key change,
   invalidate cached clients, tickets and old authorizations immediately, stop
   automatic reconnects after removal, and never auto-enable paid calls or the
   microphone merely because a credential was saved.
5. **Separate outcomes & authoritative state:** report hotspot shutdown, IP
   acquisition, durable save and remote service verification separately. After a
   phone disconnects, treat the device screen as authoritative and inspect state
   before retrying an uncertain submission.

## 5. End-user acceptance gate

For shared values, identify the exact producer and consumer versions. Record
what was saved, what was read and applied after launch, and what can be edited
in each UI. A saved SSID alone does not prove IP acquisition. A saved volume
alone does not prove audio output. Mark each untested direction explicitly.

Before considering configuration work complete, answer this question explicitly:

> **Can a non-technical user without a PC, who just downloaded the app from
> Ideas, complete first-time setup and normal use independently?**

If any step requires `idf.py`, Python, JSON editing, source edits or USB tools,
explain why and evaluate whether an end-user entry point is missing. Exercise
missing credentials, wrong Wi-Fi, invalid/expired tokens, cancellation, hotspot
timeout, active-job refusal, hot reload and rollback with synthetic inputs on
Host before authorized hardware validation. Report any unimplemented platform
capabilities (such as certificate enrollment or hardware-encrypted storage)
honestly rather than papering over them.
