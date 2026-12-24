# Deliver an Idea

[简体中文](ideas-release_CN.md) · [CLI commands](mosaico-cli.md#ideas-file-releases)

1. Record the app revision, workspace pins and test evidence. A functional review
   covers behavior. Packaging consumes an existing build and leaves app code alone.
2. Start with the [author configuration](templates/mosaico-ideas.json) and adapt the
   [English](templates/README.en.template.md), [Chinese](templates/README_CN.template.md)
   and [website](templates/website-README.template.md) templates. Replace example
   paths, categories, version and license claims. Verify asset rights before upload.
3. Build the normal application's system-update bundle. Check its version,
   partition layout and resources. Keep device credentials and maintenance firmware out.
4. Run `project package` and `project validate` offline as shown in the CLI guide.
   Record the ZIP and tested firmware hashes. Stop here for a packaging request.
5. For an authorized draft, confirm account and public project ID. Upload that
   validated ZIP once. Check the resulting draft, gallery order and video playback.
   Get separate authorization before submission or public release.

## Sources of truth

Read the [pinned Utils release protocol](README.md#upstream-references) under
`submodule/esp-mosaico-utils/mosaico-tools/`. The author input uses
`mosaico-ideas.schema.json`. The generated ZIP uses
`docs/ideas-file-release/upload-manifest.schema.json`. The firmware carries its
own manifest. Regenerate from inputs when validation fails.

Use the [application skills](../.agents/skills/README.md) for optional independent
repository delivery records. Use an absolute workspace path with external projects.

## Before sending any draft

Use the [publication checklist](../.agents/skills/mosaico-ideas-release/references/docs-and-assets-checklist.md)
even for direct CLI uploads. Replace all `{{…}}` fields and remove unused examples.
Credit the original work and actual changes. Document the source, permission
and credit for code, fonts, images and audio. Never assume an open-source license.
Keep evidence private and confirm redistribution of embedded assets before upload.

Keep 480×480 captures intact. Prefer 16:9 covers (1280×720 or 1920×1080) with
scene extensions or captions. Other ratios are accepted. Review screenshots and
metadata for private data. For a new listing or major update, consider a demo
video in the gallery after the static cover. Verify playback in the saved draft.
For smaller updates, review changed assets and reuse accurate material.
