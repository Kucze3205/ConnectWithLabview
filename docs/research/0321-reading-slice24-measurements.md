# 0321: reader slice 24 measurements (`read-diagram-graph`)

## Join rules

From `1455-0321-graph-proto.py`, checked here.

- **Node**: a classed element of a diagram's `zPlaneList`/`nodeList`, or of a `sequenceList`, that owns a
  `termList`/`sequenceList` or is an `SL__label`; plus every `SL__fPTerm`. Only `attachment`/`cosm` decorations and
  uid-only references get no row. Row order = `termList` open order.
- **Diagram, chain**: `diagram` = enclosing `SL__diag` uid. `chain` = `<structure uid>.<k>` per enclosing frame,
  outermost first, `/`-joined (`""` at top), `k` = position in `diagramList`; flat sequence: position in
  `sequenceList`. A `sequenceFrame` row has the flat sequence's chain; `frame_of` = that component. Structure rows:
  `frames` (diag uids), `frame_count`, `shown_frame` (`OF__dIdx`), `default_frame` (`OF__SelectDefaultCase` on
  `select`, `OF__defaultDiag` on `commentNode`; `-1` = none; never both).
- **Label**: node's `OF__label`/`textRec`/`text`; a label node's own `textRec`. `selector_text` from
  `selLabel`/`selString`. Non-ASCII gives `null` plus `_hex`; 256-byte cut with `_truncated`. On the corpus these
  follow the `termList`; the prototype **drops** one that precedes it. The spec must attach them in either order.
- **Terminal**: `SL__term` in the node's `termList`; `slot` = position (= wires `term_index`); `dco` = `OF__dco` uid
  (inline or reference), whose object gives `dco_class`, `i` (only `nmxDCO`), `pair` (`OF__rsrDCO`/`OF__mate`).
  Type = its `typeDesc` through `attach_types`.
- **`fPTerm`**: one terminal, `slot` null. Type and label (first `partsList` label) from the DCO of that uid in
  `FPHb`; none of the 1,655 uids is also a `BDHb` object.
- **Constant**: a terminal of an `sRN` node whose inline DCO (`bDConstDCO`) has `OF__ConstValue` (1,175 sources,
  2 unwired). `const` = `{value, reason[, typedef]}` as `read-heap-values --types`.
- **Signals**: `signal` = wires ordinal; a signal's first `termList` uid is `source` (fitted rule of
  `read-heap-wires`). Source `peers` = sinks, sink `peers` = the source; peer = `[node uid, slot]`. Unwired:
  `signal`, `role` null, `peers` `[]`. All 9,302 signals have both ends in one diagram and chain.
- **Tunnels**: the same `dco` on the structure's terminal and on an `sRN` terminal in its frames (chain
  `outer chain/outer uid.k`; for `sequenceFrame` `seqTun`/`flatSeqTun`, `frame chain/frame_of`, 61 of 61); types
  never differ. Not every shared `dco` is a tunnel: `nMux`/`mux`/`eventDataNode` share one within a node,
  `decompose*` nodes with a `decomposeRecomposeStructure`.
- **Pairs**: `lSR` carries `pair` = its `rSR` dco (240 terminals, none missing); `flatSeqTun` ↔ `flatSeqTun` (36),
  `leftFeedback`/`initFeedback` → `rightFeedback` (2 each).
- **Untested (0 in corpus)**: a signal uid with no terminal gives peer `[null, null]` (`unresolved_refs`); a terminal
  owned by no node gets no row (`unowned_terminals`). Duplicate terminal uid: first wins, as wires; the spec adds
  `duplicate_term_uids`.

On both worked VIs the signal ends match the #1447 CLI join for all 60 signals (one end had no type there).

## Coverage

`1455-0321-cover.py`, re-run here; counts equal `1455-0321-cover.json` (time differs). 415
`actor-framework/` `.vi/.ctl/.vim` files, parsed in 2.3 s. Per file: `.session/artifacts/0321-cover-files.tsv`.

Joined: 7,224 nodes (43 classes); 30,798 terminals, all owned and typed; 9,302 signals, no uid in two; all 19,478
`read-heap-wires` terminal refs with the same node uid and `term_index`; 1,655 of 1,655 `fPTerm` names; 1,177 of
1,177 constants equal to `read-heap-values`. Not joined or cut: 11,320 terminals are on no signal (unwired; kept);
54 constants have no value (11 `element-unread`, 43 `type-not-scalar`); 93 of 3,168 labels cut at 256 bytes (all
ASCII).

No node has over 64 terminals (max 25), no signal over 16 sinks (max 8). Maxima per file: 154 nodes, 927 terminals,
51 constants; 7 frames or ranges per node; chain depth 7 (47 characters). The comparison shares
`heapwires`/`heapvalues` with the prototype: it checks the join, not the decoding.

## Choice

**Slice: the graph without frame case ranges** (slice 22's spec was 23.9 KB for less; ranges are the largest per-row
output at the caps). Next slice: `ranges`/`range_count` on case rows, raw `[start, end, startRangeType,
endRangeType, diagramIdx]` from `OF__SelectRangeArray32` (318 rows); until then frame values show only in
`selector_text`. If the spec still exceeds 25 KB, the `FPHb` pass (`fPTerm` label, type) leaves next.

- Row: `node, index, offset, uid, class_name, diagram, chain, chain_truncated, frame_of, frame_count, frames,
  shown_frame, default_frame, label, selector_text` (texts with `_hex`, `_truncated`), `terminal_count,
  terminals_truncated, terminals`. Fixed keys, `null` when absent.
- Terminal: `slot, uid, dco, dco_class, type, flat_index, const, i, pair, signal, role, peer_count, peers`.
- `summary`: `nodes, terminals, signals, unowned_terminals, unresolved_refs, duplicate_term_uids`.
- Caps: 64 terminals per node, 16 peers, 256 text bytes, 64 frames, 32 chain components (the prototype drops the
  outermost silently; add the flag). Page: `--limit` 1..1000 (default 200), ending early before a row that would
  pass 4,000 terminals or 64 constants (at least one row).
- New: a `const` whose compact JSON exceeds 8,192 bytes becomes `{value: null, reason: "reading-too-long"}`
  (corpus maximum 5,197).
- Left out: primitive and callee names, `primResID`, geometry, bounds, flags, enum item names, ranges.

## Cost

Prototype; `.session/artifacts/0321-cap-{page,noranges,big,load}.txt` (scratch generator, not kept).

| case | heap / entries | time | peak RSS | stdout (`indent=2`) |
|---|---|---|---|---|
| entry cap: 399,800 terminals on one node | 13.8 MB / 1,999,010 | walk 2.7 s; collect+JSON 5.0 s | 43 → 197 MB | 0.29 MB |
| worst page, chosen slice | 2.5 MB / 253,354 | 0.8 s | not measured | 9.34 MB |
| worst page with 64 ranges per row | 5.7 MB / 703,354 | 1.9 s | not measured | 17.71 MB |

Worst page: `--limit 1000`, structure rows with every per-row cap full, no constants. The entry-cap run has no
`FPHb` walk or VCTP parse (a cap-size `FPHb` adds about one walk; not measured).

Constants add to that page: one cluster reading can print 805,084 bytes (`docs/product/cli.md`, slice 19), so 64 are
about 52 MB uncapped, ≤ 3.5 MB with the 8,192-byte cap (estimate). Spec test bound: stdout ≤ 14,000,000 bytes.

| VI | today (0320 trial) | graph | without ranges |
|---|---|---|---|
| `Actor Core.vi` | 2,953,231 B, 11 calls | 74,811 B | 73,947 B |
| `Add dev dist if present.vi` | 1,205,284 B, 9 calls | 22,567 B | 22,279 B |

Graph sizes exclude the result envelope.

## Test values

Under `actor-framework/`; `.session/artifacts/0321-values.txt`. Terminals: `slot,uid,dco,dco_class,type,signal,role,
peers`. Summary = nodes/terminals/signals; `unowned_terminals`, `unresolved_refs` are 0.

**T1** `Tooling/support/Add dev dist if present.vi`,
`7ea716a2adc5fd3cf117a51b7adce93411f0cd9fad07e664af454b4980edaf20`: 13/43/13.
- Row `node` 3: `select` uid 572, diagram 3, chain `""`, `frames` [588,594], `shown_frame` 1, `selector_text`
  `" True "`. Terminals: (0,604,600,caseSel,Boolean,7,sink,[[752,0]]), (1,889,879,selTun,Path,6,sink,[[323,0]]),
  (2,917,907,selTun,Array,5,sink,[[72,null]]), (3,948,938,selTun,Array,4,source,[[239,null]]).
- `iUse` 502 label `Check if File or Folder Exists.vi`; `fPTerm` 72 `paths in`, 239 `paths out`.
- Constant: `sRN` 7 (2,376,374,bDConstDCO,Path,11,source,[[323,1]]), form `path`, `PTH0` components `""`,`""`,`dist`.
- Wires 29/29, constants 1/1.

**T2** `Core/ActorFramework/Actor/Actor Core.vi`,
`135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`: 33/154/47.
- `select` 354 chain `""`, frames [592,586], selector `" No Error "`; `commentNode` 1120 chain `354.0`, frames
  [1154,1163], `shown_frame` 1; `whileLoop` 43 chain `354.0`; `select` 265 chain `354.0/43.0`, frames [565,552];
  `select` 1187 chain `354.0/43.0/265.0`, frames [1195,1201], selector `" Error "`.
- Wires 97/97, constants 4/4.

**T3** (flat sequence) `Core/ActorFramework/LastAck/Send Last Ack.vi`,
`3f9b7c47ba366ab122e848b783a2f3848054096598c11a0e51097e9713ca8d22`: 12/24/7.
- `flatSequence` 188 `frames` [205]; `sequenceFrame` 200 chain `""`, `frame_of` `188.0`; its terminal (slot 0, uid 322,
  dco 316, `seqTun`, Cluster) has the inner side on `sRN` 209, chain `188.0`, slot 0.
- Constant: `sRN` 7 (1,357,355,bDConstDCO,Refnum,6,source,[[361,1]]), form `class-refnum`. Wires 14/14, constants 1/1.

**T4** (shift registers) `Core/ActorFramework/Message Priority Queue/Release Priority Queue.vi`,
`906630c8a35afc06b5cbc45aa802102589c49f92e0cd5297f75e8f8a3648af36`: 17/54/22.
- `forLoop` 853 `frames` [861]: (3,189,179,lSR,Array,16,sink,[[7,3]]) `pair` 172,
  (5,620,610,lSR,Cluster,9,sink,[[154,5]]) `pair` 603; inner `sRN` 877 slot 4 uid 188 dco 179 `source`, slot 6 uid
  619 dco 610 `source`.
- Constant: (3,388,386,bDConstDCO,Array,16,source,[[853,3]]), `value` null, `reason` `type-not-scalar`.
- Wires 44/44, constants 1/1.

**All four**: each `read-heap-wires` terminal uid appears once, same node uid, `slot == term_index`; each
`read-heap-values --types --tag OF__ConstValue` reading equals the `const.value` on the enclosing DCO uid.

## Design facts

Reuse (`src/lvagent/`):
- `rsrcread.parse(raw)` `:40`, `save_versions(raw, blocks)` `:122`, `Refusal` `:34`.
- `heapread.walk(h, cap=None)` `heapread.py:101` → `(index, start, end, depth, scope, tag, tag_form, name,
  size_spec, pairs, body)`; `select_block(raw, blocks, heap)` `:249`; `decompress(payload, heap)` `:224` → `(h, declared)`.
- `heapvalues.attach_types(raw, blocks, rows)` `heapvalues.py:532`; rows `{kind:"typeid", state:"decoded",
  value:{typeid}}` or `{kind:"const", state:"decoded", _td, _body}` (body ≤ `CLUSTER_KEEP` `:90`, else `None`);
  sets `row["type"]` (`type_label, flat_index, reading, reading_reason, typedef`).
- `heapnames.class_name(carrier_tag, value)` `heapnames.py:1327`.
- Entry and check order: copy `heapwires.read_heap_wires` `heapwires.py:294`.
- Test oracles: `heapwires.collect(h, offset, limit)` `:105`; `heapvalues.values(...)` `heapvalues.py:601`.

Refusals in force (no new reason): `path-not-regular-file`, `file-too-large`, `unsupported-family`,
`original-hash`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`,
`heap-length-prefix`, `heap-truncated`, `heap-reserved-scope`, `heap-unbalanced`, `heap-entry-limit`,
`type-list-malformed`. Recommended: always read `BDHb`, `FPHb`, `VCTP`/`DTHP`, so a refusal does not depend on the
page (the prototype reads `FPHb` only for a page with `fPTerm`, and does not convert its `heapread.Stop`).

## Files
- New: `src/lvagent/heapgraph.py`, `tests/test_read_diagram_graph_cases.py` [env],
  `tests/test_read_diagram_graph_cli.py` [fix].
- `src/lvagent/cli.py`: import `:17`, tuples `:31-38`, parser **after `read-type-list`** (`:553` block, last),
  new-result `:580`, dispatch `:628`. `src/lvagent/xmlread.py`: `new_result` `:52`.
- `docs/product/cli.md`: new last section `## Reading slice 24: diagram graph`. `tests/heap_support.py`.
- `headings[-N]` moves one down: `test_read_heap_refnum_cli.py:186`, `..wires_cli.py:463`, `..cluster_cli.py:356`,
  `..typedef_cli.py:281`, `..strings_cli.py:299`, `..constants_cli.py:448`, `..types_cli.py:297`
  (all `tests/test_read_heap_*`).
- Unknown-command message ends `read-type-list)`: `test_read_heap_refs_cli.py:131`,
  `test_read_link_entries_cli.py:110`, `test_read_refs_cases.py:351`, `test_read_heap_values_cli.py:140`,
  `test_read_type_list_cli.py:160`, `test_compare_heap_cli.py:145`.
- C11: `test_read_heap_constants_cli.py`, add `_count` lines for the two new test files after `:523`
  (totals asserted `:524-526`).
- Unaffected: message substrings ending `read-heap-values` (parser is last); docs tests that read to end of file
  (`assertIn` only); `benchmark/writing/vi-edit-draft-0321.md` (names `read-heap-wires` only).

Unverified (no LabVIEW): slot = connector index, signal direction, frame and default values, label = callee name,
`pair` = the other register side.
