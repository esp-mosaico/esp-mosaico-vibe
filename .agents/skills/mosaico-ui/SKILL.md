---
name: mosaico-ui
description: >
  Design or change native device screens and interactions (界面、天气时钟、设计稿、增加中英文切换).
  Includes implementing approved references on the device. Excludes web-only work, game
  mechanics, read-only review, frame profiling and board faults.
---

# Mosaico UI

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve workspace paths from the selected Vibe checkout or `ESP_MOSAICO_VIBE`.
Read bundled references and scripts relative to this skill. Keep an external
application’s path separate and pass it explicitly when using the Vibe CLI.

Use three feedback loops to resolve user intent, executable behavior, and
hardware experience. After design confirmation, prioritize the simulator to
expose and fix problems before device validation. New and existing applications
share this workflow; start on hardware for issues that require real hardware
evidence or cannot be exercised in the simulator, and explain that limitation.

For dense controls or accidental taps, use the [interaction audit](references/interaction-audit.md).
For multilingual pages, check `docs/localization.md` in the Vibe workspace.

## Choose the entry point

For a new device UI, confirm the design and use the project guide (`docs/project-init.md`)
to create it with `python mosaico.py project init <name>`. For GSP use the
first native preview (`docs/project-init.md#first-native-preview`) and
`python mosaico.py project sim --project <path> --interactive`. Plan for
Vibe Mode Wi-Fi (`docs/vibe-settings.md`) before designing network settings.
Use fixture data when the device or service is unavailable.

Identify the target page, the user's goal, and any existing design or runtime
evidence. For an existing UI, inspect its implementation and reproduce the
relevant state or input sequence when possible. Preserve its project,
framework, and conventions unless the requested change requires otherwise.

- **Design confirmation:** the overall appearance or intended interaction is
  unsettled, as in a new UI or a substantial redesign.
- **Simulator validation:** the design is already confirmed, the requested
  visual change is specific, or a UI logic defect needs correction. This is
  the default starting point for implementation and debugging.
- **Device validation:** real input, data, display, or performance behavior
  must be observed on the target hardware to understand the problem.

Continue through the affected downstream loops within the requested scope.
Design-only or review-only work does not authorize implementation or device
writes. Complete device delivery needs device evidence; a simulator-only task
can end with its runnable implementation and clearly stated hardware gaps.

## Display safe area

The ESP-Mosaico 480×480 display has four physical rounded corners with radius
**60 native pixels (R60)**. Use that rounded rectangle as the visible-area mask,
scaling the mask with the preview. Keep important text, status indicators,
buttons and their complete touch targets inside the visible outline with
comfortable clearance from the corner arcs. Backgrounds and nonessential
decoration may extend to the edges. Do not apply a blanket 60-pixel inset to
all four edges; their middle sections remain usable.

Check corner clipping in design mockups and simulator review, especially
headers, footers and edge controls. A rectangular framebuffer or screenshot
does not establish physical visibility; account for the R60 mask even when the
simulator displays a square surface. This radius describes the panel corners,
not a required style for UI cards or buttons.

For a visual check, run the optional [R60 overlay](scripts/overlay_r60.py)
from this skill directory with Pillow installed. Use a square device frame or
mockup and a new output filename. The radius scales with the capture.

```sh
python3 scripts/overlay_r60.py --input capture.png --output preview-r60.png --json
```

Inspect the red corners for clipped labels and controls. The overlay leaves the
original intact. It cannot assess hit boxes or prove hardware visibility.
Keep the untinted capture for release.

## 1. Design confirmation

**Question:** What should the user see, and how should they operate it?

Understand the main task and display/input constraints well enough to propose
a design. Inspect repository capabilities for feasibility, then prefer an
early rendered mockup of the complete primary screen at the target size.
Show it to the user; use available image tools or their visual reference.
If rendering is unavailable, explain the limitation and offer a static visual
alternative. Do not start application code just to obtain the first picture.

Iterate from the user's feedback on layout, style, copy, control states,
navigation, and feedback. Change the image for visual disagreements, use a
short scenario or screen sequence for interaction questions, and inspect
component sources for technical questions. Add detail where it helps resolve
a consequential choice, rather than requiring an exhaustive questionnaire.

This loop defines **interaction meaning**: what an action does, which state
follows, how to return, and how relevant failures are communicated. Routine
visual adjustments and code structure can be resolved during implementation;
runtime uncertainty needs later evidence.

**Output:** a user-confirmed design baseline: the current visual and a concise
account of the purpose and main interactions. Begin production UI code, scene
JSON, and application scaffolding after confirmation of the overall style,
layout, and main interactions. Until then, work on inspection and design
artifacts. Existing confirmation counts; a specific color or spacing request
can proceed directly to loop 2. Silence or a general request to build a UI
does not confirm an unsettled design proposal.

## 2. Simulator validation

**Question:** Can the design become a complete, executable UI?

Implement or modify the real UI and logic, run them, inspect the result, and
revise. For GSP, use GSP_SIM with the shared implementation that will continue
onto the device, rather than a separate demonstration prototype.

This loop implements **interaction behavior**: event handling, state
transitions, data bindings, and screen updates. Exercise relevant complete
flows with simulated input and data, including meaningful failure cases.
Compare the running result with the confirmed design or requested change.
Use this loop to expose layout and clipping errors, missing assets, input
feedback, navigation, timers and state-transition defects. Fix and re-run
affected flows before moving to device validation.

Match evidence to the issue: comparable captures for visual changes, input
and state sequences for interaction, and running updates for timers or
bindings. Static screenshots do not establish executable behavior. Inspect
other consumers when changing shared styles, and add logic regression tests
when warranted rather than a test suite for each cosmetic edit.

**Output:** a runnable UI implementation baseline, with native visual evidence
and exercised interactions consistent with the design. State which device
behaviors remain simulated. UI logic defects stay here; ambiguity about the
intended experience returns to loop 1.

## 3. Device validation

**Question:** Is the UI correct, responsive, and usable on the target device?

Deploy through the repository's device workflow, operate the real controls,
and iterate from device captures, runtime measurements, and user experience.
Obtain device images with `python mosaico.py iris screenshot <output-path> --json`
and inspect the saved image directly. Use CLI JSON for state and operation evidence;
do not substitute a screenshot of the Gateway Web workbench for the device image.
Verify real data and asynchronous events as well as rendering, relevant
resource use, performance, and stability under the intended usage.

This loop validates **actual interaction experience**: physical buttons,
touch, response times, and concurrent device events. Confirm the device runs
the intended program and UI resources. Compare captures in equivalent states
and performance under comparable load; successful upload or simulator results
alone do not establish device acceptance.

**Output:** a device version meeting the agreed behavior and relevant operating
requirements, supported by captures, logs, measurements, or observed input
results. If hardware is unavailable, report completed work and outstanding
device checks rather than declaring this loop complete.

## Route feedback to the responsible loop

Fix a problem where it belongs: visual intent or interaction meaning in loop 1,
UI logic in loop 2, hardware integration and device behavior in loop 3. A state
bug found on-device should be reproduced in simulation; a control obscured by
the user's finger may require a design change.

Confirm only changes to the agreed design, then repeat the affected downstream
checks. Internal fixes do not need a new design gate or a full workflow
restart. Keep the baseline and evidence current, explain changes and remaining
gaps, and show before/after evidence when useful. Save requested user-facing
documents under `docs/`. Scale artifacts to the task without mandatory forms,
image counts, or approval for decorative details.

## Repository execution support

When an app needs Vibe brightness, Wi-Fi credentials, language or other shared
settings, follow settings reuse (`docs/vibe-settings.md`). Read them in
the device adapter; do not assume automatic inheritance or overwrite global preferences.

- Follow `AGENTS.md` for repository-wide constraints.
  Preserve the Recovery contract and resolve ESP-IDF before running its tools.
- For device validation, follow the CLI guide (`docs/mosaico-cli.md`)
  and Gateway evidence checks (`docs/device-operations.md#live-evidence-and-next-steps`).
- For new apps, prefer GSP when it fits and start from
  hello_world (`submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`). New apps belong in `projects/`;
  a new page within an existing app inherits its framework and conventions.
- Use the product preview guide (`submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md`)
  for GSP runtime constraints and the portable UI boundary. Run the target app's backend for
  logic, not scene-only rendering. Keep controls and dynamic text native
  rather than substituting the concept image for the working UI.
- Use the project's pinned build environment and update documentation for separately packaged
  scenes, fonts, and images so device checks cannot silently use stale assets.
