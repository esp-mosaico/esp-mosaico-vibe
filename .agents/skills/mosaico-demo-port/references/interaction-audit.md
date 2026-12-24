# Interaction audit and scripted board tours

Distilled from multi-page 480×480 CO5300 board audits.

## Mis-tap audit for the 480×480 round panel

Panel contract: 60 px round corners with nothing in them, controls ≥ 24 px from the edge, touch targets
≥ 44 px, labels ≥ 16 px and body text ≥ 24 px; 12.37 px/mm, so 52 px ≈ 4 mm. A user may trade the 24 px
margin for screen ratio (for example, moving every page to 8 px from the straight edges); the corners stay strict.

Hugging the edges without entering the corners. Test every element corner — inset by radius × 0.29 for rounded
rects, no inset for text boxes — against the radius-59 circle of its panel corner:
- top row at y 8: a 48 px key with radius ≥ 12 fits from x 24 (mirrored, it ends at 456); a radius-10 badge in the
  same place fails, and so does a text box ending at 456 at y 10 (end it at ≤ 451);
- bottom row ending at y 472: radius-14 buttons need x 24–456; x 8 fails;
- full-width (x 8–472) cards and list rows are fine from y 60 to about 452;
- a full-screen sheet 8 px inside the panel needs radius 52, concentric with the panel corner, or its frame vanishes
  in the corners (the audit skips it as a background, so check the screenshot);
- give the freed pixels to the content (wider cards, taller rows and charts, bigger keys), and when a list's row pitch
  changes, change its scroll step with it.

Method (e.g. host `tools/ui_audit.py` + `tools/touch_audit.py`): in every page state tap each hit rect
once and check corners, edges and sizes; scatter 400 taps per control at σ 12 px and σ 20 px and count
taps that land on a *different* control; for every tap that changes the page, the selection or the
control under the finger, replay a second tap 100 ms after the release. Measure, change, measure again.
In a reference multi-page audit this dropped mean wrong-control taps at σ 20 from 5.0% to 1.8%, controls above
10% from 29 to 0, and double-tap hazards from 69 to 0. The audit compares rectangles and states; it is not finger feel.

Rules that produced those numbers:
- Ignore presses for 350 ms after a page change, a selection change, or a tap that swapped the control
  under the finger; ignore re-presses within 50 ms of a release. Keep same-key repeats (keypads, zoom).
- Map markers: centres at least one touch target (52 px) apart; closer ones share a cluster mark whose
  tap selects its strongest *fresh* member, never a page jump. Draw the selected item at its own position
  so a second tap on it always opens details. Where hit areas overlap, the nearest centre wins.
- ≥ 12 px between different actions, 16 px next to irreversible ones; keypad and grid rows 20 px apart;
  one touch target per list row; the safe option first on a destructive confirm.
- A control does what it looks like (a zoom pill zooms, it does not open a page); drop duplicate entries.
- Hints stay 2.2–4.5 s by length and move off the item they refer to.
- Mode toggles keep per-mode state, so a mistaken switch is undone by switching back.
- Live-sorted lists never re-sort under a finger and swap two rows only on a clear lead (2 dB).
- Radios miss items for seconds: keep markers bright, rows in place and picks available for ~10 s, and
  show "not received for now" before "lost".

Rejected on evidence: moving the radar ring outward to spread markers — strong signals still clustered and
about eight more fell out of view.

## Scripted board tours

- For rapid scripted taps, use the Gateway API 2 endpoint `POST /v2/devices/{id}/input` (0..10000 units; pixel `p` → `(p*10000+239)/479` on the 480 px panel; see `ESP-Iris` docs for current auth/session headers). For occasional screenshots and logs, prefer `mosaico.py iris screenshot` / `iris logs --snapshot`.
- Put the board on a known page first, and take a fresh screenshot before any tap whose target depends
  on state.
- Locate targets in the screenshot: a summed-area table over pixels near a known RGB565 colour, scored by
  the shape you draw (for example four corner brackets around the selection), with colours calibrated on
  an earlier round's frames. Hash a row's text region to detect re-ordering between frames. Mask the 60 px
  corners before judging a frame.
- A screenshot pauses GSP and redraws the full frame: keep its window out of fps and tick-gap numbers.
- The same tour runs on the simulator when its console exposes the Gateway-shaped screenshot and input
  routes (SKILL.md §5). Take every frame from a screenshot API there too, never from the Browser pane.
- Guard every write (SKILL.md §0 / §6) and never overwrite a work copy while `mosaico.py iris system-update` is building from it. On timeout, inspect `mosaico.py iris operation-status <op-id> --json` instead of blindly retrying.
