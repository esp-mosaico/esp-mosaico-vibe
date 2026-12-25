# Optional independent delivery records

Use this workflow only when the user wants a separate source handoff and
receipts. Run from this skill directory with Python 3.10+, UTF-8 and absolute
paths. Keep evidence and the separate build clone outside the application repo.

## Prepare

Set SOURCE to the original app and SLUG to a single directory name. Choose one:

```sh
python -B scripts/delivery.py --slug "$SLUG" prepare --source "$SOURCE"
# Alternatively, use a custom parent:
python -B scripts/delivery.py --root "$DELIVERABLES" --slug "$SLUG" prepare --source "$SOURCE"
```

Read `root`, `delivery`, `lock` and `evidence` into DELIVERABLES, D, LOCK and E.
The default is `deliverables/<slug>` in the checkout. Installed copies consult
`.mosaico-source-root`, then the current checkout. Use `--root` if unavailable.
Never overlap the source or combine `--delivery` with `--root` or `--slug`.

## Assemble the repository

Inventory inputs. INCLUDE is a JSON list of explicit relative paths with
forward slashes. Keep licenses, source assets, generators, runtime inputs,
tests and referenced headers. Exclude secrets, nested repositories and caches.
Review [the delivery layout](repository-and-release.md).

```sh
python -B scripts/delivery.py --delivery "$D" init --source "$SOURCE" --include "$INCLUDE"
python -B scripts/delivery.py --delivery "$D" docs
python -B scripts/delivery.py --delivery "$D" scan
```

Init records input hashes and refuses to overwrite a repository. Skip it on
resume. Resolve dependencies and finalize listing inputs. Inspect dynamic
references, build scripts and host tests before proposing cleanup. Commit only
with authorization. Set PROJECT to a separate clean build clone at that commit.

## Lock and build

Set VIBE to the selected workspace. Create the lock once, then reuse it.

```sh
python -B scripts/refresh_references.py --workspace "$VIBE" --lock-file "$LOCK"
python -B scripts/preflight.py --lock "$LOCK" --record "$E/environment.json" --engine gsp --display generate
```

Select `gsp`, `other` or `raylib`. For Raylib also supply `--engine-root`.
Use `generate` if either locale is generated, otherwise `prebuilt`. Repeat
`--font` and `--generator` for relevant inputs. The probe uses the release
interpreter or cached uv dependencies. Use `--prepare` only when downloads
are allowed. Keep prior records. Use a new record for changed inputs.

Choose one [peripheral check](peripherals.md). If omitting host observations,
record why each untested case remains pending.

```sh
python -B scripts/check_peripherals.py --delivery "$D" --unchanged "$WHY"
# Alternatively, compare a migration:
python -B scripts/check_peripherals.py --delivery "$D" --baseline "$BASELINE" --results "$RESULTS" --host "$HOST_RESULTS"
```

Build in PROJECT. Follow [release commands](release-workflow.md) and save successful
JSON from `check-vibe`, `inspect-fw`, `audit-repo` and `package` as `gate.json`,
`inspect.json`, `audit.json` and `package.json` under E. Check exit codes, keeping
failed attempts separately. Pass `--output "$D/release.zip"`, the intended slug
and `--expect-sha256`. Copy only the inspected firmware to `$D/firmware/`.

## Finish and verify

Keep both clean checkouts, the original bundle and the version lock available.
Prepare project-specific [notes](report-template.md). Inspect the scan before
recording the decision. The default below keeps all files.

```sh
python -B scripts/delivery.py --delivery "$D" scan
python -B scripts/delivery.py --delivery "$D" scan --record-only
python -B scripts/report.py --delivery "$D" --build "$PROJECT" --notes "$NOTES"
python -B scripts/verify_deliverables.py --root "$DELIVERABLES" --slug "$SLUG" --workspace "$VIBE" --strict
```

For authorized cleanup use `--apply` instead of `--record-only` to move eligible
ignored copies to `evidence/recovered/`. Preserve originals, uncertain inputs
and build outputs needed for device work. Strict validation uses Utils with
the current interpreter or MOSAICO_RELEASE_PYTHON and checks the receipt, commit
and file hashes. Keep `host_pending`, unverified device checks and
`legacy_not_assessed` distinct from passed checks.

## Existing deliveries

For read-only checks never reconstruct missing history. Use basic verification
when legacy evidence is incomplete and describe its limits. For authorized
in-place migration of a clean legacy delivery lacking an input record, run
`python scripts/delivery.py --delivery "$D" resume --backup "$BACKUP"`
with a new ZIP outside the delivery. Verify the backup and preserve previous
receipts before replacing any evidence. Resume an existing record directly.

For a supported custom preview, compare controls, scripts and runtime behavior
before considering `trim-preview --engine-root "$ENGINE" --confirmed-equivalent`.
That operation removes a tracked page and needs explicit authorization. Preserve
any unique behavior. When reusing a build, reconfigure and verify its version.
Use the same prepared interpreter or cached uv environment for `--in-place` and strict verification. Repeat
all evidence and strict checks, without device writes.
