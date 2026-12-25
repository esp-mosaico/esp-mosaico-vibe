---
name: mosaico-ideas-release
description: >
  Prepare listing materials, validate an Ideas ZIP or manage authorized drafts and
  updates (首次发布、打包上架、上传草稿、更新已发布应用). Excludes test firmware alone, hardware installation
  and translating the running app.
---

# Release an ESP-Mosaico IDEA

For a separately installed copy, resolve workspace documents from the selected
Vibe root (`ESP_MOSAICO_VIBE`). See `docs/standalone-app.md` there for external
projects. Paths under `references/`, `scripts/` or `assets/` belong to this skill.

Use the Vibe workspace CLI as the package and draft authority. Pinned Utils
(`mosaico-tools/skills/mosaico-ideas-upload`) owns the minimal protocol,
schema, CLI and hard file limits; this skill is the single workspace entry for
listing standards, audits, demo-video guidance, source-sharing guidance and
pre-upload previews. Follow one workflow for each artifact. Reuse a validated
official ZIP without renaming or repackaging. Upstream component examples are
outside this workspace workflow.

## Choose the stopping point

Start with [release preparation](references/release-preparation.md). Identify
the supplied files, target project and requested outcome. Distinguish local
firmware, a validated Ideas ZIP and source publication. For an existing ZIP,
go directly to official validation. For new materials, prepare the missing
listing inputs before locking a source build.

Use the [release workflow](references/release-workflow.md) for commands and
state selection. A request to package **and upload** covers both actions when
the target, account, rights and scope are clear. Always preview before transfer.
Ask only for unresolved decisions. Do not infer installation, submission for
review or publication from draft creation.

## Reproducible builds

For source-backed delivery, finalize the app revision and materials, then
record the local dependency lock outside the project before building. Reuse
existing evidence for a frozen build. Report absent provenance. Do not
recreate the lock just to clear a mismatch. Keep local work offline.

## Verify the firmware

- For a release on the locked `esp-mosaico-vibe`, use the freshly rebuilt `.irisfw` (or the already tested `.irisfw` when the user explicitly requests a frozen build). Record its SHA-256, version, and compiled partition-table hash.
- Run `inspect-fw` from [ideas_release_tool.py](scripts/ideas_release_tool.py) (pass `--workspace "$VIBE"` when running outside the workspace). It delegates authoritative validation to the official `mosaico_cli.ideas_firmware.validate_firmware` checker and also checks for unsigned ESP32-S31 targets and unbundled built data images. Compare the compiled layout with the tested or supported layout when compatibility matters. Runtime-initialized data partitions may have no image.
- Use an Agent API-compatible `mosaico.py` for platform packaging. Keep the project's pinned build dependencies. Pass the Vibe checkout as `--workspace` for a standalone application. Pass `--cli` if the compatible utilities checkout is separate.
- Use `package` to generate and validate a ZIP with a versioned firmware entry such as `firmware/my-idea-v1.2.3.irisfw` (or keep an already validated official `mosaico.py project package` ZIP with `firmware/app.irisfw` — `upload` accepts any officially validated ZIP without forcing a repackage). Use `--expect-sha256` for an already tested build. The helper verifies that the packaged firmware matches the inspected bytes.

## Review the release material

Use the [publication checklist](references/docs-and-assets-checklist.md) for
attribution, rights, privacy, standardized listing sections, media size/dimension
rules, source publication and draft verification. Run `audit-repo` when sources
are available. Every public listing should clearly declare:

1. **Compatibility & Vibe Mode dev/tested version** (including any `minimum_recovery_version`, without hardcoding workspace manifest versions in shared docs).
2. **Peripherals & hardware** (onboard peripherals, required/optional expansion modules, external accessories, and fallback when absent).
3. **Required configuration** (network/offline, external services/API keys/costs, in-app/hardware settings, USB-OTG takeover exit, and verified return path to Vibe Mode).
4. **Image specs & bilingual demo video** (exact ZIP/image size and pixel limits; for new or major releases, recommend single-language 16:9 demo MP4s in Chinese and/or English uploaded via the web gallery, never mixed-caption frames or videos inside the ZIP).
5. **Source sharing without requiring GitHub login** (offer all 4 equal paths: any public Git host link via `project.external_links`, a clean `≤ 20 MiB` source ZIP in `website.attachments`, repository preparation for the user's chosen host, or an explicit firmware-only declaration — never force GitHub or create accounts).

Keep public repository conventions separate from the platform ZIP contract.
Use `--check-urls` only for authorized online checks. A Chinese-only application
and bilingual device presentations are separate concerns. Never change the
application just to satisfy a listing.

Report missing or questionable permissions by file. Ask about unresolved issues
before sending anything. With only a ZIP, inspect the actual website and media
and obtain confirmation for embedded assets that cannot be inspected. Never
infer clearance from technical validation. Keep a local-only request offline.

## Transfer and verify

- Start with `upload --preview` using the intended ZIP and target. This only
  validates locally. Read the report to the user before sending files. Resolve
  issues from both the source audit and ZIP preview. A path match or ZIP hash
  is not evidence of permission. Never supply a review acknowledgment automatically.
- Resolve `blockers` before transfer. Pass the matching `--preview-id` with `--yes` only after authorization. Use `--release-kind new` for first listings, `major` for substantial changes
  and `patch` for small updates. Reuse current media and prior decisions if valid.
  Offer a [video](references/demo-video-guide.md) only when appropriate.

- Confirm the destination, authorization and authenticated user ID before any cloud write.
  Stop on account mismatch. Obtain authorization before logging out or changing accounts.
  Keep credentials and session data out of artifacts and source control.
- The Agent API creates or replaces a draft. Use the owner's web editor for a published listing. Use the browser capability available in the current host or hand off the page when needed. Follow the host's approval requirements and obtain any required consent before submission.
- Verify the result in the editor after saving or submitting. Report drafts and pending reviews as such. Verify the public link and the device download manifest after release approval before reporting the update as live.

Use the [release workflow](references/release-workflow.md) for CLI examples, published edits, and verification. Read the [troubleshooting notes](references/lessons-learned.md) for observed toolchain and platform issues. The [installation guide](references/install.md) covers all four supported hosts.
