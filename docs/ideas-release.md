# Deliver an Idea

[简体中文](ideas-release_CN.md) · [CLI commands](mosaico-cli.md#ideas-file-releases)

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

1. Record the app revision, workspace pins and test evidence. A functional review
   covers behavior. Packaging consumes an existing build and leaves app code alone.
2. Start with the [author configuration](templates/mosaico-ideas.json) and adapt the
   [English](templates/README.en.template.md), [Chinese](templates/README_CN.template.md)
   and [website](templates/website-README.template.md) templates. Replace example
   paths, categories, version and license claims. Verify asset rights before upload.
3. Build the normal application's system-update bundle. Check its version,
   partition layout and resources. Keep device credentials and maintenance firmware out.
4. Package and validate offline from the Vibe root. For an existing ZIP run only
   validation. Record firmware and ZIP hashes. Stop here for packaging alone.
   The template omits the category. For upload, set `project.category_id` to an
   enabled site category before packaging.

```sh
python mosaico.py project package --project projects/my_app --output dist/release.zip
python mosaico.py project validate dist/release.zip --json
```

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
Follow the standardized sections in [templates/website-README.template.md](templates/website-README.template.md)
(Vibe Mode dev/tested version, peripherals/hardware, required configuration, return path,
credits and source availability). Source sharing never requires GitHub login: link any
public Git host via `project.external_links` (`github` / `oshwhub` / `makerworld` / `other`),
attach a clean source ZIP (`≤ 20 MiB`) under `website.attachments`, or explicitly mark the
listing as firmware-only. Never assume an open-source license. Keep evidence private and
confirm redistribution of embedded assets before upload.

Keep 480×480 captures intact. Hard validator limits and recommended media specs
(including `16:9` covers `≤ 2 MiB`, `64×64` RGBA PNG icons `≤ 64 KiB`, and single-language
Chinese/English `16:9` demo MP4s in the web gallery after the static cover) live in the
[publication checklist](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)
and [demo video guide](../.agents/skills/mosaico-ideas-release/references/demo-video-guide.md).
Review screenshots and metadata for private data, verify playback in the saved draft,
and for smaller updates reuse accurate material.
