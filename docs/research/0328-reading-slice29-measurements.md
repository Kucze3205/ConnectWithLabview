# Reader slice 29: modes of case structures and loops (measurements)

Task #1516. Contract of `impl-slice29`.

## Layout rule

Heap `BDHb`. "Int" is a big-endian signed integer of the stored width. Second method: pylabview 5f20e23d, field by field over the whole corpus (318 structures, 618 ranges, 47 string elements, 213 `TunnelType`, 294 `DefaultTunnelType`, 14 `IsConditional`, 14 `LpTunConditionDCO`): 0 differences.

### Case structure (`SL__select`), direct children

| Field | Body |
|---|---|
| `OF__SelectRangeArray32` | list of `SL__arrayElement` of class `SL__SelectorRange`, each with `OF__start`, `OF__end` (int, 1, 2 or 4 bytes), `OF__startRangeType`, `OF__endRangeType`, `OF__diagramIdx` (int, 1 byte). All five present in 618 of 618 |
| `OF__SelectStringArray` | list of `SL__arrayElement` leaves, the body is the string bytes (no quotes); a leaf without a body is `""`. Empty list unless the selector is a string |
| `OF__SelectDefaultCase` | int, optional. Stored values seen: -1, 1, 2; never 0 |
| `OF__caseSelDCO` | uid of the selector DCO (`SL__caseSel`), its `OF__typeDesc` is the selector type |

- `diagramIdx` is the 0-based position in `OF__diagramList`, so in the row's `frames`. Elements are not sorted by it (23 structures). Several elements with one `diagramIdx` are a list (at most 2 seen).
- Numbers, Booleans (0 False, 1 True), enums (the item position) and error clusters (0 No Error, 1 Error, or codes) store the value in `start`/`end`. String selector: `start`/`end` are 0-based positions in `OF__SelectStringArray` (26 of 26: in range, every string used, `start` = `end` for all).
- Range types: `0,0` in 582 of 618 elements. Others: `3,1`, `3,3`, `1,3`, `1,1`, e.g. `(0, 2147483647, 1, 3)` with shown label `0..`, `(INT32_MIN, INT32_MIN, 3, 1)` label `No Error`, `(INT32_MIN, INT32_MAX, 3, 3)` label `Error ..`, `(0, 1, 1, 1)` label `0, 1`. In all 43 bounds with type 3 the value is INT32_MIN (start) or INT32_MAX (end), so "3 = open bound" fits; what 1 means is **not established**. Export the numbers, name none.
- Default frame: `SelectDefaultCase` = n is frame n, -1 is none. Absent: every frame without an element is frame 0 (38 structures; in 13 more the stored n is the only frame without one). In the shown-frame labels of non-Boolean, non-cluster selectors, ", Default" appears exactly when the shown frame equals n, or 0 with the field absent. So absent reads as 0; for Boolean and error selectors LabVIEW's label never says Default, so what 0 means there is unknown.
- Check against LabVIEW's own stored text (`OF__selString`, shown frame = `OF__dIdx`, absent 0): rendering the elements of that frame gives the label in Boolean 128/128, string 26/26 (quoted), numeric 43/47 (4 open ranges), error cluster 95/107 (12 with types 1 or 3). The 10 enum labels are item names (not rendered here).
- `OF__SelectRangeArray64` does not occur in the corpus. That it has the same element layout is an inference from the name.

### Loop tunnel (`SL__lpTun`, a DCO shared by the outer and the inner terminal)

| Field | Body |
|---|---|
| `OF__TunnelType` | int, 1 byte; values 1 and 2, or absent |
| `OF__DefaultTunnelType` | same values; not needed for the mode |
| `OF__IsConditional` | a Boolean in the header: size code 7 is true and there is **no body** (size code 0 would be false, not seen). `_Entry` drops the size code today |
| `OF__LpTunConditionDCO` | present on exactly the 14 conditional tunnels |

Names for numbers, from the outer and inner types (VCTP):

| `TunnelType` | n | Evidence | Name |
|---|---|---|---|
| 1 | 207 | outer is an array (202) or sub-array (5) of the inner type in 207 of 207; 125 inputs, 75 outputs, 7 unwired outside; `for` and `while` | auto-indexing |
| absent, with an inner DCO | 81 | inputs; outer type equals inner type in 81 of 81 | not indexing |
| absent, no inner DCO | 114 | one type only | plain |
| 2 | 6 | `for` outputs, no inner DCO; the node inside feeds it an array and the outer side has the same type (array of the same depth, not plain). This fits "concatenating" but is an inference | **unnamed** |

The inner terminal's type already comes from `OF__innerLpTunDCO` (`heapgraph.py:304-311`), so the defect in report #1503 needs no change here.

### Stop polarity (B16, B38): not found

`SL__whileLoop` has `OF__loopTestDCO` (class `SL__lTst`); it and its `SL__term` hold no named polarity field. One candidate bit: the terminal's `OF__objFlags` is `028140` in 17 of 18 loops and `028141` in one (`actor-framework/Core/ActorFramework/Actor/Actor Core.vi`, loop u43, term u82). Nothing in the bytes says which is "stop if true". Looked no further; do not export it.

## Coverage

420 RSRC files under `actor-framework/`: 415 read, 5 refused `heap-block-missing` (no other exception).

| Case structures by selector type (`SL__select`, 318) | n |
|---|---|
| Boolean | 128 |
| Cluster (error) | 107 |
| NumInt32 / NumInt16 / NumUInt32 | 40 / 2 / 5 |
| String | 26 |
| TypeDef (enum) / UnitUInt16 / UnitUInt32 (enums) | 6 / 3 / 1 |

- By field: `SelectRangeArray32` non-empty 318, `SelectRangeArray64` 0, `SelectStringArray` non-empty 26, `SelectDefaultCase` stored 61. With readable values 318, without 0. 51 have a default frame with no value.
- Per structure at most 7 elements, 6 strings, 7 frames; per frame at most 2 elements. Longest string 41 bytes.
- Loop tunnels (`SL__lpTun`, 408): `TunnelType` 1: 207; 2: 6; absent: 195. `IsConditional` true: 14.
- Out of scope: 6 `SL__eventStruct` have `OF__selString` only.

## Choice

Both fields fit one implementation session. No new command, option or refusal; every row and terminal gets its new key.

**Row key `case_values`**, after `default_frame`. Null unless the row is `SL__select` with a range list. Keys in order:

1. `range_count`: elements stored.
2. `ranges`: first 64, stored order, each `[frame, start, end, start_type, end_type]` (`diagramIdx`, `start`, `end`, `startRangeType`, `endRangeType`). Each is null if missing, without a body or longer than 8 bytes; an element that is not a range object is five nulls.
3. `ranges_truncated`.
4. `string_count`.
5. `strings`: first 64, each `{"text", "text_hex", "text_bytes", "text_truncated"}`; ASCII goes to `text`, otherwise hex; first 128 bytes (`LABEL_LIMIT`); a leaf without a body is `""`.
6. `strings_truncated`.

- Source array: `OF__SelectRangeArray32` if it has an element, else `...64`; neither field present: `case_values` null; both empty: count 0.
- `frame` is not checked against `frames` (which is cut at 64). `default_frame` stays as stored.
- New page budget `PAGE_CASE_VALUE_LIMIT = 512`: listed ranges plus listed strings; as with item names, the page stops before the row that would exceed it, and the first row is always listed. Add `case_range_limit`, `case_string_limit`, `page_case_value_limit` to `nodes`, after `page_item_name_limit`.

**Terminal key `tunnel`**, after `dco_class`. Null unless `dco_class` is `SL__lpTun`, else in order:

1. `type`: `OF__TunnelType` as a signed int (1-4 bytes), null if absent or odd.
2. `conditional`: true for `OF__IsConditional` with size code 7; false if absent or size code 0; null if it has a body.

Both sides of a tunnel carry the same object.

**`RULE`** gains two entries:

- `case_values`: "of an SL__select, from OF__SelectRangeArray32, or 64 when that is empty: ranges are [frame, start, end, start_type, end_type] as stored, frame a position in frames; for a string selector start and end are positions in strings; range types are not interpreted; a frame without a range is the default, default_frame null reading as 0"
- `tunnel`: "of an SL__lpTun DCO: type is OF__TunnelType as stored, null when absent; 1 was auto-indexing in every corpus case, 2 is not named; conditional is OF__IsConditional"

**`LIMITS`**: "Frame values, default frames and paired registers" becomes "Frame values, default frames, tunnel modes and paired registers".

Left out: rendered selector labels, range-type names, enum item names, `DefaultTunnelType`, `SelectNRightType`, `SelectSelLabFlags`, stop polarity, event and disable structures, a resolved default frame.

## Cost

Prototype over `graph()` at the default 200 rows, size of `{"diagram_graph": ...}` with `indent=2` (includes `RULE` text, about 540 bytes).

| File (`actor-framework/`) | sha256 | rows / terminals | before | added |
|---|---|---|---|---|
| `Providers/MessageRescripter/Support/Derive Target Method Name.vi` | `eff88592…` | 36 / 165 | 176024 | 8277 |
| `Core/ActorFramework/Report Error Msg/Send Error Report.vi` | `ff132a7f…` | 9 / 21 | 34660 | 1545 |
| `Core/ActorFramework/Actor/Actor Core.vi` | `135d50e6…` | 33 / 154 | 163309 | 8160 |

At the caps: a page of 512 strings of 128 control characters adds 478768 bytes (8 rows); 4 rows of 64 ranges (8-byte values) plus 64 strings add 280132. A null `case_values` costs 29 bytes per row; `tunnel` costs 24 (null) or 86 (object) per terminal, at most 4000 terminals a page (344 KB).

## Test values

Command: `read-diagram-graph` with `--offset <row> --limit 1` (same options as existing tests). "row" is the `node` ordinal. All paths under `actor-framework/`; all values agree with pylabview.

**T1** `Providers/MessageRescripter/Support/Derive Target Method Name.vi`, sha256 `eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f`

- row 22 (u2177, offset 12093, frames `[4693, 4699]`, `default_frame` null): `ranges` `[[0,0,0,0,0],[1,1,1,0,0]]`, counts 2 and 0. Confirms review #1503.
- DCO 93: row 21 slot 1 (term 92) and row 29 slot 2 (term 95): `tunnel` `{"type":1,"conditional":false}`; types Array /59 and Refnum /21.
- DCO 1236: row 11 slot 1 (term 1235) and row 18 slot 2 (term 1238): same `tunnel`; Array /47 and Refnum /46.

**T2** `Providers/MessageMakerProvider/_Message Maker/_templates/Concrete Message Template/Do.vi`, sha256 `6a2a5d25c7d64ca46e7c1ef4a89c15d80acc204011533ed0bba518f75c72d078`: row 6 (u269), `default_frame` -1, `ranges` `[[i,i,i,0,0]]` for i = 0..5, `strings` texts `a b c d e f`.

**T3** `Core/ActorFramework/tracing/Support/Actor Registry.vi`, sha256 `d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0`: row 72 (u171), `default_frame` -1, `ranges` `[[0,-2147483648,-1,3,1],[1,0,2147483647,1,3]]`.

**T4** `Core/Install Support/Post-Uninstall Custom Action.vi`, sha256 `660ae43d94b284431d3b1f2f09de8d25b9ad884e2402b362dcd841a845c7cc0f`: row 11 (u1234, error cluster), `default_frame` -1, `ranges` `[[0,-2147483648,-2147483648,3,1],[1,-2147483648,2147483647,3,3]]`.

**T5** `Providers/ActorMessageMaker/Support/Is Actor.vi`, sha256 `e5059ba384bbc36d8a65143d3325ab09e72dd3767d64f8aa6199c5b28cd2d2a4`: DCO 787, row 8 slot 5 (term 793) and row 16 slot 7 (term 789): `{"type":1,"conditional":true}`.

**T6** `Providers/MessageMakerProvider/_Message Maker/_support/Get Sibling Classes of Actor.vi`, sha256 `93e68d8b8ec9ae966747e47e26409afbafccb54dfbbc47aaae1706e4d693ba63`: DCO 542, row 5 slot 4 (term 545) and row 15 slot 5 (term 544): `{"type":2,"conditional":false}`.

**Synthetic entries** (children to place in an `SL__select` node or an `SL__lpTun` DCO; built with `tests/heap_support.py`, names checked with `heapread.walk`):

| Case | Hex | Expected |
|---|---|---|
| 64-bit range, 5-byte values | `0257101901fe03a2c41f05012a05f200c42005012a05f20024210024220024230108190a57` | `ranges` `[[1,5000000000,5000000000,0,0]]` |
| 9-byte start, other fields missing | `0256101901fe03a2c41f0901020304050607080924230008190a56` | `[[0,null,null,null,null]]` |
| non-ASCII and empty string | `02584419c3a904190a58` | texts: `text_hex` `c3a9`, 2 bytes; `text` `""`, 0 bytes |
| type 3, conditional stored false | `267e030681` | `{"type":3,"conditional":false}` |
| conditional true, no type | `e681` | `{"type":null,"conditional":true}` |

Caps: 65 range elements give `range_count` 65, 64 listed, truncated; rows past 512 listed values move to the next page.

## Design facts

All in `src/lvagent/heapgraph.py` unless named.

- `_LISTS` :67 (add the three `OF__Select...` arrays), `_WANTED` :68-72 (add `OF__start`, `OF__end`, `OF__startRangeType`, `OF__endRangeType`, `OF__diagramIdx`, `OF__TunnelType`, `OF__IsConditional` and the arrays). Names are already in `heapnames.py`.
- `_collect` :97-189: the leaf shortcut :129-138 keeps only uids, so string leaves need their body kept there; `parent.items` branches :154-162 need the range objects appended. `_Entry` :75-86 keeps no size code; the loop unpacks it as `_size` :105.
- Reuse: `_int` :206 (`widest=8`), `_bytes_keys` :227 and `_label_keys` :238 (hex rule; `_label_keys` has the 128 cut), `_item_names` :275 (count/list/truncated shape), `_body` :218.
- `_row` :342-365 (`case_values`); `graph` :368, page budget :414-429, terminal dict :453-455, `nodes` metadata :510-517; `LIMITS` :34, `RULE` :44.
- Constants: `TERMINAL_LIMIT` 64, `TEXT_LIMIT` 256, `LABEL_LIMIT` 128, `FRAME_LIMIT` 64, `PAGE_TERMINAL_LIMIT` 4000, `PAGE_ITEM_NAME_LIMIT` 512; `heapread` `MAX_HEAP` 16 MiB, `MAX_ENTRIES` 2000000, `DEFAULT_LIMIT` 200, `MAX_LIMIT` 1000; file bound 16 MiB.
- Refusals in force, unchanged: `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`, `rsrc-*`, `heap-*`.
- Fixture builders: `tests/heap_support.py` `entry` :133, `leaf` :230, `node` :239, `forest` :246; `tests/test_read_diagram_graph_cli.py` `obj` :47, `lst` :51, `ref` :55, `s8` :59, `term` :67, `signal` :71, `top` :75, `built` :102, `worst_heap` :126.

Unverified (no LabVIEW ran): what LabVIEW displays or executes for any value; range types 1 and 3; the default of Boolean and error selectors with no stored field; `TunnelType` names; 64-bit ranges; stop polarity.

## Files

- `src/lvagent/heapgraph.py` (only module).
- New `tests/test_read_diagram_graph_modes.py`.
- `docs/product/cli.md`: new section "Reading slice 29: case values and tunnel modes" after "Reading slice 28: terminal labels" (:918). `docs/product/reading-guide.md` :19 names the command.
