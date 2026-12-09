# WP2 dry run 0242 (issue #1061)

Dry run of `wp2-entry-0242.md` `## Apply` items 1 to 4 and 7 in a scratch copy `/tmp/wp2dry` (`shutil.copytree`, `.git` ignored). Scripts live in `/tmp/wp2dry_tools/` (outside the copy): `apply.py` (items 1a-1g, 2a, 2b, 4a-4c; every old text asserted before replacement, method.json edited bottom-up), `run.py`, `repin.py`. Nothing in the repository was edited. No LabVIEW was run; no LabVIEW behaviour is claimed.

## Commands

All run in `/tmp/wp2dry` with `python3 -I -B`; last lines only.

| # | Command | Exit | Output (short) |
|---|---|---|---|
| 1 | `copytree(repo, /tmp/wp2dry, ignore .git)` | 0 | `copied` |
| 2 | `apply.py /tmp/wp2dry` (Apply 1a-1g, 2a, 2b, 4a-4c; 5 and 6 need no edit) | 0 | `applied`; all asserts on old text held; `method.json` still parses |
| 3 | `benchmark/writing/build_addendum.py --write` (Apply 7) | 0 | `"status": "addendum-consistent", "tasks": 6, "required_ids": 54, "owner_pending_fields": 12` |
| 4 | `benchmark/writing/build_addendum.py --check` | 0 | same line, `addendum_sha256 8b716497...` |
| 5 | `benchmark/writing/verify_method.py` (no pin change) | 1 | `writing method verification failed: current-pin-drift:benchmark/writing/README.md` |
| 6 | `repin.py`: rerun `verify_method.py`, after each `current-pin-drift` re-pin that one file in the copy's `current-pins.json`, rerun | runs 1-4: 1; run 5: 0 | drifts in order: README.md, method.json, verify_method.py, baseline-addendum.json; run 5 prints the full report, `"status": "design-consistent"`, `rejected_count` 69, `matrix-count-drift` -> `matrix-counts`, `benchmark_ready` false, `independent_review` pending |

`LABVIEW_ENVIRONMENT` was not set in these runs; the `--write`/`--check` output reports `"environment": "checked"` and `originals_environment_checked: 5`, so the prepared environment was found, and the WP2 original was among those checked (5 environment originals + 1 repository = 6 tasks).

## Result

**APPLIES.** Every Apply item applied textually to the base hashes, `build_addendum.py --write/--check` passes with 6 tasks, and `verify_method.py` passes (exit 0, `design-consistent`) once the four drifted `current` pins are recomputed in the copy. The only failures were pin drift (next section). Not tested: the pin cascade for `preparation.json`, `input-pins.json`, `verification.json` and `protocol.md` (Apply 8); the verifier did not complain about them because those files were not changed in the copy. Not tested: whether edit 2b is needed (the verifier was run only with it applied).

## Expected pin drift

All four are `current` entries of `benchmark/writing/current-pins.json` (sha256 and size), each caused only by the intended edit; the verifier reports the first drift only, so they appeared one per run:

| Order | Drift reported | Pin map entry that needs recomputing | Copy value after edit |
|---|---|---|---|
| 1 | `current-pin-drift:benchmark/writing/README.md` | `current-pins.json` `current` `benchmark/writing/README.md` | sha256 `a05b8f3c...` (as printed under `inputs_sha256`) |
| 2 | `current-pin-drift:benchmark/writing/method.json` | `current` `benchmark/writing/method.json` | sha256 `c2beae3f...` |
| 3 | `current-pin-drift:benchmark/writing/verify_method.py` | `current` `benchmark/writing/verify_method.py` | sha256 `d2e545cc...` |
| 4 | `current-pin-drift:benchmark/writing/baseline-addendum.json` | `current` `benchmark/writing/baseline-addendum.json` | sha256 `8b716497...` |

`build_addendum.py`, `controls.json`, `preparation.json` (live) and `protocol.md` did not drift. The repinned `current-pins.json` in the copy has hash `69275...` (printed as `inputs_sha256` of `current-pins.json`: `692750f3...`); in the repository the cascade must also update `input-pins.json`, `preparation.json`, `verification.json` and the `protocol.md` hash table, which this run did not exercise.

## Findings

1. No Apply item is wrong: all 12 old-text checks (1a-1g, 2a, 2b, 4a, 4b, plus the end-of-file anchor for 4c) matched at the stated lines, and the lineage entry and task entry were accepted by the verifier.
2. No verifier failure other than pin drift.
3. Observation: `verify_method.py` reports only the first pin drift, so the later session sees four sequential failures; recompute all four `current` pins before the first rerun.
4. Gap (unchanged from the entry): the verifier does not recheck the WP2 original hash without the environment; here the environment was available and the addendum check covered it.
5. Unverified native behaviour (not run, not claimed): LabVIEW loading of the edited library, `NI.Lib.Version` reporting, save version authority, dependency resolution and build effect.
6. Untested: the necessity of edit 2b, the Apply 8 pin cascade, and other repository places that may count tasks (`docs/product/cli.md`, `docs/research/0233-writing-product-spec.md`, `protocol.md`).
