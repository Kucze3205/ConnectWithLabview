# Reading slice 21 measurements: Cluster (0x50) constants

Corpus: 442 files of `cache_vi_files()`; all 58 cluster rows are BDHb, in 43 files (51 distinct file+flat). Scripts and raw output: `.session/artifacts/` (`clusters.jsonl` rows with full bodies, `walk.json`, `pylabview_fill.json`, `layout.txt`, `coverage.txt`, `second_method_summary.txt`, `sources.txt`); scripts `.session/m/m1`-`m9`. No LabVIEW was run; a reading is a parser rule checked against bytes.

## Sources
- pylabview `pylabview-readiness.json`: `status: ready`, commit 5f20e23de6a386021eb955c825cc43d221f09ff1, MIT. Cited files (sha256 first 16 hex of the file): `LVdatatype.py` 78c809d038d803e4, `LVdatafill.py` 14428d9a92d0cd04. Section sha256 (first 16 hex of the line range, by ast):
  - `LVdatatype.py` `TDObjectCluster` :2478-2556 337d85a793736acd (`parseRSRCData` :2485: count, then one indexed TD per client); `TDObject.parseRSRCDataFinish` :486-512 e0214ffdb9133864 (label); `TDObjectContainer.clientsEnumerate` :852-865 4f8174dbb7df5f58; `parseRSRCIndexedTD` :942-947 7a88b9ee7815ecea (index = u2p2, into the VCTP flat list).
  - `LVdatafill.py` `DataFillCluster` :734-806 21ddf807061b0e07 (`initWithRSRCParse` :757: each client's fill in order, no padding); `DataFillTypeDef` :1783-1852 a05fcf72410ee821; `DataFill.initWithRSRC` :129-136 5acade3cbf680bcd; `newDataFillObjectWithTD` :2008-2022 fdf1d57185547c5d.
- pylabview's heap node does not read a cluster ConstValue (`LVheap.py` `HeapNodeTDDataFill.parseRSRCContent` :2098 raises when `parseRSRCContentDirect` gives none), so the second method is `DataFillCluster` itself on the body bytes.

## Choice
Scope: under `--types`, a const row whose type is 0x50, or 0xF1 with inner 0x50, is read as the ordered element readings; each element by `_reading` (scalar, String, Path), a TypeDef element by its inner code, a Cluster element by recursion.
- (a) `reading` = `{form: "cluster", width, body_width, value: {count, elements: [{type_code, type_label, reading, reading_reason}]}}`; an element's `reading` has the slice 18-20 shape (nested cluster: the same shape). All or nothing: when any element has no rule the cluster `reading` is null with new reason `element-unread`. Reason: after an unread element the next offset is unknown, and only 6 of the 16 unread rows have a readable first element.
- (b) Recurse, depth cap 4, element cap 64 per cluster and 256 per row: the corpus has 3 levels in 3 rows and 2 in 5 (row cluster = level 1), at most 30 elements, and every one of the 406 element refs points to a lower flat index (0 forward or self refs), so the caps only guard malformed files (`cluster-layout`).
- (c) New `CLUSTER_KEEP` 4096 for cluster bodies only (`BODY_KEEP` 256 stays for scalar, String, Path rows): it reads the 5 exact bodies of 360 B (30 Path elements); the 3 bodies above 360 (3118, 3228, 3228 B) hold an Array and stay `element-unread` either way. Above 4096: `body-too-long`.

## Layout
Cluster descriptor payload (after the u2p2 size, flags, code 0x50): `[u2p2 count][count x u2p2 flat index]`, then, when flags & 0x40, a Pascal label `[u8 L][L bytes]` padded to an even length (flags 64: 54 rows; 0: 4 rows, no label). Indices are 0-based rows of the VCTP flat list, the same list as `type.flat_index`. In a 0xF1 row the payload sits after the typedef wrapper `[u32 flag][u32 n][n parts]` and the nested `[u2p2 S][flags][0x50]` header (34 and 49 B in the two files below). Body: the element fills one after another, no padding, no count; zero form = the same walk on all-zero bytes plus one trailing 0x00 (strict size + 1).
- Direct: `actor-framework/Core/ActorFramework/Stop Msg/Do.vi` (sha256 45731acf277a8ceb...), BDHb ref 0, flat 3, VCTP data 641 B, descriptor at 43 size 22, flags 64, payload at 47 (18 B): count 3, refs 0,1,2, label `\x09error out`. Elements: flat 0 (vctp 4, 0x21 Boolean) body[0:1] `01`; flat 1 (16, 0x03) body[1:5] `00000648`; flat 2 (27, 0x30 String) body[5:23] `0000000e` + 14 bytes. Body 23 B, consumed 23.
- Typedef: `.../MessageMakerProvider/_Message Maker/_support/Add Abstract Message Attribute.vi` (b276b5f7b43f0574...), ref 6, flat 32, 0xF1 descriptor at 597 size 54, cluster payload at 635 (16 B): count 2, refs 30, 31, label `\x08position\x00`. Elements 0x03 each: body[0:4] `00000001`, body[4:8] `00000001`. Body 8 B, consumed 8.
- Do not fit: descriptors 0 of 58 (count, refs and label rule hold on all); bodies: 16 by reason below.

## Coverage
Rows: 58 = 23 direct + 35 via 0xF1 (all inner 0x50). Elements: 406 at top level.

| element code (top level) | n | | element code | n |
|---|---|---|---|---|
| 0x32 Path | 197 | | 0x17 | 14 |
| 0x30 String | 55 | | 0x50 (4 direct, 7 via 0xF1) | 11 |
| 0x21 Boolean | 51 | | 0x70 Refnum | 8 |
| 0x03 | 44 | | 0x02 / 0x05 / 0x07 / 0x33 Picture | 6 / 1 / 1 / 1 |
| 0x40 Array | 17 | | | |

Elements per row: 0:1, 1:2, 2:9, 3:22, 4:2, 5:2, 6:5, 10:1, 12:7, 14:2, 30:5. Nesting levels (row cluster = 1): 1 in 50 rows (incl. the empty cluster, body `00`), 2 in 5, 3 in 3, deeper 0.

| result of the byte walk | direct | typedef | body bytes (min-max) | above 256 |
|---|---|---|---|---|
| every element has a rule, consumed exactly | 5 | 18 | 8-360 | 5 |
| every element has a rule, zero form (strict + 1) | 11 | 8 | 1-53 | 0 |
| unread: an Array 0x40 | 4 | 6 | 11-3228 | 3 |
| unread: a Refnum 0x70 | 3 | 2 | 12-45 | 0 |
| unread: a Picture 0x33 | 0 | 1 | | 0 |

Readable: 42 of 58 (16 direct, 26 typedef); unread 16. Corpus effect: `type-not-scalar` 229 -> 171, new `element-unread` 16, readings 896 -> 938 rows. No body that fits is refused as `layout-mismatch`.

## Second method
`.session/m/m4_pylabview.py`: pylabview `newDataFillObjectWithTD(vi, ("VCTP", 0), flat, 0, td, po)` (0xF1: the inner client TD) then `initWithRSRC(BytesIO(body))`; compared with an own byte walk (consumed bytes, element count, leaf values in order: ints, Booleans, string text, path totals).

| result | rows |
|---|---|
| both read; consumed bytes, element count and leaf values agree | 42 (the 42 readable rows; the 8 zero-form ones consume len - 1, pylabview does not know the zero byte) |
| my walk has no rule (Array/Refnum/Picture); pylabview consumes the whole body (5) or len - 1 on an all-zero body (8) | 13 |
| pylabview fails: `DataFillTypeDef` `NameError: name 'client'` (1), Array fill `claims to contain 3072 fields` (2) | 3 |

Disagreements: none. (A first run showed one value disagreement: my script did not look inside `DataFillTypeDef.value`; fixed in the script, not a product finding.) The 13 agree with the layout rule, so unread rows are unread by rule, not by layout.

## Slice choice
Smallest sound slice: clusters whose elements are all scalar, String, Path, TypeDef of those, or Cluster; Array, Refnum, Picture, LVVariant elements are the next slices.
- New `form` `cluster`; `value` `{count, elements}` as in `## Choice`; `width` = bytes consumed, `body_width` = body length (width or width + 1). New `reading_reason`: `element-unread` (an element, at any depth, has no rule), `cluster-layout` (descriptor count/refs/label do not fit, ref out of range, depth or element cap). Reused: `layout-mismatch` (body short, trailing bytes, nonzero extra byte, PTH0 or lengths wrong), `body-too-long`, `typedef-layout`, `boolean-range`, `float-nonfinite`, `type-unresolved`; an element's own reason becomes the cluster's.
- Reuse: `_reading(code, body)` per element on the exact slice (zero-form element: the zero bytes); `_typedef` for a TypeDef element (it returns only the inner code, so the spec adds the nested payload start); `parsed.offsets`/`parsed.data`/`typelist._u2p2` for refs. A TypeDef row stays key `type.typedef` then `reading`.
- Caps: depth 4, 64 elements per cluster, 256 per row, body 4096. Output bound: at most 256 element objects (about 250 B each) plus text hex of at most 2 x 4096 B, about 70 KB per row at the caps; corpus maximum 30 elements and 360 B. `_body` is kept for const rows up to 4096 (at most 1000 x 4096 B per page); `_reading` must treat a non-cluster body above 256 as `None`.
- `limits`/`notes`: add to the end of `CONST_LIMITS` a sentence: a cluster reading is the byte rule of its elements in order (no padding, count from the descriptor), the label, element names and meaning are not claimed, an unread element leaves the cluster unread; add a `TYPES_NOTES` line for `element-unread`.
- Tests that change (grep `tests/`): `test_read_heap_constants_cases.py:217` and `test_read_heap_strings_cases.py:106` `type-not-scalar` 229 -> 171 (code counts :34, :24 unaffected, they count type codes); comment :30-31 (896/301 -> 938/259); `test_read_heap_typedef_cases.py:79` `{None: 72, "type-not-scalar": 35}` -> `{None: 98, "element-unread": 9}`, :80-81 readings 72/35 -> 98/9, T2 `FORMS` :22 add `cluster: 26`; `test_read_heap_typedef_cli.py:127-130` rows `(typedef inner 0x50, bytes(300))` and `b"\x00"` (:117-118) no longer give `body-too-long`/`type-not-scalar`; `test_read_heap_strings_cli.py:193-194` the 0x50 case of S6 (now `cluster-layout` or a reading from the fixture descriptor; expected `[(None,"type-not-scalar")]*4` -> 3 entries); `CONST_LIMITS` copies `test_read_heap_constants_cli.py:47` (used :191, :417) and `test_read_heap_strings_cli.py:28`; heading index `test_read_heap_typedef_cli.py:269` `[-1]` -> `[-2]`, `test_read_heap_strings_cli.py:287` `[-2]` -> `[-3]`, `test_read_heap_constants_cli.py:437` `[-3]` -> `[-4]`, `test_read_heap_types_cli.py:292` `[-4]` -> `[-5]`; C11 `test_read_heap_constants_cli.py:507-508` `skipped=73 + s` and the Ran count rise with the new tests. Unaffected: `test_read_heap_constants_cli.py:260-262` (0x70), `BODY_KEEP == 256` `test_read_heap_strings_cli.py:277`.

## Design facts
- Reuse (`src/lvagent/heapvalues.py`): `_FORMS` :66, `BODY_KEEP` :75, `_text_item(raw)` :210, `_reading(code, body)` :254, `_typedef(payload)` :281, `attach_types(raw, blocks, rows)` :312 (the 0xF1 branch :351-358), `collect` :125 (`_body` :195); `typelist._u2p2(data, pos, what)` :76, `TypeList.offsets/.data/.row(i)` :88-, `parse_vctp` :117; `typenames.label`.
- New in the spec: `CLUSTER_KEEP = 4096`, `CLUSTER_MAX_DEPTH = 4`, `CLUSTER_MAX_ELEMENTS = 64`, `CLUSTER_MAX_ROW = 256`; `_cluster(parsed, flat, body, depth)` returning `(reading, reason)`; a helper giving the nested payload start of a 0xF1 descriptor.
- `## Files`: `src/lvagent/heapvalues.py`; `docs/product/cli.md` new last section `## Reading slice 21: cluster constants` after :750; new `tests/test_read_heap_cluster_cases.py` and `_cli.py`; the test edits above. `src/lvagent/typelist.py` unchanged; `benchmark/protocol.md` unchanged.
- Refusals: none new (all in `reading_reason`). Reading reasons in force: `type-unresolved`, `type-not-scalar`, `width-mismatch`, `boolean-range`, `float-nonfinite`, `layout-mismatch`, `body-too-long`, `typedef-layout`; new `element-unread`, `cluster-layout`.
- Test values from here: 58 rows (23 + 35), 43 files; 42 read (16 direct, 26 typedef: 23 exact + 19 zero form), 16 unread (10 Array, 5 Refnum, 1 Picture); nesting levels 1 in 50 rows, 2 in 5, 3 in 3; 5 bodies of 360 B read only with `CLUSTER_KEEP`.
