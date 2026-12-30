# The frame pipeline: producer task, commit, two cores, display buffers

## Contents
1. Where a frame's time goes on GSP + esp_display_present
2. Splitting prepare into build + commit
3. The producer-mode tick (adapter)
4. The producer task (FreeRTOS)
5. Blocking vs polling, and what it did to touch
6. Two cores for the heavy stage
7. Display compose buffers
8. Cross-frame pipelining (measured, not kept)
9. Spreading a periodic rebuild across frames
10. Results from worker tasks
11. Pitfalls checklist

## 1. Where a frame's time goes

A typical GSP app renders in the timer callback (`tick`) on the render task, then GSP runs the Canvas
draw callbacks (copy the app's frame into the compose buffer) and presents. Log two numbers first:
**tick** (time inside the callback) and **gap** (end of one tick to the start of the next). In a reference app:
tick 75 ms + gap 24 ms = 99 ms → 10.0 fps. The gap was the present, not idle time:

```
sync:      |------------- tick 75 ------------|-- draw 2 --|-- TE wait + submit + DMA --|
                                                             (render task blocked ~22 ms)
producer:  |-commit 7-|--step 2--|kick|-- draw --|-- present (blocked) --|
                                   └────────── build 62-72 on producer task ──────────┘
```

With TE_SYNC the presenter pushes the *entire* frame (460 KB at 480×480 RGB565) at a TE edge regardless
of damage; the QSPI transfer (~23.5 ms) is longer than a refresh (16.7 ms), so the TE scheduler picks a
"slow/end" window. The bus bytes per frame are fixed; what you can change is who waits for them.

Note the DMA reads PSRAM over the same bus the CPU's cache fills use — overlapping a build with the
transfer is not free (the build slowed ~5%), but it is still a large net win.

## 2. Splitting prepare into build + commit

Make a table of the stage's state and who touches it. The draw callback (`render_region`) reads the
displayed plane (`pixels`), a `valid` flag, and writes a rendered-pixels counter. Everything else is
build state:

| state | build (producer) | commit (render task) | draw (render task) |
|---|---|---|---|
| actor workspace, band scratch, sky/world caches | write | — | — |
| world plane | write | read (damage copy, overlay backdrop) | — |
| damage set | write | read | — |
| previous view | read | write | — |
| displayed plane `pixels` | **never** | write | read |
| `valid` | read only | write (commit/abort) | read |
| stats | own fields | own fields | own field |

The contract: **build touches nothing the draw reads; commit rewrites exactly that and runs where the
draws run; build, commit and abort never overlap** (the handshake guarantees the last). Distinct struct
fields are distinct memory locations, so per-field stats are fine; whole-struct copies of the stats
(e.g. a `stats()` getter in a log line) must only happen while no build runs.

API shape that keeps existing host gates valid:

```c
typedef enum {STAGE_BUILD_REJECTED,  /* view invalid: nothing changed            */
              STAGE_BUILD_FAILED,    /* working state unusable: caller aborts     */
              STAGE_BUILD_UNCHANGED, /* same generation: nothing to commit        */
              STAGE_BUILD_READY} stage_build_t;
bool stage_view_valid(const view_t*);                 /* pure; callable before handing over */
stage_build_t stage_build(stage_t*, const view_t*, bool full);
void stage_commit(stage_t*, const view_t*);           /* only after READY, same view */
void stage_abort(stage_t*);                           /* after FAILED: valid = false  */
bool stage_prepare(stage_t*s,const view_t*v,bool full){   /* the old entry point, unchanged */
  switch(stage_build(s,v,full)){
   case STAGE_BUILD_READY: stage_commit(s,v); return true;
   case STAGE_BUILD_UNCHANGED: return true;
   case STAGE_BUILD_FAILED: s->valid=false; return false;
   default: return false; }
}
```

Anything the commit needs that the build computed (damage rectangles, a "photo this frame" flag) is
either recomputed deterministically in the commit or stored in build-owned fields. Keep `prepare` as
build+commit so every host test still exercises the same code.

**The view handed to the producer must be a copy with no pointers into mutable app memory.** Audit every
pointer field (keep them to string literals or owned inline buffers). The app itself stays on the render task: input
observers, command queues, `advance` and `view` all run there.

## 3. The producer-mode tick (adapter)

Template: `assets/gsp_producer_adapter.c`. Interface:

```c
typedef void (*job_fn)(void*);
typedef struct {
  bool (*start)(void*user, job_fn fn, void*arg);   /* start fn(arg) elsewhere; false = build inline */
  bool (*finished)(void*user, uint32_t timeout_ms);/* true once per started job                     */
  void*user;
  uint32_t poll_ms;   /* GSP timer period while producing (8..period_ms)                       */
  uint32_t wait_ms;   /* how long a tick may block for the build in flight (e.g. 40 ms)        */
} producer_t;
```

Tick order:
1. `stopping` → return.
2. If a build is in flight: `finished(wait_ms)` → if not, return (the render loop gets to poll input
   and do GSP work); if yes, **collect**: commit on READY, nothing on UNCHANGED, abort + error + damage-all
   (and no invalidation until a later frame is valid) on FAILED/REJECTED; then merge damage and
   invalidate it.
3. Frame cap: the timer now fires every poll_ms, so only step the app once `period_ms` (minus half a poll)
   has passed since the last step — otherwise an unchanging app steps at 100 Hz.
4. Step the app exactly as the synchronous tick did (clock, consume queued commands/IMU, advance, view).
5. Clear any earlier sleep serial before advancing the model. Validate the view,
   deliver non-sleep effects and copy the view into the adapter. Keep the serial
   clear while the build runs. If `start()` refuses, use the same build and collect
   sequence inline.
6. After a successful commit or an unchanged frame, merge pending damage.
   Implement `retry(v)` as a boolean operation. Return true only when all dirty
   regions have been accepted or none are pending. Retain unsent regions on
   failure and keep the sleep serial clear. Apply the same rule to synchronous frames.
7. Publish the frame serial only on success. The power owner must prevent new
   submissions, verify the current request, wait for presentation and drain LCD
   DMA before sleeping. Coordinate via the render task rather than reading its
   private fields across tasks. Cancel sleep on failure, timeout or new input.

Stop order: set `stopping` → delete the timer → remove observers → canvas stop → **flush** (retires the
timer on the render task) → `finished(timeout)` for a build still running (it uses the stage the caller
is about to free) → only then report success. On timeout return an error and keep every allocation; the
caller retries.

Device-only timing to log per window: build avg/max, wait (build end → commit start) avg/max, commit,
step, frame-interval max, inline builds, unchanged builds — printed right after a collect, when the
producer is idle, so the profiler arrays and stats are quiescent.

## 4. The producer task

Template: `assets/producer_runner.c`. Points that mattered:
- **Create it lazily from the first `start()`**, which runs on the render task: that call can read the
  render task's pinned core and priority (`xTaskGetCoreID(NULL)`, `uxTaskPriorityGet(NULL)`).
- **Where to pin it changed as the frame changed.** First version: the render task's core at priority − 1, so a
  finished frame's draws and present always run first and the build fills the time the render task is blocked
  (+20 % over the synchronous tick). Final tuned shape on a two-core canvas app: the producer on **core 1**, one band worker
  per core with dispatch to the worker on the other core, and the producer's build job committing the previous
  frame as the first work of its side of the two-core face phase (+2 %, then +6.5 %). On the render task's core the
  producer's work waited under the render task's ~5 ms of draws after every commit. Re-measure with a frame
  timeline whenever the frame's shape changes; the right core is a measurement, not a rule.
- Stack 12 KB internal (log high-water every ~600 frames; a typical vector rasterizer used ~3 KB). Don't put it in PSRAM
  casually (cache-freeze rules).
- Workers created by a dispatch function inherit the *creator's* priority and pick "the other core"
  relative to the creator — check which task creates them first (e.g. `app_main` at prio 1
  during the initial full prepare, not the render task).
- `go`/`done` binary semaphores give the happens-before edges for the job arguments and results.

## 5. Blocking vs polling

Measured in one boot, same scene: synchronous 10.03 fps, producer polling 11.15, producer blocking 12.03.
Polling loses the time between the build finishing and the next timer firing (FreeRTOS 100 Hz tick →
avg ~6.5 ms). Blocking in `finished(40 ms)` wakes on the semaphore immediately (wait ≈ 1 ms).

It also mattered for input: with the render task mostly idle, GSP's loop ran at its active cadence and
polled the CST9220 every 10 ms; the controller then returned its own ACK byte (`Malformed report header:
first=0xab`, 237 per 80 s). GSP synthesizes a release after `ESP_GSP_TOUCH_RELEASE_CONFIRM_POLLS` (2)
empty reads, so a fast poll can split a drag into taps. With the blocking tick the count went to 0.

The opposite problem appears once frames are slow: GSP polls the panel about once per frame (~55 ms at 18 fps),
so two confirm polls (~110 ms) swallow the short lift between two quick taps and a double knock becomes one long
press. That is a frame-rate cost to input, so it belongs in the report of any slow page. A tested workaround sets the
GSP option `CONFIG_ESP_GSP_TOUCH_RELEASE_CONFIRM_POLLS=1` and bridges a false single-read lift inside a drag in the
app (a touch-down within 80 ms and 30 px continues the drag); touch itself stays the framework's (vibe BSP/GSP), so
raise cadence problems there rather than patching a driver in the project. Test with the panel's real event shape
(repeated DOWN reports), not begin/end taps.

## 6. Two cores for the heavy stage

- Worker task pinned to the core the caller is not on; a `dispatch(fn, arg, n)` that runs `fn(arg,1)` on
  the worker and `fn(arg,0)` inline, returning when both finish.
- Each worker gets its own render context and scratch (band RGBA scratch, clip plane, row decoders, warp
  tile cache); the two halves cover disjoint rows, so nothing mutable is shared. Anything filled lazily
  (a warp-tile cache) must be per context, or the split collapses to one core.
- **Interleave single bands** rather than halving the screen: empty bands are nearly free, actor bands
  are expensive. Exception: when each worker fills a cache whose tiles straddle bands, a contiguous cut
  through the middle of the work wins.
- **Adaptive split:** with a clock, time both workers and move the share (Q8 64..192) or the cut (±96 px)
  a step toward the faster one with a 5% dead band. Which worker draws a band never changes its pixels,
  so this is exact. Needed once only one core got faster (PIE, SRAM scratch on one core).
- Prove it with a harness: two app instances, one serial one parallel (real threads), a fake clock that
  alternately makes each worker look slow, hundreds of frames including the expensive paths.

## 7. Display compose buffers

`drawbuf.te_compose_buffers` = 1: the render task waits out the whole transfer (fine if it has nothing
else to do). = 2: the next frame composes while the previous is on the wire, but the presenter copies the
previous frame's damage into the new buffer every frame and holds another 460 KB. 3 only adds copies.
Rule: **decide by which side is longer, measured.** Log the render task's time from the tick's hand-off to the
next tick (`render_side`) next to the build. If the build is the longer side (typical once a producer builds heavy
frames), one buffer is as fast and frees 460 KB (12.17 vs 12.03 fps, PSRAM free 606 KB → 1.07 MB). If
`render_side` is ~3 TE periods while the build is shorter, composition is waiting for the 23.5 ms transfer and
missing the next TE edge: two buffers (+19 % on a region-drawn app).

## 8. Cross-frame pipelining (measured, not kept)

Preparing frame N+1 under frame N's bands needs everything the renders read that the prepare writes to be
double-buffered (a frame slot with an explicit flip), the reuse/unchanged decision taken against the frame really
before it, and one build of extra input latency. Prove it with a pipelined contract test (committed frames ==
synchronous prepare; the skin the bands read `mprotect`ed during the dispatch; controls: prepare into the read slot
→ SIGBUS, no flip → pixel mismatch). On the S31 both cores then stream PSRAM at once: face raster went
21 → 33 ms and bands 28+28 → 54+54 ms, so 25 ms of overlap bought 1.4 ms (+1.5 %, not kept).

## 9. Spreading a periodic rebuild across frames

A layer rebuilt on a clock edge (a sky each minute, a weather change) is a hitch even when the mean fps is fine.
Pattern (e.g. `stage_set_sky_spread`, `sky_begin`/`sky_rows`):
- Make the rebuild exact-faster first (hoisting, divide-free `/255`, fast paths, bounding boxes), so fewer frames
  carry it.
- Split it into a begin (inputs captured once: the minute, the scene weights) and a rows(y0,y1) step. Each build
  does N rows (e.g. 24 rows, ≤ 12 ms per frame) into a **second plane**; the finished plane is swapped in whole
  and damages the screen once. The displayed sky is never half old, half new.
- A new edge arriving mid-rebuild is queued (one slot, the latest wins) and started right after the current
  rebuild swaps in; restarting instead would starve the rebuild during a fast transition. The old plane keeps
  showing until each swap.
- Memory: a second 460 KB plane. Pay for it by an asset cut if PSRAM is tight (assets-and-rgb565.md).
- Gate ("lags only"): run the one-shot and the spread stage side by side through a day of minutes and
  transitions; every sky the spread stage shows must be one the one-shot stage showed at the same or an earlier
  frame, and it must catch up within a bound (e.g. 45 builds). Negative control: swap after half the rows →
  thousands of invented frames.
- Frozen comparisons and fidelity tests keep the one-frame rebuild (the switch defaults off on the host).
- Look change to report: a transition that used to cross-fade over several frames may now appear as one step
  shortly after the edge.

## 10. Results from worker tasks

Slow device work (a JPEG encode, a file write, a NAND format) runs on its own task, but the app state has one
owner. If the device→app queue has a single producer (the board task), a worker must not post into it:
it stores its result (a status and a serial) and the owning task polls it once per loop
(`app_photo_poll_result`) and posts the UX feedback from there. Never show a success message the device did not
produce: the "saved" toast comes from the write's result, not from the button press.

## 11. Pitfalls checklist

- Stale test binaries: check the build's exit status before trusting CTest.
- Frame cap with a fast poll timer (see §3.3) — or the app steps at 100 Hz when nothing changes.
- Accumulated time: step with the real elapsed time since the last *step*, keep the old >250 ms
  resynchronisation behaviour (it cancels a held touch).
- Test rejection of the last dirty rectangle, a failed build, a delayed final
  DMA completion and input during sleep preparation. None may permit early sleep.
- Profiler arrays and stats getters: read and reset only while no build is running.
- Symbol renames in tests that compile a second copy of the stage (`#define stage_build test_stage_build`)
  must include every new public function, or the link fails with duplicate symbols.
- A draw/commit exclusion between the render task and a lower-priority producer: only the higher-priority side may
  back off (nap a tick after N polls, and only when the other side runs on its own core — GSP creates the render task
  without core affinity, so a pure spin there can hang on a shared core). The lower-priority side must keep a pure
  spin: it is preempted anyway, and a nap there cost 9% (build 47 → 52 ms) because the
  unpinned render task moves between cores and the producer napped behind draws. Measure any "harmless" wait
  change with a fixed-condition board A/B before keeping it.
