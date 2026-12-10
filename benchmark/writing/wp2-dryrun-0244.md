# WP2 dry run 0244 (issue #1073)

Second dry run of `wp2-entry-0242.md` `## Apply` (corrected in 0244: items 1a-1n, 2a, 2b, 4a-4c, 7, 9) on a scratch copy `/tmp/wp2dry` (`shutil.copytree`, ignoring `.git`, `.session`, `__pycache__`). Scripts are in `/tmp/wp2dry_tools2/` (outside the copy and the repository): `apply.py` (every old text asserted before replacement; method.json edited with the same-line edits first and the structural edits 1b, 1e, 1g bottom-up), `run.py` (hash, addendum, verify with re-pin), `pin9.py`, `final.py`, `ut.py`. Only this file was added to the repository. No LabVIEW was run; no LabVIEW behaviour is claimed.

## Result

**APPLIES** (with one command defect). Every Apply item applied to the base text, `build_addendum.py --write/--check` passes with 6 tasks, `verify_method.py` passes (exit 0) after the four `current` pins are recomputed first, and the 56-test unit suite passes on the applied tree. Defect: the unit-suite command written in Apply item 9, `python3 -B -m unittest discover -s tests -t .`, exits 1 in this environment (Python 3.14.4) with `ImportError: Start directory is not importable: '<root>/tests'`, on the applied copy and on the unchanged repository alike (no `tests/__init__.py`). `python3 -B -m unittest discover -s tests` (no `-t .`) runs 56 tests, OK, in both. The Apply item 9 command needs correcting; the applied tree itself is fine.

## Steps

All in `/tmp/wp2dry`; verifier and addendum commands with `python3 -I -B`.

| # | Step / command | Exit | Post-edit sha256 of changed file |
|---|---|---|---|
| 1 | copytree of the repository | 0 | n/a |
| 2 | `apply.py`: 1a, 1c, 1d, 1f, 1h-1n (same-line, every old text matched), then 1b, 1e, 1g (structural, bottom-up), 2a, 2b (now line 931 after 2a), 4a-4c | 0 | method.json `714de4f1f4c6402910901a96d6af805111c41dcafc5185578e9440f100f18b42`; verify_method.py `d2e545cce1a9d58166cfe018208f5c70cef2104bab91e07add56b0ecfd904dfe`; README.md `2479368523f659bd87934d78731ac81f6021e53224597856fb38c86f223c5133` |
| 3 | `build_addendum.py --write` (item 7) | 0 | baseline-addendum.json `5665db1f17b530e5579a9bdab763207d57d5141a5cf67ec711debf4cf1f82e4c` |
| 4 | `build_addendum.py --check` | 0 | unchanged (`addendum-consistent`, 6 tasks) |
| 5 | item 9: replace the pin at `tests/test_wp1_controls.py:154` (`47f1c183...`) by the sha256 of the edited method.json | 0 | test_wp1_controls.py `285a191d543f8551aacec3c4a224c484762dd50134980c3eb45e6655f3843bbd` |
| 6 | recompute all 4 `current` pins in `current-pins.json` (README.md, method.json, verify_method.py, baseline-addendum.json; sha256 and size), then `verify_method.py` | 0 on the first run | current-pins.json `368f2a015a95d407b91539b404a1a7934f943e286c2b43d9ac86900eaf85c9c9` (size 6311); the re-pin loop was never needed (no further `current-pin-drift`), so #1061 finding 3 holds |
| 7 | `python3 -B -m unittest discover -s tests -t .` (item 9 as written) | 1 | `ImportError: Start directory is not importable` (also exit 1 in the unchanged repository) |
| 8 | `python3 -B -m unittest discover -s tests` | 0 | `Ran 56 tests ... OK` (also OK in the unchanged repository, 56 tests) |

Item 9 `method.json` hash: the measured value `714de4f1...` (with 1h-1n) replaces the #1068 value `c2beae3f`, as the entry predicted. Edit 1m (WP2 licence notice) was applied: the entry has a `license` field and `license_notice_required`. Without item 5 the unit-suite failure (1 of 56, `T9AcceptedPins`) was not re-run here; it was reproduced in #1068.

## Environment

`LABVIEW_ENVIRONMENT` was set in this session to `/home/runner/work/_temp/connectwithlabview-environment` (read with `os.environ`). The addendum output reports `"environment": "checked"`, `originals_environment_checked: 5`, `originals_repository_checked: 1`: the prepared environment was found and the WP2 original was among the originals checked. This replaces the "not set" statement of the 0242 dry run (#1068 F7).

## Not tested / unverified

- The Apply 8 cascade (`preparation.json`, `input-pins.json`, `verification.json`, `protocol.md`) was not run.
- The effect of edits 1h-1n on the verifier: it does not read them; they need review by reading.
- Item 10 anchors in product files were not touched.
- LabVIEW loading, `NI.Lib.Version` reporting, save-version authority, dependency resolution and build effect: not run, not claimed.
