# Interaction audit and scripted board tours

Distilled from multi-page 480×480 CO5300 board audits.

## Optional stress checks for dense layouts

Use the active panel mask and the agreed design. The geometry below comes from
one 480×480 test layout with a 60 px corner radius. Its margins and target sizes
are tuning examples. Recalculate them for the actual controls and screen.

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

For an optional host probe, in every page state tap each hit rect
once and check corners, edges and sizes; for example, scatter 400 taps per control at σ 12 px and σ 20 px and count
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
