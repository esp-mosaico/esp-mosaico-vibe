# Persistent storage (Vibe Mode NVS / SPI NAND), photos and hardware JPEG

Distilled from ESP32-S31 ports and the `esp-mosaico-utils` 0.2 product contract (`mosaico_recovery_contract.h`, `product_contract.json`, `esp-mosaico-vibe/docs/vibe-settings.md`). Decoding JPEG *assets* (and the decoder's colour traps) is in the `mosaico-frame-perf` skill, `references/assets-and-rgb565.md`.

## Choose the right storage tier (ABI 2 / layout 5)

To keep data alive across **reboots** and **switching to another Idea**, pick the tier that matches ownership and size:

| Tier / Partition | Offset & Size | Survives reboot & switching Idea? | Survives partition-table change? | Survives Vibe factory reset? | Recommended use |
| --- | --- | --- | --- | --- | --- |
| `sysmeta` (`data/nvs`, `MOSAICO_SYSMETA_PARTITION`) | `0x00c000`, 80 KB (`immutable_layout`) | **Yes** | **Yes** | Partially (clears only `wifi`, `shared`, `vibe_prefs`, `settings`) | **Read-only reuse** of Vibe Mode Wi-Fi, shared keys, and system preferences; only use for tiny app writes (`≤ 1–2 KB`) if strictly required (see safety rules below) |
| Default `nvs` (`data/nvs`) | `0x200000`, 64 KB (template convention) | **Yes** (if every app keeps `0x200000` and does not erase `nvs`) | Only if the other app keeps `0x200000` / `0x10000` | Yes | **Default for app-owned small KV** (settings, overrides, high scores, small state) in a dedicated app namespace |
| SPI NAND (`/nand/<app>/`, LittleFS) | External SPI NAND | **Yes** | **Yes** | Yes (unless user wipes NAND) | **Large or binary data**: saves, photos, audio, logs, caches, disk images |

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
| `timeout` | `u32` | Screen sleep timeout in seconds, `0–600`, `0` = disabled, fallback `0` |
| `rotate` | `u32` | Auto-rotation boolean (`0` / `1`), default off |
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
   - **Be conservative with `nvs_flash_erase()`:** `nvs` is shared across standard Ideas and is **not** inside `immutable_layout` (`immutable_layout` ends at `coredump` `0x200000`). Only erase `nvs` on `ESP_ERR_NVS_NO_FREE_PAGES` / `ESP_ERR_NVS_NEW_VERSION_FOUND` according to an explicit policy (log a warning — it clears other apps' `nvs` namespaces), never on arbitrary errors, and **never** erase `sysmeta`.
2. **Writing tiny cross-app/cross-layout KV into `sysmeta` (advanced — only when strictly required).**
   - **Caveat:** Official `vibe-settings.md` and `mosaico_shared.h` define `sysmeta` as **read-only** for ordinary apps (`mosaico_shared_get` has no `set` counterpart), and `sysmeta` is only **80 KB** shared with boot intent, OTA status, and ESP-Iris pairing/identity (`CONFIG_ESP_IRIS_NVS_PARTITION_NAME="sysmeta"`).
   - If the product explicitly requires data to survive even when another app moves or erases `nvs` (and cannot use `/nand`), enforce **all** of these hard rules:
     - **Never erase or format `sysmeta`** under any circumstance (breaks returning to Vibe Mode and wipes ESP-Iris identity/pairing).
     - **Check headroom before every write** with `nvs_get_stats(MOSAICO_SYSMETA_PARTITION, &st)` and keep generous free entries/pages (e.g. abort write if `st.free_entries < 256` or `st.available_entries` is tight). Filling `sysmeta` causes `mosaico_boot_v2/intent` writes to fail and traps the device out of Vibe Mode.
     - **Choose the right namespace:**
       - Use `shared` **only** for tiny UTF-8 strings (`≤ 256 B`, key 1–15 `[a-z0-9_]`) intentionally shared with other Ideas and exposed in Vibe Mode's *Shared information* (cleared on Vibe factory reset).
       - Use a **dedicated app namespace** (`≤ 15` chars) for private persistent keys. **Never touch reserved/system namespaces:** `mosaico_boot_v2`, `iris_ota_demo`, `update`, `vibe_prefs`, `vibe_reset`, `wifi`, `settings`, or ESP-Iris namespaces. Note that Vibe factory reset only clears its allowlist (`wifi`, `shared`, `vibe_prefs`, `settings`), so dedicated namespaces are not auto-cleared.
     - **Never overwrite `wifi_ssid`, `wifi_password`, or ordinary `vibe_prefs/*` settings** from an app. The `mosaico-idea-review-release` workflow has one narrow user-selected exception: after the user enters its Boot-key language page and chooses a language, it may write only `vibe_prefs/lang` (1 or 2), after checking the target Vibe version's contract and NVS headroom. If that contract disallows the write, report the blocker rather than bypassing it.
     - **Strict budget & low write frequency:** Keep total usage tiny (`≤ 1–2 KB` per app). Coalesce changes; never write in a render/tick loop (flash writes stall the cache on both cores and wear flash).
     - Always call `nvs_commit()` and close the handle; run from a task with an internal-SRAM stack (or when flash auto-suspend is safe).
3. **Large data / saves / media: SPI NAND (`/nand/<app>/...`)** — see below.

## Where to store user files (SPI NAND)

The 16 MB flash is taken by Recovery, the app slot and `ui_apps`, and a flash write stalls the cache (and the
frame). User files (photos, recordings, logs) belong on the board's **SPI NAND**, mounted the way Recovery mounts
it, so both see the same file system:

| item | value |
|---|---|
| bus / pins | `BSP_NAND_*` from the vibe BSP's `bsp/nand_flash.h` (SPI3, GPIO 20–25): take HOLD and WP high first, half-duplex SIO, the BSP's default clock/queue/transfer sizes |
| driver | `espressif/spi_nand_flash` 1.4.4 with `CONFIG_NAND_FLASH_ENABLE_BDL=y` (without it `spi_nand_flash_init_with_layers` is undeclared) |
| wear levelling | `dhara` 1.0.0 (pinned) |
| file system | `joltwallet/littlefs` 1.22.3, mount point `/nand` |
| Kconfig that must match Recovery | `CONFIG_LITTLEFS_OBJ_NAME_LEN=255`, `CONFIG_LITTLEFS_CACHE_SIZE=4096`, `CONFIG_LITTLEFS_MALLOC_STRATEGY_SPIRAM=y` (a mismatch fails the mount with a cache_size error) |
| app directory | `/nand/<app>/...` (fangya: `/nand/fangya/photos/NNNN.jpg`) |

Adding `littlefs` to `idf_component.yml` re-solved the tree and moved `dhara`, `tinyusb` and `lvgl` upward; pin each
with `==` (`dhara ==1.0.0`, `tinyusb ==0.21.0~1`, `lvgl ==9.5.0`) and compare the resolved versions in the lock.

Bring the NAND up only for the operation (mount, write, unmount, free the SPI bus), like the radios: nothing else
then holds its bus, DMA or cache. Note that LittleFS consumes and releases the block device on a *failed* mount:
don't release it a second time in your error path.

## Never format on your own

- Mount read-only-first in spirit: try the mount with `format_if_mount_failed = false`. A blank NAND fails with
  "Corrupted dir pair" — that is a board with no file system, not a bug. fangya's probe read logical blocks 0/1
  fully erased (0xff) before any decision.
- Formatting erases whatever other firmware put there. It is the **user's** decision, per board. Then do it once,
  through an explicit command that cannot be triggered by a tap: fangya uses ESP-Iris RPC 0x1001 method 5 with the
  payload `"FORMAT"`, which mounts as Recovery does and lets LittleFS format only if that mount fails, then creates
  the app directory (measured: ~508 ms for 120 MB).
- Until then, the save path must fail honestly: "照片没存上 · 再点一次保存", never a fake "saved".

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
