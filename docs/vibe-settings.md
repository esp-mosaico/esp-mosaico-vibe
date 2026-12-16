# Reusing Vibe Mode settings in applications

[简体中文](vibe-settings_CN.md) | [Documentation index](README.md)

Persisted Vibe Mode preferences are not automatically applied by another firmware
application. Select the settings the app needs and read them in its device adapter;
keep NVS and Wi-Fi driver access out of portable game or UI models.

## Storage conventions and ownership

These are existing Vibe Mode storage conventions, not a new stable public API.
The pinned utils public snapshot does not include private Vibe settings sources
(see the Vibe Mode release page in [upstream references](README.md#upstream-references)
for published versions and `submodule/esp-mosaico-utils/mosaico-tools/product_contract.json`
for the minimum supported version);
check types and defaults in the matching firmware project when upgrading firmware. Prefer an existing public reader;
otherwise centralize read-only access in the app adapter. The partition comes from
`MOSAICO_SYSMETA_PARTITION` in `mosaico_recovery_contract.h`, currently `sysmeta`.

| Setting | Namespace / key | Type and meaning |
| --- | --- | --- |
| Wi-Fi credentials | `shared` / `wifi_ssid`, `wifi_password` | NVS strings; validate the pair and lengths; open networks can have an empty password |
| Brightness | `vibe_prefs` / `brightness` | `u32`, currently 20–100, fallback 80; panel percentage, not software RGB gain |
| Language | `vibe_prefs` / `lang` | `u32`, 1 English, 2 Simplified Chinese; Vibe migrates legacy `settings/language`; apps should not duplicate that write migration |
| Screen timeout | `vibe_prefs` / `timeout` | `u32` seconds, 0 disables automatic sleep; current upper bound 600, fallback 0 |
| Rotation, haptics | `vibe_prefs` / `rotate`, `haptics` | `u32` booleans; currently default off and on respectively |
| Custom shared entries | `shared` / user keys | NVS strings; read only keys the app needs |

`open_confirm` and `confirm_cnt` govern Vibe's application launch confirmation,
not ordinary in-app interactions. Vibe's network service migrates legacy `wifi`
credentials to `shared`; apps should not reverse the migration or create another
global credential store. Stored credentials do not prove a live connection;
obtain connection state from the app's own network service.

## Application adapter

- Initialize the existing NVS partition as needed and open namespaces with
  `NVS_READONLY`. Handle initialization/read errors, close handles and apply the
  app's documented fallback. Never erase or format `sysmeta` to recover a read.
- Check NVS types, string capacity/termination, return codes and numeric ranges.
  Missing credentials mean unconfigured; errors or oversized passwords do not
  mean an open network. Do not hardcode or log passwords or tokens.
- Apply panel brightness through the board interface after panel initialization.
  Preserve the user's value across temporary dimming, AOD and sleep; do not persist
  temporary power settings. Keep screen timeout separate from animation/DFS idle.
- Inject equivalent settings snapshots in simulation. On hardware, validate a
  Vibe preference change followed by app launch, missing/invalid values, network
  failures and wake restoration. Verify global settings remain unchanged.

The public ABI is in `submodule/esp-mosaico-utils/mosaico-tools/include/mosaico_recovery_contract.h`.
See `submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`
(online links in [upstream references](README.md#upstream-references))
for Wi-Fi reading. Verify private preferences such as brightness and language in
`components/app_settings/src/vibe_settings.c` and
`components/app_network/src/factory_network.c` of the matching external Vibe
firmware project. Do not link those private firmware components wholesale into an app.
See the [CLI command guide](mosaico-cli.md#command-responsibilities) for provisioning;
device writes continue to use only `mosaico.py`.
