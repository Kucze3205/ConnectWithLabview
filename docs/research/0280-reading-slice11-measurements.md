# Reading slice 11: measurements for the uid reference spec (iteration 0280, task #1247)

Spec: `docs/research/0280-reading-slice11-spec.md`. Repository HEAD when measured: `0680a8ed`; Python 3.14.4. No LabVIEW was run: every statement is about bytes and a parser's framing, not LabVIEW behaviour. Prototype scripts and raw listings were kept outside git (`.session/m/`, `.session/artifacts/`: `scan-refs.jsonl`, `resolve-*.txt`, `pairs.txt`, `bench.out`); the numbers below are reproducible with the method of each section. The corpus is the one of slice 9 (451 files = 442 under `actor-framework/` and `pylavi/` of `LABVIEW_ENVIRONMENT` + the 9 owner fixtures; 902 heaps; entries 639,958 `BDHb` + 497,172 `FPHb`, equal to slice 9's sums).

## 1. Pinned inputs

| Input | sha256 |
|---|---|
| `docs/research/poc/pair/fixtures/pins.json` | `44bd3e1e00ce87c16d1eecaccba0b32ca8533d213323f3f30c14024d922779e0` |
| `docs/research/poc/pair/fixtures/authoring.md` | `78fa8be7a97869a346f56fad4627a58c8132fa9788e6f1f7da539987f0b011ee` (= the `authoring.sha256` of `pins.json`) |
| `docs/research/poc/LVheap-source.txt` (pylabview 5f20e23d `LVheap.py`) | `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0` |
| `src/lvagent/heapread.py` | `a1f77219124abd623712cbca3a518e6559dc13c97a1a05cbd33f979a3a28c58e` |

Owner files: the file sha256 values are those of `pins.json` (eight files); `constant-1-separate-control.vi` is not pinned (`authoring-532.md`) and is read by path only.

## 2. What the pinned parser says about uids (source of the rule)

`LVheap-source.txt` names the attribute (`SL__uid = -3`, `:107`; `SL_SYSTEM_ATTRIB_TAGS` `:105-110`) and reads attribute pairs generically (`parseRSRCData` `:1489-1538`; the name lookup `:2714-2722`). **No function of the pinned source resolves, indexes or checks a uid** (the only other uses of `SL_SYSTEM_ATTRIB_TAGS` are the class lookup `:2653-2654`, `:2766`, `:2773`). The tags `OF__ddoUID` (`:1395`), `OF__ThralledTunnelUID` (`:725`), `OF__sCStNGuid` (`:511`) are names of body-carrying tags, not of the attribute. So the rule of the spec is **derived from the corpus here**, not from upstream: it is the parser's reading of a regularity, nothing more.

## 3. Rule evidence: attribute −3 by scope (all 902 heaps)

Attribute −3 occurs on 182,818 pairs (slice 9: 182,818). By scope of the carrying entry:

| Heap | `open` with −3 (definitions) | `leaf` with −3 (references) | `close` with −3 |
|---|---:|---:|---:|
| `BDHb` | 87,365 | 52,703 | 0 |
| `FPHb` | 37,593 | 5,157 | 0 |
| sum | 124,958 | 57,860 | 0 |

(124,958 + 57,860 = 182,818.) Every `leaf` with −3 has **no body** and **no other attribute** (`size_spec` 0, one pair: 0 exceptions in 57,860). −3 values are integers 0..9,334, none negative, none of the extended 6-byte form (`value` ≥ 32,767: 0). The leaf tags are 34 distinct names (not only `SL__arrayElement`): `BDHb` `SL__arrayElement` 43,086, `OF__dco` 7,285, `OF__dcoAgg` 568, `OF__attachment` 411, `OF__caseSelDCO` 324, `OF__lpTunDCO` 302, `OF__rsrDCO` 124, `OF__loopLimitDCO` 115; `FPHb` `SL__arrayElement` 3,593, `OF__ConnectionDCO` 1,564. The same tag is both: `OF__dco` is an `open` definition with a uid (`constant-1-normal` `BDHb` entry 34, uid 118) and a `leaf` reference (entry 13, uid 68). So **the rule is the scope, not the tag**.

Parents of the leaves (innermost open entry name, `BDHb`, top): `OF__termList` 28,854; `SL__arrayElement` 9,137; `OF__nodeList` 3,655; `OF__zPlaneList` 3,058; `OF__dcoList` 2,480; `OF__tunnelList` 2,224; `OF__permDCOList` 2,006; `OF__ddoList` 493. `FPHb`: `OF__ddoList` 3,593 and `SL__arrayElement` 1,564. 837 of 902 heaps have at least one reference. Largest per heap: 1,705 references, 2,208 definitions.

Attributes −5 (`elements`, a count) and −6 (`index`) are not references: −5 values equal the number of following `SL__arrayElement` children in the fixtures (`OF__zPlaneList -5=2` has two children, `constant-1-normal` entries 3-5); −4 does not occur.

## 4. Coverage (method 1: `heapread.walk` scan; same file set as slice 9)

| | `BDHb` | `FPHb` |
|---|---:|---:|
| heaps | 451 | 451 |
| definitions (open with −3) / distinct uids | 87,365 / 87,365 | 37,593 / 37,593 |
| **duplicate uids** (a uid on 2 or more open entries) | **0** | **0** |
| references (leaf with −3) | 52,703 | 5,157 |
| **resolved** (same heap) | 50,968 | 5,157 |
| **unresolved** | 1,735 | 0 |
| of the unresolved: the uid is defined by an open entry of the **other heap of the same file** | 1,712 | 0 |
| of the unresolved: defined in neither heap | 23 (in 6 `BDHb` heaps, e.g. `Add Actor.vi` 6) | 0 |
| forward references (target index greater than the leaf's) | 9,746 | 3,593 |
| heaps with an unresolved reference | 399 | 0 |

Unresolved `BDHb` leaves by tag: `OF__dco` 1,679, `OF__ddo` 33, `SL__arrayElement` 23 (the 23 are the "neither" ones). Forward references are 9,746 of 52,703 (18.5%) and 3,593 of 5,157 (69.7%): a resolver cannot stream in one pass; it needs the full definition table (or a second pass).

## 5. Second method: JSON of `read-heap-tree`

An independent scan: for each of the 451 files, `heapread.read_heap_tree` with the file's sha256, pages of `--limit 1000` until `next_offset` is `null`, `json.loads(json.dumps(...))` of each page, counting only from the JSON fields (`scope`, `attributes[].id`, `attributes[].value`); it does not call `walk`. Result: 902 heaps, 7.5 s; per heap the six numbers (definitions, distinct uids, duplicate uids, references, resolved, unresolved) equal method 1 in **902 of 902 heaps (0 mismatches)**; sums 124,958 / 124,958 / 0 / 57,860 / 56,125 / 1,735.

## 6. Owner fixtures (entry indexes are `index` of `read-heap-tree`)

### 6.1 `add-normal.vi` (authoring: I32 controls `x` upper and `y` lower Add input, Add, I32 indicator `result`)

`BDHb` 163 entries, 19 definitions, 13 references (every reference: index, uid → target index, owner = innermost open entry):

| Ref entry | uid → target | Target (tag, class) | Owner |
|---|---|---|---|
| 47, 48, 49 | 179 → 97, 115 → 76, 75 → 55 | `SL__arrayElement`, class 22 `SL__fPTerm` | `OF__zPlaneList` (3) |
| 123 | 285 → 4 | class 47 `SL__prim` | `OF__nodeList` (51) |
| 128, 137, 146 | 291 → 7, 294 → 21, 297 → 30 | class 21 `SL__term` | `OF__termList` of a signal (class 23 `SL__signal`, entries 126, 135, 144) |
| 129, 138, 147 | 179 → 97, 115 → 76, 75 → 55 | class 22 `SL__fPTerm` | the same three `OF__termList` |
| 57, 78, 99 | 73, 113, 177 → **unresolved** | `OF__dco` leaves (tag 48), children of `fPTerm` 55, 76, 97 | the `fPTerm` itself: 55, 76, 97 (path of entry 57: 0, 1, 51, 52, 54, 55) |

`FPHb` 551 entries, 38 definitions, 3 references: entries 6, 7, 8 (owner `OF__ddoList`, entry 5): uid 73 → 382, 113 → 234, 177 → 85 (class 18 `SL__fPDCO`), i.e. exactly the three uids unresolved in `BDHb`. Reading: 3 front-panel terminal entries (55, 76, 97), 1 primitive node (4, uid 285) with 3 term entries (7, 21, 30), 3 signals each listing one primitive term and one front-panel terminal: 7↔97, 21↔76, 30↔55. This is the author's description in counts (3 controls/indicator, 1 Add, 3 wires). A **position cross-check, not a product feature** (int16 big-endian rectangle read from each entry's `OF__bounds` body, top,left,bottom,right; an unverified reading): `fPTerm` 55 (309,248,347,286) upper left, 76 (382,246,420,284) lower left, 97 (348,382,386,420) right; the `prim` (352,313,384,345) lies between. So the pairing x = 55 (wire to term 30), y = 76 (term 21), result = 97 (term 7) agrees with "x upper, y lower, result the indicator"; which terminal is an input is not claimed.

`subtract-normal.vi`: the reference list as (entry → target entry) is **identical** to `add-normal` in both heaps (sha of the list equal; the uids differ: 11 uid-only rows, slice 10 M§3). `add-separate`: same list; `subtract-separate` `BDHb` 161 entries: every index shifts by −1 (refs at 46, 47, 48, 56, 77, 98, 122, 127, 128, 136, 137, 145, 146, targets 96, 75, 54, -, -, -, 4, 7, 96, 75, 21, 54, 30), 13 references, 3 unresolved; `FPHb` list equal for all four.

### 6.2 `constant-1-normal.vi` (authoring: I32 constant 1 wired to one I32 indicator)

`BDHb` 133 entries, 13 definitions, 5 references: entries 4 (uid 124 → 32, class 21 `SL__term`) and 5 (70 → 11, class 22 `SL__fPTerm`) in `OF__zPlaneList` (3); entry 13 (`OF__dco`, uid 68, owner `fPTerm` 11) **unresolved**; entries 117 (124 → 32) and 118 (70 → 11) in the `OF__termList` (116) of the only signal (entry 115, class 23, uid 106). `FPHb` 252 entries, 20 definitions, 1 reference: entry 6 (uid 68 → 83, class 18 `SL__fPDCO`, owner `OF__ddoList` 5). Reading: 1 node (entry 8, class 29) holding the front-panel terminal 11 and the term 32; 1 signal joining 32 and 11; the `fPTerm` 11 points (uid 68) to one front-panel object (`FPHb` entry 83): one indicator. The constant value body `00000001` is entry 105, a descendant of the resolved target 32 (open 32, close 107). Matches "one constant wired to one indicator" in counts. `constant-2-normal`: same, indexes after the inserted entry shift +1 (references at 4, 5, 13, 118, 119; slice 10 M§3 puts the inserted entry at right index 53, the value at 106), 1 unresolved; `FPHb` list equal. `constant-1-separate`, `constant-2-separate`, `constant-1-separate-control`: same lists as `constant-1-normal`/`-2-normal` (per-file sha of the list in `pairs.txt`).

| File | `BDHb` entries/definitions/refs/unresolved | `FPHb` entries/definitions/refs/unresolved |
|---|---|---|
| add-normal, subtract-normal | 163 / 19 / 13 / 3 | 551 / 38 / 3 / 0 |
| add-separate | 163 / 19 / 13 / 3 | 550 / 38 / 3 / 0 |
| subtract-separate | 161 / 19 / 13 / 3 | 550 / 38 / 3 / 0 |
| constant-1 (normal, separate, control) | 133 / 13 / 5 / 1 | 252 / 20 / 1 / 0 |
| constant-2 (normal, separate) | 134 / 13 / 5 / 1 | 252 / 20 / 1 / 0 |

## 7. Cost at slice 9's cap (2,000,000 entries; `heap-entry-limit`)

Prototype of the one-pass algorithm of the spec (`walk`; dict uid → first index and count; `array('q')` of reference uids; a stack of open indexes; the page window copies `stack[-64:]`), CPython 3.14.4, a fresh process per run with the heap read from a file (RSS counted after the heap bytes are loaded; `ru_maxrss`). Shapes obey the 16 MiB heap bound (6-byte uid values):

| Shape | Heap bytes | Entries | `walk` only | + references (time / peak RSS) |
|---|---:|---:|---:|---|
| A: 100,001 definitions, 1,500,000 references | 16,200,012 | 1,700,002 | 1.64 s / 35 MB | 2.07 s / 61 MB |
| B: 900,001 definitions, 190,000 references | 12,700,012 | 1,990,002 | 1.46 s / 32 MB | 1.76 s / 134 MB |
| C: 900,000 nested opens (100,000 with uid), 100,000 references at the bottom | 5,400,004 | 1,900,000 | 1.05 s / 128 MB | 1.36 s / 172 MB |

The references add 0.3-0.5 s and 26 (A), 102 (B) and 44 MB (C) of peak RSS over `walk` itself (B: one dictionary entry per definition, about 110 bytes each); no new cap or refusal is needed. Memory is O(definitions + references + depth) with 8 bytes per reference and one dictionary entry per definition. The largest corpus heap (14,591 entries) is below the noise of this measurement (slice 9: 0.04 s).

## 8. Output bound

The largest row the caps allow, nested as `json.dumps({"heap_refs": {"references": {"references": [row]}}}, indent=2)` (every integer −2147483648 or 7 digits, 38-character names, `target` and `owner` with all keys, a 64-index `path`): **2,405 bytes**; the spec's bound is 2,500 per row, a default page (200) at most 506,000 bytes and a page of 1000 at most 2,506,000 (6,000 = envelope margin, as slice 10). The measured `path` limit 64 is above the corpus maximum depth of a reference (34 `BDHb`; slice 9 max depth 36 / 25).
