# Independent delivery layout

Use the workspace `docs/ideas-release.md` and pinned Utils
`mosaico-tools/docs/ideas-file-release/` for current protocol requirements.

```text
deliverables/<slug>/
├── repo/                 independent source revision
├── versions.lock.json    workspace, SDK and dependency pins
├── evidence/             inputs, comparisons, audits, cleanup and receipt
├── review-report.md
├── firmware/             one tested .irisfw copy
└── release.zip           validated archive
```

Keep startup code, components, CMake, SDK configuration, partition table,
asset inputs and generators in the source revision. For this recorded
handoff, check the project version in CMake, sdkconfig.defaults and both
READMEs. Explain external dependencies or pin embedded submodules and test
the documented layout in a clean clone. Never bundle the SDK or workspace.

- Pair the project root guides. Link `README.md` to `README_CN.md` and back.
  Each embeds home and another native 480×480 state, with matching filenames
  in `preview/en/` and `preview/zh-CN/`. Use accurate localized captions.
  Include both image sets in source archives even when omitting `website/`.
  Check image links after extraction and report unavailable languages honestly.
- `mosaico-ideas.json` is author input. Use actual website paths and both
  device locales. Each locale selects generated or prebuilt resources.
- The ZIP's root `manifest.json` describes the validated website and device
  artifacts and exact firmware. Declare local Markdown images as covers or resources.
- The firmware's own manifest describes version, chip, partitions and writes.
  Build the system-update bundle including registered data images. Check the
  normal application slot, offsets and unsigned target. Exclude bootloader,
  retained firmware, credentials and protected NVS.

Use [automation](automation.md) to bind the checks to the actual revision.
Inspect disallowed binaries, secrets, third-party rights, transport exceptions
and resource size before sharing. A local archive does not authorize upload.
