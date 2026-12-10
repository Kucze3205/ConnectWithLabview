# 0250 — Product specification: reader slice 2, XML values from archive members

Issue #1111, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked**; reading fidelity against a native reference **stays unverified** (no native reference exists for any case, `benchmark/cases/dev/README.md`). Numbers below were measured this session with the commands in `## Measurements`; hashes were recomputed with `hashlib` from the prepared cache (`LABVIEW_ENVIRONMENT`, `actor-framework/`) and from the repository.

**Basis.** Slice 1 spec `docs/research/0247-reading-product-spec.md` (sha256 `19dc367cf0bbcf0fbc7fa25d6488d0fcdf119fb6f0d3377f58d238af57033636`, reviewed #1092, implemented in `src/lvagent/xmlread.py`) lists archive members as a gap and as a later spec. The reading method design was accepted by #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`); that acceptance accepts no reader, tool, model or run result. The slice 1 decisions (F1: `locator-invalid` is `error`, exit 1; check order; `found: false` for absence; `native.*` fixed to `unexecuted`; `overall_reading: "unverified"`) are inherited unchanged.

**Path correction.** The task named `benchmark/scripts/check_xml_keys.py`; the file is `benchmark/challenges/check_xml_keys.py` (as in slice 1 `tests/read_support.py`). It was not changed.

## Scope

Read declared XML values at `xml-positional-path` locators from **one zip member** of a container file, for the two archive development cases:

| Case (`benchmark/cases/dev/`) | Container (relative to `actor-framework/`) | Member | Claims cited |
|---|---|---|---:|
| `project-archive-ppl.json` | `Documentation/Test Plan/PPL Test.zip` | index 2, `PPL Test/AF PPL.lvproj` | 176 |
| `class-archive-another-actor.json` | `Documentation/Test Plan/Test Harness Master.zip` | index 45, `Rescripter Test Harness/Another Actor/Another Actor/Another Actor.lvclass` | 27 |

Total 203 cited claims (the README's "about 203"). Each case has two more inventory entries (`N0001`, `N0002`) with no citation; they carry no locator and are not read (see Gaps). Locator form, value semantics (`@Attr`, `text()`, `text()/utf8-sha256`), the output object and the declared-values-only rule are exactly slice 1's; this slice adds only how the bytes are obtained and what is refused before parsing.

In scope: one-link chains (`archive_member_chain` of length 1) whose member is `.lvproj`, `.lvlib` or `.lvclass` XML text. Out of scope: nested archives, binary members (RSRC, `.vi`, `.ctl`), writing, any member other than the pinned one, other archive formats (tar, 7z, `.lvlibp`).

## Interface

Two new commands in the same package and CLI form as slice 1 (`PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout). The slice 1 commands are unchanged and keep refusing a case with a member chain (`case-mismatch`), because they read files.

1. `lvagent read-xml-member-values CONTAINER --expect-sha256 HEX --member-index N --member-path PATH --expect-member-sha256 HEX --locator LOC [--locator LOC ...]`
2. `lvagent read-xml-member-inventory CONTAINER --expect-sha256 HEX --expect-member-sha256 HEX --case CASE.json`

**Addressing.** A member is the triple `(member_index, member_path, member_sha256)` of the case record's `archive_member_chain[0]`. `member_index` is the **zero-based position in `ZipFile.infolist()` order**. Measured: index 2 is `PPL Test/AF PPL.lvproj` (the entry before it is `PPL Test/AF PPL.lvlps`) and index 45 is the `.lvclass` path above in a 111-member container; both names occur exactly once. In inventory mode the triple comes from the case; the caller still passes `--expect-member-sha256` (the case record is not trusted to pin itself) and it must equal the case's `member_sha256`, else `case-mismatch`. `--expect-sha256` is the container's hash (`container_sha256`); the case's must equal it, else `case-mismatch`. In inventory mode `artifact.sha256` of an archive case is the **member** hash (measured equal to `member_sha256` in both cases) and must equal `archive_member_chain[0].member_sha256`; every citation's `archive_member_chain` must equal `artifact.archive_member_chain` (slice 1 `load_case` lets the citation chain overwrite the artifact chain, `src/lvagent/xmlread.py:136-137`); either difference is `case-mismatch`. A chain of length 0 is `case-mismatch`; a chain of length > 1 is `nested-archive` (exit 3, the member is itself in an archive: no recursion). The case fields read are slice 1's (F2) plus `archive_member_chain` entries' `container_sha256`, `member_index`, `member_path`, `member_sha256`; never `atomic_fact`. `container_path` is echoed, not used to open anything: the caller names the file (its name may differ in a copy).

**Order of checks** (first failure wins): `CONTAINER` is a regular file (no symlink, directory) → container bytes read once into memory and hashed → family of the container (extension `.zip` or magic `PK\x03\x04`; else `container-invalid`) → container sha256 = `--expect-sha256` → case checks (inventory mode: chain length 0 → `case-mismatch`, length > 1 → `nested-archive`, then hashes, `artifact.sha256` and triple agree) → zip central directory parses → member lookup (index in range and `infolist()[index].filename == member_path`, no second entry with that name) → **path safety** of `member_path` → member kind (nested, non-XML) → member bytes read, bounded → member sha256 = `--expect-member-sha256` → then slice 1's checks on the member bytes: declared encoding, well-formedness, `LVVersion`, locators.

**Extraction is in memory only.** The container is read once (`open(..., "rb")`), hashed, and parsed with `zipfile.ZipFile(io.BytesIO(data))`, so the hashed bytes are the parsed bytes; the member is read with `ZipFile.read` into memory. No `extract`, `extractall`, temporary file or directory is created, nothing is ever written under `benchmark/`, and the container is never opened for writing. (If an implementation chooses a temporary directory instead, it must be `tempfile.TemporaryDirectory`, outside the repository, removed on every path; the test R8-S2 below fails on any file created.) Member size is bounded: refuse when `ZipInfo.file_size` exceeds 16 MiB or the decompressed read exceeds it (measured members: 5955 and 11013 bytes), so a crafted container cannot exhaust memory. An encrypted member is refused by checking `ZipInfo.flag_bits & 0x1` before any `read` (`zipfile` raises `RuntimeError`, not `BadZipFile`, for it: reviewer probe, #1112), and an implementation also maps `RuntimeError` from `read` to `container-invalid`, never to `internal`.

**Member bytes and the UTF-8 BOM.** Both members begin with a UTF-8 BOM (`EF BB BF`) before `<?xml` (measured). `DECLARED_ENCODING` (`src/lvagent/xmlread.py:24`) anchors at `<?xml`, hence the strip; `ET.fromstring` accepts the BOM. Slice 1 already strips one leading BOM before the encoding check (`read_xml`, `src/lvagent/xmlread.py:189-190`, read this session), so a BOM plus `encoding="ISO-8859-1"` is `encoding-unsupported` with no change; the member path reuses that code on the member bytes (no new BOM handling; S12 is a regression test). The member hash is taken over the bytes **with** the BOM, as the case pins them. The BOM is not part of `text()` values.

**Output.** Slice 1's object, every field present, with these changes only: `command` is the new command; `path` is the container path; `sha256` and `size` are the **container's**; a new field `member` = `{index, path, size, sha256, compress_type, kind}` (`null` before the member is read); `family` is the member's family (`lvproj`, `lvlib`, `lvclass`) once known, else the refusal's family; `case` in inventory mode adds the case's `container_sha256` and `member_sha256`. `root` and `version_declaration` describe the member. **Field sets (M2).** Slice 1 commands (`read-xml-values`, `read-xml-inventory`) output exactly the 16 fields of `FIELDS` (`tests/read_support.py:24`) and **no `member`**; the exact-set check in `assert_no_native_claim` (`tests/read_support.py:116`) passes unchanged on every slice 1 result and no slice 1 test changes. The two member commands output those 16 fields **plus** `member` (17). `new_result` (`src/lvagent/xmlread.py:31`) is shared, so it gets a keyword `member=False`; only `member=True` adds the key `member`, set to `null` until the member is read. New member tests compare against `FIELDS | {"member"}` through a new helper in `tests/read_support.py`; `FIELDS` is not edited.

**Exit codes** (slice 1 table kept except exit 3, widened below): 0 `read`; 1 `error`; 2 `refused`; 3 `refused` with a family-type reason. New reasons: error (1): none, except slice 1's `usage`, `path-not-regular-file`, `locator-invalid`, `case-invalid`, `internal`; refused (2): `container-invalid`, `member-missing`, `member-hash`, `member-ambiguous`, `member-path-unsafe`, `member-too-large`; refused (3): `nested-archive` (member is an archive, or chain length > 1), `unsupported-family` (non-XML member). Exit 3 is a **contract change**: slice 1 and `docs/product/cli.md:161` give exit 3 to `unsupported-family` only, and `_finish` (`src/lvagent/xmlread.py:65`) maps only that reason to `EXIT_UNSUPPORTED`; the implementation must change `_finish` to map `nested-archive` too, and add `nested-archive` to the exit-3 row of `docs/product/cli.md`. Slice 1 behaviour is unaffected because slice 1 never emits `nested-archive`. `locator-invalid` stays `error`/exit 1 (#1092 F1) and, as in slice 1, returns no values at all.

**Files the implementation may change** (all else, including every file under `benchmark/` and `docs/research/`, stays untouched):

- `src/lvagent/xmlmember.py` (new): the container/member checks, a function that returns member bytes or a refusal; or the same code in `src/lvagent/xmlread.py`.
- `src/lvagent/xmlread.py`: `read_xml` split so the post-hash checks (`DECLARED_ENCODING`, `ET.fromstring`, `LVVersion`, locator loop) run on bytes from either source; `new_result` gains the optional `member` key (see Field sets); `_finish` maps `nested-archive` to exit 3; `load_case` also returns each chain link's fields and `artifact.sha256`. No BOM change (already handled).
- `src/lvagent/cli.py`: `READ_COMMANDS`, `build_parser`, `main` dispatch for the two commands.
- `src/lvagent/family.py`: only if a helper for the member kind is placed there (`detect_read` is reused on the member path).
- `tests/test_read_member_*.py` (new), `tests/read_support.py` (helpers: zip builder, archive case loader). Existing `tests/test_read_*.py` and `FIELDS` do not change; the slice 1 archive-chain refusal test (`test_case_with_an_archive_chain` in `tests/test_read_refusals.py`) must keep passing unchanged.
- `docs/product/cli.md`: a "reading slice 2" section and the exit-3 row (`nested-archive`).

## Refusals

All refusals leave every file byte-identical and create no file. `FILE` below is the container.

| Reason | Exit | Status | When |
|---|---:|---|---|
| `path-not-regular-file` | 1 | error | container is a directory, symlink or missing (slice 1) |
| `container-invalid` | 2 | refused | not a zip (no `PK` magic or no central directory), truncated, encrypted member (`flag_bits & 0x1`, or `RuntimeError` from `read`), unsupported compression method, `BadZipFile`/`NotImplementedError` |
| `original-hash` | 2 | refused | container sha256 differs from `--expect-sha256` (same reason as slice 1; checked before the zip is parsed) |
| `case-mismatch` | 2 | refused | inventory mode: case `container_sha256` or `member_sha256` differs from the given hashes, `artifact.sha256` differs from the chain's `member_sha256`, a citation chain differs from the artifact chain, or the case has no chain (length 0); a chain of length > 1 is `nested-archive` |
| `member-missing` | 2 | refused | `member_index` out of range, or the entry at that index has a different name than `member_path` |
| `member-ambiguous` | 2 | refused | more than one entry has `member_path` |
| `member-path-unsafe` | 2 | refused | `member_path` is absolute, has a `..` segment, a backslash, a drive letter or `:`, a NUL, an empty segment, or ends in `/` (directory entry); checked on the name found in the archive, not only on the argument |
| `member-too-large` | 2 | refused | member exceeds the 16 MiB bound |
| `member-hash` | 2 | refused | member sha256 differs from `--expect-member-sha256` |
| `nested-archive` | 3 | refused | member name ends `.zip`/`.lvlibp`/`.llb`, or member bytes start with `PK\x03\x04` (no recursion; also a case chain of length > 1, checked before the hashes: a member that is itself inside an archive is a nested archive, not a case inconsistency) |
| `unsupported-family` | 3 | refused | member is not `.lvproj`/`.lvlib`/`.lvclass` or starts with `RSRC` magic: `family.detect_read` on the member path and its first bytes, slice 1 gap text |
| `not-well-formed`, `encoding-unsupported`, `unknown-save-version` | 2 | refused | slice 1 meaning, on the member bytes |
| `locator-invalid`, `case-invalid`, `usage`, `internal` | 1 | error | slice 1 meaning |

The NUL check cannot be reached through `zipfile` names (it truncates at NUL, #1112 I1) and the backslash case holds on POSIX only (`zipfile` rewrites `\` to `/` when `os.sep` is `\`); both rules stay as defence and S9 is a POSIX test. `unsafe member path` is refused even though the in-memory design never writes a path: the name is an input from an untrusted container, it is echoed in output, and the rule keeps a later temp-directory implementation safe. The path-safety check comes before the member kind check so an unsafe name never reaches `family` detection.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root. Stdlib only, no network. Tests marked **[env]** need `LABVIEW_ENVIRONMENT` and skip as a whole without it (the helper `skipTest`s with the reason when it is unset or a container or member hash differs from the case; never a faked pass). The others build small zips in a temporary directory with `zipfile` and need no cache. Expected values come from the case files and from `benchmark/challenges/check_xml_keys.resolve` with `utf8-sha256` hashed in the test, never from `lvagent`.

| # | Test (file) | Asserts | Expected count |
|---|---|---|---|
| S1 | **[env]** ppl member inventory (`tests/test_read_member_cases.py`) | `read-xml-member-inventory` on `PPL Test.zip`, `project-archive-ppl.json`: exit 0, `family` `lvproj`, `member.index` 2, 176 `values` all `found: true` and equal to `atomic_fact.value` by the test; 132 `@Attr` + 44 `text()` leaves | 176/176 |
| S2 | **[env]** class member inventory (same file) | same on `Test Harness Master.zip`, `class-archive-another-actor.json`: `family` `lvclass`, index 45, 27 values: 21 `@Attr`, 4 `text()`, 2 `text()/utf8-sha256` | 27/27 |
| S3 | **[env]** per-case counts and total (same file) | S1 and S2 counts are asserted per case, plus the sum; `N0001`, `N0002` (no citation) are absent from `values` in both | 176, 27, 203 |
| S4 | **[env]** resolver agreement (`tests/test_read_member_keys.py`) | for both members, every cited locator through `check_xml_keys.resolve` on the member parsed by the test itself equals the tool's value (the independent-resolver check measured below) | 176/176 and 27/27 |
| S5 | **[env]** same bytes as slice 1 (same file) | the member extracted by the test to a `tempfile.TemporaryDirectory` outside the repo (outside the repo) and read with slice 1 `read-xml-values` gives the same `values` as `read-xml-member-values` | 176 and 27 identical entries |
| S6 | member-values mode (`tests/test_read_member_values.py`) | on a synthetic zip holding a repository-derived `.lvproj` (copy of `benchmark/real-project-0107/original.lvproj`, sha256 `1d5e140d…2dcf`) at index 1 after a decoy entry: addressed by index+path+hashes, values equal the file values; never skips | 5 locators |
| S7 | refusals, hashes (`tests/test_read_member_refusals.py`) | wrong container hash → `original-hash` (2); wrong member hash → `member-hash` (2); case with another `container_sha256` or `member_sha256` → `case-mismatch` (2); chain of length 2 → `nested-archive` (3); chain of length 0, or `artifact.sha256` ≠ member hash → `case-mismatch` (2) | 6 |
| S8 | refusals, member addressing (same file) | index out of range → `member-missing`; name at index differs → `member-missing`; two entries with the same name → `member-ambiguous`; all exit 2 | 3 |
| S9 | refusals, path safety (same file) | zip entries named `../x.lvproj`, `/abs.lvproj`, `a\b.lvproj`, `C:x.lvproj`, `dir/` → `member-path-unsafe` (2) | 5 |
| S10 | refusals, kind (same file) | member `inner.zip` and a member `x.lvproj` whose bytes start `PK\x03\x04` → `nested-archive` (3); member `x.vi` with `RSRC\r\n`, `x.txt` → `unsupported-family` (3) | 4 |
| S11 | refusals, container (same file) | a non-zip file, a truncated zip, a member with the encrypted flag (fixture: `ZipFile.writestr` drops `flag_bits` 0x1 set on a `ZipInfo`, so the test builds a normal zip and patches bit 0 of the flag field in both the local header and the central directory entry; the reviewer probe then read `RuntimeError`), a directory and a symlink as container → `container-invalid` (2), `container-invalid`, `container-invalid`, `path-not-regular-file` (1) ×2 | 5 |
| S12 | member bound and BOM (same file) | a member whose `file_size` is above 16 MiB → `member-too-large`; a BOM + `encoding="ISO-8859-1"` member → `encoding-unsupported`; a BOM member with UTF-8 reads and `values` carry no `﻿` | 3 |
| S13 | invalid locator (same file) | `[0]` and a wrong root in member mode → `error`, `locator-invalid`, exit 1, `values: []` (#1092 F1) | 2 |
| S14 | no key peeking (`tests/test_read_member_values.py`) | a copy of a case whose every `atomic_fact.value` is `"X"` gives byte-identical `values` (on the synthetic zip of S6 with a case built from the repository `project-ppl.json`'s locators) | 1 |
| S15 | read-only and no extraction (same file) | sha256 of container and case, and a directory listing of the test workspace and of `benchmark/` (names, sizes, mtimes), unchanged after every command; the spawned command runs with `TMPDIR` set to a test-owned empty directory that must stay empty (no `gettempdir()` listing: other processes write there); no file created | each success and refusal path of S6-S13 |
| S16 | no native claim (same file) | in every result of S1-S14: `native.*` `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score | all results |
| S17 | CLI contract (`tests/test_read_member_cli.py`) | spawned from the repo root: one JSON object with every slice 1 field plus `member` (member commands: field set `FIELDS | {"member"}`; slice 1 commands: `FIELDS` exactly), `--help` names the two new commands and the slice 1 ones, `tests/test_cli.py` and slice 1 tests still pass | 2 commands |
| S18 | slice 1 unchanged (existing `tests/test_read_refusals.py`) | `read-xml-inventory` with an archive-chain case is still `case-mismatch` (2) | existing test |

Per-case measured basis for S1-S5: 176 claims for the project (132 attribute, 44 text, 0 fingerprint) and 27 for the class (21 attribute, 4 text, 2 fingerprint). Counts only: matching the author's inventory is not verification; no independent key exists for these two cases (`independent_checker.status` is `pending` in both).

Passing S1-S18 proves only that the tool reproduces declared XML values at supplied locators from hash-verified zip members and refuses what it cannot read. It is not a reading benchmark trial, not a score and not a quality measure.

## Measurements

Run this session from the repository root, read-only; the scripts lived in `/tmp/m/` and are **not committed** (this task may change only this file); they are about 40 lines each: open the zip, hash container and member, compare to the case chain, resolve every cited locator with `check_xml_keys.resolve`, and compare to `atomic_fact.value`. The cited resolver is the unchanged `benchmark/challenges/check_xml_keys.py` (`resolve`) with the `utf8-sha256` leaf hashed in the script.

```sh
python3 -B /tmp/m/measure.py     # container/member hashes, structure, resolver agreement
python3 -B /tmp/m/measure2.py    # case sha256, uncited entries, independent resolver, slice 1 on extracted bytes
```

| Item | `project-archive-ppl` | `class-archive-another-actor` |
|---|---|---|
| Container sha256 (equals case pin) | `1174da0d93e00a33a26b8ea65155020abba2edfdab8a78b87cce807960272273`, 941906 bytes | `34b7d61d6cd82ec3f4f25e2839e070970cdda4de31242469af9557681269fe5d`, 553417 bytes |
| Zip members / `testzip()` | 18 / `None` | 111 / `None` |
| Member at `member_index` | 2: `PPL Test/AF PPL.lvproj` | 45: `Rescripter Test Harness/Another Actor/Another Actor/Another Actor.lvclass` |
| Name occurrences / duplicate names / unsafe names / nested `.zip` entries | 1 / 0 / 0 / 0 | 1 / 0 / 0 / 0 |
| Member sha256 (equals case pin) | `7ecf560d8a3d43568a02882feb8a9c646a5c3093a9d200dee451974d14628feb`, 5955 bytes | `376bb88ac91d8d323c4a4ba7cb9051e56941fe41ca805a8b7f616c5f3245c47b`, 11013 bytes |
| Compression, flag bits, BOM | deflate (8), 0, BOM present | deflate (8), 0, BOM present |
| Root, `LVVersion` | `Project`, `15008000` | `LVClass`, `14008000` |
| Chain length | 1 | 1 |
| Inventory entries / cited claims / uncited | 178 / 176 / 2 (`N0001`, `N0002`) | 29 / 27 / 2 (`N0001`, `N0002`) |
| Leaves | 132 `@Attr`, 44 `text()`, 0 fingerprint | 21 `@Attr`, 4 `text()`, 2 `text()/utf8-sha256` |
| Independent resolver agrees with inventory value | **176/176** | **27/27** (total 203/203) |
| Slice 1 reader on the member bytes written to a temp file outside the repo | status `read`, exit 0, 176/176 equal | status `read`, exit 0, 27/27 equal |
| Case file sha256 | `cc7d7e57f23c392d1a543f153e80267935ddf86d22ee93fdf682b64053510ecf` | `208bd8aeee53f7f8405825d45e6dbed19c70579775f93789150f0a0d6d3964ab` |

`check_xml_keys.resolve` supports `@Attr` and `text()` only; the 2 fingerprint claims were hashed in the script (`hashlib.sha256(text.encode("utf-8"))`), as slice 1's tests do. The numbers are agreement with the author's inventory, "author preparation" that still awaits independent original-source checking (`benchmark/cases/dev/README.md`).

## Corrections 0251

Issue #1118, review #1112 (spec sha256 before: `39d4130870e877e5d69de98701e1012d453b45b83303b87acf8e8bef031fadf7`). Only this file changed; no measured number was re-measured or changed. Code citations were read in the current `src/` and `tests/`.

| Finding | Outcome | New spec text |
|---|---|---|
| M1 | CORRECTED | chain length 0 → `case-mismatch` (2); length > 1 → `nested-archive` (3). Edited in Addressing, Order of checks, refusal rows `case-mismatch`/`nested-archive`, S7 |
| M2 | CORRECTED | `**Field sets (M2).**` in Output: slice 1 = the 16 `FIELDS`, no `member`, `tests/read_support.py:116` check passes unchanged; member commands = 16 + `member`; `new_result(member=False)`; conditional in Files removed |
| L1 | CORRECTED | encrypted member: `flag_bits & 0x1` check and `RuntimeError` mapped to `container-invalid`; S11 fixture patches both headers |
| L2 | CORRECTED | BOM premise replaced: slice 1 already strips it (`xmlread.py:189-190`); S12 is a regression test |
| L3 | CORRECTED | Addressing: `artifact.sha256` is the member hash and must equal `member_sha256`; citation chains must equal the artifact chain, else `case-mismatch` |
| L4 | CORRECTED | Exit codes: exit 3 widening is a contract change; `_finish` (`xmlread.py:65`) edit and `docs/product/cli.md` exit-3 row listed |
| L5 | CORRECTED | S15 uses a test-owned `TMPDIR` that must stay empty |
| I1 | CORRECTED (note) | NUL rule unreachable and backslash case POSIX-only: stated after the refusal table; rules kept as defence |
| I2 | CORRECTED | "pytest-style temp dir" replaced by `tempfile.TemporaryDirectory` |

No LabVIEW was run; no LabVIEW behaviour is claimed and reading fidelity stays unverified.

## Gaps

- **No LabVIEW, no native reference.** Nothing here establishes LabVIEW behaviour; reading fidelity against a native reference stays unverified for both cases (native slots, `benchmark/cases/dev/README.md`). `LVVersion` `15008000`/`14008000` are declarations, not save-version authority.
- **Inventory agreement is not verification.** 203/203 equal the author's inventory; independent checker status is `pending` in both cases and no independent key exists (the independent keys of `benchmark/challenges/README.md` cover other cases only).
- **Locator-fed reading.** The tool resolves locators it is given; choosing which to read (a reader model) is the unmeasured part, as in slice 1. No adapter, run or score exists.
- **Two uncited inventory entries per case** (`N0001`, `N0002`): not read and not examined here; they are not among the 203.
- **One-link chains only.** Nested archives, `.llb`, `.lvlibp`, tar and 7z are refused, not read; whether other corpora need them is unmeasured. Only a deflate member of a standard zip was tested (measured); stored and other methods rely on `zipfile`.
- **Decompression bound.** 16 MiB is a design choice (measured members are ≤ 11 KiB), not derived; a hostile high-ratio member is bounded by the read limit, not by the declared `file_size` alone.
- **Index convention.** Zero-based `infolist()` order is measured on two containers and is what the case records use; the cases do not state the convention, so the implementation refuses on a name mismatch rather than trusting the index.
- **Case records are author preparation** pinned by the generator `benchmark/scripts/dev_cases.py`; changing them is owner-gated and out of this slice.
- Slice 1 gaps stand: binary VI reading, other XML families and save versions, encoded genealogy and parent-link payloads, native rows (#169), R26/R29, absent thresholds, scoring and runs (`docs/research/0247-reading-product-spec.md`, `## Gaps`).

**Next decision:** independent review of this spec (recheck hashes, the 203/203 run and the refusal list; cross-family), then one `implementation` task for the two commands citing this file and its sha256.
