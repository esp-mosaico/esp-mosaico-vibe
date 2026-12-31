---
name: mosaico-ui
description: >
  Design or change native device screens and interactions (界面、天气时钟、设计稿、增加中英文切换).
  Includes settings layout (设置页、设置入口、Wi-Fi 列表), navigation and implementing approved
  device references. Excludes persistence policy, credential lifecycle design, web-only work, game
  mechanics, read-only review, frame profiling and board faults.
---

# Mosaico UI

For implementation, define the first real input, resulting state, timed
transition and reset before styling. Implement the controller alongside the
scene. A fixed time label, static progress ring or retained starter counter
cannot satisfy a timer. For generated GSP projects write interaction.json
and run the selected Utils `mosaico-tools/tools/check_app.py` with
`--project` and `--scenario` as described in `docs/project-init.md` under
Host behavior checks, even offline. Fix failing callbacks before handoff.
For a new GSP app with a phone-entered service key, use
`python mosaico.py project init <name> --phone-setup` when available. Preserve
the device action, local decision and setup bindings including their parent
indices. Run phone_check.json again after design changes.
For QR flows use the settings skill and its runnable example immediately
after design confirmation. A settings placeholder does not enroll a key.

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve workspace paths from the selected Vibe checkout or `ESP_MOSAICO_VIBE`.
Read bundled references and scripts relative to this skill. Keep an external
application’s path separate and pass it explicitly when using the Vibe CLI.

**Standalone fallback.** If the selected workspace or its settings checklist
is missing, use the current app and the layout guidance below. Preview with
local fixtures when possible. Keep storage unchanged for layout work and mark
unverified device behavior explicitly. Do not resolve workspace docs against
an unrelated project or run a missing launcher.

Use three feedback loops to resolve user intent, executable behavior, and
hardware experience. After design confirmation, prioritize the simulator to
expose and fix problems before device validation. New and existing applications
share this workflow; start on hardware for issues that require real hardware
evidence or cannot be exercised in the simulator, and explain that limitation.

For dense controls or accidental taps, use the [interaction audit](references/interaction-audit.md).
For multilingual pages, check `docs/localization.md` in the Vibe workspace.

## Choose the entry point

For a new device UI, use the project guide (`docs/project-init.md`)
to create it with `python mosaico.py project init <name>`. For GSP use the
first native preview (`docs/project-init.md#first-native-preview`) and
`python mosaico.py project sim --project <path> --interactive`. Plan for
Vibe Mode Wi-Fi (`docs/vibe-settings.md`) before designing network settings.
Use synthetic fixture data when the device or service is unavailable.
For configuration requests, follow the field and entry-point decisions in
`docs/vibe-settings.md`. Identify supported paths before offering a setup page.
For phone configuration reuse the standard Utils page if available. Keep the
app name in its field card, separate from the shared title and device ID.
For instructions alone describe the existing app flow without device access,
edits or requesting credentials. Include disconnect and retry states in previews.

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
early rendered mockup of the complete primary screen at the target size paired
with a concise **editable design brief** (`docs/development-workflow.md`) that
the user can modify item by item:

- **Settings entry** — Show the route in this first brief and mockup. Keep
  a mature existing entry or approved direct picker. For new navigation
  prefer a top-right gear in utilities, a top swipe in clocks and full-screen
  apps, a floating toolbar gear for cameras, or a compact sheet in minimal
  apps. Give hidden gestures a visible cue and use a visible alternative
  when gestures conflict. Place Language inside Settings by default, not
  across the home screen. With only a language choice open a lightweight
  sheet. Omit empty settings. Show what Back restores and keep touch targets
  inside R60. See `docs/vibe-settings.md#settings-entry-for-the-design-brief`
  or use `python mosaico.py project settings-plan --app-type utility --json`
  with the actual type and options when available.
- **Battery notices** — On battery-powered Ideas keep the device guard and
  display its state above normal content, including settings. Show a brief
  20% charge prompt and a non-dismissible 5% shutdown countdown. Wake a
  dimmed screen, prevent actions underneath and clear the modal on cancellation.
  Check both languages with synthetic states. A permanent gauge is optional.
  On supporting templates run the native backend with `MOSAICO_BATTERY_PREVIEW`
  set to `zh:cycle` and `en:cycle`. Verify blocked actions and the return to
  normal input. Check degraded startup and timer allocation failures separately.
- **In-app language** — For a new text-bearing Idea, port, full rebuild or UI
  redesign, keep every original language and include Simplified Chinese and
  English by default. Design, implement and preview all of them, including
  setup and errors. Respect explicit language choices. For small edits and
  new pages use the existing UI languages and preserve language preferences.
- **Layout and `480×480` `R60` safe area:** keep labels, status pills and complete hit boxes clear of the 60 px corner arcs while using the middle edge spans.
- **Controls, settings classification and return path:** touch/side-key mapping, device-wide Vibe settings (`docs/vibe-settings.md`) to reuse, a concrete end-user configuration table for any user-supplied fields or credentials (`docs/development-workflow.md`—keep end-user onboarding free of `recover`, `iris system-update`, `idf.py` or Python), visible capture indicators when using camera or microphone, and the return path to Vibe Mode (from off, hold Power until Vibe Mode appears on current bootloaders, or use the product’s existing exit).
- **First-launch fallback and IP/safety hygiene:** offline or demo fallback when Wi-Fi, API keys, NAND files or optional modules are absent; original naming/artwork (no unauthorized third-party trademarks); non-medical disclaimers on temperature/health displays.

Show the mockup and brief to the user; use available image tools or their visual reference.
If rendering is unavailable, explain the limitation and offer a static visual
alternative. Do not start production UI code before design confirmation; creating
a starter early is fine for a requested project or isolated creation test.
Use `--dry-run` for environment checks alone. Deliver the design even if builds are unavailable.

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
JSON and application behavior after confirmation of the overall style,
layout, and main interactions. The blank starter exception above still applies. Existing confirmation counts; a specific color or spacing request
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

For settings, use `docs/vibe-settings.md#settings-screen-checklist` when available
before drawing and during preview. Show the navigation sequence, keep app and
system controls separate, and omit historical notices and maintenance buttons
from the default footer. A layout-only edit preserves storage and behavior.
For a Wi-Fi list, preview current, long, weak, open and missing networks.
Check the last row after scrolling. Read settings in the device adapter and
persist only intentional, supported device-wide edits.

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
- Use a compatible build environment per AGENTS.md and update documentation for separately packaged
  scenes, fonts, and images so device checks cannot silently use stale assets.

## Project languages

For substantial changes, inventory original languages first. Run
`project locale-check` with `--scope ui-redesign`, `--scope rebuild` or
`--scope port` and repeat `--original-locale` for each pre-edit language.
Use `--plan-only` for design, then repeat without it for acceptance.
For small edits or release-only work do not add languages or create a plan.
Apply the following design guidance only when setting the language scope:
For a new design, propose the requester's language for the mockup and UI.
Confirm separate listing and media languages in the brief, e.g.
`publication_locale: en`, `media_locale: es` for Spanish speakers. Confirm once with the design, then persist `mosaico-locales.json`
as in `docs/localization.md`. Reuse it for implementation and acceptance.
Check the actual font cmap including ASCII, accents and punctuation.
Do not rely on Droid Sans Fallback alone for Latin labels.
