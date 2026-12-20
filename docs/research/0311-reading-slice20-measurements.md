# Reading slice 20 measurements: TypeDef 0xF1 constants

Repository `73e6d682` (src unchanged). Corpus: 447 rsrc files under `LABVIEW_ENVIRONMENT` (`actor-framework/`, `pylavi/`), heaps BDHb and BDHP; `OF__ConstValue` rows with `type.type_code` 0xF1: **107 rows in 72 files, all BDHb** (slice 19 `## Gaps`: 107/72, matched). No LabVIEW was run. A reading is a parser rule checked against bytes. Scripts and raw output: `.session/artifacts/` (`second_method.py`, `f1-rows.jsonl` one record per row with full body and descriptor payload, `f1-parsed.jsonl`, `m2.out`, `m3.out`, `m4.out`, `m5.out`, `second-method-raw.json`; first-method scripts `.session/m/m1.py`-`m5.py`). Bodies were read with `BODY_KEEP` patched in the script only.

## Sources

- pylabview readiness `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (`pylabview-readiness.json`).
- `LVdatatype.py` sha256 `78c809d038d803e4c883f7cf4c5546...` (full: `.session/artifacts/sources.txt`): `TDObjectTypeDef` :1829-1884 (flag1 u32 :1845, qualified name :1848, nested TD :1858), `parseRSRCDataHeader` :451-455 (u2p2 size, flags u8, type u8), `parseRSRCNestedTD` :913-940 (nested size "4 bytes larger than real thing", `obj_len-4` :929-931).
- `LVmisc.py` sha256 `738773b3356f0902bb83e94ba28f1d...`: `readQualifiedName` :534-544 (u32 count, then per part u8 length + bytes).
- `LVdatafill.py` sha256 `14428d9a92d0cd04b9028690aba2f1...`: `DataFillTypeDef` :1783-1820 (one client; the body is the inner type's data fill, nothing else), `newDataFillObjectWithTD` :2008-2022. Defect, not ours: :1817 raises `NameError` (`client` undefined) in the error path (see Second method).
- Product: `src/lvagent/heapvalues.py` sha256 `d3a31f2c61f1...`, `typelist.py` `9b4636322ae1...` (12 hex).

## Choice

Default scope kept. Qualified name goes in `type` as a new key `typedef`, only on 0xF1 const rows, not in `reading`: 35 Cluster rows have `reading` null yet carry a name, and typedef-impact questions ask "which typedef" for every row; `reading` stays `{form, width, body_width, value}` of the inner rule. The nested descriptor does **not** reuse `parse_vctp`/`TypeList.row` (their size check `pos + size > len(data)` fails: the nested size is 4 above the bytes left); it reuses only `_u2p2` (`typelist.py:76`) and `typenames.label`. The descriptor payload needs no new read: the slice 17 `parsed` list already holds it (`parsed.data`, `parsed.offsets[flat_index]`).

## Layout

Descriptor of the type (VCTP flat row, `row["flat_index"]`): `[u2p2 size][u8 flags][u8 code 0xF1][payload]`. All 107: size field 2 bytes, flags 0, `size == 4 + payload length`. Payload (offsets from payload start):

| offset | width | field | corpus |
|---|---|---|---|
| 0 | u32 BE | flag | 9 distinct values (0 x57, rest look like hashes; not decoded) |
| 4 | u32 BE | part count n | 1 x70, 2 x34, 3 x3 |
| 8 | n x (u8 len, bytes) | qualified name | all ASCII, parts 1..47 B, sum <= 70 B, no empty part |
| 8 + names | u2p2 | nested size S | `S == bytes left + 4` for 107/107 |
| +field | u8, u8 | nested flags (0x40 x107), nested code | codes below |
| rest | S - 4 - 4 bytes | nested payload (a label etc.; not read) | 14..147 B |

Example `actor-framework/Core/AFDebug/Register Actor Msg/Send Register Actor.vi`, BDHb row index 571: flat 18, descriptor at VCTP data offset 946, size 129 (`0081 00 f1`), payload 950..1074 (125 B): flag `00000000`, n = 3 (`Actor Framework.lvlib`, `Message Enqueuer.lvclass`, `Message Priority.ctl`, 68 B), nested at payload offset 76: `0035 40 16`, S = 53 = 49 + 4, nested code 0x16; body `0002`. `plen == names end + (S - 4)` for 107/107, so the nested descriptor runs to the payload end: **size rule: nested descriptor length = S - 4 = bytes left**. Descriptors that do not fit: 0 (parse errors 0). The product must still refuse by one reason when count/part lengths/nested header run past the payload, `S - 4 != bytes left`, or the payload is under 8 + 4 bytes.

## Coverage

| inner code | rows | body bytes | body fits the rule (form) | not fitting |
|---|---|---|---|---|
| 0x16 (enum, uint16) | 65 | 2..3 | 65 uint16: 41 at width 2, 24 zero form (3 B) | 0 |
| 0x03 | 6 | 4 | 6 int32 | 0 |
| 0x06 | 1 | 2 | 1 uint16 | 0 |
| 0x50 Cluster | 35 | 5..3228 (8 rows > 256 B) | 0 | 35 `type-not-scalar` (no form) |
| 0x30, 0x32, other | 0 | - | 0 | 0 |

Readings 72, `type-not-scalar` 35, other reasons 0. Qualified-name shapes (extension per part): `.ctl` x70; `.lvlib/.ctl` x34; `.lvlib/.lvclass/.ctl` x3; 24 distinct names; ASCII 107/107; max part 47 B, max sum 70 B. Descriptor payload 38..213 B; descriptor start offsets 946.. in the decompressed VCTP (per row in `f1-rows.jsonl`); nested at payload offset 18..80. 88 distinct (file, flat) descriptors for 107 rows.

## Second method

`second_method.py` (pylabview `VI`, `getHeapTD`, `TDObjectTypeDef.labels`, `clients[0].nested.otype`, `newDataFillObjectWithTD` + `initWithRSRC`) on the 107 rows of the 72 files, compared by (names, inner code, body) multiset per file: **107/107 agree, 0 mine-only, 0 theirs-only**. Scalar rows (72): `DataFillTypeDef.value[0].value` equals the product rule's value (`heapvalues._reading`) for 72/72 (uint16 enum: 2, 0 ...). Clusters: pylabview data fill ok 29, `RuntimeError`-path `NameError('client')` 6 (its :1817 defect: the Cluster data fill raised inside; not our concern), so no second method value exists for 6 Cluster rows; Clusters are not read by this slice anyway. Disagreements: none.

## Slice choice

Smallest sound slice (scalars through the typedef, name for all 107):
- **New keys**: `type.typedef` on 0xF1 const rows only (key absent otherwise, other rows byte-identical): `{"flag": u32, "name": [text_item...], "inner_code": int, "inner_label": str|null}`, each part `_text_item(raw)` (`{length, text}` or `text` null + `hex`), then `reading`, `reading_reason` as before. No new `form` value; `reading` keeps its four keys.
- **Reading**: `_reading(inner_code, body)` unchanged (`heapvalues.py:249`); 0x30/0x32 inner works through the same call (0 corpus rows; synthetic test only). Inner 0x50 or any code without a form: `type-not-scalar` (35 rows; 8 above 256 B stay `type-not-scalar`, since `_FORMS.get` precedes the body check). Inner 0xF1 (typedef of typedef): `type-not-scalar`, 0 rows.
- **New reason** `typedef-layout`: the descriptor payload does not fit the table above (0 corpus rows; field value, not refusal; `type.typedef` is then `null`).
- **Bound**: part count <= 16 and total name bytes <= 1024, else `typedef-layout` (corpus max 3 parts, 70 B; u8 part length caps each part at 255). Payload read <= the descriptor size (no extra allocation).
- **BODY_KEEP**: 256 unchanged (scalar inner needs <= 5 B; 0x50 rows > 256 are not read).
- **Expected corpus counts**: `(readings, at_width, zero_form)` (896, 309, 121) -> (968, 357, 145) (+72: uint16 66 = 41 + 1 at width, 24 zero form; int32 6 at width); `type-not-scalar` 301 -> 229 (107 0xF1 rows -> 35 Clusters); `reasons[None]` 896 -> 968; other reasons 0.
- **Text**: `CONST_LIMITS` gains a sentence (the typedef name is a qualified name as stored, not LabVIEW's meaning; inner reading is the inner code's byte rule; flag not decoded); `TYPES_LIMITS` sentence "Descriptor flags and payloads are not decoded" gets the exception through `CONST_LIMITS` (it ends with it); the last `TYPES_NOTES` item (`heapvalues.py:57`) "reading is null unless ... a Path ..." is false for TypeDef: replace it in place (same list length) and add no item.
- **Tests that change (file:line)**: `tests/test_read_heap_constants_cases.py:34` and `tests/test_read_heap_strings_cases.py:24` `NOT_SCALAR` 0xF1 (107 stays a code count; the sum at :214 changes with the new split), `constants_cases.py:216-218` `(896, 309, 121)`, `type-not-scalar` 301, `reasons[None]` 896; `strings_cases.py:101-105` 896 and `376 + 90`, 301; `strings_cli.py:189-192` (0xF1 with `bytes(8)` and a one-byte descriptor payload now gives `typedef-layout`, not `type-not-scalar`); the three NOTES copies and their asserts: `types_cli.py:32-39,:150`, `constants_cli.py:37-44,:411`, `strings_cli.py:37,:243-244`; heading position asserts `constants_cli.py:434` (`headings[-2]` -> `[-3]`), `strings_cli.py:283` (`[-1]` -> `[-2]`), `types_cli.py:291` (`[-3]` -> `[-4]`); the C11 count `constants_cli.py:502-504` (`73 + s`, `865 + f`) takes the new test files. `constants_cli.py:257-259,:403` use 0x70: unaffected. `types_cases.py:39` counts types, not readings: unaffected.

## Design facts

- Reuse: `heapvalues.py:249` `_reading(code, body)`; `:205` `_text_item(raw)`; `:276` `attach_types(raw, blocks, rows)` (the join at :303-319; `parsed.data`, `parsed.offsets`, `found["flags"]` are in scope there); `typelist.py:76` `_u2p2(data, pos, what)` returns `(value, field size)`; `typelist.py:96` `TypeList.row(index)`; `typenames.label(code)`.
- New code (in `heapvalues.py`): `_typedef(payload)` returns `(typedef object or None, inner_code, reason)`; `attach_types` sets `row["type"]["typedef"]` for 0xF1 only, then `_reading(inner_code, body)`.
- `## Files` the spec will have: `src/lvagent/heapvalues.py`; `docs/product/cli.md` (new last section after :730, "Reading slice 20"); new tests `tests/test_read_heap_typedef_cli.py` [fix] and `tests/test_read_heap_typedef_cases.py` [env]; edits to the tests listed in `## Slice choice`.
- Reasons in force: `type-unresolved`, `type-not-scalar`, `width-mismatch`, `boolean-range`, `float-nonfinite`, `layout-mismatch`, `body-too-long`; slice 20 adds `typedef-layout`. Refusals unchanged (`type-list-malformed` etc.); without `--types` output byte-identical.
