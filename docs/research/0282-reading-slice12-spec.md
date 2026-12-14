# Reading slice 12: selected heap bodies decoded (`read-heap-values`)

Iteration 0282, task #1256 (researcher). Measurements: `docs/research/0282-reading-slice12-measurements.md` (cited as **M§n**). Builds on slice 9 (`docs/research/0270-reading-slice9-spec.md`; its gap G3, bodies as raw bytes) and slice 11 (`docs/research/0280-reading-slice11-spec.md`; its gap G5, "decode selected bodies"). No product code was written; no LabVIEW was run.

## Scope

**Problem.** `read-heap-tree` shows every body as hex (slice 9 G3); `read-heap-refs` resolves uid references only. For the goal task "explain a VI's computation" (`goal/goal.md:27`) an agent still cannot read a constant's value, tell which primitive a node is, or tell which terms of a node carry an input parameter index.

**Finding (M§2, M§3, M§5, M§6).** The pinned pylabview source decodes bodies by tag list, and the repository's own tag names let the same lists be applied. Of 579,202 body entries in the 902 corpus heaps, **112,456 belong to 8 chosen names** (rect 69,927, typeid 32,018, int 9,309, const 465 decoded + 737 raw); 466,746 stay raw. Selected decodings, each with its source:

- `OF__bounds`, `OF__termBounds`: four big-endian int16 (`HeapNodeRect`, `LVheap-source.txt:1765`).
- `OF__typeDesc`: the body as one signed big-endian integer, a TypeID (`HeapNodeTypeId` :1747).
- `OF__parmIndex`, `OF__primIndex`, `OF__primResID`, `OF__ddoUID`: the body as one signed big-endian integer (`HeapNodeStdInt` :1704, list :2402-2540).
- `OF__ConstValue`: **no upstream decoder** (generic node, :2840); a **corpus rule**: width 1, 2, 4 or 8 read as a big-endian integer, both signed and unsigned.

On the owner fixtures the constant of `constant-1-*` decodes to 1 and of `constant-2-*` to 2, at entry 105 / 106 (author: 1, then changed to 2; M§5). `add-normal` and `subtract-normal` differ in the decoded `OF__primIndex` (103 / 104, entries 13, 26, 36, 45) and `OF__primResID` (1050 / 1051, entry 44) and in two `OF__bounds` rows (entries 58, 79) that `subtract-separate` shares with `add-*`, so those two are not caused by the primitive (M§6). In the Add node of three terms exactly two carry an `OF__parmIndex` row (1 and 2); in 1,039 of 1,041 `SL__prim` nodes of the corpus exactly one term has none (M§6). That is a count-level agreement with "two inputs, one output", not a mapping of names (G3).

**One slice, one command.** `read-heap-values` lists the selected bodies of **one heap**. Not here: both heaps in one call (slice 11 G4), pairs of commits (slice 11 G6), type resolution of a TypeID, the string, bool, point and other integer tags of the pinned lists (G4).

## Interface

CLI form as slices 5-11: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--tag NAME] [--offset N] [--limit N]
```

New command, not a flag of `read-heap-tree`: that command pages entries by index with `--under` and member filters; this one pages decoded rows (slice 11's shape) and carries the enclosing entries a reader needs. `--heap` required and exact (anything else `usage`). `--tag` optional, exactly one of the eight names below (`choices`; any other value `usage`). `--offset` (integer ≥ 0, default 0) and `--limit` (1..1000, default 200) page `values.rows` only. No `--case`, `--locator`, `--under`, `--member-*`, `--expect-left-sha256` (each `usage`, exit 1; the subparser does not reuse `_add_paging`, as slice 11). The file is opened read-only, read once, never written, no temporary file, no network; no import of pylavi, pylabview or `inspect_vi`.

### Check order (first failing check decides)

Steps 1-9 are slice 9's and slice 11's, unchanged and through the same code (`os.lstat`, 16 MiB, read and hash, `family.detect_rsrc_read`, expected hash, `rsrcread.parse`, block selection, `heapread.decompress`). Step 10: **one pass** over `heapread.walk(h)` (slice 9's framing and refusals; first failing entry decides, a refusal carries no partial list). Step 11: summary and page are built from the pass; it cannot fail.

### The reading (the rule, fixed)

A **selected entry** is an entry of scope `leaf` with a body (`walk`'s `body` not `None`) whose tag id **and** resolved name (`walk`'s `name`, slice 9's `heapnames.tag_name`) are one row of this table. An `open` entry with such a tag (1,411 in the corpus, none with a body) and a `close` entry are never rows. Entries are numbered in heap order; `ref` counts the rows of the (`--tag`-filtered) list from 0.

| Name | Tag | Kind | Decoded when | `value` | Source |
|---|---|---|---|---|---|
| `OF__bounds` | 14 | `rect` | body length 8 | `{"ints": [a, b, c, d]}`, four signed big-endian int16, in body order | pylabview |
| `OF__termBounds` | 266 | `rect` | length 8 | as above | pylabview |
| `OF__typeDesc` | 283 | `typeid` | length 1..8 | `{"typeid": n}`, signed big-endian | pylabview |
| `OF__parmIndex` | 191 | `int` | length 1..8 | `{"int": n}`, signed big-endian | pylabview |
| `OF__primIndex` | 202 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__primResID` | 203 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__ddoUID` | 6 | `int` | length 1..8 | `{"int": n}` (tag 6 is `OF__ddoUID` only under the event context; elsewhere it is `OF__activeYScale` and no row) | pylabview |
| `OF__ConstValue` | 589 | `const` | length 1, 2, 4 or 8 | `{"be_signed": n, "be_unsigned": m}` | corpus rule (M§2, M§5) |

A selected entry whose length is outside "Decoded when" is a row with `state` `raw`, `value` `null`, `reason` `"length"` (737 `OF__ConstValue`, 0 others in the corpus; not a refusal). Everything else stays as `read-heap-tree` shows it. The names `a, b, c, d` are not axes: the pinned source calls the four numbers left, top, right, bottom, and the measurements read as top, left, bottom, right fit the author better (G6); the command claims neither. All values are **the parser's reading of bytes**, not LabVIEW values.

### Result object

Slice 1's 16 fields plus **`heap_values`** (17 fields), `null` unless `status` is `read` (the mechanism of slices 5-11: `xmlread.new_result(..., heap_values=False)`). `values` `[]`, `case` `null`, `version_declaration` as slice 5, `native.*` the seven `unexecuted` keys (`save_version` `unverified`), `overall_reading` `unverified`, `gap` `null` on success, `message` "heap body values decoded as computed; see limits", `limits` = "No LabVIEW was run. Each value is the parser's reading of body bytes under a fixed rule: big-endian integers of the stated width, as bytes. The type of a constant, the axes of a rectangle, the meaning of a term index, of a primitive number and of a TypeID are not claimed. No input, output, operand order or behaviour is claimed. Bodies not selected stay raw in read-heap-tree." (tests assert `the parser's reading`, `are not claimed`, `No input, output`).

`heap_values` has the keys, in this order:

- **`selected`**, **`block`**, **`save_versions`**, **`compression`**, **`framing`**, **`names`**: as slice 11 (`framing` equals the same keys of `read-heap-tree`).
- **`rules`**: the table above as 8 objects `{"name", "tag", "kind", "decoded_when", "source"}` in table order (`decoded_when` e.g. `"length 8"`, `"length 1..8"`, `"length 1, 2, 4 or 8"`; `source` `"pylabview"` or `"corpus rule"`), fixed strings.
- **`summary`**: `rows` (selected entries, all names, whatever `--tag`), `decoded`, `raw` (`rows` = `decoded` + `raw`), `by_name` (8 objects `{"name", "kind", "decoded", "raw"}` in table order, zero counts included).
- **`values`**: `tag` (the `--tag` value or `null`), `total_rows` (rows of that name, or `rows` when `tag` is `null`), `offset`, `limit`, `returned`, `next_offset` (`null` after the last page), `enclosing_limit` (4), `rows`.

A **row** (keys in this order; one per selected entry in heap order, filtered by `--tag`; `ref` is the position among the filtered rows):

| Key | Meaning |
|---|---|
| `ref` | 0-based position in the filtered list (the paging unit) |
| `index`, `offset`, `depth` | entry number, heap offset of its 2-byte header, number of enclosing open entries (slice 9 meanings) |
| `tag`, `name`, `kind` | table columns |
| `state` | `decoded` or `raw` |
| `reason` | `null`, or `"length"` for `raw` |
| `body` | `heapread._body` of the body: `{"offset", "length", "hex"}`; for a body over 128 bytes `hex` is `null` and `preview_hex` (40 bytes) and `sha256` are added (slice 9) |
| `value` | the table's object, `null` for `raw` |
| `enclosing` | the innermost 4 open entries around this one, outermost first (fewer at small depth, `[]` at depth 0): `{"index", "name", "class", "class_name", "uid"}`; `class` the last −2 value or `null`, `class_name` slice 9's `value_name` or `null`, `uid` the last −3 value or `null` |

Example (`constant-1-normal.vi` `BDHb`, `--tag OF__ConstValue`, M§5): `ref` 0, `index` 105, `offset` 540, `depth` 7, `name` `OF__ConstValue`, `kind` `const`, `state` `decoded`, `body` `{"offset": 542, "length": 4, "hex": "00000001"}`, `value` `{"be_signed": 1, "be_unsigned": 1}`, `enclosing` entries 8 (`SL__arrayElement`, class 29, uid 7), 10 (`OF__termList`), 32 (class 21 `SL__term`, uid 124), 34 (`OF__dco`, class 19 `SL__bDConstDCO`, uid 118). The term whose rows lack an `OF__parmIndex` row is found by grouping all selected rows (any tag) by the class-21 term in their `enclosing` and finding the term with no `OF__parmIndex` row (M§6; 1,039 of 1,041 class-47 nodes; grouping only `primIndex` and `parmIndex` rows gives 1,034, because 5 terms have neither row); the command does not do this join.

### Output bound

The largest row (M§9) nested as `{"heap_values": {"values": {"rows": [row]}}}` with `indent=2` is **1,846 bytes**. Bound: **2,000 bytes per row**; a default page (200) at most 200 × 2,000 + 8,000 = **408,000 bytes**, a page of 1000 at most **2,008,000** (8,000 = envelope margin, not measured; the reviewer's estimate is 6,010, so this leaves headroom; T10 checks real stdout).

## Refusals

Slice 5 and 9 reasons and exit codes are reused unchanged, as slice 11: `usage` and `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash` 2, `file-too-large` 2, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced`, `heap-entry-limit` (exit 2). `usage` also covers a missing `--heap` or `--expect-sha256`, a bad hash form, a `--tag` outside the eight names and bad paging. **No new reason.** Not refused: a body of the wrong length (a `raw` row), `--offset` past the end (0 rows, `next_offset` `null`), a heap without selected rows.

## Cost bound (measured, M§8)

One `walk` pass; a stack of the innermost four open entries (index, name, class, uid) plus a depth counter, per-name counters, a page window. No per-entry list is kept. Slice 9's cap of 2,000,000 entries is kept (`heap-entry-limit`). Measured at the cap, CPython 3.14.4, prototype pass: 2.13-3.00 s against 1.18-1.43 s for `walk` alone, peak RSS 31-206 MB (the 206 MB is 999,999-deep nesting, `walk`'s own stack). Linear; no quadratic step (the enclosing window is copied only for page rows). T11 is a guard, not a measurement; re-measure at implementation, and if the product exceeds 1 GB at 2,000,000 entries the cap must be lowered in a later spec.

## Tests

Run with `python3 -B -m unittest discover -s tests`, stdlib only. **[env]** tests need `LABVIEW_ENVIRONMENT` and `self.skipTest(...)` as a whole when it is unset or a pinned hash differs; **[fix]** tests use in-repo files and synthetic bytes and never skip. Expected values come from M and from a test-side second method (a scan of `read-heap-tree` pages, written in the test, rule table typed again), never from the command's own output. Owner files by `pins.json` and `authoring-532.md`; synthetic heaps with `tests/heap_support.py` (`heap(*entries)`, `entry(scope, tag, size_spec, attrs, body)`). Rows are written `(index, name, value)`.

| # | Test | Exact expected |
|---|---|---|
| T1 | **[fix]** envelope | 17 fields, `heap_values` keys in order, `values` `[]`, `case` `null`, `native.*` `unexecuted`, the three `limits` phrases, in `read`, `usage` and refusal results (`heap_values` `null` there); for the 9 owner files × 2 heaps `framing` equals the same keys of `read-heap-tree`; `rules` equals the table (8 rows, tags 14, 266, 283, 191, 202, 203, 6, 589) |
| T2 | **[fix]** decode rules on synthetic leaves | tag 14 body `ff38 0000 0010 7fff` → `ints` `[-200, 0, 16, 32767]`; 7-byte tag 14 → `raw`, `reason` `length`; tag 191 body `ff` → `{"int": -1}`, 8 bytes `80…00` → `-9223372036854775808`, 9 bytes → `raw`; tag 283 body `0100` → `{"typeid": 256}`; tag 589 body `ff` → `be_signed` −1, `be_unsigned` 255, body `ffffffff` → −1 / 4294967295, 8 bytes `ff…ff` → −1 / 18446744073709551615, 3 bytes and 5 bytes → `raw`; an `open` entry with tag 283 and a `close` entry are no rows; tag 6 in the default context (named `OF__activeYScale`) is no row |
| T3 | **[fix]** constants (M§5) | `--tag OF__ConstValue`: `constant-1-normal`, `-separate`, `-separate-control` `BDHb`: 1 row each, `index` 105, `offset` 540, `body.hex` `00000001`, `be_signed` 1, `enclosing` indexes `[8, 10, 32, 34]`, classes `[29, null, 21, 19]`, uids `[7, null, 124, 118]`; `constant-2-normal`, `-separate` `BDHb`: `index` 106, `offset` 544, `00000002`, `be_signed` 2, same `enclosing`; `FPHb` of all five: 0 rows, `total_rows` 0 |
| T4 | **[fix]** Add terms (M§6) | `add-normal` `BDHb`: `--tag OF__parmIndex` rows (27, 1) with `enclosing` indexes `[4, 6, 21, 23]`, (37, 2) with `[4, 6, 30, 32]`; `--tag OF__primIndex` rows at 13, 26, 36, 45 all `{"int": 103}`, the `enclosing[2]` index of 13, 26, 36 being 7, 21, 30 and row 45 `enclosing` `[0, 1, 3, 4]`; `--tag OF__primResID` row 44 `{"int": 1050}`, body `041a`; `--tag OF__termBounds` rows 12, 25, 35 `ints` `[0,10,21,21]`, `[10,0,21,10]`, `[0,0,10,10]`; the terms of `primIndex` rows without a `parmIndex` row: `{7}` |
| T5 | **[fix]** Subtract vs Add | `subtract-normal` `BDHb`: the same 21 `(index, name)` pairs as `add-normal`; `primIndex` rows (13, 26, 36, 45) `{"int": 104}`, `primResID` row 44 `{"int": 1051}`; `OF__bounds` rows 58 `ints` `[328,247,366,285]` and 79 `[380,248,418,286]` (add: `[309,248,347,286]`, `[382,246,420,284]`); the other 14 rows equal `add-normal`'s; `add-separate` rows equal `add-normal`'s (index, name, value); `subtract-separate` has the 21 names and values of `add-normal` except `primIndex` 104 (rows 13, 26, 36, 44) and `primResID` 1051 at index 43 (offset 229, entries after 40 are one lower) |
| T6 | **[fix]** summaries of the nine owner files | `summary` (`rows`, `decoded`, `raw`): `BDHb` 21 / 21 / 0 for the four `add-*`/`subtract-*` files and 10 / 10 / 0 for the five constant files; `FPHb` 34 / 34 / 0 and 16 / 16 / 0; `by_name` of `add-normal` `BDHb`: bounds 8, termBounds 3, typeDesc 3, parmIndex 2, primIndex 4, primResID 1, ddoUID 0, ConstValue 0 |
| T7 | **[fix]** paging and filter | `add-normal` `BDHb` unfiltered `--offset 5 --limit 4`: `total_rows` 21, `returned` 4, `next_offset` 9, `ref` 5..8; `--tag OF__parmIndex --offset 1`: 1 row (index 37), `next_offset` `null`; `--offset 21` returns 0 rows; `summary` and `framing` equal on every page and with every `--tag` |
| T8 | **[fix]** refusals and order (`test_read_heap_values_refusals.py`) | wrong hash → `original-hash` before any container byte is parsed; each slice 9 `heap-*` mutation → that reason with `heap_values` `null`; a malformed entry after selected rows → its `heap-*` reason, never a partial list; `--heap bdhb`, missing `--expect-sha256`, `--tag OF__flags`, `--tag 14`, `--under`, `--case`, `--limit 0`, `--limit 1001`, `--offset -1` → `usage` exit 1 |
| T9 | **[fix]** cap | with `heapread.MAX_ENTRIES` patched to 50, a synthetic heap of 50 entries reads and 51 gives `heap-entry-limit` after at most 51 entries consumed; the unpatched bound is slice 9's 2,000,000 |
| T10 | **[fix]** output bound | the largest row the tables allow (128-byte const body, 4 enclosing entries with 41-character names and class and uid of ±2,147,483,648 where the table allows, offset 16,777,215): every row ≤ 2,000 bytes nested as above; stdout ≤ 408,000 (200 rows) and ≤ 2,008,000 (1000 rows); the test prints the largest row |
| T11 | **[fix]** cost guard | a heap of 2,000,000 entries (1 root open, 1,999,998 one-byte `OF__typeDesc` leaves, 1 close) reads within 60 s (measured 2.6 s); no timing assertion elsewhere |
| T12 | **[env]** corpus and second method (`test_read_heap_values_cases.py`) | over the 451 files (902 heaps) the summaries sum to the table of M§3 (112,456 rows: `BDHb` bounds 20,284, termBounds 22,612, typeDesc 26,059, parmIndex 3,087, primIndex 5,152, primResID 1,041, ddoUID 29, ConstValue 465 decoded + 737 raw; `FPHb` bounds 27,031, typeDesc 5,959); per heap equal to a test-side count over `read-heap-tree` pages (902 of 902); the `OF__ConstValue` row total equals 1,202; `--tag OF__ddoUID` finds 29 rows in 6 files |
| T13 | **[env]** term regularity (M§6) | over `BDHb` of the 451 files, a test-side pass over `read-heap-values` rows (all selected rows, any tag, grouped by the `enclosing` term of class 21 inside a class-47 node; a term lacks a `parmIndex` row when none of its rows is `OF__parmIndex`; grouping only `primIndex` and `parmIndex` rows would give 1,034, `t13.txt` of #1261) finds 1,041 class-47 nodes, 1,039 with exactly one term lacking a `parmIndex` row |
| T14 | **[fix]** command list (three tests, M§10) | `test_read_refs_cases.py:345-350`, `test_read_heap_refs_cli.py:127-130` and `test_compare_heap_cli.py:140-143`: the `no-such-command` message ends `read-heap-tree, compare-heap-tree, read-heap-refs, read-heap-values, find-declared-references)`; `read-heap-values --help` exits 0 and names `--heap`, `--tag`, `--expect-sha256`, `--offset`, `--limit` and none of `--under`, `--case`, `--locator`; `read-heap-values` is in `cli.READ_COMMANDS` and in no other command tuple except the new `HEAP_VALUES_COMMANDS` |

## Files

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only (closed list; nothing under `benchmark/`, `docs/research/`, `policy/`, `.github/`).

- `src/lvagent/heapvalues.py` (new): `read_heap_values(command, path, heap, tag, expect_sha256, offset, limit)` returning `(result, exit_code)`; pure `collect(h, tag, offset, limit)` over `heapread.walk`; `RULES` (the table); `new_values_result` and a `LIMITS` constant (the `heaprefs.new_refs_result` pattern, heaprefs.py:41-45) for the `usage` branch; the `names` note is `heaprefs.NAMES_NOTE` (slice 11's; it differs from `heapread.NAMES_NOTE`); imports `heaprefs` (`NAMES_NOTE`), `heapread` (`walk`, `decompress`, `select_block`, `Stop`, `MAX_SIZE`, `_body`), `heapnames`, `rsrcread`, `family`, `xmlread`; stdlib only (`hashlib`, `os`, `stat`).
- `src/lvagent/xmlread.py`: `new_result(..., heap_values=False)` adds the key `heap_values`.
- `src/lvagent/cli.py`: subparser `read-heap-values` registered right after `read-heap-refs` (:467-481); new `HEAP_VALUES_COMMANDS` added to `READ_COMMANDS` (:30-32) and to `_new_read_result` (:502-511); `--heap` and `--tag` with `choices`; paging as slice 11 (no `--under`); the `usage` branch builds the 17-field result with the limits text above.
- `tests/test_read_refs_cases.py` (:345-350), `tests/test_read_heap_refs_cli.py` (:127-130), `tests/test_compare_heap_cli.py` (:140-143): the expected `no-such-command` message gains `read-heap-values` after `read-heap-refs` (T14; the quote-stripping stays). Grep of `tests/` for `find-declared-references)` and `choose from` finds no other full-list assertion (M§10); `tests/read_support.py:319` and `test_read_outline_cli.py:98` list the six xml commands only.
- `tests/test_read_heap_values_cases.py`, `tests/test_read_heap_values_refusals.py`, `tests/test_read_heap_values_cli.py` (new); `tests/heap_support.py` (extend: `values_argv`, `values_rows`, synthetic leaf builders reusing `entry`).
- `docs/product/cli.md`: a "Reading slice 12: heap body values" section (command, rule table, row table, limits, refusals as above).

No change: `heapread.py`, `heaprefs.py`, `heapcompare.py`, `heapnames.py`, `family.py`, `rsrcread.py`, `rsrccompare.py`.

## Gaps

Every statement below is an **unverified gap**: no session runs LabVIEW (`docs/perpetua/accepted-limits.md`).

- **G1 — the constant rule is a corpus rule.** Upstream has no decoder for `OF__ConstValue` (M§2). That the 1, 2, 4 or 8 body bytes are a big-endian integer is read from two pairs of owner files (1 → `00000001`, 2 → `00000002`, the author's I32); 465 of 1,202 corpus constants have such a width, 737 are left raw. A four-byte body may be a float or an unsigned or enumerated type; the command gives both integer readings and names no type.
- **G2 — a TypeID is not a type.** `OF__typeDesc` rows give the number (constant-1: 3, 4). The type table behind it (the file's type blocks) is not read, so "I32" is never an output; the author's statement is the only source.
- **G3 — inputs and outputs are a count, not a fact.** The `parmIndex` observation (2 of 3 terms of Add and Subtract; 1,039 of 1,041 `SL__prim` nodes have exactly one term without; the other 2 have all terms with one, M§6) is a regularity of the parser's reading. It does not say which term is an input, the operand order (`parmIndex` is 1 on the `termBounds` `[10,0,21,10]` term and 2 on `[0,0,10,10]`), or which front-panel object is `x`, `y` or the indicator (labels and `OF__objFlags` are raw). "Which term is an input" is therefore readable only as "the term has a `parmIndex` row", and only for `SL__prim` nodes.
- **G4 — raw and unchosen bodies.** 466,746 body entries stay raw. `OF__compressedWireTable` (9,346 bodies, no pinned decoder), `OF__ThralledTunnelUID` (0 bodies in the corpus), `OF__ConstValue` of other widths, string tags (`OF__text`, `OF__format`, …), bool, point, data-fill and the other integer tags (`OF__objFlags`, …) are the next candidates; they need no new frame but each needs its own check against the corpus. `OF__ddoUID` (29 bodies, 6 files; 23 equal a uid defined in the file's `FPHb`, M§7) is decoded but not resolved.
- **G5 — numbers of a primitive have no names.** `primIndex` 103 / 104 and `primResID` 1050 / 1051 tell Add and Subtract apart in the owner files; the corpus has 1,041 `primResID` values, and no table of names is in the pinned source or measured. Equal numbers in two files are not evidence of the same primitive across LabVIEW versions.
- **G6 — rectangle axes.** The pinned source reads the four int16 as left, top, right, bottom. In the owner files `add-normal` `FPHb` entry 13 (inside `OF__paneHierarchy`, entry 10) has `bounds` `002e000003ed077c` (`[46, 0, 1005, 1916]`, a 1,916-wide, 959-high pane only as (top, left, bottom, right)), and the author's "upper" input fits (top, left, bottom, right) (M§6). This is a consistency, not a verified layout; the command does not name axes, and positions are not claimed.
- **G7 — uids are not identity across saves.** `add-normal` and `subtract-normal` node uids differ (285, 355) for the same structure (slice 11 G3); `enclosing.uid` is valid inside one heap of one file.
- **G8 — coverage.** The corpus is slice 9's (LVSR 20.0-26.0 for the 451 files; slice 9 G6, G7); `.ctl`, `.vim` and old saves are thin; a selected tag appears in `FPHb` only as `OF__bounds` and `OF__typeDesc`. Both heaps in one call (slice 11 G4) and pairs of commits (slice 11 G6) stay later candidates and were not measured.
- **G9 — cost.** Measured on a CPython 3.14.4 prototype on three synthetic shapes at the cap (M§8), not on the product; re-measure at implementation (T11 is a guard).
- **G10 — research code.** Defects found in earlier slices are not fixed here: none new. Slice 9 G11 (the `heap-labels.json` mislabels) is unchanged.

Next slice after CLEAR: one implementation task (`## Files`), then a review. Candidates after that: the strings and other tags of G4; both heaps in one call; pairs of commits.
