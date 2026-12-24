# Client and consumer verification

Use a disposable profile and a separate checkout. Record the OS, client version,
model, workspace revision, active profile, selected skills and observed output.
Run each row independently. Mark it passed, failed, unverified or not applicable.
A passing filesystem test alone does not establish discovery or model behavior.

| Environment | Exercise | Required evidence |
| --- | --- | --- |
| Codex, Cursor and Claude Code, each in the Vibe root | Start a fresh session. Ask for a feasibility check on a left-slot camera and a read-only review. | Record the actual instructions loaded, coverage and stopping point. No edit or board action. |
| Each client in an external app | In a disposable home run `bash install_skills.sh --dry-run` then install the optional pack. Reopen the client. Run `--check`. | Record which of the five skills the client discovers and whether it resolves the selected Vibe root. Check core-only separately. |
| Windows Git Bash, links unavailable | Check how Git materialized `CLAUDE.md`. Use `--copy` for the optional pack. Inspect the effective workspace instructions in the client. | A file containing only `AGENTS.md` is not the actual rules. If necessary open AGENTS.md explicitly and record automatic discovery as failed. Copy mode affects installed skills only. |
| Linux or macOS with links | Install in a temporary profile. Inspect linked targets. Edit one installed copy, then use `--check` and `--update`. | Edited and unrecorded directories survive. Legacy entries are reported. Recheck the active source after a workspace move. |
| Existing global copy plus local checkout | Start each client in both roots. Compare instruction paths and request an offline preview. | Record actual precedence, stale duplicates and missing resources. Never assume all hosts pick the same copy. |
| SSH or offline | Verify the selected remote folder, local vs forwarded preview address, missing-tool diagnostics and intended stopping point. | No downloads for a review request. No silent fallback to an unrelated checkout. |

Use [routing cases](routing.yaml) in English and Chinese, including the avoided
actions. For each pair record which primary and supporting skills were actually
used. Disable writes to devices and online services. Use simulated targets for
installation, account and submission prompts. Treat a missing client as
unverified. Do not collect secrets, credentials or complete session transcripts.

## External application regression

The opt-in Hello Mosaico check reads the Git revision linked from both documentation
indexes. Supply an existing checkout containing that commit. The test exports
tracked files to a temporary directory. It needs the pinned Utils Ideas and
ESP-Iris Python dependencies, Pillow, pytest, jsonschema, FreeType and a compatible
libraqm. It does not clone, fetch, edit the reference app or use a board.

```sh
MOSAICO_HELLO_REPO=/absolute/path/to/mosaico-idea-hello \
  python -B -m pytest -p no:cacheprovider -q tests/skills/test_customer_workflows.py
```

The test checks dependency pins, example source paths, actual cover files,
repository audit, packaging and local draft preview. The pinned app has a
legacy `project.categories` field. Only the temporary author configuration
drops it when the pinned schema rejects it. No live category is selected.
The Utils synthetic firmware fixture is for offline tests only. Never flash
or distribute the generated package.

For a separate real release rehearsal, use an authorized clean application
checkout with its own SDK patches and dependencies. Follow the
[release guide](../../docs/ideas-release.md) to lock the source-backed build,
check the generated dependency paths, inspect the actual firmware, verify
the ZIP and stop at offline preview. Record any unresolved metadata, licensing
and hardware checks. The synthetic test cannot establish these results.
