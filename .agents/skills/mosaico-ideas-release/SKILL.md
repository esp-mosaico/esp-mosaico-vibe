---
name: mosaico-ideas-release
description: >
  Prepare bilingual project READMEs with localized screenshots (项目展示文档、双语配图),
  design or check website covers (IDEA 封面、首图遮挡、分类标签), prepare listing
  materials, validate an Ideas ZIP or manage authorized drafts and
  updates (发布配置说明、首次发布、打包上架、上传草稿、更新已发布应用). Excludes test firmware alone, hardware installation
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

## Default application release workflow

Run one offline command through the selected Vibe root for a project release:

```sh
python mosaico.py project release-check --project projects/my_app --output dist --json
```

Use the actual app path and release Python. For a frozen build add
`--expect-sha256` with its known hash. Use `--update PUBLIC_ID` only for an
identified unsubmitted draft. No account login, upload or submission is part
of this command. Do not manually chain the individual stages for this flow.

**Read the top-level `checklist` on every run, including exit 2.** Show it in
the requester's language. Ask the unresolved choices together before finalizing
a first release, even when the current ZIP has no technical blockers. On
updates reuse explicit answers and show what was retained. Never treat a
generated firmware-only statement, absent attachment or missing gallery video
as an author decision. For local-only work return the preview and unresolved
choices without requesting transfer. See [author decisions](references/release-workflow.md#author-decisions).

1. On a new project the command creates missing starter files and stops.
   Read the project language plan first. Without a plan, `--language en` selects English and `--language es` also uses the English template. **Read the generated
   website/README.md before writing.** Keep its headings, table headers and
   required row labels exactly. Preserve existing files and user choices.
   If planning without command access read the actual language template in
   Utils `mosaico-tools/skills/mosaico-ideas-upload/assets/listing.en.md`
   or `listing.zh-CN.md`. Never translate field labels from memory.
2. Complete the requested content. Use exact app version, actual runtime
   languages, return steps, credits, private information handling, both
   launcher presentations, fonts, icons, notes, a 16:9 cover and two distinct
   480×480 app captures. Do not substitute promotional art for screenshots.
3. Read report.json even on nonzero exit. For editable issues fix the stated
   cause in author inputs and **rerun the same release-check** until resolved
   or blocked. Preserve firmware hash, target and user constraints. Never
   patch ZIPs or generated HTML. Stop on repeated identical findings without
   new evidence. Ask for missing inputs such as a real category or permission.
   Never fabricate evidence or remove a requirement to obtain a pass.
4. Inspect the final detail.html at desktop and phone sizes and check card
   crops. Return the matching report, ZIP, HTML, hashes, blockers, review
   notices and unverified device evidence. A category blocker may coexist
   with a valid local ZIP. A check never authorizes transfer.

For an existing immutable ZIP, skip authoring and use project validate,
project listing-preview and upload --preview without rebuilding it.

## Choose the stopping point

For a cover-only request, inspect the artwork or prepare a candidate within
scope. Apply the [card layout check](references/docs-and-assets-checklist.md#website-card-preview)
before finalizing. Keep the title, logo and subject clear of site badges.
No build, account, package or upload is needed for a composition check.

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

- For battery-powered Ideas report protection as verified, missing or
  unverified for this build. Check the 20% warning, 5% shutdown after writes
  drain, charging cancellation and invalid readings. Flag missing protection
  before recommending release. A firmware-only handoff may lack runtime
  evidence. Separate host tests from physical cutoff and keep packaging local
  when that is the requested stopping point.
- With source, inspect `audit-repo` → `battery_protection` and follow the
  recorded call sites. `guard_calls_found` only identifies candidate wiring.
  Trace reachable startup, input blocking and critical writes. Check any
  equivalent implementation manually. Record missing sources and runtime
  tests as unverified. Never treat a clean ZIP as battery acceptance.
- For a release on the locked `esp-mosaico-vibe`, use the freshly rebuilt `.irisfw` (or the already tested `.irisfw` when the user explicitly requests a frozen build). Record its SHA-256, version, and compiled partition-table hash.
- Run `inspect-fw` from [ideas_release_tool.py](scripts/ideas_release_tool.py) (pass `--workspace "$VIBE"` when running outside the workspace). It delegates authoritative validation to the official `mosaico_cli.ideas_firmware.validate_firmware` checker and also checks for unsigned ESP32-S31 targets and unbundled built data images. Compare the compiled layout with the tested or supported layout when compatibility matters. Runtime-initialized data partitions may have no image.
- Use an Agent API-compatible `mosaico.py` for platform packaging. Keep the project's pinned build dependencies. Pass the Vibe checkout as `--workspace` for a standalone application. Pass `--cli` if the compatible utilities checkout is separate.
- Use `package` to generate and validate a ZIP with a versioned firmware entry such as `firmware/my-idea-v1.2.3.irisfw` (or keep an already validated official `mosaico.py project package` ZIP with `firmware/app.irisfw` — `upload` accepts any officially validated ZIP without forcing a repackage). Use `--expect-sha256` for an already tested build. The helper verifies that the packaged firmware matches the inspected bytes.

## Review the release material

Use the [publication checklist](references/docs-and-assets-checklist.md) for
attribution, rights, privacy, standardized listing sections, media size/dimension
rules, source publication and draft verification. Run `audit-repo` when sources
are available. Inspect the first cover at desktop and phone sizes with
[the offline card preview](references/cover-preview.html) or equivalent.
Report visible obstructions or mark the visual check unverified. Every public
listing should clearly declare:

1. **Title, What's New, compatibility & component stack** (concise version-free `project.title` `≤ 30` chars, plain-text `project.summary`, update notes, board count, Vibe Mode dev/tested version and any `minimum_recovery_version`, UI/game engine and key BSP/ecosystem components, and actual in-app UI language).
2. **Peripherals & hardware** (onboard peripherals, required/optional expansion modules with slot, external accessories, and graceful fallback or demo mode when absent).
3. **Required configuration, data/privacy & return path** (network/offline fallback, reused Vibe Mode settings, external services/API keys/costs, local vs. cloud data handling and non-medical disclaimers where applicable, USB-OTG takeover exit, and verified return path to Vibe Mode).
4. **App-in-use screenshots & bilingual demo video** (exact ZIP/image size and pixel limits, at least two **unique** `480×480` app-in-use captures audited across both `website.covers` and `website.resources` with SHA-256 deduplication and optional `r60-preview` corner verification, honest labeling of **device captures** vs **native simulator captures**, and version-aligned single-language 16:9 demo MP4s uploaded via the web gallery without leaking internal uploader instructions into player-facing `website/README.md`).
5. **Consumer-verified source sharing without requiring GitHub login** (offer all 4 equal paths: any public Git host link via `project.external_links`, a clean `≤ 20 MiB` source archive in `website.attachments`, repository preparation for the user's chosen host, or an explicit firmware-only declaration — never force GitHub or create accounts). When attaching a source archive, choose either **`complete_project`** (includes `website/` assets and a self-consistent `mosaico-ideas.json` without self-referencing `website.attachments`) or **`source_only`** (explicitly omits `mosaico-ideas.json` and `website/` references, with complete build instructions), and run isolated-extraction verification so a downloader can view README images, follow verified `mosaico.py` / `idf.py` commands, and place the unpacked directory at the expected workspace path.

Keep automated keyword warnings as reminders, and semantically verify each
declared fact (network/offline fallback, peripherals, privacy, return path,
real-device vs simulator evidence) against the actual project code before
reporting readiness. Always report the four `deliverable_status` dimensions
separately (`release_zip_valid`, `source_archive_verified`,
`reproducible_source_commit`, `device_tested_firmware`) instead of collapsing
everything into a single `ok: true`.

Keep public repository conventions separate from the platform ZIP contract.
Use `--check-urls` only for authorized online checks. Check the existing UI
languages against actual in-app evidence. Report missing or unverified modes
before claiming readiness. A release version never triggers a UI rewrite.
Honor an explicitly narrower scope. Bilingual device presentations remain
required independently. Never change an app during a release-only request.

Report missing or questionable permissions by file. Ask about unresolved issues
before sending anything. With only a ZIP, inspect the actual website and media
and obtain confirmation for embedded assets that cannot be inspected. Never
infer clearance from technical validation. Keep a local-only request offline.

## Transfer and verify

- Present the source, demo, screenshot, rights/privacy, final preview and
  destination rows together. Resolve outstanding choices and actions. Review
  concrete findings and show the final HTML and ZIP digest. Do not ask again
  for an answer already valid for this exact scope. Never carry forward
  transfer consent to a different file, account or target.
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
  Text checks flag likely API keys, bearer tokens and private keys. Manually
  review binaries, oversized attachments, screenshots, video and pairing codes.
  Never include matched values in reports. Revoke leaked credentials separately.
- The Agent API creates or replaces a draft. Use the owner's web editor for a published listing. Use the browser capability available in the current host or hand off the page when needed. Follow the host's approval requirements and obtain any required consent before submission.
- Verify the result in the editor after saving or submitting. Report drafts and pending reviews as such. Verify the public link and the device download manifest after release approval before reporting the update as live.

Use the [release workflow](references/release-workflow.md) for CLI examples, published edits, and verification. Read the [troubleshooting notes](references/lessons-learned.md) for observed toolchain and platform issues. The [installation guide](references/install.md) covers all four supported hosts.

## Verify the return instructions

For the current Mosaico bootloader, start powered off, hold Power to turn
on and release when Vibe Mode appears. Holding AI while powering on is an
alternative. Check the installed bootloader or a verified in-app exit before
claiming device verification. An app update alone does not establish the
installed bootloader version. Boot selects ROM download mode.

## Project README pair

For a project documentation or source handoff, prepare English `README.md`
and Simplified Chinese `README_CN.md` with reciprocal links and matching
instructions. Embed English screenshots in the former and Chinese screenshots
in the latter. Use the same real home and action states under `preview/en/`
and `preview/zh-CN/`. Follow `docs/ideas-release.md#project-readme-screenshots`.
Run `python mosaico.py project readme-check --project PATH --json` when
available, inspect both pages and include the files in the source archive.
If a language is absent, caption a complete set from the real default locale.
Never require two website READMEs or alter the app for a documentation task.

## Carry the design through release

Read `mosaico-locales.json` and `locale-evidence.json` if present. A release-only
task never adds app languages or changes startup and fallback preferences.
Do not retrofit a language plan onto a legacy app to publish it. Keep both
launcher presentations even for a single-language application.
Use one language for title (except brand names), summary, all eight standard
sections, captions and changelog. Use `publication_locale` (zh-CN or en).
For other audiences use English copy by default. Do not append a duplicate
translation. Preserve existing content on updates and flag conflicts.

Use `media_locale` independently for artwork, authentic UI captures and
single-language video. Prefer minimal cover text. For example, an English
listing can show Spanish UI with English captions identifying Spanish.
Record actual per-file languages in `media_locales`. Explain any limited
UI support. Never simulate translation by replacing text in screenshots.
Never present unverified languages as tested. Refresh stale captions and
credits after recapture. Disclose system overlays with narrower coverage.
Keep the project root README in English, including language names (write
"Simplified Chinese" there). Keep localized listing copy in website/README.md.
Distinguish sim_bridge results from check_app tests and report exit errors.
Run `project locale-check` for planned apps, then `project release-check`.
Keep device/zh-CN and device/en only. Never upload the local plan or evidence as manifest fields.
Review mismatches and check the final ZIP preview. Do not change an existing
app's languages during a release-only task.
