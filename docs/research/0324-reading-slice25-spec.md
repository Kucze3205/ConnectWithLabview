# Reading slice 25 spec: `read-connector-pane`

Source of counts and rules: `docs/research/0324-reading-slice25-measurements.md`, cited as `M§<section>`. "Spec choice" marks a decision made here, not a measured fact. No LabVIEW was run.

## Scope

`read-connector-pane` lists the connected connector pane slots of one VI file: slot number, control label, type, direction. The evidence is a parser reading of `FPHb` bytes, checked on the 415 `actor-framework/` files (M§Slot rule), not LabVIEW behaviour. The caller finds the callee file with `read-link-entries` (the path whose file name is the node label) and joins `rows[].slot` to the node's terminal `slot` from `read-diagram-graph`; the command reads one file only (M§Choice).

## Interface

```
read-connector-pane FILE --expect-sha256 HEX [--offset N] [--limit N]
```

No `--heap`: the pane is only in `FPHb` (M§Choice). `--offset` is at least 0, default 0; `--limit` 1 to 1000, default 200 (M§Choice). One JSON object, `indent=2`.

New module `src/lvagent/heappane.py`:

- constants `LIMITS`, `RULE`, `DEFAULT_LIMIT = 200`, `MAX_LIMIT = 1000`; `TEXT_LIMIT` is `heapgraph.TEXT_LIMIT` (256);
- `new_pane_result(command, path=None)`: `xmlread.new_result(command, path, connector_pane=True)` with `result["limits"] = LIMITS`;
- `pane(raw, offset, limit)`: the `connector_pane` object, or raises `rsrcread.Refusal`;
- `read_connector_pane(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT)`: returns `(result, exit code)`; on success `status` is `read` and `message` is `connector pane listed as computed; see limits`.

The result is that of `new_result` with `version_declaration` set as for `diagram_graph` and one new last key `connector_pane`, null until a read succeeds.

`connector_pane` keys, in order: `selected` (`"FPHb"`), `block` (`type`, `id`, `offset`, `length` of the `FPHb` block), `save_versions` (`rsrcread.save_versions(raw, blocks)`), `compression` (`{"algorithm": "zlib", "declared_size": declared, "compressed_length": block["length"] - 4}`), `framing`, `rule` (a copy of `RULE`), `summary` (`{"connected": n}`), `con_id`, `slot_count`, `slots`.

- `framing`: `heap_bytes`, `heap_sha256`, `entries` (tuples yielded by the walk, closes included), `end_offset` (end of the last one, 4 if none), `max_depth` (largest `depth` yielded, 0 if none), `balanced` (true).
- `slots` keys, in order: `total_rows`, `offset`, `limit`, `returned`, `next_offset` (`offset + returned` if below `total_rows`, else null), `text_limit` (256), `rows`.
- Row keys, in order, all present: `slot`, `dco`, `ddo_class`, `label`, `label_hex`, `label_truncated`, `type`, `flat_index`, `direction`, `obj_flags`.

`LIMITS`, one string, exactly:

```python
LIMITS = (
    "No LabVIEW was run. Slots, the pattern id, the slot count, labels, types and directions are "
    "the parser's reading of FPHb entries under the listed rules, checked on one family of files. "
    "A slot is not verified to be the connector index LabVIEW shows, con_id is a raw number with "
    "no geometry, and direction is bit 0 of the stored object flags, not LabVIEW's meaning. Empty "
    "slots are not listed. Default values and wiring requirement flags are not read. A label is "
    "stored text, not a verified terminal name. No behaviour is claimed.")
```

`RULE`, exactly:

```python
RULE = {
    "pane": "the first OF__conPane entry under SL__rootObject > OF__root; con_id is its "
            "OF__conId, slot_count the attribute -5 of its OF__cons",
    "slot": "one row per SL__arrayElement of OF__cons in stored order; attribute -6, else the "
            "previous slot + 1, the first 0",
    "dco": "uid of the OF__ConnectionDCO child, joined to the first SL__fPDCO with that uid",
    "label": "the OF__textRec text of the first SL__label with OF__partID 16 in the "
             "OF__partsList of the DCO's OF__ddo",
    "type": "the OF__typeDesc of the DCO joined to VCTP through DTHP as read-heap-values "
            "--types does",
    "direction": "bit 0 of OF__objFlags: set is indicator, clear is control",
}
```

### Collection rules (normative)

Terms (spec choice unless cited):

- Entries are the tuples of `heapread.walk(h)` (`heapread.py:101`): `(index, start, end, depth, scope, tag, form, name, size, pairs, body)`. The **children** of an `open` entry are the `open` and `leaf` entries directly inside it, in stored order. A `close` is never a child.
- **Attribute k** is the value of the last pair with id k, else absent. The **class** is `heapnames.class_name(tag, value of attribute -2)`, else none.
- **The child N** is the first child named N. Later ones are ignored, even when the first is unusable.
- **int(e, w)** is `int.from_bytes(e.body, "big", signed=True)` when e exists and its body has 1 to w bytes, else null.

Rules (M§Slot rule, M§Choice):

1. **Pane**: the first `open` entry named `OF__conPane` with exactly two open ancestors, named `SL__rootObject` (outer) and `OF__root`.
2. `con_id` = int(child `OF__conId` of the pane, 4). `cons` = child `OF__cons` of the pane; `slot_count` = its attribute -5, else null. Without a pane both are null and there are no rows.
3. **Elements**: every child of `cons` named `SL__arrayElement` (its class is not checked), in stored order. `slot` = its attribute -6, else the previous element's slot + 1; for the first element 0. `dco` = attribute -3 of its child `OF__ConnectionDCO`, else null. `total_rows` and `connected` are the number of elements.
4. **Page**: elements `offset` to `offset + limit - 1`. Keep only their `(slot, dco)`; count the others.
5. **Record of a uid u** (second walk, only for the non-null `dco` of the page): the first entry in walk order, anywhere in the heap, of class `SL__fPDCO` with attribute -3 equal to u. Elements that share a `dco` get the same record. A null `dco` or no record gives a row with `slot` and `dco` and null in the other eight keys.
6. From the record: `typeid` = int(child `OF__typeDesc`, 8); `obj_flags` = int(child `OF__objFlags`, 4); `ddo` = child `OF__ddo`; `ddo_class` = the class of `ddo`, else null.
7. **Label**: in the child `OF__partsList` of `ddo`, the first child of class `SL__label` whose int(child `OF__partID`, 4) is 16. Part 82 is the caption and often comes first (M§Slot rule). The text is the child `OF__textRec` of that label, then its child `OF__text`. With no such label, textRec or text, `label`, `label_hex` and `label_truncated` are null (no later label is tried). Else `body` is the text body (`b""` if None) and `head = body[:256]`: ASCII `head` gives `label` = its text and `label_hex` null; otherwise `label` null and `label_hex = head.hex()`; `label_truncated = len(body) > 256`.
8. `direction`: null when `obj_flags` is null; `"indicator"` when `obj_flags & 1`, else `"control"`. `obj_flags` is the raw integer.
9. **Types**: for each row with a `typeid`, in row order, build `{"kind": "typeid", "state": "decoded", "value": {"typeid": typeid}}` and call `heapvalues.attach_types(raw, blocks, requests)` (`heapvalues.py:532`) exactly once, also with an empty list, so that `VCTP`/`DTHP` refusals do not depend on the page. `type` = `request["type"]["type_label"]`, `flat_index` = `request["type"]["flat_index"]`; both null without a typeid or when `request["type"]` is None.

Order inside `pane`: `rsrcread.parse`, `select_block(raw, blocks, "FPHb")`, `decompress`, walk 1 (rules 1 to 4, `framing`), walk 2 (rules 5 to 7), rule 9, `save_versions`. A `heapread.Stop` becomes `rsrcread.Refusal(stop.reason, f"FPHb: {stop.text} (entry_offset {stop.offset})")`, without the parenthesis when the offset is None, as `heapgraph.graph` does. Memory follows the page and the walk depth, not the entry count.

## Refusals

The reasons, exit codes and check order of `read_diagram_graph` (`heapgraph.py:423`), with `FPHb` as the only heap; no new reason (M§Design facts). A refusal carries no partial list (`connector_pane` null).

1. `lstat` fails or the path is not a regular file: `path-not-regular-file`.
2. Size above `heapread.MAX_SIZE`: `file-too-large` (`size` set).
3. Family not readable (`sha256`, `size`, `family` set): `unsupported-family` (`gap` set).
4. Hash differs: `original-hash`.
5. From `pane`: the container reasons of `rsrcread.parse`, the `heap-*` reasons (block, decompression, walk, entry cap), and the `VCTP`/`DTHP` reasons including `type-list-malformed`.

Exit codes: read 0; usage and `path-not-regular-file` 1; `unsupported-family` 3; all others 2. A usage error gives the pane result shape with `LIMITS` and `connector_pane` null.

Odd content is null or a row, never a refusal (M§Choice): no pane, missing `con_id` or count, a `dco` without a record, a repeated uid or pane (first wins), a repeated slot or a slot outside `slot_count` (listed as computed).

## Cost bound

Two linear walks over at most 16 MiB and 2,000,000 entries; memory follows the page (M§Choice). Each row is bounded: 256 label bytes, names from the pinned tables, integers. Measured on a prototype at 2,000,000 entries: 2.89 s and 40 MB peak for 1,000 controls with worst labels, 5.36 s and 51 MB for 661,997 pane elements (M§Cost). A 16 MiB heap with fewer, larger entries was not timed.

Named worst page (test F5): 1,000 rows, each label 257 bytes of `0x01`. Its stdout is at most **2,200,000 bytes** (M§Cost).

## Tests

Expected values are the ones below, never the output of the command under test.

### Helpers added to `tests/heap_support.py`

`PANE_COMMAND = "read-connector-pane"`; `PANE_LIMITS` and `PANE_RULE`, typed again from the texts above (not imported); `pane_argv(path, sha=None, *extra)`, `read_pane(path, sha=None, *extra)` and `pane_stdout(path, *extra)`, shaped as `graph_argv`, `read_graph`, `graph_stdout` without `--heap`; and the second method, on the separate parse `second_parse`, by tag numbers only (the tags and class 18 were read from `Priority Dequeue.vi` while writing this spec):

```python
def second_pane(h):
    """`(slot, dco, OF__conNum or 0)` per connector pane element of the FPHb `h`."""
    root = {"tag": None, "attrs": {}, "body": b"", "kids": []}
    stack = [root]
    for e in second_parse(h):
        if e["scope"] == 2:
            stack.pop()
            continue
        item = {"tag": e["tag"], "attrs": dict(e["attrs"]), "body": e["body"], "kids": []}
        stack[-1]["kids"].append(item)
        if e["scope"] == 0:
            stack.append(item)

    def kid(item, tag):
        return next((k for k in item["kids"] if k["tag"] == tag), None)

    cons = kid(kid(kid(root["kids"][0], 214), 38), 42)  # OF__root, OF__conPane, OF__cons
    con_num, pending = {}, [root]
    while pending:
        item = pending.pop()
        pending += reversed(item["kids"])
        if item["attrs"].get(-2) == 18 and -3 in item["attrs"]:  # SL__fPDCO
            num = kid(item, 37)  # OF__conNum
            con_num.setdefault(item["attrs"][-3], 0 if num is None else
                               int.from_bytes(num["body"], "big", signed=True))
    rows, slot = [], -1
    for element in cons["kids"]:
        if element["tag"] == -6:
            slot = element["attrs"].get(-6, slot + 1)
            ref = kid(element, 0)  # OF__ConnectionDCO
            uid = None if ref is None else ref["attrs"].get(-3)
            rows.append((slot, uid, con_num.get(uid)))
    return rows
```

### `tests/test_read_connector_pane_cli.py` [fix], never skipped, 9 methods

Imports `heap_support as hs`, `read_support as rs`, `rsrc_support as rsrc`, and `desc, dthp, vctp_block, vctp_data` from `test_read_heap_constants_cli`. The classes 127 and 500 and part 16 are from M§Slot rule, the 256-byte cap from M§Design facts; the numeric tags and the other classes were read from `Priority Dequeue.vi` while writing this spec. Builders, exactly:

```python
def obj(cls, uid, *kids, tag=-6):
    return hs.node(tag, *kids, uid=uid, attrs=[(-2, cls)])


def elem(dco, slot=None):
    kids = [] if dco is None else [hs.leaf(0, b"", uid=dco)]
    return hs.node(-6, *kids, attrs=[(-2, 500)] + ([] if slot is None else [(-6, slot)]))


def pane(*elems, con_id=4815, count=12):
    ident = [] if con_id is None else [hs.leaf(36, struct.pack(">h", con_id))]
    cons = hs.node(42, *elems, attrs=[] if count is None else [(-5, count)])
    return obj(127, None, *ident, cons, tag=38)


def lab(part, text):
    return obj(10, None, hs.leaf(192, struct.pack(">b", part)),
               obj(1, None, hs.leaf(3, text), tag=270))


def fpdco(uid, typeid=None, flags=None, ddo=None, labels=()):
    kids = []
    if typeid is not None:
        kids.append(hs.leaf(283, struct.pack(">b", typeid)))
    if flags is not None:
        kids.append(hs.leaf(172, flags.to_bytes(3, "big")))
    if ddo is not None:
        kids.append(obj(ddo, None, hs.node(194, *labels), tag=52))
    return obj(18, uid, *kids)


def fp(*parts):
    return hs.forest(obj(76, None, *parts, tag=214))


def built(h):  # typeid 1 Boolean, typeid 2 int32
    raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), h, "FPHb")
    data = vctp_data([desc(0x21), desc(0x03)], [0, 1])
    return hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(2, 1)})


def shape():
    return fp(pane(elem(21), elem(22), elem(23, 4), elem(99, 8), elem(None)),
              pane(elem(24), con_id=1, count=1),
              fpdco(21, 1, 66049, 79, (lab(82, b"cap"), lab(16, b"done?"), lab(16, b"later"))),
              fpdco(22, 2, 65664, 80, (lab(16, b"\xe9t\xe9"),)),
              fpdco(23),
              fpdco(21, 2, 65664, 80, (lab(16, b"dup"),)))


def worst():
    dcos = [fpdco(100 + i, 1, 66049, 79, (lab(16, b"\x01" * 257),)) for i in range(1000)]
    return fp(pane(*[elem(100 + i) for i in range(1000)]), *dcos)


F1_ROWS = [  # in row key order
    (0, 21, "SL__stdBool", "done?", None, False, "Boolean", 0, "indicator", 66049),
    (1, 22, "SL__stdNum", None, "e974e9", False, "NumInt32", 1, "control", 65664),
    (4, 23, None, None, None, None, None, None, None, None),
    (8, 99, None, None, None, None, None, None, None, None),
    (9, None, None, None, None, None, None, None, None, None)]
```

| test | input | expected |
|---|---|---|
| F1 `test_f1_shape` | `built(shape())` (M§Slot rule, M§Choice) | exit 0, `read`; result, `connector_pane`, `slots` and row key orders as in `## Interface`; `selected` `FPHb`; `rule` = `PANE_RULE`; `limits` = `PANE_LIMITS`; `con_id` 4815, `slot_count` 12, `connected` 5; `total_rows` 5, `returned` 5, `next_offset` null, `text_limit` 256; rows = `F1_ROWS`; `second_pane(shape())` slots and dcos equal those of the rows |
| F2 `test_f2_missing_pane` | `built` of (a) `fp(fpdco(21))`; (b) `fp(pane(con_id=None, count=None))`; (c) `fp(obj(76, None, pane(elem(21)), tag=214))`, a pane one level too deep | (a), (b), (c): exit 0, `con_id` null, `slot_count` null, `connected` 0, rows `[]` |
| F3 `test_f3_paging` | `built(fp(pane(*[elem(100 + i) for i in range(5)])))` | `--offset 1 --limit 2`: slots 1, 2, `returned` 2, `next_offset` 3; `--offset 4`: slot 4, `returned` 1, `next_offset` null; `--offset 9`: `returned` 0, `next_offset` null; `total_rows` and `connected` 5 each time |
| F4 `test_f4_label_cap` | `built(fp(pane(elem(21)), fpdco(21, labels=(lab(16, T),), ddo=79)))` | `(label, label_hex, label_truncated)` for T = `b"a"*256`: `("a"*256, None, False)`; `b"a"*257`: `("a"*256, None, True)`; `b"\xff"*257`: `(None, "ff"*256, True)`; `b""`: `("", None, False)`. In each: `type`, `direction`, `obj_flags` null |
| F5 `test_f5_worst_page` | `built(worst())`, `--limit 1000` | exit 0, `returned` 1000, every `label_truncated` true, `len(stdout.encode()) <= 2_200_000` |
| F6 `test_f6_refusals` | `raw = built(shape())`, each case below | each: `connector_pane` null and the listed `(exit, reason)` |
| F7 `test_f7_usage` | `hs.fixture(hs.ADD)`: no `--expect-sha256`; `--limit 0`; `--limit 1001`; `--offset -1`; hash `"z"*64`; extra `--heap FPHb` | each `(1, "usage")`, `status` `error`, `connector_pane` null, `limits` = `PANE_LIMITS` |
| F8 `test_f8_real_process` | `rs.run_cli(*hs.pane_argv(path, None, "--limit", "2"))` on `built(shape())` | returncode 0; stdout equals `json.dumps(json.loads(text), indent=2) + "\n"`; stderr empty |
| F9 `test_f9_docs` | `docs/product/cli.md`, `## ` headings | `headings[-1] == "## Reading slice 25: connector pane"`, `headings[-2] == "## Reading slice 24: diagram graph"`; the last section contains the usage line, and `PANE_LIMITS` is one of its lines |

F6 cases:

| file | `(exit, reason)` |
|---|---|
| `hs.rebuild(raw, drop={("FPHb", 0)})`, and the same for `VCTP` | `(2, "heap-block-missing")` |
| `hs.with_heap(raw, b"\x00\x00\x00\x09", "FPHb")`, also with `--offset 100`; message starts `FPHb: ` | `(2, "heap-length-prefix")` |
| `hs.with_heap(raw, hs.heap(struct.pack(">H", 5 << 13 \| hs.LEAF << 10 \| 36)), "FPHb")` | `(2, "heap-sizespec-5")` |
| `hs.rebuild(raw, {("VCTP", 0): vctp_block(b"\x00\x00\x00\x01")})`, also with `--offset 100` | `(2, "type-list-malformed")` |
| `raw` with `sha=hs.WRONG` | `(2, "original-hash")` |
| a symlink to the file of `raw`, `sha=hs.WRONG` | `(1, "path-not-regular-file")` |
| the bytes of `raw` in a file named `x.bin` | `(3, "unsupported-family")` |

### `tests/test_read_connector_pane_cases.py` [env], 6 methods

Two classes, each skipping as a whole through `setUpClass` (`if rs.cache_root() is None: raise unittest.SkipTest(...)`), as `test_read_diagram_graph_cases.py` does.

Class `Corpus`: `rsrc.cache_vi_files()["actor-framework"]`, each read once with `heappane.pane(raw, 0, 1000)`.

- `test_e1_totals` (M§Coverage, M§Test values): 415 files; 1,564 rows = 655 `indicator` + 909 `control`; `slot_count` sum 4,962; `con_id` counts `{4815: 412, 4812: 2, 4801: 1}`; `(con_id, slot_count)` pairs only `(4815, 12)`, `(4812, 8)`, `(4801, 2)`; 380 files with a row; every row has a label, a `type` and a `ddo_class`; 7 files have two rows of equal label.
- `test_e2_second_method` (M§Slot rule, M§Test values): on every file, `[(slot, dco)]` of the rows equals that of `hs.second_pane(hs.heap_of(raw, "FPHb"))`, and there `slot` equals the third value (`OF__conNum`, absent = 0).

Class `WorkedVIs` (M§Test values): `path = rs.cache_root() / name` (`cache_root()` is the `actor-framework/` directory, as in the slice 24 worked VIs); assert the file's sha256, then `con_id`, `slot_count` and the whole row list, through `hs.read_pane(path)`. One method per entry, `test_e3` to `test_e6`:

```python
AF = "Core/ActorFramework/"
WORKED = {  # name: (sha256, con_id, slot_count, rows)
    # rows of e3: (slot, label, type, direction, ddo_class, dco, obj_flags, flat_index)
    AF + "Message Priority Queue/Priority Dequeue.vi": (
        "b78e96ec61989e41bbfceb4e30e67c79b388fb86e6f5540bb719adc316a77173", 4815, 12, [
            (0, "error out", "Cluster", "indicator", "SL__stdClust", 1229, 66049, 3),
            (1, "timed out?", "Boolean", "indicator", "SL__stdBool", 1990, 66049, 4),
            (2, "element", "Refnum", "indicator", "SL__udClassDDO", 847, 66049, 5),
            (3, "Priority Queue out", "Refnum", "indicator", "SL__udClassDDO", 698, 66049, 6),
            (4, "priority", "NumInt32", "indicator", "SL__stdNum", 737, 66049, 7),
            (8, "error in (no error)", "Cluster", "control", "SL__stdClust", 1173, 66048, 9),
            (9, "timeout in ms (-1)", "NumInt32", "control", "SL__stdNum", 466, 66048, 10),
            (11, "Priority Queue in", "Refnum", "control", "SL__udClassDDO", 589, 65664, 11)]),
    # rows of e4, e5: (slot, label, type, direction)
    # e4: an empty caption comes before the name label
    "Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi": (
        "377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180", 4815, 12, [
            (0, "Path out", "Path", "indicator"), (1, "Cancelled?", "Boolean", "indicator"),
            (2, "Name", "String", "indicator"),
            (3, "Use Reference Method out", "Boolean", "indicator"),
            (8, "Start Path", "Path", "control")]),
    # e5: another pattern, gaps in attribute -6
    AF + "Actor/Handle Last Ack Core.vi": (
        "76488862cf3f78d1f03dcccb5eecad7abfbf83e210470c4ac8260f0b29f332d2", 4812, 8, [
            (0, "error out", "Cluster", "indicator"), (3, "Actor out", "Refnum", "indicator"),
            (4, "error in (no error)", "Cluster", "control"),
            (6, "Last Ack", "Refnum", "control"), (7, "Actor in", "Refnum", "control")]),
    # e6: empty pane
    "Tooling/Run all tests.vi": (
        "2837e001b12bfdfb03a759ab54d8d5c94b36340cadcf83142145b48386e033a3", 4815, 12, []),
}
```

### C11 suite counts

Current tree, run for this spec with `python3 -B -m unittest discover -s tests`: with `LABVIEW_ENVIRONMENT` `Ran 1022`, `OK`; without it `Ran 942`, `OK (skipped=83)`.

This slice adds 9 [fix] methods and 6 [env] methods in 2 `setUpClass` classes. Expected: with the environment `Ran 1037` (+15), `OK`; without it `Ran 951` (+9), `OK (skipped=85)` (+2).

## Files

Closed list (M§Design facts). Line numbers are those of the current tree.

New:

- `src/lvagent/heappane.py`
- `tests/test_read_connector_pane_cli.py`, `tests/test_read_connector_pane_cases.py`

Changed product and support:

- `src/lvagent/cli.py`: add `heappane` to the import (`:17`); `PANE_COMMANDS = ("read-connector-pane",)`, appended last to `READ_COMMANDS` (`:35-39`); its parser after the `read-diagram-graph` parser (`:570-586`), before `return parser`: `file`, `--expect-sha256` (required, `_sha256_arg`), `--offset` (`_paging_arg(0)`, default 0), `--limit` (`_paging_arg(1, heappane.MAX_LIMIT)`, default `heappane.DEFAULT_LIMIT`); in `_new_read_result` (`:606`) return `heappane.new_pane_result(command, path)`; dispatch (`:661`) to `heappane.read_connector_pane(args.command, args.file, args.expect_sha256, args.offset, args.limit)`.
- `src/lvagent/xmlread.py` `new_result` (`:52`): flag `connector_pane=False`; when set, the new last key `connector_pane = None` and `version_declaration` as for `diagram_graph`.
- `docs/product/cli.md`: new last section `## Reading slice 25: connector pane` after slice 24: the usage line, the result keys, the join with `read-link-entries` and `read-diagram-graph` (`## Scope`), and `LIMITS` as one line.
- `tests/heap_support.py`: the helpers of `## Tests`.

Existing test edits (hits checked by one Grep of `tests/`):

| file:line | old text | new text |
|---|---|---|
| `test_read_diagram_graph_cli.py:336-337` | `headings[-1]` (both lines) | `headings[-2]` |
| `test_read_heap_refnum_cli.py:188` | `headings[-2]` | `headings[-3]` |
| `test_read_heap_wires_cli.py:463` | `headings[-3]` | `headings[-4]` |
| `test_read_heap_cluster_cli.py:357` | `headings[-4]` | `headings[-5]` |
| `test_read_heap_typedef_cli.py:282` | `headings[-5]` | `headings[-6]` |
| `test_read_heap_strings_cli.py:300` | `headings[-6]` | `headings[-7]` |
| `test_read_heap_constants_cli.py:449` | `headings[-7]` | `headings[-8]` |
| `test_read_heap_types_cli.py:298` | `headings[-8]` | `headings[-9]` |
| `test_read_link_entries_cli.py:106` | `READ_COMMANDS[-3]` | `READ_COMMANDS[-4]` |
| `test_read_type_list_cli.py:155` | `READ_COMMANDS[-2]` | `READ_COMMANDS[-3]` |
| `test_read_type_list_cli.py:156` | `READ_COMMANDS[-3]` | `READ_COMMANDS[-4]` |
| `test_read_link_entries_cli.py:110`, `test_read_type_list_cli.py:160`, `test_compare_heap_cli.py:145`, `test_read_heap_refs_cli.py:132`, `test_read_heap_values_cli.py:141` | `read-diagram-graph)"` | `read-diagram-graph, read-connector-pane)"` |
| `test_read_refs_cases.py:351` | `read-diagram-graph)"` | `read-diagram-graph, read-connector-pane)"` |

C11, `test_read_heap_constants_cli.py`: after line 526 add the two lines below; the constants 73 and 865 stay.

```python
        s += _count(REPO / "tests" / "test_read_connector_pane_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_connector_pane_cli.py")
```

Unaffected: `test_read_heap_wires_cli.py:451`, because it asserts an inner substring of the command list.

### Carried edits

Finding 1 of review #1473: in `tests/test_read_diagram_graph_cli.py:323-324` (F8, the six argument cases), replace both lines with:

```python
                code, out, _ = rsrc.run_main_checked(argv)
                result = json.loads(out)
                self.assertEqual(
                    (code, result["reason"], result["diagram_graph"], result["limits"]),
                    (1, "usage", None, hs.GRAPH_LIMITS))
```

It adds no test method.

## Gaps

- **Unverified, no LabVIEW was run**: that slot numbers, `con_id`, the direction bit and `slot_count` mean what the connector pane shows (M§Slot rule).
- One corpus family, save versions 20.0, 21.0 and 24.0 (M§Coverage); other families and versions are unchecked.
- No callee lookup inside the command. Dynamic-dispatch calls (the caller must pick the class) and `vi.lib` callees (absent from the corpus) stay unnamed (M§Choice, M§Coverage).
- Empty slots get no row; `con_id` has no geometry (M§Choice).
- Not read: default values (`read-heap-values`), captions, controls not on the pane, description, the required/recommended/optional flag (no byte identified), type detail beyond the label (`read-type-list` with `flat_index`) (M§Choice).
- Caller terminals join by slot on 1,907 of 1,907 terminals with a callee slot; 3 unwired ones disagree on the type label (M§Coverage). No test repeats this join.
- Timing of a 16 MiB heap with fewer, larger entries (M§Cost).
