# Reading slice 12: measurements (iteration 0282, task #1256)

Spec: `docs/research/0282-reading-slice12-spec.md` (cited **M§n** there). No LabVIEW was run; `src/` and `tests/` unchanged. Repository HEAD `c20f45ca`, CPython 3.14.4. Prototype scripts and raw output: `.session/artifacts/m/` (not in git; `m6` counts, `m7` fixture rows, `m8` terms, `m9` cost, `m10` row size, `m11` ddoUID, `m12` fixture counts, `m13` open entries, `m14` Add/Subtract rows; `dec.py` is the prototype decoder). Every number below comes from those scripts, which call `heapread.walk`, `frame`, `select_block`, `decompress` of the repository and the corpus of `tests/heap_support.corpus_paths()` (451 files, 902 heaps, slice 9's).

## M§1 Sources and pins

| Item | Value |
|---|---|
| pylabview source | `docs/research/poc/LVheap-source.txt`, sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0` (pylabview `5f20e23d`, `LVheap.py`) |
| owner files | `docs/research/poc/pair/fixtures/`: eight pinned in `pins.json` (add-normal `b928beb4…`, subtract-normal `5edd0ebd…`, add-separate `ae30143d…`, subtract-separate `97c2a34a…`, constant-1-normal `92797565…`, constant-2-normal `b75bd864…`, constant-1-separate `5fb16358…`, constant-2-separate `e5844746…`) plus `constant-1-separate-control.vi` `8eeaa0b264ef…` (`authoring-532.md`) |
| authors' descriptions | `authoring.md`: add = I32 controls `x` (upper Add input), `y` (lower), Add, I32 indicator `result`; subtract = Add replaced by Subtract, terminals and wires kept; constant-1 = "I32 constant 1 wired to one I32 indicator"; constant-2 = value changed 1 → 2; `-separate` = separate compiled code on |

## M§2 What the pinned source decodes (`LVheap-source.txt`)

`createObjectNode` (:2796-2841) picks a class by tag list; a tag in no list gets the generic `HeapNode` (:2840), whose content stays bytes.

| List (line) | Class (line) | Rule | Chosen members |
|---|---|---|---|
| `NODE_RECT_TAGS_LIST` :2374 | `HeapNodeRect` :1765 | four int16, big-endian, signed; named left, top, right, bottom (:1770-1780) | `OF__bounds`, `OF__termBounds` |
| `NODE_TYPEID_TAGS_LIST` :2555 | `HeapNodeTypeId` :1747 (a `HeapNodeStdInt`) | whole body as signed big-endian integer (:1722), shown `TypeID(n)` | `OF__typeDesc` |
| `NODE_STDINT_AUTOLEN_TAGS_LIST` :2402-2540 | `HeapNodeStdInt` :1704 | whole body as signed big-endian integer, length = body length | `OF__parmIndex`, `OF__primIndex`, `OF__primResID`, `OF__ddoUID` (event-spec member, :2537) |
| none | generic `HeapNode` | none | `OF__ConstValue` (tag 589, :693), `OF__compressedWireTable` (456, :560), `OF__ThralledTunnelUID` (621, :725) |

`OF__ConstValue` has no decoder upstream. The slice's constant rule is a **corpus rule** (M§5), not upstream's. Tag 6 is `OF__activeYScale` in `FIELD_TAGS` and `OF__ddoUID` only under the event-node context (`heapnames.tag_name`), so rules key on tag **and** resolved name.

## M§3 Corpus coverage, 902 heaps (method 1: `walk`; method 2: `frame` page JSON of `read-heap-tree`, its own counting)

All 902 heaps framed (0 refusals; slice 9's). Body-carrying entries (leaf, size ≥ 1): 579,202. Selected names:

| Name (tag) | Kind | `BDHb` decoded | `BDHb` raw | `FPHb` decoded | `FPHb` raw |
|---|---|---|---|---|---|
| `OF__bounds` (14) | rect | 20,284 | 0 | 27,031 | 0 |
| `OF__termBounds` (266) | rect | 22,612 | 0 | n/a | n/a |
| `OF__typeDesc` (283) | typeid (1-2 bytes) | 26,059 | 0 | 5,959 | 0 |
| `OF__parmIndex` (191) | int (1 byte) | 3,087 | 0 | n/a | n/a |
| `OF__primIndex` (202) | int (1-2 bytes) | 5,152 | 0 | n/a | n/a |
| `OF__primResID` (203) | int (2 bytes) | 1,041 | 0 | n/a | n/a |
| `OF__ddoUID` (6) | int (1-2 bytes) | 29 | 0 | n/a | n/a |
| `OF__ConstValue` (589) | const | 465 | 737 | n/a | n/a |

Totals: rect 69,927, typeid 32,018, int 9,309, const decoded 465, const raw 737; **112,456 selected** of 579,202; **466,746 body entries stay raw** (not selected), of which `OF__compressedWireTable` 9,346 (lengths 1-36+, 5,097 of 2 bytes, 2,192 of 6) and `OF__ThralledTunnelUID` **0** (no body entry in any heap). Methods agree on all 11 (heap, tag, state) cells (`same True`). `OF__ConstValue` lengths: 1 (174), 2 (150), 3 (28), 4 (124), 5 (174), 6 (23), 8 (17), 9+ (the rest); widths 1, 2, 4, 8 = 465 decoded; every other length raw (737). `n/a` = 0 bodies of that name in that heap. Entries of the selected tag ids with scope `open`: 1,411, none with a body (script `m13`), so rows are leaf entries only.

## M§4 Owner fixtures, `BDHb` selected rows per file (script `m12`)

| Files | `BDHb` rows | by name | `FPHb` rows |
|---|---|---|---|
| add-normal, add-separate, subtract-normal, subtract-separate | 21 | typeDesc 3, termBounds 3, primIndex 4, parmIndex 2, bounds 8, primResID 1 | 34 (bounds 28, typeDesc 6) |
| constant-1-normal, constant-1-separate, constant-1-separate-control, constant-2-normal, constant-2-separate | 10 | bounds 7, typeDesc 2, ConstValue 1 | 16 (bounds 14, typeDesc 2) |

## M§5 Constants (script `m7`, `m12`)

| File | `OF__ConstValue` entry index / offset | body | decoded (`be_signed`) | author |
|---|---|---|---|---|
| constant-1-normal, -separate, -separate-control | 105 / 540 | `00000001` | 1 | 1 |
| constant-2-normal, constant-2-separate | 106 / 544 | `00000002` | 2 | 2 (changed 1 → 2) |

The four-byte width fits the author's I32. Enclosing opens (outermost first, constant-1-normal): 8 `SL__arrayElement` class 29 `SL__sRN` uid 7; 10 `OF__termList`; 32 `SL__arrayElement` class 21 `SL__term` uid 124; 34 `OF__dco` class 19 `SL__bDConstDCO` uid 118 (the `read-heap-refs` target 32 of slice 11). Sibling `OF__typeDesc` entries: 35 (TypeID 3) and 102 (TypeID 4). The type behind a TypeID is not read (spec G2).

## M§6 Add and Subtract terms, `BDHb` (script `m7`)

`add-normal` (entry: name, body → decoded; enclosing term entry / uid):

| Entry | Row | Value | Term (entry, uid) |
|---|---|---|---|
| 10, 12, 13 | typeDesc 07, termBounds `0000000a00150015`, primIndex 67 | TypeID 7, `[0,10,21,21]`, 103 | term 7, uid 291 |
| 24, 25, 26, **27** | typeDesc 08, termBounds `000a00000015000a`, primIndex 67, **parmIndex 01** | 8, `[10,0,21,10]`, 103, **1** | term 21, uid 294 |
| 34, 35, 36, **37** | typeDesc 09, termBounds `00000000000a000a`, primIndex 67, **parmIndex 02** | 9, `[0,0,10,10]`, 103, **2** | term 30, uid 297 |
| 41, 44, 45 | node bounds `0160013901800159`, primResID `041a`, primIndex 67 | `[352,313,384,345]`, 1050, 103 | node entry 4, uid 285 |

`subtract-normal` (script `m14`): same 21 `(index, name)` pairs; primIndex **104** (`68`, entries 13, 26, 36, 45), primResID **1051** (`041b`, entry 44); two `OF__bounds` rows differ (entry 58 `[328,247,366,285]` against add `[309,248,347,286]`, entry 79 `[380,248,418,286]` against `[382,246,420,284]`); the other 14 rows are equal; node uid 355, term uids 374, 377, 380. `add-separate` rows equal `add-normal`'s. `subtract-separate` equals `add-normal` in all values except primIndex 104 and primResID 1051 (its bounds rows equal add's, so the two differing bounds are particular to `subtract-normal`); its entry numbers after entry 40 are one lower (primResID at entry 43, offset 229, primIndex at 13, 26, 36, 44).

Reading against the author (counts only): of three terms exactly **two carry a `parmIndex` row** and one does not; the author describes two inputs (`x`, `y`) and one output (`result`). The term without the row is term 7 (slice 11: signal 126 lists it with the front-panel terminal entry 97, uid 179, which holds the `OF__dco` uid 177). The decoded rows do **not** say which front-panel object is `x`, `y` or the indicator (labels and `OF__objFlags` stay raw), so the agreement is the 2 + 1 split, not a mapping of names. The two `parmIndex` values are 1 (term 21, `termBounds` `[10,0,21,10]`) and 2 (term 30, `[0,0,10,10]`); whether the index follows operand order is not decided (spec G3). The `FPHb` objects of uid 73, 113, 177 have `bounds` `[187,253,229,318]`, `[258,253,300,318]`, `[234,402,276,456]`; read as (top, left, bottom, right) the first two are stacked and the third lies to their right, read as the source's (left, top, right, bottom) the first two sit side by side; the author says `x` is the upper input, which favours the first reading (unverified, G6).

Regularity (script `m8`): of 1,041 `BDHb` entries of class 47 `SL__prim`, **1,039 have exactly one term (class 21) with no `parmIndex` row** (shapes (terms, with): (3,2) 451, (2,1) 175, (8,7) 128, (4,3) 84, (5,4) 81, (7,6) 44, (1,0) 34, …); 2 have all terms with one ((2,2), (5,5)). Terms under other node classes carry none (class 49: 8,634 terms, class 29: 6,631).

## M§7 Other bodies named by the task

- `OF__ddoUID` (29 bodies, 6 files, all under `OF__EventNodeEvents`): 0 equal a uid defined in the same `BDHb`, **23** equal a uid defined in the file's `FPHb`, 6 equal neither (script `m11`). Left as a decoded integer; its join is not in this slice.
- `OF__compressedWireTable`, `OF__ThralledTunnelUID`: M§2, M§3; stay raw.

## M§8 Cost at slice 9's cap (script `m9`, prototype pass: walk, decode, 4-deep enclosing window of 1,000 rows)

| Shape | Entries | Heap bytes | `walk` alone | Pass | Peak RSS |
|---|---|---|---|---|---|
| a: 1,999,998 `typeDesc` leaves | 2,000,000 | 6.0 MB | 1.36 s | 2.64 s | 31 MB |
| b: 999,999 nested opens, 1 leaf | 1,999,999 | 4.0 MB | 1.43 s | 2.13 s | 206 MB |
| c: 1,500,000 `bounds` leaves (16.5 MB, within 16 MiB) | 1,500,002 | 16.5 MB | 1.18 s | 3.00 s | 51 MB |

## M§9 Largest row (script `m10`)

Nested as `{"heap_values": {"values": {"rows": [row]}}}`, `indent=2`: a `const` row with a 128-byte body (`hex` 256 chars), 64-bit values, four enclosing entries with 41-character names (longest in `heapnames`), 31-character class names, 10-digit class and uid: **1,846 bytes**; a raw row with preview and digest 1,690 bytes. Bound used: 2,000.

## M§10 Test assertions of the full command list (Grep of `tests/`)

`tests/test_read_refs_cases.py:345-350`, `tests/test_read_heap_refs_cli.py:127-130`, `tests/test_compare_heap_cli.py:140-143`; each ends `read-heap-tree, compare-heap-tree, read-heap-refs, find-declared-references)`. `tests/read_support.py:319` and `test_read_outline_cli.py:98` list only the six xml commands, no change. `cli.py` `READ_COMMANDS` (:30-32), `_new_read_result` (:502-511) and the subparser after `read-heap-refs` (:467-481) take the new command.
