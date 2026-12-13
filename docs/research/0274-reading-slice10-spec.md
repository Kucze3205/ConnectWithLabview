# Reading slice 10 spec: `compare-heap-tree`, an alignment of two heap entry lists (iteration 0274, task #1223)

Status: spec for review; no product code. Measurements, reference aligner and corpus tests: `docs/research/0274-reading-slice10-measurements.md` (cited as **M§n**). No LabVIEW was run: every claim about LabVIEW is a gap.

| Source | sha256 |
|---|---|
| `docs/research/0270-reading-slice9-spec.md` (slice 9) | `aefd2309…923b` |
| `docs/research/0262-reading-slice6-spec.md` (slice 6) | `57b8c89a…fd59` |
| `src/lvagent/heapread.py` | `ca20e0fa…3f57` |
| `docs/research/poc/pair/fixtures/pins.json` / `findings-0105.md` | `44bd3e1e…79e0` / `9c83fade…0b45` |

## Scope

Closes slice 9 gap G9. One new read-only command aligns the framed entries of one heap type (`BDHb` or `FPHb`) of two `.vi/.vim/.ctl` files and lists what differs as **nodes** (a leaf entry, or an open entry through its close), so that an agent can state where a diagram difference is. Measured on the eight owner pairs (M§2): positional counts of 350 bytes / 81 entries for the constant pair become 2 rows (one `right_only` entry `44200200`, one value `00000001`→`00000002`), the same two edits `findings-0105.md:40` reads by hand; the aligned not-equal entry counts equal `difflib` counts on 16 of 16 heap pairs.

Not in scope: what a difference means (no primitive, wire, type or behaviour), body decoding, uid reference resolution, other blocks, `BDHc`/`FPHc`. Slices 5, 6, 9 are unchanged.

## Interface

CLI form as slice 6/9: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

```
lvagent compare-heap-tree LEFT RIGHT --heap {BDHb,FPHb} --expect-left-sha256 HEX --expect-right-sha256 HEX [--offset N] [--limit N]
```

`--heap` required, exact (any other value, including `bdhb`, is `usage`). `--offset` (integer ≥ 0, default 0) and `--limit` (1..1000, default 200) page `differences.rows` only; every other field is complete on every page. No `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*` (each `usage`; the subparser must not reuse `_add_paging`, which adds `--under`). Both files are opened read-only, read once, never written, no temporary file, no network, no import of pylavi, pylabview, `inspect_vi`.

### Check order (first failing check decides)

1. argument parsing: `usage` (1).
2. each side in turn, LEFT first, slice 6 step 2 (= slice 9 steps 2-6: `os.lstat`, 16 MiB, read, `family.detect_rsrc_read`, expected hash). A refused LEFT leaves RIGHT untouched.
3. only when both sides passed step 2 (both hashes are checked before any container byte is parsed): LEFT then RIGHT, each: `rsrc-*` of slice 5, block selection, decompression and framing (slice 9 steps 7-10) through `heapread.walk` (below) with the cap of 200,000 entries (`compare-entry-limit`).
4. the alignment, the summary and the page are built from the framed entries; they cannot fail.

A refusal of one side carries slice 5/9's reason and exit code with the message prefixed exactly `left: ` or `right: `; `heap_compare` is `null`; top-level `path`, `family`, `sha256`, `size`, `gap` describe the refused side as in slice 6. The same path twice, hard links and byte-identical files are not refused (`identical` true, no rows).

### Result object

The 16 fields of slice 1 plus **`heap_compare`** (17 fields), `null` unless `status` is `read`, built through the `new_result` flag mechanism (slice 9 `heap`). `status` `read`, `reason` null, `message` "heap alignment listed as computed; see limits", `command` `compare-heap-tree`, `path` null, `family` `rsrc-binary`, `sha256` and `size` null (per side below), `version_declaration` as slice 6, `values` `[]`, `case` null, `native.*` slice 1's seven keys (`unexecuted`; `save_version` `unverified`), `overall_reading` `unverified`, `gap` null. `limits` (every result, `usage` included): "No LabVIEW was run. The alignment pairs the framed entries of two heaps by tag, scope, class and uid attributes and by content and lists which nodes are changed, only on one side or moved, as bytes. It states which entries differ, not what a difference means: no primitive, wire, type or behaviour is claimed, a changed uid or body is not known to be an edit, and a pairing marked ordinal is a heuristic. Names are labels from pylabview 5f20e23d, not verified LabVIEW names." (tests assert `No LabVIEW was run`, `not what a difference means`, `is a heuristic`, `not verified LabVIEW names`).

`heap_compare`, keys in this order:

- **`selected`**: `"BDHb"` or `"FPHb"`.
- **`left`**, **`right`**: `{"path", "sha256", "size", "block", "save_versions", "compression", "framing"}`, the last four being slice 9's objects unchanged (`framing.entries`, `heap_sha256` …).
- **`names`**: slice 9's object, once.
- **`identical`**: `left.framing.heap_sha256 == right.framing.heap_sha256`.
- **`alignment`**: fixed strings `method` ("hierarchical: children of paired nodes are paired by key and subtree digest; see spec"), `key` ("tag, scope, class attribute -2, uid attribute -3"), `row_order` ("pre-order over the right list; a moved row at its right position; before a stable sibling, the left_only siblings preceding it in the left list; the remaining left_only rows last"), `note` ("rows count nodes, not entries; positional_entries_differing is a positional count, not a count of edits").
- **`summary`**: `left_entries`, `right_entries`; `rows` `{"changed","left_only","right_only","moved"}` (all rows, not the page); `left_only_entries`, `right_only_entries` (sum of subtree entries of those rows); `not_equal_entries` `{"left","right"}` (below); `rows_by_field` (changed and moved rows per field name of `fields`, only names with a count ≥ 1, in the order of `fields`; `{}` when none), `uid_only_rows` (changed rows whose `fields` is `["uid"]`), `ordinal_rows` (rows with `match` `ordinal`); `positional_entries_differing` (entries compared by index on scope, tag, size_spec, attributes, body, plus the length difference).
- **`differences`**: `total_rows`, `offset`, `limit`, `returned`, `next_offset` (null after the last row), `value_limit` 128, `preview_length` 40, `rows`.

**Row** (keys in this order): `row` (0-based over all rows); `state`; `match`; `path`; `depth`; `tag`; `name`; `scope` (`open` or `leaf`); `left`, `right` (`{"index","offset","end","entries"}`: index and offset of the node's first entry, `end` one past its last entry's last byte, `entries` the subtree entry count; `null` on the absent side); `fields`; `detail`. `path`: segments `tag[k]` from the root to the node (`k` = number of earlier siblings with the same tag in the same parent), taken on the right side when present else the left; more than 13 segments are shown as `…/` plus the last 12. `depth`, `name`, `tag`, `scope` are slice 9's values of the node's first entry on that side. `fields` (changed and moved rows, else null): the names that differ, in the order `uid` (last attribute −3 value, null when absent), `attributes` (attribute pairs after removing every −3 pair), `size_spec`, `body` (bytes), `close` (an open node's close entry differs; no detail). `detail` (changed and moved rows, else null): `{"left": {...}, "right": {...}}` holding only the names listed in `fields` (not all four; `close` has none, so `{"left": {}, "right": {}}` when `fields` is `[]` or `["close"]`), each as: `uid` int or null; `attributes` `{"count", "pairs"}` (first 16 `{"id","value"}`); `size_spec`; `body` null or `{"length","hex"}` (≤ 128 bytes) / `{"length","preview_hex","sha256"}` (slice 9's rule).

**`not_equal_entries`**: a left (right) entry counts when it lies in the span of a `left_only` (`right_only`) or `moved` row, or is an own entry (first, or close) of a `changed` row that differs from its partner; spans are counted once.

## Alignment

Inputs are the entry lists of slice 9 (balanced by `heap-unbalanced`), so each heap is a forest of nodes. **Own content** of a node: scope, tag, size_spec, attribute pairs in stored order and body bytes of its first entry, plus the same for its close entry when open. Not compared: offsets, `tag_form`, names, depth. **Key** `(tag, scope, class, uid)`: `class` = value of the last attribute −2, `uid` = last −3, null when absent; **loose key** = the first three. **Digest**: sha256 over the own content and the child digests in order (any injective encoding); equal digests mean equal subtrees. Dictionaries are keyed by bytes (str/bytes hashing is randomised per process), not by integer tuples (G6).

**Pairing the children** of a pair of nodes (the two top-level lists for the roots), lists `cl`, `cr`:

0. common prefix, then common suffix, of equal (key, digest): paired in place;
1. the rest, by (key, digest): the k-th remaining left with the k-th remaining right of that value, in list order;
2. the rest, by key; 3. the rest, by loose key, the same way. What remains is `left_only` / `right_only`.

`match` is `uid` when the pair's keys are equal and the uid is not null, else `ordinal`; it is null on `left_only` and `right_only` rows (they have no partner), as are `fields` and `detail`. **Moved**: list the pairs in left order and take the longest strictly increasing subsequence of right positions found by patience sorting with `bisect_left`, backtracking from the last pile's top (`lis_keep` in M Appendix A); the other pairs are `moved`. A move is detected within one parent only. The children of a `moved` pair whose digests differ are paired and descended like those of a `changed` pair; their rows follow the moved row, in pre-order. **Descent**: a pair with equal digests is not entered (a moved one still gets its row, `fields` `[]`); otherwise the pair is `changed` when its own content differs (and it is not moved) and its children are paired the same way. A node whose own content is equal and whose descendants differ has no row. Subtrees of `left_only`/`right_only` rows are not entered.

**Row order**: pre-order; the children of a pair are visited by iterating the right list: a `right_only` child gives its row; a `moved` pair gives its row at its right position; a stable pair first emits the not yet emitted `left_only` children that precede it in the left list (left order), then its own row and its descendants'; `left_only` children left over come last. Between two stable siblings the `right_only` rows therefore come first, then the `left_only` rows.

Steps 0 and 3 exist because the measurements needed them (M§5.1). Without step 0, 27 of 2,652 single-mutation runs reported a spurious `moved` (greedy pairing of repeated uid-less siblings); with it, 0. Without step 3, a replaced object whose uids changed is a `left_only` plus a `right_only` subtree: Add→Subtract normal BDHb gives 15 rows and 52/52 not-equal entries against `difflib`'s 21/21; with it, 21 rows and 21/21.

## Refusals

Slice 5, 6 and 9 reasons and exit codes are reused per side (`usage`, `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash`, `file-too-large`, `rsrc-*`, `heap-*` 2). `usage` is also a missing `--heap`, `LEFT`, `RIGHT` or either `--expect-*-sha256`, a bad hash form, `--expect-sha256`, bad paging. Exactly **one new reason**:

| Reason | Exit | Trigger |
|---|---:|---|
| **`compare-entry-limit`** | 2 | the heap of a side has more than 200,000 entries; raised when framing reaches entry 200,001, so an earlier malformed entry still decides with its `heap-*` reason, and a side is never framed beyond 200,001 entries. The message names the side and heap. Not in `ERROR_REASONS` or `UNSUPPORTED_REASONS` (exit 2 by the default rule). `read-heap-tree` keeps its 2,000,000 bound |

Not refused: different save versions, different entry counts, identical heaps, one side a different `file_type`, a repeated uid, trailing container bytes. The alignment itself has no refusal.

## Cost bound (measured, M§6)

Near-linear (n log n only in the patience sort): hashing, three dictionary passes, one patience sort per sibling list, an iterative descent (no recursion; depth ≤ entries). The cap is **200,000 entries per side**. Measured worst of seven constructed pairs at 200,000 entries (all bodies differ; 100-leaf groups; disjoint uids; reversed uid siblings; 100,000-deep chain; identical or distinct uid-less siblings): build 1.1 s + align 1.2 s, peak RSS 564 MB (input tuples included, 129 MB). Largest corpus heap (`Add Actor.vi` `BDHb`, 14,591 entries; file sha256 `cf26809f…7307`, `BDHb` heap sha256 `1d54e936…8267`): 0.06 s build and at most 0.05 s align for self, a uid shift on every node (3,913 rows), 61 deleted leaves and 618 changed bodies, peak RSS ≤ 41 MB. Scaling 14,591 → 200,000 entries (×13.7): ×14 time; 2,000,000 entries cost 5.3 GB and 21 s, which is why the cap is lower than slice 9's. Output: a measured real page of 200 rows is 165,780 bytes (max row 868). The largest row the caps allow is measured **nested** as `json.dumps({"heap_compare": {"differences": {"rows": [row]}}}, indent=2)` (default `ensure_ascii`, as the CLI prints): 6,115 bytes (`…/` plus 12 segments `-2147483648[199999]`, every int −2147483648 or 8 digits (heap ≤ 16 MiB), 16 attribute pairs per side, 128-byte bodies, a 41-character name, all five `fields`, a conservative upper bound that no valid heap reaches: a body needs size_spec 1-4 or 6, so with differing 128-byte bodies size_spec 6 is equal on both sides and at most `uid`, `attributes` and `body` differ together; M§7). The bound is **6,200 bytes per row** (85 bytes, 1.4% headroom; it includes about 70 bytes of wrapper lines). A default page is at most 200 × 6,200 + 6,000 = **1,246,000 bytes** and a page of 1000 at most 1000 × 6,200 + 6,000 = **6,206,000** (6,000 = the envelope as in slice 9 plus margin, unmeasured: the 85 B per-row slack covers an envelope up to 23,000 B at 200 rows and 91,000 B at 1000 rows, and T14 checks real stdout). The earlier 4,547 was measured flat (unnested) and is superseded.

## Tests

Run with `python3 -B -m unittest discover -s tests`, stdlib only. **[env]** tests need `LABVIEW_ENVIRONMENT` and `self.skipTest(...)` as a whole when it is unset or a pinned hash differs; **[fix]** tests use in-repo files and synthetic bytes and never skip. Expected values come from M and from a test-side second method (`difflib`, `struct` decoding written in the test), never from the command's output. Synthetic heaps are built with `tests/heap_support.py` (root `open` tag −7 at entry 0; leaves tag 172 with a 4-byte body).

| # | Test | Exact expected |
|---|---|---|
| T1 | **[fix]** `heapread.walk` and slice 9 | for the 9 owner files × 2 heaps `walk` equals `frame`'s entries (index, offset, end, depth, scope, tag, size_spec, attributes, body bytes); the slice 9 tests H1-H9 pass unchanged |
| T2 | **[fix]** owner pairs, 8 × 2 heaps (`test_compare_heap_cases.py`), hashes from `pins.json` | status `read`, exit 0; per pair `summary` as M§2: entries, `positional_entries_differing` (entry pos.), rows by state, `not_equal_entries`; the 7 byte-identical heaps `identical` true, 0 rows. Rows (changed/left_only/right_only/moved): add-normal→add-separate FPHb 9 (8/1/0/0); add-normal→subtract-normal BDHb 21 (21/0/0/0); add-separate→subtract-separate BDHb 18 (16/2/0/0); constant-1→2 BDHb (normal and separate) 2 (1/0/1/0); constant-1→1 and 2→2 normal→separate FPHb 1 (1/0/0/0); subtract-normal→subtract-separate BDHb 18 (16/2/0/0), FPHb 9 (8/1/0/0); `moved` 0 everywhere |
| T3 | **[fix]** constant-1-normal→constant-2-normal BDHb | rows exactly, in order: (0) `right_only`, tag 1, `leaf`, `left` null, `right` `{"index":53,"offset":312,"end":316,"entries":1}`; (1) `changed`, `match` `ordinal`, tag 589, `fields` `["body"]`, left index 105 (offset 540), right 106 (544), body `{"length":4,"hex":"00000001"}` → `{"length":4,"hex":"00000002"}`; `positional_entries_differing` 81; FPHb `identical` true |
| T4 | **[fix]** constant-1-normal→constant-1-separate FPHb | 1 row `changed`, tag 177, left = right index 247, offset 1255, end 1261, `fields` `["body"]`, `01120aa8` → `00920a5b`; BDHb `identical` true; the 3 differing heap bytes lie inside that entry (test-side byte scan) |
| T5 | **[fix]** add-normal→subtract-normal BDHb | 21 `changed` rows: 11 with `fields` `["uid"]` (`uid_only_rows` 11) and 10 `["body"]`; the five tag 202/203 rows at left = right index 13, 26, 36, 44 (tag 203, `041a`→`041b`), 45 and the tag 202 bodies `67`→`68` at entry offsets 92, 151, 203, 238; `positional_entries_differing` 21; `rows_by_field` `{"uid":11,"body":10}` |
| T6 | **[fix]** insertion (slice 9 G9) | root with 5 uid-less same-tag leaves with distinct bodies (with identical bodies the positional counts and the left index differ), right inserts a new leaf first: exactly 1 row, `right_only`, right index 1; `positional_entries_differing` 7; with the 3rd leaf deleted instead: 1 row `left_only`, left index 3, positional 4 |
| T7 | **[fix]** repeated siblings | leaves A B A B → A B′ A B (equal key): 1 row `changed`, index 2 = 2, `moved` 0 (the greedy-pairing defect of M§5), positional 1 |
| T8 | **[fix]** move and re-key | three uid nodes (4 entries each) with the first two swapped: 1 row `moved`, `match` `uid`, `fields` `[]`, left index 1, right index 5, positional 6; a node (uid 10 → 20, same class and child) gives 1 row `changed`, `match` `ordinal`, `fields` `["uid"]`, `detail.left.uid` 10, `detail.right.uid` 20, left = right index 1, positional 1 |
| T9 | **[fix]** row order | root children left `[a(tag 172, body 01), x(tag 300), b(172, 02)]`, right `[a, y(tag 301), b(172, 03)]`: 3 rows in this order: `right_only` right index 2, `left_only` left index 2, `changed` (`ordinal`, fields `["body"]`) index 3 = 3; positional 2 |
| T10 | **[fix]** same file twice, a copy | `identical` true, 0 rows, `positional_entries_differing` 0, exit 0 |
| T11 | **[fix]** paging | add-separate→subtract-separate BDHb `--offset 1 --limit 1`: `total_rows` 18, `returned` 1, `next_offset` 2, `row` 1; `--offset 18` returns 0 rows, `next_offset` null; `summary` equal on every page |
| T12 | **[fix]** refusals and order (`test_compare_heap_refusals.py`) | LEFT wrong hash with RIGHT missing → `left: ` `original-hash`, RIGHT not touched; LEFT heap corrupted and RIGHT hash wrong → `right: ` `original-hash` (hashes before any parse); each slice 9 `heap-*` mutation on one side → that reason with the side prefix, `heap_compare` null; `--heap bdhb`, missing `--expect-*`, `--expect-sha256`, `--under`, `--limit 0` → `usage` |
| T13 | **[fix]** cap | a synthetic side of 200,000 entries reads; 200,001 → `compare-entry-limit`; the walk is consumed to at most 200,001 entries (patched counter); a malformed entry at 100 in a 300,000-entry heap → its `heap-*` reason |
| T14 | **[fix]** output bound | built with `heap_support.entry` and run through the real command, rows measured in its stdout as the nested `json.dumps({"heap_compare": {"differences": {"rows": [row]}}}, indent=2)` of M§7. Both heaps: 13 nested open nodes, then N uid-bearing leaves of the same tag under the deepest one (14 path segments, shown as `…/` plus 12); every tag is the extended tag −2147483648, so each leaf row has `tag[k]` segments of 11 characters, `k` ≤ N−1. Per leaf: uid attribute (−3) −2147483648 left, 2147483647 right; 17 other pairs `{id, value}` with 10-digit ids and values, values differing between sides; size_spec 6 on both sides; bodies 128 bytes and differing; label length 0 (the tag has no name). N = 200: every row ≤ 6,200 and stdout ≤ 1,246,000 bytes; N = 1000 with `--limit 1000`: stdout ≤ 6,206,000. The test prints the largest measured row; it is below the 6,115 worst case (no `close`, no name), so the test checks the bound, not that the worst case is reached |
| T15 | **[fix]** CLI (`test_read_refs_cases.py:345-350`) | the `no-such-command` message ends `read-heap-tree, compare-heap-tree, find-declared-references)`; `compare-heap-tree --help` exits 0 |
| T16 | **[fix]** envelope | 17 fields, `values` `[]`, `native.*` `unexecuted`, `overall_reading` `unverified`, the four `limits` phrases, in `read` and in `usage`/refusal results |
| T17 | **[env]** corpus mutation | for the 884 corpus heaps (M§5) the test mutates entry tuples (seed 274: body, delete, insert) and calls `heapcompare.align`: 2,652/2,652 rows as expected, 0 `moved`, invariant holds; `difflib` agrees on the 2,445 heaps ≤ 3,000 entries |
| T18 | **[fix]** cost guard | a 200,000-entry pair with every body changed gives 200,000 rows within 60 s (measured 2.3 s); no timing assertion elsewhere |

## Files

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only (closed list; nothing under `benchmark/`, `docs/research/`, `policy/`, `.github/`).

- `src/lvagent/heapcompare.py` (new): `read_heap_compare(command, left_path, right_path, heap, expect_left_sha256, expect_right_sha256, offset, limit)` returning `(result, exit_code)`; pure `align(left_entries, right_entries)` over entry tuples `(scope, tag, size_spec, attributes, body, offset, end)` (`attributes` a tuple of `(id, value)`, `body` bytes or `None`); stdlib only (`hashlib`, `struct`, `bisect`).
- `src/lvagent/heapread.py`: the framing loop of `frame` becomes a generator `walk(h, cap=None)` yielding per entry (index, offset, end, depth, scope, tag, tag_form, name, size_spec, attributes, body bytes) and raising `Stop`; `frame` consumes it; its output and every slice 9 refusal stay byte-identical (T1); `cap` raises `compare-entry-limit`.
- `src/lvagent/xmlread.py`: `new_result(..., heap_compare=False)` adds the key `heap_compare`.
- `src/lvagent/cli.py`: subparser `compare-heap-tree` registered right after `read-heap-tree`; new `HEAP_COMPARE_COMMANDS`, added to `READ_COMMANDS` and **not** to `COMPARE_COMMANDS` (that one builds rsrc compare results, `cli.py:468,506`); `--heap` with `choices`; paging as slice 6 (`--limit` 1..1000), no `--under`; the `usage` branch builds the 17-field result with the compare limits text.
- `tests/test_read_refs_cases.py`: the expected `no-such-command` message (:345-350) gains `compare-heap-tree` after `read-heap-tree` (argparse `choices` change, #1214); the quote-stripping at :344 stays.
- `tests/test_compare_heap_cases.py`, `tests/test_compare_heap_refusals.py`, `tests/test_compare_heap_cli.py` (new); `tests/heap_support.py` (extend: synthetic forest builder).
- `docs/product/cli.md`: a "Reading slice 10: heap alignment" section.

No change: `family.py`, `rsrcread.py`, `heapnames.py`, `rsrccompare.py`.

## Gaps

Every statement below is an unverified gap: no session runs LabVIEW (`docs/perpetua/accepted-limits.md`).

- **G1 — names and meaning.** Names are pylabview labels. Whether a changed body is a user edit, a recompile artefact or a save setting is unknown; only the owner pairs (eight, one author, claimed LabVIEW 26.1.1f1) give an expected difference, and there the rows reproduce `findings-0105.md` (M§3.2).
- **G2 — uid.** Treating attribute −3 as an identity key is the parser's reading (slice 9 G4). After a replacement the uids of the new object and its children change (Add→Subtract: 11 uid-only rows of 21); the command pairs them by tag and class and says `ordinal`. A uid referenced elsewhere (the `arrayElement` leaves) is not resolved.
- **G3 — heuristic pairing.** `ordinal` rows can pair unrelated nodes (same tag and class, no equal uid). Six random mutations per heap leave 4 of 884 heaps with a spurious `moved` and 1 `difflib` disagreement (M§5). No ground truth exists beyond the owner pairs and synthetic mutations.
- **G4 — scope of alignment.** Moves are detected within one parent only; a relocation across parents is `left_only` plus `right_only`. Offsets, `tag_form`, names and the other blocks are not compared; `BDHb` says nothing about `FPHb`.
- **G5 — save versions.** The owner pairs share one save version; pairs across LabVIEW versions, `.ctl`/`.vim` pairs and pairs from a repository history are unmeasured (slice 9 G6, G7). A recommended next slice: measure pairs from two commits of one VI in the corpus checkouts, then resolve uid references and decode selected bodies (slice 11).
- **G6 — cost.** Measured in a CPython 3.14.4 prototype on constructed pairs (M§6), not on the product code; re-measure at implementation (T18 is a guard, not a measurement). A crafted heap that collides the dictionary keys is not measured: the bytes-key rule is the mitigation, untested.
- **G7 — memory.** 564 MB at the cap includes the prototype's tuples; the product's framing tuples may differ. If the product exceeds 1 GB at 200,000 entries the cap must be lowered in a later spec, not silently.
