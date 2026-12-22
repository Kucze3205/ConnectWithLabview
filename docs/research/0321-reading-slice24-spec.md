# 0321: reader slice 24 spec (`read-diagram-graph`)

`M§<section>` cites `docs/research/0321-reading-slice24-measurements.md`. A reading is a byte rule, not LabVIEW's meaning.

## Scope

One new command, `read-diagram-graph`: one call lists the block diagram's nodes with terminals, types, constants, labels, frames and signal peers (M§Choice). Left out: frame case `ranges`/`range_count` (next slice), primitive and callee names, `primResID`, geometry, flags, enum item names (M§Choice). (spec) marks a decision this file adds to M§Join rules.

## Interface

`read-diagram-graph FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]`; `--limit` 1..1000, default 200; `--offset` >= 0, default 0 (M§Choice). New module `src/lvagent/heapgraph.py`: `HEAPS = ("BDHb",)`, `LIMITS`, `RULE`, `new_graph_result(command, path=None)`, `graph(raw, heap, offset, limit)` (the object below; raises `rsrcread.Refusal`), `read_diagram_graph(command, path, heap, expect_sha256, offset=0, limit=DEFAULT_LIMIT)` returning `(result, exit code)`.

One JSON object, `indent=2`: `xmlread.new_result(command, path, diagram_graph=True)` with `limits = LIMITS`; its new last key `diagram_graph` is null until a read succeeds; then `status` `read`, `message` `diagram graph listed as computed; see limits`.

`diagram_graph` keys in order: `selected, block, front_panel_block, save_versions, compression, framing, names, types, rule, summary, nodes`. `block`, `save_versions`, `compression`, `framing`, `names` are as `heapwires.wires` builds them for `BDHb`; `front_panel_block` is `{type,id,offset,length}` of `FPHb`; `types` is what `heapvalues.attach_types` returns; `rule` is `dict(RULE)`.

`LIMITS` (one string):

> No LabVIEW was run. Nodes, terminals, diagrams, frames and peers are the parser's reading of heap entries under the listed rules, checked on one family of files. A node is not given a primitive or callee name, a slot is not a verified connector index, and source and sink come from the listed order of a signal, not from LabVIEW's meaning of wire direction. A label is stored text, not a verified callee or terminal name. Frame values, default frames and paired registers are unverified. No execution order or behaviour is claimed.

`RULE` (keys in order):

```json
{"node": "a classed array element of a diagram's zPlaneList or nodeList, or of a sequenceList, that owns a termList or sequenceList or is a label; and every front panel terminal",
 "order": "rows in the order the termList of each node opens; a node without one, and a front panel terminal, at its own entry",
 "diagram": "the uid of the nearest enclosing diagram; chain lists structure uid and frame position, outermost first",
 "terminal": "a term or fPTerm entry of a node's termList; the slot is its position there",
 "signal": "the first listed terminal of a signal's first termList is called the source, the others sinks",
 "type": "the typeDesc of the terminal's DCO joined to VCTP through DTHP as read-heap-values --types does",
 "constant": "the ConstValue of a bDConstDCO held inline by a terminal of an sRN node",
 "label": "stored text, ASCII as a string, otherwise hex; the first 256 bytes",
 "reading": "a byte rule fitted on one family of files, not LabVIEW's meaning"}
```

### Collection rules (normative)

**Entries** (both heaps, from `heapread.walk`; `name` is the walk's tag name). *uid* = value of the entry's last attribute -3; *class* = `heapnames.class_name(tag, v)` of its last attribute -2; an entry with attribute -2 is *classed*. *X child* = the first direct child entry named X. An *element* is a classed open entry named `SL__arrayElement`. The *definition* of a uid is the first classed entry (any name) with that uid in that heap. *int(leaf)* = signed big-endian value of a 1..4 byte body, else null.

Numbers, for tests (the product matches names). Tags: `SL__arrayElement` -6, `OF__` + `text` 3, `dIdx` 46, `dco` 48, `ddo` 52, `defaultDiag` 56, `diagramList` 63, `i` 107, `label` 127, `mate` 145, `nodeList` 164, `partsList` 194, `root` 214, `rsrDCO` 216, `selString` 227, `sequenceList` 230, `signalList` 233, `termList` 268, `textRec` 270, `typeDesc` 283, `zPlaneList` 303, `SelectDefaultCase` 565, `ConstValue` 589. Classes `SL__` + `textHair` 1, `label` 10, `fPDCO` 18, `bDConstDCO` 19, `term` 21, `fPTerm` 22, `signal` 23, `diag` 27, `sRN` 29, `lSR` 39, `select` 44, `prim` 47, `parm` 48, `stdNum` 80, `nmxDCO` 98, `selLabel` 149, `flatSequence` 202, `commentNode` 205, `sequenceFrame` 289.

**Nodes** (M§Join rules). A node is (a) every element of class `SL__fPTerm` with a uid; or (b) an element that has an `OF__termList` or `OF__sequenceList` child or is of class `SL__label`, and whose parent is named `OF__sequenceList`, or is named `OF__zPlaneList` or `OF__nodeList` under a parent of class `SL__diag`. Attachments, cosmetics and uid-only references get no row. Row order (spec): by the entry index of the node's `OF__termList` child; a node without one, and every `fPTerm`, by its own entry index. `node` = 0-based row ordinal in the whole heap; `index`, `offset`, `uid`, `class_name` are the element's (`uid`, `class_name` may be null).

**Diagram and chain** (M§Join rules). `diagram` = uid of the nearest proper ancestor of class `SL__diag`, else null. Walking up from the node, each list named `OF__diagramList` or `OF__sequenceList` passed through gives one component `<owner uid>.<k>`: owner = the list's parent, k = 0-based position, among the list's children, of the child passed through. (spec) The `OF__diagramList` of an owner of class `SL__sequenceFrame` gives none; an owner without a uid is written `?`. `chain` = components outermost first joined by `/` (`""` at top), only the innermost 32, `chain_truncated` true when some were dropped (M§Choice). A node that is itself a child of an `OF__sequenceList` leaves that component out of `chain` and reports it as `frame_of`; else `frame_of` is null.

**Frames** (M§Join rules). A node with an `OF__diagramList` child and class not `SL__sequenceFrame`: `frames` = the uids of that list's children. A node with an `OF__sequenceList` child: for each child of the list, the uid of the first `SL__diag`-class child of its `OF__diagramList` child, or null. Every other node (spec: `sequenceFrame` too): `frames`, `frame_count` null. `frame_count` = the full length; `frames` keeps the first 64. `shown_frame` = int of the node's `OF__dIdx` child. `default_frame` = int of the `OF__SelectDefaultCase` child (class `SL__select`) or the `OF__defaultDiag` child (class `SL__commentNode`), else null; `-1` = none. (spec) An absent leaf is null.

**Texts.** The text of an entry E = the body of the `OF__text` child of E's `OF__textRec` child; none if a step is missing. `label`: for class `SL__label` the text of the node; for other nodes the text of its `OF__label` child; for `fPTerm` see below. `selector_text`: the text of the node's `OF__selString` child. Attach both wherever they stand, before or after the `termList` (M§Join rules). Take the first 256 bytes; all ASCII gives the string and `_hex` null, else the string is null and `_hex` is the lowercase hex of those bytes. `_truncated` = body longer than 256. No text: all three keys null.

**Terminals** (M§Join rules). A terminal is an element of class `SL__term` or `SL__fPTerm` with a uid. A later one with a uid already seen is ignored and counted in `duplicate_term_uids`. Its owner: an `fPTerm` owns itself, `slot` null; a `term` whose parent is named `OF__termList` is owned by that list's parent, `slot` = its 0-based position among all the list's children. A terminal without an owner that is a node gets no row and counts in `unowned_terminals`. An `fPTerm` inside another node's `termList` is not listed on that node; positions still count it. A row lists its terminals in entry order; `terminal_count` = all, `terminals` the first 64, `terminals_truncated` (M§Choice). A node may have none.

For each terminal: `uid`; `dco` = uid of its `OF__dco` child (inline or reference), else null; D = the definition of `dco` in `BDHb`, for an `fPTerm` in `FPHb`; `dco_class` = class of D or null. `i` = int of D's `OF__i` child only when `dco_class` is `SL__nmxDCO`. `pair` = uid of D's `OF__rsrDCO` child, else of its `OF__mate` child, else null. For an `fPTerm`, `i` and `pair` are null, and the row's `label` is the text of the first `SL__label`-class child of the `OF__partsList` child of D's `OF__ddo` child (never the `BDHb` label); its `selector_text` is null.

**Type.** typeid = signed big-endian body (1..8 bytes) of D's first `OF__typeDesc` child, else none. For each listed terminal with a typeid pass `{"kind": "typeid", "state": "decoded", "value": {"typeid": n}}` to `heapvalues.attach_types(raw, blocks, rows)`; `type` = `row["type"]["type_label"]`, `flat_index` = `row["type"]["flat_index"]`; without a typeid or a `row["type"]`, both null. `attach_types` runs once per read, also with no rows.

**Constant** (M§Join rules). Only when the node's class is `SL__sRN`, the terminal's own `OF__dco` child has class `SL__bDConstDCO` (inline) and that child has an `OF__ConstValue` child; else `const` null. Pass to the same `attach_types` call `{"kind": "const", "state": "decoded", "_body": bytes(body) if len(body) <= heapvalues.CLUSTER_KEEP else None}`, plus `"_td": typeid` when there is one (spec: whichever of the two leaves comes first). With t = `row["type"]`: `const` = `{"value": t["reading"], "reason": t["reading_reason"]}`, plus `"typedef": t["typedef"]` when t has that key; with t null `{"value": null, "reason": "type-unresolved"}` (spec). If `len(json.dumps(const, separators=(",", ":")))` > 8192 replace it by `{"value": null, "reason": "reading-too-long"}` (M§Choice).

**Signals** (M§Join rules). A signal is an element of class `SL__signal`, numbered in entry order from 0 (the `signal` ordinal of `read-heap-wires`). Its refs = the uids of the leaf children of its first `OF__termList` child (none: empty). The first ref is the `source`, the rest `sink`. A terminal's `signal` and `role` come from the first occurrence of its uid (lowest signal, then position); unused: `signal`, `role` null, `peers` `[]`. A source's peers = `refs[1:]`; a sink's = `[refs[0]]`. A peer is `[owner node uid, slot]`, or `[null, null]` when the ref has no terminal or its terminal has no owning node. `peer_count` = all; `peers` the first 16. `unresolved_refs` counts, over all signals, refs with no terminal.

**Keys.** Row: `node, index, offset, uid, class_name, diagram, chain, chain_truncated, frame_of, frame_count, frames, shown_frame, default_frame, label, label_hex, label_truncated, selector_text, selector_text_hex, selector_text_truncated, terminal_count, terminals_truncated, terminals`. Terminal: `slot, uid, dco, dco_class, type, flat_index, const, i, pair, signal, role, peer_count, peers`. Absent values are null (M§Choice).

`summary`: `nodes, terminals, signals, unowned_terminals, unresolved_refs, duplicate_term_uids` (M§Choice); `terminals` counts distinct terminal uids, owned or not.

`nodes` (the page): `total_nodes, offset, limit, returned, next_offset, terminal_limit` (64), `peer_limit` (16), `text_limit` (256), `frame_limit` (64), `chain_limit` (32), `page_terminal_limit` (4000), `page_constant_limit` (64), `nodes` (the rows). From row `offset`, add rows while `returned < limit`; stop before a row that would take the page's listed terminals past 4,000 or its non-null `const` past 64; the first row is always added (M§Choice). `next_offset` = `offset + returned` if below `total_nodes`, else null.

## Refusals

No new reason; exit codes and `xmlread._finish` as `heapwires.read_heap_wires` (read 0, usage 1, the refusals tested there 2). Reasons (M§Design facts): `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-truncated`, `heap-reserved-scope`, `heap-unbalanced`, `heap-entry-limit`, `type-list-malformed`.

Order: the four path, size, family and hash checks of `read_heap_wires`; `rsrcread.parse`; `BDHb` (select, decompress, walk); `FPHb` (the same); `attach_types` (`VCTP`, `DTHP`). All run for every page: refusals ignore `--offset`/`--limit` (M§Design facts). A `heapread.Stop` of either heap becomes `rsrcread.Refusal(stop.reason, f"{heap}: {stop.text} (entry_offset {stop.offset})")`, without the parenthesis when the offset is None. A refusal has `diagram_graph` null and no partial list. Odd content (unresolved uid, unknown class, no DCO or type) is never a refusal.

## Cost bound

Time linear in the entries of the two heaps, each at most 2,000,000 entries and 16 MiB; memory linear. No search of a sibling list per element (keep child positions while walking), no chain string built for a row outside the page, types and peers only for listed terminals. Per-row caps 64 terminals, 16 peers, 256 text bytes, 64 frames, 32 chain components; page caps 4,000 terminals, 64 constants of 8,192 bytes; stdout at most 14,000,000 bytes (M§Choice, M§Cost).

## Tests

Define `test_` methods directly in their class (C11 reads the source). `tests/heap_support.py` gains `GRAPH_COMMAND`, `GRAPH_LIMITS`, `GRAPH_RULE`, `graph_argv`, `read_graph`, `graph_stdout`, `graph_of_bytes(workspace, raw, *extra)` (like the `wires_*` helpers) and `second_graph(bd, fp)`: the collection rules rewritten over `hs.second_parse` and the numbers above, without `heapgraph`, returning summary and rows without `type`, `flat_index`, `const` (it may name classes with `heapnames.class_name`).

### [env] `tests/test_read_diagram_graph_cases.py`

Two classes, each with `setUpClass` raising `SkipTest` without `LABVIEW_ENVIRONMENT`/`actor-framework/`.

`Corpus`: the 415 files of `rsrc.cache_vi_files()["actor-framework"]`, one `heapgraph.graph(raw, "BDHb", 0, 1000)` each (every file fits one page: at most 154 nodes, 927 terminals, 51 constants; M§Coverage).

- `test_c1_totals`: `nodes` 7,224, `terminals` 30,798 (all listed, max 25 per row), `signals` 9,302, the other summary counts 0, every `next_offset` null (M§Coverage, M§Join rules).
- `test_c2_wires`: every terminal of `heapwires.collect(h, 0, 1000)` (19,478) is listed once, on the row with the same node uid, `slot == term_index` (M§Coverage).
- `test_c3_constants`: 1,177 non-null `const`, each `value`/`reason` equal to `reading`/`reading_reason` of the row of `heapvalues.values(raw, "BDHb", "OF__ConstValue", 0, 1000, types=True)` whose `enclosing[-1]["uid"]` is the terminal's `dco`; 11 `element-unread`, 43 `type-not-scalar` (M§Coverage).
- `test_c4_counts`: 1,655 `SL__fPTerm` rows, all with a label; 11,320 listed terminals with `signal` null; max `peer_count` 8; non-null `pair` by `dco_class`: `SL__lSR` 240, `SL__flatSeqTun` 36, `SL__leftFeedback` 2, `SL__initFeedback` 2 (M§Join rules, M§Coverage).
- `test_c5_second_method`: `second_graph` equals summary and rows (three keys removed) on every file.

`WorkedVIs`, `test_t1`..`test_t4`: the VIs T1-T4 of M§Test values through `hs.read_graph`. Assert every value given there (path under `actor-framework/`, sha256, the three summary counts, the named rows, terminal tuples `slot,uid,dco,dco_class without SL__,type,signal,role,peers`, constants), and `unowned_terminals`, `unresolved_refs` 0. Its "`sRN` 7" is the node's uid, not the row number.

### [fix] `tests/test_read_diagram_graph_cli.py`

Import `desc, vctp_data, vctp_block, dthp` from `test_read_heap_constants_cli`. Exact builders:

```python
def obj(cls, uid, *kids, tag=-6): return hs.node(tag, *kids, uid=uid, attrs=[(-2, cls)])
def lst(tag, *kids): return hs.node(tag, *kids)
def ref(uid, tag=48): return hs.leaf(tag, b"", uid=uid)
def s8(tag, v): return hs.leaf(tag, struct.pack(">b", v))
def rec(raw): return obj(1, None, hs.leaf(3, raw), tag=270)
def term(uid, *kids, cls=21): return obj(cls, uid, *kids)
def signal(uid, *uids): return obj(23, uid, lst(268, *[ref(u, 5) for u in uids]))
def top(z=(), n=(), s=()):
    return hs.forest(obj(27, 1, lst(303, *z), lst(164, *n), lst(233, *s), tag=214))
def const(uid, dco): return term(uid, obj(19, dco, s8(283, 1), hs.leaf(589, b"\x01"), tag=48))

def s_bd():
    inner = obj(27, 20, lst(303, obj(47, 21, lst(268, term(22, ref(12))))))
    select = obj(44, 10, obj(10, 9, rec(b"before"), tag=127),
                 lst(268, term(11, obj(98, 12, s8(107, 2), s8(283, 1), tag=48)), term(13, ref(15))),
                 s8(46, 1), s8(565, -1), obj(149, None, rec(b'"x"'), tag=227),
                 lst(63, inner, obj(27, 30)))
    frame_diag = obj(27, 53, lst(164, obj(29, 54, lst(268, term(55, ref(56))))))
    flat = obj(202, 50, lst(230, obj(289, 51, lst(268, term(52, ref(56))), lst(63, frame_diag))))
    z = [select, obj(10, 40, rec(b"a" * 300)), obj(10, 41, rec(b"\xe9t")), flat, obj(9, 58), term(59)]
    n = [obj(29, 60, lst(268, const(61, 62), term(70, ref(71), cls=22), term(61)))]
    return top(z, n, [signal(80, 61, 11, 999), signal(81, 22, 70)])

def s_fp():
    ddo = obj(80, 72, lst(194, obj(10, 73, rec(b"x in"))), tag=52)
    return hs.forest(obj(18, 71, s8(283, 2), ddo))

def built(bd, fp):   # typeid 1 Boolean, typeid 2 int32
    raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), bd, "BDHb")
    raw = hs.with_heap(raw, fp, "FPHb")
    data = vctp_data([desc(0x21), desc(0x03)], [0, 1])
    return hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(2, 1)})

def caps_heap():
    inner = obj(47, 1000, lst(268, *[term(2000 + k) for k in range(70)]))
    for j in range(33):
        inner = obj(44, 100 + j, lst(268), lst(63, obj(27, 200 + j, lst(303, inner))))
    wide = obj(44, 90, lst(268), lst(63, *[obj(27, 3000 + k) for k in range(70)]))
    return top([inner, wide], [], [signal(80, *range(2000, 2021))])

def page_heap(nodes, each):
    return top([obj(47, 100 + j, lst(268, *[term(1000 + 100 * j + k) for k in range(each)]))
                for j in range(nodes)])

def const_heap(count):
    return top(n=[obj(29, 100 + j, lst(268, const(1000 + j, 2000 + j))) for j in range(count)])

def worst_heap():
    sinks = [8000000 + k for k in range(16)]
    nodes, signals = [], []
    for j in range(1000):
        uids = [100000 + 4 * j + k for k in range(4)]
        text = rec(b"\xe9" * 300)
        nodes.append(obj(44, 10000 + j, hs.node(127, text, attrs=[(-2, 10)]),
                         obj(149, None, text, tag=227), lst(268, *[term(u) for u in uids]),
                         lst(63, *[obj(27, 200000 + 64 * j + k) for k in range(64)])))
        signals += [signal(400000 + u, u, *sinks) for u in uids]
    nodes.append(obj(47, 9000000, lst(268, *[term(u) for u in sinks])))
    for j in range(32):
        nodes = [obj(44, 500 + j, lst(268), lst(63, obj(27, 600 + j, lst(303, *nodes))))]
    return top(nodes, [], signals)
```

Heap `h` is read as `built(h, s_fp())`. Values follow from the rules and M§Choice caps; tuples as in `WorkedVIs`.

1. `test_f1_shape`: on the add fixture, result keys are those of `read-heap-wires` with `diagram_graph` in place of `heap_wires`; all key orders, `LIMITS`, `RULE` exact; two runs give equal stdout.
2. `test_f2_synthetic_graph` (`s_bd`): summary 9/8/2, `unowned_terminals` 1, `unresolved_refs` 1, `duplicate_term_uids` 1; no row for uid 58 or 59. Rows as `node class uid, diagram, chain`:
   - 0 select 10, 1, `""`: frames [20,30], shown 1, default -1, label `before`, selector `"x"` (quotes included); (0,11,12,nmxDCO,Boolean,0,sink,[[60,0]]) `flat_index` 0 `i` 2; (1,13,15,null,null,null,null,[]).
   - 1 prim 21, 20, `10.0`: (0,22,12,nmxDCO,Boolean,1,source,[[70,null]]) `i` 2.
   - 2 label 40: label `"a" * 256`, truncated true. 3 label 41: label null, `label_hex` `e974`, truncated false.
   - 4 flatSequence 50: frames [53], no terminals. 5 sequenceFrame 51: chain `""`, `frame_of` `50.0`, frames null, one terminal slot 0 uid 52 dco 56, `dco_class` null.
   - 6 sRN 54, 53, `50.0`: slot 0 uid 55.
   - 7 sRN 60, 1, `""`: one terminal (0,61,62,bDConstDCO,Boolean,0,source,[[10,0],[null,null]]), `const` `{"value": {"form": "boolean", "width": 1, "body_width": 1, "value": true}, "reason": null}`.
   - 8 fPTerm 70, 1, `""`: label `x in`; (null,70,71,fPDCO,NumInt32,1,sink,[[21,0]]) `flat_index` 1.
3. `test_f3_caps` (`caps_heap`): `total_nodes` 35. Row 33 (uid 1000): `diagram` 200, `chain` = `131.0/130.0/…/100.0` (32 components), `chain_truncated` true, `terminal_count` 70, truncated, 64 listed; first terminal `peer_count` 20, `peers` `[[1000,1]…[1000,16]]`. Row 34 (uid 90): `frame_count` 70, `frames` 3000…3063.
4. `test_f4_paging_terminals`: `page_heap(100, 64)`, with `--limit 1000` and with no `--limit`: `returned` 62, `next_offset` 62; `--offset 62`: 38, null. `page_heap(2, 64)`: `--limit 1` gives 1, 1; `--offset 5` gives 0, null.
5. `test_f5_paging_constants`: `const_heap(70)`: `returned` 64, `next_offset` 64; `--offset 64`: 6, null.
6. `test_f6_output_bound`: `worst_heap()`, `--offset 32 --limit 1000`: `returned` 1000, `next_offset` 1032, summary nodes/terminals/signals 1033/4016/4000, `len(stdout)` <= 14,000,000 (M§Cost).
7. `test_f7_refusals`, from `raw = built(s_bd(), s_fp())`, `diagram_graph` null, code 2: `hs.rebuild(raw, drop={("BDHb", 0)})`, same for `FPHb` and `VCTP`: `heap-block-missing`; `hs.with_heap(raw, b"\x00\x00\x00\x09", "BDHb")` and `"FPHb"`: `heap-length-prefix`, message starting `BDHb: ` / `FPHb: `; `hs.rebuild(raw, {("VCTP", 0): vctp_block(b"\x00\x00\x00\x01")})`: `type-list-malformed`; wrong hash: `original-hash`; a symlink: `path-not-regular-file`. The `FPHb` case with `--offset 100` still refuses.
8. `test_f8_usage`: the cases of `part_t4_usage` in `test_read_heap_wires_cli.py` with this command: code 1, `usage`, `diagram_graph` null, `limits` = `LIMITS`.
9. `test_f9_real_process`: as `part_t5_real_process` of that file.
10. `test_f10_docs`: `headings[-1] == "## Reading slice 24: diagram graph"`; the section contains the interface's usage line and `LIMITS` on one line.

### C11 suite counts

Current tree (run here): without `LABVIEW_ENVIRONMENT` `Ran 932`, `OK (skipped=81)`; with it `Ran 1003`, `OK`. The slice adds 2 [env] classes with 9 tests and 10 [fix] tests: without, `Ran 942`, `OK (skipped=83)`; with, `Ran 1022`, `OK`.

## Files

Closed list (M§Design facts, M§Files).

New: `src/lvagent/heapgraph.py`, `tests/test_read_diagram_graph_cases.py`, `tests/test_read_diagram_graph_cli.py`.

Changed:

- `src/lvagent/cli.py`: `:17` import `heapgraph`; after `:34` add `GRAPH_COMMANDS = ("read-diagram-graph",)` and end `READ_COMMANDS` (`:38`) with `+ GRAPH_COMMANDS`; the parser after the `read-type-list` block (`:553`), last, with `--heap` required `choices=heapgraph.HEAPS`, and `--expect-sha256`, `--offset`, `--limit` typed as for `read-heap-wires` (`:488`); a new-result branch at `:580`; a dispatch branch at `:628`.
- `src/lvagent/xmlread.py:52`: `new_result(..., diagram_graph=False)` adds the key `diagram_graph`, `None`, as `heap_wires` does.
- `docs/product/cli.md`: new last section `## Reading slice 24: diagram graph` (usage line, `LIMITS` on one line, keys, rules in short).
- `tests/heap_support.py`: see Tests.

Existing test edits (each file is `tests/test_…`; old → new on that line):

- `headings[-N]` → `headings[-(N+1)]`: `read_heap_refnum_cli.py:186` (N=1), `read_heap_wires_cli.py:463` (2), `read_heap_cluster_cli.py:356` (3), `read_heap_typedef_cli.py:281` (4), `read_heap_strings_cli.py:299` (5), `read_heap_constants_cli.py:448` (6), `read_heap_types_cli.py:297` (7).
- `read-type-list)` → `read-type-list, read-diagram-graph)`: `read_heap_refs_cli.py:131`, `read_link_entries_cli.py:110`, `read_refs_cases.py:351`, `read_heap_values_cli.py:140`, `read_type_list_cli.py:160`, `compare_heap_cli.py:145`.
- `read_heap_constants_cli.py`: after `:523` (`f += _count(REPO / "tests" / "test_read_heap_refnum_cli.py")`) add the two lines below; the assertions `:524-526` stay.

```python
        s += _count(REPO / "tests" / "test_read_diagram_graph_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_diagram_graph_cli.py")
```

No other test changes while the new parser is last (M§Files).

Carried edits (low findings of review #1454, separate from the slice; current lines):

- `tests/test_read_heap_refnum_cli.py:112`: `raw_block(b"\x05C\x00")` → `raw_block(b"\x02C\x00")`.
- same file `:87`: `(refnum(K8), bytes(5))])` → `(refnum(K8), bytes(5)), (refnum(K8), b"\xff" * 4)])`; `:88`: `(control(0, 5), None)])` → `(control(0, 5), None), (control(0xFFFFFFFF), None)])`.
- `tests/test_read_heap_types_cli.py:222`: `argv = hs.values_argv(FIXTURE, "BDHb", None, "--no-such-flag")` → `argv = hs.values_argv(FIXTURE, "XXXX")`.
- `tests/test_read_heap_typedef_cases.py:20`: `the forms of the 98 that are read` → `the forms of the 100 that are read (slice 23)`.

## Gaps

- Unverified, no LabVIEW (M§Design facts): slot = connector index, signal direction, frame and default values, label = callee name, `pair` = the other register side.
- The corpus has 0 unresolved signal refs and 0 unowned terminals (M§Join rules); only [fix] tests reach them.
- Choices beyond M§Join rules are marked (spec). The artifact `0321-spec-check.py` re-implements the rules; it does not run `heapgraph` or check the cost bound.
- No check that a signal's ends share a diagram and chain (M§Join rules: all 9,302 do).
- Tunnels are not a field: a structure terminal and an inner `sRN` terminal with the same `dco` join them; not every shared `dco` is a tunnel (M§Join rules).
