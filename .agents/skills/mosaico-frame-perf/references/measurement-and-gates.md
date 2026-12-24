# Measuring on the board, and proving output identity

## Contents
1. The device profiler
2. Log lines (formats `scripts/perf_windows.py` parses)
3. A/B inside one boot
4. Reading the logs
5. Confounders
6. Host gates that proved each fangya round
7. Negative controls
8. The mprotect guard (and why not TSan)
9. Scene tours: a whole-app baseline per scene

## 1. The device profiler

- A global `long long prof[64]` plus a name table; macros `P0(i)` (start) / `P1(i)` (accumulate) around
  phases, compiled only with a device define (`FY_STAGE_PROF=1` in the component's CMake, never on host).
  Declare the define on every component that uses the macros — a `PRIVATE` definition on one component
  does not reach another.
- Separate slots per core for work that runs on both (worker part timers, band totals per core), and
  a wall-clock slot for each dispatch, so contention shows up as "each half got slower".
- Accumulate per frame; print **once per 5 s window** as `name  N us/frame` (divide by frames in the
  window), then zero. Print only when no producer build is running (arrays quiescent).
- Wrap hot inner functions with timers only in diagnostic builds; timer calls cost ~1 µs each.
- Keep the whole profiler **opt-in**. fangya had it compiled into every build for weeks (it was the default in the
  component CMake): off vs on over the same scenes, 17.9 vs 17.3 fps. Log at boot whether it is on.

## 2. Log lines

Keep these formats (or adapt `scripts/perf_windows.py`):

```
fy_perf: 14.5 fps | build avg 59900 us max 63900 | wait avg 0 max 100 | commit avg 6500 max 13400 | step avg 1500 | interval max 81700 | unchanged 0 inline 0 | draw 639 calls avg 250 us 6100000 px | damage 111616 px 3 rects
fy_perf: 10.1 fps | tick avg 75018 us max 76792 us | draw 455 calls avg 246 us 6089472 px | damage ...   (synchronous path)
fy_gap: between ticks avg 24178 us max 30895 us (51 gaps)                                              (synchronous path)
fy_phase:   actor_prepare     30100 us/frame
fy_state: mode=observe waking=0 down=0 ground=1 ... sleeping=0 menu=0 face_split=922/0
fy_heap: internal free 99191 min 56324 largest 31744 | psram free 1099396 largest 1032192
fy_pie: body runs .. px .. bad 0 | expand blocks .. bad 0 | repack blocks .. bad 0
fy_ab: phase <name>                                                                                   (A/B builds)
```

Also log once at boot: heap before/after workspaces, which buffers landed in internal SRAM, which core and
priority each task got, and (every ~600 jobs) worker stack high-water marks.

## 3. A/B inside one boot

Compile both variants into one diagnostic firmware and switch at run time:
- A phase counter advances every 20 s; the switch happens at the top of a tick when no build is in flight
  (anything the producer or workers read must only change between builds).
- On a switch: log `fy_ab: phase <name>`, reset every counter and the window clock.
- The parser drops the first window after a switch (it can straddle it) and groups windows by app state
  (`fy_state mode=`), then compares means per state.
- An integration hook (`void fy_ab_hook(int phase) __attribute__((weak))`) lets the app flip things the
  adapter can't see (a rasterizer switch, a buffer binding).
- Remove the switch, its defines and hooks before building the clean firmware you save.

What a same-boot A/B caught in fangya: a producer build that looked like "no gain" across boots because the
pet switched to a heavier mini-game; with A/B in one boot the same change measured +11% / +20%.

## 4. Reading the logs

Logs arrive through the project Gateway (USB OTG, no serial console on product builds). Use the workspace `mosaico.py iris` CLI (0.2 flow; older Gateway `/v1/events` routes were removed in favor of `/v2/events`):

```bash
# Snapshot retained + live logs into a file, then parse the newest boot only
python3 mosaico.py iris logs --project projects/<name> --snapshot > boot.log
python3 scripts/perf_windows.py < boot.log
PHASES=block,poll,sync python3 scripts/perf_windows.py ab < boot.log
# Override the log tag prefix if your app does not emit fy_* lines (e.g. app_perf, app_phase):
TAG_PREFIX=app python3 scripts/perf_windows.py < boot.log
```

`scripts/perf_windows.py` accepts both plain text (`iris logs --snapshot`, automatically splitting boots where the ESP-IDF uptime prefix resets) and Gateway JSON `{"events": [...]}` (keeping the newest `boot_id`).

**Every log path replays earlier boots.** Rules that hold:
- If no current-boot line arrives at all you are reading retained history only: the uptime span of live output grows with capture length, a retained slice does not.
- A window with zero input events means nobody touched the panel in it — never evidence that input is broken.
- Wi-Fi association floods the log with `wifi:(phy)rate:` lines: exclude them before grepping for `E (`.

## 5. Confounders

- **App state**: mode, mini-games, sleep, wobble/drag, menus — log it per window and compare like with like.
- **Boot transients**: the first windows after boot include the full first prepare and caches filling.
- **Periodic spikes**: a window where the overlay suddenly costs +7 ms (clock redraw each minute) is not
  a regression; look at medians and max separately.
- **Someone using the board**: drag/throw windows are slower by design; report them separately.
- **Diagnostic code in the build**: a probe task, a verify build or the phase profiler changes timing; never
  save its numbers as the version's.
- **Screenshots**: a capture pauses or holds the frame path (~1 s) and forces redraws; drop windows that contain one.
- **Periodic events**: a minute boundary can hold the worst frame of the whole capture; report interval max per
  window and say which windows contain the edge.
- **The tools move the numbers**: fangya's review.2 firmware read calm 20.0 fps under the old shared Gateway and 19.3
  after the Gateway was updated (2026-09-24). A recorded number from an earlier day is not a baseline: re-flash the old
  firmware and measure both in the same period before calling a regression.
- **Windows cut by the host's "now"**: a session log file lags minutes behind on a loaded host, so "windows since
  now" overlapped between cycles, counted one window up to four times and mixed in other scenes (39–71 "calm" windows
  instead of ~16; 18.9 and 19.9 fps from one firmware). Place windows by the device's own stamps, read straight from
  the Gateway, anchored on a logged event (a touch release), and count each window once.

## 6. Host gates that proved each fangya round

Build first and check the exit status (a failed build leaves old test binaries that pass), then:
- the package's CTest (fangya: 34 suites + 1 added for the producer), UX pixel gate and UX source contract;
- **output hash** of a fixed frame set (idle and heavy/wobble) — unchanged through every round;
- **reference fuzz**: thousands of random valid states rendered by the live code and a frozen reference;
- **damage sufficiency**: every frame, partial update == full render, in every device configuration;
- **sub-rectangle vs full**: random sub-rectangles in random order equal the full render (catches cache keys);
- **parallel == serial** on real threads with a fake clock forcing every split, including expensive paths;
- **split == ordered** for any render split in two halves (e.g. two eyes), across all blush/overlap cases;
- **trajectory hash** for app-logic changes (motion/physics): thousands of frames bit-identical;
- **exhaustive identities**: an arithmetic replacement checked over its whole operand range (a `/255` identity
  over every operand the blend can produce), not a sample;
- **source-exact**: a new asset source (e.g. hardware-decoded JPEG rows) replaced on the host by one that returns
  the old rows, with the old data cut where the device's is, draws the same every frame (control: one row off);
- **lags only**: work spread over frames never shows a frame the one-shot path did not, and catches up within a
  bound (control: swap after half the work);
- **same view, same picture**: building one view twice (incremental, then forced full) gives identical pixels.
  Work spread over frames broke this in fangya (each build drew 24 more sky rows), and a damage harness that
  renders every view twice reported 176k-pixel "insufficient damage" for five versions until the spread advanced
  once per view generation;
- **incremental == full with every changed pixel damaged** for each UI page that redraws partially, with one
  negative control per input term that decides the damage.

## 7. Negative controls

For each gate you lean on, make the change wrong on purpose in a scratch copy and show the gate fails:
poisoned tables, a dropped tracked write, a cache key missing a field, a build that writes the displayed
plane, a racy commit. Record "control: N suites fail". If a control fails nothing, find out why — in
fangya that proved a code path was redundant, which is useful, but it also means that gate proves nothing
about that path. Other controls that passed and taught something: a dither control that only scaled the threshold
(too weak — a channel swap was flagged in all 3,706 states), a cache control whose rebuild parity matched the
probe's last frame, and a "minute term" control on the clock damage that could not fail because the sky already
damages the whole screen each minute (keep the term for configurations without the sky, and say so).

## 8. The mprotect guard (and why not TSan)

Homebrew LLVM 22 TSan with the MacOSX11.3 SDK reported a plain counter race but missed races on heap
arrays read with memcpy/loops — so "0 TSan warnings" is not evidence here. For "task A never writes buffer
B while task C reads it", make it structural in a host test (`assets/producer_contract_test.c`):
- run the real adapter with a pthread producer, a band thread and the render thread;
- `mprotect` the pages inside the displayed plane read-only from `start()` until `finished()` returns
  true, writable only for the commit;
- compare every committed frame with a synchronous reference fed the same views in order, and the panel
  (painted from draw callbacks) with the frame;
- negative control: a build that touches one pixel of the plane dies with SIGBUS.

## 9. Scene tours: a whole-app baseline per scene

"What is the frame rate now?" needs one number per scene, not one per boot. What worked in fangya (round F20):
- Drive a repeatable tour across each scene (idle, taps, active game, modal, still menu) using the workspace's Gateway v2 input API (`/v2/devices/{device_id}/input`) or manual/host input, stay 30–60 s per scene, and record `[scene, host_time]` marks in JSON.
- Begin the tour with a **signature tap sequence** (e.g. taps at (240,280), (242,282), (78,45)): the app logs every
  touch-down with its coordinates, so finding the sequence in the device log gives the offset between device uptime
  and host time. Every perf window then gets the scene it fell in.
- Profiler off, no screenshots inside the tour, current boot only. Report fps and interval max per scene, plus the
  heap line; a still menu refreshing at 1.2 fps is correct (nothing moves), not slow.
