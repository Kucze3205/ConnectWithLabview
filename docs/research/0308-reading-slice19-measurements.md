# Reading slice 19: measurements (part 1, task #1376)

Repository `2446c0bb`. Scripts and raw output: `.session/artifacts/` (`m1.py` one record per ConstValue row with the full body: `const-rows.jsonl`). Counts are over the 442 corpus files (`actor-framework/`, `pylavi/`) under `LABVIEW_ENVIRONMENT`, both heaps (1,197 ConstValue rows, as slice 18). No LabVIEW was run. A reading is a parser rule checked against bytes.

## Sources

- pylabview `pylabview-readiness.json`: `status: ready`, commit `5f20e23de6a386021eb955c825cc43d221f09ff1` (MIT).
- `LVdatafill.py` sha256 `14428d9a92d0cd04b9028690aba2f1bc3181359445a9a85b985f9e9c860dabd6` (2,039 lines): `DataFillString` :434-450 (`initWithRSRCParse`: u32 BE length, then that many bytes; text only via `vi.textEncoding`); `DataFillPath` :465-509 (`PTH0` -> `LVPath0`, `PTH1`/`PTH2` -> `LVPath1`); `DataFillTypeDef` :1783-1820 (one client, nested data fill of the inner type); `newDataFillObject` :1942.
- `LVclasses.py` sha256 `522f650fe8a085d17fa12845bfa6ff9197b13c8d8b577ab16c6b39b83a13035e` (744 lines): `LVPath0` :156-190 (`ident` 4, `totlen` u32, `tpval` u16 ("seen only 0 and 1"), `count` u16, `count` pstrings; `ctlen = 4 + sum(1+len)` checked against `totlen`; `canZeroFill` for `totlen == 0`); `LVPath1` :91.
- `LVdatatype.py` sha256 `78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b` (3,440 lines): `TDObjectTypeDef` :1829-1884 (payload: `flag1` u32, qualified name, nested descriptor; the nested size is 4 above the bytes left: "decreased by 4" comment :1855).
- Unlike ConstValue itself (slice 18: pylabview does not decode it), the String/Path/TypeDef data fills exist, so the second method is pylabview's own parse of the body bytes. Corpus: 442 files, `LABVIEW_ENVIRONMENT`.

## Choice

Default scope narrowed: **String and Path; TypeDef excluded.** Reason: String (376) and Path (90) fit one byte rule each with 0 misfits and 0 pylabview disagreements. TypeDef's inner type is not found by an existing typelist rule: `typelist.row` (`typelist.py:96`) gives the payload as length, 40-byte preview and sha256, and the inner code needs a new payload parser (flag, qualified name, nested header with the -4 quirk). Measured and left for slice 20 (`## Coverage`). Array/Cluster not widened (Cluster nests Strings and Paths; no sound slice in one pass).

## Layout

Heap offsets are in the decompressed BDHb heap (`heapread.walk`; `body.offset` of the row). Every body is the content of `OF__ConstValue` (tag 589); its type code is the slice 18 `type.type_code`.

**String (0x30)**: `[u32 BE n][n bytes]`, body length = 4 + n. No terminator, no padding, no code page byte. Example `Item_OnPopupMenu.vi` (`actor-framework/Providers/ActorMessageMaker/`, sha256 `6e0894d6b1f98407...`) BDHb index 1581, entry offset 8495, body offset 8498, 5 bytes `000000012f`: n = 1 at 8498..8501, byte `2f` (`/`) at 8502. **Zero form**: 46 rows are `0000000000` (5 bytes: n = 0 plus one 0 byte), e.g. `Add Actor.vi` (sha256 `cf26809fa75d4d82...`) index 14060, body offset 75094. The same observation as slice 18's zero form (width + 1 zero bytes); pylabview reads 4 of the 5 bytes.

**Path (0x32)**: `[4 ident "PTH0"][u32 BE total][u16 BE type][u16 BE count][count x (u8 length, length bytes)]`, with `total = 4 + sum(1 + length)` = body length - 8 and the components ending exactly at the body end. Example `Item_Interface.vi` (`actor-framework/Providers/ActorMessageMaker/`, sha256 `12e5f5f02266d33d...`) BDHb index 2744, entry offset 14294, body offset 14297, 25 bytes `50544830 00000011 0001 0001 0c 4974656d5f496e69742e7669`: ident 14297, total 17 at 14301, type 1 at 14305, count 1 at 14307, component length 12 at 14309, `Item_Init.vi` at 14310..14321. Types seen: 0 and 1 (24 and 66 rows); no `PTH1`/`PTH2` ident, no zero-total path.

Bodies that do not fit: String 0 of 376, Path 0 of 90.

## Coverage

Corpus: 442 files, 1,197 ConstValue rows, all BDHb. Fit = the layout above with no byte left or missing. Raw lists: `.session/artifacts/m5-out.txt`.

| code | rows | files | fit | do not fit | body bytes min..max | body > 128 B (hex null) |
|---|---:|---:|---:|---:|---|---:|
| 0x30 String | 376 | 117 | 376 (330 n>0, 46 zero form) | 0 | 5..136 (n 1..132) | 5 |
| 0x32 Path | 90 | 56 | 90 | 0 | 12..148 | 3 |
| 0xF1 TypeDef | 107 | 72 | not measured as a layout | - | 2..3,228 | 10 above 256 B |

String text, over the 330 n>0 rows: printable ASCII (0x20..0x7E) 322; ASCII with control bytes 8 (all contain `0x0A`; 30 bytes in all); valid UTF-8 beyond ASCII 0; neither 0. Zero form 46 (empty text). So every String body is ASCII; no row separates ASCII from a code page.

Path: type 0: count 0 x10, 3 x1, 4 x6, 5 x3, 7 x4 (24 rows); type 1: count 1 x46, 2 x6, 3 x7, 4 x4, 8 x3 (66 rows). Components 189, length 0..33; 176 printable ASCII, 13 empty (length 0), 0 other.

TypeDef (new payload parse, `.session/m/m4.py`, `typedef-rows.jsonl`): inner code of 107 rows: 0x16 x65 (body 41 at width 2, 24 at width + 1 zero form), 0x03 x6 (width 4), 0x06 x1 (width 2), 0x50 Cluster x35 (raw). Inner String/Path: 0. So 72 rows would take a slice 18 reading with a new descriptor parser; none gains a String/Path reading.

## Second method

`.session/m/m6.py` imports pylabview (`sys.path` = environment `pylabview/`) and runs `DataFillString.initWithRSRCParse` and `DataFillPath.initWithRSRCParse` (`vi` = None, `BytesIO` of the body) on all 466 String/Path bodies (parser output, not LabVIEW). Output `.session/artifacts/m6-out.txt`.

| rows | pylabview value = layout value | disagree | bytes read |
|---|---:|---:|---|
| String 330 | 330 | 0 | all |
| String zero form 46 | 46 (empty) | 0 | 4 of 5 (the fifth byte is left unread) |
| Path 90 | 90 (ident, type, component list) | 0 | all |

`Actor Core.vi` has 4 ConstValue rows (0x21 x2, 0x03 x1, 0xF1 x1) and no String or Path, so it is not a sample for this slice; the whole corpus is. Text encoding: pylabview decodes with `vi.textEncoding`; the corpus needs none (all ASCII). Test-side method for the spec: `struct`/slicing in the test and, in `[env]`, the same pylabview `DataFill*` import (a test, not product code, imports pylabview).

## Slice choice

The smallest sound slice: String and Path under `--types`; no new flag, command, envelope field or refusal; without `--types` byte-identical.

- **Shapes** (inside the slice 18 `reading` object, keys `form, width, body_width, value` kept, `width` = the declared length): String `{"form":"string","width":n,"body_width":len(body),"value":{"length":n,"text":<str or null>}}`; Path `{"form":"path","width":total,"body_width":len(body),"value":{"ident":"PTH0","path_type":u16,"components":[{"length":l,"text":<str or null>}]}}`. `text` = ASCII decode when every byte is <= 0x7F (the rule of `heapvalues.py:160`), else null and the item gets `"hex"` (the bytes). Controls stay (escaped by JSON). Zero form: String body 5 zero bytes -> `width` 0, `body_width` 5, `text` "". `path_type` is a number; no label (pylabview: "seen only 0 and 1").
- **Rule**: String fits iff body length = 4 + n, or 5 zero bytes. Path fits iff `PTH0`, total = body length - 8, and `count` pstrings end at the body end. Else `reading` null, new reason `layout-mismatch` (0 rows in the corpus; 466 fit).
- **Bound**: corpus max 148 B (String 136), so `BODY_KEEP` 9 -> 256 (`heapvalues.py:66`). A String/Path body of more than 256 B: `reading` null, new reason `body-too-long` (0 rows; the same bodies stay raw with the 128 B hex rule). Text cap = the body cap (<= 252 chars of text per String, <= 256 B of components per Path); no further truncation. Cost: `row["_body"]` (`:183`) is a `bytes` copy of at most 256 B per ConstValue row of the page (`MAX_LIMIT` 1,000 rows): <= 256 KB extra against 9 KB, only with `--types`, O(page) as before; output <= ~0.6 MB at the cap.
- **Reasons in force**: `type-unresolved`, `type-not-scalar` (now: no form for the code; 301 rows: 0x70 128, 0xF1 107, 0x40 37, 0x50 23, 0x53 6), `width-mismatch`, `boolean-range`, `float-nonfinite`, plus `layout-mismatch`, `body-too-long`. Row `state`/`value` (slice 12) are unchanged: 4 String rows of 8 B are `decoded` as integers there (a slice 12 rule, not a reading).
- **Paging**: unchanged (typeDesc slot before `--tag` and the page window).
- **`limits`/`notes` intent**: `CONST_LIMITS` adds: a String/Path reading is a byte rule checked against the file; text is ASCII only, the code page is not read; the meaning of the string or path, of `path_type` and of any file, name or location is not claimed. The last `TYPES_NOTES` item becomes "reading is null unless the type code is a fixed-width scalar, a String or a Path and the body matches its layout".
- **Expected values** (corpus): readings 430 -> 896 (String 376, Path 90 added); at width/zero form for scalars 309/121 unchanged; `type-not-scalar` 767 -> 301; `layout-mismatch` 0, `body-too-long` 0; `states` over readings (404, 26) -> (408, 488); String texts: 322 printable, 8 with `0x0A`, 46 empty; Path type 0 x24, type 1 x66, 189 components.
- **Existing tests that change**: `tests/test_read_heap_constants_cli.py:62` (`NOT_SCALAR = 0x30` becomes a non-reading code, e.g. 0x70), `:253-255` (0x30 bodies expect `type-not-scalar`; 0x30 now reads or gives `layout-mismatch`), `:359` (Paging parts use 0x30), `:36-44` and `:403-407` (the last note text; `CONST_LIMITS` text :46-50, :184); `tests/test_read_heap_constants_cases.py:30-32` (`NOT_SCALAR` drops 0x30, 0x32), `:210-214` (counts above).

## Design facts

- Reuse: `heapvalues.py:201 _reading(code, body)` -> `(reading, reason)` (add the 0x30/0x32 branch before the `_FORMS` lookup; helpers `_string(body)`, `_path(body)` returning the same pair); `:66 BODY_KEEP`; `:183` `row["_body"]`; `:224 attach_types(raw, blocks, rows)`; `:47 TYPES_NOTES`; `:42 CONST_LIMITS`; ASCII rule `:160`. `typelist.py:96 TypeList.row`, `:117 parse_vctp`, `:175 resolve_typeid` unchanged.
- `## Files`: `src/lvagent/heapvalues.py`; `docs/product/cli.md` (new last section after :712, "Reading slice 19"); `tests/test_read_heap_constants_cli.py` and `tests/test_read_heap_constants_cases.py` (edits above); new `tests/test_read_heap_strings_cli.py` ([fix], built bodies, never skip) and `tests/test_read_heap_strings_cases.py` ([env], corpus counts and the pylabview `DataFillString`/`DataFillPath` check, skip as a whole without `LABVIEW_ENVIRONMENT`); `src/lvagent/cli.py` unchanged; `benchmark/protocol.md` unchanged.
- Refusals: none new. Reading reasons: the seven above. Product commands import no pylabview (`docs/product/cli.md:321`); the test side may.
- Not in slice 19 (`## Gaps`): TypeDef (107; inner 0x16 x65, 0x03 x6, 0x06 x1, 0x50 x35; needs a payload parser), Refnum 128, Array 37, Cluster 23, Variant 6.
- Values come from this file or the pylabview import, never the command's output.
