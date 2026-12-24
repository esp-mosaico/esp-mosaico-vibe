# From an idea to a maintained application

[简体中文](development-workflow_CN.md) · [All guides](README.md)

Start at the row that matches your goal. Tell the agent which existing project
or file to use and where to stop. You can preview without a board. If several
projects or boards could match, identify the target before any change or write.

## Choose a starting point

| Try asking | What you should get |
| --- | --- |
| “Check what I need for PC preview. Leave my SDK alone.” | [Stage checks](project-init.md#select-a-stage) listing available tools, missing dependencies and offline options. |
| “Build a weather clock. Let me approve the design before coding.” | A design proposal, then a [new app](project-init.md) with [saved Wi-Fi](vibe-settings.md), time and [offline behavior](application-services.md). |
| “Create a tilt maze. Let me play with keyboard input first.” | A [game project and simulation](game-development.md) using the same gameplay logic. Real sensor behavior remains to be tested. |
| “Port this web timer. Preserve its countdown and reset behavior.” | A source-to-device feature comparison, native target and explicit differences. For external code see [independent apps](standalone-app.md). |
| “Can this board capture and store photos?” | A [hardware assessment](hardware-integration.md#find-a-capability) covering the left-slot camera, transport conflicts and NAND. No writes. |
| “Add English without losing the current game.” | [In-app localization](localization.md), including state restoration, text fit and preference tests. |
| “My display glitches with DFS. Check configuration first.” | [Display diagnostics](hardware-integration.md#display-and-power) and a device comparison plan. No visual redesign or automatic flashing. |
| “Review the current app without edits.” | A list of findings with evidence, missing coverage and suggested fixes. |

## Preview and deliver

1. **Preview.** For GSP follow [first native preview](project-init.md#first-native-preview).
   Use [game simulation](game-development.md#start-with-a-blank-game) for games.
   If a running preview cannot be reached, check [connections](preview-troubleshooting.md).
   Try “Verify taps, long presses and return paths. Do not install anything on the board.”
2. **Install when requested.** Try “Install this version on the selected device
   and verify startup.” Follow [device selection](mosaico-cli.md#select-a-project-and-device)
   and [update selection](mosaico-cli.md#select-an-update-method). Check application
   identity, screen and real inputs. Preserve logs on failure. Reconnection alone
   does not prove the application works.
3. **Tune against a baseline.** Try “Reduce idle current without losing touch wake.”
   Specify responsiveness and display requirements. Compare frame intervals and
   measured current under matching conditions. See [application examples](README.md#upstream-references).
4. **Choose the output.** Try “Give me only the test firmware” or “Prepare an
   offline Ideas ZIP and list unresolved credits.” Follow [delivery options](ideas-release.md#choose-the-deliverable).
   A local artifact request stops before an upload.
5. **Publish or maintain.** Try “Preview an update to my existing draft and
   preserve all media. Do not upload.” Check [live state and replacement scope](ideas-release.md#choose-the-destination)
   before any authorized transfer. For published items use the owner's editor.
   Verify the resulting status and gallery. A draft is distinct from submission
   and public release.

## Continue later

Keep the project path, revision, design decisions, outstanding changes and evidence
with the project handoff. To resume, ask the agent to inspect that state and verify
[dependency changes](workspace-migration.md) before continuing. Never paste
passwords or tokens into the prompt.
