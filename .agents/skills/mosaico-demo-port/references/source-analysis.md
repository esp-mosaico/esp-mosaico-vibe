# Source analysis

1. Record the reference revision, launch command, input files, deterministic
   fixture data and expected first frame. Preserve the original project.
2. Trace one user action from the real input handler through state changes,
   persistence, rendering and external effects. Identify asynchronous callbacks,
   time sources, random seeds and assumptions about screen orientation.
3. Inventory binary assets, generators, fonts, licenses and runtime file paths.
   Distinguish generated caches from source assets. Check redistribution rights
   before copying assets into a public project.
4. Classify each feature as reusable, adapted, unsupported or awaiting a decision.
   Record the reason for changes that affect the product.

Example for a desktop timer:

| Source behavior | Target decision | Evidence |
| --- | --- | --- |
| Space toggles pause | On-screen pause control | Replay pause and resume at the same elapsed time |
| Hover reveals settings | Explicit touch affordance | Open and dismiss without starting the timer |
| Desktop notification | Use enabled board feedback if requested | Confirm feedback and muted behavior on hardware |
| State saved to a file | Persist user settings separately from live countdown state | Restart and check both settings and timer policy |
