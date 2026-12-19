# Reading slice 17: measurements (part 1, task #1344)

Repository `0e1407b7`. Scripts and raw output: `.session/artifacts/` (`m3-second-method.py`, `typedesc-rows.jsonl` 31,962 rows, `fixture-rows.jsonl`, `layout-*.txt`); first-method scripts `m1.py`, `m4.py`, `m5.py` were run from `.session/m/` and are reproduced in the artifacts of the report. Every count is over the 442 corpus files (`actor-framework/` 432 + `pylavi/`, `.vi/.ctl/.vim`), both heaps (BDHb, FPHb), the join of slice 16. No LabVIEW was run. A type label is pylabview's name.

## Sources

- pylabview `pylabview-readiness.json`: `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (MIT), under `LABVIEW_ENVIRONMENT/pylabview/pylabview/`.
- `LVheap.py` sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0`: `OF__typeDesc = 283` :397; `findChild` :1693-1699 (first child with the tag); `HeapNodeTDDataFill` :1951-1979, `findAndStoreTD` :1969-1979 (the `OF__typeDesc` child of **`self.parent`**; missing child -> typeid 0 -> no TD).
- `LVblock.py` sha256 `ca6d92771d7652b2777a7eebad996cef93abad19390fa8c9d4473964e7c9116b`: `DTHP` :3167-3200 (`tdCount`, `indexShift`), `DTHP.getHeapTD` :3270-3278 (`typeid < 1 or > tdCount` -> None; `tdIndex = indexShift + typeid - 1`; `VCTP.getTopType(tdIndex)`), `getTopType` :5976, `VCTP` :5992.
- `LVrsrcontainer.py` sha256 `b50657260233b477...` (first 16 hex): `VI.getHeapTD` :873-877. `LVmisc.py` sha256 `738773b3356f0902...`: u2p2 (:372-382, from the slice 16 digest, not re-read).
- Files: `Actor Core.vi` sha256 `135d50e6...063c`; `constant-2-separate.vi` sha256 `e5844746...b2d7`.

## Choice

**(a)** a type per `OF__typeDesc` row through the slice 16 join. Reason: the join is already reviewed and resolves 31,962 of 31,962 rows; the typeDesc is always a direct child of the node it types (`## Layout`); pylabview's parse agrees on every row (`## Second method`). (a) is not trivial: no existing command returns the type with the row (one call instead of `read-heap-values` + one `read-type-list --typeid` per row), and the choice needs the opt-in shape below. (b) not measured.

## Layout

Row = the `OF__typeDesc` leaf; "typed node" = its parent entry (pylabview `HeapNodeTDDataFill.findAndStoreTD`, `LVheap.py:1969-1979`: `self.parent.findChild(typeDesc)` applied to the DataFill node; "typed node = parent" is this spec's label, not pylabview's statement; the node is `enclosing[-1]` of the existing row, `ENCLOSING_LIMIT` 4). Offsets are entry starts in the decompressed heap, as `read-heap-values` reports.

| file / heap | row offset | typeid | top idx | flat idx | code, label | typed node (tag, class, uid, entry index) | prev / next sibling |
|---|---:|---:|---:|---:|---|---|---|
| Actor Core BD | 121 | 15 | 20 | 4 | 0 Void | OF__dco, SL__iUseDCO, 143, 18 | none / OF__termBounds |
| Actor Core BD | 161 | 16 | 21 | 4 | 0 Void | OF__dco, SL__iUseDCO, 147, 25 | none / OF__termBounds |
| Actor Core FP | 470 | 1 | 6 | 5 | 112 Refnum | SL__arrayElement, SL__fPDCO, 519, 86 | OF__objFlags / OF__ddo |
| Actor Core FP | 844 | 2 | 7 | 5 | 112 Refnum | OF__ddo, SL__udClassDDO, 509, 89 | OF__description / OF__MouseWheelSupport |
| constant-2 BD | 210 | 3 | 5 | 4 | 3 NumInt32 | OF__dco, SL__bDConstDCO, 118, 34 | none / OF__dsw |
| constant-2 BD | 536 | 4 | 6 | 4 | 3 NumInt32 | OF__ddo, SL__stdNum, 125, 37 | OF__partsList / OF__MouseWheelSupport |
| constant-2 FP | 448 | 1 | 3 | 3 | 3 NumInt32 | SL__arrayElement, SL__fPDCO, 68, 83 | OF__objFlags / OF__ddo |
| constant-2 FP | 1140 | 2 | 4 | 3 | 3 NumInt32 | OF__ddo, SL__stdNum, 53, 86 | OF__partsList / OF__MouseWheelSupport |

`Actor Core.vi`: DTHP count 134, shift 6, flat 58, top 139; BD 114 rows (typeids 15..134), FP 14 (1..14). `constant-2-separate.vi`: count 4, shift 3, flat 5, top 6 (as 0300 `## Typeid`). Corpus structure (all 31,962 rows): the typed node has exactly one typeDesc child (nodes with one: 31,962; with two or more: 0; heap nodes with none: 215,452); the row is a leaf (0 open entries with tag 283). Typed node tag: `OF__dco` 23,620, `SL__arrayElement` 4,752, `OF__ddo` 3,112, `OF__innerLpTunDCO` 288, `OF__loopIndexDCO` 133, `OF__loopTestDCO` 44, `OF__instanceSelector` 13. Previous sibling: `OF__objFlags` 12,642, none 9,602, `OF__partsList` 3,906, `OF__termList` 3,571, `OF__description` 2,241. Next sibling: `OF__termBounds` 21,605, `OF__MouseWheelSupport` 6,147, `OF__dsw` 1,924, `OF__ddo` 1,724, `OF__lpTunDCO` 288, `OF__dcoFiller` 274.

**Defect in an earlier note (reported, not fixed):** 0300 `## Typeid` says the `OF__ConstValue` is the next sibling of the typeDesc at 536 "at 540". In `constant-2-separate.vi` BD the entries are: 536 typeDesc (in `ddo` stdNum), 539 `OF__MouseWheelSupport`, 542 close ddo, **544 `OF__ConstValue`**, 550 close `dco` (uid 118). The ConstValue is a child of the `dco` bDConstDCO and a sibling of that dco's own typeDesc at 210 (typeid 3). Both typeids resolve to flat 4 NumInt32 here. In the corpus every one of 1,197 `bDConstDCO` nodes with a typeDesc has an `OF__ConstValue` child after it (0 before). A type for a ConstValue is therefore the typeDesc row of the same parent, not of a nested ddo.

## Coverage

| quantity | count |
|---|---:|
| files | 442 |
| files with `OF__typeDesc` rows (DTHP count > 0) | 429 (13 with none) |
| rows | 31,962 (BDHb 26,037; FPHb 5,925) |
| resolved (join of slice 16) | 31,962 |
| unresolved (`typeid-out-of-range` / `top-index-out-of-range`) | 0 / 0 |
| rows with body length outside 1..8 (raw, no typeid) | 0 |
| files refused (any reason) | 0 |
| typed rows, top codes (code: rows) | 0 Void 6,320; 0x50 Cluster 5,514; 0x70 Refnum 5,450; 0x30 String 3,675; 0x21 Boolean 3,182; 0x32 Path 2,245; 0x03 NumInt32 1,853; 0x40 Array 1,495; 0xF1 TypeDef 841 |
| largest heap | 660 rows (`Add Actor.vi` BDHb); 114 in `Actor Core.vi` |

Cost (this runner, in-process, one file): `heapvalues.values` page of all typeDesc rows 0.005 s (Actor Core), 0.025 s (660 rows); VCTP+DTHP parse for the join 0.0002 s / 0.0005 s (flat 58, 174). Existing page bytes: 72,365 (114 rows) and 412,183 (660 rows), about 630 bytes per row. A type object with the fields in `## Slice choice` is 153 bytes, so a limit-1000 page grows by at most 153 KB (about 0.8 MB total).

## Second method

pylabview's own parse (`.session/artifacts/m3-second-method.py`; `PIL` stubbed; `VI(...)`, each node of `BDHb`/`FPHb` `section.objects` with child tag `OF__typeDesc`, `dthp.getHeapTD(value)`, `td.otype`; parser output, not LabVIEW). It compares the multiset (heap, typeid, type code, typed node tag) with the first method (own walk plus `typelist.resolve_typeid`). Parse warnings on `LIfp`, `LIbd`, `VITS` (unrelated blocks) were ignored.

| set | files | rows (first method) | rows (pylabview) | agree | disagree |
|---|---:|---:|---:|---:|---:|
| `Actor Core.vi` | 1 | 128 | 128 | 128 | 0 |
| every 10th file | 43 | 2,819 | 2,819 | 2,819 | 0 |
| all files with rows | 429 | 31,962 | 31,962 | 31,962 | 0 |
| re-run, step 10 + `Actor Core.vi` (`m3-second-method.py`, in-process `typelist.type_list` join vs `getHeapTD`) | 47 | 2,997 | 2,997 | 2,997 | 0 |

The artifacts of the first run were not carried into the second session; `m3-second-method.py` was rewritten and re-run (last row); `m1.py`, `m4.py`, `m5.py` and the jsonl listings are not reproduced.

Disagreements: none. (Using `walk` recursively over `childs` counts each node twice: 1,811 for `Actor Core.vi`; `section.objects` already lists every node.)

## Slice choice

Smallest sound slice: an **opt-in flag `--types` on `read-heap-values`** (no new command; the heap tree, ordering, paging and the ref numbers are the existing ones). Without the flag the output is byte-identical to slice 14/15.

- Row field with `--types`: every row gains `type`. For a row of kind `typeid` in state `decoded`: `{"requested", "resolved", "unresolved_reason", "top_index", "flat_index", "type_code", "type_label", "size", "flags"}` (the slice 16 `resolve_typeid` fields plus the descriptor's `size`, `flags`, `type_code`, `type_label`; no payload: `read-type-list --offset` gives it). Unresolved: `resolved` false, the reason, the other fields null. Rows of other kinds and `raw` typeid rows: `"type": null`. The typed node is `enclosing[-1]`; the spec states that in a note.
- `heap_values.types` (present with the flag): `vctp_block`, `dthp_block`, `heap_slice` (`count`, `index_shift`), `flat_count`, `top_count` (slice 16 shapes). Flag with any `--tag` (other tags give `type: null`); no `--tag` restriction, no new refusal.
- Refusals: reuse `type-list-malformed`, `heap-block-missing`, `heap-block-ambiguous` and the `VCTP` decompression reasons of slice 16 for the VCTP/DTHP blocks; the BDHb/FPHb reasons stay. A file with `OF__typeDesc` rows but no `DTHP`/`VCTP` is refused as in slice 16 (not measured: 0 of 442). Join failures are row fields, not refusals. No new reason.
- Paging and bound: `--offset`/`--limit` unchanged (limit 1..1000, default 200); join cost O(VCTP) once per call plus O(1) per row; page bound about 0.8 MB at limit 1000 (`## Coverage`).
- `limits` text with the flag: the existing text plus a sentence that a `type` states pylabview's join rule (DTHP count and shift, top list) checked against the file, that the label is pylabview's `TD_FULL_TYPE` name, and that the node typed (the parent of the row) and the meaning of a TypeID are not claimed. `notes`: the typeid rule line of slice 16 plus "type is null for rows that are not decoded typeid rows". Without the flag `LIMITS` unchanged.
- Existing tests: none change by design (`heap_values` default unchanged); the spec lists which of `test_read_heap_values_*`, `test_cli.py` parser/help tests assert the option list or help text and edits them only if they enumerate options.

## Design facts

- Reuse: `typelist.parse_vctp(data)` :117; `typelist.parse_dthp(block)` :163 -> `(count, shift, trailing)`; `typelist.resolve_typeid(typeid, count, index_shift, top)` :175; `TypeList.row(index)` :96 (keys incl. `size`, `flags`, `type_code`); `typelist.Malformed` :62; `typenames.label(code)`; `heapread.select_block(raw, blocks, heap)` :249; `heapread.decompress(payload, heap)` :224; `heapvalues.collect(h, tag, offset, limit)` :82 (row dict built :139-144, `_decode` :69); `heapvalues.values(raw, heap, tag, offset, limit)` :161; `heapvalues.read_heap_values(command, path, heap, tag, expect_sha256, offset, limit)` :186; `heapvalues.LIMITS` :26.
- CLI: `read-heap-values` parser `cli.py` :487-503; dispatch :607-610; docs `docs/product/cli.md` after `## Reading slice 16: type list` (:652).
- `## Files` (spec): `src/lvagent/heapvalues.py`, `src/lvagent/cli.py`, `docs/product/cli.md`, new `tests/test_read_heap_types_cases.py` (and `_cli.py`, `_refusals.py` if the spec splits), `docs/research/0301-reading-slice17-measurements.md` (pinned by hash).
- Refusals in force: `type-list-malformed` plus slice 14/16 reasons; none new. Row states `typeid-out-of-range`, `top-index-out-of-range` are fields.
- Tests: expected values from this file (31,962 / 31,962, rows on `Actor Core.vi` and the fixture) and a test-side pylabview subprocess (as `test_read_type_list_cases.py` :188).
