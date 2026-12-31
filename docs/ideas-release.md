# Deliver an Idea

[CLI commands](mosaico-cli.md#ideas-file-releases)

Use the workspace CLI for local package and validation. Optional agent tools
add checks and a draft preview. An existing valid ZIP does not need a second
packaging pass.

## Choose the deliverable

| Request | What to do |
| --- | --- |
| Test firmware | Use the app's `system-update-bundle` target where available. Inspect the `.irisfw`, report the hash and stop. Installation is separate. |
| Existing ZIP | Run `python mosaico.py project validate dist/release.zip --json`. No source rebuild or Git history is needed. |
| First Ideas ZIP | Gather the app's verified description, resources and device presentations. Firmware alone cannot supply these. Follow the flow below. |
| Publish source | Check the actual license, third-party notices, history and reproducibility separately. A ZIP request does not authorize pushing source. |

For a reproducible build, finalize the materials and obtain authorization for
any necessary Git commit first. Record dependency pins outside the app, build,
verify and package. A generated app has no initial commit. A local ZIP can be
validated without claiming clean-source provenance.

## Choose the destination

For an authorized upload check the service account and live project status.
Use an enabled category ID from the target service. Never guess the category.

- Create only for a new listing. For an unsubmitted draft use its public ID,
  distinct from the six-digit device code. **Updating replaces all metadata**
  (no remote draft-read or CAS API exists yet). Compare the current listing,
  covers, links and gallery on the website before replacement.
- For a published app use the owner's Edit page. Preserve unchanged content.
  For a pending update check its status. For returned work read the feedback first.
- If the target is unclear or the upload response was lost, inspect the site
  before retrying. Do not create another project. Preview the draft and obtain
  the requested scope before submission or publication.

## Prepare a new package

Use a Python environment with Utils requirements-ideas.txt and the system
font runtime. From Vibe run:

```sh
python mosaico.py project release-check --project projects/my_app --output dist --json
```

Use a built .irisfw and add `--expect-sha256` for a tested build. The command
does not build firmware, contact the platform or upload. With no author files
it scaffolds the [listing](templates/website-README.template.md), change notes
and [configuration](templates/mosaico-ideas.json) then stops. Add `--language en`
for an English starter. Keep any existing locale and project metadata.
Read the generated files, fill the table rows, supply assets and rerun.

Each invocation creates a fresh subdirectory under the output path. Open
report.json for stage results, warnings and manual review. Missing inputs
or errors return exit 2. Correct the source material before rerunning. Inspect
release.zip and detail.html from the same run. A missing category blocks
upload but still allows local preview. Use `--update PUBLIC_ID` only when
previewing replacement of that specific draft. For existing ZIPs use the
individual read-only checks below without rebuilding.

### Pre-release decisions

Read the top-level `checklist` and `reminders` even if the command exits 0.
The agent asks first-time authors about source distribution, demo video and
device captures in one pass. Reuse explicit decisions on later runs. Ignore
guesses based on generated copy, attachments or the absence of a video.
Use [the author workflow](../.agents/skills/mosaico-ideas-release/references/release-workflow.md#author-decisions).
An optional owner-approved file outside the app can contain this example:

```json
{
  "project": "my_app",
  "source": "firmware-only",
  "video": "skip",
  "screenshots": "keep"
}
```

For `projects/my_app`, store the example alongside that directory as
`projects/my_app.decisions.json` only after the author selects those options.
Pass `--decisions projects/my_app.decisions.json` to release-check. No
choices are saved automatically. A selected action is not proof of completion.
Confirm rights, preview and authorization for the actual destination and
ZIP separately. `ok` reports technical eligibility only. `review_required`
is not permission to upload or submit.

### Individual stages for diagnosis

Only when isolating packaging failures, build a separate diagnostic archive:

```sh
python mosaico.py project package --project projects/my_app --output dist/diagnostic.zip
```

## Full detail page from the final ZIP

For a supplied ZIP, validate it first and render it without repackaging.

```sh
python mosaico.py project validate dist/release.zip --json
python mosaico.py project listing-preview dist/release.zip --output dist/detail.html
```

Open the self-contained HTML offline on desktop and mobile. It uses the final
ZIP only. Verify the ZIP hash, screenshots, captions, app version, hardware,
setup, device presentations, permissions and notices. Use a fresh output path.
For software, correct all listing blockers before draft upload. These include
missing required sections, tables or values, version mismatch, unfilled fields,
missing changelog or icons, a first cover outside 16:9 and fewer than two
distinct 480×480 captures. Format validation, content review and release
authorization remain separate. Videos added through the site are outside the ZIP.

Older Utils can validate the archive format without checking the listing.
If `detect-cli` reports `supports_listing_audit: false`, keep the project pin,
select a compatible release CLI and validate the final ZIP again before upload.

## Preview locally before transfer

Prepare uv or set `MOSAICO_RELEASE_PYTHON` using the [release environment guide](../.agents/skills/mosaico-ideas-release/references/release-workflow.md). Cache dependencies before working offline.

From the Vibe root, substitute the actual project and ZIP paths. Use the exact ZIP. Replace `--create` with `--update PUBLIC_ID` for a draft replacement.

```sh
python3 .agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py upload --preview --workspace . --project projects/my_app --package "$PWD/dist/release.zip" --create
```

Resolve `blockers` and preview again until `preview_id` is available. The ID binds the ZIP, site, target and release kind. Confirm the live category separately.
Show the user the target, hash, rights and media findings. Resolve outstanding
issues and repeat preview if the ZIP or destination changes. With authorization,
follow the [transfer workflow](../.agents/skills/mosaico-ideas-release/references/release-workflow.md)
to confirm the account and destination and send once. Verify the saved draft,
gallery order and video playback. Obtain separate approval for submission and publication.

## Sources of truth

After initializing [pinned Utils](README.md#upstream-references), use the
[author schema](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/mosaico-ideas.schema.json`),
[ZIP manifest schema](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/upload-manifest.schema.json`),
and Utils' minimal CLI upload skill (`submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/`).
The firmware carries its own manifest. Regenerate from inputs when validation fails.

This workspace's `mosaico-ideas-release` skill is the single entry for higher-level
listing conventions (standardized compatibility/Vibe Mode version, peripherals and
required configuration sections, image size/dimension recommendations, single-language
Chinese/English 16:9 demo MP4s, and non-GitHub source sharing). See the
[application skills](../.agents/skills/README.md) for optional independent
repository delivery records. Use an absolute workspace path with external projects.

## Before sending any draft

Use the [publication checklist](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)
even for direct CLI uploads. Replace all `{{…}}` fields and remove unused examples.
Follow the standardized player-facing product card in [templates/website-README.template.md](templates/website-README.template.md)
(concise version-free title, plain-text summary, What's New, board count, Vibe Mode dev/tested
version, UI/game engine and component stack, actual in-app UI language, peripherals and
missing-hardware fallback, reused Vibe settings, configuration and data/privacy notes, verified
return path to Vibe Mode, credits and source availability; keep `idf.py` build commands in
repository `README*.md`). Source sharing never requires GitHub login: link any
public Git host via `project.external_links` (`github` / `oshwhub` / `makerworld` / `other`),
attach a clean source ZIP (`≤ 20 MiB`) under `website.attachments`, or explicitly mark the
listing as firmware-only. Never assume an open-source license. Keep evidence private and
confirm redistribution of embedded assets before upload.

For the first website cover, keep titles, logos and essential subjects away
from the upper-left category label and upper-right controls. Check the 16:10
center crop on desktop and mobile using the [offline card preview](../.agents/skills/mosaico-ideas-release/references/cover-preview.html).
This design guidance does not change device icon or ZIP requirements.

Keep 480×480 captures intact and include real app-in-use UI screenshots alongside the `16:9`
hero cover rather than a single concept poster alone. Hard validator limits and recommended media specs
(including `16:9` covers `≤ 2 MiB`, `64×64` RGBA PNG icons `≤ 64 KiB`, and single-language
Chinese/English `16:9` demo MP4s in the web gallery after the static cover) live in the
[publication checklist](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)
and [demo video guide](../.agents/skills/mosaico-ideas-release/references/demo-video-guide.md).
Review screenshots and metadata for private data, verify playback in the saved draft,
and for smaller updates reuse accurate material.

## Project README screenshots

When preparing a source project for display or handoff, maintain two root
guides with matching facts, version, controls and developer steps. Use
[the English template](templates/README.en.template.md) for `README.md` and
[the Chinese template](templates/README_CN.template.md) for `README_CN.md`.
Keep relative links to each other at the top. Preserve useful existing content.

| Project guide | Home | Main action or another state |
| --- | --- | --- |
| `README.md` | `preview/en/home.png` | `preview/en/action.png` |
| `README_CN.md` | `preview/zh-CN/home.png` | `preview/zh-CN/action.png` |

Capture the same two or more **different states** on the same build using
the real device or native simulator. Reuse verified language evidence.
Use matching state names, e.g. `full.png` instead of `action.png` in both guides.
Include 480×480 images via relative Markdown links with descriptive alt text.
Identify the source and actual UI language in each guide. A logo, cover,
translated duplicate of one screen or a screenshot of a mockup cannot
replace the second state. Never retouch text to fake a translation.
If a locale is unavailable, use the app's real default UI for that entire
guide, explain the fallback and keep the app unchanged. Language-neutral
screens may share pixels after review. Do not expose private QR or key data.

Run `python mosaico.py project readme-check --project projects/my_app --json`
and inspect both rendered guides. This read-only check covers cross-links,
native image paths, sizes, pixel duplication and state names. It cannot prove
the visible language or translation quality. Include both guides and referenced
images in source handoffs, including source-only archives. Verify after
extraction. This check is separate from the single Ideas website README and
does not block legacy firmware-only packaging. Do not rewrite a project for
a cover-only or release-only request.

## Multilingual publication

Publishing an existing Idea preserves its UI languages and preferences, even
for major releases. Do not create a plan for a legacy app solely to publish.
For planned projects use the [approved language plan](localization.md#project-language-plan) and
[acceptance evidence](localization.md#acceptance-evidence).
Use a single source language for summary, listing body, captions and change
notes. Keep the product name when it is a brand. Use `publication_locale`
for text and `media_locale` for captures, cover and single-language video.
Describe the actual UI language in the listing. Avoid text-heavy covers.

Under release/1, use Chinese or English standard sections. A third language
such as `--language es` selects the English template without an extra section.
No plan and no explicit language keeps the Chinese starter. Existing author
files and optional extra sections are preserved. Never rewrite published copy
or app languages automatically. Both launcher presentations remain required.

The CLI sends one ZIP. These tags are local settings, not transport fields.
The preview shell follows the device default. Do not infer a source locale
or translation capability from the launcher, the channel or a translated GET.
Only change this fallback after the server contract is confirmed and tested.
