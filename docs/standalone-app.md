# Develop an application outside the workspace

[Project selection](mosaico-cli.md#select-a-project-and-device)

## Choose the layout

| Situation | Action |
| --- | --- |
| Generated app under `projects/` | Keep it there. Its independent Git history does not make its relative CMake references portable. |
| External app designed to use a Vibe checkout | Keep its own repository. Select a compatible Vibe checkout explicitly. |
| App with pinned Utils and BSP submodules | Initialize its own declared dependencies. Check their revisions against the intended workspace before a release. |
| Moving an entire checkout | Follow [workspace migration](workspace-migration.md), including fresh build paths. |

There is no automatic standalone export. Before moving just one app, preserve
the source, changes, input assets and generators. Inspect CMake, component manifests,
generated paths and the host adapter. Adapt only with permission and verify a clean
build outside the original directory. Setting an environment variable alone cannot
rewrite relative paths. Keep the partition contract and SDK pin.

## Select both roots

Example for an existing external GSP app, after its normal environment setup:

```sh
export ESP_MOSAICO_VIBE=/absolute/path/to/esp-mosaico-vibe
APP=/absolute/path/to/my_app
cd "$ESP_MOSAICO_VIBE"
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python mosaico.py project sim --project "$APP" --interactive
```

Use the [first preview prerequisites](project-init.md#first-native-preview).
The CLI resolves `--project` from the calling directory. From another directory
use `python "$ESP_MOSAICO_VIBE/mosaico.py" --workspace "$ESP_MOSAICO_VIBE"`
(or export `MOSAICO_WORKSPACE="$ESP_MOSAICO_VIBE"`) before the subcommand—note
that `mosaico.py` reads `--workspace` / `MOSAICO_WORKSPACE`, whereas installed
release/review skills also honor `ESP_MOSAICO_VIBE`. The app must implement its
own dependency discovery: when relocating a generated app outside `projects/`,
update **both** its root `CMakeLists.txt` (`MOSAICO_UTILS_ROOT` /
`MOSAICO_BSP_ROOT` / `MOSAICO_ESP_IRIS_ROOT`) **and** `main/idf_component.yml`
(`override_path` entries pointing at `submodule/esp-mosaico-bsp` /
`esp-mosaico-utils`) so CMake and the IDF Component Manager do not resolve to a
non-existent `../../submodule/` directory. Verify actual paths in
`build/project_description.json`, including `idf_path` and `build_component_paths`.
Preserve project-specific patches and report any mismatch. See
[Hello Mosaico](README.md#upstream-references) for an example with additional dependencies.

## Agent support and handoff

Opening the full workspace exposes the [skill catalog](../.agents/skills/README.md).
For an independent application, the default pack includes app settings,
porting, GSP frame profiling, functional review, icons and release. It does not install the
SDK, drivers or all workspace skills. Preview with `bash install_skills.sh --dry-run`
at the Vibe root. Install only when requested and restart the client. Use
`--check` before updating. Back up edited or unrecorded copies before replacement.

List skills with `bash install_skills.sh --list`. For UI and power alone,
run `bash install_skills.sh --skill mosaico-ui --skill mosaico-power`.
Repeat the same selectors and copy mode for checks and updates. These are
user-level installs. Set `ESP_MOSAICO_VIBE` to the selected checkout.

The installer copies each selected skill with its local references. Workspace
guides stay in the checkout. If the source has moved or a guide is missing,
continue design or read-only review with the bundled guidance. Mark unavailable
checks unverified. Resolve the matching checkout before using its tools.

When a skill is unavailable, open the Vibe workspace or use its
[hardware](hardware-integration.md), [preview](project-init.md#first-native-preview)
and [device](mosaico-cli.md) guides. Interpret workspace-relative paths from the
selected Vibe root. For another session, record the app path and revision, pending
changes, dependency roots, approved design, checks, remaining risks and any known
draft public ID. Recheck remote status before writes. Never include credentials.
