# Prepare a first release

Establish the requested output before running a build or contacting a service.

| Input or goal | Next step | Stop condition |
| --- | --- | --- |
| Website cover only | Review the [card crop and badges](docs-and-assets-checklist.md#website-card-preview) on desktop and mobile. | Report the affected elements and layout changes. Leave the source untouched unless edits were requested. |
| Local test firmware | Use the project's system-update bundle target or an existing `.irisfw`. Check target, version, layout, resources and hash. | Return the firmware and verification scope. No listing, account or Git release required. |
| Existing ZIP | Use official `project validate`. Keep the original bytes and report version and hash. | No source, IDF, task lock, rebuild or retagging needed for ZIP validation. |
| Firmware only, listing requested | Inspect the supplied bundle. Gather the author's verified listing and bilingual device materials. | A firmware file alone is insufficient for an Ideas ZIP. Do not invent source history or validation evidence. |
| Existing application, first listing | Prepare author inputs below, then follow the selected packaging path. | A local ZIP request stops at offline validation. |
| Public source repository | Separately review ownership, history, reproducibility, notices and source distribution terms. | Do not choose a license, publish source, tag or push without authorization. |

## Prepare the author inputs

1. Resolve the application and workspace. Preserve local changes. Identify the
   version and tested build. Inventory existing files and report what is missing.
2. If asked to prepare materials, draft the standardized listing sections from
   `docs/templates/website-README.template.md` using verified facts: compatibility
   and **Vibe Mode dev/tested version** (plus `minimum_recovery_version` if set),
   **peripherals and hardware** (required/optional modules and fallback), **required
   configuration** (network, external services/API keys/costs, app/hardware settings,
   USB takeover exit), controls, return path and update notes. For packaging only,
   list missing items before modifying the project. Never alter runtime code to fill
   a listing field.
3. Use the workspace `docs/templates/` files only as starting points. Prepare
   `mosaico-ideas.json`, website text and referenced files, plus both device
   presentations. Replace sample names, paths and categories. Use either generated
   or prebuilt resources per locale. Do not confuse listing text with in-app UI.
4. Follow the [publication checklist](docs-and-assets-checklist.md). Reuse accurate
   artwork or prepare candidates from real captures. Resolve unclear rights and
   privacy questions before transfer. Confirm the active category on the intended
   server for upload. Offline, flag missing online checks instead of guessing an ID.
5. Choose a **source-sharing path** without assuming GitHub login:
   `project.external_links` (GitHub / OSHWHUB / MakerWorld / `other` for
   Gitee/GitLab/self-hosted Git), a clean `≤ 20 MiB` source ZIP in
   `website.attachments`, a prepared local repo for the user to host, or an
   explicit firmware-only statement in `website/README.md`.
6. Return the material inventory, proposed changes, open decisions, package path
   and evidence available. Preserve existing metadata on updates.

## Select the verification level

Use the public `mosaico.py project package` and `project validate` commands
in the workspace CLI guide for ordinary local packaging. The optional helper
adds repository audits, version checks, ZIP review and delivery records.

For a reproducible source release, finalize the release inputs first. The
generated project starts without a commit. Obtain authorization before making
any necessary commit. Preserve unrelated work and keep evidence outside the
project. Then record the pinned dependencies, build, run `check-vibe` against
that build, inspect the firmware, package and validate. Never fabricate an
earlier lock for an existing binary. If clean-source evidence is unavailable,
state the gap and distinguish offline package validation from a verified rebuild.
Use [delivery records](automation.md) only for an explicit standalone handoff.
