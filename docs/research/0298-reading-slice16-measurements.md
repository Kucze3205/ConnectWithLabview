# Slice 16 measurements: VCTP type list and the heap TypeID mapping

Task #1330 (part 1 of 2). No LabVIEW was run; every statement about LabVIEW meaning is an unverified gap. Counts are from my own parser (`.session/m/m1.py`, listing `.session/artifacts/files.json`, summary `ana.txt`, `ana2.txt`, `m3.txt`, `m4.txt`) on the 442-file corpus of 0290 (`LABVIEW_ENVIRONMENT`: actor-framework 415 + pylavi 27; `.vi` 432, `.ctl` 9, `.vim` 1) unless said otherwise. `Actor Core.vi` = `actor-framework/Core/ActorFramework/Actor/Actor Core.vi`.

## Sources

- Readiness: `pylabview-readiness.json` `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, MIT. Files under `pylabview/pylabview/`.
- sha256 `LVblock.py` `ca6d92771d7652b2777a7eebad996cef93abad19390fa8c9d4473964e7c9116b`; `LVdatatype.py` `78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b`.
- `VCTP` parse: `LVblock.py:5992` class, `:6003-6005` ZLIB coding, `:6007-6012` `parseRSRCSectionData` (flat list, then top list); `:5687-5697` `parseRSRCTypeDescList` (u32 count, then descriptors); `:5651-5685` per descriptor (`obj_len` includes the header; `pos += obj_len`); `:5699-5709` `parseRSRCTopTypesList` (`readVariableSizeFieldU2p2` count, then entries). Header: `LVdatatype.py:451-455` `parseRSRCDataHeader` = size (`LVmisc.py:372-382`: u16, or u32 when bit 15 is set, clearing it), flags u8, type code u8.
- Heap TypeID: `LVheap.py:1969-1979` `findAndStoreTD` -> `LVrsrcontainer.py:873` `getHeapTD` -> `LVblock.py:3270-3278` `DTHP.getHeapTD`: `typeid < 1 or > tdCount` is none, else `tdIndex = indexShift + typeid - 1`, then `LVblock.py:5976-5989` `VCTP.getTopType(tdIndex)`: 1-based, `flat = topLevel[tdIndex - 1]`. `DTHP` class `LVblock.py:3167`; parse `:3189-3196` (u2p2 `tdCount`; u2p2 `indexShift` only when `tdCount > 0`; file version >= 8.0.0.1).
- `TD_FULL_TYPE`: `LVdatatype.py:47-125`. Members 59: 57 codes in 0x00..0xF2 plus `Unknown` (-1) and `EnumValue` (-2) (not file codes). Names are pylabview's, not LabVIEW's. Table: `.session/artifacts/td_full_type.json`.

## Layout

`VCTP` is one block per file (442/442), `zlib` as in `heapread.decompress`: payload = u32 declared size + zlib stream (all 442 decompress with the declared size; compressed 32..2,938 B, declared 96..8,306 B). Decompressed bytes:

| part | form | measured |
|---|---|---|
| flat count | u32 BE at 0 | 442 files; 2..174 descriptors per file |
| descriptor | size u2p2 (includes the header), flags u8, code u8, then `size - 4` payload bytes | 17,005 descriptors; 0 with 6-byte header (no size has bit 15); size 4..1,089, median 18, 16 above 255; descriptors tile the data exactly |
| top count | u2p2 after the last descriptor | 38,585 entries over 442 files |
| top entries | u2p2 each, a flat index | all < flat count (0 bad); 0 trailing bytes after the list in 442 files |

`Actor Core.vi`: `VCTP` block at file offset 12252, length 1,037 (u32 3,009 + 1,033 zlib bytes); decompressed 3,009; count 58 at 0; first descriptor at 4 (size 12, flags 0x40, code 0x21 Boolean); flat list ends at 2,729; top count 139 at 2,729; top entries end at 3,009 (end of data). Top list head `8 13 14 17 20 5 5 7 7 6 6 2`. Listing: `.session/artifacts/actor-core-vctp.tsv`. A flat descriptor is referenced by 1..40+ top entries (6,649 once, 3,348 twice); the top list is not a permutation.

Flags seen: 0 (7,873), 64 (9,101), 65 (6), 66 (5), 128 (2), 192 (12), 193 (6); meaning not decoded.

## TypeID mapping

`DTHP` block: one per file (442/442), stored uncompressed: u2p2 `count`, then u2p2 `shift` when `count > 0` (`Actor Core.vi`: `00 86 00 06` = count 134, shift 6; top list 139 = shift + count - 1). 429 files have `OF__typeDesc` rows (BD 392 files, FP 405); 13 files have `count` 0 and no rows.

`typeid` values of `read-heap-values --tag OF__typeDesc` (both heaps, all pages): 31,962 rows (`Actor Core.vi`: BD 114 values 15..134, FP 14 values 1..14). In range per hypothesis (`m1.py`):

| hypothesis | in range | out of range |
|---|---:|---:|
| flat list, 0-based (`0 <= t < n`) | 14,980 | 16,982 |
| flat list, 1-based | 15,275 | 16,687 |
| top list, 0-based | 31,962 | 0 |
| top list, 1-based | 31,962 | 0 |
| `DTHP` slice (`1 <= t <= count`, `1 <= shift+t-1 <= top`) | 31,962 | 0 |

The flat list is refuted: 307 of 429 files have a `typeid` above their flat count. Smallest `typeid` is 1 (no 0), so base 1. Range alone cannot separate top-1, top-0 and `DTHP`; a content check does. Method: rows of `OF__typeDesc` and `OF__ConstValue` with the same parent heap entry (`m3.py`, 460 pairs, both heaps); where the resolved descriptor is an integer code (0x01..0x08), compare its width (1,2,4,8,1,2,4,8) with the constant's body length:

| hypothesis | match | mismatch | not an integer type (unchecked) |
|---|---:|---:|---:|
| `DTHP`: `topLevel[shift + t - 2]` | 95 | 0 | 365 |
| top list 1-based, no shift: `topLevel[t - 1]` | 14 | 30 | 416 |
| top list 0-based, no shift: `topLevel[t]` | 16 | 27 | 417 |

All 442 files: `shift + count - 1 <= top count` (429 equal, 11 short by 9, 1 by 7, 1 by 2), so no slice entry falls outside the top list. `max typeid == count` in 388 of 442 files (54 below, 13 of them count 0).

**Decision: the join is in scope.** `typeid t` (1-based, `1 <= t <= DTHP.count`) -> `top_index = shift + t - 1` (1-based) -> `flat_index = topLevel[top_index - 1]` -> descriptor. Evidence: 31,962/31,962 in range, 95/95 content matches and 0 mismatches against 30 and 27 for the two unshifted rules; same rule as pylabview (`LVblock.py:3270-3278`). Not shown: that the type is the one LabVIEW means (no native run); non-integer types are unchecked.

## Coverage

| item | count |
|---|---:|
| corpus files / with `VCTP` / refused by `rsrcread.parse` / refused or truncated `VCTP` | 442 / 442 / 0 / 0 |
| descriptors / top entries | 17,005 / 38,585 |
| distinct type codes / unlabelled by `TD_FULL_TYPE` / labelled codes never seen | 33 / 0 / 24 |

Codes seen (descriptors): 00 Void 889, 01 NumInt8 21, 02 NumInt16 85, 03 NumInt32 983, 04 NumInt64 34, 05 NumUInt8 310, 06 NumUInt16 313, 07 NumUInt32 439, 08 NumUInt64 31, 0a NumFloat64 56, 15 UnitUInt8 16, 16 UnitUInt16 127, 17 UnitUInt32 66, 21 Boolean 1,450, 30 String 1,973, 32 Path 1,111, 33 Picture 3, 3f SubString 13, 40 Array 614, 4f SubArray 24, 50 Cluster 2,200, 53 LVVariant 86, 54 MeasureData 10, 60 Block 23, 62 VoidBlock 222, 63 AlignedBlock 150, 64 RepeatedBlock 841, 65 AlignmntMarker 2, 70 Refnum 2,673, 80 Ptr 79, f0 Function 1,699, f1 TypeDef 432, f2 PolyVI 30. With file counts: `.session/artifacts/codes-table.md`.

## Second method

pylabview's own parse (`VI(po, rsrc_fh)` then `VCTP.parseData`, `DTHP.parseData`; `.session/m/second.py`, `m3.py`; Pillow is absent so `PIL` is stubbed, used only for icons). Parser output, not LabVIEW.

| sample | files | descriptors | compared | disagreements |
|---|---:|---:|---|---:|
| `Actor Core.vi` + every 22nd file | 22 | 778 | descriptor count, top count, code multiset, flags multiset, `DTHP` count and shift | 0 |
| `Actor Core.vi` per index | 1 | 58 | (code, flags) at each index and the whole top list | 0 |

Sizes and byte offsets are not kept by pylabview; they rest on my parser (descriptors tile the data exactly, 0 trailing bytes in 442 files). A non-`VCTP` heap/join check by pylabview was not run (no pylabview heap parse of the typeid rows); the content check above is my own.

## Slice choice

Smallest sound slice: `read-type-list FILE [--typeid N] [--offset K] [--limit M]`, read-only, no pylabview import.
- Rows (flat descriptors, paged like slice 14, default/max limit as `rsrcread`): `index`, `offset` (in the decompressed block), `size`, `flags`, `type_code`, `type_label` (string or null when unlabelled), `top_refs` (count of top entries naming it), `payload` (`length`, hex preview only, `PREVIEW_LENGTH`; payloads of cluster, array, named types stay raw). `top_refs` not a list: up to 40+ entries per row.
- Result object: `block` (offset, length), `compression` (as slice 12), `heap_slice` (`count`, `index_shift`), `flat_count`, `top_count`.
- `--typeid N` (join, one value, not a table): adds `typeid` = `{typeid, top_index, flat_index, type_code, type_label}`; `N` outside `1..count` -> a refusal-free `null` with `reason: typeid-out-of-range`. Avoids a second paged table.
- Label source: `TD_FULL_TYPE` pinned like `heapnames.py:7-10` / `linknames.py` (module `typenames.py`, generator `tests/typenames_gen.py` checking the `LVdatatype.py` sha256 before `ast.parse`; 57 codes 0x00..0xF2; `LABEL_SOURCE` object). Label = pylabview's name, not LabVIEW's.
- Refusals: reuse `rsrc-*`, `file-too-large`, `path-not-regular-file`, `heap-block-missing`/`heap-block-ambiguous` (also for `DTHP`), `heap-decompression`, `heap-too-large`. New: `type-list-malformed` (descriptor size < 4, runs past the data, top entry >= flat count, bytes after the top list, `DTHP` bytes not parsing; 0 occurrences on 442 files).
- `limits` text intent: no LabVIEW run; type code names are pylabview's; flags and payloads not decoded; a `typeid` join states the parser's rule, not LabVIEW's meaning.
- Output bound: page of `limit` rows x (hex preview <= `PREVIEW_LENGTH`); memory O(decompressed block <= 16 MiB bound `MAX_HEAP`; corpus max 8,306 B).

## Design facts

- Reuse: `rsrcread.parse(raw)` `rsrcread.py:40`; `heapread.select_block(raw, blocks, heap)` `heapread.py:249`; `heapread.decompress(payload, heap)` `heapread.py:224` (also used on `VCTP`: u32 + zlib, `heap` only names messages); `xmlread.new_result` `xmlread.py:52`; paging constants `rsrcread.DEFAULT_LIMIT/MAX_LIMIT` `:23-24`; module pattern `linkinfo.py:60,163,211`; CLI tuples `cli.py:21-32`.
- Parse rules to implement (own code, from `## Layout`): u2p2 field; flat list; top list; `DTHP` u2p2 count and shift; join `topLevel[shift + t - 2]`.
- `## Files` the spec will have: `src/lvagent/typenames.py`, `tests/typenames_gen.py`, `src/lvagent/typelist.py`, `src/lvagent/cli.py` (`TYPE_COMMANDS`), `tests/test_read_type_list_*.py`, `docs/product/cli.md` (`## Reading slice 16: type list`).
- Test values: counts in `## Coverage` and `## TypeID mapping`; second method pylabview, test-side, `Actor Core.vi` per index.
- Refusal reasons in force: those listed in `## Slice choice`; one new, `type-list-malformed`.
- Not claimed: flag meanings, payload structure, LabVIEW type names, DTHP semantics beyond pylabview's rule.
