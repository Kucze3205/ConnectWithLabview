# Reading slice 21 spec: Cluster (0x50) constants

Task `spec-write-slice21` (part 2). Source of every count and rule: `docs/research/0316-reading-slice21-measurements.md` (cited `M§<section>`; part 1, 11,037 B). No LabVIEW was run; a reading is a parser rule checked against bytes. Corpus: 442 files of `cache_vi_files()`. Part 1 ended complete (all six sections and `## Design facts`); nothing is missing. Slice 20 behaviour (`docs/research/0311-reading-slice20-spec.md`) is unchanged except where `## Files` names it.

## Scope

With `read-heap-values --types`, an `OF__ConstValue` row whose type code is 0x50 (Cluster), or 0xF1 (TypeDef) with inner code 0x50, gets a `reading` that is the ordered readings of its elements (M§Choice (a)). Today all 58 such rows are `type-not-scalar` (M§Coverage: 23 direct + 35 through a typedef, BDHb only, 43 files).

- An element is read by `_reading` (scalar codes of `_FORMS`, String 0x30, Path 0x32), by the inner code when it is a TypeDef (0xF1), or by recursion when it is a Cluster. Anything else (Array 0x40, Refnum 0x70, Picture 0x33, LVVariant 0x53, any other code) has no rule.
- All or nothing: when any element, at any depth, has no rule, the cluster `reading` is null with `reading_reason` `element-unread`. After an unread element the next offset is unknown, and only 6 of the 16 unread rows have a readable first element (M§Choice (a)).
- Result on the corpus (M§Coverage, M§Design facts): 42 of 58 rows read (16 direct, 26 typedef; 23 exact, 19 zero form), 16 unread (10 Array, 5 Refnum, 1 Picture), 0 `layout-mismatch`, 0 `cluster-layout`.
- Out of scope: Array, Refnum, Picture, LVVariant elements (next slices, `## Gaps`); the label and element names of a cluster; the meaning of any value; FPHb (no cluster const row there); any change without `--types`.

## Interface

No new command, flag, field name at row level, refusal or exit code. Without `--types` the output is byte-identical to slice 20 (existing test). With `--types` the row keeps `type` (nine slice 17 keys; a 0xF1 row then `typedef`), then `reading`, `reading_reason`, as in slices 18-20; only their values for 0x50 rows are new.

**Reading shape.**
```
reading = {"form": "cluster", "width": W, "body_width": B,
           "value": {"count": N, "elements": [E, ...]}}
E = {"type_code": c, "type_label": typenames.label(c), "reading": R, "reading_reason": null}
```
`R` is the slice 18-20 shape (`{form, width, body_width, value}`) for a scalar, String, Path; for a Cluster element it is the same cluster shape with `body_width == width`. For a TypeDef element `type_code` is 0xF1 and `R` is the reading at its inner code. `count` is the descriptor's count (equals `len(elements)`). Because a cluster that reads has every element read, an element's `reading_reason` is always null in the output; the key is kept so the next slice can relax all-or-nothing without a shape change. `W` is the bytes consumed; `B` is the body length: `W` (exact) or `W + 1` (zero form).

**Descriptor layout** (M§Layout). Descriptor at `start = parsed.offsets[i]`: `[u2p2 size][u8 flags][u8 code][payload]`, payload = `data[start+field+2 : start+size]` (as `attach_types` :353-355). Cluster payload: `[u2p2 count][count x u2p2 ref]`, then, when `flags & 0x40`, a Pascal label `[u8 L][L bytes]` padded so that `1 + L` is even; the payload must end exactly there (no label bytes without the flag). Refs are 0-based rows of the VCTP flat list. For a 0xF1 descriptor (a row or an element) `_typedef(payload)` gives the inner code; the cluster descriptor is the nested `[u2p2 S][flags][0x50]` after the name parts, and its own payload and flags are used.

**Procedure** `_cluster_row(parsed, flat, body)` returns `(reading, reason)`; the order of reasons is the order of the steps:
1. Plan (structure, depth first, in element order). The cluster at `flat` is level 1. Each descriptor is parsed as above; `typelist.Malformed`, `count > CLUSTER_MAX_ELEMENTS` (64), a ref `>=` the cluster's own flat index (M§Choice (b): all 406 refs point lower, so this also forbids cycles), a label that does not fit, a level above `CLUSTER_MAX_DEPTH` (4) or more than `CLUSTER_MAX_ROW` (256) element objects in the row (cluster elements count, at every level) -> `(None, "cluster-layout")`; a TypeDef element whose `_typedef` fails -> `typedef-layout`. The first structural error ends the plan. A descriptor with no rule is noted and the plan continues.
2. If any element was noted: `(None, "element-unread")`.
3. If `body is None` (longer than `CLUSTER_KEEP` 4096): `(None, "body-too-long")`.
4. Walk the bytes from position 0, elements in order, no padding:
   - `_FORMS` code, width `w`: slice `body[pos:pos+w]`, `_reading(code, slice)`; fewer than `w` bytes left -> `layout-mismatch`.
   - String 0x30: needs 4 bytes, `n = u32 BE`; slice `body[pos:pos+4+n]` (must fit, else `layout-mismatch`), `_string(slice)`.
   - Path 0x32: needs 8 bytes with `PTH0` first, `total = u32 BE at pos+4`; slice `body[pos:pos+8+total]` (must fit, else `layout-mismatch`), `_path(slice)`.
   - Cluster: recurse; its `width` is the bytes it consumed.
   - An element reading whose reason is not null (`boolean-range`, `float-nonfinite`, `layout-mismatch`, `width-mismatch`) ends the walk: the element's reason is the cluster's (M§Slice choice).
5. End: let `used` be the bytes consumed. `used == len(body)` -> exact, `width = body_width = used`. `used == len(body) - 1` and every body byte is 0 -> zero form, `width = used`, `body_width = used + 1` (M§Layout; an empty cluster is body `00`, `width` 0). Otherwise `(None, "layout-mismatch")`. A zero-form body is the same walk on zero bytes, so a String element is 4 zero bytes, a scalar its zero bytes; a Path element has no zero rule (`PTH0` is not zero), so a zero body with a Path element is `layout-mismatch`. (None of the 19 zero-form rows has a Path element: check script, `.session/m/check_zero.py`, element code sets of the 27 all-zero bodies; the 8 other all-zero bodies are the unread rows.)

**Reuse and new code** (`src/lvagent/heapvalues.py`, line numbers of current main; M§Design facts):
- `_reading` :254, `_string` :217, `_path` :229, `_text_item` :210, `_typedef` :281 and `_FORMS` :66 are unchanged and called per element on the exact slice. `_typedef` stays as it is; a new helper `_nested_start(payload)` repeats its name-part skip and returns the offset of the nested descriptor header in the payload (or None), so the cluster payload starts at `nested + field + 2`.
- New constants after `BODY_KEEP` :75: `CLUSTER_KEEP = 4096`, `CLUSTER_MAX_DEPTH = 4`, `CLUSTER_MAX_ELEMENTS = 64`, `CLUSTER_MAX_ROW = 256`. `BODY_KEEP` stays 256.
- `collect` :192: `row["_body"] = bytes(body) if len(body) <= CLUSTER_KEEP else None`.
- `attach_types` :349-363: in the 0xF1 branch, `inner == 0x50` calls `_cluster_row` (the `typedef` key is set first, as today); a direct code 0x50 calls it; every other code passes `body if body is not None and len(body) <= BODY_KEEP else None` to `_reading`, so non-cluster behaviour is unchanged (a 257-byte String is still `body-too-long`, a 257-byte int32 `width-mismatch`).
- `types.notes`, `limits`: `CONST_LIMITS` :42-52 gains at the end the sentence (exact): ` Except for the count, element references and label length of a Cluster descriptor, which are read, a Cluster constant (type code 0x50, or a TypeDef of one) is read as the parser's byte rule of its elements in order, with no padding and with the count taken from the descriptor and the element references and the label length from the nested payload; the label, the element names and the meaning of the cluster are not claimed, and an element without a rule leaves the whole cluster unread.` The last `TYPES_NOTES` entry :59-60 is replaced by its old text followed by `; a Cluster, or a TypeDef whose inner type is a Cluster, is read when every element is one of these or a Cluster (element-unread when one is not, cluster-layout when the descriptor does not fit)` (no new entry; the first five entries unchanged). `limits` stays `LIMITS + ' ' + TYPES_LIMITS + ' ' + CONST_LIMITS`.

## Refusals

No new refusal and no new exit code: the command's refusals (file, sha256, heap, tag, paging, VCTP/DTHP) are those of slice 20. A bad cluster is a field value of `reading_reason`, never a refusal.

| `reading_reason` | when (cluster rows) | status |
|---|---|---|
| `type-unresolved` | the typeid does not resolve | in force |
| `typedef-layout` | the 0xF1 row, or a TypeDef element, payload does not fit | in force |
| `cluster-layout` | step 1 | **new** |
| `element-unread` | step 2 | **new** |
| `body-too-long` | step 3 (body above 4096 B; for non-cluster rows above 256 B) | in force |
| `boolean-range`, `float-nonfinite`, `width-mismatch` | an element's own reason | in force |
| `layout-mismatch` | step 4 short or inconsistent slice, step 5 length | in force |
| `type-not-scalar` | codes with no rule, now excluding 0x50 and 0xF1 with inner 0x50 | in force, narrower |

Precedence: `type-unresolved`, `typedef-layout` (row), then steps 1-5. The 3 big unread bodies (3118, 3228, 3228 B, M§Choice (c)) are `element-unread`, not `body-too-long`. Corpus effect (M§Coverage): `type-not-scalar` 229 -> 171; `element-unread` 16; readings 968 -> 1010 (968 = 896 of slice 19 + 72 of slice 20; M§Coverage's 896 -> 938 omits slice 20).

## Cost bound

Caps (M§Choice (b), (c), M§Slice choice): element nesting `CLUSTER_MAX_DEPTH` 4 levels; `CLUSTER_MAX_ELEMENTS` 64 per cluster; `CLUSTER_MAX_ROW` 256 element objects per row (all levels); body keep `CLUSTER_KEEP` 4096 bytes for cluster rows, `BODY_KEEP` 256 for all others. Corpus maximum: 30 elements, 360 B, 3 levels (M§Coverage); the caps guard only malformed files.

Time: the plan visits at most 256 descriptors and the walk at most 256 elements and 4096 bytes per row; no row is parsed twice. Memory: `_body` holds at most 4096 B for each of at most `MAX_LIMIT` 1000 const rows of a page (4 MB).

Returned JSON of the `reading` of one row at the caps, measured on an object built by hand with the shape above (`.session/m/cost.py`; the product does not exist yet), `json.dumps(indent=2)` (as the CLI prints, `cli.py:576`) and compact (`separators=(",", ":")`):

| shape at the cap | body | indent=2 | compact |
|---|---|---|---|
| 256 Boolean elements | 256 B | 61,815 B | 33,362 B |
| 256 float64 elements (long values) | 2,048 B | 67,449 B | 38,996 B |
| 256 String elements, 12 non-ASCII bytes each (`text` null, `hex`) | 4,096 B | 88,953 B | 46,932 B |
| 256 Path elements, one 3-byte component each | 4,096 B | 111,225 B | 48,980 B |
| 4 levels of 64 elements: 253 Boolean + 3 cluster = 256 objects | 253 B | 95,928 B | 33,431 B |
| 256 Path elements, 4 empty components each | 4,096 B | 178,809 B | 65,876 B |
| 1 Path element of 4,084 empty components, 1 level | 4,096 B | 363,942 B | 94,184 B |
| the same Path element at level 4 | 4,096 B | 757,704 B | not measured |
| 4 levels, 251 Boolean + 1 Path of 3,833 empty components (255 objects), Path at level 4 | at most 4,096 B | 804,764 B | 121,510 B |

Path components are not capped (only elements and bytes are), so the largest shape is one Path of empty components deep in the nesting, not many 3-byte-component Paths. The largest measured row is 804,764 B (indent=2) and 121,510 B (compact; own builder with the product's `_path`, #1415 `cost.txt`, `cost2.txt`); the bound stated is **at most 810,000 B (indent=2) and 125,000 B (compact) per row**, the measured shape being a lower bound of the maximum. The corpus maximum row (30 Path elements, 360 B) adds far less (about 14 KB indent=2 by the same builder's ratio of 466 B per Path element). Output bound of a page: `limit` rows (1 to 1000) times the per-row bound for cluster rows, plus slice 20 rows unchanged. Adversarial worst case is 1000 cluster rows at the cap, about 810 MB indent=2 on one page; it needs a heap with 1000 const rows whose descriptors are such clusters, and `--limit` lowers it. The spec does not add a page byte cap (that would change paging); `## Gaps` names this for the review.

## Tests

[env] tests live in `tests/test_read_heap_cluster_cases.py`, class `ClusterCorpus`, `setUpClass` calls `cases.require_environment()` so the class skips as a whole without `LABVIEW_ENVIRONMENT`. Expected values come from M§ sections or from a test-side walk of the VCTP bytes and the body (own `struct` reads, `u2p2` as `test_read_heap_typedef_cases.py:36`; the product's `_cluster_row` is never called); no pylabview in the tests (the pylabview second method is M§Second method, 0 disagreements).

- K1 counts: 58 rows = 23 direct (type 0x50) + 35 typedef (0xF1, inner 0x50), 43 files, heaps `{"BDHb"}` (M§Coverage, M§Design facts); `reading_reason` counts `{None: 42, "element-unread": 16}`; 16 direct + 26 typedef read; `form == "cluster"` on 42; 23 with `body_width == width`, 19 with `body_width == width + 1` and an all-zero body; zero `layout-mismatch`, `cluster-layout`, `body-too-long`; types.notes and limits carry the new text.
- K2 second method: for every one of the 58 rows a test-side walk (descriptor `count`/refs/label from the VCTP, then the body) gives the consumed bytes, element count, leaf values in order (ints, Booleans, string text, path totals) and the first element without a rule. For the 42 read rows the command's `width`, `value.count`, leaf values equal it; the 16 others are exactly the rows whose walk meets an Array (10), Refnum (5) or Picture (1) element at any depth (M§Second method).
- K3 examples (M§Layout): `actor-framework/Core/ActorFramework/Stop Msg/Do.vi` ref 0, flat 3: count 3, elements Boolean true, int32 0x648, String 14 bytes, `width = body_width = 23`; `.../MessageMakerProvider/_Message Maker/_support/Add Abstract Message Attribute.vi` ref 6, flat 32 (0xF1): two int32 each 1, `width = body_width = 8`, `type.typedef` present.
- K4 shape and caps in the corpus: nesting levels (row cluster = 1): 1 in 50 rows (incl. the empty cluster), 2 in 5, 3 in 3 (M§Coverage), the empty cluster (body `00`, `width` 0, `body_width` 1) reads, elements per row at most 30, the 5 bodies of 360 B (30 Path elements) read, the 3 bodies above 360 B are `element-unread` with `body.hex` null.

[fix] tests live in `tests/test_read_heap_cluster_cli.py` (built files with the helpers of `test_read_heap_typedef_cli.py`), never skip:
- F1 `ClusterFits`: two tests: a direct cluster of Boolean, int32, String (Do.vi bytes of K3) and a typedef cluster of two int32 (the other K3 file); exact output of `reading`, `typedef` key order (`type` keys, `typedef`, then `reading`).
- F2 `ZeroForm`: body `00` for count 0; int32 + Boolean as 6 zero bytes (`width` 5, `body_width` 6); String zero (5 zero bytes); a Path element in a zero body -> `layout-mismatch`; a nonzero last byte -> `layout-mismatch`.
- F3 `Reasons`: `element-unread` (Array element; a Cluster element holding a Refnum), `cluster-layout` (count 65; ref equal to and above the own index; label longer than the payload; flags without 0x40 and payload bytes left; 5 levels), `typedef-layout` (TypeDef element with a short payload), element reasons (`boolean-range` byte 2, `float-nonfinite` float32 NaN), `layout-mismatch` (short body, trailing byte, String length past the end, Path total past the end), precedence (`element-unread` with a 5000 B body; `body-too-long` for a readable cluster of 4097 B).
- F4 `Caps`: two tests: boundary values read (4 levels, 64 elements per cluster, 256 elements in a row as 4 x 64, body of exactly 4096 B) and the first value past each refuses with the stated reason (65, 257, 5 levels, 4097 B); the returned `reading` of the worst shape (4 levels, 251 Boolean + 1 Path of 3,833 empty components at level 4, body at most 4096 B) is at most 810,000 B indent=2 and 125,000 B compact.
- F3 also asserts slice 20 values for non-cluster codes: a 257-byte String `body-too-long`, a 257-byte int32 `width-mismatch`, 0x70, 0x40, 0x53 rows `type-not-scalar`.
- F5 `NotesAndLimits`: the new `CONST_LIMITS` sentence and last note text; `limits` formula.
- F6 `Docs`: `docs/product/cli.md` last heading is `## Reading slice 21: cluster constants` and the section names `cluster`, `element-unread`, `cluster-layout`, `CLUSTER_KEEP`, `No LabVIEW`.
- F7 `NoPylabview`: a child process runs the command and `pylabview` is not in `sys.modules` (pattern of `test_read_heap_constants_cli.py:470-475`).

That is 4 [env] tests in 1 class (K1-K4) and 9 [fix] tests (F1 2, F2 1, F3 1, F4 2, F5-F7 1 each); the totals below use these numbers, and any other count changes them by the same rule.

**C11** (`test_read_heap_constants_cli.py:490-509`, `SuiteWithoutEnvironment`): the child runs `unittest discover -s tests` without `LABVIEW_ENVIRONMENT`. Rule, starting from Ran 905, skipped 78 (slice 20, current main): `s` = number of classes with `setUpClass` in the `*_cases.py` files named in the test, `f` = number of test methods in the `*_cli.py` files named. Add after :506:
`s += _count(REPO / "tests" / "test_read_heap_cluster_cases.py", with_set_up_class=True)` and `f += _count(REPO / "tests" / "test_read_heap_cluster_cli.py")`. The constants stay `73` (:507) and `865` (:509): today `s` = 5 (78 = 73 + 5) and `f` = 40 (905 = 865 + 40); after the slice `s` = 6 and `f` = 49. Expected totals:

| run | Ran | skipped |
|---|---|---|
| without the environment (C11 child) | 905 + 9 = **914** | 78 + 1 = **79** (`OK (skipped=79)`) |
| with the environment (961 today) | 961 + 4 + 9 = **974** | 0 (`OK`) |

(An [env] class skipped in `setUpClass` adds one skip and no tests to Ran; with the environment its 4 tests run.) The tests of existing files that change are in `## Files`.

## Files

Closed list. Anything not named is unchanged, including `src/lvagent/typelist.py`, `src/lvagent/cli.py`, `benchmark/protocol.md`, every command, field, refusal and exit code.

Product and docs:
- `src/lvagent/heapvalues.py`: `_cluster_row`, `_nested_start`, the four constants, `collect` :192, `attach_types` :349-363, `CONST_LIMITS` :42-52, last `TYPES_NOTES` entry :59-60.
- `docs/product/cli.md`: new last section `## Reading slice 21: cluster constants` after :750-766 (shape, reasons, caps, `limits`/`notes`, No LabVIEW, spec and measurements links).

New tests: `tests/test_read_heap_cluster_cases.py` ([env]), `tests/test_read_heap_cluster_cli.py` ([fix]).

Existing tests that change (found by Grep of `type-not-scalar`, `headings[-`, `CONST_LIMITS`, `NOTES`, `LAST_NOTE`, 968/896/229 in `tests/`):
- `test_read_heap_constants_cases.py`: :30-31 comment unchanged (it describes `READ_CODES`/`NOT_SCALAR`, 896 + 301 = 1197 rows, which do not change); :215 `(968, 357, 145)` -> `(1010, 380, 164)` (23 exact, 19 zero form; the loop counts cluster rows, which are not in `STRING_PATH`); :217 `type-not-scalar` 229 -> 171; :218 `reasons[None]` 968 -> 1010; :219 `states` `(456, 512)` -> `(459, 551)` (of the 42 read rows 3 are `decoded`, 39 `raw`; `.session/m/check_zero.py`). Unchanged: :212-214 (counts by type code), :253 `(191, 239)` and `PYLABVIEW_CODES` :37 (pylabview has no cluster value, so `wanted[0]` is None and cluster rows are skipped), :269 `MAX_PER_FILE * 850` (the 51-row file has 3 typedef rows of 4 B bodies; the implementer re-runs E4).
- `test_read_heap_strings_cases.py`: :182 `MAX_PER_FILE * 850` unchanged for the same reason as constants :269; :25 add `CLUSTER_READINGS = 42`; :97 `968` -> `1010`; :98 add `+ CLUSTER_READINGS`; :106 `type-not-scalar` 229 -> 171; :107 `states` `(456, 512)` -> `(459, 551)`. :104 `(0, 0)` for `layout-mismatch`/`body-too-long` unchanged.
- `test_read_heap_typedef_cases.py`: :22 `FORMS` add `"cluster": 26`; :79 `{None: 72, "type-not-scalar": 35}` -> `{None: 98, "element-unread": 9}`; :80-81 the 72/35 readings -> 98/9; :21 `INNER_CODES` unchanged (counts inner codes, 0x50: 35 still holds); :20 comment "the 72 that are read" -> "the 98 that are read"; :141-155 (T4): :142 `if reading is None or reading["form"] == "cluster":` (the 26 cluster readings would reach :146 `{"uint16": 2, "int32": 4}[reading["form"]]` and raise KeyError; body hex is null for the 360 B bodies, :145), :155 `(107, 72)` unchanged.
- `test_read_heap_typedef_cli.py`: `got[3]`, `got[4]` :128-129 (inner 0x50 with `bytes(300)` and `b"\x00"`; `typedef(parts, inner=0x50)` :36-39 builds the nested payload `bytes(4)`, count 0, label length 0 and 1 pad byte, a valid empty cluster) -> :128 `(None, "layout-mismatch")` (body 300 B, consumed 0), :129 `({"form": "cluster", "width": 0, "body_width": 1, "value": {"count": 0, "elements": []}}, None)`; `got[5]` :130 (inner 0xF1) and :107 (inner 0xEE) stay `type-not-scalar`; :27 `LAST_NOTE` and :252-254 notes assertions -> the new last note text; :269 `headings[-1]` -> `[-2]`; :257-258 `CONST_LIMITS` read from the module, unaffected; :255 `endswith(" " + NEW_SENTENCE)` fails because the slice 21 sentence now follows it -> `self.assertIn(" " + NEW_SENTENCE + " ", result["limits"])`.
- `test_read_heap_strings_cli.py`: :28 `CONST_LIMITS` copy (to its closing parenthesis) gets the new sentence (used :250-251); :39 `LAST_NOTE` (used :247-248) -> new text; :193-194 the 0x50 case of S6 (`self.readings(0x50, [b"\x00"])`, a fixture without a cluster payload) -> `cluster-layout`, :194 `self.assertEqual(got, [(None, "type-not-scalar")] * 2 + [(None, "cluster-layout"), (None, "type-not-scalar")])` (order 0x70, 0x40, 0x50, 0x53); :189 (a non-0x50 code) unchanged; :287 `headings[-2]` -> `[-3]`.
- `test_read_heap_constants_cli.py`: :47 `CONST_LIMITS` copy (to its closing parenthesis) (used :191, :417-418 `endswith`/`startswith`) gets the new sentence; :37-44 `NOTES` :37 (used :414) last entry -> new text; :260-262 (0x70) unaffected; :406 (`0x70` at index 3) unaffected; :437 `headings[-3]` -> `[-4]`; :506-509 C11 as in `## Tests`.
- `test_read_heap_types_cli.py`: :32 `NOTES` last entry, the text at :39 (used :151) -> new text; :292 `headings[-4]` -> `[-5]`.

## Gaps

- The check scripts `.session/m/check_zero.py` and `.session/m/cost.py` are not committed (`.session/` never is); their results are quoted above and the test-side walk of K2 re-derives the counts.
- No LabVIEW run: nothing here is LabVIEW's reading of a cluster constant, of its label, of element order in the front panel, or of its value. A reading is the parser's byte rule checked against pylabview 5f20e23d's `DataFillCluster` on the 42 read rows (M§Second method, owner-accepted method #1086), not LabVIEW's meaning.
- The 16 unread rows stay unread; pylabview's `DataFillTypeDef` raises `NameError` on one cluster row and its Array fill fails on two (M§Second method), so a test-side walk, not pylabview, is the second method for Arrays.
- TypeDef elements whose inner type is a Cluster: the corpus has 4 rows with 7 TypeDef elements, all with inner Cluster; K2 covers them, F3 fixtures cover the same helper.
- Not measured: a Path element in a zero-form body (no corpus instance; refused by rule); FPHb (no cluster const row).
- Open decision for the review: the output of a page at `--limit 1000` is bounded only by the per-row bound times the rows (`## Cost bound`); a page byte cap is not specified because it would change paging.
- `CLUSTER_MAX_*` are guards chosen from the corpus maximum (30 elements, 3 levels), not from LabVIEW limits.
- Next candidate: slice 22, Array (0x40) bodies as cluster elements and rows (17 elements, 10 unread rows, 37 direct const rows per the slice 20 digest; sizes up to 3,228 B need a `CLUSTER_KEEP` decision), then Refnum 0x70 (128 rows, 5 unread clusters), Picture 0x33 (1), LVVariant 0x53 (6).
