# Reusing Vibe Mode settings in applications

[简体中文](vibe-settings_CN.md) | [Documentation index](README.md)

Persisted Vibe Mode preferences are not automatically applied by another firmware
application. Select the settings the app needs and read them in its device adapter;
keep NVS and Wi-Fi driver access out of portable game or UI models.

## Reading shared credentials and keys (public API)

For `wifi_ssid` / `wifi_password` (provisioned in **Vibe Mode > Settings > Wi-Fi**)
and custom user keys (configured in **Vibe Mode > Settings > Shared information**),
use the public `mosaico_shared_get()` API from `esp_mosaico_app_recovery` instead
of opening NVS directly (declare `esp_mosaico_app_recovery` and `mbedtls` as
private CMake dependencies):

```c
#include "mbedtls/platform_util.h"
#include "mosaico_shared.h"

static esp_err_t use_shared_api_key(void)
{
    /* Max 256 UTF-8 bytes + NUL; oversized values return ESP_ERR_NVS_INVALID_LENGTH.
     * Move buffers >128 bytes off the stack (heap/persistent buffer) on shallow-stack tasks and still zeroize them. */
    char api_key[257] = {0};
    esp_err_t err = mosaico_shared_get("api_key", api_key, sizeof(api_key));
    if (err == ESP_OK) {
        /* Validate and consume api_key here without logging it. */
    }
    mbedtls_platform_zeroize(api_key, sizeof(api_key));
    return err; /* Handle ESP_ERR_NVS_NOT_FOUND or other errors without erasing sysmeta. */
}
```

In projects created from the Hello World template, use `app_config_load_wifi()`
(in `components/app_config/`) for the `wifi_ssid` / `wifi_password` pair; see
`submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`
(online links in [upstream references](README.md#upstream-references)).

## Storage conventions and ownership

The table below documents Vibe Mode's storage layout in the NVS partition named by
`MOSAICO_SYSMETA_PARTITION` in `mosaico_recovery_contract.h` (currently `sysmeta`).
Prefer `mosaico_shared_get()` for `shared` keys. `vibe_prefs` is Vibe Mode's current
firmware storage convention rather than a stable public ABI—centralize read-only
access in the app's device adapter and check the Vibe Mode release notes in
[upstream references](README.md#upstream-references) when upgrading firmware
(minimum supported version lives in
`submodule/esp-mosaico-utils/mosaico-tools/product_contract.json`).

| Setting | Namespace / key | Type and meaning |
| --- | --- | --- |
| Wi-Fi credentials | `shared` / `wifi_ssid`, `wifi_password` | NVS strings; read via `mosaico_shared_get()`; validate the pair and lengths; an empty password means an open network |
| Custom shared entries | `shared` / user keys | NVS strings; read via `mosaico_shared_get()`; read only keys the app declares |
| Brightness | `vibe_prefs` / `brightness` | `u32`, valid range 20–100, fallback 80; panel percentage, not software RGB gain |
| Language | `vibe_prefs` / `lang` | `u32`, 1 English, 2 Simplified Chinese |
| Screen timeout | `vibe_prefs` / `timeout` | `u32` seconds; 0 disables automatic sleep; upper bound 600; missing/read failure falls back to 0, while legacy 180 and values > 600 normalize to 120 |
| Haptics | `vibe_prefs` / `haptics` | `u32` boolean (0/1), default on |

Note on Wi-Fi namespaces: `sysmeta/shared` stores the active shared Wi-Fi credentials
intended for applications, while `sysmeta/wifi` is Vibe Mode's internal list of
remembered networks. Applications should read only `shared` (never mutate `wifi` or
create another global credential store). Stored credentials do not prove a live
connection; obtain connection state from the app's own network service.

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
  failures and wake restoration. Verify global settings remain unchanged.

The public ABI is in `submodule/esp-mosaico-utils/mosaico-tools/include/mosaico_recovery_contract.h`.
See the [CLI command guide](mosaico-cli.md#command-responsibilities) for provisioning;
device writes continue to use only `mosaico.py`.
