# Reading slice 18: measurements (part 1, task #1358)

Repository `4f195662`. Scripts and raw output: `.session/artifacts/` (`m1.py` first method, one record per ConstValue: `const-rows.jsonl`, `fixture-rows.jsonl`; `m2.py`..`m4.py` aggregates `m*-out.txt`; `m5.py` pylabview parse: `second-all.jsonl`; `m6.py` comparison). Counts are over the 442 corpus files (`actor-framework/`, `pylavi/`) under `LABVIEW_ENVIRONMENT`, both heaps. No LabVIEW was run. A value is a parser rule checked against bytes.

## Sources

- pylabview `pylabview-readiness.json`: `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (MIT).
- `LVheap.py` sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0` (2,853 lines): `OF__typeDesc = 283` :397, `OF__ConstValue = 589` :693 (**the only mention of ConstValue in all pylabview modules**); `findChild` :1693-1699 (first child with the tag, slice 17 note); `HeapNodeTDDataFill` :1951-1979 (`findAndStoreTD`: the `OF__typeDesc` child of `self.parent`); `shrinkRepeatedBits` :1981-1998; `parseRSRCContentDirect` :2000-2032 (integer/float read of the full type width, by type); `parseRSRCContent` :2098-2122; `NODE_DATAFILL_TAGS_LIST` :2590-2594 = `OF__StdNumMin`, `OF__StdNumMax`, `OF__StdNumInc` only; tag-to-class choice :2800-2841.
- `LVdatatype.py` sha256 `78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b` (3,440 lines): imported only (`TD_FULL_TYPE`, `fullType()`); not read.
- Files: `constant-2-separate.vi` sha256 `e5844746b85654e4...`; `Actor Core.vi` (`actor-framework/Core/ActorFramework/Actor/`) sha256 `135d50e68f002aea...`. `docs/product/cli.md:573-576` is the slice 12 ConstValue rule.
- **pylabview types data fill only for `OF__StdNumMin/Max/Inc`; it does not decode `OF__ConstValue`** (a generic `HeapNode`, content bytes). The typing rule `findAndStoreTD` (parent's typeDesc) and the reader `parseRSRCContentDirect` exist and can be applied to a ConstValue's bytes: that is a parser rule borrowed for a tag it does not claim.

## Choice

Keep the default: `--types` gives an `OF__ConstValue` row a `type` (the join of its parent's first typeDesc, found by the command) and, for fixed-width scalar codes, a typed reading. Reason: the type is trivial and sound (1,197/1,197 rows have exactly one typeDesc before them, all resolve); 430 rows take a reading with 0 width mismatches and 0 disagreements with pylabview's `parseRSRCContentDirect` (191 rows; 239 Booleans have no pylabview reader and are checked test-side). (b) payload decoding is not needed: 767 rows are other codes and stay raw by code.

## Layout

Parent of every ConstValue row: `OF__dco`, class `SL__bDConstDCO`: 1,197 of 1,197 (all `BDHb`, none in `FPHb`; 265 files). Children of that node are always, in order: `OF__typeDesc`, `OF__dsw`, `OF__ddo`, `OF__ConstValue` (1,197 rows; ConstValue is child 3 of 4, previous sibling `ddo`, no next sibling). Parents with no typeDesc child: 0; with two: 0; with two ConstValue: 0. typeDesc is before the ConstValue in every node (1,197/1,197). A typeDesc child nested in the `ddo` is not a child of the parent and is not used.

| file | heap | parent `dco` index | typeDesc offset (typeid, flat, code) | ConstValue index, offset, body |
|---|---|---:|---|---|
| `constant-2-separate.vi` | BDHb | 34 | 210 (3, 4, 0x03 NumInt32); `dsw` 213; `ddo` 217 | 106, 544, `00000002` |
| `Actor Core.vi` | BDHb | 349 | 2270 (34, 23, 0x21 Boolean) | 403, 2524, `0000`; also 886 at 5030 `00000002` NumInt32 (typeDesc 4574, typeid 68) |

Slice 17's note (the ConstValue is typed by its own `dco` parent, not a nested `ddo`) holds on all 1,197 rows. No defect found in slices 12-17 by this work.

## Coverage

Rows 1,197 (files with rows 265 of 442; max 51 in one file); typed (one typeDesc, join resolved) 1,197; untyped 0 (no typeDesc 0; typeid out of range 0; top index out of range 0). Body width of every row: 1..3,228 bytes.

| type code (pylabview name) | rows | width = type width | width + 1, all zero bytes | other width |
|---|---:|---:|---:|---:|
| 0x02 NumInt16 | 4 | 3 | 1 | 0 |
| 0x03 NumInt32 | 88 | 80 | 8 | 0 |
| 0x05 NumUInt8 | 1 | 1 | 0 | 0 |
| 0x07 NumUInt32 | 14 | 11 | 3 | 0 |
| 0x0A NumFloat64 | 20 | 10 | 10 | 0 |
| 0x15 UnitUInt8 | 28 | 16 | 12 | 0 |
| 0x16 UnitUInt16 | 13 | 10 | 3 | 0 |
| 0x17 UnitUInt32 | 23 | 22 | 1 | 0 |
| 0x21 Boolean | 239 | 156 (`01`) | 83 (`0000`) | 0 |
| read subtotal | 430 | 309 | 121 | 0 |

Left raw by code (`type-not-scalar`): 0x30 String 376, 0x70 Refnum 128, 0xF1 TypeDef 107, 0x32 Path 90, 0x40 Array 37, 0x50 Cluster 23, 0x53 LVVariant 6 = 767. Codes of the table with no corpus row (tests must build them): 0x01, 0x04, 0x06, 0x08, 0x09 (Int8, Int64, UInt16, UInt64, Float32). Observed rule: a body is the big-endian value at the type width, or, for a zero value, one more byte, all zero (121/121 longer bodies are all zero; 0 shorter bodies; so `shrinkRepeatedBits` shortening is not seen). Equal-width values seen: Int32 39 distinct, Float64 only `4000000000000000` (2.0), Boolean only `01`. Against slice 12: of the 430 readings 404 are `decoded` rows (length 1, 2, 4, 8) and 26 are `raw` rows (length 3, 5, 9); 711 raw + 56 decoded rows have no reading.

## Second method

`m5.py` (`python3 -I`, `PIL` mocked, `VI(...)`, each node of `BDHb` `section.objects` with an `OF__ConstValue` child; parser output, not LabVIEW): the typeDesc child's `vi.getHeapTD(value).fullType()`, the ConstValue `content` bytes, and `HeapNodeTDDataFill.parseRSRCContentDirect(BytesIO(content), fullType)`, the rule pylabview applies to `OF__StdNumMin`. pylabview decodes no ConstValue itself; the direct reader is borrowed.

| set | files | rows | (code, bytes) multiset equal | readings agree with `parseRSRCContentDirect` | disagree | no pylabview reader |
|---|---:|---:|---|---:|---:|---|
| `constant-2-separate.vi` | 1 | 1 | yes (NumInt32, `00000002`, 2) | 1 | 0 | - |
| all files with rows | 265 | 1,197 | yes (0 only in either) | 191 | 0 | 239 Boolean |

Agreement counts by code: Int16 4, Int32 88, UInt8 1, UInt32 14, Float64 20, UnitUInt8 28, UnitUInt16 13, UnitUInt32 23. Zero-form bodies (width + 1) agree because pylabview reads only the type width. Every first-method type code and name equals pylabview's `fullType()` (0 differences). Boolean and the zero-form rule have no upstream reader: the spec's tests use a test-side `struct` reading over bytes the test builds (not the command's output).

## Slice choice

Option: the default, under `--types` only (no new flag; without it byte-identical to slice 17). Row fields: every row keeps `type`; an `OF__ConstValue` row's `type` becomes the slice 17 object (`requested, resolved, unresolved_reason, top_index, flat_index, type_code, type_label, size, flags`, keys and order kept) of the first `OF__typeDesc` child of its parent that precedes it (`enclosing[-1]`), plus two keys at the end: `reading` (object `form`, `width`, `body_width`, `value`; or `null`) and `reading_reason` (`null` when `reading` is set). `type` is `null` when the parent has no earlier decoded typeDesc (0 in corpus). `form` from the type code: 1..4 int8..int64, 5..8 uint8..uint64, 9 float32, 10 float64, 0x15..0x17 uint8, uint16, uint32, 0x21 boolean. `value`: big-endian integer, IEEE float, or JSON bool (byte 0 or 1). `body_width` = `width` or `width + 1` with every byte zero (value 0). Other bodies: `reading` null, reason `width-mismatch`; `boolean-range` (byte > 1); `float-nonfinite`; `type-not-scalar`; `type-unresolved` (join failed). New reasons are these five (field values, not refusals); the slice 12 `state`, `reason`, `value` of the row are unchanged. typeDesc rows and all other rows: unchanged.

Paging: the command tracks the first typeDesc body per open entry while walking (O(depth)), so `--tag OF__ConstValue`, `--offset` and `--limit` give the same `type` as a full page; the join runs only for rows of the page. Refusals: reuse `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `type-list-malformed`; none new. Output bound: the extra per ConstValue row is at most about 150 B (`type`) + 100 B (`reading`); a 1,000-row page with all ConstValue rows adds at most about 250 KB (corpus maximum 51 ConstValue rows per file). `limits` = slice 17 `limits` + a sentence: a reading is the parser's rule at the width of the type code, and the type of a constant is its parent's typeDesc; no LabVIEW meaning of the value, of the constant or of the type is claimed. `notes` gains: `type of an OF__ConstValue row is the first OF__typeDesc child of its parent`; `reading is null unless the type code is a fixed-width scalar and the body matches its width`.

Existing tests that change: `tests/test_read_heap_types_cli.py` `test_u3_other_rows_are_null` (:160, `--tag OF__ConstValue` rows are no longer null if the fixture has them), `test_u7` limits text (:267), `test_u8` last section of `cli.md` (:284), `test_u9` pins (:299, spec and measurements files), `NOTES` constant (:37), `test_u11` K/N counts (:341); `tests/test_read_heap_types_cases.py` if it holds a `NOTES` or limits copy.

## Design facts

- Reuse `src/lvagent/heapvalues.py`: `collect(h, tag, offset, limit)` :94 (stack tuple :124, enclosing :146-150, row dict :151-156; add a `types` argument: store the first typeDesc body on the stack entry, put it on ConstValue rows as an internal key); `attach_types(raw, blocks, rows)` :173 (`row["type"]` :188-201; extend for `kind == "const"`); `values(raw, heap, tag, offset, limit, types=False)` :212 (call at :218, :222); `new_values_result(command, path=None, types=False)` :66; `TYPES_LIMITS` :35, `TYPES_NOTES` :40; `_decode` :81 (slice 12, unchanged). `typelist.resolve_typeid(typeid, count, index_shift, top)` :175, `TypeList.row(index)` :96, `parse_vctp` :117, `parse_dthp` :163.
- Without `--types` `collect` must not change output (byte-identical to slices 12-15).
- `## Files` of the spec: `src/lvagent/heapvalues.py`; `docs/product/cli.md` (new last section `## Reading slice 18: types and readings of constants`); `tests/test_read_heap_types_cli.py` (the edits above); new `tests/test_read_heap_constants_cases.py` (built files for the codes with no corpus row; test-side `struct` reading) and `..._cli.py` (fixture row 544, corpus counts [env]); the spec and this file pinned. `cli.py` unchanged (flag exists :504).
- Test values: fixture `constant-2-separate.vi` ConstValue 544 `00000002` Int32 value 2, typeDesc 210 typeid 3; corpus totals above (1,197 rows; 430 readings; 309/121; 767 `type-not-scalar`); expected values from this file or a `struct` read of built bytes.
- Refusal reasons in force: `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `type-list-malformed`; row values `typeid-out-of-range`, `top-index-out-of-range`.
