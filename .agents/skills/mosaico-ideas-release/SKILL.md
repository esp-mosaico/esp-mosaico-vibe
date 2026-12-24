---
name: mosaico-ideas-release
description: >
  Prepare an Ideas listing, assemble or validate a release ZIP and manage authorized
  drafts and updates (首次发布、打包上架、上传草稿、更新已发布应用). Excludes building a test firmware alone,
  flashing a device and translating in-app UI.
---

# Release an ESP-Mosaico IDEA

For a separately installed copy, resolve workspace documents from the selected
Vibe root (`ESP_MOSAICO_VIBE`). See `docs/standalone-app.md` there for external
projects. Paths under `references/`, `scripts/` or `assets/` belong to this skill.

Package an existing project without modifying application code, inserting language pages or changing dependencies. For optional standalone delivery records see [automation](references/automation.md).

Identify the target project, the exact build to release, and the requested stopping point. Treat offline packaging, saving a draft, submitting for review, and public availability as distinct outcomes. The project build and any device writes follow that project's own instructions and the user's authorization.

## Choose the release path

| Request | Path |
| --- | --- |
| Prepare or validate a release | Inspect the firmware and build a locally validated archive. |
| Create an IDEA or replace an unsubmitted draft | Use the supported Agent API CLI with the confirmed target and release archive. |
| Update a published IDEA | Use the existing project's **Edit** page with its owner or an authorized editor. Update the requested fields and verify the review state. |

Use the ID from the existing project page or an authenticated listing. The project's public ID and the device's six-digit IDEA code serve different purposes. Reuse the existing listing for an update.

## Lock once and verify locally

Use the existing Vibe workspace with initialized Utils and BSP. Set VIBE to its absolute path. Run `python scripts/refresh_references.py --workspace "$VIBE" --lock-file "$LOCK"` from this directory before building. Keep the task lock outside the app repository. Resume with the existing lock. This records local versions only.

After building and before packaging run `python "$TOOL" check-vibe --project "$PROJECT" --workspace "$VIBE" --idf-path "$IDF_PATH" --lock-file "$LOCK"` locally with the release tool. It supports workspace projects (`projects/<name>`), standalone repositories with embedded `submodule/esp-mosaico-{utils,bsp}`, and standalone repositories consuming an external locked Vibe workspace (such as Hello Mosaico via `ESP_MOSAICO_VIBE` / `--workspace` and optional `--utils-root` / `--bsp-root` or `MOSAICO_UTILS_ROOT` / `MOSAICO_BSP_ROOT`). For Raylib use PyYAML and pass `--engine-root` pointing to the actual engine cache. Stop on missing evidence, incomplete IDF checkout, or drift and restore the locked inputs. Never fetch, relock or rebuild because upstream moved. Use `audit-repo` without external URL checks for offline delivery.

## Verify the firmware

- For a release on the locked `esp-mosaico-vibe`, use the freshly rebuilt `.irisfw` (or the already tested `.irisfw` when the user explicitly requests a frozen build). Record its SHA-256, version, and compiled partition-table hash.
- Run `inspect-fw` from [ideas_release_tool.py](scripts/ideas_release_tool.py) (pass `--workspace "$VIBE"` when running outside the workspace). It delegates authoritative validation to the official `mosaico_cli.ideas_firmware.validate_firmware` checker and also checks for unsigned ESP32-S31 targets and unbundled built data images. Compare the compiled layout with the tested or supported layout when compatibility matters. Runtime-initialized data partitions may have no image.
- Use an Agent API-compatible `mosaico.py` for platform packaging. Keep the project's pinned build dependencies. Pass the Vibe checkout as `--workspace` for a standalone application. Pass `--cli` if the compatible utilities checkout is separate.
- Use `package` to generate and validate a ZIP with a versioned firmware entry such as `firmware/my-idea-v1.2.3.irisfw` (or keep an already validated official `mosaico.py project package` ZIP with `firmware/app.irisfw` — `upload` accepts any officially validated ZIP without forcing a repackage). Use `--expect-sha256` for an already tested build. The helper verifies that the packaged firmware matches the inspected bytes.

## Review the release material

Use the [publication checklist](references/docs-and-assets-checklist.md) for
attribution, rights, privacy, media, source publication and draft verification.
Run `audit-repo` when sources are available. Keep public repository conventions
separate from the platform ZIP contract. Use `--check-urls` only for authorized
online checks. A Chinese-only application and bilingual device presentations
are separate concerns. Never change the application just to satisfy a listing.

Report missing or questionable permissions by file. Ask about unresolved issues
before sending anything. With only a ZIP, inspect the actual website and media
and obtain confirmation for embedded assets that cannot be inspected. Never
infer clearance from technical validation. Keep a local-only request offline.

## Transfer and verify

- Start with `upload --preview` using the intended ZIP and target. This only
  validates locally. Read the report to the user before sending files. Resolve
  issues from both the source audit and ZIP preview. A path match or ZIP hash
  is not evidence of permission. Never supply a review acknowledgment automatically.
- Use `--release-kind new` for first listings, `major` for substantial changes
  and `patch` for small updates. Reuse current media and prior decisions if valid.
  Offer a [video](references/demo-video-guide.md) only when appropriate.

- Confirm the destination, authorization and authenticated user ID before any cloud write.
  Stop on account mismatch. Obtain authorization before logging out or changing accounts.
  Keep credentials and session data out of artifacts and source control.
- The Agent API creates or replaces a draft. Use the owner's web editor for a published listing. Use the browser capability available in the current host or hand off the page when needed. Follow the host's approval requirements and obtain any required consent before submission.
- Verify the result in the editor after saving or submitting. Report drafts and pending reviews as such. Verify the public link and the device download manifest after release approval before reporting the update as live.

Use the [release workflow](references/release-workflow.md) for CLI examples, published edits, and verification. Read the [troubleshooting notes](references/lessons-learned.md) for observed toolchain and platform issues. The [installation guide](references/install.md) covers all four supported hosts.
