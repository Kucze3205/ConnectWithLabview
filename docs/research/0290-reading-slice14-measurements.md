# Reading slice 14 measurements: linker records (LIvi / LIfp / LIbd)

Part 1 of the two-session spec (task #1294). Measurement only; `src/`, `tests/`, `benchmark/protocol.md` unchanged.
Scripts and raw output: `.session/artifacts/` (`measure.py`, `probe.py`, `entries.jsonl`, `idents.json`).
Corpus: `LABVIEW_ENVIRONMENT` actor-framework (405 .vi, 9 .ctl, 1 .vim) + pylavi 27 .vi = 442 files.

## Sources

Pinned: pylavi `35d2a03`, actor-framework `371c631` (both under `LABVIEW_ENVIRONMENT`; sessions offline). Decision (turn 10): pylavi only; pylabview `LVlinkinfo.py` is not prepared.

| Rule | Source |
|---|---|
| `PTH0` = `"PTH0"`, u32 byte_count, u16 type, u16 count, then pascal strings (1-byte length) until byte_count; type 0 absolute, 1 relative, 2 not-a-path (no elements), 3 UNC; empty-name element = parent (`..`); byte_count 0 allowed | pylavi `data_types.py:446-473` (consts), `:526-573` (`from_bytes`), `:478-480` (empty name = `..`); count == element number is a corpus fact (0 violations in 3,599 paths) |
| Find paths by scanning for `PTH` | pylavi `validate.py:302-314` `find_paths`; used on `LIvi` only at `:517` |
| `PTH1`/`PTH2` (4-char type, 16-bit strings) | pylavi `data_types.py:449,531-545`; **0 occurrences** in the corpus; not decoded |
| Block header: u16 `1`, 4-char ident (`LVIN`/`LVCC` in LIvi, `FPHP` LIfp, `BDHP` LIbd), u32 entry count | **corpus only**: header count == number of entry markers in 1,326 of 1,326 blocks |
| Entry: u16 `2`, 4-char ident, u32 field `n`, then the bytes up to the next entry marker, holding 1-4 `PTH0` paths | **corpus only**: every one of 3,599 paths lies inside an entry; 0 orphans |

No public source in the prepared tree for: the entry framing (marker, ident, `n`), what the idents mean, the fields between `n` and the path (qualifier strings, flags such as `02 07 00`), and what a second path means. pylavi only needs paths. Ident meaning (`TDCC` typedef, `VICC` control, `VIVI` sub-VI ...) is an **inference** from the file suffix of the path (see Coverage), not a documented fact.

## Layout

Method 1 = own strict scan (`.session/m/measure.py`, `list.py`); method 2 = pylavi `find_paths` (`second.py`): the (type, components) lists are equal for all 1,326 blocks (empty `PTH0`, byte_count 0, skipped on both sides). Listing offset `@` is the low byte of the entry marker (the u16 starts one byte earlier). Path: `t` type, `""` = parent. `n` is the u32 after the ident, as stored.

`Actor Core.vi` (`actor-framework/Core/ActorFramework/Actor/`, sha256 `135d50e6...`, LIvi 148 B):
- LIvi hdr LVIN count 2: `@11 VILB n=0` t1 `[""] Actor.lvclass`; `@52 VICC n=0` t1 `["", Actor.lvclass, Actor.ctl]`
- LIfp hdr FPHP count 2: `@11 FPPI n=1` t1 `["", Actor.lvclass]`; `@97 DDPI n=0` t1 `["", Actor.lvclass]`
- LIbd hdr BDHP count 8 (1,023 B): `@11 IUVI n=2` t1 `Priority Dequeue.vi` + t1 `Message Priority Queue.lvclass`; `@243 IUVI` `Stop.vi` + empty path; `@339 H2CC` empty path; `@419 DyOM n=1` t1 `["", Actor.lvclass]`; `@521 DyOM n=0` `Actor.lvclass`; `@621 IUVI n=0` t1 `Read Self Enqueuer.vi` + empty path; `@747 IUVI` `Actor Registry.vi` + `Actor Framework.lvlib`; `@880 TDCC` `Registration Mode.ctl` + `Actor Framework.lvlib`.

`This Actor.ctl` (`.../tracing/Support/`, sha `c4fbf8c2...`): LIvi hdr LVCC count 2: `@11 VIPI n=2` t1 `Message Enqueuer.lvclass`; `@139 VILB` `Actor Framework.lvlib`. LIfp FPHP 2: `FPPI n=2`, `DDPI` (`Message Enqueuer.lvclass`). LIbd count 0 (12 B).

Owner fixtures `docs/research/poc/pair/fixtures/` (`add-normal.vi` sha `b928beb4...`, `subtract-separate.vi`, `constant-1-separate-control.vi` checked): all three blocks are 12 bytes, header count 0, no entries, no paths. Owner fixtures hold no linker entries; the real test data is the actor-framework corpus.

`n` is not a plain string count: for `VILB`/`VICC`/`DDPI` `n=0` and the path follows at once; for `VIVI`/`IUVI` `n` strings precede the path (gap 0-1 bytes); for the `*PI`/`DyOM` idents (`VIPI n=2`: one string, then `02 07 00` then the path) `n` is not the string count. The bytes between `n` and the path vary by ident (gap table in `.session/artifacts/`, `ana2.py`): qualifier strings are a **gap**.

## Coverage

442 files (`.vi` 432, `.ctl` 9, `.vim` 1; 0 refused by `rsrcread.parse`, each has exactly one block id 0 of each type). Counts only (`stats.py`, `second.py`, `ana.py`):

| | LIvi | LIfp | LIbd |
|---|---|---|---|
| blocks decoded (header ok, count == entry markers) | 442 | 442 | 442 |
| blocks refused / header mismatch | 0 | 0 | 0 |
| blocks with 0 entries | 36 | 155 | 150 |
| entries | 811 | 511 | 1,204 |
| entries with 0 paths (unparsed) | 0 | 0 | 0 |
| entries with 2+ paths (max) | 16 (2) | 86 (2) | 949 (4) |
| `PTH0` paths decoded (of which empty, byte_count 0) | 827 (15) | 597 (64) | 2,175 (524) |
| `PTH0` markers failing validation | 0 | 0 | 0 |
| `PTH` text not followed by `0` | 4 | 0 | 4 (all in pylavi `absolute_link_PTH.vi`; #1296) |
| distinct entry idents | 8 | 3 | 11 |
| paths equal to pylavi `find_paths` (blocks) | 442 | 442 | 442 |

Entry idents: LIvi `VILB VICC V2CC VIPI VIVI VIPV VIXN BSVR`; LIfp `FPPI DDPI TDCC`; LIbd `IUVI TDCC TCPI DyOM FPPI DDPI H2CC PUPV SVVI VRPI XNXI`. Path types seen: 0 absolute, 1 relative, empty (byte_count 0); types 2 and 3: none. Suffix of the first path (corpus observation, not documentation): `TDCC` `.ctl` 180/180 (LIfp 86, LIbd 94); `VICC` `.ctl` 114/114; `VIVI` `.vi` 216/216; `VILB` `.lvlib`/`.lvclass` 367/367; `XNXI`/`VIXN` `.xnode`; `IUVI` `.vi` 768/770. Max 10 components, 110 path characters, 34 entries and 54 paths in one file (`Add Actor.vi`), 6,030 B largest block, 2,526 entries in total. Whole corpus scan including `parse`: 0.16 s. Save version of the corpus files was not measured; `PTH1/PTH2` and other save versions are untested.

## Slice choice

Smallest sound slice: **new command `read-link-entries`** (name for part 2 to confirm), not new fields of `read-rsrc-inventory`: slice 5's result and tests are fixed around `pascal-scan` strings, slices 9-13 each added a command, and a row of a different kind would change its paging bound.

Row (one per entry, blocks in file order LIvi, LIfp, LIbd): `block`, `block_id`, `entry` (index), `offset` (block-relative offset of the u16 marker), `ident` (4 chars as stored), `n` (u32 as stored, unlabelled), `paths`: list of `{offset, format "PTH0", type (0/1/null for the empty path), type_name, components}`; `""` component = parent as stored. Per-block summary: `header_ident`, `header_count`, `entries_found`. `kind` is the ident as stored; a documented meaning is **not** claimed (`typedef_candidate` is out: it would be an inference from the suffix).

Gaps, named: qualifier strings and the bytes between `n` and the path (layout varies by ident), the meaning of idents and of a second path, `PTH1/PTH2`, the link save flags, which entry is a typedef (only the suffix hint above), resolution of relative paths against a project, TypeID types (G2, blocked). Output bound (CLI `indent=2`, #1296 `rowsize.py`): a row is 440-1,044 B (compact 216-436 B); a page of 200 rows is at most 209 KB; a row is at most 4,500 B + 6 x component bytes (worst 200,325 B); 8 paths x 16 empty components is 4,476 B from 224 input bytes; cost is linear in the block length (one `rsrcread.parse`, one scan per block); total rows per file are bounded by header count <= block length // 12.

## Design facts

Reuse: `rsrcread.parse(raw)` `src/lvagent/rsrcread.py:40`; `MAX_SIZE` :18; `DEFAULT_LIMIT`/`MAX_LIMIT` :23-24; `read_rsrc_inventory(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT)` :265 (copy the check order and paging); `family.detect_rsrc_read(path, head, member=False)` `family.py:120`; `RSRC_VI_EXTENSIONS` `family.py:95`; `xmlread.new_result(command, path=None, member=False, outline=False, rsrc=False, heap=False, ...)` `xmlread.py:52`; `cli.py:31` `READ_COMMANDS`, `cli.py:520` `_new_read_result`.

Rules (all measured above): header `00 01`, ident `[A-Za-z0-9]{4}`, u32 count; entry marker regex `\x00\x02[A-Za-z0-9]{4}\x00\x00\x00.`; entries are counted from the whole block after the header and must equal the header count; an entry spans marker to next marker (or block end); `PTH0` strict scan inside the span (bc 0 = empty path, 8 bytes; bc >= 4, type <= 3, `count` strings exactly fill bc, type 2 has no elements, UTF-8 components). A `PTH0` that fails validation is counted in `unparsed_paths`, not a refusal.

`## Files`: new `src/lvagent/linkinfo.py`; `xmlread.py` new_result key; `cli.py` subparser, `READ_COMMANDS`, `_new_read_result`; `tests/test_read_link_entries_{cases,refusals,cli}.py`; the three `no-such-command` list tests (`tests/test_read_refs_cases.py`, `tests/test_read_heap_refs_cli.py`, `tests/test_compare_heap_cli.py`); `docs/product/cli.md`.

Refusals in force: slice 5/9 reasons (`path-not-regular-file`, `unsupported-family`, `original-hash`, `file-too-large`, `rsrc-*`; exit codes as digest). New (exit 2): `linkinfo-header` (block < 10 bytes or marker/ident bad) and `linkinfo-count-mismatch` (entry markers != header count; 0 cases in the corpus, [fix] test from a synthetic block). Tests [env]: expected rows from this file (`Actor Core.vi` above) and a test-side pylavi `find_paths`; owner fixtures give the 0-entry case.
