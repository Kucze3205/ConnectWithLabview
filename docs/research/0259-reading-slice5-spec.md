# 0259 — Product specification: reader slice 5, binary RSRC inventory (`read-rsrc-inventory`)

Issue #1153, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked or claimed**; reading fidelity against a native reference **stays unverified** (no native reference exists for any case, `benchmark/cases/dev/README.md`). Every number below was measured this session on the prepared cache (`LABVIEW_ENVIRONMENT`: `actor-framework` commit `371c631c16155d88f02be11a953e4964d7452fd8`, `pylavi` commit `35d2a0318f71dcb87bb9c431dc00700ee6b9fb75`) and on the in-repo owner fixtures, with Python run as `python3 -B`. The scripts are in `.session/m/` and are not committed (this task may change only this file); the algorithm they implement is the appendix. The command is **not implemented**: the numbers come from a prototype, not from a product command.

**Basis.** The reading method design was accepted by owner merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`, line 163; protocol sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0`). That section accepts the design only: "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result" (`benchmark/protocol.md:188`). This spec builds on:

| Document | sha256 | State |
|---|---|---|
| direction study `docs/research/0258-reading-direction.md` | `4c2a9ee7ea2af338630e0ed67a72a568ad2a0e1c61ad7be78b4eabdf6149449f` | #1150; ranks this slice first (`First:` line, :58; scope :52) |
| slice 4 spec `docs/research/0256-reading-slice4-spec.md` | `649b9e7a3dd606b1efb480d5c3b077b8477e6b2c3f32604dbfc7bc608c13b52c` | the envelope, refusal and test form inherited here; slices 1-3 specs `0247` (`19dc367c…3636`), `0250` (`1ce21a94…a333`), `0253` (`7cec3e6d…9ee5`) |
| `src/lvagent/family.py` / `src/lvagent/cli.py` | `cf3102ff614bf8626546e483fe486b917fb5327667b5876b365d0ea56ed18aa7` / `ab9b5983b72dfb0450915b6ff940d1a3e2759b0cadd78c28fa71b561107bc43c` | merged slices 1-4; RSRC refusal at `family.py:72-75` |
| `docs/research/poc/inspect_vi.py` | `867698cb6b9dcef3319ab5c645a5be5e0501fa90d3fc05cacd988d56c3d0c28f` | research container parser (`rsrc_resources`, :29-52); not product code, not imported |

Slice 1-4 decisions are inherited unchanged where they fit: the 16-field result object with `native.*` fixed to `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified` (never `correct`), declared values only, `value_limit` 128, `preview_length` 40, paging (`--offset`, `--limit`, default 200, cap 1000), exit codes 0/1/2/3, check order (path, family, hash, then content) and refusal reasons. The `read-xml-*` commands refuse RSRC files exactly as before (measured: golden hashes in V12).

## Scope

**Problem.** Slices 1-4 read XML artifacts only; `.vi`, `.ctl` and `.vim` files are refused (`family.py:72-75`, `RSRC_READ_GAP`), yet three of the four goal tasks (`goal/goal.md:27`) need data inside them (study :13-16). Slice 5 reads, for **one** RSRC file, what is readable offline without decoding any LabVIEW data type: the container, the block table, the declared save versions and the clear-text names.

**In scope.** One new read-only command, `read-rsrc-inventory FILE --expect-sha256 HEX [--offset N] [--limit N]`, for `.vi`, `.vim`, `.ctl`. Per file it reports: (a) container header fields; (b) per block `type`, `id`, `offset`, `length`, `sha256`; (c) **every** declared save-version value (`LVSR` and each `vers` block, raw hex and decoded form, with block id and file offset), asserting no single "the" save version; (d) clear-text strings of `LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL`, `STRG` with block, id and file offset, produced by a **byte scan** and labelled as declared strings, not resolved dependencies.

**Out of scope.** Heap, diagram, connector pane and type decoding (`BDHb`, `FPHb`, `VCTP`, `CONP`, `CPC2`, `DTHP`); resolving a name to a file or a library member; compile status, run behaviour; zip/`.vip`/`.llb` member mode (Gaps); other RSRC extensions (`.vit`, `.ctt`, `.llb`, `.mnu`, ...); writing or editing any binary VI (`docs/research/poc/edit-readiness.md`); native semantics.

**What the measurements say (details in `## Measurements`).** On 451 distinct files (415 + 27 corpus files, the 8 owner VIs and the unpinned Save As control) the prototype parses 451/451 and the pinned pylavi `Resources.load` parses 451/451; block count, ordered type list, per-block id, offset, length and payload bytes agree for 451/451 files (16,739 blocks). `LVSR`/`vers` raw values agree for 2146/2146 declarations; component decode for 2146/2146. The two declarations **disagree** inside the same file in 151 of 451 files (`LVSR` versus `vers` id 4), so the command reports both. Strings: 11,538 scanned strings in the corpus, 0 in the eight owner VIs; two independently written scans agree on every block; the scan is checked against an exact layout on `LIBN` (367/367) and `TITL` (31/31).

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent read-rsrc-inventory FILE --expect-sha256 HEX [--offset N] [--limit N]
```

`--offset` (integer ≥ 0, default 0) and `--limit` (integer 1..1000, default 200) page the **string list only**; the container, save versions and block list are always complete. There is no `--case`, `--locator`, `--under`, `--member-*` option (each is `usage`, exit 1). The file is opened for reading only, read once into memory, never written, no temporary file; the command makes no network call and never imports pylavi, pylabview or `inspect_vi.py`.

### Check order (first failing check decides)

1. argument parsing: `usage` (1).
2. `os.lstat`: not a regular file (symlinks and directories refused): `path-not-regular-file` (1).
3. `st_size` greater than 16 MiB (16,777,216): `file-too-large` (2), before any read; `size` is set, `sha256` is `null`. (Largest measured file: 73,239 bytes.)
4. read the bytes; compute `sha256` and `size`.
5. family: `family.detect_rsrc_read` (below); not supported: `unsupported-family` (3) with `gap`.
6. `sha256` differs from `--expect-sha256` (case-insensitive): `original-hash` (2).
7. container parse (`rsrc-*` rows of `## Refusals`), in the order of the rows.
8. the inventory is built from the parsed blocks; it cannot fail.

### Family detection (the only change to existing behaviour: an addition)

`family.py` gains `detect_rsrc_read(path, head)`; `detect_read`, `detect`, `RSRC_READ_GAP` and every `read-xml-*` path stay **byte-identical** (V12). `detect_rsrc_read` returns `family: "rsrc-binary", supported: True, gap: None` when the extension (case-insensitive) is `.vi`, `.vim` or `.ctl` (whether or not the bytes start with `RSRC`: a `.vi` that does not is refused later by `rsrc-bad-magic`, as `detect` already classifies by extension). It returns `supported: False` with a new `gap` text otherwise: for RSRC magic or an RSRC extension with another extension (`.vit`, `.ctt`, `.llb`, `.gbl`, `.glb`, `.mnu`, ...) the text says only `.vi`, `.vim` and `.ctl` were measured; for every other family (`lvproj`, `lvlib`, `lvclass`, `compiled`, `unknown`) it names `read-xml-*` or says the family is not an RSRC VI, and `family` is the value `detect_read` returns.

### Result object

Slice 1's object (the 16 fields, `new_result` of `src/lvagent/xmlread.py`) plus one field, **`rsrc`** (17 fields), `null` unless `status` is `read`. `values` is `[]`, `case` `null`, `root` `null`, `version_declaration` `{"attribute": null, "value": null, "authority": "declaration-only"}` (the XML `LVVersion` does not exist here; the declarations are in `rsrc.save_versions`), `native.*` exactly slice 1's seven keys with the same values (`unexecuted`; `save_version` `unverified`), `overall_reading` `unverified`, `gap` `null` on success, `limits` = "No LabVIEW was run. The inventory lists container fields, block checksums, save-version declarations and clear-text strings found by a byte scan. A string is not a resolved dependency, a class or library membership, a connector, a type or behaviour; the list is not known to be complete. The declared save versions LVSR and vers may differ and neither is verified." (implementation may reflow; V9 asserts the words `byte scan`, `not a resolved dependency`, `may differ`).

`rsrc` has the keys, in this order:

- **`container`**: `file_type` (4 chars, `LVIN`/`LVCC` in the corpus), `creator` (`LBVW`), `format_version` (3), `data_offset`, `data_size`, `metadata_offset`, `metadata_size`, `trailing_bytes` (`size − metadata_offset − metadata_size`; 0 in 451/451 files), `type_count`, `block_count`.
- **`save_versions`**: `declarations` (list, in block order, one per `LVSR` or `vers` block with at least 4 payload bytes: `{"source": "LVSR"|"vers", "id", "offset", "raw_hex", "decoded"}`; `offset` is the file offset of the first payload byte, `raw_hex` the first big-endian UInt32 as 8 lowercase hex digits), `distinct_raw_hex` (sorted list of the different `raw_hex` values) and `note` (fixed text: "declarations as stored in the file; LVSR and vers may differ and neither is verified as the version LabVIEW saved with"). There is **no** field that names one declaration as the save version, and no `agree` flag.
- **`blocks`**: every block in table order: `{"type", "id", "offset", "length", "sha256"}`. `offset` is the file offset of the first payload byte (after the 4-byte length word), `length` the payload length, `sha256` of exactly those bytes. `type` is the four bytes decoded as Latin-1. At most 1024 blocks (row `rsrc-block-limit`).
- **`strings`**: the paged string list, with slice 3's paging keys: `total_entries`, `offset`, `limit`, `returned`, `next_offset` (`null` after the last page), `value_limit` (128), `preview_length` (40), `long_values`, `omitted` (`strg_unusable`, `non_ascii_candidates`) and `entries`.

### Save-version rule (decision)

1. **Report every declaration, name its source, assert none.** The two sources are `LVSR` (the case's `save_version` reads its first UInt32 at file offset 80, `benchmark/cases/dev/vi-actor-core-native-gap.json`) and the `vers` blocks. Measured: in all 451 files there is exactly one `LVSR` (id 0) and a `vers` id 4; 311 files also have `vers` ids 7, 8, 9, 10 (each value equals the `LVSR` value or the `vers` id 4 value); `LVSR` and `vers` id 4 differ in 151 of 451 files. Choosing one would hide that; the study (:36, :62) flagged the disagreement.
2. **Naming.** `raw_hex` is the bytes as stored (8 hex digits, `20008000`). `decoded` is `MAJOR.MINOR.PATCH` + phase letter + build, from the nibble layout of pylavi's `Version` (`pylavi/data_types.py:657-830`, which I read): major = (bits 31-28)·10 + bits 27-24; minor = bits 23-20; patch = bits 19-16; phase = bits 15-13 (1 `d`, 2 `a`, 3 `b`, 4 `f`, otherwise `{n}`); build = bit 12 · 1000 + bits 11-8 · 100 + bits 7-4 · 10 + bits 3-0. Examples: `20008000` → `20.0.0f0`; `20018007` → `20.0.1f7`; `26118001` → `26.1.1f1`. The decode is pylavi's convention, not an NI specification; the raw hex is the authority of what the file holds.
3. **No other `vers` field is decoded** (language, text, name).
4. **`native.save_version` stays `unverified`.** A declaration is what the file says, not the version LabVIEW would report. One observation, not a rule: the eight owner VIs were authored with LabVIEW 26.1.1f1 (author claim, `docs/research/poc/pair/fixtures/authoring.md`); their `vers` id 4 reads `26118001` (`26.1.1f1`) and their `LVSR` reads `26008000` (`26.0.0f0`). The tool does not use this to prefer a source.

### String rule (decision): a byte scan, not a decode

**Source.** No repository file and no public description that I read decodes the linker record layouts (`LIvi`, `LIbd`, `LIfp`, `LIBN`): `0002-coverage.md:104,121` and study :37 stand, and `LVparts-source.txt` (pylabview `LVparts.py`, pinned in `docs/research/poc/source-provenance.json`) and pylavi do not cover them (pylavi decodes `LVSR`, `vers`, `BDPW` and its path types only, `0002-coverage.md:77-80,104`). The prepared environment holds only the two checkouts and the three saved pylabview files; I read no pylabview linker-block description and looked nowhere outside the prepared environment. The string rule is therefore **a scan, specified byte by byte, and its output is labelled `pascal-scan`**. It was derived from the bytes of `Actor Core.vi` (`LIbd` holds `\x1eMessage Priority Queue.lvclass\x13Priority Dequeue.vi\x00PTH0…`: a one-byte length followed by that many ASCII bytes) and checked as described in `## Measurements`; nothing in it claims to be the record layout.

**Rule `pascal-scan`** (blocks `LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL`; all ids; payload bytes only). Walk the payload with index `i` from 0. Let `n = payload[i]`. If `n ≥ 4`, `i + 1 + n` does not exceed the payload length, and every byte `payload[i+1 .. i+n]` is in `0x20..0x7E`, emit a string: `text` = those `n` bytes as ASCII, `offset` = file offset of `payload[i+1]` (block `offset + i + 1`), `length` = `n`; continue at `i + 1 + n`. Otherwise continue at `i + 1`. No other byte is read as part of a string; tags such as `LVIN`, `PTH0`, `IUVI` are not emitted (they are not length-prefixed).

**Rule `u32-text`** (block `STRG`, all ids). If the payload has at least 4 bytes and its first big-endian UInt32 `d` satisfies `0 < d ≤ payload length − 4` and the `d` bytes after it decode as strict UTF-8, emit one string: `text` = that text, `offset` = block `offset + 4`, `length` = number of code points. Otherwise count the block in `omitted.strg_unusable` and emit nothing.

**Entries** (slice 3's value convention; `value_limit` 128): `{"block", "id", "offset", "length", "rule", "text"}`; a text longer than 128 code points is `"text": null` plus `"preview"` (first 40 code points) and `"utf8_sha256"` (of the UTF-8 text). Order: block table order, then increasing offset. `omitted.non_ascii_candidates` counts, over the five `pascal-scan` blocks, the offsets `i` with `n ≥ 4`, `i + n` within the payload, all `n` following bytes `≥ 0x20` and not `0x7F`, and at least one `≥ 0x80`: strings that a byte scan with another encoding might read, counted, never emitted (measured 46 in 415 files, 0 elsewhere).

**Reasons.** (1) `0x20..0x7E` and a length byte are what the measured names look like (all `.vi`/`.ctl`/`.lvclass`/`.lvlib` names in the corpus); (2) the minimum 4 equals the shortest possible `x.vi`; shorter titles are a gap (none of the 31 `TITL` blocks is shorter, `TITL_short(<4)` 0); (3) requiring the length byte avoids the glue that a plain run scan produced (`Stop.viPTH0`, `lib Abstract Icon …`, measured in `.session/m` while choosing); (4) printable length bytes (names of 32 or more characters, e.g. `' Error Cluster From Error Code.vi'`) are handled because the walk consumes the length byte as a length first.

**Completeness has no reference.** A string being listed says nothing about whether it is a callee, a conditional callee or a declaration; a callee may be absent (stored in a form the scan does not read, or in a block that is not scanned). The agreement checks in `## Measurements` establish that two scans agree and that the scan equals an exact layout on three smaller blocks, not that the list is complete.

### Paging and size bound

Only `strings.entries` is paged. Measured output (`json.dumps(indent=2)`, `{"rsrc": …}` only): median 11,849 bytes, largest 47,069 bytes at the default limit; the file with the most strings has 295 (2 of 415 corpus files exceed 200); at `--limit 1000` that file is 60,771 bytes. The block list is bounded by 1024 entries (measured maximum 51). An `--offset` at or beyond `total_entries` is an empty page (exit 0), as slice 3.

### Archive and LLB member mode: out

Reason: this slice measures disk files; a member variant needs slice 2's member checks and its own tests, and the study put it at +1 session (:52). It is cheap to add later: `xmlmember.read_member` already takes a `finish_read` callable. Measured now, outside the spec's required set (`.session/m/m8.py`): 12 zip containers in the checkout hold 208 `.vi/.ctl/.vim` members; the prototype parses 208/208 and pylavi `Resources.load` loads 208/208 with equal block counts; their `LVSR` values include `13008000` ×8, `14008000` ×41, `15006000` ×12, `15008000` ×4, `16008000` ×1, `20008000` ×142. These are the only files in the corpus below 20.0, so a member variant would extend coverage by version.

### Files the implementation may change

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`.

- `src/lvagent/rsrcread.py` (new): container parse, version decode, string scans, `read_rsrc_inventory(command, path, expect_sha256, offset, limit)` returning `(result, exit_code)`; stdlib only; no import of pylavi, pylabview or `inspect_vi`.
- `src/lvagent/family.py`: add `detect_rsrc_read` and its gap texts; no other line.
- `src/lvagent/xmlread.py`: only `new_result` gains an `rsrc=False` parameter that adds the key `rsrc` (like `member`/`outline`) and `_finish` reuse; every existing result unchanged.
- `src/lvagent/cli.py`: the subparser, `READ_COMMANDS`/usage path, dispatch.
- `tests/test_read_rsrc_cases.py`, `tests/test_read_rsrc_refusals.py`, `tests/test_read_rsrc_cli.py` (new), `tests/rsrc_support.py` (new: the synthetic builder of the appendix and helpers; `tests/read_support.py` `FIELDS`, `assert_no_native_claim` untouched).
- `docs/product/cli.md`: a "reading slice 5" section.

## Refusals

Slice 1-4 reasons and exit codes are reused where they fit; every refusal creates no file and has `rsrc: null`.

| Reason | Exit | Byte-level trigger |
|---|---:|---|
| `usage`, `internal` | 1 (error) | slice 1 meaning; `usage` also for `--case`, `--locator`, `--under`, `--member-*`, a missing `--expect-sha256`, a bad hash form, bad paging (`--limit 0`, `1001`, `--offset -1`, `x`) |
| `path-not-regular-file` | 1 (error) | slice 1 meaning (missing path, directory, symlink) |
| `unsupported-family` | 3 | slice 1 meaning, from `detect_rsrc_read`: extension not `.vi`/`.vim`/`.ctl`, or a non-RSRC family; `family` and `gap` set; before the hash check |
| `original-hash` | 2 | slice 1 meaning, after the family check, before any container byte is read |
| **`file-too-large`** (new) | 2 | `st_size > 16,777,216`; checked before reading; `size` set, `sha256` `null` |
| **`rsrc-truncated`** (new) | 2 | fewer than 32 bytes |
| **`rsrc-bad-magic`** (new) | 2 | bytes 0-3 are not `RSRC` or bytes 4-5 are not `0D 0A` |
| **`rsrc-unknown-version`** (new) | 2 | big-endian UInt16 at bytes 6-7 is not 3 |
| **`rsrc-bounds`** (new) | 2 | with header fields `meta_off` (16), `meta_size` (20), `data_off` (24), `data_size` (28), all UInt32: `data_off ≠ 32`, or `data_off + data_size ≠ meta_off`, or `data_size % 4 ≠ 0`, or `meta_off + meta_size >` file length, or `meta_size < 68`, or the 32 bytes at `meta_off` differ from bytes 0-31 |
| **`rsrc-table`** (new) | 2 | at `meta_off + 32` the five UInt32 are not `?, ?, 32, 52, names_off` with `names_off ≤ meta_size` (the first two are not checked); or the type count (UInt32 at `meta_off + 52`, plus 1) exceeds `(meta_size − 56) / 12`; or a type's table offset is not strictly greater than the previous one; or a resource table (`meta_off + 52 + list_offset`, `count × 20` bytes) starts before the end of the type list or ends after `meta_off + meta_size` |
| **`rsrc-block-range`** (new) | 2 | a block's length word (at `32 + data_offset_of_entry`) lies outside `[32, meta_off)` or its payload end exceeds `meta_off` |
| **`rsrc-block-limit`** (new) | 2 | total block count over all types exceeds 1024 |

No refusal for an unusual save version, an unknown `file_type`, a duplicated `(type, id)`, trailing bytes after the metadata, or an `LVSR`/`vers` shorter than 4 bytes (it is not listed in `declarations`; the block is still in `blocks`). The XML reasons (`not-well-formed`, `encoding-unsupported`, `unknown-save-version`, `locator-invalid`, `case-*`, `member-*`, `under-not-found`, `nested-archive`) do not occur. None of the new reasons is in `ERROR_REASONS` or `UNSUPPORTED_REASONS`, so they exit 2 by the default rule.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. Tests marked **[env]** need the prepared cache and call `self.skipTest(...)` **as a whole** when `LABVIEW_ENVIRONMENT` is unset, an artifact hash differs from its case, or (for pylavi tests) `pylavi` cannot be imported from the cache: they never skip subtests and then assert a total. Tests marked **[fix]** use only in-repo files and never skip: the eight owner VIs of `docs/research/poc/pair/fixtures/` (hashes read from `pins.json` by the test) and synthetic bytes. Expected values come from the numbers in `## Measurements` and from a test-side second parser (the builder of the appendix run backwards, or `struct` unpacking written in the test), never from the command's own output. pylavi is imported only inside tests and only from the cache path.

| # | Test (file) | Asserts | Exact expected |
|---|---|---|---|
| V1 | **[fix]** owner fixtures (`test_read_rsrc_cases.py`) | for each of the 8 files: status `read`, exit 0, `family` `rsrc-binary`, `sha256` equals `pins.json`, `container` (`file_type` `LVIN`, `creator` `LBVW`, `format_version` 3, `trailing_bytes` 0), `block_count`, `type_count`, `blocks` digest (sha256 of the lines `type id offset length sha256\n`), `save_versions`, `strings.total_entries` | sizes 6334, 4128, 5937, 3919, 5941, 3923, 6335, 4129; blocks 42, 24, 43, 24, 43, 24, 42, 24; types 38, 24, 39, 24, 39, 24, 38, 24; digests and versions as in the owner table; strings 0 for all 8; `LVSR` `26008000` and `vers` id 4 `26118001` in 8/8 |
| V2 | **[fix]** Save As control (same file) | `constant-1-separate-control.vi` (sha256 `8eeaa0b2…b66b`, 3927 bytes, not in `pins.json`): its `blocks` list equals that of `constant-1-separate.vi` (3919 bytes) entry by entry while the two `container.metadata_size` values are 847 and 855 | blocks equal 24/24; digest `92924b8a73fa2f81750847ad6d09549cf4f6d710de0717dd14427cf49d560772` for both |
| V3 | **[env]** case file (same) | `Actor Core.vi` (sha256 `135d50e6…c063c`, 14,482 bytes): container `LVIN`/`LBVW`, data 32+13420, metadata 13452+1030, 30 types, 30 blocks, digest `a177dc5cb9997a8e0473e4311d04010bff2f3163da099d394713711673303a90`; the `LVSR` declaration has `offset` 80 and `raw_hex` equal to the case's `save_version.raw_hex` (`20008000`, read by the test, not by the command) and `decoded` `20.0.0f0`; `vers` id 4 `20018007`, `20.0.1f7`, offset 264; `distinct_raw_hex` `["20008000","20018007"]`; strings 36 = `LIBN` 2, `LIvi` 4, `LIfp` 2, `LIbd` 26, `TITL` 1, `STRG` 1 with the texts and offsets of `## Measurements` | as listed |
| V4 | **[env]** pylavi agreement, container (`test_read_rsrc_cases.py`) | for every `.vi/.ctl/.vim` under `actor-framework/` and `pylavi/` (sorted walk, `.git` skipped): the command's `blocks`, compared with pylavi `Resources.load` plus a test-side replay of pylavi's `Header`/`TypeList`/`ResourceList` offsets, agree on count, ordered unique type list, per-block `id`, `offset`, `length`; the payload bytes at each `offset` equal pylavi's payload | files 415 + 27; agree 442/442 in each of the five quantities; blocks compared 16,449 (15,451 + 998) |
| V5 | **[env]** save-version agreement (same) | `declarations` equal pylavi's `TypeLVSR`/`Typevers` `version` (raw value and the five components) for each `(source, id)`; the set of `(source, id)` pairs is equal; the `LVSR` distribution and the count of files whose `LVSR` differs from `vers` id 4 | declarations compared 2,112 (1,974 + 138), agreeing 2,112/2,112 raw and 2,112/2,112 components; `LVSR` `20008000` 395, `21008000` 18, `24008000` 2 (415 files); `21008000` 13, `23008000` 5, `26008000` 5, `21000000`, `21002000`, `21004000`, `21006000` 1 each (27 files); `LVSR ≠ vers` id 4: 137 of 415 and 5 of 27 |
| V6 | **[env]** strings (same) | per block type, the number of strings of the corpus; files with a string ending `.vi/.ctl/.vim/.lvclass/.lvlib` in `LIvi`/`LIbd`/`LIfp`; a second scan written in the test (regex candidate per length byte 4..255, then left-to-right overlap resolution; appendix) gives the same `(offset, text)` list for every block; for `LIBN` blocks the exact layout (UInt32 count, then that many length-prefixed strings consuming the payload exactly) is satisfied and its strings of ≥ 4 printable characters equal the scan's; `TITL` payload is exactly one length-prefixed string | `actor-framework`: `LIBN` 557, `LIvi` 2315, `LIfp` 1362, `LIbd` 7137, `TITL` 30, `STRG` 114 (11,515); `pylavi`: `LIvi` 11, `LIbd` 11, `TITL` 1 (23); files with a name string 412/415 and 2/27; scan A = scan B in 1,642 + 82 blocks; `LIBN` layout 367/367 (557 strings); `TITL` 31/31; `omitted.non_ascii_candidates` 46 and 0; `strg_unusable` 0 |
| V7 | **[fix]** synthetic valid control and refusal controls (`test_read_rsrc_refusals.py`) | `tests/rsrc_support.py` builds a valid file from `[(type, id, payload)]` (appendix); the control parses with `blocks` exactly as built; then for **each** refusal row a mutated copy gives the row's reason, exit 2, `status` `refused`, `rsrc` `null`, no `internal`, no file created | the 18 mutations of `## Measurements` ("Refusal controls"), plus `file-too-large` (a sparse or zero file of 16,777,217 bytes in a test temp directory) and `rsrc-block-limit` (1025 one-byte blocks); the valid control and `trailing bytes` stay `read` |
| V8 | **[fix]** check order (same) | wrong `--expect-sha256` on a truncated `.vi` is `original-hash`; the right hash on it is `rsrc-truncated`; a `.lvproj`, `.lvlib`, `.lvclass` file, a `.vit` with `RSRC` magic and an `.exe` give `unsupported-family` (3) before the hash; a missing path and a directory give `path-not-regular-file` (1); a file of 16,777,217 bytes with a wrong hash is `file-too-large` | reasons and exits as listed; `family` `rsrc-binary` on the `.vit`/`.vi` rows |
| V9 | **[fix]** envelope and no native claim (`test_read_rsrc_cli.py`) | in **every** result of V1-V8 (success and refusal): field set `FIELDS | {"rsrc"}` (17), `values` `[]`, `case` `null`, `native.*` `unexecuted` and `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score; `limits` contains `byte scan`, `not a resolved dependency`, `may differ`; `rsrc.save_versions` has exactly the keys `declarations`, `distinct_raw_hex`, `note`; no key of `rsrc` is named `save_version` or `selected`; slice 1-4 commands still output exactly their field sets | all results |
| V10 | **[fix]** paging (same) | a synthetic file with 450 `LIbd` strings: pages 200, 200, 50 with `next_offset` 200, 400, `null`; pages concatenated equal `--limit 1000`; `--offset 450` and `--offset 9999` give `returned` 0, `next_offset` `null`, exit 0; `container`, `save_versions` and `blocks` are identical on every page; a 129-character `STRG` text is `text: null` with a 40-character `preview` and the sha256 of its UTF-8. **[env]** part: the file `Stop Autostop Nested Actors_Stops Nested Actors.vi` (295 strings) gives pages 200 and 95 | as listed |
| V11 | **[fix]** read-only, no temp file (same) | sha256 of `FILE`, a sentinel and the listing (names, sizes, mtimes) of the workspace and of `docs/research/poc/pair/fixtures/` are unchanged after every command of V1-V10; the command runs with `TMPDIR` set to a test-owned empty directory that stays empty; `src/lvagent/` contains no `import pylavi`, `import pylabview`, `inspect_vi` (AST scan) | each path |
| V12 | **[fix]** slice 1-4 unchanged (`test_read_rsrc_cli.py`) | `read-xml-values`, `read-xml-outline` and `read-xml-outline --under /Project` on `add-separate.vi` (invoked as `docs/research/poc/pair/fixtures/add-separate.vi`, hash from `pins.json`) still exit 3 with these stdout sha256 values, recorded from the unchanged code before this spec; `family.detect_read("x.vi", b"RSRC")` still returns `RSRC_READ_GAP`; the full pre-existing suite passes unchanged | stdout sha256 `918365501cec36f39f8076ef0152f18bed9fde62dcddfb976d8ddaf0732400ce` (values, 1380 bytes), `c6e32d0b539b2b6d060e539df91221e0aa560d6c3c91e2d13193d05cde351893` (both outline calls, 1536 bytes); 266 tests run, 0 skipped, 0 failures before this slice (with the cache) |
| V13 | docs (`test_read_rsrc_cli.py`) | `docs/product/cli.md` has a reading slice 5 section naming the command, every new reason, the spec file and its sha256; `--help` names `read-rsrc-inventory` and its options | present |

V1-V6 prove only that the command reproduces what two parsers and one exact layout say about container bytes and that the scan is deterministic; they do not show that a string is a dependency, that the list is complete, or what a version means.

## Measurements

Run from the repository root, read-only, on the prepared cache, `python3 -B`. **Prototype:** the parser, version decode and `pascal-scan`/`u32-text` of the appendix (`.session/m/proto.py`, `proto2.py`), written by me for this spec; **independent implementation:** pylavi `Resources.load` (`pylavi/file.py`), called as a library, plus a replay of its `Header`/`MetadataHeader`/`TypeList`/`ResourceList` classes to expose offsets, and `TypeLVSR`/`Typevers` for versions. I read pylavi's source before writing the prototype, so the two are not fully independent in design; they are independent code. **Corpus:** every `*.vi/.ctl/.vim` under `actor-framework/` (415: 405 `.vi`, 9 `.ctl`, 1 `.vim`) and `pylavi/` (27 `.vi`), the eight owner VIs (hashes equal `pins.json`: 8/8), the unpinned control `constant-1-separate-control.vi`, and the case file (`Actor Core.vi`, sha256 equals the case's `artifact.sha256`, one of the 415).

### Parsed and agreement with pylavi

| Source | Files | Parsed (prototype) | Failed | pylavi `Resources.load` | Block count / ordered type list / per-block id / offset+length / payload bytes agree (files) | Blocks compared |
|---|---:|---:|---:|---:|---|---:|
| `actor-framework` | 415 | 415 | 0 | 415 | 415 / 415 / 415 / 415 / 415 | 15,451 |
| `pylavi` | 27 | 27 | 0 | 27 | 27 / 27 / 27 / 27 / 27 | 998 |
| eight owner VIs | 8 | 8 | 0 | 8 | 8 / 8 / 8 / 8 / 8 | 266 |
| owner control | 1 | 1 | 0 | 1 | 1 / 1 / 1 / 1 / 1 | 24 |
| case file (in `actor-framework`) | 1 | 1 | 0 | 1 | 1 / 1 / 1 / 1 / 1 | 30 |
| **distinct total** | **451** | **451** | **0** | **451** | **451 each** | **16,739** |

The study's counts reproduce: 415 files (406 `LVIN`, 9 `LVCC`) and 27, 0 failures; `LVSR` first UInt32 `20008000` ×395, `21008000` ×18, `24008000` ×2; `pylavi` `21008000` ×13, `23008000` ×5, `26008000` ×5 and `2100x000` ×4 (`21006000`, `21000000`, `21002000`, `21004000`, one each); 412 of 415 and 2 of 27 files have a name string ending `.vi/.ctl/.vim/.lvclass/.lvlib` (my `pascal-scan`; the study used a regex over three blocks: the same counts). **No difference from the study.** Disagreements between prototype and pylavi: **none** (0 of 451 files, 0 of 16,739 blocks). Structure facts from the same run: data section tight (blocks back to back, each padded to 4 bytes) 451/451; table order equals offset order 451/451; no duplicate `(type, id)` 451/451; trailing bytes 0 in 451/451; `file_type` `LVIN` 442 and `LVCC` 9; largest file 73,239 bytes, most blocks 51, most types 42, largest block 38,198 bytes. `LVSR` payload offset is 80 in the case file, equal to the case's `save_version.byte_offset`.

### Save versions (`m2.py`, `m11.py`)

| Source | Declarations compared | Raw value agrees with pylavi | Five decoded components agree | `(source, id)` list equal (files) | `LVSR` ≠ `vers` id 4 (files) |
|---|---:|---:|---:|---:|---:|
| `actor-framework` | 1,974 | 1,974 | 1,974 | 415/415 | 137/415 |
| `pylavi` | 138 | 138 | 138 | 27/27 | 5/27 |
| eight owner VIs | 32 | 32 | 32 | 8/8 | 8/8 |
| owner control | 2 | 2 | 2 | 1/1 | 1/1 |
| **total** | **2,146** | **2,146** | **2,146** | **451/451** | **151/451** |

Every disagreement between `LVSR` and `vers` id 4, by value pair (files): `20008000`→`20018007` 123; `21008000`→`21018006` 9; `26008000`→`26118001` 9 (eight owner VIs and the control); `26008000`→`26308000` 5; `21008000`→`21018002` 2; `20008000`→`20018000` 1; `24008000`→`24118001` 1; `24008000`→`24318001` 1. `Actor Core.vi`: `LVSR` `20008000` (`20.0.0f0`), `vers` id 4 `20018007` (`20.0.1f7`), matching `0002-coverage.md:77` and the study. Block counts: exactly one `LVSR` and one `vers` id 4 per file in 451/451; 140 files have only `vers` id 4, 311 also ids 7, 8, 9, 10. Phase nibble values seen: 4 in 2,122 of the 2,146 declarations, and 1, 2, 3, 0 six times each (the four pylavi `2100x000` test files). Pylavi's own `to_string` abbreviates (`20` for `20.0.0f0`), so I compared the five components, not strings; the full `decoded` text is the prototype's.

### Owner VIs (pinned, authored in 26.1.1f1 by the owner's claim)

| File | Bytes | Blocks / types | Block digest (sha256 of `type id offset length sha256` lines) | `LVSR` / `vers` id 4 | Strings |
|---|---:|---|---|---|---:|
| `add-normal.vi` | 6334 | 42 / 38 | `2c027a229430e77f2684da69637a0fb3b8ca10d2997cf0ae6cfcf33cd8a82346` | `26008000` / `26118001` | 0 |
| `add-separate.vi` | 4128 | 24 / 24 | `1f5c9c6d1bc684a02e6b724c36980b9ce0d6c29d5ee8caf006f57e459162a71b` | same | 0 |
| `constant-1-normal.vi` | 5937 | 43 / 39 | `bd44aa2bbb050e0e63ac59596a93aa82cc08c337c1922f326fc05b13639e5c77` | same | 0 |
| `constant-1-separate.vi` | 3919 | 24 / 24 | `92924b8a73fa2f81750847ad6d09549cf4f6d710de0717dd14427cf49d560772` | same | 0 |
| `constant-2-normal.vi` | 5941 | 43 / 39 | `9ab45a45cab50b59db6488fe6d8cbb4df52af89eef21c34b9170df6f12456edf` | same | 0 |
| `constant-2-separate.vi` | 3923 | 24 / 24 | `c8b999f782e2e6296e646bf9db9e2400e9c309510cbd095c854f4b0001cfda5a` | same | 0 |
| `subtract-normal.vi` | 6335 | 42 / 38 | `89b22bf5c455d031cc46e085a585085e72c28f80127f764658934020f508bf3a` | same | 0 |
| `subtract-separate.vi` | 4129 | 24 / 24 | `d9628a6ef5ee3929f8fbf3eab860f8a58dd14e41d1c728f3c153dab0239993f1` | same | 0 |
| control `constant-1-separate-control.vi` | 3927 | 24 / 24 | `92924b8a73fa2f81750847ad6d09549cf4f6d710de0717dd14427cf49d560772` | same | 0 |

The `*-separate` files have only `vers` id 4 (24 blocks); the `*-normal` files also have ids 7-10 (`26008000`, `26118001`, `26008000`, `26118001` at ids 7, 8, 9, 10). The Save As control has the same block table and payloads as `constant-1-separate.vi` (digest equal) and differs only in the metadata section (847 against 855 bytes; data section bytes equal): reported as a discovery in the session report, not investigated further. Strings: **0 in all 8** (no `TITL`, no `STRG`; each of `LIvi`, `LIbd`, `LIfp` holds only its 12-byte tag record `00 01 LVIN|BDHP|FPHP 00 00 00 00 00 03`). `authoring.md` records no callee, no subVI, no library and no title for these primitives-only files, so 0 is consistent with it; this checks false positives only, not missed strings.

### Strings: `Actor Core.vi` and agreement checks

`Actor Core.vi` (30 blocks; table `LIBN:0@36+40 LVSR:0@80+160 RTSG:0@244+16 vers:4@264+14 CONP:0@284+2 LIvi:0@292+148 BDPW:0@444+48 STRG:0@496+475 HLPW:0@976+68 HLPU:0@1048+4 icl8:0@1056+1024 TITL:0@2084+29 CPC2:0@2120+2 LIfp:0@2128+186 FPEx:0@2320+12 FPHb:0@2336+2281 FPSE:0@4624+4 VPDP:0@4632+4 LIbd:0@4640+1023 BDEx:0@5668+36 PICC:2@5708+12 BDHb:0@5724+5795 BDSE:0@11524+4 VITS:0@11532+521 DTHP:0@12060+4 MUID:0@12068+4 HIST:0@12076+40 PRT :0@12120+128 VCTP:0@12252+1037 FTAB:128@13296+155`, form `type:id@offset+length`): **36 strings** (`m4.py`, `final.py`):

| Block | Count | Strings (file offset) |
|---|---:|---|
| `LIBN` | 2 | `Actor Framework.lvlib` (41), `Actor.lvclass` (63) |
| `LIvi` | 4 | `Actor.lvclass` (326), `Actor.ctl` (357), `Actor.lvclass` (380), `Actor.ctl` (394) |
| `LIfp` | 2 | `Actor.lvclass` (2166), `Actor.lvclass` (2254) |
| `TITL` | 1 | `Actor:Actor Core [Protected]` (2085) |
| `STRG` | 1 | the 471-character description (HTML), offset 500, `u32-text` |
| `LIbd` | 26 | `Message Priority Queue.lvclass`, `Priority Dequeue.vi`, `Message Priority Queue`, `Priority Dequeue.vi`, `Message Priority Queue`, `Message Priority Queue.lvclass`, `Stop.vi`, `Stop.vi`, `AF_Debug_Trace`, `AF_Debug_Trace`, `Receive Message.vi`, `Actor.lvclass`, `Handle Error.vi`, `Actor.lvclass`, `Read Self Enqueuer.vi`, `Read Self Enqueuer.vi`, `Actor Registry.vi`, `tracing`, `Support`, `Actor Registry.vi`, `Actor Framework.lvlib`, `Registration Mode.ctl`, `tracing`, `Support`, `Registration Mode.ctl`, `Actor Framework.lvlib` |

Checks, and what they do and do not show:

1. **Second scan** (`scan.py` `scan_b`: for each length byte 4..255 a regex candidate, then greedy left-to-right overlap resolution; the same rule, a different algorithm): equal to the walk on 1,642 of 1,642 `actor-framework`, 82/82 `pylavi`, 24/24 owner, 3/3 control, 5/5 case-file blocks (415, 27, 8, 1, 1 files). It detects an implementation error, not a rule error.
2. **Exact layout, `LIBN`**: every one of the 367 `LIBN` blocks (`actor-framework`; the case file is one of them) equals UInt32 count followed by exactly that many length-prefixed strings consuming the payload to the last byte (367/367), and the scan's strings equal that decode's (557 strings; 367/367 blocks, offsets included). **`TITL`**: payload byte 0 equals the payload length minus 1 in 31/31 blocks (30 + 1). **`STRG`**: first UInt32 ≤ payload − 4 in 114/114 (equal in 111; three blocks carry trailing bytes: 8, 8 and 17). These layouts are observations on bytes, checked by exact consumption; no public description of them was read.
3. **Existence of named files** (independent of the scan rule, not a completeness check): of 6,425 `.vi/.ctl/.vim/.lvclass/.lvlib` strings in `LIvi`/`LIbd`/`LIfp`/`LIBN` of the 415 files, 4,667 (72.6%) name a file whose basename exists in the checkout, 1,758 do not (189 distinct, for example `ItemRef.ctl`, `Caraya.lvlib`, `Error Cluster From Error Code.vi`, `CLI.lvclass`: names of other libraries or of NI-supplied VIs); in `Actor Core.vi` 24 of 26 exist, the two others are `Actor.ctl`. Not found is not a defect: the checkout is bounded.
4. **Owner VIs**: 0 strings (see above). `authoring.md`/`authoring-532.md` list no names, so they cannot test recall.
5. **Completeness of callee names has no reference.** No native listing exists; `vi-actor-core-native-gap.json` has three reference slots, all `null`. Names in `LIbd` appear twice for the same VI (`Stop.vi`, `Read Self Enqueuer.vi`): the scan reports each occurrence; whether an occurrence is a call is not known.
6. **Gaps in the scan seen in the corpus**: 46 `non_ascii_candidates` in `actor-framework` (not emitted); a length byte below 4 (names shorter than 4 characters cannot be `.vi`/`.ctl` names).

### Refusal controls (`m7.py`)

A synthetic builder (appendix) produces a valid file of three blocks (`LVSR`, `vers`, `TITL`; 224 bytes; prototype parses it, pylavi loads it). One mutation per row; "pylavi" is whether `Resources.load` accepts the mutated bytes:

| Mutation | Prototype reason | pylavi |
|---|---|---|
| first 31 bytes; empty file | `rsrc-truncated` | rejects (assert) |
| `RSRX…`; bytes 4-5 `0D 0D` | `rsrc-bad-magic` | rejects |
| version 2; version 4 | `rsrc-unknown-version` | rejects |
| `data_off` 36 (both headers); `data_size`+1 (both); `meta_off` +4 | `rsrc-bounds` | rejects (`TypeError`) |
| file one byte shorter than the metadata end; `meta_size` 60; second header differs | `rsrc-bounds` | rejects |
| metadata header `file_header_size` 33; type count 100000; type table offsets not increasing; resource table start = `meta_size` | `rsrc-table` | rejects |
| block `data_offset` 0x00FFFF00 | `rsrc-block-range` | rejects |
| first block length 0x7FFFFFF0 | `rsrc-block-range` | **accepts** (pylavi slices past the data section; no bound) |
| 4 trailing zero bytes | none (`trailing_bytes` 4) | accepts |

18 mutations plus the control. Finding: pylavi accepts a block whose length word exceeds the data section; the product rule refuses it (`rsrc-block-range`).

### Output size

Per-file `{"rsrc": …}` size at the default limit over the 442 corpus files: min 5,749 bytes, median 11,849, max 47,069; the case file 13,791 bytes. 85 string entries are long (`text: null`) in the corpus (the `STRG` descriptions).

## Gaps

- **No LabVIEW, no native reference.** Nothing here establishes LabVIEW behaviour. `LVSR` and `vers` are declarations; `native.*`, `save_version`, `overall_reading` stay `unexecuted`/`unverified` as in slices 1-4. Agreement with pylavi shows two readers of the same bytes agree, not what the bytes mean.
- **The command does not exist yet.** All numbers come from a prototype; V1-V12 are the implementation's tests and the review's recheck.
- **Which save version counts is undecided.** 151/451 files carry two different declarations; the product reports both. Coverage by version (study `goal/goal.md:28`) needs a rule that the owner or a native check must set. Observation only: the owner-authored files' `vers` id 4 equals the version the owner recorded, their `LVSR` does not.
- **The string rule is a scan.** No public linker-record description was read; the name list is not known to be complete or to hold only callees. Names shorter than 4 characters and strings with bytes ≥ 0x80 (46 candidates) are not emitted; a string stored without a length byte, or inside a block that is not scanned, is missed. `STRG` text is reported only when its UInt32 length fits the payload.
- **Duplicates and order.** A name occurring twice is reported twice; nothing says whether the order is call order.
- **Corpus bias.** One framework plus pylavi tests and eight owner files; saves from 13.0 (members only) to 26.x; `LVIN` 442 and `LVCC` 9; no `.vit`, `.ctt`, `.llb`, no `.vi` saved by 17-19, 22 or 25. Disk files below 20.0 do not exist in the corpus (`0002-coverage.md` Gaps).
- **Member mode is out.** Measured feasible on 208 members (208/208 parse and agree on counts with pylavi), and these are the only files below 20.0; a follow-up slice.
- **Heap, diagram, connector, type decoding is out** (study (b), :41-46): no claim about wiring, dataflow, typedef use or "meaning of a diagram difference". `sha256` per block only says whether bytes changed, as in `pair_diff.py`.
- **Findings about earlier work (report, not fixed).** No defect found in slices 1-4 or `inspect_vi.py`. The study's "`vers` id 4" is right but incomplete: 311 of 451 files carry four more `vers` blocks (ids 7-10) that equal `LVSR` or `vers` id 4. `inspect_vi.rsrc_resources` (`m13.py`, loaded read-only) gives the same `(type, id, payload offset, payload length)` list as the prototype for 451/451 files (16,739 blocks), a third agreeing implementation; it requires `meta_size ≥ 56` while pylavi (and this spec) require 68 (`Header` 32 + `MetadataHeader` 20 + 4 + 12): no measured file differs.
- **Owner acceptance.** #1086 accepts no reader; this slice would be product code awaiting its own review and an owner decision.
- **Unmeasured:** time and memory of the scan on files larger than 73 KB (cap 16 MiB); behaviour on a corrupt but structurally valid file beyond the controls above.

**Decisions the reviewer should check:** (1) the command reports **every** `LVSR` and `vers` declaration with raw hex, pylavi-style decoded form, block id and offset, no "the" version and no agreement flag (151/451 disagree); (2) the string output is a labelled **byte scan** (`pascal-scan` for `LIvi`/`LIbd`/`LIfp`/`LIBN`/`TITL`, `u32-text` for `STRG`) with minimum length 4, ASCII only, 46 non-ASCII candidates counted not emitted; no public layout was read; (3) `rsrc` is a 17th field; strings are paged, blocks are not (bound 1024); (4) eight new refusal reasons, all exit 2, plus reuse of `usage`, `internal`, `path-not-regular-file`, `unsupported-family`, `original-hash`; (5) `family.detect_rsrc_read` is an addition and every `read-xml-*` refusal stays byte-identical (V12 hashes); (6) member and archive mode are out; (7) `.vi/.vim/.ctl` only; (8) the owner VIs give 0 strings, which tests false positives only.

**Next decision:** an independent review of this spec (recheck the pins, the 451/451 and 2,146/2,146 runs, the 36 strings of `Actor Core.vi`, the 18 refusal controls), then one `implementation` task for `read-rsrc-inventory` citing this file and its sha256.

## Appendix: reference algorithm (prototype used for the measurements; not product code)

```python
import hashlib, re, struct

class Refusal(Exception):
    def __init__(self, reason, message): self.reason, self.message = reason, message

def parse(raw):
    n = len(raw)
    if n < 32: raise Refusal("rsrc-truncated", "")
    sig, chk, fmt, ftype, creator, meta, msize, start, size = struct.unpack_from(">4s2sH4s4sIIII", raw)
    if sig != b"RSRC" or chk != b"\r\n": raise Refusal("rsrc-bad-magic", "")
    if fmt != 3: raise Refusal("rsrc-unknown-version", "")
    if (start != 32 or start + size != meta or size % 4 or meta + msize > n or msize < 68
            or raw[meta:meta + 32] != raw[:32]): raise Refusal("rsrc-bounds", "")
    _, _, fhs, mhs, names_off = struct.unpack_from(">5I", raw, meta + 32)
    base = meta + 52
    count = struct.unpack_from(">I", raw, base)[0] + 1
    if fhs != 32 or mhs != 52 or names_off > msize or count > (msize - 56) // 12:
        raise Refusal("rsrc-table", "")
    blocks, last = [], 0
    for i in range(count):
        t, minus1, off = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        if i and off <= last: raise Refusal("rsrc-table", "")
        last, table, entries = off, base + off, minus1 + 1
        if table < base + 4 + count * 12 or table + entries * 20 > meta + msize:
            raise Refusal("rsrc-table", "")
        for e in range(entries):
            rid, _, _, rel, _ = struct.unpack_from(">IIIII", raw, table + e * 20)
            loc = start + rel
            if loc + 4 > meta: raise Refusal("rsrc-block-range", "")
            ln = struct.unpack_from(">I", raw, loc)[0]
            if loc + 4 + ln > meta: raise Refusal("rsrc-block-range", "")
            blocks.append({"type": t.decode("latin-1"), "id": rid, "offset": loc + 4, "length": ln,
                           "sha256": hashlib.sha256(raw[loc + 4:loc + 4 + ln]).hexdigest()})
            if len(blocks) > 1024: raise Refusal("rsrc-block-limit", "")
    return blocks      # (container fields are the header values; trailing_bytes = n - meta - msize)

def decode_version(v):
    major = (v >> 28 & 15) * 10 + (v >> 24 & 15)
    phase = v >> 13 & 7
    letter = "?dabf"[phase] if 1 <= phase <= 4 else "{%d}" % phase
    build = (v >> 12 & 1) * 1000 + (v >> 8 & 15) * 100 + (v >> 4 & 15) * 10 + (v & 15)
    return f"{major}.{v >> 20 & 15}.{v >> 16 & 15}{letter}{build}"

def pascal_scan(p, min_len=4):                       # rule pascal-scan: (index of length byte, text)
    out, i = [], 0
    while i < len(p):
        n = p[i]
        if n >= min_len and i + 1 + n <= len(p) and all(0x20 <= x <= 0x7E for x in p[i + 1:i + 1 + n]):
            out.append((i, p[i + 1:i + 1 + n].decode("ascii"))); i += 1 + n
        else:
            i += 1
    return out

def pascal_scan_b(p, min_len=4):                     # second implementation used for the check
    cands = []
    for n in range(min_len, 256):
        pat = re.compile(b"(?s)" + re.escape(bytes([n])) + rb"([\x20-\x7e]{%d})" % n)
        pos = 0
        while (m := pat.search(p, pos)):
            cands.append((m.start(), n, m.group(1))); pos = m.start() + 1
    out, end = [], 0
    for s, n, t in sorted(cands, key=lambda c: (c[0], c[1])):
        if s >= end: out.append((s, t.decode("ascii"))); end = s + 1 + n
    return out

def build(blocks, file_type=b"LVIN", creator=b"LBVW"):  # synthetic builder for the controls
    # blocks: [(type4, id, payload)] grouped by type; data = per block UInt32 length + payload padded to 4;
    # metadata = copy of the 32-byte header, 5 UInt32 (0, 0, 32, 52, names_off), type count - 1, one
    # (type, count - 1, list_offset) per type, then one 20-byte (id, 0xFFFFFFFF, 0, rel, 0) entry per block.
    ...
```

The `build` body is in `.session/m/builder.py` (about 25 lines; it reproduces the layout above, and its output is parsed identically by the prototype and by pylavi for the three-block control). The implementation re-derives it in `tests/rsrc_support.py` from the table of `## Refusals` and the prose above.
