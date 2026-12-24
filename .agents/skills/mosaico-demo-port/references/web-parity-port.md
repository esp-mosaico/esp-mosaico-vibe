# Porting an approved web reference pixel for pixel

When a first port that merely "looks like" the design is rejected (stiff expression, visible background banding), treat the page as an exact specification:

## Treat the page as the spec, layer by layer
- Find the FINAL definition of every function: these pages are often one strict-mode IIFE with many monkey-patch
  layers; later assignments wrap earlier ones. Read state through an injected accessor:
  `window.__appProbe=(e)=>eval(e)` placed before the IIFE's closing `})();` (e.g. `tools/web_capture.py`).
- If the page has a layer capture kit (PortKit.image(layers)), port and prove one Canvas layer at a time (sky,
  luminaries, body, face, props, particles, chrome) with a host probe that renders the page's own state, then
  integrate. Per-layer MAE targets that were reached: face ≤ .5, body/sky ≤ .5, whole scene .4–.7.
- Split big ports across background agents with a written spec per layer; give each the probe method and forbid
  edits to the integration files (they report integration steps instead).

## Goldens can be mid-transition
- Check how the goldens were captured before gating on them. In one reference port, goldens taken 0.85 s after each
  scene switch caught pose, sky and night chrome mid-transition, the menu golden showed a card that hides live, and
  hold-state captures caught a CSS transition half way. Compare animated layers against settled states (fresh page,
  reset + scene + step 12 s) and use goldens only for static chrome geometry.
- DOM panels reached by real input (Playwright touch/mouse at screen coordinates) give rects and computed styles;
  local captures use macOS fonts, so compare geometry and colour, not glyph shapes.

## Rendering rules that mattered
- Composite in 8-bit like the browser (straight-colour gradient stops, source-over), then 8×8 Bayer dither to
  RGB565 keyed on screen coordinates — banding disappears and regions dither identically.
- Chrome text with baked Noto Sans CJK SC (Linux Chromium goldens): ascent round(.88 em), descent round(.12 em),
  half-leading floored, baseline one pixel up for FreeType bitmaps; bold for CSS weight ≥ 550 (only Regular/Bold
  installed). Keep macOS `line-height: normal` box heights from captures when there is no Linux golden.
- CSS box-shadow: separable erf profile of the box, painted only outside the element. backdrop-filter: small
  element → box blur inside the element; full-screen scrim → blur a snapshot once when the modal opens.
- Pressed feedback (`:active scale(.95)`) is part of the feel on touch even though synthetic touches never show it.

## Frame budget on the board
- Cache the sky (static per scene) and refresh only animated sub-rects (sun rays, star twinkle, bank drift);
  measure every moving layer with a bounds-only draw pass and repaint one dirty rectangle (prev ∪ now).
- Two cores: render the upper and lower half of each region at once. Move every static scratch buffer (paths,
  meshes, blur buffers) into the render target first, then prove it on the host: byte comparison against one
  thread (≤ 1 RGB565 step at the seam from region-origin float rounding) and ThreadSanitizer (Homebrew LLVM clang
  loads the TSan runtime; Command Line Tools clang 12 does not).
- Note: older `sim_bridge` (observed on esp-gsp 1.2.0) repaints the full canvas for `esp_gsp_canvas_invalidate_dirty` ("offscreen mode"), so
  the simulator cannot show a stale dirty region — keep a host test that composes dirty regions into a virtual
  panel and compares with full-frame renders.

## Comparing timed or random behaviour with the page
- **Step the ported model with a double dt.** A `float` 1/60 differs from the page's `1/60` by 7e-9, which is
  invisible in a still frame but moves the comparisons a play or reaction makes against stored deadlines
  (`t > phaseUntil`) by a whole frame. In practice that drifted one hop 4 px (canvas MAE 2.22 vs 0.40) and ended a
  settle phase a frame early — it reads exactly like a port bug in the module, and the module was exact. The
  module's own replay check used `app_life_step_d(1.0/60)` and passed, so trust a disagreement between a per-frame
  replay check and a whole-scene comparison to be in the integration, not the module.
- **Start the host from the page's own state.** A freshly loaded page has already run a few frames (t ≈ 0.08) and
  drawn from its generators before `freeze(true)`, and a page `reset()` may not reset them. Read the capture
  harness's init values (t, every seed, face, blink and glance schedule) before the reset script, hand them to the
  host probe (`WORLD_PROBE_INIT`, `WORLD_PROBE_RESET=1`), and only real differences remain.
- Force the behaviour instead of waiting for it: expose the page's own test hook (e.g. `beginNotice(kind, true)`) in
  the port and in the simulator console, then compare every case in seconds. Keep the real-time run too — it is
  what shows the schedule (first play at 16 s, ritual at 57 s) matches.

## Interaction coverage
- The page may advertise its own gesture list (e.g. `App.gestureMatrix()`); dump it and treat it as the checklist
  of what has to work — character zones, sky, background, sun and moon, self-play. Score and discovery key lists
  give the same for reactions and memories.
- Interactions that a later layer switches off need no port, but prove it from the source: a later mode override
  that replaces the update handler and nulls the request queue makes those interactions unreachable in the shipped page.

## The integration is a separate oracle from the modules
- **A per-frame module check can pass while the app is wrong.** Module checks feed the ported model the page's own
  per-frame inputs (celestial position, acknowledgement phase, timers) and step it directly, so they cannot see the
  wiring. Add a whole-app replay of the same captures that drives ONLY the app's public entry points (one step
  function, one pointer function) and lets the app compute those inputs itself. In a reference port that check was
  green for the modules and immediately found two real bugs: a float dt that moved timed boundaries by a frame, and an
  acknowledgement clock the autonomy read one frame late because the UI state was stepped after the model. Rule of thumb:
  when a module replay and a whole-scene comparison disagree, the bug is in the integration.
- Ordering inside a frame is part of the port. The page advances `t` once and then runs its layers in wrapper order, so
  a value written by an earlier layer is visible to a later one in the SAME frame. If the port steps the UI after the
  model, split out the part the model reads (there it was a 3.88 s confirmation clock) and advance it first.
- **Fuzz the whole app under ASan/UBSan with input the captures never contain**: presses that never release, moves
  outside the panel, overlays opened mid-drag, weather changing mid-gesture, out-of-range page indices. That found an
  out-of-bounds table read behind a JS `slice()` that clamps by construction. On macOS the Command Line Tools clang
  cannot load the ASan runtime — use Homebrew LLVM or another clang toolchain shipping sanitizer runtimes.
- Give the checks the same entry points the product uses (a public `..._prop_tap()` instead of a copy of its logic in
  the test), otherwise the test proves its own copy.

## Touch routing is part of parity: use the browser as the oracle
- Dump `document.elementFromPoint(x, y)` over a grid in each UI state and compare it with the port's press target at
  the same points (a console probe that presses, reads the target and releases far away so nothing activates). In
  practice this found a behavioural bug no manual walk had: a tap that closed the edge menu also hit the card under
  it (the port closed the menu first, then routed with the card visible again). A press keeps the target it had at
  pointerdown.
- Chrome hit-tests rounded shapes, and a point counts as its 1x1 pixel square: it is inside when that square touches
  the shape. So `border-radius: 50%` on a 58x52 box is an ellipse, card corners are cut on their radius, and the
  boundary rows follow the square rule. Mirror it (one helper for ellipses, one for rounded boxes) and the grids agree
  to the pixel; plain rectangles left ~1–3 % of points wrong.
- CSS transitions run in wall time, not in the frozen page's scene time: wait (~1.5 s) before dumping a state that
  just animated in, and before comparing a transient element like a toast (or set its `transition: none`), or the
  dump catches it mid-slide or mid-fade and reports differences the port does not have.
- Map page elements to press targets by ancestry, not by id alone: the subtitle `#weatherLabel` sits inside `#petBtn`
  and opens the book.

## Randomness has to come from the page's draws, not just keep the sequence
- Keeping the page's random() sequence (by making the same draws) is not enough when another module then places the
  objects with its own generator: the snow flakes were in different places (p99 40) until the renderer spawned them
  from the life model's recorded draws (p99 5).
- When ownership of something moves between modules (the fireflies moved to the touch module), grep for the old
  draw call: the old copy kept drawing, the halo was doubled, and it looked like a gradient bug.

## The board is not the page: frame steps, uptime, shared generators
- **Read the page's own frame loop.** If the page's tick caps `dt = Math.min(.04, elapsed)`, the page's model never takes a
  step over 40 ms. Cap the port's step the same way, then compare page and port at the board's frame steps (update(dt)
  driven directly in the frozen page vs a host probe, one sample per second, 5–30 minutes per scene). Short 60 Hz
  captures cannot show a model that only matches at 60 Hz.
- **Long uptime breaks float clocks.** A page reloads; a board runs for weeks. A float seconds clock has 62 ms steps
  after 7 days and 250 ms after 30, so every sin(ω·t) animation, fade and event bump stutters. Keep the clock in double
  through the render path and reduce each periodic argument in double (fmod(ω·t, 2π)) before float math, once per frame
  (the S31's FPU is single-precision; don't do it per vertex). Test it by starting the host clock at t = 7 and 30 days
  and checking the per-frame step.
- **One page generator, one port generator.** When the page draws from a single random generator in several systems
  (lightning timer and rain beads, flake spawn and blinks), the port must draw from the same state object in the same
  order, not from per-module copies. A replay check that "re-synchronises" a generator every frame is a sign this is
  broken, and hides it; compare the generator state instead.
- **Mirror the page's own test hooks exactly.** If a harness `step(s)` runs `ceil(s*60)` frames of `s/ceil(s*60)`
  seconds, do not approximate with `round(s*60)` frames of `1/60`; approximations produce start-dependent differences
  (a particle one frame off) that look like port bugs. And give every page run its own browser context: the page keeps
  localStorage between loads.
