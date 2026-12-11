# 0264 — Product specification: reader slice 7, binary RSRC inventory of a zip member (`read-rsrc-member-inventory`)

Issue #1177, 2026-12-11. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked or claimed**; reading fidelity against a native reference **stays unverified** (no native reference exists for any case). Every number below was measured this session on the prepared cache (`LABVIEW_ENVIRONMENT`: `actor-framework` commit `371c631c16155d88f02be11a953e4964d7452fd8`, `pylavi` commit `35d2a0318f71dcb87bb9c431dc00700ee6b9fb75`, `readiness.json`), with Python run as `python3 -B`. The scripts are in `.session/m/` and are not committed (this task may change only this file); the change they exercise is the appendix. The command is **not implemented in the repository**: the numbers come from a trial copy of `src/` in `.session/trial7/` (not committed), not from a product command.

**Basis.** The reading method design was accepted by owner merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`; protocol sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0`). That section accepts the design only: "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result" (`benchmark/protocol.md:188`). This spec builds on:

| Document | sha256 | State |
|---|---|---|
| slice 2 spec `docs/research/0250-reading-slice2-spec.md` | `1ce21a945a7090bce53c451519b5c463dd69b7dae38468d617f86c0f0daea333` (`1ce21a94…a333`) | the member triple, check order, refusals and 16 MiB bound reused here; corrected #1118, reviewed CLEAR #1119 |
| slice 5 spec `docs/research/0259-reading-slice5-spec.md` | `bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3` (`bce6e9a4…79f3`) | the RSRC parse, refusals and result object reused; :87-89 and :249 name this slice |
| slice 6 spec `docs/research/0262-reading-slice6-spec.md` | `57b8c89a46fa13fa2a8bbc7eec66973800c9c56480f9de6328f369e6e471fd59` (`57b8c89a…fd59`) | `## Slice 5 corrections`: the bound (`rsrc-block-overlap`, 1024 blocks, linear scan, page-only strings) is merged (`bda56722`), review #1172 VERDICT CLEAR; its precondition for this slice (slice 5 spec :89) is met |
| `src/lvagent/xmlmember.py` / `rsrcread.py` / `family.py` / `cli.py` / `rsrccompare.py`; `docs/product/cli.md` | pinned by the task's verification command | merged slices 1-6 |

Slice 1-6 decisions are inherited unchanged where they fit: the result object with `native.*` `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified` (never `correct`), `value_limit` 128, `preview_length` 40, paging (default 200, cap 1000), exit codes 0/1/2/3, the member triple `(member_index, member_path, member_sha256)`, first failure wins.

## Scope

**Problem.** `read-rsrc-inventory` reads disk files only (`rsrcread.py:265`), and `read-xml-member-*` refuse RSRC members (`unsupported-family`, `docs/product/cli.md:253`). The goal's first priority is support of all LabVIEW versions (`goal/goal.md`, second paragraph). Measured here: all 451 disk VIs of the corpus are saved 20.0 or later (slice 5 spec :249; slice 5 V5 numbers), and the only VIs below 20.0 are **66 of the 208 `.vi/.ctl/.vim` members of three zip containers** (`LVSR` 13.0 ×8, 14.0 ×41, 15.0 ×16, 16.0 ×1). They cannot be read today.

**In scope.** One new read-only command, `read-rsrc-member-inventory`, that applies slice 2's container and member checks to a zip container and a member triple, then slice 5's RSRC parse and bound to the member bytes, in memory, no temp file, and returns slice 5's `rsrc` object for those bytes. Nothing in `rsrc` is new: it is exactly what `read-rsrc-inventory` returns for the same bytes (measured 208/208 equal, `## Measurements`).

**Out of scope.** Case-file mode (`--case`); compare of two members; `.llb`, `.lvlibp`, nested archives; RSRC members named other than `.vi/.vim/.ctl`; heap/diagram/type decoding; writing any binary VI (`docs/research/poc/edit-readiness.md`); native semantics. Reasons in `## Interface` and `## Gaps`.

**What the measurements say.** 12 of the 13 container-like files are zips (all carry `PK\x03\x04`); 4 hold 208 members (200 `.vi`, 7 `.ctl`, 1 `.vim`; 200 distinct bytes). The prototype reads 208/208 with 0 refusals; pylavi `Resources.load` loads 208/208; block count, ordered type list, per-block id, offset, length and payload bytes, the set of `LVSR`/`vers` declarations and their raw values agree for 208/208 members (6,768 blocks, 668 declarations; components 668/668). The slice 6 bound refuses none (most blocks 51 of 1024). The largest member is 39,815 bytes, 0.24% of the 16 MiB bound. `LVSR` and `vers` id 4 differ in **every** member (208/208), so the command reports both, as slice 5 does.

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout, `--help` the only non-JSON output.

```
lvagent read-rsrc-member-inventory CONTAINER --expect-sha256 HEX --member-index N --member-path PATH \
  --expect-member-sha256 HEX [--offset N] [--limit N]
```

`--offset` (integer ≥ 0, default 0) and `--limit` (1..1000, default 200) page the string list only, exactly as slice 5; the container, save versions and block list are always complete. `--case`, `--locator`, `--under` and an unknown option are `usage` (exit 1). The container is opened read-only, read once into memory, hashed and parsed from those bytes; the member is read into memory (`zipfile` over `BytesIO`); nothing is extracted or written, no temp file, no network call, no import of pylavi, pylabview or `inspect_vi`.

### Decisions (each with its measured reason)

1. **Result envelope: 18 fields.** Slice 1's 16 fields + `member` + `rsrc`, in that order (`new_result(command, path, member=True, rsrc=True)` already produces this: measured 18 on 208/208 successes, on every refusal and on the `usage` path; `xmlread.py` needs no change). `path`, `sha256`, `size` describe the **container** as in slice 2; `family` is `rsrc-binary` once the member name is accepted (`zip` or `unknown` for a container refusal, `archive` for a nested archive, the refused family otherwise); `root` `null`, `values` `[]`, `case` `null`, `version_declaration` `{"attribute": null, "value": null, "authority": "declaration-only"}`, `native.*`/`overall_reading` fixed, `gap` `null` on success, `limits` = slice 5's `RSRC_LIMITS` text unchanged (words `byte scan`, `not a resolved dependency`, `may differ`). `member` is slice 2's `{index, path, size, sha256, compress_type, kind}` and is `null` until the member bytes are read; `kind` is `rsrc-binary` (read or refused by an `rsrc-*` reason or by `member-hash`) or `nested-archive`. `rsrc` is slice 5's object (`container`, `save_versions`, `blocks`, `strings`) and is `null` unless `status` is `read`. **Every `offset` in `rsrc` is a byte offset inside the decompressed member**, not inside the container file; the member's `sha256` identifies those bytes. Measured: the `rsrc` object equals `read-rsrc-inventory`'s for the same bytes written to a file in 208/208 members. Output size at the default limit: median 13,889 bytes, largest 45,542 (the member with 237 strings).
2. **No `--case` variant now.** Measured: of 211 `archive_member_chain` member paths in `benchmark/cases/` 180 are `.lvproj` and 31 `.lvclass`, **0** are `.vi/.ctl/.vim` (`grep` of `"member_path"`); a case's locators are `xml-positional-path` expressions, which an RSRC member has none of; slice 5 has no `--case` either. The explicit triple is the only addressing. `--case` is `usage`.
3. **Containers accepted: slice 2's rule, unchanged.** The container is a zip when its extension is `.zip` **or** its first four bytes are `PK\x03\x04` (`xmlmember.py:143`), and `zipfile` then decides (`container-invalid` otherwise). The extension does not decide: measured, the 12 zips are `.vip` ×1, `.zip` ×5, `.docx` ×2, `.vipc` ×2, `.vsix` ×2, all with the magic, and the 13th file, an `.lvlibp`, is a PE file (`MZ`) refused as `container-invalid`. Trial controls: the same zip bytes under `.zip`, `.vip`, `.vipc`, `.docx`, no extension and `.llb` all read; `.zip`-named non-zip bytes and `.vip`-named non-zip bytes are `container-invalid` (the first via `zipfile`, the second via the magic rule); an empty zip (`PK\x05\x06`) named `.vip` is `container-invalid`, named `.zip` it is `member-missing`. No `.vip`/`.vipc` special case.
4. **`.llb` containers are out.** No `.llb` file exists in the corpus (the enumeration of `actor-framework/` and `pylavi/` finds none; slice 5 spec :249). A real `.llb` is not read as a zip by any rule here: RSRC bytes under any name are `container-invalid` (measured with RSRC bytes named `.llb`), and a zip-bytes file named `.llb` is read as a zip like any other. No claim is made about the LLB format. A **member** named `.llb`, `.lvlibp` or `.zip` is `nested-archive` (slice 2, `xmlmember.py:21`), unchanged.
5. **Member bound: slice 2's 16 MiB, unchanged, and it fits.** `MEMBER_LIMIT` (16,777,216) equals `rsrcread.MAX_SIZE`. Largest member 39,815 bytes (0.24%); all 208 are deflate (`compress_type` 8), highest ratio 6.3:1, so the bounded read (`read(MEMBER_LIMIT + 1)`) is never near the limit. The refusal stays `member-too-large` (not `file-too-large`: that row is for disk files). The container itself has **no size bound** in slice 2 (`xmlmember.py:138-139`); the largest corpus container is 22,852,906 bytes (read in 0.09 s, 44,564 KiB peak RSS, with a refusal at its member 4); see `## Gaps`.
6. **Compare of two members is out, not free.** `rsrccompare.py:55-89` and `:116` load two disk paths; reading two members needs two triples, six more options and the compare's own `left: `/`right: ` refusal prefixes over the member checks, and no temp file may be made. `## Gaps`.
7. **Implementation shape (measured on the trial): `read_member` gains `rsrc=False, offset=0, limit=None`.** With `rsrc=True`: `new_result(..., rsrc=True)`; the two family checks (`xmlmember.py:192`, `:211`) use `family.detect_rsrc_read` instead of `detect_read`; `member.kind` starts as `rsrc-binary`; after the member hash check, `rsrcread.inventory(member, offset, limit)` fills `rsrc` (a `rsrcread.Refusal` becomes `_finish(reason, message)`), `status` `read`, `message` "container inventory listed as stored; see limits", exit 0. With `rsrc=False` every line behaves as before. The second family check cannot fire for a supported name (the name already decided the first); it is harmless. The appendix lists the trial change (27 changed lines in `xmlmember.py`, 17 in `cli.py`, counted with `diff`). `cli.py`: `MEMBER_COMMANDS` and `RSRC_COMMANDS` both gain the command (so `main`'s `usage` and `internal` paths pass `member=True, rsrc=True`: 18 fields, measured), and the dispatch tests the new command **before** the `args.command in RSRC_COMMANDS` branch (otherwise `read_rsrc_inventory` would be called with a container).
8. **Family detection for members: `detect_rsrc_read(path, head, member=False)`.** With `member=False` (the default) behaviour and gap texts are byte-identical to today. With `member=True` the decisions are the same (`.vi/.vim/.ctl`, case-insensitive, supported; every other name unsupported with the family `detect_rsrc_read` already returns) but the three gap texts name the member command: for other RSRC names: "read-rsrc-member-inventory reads members named .vi, .vim or .ctl only; the member name decides before its bytes are read. Other RSRC names (.vit, .ctt, .gbl, .glb, ...) and RSRC bytes under another name are not read."; for XML families (`lvproj`, `lvlib`, `lvclass`): "this member is XML text: use read-xml-member-values, read-xml-member-inventory or read-xml-member-outline."; for compiled or unknown: "read-rsrc-member-inventory reads members named .vi, .vim or .ctl; this member name is compiled output or an unknown family (its bytes are not read)." Reason: the existing texts name `read-rsrc-inventory`/`read-xml-values`, which take a disk file and would mislead. The name decides **before** the member is read, as in slice 2, so an RSRC `.mnu` member (5 in the `.vip`) gives family `unknown` here, not `rsrc-binary`.

### Check order (first failing check decides)

Container checks, then member checks, then RSRC checks:

1. arguments: `usage` (1); the result still has the 18 fields, `path` `null`.
2. `os.lstat` of the container: not a regular file: `path-not-regular-file` (1).
3. read the whole container; `sha256` and `size` set.
4. container family (`.zip` or `PK\x03\x04`): else `container-invalid` (2), `family` `unknown`; else `family` `zip`.
5. container `sha256` ≠ `--expect-sha256`: `original-hash` (2).
6. zip central directory unreadable: `container-invalid` (2).
7. member lookup: index out of range or name at the index ≠ `--member-path`: `member-missing` (2); a second entry with that name: `member-ambiguous` (2).
8. path safety (`xmlmember.unsafe_name`): `member-path-unsafe` (2).
9. member name ends `.zip`, `.lvlibp`, `.llb`: `nested-archive` (3), `family` `archive`.
10. member name family (`detect_rsrc_read(name, b"", member=True)`): not `.vi/.vim/.ctl`: `unsupported-family` (3) with `family` and `gap`; before any member byte is read, so before 11-13.
11. member bytes read, bounded: encrypted or unreadable deflate stream: `container-invalid` (2); declared or decompressed size above 16 MiB: `member-too-large` (2). `member` is set after this step.
12. member bytes start `PK\x03\x04`: `nested-archive` (3), `member.kind` `nested-archive`.
13. member `sha256` ≠ `--expect-member-sha256`: `member-hash` (2).
14. RSRC parse and bound (`rsrcread.parse`, slice 5 order of rows, then the 1024-block and overlap rules of slice 6): `rsrc-*` (2).
15. the inventory is built; it cannot fail.

**Path on every refusal.** Every non-`usage` result carries `path` = the container path as given on the command line (not resolved), `sha256`/`size` of the container once step 3 has run, and, once step 11 has run, `member.path` (the entry name) and `member.sha256`. A `usage` result has `path` `null` (as every slice 1-6 command). Each refusal row of `## Refusals` shows which fields are set.

### Slice 1-6 commands stay byte-identical (decision, tests M13)

`read-xml-member-values`/`-inventory`/`-outline` still refuse an RSRC member with `unsupported-family` (exit 3) and the unchanged gap text; the `.vi` family decision of `detect_read`/`detect` is untouched; `read-rsrc-inventory` and `read-rsrc-compare` call no changed line except through `family.detect_rsrc_read`'s default arguments. Measured on the trial: stdout sha256 of five slice 2/3 member commands on a deterministic zip is identical before and after (table in `## Tests` M13), and the **whole existing suite passes unchanged**: 373 tests with the cache (0 skipped, 0 failures, 74 s) and 373 tests without it (41 skipped, all whole methods, 0 failures, 61 s) — the same counts review #1172 reports for the unchanged tree.

### Files the implementation may change

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`. No import of pylavi, pylabview or `inspect_vi` from product code.

- `src/lvagent/xmlmember.py`: `read_member` as in decision 7.
- `src/lvagent/family.py`: `detect_rsrc_read(path, head, member=False)` and the three member gap texts of decision 8; no other line (`detect`, `detect_read`, the existing gap texts stay byte-identical).
- `src/lvagent/cli.py`: the subparser (help text names the command, `--member-index`, `--member-path`, `--expect-member-sha256`, `--offset`, `--limit`), `MEMBER_COMMANDS`, `RSRC_COMMANDS`, the dispatch order.
- `tests/test_read_rsrc_member_cases.py`, `tests/test_read_rsrc_member_refusals.py`, `tests/test_read_rsrc_member_cli.py` (new); `tests/rsrc_support.py` (additions only: member zip builder helper, `RSRC_MEMBER_FIELDS`, `assert_rsrc_member_no_native_claim`, a `run_member` helper using `empty_tmpdir`); `tests/read_support.py` and the existing test files are untouched except where `## Carried corrections` says.
- `docs/product/cli.md`: a "reading slice 7" section and the correction of line 342.
- Not changed: `src/lvagent/xmlread.py` (measured: `new_result` already takes `member=True, rsrc=True`), `rsrcread.py`, `rsrccompare.py`, `xmloutline.py`, `xmltext.py`.

## Refusals

Slice 2 and slice 5 reasons and exit codes are reused; **no new reason is introduced** (so `ERROR_REASONS`/`UNSUPPORTED_REASONS` are unchanged). Every refusal creates no file and has `rsrc: null`. Trial result of each row: `.session/m/m_controls.py` on synthetic zips (all rows gave the reason and exit below).

| Reason | Exit | Byte-level trigger (this command) | `member` / `family` / path |
|---|---:|---|---|
| `usage`, `internal` | 1 | slice 1 meaning; `usage` also for `--case`, `--locator`, `--under`, a missing required option, a bad hash form, `--limit 0/1001/x`, `--offset -1/x`, an unknown option | `member` `null`, `path` `null` (usage) |
| `path-not-regular-file` | 1 | container missing, a directory or a symlink | `path` set, `sha256` `null` |
| `container-invalid` | 2 | extension not `.zip` and no `PK\x03\x04`; or `zipfile` cannot read the central directory; or the member is encrypted (`flag_bits & 1`) or its deflate stream is corrupt (`zlib.error`) | `family` `unknown` or `zip` |
| `original-hash` | 2 | container sha256 ≠ `--expect-sha256` (case-insensitive) | `family` `zip`, `member` `null` |
| `member-missing` | 2 | `--member-index` outside `0..entries-1`, or the name at that index ≠ `--member-path` | `family` `zip`, `member` `null` |
| `member-ambiguous` | 2 | a second entry has the same name | same |
| `member-path-unsafe` | 2 | empty, NUL, `\`, `:`, leading `/`, trailing `/`, empty segment or `..` segment in the name | same |
| `nested-archive` | 3 | member name ends `.zip`, `.lvlibp` or `.llb` (before reading: `family` `archive`, `member` `null`); or the member bytes start `PK\x03\x04` under a supported name (`member.kind` `nested-archive`) | as noted |
| **`unsupported-family`** (changed for this command only) | 3 | the member **name** is not `.vi/.vim/.ctl` (case-insensitive): `.vit`, `.ctt`, `.mnu`, `.lvlib`, `.lvproj`, `.lvclass`, `.exe`, `.txt`, no extension. `family` is the name's family (`rsrc-binary` for `.vit/.ctt/.gbl/.glb`, `unknown` for `.mnu` and extension-less names, `lvlib`/`lvproj`/`lvclass`, `compiled`), `gap` is one of the three member texts of decision 8; no member byte is read, so a wrong `--expect-member-sha256` does not matter | `member` `null` |
| `member-too-large` | 2 | the entry declares more than 16,777,216 bytes, or its decompressed read exceeds that | `member` `null` |
| `member-hash` | 2 | member sha256 ≠ `--expect-member-sha256`, after step 12 | `member` set |
| `rsrc-truncated`, `rsrc-bad-magic`, `rsrc-unknown-version`, `rsrc-bounds`, `rsrc-table`, `rsrc-block-range`, `rsrc-block-limit`, `rsrc-block-overlap` | 2 | slice 5 rows (`0259` :113-119) and slice 6 corrections (`0262` :181-190) applied to the member bytes, text unchanged | `member` set, `member.kind` `rsrc-binary`, `family` `rsrc-binary` |

**`unsupported-family` in `cli.md:253`.** That row (non-XML member, RSRC magic) **stays as written for `read-xml-member-*`**: an RSRC member is still `unsupported-family` there (family `rsrc-binary`, `read-xml-member-values` and `-outline` measured identical stdout before and after on a `.vi` member). For `read-rsrc-member-inventory` the row means something else: the **name** is not one of the three read extensions; an RSRC member named `.vi/.vim/.ctl` is read, not refused. The implementation adds this to the slice 7 section of `cli.md`; it does not edit line 253.

Not refusals (as slice 5): an unusual save version, an unknown `file_type`, a duplicated `(type, id)`, trailing bytes after the metadata, `LVSR`/`vers` shorter than 4 bytes (not listed in `declarations`). A `.vi` member whose bytes are not RSRC (XML text, 25 zero bytes) is `rsrc-truncated` below 32 bytes and `rsrc-bad-magic` from 32 bytes: slice 5 behaviour.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. **[fix]** tests build small zips in the test with `tests/read_support.py::build_zip` and RSRC bytes with `tests/rsrc_support.py::build`, never need the environment and never skip. **[env]** tests need the prepared cache and call `self.skipTest(...)` **as a whole** when `LABVIEW_ENVIRONMENT` is unset, a container hash differs from the table below, or (for pylavi tests) `pylavi` cannot be imported from the cache; they never skip subtests and then assert a total. Expected values come from `## Measurements` and from a test-side second parser (`struct` unpacking or the pylavi replay of `test_read_rsrc_cases.py:229-272`), never from the command's own output. The container path is `str(path)` as passed.

| # | Test (file) | Asserts | Exact expected |
|---|---|---|---|
| M1 | **[fix]** success (`test_read_rsrc_member_cases.py`) | zip with `a/Hello.vi` = `build(CONTROL_BLOCKS)` (232 bytes, sha256 `705b70ba…29c4`) at index 0: exit 0, `status` `read`, 18 fields, `path` the container, `sha256`/`size` of the container, `family` `rsrc-binary`, `member` = `{index 0, path, size 232, sha256, compress_type 8, kind rsrc-binary}`; `rsrc.blocks` equal the built list (test-side parse), `save_versions.distinct_raw_hex` `["20008000","20018007"]`, `strings.total_entries` 1 (`TITL` `Hello.vi`); the `rsrc` object equals `read-rsrc-inventory` of the same bytes written to a test file | as listed |
| M2 | **[fix]** names and containers | members `x.vi`, `X.VI`, `x.ctl`, `x.vim` read; stored (`compress_type` 0) and deflate (8) read; the same zip bytes under `c.zip`, `c.vip`, `c.vipc`, `c.docx`, `c` and `c.llb` read | all 11 combinations `read`, exit 0 |
| M3 | **[fix]** container and addressing refusals (`test_read_rsrc_member_refusals.py`) | wrong container hash on a zip whose member is also bad → `original-hash`; `.zip`-named text, `.vip`-named text, RSRC bytes named `.llb`, a `.vip`-named empty zip → `container-invalid`; an empty zip named `.zip` → `member-missing`; index 5 of 1, name mismatch at index 1, → `member-missing`; two entries `m.vi` → `member-ambiguous`; `d/`, `../x.vi`, `a\x.vi` → `member-path-unsafe`; missing container, a directory, a symlink to a valid zip → `path-not-regular-file` (1); an encrypted member and a corrupt deflate stream (as `test_read_member_refusals.py:181-199`) → `container-invalid` | reasons and exits as `## Refusals`; `path` the container in every row; `member` `null` |
| M4 | **[fix]** name and kind refusals | `x.zip`, `x.lvlibp`, `x.llb` members → `nested-archive` (3), `family` `archive`, `member` `null`; `x.vi` holding `PK\x03\x04` + 30 zero bytes → `nested-archive` (3), `member.kind` `nested-archive`; `x.vit` (RSRC bytes, also with a **wrong** `--expect-member-sha256`), `x.mnu`, `x.lvlib`, `x.lvproj`, `x.lvclass`, `x.exe`, `x.txt`, `x` → `unsupported-family` (3) with `family` `rsrc-binary` (`.vit`), `unknown` (`.mnu`, `x.txt`, `x`), `lvlib`, `lvproj`, `lvclass`, `compiled`; `gap` contains `read-rsrc-member-inventory` (RSRC and compiled/unknown rows) or `read-xml-member-values` (XML rows) and not `read-rsrc-inventory`/`read-xml-values` | as listed; `member` `null`, `rsrc` `null` |
| M5 | **[fix]** bound and size | an entry declaring 16 MiB + 1 zero bytes → `member-too-large` (2); an entry of exactly 16 MiB (`RSRC` + zeros) → `rsrc-bad-magic` (2), i.e. it passed the bound; `member` `null` for the first, set for the second | as listed |
| M6 | **[fix]** check order | wrong `--expect-sha256` with a truncated `.vi` member → `original-hash`; right container hash, wrong member hash, `.vi` of 4 bytes `RSRC` → `member-hash`; right member hash → `rsrc-truncated`; wrong member hash on a `.vit` → `unsupported-family`; wrong member hash on `x.zip` → `nested-archive`; wrong member hash on a `.vi` holding zip bytes → `nested-archive`; wrong member hash on a member of 16 MiB + 1 → `member-too-large` | reasons and exits as listed |
| M7 | **[fix]** RSRC refusal rows | for each of the 24 mutations of `rsrc_support.refusal_mutations` placed in a `.vi` member: the row's slice 5 reason, exit 2, `status` `refused`, `rsrc` `null`, `member.kind` `rsrc-binary`; `overlap_controls()` give `rsrc-block-overlap` for `shared-offset` and `inside-previous-block`, `read` for `control` and `touching`; `late_bad_range_file()` → `rsrc-block-limit`; `c8_file()` (1,045,884 bytes) → `rsrc-block-overlap` in under 5 s with `rsrcread.hashlib.sha256` not called (a block is never hashed; measured 0.01 s) | 24/24 mutations (trial 24/24) + 5 controls as listed |
| M8 | **[fix]** `usage` (`test_read_rsrc_member_cli.py`) | base arguments plus one extra at a time: `--case X`, `--locator L`, `--under /P`, `--limit 0`, `--limit 1001`, `--limit x`, `--offset -1`, `--offset x`, `--bogus`; each required option removed in turn; a bad hash form (`abc`, 63, 65 digits, a `g`); a non-integer `--member-index` | exit 1, `usage`, 18 fields, `member` `null`, `rsrc` `null`, `path` `null`, nothing on stdout but one JSON object, the container is never opened (`OpenSpy`, `tests/rsrc_support.py:548`); upper-case hex in a valid hash is not usage |
| M9 | **[fix]** paging | member with a `LIbd` payload of 450 strings: pages 200/200/50, `next_offset` 200, 400, `null`; concatenated pages equal `--limit 1000`; `--offset 450` and `9999` give `returned` 0, exit 0; `container`, `save_versions`, `blocks` identical on every page | as listed |
| M10 | **[fix]** envelope and no native claim | **every** result of M1-M9 and M11-M13 (read, refusal, `usage`, `internal`): field set `RSRC_FIELDS \| {"member"}` (18), `values` `[]`, `case` `null`, `root` `null`, `version_declaration` as above, `native.*` `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score, `limits` contains `byte scan`, `not a resolved dependency`, `may differ`; `rsrc.save_versions` keys `declarations`, `distinct_raw_hex`, `note` only | all results (#1172 spec finding 1 form: includes C8-like heavy rows) |
| M11 | **[fix]** read-only, no temp file (#1168 f2) | around every command of M1-M9: sha256 of the container unchanged, listing (names, sizes, mtimes) of the test workspace unchanged, `rsrc_support.empty_tmpdir()` (resets `tempfile.tempdir`) stays empty; one command is also run in a **subprocess** with `TMPDIR` set to an empty test directory (stays empty) and with `-B`; AST scan of `src/lvagent/` finds no `import pylavi`, `pylabview`, `inspect_vi`; `xmlmember.py` still has no `open(..., "w")`, `ZipFile.extract*`, `tempfile` | each path |
| M12 | **[fix]** docs (`test_read_rsrc_member_cli.py`) | `docs/product/cli.md` has a reading slice 7 section naming the command, this spec and its sha256, the 18-field envelope and "offsets are inside the member"; `--help` names the command and its options; the `cli.md` line "no byte is hashed or scanned twice" is absent | present |
| M13 | **[fix]** slice 1-6 unchanged | (a) the **existing** tests listed below pass untouched; (b) on a deterministic zip (`ZIP_STORED`, `date_time` 1980-01-01, entries `d/x.vi` = `build(CONTROL_BLOCKS)`, `d/p.lvproj`, `d/y.vit`; zip 846 bytes, sha256 `6ea56a8d…eb52`) with the container path replaced by `CONTAINER` before hashing, stdout sha256 and length: `read-xml-member-values --locator /Project/@LVVersion` on `d/x.vi`: exit 3, 1366 bytes, `eb9c702fe62190489490d80aa094bebff0e21606e10a1a53f3a8b4938e43437b` (same on `d/y.vit`); `read-xml-member-outline` on `d/x.vi`: exit 3, 1522, `a593d739e938d00c18ddf5f320d612f89511652f08f5ddf1e9d5b3b3542abc63`; `read-xml-member-values` on `d/p.lvproj`: exit 0, 1551, `806bbced7bbb8dfb072bfb7d9bd31119d4bb2a60b3528f86fdd2f87a61b593d5`; `read-xml-member-outline` on `d/p.lvproj`: exit 0, 2072, `05163bd0a2b7c7febce935892e975c0eb9f44d85ec232ad1fd61b205c9a430b1` (recorded from the **unchanged** code this session and reproduced on the trial); (c) `family.detect_rsrc_read("x.vit", b"RSRC")` and the other default-argument calls return the same dicts as before | 373 tests run, 0 failures (trial, with the cache), 0 skipped; 41 skipped without it (all whole methods) |

**Existing tests that prove the old commands unchanged (M13a)** — all must pass with no edit: `tests/test_read_member_refusals.py:141-157` (`KindRefusals`: `test_s10_nested_archives`, `test_s10_non_xml_members` — an `x.vi` member is still `unsupported-family`, family `rsrc-binary`, with a gap), `:247-285` (`FieldSetsAndExit`: 17 fields on usage/internal, exit 3 for `nested-archive`); `tests/test_read_member_cli.py:22-61` (17 fields of the two XML member commands, 16 of slice 1, `test_help_names_every_command`); `tests/test_read_member_values.py`, `test_read_member_keys.py`, `test_read_member_cases.py` (slice 2 success paths); `tests/test_read_outline_*` (slice 3 member outline); `tests/test_read_rsrc_cli.py:55-65` (`test_v9_slice_1_to_4_commands_keep_their_field_sets`), `:192-210` (`test_v12_*`: `read-xml-values`/`-outline` on a `.vi` and `detect_read` unchanged), `:297-325` (slice 5 `usage` rows: `--member-index` etc. on `read-rsrc-inventory` are still `usage`); `tests/test_read_rsrc_refusals.py` (V7/V8: slice 5 refusal rows and check order, incl. gap texts of `detect_rsrc_read` defaults); `tests/test_read_rsrc_compare_*.py` (slice 6). Full-suite counts above.

**Corpus tests [env]** (`test_read_rsrc_member_cases.py`; containers resolved from `actor-framework/` by the sha256 of the table in `## Measurements`; the test lists every `.vi/.ctl/.vim` entry with `zipfile`, so hashes and indices come from the test, not from the command):

| # | Test | Asserts | Exact expected |
|---|---|---|---|
| M14 | members read | for each of the 208 members the command run with the container hash, `--member-index`, `--member-path`, member hash from the test's own `zipfile` read: exit 0, `read`, 18 fields | 208/208 `read`; per container 142, 50, 12, 4; extensions `.vi` 200, `.ctl` 7, `.vim` 1; `LVSR` major 13 ×8, 14 ×41, 15 ×16, 16 ×1, 20 ×142; raw `LVSR` `13008000` 8, `14008000` 41, `15006000` 12, `15008000` 4, `16008000` 1, `20008000` 142; 200 distinct member sha256; digest of the lines `container_sha256 index path member_sha256 size blocks LVSR_raw vers4_raw\n` (208 lines, 47,781 bytes) `5e4d1cfb41a32d74ab05b2e3f6c5fc5aa3cccf0fdbc086512b71055fdd2b129c`; blocks 6,768; strings 6,884 (max 237); `trailing_bytes` 0 in 208/208 |
| M15 | pylavi agreement per member (own method; whole-test skip as above and when pylavi cannot be imported) | per member, with `Resources.load` on a copy written by the test to its own temp directory plus the replay of `Header`/`MetadataHeader`/`TypeList`/`ResourceList` offsets: block count, ordered unique type list, per-block `(type, id)`, `(offset, length)`, payload bytes; the set of `(source, id)` of `LVSR`/`vers`, their raw values and the five decoded components | 208/208 in each of the 7 quantities (count, types, ids, offset-length, payload, declaration set, raw); components 668/668; blocks compared 6,768; declarations 668; no disagreement |
| M16 | member equals disk | for each member the command's `rsrc` equals `read-rsrc-inventory` run on the same bytes written by the test to a file (`--limit 1000` both) | 208/208 equal |
| M17 | bound on members | over the 208: refused by any `rsrc-*` reason or `member-too-large` | 0; most blocks 51 (< 1024); largest block 21,163 bytes; largest hashed total (payloads + length words) 38,792, 99.94% of that member's `data_size`; largest member 39,815 bytes (< 16,777,216); every `compress_type` 8 |
| M18 | the other members of the containers | in the `.vip`: the 5 `.mnu` members (indices 168-172, RSRC magic) → `unsupported-family` (3), `family` `unknown`; in `PPL Test.zip` the 3 `.lvlibp` members (5, 7, 9) and in `lv_icon_uninstall_backup.zip` (22,852,906 bytes, sha256 `a76c6108…`) the 8 `.lvlibp` members (4, 6, …, 18) → `nested-archive` (3) with `family` `archive`; the `.lvlibp` file `Actor Framework.lvlibp` as a container → `container-invalid`; member 0 of each `.vipc` (2, `.xml`), `.docx` (2, `.xml`) and `.vsix` (2, `.vsixmanifest`) container → `unsupported-family` (3), `family` `unknown`; every one of the 554 entries of the 12 zips, asked with a wrong member hash, gives a reason other than `internal` | 5 + 3 + 8 + 1 + 6 rows as listed; 554 entries, 0 `internal` (trial, `m_m18.py`) |
| M19 | duplicates addressed by index | in `Test Harness Master.zip` the 8 members `(7,46)`, `(10,49)`, `(11,50)`, `(20,92)`, `(31,106)`, `(32,107)`, `(33,108)`, `(34,109)` (same sha256 pairwise, different path and index): each reads, `member.index` is the index asked, `rsrc.blocks` equal within a pair, and index 46 with the path of index 7 is `member-missing` | as listed |

M14-M19 prove only that the command reproduces what one independent parser says about these bytes; they do not show that a string is a dependency, that a version means anything, or that a VI saved by LabVIEW 13.0-19.x opens in LabVIEW.

## Measurements

Run from the repository root, read-only on the cache, `python3 -B`; scripts `.session/m/m_enum.py` (containers), `m_members.py` (parse, pylavi), `m_stats.py`/`m_stats2.py`/`m_digest.py` (counts), `m_trial.py`, `m_controls.py`, `m_pins.py`, `m_extra.py`, `m_big.py`, `run_trial_tests.py` (trial). **Prototype:** `rsrcread.inventory` (merged, stdlib only, reviewed in #1172) applied to the member bytes by the trial change of the appendix; **independent implementation:** pylavi `Resources.load` plus a replay of its offset classes (as `tests/test_read_rsrc_cases.py:229-272`) and `TypeLVSR`/`Typevers`. The prototype's parser is the slice 5/6 code, which was checked against pylavi on 451 disk files before; this slice's new evidence is the member path and the 208 members. The pylavi call needs a path, so the measurement script writes each member to a temporary file; the **command** does not.

**Containers** (`os.walk` of `actor-framework/` and `pylavi/`, extension or `PK\x03\x04`): 13 files, 12 zips (all with the magic) and one PE `.lvlibp`. The four with VI members:

| Container (under `actor-framework/`) | sha256 | bytes | entries | `.vi/.ctl/.vim` | `LVSR` |
|---|---|---:|---:|---:|---|
| `Builds/actor_framework_2024_for_2020-2.0.0.23.vip` | `73d702c094e3a293c641357c93d4cf474f165f7b34ae389703b9e3b0fe81d5f0` | 1,206,714 | 177 | 142 (134 `.vi`, 7 `.ctl`, 1 `.vim`) | `20008000` ×142 |
| `Documentation/Test Plan/Test Harness Master.zip` | `34b7d61d6cd82ec3f4f25e2839e070970cdda4de31242469af9557681269fe5d` | 553,417 | 111 | 50 | `13008000` ×8, `14008000` ×41, `16008000` ×1 |
| `Documentation/Test Plan/AF Debug VAN Test Harness.zip` | `d755a63c742f35c166a3b22d936aa7588647797bc4ec13efaeb29d4eee14affb` | 131,078 | 31 | 12 | `15006000` ×12 |
| `Documentation/Test Plan/PPL Test.zip` | `1174da0d93e00a33a26b8ea65155020abba2edfdab8a78b87cce807960272273` | 941,906 | 18 | 4 | `15008000` ×4 |

The other eight zips hold no `.vi/.ctl/.vim`: `Images.zip` (`141d84f5…`), `lv_icon_uninstall_backup.zip` (`a76c6108…`, 22,852,906 bytes, 19 entries, 8 `.lvlibp`), `Dependencies.vipc` (`27c8640e…`), `runner_dependencies.vipc` (`a77e8f72…`), two `.docx` (`d610ffe4…`, `68c8c543…`), two `.vsix` (`b1b8e834…`, `3192b106…`). No container has duplicate entry names, an encrypted entry, or a `.llb`.

**Members per `LVSR` major version** (208 members, 200 distinct sha256; the 8 duplicates are 8 pairs inside `Test Harness Master.zip`, same bytes, different index and path):

| `LVSR` major | members | distinct | containers | `vers` id 4 (members) |
|---|---:|---:|---|---|
| 13.0.0f0 (`13008000`) | 8 | 4 | `34b7d61d…` | `13008051` ×8 |
| 14.0.0f0 (`14008000`) | 41 | 37 | `34b7d61d…` | `14008034` ×16, `14008036` ×25 |
| 15.0.0b0 (`15006000`) | 12 | 12 | `d755a63c…` | `15006011` ×12 |
| 15.0.0f0 (`15008000`) | 4 | 4 | `1174da0d…` | `15008029` ×4 |
| 16.0.0f0 (`16008000`) | 1 | 1 | `34b7d61d…` | `16008010` ×1 |
| 20.0.0f0 (`20008000`) | 142 | 142 | `73d702c0…` | `20018007` ×142 |

Below 20.0: 66 members (58 distinct). Majors 17, 18, 19 and every version above 20 do not occur in a member. Each member has exactly one `LVSR` (id 0); `vers` ids: `(4)` in 145 members, `(4, 7, 8, 9, 10)` in 63 (each of ids 7-10 equals the `LVSR` value in 126 cases and the `vers` id 4 value in 126). **`LVSR` ≠ `vers` id 4 in 208/208 members** (disk files: 151 of 451, slice 5 spec :64); the decode (`decoded`) is pylavi's convention, as slice 5 says. Declarations 668, blocks 6,768, strings 6,884.

**Agreement with pylavi** (`m_members.py`): compared 208, pylavi errors 0, refusals 0; agreeing: block count 208/208, ordered type list 208/208, per-block `(type, id)` 208/208, `(offset, length)` 208/208, payload bytes 208/208, declaration set 208/208, declaration raw values 208/208; components (major, minor, patch, phase, build) 668/668 (`m_extra.py`). **Disagreements: none.** The member command's `rsrc` equals the disk command's `rsrc` on the same bytes in 208/208 (`m_extra.py`). Through `cli.main` the 208 reads take 0.56 s in total (each opens its container).

**Bound on members** (`m_stats.py`, `m_extra.py`, `m_trial.py`): 0 of 208 refused by `rsrc-block-limit`, `rsrc-block-overlap` or any other reason; block counts 24-51 (51: 1 member; 24: 5); largest block 21,163 bytes; the most payload+length-word bytes hashed in one member 38,792 (99.94% of its `data_size`, i.e. blocks are back to back as on disk); the most bytes scanned for strings in one member 7,341. **Member sizes:** min 4,760, median 13,735, p90 22,202, p99 34,126, max 39,815, sum 2,893,348; below 20.0 the range is 12,102-37,835. The 16 MiB bound (`MEMBER_LIMIT`, also `rsrcread.MAX_SIZE`) is 421 times the largest member; **the bound fits RSRC members**, and a high-ratio hostile member is stopped by the bounded read (slice 2 spec :153). The largest compression ratio is 6.3:1.

**Refusal controls on the trial** (`m_controls.py`, synthetic zips, all as `## Refusals`): the 24 slice 5 mutations as `.vi` members 24/24; `shared-offset` and `inside-previous-block` `rsrc-block-overlap`, `touching` and the control read; `late-bad-range` `rsrc-block-limit`; the C8 file `rsrc-block-overlap` in 0.01 s; wrong container hash `original-hash`; wrong member hash `member-hash`; truncated `.vi` with a wrong hash `member-hash`, with the right hash `rsrc-truncated`; `.vi` holding zip bytes, and names `.zip/.lvlibp/.llb`, `nested-archive` (3); `.vit`, `.mnu`, `.lvlib`, `.lvproj`, `.lvclass`, `.exe`, `.txt`, extension-less: `unsupported-family` (3) (families `rsrc-binary`, `unknown`, `lvlib`, `lvproj`, `lvclass`, `compiled`, `unknown`, `unknown`); `.vit` with a wrong member hash `unsupported-family`; 16 MiB + 1 `member-too-large`; exactly 16 MiB passes the bound (`rsrc-bad-magic` on zeros); index/name/duplicate/unsafe rows as listed; usage rows (`--case`, `--locator`, `--under`, `--limit 0/1001`, `--offset -1`) exit 1 with 18 fields; missing container exit 1. (The trial's `unsupported-family` gap texts still name `read-rsrc-inventory`: decision 8 changes that; it is the only trial difference from this spec.)

**Large container and largest member** (`m_big.py`, subprocess, cwd `/`): the 22,852,906-byte zip, member 4 (`.lvlibp`): exit 3 `nested-archive`, 0.09 s, 44,564 KiB maximum RSS; the largest member (39,815 bytes) exit 0, 0.06 s, 45,542 bytes of JSON. **Output size** (default limit 200, 208 members): median 13,889 bytes, max 45,542.

**Existing suite on the trial** (`run_trial_tests.py`): `python3 -B -m unittest discover -s tests` in the trial copy: with the cache 373 tests, 0 failures, 0 skipped (74 s); without it 373 tests, 0 failures, 41 skipped (61 s). The unchanged tree has the same counts (review #1172).

## Carried corrections

Implementation items (the implementation changes `docs/product/cli.md` anyway):

1. **#1172 f3** (Low): `docs/product/cli.md:342` says "no byte is hashed or scanned twice" about reading slice 5's bound. #1172 found it false: every payload byte is hashed again after the whole-file hash (`rsrcread.py:281` hashes the file, `:102-104` hashes each block), and `read-rsrc-compare` hashes each whole file twice (`rsrccompare.py:78` and `:116`). Replace it by: the work is bounded by the file (at most `data_size` ≤ 16 MiB payload bytes hashed once more after the whole-file hash; the string scan is linear). The slice 7 section states the same bound for a member (the member bytes are hashed once, then each block payload once). Test M12 asserts the false sentence is gone. (The same wording issue as #1168 finding 5.)
2. The slice 7 section of `cli.md` also records: the command, the spec and its sha256, the 18 fields, offsets inside the member, the `unsupported-family` meaning for this command (and that line 253 stays for `read-xml-member-*`), the no-`--case` and no-`.llb` decisions, and that no LabVIEW behaviour was checked.

**Carried, not implementation items** (the slice does not change `tests/test_read_rsrc_compare_refusals.py`): #1172 f1 `tests/test_read_rsrc_compare_refusals.py:222-258` (C8 results never go through `assert_compare_no_native_claim`); #1172 f2 `:32-43` (C6/C7 `call` checks only `TMPDIR` and input hashes, not the workspace and fixture listings and the sentinel). Both Low, no output changes. This slice's own M10 and M11 are written to avoid them (every result through the no-native-claim helper; listings and `empty_tmpdir`).

## Gaps

- **No LabVIEW was run and no meaning is claimed.** Nothing here says what any string, block or save-version declaration means in LabVIEW, that a VI saved by LabVIEW 13.0-19.x opens or runs, or that the string list is complete. Agreement with pylavi shows two readers of the same bytes agree. `LVSR` and `vers` disagree in 208/208 members; neither is named the save version; `decoded` is pylavi's convention, not an NI specification (slice 5 spec :65).
- **Corpus bias.** All 66 members below 20.0 come from three zips of one repository (`actor-framework` Test Plan archives; 58 distinct VIs; majors 13, 14, 15, 16 only). pylavi's own 27 disk VIs are 21.0-26.0 (slice 5 V5), so the only framework plus pylavi tests supply no VI below 20.0 at all. No VI of 17.x-19.x, none below 13.0 and no 32-bit/64-bit or non-Windows-saved comparison exists. **"All LabVIEW versions" is not established by this slice**; it extends reading to five more `LVSR` majors on one source.
- **`.llb`, `.lvlibp` and nested archives stay out.** No `.llb` exists in the corpus, so nothing about its layout was measured; a member named `.llb`/`.lvlibp`/`.zip` (11 `.lvlibp` members in two containers) and a `.vi` member holding zip bytes are `nested-archive`, as in slice 2. `.lvlibp` members are PE files (`MZ`) in the corpus, a compiled-output family with its own refusal.
- **Other RSRC members unread.** 5 `.mnu` members of the `.vip` start `RSRC`; pylavi accepts the extension, but the prototype did not parse them: not measured, refused by name here (`.vit`, `.ctt`, `.gbl`, `.glb`, `.mnu`).
- **Compare of two members is out** (decision 6): it would extend `rsrccompare.py` and its refusal prefixes; a later slice, or one task if the owner wants version-spanning diffs. The **XML reference inventory** (study `0258-reading-direction.md:54`, small gain) stays a later candidate.
- **The container has no size bound** (observation on slice 2, not fixed here): `xmlmember.py:138-139` reads and hashes the whole container with no `st_size` check, while slice 5 refuses a disk file above 16 MiB (`rsrcread.py:275`). Measured only on a 22.8 MB container (0.09 s, 44.6 MiB RSS); a multi-gigabyte container is not measured and would be read whole into memory. Left unchanged because the task fixes slice 2's behaviour; the owner may want a container bound before a hostile-input use.
- **No defect found in slices 1-6 that blocks this slice.** Known and unchanged: argparse accepts option abbreviations (#1172 info 6), the compare hashes each file twice (#1172 info 4, `rsrccompare.py:116`), `rsrccompare.py:55-89` copies slice 5's steps (#1172 info 5).
- **Zip-level cases not measured:** zip64, a central directory that disagrees with the local headers, a member whose declared `file_size` is smaller than its decompressed size (slice 2's bounded read covers the last; the first two rely on `zipfile`), and Unicode or non-ASCII member names (all 208 names are ASCII, 206 contain spaces).
- **Owner acceptance.** #1086 accepts no reader; this slice would be product code awaiting its own independent review and an owner decision.

**Decisions the reviewer should check:** (1) the 18-field envelope with `rsrc` equal to slice 5's and offsets inside the member; (2) no `--case`, and the measured reason (0 of 211 chain members are RSRC); (3) slice 2's container rule kept (extension **or** magic, `zipfile` decides), `.llb` out; (4) `member-too-large` at 16 MiB kept and shown to fit (0.24%); (5) no new refusal reason and `unsupported-family` decided by the member **name** before any byte is read, with member-specific gap texts and `cli.md:253` untouched for `read-xml-member-*`; (6) the check order of `## Interface` (name checks before the bounded read, member hash before the RSRC parse); (7) the claim "slice 1-6 byte-identical" rests on 373 existing tests plus five golden stdout hashes, measured on a trial copy of the source, not on the repository; (8) the container-bound observation in `## Gaps`.

**Next decision:** an independent review of this spec (recheck the pins, the 208-member counts, the 7-quantity agreement and the trial's 373-test run), then one `implementation` task for `read-rsrc-member-inventory` citing this file and its sha256.

## Appendix: the trial change (prototype used for the measurements; not product code)

Applied to a copy of `src/` (`.session/trial7/`); `rsrcread.py`, `xmlread.py`, `family.py` are unchanged in the trial.

```diff
--- src/lvagent/xmlmember.py
-from lvagent import family, xmlread
+from lvagent import family, rsrcread, xmlread
 def read_member(command, path, expect_sha256, expect_member_sha256, member_index=None,
-                member_path=None, locators=None, case_path=None, finish_read=None):
+                member_path=None, locators=None, case_path=None, finish_read=None,
+                rsrc=False, offset=0, limit=None):
-    result = new_result(command, path, member=True, outline=finish_read is not None)
+    result = new_result(command, path, member=True, outline=finish_read is not None, rsrc=rsrc)
...  _read_from_zip(..., finish_read=None, rsrc=False, offset=0, limit=None):
+    detect = family.detect_rsrc_read if rsrc else family.detect_read
-    fam = family.detect_read(info.filename, b"")
+    fam = detect(info.filename, b"")
-                        "kind": "xml-text"}
+                        "kind": "rsrc-binary" if rsrc else "xml-text"}
-    fam = family.detect_read(info.filename, member[:16])
+    fam = detect(info.filename, member[:16])
+    if rsrc:    # after the member-hash check
+        try:
+            result["rsrc"] = rsrcread.inventory(member, offset, limit)
+        except rsrcread.Refusal as refusal:
+            return _finish(result, refusal.reason, refusal.message)
+        result["status"] = "read"
+        result["message"] = "container inventory listed as stored; see limits"
+        return result, xmlread.EXIT_OK
--- src/lvagent/cli.py
 MEMBER_COMMANDS = (..., "read-xml-member-outline", "read-rsrc-member-inventory")
 RSRC_COMMANDS = ("read-rsrc-inventory", "read-rsrc-member-inventory") + COMPARE_COMMANDS
+    p = sub.add_parser("read-rsrc-member-inventory", ...)   # file, --expect-sha256, --member-index,
+                                                            # --member-path, --expect-member-sha256, --offset, --limit
+            elif args.command == "read-rsrc-member-inventory":   # before `in RSRC_COMMANDS`
+                result, code = xmlmember.read_member(args.command, args.file, args.expect_sha256,
+                    args.expect_member_sha256, args.member_index, args.member_path,
+                    rsrc=True, offset=args.offset, limit=args.limit)
```

The `limit` default reaches `read_member` from the parser (`rsrcread.DEFAULT_LIMIT`, 200); a direct caller passes it. The spec's `detect_rsrc_read(..., member=True)` texts (decision 8) replace the trial's use of the default texts.
