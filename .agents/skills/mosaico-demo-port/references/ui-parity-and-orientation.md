# UI parity and orientation acceptance

Use this checklist for a migrated app whose reference is a web design, screenshot, or an existing simulator
page. It is deliberately stricter than a visual smoke test: the board is a 480×480 framebuffer and every page
and input route must remain explainable at that size.

## 1. Establish one source of truth

- Keep the migrated app in its canonical package (`demo/<Name>` or the app's own repository).
- If the GSP/Iris tools require `vibe/projects/<name>`, make that directory a generated working copy. Record the
  source and destination in the run report and sync only tracked source, configuration, and asset files.
- Before a build and before a device write, compare the two trees with a manifest or `cmp`; exclude build output,
  managed components, generated sdkconfig, and run logs from the source comparison. A build from an unsynchronised
  copy is not valid evidence.

## 2. Compare the native frame, not the browser chrome

1. Capture the simulator's native PNG/RGB565 frame at 480×480. Keep the design reference at the same content size.
2. Compare the frame by regions: outer/round-corner mask, background grid, primary glyphs, labels, icons, panels,
   and hit rectangles. Record exact bounds and baseline/spacing deltas for anything changed.
3. Use a browser or CUA preview only to let a person inspect the running app. Do not derive pixel coordinates,
   screenshots, or hit targets from a scaled browser-page capture.
4. Treat overlaps, clipped glyphs, off-screen hit regions, and accidental outer borders as failures. Fix geometry
   at the source instead of masking a mismatch in the screenshot tool.

## 3. Exercise the real interaction path

Build a matrix that names the state before the action, the real input, the expected state, and the evidence file.
At minimum cover:

- every home/menu entry and the back route;
- tap, drag, long-press, double-tap, release/cancel, and any device button used by the app;
- timers or counters crossing start, pause, resume, reset, and completion;
- invalid or boundary coordinates for every hit rectangle;
- every mode reached through orientation and the return-to-home path.

Drive the matrix through the same GSP pointer/console observer used by production (`/input`, `/gesture`, or the
equivalent), not a test-only state setter. Save a machine-readable report with the pass count and repeat it after
layout changes. For flaky double taps, log pointer-down/up timestamps and bridge delivery first; do not enlarge a
product threshold merely to make a slow test pass.

## 4. Orientation/IMU contract

Declare the mapping in one table in the app and the test report. A common mapping is:

| orientation | page/function | entry semantics | display |
| --- | --- | --- | --- |
| 0° | Home / clock | show home; preserve unrelated state | rotate to 0° |
| 90° | Focus / Pomodoro | start or resume immediately if specified | rotate to 90° |
| 180° | Countdown | start or resume immediately if specified | rotate to 180° |
| 270° | Alarms/other | enter the declared function | rotate to 270° |

The exact functions may differ, but the mapping, debounce interval, boundary buckets, and rotation direction must
be explicit. Test angles just inside/outside each boundary, repeated noisy samples, and a full rotation back to 0°.
An already-running timer must not reset merely because the same orientation event was delivered twice.

Run the orientation endpoint in the simulator (for example `/orientation?degrees=...`) and then validate the real
IMU adapter on the board. Record the raw axis/sign convention, the selected bucket, the page, and whether the
timer/counter was started, resumed, or preserved. Simulator success without a board IMU observation is partial
evidence only.

## 5. Evidence tiers

Report these separately:

- **Host**: core/unit tests, sanitizers, geometry and orientation probes.
- **Simulator**: native 480×480 frames plus the complete real-input matrix and repeat count.
- **Build**: target, IDF version/range, generated sdkconfig, app version, ELF/image hashes.
- **Device write**: device id, resolved endpoint, operation id/log, resulting app version/hash, boot/crash health.
- **Device behavior**: observed orientation buckets, screen rotation, auto-start/resume, and every user interaction.

“Compiled” or “flashed” is not a substitute for the next tier. Do not claim one-to-one parity until the relevant
frame and interaction evidence exists for every changed page.

## 6. Lessons carried forward from orientation-heavy migrations

- A design discrepancy can be structural rather than cosmetic: tightly packed glyphs, a wrong tomato/icon
  silhouette, an accidental outer border, or an unshifted final digit all need source-layout fixes and a new native
  frame comparison.
- The simulator run used a real-input script with 76 assertions and was repeated; keep that repeat count in the
  report instead of reporting only that the page opened.
- The target manifest declared `idf: ">=6.1,<6.3"`; the accepted build resolved an IDF 6.1 development toolchain.
  The acceptance check was corrected to inspect the manifest range rather than reject the valid 6.2 upper bound.
- After a UI/partition/resource change, a fresh target build plus `iris system-update` produced the trustworthy
  device result. The resulting report included device identity, resolved USB endpoint, app version, ELF/image
  hashes, boot id, online/healthy state, and crash count.
