# Reading slice 19: spec (part 2, task #1377)

Repository `231c6e2c`. M = `docs/research/0308-reading-slice19-measurements.md` (sha256 `09a09c0d8fd46ac07876254ed0cad543f0ce89721e2fb6d74584a9aac63ffe74`, 10,827 B); `M§X` cites its section `## X`. No LabVIEW was run; a reading is a parser rule checked against bytes, not LabVIEW's meaning. Slice 18 = `docs/research/0304-reading-slice18-spec.md`; code lines are current `main`.

## Scope

`read-heap-values --types` gives a `reading` to the `OF__ConstValue` rows of type code **0x30 String** (376 rows, 117 files) and **0x32 Path** (90 rows, 56 files) (M§Coverage). All 466 fit one byte rule each, 0 misfits, 0 disagreements with pylabview's own parse (M§Layout, M§Second method). No new command, flag, envelope field or refusal; without `--types` the output is byte-identical (M§Slice choice).

Out of scope: TypeDef 0xF1 (107, needs a new payload parser, M§Choice), Refnum 0x70 (128), Array 0x40 (37), Cluster 0x50 (23), LVVariant 0x53 (6). They keep `type-not-scalar`.

## Interface

Row `type` of a ConstValue row keeps the slice 18 shape (nine slice 17 keys, then `reading`, `reading_reason`). `reading` stays `null` or `{"form","width","body_width","value"}` (same four keys, same order). `width` = the declared length; `body_width` = the length of the ConstValue body.

**String** (`type_code` 0x30; M§Layout): body = `[u32 BE n][n bytes]`. Reading: `{"form":"string","width":n,"body_width":4+n,"value":{"length":n,"text":T}}`.
- `text` = the n bytes decoded as ASCII when every byte is <= 0x7F (the rule of `heapvalues.py:160`; control bytes stay, JSON escapes them), else `null` and the item gets a third key `"hex"` (lowercase hex of the n bytes).
- Zero form (M§Layout, 46 rows): a body of exactly 5 zero bytes reads `width` 0, `body_width` 5, `value` `{"length":0,"text":""}`. A 4-byte body `00000000` reads `width` 0, `body_width` 4, same value.
- Fits iff `len(body) >= 4` and `len(body) == 4 + n`, or `body` is 5 zero bytes. Else `layout-mismatch`.

**Path** (`type_code` 0x32; M§Layout): body = `PTH0`, `[u32 BE total][u16 BE type][u16 BE count]`, then `count` x `[u8 length][length bytes]`. Reading: `{"form":"path","width":total,"body_width":len(body),"value":{"ident":"PTH0","path_type":type,"components":[{"length":l,"text":T}, ...]}}`; each component follows the String `text`/`hex` rule. `path_type` is a number (0 and 1 seen; no label, M§Slice choice).
- Fits iff `len(body) >= 12`, the first 4 bytes are `PTH0`, `total == len(body) - 8` and the `count` components end exactly at the body end. Else `layout-mismatch`. `PTH1`/`PTH2` and a zero-total path do not fit (none in the corpus, M§Layout).

Examples (values from M§Layout): body `000000012f` -> `{"form":"string","width":1,"body_width":5,"value":{"length":1,"text":"/"}}`. The 25-byte body `50544830 00000011 0001 0001 0c 4974656d5f496e69742e7669` -> `{"form":"path","width":17,"body_width":25,"value":{"ident":"PTH0","path_type":1,"components":[{"length":12,"text":"Item_Init.vi"}]}}`.

**Bound**: `BODY_KEEP` 9 -> 256 (`heapvalues.py:66`; M§Slice choice, corpus max 148 B). A 0x30 or 0x32 body of more than 256 B (kept as `None`) gives `reading` null, `reading_reason` `body-too-long`. Scalar codes keep their rule: a body longer than width + 1 is `width-mismatch` (None or kept, same reason).

**`_reading(code, body)`** (`heapvalues.py:201`): the new branch goes before the `_FORMS` lookup (:203): `if code in (0x30, 0x32)`: body None -> `(None, "body-too-long")`; else `_string(body)` / `_path(body)`, each returning `(reading, reason)`. `attach_types` (:224) is unchanged (it pops `_body` at :241).

**Reasons** (the field `reading_reason`, values not refusals): `type-unresolved`, `type-not-scalar` (now 301 corpus rows: 0x70 128, 0xF1 107, 0x40 37, 0x50 23, 0x53 6, M§Slice choice), `width-mismatch`, `boolean-range`, `float-nonfinite`, plus the two new ones `layout-mismatch` and `body-too-long`. Row `state`, `value` and `body` (slice 12: decoded at length 1, 2, 4, 8; `hex` null above 128 B) are unchanged; 4 String rows of 8 B stay `decoded` as integers there (M§Slice choice).

**Paging, order of keys, typeDesc slot**: unchanged (slot set before `--tag` and the page window).

**Text** (`heapvalues.py:42,47-54`):
- `CONST_LIMITS` = the slice 18 text + one space + `A String or Path reading is the parser's byte rule (a 4-byte big-endian length and the bytes; PTH0, a total, a type and counted components) checked against the file. Text is ASCII only: the code page is not read, so bytes above 0x7F are given as hex. The meaning of a string or path, of path_type, and of any file, name or location is not claimed.`
- The last `TYPES_NOTES` item (:53) becomes `reading is null unless the type code is a fixed-width scalar, a String or a Path and the body matches its layout`.
- `limits` = `LIMITS + ' ' + TYPES_LIMITS + ' ' + CONST_LIMITS` as in slice 18; plain output keeps `VALUES_LIMITS`.

**Order of work**: (1) `_string`, `_path`, the branch, `BODY_KEEP`, the two texts; (2) the existing test edits of `## Files`; (3) the new [fix] file; (4) the [env] file; (5) `docs/product/cli.md`; (6) the suite with and without `LABVIEW_ENVIRONMENT`.

## Refusals

None new; exit codes, envelope and every existing refusal (`original-hash`, `usage`, the slice 16/17 refusals of a VCTP or DTHP) unchanged (`tests/test_read_heap_constants_cli.py:410-417` stays true). Two new field values of `reading_reason`: `layout-mismatch` (0 corpus rows) and `body-too-long` (0 corpus rows) (M§Slice choice). Product code imports no pylabview (`docs/product/cli.md:321`); only the [env] test imports it.

## Cost bound

- **Retained bytes**: `row["_body"]` (`heapvalues.py:183`) is a copy of at most 256 B for each ConstValue row of the page, only with `--types`: <= 256 KB at `MAX_LIMIT` 1,000 rows against 9 KB before; O(page) as before (M§Slice choice).
- **Text cap per row**: a String reading carries <= 252 characters of text (<= 504 hex characters when `text` is null); a Path reading carries <= 244 B of components (256 B body minus the 12 header bytes; 248 is the `total` field), so <= 244 components and <= 244 characters of text in all (the body cap, no further truncation).
- **Output per row** (hard bound, the `reading` object printed with the default separators): worst String (252 control bytes, each `\u00XX`): about 1.6 KB; worst Path (244 empty components at 27 B each): about 6.7 KB; so <= 7,000 B per row and <= 7 MB per page of 1,000 rows (an adversarial bound, not met by the corpus).
- **Corpus scale** (M§Slice choice, M§Coverage): body max 148 B (String 136), so a row grows by <= ~0.6 KB and a page at the cap is <= ~0.6 MB; a corpus-scale estimate, not a guaranteed maximum. The largest corpus page (51 rows) is the E4 bound below.
- Time: one pass per page as slice 18; the two new helpers are linear in the body.

## Tests

Expected values come from M or a test-side second method (`struct` slicing in [fix]; pylabview `DataFillString`/`DataFillPath` in [env], run in a `-I -B` subprocess as in `tests/test_read_heap_constants_cases.py:37-40`), never from the command's output. [fix] tests never skip; [env] classes skip as a whole (`setUpClass` `SkipTest` through `require_environment()`, cases file :156) without `LABVIEW_ENVIRONMENT`.

**New `tests/test_read_heap_strings_cli.py`** ([fix], 13 test methods, built files with the helpers of `tests/test_read_heap_constants_cli.py` imported as a module, `import test_read_heap_constants_cli as base`, `class X(base.Case)`; no class imported into the new namespace):
- S1 String fits: `00000000` -> width 0, body_width 4, text ""; `000000012f` -> the example; n = 252 (256 B) of `a`; text with `0x0A` kept; zero form 5 zero bytes -> width 0, body_width 5; a body with a byte 0x80 -> `text` null, `hex` the n bytes.
- S2 String `layout-mismatch`: 3 bytes; `000000016162` (6 B, n = 1); n = 9 with 5 body bytes; `0000000001` (5 B, n = 0, not all zero); 6 zero bytes.
- S3 Path fits: the 25-byte example; count 0 (12 bytes, total 4); `path_type` 0 and 65535; an empty component (length 0); a non-ASCII component -> `text` null with `hex`.
- S4 Path `layout-mismatch`: ident `PTH1`; total +1 and -1; a component running past the end; a spare byte after the last component; an 11-byte body; 12 zero bytes.
- S5 `body-too-long`: String and Path of 257 B -> reading null, `body-too-long`, row `body.hex` null; the same String at 256 B fits when n = 252; a 0x03 body of 257 B stays `width-mismatch`; a 0x70 body of 257 B stays `type-not-scalar`.
- S6 0x70, 0xF1, 0x40, 0x50, 0x53 with a small body give `type-not-scalar`; a row whose type is unresolved gives `type-unresolved` (order of slice 18 C4 kept).
- S7 without `--types` the rows are byte-identical to slice 12 for a file with String and Path rows (keys `hs.VALUES_ROW_KEYS`, no `type`, `limits` `hs.VALUES_LIMITS`); an 8-byte String row has `state` `decoded` and the same slice 12 `value` with and without `--types`.
- S8 paging: `--tag OF__ConstValue --offset/--limit` pages equal the full read for a built file mixing String, Path and scalar rows.
- S9 notes and limits: the new `CONST_LIMITS` and the last `TYPES_NOTES` item verbatim from `## Interface`; `limits` composition; wrong-hash and usage refusals carry the same `limits` as slice 18 C7.
- S10 cost: the worst String (252 `\x01` bytes) and the worst Path (244 empty components) of 256 B each: `len(json.dumps(row["type"]["reading"]))` <= 7,000, and `_body` kept at 256 B (a 257 B body is not).
- S11 docs: `docs/product/cli.md` has the heading `## Reading slice 19: strings and paths of constants` once, as its last `## ` heading, with the words `--types`, `String`, `Path`, `layout-mismatch`, `body-too-long`, `type-not-scalar`, `No LabVIEW`, `corpus-scale estimate`, `not a guaranteed maximum`.
- S12 pins: this spec's sha256 and size (filled at implementation from the reviewed file) and M's `09a09c0d...ac63ffe74`, 10,827 B.
- S13 no pylabview: a `-I -B` child runs the command with `--types --tag OF__ConstValue` on a built String file and asserts no `pylabview` module is loaded (slice 18 C10 pattern, `:445-467`).

**New `tests/test_read_heap_strings_cases.py`** ([env], 2 classes with `setUpClass`, 10 test methods; corpus 442 files, both heaps, as slice 18 `Corpus.setUpClass` :155-166):
- `StringPathCorpus` (setUpClass reads every file with `--types --tag OF__ConstValue`): G1 rows 1,197 all BDHb; readings 896 = scalar 430 + String 376 + Path 90; String 330 with n > 0 and 46 zero form; `layout-mismatch` 0, `body-too-long` 0, `type-not-scalar` 301 (code counts as `## Interface`), `states` over readings (408 decoded, 488 raw) (M§Slice choice, M§Coverage). G2 String text over the 330: 322 printable, 8 with `0x0A` (30 control bytes in all), 0 with `text` null; body bytes 5..136, 5 bodies > 128 B. G3 Path: type 0 x24, type 1 x66; 189 components, 176 printable, 13 empty; body 12..148, 3 bodies > 128 B. G4 slice 18 scalar readings unchanged: 430 over the codes of `READ_CODES` without 0x30/0x32, at width 309, zero form 121. G5 paging on the largest file (51 rows, `limit=7`) equals the full read. G6 the E4 bound (`cases :264`, see `## Files`): the growth on the largest file (51 rows) is <= 51 x 850 B = 43,350 B.
- `SecondMethod`: G7 for all 466 bodies pylabview's `DataFillString`/`DataFillPath` `initWithRSRCParse` (`vi` None, `BytesIO` of the body; M§Second method) gives the same text, length, `path_type` and components as the reading: 330 + 46 String (zero form: empty, 4 of 5 bytes read), 90 Path, 0 disagreements. G8 `struct` over `body.hex` of the rows with a hex (466 - 8): the same fields; the 8 rows with `hex` null (5 String, 3 Path) are checked by G7 only. G9 pylabview is not imported into the test process (child only). G10 the zero-form String rows: 46, all `0000000000`.

**Full suite once without `LABVIEW_ENVIRONMENT`**: `SuiteWithoutEnvironment.test_c11_the_suite_without_the_environment` in `tests/test_read_heap_constants_cli.py:480-495` (the child guard `LVAGENT_SUITE_CHILD` :482; the new files do not repeat it). Counts rule, starting from the current Ran 882, skipped 75: `OK (skipped=77)` (75 + the 2 new [env] classes) and `Ran 895` (882 + the 13 new [fix] methods; the [env] methods are not run when their class skips). With the environment, the suite is Ran 924 + 13 + 10 = 947, OK.

## Files

Closed list; nothing else changes.

- `src/lvagent/heapvalues.py`: `:66 BODY_KEEP` (256, comment), `:42-46 CONST_LIMITS`, `:53` last `TYPES_NOTES` item, `:201-221 _reading` (branch; docstring :202), new `_string`, `_path`. `src/lvagent/cli.py`, `heapread.py`, `typelist.py` unchanged.
- `docs/product/cli.md`: one section appended after the slice 18 section (heading at :712): `## Reading slice 19: strings and paths of constants` (spec, the shapes, reasons, bound, tests, gaps; no existing line edited).
- New `tests/test_read_heap_strings_cli.py` ([fix]) and `tests/test_read_heap_strings_cases.py` ([env]).
- `tests/test_read_heap_constants_cli.py` edits:
  - `:44` last `NOTES` item; `:46-50` `CONST_LIMITS` copy (both the new texts; they feed `:184` and `:408`).
  - `:62` `NOT_SCALAR = 0x30` -> `0x70` (`:63 CODES` follows).
  - `:253-255` the three `type-not-scalar` cases use 0x70 (they asserted `type-not-scalar` for the code now in scope).
  - `:359` the Paging part `(0x30, b"\xaa\xbb")` -> `(0x70, ...)`; `:397` stays (index 3 is `type-not-scalar`).
  - `:428` `headings[-1]` -> `headings[-2]`, and `:429` the section ends at the next `## ` heading (the slice 18 section is no longer last).
  - `:491-495` C11: `s` counts the `setUpClass` classes of both cases files (2 + 2), `f` the test methods of both CLI files (17 + 13); `OK (skipped={73 + s})`, `Ran {865 + f}` (77, 895).
- `tests/test_read_heap_constants_cases.py` edits:
  - `:30-32` `READ_CODES` gains `0x30: 376, 0x32: 90`; `NOT_SCALAR` = `{0x70: 128, 0xF1: 107, 0x40: 37, 0x50: 23, 0x53: 6}`; comment 430 -> 896 readings, 767 -> 301.
  - `:194-203` the width / zero-form counting only for the codes of the slice 18 scalar table (a String has `body_width` = width + 4).
  - `:210` `(readings, at_width, zero_form)` = (896, 309, 121); `:212` 301; `:213` 896; `:214` (408, 488).
  - `:264` the E4 growth bound `MAX_PER_FILE * 250` -> `MAX_PER_FILE * 850` (250 for the typed rows + <= ~0.6 KB of reading per String or Path row, M§Coverage; if the measured growth exceeds it, report the number and do not widen silently).
  - `:34 PYLABVIEW_CODES`, `:241-248` (E2: `parseRSRCContentDirect` (`LVheap.py:2001`) returns None for 0x30/0x32; the `DataFillString`/`DataFillPath` readers (M:8) exist and are the second method, so `wanted[0]` is None and the agreement counts 191 and 239 stay) unchanged.
- `tests/test_read_heap_types_cli.py` edits: `:38-39` the last `NOTES` item (asserted at `:150`); `:291` `headings[-2]` -> `headings[-3]` (it asserts the slice 17 heading, which is third from last once the slice 19 section is appended; else `test_u8_the_last_section_of_cli_md` fails).
- Unchanged by rule: other `src/` files, other tests, `benchmark/protocol.md`; slice 17 and 18 specs and measurements (`tests/test_read_heap_constants_cli.py:439-442` pins stay).

## Gaps

- **No LabVIEW run.** A String or Path reading is the parser's rule checked against bytes and pylabview's parse of the same bytes (parser output, not LabVIEW).
- **A reading or text is not LabVIEW's meaning.** The text is ASCII (corpus: all 330 non-empty Strings and 189 components; no row separates ASCII from a code page, M§Coverage); the code page is not read. `path_type` (0 and 1; pylabview "seen only 0 and 1") has no label. What the string or path names, and whether a path is absolute or relative, is not claimed.
- The zero form (46 rows, 5 zero bytes) is an observation, as slice 18's 121; pylabview reads 4 of the 5 bytes (M§Layout, M§Second method).
- 8 corpus bodies (5 String, 3 Path) exceed 128 B, so their row `hex` is null: the struct check skips them and only pylabview covers them. Nothing above 148 B is measured; `body-too-long` and `layout-mismatch` are tested with built bodies only.
- The corpus is 442 files of two sets (`actor-framework/`, `pylavi/`), all ConstValue rows in `BDHb`; versions and other families are not covered. E4's 850 B per row is a corpus-scale estimate.
- **Next candidate: slice 20, TypeDef 0xF1** (107 rows, 72 files; inner code 0x16 x65, 0x03 x6, 0x06 x1, 0x50 Cluster x35; none String or Path, M§Coverage). It needs a payload parser (u32 flag, qualified name, nested descriptor whose size is 4 above the bytes left; pylabview `LVdatatype.py` `TDObjectTypeDef` :1829-1884) and a second method on the inner type. After it: Refnum 128, Array 37, Cluster 23 (nests Strings and Paths), LVVariant 6.
