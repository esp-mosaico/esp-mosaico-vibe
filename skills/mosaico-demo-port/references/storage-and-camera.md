# Persistent storage (Vibe Mode NVS / SPI NAND), photos and hardware JPEG

Distilled from ESP32-S31 ports and the `esp-mosaico-utils` product contract (`mosaico_recovery_contract.h`, `product_contract.json`, `esp-mosaico-vibe/docs/vibe-settings.md`).

## Choose the right storage tier

To keep data alive across **reboots** and **switching to another Idea**, pick the tier that matches ownership and size:

| Tier / Partition | Offset & Size | Survives reboot & switching Idea? | Survives partition-table change? | Survives Vibe factory reset? | Recommended use |
| --- | --- | --- | --- | --- | --- |
| `sysmeta` (`data/nvs`, `MOSAICO_SYSMETA_PARTITION`) | `0x00c000`, 80 KB (`immutable_layout`) | **Yes** | **Yes** | Partially (clears only `wifi`, `shared`, `vibe_prefs`, `settings`) | **Read-only reuse** of Vibe Mode Wi-Fi, shared keys, and system preferences |
| Default `nvs` (`data/nvs`) | `0x200000`, 64 KB (template convention) | **Yes** (if every app keeps `0x200000` and does not erase `nvs`) | Only if the other app keeps `0x200000` / `0x10000` | Yes | **Default for app-owned small KV** (settings, overrides, high scores, small state) in a dedicated app namespace |
| SPI NAND (`/nand/<app>/`, LittleFS) | External SPI NAND | **Yes** | **Yes** | Not guaranteed after reset or formatting | **Large or binary data**: saves, photos, audio, logs, caches, disk images |

Ordinary `.irisfw` packages are blocked by `system-update` / `ideas_firmware.py` from writing any `nvs` subtype (`0x02`) or any offset `< 0x210000`, and from altering `immutable_layout` (`otadata`, `phy_init`, `sysmeta`, `vibe_mode`, `coredump`). **Never bundle `sysmeta.bin` or `nvs.bin` inside an `.irisfw`.**

## Reusing Vibe Mode shared settings (read-only)

Vibe Mode preferences are **not** automatically applied when another app boots. Read what you need inside your **device adapter** (keep NVS/Wi-Fi out of portable UI/game models; inject equivalent snapshots in simulator/host tests).

### 1. `sysmeta` / `shared` — use public `mosaico_shared_get()`

Requires private CMake dependency `esp_mosaico_app_recovery` (and `mbedtls` for zeroizing secrets).

- **API:** `esp_err_t mosaico_shared_get(const char *key, char *value, size_t capacity);` (`#include "mosaico_shared.h"`).
- **Contract:** Task context only. Keys are **1–15** lowercase ASCII `[a-z0-9_]`. Values are UTF-8 strings, **≤ 256 bytes + NUL**. Returns `ESP_ERR_NVS_NOT_FOUND` if missing, `ESP_ERR_NVS_INVALID_LENGTH` if `capacity` is too small. Never writes, erases, caches, or logs.
- **Wi-Fi credentials:** `wifi_ssid` (1–32 bytes) and `wifi_password` (empty string = open network, 8–63 printable ASCII, or 64-hex PSK). **Both keys must exist — a missing password, read error, or oversized value is NOT an open network.** Apply with `WIFI_STORAGE_RAM` (avoid creating a second persistent credential store), copy validated lengths without truncating 32/64-byte station arrays, clear temporary buffers with `mbedtls_platform_zeroize()`, and never log passwords/tokens.
- **Custom shared keys** (e.g. `api_key`): configured by the user in **Vibe Mode → Settings → Shared information**. Keys containing `key`, `token`, `secret`, `pass`, or `pwd` are treated as secrets in Vibe's UI. Coordinate key names because `shared` is global across all Ideas.

### 2. `sysmeta` / `vibe_prefs` — read as `u32` (NOT `mosaico_shared_get()`)

System preferences are stored as **`u32`** integers in namespace `vibe_prefs` of `MOSAICO_SYSMETA_PARTITION` (`"sysmeta"`). Calling `mosaico_shared_get()` will miss them because it reads `shared` strings.

| Key | Type | Meaning & fallback |
| --- | --- | --- |
| `brightness` | `u32` | Panel backlight percentage, currently `20–100`, fallback `80` (not software RGB gain; restore after temporary dimming/AOD/sleep) |
| `lang` | `u32` | `1` = English, `2` = Simplified Chinese |
| `timeout` | `u32` | See the workspace settings guide for version-specific timeout handling |
| `haptics` | `u32` | Haptics boolean (`0` / `1`), default on |

Do **not** read `open_confirm` / `confirm_cnt` as in-app settings (they are Vibe's app-launch confirmation policy), and do **not** duplicate Vibe's legacy `wifi` or `settings/language` migrations.

```c
#include "mbedtls/platform_util.h"
#include "mosaico_recovery_contract.h"
#include "mosaico_shared.h"
#include "nvs.h"
#include "nvs_flash.h"

static void load_vibe_prefs_readonly(uint32_t *brightness, uint32_t *lang, bool *haptics)
{
    *brightness = 80;
    *lang = 1;
    *haptics = true;
    /* NEVER call nvs_flash_erase_partition(MOSAICO_SYSMETA_PARTITION) on error! */
    if (nvs_flash_init_partition(MOSAICO_SYSMETA_PARTITION) != ESP_OK) return;
    nvs_handle_t h;
    if (nvs_open_from_partition(MOSAICO_SYSMETA_PARTITION, "vibe_prefs", NVS_READONLY, &h) != ESP_OK) return;
    uint32_t v = 0;
    if (nvs_get_u32(h, "brightness", &v) == ESP_OK && v >= 20 && v <= 100) *brightness = v;
    if (nvs_get_u32(h, "lang", &v) == ESP_OK && (v == 1 || v == 2)) *lang = v;
    if (nvs_get_u32(h, "haptics", &v) == ESP_OK) *haptics = (v != 0);
    nvs_close(h);
}
```

## Storing your own app data across reboots & app switches

1. **Small app-owned KV (recommended default): default `nvs` partition (`0x200000`, 64 KB).**
   - Keep the exact `nvs, data, nvs, 0x200000, 0x10000` line from `hello_world` / `blank_game` templates.
   - Use a **dedicated, unique namespace** (`≤ 15` ASCII chars, e.g. `app_<slug>` or a short product slug) so multiple Ideas coexist cleanly in `nvs`.
   - Store **explicit user overrides** here rather than writing back to `sysmeta`. For example, if the user selects "Forget Wi-Fi" inside your app, write an empty string/flag in your own namespace so the app stays offline instead of silently falling back to `sysmeta/shared`.
   - **Be conservative with `nvs_flash_erase()`:** `nvs` is shared across standard Ideas and is **not** inside `immutable_layout` (`immutable_layout` ends at `coredump` `0x200000`). Never automatically erase either partition on initialization failure.
2. **Shared configuration:** Treat all of `sysmeta` as read-only. Reuse the template's
   `app_config_load_wifi()` before implementing any app-specific provisioning.
   Store language overrides in the app's own namespace in default NVS.

## Where to store user files (SPI NAND)

Follow `projects/AGENTS.md`. Use the pinned BSP's `mosaico_nand_storage` component
with `CONFIG_MOSAICO_NAND_STORAGE_ENABLE`. Mount with `mosaico_nand_storage_mount()`,
store files under `/nand/<app>/`, close files and call `mosaico_nand_storage_reclaim()`
after committed changes. Never mount the raw block device or format on failure.
Report failures to the user and retain access to Vibe Mode for recovery.

## The photo path

1. **Capture** from the plane the stage already holds (RGB565, 64-byte aligned, a whole number of cache lines),
   handed over in the commit, with the hardware encoder: 480×480 q90 4:2:0, ~32–35 KB, ~6.6 ms. No 460 KB copy.
2. **Keep the encoder's output buffer.** It wants an aligned ~192 KB block; allocated per shot, the second shot
   failed once PSRAM had fragmented (largest block 196,608 B). Take it at first use and keep it.
3. **Write on a worker task** (fopen/fwrite/fclose, then `stat` the size), ~0.55 s per photo on the NAND.
4. **Report through the state owner.** The device→app queue has a single producer (the board task), so the worker
   stores `{status, serial}` and the board task polls it (`fy_photo_poll_result`) and posts the UX feedback.
5. **Readout for testing** over ESP-Iris RPC 0x1001 method 3 (`tools/pull_photo.py`): the handler runs on a 4 KB
   service task with ≤ 1024-byte bodies, so it only copies a chunk of the prepared buffer; the tool pulls chunks,
   reassembles, and checks the colours against a screenshot. Keep at most one photo in PSRAM (fangya keeps the
   last shot; Cloudling frees it once it has been read).

## UI truth

- The web original showed a camera flash, a click, a toast and a "save this" button. The baked "保存这张" stamp had
  been captured while the element was hidden, so it was fully transparent, and an invisible control showed a fake
  "照片已保存". Check every baked control's alpha coverage (an all-zero stamp is a bug), and let success messages
  come only from the device's result.
- Photo UI is part of the frozen-reference story: the flash overlay is stripped from the v34/v35 compositor
  comparisons (like the UX overlay), and the new states have their own tests.
