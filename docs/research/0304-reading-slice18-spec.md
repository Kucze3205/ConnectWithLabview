# Reading slice 18: types and readings of constants (spec, part 2, task #1359)

Repository `6bb7a1ac`. Input: `docs/research/0304-reading-slice18-measurements.md` (cited as M§Section; 10,812 B, written by #1358; not edited here) and the slice 17 rules in force (`docs/research/0301-reading-slice17-spec.md`, `docs/product/cli.md:694`). Source read only at the lines M§Design facts names. Readiness (M§Sources): pylabview `status: ready`, commit `5f20e23d`. No LabVIEW was run. Product commands import no pylabview (`docs/product/cli.md:321`).

## Scope

`read-heap-values --types` gives each `OF__ConstValue` row the type of the constant and, for a fixed-width scalar code, a typed reading of its body. Everything else is unchanged.

- Choice (M§Choice): the typing is the default option. The type is trivial and sound: 1,197 of 1,197 ConstValue rows have exactly one typeDesc child in the same parent, before the ConstValue, and every one resolves (M§Coverage). Typed readings: 430 rows, 0 width mismatches, 0 disagreements with pylabview's `parseRSRCContentDirect` on the 191 rows it can read (M§Second method). Payload decoding of cluster, array and named descriptors (slice 17 candidate b) is not needed: the 767 other rows stay raw by code (M§Coverage).
- Rule borrowed, not upstream: pylabview decodes no ConstValue (M§Sources, last bullet); its `findAndStoreTD` (typeDesc child of the parent) and `parseRSRCContentDirect` (read of the type width) are applied to a tag it does not claim. This is a parser rule checked against bytes.
- Parent of every ConstValue row: `OF__dco`, class `SL__bDConstDCO`, children in order `OF__typeDesc`, `OF__dsw`, `OF__ddo`, `OF__ConstValue`; 1,197 of 1,197, all in `BDHb`, 265 files (M§Layout). The command does not require the parent to be a `dco`: the parent is the last entry of `enclosing`.
- No new flag, command, field of the envelope or refusal. Without `--types` the output is byte-identical to slice 17 (and slices 12-15).

## Interface

Command and flag as in slice 17 (`cli.py:504` unchanged): `PYTHONPATH=src python3 -B -m lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--tag NAME] [--offset N] [--limit N] --types`.

### Row field type for ConstValue rows

The row keys and their order are slice 17's (`ref ... enclosing`, then `type`). For a row with `kind` `const` (`OF__ConstValue`, tag 589), whatever its `state` (`decoded` at length 1, 2, 4, 8, else `raw`; the slice 12 `state`, `reason`, `value` are unchanged):

1. **Typing.** `typeid` = the body of the first `OF__typeDesc` row (tag 283) among the children of the ConstValue's parent that precedes the ConstValue in the heap (`findChild` :1693-1701 takes the first child with the tag; M§Sources). It is read as slice 17 reads a `typeid` row (1..8 bytes, big-endian signed). A typeDesc that is a descendant of a sibling (for example nested in `ddo`) is not a child and is not used (M§Layout).
2. `type` is `null` when the parent has no such row, when it comes after the ConstValue, or when the first one is `raw` (body longer than 8 bytes). Corpus: 0 (M§Coverage). M§Slice choice says "no earlier decoded typeDesc"; this spec takes the first child, then null if it is raw; the two rules differ on no corpus row (every parent has exactly one typeDesc, M§Layout).
3. Otherwise `type` is the slice 17 object (`requested, resolved, unresolved_reason, top_index, flat_index, type_code, type_label, size, flags`; same keys, order and join through `typelist.resolve_typeid` and `TypeList.row`; failures `typeid-out-of-range` / `top-index-out-of-range` are field values), followed by two keys at its end: `reading` and `reading_reason`.

Rows that are not `OF__ConstValue` (typeDesc rows included) are unchanged: typeDesc rows get the slice 17 nine-key object, every other row `null`. A ConstValue row whose `type` is `null` has no `reading`.

### Object reading

`reading` is `null` or an object `{"form", "width", "body_width", "value"}`; `reading_reason` is `null` when `reading` is an object, else one of five strings (field values, not refusals). Form table from `type_code` (M§Slice choice; M§Coverage lists the corpus codes):

| type_code | form | width | value |
|---|---|---:|---|
| 0x01, 0x02, 0x03, 0x04 | `int8`, `int16`, `int32`, `int64` | 1, 2, 4, 8 | big-endian signed |
| 0x05, 0x06, 0x07, 0x08 | `uint8`, `uint16`, `uint32`, `uint64` | 1, 2, 4, 8 | big-endian unsigned |
| 0x09, 0x0A | `float32`, `float64` | 4, 8 | IEEE 754 big-endian |
| 0x15, 0x16, 0x17 | `uint8`, `uint16`, `uint32` | 1, 2, 4 | big-endian unsigned |
| 0x21 | `boolean` | 1 | JSON `false` for byte 0, `true` for byte 1 |

Body rule (M§Coverage, observed: 309 bodies of the type width, 121 of width + 1 all zero, 0 others): the body length `n` is `width`, then `value` is read from the body; or `n` is `width + 1` and every byte is zero, then `value` is 0 (`0.0`, `false`). `body_width` is `n`. A longer zero body is the zero form only; it does not claim that the extra byte means anything. Reason, first that applies in this order:

1. `type-unresolved`: the join failed (`resolved` false).
2. `type-not-scalar`: the code is not in the table (the 767 rows of M§Coverage: 0x30, 0x70, 0xF1, 0x32, 0x40, 0x50, 0x53).
3. `width-mismatch`: `n` is neither `width` nor `width + 1` with all bytes zero.
4. `boolean-range`: a Boolean byte above 1 at body width `width`.
5. `float-nonfinite`: a float value that is NaN or infinite.

A reading is independent of `state`: a 3-byte Int16 body is a `raw` row (slice 12 reason `length`) with a reading; M§Coverage counts 404 `decoded` and 26 `raw` rows among the 430 readings.

### Paging, `types` and `limits`

- **Paging.** The command remembers the first typeDesc body of each open entry while it walks (one slot per stack entry, O(depth)), before the `--tag` filter and before the page window; so `--tag OF__ConstValue`, `--offset` and `--limit` give the same `type` and `reading` as the full read, and the join runs only for the rows of the page (M§Slice choice, paging).
- **Object `heap_values.types`**: keys and order unchanged. `notes` item 2 (`heapvalues.py:42`, `type is null for rows that are not decoded typeid rows`, false for constants) is replaced by `type is null for rows that are neither decoded typeid rows nor OF__ConstValue rows`, and `notes` gains two strings at the end: `type of an OF__ConstValue row is the first OF__typeDesc child of its parent` and `reading is null unless the type code is a fixed-width scalar and the body matches its width` (M§Slice choice).
- **`limits`** with the flag is `LIMITS + " " + TYPES_LIMITS + " " + CONST_LIMITS`, where `CONST_LIMITS` is: `Exception to the sentences above on the type of a constant and on the node a row types: the type of an OF__ConstValue row is its parent's first OF__typeDesc child, by the parser's rule. A reading is the parser's rule at the width of that type code, checked against the file. No LabVIEW meaning of the value, of the constant or of the type is claimed.` Without the flag, and for usage errors, `limits` is unchanged.

### Order of work

1. `collect(h, tag, offset, limit, types=False)`: with `types`, entries of the stack become mutable lists with a seventh slot (unset, or the first typeDesc typeid or `None`); the slot is set at the first `OF__typeDesc` body row of the parent, before the `wanted` filter; a `const` page row gets internal keys `_td` (the slot value, or unset) and `_body` (the body bytes when `len(body) <= 9`, else `None`). Without `types` nothing is added and no slot is read.
2. `attach_types(raw, blocks, rows)`: for a `const` row build `type` from `_td` through the same `resolve_typeid`/`memo` path as typeDesc rows, then `reading` / `reading_reason` by the table; pop `_td` and `_body` from every row. Row key order after the pop is slice 17's.
3. `values(...)` passes `types` to `collect`; `new_values_result` appends `CONST_LIMITS`; `TYPES_NOTES` gains the two notes.
4. `cli.md`, tests (below).

## Refusals

None new (M§Design facts). With the flag the reasons in force are `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large` and `type-list-malformed`, with slice 17's order (a heap refusal wins over a VCTP/DTHP refusal) and exit codes. `typeid-out-of-range`, `top-index-out-of-range` and the five `reading_reason` values are field values in a successful result. `--limit 0` and a value for `--types` stay usage errors (slice 17 `test_u5`).

## Cost bound

Extra work: O(1) per typeDesc row and per stack push; stack memory O(depth); `_body` is kept only for page ConstValue rows and only up to 9 bytes (a reading needs at most width + 1 = 9; bodies reach 3,228 bytes, M§Coverage), so page memory grows by at most 9 B per row. Output: `type` at most about 150 B and `reading` at most about 100 B per ConstValue row, a corpus-scale estimate (the review measured 268 B for a realistic resolved uint64 row and 321-326 B for extreme ints, #1360; E4 bounds the growth): a page of 1,000 ConstValue rows adds at most 250 KB compact; the corpus maximum is 51 ConstValue rows in one file (M§Coverage), at most 12.8 KB. No new decompression or block read: the VCTP and DTHP parse of slice 17 runs once per call. Not measured: wall time of the new branch; no run was timed (a test bounds the compact growth, see E4).

## Tests

Spec facts for the values: fixture `constant-2-separate.vi` (sha256 `e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7`): `BDHb` parent `dco` index 34, typeDesc offset 210 (typeid 3, flat 4, code 0x03 `NumInt32`), ConstValue index 106, offset 544, body `00000002` (M§Layout table); typeDesc join `top_index 5, flat_index 4, size 5, flags 0` from the slice 17 table (`tests/test_read_heap_types_cli.py:44`). Expected values come from M§Layout, M§Coverage, M§Second method or a test-side `struct` read of bytes the test builds, never from the command's output. Two new files:

**`tests/test_read_heap_constants_cli.py` [fix] (never skip; built files use `heap_support` `node`, `leaf`, `forest`, `with_heap`, `rebuild` and five small VCTP/DTHP builders copied into the file: descriptor, `vctp_data`, `u2p2`, VCTP block, DTHP, after `tests/test_read_type_list_cases.py:95-115`).**

- **C1** without the flag the output of the fixture (both heaps, every tag) equals the output with `--types` after removing `type`, `types` and the added `limits` tail; ConstValue `value` unchanged.
- **C2** fixture ConstValue row (BDHb, index 106, offset 544): `enclosing[-1]` is `OF__dco`, `SL__bDConstDCO`, index 34; `type` keys are the nine slice 17 keys then `reading`, `reading_reason`; values `3, True, None, 5, 4, 3, "NumInt32", 5, 0`, `reading == {"form": "int32", "width": 4, "body_width": 4, "value": 2}` (struct read of `00000002`), `reading_reason None`; its slice 12 `value` is `{"be_signed": 2, "be_unsigned": 2}`; `FPHb` has 0 ConstValue rows.
- **C3** built forms: one built heap per code 0x01..0x0A, 0x15, 0x16, 0x17, 0x21 (this covers the five codes with no corpus row: 0x01, 0x04, 0x06, 0x08, 0x09), each with a body of `width` and one of `width + 1` zero bytes; expected `form`, `width`, `body_width`, `value` from `struct` (signed and unsigned extremes, `2.0` Float64 `4000000000000000`, Float32 `40000000`, Boolean `01` / `0000`).
- **C4** each `reading_reason` and its order: 0x30 body -> `type-not-scalar` (also a zero body of 9 bytes); Int32 body of 3 and of 5 non-zero bytes, and of 5 bytes with a non-zero byte -> `width-mismatch`; Boolean `02` -> `boolean-range`; Float64 `7FF8000000000000` and `7FF0000000000000`, Float32 `7FC00000` -> `float-nonfinite`; typeid 0 and 5 against the fixture join -> `type-unresolved` with `resolved` false and the slice 17 unresolved values; a 3-byte Int16 body is a `raw` row with `reading.value` 0.
- **C5** parent rule: no typeDesc, typeDesc after the ConstValue, first typeDesc of 9 bytes -> `type` null; two typeDesc children -> the first is used; a typeDesc nested in a sibling `ddo` -> not used; the same parent shape under a non-`dco` tag still types.
- **C6** paging: on the fixture and a built heap with 7 ConstValue rows, `--tag OF__ConstValue` pages of 1 and 3, and `--offset`/`--limit` windows of the full read, equal the corresponding rows of the full read (`type` and `reading`, `ref` aside); the `types` object is equal on every page.
- **C7** limits and notes: with the flag `limits` starts with `hs.VALUES_LIMITS + " "`, ends with the literal `CONST_LIMITS` above (it begins `Exception to the sentences above`), and `types.notes` equals the four slice 17 notes, the second one replaced as in `## Interface`, plus the two literals; without the flag and for a usage error `limits == hs.VALUES_LIMITS`; a refused file with the flag has the full limits tail (as `test_u7`).
- **C8** `cli.md`: the heading `## Reading slice 18: types and readings of constants` occurs once and is the last `## ` heading; its section contains `--types`, `OF__ConstValue`, `reading`, `reading_reason`, `type-not-scalar`, `width-mismatch`, `boolean-range`, `float-nonfinite`, `type-unresolved`, `No LabVIEW`.
- **C9** pins: sha256 and sizes of this spec and of `docs/research/0304-reading-slice18-measurements.md`, taken from the files at implementation time.
- **C10** no pylabview: as slice 17 `CHILD` (:306-327), on the fixture with `--types` and the ConstValue row read.
- **C11** the full suite once without `LABVIEW_ENVIRONMENT` (the only such test): as slice 17 `test_u11`, a child `python3 -I -B -m unittest discover -s tests` with `LABVIEW_ENVIRONMENT` and `PYTHON*` removed and `LVAGENT_SUITE_CHILD=1` (the method returns at once in the child). Counts rule, starting from the measured baseline without the environment, `Ran 866`, `OK (skipped=73)` (digest; slice 17 `Ran 903` with it): `skipped = 73 + S` and `Ran = 866 - 1 + F`, where `S` is the number of classes with `setUpClass` in `test_read_heap_constants_cases.py` and `F` the number of `test_` methods of the classes of `test_read_heap_constants_cli.py` (this file has no `setUpClass`; `F` includes C11 itself), both counted from the syntax trees (the `-1` is the removed slice 17 `test_u11`, see `## Files`). The test asserts the last line `OK (skipped={73 + S})` and `Ran == 865 + F`. With the environment, `Ran = 902 + F + E` (E the [env] test methods) and no skips beyond those the corpus lacks; this is reported, not pinned.

**`tests/test_read_heap_constants_cases.py` [env]: each class has `setUpClass` calling `require_environment()` (`skipTest` as a whole without `LABVIEW_ENVIRONMENT`), as `tests/test_read_heap_types_cases.py:101-106`. Two classes: `ActorCore`, `Corpus`; so `S = 2`.**

- **E1** (`Corpus`) corpus counts from M§Coverage and M§Layout over the 442 files, both heaps, through pages of 1,000: 1,197 ConstValue rows in 265 files, maximum 51 per file, all `BDHb`, all with a `type` that resolves, 0 with `type` null; per-code counts 0x02 4, 0x03 88, 0x05 1, 0x07 14, 0x0A 20, 0x15 28, 0x16 13, 0x17 23, 0x21 239; 430 readings of which 309 of the type width and 121 of width + 1 (all zero bytes), 0 `width-mismatch`; `type-not-scalar` 767 = 0x30 376, 0x70 128, 0xF1 107, 0x32 90, 0x40 37, 0x50 23, 0x53 6; against slice 12: 404 decoded, 26 raw among the readings.
- **E2** (`Corpus`) second method, in a subprocess as `test_read_heap_types_cases.py:43-74` (`python3 -I`, `PIL` mocked): per file the multiset of `(type_code, body bytes)` of ConstValue rows equals pylabview's (`vi.getHeapTD(child.value).fullType()`, ConstValue `content`) for all 265 files; where `HeapNodeTDDataFill.parseRSRCContentDirect(BytesIO(content), fullType)` reads a value (191 rows: Int16 4, Int32 88, UInt8 1, UInt32 14, Float64 20, UnitUInt8 28, UnitUInt16 13, UnitUInt32 23), `reading.value` equals it, 0 disagreements; the 239 Booleans are checked with `struct` over the body bytes (test-side).
- **E3** (`ActorCore`, `actor-framework/Core/ActorFramework/Actor/Actor Core.vi`, sha256 prefix `135d50e68f002aea`) `BDHb`: ConstValue index 403, offset 2524, body `0000`, parent `dco` index 349, typeDesc 2270 typeid 34 flat 23 code 0x21 -> Boolean, `reading` `{"form": "boolean", "width": 1, "body_width": 2, "value": false}`; ConstValue index 886, offset 5030, body `00000002`, typeDesc 4574 typeid 68, `NumInt32`, value 2 (M§Layout).
- **E4** (`Corpus`) the compact JSON of the page of the file with 51 ConstValue rows grows by at most `51 * 250` bytes against the same rows with `"type": null`.
- **E5** (`Corpus`) paging on that file: pages of 7 with `--tag OF__ConstValue` equal the full read's ConstValue rows.

## Files

Closed list; any other change is outside this slice. Unchanged: `cli.py` (flag exists at :504), `typelist.py`, `heapread.py`, `heapnames.py`, `tests/heap_support.py`, `benchmark/protocol.md`, every existing command, field, refusal and exit code not named here.

1. `src/lvagent/heapvalues.py`: `CONST_LIMITS` (new, after `TYPES_LIMITS` :35-39); `TYPES_NOTES` :40-45 (item 2 :42 replaced as in `## Interface`; two strings added); `new_values_result` :66-70; `collect` :94-170 (signature, stack entries :104/:124/:115, first-typeDesc slot before :142, internal keys at :151-156); `attach_types` :173-209 (const rows; pop internal keys); `values` :212-238 (pass `types` at :218). The reading table and form names live in this module.
2. `docs/product/cli.md`: new last section `## Reading slice 18: types and readings of constants` (spec and measurements sha256, the row fields, the form table, the five reasons, the paging rule, the limits text, Not verified); and three edits in the slice 17 section: :710 (`Not verified`: the clause `OF__ConstValue rows get no type` is removed or says `see slice 18`), :700 (the sentence `Every other row, and every raw typeid row, has "type": null` gains `except OF__ConstValue rows, see slice 18`) and :702 (`does not pair an OF__ConstValue row ...` becomes `pairs ... only under slice 18`).
3. `tests/test_read_heap_types_cli.py`, changed existing tests:
   - `NOTES` :34-40 and `test_u2` :150 (`types["notes"] == NOTES`): `NOTES` item 2 (:37) becomes the replacement text of `## Interface` and `NOTES` gains the two strings.
   - `test_u3_other_rows_are_null` :160-181: the `OF__ConstValue` loop value of :162 now yields rows of `kind` `const` with a dict `type` (the fixture has one, BDHb index 106); :167-170 become: `typeid` and `const` rows are dicts, other rows `None`; the `only`/`full` comparison :171-181 stays for `OF__typeDesc`. Rename to `test_u3_other_rows_are_null_except_constants`.
   - `test_u8_the_last_section_of_cli_md` :287-296 and `HEADING` :285: the last heading is slice 18, so :291 compares `headings[-2]` with `HEADING` and :292 cuts the section at the next `\n## `.
   - `test_u11_the_suite_without_the_environment` :340-356 and helper `_count_tests` :330-337: deleted (its `skipped=71 + s` and `846 + f` counts cannot hold with new files; its duty moves to C11); imports left unused (`ast`, `os`, `re`, `subprocess` as the file's remaining tests require) are removed. This is the `-1` in C11.
   - Checked unchanged: `test_u1` :98-121 (the typed output minus `type`, `types` equals plain), `test_u2` :124-158 (typeDesc rows only), `test_u4` :185 (pages equal the whole), `test_u6` :229-263 (typeDesc-only heaps), `test_u7` :267-281 (`startswith` and first-occurrence positions are unaffected by an appended sentence; the `limits` of usage and no-flag results stay `VALUES_LIMITS`), `test_u9` :300-303 and `test_u10` :324 (slice 17 pins and pylabview check).
4. `tests/test_read_heap_types_cases.py`: unchanged (`read_heap` defaults to `tag="OF__typeDesc"` :77, so E1-E5 of slice 17 see typeDesc rows only; no `NOTES` or limits copy: grep of `NOTES|limits` finds none). `tests/test_read_heap_types_refusals.py`: unchanged (:71, :77 test `startswith` and the no-flag text). Slice 12-15 tests: unchanged (no flag, no ConstValue `type`).
5. New: `tests/test_read_heap_constants_cli.py` ([fix], C1-C11) and `tests/test_read_heap_constants_cases.py` ([env], E1-E5).
6. This spec and `docs/research/0304-reading-slice18-measurements.md`, pinned by C9 (neither is edited after the pin).

## Gaps

- No LabVIEW run (`docs/perpetua/accepted-limits.md`). A type label is pylabview's `TD_FULL_TYPE` name, not LabVIEW's type name; a typed value is the parser's rule at the type width, not LabVIEW's meaning of the constant, of its value or of its type. The zero-form (width + 1, all zero) is an observation of 121 corpus rows, not a documented encoding; pylabview reads only the type width and has no Boolean reader or ConstValue decoder (M§Second method).
- pylabview `findAndStoreTD` (`LVheap.py:1969-1979`) takes the first typeDesc child even when it follows the constant, and typeid 0 when there is none; this spec gives `null` in both cases (`## Interface` 1-2). No effect on this corpus (every parent has exactly one typeDesc, preceding the constant).
- Agreement with pylabview covers 191 of the 430 readings (8 codes); the 239 Booleans and the five codes with no corpus row (0x01, 0x04, 0x06, 0x08, 0x09) rest on test-built bytes and `struct`.
- The corpus is 442 files (`actor-framework/`, `pylavi/`), all ConstValue rows in `BDHb`, all under a `dco`; other parents or an empty first typeDesc entry (no row, so not tracked) are untested on real files. `shrinkRepeatedBits` shortening is not seen (0 shorter bodies).
- A ConstValue's type is its parent's typeDesc, not that of a nested `ddo` (M§Layout, holds on 1,197 rows); the command names no semantics for `dsw`, `ddo` or the constant. Wall time of the new branch is not measured.
- The 767 rows of cluster, array, string, path, refnum, typedef and variant constants stay raw by code. Next candidate: (b) payload decoding of cluster, array and named descriptors (needed to read the 767 bodies by type; 0x30 String 376 rows is the largest group). Not slices: both heaps in one call, wire decoding (research task), G5 primitive names (needs a name source).
