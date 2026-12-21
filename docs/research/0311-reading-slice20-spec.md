# Reading slice 20 spec: TypeDef (0xF1) constants

Part 2 of the two-session spec (#1396, redo of #1391). Every count and rule cites `docs/research/0311-reading-slice20-measurements.md` (M) by section. Base: slice 19 (`docs/research/0308-reading-slice19-spec.md`, impl #1386, review #1387 CLEAR). No LabVIEW was run; no code is written here.

## Scope

`read-heap-values --types` gives each `OF__ConstValue` row whose type code is 0xF1 (TypeDef) the qualified name of the typedef and a `reading` of the body by the **inner** type's byte rule. 107 rows in 72 files, all BDHb (M `## Choice`, first paragraph). Outcome (M `## Coverage`, `## Slice choice`): 72 scalar rows read (uint16 66: 65 of pylabview's `UnitUInt16` 0x16 and 1 of `NumUInt16` 0x06; int32 6), 35 Cluster rows get a name and `reading` null with `type-not-scalar`; 0 rows with other reasons.

In: new key `type.typedef` (0xF1 rows only); inner-code reading through the unchanged `_reading`; new reason `typedef-layout`.

Out (next slices): Clusters (0x50: 35 rows here, 23 more elsewhere), Refnum 0x70 (128), Array 0x40 (37), LVVariant 0x53 (6) (`## Gaps`); decoding the typedef `flag` (M `## Layout`: 9 distinct values, not decoded); the nested descriptor payload (a label; not read); typedef of typedef (inner 0xF1, 0 rows: `type-not-scalar`); any change of `BODY_KEEP` (256, M `## Slice choice` BODY_KEEP).

## Interface

Command, arguments, envelope, paging and exit codes are those of slice 19: `PYTHONPATH=src python3 -B -m lvagent read-heap-values <file> --expect-sha256 <hex> --types [--offset N --limit N]`. Without `--types` the output is byte-identical to slice 19 (M `## Design facts`, last bullet). No new command, option or field except the following.

**Row `type` object.** The slice 17 nine keys, then `reading`, `reading_reason` stay. For a const row with `type_code` 0xF1 the object gains one key `typedef`, placed after the nine keys and before `reading`:

```
"typedef": null | {"flag": <u32>,
                   "name": [<text_item>, ...],
                   "inner_code": <int>,
                   "inner_label": <str|null>}
```

- `flag`: the u32 BE at payload offset 0, as an integer; not interpreted (M `## Layout` table row 0).
- `name`: one `_text_item(raw)` per qualified-name part, in stored order: `{"length", "text"}`, or `text` null plus `hex` when a byte is above 0x7F (`heapvalues.py:205`). Corpus: 1-3 parts, ASCII 107/107 (M `## Coverage`).
- `inner_code`: the code byte of the nested descriptor; `inner_label`: `typenames.label(inner_code)`, null when unknown.
- Key `typedef` is absent on every other row (kind `typeid`, `type` null, other codes): those rows are byte-identical to slice 19. For a 0xF1 row it is present, `null` exactly when `reading_reason` is `typedef-layout`.

**Reading.** `reading` is `_reading(inner_code, body)` (`heapvalues.py:249`) unchanged: `{form, width, body_width, value}` of the inner rule, no new `form` value, no key about the typedef inside it. Inner 0x30/0x32 go through the same call (synthetic test only; 0 corpus rows, M `## Coverage`). Inner code without a form (0x50 and every other), and inner 0xF1: `type-not-scalar`, also for bodies above 256 B (the `_FORMS.get` test precedes the body check, M `## Slice choice` Reading). `reading_reason` values: the seven of slice 19 plus `typedef-layout` (field values, not refusals; M `## Design facts`).

**`typedef-layout`** is set, with `typedef` null, `reading` null, when the descriptor payload does not fit the layout of M `## Layout`: payload shorter than 12 B; part count above 16 or total name bytes above 1024 (corpus max 3 parts, 70 B, M `## Choice`/`## Coverage`); a part runs past the payload; the nested u2p2 size or its 2 header bytes run past the payload; `S - 4` differs from the bytes left (M `## Layout`: the size rule, 107/107). No part length of 0 is refused (corpus has none; a zero part gives `{"length": 0, "text": ""}`).

**Where the payload comes from.** The slice 17 `parsed` object already holds the VCTP bytes: the payload of flat row `row["flat_index"]` is `parsed.data[parsed.offsets[flat] + header : parsed.offsets[flat] + size]`, where `header` is the u2p2 field size plus 2 (flags byte, code byte) and `size` is `found["size"]` (4 + payload length for 107/107, 2-byte size field, flags 0, M `## Layout`). `_typedef(payload)` returns `(typedef or None, inner_code, reason)`; it parses with plain `int.from_bytes` and `typelist._u2p2` (`typelist.py:76`), and does **not** call `parse_vctp` or `TypeList.row`, whose size check fails on the nested descriptor (its size is 4 above the bytes left, M `## Choice`). No pylabview import (`docs/product/cli.md:321`).

**Text.** `CONST_LIMITS` (`heapvalues.py:42`) gets one sentence: the typedef name is a qualified name as stored in the descriptor, not LabVIEW's meaning of it; the reading is the inner type's byte rule; the typedef flag and the nested descriptor payload are not decoded. `TYPES_LIMITS` is unchanged (its sentence "Descriptor flags and payloads are not decoded" stays true for every row but 0xF1, and `limits` = `LIMITS + ' ' + TYPES_LIMITS + ' ' + CONST_LIMITS` ends with the exception). The last `TYPES_NOTES` item (`heapvalues.py:57`, "reading is null unless ... a Path ...") is replaced in place, same list length, to also name the TypeDef inner rule and `typedef-layout`; no item is added.

## Refusals

Unchanged: every refusal and exit code of slices 12-19 (`type-list-malformed`, wrong sha, etc.). Slice 20 adds **no refusal**: a 0xF1 descriptor that does not fit is a `typedef-layout` field value, as `layout-mismatch` is in slice 19. A malformed VCTP/DTHP still refuses the whole command exactly as before (`attach_types` :285-289). Corpus: 0 descriptors that do not fit, 0 parse errors (M `## Layout`, last paragraph).

## Cost bound

- **Caps.** Part count <= 16 and total name bytes (sum of part lengths) <= 1024, else `typedef-layout`. A part is at most 255 B (u8 length). So `type.typedef.name` holds at most 16 items and 1024 bytes of source text; its returned text is at most 1024 characters, or 2048 hex characters when non-ASCII; control bytes 0x00-0x1F count as ASCII (`heapvalues.py:207`) and JSON writes each as a 6-character `\u00XX`, so up to 6144 characters.
- **Returned text per row**: the name (<= 1024 B source) plus `flag`, `inner_code`, `inner_label`; the body is read only to `BODY_KEEP` 256 B as before; a scalar `value` is a number. Added JSON per 0xF1 row: about 100 B at the corpus (max 70 B name text); at the cap (16 parts, 1024 B) the typedef object is 6,608-6,616 B compact for a control-byte name (6,674 B is the default-separator size; #1397 `cap.out`); as printed, `cli.py:576` uses `indent=2` and the typedef object as printed at the row's nesting is 7,915 B (control bytes), 4,315 B (hex form) or 2,795 B (ASCII) (#1397 `cap.out`, #1401 `cap_check.out`), so at most about 8 KB per row as printed.
- **Memory/time.** No extra allocation: the payload is a slice of `parsed.data` of at most the descriptor size; no extra file read, no second decompression; one parse per row, memoised per flat index (the existing `memo` of `attach_types`: 88 distinct (file, flat) descriptors for 107 rows, M `## Coverage`). Work per row is O(parts) <= 16 steps.
- **Output bound.** Page size and `--limit` of slice 12 are unchanged, so the response is at most `limit` rows x (slice 19 row + the typedef object above). Without `--types` the output is the slice 12 bytes.
- **Test measurement of the cap**: test T9 builds a descriptor at the cap and checks the output size under the stated bound.

## Tests

[fix] tests never skip; [env] tests skip as a whole without `LABVIEW_ENVIRONMENT` (`setUpClass` raises `unittest.SkipTest` for the class, as the slice 18/19 cases files do). Expected values come from M or from a test-side second method (the test parses the descriptor bytes itself, in the test file, with its own byte walk), never from the command's output.

**New `tests/test_read_heap_typedef_cases.py` [env]** (`setUpClass` skips the class without the environment):
- T1 `test_t1_corpus_counts`: over the 72 files with a 0xF1 const row, the 107 rows: 72 `reading` not null, 35 null with `type-not-scalar`, 0 `typedef-layout`; every 0xF1 row has `typedef` not null (M `## Coverage`, `## Slice choice` counts).
- T2 `test_t2_inner_codes`: inner code multiset 0x16 x65 (41 at width 2 + 24 zero form), 0x03 x6, 0x06 x1, 0x50 x35 (M `## Coverage`); forms uint16 x66 and int32 x6.
- T3 `test_t3_names`: name shapes `.ctl` x70, `.lvlib/.ctl` x34, `.lvlib/.lvclass/.ctl` x3; all ASCII; max part 47 B, max sum 70 B; the example of M `## Layout` (`actor-framework/Core/AFDebug/Register Actor Msg/Send Register Actor.vi`, row index 571: names `Actor Framework.lvlib`, `Message Enqueuer.lvclass`, `Message Priority.ctl`, flag 0, inner 0x16, body `0002` -> uint16 2).
- T4 `test_t4_second_method`: for each of the 107 rows, a test-side walk of the descriptor bytes (own u32/u8 reads from the VCTP bytes, no product import of `_typedef`) gives names and inner code equal to the command's `typedef`; for the 72 scalar rows the value equals `int.from_bytes(body[:width], 'big', signed=...)` of the body. This is the method of M `## Second method` (107/107 agree); pylabview itself is not imported.
- T5 is dropped: the corpus totals it would check are asserted by `constants_cases.py:215-219` and `strings_cases.py:96-106` after their edit (`## Files`), so a third corpus pass adds nothing (review #1397 finding 7). The numbers T6-T15 keep their names.

**New `tests/test_read_heap_typedef_cli.py` [fix]** (synthetic VCTP/DTHP/heap built by the shared test base; never skips):
- T6 `test_t6_scalar_through_typedef`: 0xF1 descriptor with name `A.lvlib`, `B.ctl`, inner 0x16 and body `0002` -> `typedef.name` two items, `inner_code` 22, `reading` uint16 value 2; zero form (3 B zero) -> value 0; wrong body width -> `width-mismatch`.
- T7 `test_t7_inner_string_path`: inner 0x30 body `00000002 4142` -> string `{length 2, text "AB"}`; inner 0x32 path; body above 256 B with inner 0x30 -> `body-too-long`; with inner 0x50 -> `type-not-scalar`.
- T8 `test_t8_typedef_layout`: each variant gives `typedef-layout` with `typedef` null and the command still exits 0: one-byte payload; part count 17; name bytes 1025; a part length past the end; `S - 4 != bytes left`; nested header past the end. The edge cases at the cap (16 parts, exactly 1024 B) read normally.
- T9 `test_t9_cost_at_the_cap`: the 16-part, 1024-byte name returns `name` of 16 items; it is built once with ASCII bytes and once with control byte 0x01 in every position (each `\u0001`); the `typedef` object as printed (`json.dumps(..., indent=2)`, as `cli.py:576`) is below 8 KB in both (alone with `indent=2` it is about 7,040 B for the control-byte name and 1,920 B for ASCII) and, compact, below 7 KB.
- T10 `test_t10_non_ascii_part`: a part with byte 0xE9 -> that item has `text` null and `hex`.
- T11 `test_t11_other_rows_unchanged`: rows with other codes have no `typedef` key; without `--types` the bytes equal the slice 12 output of the same fixture.
- T12 `test_t12_notes_and_limits`: `notes` has the same length as in slice 19 with the replaced last item; `limits` ends with the new `CONST_LIMITS` sentence.
- T13 `test_t13_the_last_section_of_cli_md`: the last heading of `docs/product/cli.md` is `## Reading slice 20: typedef constants`, with `typedef`, `typedef-layout`, `inner_code` and the 16-part/1024-byte bound.
- T14 `test_t14_the_spec_and_the_measurements_are_the_pinned_files`: sha256 of this spec and of M equal the values written by the implementer (the pattern of `strings_cli.py:291` `Pins`).
- T15 `test_t15_the_command_imports_no_pylabview`: as `strings_cli.py:316`.
- T16 `test_t16_the_suite_without_the_environment` is **not new**: the one C11 test stays in `tests/test_read_heap_constants_cli.py:487-504` (`SuiteWithoutEnvironment`); it runs the whole suite once in a child `python3 -I -B -m unittest discover -s tests` without `LABVIEW_ENVIRONMENT` (guard `LVAGENT_SUITE_CHILD`). Its counts rule starts from slice 19's Ran 895, skipped 77 and adds only the new files: `s` (classes with `setUpClass`, the skipped count, `73 + s`) gains 1, because `typedef_cases` defines exactly one class, holding T1-T4, and it defines `setUpClass`; `f` (`test_` methods of the [fix] files, `865 + f`, the [env] tests are not run) gains 10 (T6-T15). Expected last lines: `Ran 905 tests`, `OK (skipped=78)`. The edit adds `_count(REPO / 'tests' / 'test_read_heap_typedef_cases.py', with_set_up_class=True)` to `s` and `_count(REPO / 'tests' / 'test_read_heap_typedef_cli.py')` to `f` at `constants_cli.py:498-501`.

Expected with `LABVIEW_ENVIRONMENT`: Ran 947 + 4 + 10 = 961, OK (slice 19: Ran 947).

## Files

Closed list. Nothing else changes; `benchmark/protocol.md`, `tests/` files not named here, every other `src/` file, and the measurements file are unchanged.

New:
- `tests/test_read_heap_typedef_cases.py` [env]
- `tests/test_read_heap_typedef_cli.py` [fix]

Changed:
- `src/lvagent/heapvalues.py`: `_typedef(payload)`; `attach_types` (:313-319) sets `row["type"]["typedef"]` for 0xF1 and calls `_reading(inner_code, body)`; `CONST_LIMITS` :42 (one sentence); `TYPES_NOTES` last item :57 (replaced in place); constants for the caps (16, 1024).
- `docs/product/cli.md`: new last section `## Reading slice 20: typedef constants` after the slice 19 section (:730).

Changed existing tests (all from M `## Slice choice`, "Tests that change"):
- `tests/test_read_heap_constants_cases.py`: `:34` `NOT_SCALAR` and `:213-214` count rows by type code, not by reading: the 0xF1 count 107 and the sum stay (no edit; named so the review does not look for one). `:215` `(896, 309, 121)` -> `(968, 357, 145)` (at width 309 + 48 = 41 + 1 uint16 and 6 int32; zero form 121 + 24); `:217` `type-not-scalar` 301 -> 229; `:218` `reasons[None]` 896 -> 968; `:219` `(states["decoded"], states["raw"])` = `(408, 488)` -> `(456, 512)` (the 72 new readings are 48 `decoded` and 24 `raw`, measured in #1397 `analyse_f1.out`; 968 in all). The loop at :189-208 needs no edit: it counts `reading` not null, then at width and zero form by `body_width`.
- `tests/test_read_heap_strings_cases.py`: `:24` `NOT_SCALAR` no edit (code counts); `:96` 896 -> 968; `:97` `sum(SCALAR_CODES.values()) + 376 + 90` gains `+ 72` (a named constant `TYPEDEF_READINGS = 72`); `:105` `type-not-scalar` 301 -> 229; `:106` states as above. `:101-103` (376 strings, 330/46) unaffected: 0 inner strings (M `## Coverage`). `:146-156` skip 0xF1 rows (`not in SCALAR_CODES`): unaffected.
- `tests/test_read_heap_strings_cli.py:189-192`: 0xF1 with `bytes(8)` and an empty payload (`base.desc(c)`, `strings_cli.py:85`) now gives `typedef-layout`, not `type-not-scalar`.
- `CONST_LIMITS` copies (the spec adds one sentence to `CONST_LIMITS`, so both copies and their checks change): `tests/test_read_heap_constants_cli.py:46-54` (checked by `endswith` at :188 and :414) and `tests/test_read_heap_strings_cli.py:28-36` (exact equality at :245-247, with `base.CONST_LIMITS` at :247); each copy gets the new sentence appended.
- NOTES copies and asserts: `tests/test_read_heap_types_cli.py:32-39` and `:150`; `tests/test_read_heap_constants_cli.py:37-44` and `:411`; `tests/test_read_heap_strings_cli.py:37` and `:243-244` (the last item is replaced; the length is the same).
- Heading position asserts (the new last section moves each by one): `tests/test_read_heap_constants_cli.py:434` `headings[-2]` -> `[-3]`; `tests/test_read_heap_strings_cli.py:283` `[-1]` -> `[-2]`; `tests/test_read_heap_types_cli.py:291` `[-3]` -> `[-4]`.
- `tests/test_read_heap_constants_cli.py:502-504` (the C11 counts `73 + s`, `865 + f`) take the two new files (`s` and `f` add the new files' counts).

Unaffected, because: `constants_cli.py:257-259,:403` use code 0x70; `tests/test_read_heap_types_cases.py:39` counts types, not readings (M `## Slice choice`).

## Gaps

- No LabVIEW run: every reading is a parser rule checked against bytes and against pylabview's data fill (M `## Second method`: 107/107 agree on names, inner code, body; 72/72 scalar values equal).
- A reading or name is not LabVIEW's meaning: the qualified name is the stored string, the `flag` (9 distinct values, M `## Layout`) is not decoded, a 0x16 value (pylabview's `UnitUInt16`, kind "Enum/Units", `LVdatatype.py:70,32`) and a 0x06 value (`NumUInt16`) are numbers; no LabVIEW meaning beyond those names is claimed.
- The second method has no value for 6 Cluster rows (pylabview `DataFillTypeDef` :1817 raises `NameError`); Clusters stay unread here.
- One gap in M for the implementer: M says 447 rsrc files and the tests' `cache_vi_files()` has 442; the 107/72 figures match slice 19 (`## Gaps` there), so the extra files hold no 0xF1 row, not checked here.
- File version: pylabview reads the typedef name as a u16 PStr before 8.0.0.4 (`LVdatatype.py:1847-1851`) and the nested size is not +4 before 8.0.0.1 (:929-934). Such files most likely end `typedef-layout`; unverified, the corpus has none.
- The corpus is the files above, all BDHb for 0xF1; BDHP rows with 0xF1 are 0 and untested; inner String/Path are tested only on synthetic bytes.
- Next candidate: slice 21, Cluster (0x50) bodies through the typedef (35 rows here; 8 above 256 B, up to 3,228 B, so `BODY_KEEP` and the cost bound need a decision), then Refnum 0x70 (128), Array 0x40 (37), LVVariant 0x53 (6).
