# Application services

[Settings](vibe-settings.md) · [Hardware](hardware-integration.md)

Use these patterns when the feature needs them. The Hello World configuration
reader supplies a snapshot. Networking, time sync and caching belong to the app.

## Example: a weather clock

1. Render the clock immediately with local fixtures on Host. On the board, show
   an unset clock until wall time is valid. Use a monotonic clock for countdowns,
   animation and retry deadlines. Reconcile elapsed time across sleep or restart
   according to product policy. Never persist a boot-relative timestamp as UTC.
2. In a device worker, read saved Wi-Fi through `app_config_load_wifi()`.
   Connect only when needed and wait for an IP. After offline selection or
   credential removal, cancel retries and discard any stale station configuration.
3. Sync wall time using SNTP when online. Apply the user's time zone for display.
   Verify a time correction cannot restart a timer. Read ordinary cross-app
   fields (such as an agreed city key) with `mosaico_shared_get()` only when
   sharing is intended. Store personal service API keys or tokens only through
   the app's own setup flow and private storage (with add, replace, clear and
   hot-reload or documented restart)—never in `shared`, logs, screenshots,
   fixtures or release files.
4. Make HTTPS requests off the render task with certificate verification, bounded
   response size and timeout. Validate units, ranges and required fields before
   replacing data. Back off on transient failures. Stop retrying bad credentials.
5. Publish an immutable snapshot or bounded event to the UI owner. Tag requests
   with a generation so an older response cannot overwrite a newer location.
   Show the last successful reading with its age, or an unavailable state.
   Invalidate cached data when location, account or units change.
6. Coalesce small preference writes in an app-owned NVS namespace. Use BSP NAND
   storage for large files. Preserve the immutable partition prefix. Cancel or
   drain work before sleep and restore required services after wake.

For voice, wake-word and streaming audio or AI workloads on the onboard ES8311,
start from a pinned BSP voice example such as
`submodule/esp-mosaico-bsp/examples/voice_wake_cmd`, or from a cloud voice
session. Run capture, codec/DSP and network sessions on dedicated workers off
the UI thread. Place stream, glyph and image caches in PSRAM so ESP32-S31's
512 KB internal SRAM stays available. When `mosaico_shared_get()` Wi-Fi
credentials are absent or activation is pending, fall back cleanly to an
offline or retry state.

## Verification

Inject fixed time, corrected time, missing credentials, timeout, malformed data
and stale responses on Host. Test both [languages](localization.md) with offline
messages. On hardware check network changes, reconnect, time zone, cold boot,
sleep and wake. State which tests relied on fixtures.
