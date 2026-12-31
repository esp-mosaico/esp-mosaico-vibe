# Reusing Vibe Mode settings in applications

[Documentation index](README.md)

Persisted Vibe Mode preferences are not automatically applied by another firmware
application. Select the settings the app needs and read them in its device adapter;
keep NVS and Wi-Fi driver access out of portable game or UI models.

## Add, replace and delete settings

Application authors define field names, purpose, accepted values and business
validation. Users provide the values. Document required fields, missing-value
behavior, when a change takes effect and how to clear it.

| Goal | Entry point |
| --- | --- |
| Join or change a network | Use the device Wi-Fi page in Vibe Mode or a compatible Idea. Forgetting a network leaves other settings intact. |
| Configure text available to every IDEA | Vibe Mode → Settings → Shared information. Check existing names before changing them. |
| Add or replace a personal service key | Use the app's supported authorization or dedicated setup flow. Keep keys out of shared information, plain imports, command arguments and AI chats. |
| Remove credentials | Confirm the target device, application and deletion scope. Revoke provider access separately when needed. |

Two apps may agree to share a city field. Prefer app storage (such as the app's
`nvs` partition rather than `sysmeta`) for unrelated preferences.
Prefixes reduce collisions but provide no access isolation.
Adding must not overwrite. Replacing requires an existing entry. Blank fields
preserve data. Delete explicitly. Reload or restart as documented. Check that
the change persisted separately from testing service access. Resolve an
uncertain operation before retrying.

### Classify application settings and setup paths

When designing an application that needs user configuration, classify each field
before choosing its storage and setup flow:

| Need | Classification | Recommended handling |
| --- | --- | --- |
| Wi-Fi network | System shared | Reuse Vibe Mode Wi-Fi first; offer a clear offline or setup state when unconfigured |
| Language, volume, brightness, timeout, haptics, timezone | System preference | Read at launch (`shared/tz` stores a POSIX TZ string via `mosaico_system_tz_read()`). Change only on explicit device-wide user action. No app-local copy. |
| City, unit, server URL (e.g. Home Assistant) | App ordinary setting | Store in app `nvs`, or in `shared` only when cross-app reuse is explicitly intended |
| Personal API key, service token, MQTT credentials, invite code | App private credential | Store in app-private storage only; never put in `shared`, plain imports, CLI args, logs or AI chats; distinguish one-time invite codes from long-lived access tokens |
| Client certificates | Dedicated secure import | Require an explicit security-reviewed design covering CA import, client cert/private-key binding, per-device identity provisioning, expiry rotation and site-migration cleanup; ordinary text fields cannot cover this |

### Check the Utils capabilities used by the build

Inspect the project's resolved Utils headers and build dependencies. For a Git
workspace compare `git rev-parse HEAD:submodule/esp-mosaico-utils` with
`git -C submodule/esp-mosaico-utils rev-parse HEAD`. If they differ, describe
local features separately from what a fresh checkout provides. For a source
archive inspect the bundled files. Never change the pin to satisfy a guide.

| Evidence in the selected project | What you can offer |
| --- | --- |
| Hello World `app_config_load_wifi()` or the public `mosaico_shared_get()` reader | Reuse saved Wi-Fi and provide offline retry. Reading a pair does not enable editing it. |
| Optional `esp_mosaico_app_recovery/include/mosaico_system_settings.h` | Check each field and operation in the public header. Use the component's `SYSTEM_SETTINGS.md` if present. A reader does not imply a setter or forget operation. |
| Optional `esp_mosaico_settings` | Use available edit checks and commit callbacks. The host example `examples/settings_weather/main.c`, when present, demonstrates a consumer only. |
| Optional `esp_mosaico_settings_web` | Check the selected transport and app integration. The template starts no portal. Hotspot and `SEALED_LAN` payloads default to 512 UTF-8 bytes (configurable via `Portal::max_body_bytes` / `maxBytes` up to 4096 bytes for structured text/JSON profiles, never media/files; summarize multi-item changes on the 480×480 confirmation screen). Without protected submission, keep secrets off the LAN form (unsealed LAN stays limited to 8-byte commands). |

The application owns confirmation, persistence, wireless lifecycle and service
verification. Do not offer unsupported controls or write raw system keys.

### Reusing the phone page

Check the selected `esp_mosaico_settings_web` component's README and
`page.cmake`. If it provides `mosaico_setup_page`, use its standard page
for new forms. Utils owns the bilingual header, **App & device settings**
title, device ID, connection state, optional system controls, submission,
confirmation prompts and receipts. Keep the app name inside the app card.

Supply the public app profile, localized field labels, validation and request
encoding. Never embed actual values. The device validates input independently
and owns authorization, persistence, network trials and activation. Use the
same renderer for the phone preview and firmware. If only the custom template
helper or a reader is available, keep existing supported behavior and flag
unavailable features. Never change the pin to obtain a presentation feature.

### Phone enrollment example

For a new GSP application on trusted Wi-Fi, run from Vibe:

```sh
python mosaico.py project init daily_line --phone-setup
python submodule/esp-mosaico-utils/mosaico-tools/tools/check_app.py --project projects/daily_line --scenario projects/daily_line/phone_check.json
```

Setup → Continue opens one session on an existing station, or connects using
saved Vibe Mode Wi-Fi in RAM. Check that the phone and board show the same
identity. Confirm save, replacement or removal on the device. Back cancels.
Test disconnection and expiry. No credential is written before approval.
Use the generated app_phone_read_key API from a worker and clear temporary
data. This starter omits Iris screen capture to keep active QR credentials
private. It does not provide hotspot fallback or provider authentication.
An HTTP page cannot be authenticated by the sealed submission alone.
Do not use real credentials for testing. The PC view only checks navigation.

For an existing app keep its network owner and layout. Do not regenerate it.
Use the matching Utils `mosaico-tools/examples/phone_setup/README.md` from the
selected checkout. On Linux run the offline rehearsal from the Vibe root:

```sh
python submodule/esp-mosaico-utils/mosaico-tools/examples/phone_setup/demo.py --self-test
```

It exercises encrypted loopback submission, pending state, simulated local
confirmation and receipt with synthetic data. If sockets are denied, the
self-test reports in-memory verification only. The interactive mode uses a
temporary QR on an explicitly selected trusted LAN. Never capture a live QR.
For an actual app, adapt profile.js, enrollment.hpp and device.hpp in its own
component. Wire the page, STA address, local QR renderer, confirmation event,
private storage, receipt and shutdown. Test expiry and rejected writes. Check
the same profile in the app. The example alone proves neither board integration
nor service connectivity.

## Settings entry for the design brief

Before drawing a new screen, inspect the app's current controls and gestures.
An established, usable entry or user-approved layout takes priority, including
an existing language picker. Preserve its behavior, visual style and location.
Do not add a second gear, swipe or menu just to follow a recommendation.
For small edits, reviews and release-only work, leave navigation alone.

For new navigation, include a discoverable entry whenever there are editable
preferences, a language choice or phone setup. A visible hint or first-use
cue must explain gesture-only entry. Keep the whole target in the 480×480 R60
safe area. Use an alternative only where it fits existing controls.

| App type | Preferred entry | Alternative |
| --- | --- | --- |
| Utility (`utility`) | Top-right Settings gear | Swipe down from the top |
| Desk clock (`clock`) | Swipe down from the top | Tap to reveal a gear |
| Full-screen animation or pet (`fullscreen`) | Swipe down from the top | Long press unused space |
| Game (`game`) | Pause menu → Settings | Main menu → Settings |
| Camera (`camera`) | Gear on the floating toolbar | Swipe down from the top |
| Minimal utility (`minimal`) | Compact button opening a sheet | Swipe down from the top |

If a gesture conflicts with play, touch actions, scrolling, camera controls
or system gestures, prefer a visible control. Do not cover capture indicators.
For games, keep gameplay paused until the user explicitly resumes.

Default to **Settings → App settings → Language**. When language is the only
choice, open a compact Language sheet directly from the settings entry.
Use native language names and offer Follow system where supported. Keep an
app-only selection local. Changing the device language is a separate explicit
system action. Avoid a permanent row of language buttons on the main screen.
An offline app needs no portal just to switch languages. Without configurable
options or a language choice, omit Settings entirely.

From Vibe, preview the recommendation without creating an app or writing files:

```sh
python mosaico.py project settings-plan --app-type clock --locale es --locale en --locale zh-CN --json
python mosaico.py project settings-plan --app-type game --has-settings --existing-entry --json
```

Pass `--project PATH` to read the app language plan, or repeat `--locale` for
the approved UI languages. Inspect the existing app before choosing
`--existing-entry`. The planner does not infer navigation from source code.
Use `--has-settings` for preferences beyond language, `--phone-setup` for a
single Scan to configure action, `--text-free` for a UI without text and
`--gesture-conflict` to avoid gesture shortcuts. These flags only describe
the brief. They do not implement the screen or enable a service.

## Settings screen checklist

Apply the relevant rows when creating or changing settings. Leave offline Ideas
without user inputs free of portals and empty sections. Keep the app's own
fields, artwork and engine. A user-approved layout takes precedence.

| Surface | Default interaction | Check before delivery |
| --- | --- | --- |
| Settings entry | Use the approved route and hint. | Open, cancel, reopen, change language and go Back. Verify focus, counter, game progress and timer policy. Check for accidental triggers and touch-through. |
| Settings home | Back and title, one **Scan to configure** action if needed, then **App settings** and **System settings**. Group only controls the app uses. | Tap each row and return. Keep the footer free of old notices and maintenance buttons. Document the verified [physical entry](device-operations.md#physical-entry) separately. Preserve any required in-app exit. |
| App settings | Put service status, account actions and business preferences here. Guide a missing key to the same setup entry. | Distinguish missing authorization from offline Wi-Fi. Never reveal a stored credential or start a paid service automatically. |
| System settings | Show supported device controls such as Wi-Fi, volume and language. State the scope before changing shared data. | Test an explicit save, failure and reopening. Missing values fall back in RAM. If the shared writer is supported, commit a changed volume once on slider release. |
| Wi-Fi editor | Pin the connected SSID once. Sort nearby networks by signal. Show security, signal and a row affordance. Refresh and manual entry remain accessible. | Scroll past one screen. Verify a long SSID, empty scan, masked entry, open-network confirmation, failed join and confirmed forget in details. Preserve other networks and keys. |
| Phone setup | Use the routing and confirmation rules below. One form serves both supported routes. | Exercise trusted LAN, offline hotspot, isolation, expiry and cancellation with synthetic data. Verify the device result after disconnection. |

Before coding, show a short screen sequence and identify who owns each field.
During review, report each applicable row as passed, failed or unverified with
evidence. Check every enabled language at 480×480 with R60 corners and real
touch targets. Use nonfunctional QR examples for screenshots.

**Shared storage and firmware support.** Only one firmware runs at a time.
After a successful save, the next supporting consumer reads the value on
launch. For each shared field distinguish storage, read/apply support and
editable controls in the selected firmware. A stored `vibe_prefs/volume`
does not establish a Vibe Mode slider. Claim two-way support only after
testing both directions on identified versions. Report host tests separately.

### When a device setting cannot be saved

Decide per field. Check the actual firmware menu independently of the Utils API.

- **Reader only.** Inherit the value on launch. If the firmware has an editor
  for that field, name the verified entry and explain when the app reloads it.
- **No writer and no verified editor.** Keep the field read-only, omit it, or
  offer a clearly labelled session-only adjustment in RAM. For instance,
  “Volume for this session” resets on restart. Never write raw `sysmeta`, store
  a shadow device preference or direct users to a menu you cannot verify.
- **App-specific control.** A player's music gain or game sound balance can
  persist in the app namespace. Label it as affecting only this app. It cannot
  stand in for the device master volume.

### One device, multiple Ideas

- Use one **Settings → Scan to configure** entry for phone setup. Show the
  active LAN name or temporary hotspot name beside the code. Use LAN when
  connected. Start offline with a hotspot. Offer hotspot help if the phone
  cannot reach the device. Never disconnect a working LAN just to edit a key.
  Check Utils for `SEALED_LAN` and `mosaico_web::LanKey` before offering the
  same form on trusted Wi-Fi. Reject plaintext credentials. The encrypted
  request body does not authenticate an HTTP page. For untrusted networks
  require authenticated delivery or provider enrollment. Hide active QR
  links and confirm each edit on the device. Put app fields first and collapse device
  settings unless the device still needs a network.
- Keep the Wi-Fi page for scanning, manual SSID entry and forgetting a network.
  State that changes affect the device. Keep account status, testing and
  removal on the service page. Never publish old private networks silently.
- Serialize supported edits in a worker. For Wi-Fi, try the candidate in RAM,
  obtain an IP and verify the associated SSID before saving. Offer forget only
  when the selected adapter can remove the confirmed network without affecting
  unrelated credentials. Otherwise keep network management read-only.

### Choose an entry point

Separate three audiences when documenting or building setup flows: **end users**
(downloaded from Ideas, no PC or coding tools—never ask them to run `recover`,
`iris system-update`, `idf.py` or Python), **application developers** and
**device maintainers**.

- Offline apps without user fields need no configuration service. For ordinary
  preferences use an on-device editor or a local page. Treat URLs containing
  credentials or signed query strings as secrets.
- Reuse the existing device network first. When another Idea needs a shared
  value, agree on the key and use the system editor. The Idea reads it through
  the public adapter. Never write directly to system NVS.
- For long secrets prefer a phone flow dedicated to the app. Keep them off the
  device keyboard and plaintext LAN requests. In isolated networks (such as
  dorms or corporate Wi-Fi with client isolation), separate two distinct
  reachability layers: (1) **phone → device setup page** (solvable with a
  temporary, single-client, password-protected SoftAP hotspot with a fresh QR
  code, automatic portal and manual address) and (2) **device → target server**
  (which still depends on router policy, firewall rules and server reachability
  after reconnecting). Show the target device and request confirmation on the
  device. Limit the session, close on cancel, timeout or completion, and restore
  normal networking. Provide a usable offline state and avoid duplicating system
  Wi-Fi storage.
- Prefer a supported provider authorization or managed enrollment flow when
  available. If a hotspot is not appropriate, document the supported alternative,
  what the user needs and how to retry or revoke access.
- For USB, first inspect the selected application and ESP-Iris capabilities.
  Use a supported configuration service and confirm target and scope on the
  trusted host. Respect Gateway ownership. Do not assume an app-private RPC
  exists or repurpose a reserved endpoint. A standalone product can own its
  own USB protocol. Shared text import cannot provision private keys.

These are design choices. Check the selected template before promising a
ready-made service. App-owned NVS and namespaces organize data but do not
establish encryption or isolation from other firmware. Document retention on
upgrade, removal and reset. Assess device authentication, transport protection
and storage protection before deployment. A QR code or temporary hotspot alone
does not authenticate an HTTP page. Never publish active pairing codes.

### Configuration interaction contract

1. Show the app, device identity, connection method and configured/missing state.
   Never return stored secrets. Use the product's settings style with a clear
   primary action, separate removal, readable errors and a back/cancel path.
2. Show the changes without secret values. Blank keeps the saved value. Cancel
   or expiry discards pending edits. Prevent conflicting writes during an active
   call, key check or job. Explain when to retry.
3. For combined edits, try the network before committing the whole profile.
   IP acquisition, durable storage and remote service verification are separate
   outcomes. A failed trial must leave storage untouched. Attempt rollback on
   save failure. Writes across keys or partitions are not atomic. After a power
   loss, failed rollback or uncertain result, re-read both shared and app state,
   report partial or unknown outcomes without revealing secrets, and confirm
   any retry. Never replay an uncertain write automatically.
4. Prefer hot reload. Invalidate cached clients, tickets and old authorizations
   on key change. Stop automatic connections on removal. Never enable a paid
   service or microphone just because a credential was saved.
5. Distinguish closing the hotspot, reconnecting, saving, failure and completion.
   If a restart is necessary, explain why, show an estimated wait and where to
   check the final outcome. After a phone disconnect, the device shows the
   authoritative result. Check state before retrying an uncertain submission.

### Optional USB shared settings

Only write when `python mosaico.py --help` lists `settings` and the selected
device exposes a compatible service in Vibe Mode over local USB. Otherwise use
the on-device editor. See the selected Utils `mosaico-tools/README.md` for field
limits, import format and commands. Plan imports offline. Skip existing names
by default. Batch imports commit entries one by one (not atomically); check
completed and unattempted entries after a partial failure.
Plain-text import excludes credentials and certificates. Name filters cannot
detect every secret. Standalone firmware without the Vibe Mode layout must use
its own setup flow and leave system partitions untouched.

## Configure Wi-Fi once

For connected apps, reuse device Wi-Fi. At startup or an explicit retry,
use the Hello World template's `app_config_load_wifi()` in task context. It reads
`wifi_ssid` and `wifi_password` with `mosaico_shared_get()`. The template only
checks availability. The app network service must set `WIFI_STORAGE_RAM` before
applying the station configuration, clear temporary copies and verify connectivity.
After a hotspot closes, verify STA mode, driver start, restored power policy,
IP acquisition and service access separately. A restore return code cannot
prove network or business service availability.

Keep offline features available on failure. For missing or invalid settings, direct
users to a verified network editor if available and offer retry. For a connection timeout, report network state
without erasing saved settings. Respect an explicit offline choice. Test a change of
network and removal of credentials across launches. Never silently use a stale copy.

## Reading shared Wi-Fi and non-sensitive keys (public API)

For `wifi_ssid` / `wifi_password` (provisioned in **Vibe Mode > Settings > Wi-Fi**)
and custom non-sensitive user keys (configured in **Vibe Mode > Settings > Shared information**),
use the public `mosaico_shared_get()` API from `esp_mosaico_app_recovery` instead
of opening NVS directly (declare `esp_mosaico_app_recovery` and `mbedtls` as
private CMake dependencies). Personal API keys, tokens, passwords, and certificates
must **never** be placed in `sysmeta/shared`.

```c
#include "mbedtls/platform_util.h"
#include "mosaico_shared.h"

static esp_err_t read_shared_city(void)
{
    /* Max 256 UTF-8 bytes + NUL; oversized values return ESP_ERR_NVS_INVALID_LENGTH.
     * Move buffers >128 bytes off the stack (heap/persistent buffer) on shallow-stack tasks;
     * zeroize temporary buffers after use (especially for credential readers like Wi-Fi). */
    char weather_city[257] = {0};
    esp_err_t err = mosaico_shared_get("weather_city", weather_city, sizeof(weather_city));
    if (err == ESP_OK) {
        /* Validate and consume weather_city here. */
    }
    mbedtls_platform_zeroize(weather_city, sizeof(weather_city));
    return err; /* Handle ESP_ERR_NVS_NOT_FOUND or other errors without erasing sysmeta. */
}
```

In projects created from the Hello World template, use `app_config_load_wifi()`
(in `components/app_config/`) for the `wifi_ssid` / `wifi_password` pair; see
`submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`
(online links in [upstream references](README.md#upstream-references)).

## Storage conventions and ownership

These are existing Vibe Mode storage conventions, not a new stable public API.
Check types and defaults against the matching Vibe Mode firmware release notes
in [upstream references](README.md#upstream-references) when upgrading (minimum
supported version lives in `submodule/esp-mosaico-utils/mosaico-tools/product_contract.json`).
Prefer an existing public reader (`mosaico_shared_get()` for `shared` keys);
otherwise centralize read-only access in the app adapter. The partition comes from
`MOSAICO_SYSMETA_PARTITION` in `mosaico_recovery_contract.h`, currently `sysmeta`.

| Setting | Namespace / key | Type and meaning |
| --- | --- | --- |
| Wi-Fi credentials | `shared` / `wifi_ssid`, `wifi_password` | NVS strings; read via `mosaico_shared_get()`; validate the pair and lengths; open networks can have an empty password |
| Volume | `vibe_prefs` / `volume` | `u32`, 0–100%, fallback 50 on supporting versions |
| Brightness | `vibe_prefs` / `brightness` | `u32`, currently 20–100, fallback 80; panel percentage, not software RGB gain |
| Language | `vibe_prefs` / `lang` | `u32`, 1 English, 2 Simplified Chinese; Vibe migrates legacy `settings/language`; apps should not duplicate that write migration |
| Screen timeout | `vibe_prefs` / `timeout` | `u32` seconds, 0 disables automatic sleep; missing defaults to 0. Check the target firmware for normalization of legacy and out-of-range values |
| Haptics | `vibe_prefs` / `haptics` | `u32` boolean, default on |
| Timezone | `shared` / `tz` | Validated POSIX TZ string (`< 64` bytes, e.g. `CST-8`, `UTC0`, `EST5EDT,M3.2.0,M11.1.0`) via `mosaico_system_tz_read()` / `mosaico_system_tz_set()`; apply with `setenv("TZ", tz, 1); tzset()`. Raw IANA names without offsets (such as `Asia/Shanghai`) are rejected |
| Custom shared entries | `shared` / user keys | Non-secret NVS strings read via `mosaico_shared_get()`; read only keys the app needs (never store app API keys, personal tokens, passwords or certificates here) |

Note on Wi-Fi namespaces: `sysmeta/shared` stores the active shared Wi-Fi credentials
intended for applications, while `sysmeta/wifi` is Vibe Mode's internal list of
remembered networks. Applications should read only `shared` (never mutate `wifi` or
create another global credential store). Treat rotation and launch confirmation as
firmware-specific; do not assume those keys exist. Stored credentials do not prove a
live connection; obtain connection state from the app's own network service.

## Application adapter

- Initialize the existing NVS partition as needed and open `vibe_prefs` with
  `NVS_READONLY`. Handle initialization/read errors, close handles and apply the
  app's documented fallback. Never erase or format `sysmeta` to recover a read.
- Check NVS types, string capacity/termination, return codes and numeric ranges.
  Missing credentials mean unconfigured; errors or oversized passwords do not
  mean an open network. Do not hardcode or log passwords or tokens; clear temporary
  credential buffers after use and use `WIFI_STORAGE_RAM` when passing shared
  credentials to the Wi-Fi driver.
- Apply panel brightness through the board interface after panel initialization.
  Preserve the user's value across temporary dimming, AOD and sleep; do not persist
  temporary power settings. Keep screen timeout separate from animation/DFS idle.
- Inject equivalent settings snapshots in simulation. On hardware, validate a
  Vibe preference change followed by app launch, missing/invalid values, network
  failures and wake restoration. Verify only confirmed changes persist across Ideas and Vibe Mode.

The public ABI is in `submodule/esp-mosaico-utils/mosaico-tools/include/mosaico_recovery_contract.h`.
See the [CLI command guide](mosaico-cli.md#command-responsibilities) for provisioning;
host-side device operations use `mosaico.py`.
