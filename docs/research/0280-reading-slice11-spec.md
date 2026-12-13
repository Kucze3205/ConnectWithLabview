# Reading slice 11: uid references inside one heap (`read-heap-refs`)

Iteration 0280, task #1247 (researcher). Measurements: `docs/research/0280-reading-slice11-measurements.md` (cited as **M§n**). Builds on slice 9 (`docs/research/0270-reading-slice9-spec.md`) and slice 10 (`docs/research/0274-reading-slice10-spec.md`; its gaps G2, G5). No product code was written; no LabVIEW was run.

## Scope

**Problem.** `read-heap-tree` lists every entry with its attribute −3 (`uid`) but resolves nothing (slice 9 G4; slice 10 G2: "a uid referenced elsewhere (the `arrayElement` leaves) is not resolved"). An agent that must "explain a VI's computation and execution dependencies" (`goal/goal.md:27`, `docs/research/0258-reading-direction.md:7,13`) has to know which entry is the node, which are its terms, and which signal lists which terms.

**Finding (M§3-M§4).** In the 902 corpus heaps a **`leaf` entry carrying attribute −3 is a reference to the uid defined by an `open` entry carrying the same −3 in the same heap**. 182,818 attribute −3 pairs split exactly into 124,958 on `open` entries (definitions, 0 duplicate uids), 57,860 on `leaf` entries (references, no body, no other attribute) and 0 on `close` entries. 56,125 of the 57,860 references resolve in their own heap (97.0%); of the 1,735 that do not, 1,712 are defined in the other heap of the same file and 23 in neither (M§4). The rule is a regularity of the corpus: the pinned pylabview `LVheap.py` names the attribute (`SL__uid = -3`, `:107`) and has no code that resolves it (M§2).

On the owner fixtures the resolved references give the diagram structure (M§6): `add-normal` `BDHb` has 3 front-panel terminal entries (55, 76, 97), 1 primitive node entry (4) with 3 term entries (7, 21, 30) and 3 signal entries (126, 135, 144), each signal listing one term and one front-panel terminal; `constant-1-normal` has 1 node entry (8) with a front-panel terminal (11) and a term (32), and 1 signal (115) listing both. These are the counts of the author's descriptions (`authoring.md`: x, y, Add, result; constant 1 and one indicator).

**One slice, one command.** `read-heap-refs` lists the references of **one heap** and says for each whether the same heap defines the uid. Smaller than a full "explain": no body decoding, no join of the two heaps (each call is one heap; 1,712 `BDHb` references need `FPHb`, named in `## Gaps`), no pairs of commits (slice 10 G5, not measured here).

## Interface

CLI form as slices 5-10: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent read-heap-refs FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--offset N] [--limit N]
```

`--heap` required and exact (`bdhb`, `BDHc` and any other value are `usage`). `--offset` (integer ≥ 0, default 0) and `--limit` (1..1000, default 200) page `references.references` only; every other field is complete on every page. No `--case`, `--locator`, `--under`, `--member-*`, `--expect-left-sha256` (each `usage`, exit 1; the subparser must not reuse `_add_paging`, which adds `--under`). The file is opened read-only, read once, never written, no temporary file, no network; no import of pylavi, pylabview or `inspect_vi`.

### Check order (first failing check decides)

Steps 1-9 are slice 9's, unchanged and through the same code (`os.lstat`, 16 MiB, read and hash, `family.detect_rsrc_read`, expected hash, `rsrcread.parse`, block selection, `heapread.decompress`). Step 10: **one pass** over `heapread.walk(h)` (slice 9's framing: `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit`; first failing entry decides, a refusal carries no partial list). Step 11: the summary and the page are built from the collected tables; it cannot fail.

### The reading (the rule, fixed)

Over the entries of one heap, in heap order:

1. **definition**: an `open` entry with at least one attribute pair of id −3. Its uid is the value of the last such pair (the upstream attribute dict keeps the last; 0 repeated ids in the corpus).
2. **reference**: a `leaf` entry with at least one pair of id −3; uid as above. The tag is not used (the same tag, e.g. `OF__dco`, is both a definition and a reference in `constant-1-normal`, M§3); a leaf with a body or other attributes is still a reference (0 such leaves in the corpus).
3. A `close` entry never defines or refers (0 carry −3), and an `open` or `leaf` without −3 takes no part.
4. The **target** of a reference is the definition with the equal uid in the same heap, the one with the lowest index when several (`definitions` says how many). No target: `unresolved`. A target may come after the reference (forward: 9,746 of 52,703 in `BDHb`, 3,593 of 5,157 in `FPHb`), so the pass collects before it resolves.
5. The **owner** of a reference is the innermost open entry enclosing it (the entry whose `close` follows); `path` is the indexes of the enclosing open entries from the outermost, only the **last 64** of them.

The result names this the parser's reading of attribute −3. It does not say what an entry means in LabVIEW, which end of a wire is a source, or in what order anything runs.

### Result object

Slice 1's 16 fields plus one field, **`heap_refs`** (17 fields), `null` unless `status` is `read` (the mechanism of slices 5-10: `xmlread.new_result(..., heap_refs=False)`). `values` `[]`, `case` `null`, `version_declaration` as slice 5, `native.*` the seven `unexecuted` keys (`save_version` `unverified`), `overall_reading` `unverified`, `gap` `null` on success, `message` "heap uid references listed as computed; see limits", `limits` = "No LabVIEW was run. The references are the parser's reading of attribute -3: a leaf entry that carries a uid and the open entry of the same heap that carries the same uid, as bytes. A reference not found in this heap may be defined in the other heap or nowhere. No wire direction, execution order, data type or behaviour is claimed, and no body is decoded." (tests assert `the parser's reading`, `not found in this heap`, `No wire direction`).

`heap_refs` has the keys, in this order:

- **`selected`**, **`block`**, **`save_versions`**, **`compression`**: as slice 9 (`heapread.select_block`, `rsrcread.save_versions`).
- **`framing`**: `heap_bytes`, `heap_sha256`, `entries`, `end_offset`, `max_depth`, `balanced` (always `true`), equal to the same keys of `read-heap-tree` (T1).
- **`names`**: `{"source": "pylabview 5f20e23d", "source_file": "LVheap.py", "source_sha256": "379d6645…a7f0", "note": "labels as defined in the pinned source; not verified LabVIEW names"}` (`heapnames` constants, as slice 9).
- **`rule`**: the fixed strings `{"definition": "open entry with attribute -3", "reference": "leaf entry with attribute -3", "match": "same attribute -3 value in the same heap, lowest entry index", "reading": "parser's reading, not LabVIEW dataflow"}`.
- **`summary`**: `definitions` (open entries with −3), `distinct_uids`, `duplicate_uids` (uids defined by two or more open entries), `references`, `resolved`, `unresolved`, `ambiguous` (resolved references whose target has `definitions` > 1). `references` = `resolved` + `unresolved`; `definitions` ≥ `distinct_uids`.
- **`references`**: `total_references`, `offset`, `limit`, `returned`, `next_offset` (`null` after the last page), `path_limit` (64), `references` (the rows).

A **row** (keys in this order; one per reference in heap order):

| Key | Meaning |
|---|---|
| `ref` | 0-based position among the references (the paging unit) |
| `index`, `offset`, `depth` | entry number, heap offset of its 2-byte header, number of open entries enclosing it (slice 9 meanings) |
| `tag`, `name` | as slice 9 (`name` `null` when unnamed) |
| `uid` | the −3 value, a signed integer |
| `state` | `resolved` or `unresolved` |
| `target` | `null` when unresolved, else `{"index", "offset", "tag", "name", "class", "class_name", "definitions"}`: the defining open entry; `class` is its last −2 value or `null`, `class_name` the slice 9 `value_name` (`null` when none); `definitions` the number of open entries with this uid (1 in the whole corpus) |
| `owner` | `null` at depth 0, else `{"index", "tag", "name", "class", "class_name"}` of the innermost open entry |
| `path`, `path_depth`, `path_truncated` | indexes of the enclosing open entries, outermost first, the last 64 at most; `path_depth` = `depth`; `path_truncated` = `depth` > 64 |

Example (`add-normal.vi` `BDHb`, row `ref` 8, M§6.1): `index` 129, `uid` 179, `state` `resolved`, `target` `{"index": 97, "tag": -6, "name": "SL__arrayElement", "class": 22, "class_name": "SL__fPTerm", "definitions": 1, …}`, `owner` `{"index": 127, "name": "OF__termList", …}`, `path` `[0, 1, 125, 126, 127]`.

### Output bound

The largest row the caps allow, nested as `{"heap_refs": {"references": {"references": [row]}}}` with `indent=2`, is **2,405 bytes** (M§8). Bound: **2,500 bytes per row**; a default page (200) at most 200 × 2,500 + 6,000 = **506,000 bytes**, a page of 1000 at most **2,506,000** (6,000 = envelope margin; T12 checks real stdout).

## Refusals

Slice 5 and 9 reasons and exit codes are reused unchanged: `usage` and `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash` 2, `file-too-large` 2, `rsrc-*` of slice 5, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit` (exit 2). `usage` also covers a missing `--heap` or `--expect-sha256`, a bad hash form and bad paging. **No new reason.**

Not refused: unresolved references, forward references, a duplicate uid, a leaf with −3 and a body, `--offset` past the end (0 rows, `next_offset` `null`), a heap without any −3 (0 references: 65 of 902 corpus heaps).

## Cost bound (measured, M§7)

One `walk` pass; dictionary of definitions, `array('q')` of reference uids, a stack of open indexes, a page window; the final resolution is one lookup per reference. Slice 9's cap of 2,000,000 entries is kept (`heap-entry-limit`). Measured at the cap, CPython 3.14.4: three shapes of 1.7-2.0 million entries (1.5 million references; 900,001 definitions; 900,000-deep nesting) take 1.36-2.07 s against 1.05-1.64 s for `walk` alone, peak RSS 61-172 MB. Linear in entries, no quadratic step (the stack copy is limited to 64 indexes and only for the page window). The largest corpus heap is far below this. T13 is a guard, not a measurement; re-measure at implementation, and if the product exceeds 1 GB at 2,000,000 entries the cap must be lowered in a later spec, not silently.

## Tests

Run with `python3 -B -m unittest discover -s tests`, stdlib only. **[env]** tests need `LABVIEW_ENVIRONMENT` and `self.skipTest(...)` as a whole when it is unset or a pinned hash differs; **[fix]** tests use in-repo files and synthetic bytes and never skip. Expected values come from M and from a test-side second method (a scan of `read-heap-tree` pages, written in the test), never from the command's own output. Owner files by `pins.json`; synthetic heaps with `tests/heap_support.py` (root `open` entry, `heap_support.entry(scope, tag, attrs=...)`). Row triples are `(entry, uid, target)`.

| # | Test | Exact expected |
|---|---|---|
| T1 | **[fix]** envelope and framing | 17 fields, `heap_refs` keys in order, `values` `[]`, `case` `null`, `native.*` `unexecuted`, the three `limits` phrases, in `read`, `usage` and refusal results (`heap_refs` `null` there); for the 9 owner files × 2 heaps `framing` equals the same keys of `read-heap-tree` and `rule` equals the strings above |
| T2 | **[fix]** `add-normal.vi` `BDHb` (M§6.1) | `summary` 19 / 19 / 0 / 13 / 10 / 3 / 0 (definitions, distinct, duplicate, references, resolved, unresolved, ambiguous); rows in order: (47,179,97) (48,115,76) (49,75,55) all owner 3, path `[0,1,3]`; (57,73,`unresolved`) owner 55, path `[0,1,51,52,54,55]`, depth 6, tag 48 `OF__dco`; (78,113,−) owner 76; (99,177,−) owner 97; (123,285,4) owner 51, target class 47 `SL__prim`; (128,291,7) owner 127, target class 21 `SL__term`; (129,179,97) owner 127, path `[0,1,125,126,127]`; (137,115,76) owner 136; (138,294,21) owner 136; (146,75,55) owner 145; (147,297,30) owner 145; targets 97, 76, 55 `SL__fPTerm` (22), `definitions` 1 on all |
| T3 | **[fix]** `add-normal.vi` `FPHb` and the join | `summary` 38 / 38 / 0 / 3 / 3 / 0 / 0; rows (6,73,382) (7,113,234) (8,177,85), owner 5 `OF__ddoList`, path `[0,1,5]`, target class 18 `SL__fPDCO`, `offset` of entry 6 = 47; the three uids unresolved in T2 are exactly the `uid`s of these rows (a test-side join of two commands) |
| T4 | **[fix]** `constant-1-normal.vi` (M§6.2) | `BDHb` `summary` 13 / 13 / 0 / 5 / 4 / 1 / 0, rows (4,124,32) (5,70,11) owner 3; (13,68,−) owner 11, path `[0,1,7,8,10,11]`; (117,124,32) (118,70,11) owner 116, path of 118 `[0,1,114,115,116]`; `FPHb` 20 / 20 / 0 / 1 / 1 / 0 / 0, row (6,68,83) class 18; target 32 has class 21, 11 class 22; `constant-2-normal` `BDHb` rows at 4, 5, 13, 118, 119 with the same targets 32, 11, −, 32, 11 |
| T5 | **[fix]** owner pairs | for the eight pinned files × 2 heaps `summary.definitions`, `references` and `unresolved` as the table of M§6.2; the (entry → target) lists of `add-normal`, `subtract-normal`, `add-separate` are equal in both heaps while the `uid`s of `subtract-normal` differ; `subtract-separate` `BDHb` rows at 46, 47, 48, 56, 77, 98, 122, 127, 128, 136, 137, 145, 146 with targets 96, 75, 54, −, −, −, 4, 7, 96, 75, 21, 54, 30 |
| T6 | **[fix]** scope not tag, forward, unresolved | root open, leaf tag 172 uid 9 (before its definition), open tag 172 uid 9 closed, leaf tag 172 uid 9, leaf uid 77 (undefined), leaf without −3: 3 references (the first two `resolved` with the target index of the open, the first one forward; uid 77 `unresolved`), `definitions` 1, the untagged leaf absent |
| T7 | **[fix]** duplicate and repeated pairs | two opens uid 5 (the first at index 1) and a leaf uid 5: target index 1, `definitions` 2, `summary.duplicate_uids` 1, `ambiguous` 1; an open with the pairs −3=6 then −3=7 defines 7 only (the leaf uid 6 is `unresolved`, uid 7 resolves); a `close` entry carrying −3 neither defines nor refers; a leaf with a 4-byte body and uid 5 is a reference |
| T8 | **[fix]** owner and path | a leaf at depth 0 (own heap with two top-level entries): `owner` `null`, `path` `[]`; 70 nested opens then a leaf: `depth` 70, `path_depth` 70, `path_truncated` true, `path` the last 64 indexes, `owner.index` the 70th open; 64 nested: `path_truncated` false, 64 indexes |
| T9 | **[fix]** paging | `add-normal` `BDHb` `--offset 3 --limit 2`: `total_references` 13, `returned` 2, `next_offset` 5, rows `ref` 3, 4 (entries 57, 78); `--offset 13` returns 0 rows, `next_offset` `null`; `--limit 1000` returns 13; `summary` and `framing` equal on every page |
| T10 | **[fix]** refusals and order (`test_read_heap_refs_refusals.py`) | wrong hash → `original-hash` before any container byte is parsed; each slice 9 `heap-*` mutation (the slice 9 helpers) → that reason with `heap_refs` `null`; a malformed entry in a heap that also has references → its `heap-*` reason, never a partial list; `--heap bdhb`, missing `--expect-sha256`, `--under`, `--case`, `--limit 0`, `--limit 1001`, `--offset -1` → `usage` exit 1 |
| T11 | **[fix]** cap | with `heapread.MAX_ENTRIES` patched to 50, a synthetic heap of 50 entries reads and 51 gives `heap-entry-limit` after at most 51 entries consumed (counter); the unpatched bound is slice 9's 2,000,000 (`heapread.MAX_ENTRIES`) |
| T12 | **[fix]** output bound | rows built with extended tags −2147483648, uids −2147483648, 64-deep paths and 37-character names where the tables allow, run through the real command: every row ≤ 2,500 bytes nested as above, stdout ≤ 506,000 (200 rows) and ≤ 2,506,000 (1000 rows); the test prints the largest row |
| T13 | **[fix]** cost guard | a heap of 2,000,000 entries (1 definition, 1,999,998 two-byte-uid leaves, within 16 MiB) reads within 60 s (measured ≈ 2 s); no timing assertion elsewhere |
| T14 | **[fix]** CLI (`test_read_refs_cases.py:345-350`) | the `no-such-command` message ends `read-heap-tree, compare-heap-tree, read-heap-refs, find-declared-references)`; `read-heap-refs --help` exits 0 |
| T15 | **[env]** corpus coverage and second method (`test_read_heap_refs_cases.py`) | over the 451 files (902 heaps, `heap_support.corpus_paths`) the summaries sum to `BDHb` 87,365 definitions, 52,703 references, 50,968 resolved, 1,735 unresolved, 0 duplicate uids and `FPHb` 37,593, 5,157, 5,157, 0, 0 (M§4); per heap equal to a test-side count over `read-heap-tree` pages (902 of 902); 837 heaps have references |
| T16 | **[fix]** carried item 1 (review #1244) | `tests/test_compare_heap_cli.py:302`: `self.assertGreaterEqual(difflib_checked, 2400)` becomes `self.assertEqual(difflib_checked, 2445)` (slice 10: 2,445 heaps ≤ 3,000 entries); the test stays **[env]** |
| T17 | **[fix]** carried item 2 (review #1244) | `docs/product/cli.md`, "Reading slice 10", Output paragraph (near :495) documents `names.unnamed_entries` of `compare-heap-tree` as an object `{"left": N, "right": N}`, one count per side (`heapcompare.py:507`); a test finds the words `unnamed_entries` and `left` inside the Output subsection |

## Files

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only (closed list; nothing under `benchmark/`, `docs/research/`, `policy/`, `.github/`).

- `src/lvagent/heaprefs.py` (new): `read_heap_refs(command, path, heap, expect_sha256, offset, limit)` returning `(result, exit_code)`; pure `collect(h, offset, limit)` over `heapread.walk`; imports `heapread` (`walk`, `decompress`, `select_block`, `Stop`, `MAX_SIZE`), `heapnames`, `rsrcread`, `family`, `xmlread`; stdlib only (`array`, `hashlib`, `os`, `stat`).
- `src/lvagent/xmlread.py`: `new_result(..., heap_refs=False)` adds the key `heap_refs`.
- `src/lvagent/cli.py`: subparser `read-heap-refs` registered right after `compare-heap-tree`; new `HEAP_REFS_COMMANDS` added to `READ_COMMANDS` and not to `COMPARE_COMMANDS`; `--heap` with `choices`; paging as slice 6 (`--limit` 1..1000), no `--under`; the `usage` branch builds the 17-field result with the limits text above.
- `tests/test_read_refs_cases.py`: the expected `no-such-command` message (:345-350) gains `read-heap-refs` after `compare-heap-tree` (argparse `choices` change, #1214); the quote-stripping at :344 stays.
- `tests/test_read_heap_refs_cases.py`, `tests/test_read_heap_refs_refusals.py`, `tests/test_read_heap_refs_cli.py` (new); `tests/heap_support.py` (extend: `refs_argv`, `refs_rows`, a synthetic forest builder reusing `entry`).
- `tests/test_compare_heap_cli.py`: line 302 (T16).
- `docs/product/cli.md`: a "Reading slice 11: heap uid references" section (command, rule, row table, limits, refusals as above) and the `names.unnamed_entries` sentence of slice 10 (T17).

No change: `heapread.py`, `heapcompare.py`, `heapnames.py`, `family.py`, `rsrcread.py`, `rsrccompare.py`.

## Gaps

Every statement below is an **unverified gap**: no session runs LabVIEW (`docs/perpetua/accepted-limits.md`).

- **G1 — the rule is a corpus regularity, not upstream's.** The pinned `LVheap.py` has no uid resolver (M§2). That a leaf with −3 "refers to" an open entry's uid is the parser's reading, supported by 56,125 of 57,860 leaves finding a same-heap definition and 0 duplicate definitions; it is not a LabVIEW fact. The owner-fixture agreement (M§6) is in counts and, for the `Add` VI, in rectangle positions read from `OF__bounds` bodies (an int16 reading outside the product, unverified).
- **G2 — what a reference cannot claim.** Direction (which signal end is a source or a sink), execution order, data type, whether a term is an input, and any behaviour. The order of a signal's `termList` or of a `zPlaneList` is a stored order, not a direction or a schedule. A signal listing two terms is "joined" only in the parser's reading.
- **G3 — uid is not identity across saves.** The uids of `add-normal` (`SL__prim` 285) and `subtract-separate` (139) differ for the same structure; equal uids across two files or two saves are not evidence of the same object (slice 10 G2). References are valid inside one heap of one file only.
- **G4 — two heaps, two calls.** 1,712 of the 1,735 unresolved `BDHb` references (`OF__dco`, e.g. `add-normal` uids 73, 113, 177) are defined in the `FPHb` of the same file (M§4, M§6.1). The join of the front-panel objects with the diagram terminals is left to the caller, by uid value between two `read-heap-refs` results (T3). A later slice may offer both heaps in one call. 23 `BDHb` references are defined in neither heap (6 heaps); their meaning is unknown.
- **G5 — other possible references.** Only attribute −3 is read. Body values that may hold indexes or uids (`compressedWireTable`, `OF__ddoUID`, `OF__ThralledTunnelUID`, integer bodies) are raw bytes (slice 9 G3) and were not examined; attributes −5 (`elements`, a count) and −6 are not references. A slice that decodes selected bodies is the next candidate: with it, "which term is an input" and constants' values (`constant-1`: body `00000001` inside the target 32) become readable.
- **G6 — pairs of commits.** Slice 10 G5 remains: references across two commits of one VI are not measured here.
- **G7 — coverage.** The corpus is slice 9's (LVSR 20.0-26.0 for the 451 files; slice 9 G6, G7); 837 of 902 heaps have a reference; `.ctl` and `.vim` heaps and old saves are thin. A heap with duplicate uids, a leaf with a body or a repeated −3 is not in the corpus: those rows are specified and tested only on synthetic heaps.
- **G8 — cost.** Measured on a CPython 3.14.4 prototype with synthetic shapes at 2,000,000 entries (M§7), not on the product code; re-measure at implementation (T13 is a guard).
- **G9 — research code.** Defects found in earlier slices are not fixed here: none new. Slice 9 G11 (the `heap-labels.json` mislabels) is unchanged.

Next slice after CLEAR: one implementation task (`## Files`), then a review. Candidates after that, in order: decode selected bodies (G5); both heaps in one call (G4); pairs of commits (G6).
