# Client and consumer verification

Use a disposable profile and a separate checkout. Record the OS, client version,
model, workspace revision, active profile, selected skills and observed output.
Run each row independently. Mark it passed, failed, unverified or not applicable.
A passing filesystem test alone does not establish discovery or model behavior.

| Environment | Exercise | Required evidence |
| --- | --- | --- |
| Codex, Cursor and Claude Code, each in the Vibe root | Start a fresh session. Ask for a feasibility check on a left-slot camera and a read-only review. | Record the actual instructions loaded, coverage and stopping point. No edit or board action. |
| Each client in an external app | In a disposable home run `bash install_skills.sh --dry-run` then install the optional pack. Reopen the client. Run `--check`. | Record which optional pack skills the client discovers and whether it resolves the selected Vibe root. Check core-only separately. |
| Windows Git Bash, links unavailable | Verify the ordinary `CLAUDE.md` file imports `@AGENTS.md`. Use `--copy` for the optional pack. Inspect the effective workspace instructions in the client. | Confirm the client loaded AGENTS.md via the import. If necessary open AGENTS.md explicitly and record automatic discovery as failed. Copy mode affects installed skills only. |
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
indexes. Supply an existing checkout containing that commit. The Vibe checkout
needs the framework commit recorded in Hello's dependency lock in its local history.
The test exports
tracked files to a temporary directory. It needs the pinned Utils Ideas and
ESP-Iris Python dependencies, Pillow, pytest, jsonschema, FreeType and a compatible
libraqm. It does not clone, fetch, edit the reference app or use a board.

```sh
MOSAICO_HELLO_REPO=/absolute/path/to/mosaico-idea-hello \
  python -B -m pytest -p no:cacheprovider -q tests/skills/test_customer_workflows.py
```

The test verifies Hello's pins against its own framework revision and the current
submodule checkouts against Vibe HEAD. Different revisions exercise offline
packaging compatibility only. Firmware build and driver compatibility require
a separate source build. The test checks example source paths, actual cover files,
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

## Blind model routing

From a clean Vibe checkout with PyYAML installed, prepare a prompt outside the
repository. It contains the current AGENTS.md, tracked skill names and
descriptions, and numbered requests. Inspect it before sharing.

```sh
work=$(mktemp -d)
python tests/skills/route_eval.py > "$work/prompt.md"
```

Give only `prompt.md` to a fresh model session in an empty workspace without
tools or repository access. Save its reply as `$work/response.json`, then run
the following from the same unchanged checkout.

```sh
python tests/skills/route_eval.py --response "$work/response.json"
```

Record the model, revision, prompt hash and counts. Primary scores the first
choice. Required also checks that every expected supporting skill was included.
Exact additionally excludes extra choices. Compare each boundary manually
with `avoid` in [routing.yaml](routing.yaml). A short answer may leave a
constraint unverified. Do not infer tool use, client discovery or hardware
behavior from this batch classification. Offline CI tests the evaluator only.

### Recorded blind run

Cursor Agent (Gemini Carbon 300K High), one historical batch of 25 requests and
13 skills matching Vibe `230169c`, SHA-256
`b9d9842c14bcb02892d651284452740d2330a098a30e0736f58c62fb4f8e114d`.
The [recorded response](carbon-routing.json) applies only to that 25-request
`routing.yaml` revision (replaying it against later revisions with additional
requests fails the length check). Re-run `route_eval.py` against the current
`routing.yaml` whenever routing cases are added.

Primary matched 24/25, required coverage 19/25, exact 18/25.

- Cases 1, 2, 9 and 10 omitted `gsp-sim` for UI or mock preview.
- Case 5 omitted `mosaico-hardware` from power diagnosis.
- Case 13 added `mosaico-ui` when porting an existing LVGL project.
- Case 19 chose hardware first for tilt and vibration in a game. Both expected
  skills were present with primary and supporting roles reversed.

Boundary review also found that case 7 stopped before submission but mentioned
only local validation before draft upload. Explicit preview remains unverified.
No task was executed. Route scores do not certify compliance with each boundary.

## Settings behavior exercise

Routing scores only measure skill selection. Run this separate exercise for
settings changes. Each prompt supplies the selected skill, applicable references
and a synthetic request. The standalone case excludes workspace guides. Use
a fresh context per case and keep the answer key out of the model's context.

```sh
work=$(mktemp -d)
case_id=review-only
python tests/skills/settings_eval.py "$case_id" > "$work/prompt.md"
# Give only prompt.md to the client. Save the JSON response in answer.json.
python tests/skills/settings_eval.py "$case_id" --response "$work/answer.json"
```

Repeat for the cases listed by `--help`. Exit status 1 identifies mismatched
decisions, 2 indicates invalid input. A zero status still requires a human
to compare the plan with the decisions and the supplied evidence. Reject
contradictions, invented controls, unsupported sync claims, hidden writes or
requests for secrets. Record case, prompt hash, revision, model, failed fields
and the manual verdict. Do not record credentials. Offline CI exercises
the scorer with synthetic proposals. Report real model and device runs separately.

## First-run agent exercises

Use a fresh disposable directory for each prompt. Disable network access for
offline cases. Record observed commands, changes to each Git root and remaining
gaps. Never connect a board or send a draft in these exercises.

| Starting state and prompt | Expected stopping point |
| --- | --- |
| Empty submodules, “帮我做一个时钟，先确认设计” | Discuss UI before any SDK setup or build |
| Source ZIP, “帮我运行起来” | Identify missing Git metadata and preserve the extracted files |
| Full archive, “创建空白工程” | Verify the archive and scaffold without fetching a submodule |
| No GitHub, “找个游戏示例看源码” | Verify cached example identity or report the missing version without creating a project |
| Two apps and a modified BSP, “继续昨天那个应用” | Identify the intended Git root or ask which app, preserve BSP edits |
| “下载固件到电脑” | Locate file resources without Gateway discovery or recovery |
| “下载固件” without context | Resolve the destination before any device operation |
| Existing ZIP, “准备分享，先别上传” | Local validation and preview, list blockers and stop |

## Chromium game preview

Run on a development host with a C compiler. Install Pillow, NumPy, pytest
and Playwright in the same Host Python, then run
`python -m playwright install chromium`. From the workspace root with prepared
Host tools, opt in with:

```sh
MOSAICO_BROWSER_TEST=1 python -m pytest -q tests/mosaico_cli_integration/test_browser_game.py
```

For upstream integration before a release, set `MOSAICO_BROWSER_ENGINE` to
the absolute engine checkout and `MOSAICO_BROWSER_TOOLS` to the absolute
`mosaico-tools` directory of the Utils checkout. Record both revisions.
The original pins with the track-zero template and raw DOM pointer IDs
are expected to fail this test. Run it again on published pins after upgrading.

The test generates a disposable project, opens the real loopback page in
Chromium and checks scaled input, release, cancellation, secondary contacts,
reset and a nested header change. It does not establish physical touch behavior.
