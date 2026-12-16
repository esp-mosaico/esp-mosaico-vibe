# NAND storage, photos and the hardware JPEG codec on the Mosaico board

Distilled from ESP32-S31 photo-capture ports. Decoding JPEG *assets* (and the decoder's colour traps) is
in the `mosaico-frame-perf` skill, `references/assets-and-rgb565.md`.

## Where to store user data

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
