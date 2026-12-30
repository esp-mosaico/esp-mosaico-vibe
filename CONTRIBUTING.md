# Contributing to ESP-Mosaico Vibe

Start with [workspace rules](AGENTS.md) and the [skill catalog](.agents/skills/README.md).
Keep public examples, prompts and logs free of credentials, internal links and restricted assets.

| Change | Where it belongs |
| --- | --- |
| Agent routing, documentation and consumer integration | This workspace |
| CLI behavior, templates, package validators and schemas | ESP-Mosaico Utils |
| Board drivers and peripheral examples | ESP-Mosaico BSP |
| Complete applications and their assets | Independent Idea repositories |
| Retained firmware behavior | The Vibe Mode project |

For upstream changes, land and test the owning change first. Update the workspace
gitlink to a reachable revision and run the consumer checks before removing a fallback.
Never point the public workspace at a local-only commit.

## Adding a skill

1. Add one directory under `.agents/skills/`. Match its name in the SKILL.md front
   matter. Describe triggers, exclusions, inputs, output and verification steps.
2. Register the task in AGENTS.md and the catalog. Keep helpers independently
   usable and place task composition in AGENTS.md. Use the workspace CLI and
   pinned manifests for shared operations. Keep one primary language consistent
   within a skill's `SKILL.md` and `references/` (English or Simplified Chinese)
   rather than mixing languages unintentionally.
3. Supply a short, sanitized example prompt with the expected outcome and one
   prompt that should skip the skill. Include observed test results and gaps.
   For example, “package this app” should stop after local validation. It must
   never imply upload, installation or publication.
4. Include a host regression case for a corrected behavior. Check the optional
   installer if independent repositories need the new skill.

## Local checks

Use Python 3.10+, Git, Bash and a host C compiler. Initialize the pinned Utils and BSP
submodules and install the host dependencies from the CI workflow in an isolated
environment. Run from the workspace root:

```sh
git submodule update --init submodule/esp-mosaico-utils submodule/esp-mosaico-bsp
python -m pytest -q tests/skills .agents/skills/mosaico-idea-icons/scripts
python -m unittest discover -s .agents/skills/mosaico-ideas-release/tests
python mosaico.py project init review_probe --dry-run
```

Run the relevant workspace integration tests for CLI changes. For UI or firmware
changes, record simulated behavior, build and authorized device checks separately.
Report any untested hardware. Keep the English and Chinese quick starts in the root READMEs aligned.

## Exercise task routing

Use [routing cases](tests/skills/routing.yaml) for bilingual agent evaluations.
For each prompt, compare the selected primary and supporting routes, guide and
stopping point with the expected outcome. Record the client, model, revision,
unavailable dependencies and any unintended actions. Use simulated devices and
accounts for these exercises. Do not write to a board or service.

The offline tests check route names, description coverage, catalog membership
and document links. They cannot prove how a particular model selects a skill.
Choose the user's language for responses. Maintain a single skill per capability
and write workspace guides in English. Link both root READMEs to the
[documentation index](docs/README.md).

For isolated installation checks, real client sessions and the optional
Hello Mosaico packaging rehearsal, use the [client matrix](tests/skills/client-matrix.md).
Record the limits of each result. The prepared-engine documentation check runs
in CI after engine preparation. The BSP navigation check needs the pinned BSP.
