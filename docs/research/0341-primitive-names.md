# Slice 0341: names of built-in functions from six labelled VIs

Parser facts on the files of `docs/research/poc/primitives/` (see its `note.md`); no LabVIEW was run.
Pairs are written `primResID/primIndex`. **The table holds Subtract but not Add:** `1050/103`, the Add of
`poc/pair/fixtures/`, is in none of the six files, so Add stays two numbers.

`src/lvagent/rsrcread.py`, `heapread.py`, `heapwires.py` and `heapnames.py` stay unchanged (the VI edit
method pins them). The table holds `1051/104` Subtract, the target of WM4: a product tool that ships it must
disclose that, per `benchmark/writing/vi-edit-draft-0321.md` `## Common terms`. It was made from the six
copies of corpus files, not from the WM fixtures.

## Name table

Source: `python3 -B docs/research/0321-primitive-table.py docs/research/poc/primitives` (exit 0). Locator: one
node of the pair, as file number, node `uid`, offset of its label `OF__text` in the decompressed `BDHb` heap.
`null` means the node stores no `primIndex`.

| primResID | primIndex | stored label | file, uid, offset |
|---|---|---|---|
| 1051 | 104 | `"Subtract"` | 05, 167, 7459 |
| 1058 | 35 | `"Decrement"` | 05, 442, 734 |
| 1077 | 31 | `"Path To String"` | 02, 3517, 7277 |
| 1102 | 109 | `"Equal?"` | 02, 1642, 38446 |
| 1111 | 114 | `"Less?"` | 05, 380, 2474 |
| 1113 | null | `"Equal To 0?"` | 04, 673, 3779 |
| 1114 | 1 | `"Greater Or Equal To 0?"` | 03, 1576, 8972 |
| 1128 | 13 | `"Not A Number/Path/Refnum?"` | 05, 372, 2703 |
| 1189 | 25 | `"To Lower Case"` | 03, 843, 8510 |
| 1419 | 193 | `"Build Path"` | 01, 1240, 10559 |
| 1420 | 194 | `"Strip Path"` | 01, 1137, 10835 |
| 1535 | 128 | `"Match Pattern"` | 06, 2502, 10819 |
| 1809 | 139 | `"Array Size"` | 03, 1805, 1902 |
| 1900 | 207 | `"Reverse 1D Array"` | 05, 723, 214 |
| 1901 | 208 | `"Search 1D Array"` | 03, 532, 9311 |
| 8010 | 349 | `"Open VI Reference"` | 01, 43, 19541 |
| 8011 | 350 | `"Close Reference"` | 01, 152, 18311 |
| 8016 | 455 | `"To More Specific Class"` | 02, 3330, 1985 |
| 8056 | 391 | `"Delete"` | 06, 3960, 5951 |
| 8083 | 452 | `"List Folder"` | 03, 716, 2711 |
| 8204 | 374 | `"Set Variant Attribute"` | 02, 915, 47761 |
| 8205 | 375 | `"Get Variant Attribute"` | 02, 615, 40166 |
| 8206 | 376 | `"Delete Variant Attribute"` | 02, 4261, 43392 |
| 9108 | 479 | `"Obtain Queue"` | 04, 188, 15448 |
| 9109 | 480 | `"Release Queue"` | 04, 304, 12815 |
| 9113 | 485 | `"Dequeue Element"` | 04, 72, 16866 |

**26 pairs, none with two different labels.** Some pairs also have nodes without a label (e.g. `1077/31`);
that is not a conflict. Unlabelled in all six files, so no name: `1057/34`, `1062/96`, `1064/29`, `1112/6`,
`1117/4`, `1188/24`, `1340/163`, `1516/136` (the eight of `note.md`).

**Can a label be an edited text?** The six original corpus files store no label text on any `prim` node, and
each copy has the same list of (`uid`, pair) as its original. So every text above appeared with the owner's
save, and `note.md` says none was typed. That a shown label is the function's own name is **unverified**;
`note.md` records no comparison with Context Help. `"Delete"` names no object; it is kept as stored.
Elsewhere in the corpus, stored labels agree for three pairs (`Strip Path` 3 nodes, `To More Specific Class`
4, `Close Reference` 1). The other two stored labels are on unnamed pairs: `Critical Priority` (`1057/34`)
and `Empty Array?` (`23063/521`). A file's own label is therefore never used as `function.name`.

**Fixtures** (same script on `docs/research/poc/pair/fixtures`): four `prim` nodes, all `(no label)`
(`1050/103` twice, `1051/104` twice). They add no pair and no conflict.

**Second method.** pylabview `5f20e23d` read file 04 by itself (heap objects with an `OF__primResID` child,
their `OF__label/OF__textRec/OF__text`): 9 nodes, 7 with a label, 2 without (`1064/29`, `9113/485`). The sorted
(`uid`, `primResID`, label) list equals the script's.

## Coverage

actor-framework `371c631c`, each distinct file once (415 files, 415 distinct sha256, none refused, 200 with
`prim` nodes). The six labelled copies are not added: their originals are in the corpus.

| `prim` nodes | count |
|---|---|
| all | 1025 |
| with a name from the table | **754 (73.6%)**, equal to `note.md` |
| without: the eight unlabelled pairs | 83 |
| without: 60 pairs not in the six files | 188 |

26 of 94 pairs are named. Most frequent unnamed: `1516/136` 28, `1112/6` 15, `1340/163` 13; `1050/103` (Add)
has 9 nodes here. Subtract has 4. Only class `SL__prim` is counted.

## Choice

**Commands.** `read-diagram-graph` and `read-diagram-node`. Today they print neither number: a function node
shows `"class_name": "SL__prim"` only. So the change adds the numbers together with the name.

**Key `function`**, directly after `class_name`, in:

1. every node row of `diagram_graph.nodes.nodes`;
2. `diagram_node.node`;
3. every end object of `diagram_node.rows` (built by `heapnode._end`), with null when the end is not found.

Its value is `null` unless `class_name` is `SL__prim`; then exactly `{"primResID", "primIndex", "name"}` in
this order. Structure `chain` items get no key (never `SL__prim`).

- `primResID`, `primIndex`: the first direct child `OF__primResID` / `OF__primIndex` of the node, read by
  `heapgraph._int` (signed big-endian, 1 to 4 bytes); `null` when absent or of another length.
- `name`: the table string for the exact pair. `null` when the pair is not in the table, when `primResID` is
  `null`, or when an `OF__primIndex` entry exists but is unreadable. The `(1113, null)` row matches only a node
  with **no** `OF__primIndex` entry. No fallback by `primResID` alone, and no name from a label.

`label` and every other key keep their values.

**Table provenance**, key `function_names`, in every non-null `diagram_graph` (directly after `rule`) and
`diagram_node` (directly after `save_versions`), constant:

```json
{"entries": 26, "made_from": "labels shown on functions in six actor-framework VIs",
 "declared_versions": ["26008000", "26118001"], "checked_in_labview": false}
```

The two values are what each of the six files declares (`LVSR`, `vers`); neither is verified as the version
that saved it. The labels are English. A name is given whatever version the read file declares.

**Limit texts** (both become false as written):

- `heapgraph.LIMITS`: replace `A node is not given a primitive or callee name,` by
  `A node is not given a callee name, function.name is looked up from two stored numbers in a table made from labels of one LabVIEW version (not read from this file, not checked in LabVIEW),`
- `heapnode.LIMITS`: replace `a primitive is not named` by
  `a function is named only by function.name, from a table made from labels of one LabVIEW version and not checked in LabVIEW,`

**No new option, refusal or cap.** A name has at most 25 characters; rows keep the existing limits.

**Left out:** `read-heap-values`, `read-heap-tree`, `read-heap-refs`, `read-heap-wires` and the compare
commands (raw facts); other node classes (`SL__aBuild`, `SL__cpdArith`, ...); the 68 unnamed pairs, Add
among them; other languages. Naming Add needs the owner to save one VI with a visible Add label.

## Test values

Read with `--heap BDHb` (graph) or `--uid` (node). The `uid` is the locator.

| file under `docs/research/poc/` | sha256 | uid | expected `function` |
|---|---|---|---|
| `primitives/01-Build Concrete Do.vi` | `b940df7837ce9a2ae9eda25a0fd50aede749a70d5dd41655e05f70f7adca8366` | 1240 | `1419, 193, "Build Path"` |
| `primitives/04-Launch Actor Core.vi` | `3f04340420537a0f4fd17622d1796337efa23d996699e9dee658741ff1e19ae1` | 673 | `1113, null, "Equal To 0?"` |
| same | same | 628 | `1064, 29, null` (**no name**) |
| `primitives/05-Controls to Connector Pane.vi` | `e9ac9ca5a870a30bc918a6d3ddc45c96f3ab68edb296cca548034f8db98d92e4` | 442 | `1058, 35, "Decrement"` |
| `pair/fixtures/subtract-normal.vi` | `5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4` | 355 | `1051, 104, "Subtract"` (`label` null) |
| `pair/fixtures/add-normal.vi` | `b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698` | 285 | `1050, 103, null` |

Synthetic `SL__prim` (class 47) nodes; tag 203 is `OF__primResID`, 202 `OF__primIndex`; bodies in hex:

| 203 | 202 | expected |
|---|---|---|
| `058b` | `00c1` | `1419, 193, "Build Path"` |
| `058b` | `00c2` | `1419, 194, null` |
| `058b` | `c1` | `1419, -63, null` (signed) |
| `058b` | none | `1419, null, null` |
| `0459` | none | `1113, null, "Equal To 0?"` |
| `0459` | `0000000001` | `1113, null, null` (unreadable is not absent) |
| none | `00c1` | `null, 193, null` |
| `0422` | `23` | `1058, 35, "Decrement"` |

Also: a non-`SL__prim` node with both children gives `"function": null`; an `SL__prim` with a stored label
`Critical Priority` and pair `1057/34` keeps that `label` and has `name` null.

## Design facts

- `src/lvagent/heapgraph.py`: add the two names to `_WANTED` (:86), else `kid()` does not keep them;
  `_int` (:232); node row `_row` (:421, `class_name` at :433); graph dict with `rule` (:652);
  `LIMITS` (:39).
- `src/lvagent/heapnode.py`: `_END_KEYS` (:28, add `function` after `class_name` so a missing end has null);
  `_head` (:264, dict at :278); `_end` (:285, dict at :294); result dict `save_versions` (:367); `LIMITS` (:13).
- Fixture builders: `tests/test_read_diagram_graph_cli.py` `obj` (:49), `lst` (:53), `top` (:77), `built`
  (:104); leaf entries with `heap_support.leaf`, as in `test_read_diagram_graph_names.py` (:185).
- Exact texts and key lists that change: `tests/heap_support.py` `GRAPH_LIMITS` (:1129), the same line in
  `docs/product/cli.md` (:847), `ROW_KEYS` (`test_read_diagram_graph_cli.py:33`).
- Row limits: default 200, maximum 1000.
- **stdout size**, `read-diagram-graph` on `primitives/02-Add Actor.vi` (154 nodes, 33 `prim`, 27 named, one
  page): before 932,755 bytes; with the `function` key 940,597 (+7,842, 0.8%), measured by patching `_row` in
  memory; `function_names` adds about 0.2 KB more.

**Unverified LabVIEW behaviour:** that a shown label is the function's default name; that it is the same in
other versions; that saving in 26.x keeps the meaning of an older pair (only the numbers were compared); that
one pair means one function in every version.

## Files

- New `src/lvagent/primnames.py`: the 26-entry dict keyed `(primResID, primIndex or None)` and the
  `function_names` constant; data only.
- Change `src/lvagent/heapgraph.py` and `heapnode.py` as above; no change to `cli.py`.
- New `tests/test_primitive_names.py`: the two test-value tables, key order in the three places, and that the
  dict equals the labels the 0321 script reads from the six files (26 pairs, no conflict).
- `docs/product/cli.md`: new section `## Reading slice 41: function names` after slice 40, and the changed
  keys and limit texts in slices 24 and 39.
