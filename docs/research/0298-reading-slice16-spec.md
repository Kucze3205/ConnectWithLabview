# Reading slice 16 spec: `read-type-list`, the VCTP type list and the TypeID join

Task #1331 (part 2 of 2). Measurements: `docs/research/0298-reading-slice16-measurements.md` (`M`, sha256 pinned by the review; 10,396 B when this spec was written). Every count and rule below cites `M` by section: `M Layout`, `M TypeID mapping`, `M Coverage`, `M Second method`, `M Slice choice`, `M Design facts`. No LabVIEW was run in either part; every statement about LabVIEW meaning is a gap (`## Gaps`). Direction: rank 2 of `docs/research/0294-reading-direction.md:36`; goal tasks 1 and 3 stop today at bare `typeid` integers.

## Scope

A new read-only command `read-type-list` lists the descriptors of the binary `VCTP` block of a `.vi`, `.vim` or `.ctl` file: index, offset, size, flags, type code, the pylabview label of the code, the number of top-list entries naming the descriptor, and the payload as bytes. With `--typeid N` it also resolves one heap `typeid` (the `typeid` integer of the `OF__typeDesc` rows of `read-heap-values`) to a descriptor.

- The join **is in scope**: `M TypeID mapping` decides it. The flat list is refuted (307 of 429 files have a `typeid` above their flat count); the rule `top_index = index_shift + typeid - 1` (1-based) into the top list, whose entry is a 0-based flat index, holds for 31,962 of 31,962 corpus rows and agrees with 95 of 95 checkable content comparisons against 30 and 27 mismatches for the two unshifted rules. It is also pylabview's own rule (`LVblock.py:3270-3278`, `:5976-5989`; `M Sources`).
- Payloads of clusters, arrays, named types and all others stay raw bytes (hex preview and sha256). Flags are an integer, not decoded (`M Layout`: seen 0, 64, 65, 66, 128, 192, 193).
- Out of scope: any decoding of payloads, flags, wires or heap rows; other blocks; both heaps in one call (`## Gaps`).
- The command reads the file once, writes nothing, imports no pylabview, pylavi or `inspect_vi` (`docs/product/cli.md:321`), and needs no LabVIEW.
- Existing commands, fields, refusals, limits texts and exit codes are unchanged. Slices 1 to 15 keep their contracts; the only existing-test edit is the usage message suffix (`## Files`).

## Interface

CLI: `PYTHONPATH=src python3 -B -m lvagent read-type-list FILE --expect-sha256 HEX [--typeid N] [--offset K] [--limit M]`.

- `FILE`, `--expect-sha256` (required, 64 hex digits, as slice 14), `--offset` (default 0, integer >= 0), `--limit` (default `rsrcread.DEFAULT_LIMIT` 200, 1..`rsrcread.MAX_LIMIT` 1000): the same argument types as `read-link-entries` (`cli.py:522-530`); a bad value is the existing usage error (exit 1, `reason: usage`). `M Slice choice` named the command without `--expect-sha256`; this spec adds it because every binary read command requires it.
- `--typeid N`: a decimal integer 0..4,294,967,295; anything else is a usage error. `N` outside the heap slice is a result, not a refusal (below).
- Exit codes and the 17-key envelope: as slice 14. `read_type_list(command, path, expect_sha256, typeid=None, offset=0, limit=DEFAULT_LIMIT)` returns `(result, exit_code)` and never raises for a refusal. `new_type_result(command, path)` is `xmlread.new_result(command, path)` plus `version_declaration = {"attribute": None, "value": None, "authority": "declaration-only"}`, `limits = LIMITS`, and the key `type_list = None`, added last (`xmlread.py` is not edited). Success: `status: read`, exit 0, `message: "type list listed as stored; see notes"`.

### Reading rules (own code, stdlib only; `M Layout`, `M Design facts`)

1. Check order as slice 14 (`linkinfo.py:211-246`): stat (`path-not-regular-file`), size > `MAX_SIZE` (`file-too-large`), family (`unsupported-family`), sha256 (`original-hash`), `rsrcread.parse` (`rsrc-*`), `heapread.select_block(raw, blocks, "VCTP")`, then `select_block(raw, blocks, "DTHP")`, then `heapread.decompress(payload, "VCTP")` (a `heapread.Stop` becomes `rsrcread.Refusal` as `heapvalues.py:168-170`), then the parse below. `DTHP` is stored uncompressed (`M TypeID mapping`).
2. **u2p2** (`M Sources`, `LVmisc.py:372-382`): at position p read a u16 big-endian; if bit 15 is clear the value is that u16 and the field is 2 bytes; if bit 15 is set the field is 4 bytes and the value is the u32 big-endian at p with bit 31 cleared (`& 0x7FFFFFFF`). A field that does not fit in the data is malformed.
3. Decompressed `VCTP` data: u32 BE flat count `n`; `n` descriptors; u2p2 top count `m`; `m` u2p2 entries; end of data (`M Layout`).
4. A descriptor at offset `o`: size `s` u2p2 (includes the header), then flags u8, then type code u8; header is 4 bytes (u16 size) or 6 bytes (u32 size); payload is `s - header` bytes, so the next descriptor starts at `o + s`. No descriptor of the corpus has a 6-byte header (`M Layout`); the rule is from pylabview (`LVdatatype.py:451-455`) and is tested on hand-built bytes only.
5. `DTHP` block bytes: u2p2 `count`; when `count > 0` u2p2 `index_shift`; otherwise `index_shift` is `null` (`M TypeID mapping`: `00 86 00 06` is count 134, shift 6 on `Actor Core.vi`). Bytes after the parsed fields are counted in `trailing_bytes` and are not a refusal (not measured; `## Gaps`).
6. Join for `N`: `N < 1` or `N > count` (including every `N` when `count` is 0): unresolved, `typeid-out-of-range`. Else `top_index = index_shift + N - 1` (1-based); if `top_index < 1` or `top_index > top_count`: unresolved, `top-index-out-of-range` (pylabview returns none for both; the corpus has none, `M TypeID mapping`: `shift + count - 1 <= top count` in all 442 files). Else `flat_index = topLevel[top_index - 1]` (0-based; always `< n` after the check of rule 8).
7. `top_refs[i]` = number of top entries equal to `i`, over the whole top list.
8. Malformed (`type-list-malformed`, 0 occurrences on the 442 files, `M Slice choice`): a u2p2 field or the flat count not fitting in the data; a descriptor size smaller than its header or running past the data; the top count field missing; `m` entries not fitting; a top entry `>= n`; any byte after the last top entry; `DTHP` too short for its fields. Before looping, `n` and `m` are checked against the remaining bytes (each descriptor takes at least 4 bytes, each top entry 2), so no loop runs longer than the data.

### Result object `type_list`

| key | type | rule |
|---|---|---|
| `vctp_block` | object | `type` (`"VCTP"`), `id`, `offset`, `length` of the RSRC block |
| `dthp_block` | object | same for `DTHP` |
| `save_versions` | as `read-heap-values` | `rsrcread.save_versions(raw, blocks)` |
| `compression` | object | `{"algorithm": "zlib", "declared_size": int, "compressed_length": block length - 4}` (as `heapvalues.py:175`) |
| `heap_slice` | object | `count` int, `index_shift` int or `null` (count 0), `trailing_bytes` int |
| `flat_count`, `top_count` | int | `n`, `m` |
| `descriptors` | object | `total` (= `n`), `offset`, `limit`, `returned`, `next_offset` (int, or `null` when the page reaches `total`), `preview_length` (= `rsrcread.PREVIEW_LENGTH`, 40), `rows` |
| `type_codes` | list | over all `n` descriptors, one object per distinct code, ascending: `type_code` int, `type_label` string or `null`, `descriptors` int, (<= 256 entries) |
| `unlabelled_descriptors` | int | descriptors whose code has no label, over all `n` |
| `typeid` | object or `null` | `null` unless `--typeid` is given (below) |
| `notes` | list of 7 strings | exact text below |
| `label_source` | object | below |

Row (one per descriptor in index order; every field always present):

| field | type | rule |
|---|---|---|
| `index` | int | 0-based position in the flat list |
| `offset` | int | byte offset of the size field in the decompressed `VCTP` data (first row 4) |
| `size` | int | stored size `s`, header included |
| `header_bytes` | int | 4 or 6 |
| `flags` | int | 0..255, not decoded |
| `type_code` | int | 0..255 |
| `type_label` | string or `null` | pylabview `TD_FULL_TYPE` name; `null` when the code is not in the table |
| `top_refs` | int | rule 7 |
| `payload` | object | `length` int (`s - header_bytes`), `preview_hex` (hex of the first `preview_length` bytes, `""` when length 0), `sha256` (of all payload bytes) |

`typeid` object when `--typeid N` is given: `requested` int (`N`), `resolved` bool, `unresolved_reason` (`null`, `"typeid-out-of-range"` or `"top-index-out-of-range"`), `top_index` int or `null` (set whenever `1 <= N <= count` and `index_shift` exists, even when unresolved), `flat_index` int or `null` (set only when resolved), `descriptor` (the row of `flat_index`, same fields as above, or `null`). It is not paged and is independent of `--offset` and `--limit`.

`LIMITS` (the `limits` field, exact):

> No LabVIEW was run. The rows are the stored type descriptors of the VCTP block: an index, a size, flags and a type code as bytes, with the payload left as bytes. A type_label is the name that the parser pylabview gives the type code in its TD_FULL_TYPE enumeration: a label of that parser, not a LabVIEW type name, wire type or data type. The flags and the payload (the members of a cluster, the element of an array, the name of a named type) are not decoded. A typeid join states the rule of pylabview (the DTHP count and index shift, then the top-level list): it is a parser rule checked against the file, not LabVIEW's meaning of a TypeID, and a type found is not known to be the type LabVIEW means.

`NOTES` (exact, in order):

1. `index is the position in the flat descriptor list, counted from 0`
2. `size is the stored descriptor size and includes its header`
3. `flags and the payload are not decoded`
4. `type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none`
5. `top_refs is the number of top-level list entries that name the descriptor`
6. `typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry top_index of the top-level list; pylabview's rule, not LabVIEW's meaning`
7. `payload shows at most preview_length bytes as hex; sha256 is over the whole payload`

`label_source` (7 strings): `source` `"pylabview 5f20e23d"`, `source_file` `"LVdatatype.py"`, `source_class` `"TD_FULL_TYPE"`, `source_lines` `"47-125"`, `source_sha256` `78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b`, `source_commit` `5f20e23de6a386021eb955c825cc43d221f09ff1`, `note` `"labels are pylabview TD_FULL_TYPE names for a type code, not LabVIEW type names; null: the enumeration has no member for the code"`.

### Type-code table (copied; `M Sources`)

Pinned source: `pylabview/pylabview/LVdatatype.py` of the prepared environment, pylabview commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (MIT), sha256 above, class `TD_FULL_TYPE` at lines 47-125. The class has 59 members: 57 non-negative codes (below) and `Unknown` (-1) and `EnumValue` (-2), which are not file codes and are not copied. Generator `tests/typenames_gen.py` (shape of `tests/linknames_gen.py`): reads the file under `LABVIEW_ENVIRONMENT/pylabview/pylabview/`, asserts the sha256 **before** `ast.parse`, takes the `ClassDef` `TD_FULL_TYPE`, keeps the assignments whose value is a non-negative integer constant, asserts 57 distinct codes, and `render()` writes `src/lvagent/typenames.py`: header comment "GENERATED by tests/typenames_gen.py: do not edit", constants `SOURCE`, `SOURCE_FILE`, `SOURCE_CLASS`, `SOURCE_LINES`, `SOURCE_SHA256`, `SOURCE_COMMIT`, a dict `LABELS {int: str}` and `label(code)` (`LABELS.get`). Run: `python3 -B tests/typenames_gen.py`. The 57 entries (hex code name):

00 Void, 01 NumInt8, 02 NumInt16, 03 NumInt32, 04 NumInt64, 05 NumUInt8, 06 NumUInt16, 07 NumUInt32, 08 NumUInt64, 09 NumFloat32, 0A NumFloat64, 0B NumFloatExt, 0C NumComplex64, 0D NumComplex128, 0E NumComplexExt, 15 UnitUInt8, 16 UnitUInt16, 17 UnitUInt32, 19 UnitFloat32, 1A UnitFloat64, 1B UnitFloatExt, 1C UnitComplex64, 1D UnitComplex128, 1E UnitComplexExt, 20 BooleanU16, 21 Boolean, 30 String, 31 String2, 32 Path, 33 Picture, 34 CString, 35 PasString, 37 Tag, 3F SubString, 40 Array, 41 ArrayDataPtr, 4F SubArray, 50 Cluster, 53 LVVariant, 54 MeasureData, 5E ComplexFixedPt, 5F FixedPoint, 60 Block, 61 TypeBlock, 62 VoidBlock, 63 AlignedBlock, 64 RepeatedBlock, 65 AlignmntMarker, 70 Refnum, 80 Ptr, 83 PtrTo, 84 ExtData, A0 ArrayInterfc, A1 InterfcToData, F0 Function, F1 TypeDef, F2 PolyVI.

A label is pylabview's name, never a LabVIEW type name: `Array`, `Cluster`, `TypeDef`, `Refnum` are labels of a byte value. The corpus uses 33 codes, all labelled; 24 labelled codes are never seen (`M Coverage`).

## Refusals

All as slice 14 (same envelope, `status: refused`, same exit code, `rsrc-*` as `rsrcread`), in the check order of Interface rule 1. Reused unchanged: `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`, `rsrc-*` (every reason of `rsrcread.parse`), `heap-block-missing` and `heap-block-ambiguous` (also for `DTHP`; the message names the block, as `select_block` does), `heap-decompression`, `heap-too-large` (declared size > `heapread.MAX_HEAP`, 16 MiB; the message names `VCTP`). New, one: `type-list-malformed`, with a message naming the first rule of Interface rule 8 that failed and its offset (`M Slice choice`). Not refusals: `typeid-out-of-range` and `top-index-out-of-range` (fields of `typeid`), an unlabelled code (`type_label: null`), nonzero `heap_slice.trailing_bytes`, an `--offset` past the total (empty `rows`, `next_offset: null`). A file without `DTHP` is refused although `DTHP` matters only to `--typeid` (the corpus has one in 442/442, `M TypeID mapping`): one rule, no second code path.

## Cost bound

- Reads the file once (<= `MAX_SIZE` 16 MiB), decompresses once (<= `MAX_HEAP` 16 MiB), then one pass over the descriptors and one over the top list; time and memory are O(decompressed size). At the bound a block holds at most 4,194,300 descriptors (4 bytes each) or 8,388,605 top entries; Interface rule 8 checks the counts against the remaining bytes first.
- Output: `rows` <= `limit` <= 1000, each row about 250 B plus <= 80 hex characters; `type_codes` <= 256 entries; the `typeid` object one row. Page output stays under about 0.4 MB. `top_refs` needs one counter per descriptor (a list of `n` integers, at most 4,194,300) filled by the pass over the top list; only the page rows read it.
- Measured corpus size, for scale only (`M Layout`): 442 blocks, compressed 32..2,938 B, decompressed 96..8,306 B, 2..174 descriptors, 38,585 top entries in total. No timing or memory was measured in part 1; T13 is a guard on the bound, not a measurement, and the review reproduces it.

## Tests

Expected values come from `M`, from hand-built bytes written from `## Interface`, or from a test-side second method (pylabview parse of the prepared environment, `M Second method`, imported only by tests, `PIL` stubbed as there); never from the command's own output. [env] tests (T1..T5, T9) skip as a whole without `LABVIEW_ENVIRONMENT` (`setUpClass` `skipTest`); [fix] tests never skip. Files: `tests/test_read_type_list_*.py` (cases, labels, refusals, cli), helpers from `read_support`, `rsrc_support`. The spec and `M` sha256 are pinned in the cases file once the review has pinned them.

- **T1 [env]** `Actor Core.vi` (`actor-framework/Core/ActorFramework/Actor/Actor Core.vi`): `vctp_block` offset 12252, length 1037; `compression` declared 3009, compressed 1033; `flat_count` 58, `top_count` 139; `heap_slice` count 134, `index_shift` 6; row 0: `index` 0, `offset` 4, `size` 12, `flags` 64, `type_code` 33 (0x21), `type_label` `Boolean`; the last row ends at 2,729 (`offset + size`); `sum(top_refs)` = 139; `rows` tile (`offset[i+1] = offset[i] + size[i]`) (`M Layout`).
- **T2 [env]** `Actor Core.vi`, all 58 rows paged by 20: `(type_code, flags)` at every index equals the pylabview parse (`M Second method`, 0 disagreements), `top_refs[i]` equals the count of `i` in pylabview's top list; paging concatenation equals one page of 58; `next_offset` chain ends `null`.
- **T3 [env]** `Actor Core.vi` join: for every `N` in 1..134 the `top_index` is `6 + N - 1` and `flat_index` equals pylabview `VCTP.getTopType`'s flat index (the second method; `M TypeID mapping` rule); from the top-list head in `M Layout` (`8 13 14 17 20 5 5 7 7 6 6 2`): `N=1` -> `top_index` 6, `flat_index` 5; `N=2` -> 5; `N=3` -> 7; `N=134` -> `top_index` 139 resolved; `N=135` and `N=0` -> `typeid-out-of-range`. Every `typeid` of the 128 `OF__typeDesc` rows (BD 114 values 15..134, FP 14 values 1..14; input from `read-heap-values`) resolves, 0 unresolved (`M TypeID mapping`, study :36).
- **T4 [env]** corpus of 442 files (`M` header): every file exit 0; sums of `flat_count` 17,005 and `top_count` 38,585; 33 distinct codes in the union of the `type_codes` lists, per-code (summed over files) `descriptors` sums equal the `M Coverage` list (e.g. 21 Boolean 1,450, 30 String 1,973, 50 Cluster 2,200, 70 Refnum 2,673, F0 Function 1,699), the label of each of the 33 equals the `M Coverage` name; `unlabelled_descriptors` 0 in every file; flags over all rows (paged by 1000): 0 7,873, 64 9,101, 65 6, 66 5, 128 2, 192 12, 193 6; 38,585 = sum of `top_refs`; 429 files with `heap_slice.count > 0`, 13 with count 0 and `index_shift` `null`; for the 429, `index_shift + count - 1 <= top_count` (`M TypeID mapping`).
- **T5 [env]** corpus join (pure function `typelist.resolve_typeid(...)`, no CLI call per value): the 31,962 `typeid` values of `read-heap-values --tag OF__typeDesc` (both heaps, all pages) all resolve; 0 `typeid-out-of-range`, 0 `top-index-out-of-range` (`M TypeID mapping`). The 95 of 95 content comparison of `M` is a measurement, not a product test.
- **T6 [fix]** decoding on hand-built blocks: a descriptor with a 4-byte header and empty payload; one with payload 8 bytes; one with a 6-byte header (`80 00 00 0A`, flags, code, 4 payload bytes: `size` 10, `header_bytes` 6, `payload.length` 4); a payload longer than 40 bytes (`preview_hex` 80 characters, `sha256` of all); top list `[1,1,0]` over 3 descriptors gives `top_refs` `[1,2,0]`; `offset` of row 0 is 4; u2p2 values 0x7FFF-range and the u32 form.
- **T7 [fix]** paging on a hand-built list of 5 descriptors: `--limit 2` pages (0,2,4), `next_offset` 2, 4, `null`; `--offset 5` and `--offset 99` give empty `rows`, exit 0; `--limit 0`, `--limit 1001`, `--offset -1`, `--typeid -1`, `--typeid x`, `--typeid 4294967296`, a missing `--expect-sha256`: `reason: usage`, exit 1.
- **T8 [fix]** join rules: `DTHP` count 3, shift 2, top list `[4,0,2]`: `N` 1..3 gives `top_index` 2,3,4: `N=1` -> flat 0, `N=2` -> flat 2, `N=3` -> `top-index-out-of-range` with `top_index` 4 and `flat_index` null; `N=0`, `N=4` -> `typeid-out-of-range`, `top_index` null; count 0 (`DTHP` `00 00`): `index_shift` null, every `N` out of range; shift 0, `N=1` -> `top_index` 0 -> `top-index-out-of-range`. Without `--typeid`, `typeid` is `null`.
- **T9 [env]** labels: `tests/typenames_gen.py` `render()` equals `src/lvagent/typenames.py` on disk byte for byte; the sha256 check fails (assertion) on a modified copy before parsing; 57 distinct codes; the 33 codes of `M Coverage` carry the names listed there; `Unknown`/`EnumValue` absent; `label_source` strings equal the pinned constants.
- **T10 [fix]** unlabelled code: a descriptor with code 0xEE: `type_label` null, `unlabelled_descriptors` 1, an entry `{"type_code": 238, "type_label": null}` in `type_codes`.
- **T11 [fix]** refusals on hand-built RSRC files (one case per reason, expected reason and exit code as slice 14): `path-not-regular-file` (directory, symlink), `file-too-large`, `unsupported-family`, `original-hash`, an `rsrc-*` case, `heap-block-missing` (no `VCTP`; `VCTP` present, no `DTHP`), `heap-block-ambiguous` (two `VCTP`), `heap-decompression` (bad zlib; declared size mismatch), `heap-too-large` (declared 16 MiB + 1), `type-list-malformed` (descriptor size 3; size past the end; top entry equal to `flat_count`; one byte after the top list; top count field missing; `DTHP` 1 byte; `DTHP` count > 0 without shift); the refused result keeps `type_list` `null`.
- **T12 [fix]** envelope: the key set is the 16 slice-1 keys plus `type_list` last; `limits` equals `LIMITS`, `notes` the 7 strings, `native` fields unchanged ("unexecuted"/"unverified"), `overall_reading` `unverified`; no key named `kind`, `type_name`, `datatype`, `wire`, `dependency` anywhere in the result; the file is unchanged (sha256 and mtime) and no file is created in its directory.
- **T13 [fix]** bound: a hand-built block of declared size exactly 16,777,216 (n = 4,194,300 four-byte descriptors, m = 5 top entries: 4 + 16,777,200 + 2 + 10): exit 0, `returned` = `limit`, `total` 4,194,300, wall time under 120 s (a guard; no timing claim). A declared size of 16,777,217 is `heap-too-large`.
- **T14 [fix]** registration and isolation: `cli.TYPE_COMMANDS == ("read-type-list",)`, `cli.READ_COMMANDS[-1] == "read-type-list"`, the usage message of an unknown command ends `find-declared-references, read-link-entries, read-type-list)`; `--help` names `--typeid`, `--offset`, `--limit`; a subprocess importing `lvagent.typelist` and `lvagent.typenames` has no module named `pylabview`, `pylavi` or `inspect_vi` in `sys.modules`; `docs/product/cli.md` has `## Reading slice 16: type list` naming the 7 notes' topics and the pinned table source.
- **T15 [fix]** the existing suites pass with only the five suffix edits of `## Files`: the full `unittest discover` count is that of slice 15 (780 with env, 765 run + 68 skipped without) plus the new tests, with 0 failures.

## Files

Closed list; nothing else changes (`benchmark/protocol.md`, `src/lvagent/xmlread.py`, `heapread.py`, `rsrcread.py`, `linkinfo.py` unchanged).

- `src/lvagent/typenames.py` (generated), `tests/typenames_gen.py`.
- `src/lvagent/typelist.py`: `LIMITS`, `NOTES`, `LABEL_SOURCE`, `MAX_SIZE`/`DEFAULT_LIMIT`/`MAX_LIMIT`/`PREVIEW_LENGTH` from `rsrcread`, `new_type_result`, `parse_vctp(data)`, `parse_dthp(block)`, `resolve_typeid(...)`, `type_list(raw, blocks, typeid, offset, limit)`, `read_type_list(...)`. Reuses `rsrcread.parse` and `save_versions`, `heapread.select_block`, `heapread.decompress`, `heapread.Stop`, `xmlread.new_result`, `xmlread._finish`, `family.detect_rsrc_read` (`M Design facts`).
- `src/lvagent/cli.py`: `TYPE_COMMANDS = ("read-type-list",)` appended to `READ_COMMANDS` last, the subparser after `read-link-entries` (`:518`), the `_new_read_result` branch (`:546`), the dispatch branch (`:590`), the import.
- `tests/test_read_type_list_cases.py`, `tests/test_read_type_list_labels.py`, `tests/test_read_type_list_refusals.py`, `tests/test_read_type_list_cli.py`.
- Existing tests, suffix of the unknown-command usage message only, `read-link-entries)` -> `read-link-entries, read-type-list)`: `tests/test_read_heap_values_cli.py:140`, `tests/test_compare_heap_cli.py:144`, `tests/test_read_refs_cases.py:351`, `tests/test_read_heap_refs_cli.py:131`, `tests/test_read_link_entries_cli.py:109`; and `tests/test_read_link_entries_cli.py:106` (`READ_COMMANDS[-1]` becomes `[-2]`).
- `docs/product/cli.md`: the new last section `## Reading slice 16: type list` (command, fields, refusals, limits and notes text, label source, the join rule, cost).

## Gaps

- **No LabVIEW run.** Nothing here was checked in LabVIEW (`docs/perpetua/accepted-limits.md`); the corpus is 442 files of two sources (`M` header) and one save-version family, not all versions.
- **A code label is not LabVIEW's meaning.** `type_label` is a pylabview enumeration name for a byte value; a name such as `Ptr`, `PtrTo` or `Block` says nothing about what LabVIEW shows.
- **Payloads left as hex** (preview of 40 bytes and a sha256): members of clusters, element of arrays, named type links and refnum kinds are not decoded; flags are an integer with no meaning (`M Layout`). Full payload bytes are not returned.
- **The join is a parser rule**, not LabVIEW's meaning of a `TypeID` (`M TypeID mapping`: 95 of 95 content matches, only integer types are checkable; 365 of 460 pairs are unchecked). The 95 comparison and the unshifted-rule mismatch counts are from part 1's own parser; part 1 did not run a pylabview heap-row join (`M Second method`).
- **Not measured:** `DTHP` bytes after `count` and `shift` (`trailing_bytes` is reported, not asserted); the 6-byte descriptor header (0 in the corpus); time and memory at the 16 MiB bound; the corpus is 442 files, `.vim` 1, `.ctl` 9.
- **Remaining candidates** (`0294` :36-38): both heaps in one call (rank 3, low value); wire decoding (`OF__compressedWireTable`, no decoder in the pinned source: a research task, not a reader slice); G5 primitive names need a name source that the environment lacks (a `capability` request to the owner). Next reader candidates after this slice: payload decoding of cluster, array and named types (the first slice that would read the payload of descriptors), and a heap-row join in `read-heap-values` (a `type` field per `OF__typeDesc` row) once this join is reviewed.
