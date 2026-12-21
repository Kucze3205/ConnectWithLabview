# 0317 Reading slice 22 measurements: `read-heap-wires`

No LabVIEW was run. Every value is a byte rule measured on files or read by a parser; none is LabVIEW's meaning of a wire. Scripts: `.session/m/{walk,probe,proto,cap}.py`; raw output: `.session/artifacts/`.

## Sources

- Study `docs/research/0316-wire-decoding-study.md`, sha256 `cc11201a76e5f8992ee4...` (first 20 hex; 12,947 B, HEAD `37e99643`). Used whole: `## Layout` :15, `## Linking` :40, `## Corpus check` :101, `## Candidate slice` :129.
- pylabview was **not read** in this session (study `## Sources` :7 holds the enum lines; readiness `ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, checked by Python from `LABVIEW_ENVIRONMENT`).
- Code read: `src/lvagent/heaprefs.py` whole, `heapread.py` :15-54, :83-186, `cli.py` :26-37, :470-487, :556-620, `xmlread.py` :53-117, `tests/heap_support.py` helpers by line (cited in `## Design facts`).
- Files: Actor Core.vi sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c` (14,482 B, BDHb heap 15,739 B); Add Actor.vi (40,837 B).

## Choice

- (a) Keys kept: `rule`, `summary` {`signals`, `terminal_refs`, `tied`, `untied`, `same_node_signals`, `source_flag_agree`, `duplicate_term_uids`, `wire_forms` {`none`,`S`,`G`,`T`,`unparsed`}}, `signals` page of rows (`## Slice choice`). Kept `wire_table` {`index`,`offset`,`length`,`hex`,`form`}; dropped `b0` and `f` (both are bytes of `hex`; naming them invites a meaning the study denies, `0316` :22). Terminals per row capped at 16 (corpus maximum 9) because a row is otherwise unbounded (`## Cost`).
- (b) The 640 same-node signals: no per-row flag (the rows carry `node.index`); one summary count `same_node_signals` (corpus 640, Actor Core 8, Add Actor 30, measured) and a `limits` sentence "unexplained, not claimed to be a loop-back". A count gives a checkable test value; a flag would be the parser's claim.
- (c) An unresolved uid is a terminal row with `state` `unresolved` and null `class_name`, `node`, `term_index`, `obj_flags`; its signal row is `state` `untied` (also a signal with no terminals). A signal without a wire table leaf has `wire_table` null (form count `none`); a body no form fits has `form` `unparsed`. None is a refusal. Duplicate term uid: the lowest entry index wins, counted in `duplicate_term_uids` (corpus 0).
- Stricter than the study: a signal or term definition needs carrier tag -6 (`SL__arrayElement`); the corpus has 0 entries with class 21/22/23 on another tag (`corpus_run.txt`), and `heapnames.class_name` does not scope a class by tag (class 23 prints `SL__signal` under tag 5 too).

## Test values

Test-side walk `.session/m/walk.py` (entries from `tests/heap_support.py:165 second_parse`, no `heapread`), checked against a prototype on `heapread.walk` (`.session/m/proto.py`): 415 files, 0 summary mismatches (`corpus_run.txt`). Raw: `values_run.txt`, `fix_run.txt`.

| Value | Measured |
|---|---|
| Actor Core.vi sha256 `135d50e6...ec063c` | signals 47, terminal refs 97, tied 47, untied 0, `source_flag_agree` 47, `same_node_signals` 8, forms G 45, T 2, S 0, unparsed 0, none 0 |
| Signal 2008 | signal entry 1112 (offset 6201); wire entry 1118, body offset 6236, length 6, `040800004b13`, G; source uid 1781 on sRN#1167 `term_index` 2 `obj_flags` 0x20040; sink uid 1776 on iUse#1693 `term_index` 11 0x9000 |
| Signal 2024 | `obj_flags` 0x1000 (source, prim#1647 t0), 0x5000 (sink, prim#1659 t1) |
| Signal 664 | entry 2622, 4 terminals, wire entry 2630 body offset 14247 length 16 T; sources/sinks sRN#596.t2, nMux#643.t0, whileLoop#43.t2, commentNode#1120.t0 |
| Signal 277 | entry 2880, 3 terminals, wire entry 2887 length 10 T; sink 2 is `SL__fPTerm` uid 332: node = itself, `term_index` **null** (the study table's `.t0` is not a list position) |
| Signal 2135 (same node) | both terminals on sRN#1158 (`term_index` 2 and 1), wire `0208` G |
| Add Actor.vi `cf26809f...f77307` | signals 275, refs 576, tied 275, `same_node_signals` 30, G 253, T 22; signal 5418: 4 terminals, wire entry 4234 body offset 23585 length 14 `07000805030503003c7a377a6f76` T |
| Corpus (415 files, 391 with signals) | signals 9,302, refs 19,478, tied 9,302, `source_flag_agree` 9,302, `same_node_signals` 640, G 8,610, T 681, S 9, unparsed 2, duplicates 0; every signal has exactly 1 term list and 1 wire leaf; every `OF__objFlags` body is 1-4 bytes with `size_spec` equal to its length |

[fix] value (`.session/m/fix.py`, hand-built, 81 entries, 6 signals; forward references, one decoy signal on tag -5 that must not count): summary signals 6, refs 11, tied 4, untied 2, same_node 2, agree 2, forms none 1, S 1, G 2, T 1, unparsed 1. Test-side walk gives the same (`fix_run.txt`). Heap layout and per-signal expected rows are in the spec `## Tests`.

## Cost

Prototype `.session/m/cap.py` (collector on `heapread.walk`; decompression not included). Caps: heap 16 MiB, 2,000,000 entries (`heapread.py:21-22`), `--limit` 1-1000.

| Case | Heap | Time | Memory (tracemalloc) |
|---|---|---|---|
| A: 111,000 signals, 2 own terminals each | 12.3 MB, 1,998,002 entries | 1.8 s (12.2 s traced) | 42 MB |
| B: 1 signal, 1.99M refs | 11.9 MB | 4.4 s traced | 15 MB |
| C: 1 term list of 999,990 definitions | 14.9 MB | 13.5 s traced | 155 MB |

Bound: O(entries) time (about 1M entries/s untraced), memory O(term definitions + term refs + signals + depth + page): at most about 160 MB at the caps (C), where the term dictionary dominates (as `heaprefs.collect`).

| Output at `--limit 1000` (case R: 1,000 signals x 100 refs, 70-byte wire body, uids near 2^31) | `indent=2` | compact |
|---|---|---|
| one row at the caps (16 terminals, 64-byte hex), top-level dump | 4,782 B | 3,061 B |
| page of 1,000 such rows, top-level dump (not the CLI nesting) | 5,698,126 B | 3,072,018 B |
| page of 1,000 such rows, as nested in the CLI output (rows at indent 10), by case R node and objFlags: `sRN` no objFlags / objFlags `00008000` / `ffffffff` / `ffffffff` with node class 47 `SL__prim` | 6,569,139 / 6,586,148 / 6,666,148 / 6,682,148 B | 3,039,132 / 3,056,141 / 3,136,141 / 3,152,141 B |
| other fields of the result (`read-heap-refs` with 0 rows: 3,879 B; `limits` 356 B, `rule` 227 B) | about 5 KB | |
| typical page (case A, 2 terminals), top-level dump | 994,380 B | 538,272 B |

The nested page adds about 900 KB over the top-level dump (226 lines per row at 4 more indent levels; review #1423, `caser_out.txt`, `overhead.txt`). The test bound is stdout at most 6,800,000 B, compact at most 3,200,000 B.

With 64 terminals per row the same page was 21.3 MB indented: that is why the cap is 16.

## Slice choice

- Command `read-heap-wires FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]`; `--heap` choices `("BDHb",)`, so `FPHb` is `usage` (no wire table in any FPHb, study :103). `--offset` pages signals (default 0), `--limit` 1-1000 (default 200).
- Result: the 17-field object of slice 11 plus `heap_wires` (`xmlread.new_result(heap_wires=True)`), keys `selected`, `block`, `save_versions`, `compression`, `framing`, `names`, `rule`, `summary`, `signals`. Page object `signals`: `total_signals`, `offset`, `limit`, `returned`, `next_offset`, `terminal_limit` 16, `hex_limit` 64, `signals` (rows).
- Signal row: `signal` (ordinal), `index`, `offset`, `uid`, `state` tied|untied, `terminal_count`, `terminals_truncated`, `terminals` [{`uid`, `role` source|sink, `state`, `class_name`, `node` {`index`,`uid`,`class_name`}, `term_index`, `obj_flags`}], `wire_table`.
- Refusals as slice 11 (`cli.md:544`), no new reason; `limits` says no LabVIEW, byte rule fitted on one corpus family, first listed = source agrees with `obj_flags & 0xC000`, forms fitted, `f`, section A and varints not understood, same-node unexplained, no execution order, data type or behaviour.
- Existing lines that change: see `## Design facts` `## Files`; unaffected: `tests/test_read_link_entries_cli.py:106,108-109` and `tests/test_read_type_list_cli.py:155-156` (the new tuple sits before `LINK_COMMANDS`).

## Design facts

Reuse: `heapread.walk(h, cap=None)` :101 (entry tuple `index, start, end, depth, scope, tag, form, name, size_spec, pairs, body`); `heapread.select_block(raw, blocks, heap)` :249; `decompress(payload, heap)` :224; `heapread.MAX_ENTRIES` :22, `DEFAULT_LIMIT`/`MAX_LIMIT` :23-24; `heapnames.class_name(carrier_tag, value)` :1327; `heaprefs.refs` :153 and `read_heap_refs` :178 (copy the check order, `_last` :48); `xmlread.new_result` :52, `_finish`; `rsrcread.parse`, `rsrcread.save_versions`, `family.detect_rsrc_read`. Tests: `hs.forest` :246, `hs.node` :239, `hs.leaf` :230, `hs.second_parse` :165, `hs.HeapWorkspace` :381, `hs.with_heap` :102, `hs.refs_of_bytes` :744 (model for `wires_of_bytes`), `hs.run_repeat` :157.

Files (new): `src/lvagent/heapwires.py`, `tests/test_read_heap_wires_cases.py` [env], `tests/test_read_heap_wires_cli.py` [fix]. Changed: `src/lvagent/cli.py` :30 tuple, :34-37 `READ_COMMANDS`, parser after :486, :562, :606; `src/lvagent/xmlread.py` :53, :64-66, after :115; `docs/product/cli.md` new last section; `tests/heap_support.py` helpers; `tests/test_read_heap_constants_cli.py` :437 and :501-509; `tests/test_read_heap_strings_cli.py` :287; `tests/test_read_heap_typedef_cli.py` :269; `tests/test_read_heap_types_cli.py` :292; command lists `tests/test_compare_heap_cli.py` :143-146, `tests/test_read_heap_values_cli.py` :138-140, `tests/test_read_refs_cases.py` :350-351, `tests/test_read_heap_refs_cli.py` :130-132.

Refusals in force (slice 11): `usage`, `internal`, `path-not-regular-file`, `unsupported-family`, `original-hash`, `file-too-large`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit`.
