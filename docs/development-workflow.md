# From an idea to a maintained application

[All guides](README.md)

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

## Editable design brief

Before implementing a new Idea, port, full rebuild or UI redesign, propose a concise **editable design
brief** so the user can modify any item before coding starts:

- **UI language** — Apply the [existing Idea scope](localization.md#existing-idea-scope). For a port, full rebuild or UI redesign, retain all original UI languages and add Simplified Chinese and English by default. Small edits and release-only work leave the language set unchanged. Add French, Spanish or other requested languages alongside them unless the user specifies a different set. Include the mockup language, app languages, default, fallback, state retention, publication text and media languages in the brief. For third-language audiences, propose English listing text and the actual UI language for captures. Save the confirmed `mosaico-locales.json` as described in the [language plan](localization.md#project-language-plan).
- **Settings entry** — Use the [entry guide](vibe-settings.md#settings-entry-for-the-design-brief).
  Record the app type, existing route to keep, how to open Settings, where to
  change language and what Back restores. Show the control or gesture cue in
  the mockup. If there are no editable options, say why no entry is needed.
  Confirm this with the design, without another approval round.
- **Visuals and `480×480` `R60` safe area:** primary screen layout keeping text, scores and full touch hit boxes clear of the 60 px rounded panel corners while using the middle edge spans.
- **Controls, shared Vibe settings and return path:** touch/button mapping, [settings screen checklist](vibe-settings.md#settings-screen-checklist), supported device settings (Wi-Fi, language, volume, brightness, timeout, haptics), explicit device-wide edits and the in-app or hardware return path to Vibe Mode.
- **User configuration & first-time flow (required whenever the app uses user-supplied data or credentials):** distinguish **end users** (downloaded from Ideas, no PC or coding skills—never put `recover`, `iris system-update`, `idf.py`, Python or JSON edits in end-user steps), **application developers** and **device maintainers**. Include a concise table before coding:

| Setting | Where the end user configures it | When unconfigured | After add / replace / clear |
| --- | --- | --- | --- |
| Wi-Fi | Vibe Mode or a supported device Wi-Fi editor | Offline mode | Verify connection before saving |
| City / ordinary preference | App settings (or agreed shared field) | Default value | Immediate refresh |
| API key / token / invite code | App-specific phone setup or supported enrollment flow | Demo or guided state | Hot reload & invalidate old sessions |
| Server URL | App configuration page | Guided setup | Apply after verification |

- **Offline and hardware fallback:** usable first-launch demo data or clear guidance when Wi-Fi, external API keys, NAND media or optional expansion modules are absent.

Show the phone and device steps side by side, including the setup entry, confirmation, disconnection, final result and retry. Label any proposed service that still needs implementation.

### Design confirmation vs blank scaffolding

Creating a blank scaffold (`project init` / `game create`) generates a starter project and is allowed
for an explicit creation request or isolated creation test. Use `--dry-run`
for environment checks alone. Implementing actual screens, gameplay or
setup flows still waits for design confirmation (visuals, interaction and the
user configuration table above). Even when builds or hardware are unavailable,
the design stage should still deliver the mockup/brief, configuration table and
end-user first-use walkthrough.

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
