# 0262 — Product specification: reader slice 6, resource-level compare of two binary VIs (`read-rsrc-compare`)

Issue #1167, 2026-12-11. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked or claimed**; what a difference between two files means **stays unverified** (`unverified-native-required`; no native reference exists, `benchmark/cases/dev/README.md`). Every number below was measured this session with Python run as `python3 -B` on the prepared cache (`LABVIEW_ENVIRONMENT`: `actor-framework` commit `371c631c16155d88f02be11a953e4964d7452fd8`, `pylavi` commit `35d2a0318f71dcb87bb9c431dc00700ee6b9fb75`) and on the in-repo owner fixtures. The scripts are in `.session/m/` and are not committed (this task may change only this file); the algorithm they implement is the appendix. The command is **not implemented**: the numbers come from a prototype, not from a product command.

**Basis.** The reading method design was accepted by owner merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`, line 163; protocol sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0`). That section accepts the design only: "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result" (`benchmark/protocol.md:188`). This spec builds on:

| Document | sha256 | State |
|---|---|---|
| slice 5 spec `docs/research/0259-reading-slice5-spec.md` | `bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3` | envelope (17-field object), parse, refusal and test form inherited here |
| direction study `docs/research/0258-reading-direction.md` | `4c2a9ee7ea2af338630e0ed67a72a568ad2a0e1c61ad7be78b4eabdf6149449f` | ranks a resource-level compare next (:52); no product support for "explain a diagram difference" exists (:16) |
| `src/lvagent/rsrcread.py` | `7954e9bd37379d673eb784689d53d69420e26efc7c2e6c7d7df291db8ee48db3` | merged slice 5 (#1162, merged `64ec85e3`; review #1163 VERDICT CLEAR at `a61ee343`) |
| `src/lvagent/family.py` / `src/lvagent/cli.py` | `62a3724943801d36702ba3a7985030a0f51b00ef4b00816f73549f0d25f92d45` / `57cd0acc625ca60683fa86bc480c550e535619229d11d3cfdd385a3099ef3bba` | `detect_rsrc_read`; dispatch and usage envelope |
| `docs/research/poc/pair/findings-0105.md` / `fixtures/pins.json` | `9c83fadeacb4094ae37de2b309c16d4543f95f533cd1f65508d298e1bec80b45` / `44bd3e1e00ce87c16d1eecaccba0b32ca8533d213323f3f30c14024d922779e0` | the independent reference (eight owner pairs, committed pair JSONs produced by `pair_diff.py` through pinned pylavi) and the owner file hashes |

Slice 5 decisions are inherited unchanged where they fit: the 17-field result object (the 16 fields of slice 1 plus `rsrc`), `native.*` fixed to `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified` (never `correct`), declared values only, paging keys (`offset`, `limit`, default 200, cap 1000), exit codes 0/1/2/3, check order (path, size, family, hash, then content), the container parse and every `rsrc-*` refusal, the declared `LVSR`/`vers` report. `read-xml-*` and `read-rsrc-inventory` are unchanged except the three corrections of `## Slice 5 corrections`.

## Scope

**Problem.** The goal task "explain what a diagram difference means" (`goal/goal.md:27`) has no product support (study :16, "Nothing"). The first thing it needs is a reliable statement of **which parts of two binary VIs differ**. Slice 5 inventories one file; a caller comparing two files would have to run it twice and join the lists. The research code that does this (`pair_diff.py`) needs pylavi, decompresses heaps and is not product code.

**In scope.** One new read-only command, `read-rsrc-compare LEFT RIGHT --expect-left-sha256 HEX --expect-right-sha256 HEX [--offset N] [--limit N]`, for `.vi`, `.vim`, `.ctl`. It parses both files with slice 5's container parse and reports: (a) per side path, size, sha256, container fields and every declared `LVSR`/`vers` value as slice 5 reports them; (b) whole-file identity and positional byte difference; (c) per resource keyed by **type, id, occurrence**: present in left only / right only / both; payload offset, length and sha256 on each side; equal or different; for a different pair the first differing byte index and the number of differing byte positions; (d) a summary (counts and the list of types with a change). It states **which bytes differ, never what a difference means**.

**Out of scope.** Heap decompression and decoded sizes, byte-range lists, resource names, the metadata section beyond its container fields, strings (the compare does not scan strings), member/archive mode (zip, `.vip`, `.llb`: slice 5 spec :87-89, still a later candidate; it would extend version coverage below 20.0, the only such files being 208 zip members), the XML reference inventory (study :54, a later candidate), writing or editing any binary VI (`docs/research/poc/edit-readiness.md`), native semantics.

**Decisions with measured reasons** (details in `## Measurements`):

1. **Keying and order.** Resources are matched by `(type, id, occurrence)`, `occurrence` being the zero-based position among the blocks of the same `(type, id)` in the file's own table order, the keying `pair_diff.py` uses. The list is sorted by `(type, id, occurrence)` (type as the four Latin-1 characters, byte order). No duplicated `(type, id)` exists in 451/451 corpus files, so the occurrence rule is only exercised by synthetic tests (C9).
2. **Decompressed sizes are not reported.** In the eight committed pair JSONs: 307 resource rows, 137 raw-different (82 present in one side only, 55 different on both sides); 48 rows carry a decompressed form (`BDHb`, `DFDS`, `FPHb`, `GCDI`, `TM80`, `VCTP`, `VICD`); of the 32 raw-different rows with a decompressed form, **0** have equal decompressed bytes and **0** rows differ decompressed with equal raw bytes. Decompressing therefore changes no row's state. It would also require deciding which types are compressed (`pair_diff.py:113-130` uses `BDHb`/`FPHb` by name plus a zlib-header sniff) and a decompression-size bound, which the slice 5 rule "no heap decoding" avoids.
3. **Byte-range lists are not reported; two scalars are.** One resource has up to 41 positional ranges in these pairs, and findings-0105.md:34, :39-40 and :84 state that positional counts exaggerate shifted data (an alignment of one 4-byte insertion and one value byte shows as 350 differing positions). The product reports, for a pair that differs, `first_difference` (zero-based index of the first differing byte; the length of the shorter payload if one is a prefix of the other) and `differing_bytes` (positions below the shorter length that differ, plus the length difference: `pair_diff.byte_diff`'s count). Both agree with the committed pair JSONs for **55/55** differing resources (`raw.differing_byte_count`, `raw.ranges[0].offset`) and for whole files 8/8. A fixed `note` says the count is positional and is not a count of edits.
4. **Names are not compared.** `pair_diff.py` sets `different` also when a resource name differs. The names are in the metadata section, which slice 5 does not decode. In the eight pairs 0 rows differ by name or decompression alone, so product and reference agree; the Save As control (`constant-1-separate-control.vi`) shows what is missed: 24/24 payloads equal, whole file 3919 against 3927 bytes (14 positions differ, all outside payloads).
5. **Result placement.** `rsrc` stays the 17th field and holds `{"compare": {...}}` (no 18th field): every slice 5 helper and envelope assertion (`FIELDS | {"rsrc"}`, `tests/rsrc_support.py`) applies unchanged; the key `compare` names the shape, as `command` does.
6. **The exit code reports the command, not the comparison.** Identical files, files that differ and files with nothing in common all exit 0 with `status` `read`; 1/2/3 are the slice 5 meanings.

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent read-rsrc-compare LEFT RIGHT --expect-left-sha256 HEX --expect-right-sha256 HEX [--offset N] [--limit N]
```

`LEFT` and `RIGHT` are positional. `--offset` (integer ≥ 0, default 0) and `--limit` (integer 1..1000, default 200) page the **resource list only**; the sides, `whole_file` and `summary` are complete on every page. There is no `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*` option (each is `usage`, exit 1; the subcommand must not reuse `_add_paging`, `cli.py:289-296`, which adds `--under`). Both files are opened for reading only, each read once into memory (at most 2 × 16 MiB), never written, **no temporary file**; no network call; no import of pylavi, pylabview, `inspect_vi` or `pair_diff`.

### Check order (first failing check decides)

1. argument parsing: `usage` (1).
2. **Each side in turn, LEFT first, runs slice 5's steps 2-6**: `os.lstat` (not a regular file; symlinks and directories refused: `path-not-regular-file`, 1); `st_size` over 16 MiB: `file-too-large` (2) before any read (`size` set, `sha256` `null`); read the bytes, compute `sha256` and `size`; `family.detect_rsrc_read` (unchanged): `unsupported-family` (3) with `gap`; `sha256` differs from that side's expected hash (case-insensitive): `original-hash` (2). When LEFT is refused, RIGHT is **not touched** (not stat-ed, not opened).
3. only when both sides passed step 2 (so **both expected hashes are checked before any container byte is parsed**): parse LEFT, then RIGHT (`rsrc-*` rows of `## Refusals`; the slice 5 order of rows within one file).
4. build the comparison; it cannot fail.

**Refusal of one side.** The reason, exit code and message text are slice 5's for that file, with the message prefixed exactly `left: ` or `right: `; `rsrc` is `null`; the top-level `path`, `family`, `sha256`, `size` and `gap` describe **the refused side** (set exactly as slice 5 sets them for that file alone: `path` only for `path-not-regular-file`; `size` without `sha256` for `file-too-large`; `family`, `sha256`, `size`, `gap` for `unsupported-family`). `usage` has no side. If both sides are bad, LEFT is reported (check order).

**Same file, identical files.** Passing the same path twice, two hard links or two copies is **not** refused: the two lstat results are compared with `os.path.samestat` and `same_file` is set; the command reads both (a path read twice must give both expected hashes, else `original-hash` on the side whose hash differs). Byte-identical files give `whole_file.identical` true, every row `equal`, `changed` 0, exit 0 (C3).

### Result object

Slice 5's 17 fields (`new_result(..., rsrc=True)`): `status` `read` on success, `reason` `null`, `message` "resource comparison listed as stored; see limits", `command` `read-rsrc-compare`, `path` `null` (each side's path is in `rsrc.compare`), `family` `rsrc-binary`, `sha256` and `size` `null` (per side below), `root` `null`, `version_declaration` `{"attribute": null, "value": null, "authority": "declaration-only"}`, `case` `null`, `values` `[]`, `native.*` slice 1's seven keys with the same values (`unexecuted`; `save_version` `unverified`), `overall_reading` `unverified`, `gap` `null`, `limits` = "No LabVIEW was run. The comparison lists, for each resource keyed by type, id and occurrence, the payload length and sha256 on each side, whether they are equal, and counts of differing byte positions. It states which bytes differ, not what a difference means: a difference is not known to be a diagram change, and saving alone may change bytes. Resource names and the container metadata are not compared. The declared save versions LVSR and vers may differ and neither is verified." (implementation may reflow; the compare tests assert the words `No LabVIEW was run`, `which bytes differ`, `not what a difference means`, `may differ`; **every** compare result, including `usage` and `internal`, carries this text, so `cli.main` builds compare results through one helper that replaces `limits`).

`rsrc` is `{"compare": {...}}` with the keys of `compare`, in this order:

- **`left`**, **`right`**: `path` (as given), `size`, `sha256`, `container` (slice 5's object, same keys), `save_versions` (slice 5's object: `declarations`, `distinct_raw_hex`, `note`; no field names one declaration as "the" version, no `agree` flag).
- **`same_file`**: boolean.
- **`whole_file`**: `identical` (boolean), `first_difference` (zero-based file offset of the first differing byte, `null` when identical; the length of the shorter file if one is a prefix of the other), `differing_bytes` (positional count, tail counted, as `pair_diff.byte_diff`).
- **`summary`**: `left_blocks`, `right_blocks`, `both`, `equal`, `different`, `left_only`, `right_only`, `changed` (`different + left_only + right_only`), `changed_types` (sorted list of the types with at least one row not `equal`).
- **`note`**: fixed text: "differing_bytes counts byte positions that differ; data that shifted position counts as many bytes: it is a positional count, not a count of edits".
- **`resources`**: paging keys `total_entries` (= `both + left_only + right_only`, at most 2048), `offset`, `limit`, `returned`, `next_offset` (`null` after the last page) and `entries`.

Each **entry**: `type`, `id`, `occurrence`, `state` (`equal` | `different` | `left_only` | `right_only`), `left`, `right` (each `null` or `{"offset", "length", "sha256"}`, slice 5's block fields: file offset of the first payload byte, payload length, sha256 of exactly those bytes), `first_difference`, `differing_bytes` (both `null` unless `state` is `different`; payload-relative). `state` is `equal` when both sides are present with equal length and sha256, else `different` when both are present. An `--offset` at or beyond `total_entries` is an empty page (exit 0). Measured sizes: the eight owner pairs give 17,094-29,655 bytes at the default limit (`{"rsrc": ...}` with the repository fixture paths), 396 bytes per entry; a synthetic 1024-against-1024 pair (all different, the maximum of 1024 blocks per side) gives 1024 entries and 587,180 bytes for a page of 1000.

### Files the implementation may change

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`.

- `src/lvagent/rsrccompare.py` (new): `read_rsrc_compare(command, left, right, expect_left, expect_right, offset, limit)` returning `(result, exit_code)`, the compare helper, the compare limits text and the result helper `new_compare_result`; imports `hashlib`, `os`, `stat` and `lvagent` modules only (stdlib; the rule of `tests/test_read_rsrc_cli.py:177` for `rsrcread.py` stays unchanged).
- `src/lvagent/rsrcread.py`: the three corrections of `## Slice 5 corrections` (parse, scan, page-only strings); the import set stays `{hashlib, os, stat, struct, lvagent}`.
- `src/lvagent/cli.py`: the subparser, `RSRC_COMMANDS` and `READ_COMMANDS` (add `read-rsrc-compare`), dispatch, and the `usage` and `internal` branches (`cli.py:399-407`, `:436-440`) using the compare result helper for this command.
- `src/lvagent/xmlread.py`, `src/lvagent/family.py`: unchanged (`detect_rsrc_read` and `new_result(rsrc=True)` are reused as they are).
- `tests/test_read_rsrc_compare_cases.py`, `tests/test_read_rsrc_compare_refusals.py`, `tests/test_read_rsrc_compare_cli.py` (new); `tests/rsrc_support.py` (additions only: a builder variant with shared or overlapping data offsets, the compare helpers and `RSRC_FIELDS` reuse); the named f2/f3 additions to `tests/test_read_rsrc_cases.py`, `tests/test_read_rsrc_cli.py` and `tests/rsrc_support.py`; the V15-V17 additions of `## Slice 5 corrections`.
- `docs/product/cli.md`: a "reading slice 6" section.

## Refusals

Slice 5 reasons and exit codes are reused; every refusal creates no file and has `rsrc: null`. Each row applies to **either** side; the message names the side (`left: ` / `right: `).

| Reason | Exit | Byte-level trigger |
|---|---:|---|
| `usage`, `internal` | 1 (error) | slice 5 meaning; `usage` also for a missing `LEFT`, `RIGHT` or either `--expect-*-sha256`, a bad hash form (not 64 hex digits), `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*`, bad paging (`--limit 0`, `1001`, `--offset -1`, `x`) |
| `path-not-regular-file` | 1 (error) | slice 5 meaning (missing path, directory, symlink), per side |
| `unsupported-family` | 3 | slice 5 meaning from `detect_rsrc_read`: extension not `.vi`/`.vim`/`.ctl`, or a non-RSRC family; before the hash check of that side |
| `original-hash` | 2 | the side's sha256 differs from its `--expect-*-sha256`; both sides are checked before any container byte is read |
| `file-too-large` | 2 | `st_size > 16,777,216` for the side, before any read |
| `rsrc-truncated`, `rsrc-bad-magic`, `rsrc-unknown-version`, `rsrc-bounds`, `rsrc-table`, `rsrc-block-range` | 2 | slice 5 rows unchanged (`0259` :113-118), per side |
| `rsrc-block-limit` | 2 | slice 5 row; the count is the sum of the entry counts of all type tables (`minus1 + 1`), **checked right after the type tables are read and before any block entry is read or hashed** (correction f1): it now takes precedence over `rsrc-block-range` in a file with both defects |
| **`rsrc-block-overlap`** (new, slice 5 correction) | 2 | after every entry passed `rsrc-block-range` and before any hash: take for each table entry the range `[loc, loc + 4 + length)` with `loc = 32 + data offset of the entry` and `length` the UInt32 at `loc`; sort by `loc`; some range starts before the end of the previous one (`loc_k < loc_{k-1} + 4 + length_{k-1}`). Two entries with the same `loc` always trigger it. Ranges that touch (`loc_k = end_{k-1}`) are accepted |

The compare itself has **no** refusal reason: two valid files always compare. Not refused: the same path twice, byte-identical files, different `file_type`, different save versions, a duplicated `(type, id)`, trailing bytes. The XML reasons do not occur. `rsrc-block-overlap` is not in `ERROR_REASONS` or `UNSUPPORTED_REASONS` (exit 2 by the default rule) and also applies to `read-rsrc-inventory`.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. **[fix]** tests use only in-repo files and synthetic bytes and never skip: the eight owner VIs and the control of `docs/research/poc/pair/fixtures/` (hashes read from `pins.json`; the control's hash `8eeaa0b264efa1089db5e4171d54b8c8f9d538515fefbdb9065c6e8b7741b66b` is pinned in the test) and the eight committed pair JSONs next to them. **[env]** tests need the prepared cache and call `self.skipTest(...)` **as a whole** when `LABVIEW_ENVIRONMENT` is unset, an artifact is missing or `pylavi` cannot be imported from the cache; they never skip subtests and then assert a total. Expected values come from the committed pair JSONs read by the test (each pinned by its sha256 below), from `pins.json`, from test-side recomputation (a second parser of the container written in the test, or pylavi payloads), and from the numbers of `## Measurements`: never from the command's own output. A **row digest** is the sha256 of the lines `type id occurrence state left_length left_sha256 right_length right_sha256\n` of the whole sorted resource list (`-` for an absent side). pylavi is imported only inside tests and only from the cache path.

| # | Test (file) | Asserts | Exact expected |
|---|---|---|---|
| C1 | **[fix]** owner logic pairs (`test_read_rsrc_compare_cases.py`) | for the four logic pairs, `read-rsrc-compare` of the pair's two fixtures with their `pins.json` hashes, `--limit 1000`: status `read`, exit 0, `family` `rsrc-binary`, sides' `size`/`sha256`, `summary`, `changed_types`, `whole_file.differing_bytes`, the row digest, and **every row** against the pair JSON: key set, `state` (from `present_in_one_only` and `raw.different`), per side `length`, `sha256` and `offset` (= `file_payload_offset`), and for `different` rows `differing_bytes` (= `raw.differing_byte_count`) and `first_difference` (= `raw.ranges[0].offset`) | Add→Subtract normal: 6334/6335 bytes, 42/42 blocks, equal/different/left_only/right_only 32/10/0/0, changed types `BDHb BDPW BFAL GCDI HIST LVSR MUID NUID SUID VICD`, whole-file differing bytes 4419, digest `4380e702…92f0`; Add→Subtract separate: 4128/4129, 24/24, 20/4/0/0, `BDHb BDPW HIST LVSR`, 1337, `f4369c4b…72f9`; 1→2 normal: 5937/5941, 43/43, 37/6/0/0, `BDHb BDPW DFDS HIST LVSR RTSG`, 1885, `3efd8772…aaeb`; 1→2 separate: 3919/3923, 24/24, 19/5/0/0, `BDHb BDPW HIST LVSR RTSG`, 1315, `4eb1bf02…0e83` (full digests in `## Measurements`); 788 quantities in all eight pairs |
| C2 | **[fix]** owner save-setting pairs (same) | same assertions for the four normal→separate pairs | Add: 6334/4128, 42/24, 16/7/19/1, 24 types (`BDPW BFAL BNID CCST CPC2 CPMp DFDS DLDR DTHP FPHb FPTD GCDI GCPR HIST LIds LVSR NUID SCSR SUID TM80 VCTP VICD VITS vers`), 6018, `322e60af…2dfa`; Subtract: 6335/4129, 42/24, 14/9/19/1, 26 types (the Add list plus `BDHb`, `MUID`), 6059, `864780ff…6e05`; Constant 1: 5937/3919, 43/24, 16/7/20/1, 25 types (the Add list plus `CNST`), 5517, `61125075…5503`; Constant 2: 5941/3923, 43/24, 16/7/20/1, 25 types, 5576, `c1a3dc86…cf77`; `VITS` is the one `right_only` row of each of the four pairs, and `vers` ids 7-10 are `left_only` rows |
| C3 | **[fix]** control, same file, copy, swap (same) | (a) `constant-1-separate.vi` against `constant-1-separate-control.vi`: 24/24 `equal`, `changed` 0, `changed_types` `[]`, `whole_file.identical` false, `differing_bytes` 14, sizes 3919/3927, `container.metadata_size` 847/855; (b) `add-normal.vi` against itself: `same_file` true, 42 `equal`, `identical` true, `first_difference` `null`, `differing_bytes` 0, exit 0; (c) a copy of `add-normal.vi` made by the test in its own temp directory: `same_file` false, `identical` true, 42 `equal`; (d) swapping LEFT and RIGHT of every C1/C2 pair mirrors the result: `left_only` ↔ `right_only`, sizes and `differing_bytes` equal, `different` rows keep `first_difference` and `differing_bytes` | as listed |
| C4 | **[env]** corpus pairs against pylavi (`test_read_rsrc_compare_cases.py`) | three pairs from `actor-framework/` read with pylavi `Resources.load` (payloads keyed `(type, id, occurrence)` by `get_resources` order): the command's `state`, and per side `length` and `sha256`, equal the test-side comparison of pylavi's payloads | `Core/AFDebug/Generate Custom Trace.vi` (sha256 `988277b9…71cfa`) against `Core/ActorFramework/tracing/Generate Custom Trace.vi` (`72487c2a…073c`): 7129/18877 bytes, 29/29 blocks, 13/16/0/0, changed 16, state 29/29, sides 58/58, whole-file differing bytes 18497; `Core/AFDebug/Protected Actor Handle/Open Block Diagram.vi` (`77e0f300…2a02`) against `Core/ActorFramework/Inspection API/Protected Actor Handle/Open Block Diagram.vi` (`facfc64e…4055`): 14046/7906, 27/28, 10/17/0/1, changed 18, 28/28, 55/55, 13207; `Core/AFDebug/Protected Actor Handle/Ping.vi` against `Core/ActorFramework/Inspection API/Protected Actor Handle/Ping.vi`: 15524/8116, 28/27, 12/15/1/0, changed 16, 28/28, 55/55, 14625; the test reads each file's sha256 from the file and skips as a whole if a file is missing |
| C5 | **[env]** bound on the corpus (same) | `read-rsrc-inventory` and `read-rsrc-compare` (each file against itself) on every `.vi/.ctl/.vim` under `actor-framework/` and `pylavi/`: none is refused; the sum of block lengths per file never exceeds the file's `data_size`; none triggers `rsrc-block-overlap` | files 442 (415 + 27); with the 8 owner VIs and the control 451; largest sum of payload lengths 71,682 bytes in a 73,239-byte file (`Test Launch For Nested Actor Without Caller.vi`), 0 refused |
| C6 | **[fix]** check order and refusal of either side (`test_read_rsrc_compare_refusals.py`) | for each of: LEFT missing / directory / symlink; RIGHT missing / directory / symlink; LEFT a `.lvproj`, `.vit` with `RSRC` magic, `.exe`; RIGHT the same; a side over 16,777,216 bytes (sparse); wrong `--expect-left-sha256`; wrong `--expect-right-sha256`; truncated side with right and wrong hash: reason, exit and `message` prefix per the check order; top-level `path`/`family`/`sha256`/`size`/`gap` describe the refused side; `rsrc` `null`. Both sides bad: LEFT's reason. **RIGHT is never opened** when LEFT is refused at steps 2-6 (the test records every path passed to `open`/`os.open` as `NoKeyPeeking` does, `tests/test_read_outline_values.py:190-199`); a bad RIGHT hash with a truncated LEFT is `rsrc-truncated` only after both hashes pass: with a wrong RIGHT hash it is `original-hash` `right: ` | reasons and exits as the check order; message prefixes `left: ` / `right: ` |
| C7 | **[fix]** refusal controls per side (same) | `tests/rsrc_support.py` builds a valid file; the 20 mutations of slice 5 (`0259` "Refusal controls") applied to LEFT and then to RIGHT give the row's reason, exit 2, the right prefix; the valid control and the `trailing bytes` mutation stay `read`; plus `rsrc-block-limit` (1025 one-byte blocks, and 1025 blocks with a bad range in the last entry: `rsrc-block-limit`), `rsrc-block-overlap` (two entries with one data offset; an entry starting 4 bytes inside the previous block whose first 4 payload bytes are zero; the C8 file) and the touching case (second block exactly at the end of the first: `read`) | as listed; measured on the prototype (`## Measurements`, "Overlap controls") |
| C8 | **[fix]** bounded work (same) | the C2 case of review #1163: a file of about 1 MiB (1,045,884 bytes) with a `LVSR` block and 64 `LIbd` entries (ids 0-63) sharing one 1,044,448-byte payload (126 × `0x7E` then `0x00`, repeated): `read-rsrc-inventory` and `read-rsrc-compare` (that file as LEFT, a valid file as RIGHT) refuse `rsrc-block-overlap`, exit 2, in under 5 s wall time; the test also patches `hashlib.sha256` to count calls: only the whole-file hashes occur (1 for the inventory, 2 for the compare), **no payload is hashed** before the refusal | measured refusal 0.06 ms in the prototype parse; merged code 387.7 s on this file (`## Slice 5 corrections`) |
| C9 | **[fix]** keying, order, one-sided rows (same file as C3) | synthetic pairs from the builder: (a) left `LIvi` 0, `TITL` 0 and 1, right `TITL` 0 and `PRT ` 0: rows sorted `(LIvi,0,0) (PRT ,0,0) (TITL,0,0) (TITL,1,0)` by type bytes; states `left_only`, `right_only`, `equal`, `left_only`; (b) the same `(type, id)` twice on both sides (occurrence 0 and 1) with the payloads swapped on the right: both rows `different`, each matched by occurrence in table order; (c) a block with a 0-byte payload on both sides: `equal`, `first_difference` `null`; against a 1-byte payload: `different`, `first_difference` 0, `differing_bytes` 1; payloads `ab` and `abc`: `first_difference` 2, `differing_bytes` 1; (d) one payload a prefix of the other, and equal-length payloads differing in the last byte only | as listed |
| C10 | **[fix]** paging (same) | a synthetic pair with 450 blocks per side, all different: pages 200, 200, 50 with `next_offset` 200, 400, `null`; the concatenated entries equal `--limit 1000`; `--offset 450` and `--offset 9999` give `returned` 0, `next_offset` `null`, exit 0; `left`, `right`, `whole_file` and `summary` are identical on every page | as listed |
| C11 | **[fix]** envelope and no native claim (`test_read_rsrc_compare_cli.py`) | in **every** result of C1-C10, C12-C14 and C16 (success, refusal and usage): field set `FIELDS \| {"rsrc"}` (17), `values` `[]`, `case` `null`, `root` `null`, `version_declaration` `{"attribute": null, "value": null, "authority": "declaration-only"}`, `native.*` `unexecuted` and `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score; `limits` contains `No LabVIEW was run`, `which bytes differ`, `not what a difference means`, `may differ`; on success `rsrc` has exactly the key `compare` and its keys are those of `## Interface`; no key of `rsrc` is named `save_version`, `selected`, `meaning`, `agree`, `verdict` or `correct`; the slice 1-5 commands still output exactly their field sets | all results |
| C12 | **[fix]** read-only, no temp file (same) | sha256 of LEFT and RIGHT, a sentinel and the listing (names, sizes, mtimes) of the workspace and of `docs/research/poc/pair/fixtures/` are unchanged after every command of C1-C10; the command runs with `TMPDIR` set to a test-owned empty directory that stays empty; the files opened by the command are LEFT and RIGHT only, in `rb`; `src/lvagent/` contains no `import pylavi`, `import pylabview`, `inspect_vi`, `pair_diff` (AST scan, extending the V11 scan) | each path |
| C13 | **[fix]** `usage` refusal (same; compare `tests/test_read_rsrc_cli.py` V14) | base arguments `read-rsrc-compare <add-normal> <add-separate> --expect-left-sha256 <h1> --expect-right-sha256 <h2>`, through `cli.main`, plus **one** extra at a time: `--expect-sha256 H`; `--case X`; `--locator L`; `--under /P`; `--member-index 0`; `--member-path p`; `--expect-member-sha256` with 64 hex digits; `--limit 0`; `--limit 1001`; `--limit x`; `--limit 1.5`; `--offset -1`; `--offset x`; `--offset 1.5`; `--bogus`. Without the extra: either `--expect-*-sha256` removed; a bad form (`abc`, 63 or 65 hex digits, 64 characters with a `g`) for each; `LEFT` removed; `RIGHT` removed. `--case X` with a **missing** `LEFT` is `usage`, not `path-not-regular-file`. For each: one JSON object on stdout; 17 fields; `command` `read-rsrc-compare`, `status` `error`, `reason` `usage`, `rsrc` `null`, `sha256` `null`, `size` `null`, `path` `null`; neither file opened (recorded as C6); upper-case hex in a valid expected hash is **not** usage (control reads, exit 0) | exit 1 for each listed row; 0 for the control |
| C14 | **[fix]** slice 5 and XML commands unchanged (same) | `read-rsrc-inventory` on the nine owner files gives results equal to the V1 expectations (blocks digests of `0259`); `read-xml-values`, `read-xml-outline` (both forms) on `add-separate.vi` still give the stdout sha256 values of V12 (`91836550…00ce`, `c6e32d0b…1893`); the full slice 1-5 suite passes with **no test changed except** the named additions below | 311 tests before this slice (with the cache; 38 skipped without it) |
| C15 | docs (`test_read_rsrc_compare_cli.py`) | `docs/product/cli.md` has a reading slice 6 section naming the command, `rsrc-block-overlap`, the spec file and its sha256; `--help` names `read-rsrc-compare` and its options | present |
| C16 | **[fix]** pair JSON pins (`test_read_rsrc_compare_cases.py`) | the eight pair JSONs have the sha256 of `## Measurements` (a changed reference fails with its name, not silently) | as listed |

The named additions to slice 5 tests are V15-V17 and the f2/f3 items of `## Slice 5 corrections`; all other slice 1-5 tests are unchanged. C1-C3, C6-C16 run without `LABVIEW_ENVIRONMENT`; only C4 and C5 need it. C1-C5 prove only that the command reports what two parsers and the committed reference say about payload bytes; they do not show what any difference means.

## Measurements

Run from the repository root, read-only, on the prepared cache, `python3 -B`. **Prototype:** the parse of `rsrcread.py` with the three corrections, the compare and the linear scan of the appendix (`.session/m/proto6.py`, `scan6.py`, `builder.py`), written by me for this spec. **Independent reference** for the owner pairs: the eight committed pair JSONs, produced by `pair_diff.py` through the pinned pylavi `Resources.load` plus `inspect_vi.rsrc_resources` (two further implementations of the container; I did not run them again). For the corpus pairs: pylavi `Resources.load` called by my script (`get_resources` order gives `occurrence`). The container parse itself is slice 5's (451/451 files agree with pylavi, `0259` `## Measurements`); what is new and measured here is the keying, the states and the byte counts. I read `pair_diff.py:88-226` before writing the prototype, so the compare logic is not independent in design, only in code.

### Owner pairs against the committed pair JSONs (`m_pairs.py`)

Compared per pair: file sizes (2), block counts per side (2), the key set `(type, id, occurrence)` (1), the set of changed resources (resources with `present_in_one_only` or `raw.different`) (1), the list of changed types (1), whole-file differing bytes (1), per present side `length`, `sha256` and payload `offset` (one comparison per side), and per differing resource `differing_bytes` and `first_difference` (2 each).

| Pair (left → right) | Sizes | Blocks | equal / different / left_only / right_only | Changed | JSON `differing_resources` | Agreeing / compared |
|---|---|---|---|---:|---:|---|
| add-normal → subtract-normal | 6334 → 6335 | 42 / 42 | 32 / 10 / 0 / 0 | 10 | 10 | 112 / 112 |
| add-separate → subtract-separate | 4128 → 4129 | 24 / 24 | 20 / 4 / 0 / 0 | 4 | 4 | 64 / 64 |
| constant-1-normal → constant-2-normal | 5937 → 5941 | 43 / 43 | 37 / 6 / 0 / 0 | 6 | 6 | 106 / 106 |
| constant-1-separate → constant-2-separate | 3919 → 3923 | 24 / 24 | 19 / 5 / 0 / 0 | 5 | 5 | 66 / 66 |
| add-normal → add-separate | 6334 → 4128 | 42 / 24 | 16 / 7 / 19 / 1 | 27 | 27 | 108 / 108 |
| subtract-normal → subtract-separate | 6335 → 4129 | 42 / 24 | 14 / 9 / 19 / 1 | 29 | 29 | 112 / 112 |
| constant-1-normal → constant-1-separate | 5937 → 3919 | 43 / 24 | 16 / 7 / 20 / 1 | 28 | 28 | 110 / 110 |
| constant-2-normal → constant-2-separate | 5941 → 3923 | 43 / 24 | 16 / 7 / 20 / 1 | 28 | 28 | 110 / 110 |
| **total** | | | | | | **788 / 788** |

Whole-file differing bytes (product = JSON `whole_file.differing_byte_count`): 4419, 1337, 1885, 1315, 6018, 6059, 5517, 5576. The 55 differing resources (10+4+6+5+7+9+7+7) agree on `differing_bytes` and `first_difference` (110 quantities, inside the 788). **Disagreements: none.** Differences of definition, not of result: (a) the JSON's `different` also counts a changed resource name or decompressed bytes; 0 of 307 rows are changed by those alone, so `differing_resources` equals the product's `changed` in 8/8 pairs; (b) the JSON's `present_in_one_only` is the product's `left_only`/`right_only`; (c) the JSON's `file_payload_offset` is the product's `offset` (equal in every present side); (d) `occurrence` keying is the same rule, derived from pylavi order there and from table order here; no duplicated `(type, id)` exists in these files (nor in 451/451 corpus files), so that rule is **untested on real data**.

Changed types per pair (product = JSON, 8/8): logic pairs as in C1; save-setting pairs: Add (24) `BDPW BFAL BNID CCST CPC2 CPMp DFDS DLDR DTHP FPHb FPTD GCDI GCPR HIST LIds LVSR NUID SCSR SUID TM80 VCTP VICD VITS vers`; Subtract (26) `BDHb BDPW BFAL BNID CCST CPC2 CPMp DFDS DLDR DTHP FPHb FPTD GCDI GCPR HIST LIds LVSR MUID NUID SCSR SUID TM80 VCTP VICD VITS vers`; Constant 1 and 2 (25 each) `BDPW BFAL BNID CCST CNST CPC2 CPMp DFDS DLDR DTHP FPHb FPTD GCDI GCPR HIST LIds LVSR NUID SCSR SUID TM80 VCTP VICD VITS vers`. The Subtract list is the Add list plus `BDHb` and `MUID`; the Constant list is the Add list plus `CNST`. These match findings-0105.md:28-29 and :55-62 (logic pairs: 10 and 4, 6 and 5 changed types as listed there; `VICD` only in normal files; `VITS` only in separate files; `CNST` lost by the constants).

Row digests (sha256 of the lines defined in `## Tests`; the prototype's equal the digests recomputed **from the committed pair JSON alone**, 8/8, `m_jsondigest.py`): `4380e7025375cbd28f52f7f7797040a835c2c257664469c9c265529df18992f0` (add-normal→subtract-normal), `f4369c4b1c98240ba1d7d29924e1d95ced34efc7c2844dbdfcb257966ae472f9`, `3efd8772f88535440aada7b671a22765e28f52cfd3134ff414ef57c40645aaeb`, `4eb1bf02421c4444deab535cc6fb1aadfcec0059ea42a3a090ca811227c70e83`, `322e60af26b124ef1de87e762832afb5e3dc60c406aefc45c70e4dbe62cd2dfa`, `864780ffd58dafe17d7ab1bab26d3b4fac27311f1179be9ae02aa599863a6e05`, `61125075836ecba99238f1643b6019fb27e5d6dcb216def6d8b9437586685503`, `c1a3dc86be43f76a359a69c51ac0077e031df2f13713bf2ebbdca0dfe196cf77` (in the order of the table).

Pair JSON sha256 (pinned by C16): `add-normal--subtract-normal.json` `b448884b87a4c665de3da386953b993db0b502a05635f805ef14b5df02830925`; `add-separate--subtract-separate.json` `86b3d8db49fea48fa706fbff0107617122332b3862f941d1ab2e5f0eef964836`; `constant-1-normal--constant-2-normal.json` `16fd8ed26f84896d5c28df3cd8d470953435d8b333a60e908be5dd6476bf71df`; `constant-1-separate--constant-2-separate.json` `7a3c747f181208800bfe6920702da1e536545960841a4229db2c2d7655e81d62`; `add-normal--add-separate.json` `8b588997da12295ebacbf487ccaa9895828afdc30abb369287961e7fb22dbe71`; `subtract-normal--subtract-separate.json` `359893960145ff1bc665b2fa5d3d90d6ba65e34520030ceb1778ca7c110d89f0`; `constant-1-normal--constant-1-separate.json` `757417316390d8ca7206fc4f82e2e2517ef03443c52d1aba9a885661896f40fd`; `constant-2-normal--constant-2-separate.json` `4efa1e2a8ad9fabdc7bf35faa9b7982f3b80c09542b01596912baeeb99189928`.

### Pairs beyond the owner files (`m_extra.py`, pylavi payloads as reference)

| Pair | Sizes | Blocks | equal / different / left_only / right_only | Changed | Agreeing states | Agreeing side fields (length, sha256) | Whole-file differing bytes (prototype only) |
|---|---|---|---|---:|---|---|---:|
| `constant-1-separate.vi` → `constant-1-separate-control.vi` (the #532 Save As control) | 3919 → 3927 | 24 / 24 | 24 / 0 / 0 / 0 | 0 | 24 / 24 | 48 / 48 | 14 |
| `actor-framework` `Core/AFDebug/Generate Custom Trace.vi` → `Core/ActorFramework/tracing/Generate Custom Trace.vi` | 7129 → 18877 | 29 / 29 | 13 / 16 / 0 / 0 | 16 | 29 / 29 | 58 / 58 | 18497 |
| `Core/AFDebug/Protected Actor Handle/Open Block Diagram.vi` → `Core/ActorFramework/Inspection API/Protected Actor Handle/Open Block Diagram.vi` | 14046 → 7906 | 27 / 28 | 10 / 17 / 0 / 1 | 18 | 28 / 28 | 55 / 55 | 13207 |
| `Core/AFDebug/Protected Actor Handle/Ping.vi` → `Core/ActorFramework/Inspection API/Protected Actor Handle/Ping.vi` | 15524 → 8116 | 28 / 27 | 12 / 15 / 1 / 0 | 16 | 28 / 28 | 55 / 55 | 14625 |
| `add-normal.vi` → `add-normal.vi` (same file) | 6334 → 6334 | 42 / 42 | 42 / 0 / 0 / 0 | 0 | 42 / 42 | 84 / 84 | 0 |

Row digests: control `49f7708686d50008b706ae1b627fa91761e77f107a42119f5714fe1a7ad27060`; Generate Custom Trace `b03a0689320c43c21688dd0453e668825a33e4dcf4f3c52b181ae2770da0a844`; Open Block Diagram `130caf290356272e9c937b5f5f4656546556858312b229864e060c4445c1292a`; same file `f2623cb676345220deedffe2c11f71313fd4fa0b29b742f155de511849db003f`. The three AF pairs share a file name, not a known history; nothing says one file derives from the other. The Save As control: all 24 payload hashes equal, the container `metadata_size` differs (847 against 855), so the 14 differing positions lie outside the payloads (1 in the header, byte 23, the low byte of the metadata size; 13 at or after the metadata offset 3072; 0 in the data section, `m_saveas.py`): a resource-level compare **cannot see them**.

### Decisions: what the 307 rows say (`m_decomp.py`)

307 rows in the eight pair JSONs; raw-different 137 (one-sided 82, both sides 55); rows with a decompressed form 48 (types `BDHb DFDS FPHb GCDI TM80 VCTP VICD`); raw-different with a decompressed form 32, of which decompressed-equal **0**; decompressed-different with raw-equal **0**; changed by name alone **0**; most positional ranges in one resource 41.

### Output size and speed of the compare (`m_final.py`)

Eight owner pairs: 17,094-29,655 bytes at `--limit 200` (the prototype result omits the fixed `note`, about 160 bytes); one entry 396 bytes with `indent=2`; 1024-against-1024 blocks, all different: 1024 entries, 587,180 bytes for a page of 1000, 0.01 s. Two 15,728,816-byte files with one 15 MiB block each differing everywhere: 0.17 s (hash, parse and positional count; the count uses an integer XOR and `bytes.count`, no Python loop per byte).

### Overlap controls (`m_overlap.py`)

Synthetic 3-block file (`LVSR`, `TITL` 0 and 1; the first `TITL` payload `00 00 00 00 61 62 63 64`): control `read`; second `TITL` entry given the first one's data offset: `rsrc-block-overlap`; given that offset + 4 (its length word is then the zero word inside the first payload): `rsrc-block-overlap`; given the offset + 12 (touching): `read`; 1025 one-byte blocks: `rsrc-block-limit`; the same with a bad range (`0x00FFFF00`) in the last entry: `rsrc-block-limit` (slice 5 gives `rsrc-block-range`); a bad range alone: `rsrc-block-range`.

## Slice 5 corrections

Policymaker #1165 (suggestion from review #1163). Scope: `read-rsrc-inventory` and the new command. Review #1163's findings f1-f3 are implementation items below; f4 needs no action.

### The bound

| Item | Decision |
|---|---|
| **Rule** | the byte ranges `[loc, loc + 4 + length)` of the table entries (length word and payload) are **pairwise disjoint**; no table entry shares or overlaps another's bytes |
| **Value** | work is bounded by the data section: the bytes hashed per file are at most `data_size`, which is at most the file size, at most 16 MiB (`MAX_SIZE`); `read-rsrc-compare` reads two files, so at most 32 MiB hashed. No byte of a file is hashed or scanned twice |
| **Unit and place** | bytes; in `rsrcread.parse`, after the type tables are read, after the entry loop (every entry passed `rsrc-block-range`) and **before the first `hashlib.sha256` call** |
| **Refusal** | `rsrc-block-overlap`, exit 2 (row in `## Refusals`); applies to either side of the compare, with the `left: `/`right: ` prefix |
| **Companion limits** | block count up front (f1): total entries over all types checked before any entry is read; the existing 16 MiB file bound; paging only materialises the requested strings (below) |

**Why this and not a total-byte limit.** (1) A total limit that admits every legal file must be as large as the file bound: all 451 corpus files are tight (blocks back to back, payload bytes plus length words plus padding fill the data section; largest payload sum 71,682 of a 71,872-byte data section, 99.7%, `m_margin.py`), so any limit below `data_size` refuses real files and any limit at or above it only restates "no sharing". (2) A limit sized to the corpus (73 KB) would be arbitrary against the 16 MiB file bound. (3) Sharing or overlap occurs in none of 451 files and is the only way to make the work larger than the file; refusing it also keeps per-resource byte counts and `offset` fields unambiguous in the compare (no byte belongs to two resources). Cost: one sort of at most 1024 ranges.

**Measurement on the corpus (`m_corpus.py`, `m_margin.py`).** The 442 corpus files (415 `actor-framework`, 27 `pylavi`), the eight owner VIs and the Save As control, 451 distinct files by path and by sha256: **451 parsed, 0 refused** (so none of the 450 asked for, and none of the control); no file triggers `rsrc-block-overlap`; most blocks 51 (limit 1024); largest block 38,198 bytes; **largest hashed total 71,682 bytes, in `Test Launch For Nested Actor Without Caller.vi` (73,239 bytes): 97.9% of its file size and 99.7% of its data section**; the most scanned bytes in one file (`LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL`, `STRG` payloads) 7,191 (`Stop Autostop Nested Actors_Stops Nested Actors.vi`), 403,650 over all 451. Parsing all 451 files with the bounded parse takes 0.05 s. The gap between consecutive blocks is 0-3 padding bytes in 451/451 files. Against the file bound, the largest corpus file uses 0.4% of 16 MiB.

### Review #1163 case C2 reproduced

Review #1163 recorded 251 s for a 1 MiB file whose 64 table entries share one printable `LIbd` payload (`cost-probes-output.txt`, a release asset not staged in this session; its payload bytes are not known to me). Rebuilt here (`m_c2.py`): 1,045,884 bytes, a `LVSR` block and 64 `LIbd` entries (ids 0-63) at one data offset, the 1,044,448-byte payload being 126 × `0x7E` then `0x00`, repeated (every length byte starts a check that fails after about 63 bytes).

| Run | Result | Time |
|---|---|---:|
| merged `read_rsrc_inventory` (`64ec85e3`), this file | status `read`, 0 strings | **387.7 s** |
| merged code, the same payload once (a single entry) | `parse` + `scan_strings` | 6.67 s |
| prototype parse with the bound, this file | `rsrc-block-overlap` | **0.06 ms** |
| prototype parse, the single-entry file | 2 blocks | 0.72 ms |
| prototype linear scan of the single payload (`pascal_scan` + `non_ascii_candidates`) | 0 strings, 0 candidates | 0.36 s |

Different payloads give different times (251 s there, 387.7 s here); both are minutes for a 1 MiB file, and the cost is **per table entry** (64 entries × one scan), which only sharing can multiply.

### A second cost found: the scan is quadratic in one block

Independent of sharing, `pascal_scan` and `non_ascii_candidates` check up to 255 bytes at each position: the adversarial payload above costs 3.18 s and 2.75 s per MiB (`m_scan.py`: 6 s per MiB, so a spec-valid 16 MiB file with one such block would take about 95 s; estimated, not run). The corrected scan finds, with `bytes.translate` and a forward `bytes.find`, the next non-printable position once and reuses it: **the same output** (equal on 1751/1751 corpus blocks of the five scanned types, 367,126 bytes, and on 3000/3000 random payloads, seed 6) and linear time: 0.19 s and 0.18 s per MiB; 4 MiB 1.42 s; 15 MiB 5.35 s; 15 MiB of 5-byte strings 4.60 s (`m_big.py`). It needs **no new import** (the import set of `rsrcread.py` is pinned at `tests/test_read_rsrc_cli.py:177`; a version with `re` failed that test in a trial and was dropped).

### Third cost: memory of the string list

`scan_strings` builds every entry dict before paging. 1 MiB of 5-byte strings: 174,762 entries, 101 MiB peak; 4 MiB: 699,050 entries, 345 MiB (`m_mem.py`); about 1.4 GiB at 16 MiB (extrapolated). Counting `total_entries` and `long_values` in one pass and building only the requested page gives the same output with 30 MiB at 4 MiB and 87 MiB at 15 MiB (measured, `m_mem2.py`). This is not a #1163 finding; it is listed because the task asks for a bound on scan work.

### Trial of all corrections against the merged tests

A copy of the repository in `/tmp` with only `rsrcread.py` changed (block limit up front, overlap refusal, linear scan; the page-only change was measured separately): **311 tests run, 0 failures, 0 errors**, with the cache (0 skipped) and without it (38 skipped, the six [env] slice 5 tests as whole methods). No existing test needed a change; the 20 refusal controls, the 442-file agreement tests and V6/V6b pass unchanged.

### Implementation items

1. **#1163 f1** (Low): `src/lvagent/rsrcread.py:79-92`. Replace the loop that hashes while appending and checks `len(blocks)` after it (`:91-92`) by: sum the entry counts after the type tables (`:70-78`) and refuse `rsrc-block-limit` before any entry is read; then collect `(loc, loc + 4 + length, type, id, length)` for every entry with the two range checks of `:84-88`; sort by `loc` and refuse `rsrc-block-overlap` when a range starts before the previous end; only then build `blocks` with `hashlib.sha256`. Review #1163 measured 10,000 entries sharing 4 MiB at 24.1 s against 2.5 s for 1,025 entries; the prototype refuses either before hashing. New tests V15 (below).
2. **#1163 f2** (Low): the V9 envelope. In `tests/test_read_rsrc_cases.py:198-210` (`results()`, the results of V4-V6) and `:360-383` (V6b and the `Actor Core.vi` result) pass every result through `assert_rsrc_no_native_claim` (`tests/rsrc_support.py`); in `tests/test_read_rsrc_cli.py:259-276` (`assert_usage`) add the assertions of the other envelope fields: `case` `None`, `root` `None`, `version_declaration == {"attribute": None, "value": None, "authority": "declaration-only"}`, and no field value equal to `correct`, `MET` or a number used as a score. Also V10b.
3. **#1163 f3** (Low): the V11 checks. `tests/rsrc_support.py:268-279` (`read_inventory`) runs in-process with no `TMPDIR` or input-hash check: make it set `TMPDIR` to a test-owned empty directory for the call (and assert it is still empty afterwards) and compare `sha256` of the input file before and after; the commands of V1-V6 and V10b then carry the V11 guarantees, not only the owner fixtures re-run at `tests/test_read_rsrc_cli.py:152-158`.
4. **Linear scan and page-only strings** (this spec): replace `pascal_scan` and `non_ascii_candidates` (`rsrcread.py:122-146`) and `scan_strings` (`:173-189`) as described; no new import. Tests V16, V17.
5. **V15** [fix] (`tests/test_read_rsrc_refusals.py`): the `rsrc-block-overlap` controls of C7 on `read-rsrc-inventory`, the C8 file (inventory, under 5 s, `hashlib.sha256` not called) and 1025 blocks with a later bad range giving `rsrc-block-limit`. **V16** [fix]: the linear scan equals a test-side copy of the previous scan on 3000 random payloads (seed 6, sizes 0-400, the three alphabets of `m_scan.py`) and on all block payloads of the nine owner files; one adversarial 1 MiB `LIbd` payload finishes in under 5 s (measured 0.36 s; the previous code 6.7 s). **V17** [env]: the same equality on all 1751 scanned blocks of the 442 corpus files, skipped as a whole without the cache. **V17b** [fix]: `tracemalloc` peak of `read-rsrc-inventory` on 4 MiB of 5-byte strings is below 100 MiB (measured RSS 30 MiB for the page-only scan; the previous code 345 MiB).
6. **Docs**: the implementation adds `rsrc-block-overlap` to the slice 5 section of `docs/product/cli.md` and writes the slice 6 section there. The slice 5 spec (`0259`) is not edited; this file is the amendment of its refusal table (:116-119) and its "unmeasured" line (:254).

## Gaps

- **No LabVIEW was run, no native reference exists.** Nothing here establishes LabVIEW behaviour. Agreement with the committed pair JSONs and with pylavi shows readers of the same bytes agree, not what the bytes mean. **The meaning of a difference stays native-only** (`unverified-native-required`): the command says which resources and bytes differ, never that a difference is a diagram change, a logic change, a save-setting effect or an edit.
- **Serialization churn is not isolated.** findings-0105.md:85 names it: no unchanged-diagram repeated-save or Save As control separates it from the requested change. One Save As control exists (#532, `constant-1-separate-control.vi`, `authoring-532.md`): all 24 of its payloads equal the original's and 14 bytes differ outside payloads, which the compare cannot see. That is one file, one operation: it says nothing about a re-save of the other files, and every logic pair changes `BDPW`, `HIST` and `LVSR` (findings-0105.md:28-29). A reader of a compare result must not attribute those types to the edit.
- **Resource names and metadata are not compared** (decision 4). A change only in a resource name or the metadata section looks like "no difference" at resource level; `whole_file` shows it (14 positional bytes in the control).
- **Positional counts exaggerate shifted data** (findings-0105.md:84): `differing_bytes` is not a count of edits; see `note`.
- **Occurrence keying is untested on real data**: no duplicated `(type, id)` exists in the 451 files; reordered duplicates would match by position (`pair_diff.py` says the same: "reordered duplicates require manual interpretation").
- **Reference independence is partial.** The eight owner pairs are checked against JSON written by other code (pylavi, `inspect_vi`), but the compare logic of the prototype follows `pair_diff.py` (I read it). The three corpus pairs have no `pair_diff.py` output; their reference is pylavi payloads and a one-line comparison; their whole-file counts have no reference at all.
- **Member and archive mode is out** (zip, `.vip`, `.llb`: it would extend coverage below 20.0, slice 5 spec :89 and :250), and so is the **XML reference inventory** (study :54); both stay later candidates. No filter option (`--only-different`) is specified; a caller filters on `state` (paging keeps a page at most 587 KB).
- **Corpus bias** as slice 5: one framework, pylavi tests and eight owner files; no `.vit`, `.ctt`, `.llb`; saves 20.0-26.x.
- **Unmeasured:** the compare on corrupt but structurally valid files beyond the controls above; the 95 s estimate for a 16 MiB adversarial block under the old scan (the 6.7 s for 1 MiB is measured, the scaling is not); memory of the compare for two 16 MiB files (two buffers plus the XOR integers, estimated under 200 MiB, not measured).
- **Owner acceptance.** #1086 accepts no reader; this slice would be product code awaiting its own review and an owner decision.

**Decisions the reviewer should check:** (1) the result sits in `rsrc.compare`, the 17-field object is kept, `path`, `sha256`, `size` are `null` on success; (2) refusal of one side: slice 5 reasons with a `left: `/`right: ` prefix, top-level fields describing the refused side, RIGHT untouched after a LEFT refusal; (3) the same path or identical files are not refused; (4) exit 0 whatever the comparison says; (5) no decompressed sizes and no byte ranges, but `first_difference` and `differing_bytes` (55/55 agreement); names and metadata not compared; (6) the bound is the refusal of overlapping or shared entries (`rsrc-block-overlap`) plus the up-front block count, a linear scan and page-only strings, with **0 of 451** corpus files refused; (7) the C2 reproduction (387.7 s merged, 0.06 ms with the bound) is on a payload of my own choice; (8) the 311-test trial used a modified copy of one source file, not the repository.

**Next decision:** an independent review of this spec (recheck the pins, the 788 quantities, the 451-file bound run and the C2 timings), then one `implementation` task for `read-rsrc-compare` and the slice 5 corrections, citing this file and its sha256.

## Appendix: reference algorithm (prototype used for the measurements; not product code)

```python
import hashlib, struct

MAX_BLOCKS = 1024

class Refusal(Exception):
    def __init__(self, reason, message): super().__init__(message); self.reason, self.message = reason, message

def parse(raw):                        # slice 5's parse with the corrections; header checks as in 0259 appendix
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
    if fhs != 32 or mhs != 52 or names_off > msize or count > (msize - 56) // 12: raise Refusal("rsrc-table", "")
    list_end, types, last, total = base + 4 + count * 12, [], 0, 0
    for i in range(count):
        t, minus1, off = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        if i and off <= last: raise Refusal("rsrc-table", "")
        last, table, entries = off, base + off, minus1 + 1
        if table < list_end or table + entries * 20 > meta + msize: raise Refusal("rsrc-table", "")
        total += entries
        types.append((t.decode("latin-1"), table, entries))
    if total > MAX_BLOCKS: raise Refusal("rsrc-block-limit", "")           # f1: before any entry is read
    spans = []
    for t, table, entries in types:
        for e in range(entries):
            rid, _, _, rel, _ = struct.unpack_from(">IIIII", raw, table + e * 20)
            loc = start + rel
            if loc + 4 > meta: raise Refusal("rsrc-block-range", "")
            length = struct.unpack_from(">I", raw, loc)[0]
            if loc + 4 + length > meta: raise Refusal("rsrc-block-range", "")
            spans.append((loc, loc + 4 + length, t, rid, length))
    prev = 0
    for loc, end, *_ in sorted(spans):                                       # the bound
        if loc < prev: raise Refusal("rsrc-block-overlap", "")
        prev = end
    return [{"type": t, "id": rid, "offset": loc + 4, "length": length,
             "sha256": hashlib.sha256(raw[loc + 4:end]).hexdigest()} for loc, end, t, rid, length in spans]

def positional(a, b):                  # (first differing index or None, differing positions); integer XOR, no per-byte loop
    m = min(len(a), len(b))
    x = (int.from_bytes(a[:m], "big") ^ int.from_bytes(b[:m], "big")).to_bytes(m, "big") if m else b""
    nonzero = m - x.count(0)
    count = nonzero + abs(len(a) - len(b))
    if count == 0: return None, 0
    return (m - len(x.lstrip(b"\0")) if nonzero else m), count

def keyed(blocks):                     # (type, id, occurrence) -> block, occurrence in the file's own table order
    seen, out = {}, {}
    for b in blocks:
        occ = seen.get((b["type"], b["id"]), 0); seen[(b["type"], b["id"])] = occ + 1
        out[(b["type"], b["id"], occ)] = b
    return out

def compare(lraw, rraw):               # rows sorted by (type, id, occurrence); state as in `## Interface`
    L, R = keyed(parse(lraw)), keyed(parse(rraw)); rows = []
    for key in sorted(L.keys() | R.keys()):
        a, b = L.get(key), R.get(key)
        state = ("left_only" if b is None else "right_only" if a is None
                 else "equal" if (a["length"], a["sha256"]) == (b["length"], b["sha256"]) else "different")
        first = diff = None
        if state == "different":
            first, diff = positional(lraw[a["offset"]:a["offset"] + a["length"]], rraw[b["offset"]:b["offset"] + b["length"]])
        rows.append((key, state, a, b, first, diff))
    return rows, positional(lraw, rraw)

# linear scan (replaces the quadratic all() check; same output): BAD[x] is 1 for a byte outside 0x20..0x7E;
# flags = payload.translate(BAD); next_bad(i) = flags.find(b"\x01", i) cached while i grows; emit when
# n >= 4 and i + 1 + n <= size and next_bad(i + 1) >= i + 1 + n (non_ascii_candidates: the same with CTL and HIGH tables).
```
