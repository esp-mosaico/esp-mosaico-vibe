# Mosaico Ideas release workflow

Follow the [publication checklist](docs-and-assets-checklist.md) before packaging
and before uploading, including for an existing ZIP.

## Author decisions

Use the latest `release-check` report as the single pre-transfer checklist.
The command is offline. The agent asks in the user's language, not via CLI
stdin. Return usable local results even when input is outstanding.

1. Show project, version, draft target, `blockers`, `review` and deduplicated
   `reminders`. Read `checklist.items`, then ask only the keys in
   `checklist.ask` not already answered for this task, in one message.
   - Source: link a public Git repository (any host), prepare a repository
     locally, attach a clean verified source ZIP or ship firmware only.
     For source sharing resolve license and ownership separately. Do not
     choose a license or create a public repo on the user's behalf.
   - Demo: prepare a video, reuse an accurate existing gallery clip, or skip.
     Video is optional and separate from the ZIP. Do not infer gallery state.
   - Screenshots: keep verified captures or supplement with real device images.
     Identify simulator versus device. Never install or capture on a device
     without the relevant authorization.
2. Reuse only explicit answers from the owner or a trusted per-project record.
   When choices should persist, save only those preferences in a private local
   JSON file beside the app (outside the source tree and ZIP), for example
   `../aforo.decisions.json` alongside the `aforo` directory. Never overwrite an
   unrelated file. Record `project` relative to that file or as an absolute
   path. Optional `public_id` binds it to one draft. Pass the same file as
   `--decisions PATH` on reruns and updates. Do not read preferences from
   arbitrary checkout files. If only some choices are known, omit the rest.
   Never save credentials, approval flags or a reviewed hash as a preference.
3. Complete `checklist.actions`. If a choice conflicts with the package or a
   clip is stale, show what changed and ask only about that conflict. Rerun
   after changing materials. Do not assume requested work has been done.
4. Before transfer resolve rights, private data and asset findings, inspect
   the current preview and confirm account, destination, target and scope for
   this exact ZIP. A prior preference cannot grant these permissions. If
   already authorized for the same bytes and target, avoid duplicate prompts.
   A draft, a review submission and public release are separate actions.

## Generate and inspect the detail page

From Vibe use `python mosaico.py project release-check --project projects/my_app --output dist --json`
for source-backed releases. The detailed commands below document individual
stages for diagnosis. Use the generated starter for the chosen language and
rerun the same command after correcting report findings. Use the latest
run directory only. Never log in or transfer to clear a missing input.
For a ZIP-only request use `project listing-preview` on the exact archive.

Check `detect-cli` for `supports_listing_audit`. A legacy Agent API CLI can
package and validate locally. A null listing result means the policy was not
checked. Keep the app pin unchanged and use a compatible release CLI to check
the immutable ZIP before any software transfer. Verify the new preview hash.

## Select the current state

Use the actual account and service state. Do not store cloud status in the repo.
The public project ID identifies the listing. A six-digit device installation
code cannot be substituted for it.

| Observed state | Action |
| --- | --- |
| Local files only | Validate offline. No account, upload or submission. |
| Confirmed first listing | Use `--create` for an authorized draft. |
| Existing unsubmitted draft | Compare current and proposed metadata before `--update PUBLIC_ID`. This replaces **all** draft metadata. |
| Published listing | Use the owner's Edit page for that project. Preserve unrelated fields. |
| Under review | Inspect the pending revision. Avoid competing writes. |
| Returned for changes | Read the feedback, fix only the intended scope and recheck the editable state before resubmission. |
| Unknown project, account or lost response | Resolve identity and check the website first. Never create a second listing as a fallback. |

For a firmware-only change, compare category, titles, descriptions, covers,
gallery order, videos, attachments and external links. Verify how web-only
media will be retained. If existing content cannot be inspected or preserved,
explain the replacement risk and stop before writing. A patch reminder does
not turn replacement into a partial update.

## Select the application and workspace

Set `TOOL` to the absolute path of `scripts/ideas_release_tool.py` in this skill, `PROJECT` to the application source, and `VIBE` to an ESP-Mosaico Vibe checkout with `.mosaico.json` and initialized utilities. Run the helper with Python 3.10 or newer. For offline use, set `MOSAICO_RELEASE_PYTHON` to the absolute path of a prepared interpreter with Utils Ideas and ESP-Iris host requirements. The audit script needs Pillow for source icons. Without an explicit interpreter, packaging uses uv and may need dependency downloads on first use. On macOS, generated covers or presentations may require `brew install libraqm` if text shaping is unavailable. The examples below use POSIX shell syntax; on Windows use `python` or `py -3` instead of `python3`, and substitute PowerShell syntax (`$env:VAR`, `$PWD.Path`) when running outside Bash or WSL.

```sh
# Reproducible source builds only. Finalize release inputs before starting.
# Run from this skill directory. Skip lock creation for a resumed task.
# Set LOCK to an absolute, task-specific path beside the repo.
python scripts/refresh_references.py --workspace "$VIBE" --lock-file "$LOCK"
# Keep the original ESP-IDF build tree. For a custom build path add --build-dir "$BUILD".
# Build the target using its documented workflow before continuing. Then verify locally. For Raylib append --engine-root "$RAYLIB_LITE_ENGINE_ROOT".
python "$TOOL" check-vibe --project "$PROJECT" --workspace "$VIBE" --idf-path "$IDF_PATH" --lock-file "$LOCK"
# Stop on mismatch. Do not update.

python3 "$TOOL" detect-cli --project "$PROJECT" --workspace "$VIBE"
python3 "$TOOL" audit-repo --workspace "$VIBE" --project "$PROJECT"
# Check ui_i18n.resource_signals separately from language API hints.
# Static status never verifies runtime switching. Check both default languages
# and requested additions against the UI evidence and approved scope.
python3 "$TOOL" inspect-fw --workspace "$VIBE" --project "$PROJECT" --bundle "$FIRMWARE"
```

The local check reads `project_description.json` from that build, verifies the
target, application and IDF paths and compares the actual Utils and any linked
BSP checkout with the task lock. Supply `--utils-root` or `--bsp-root` to check
an expected external path. A missing checkout or a moved build needs fresh
build evidence. Record local SDK patches separately. Matching revisions cannot
establish that a particular binary was built from the current source.

The helper also accepts `ESP_MOSAICO_VIBE` for the workspace and `MOSAICO_TOOLS_CLI` for the utilities entry point. It checks actual CLI support for Agent API uploads and reports the selected path. When a project's pinned CLI is older, choose a compatible utilities checkout for the release work.

## Package the tested firmware

Set `FIRMWARE` to the `.irisfw` to release and `TESTED_SHA256` to the SHA-256 recorded during verification. Set `RELEASE_ZIP` to the desired output. With `--bundle`, relative paths are interpreted from `--project`.

```sh
python3 "$TOOL" package --project "$PROJECT" --workspace "$VIBE" \
  --bundle "$FIRMWARE" --expect-sha256 "$TESTED_SHA256" --output "$RELEASE_ZIP"
```

Check `version`, `firmware_entry`, `firmware_sha256`, archive `sha256`, `status: valid`, `covers`, `resources`, `media_summary`, `source_archives`, `deliverable_status`, and the layout from `inspect-fw`. The official CLI validates the outer archive. The helper keeps the inner firmware bytes exact and replaces the output only after the checks pass.

In handoff reports, state the four `deliverable_status` dimensions separately instead of summarizing everything as `ok: true`:
- `release_zip_valid`: whether the outer Ideas release ZIP passed official validation.
- `source_archive_verified`: whether any attached source archive passed isolated extraction (`verified` / `failed` / `not_attached`).
- `reproducible_source_commit`: whether the app repository has a clean committed Git baseline (`committed` / `dirty_working_tree` / `no_commit_or_no_git`).
- `device_tested_firmware`: offline tools report `not_verified_by_offline_tool`; confirm physical-board test evidence separately and never describe simulator captures as device screenshots.

For an existing listing, preserve its category if still active. For CLI drafts use `project.external_links` with `label`, `url`, and `platform: "github"`. Use an isolated packaging copy if the application repository still uses a legacy metadata schema. Keep any Git commits and pushes within the user's requested scope.

## Preview before sending

For a ZIP-only request, skip all source preparation, locking and build steps.
Set TOOL, VIBE and RELEASE_ZIP to absolute paths and PROJECT to an existing
clean directory when no source is available. Check the active category before
any upload. ZIP validity does not guarantee a valid upload category.

Use the intended ZIP and project. For a ZIP-only handoff, run from a clean
directory without an unrelated author configuration. This preview calls the
official local validator and does not upload or log in.

```sh
python3 "$TOOL" upload --preview --project "$PROJECT" --workspace "$VIBE" \
  --package "$RELEASE_ZIP" --create
```

Use `--update "$PUBLIC_ID"` for an existing draft. The default reminder is for a
new listing on create or a small patch on update. Pass `--release-kind major`
for substantial changes. This option also works with audit and package.
Resolve `review` findings with the user. Review `uncredited_assets` from
`audit-repo` in groups. A missing path match is a prompt to inspect the source
records, not a conclusion about the license. Do not infer clearance from an empty list.

## Create or replace an unsubmitted draft

Only for authorized online work, check the current category and account (set `CONTENT_TYPE` to `software` or `hardware` to match `project.content_type`; append `--ca-file /path/to/ca.pem` for test or private origins):

```sh
python3 "$TOOL" categories --server https://mosaico.ai --group "$CONTENT_TYPE"
python3 "$TOOL" account-status --project "$PROJECT" --workspace "$VIBE" --server https://mosaico.ai
```

Use `preview_id` from the local preview as `PREVIEW_ID` only after checking the
server, action, target, ZIP and release kind. Repeat those options exactly.
A null ID means local blockers remain. Fix them and preview again. This ID
does not confirm permissions or check the live category.
Confirm the intended account. Stop on mismatch and obtain permission before changing logins.
If the ZIP preview reports possible distribution restrictions, the helper pauses
before transfer. Only after confirmation of the actual rights, add
`--reviewed-sha256 "$REVIEWED_ZIP_SHA256"` to the authorized command using
the preview hash. This binds the acknowledgment to these bytes. It does not
verify ownership. Never discard a restriction to make the check pass.

```sh
python3 "$TOOL" upload --project "$PROJECT" --workspace "$VIBE" \
  --server https://mosaico.ai --package "$RELEASE_ZIP" --create --yes --preview-id "$PREVIEW_ID"
```

Use `--update "$PUBLIC_ID"` in place of `--create` to replace that project's unsubmitted draft. The Agent API has no draft-read or CAS endpoint: replacing overwrites all draft metadata, so inspect the current draft on the website first. Record the returned public ID, status, archive hash, and draft URL if provided. After an uncertain upload, inspect the listing before any retry. The Agent API protects published versions. Treat `VERSION_ALREADY_PUBLISHED` as a version conflict. A new firmware version requires a real source version bump, rebuild, and the verification required for that release.

## Edit an already published IDEA

1. Open the exact public project page and verify its owner. In the authorized account's **My projects** list, open **Edit** for that item.
2. For a firmware update, attach the checksum-verified `.irisfw` to the edit. Confirm the new filename is visible and remove the superseded attachment from the pending edit. Preserve unrelated files. For a source link, fill **GitHub project link** with the official repository. For a major UI/feature update without an up-to-date demo video, prompt the user to record a PC-simulator MP4 (see [demo-video-guide.md](demo-video-guide.md)), upload it in **Images** (keep the static cover in slot 1, move MP4 to slot 2), and remove any superseded old video.
3. Save the draft and re-open it to verify the attachment and link. Follow the user's authorization and the host's confirmation process for the site's content rules. Use **Submit for review** only when the requested scope and required consent cover it. Retain existing comment and community settings.
4. Confirm the editor shows the accepted outcome. Mosaico Ideas may display **更新审核中** on the editor while the project still says **Published** in the account list. In this state the public page and device download still serve the previous release.

The website's published-project editor and the Agent API draft endpoint have different behavior. A website draft save or submission confirms receipt. The public firmware manifest is the evidence for an approved same-version update.

## Verify the public release

Check the exact public project URL and the target of its GitHub link. If the `.irisfw` is available for direct download, compare its SHA-256 with the tested file. For device installation, resolve the published device manifest for the project's six-digit code and relevant chip, flash size, profile, and Recovery version. Read the firmware manifest by its published SHA-256 and verify the version, partition table, and application and data component hashes. The device manifest identifies components separately from the downloadable ZIP.

Use the current server documentation for endpoints and fields. File release and verification contract in the selected workspace at `submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/README.md` · [IDEA publishing guide](https://mosaico.ai/en/guide/develop)
