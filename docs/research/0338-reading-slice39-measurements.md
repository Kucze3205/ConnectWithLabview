# Reading slice 39: one diagram node with its wired neighbours

The contract of the slice. Corpus: `$LABVIEW_ENVIRONMENT/actor-framework/`, commit `371c631c16155d88f02be11a953e4964d7452fd8` (`@environment/readiness.json`); product code at `5586f035`. "Observed" means from stored bytes through the product parser and a prototype; no LabVIEW was run.

Abbreviations: AMM, MMP, MR = `Providers/{ActorMessageMaker,MessageMakerProvider,MessageRescripter}/`; IAPM = MMP `Support/Is Actor Public Method.vi`; class names drop `SL__`.

## Layout rule

The join needs only what `read-diagram-graph` already decodes.

| Field of a node row | Use in the join |
|---|---|
| `terminals[].role`, `peers` `[node uid, slot]` | a wire: a `source` lists its sinks, a `sink` its one source |
| `terminals[].dco` | a structure border: one `dco` on the structure node (outside) and on one `sRN` in each frame (inside) |
| `terminals[].pair` | joins two `dco`: `lSR` to `rSR`; also `flatSeqTun`, `leftFeedback`/`initFeedback` to `rightFeedback` |
| `terminals[].const` | the value, when an `sRN` terminal has `dco_class` `bDConstDCO` |
| `chain` (`uid.position/...`), `frames` | the enclosing structures, outermost first; position indexes `frames` |
| `case_values.ranges`, `strings`, `default_frame` | the values that select the position |

One case each (observed):

| Case | Entries |
|---|---|
| constant to SubVI | AMM `Item_OnPopupMenu.vi`: `sRN` 143 s4 `bDConstDCO` source, peers `[[331,9]]` (`iUse` `Is Actor.vi`) |
| into a case through a tunnel | IAPM: panel 460 to `select` 7188 s6 (`dco` 1106 `selTun`, sink); `sRN` 7735 s6 (`dco` 1106, source) to `iUse` 798 s6 |
| case selector | MMP `_Message Maker/_support/Is Actor Class or Interface.vi`: panel 549 to `select` 43 s0 `caseSel`; frames 77, 134; values 0, 1; default -1 |
| shift register | `Core/ActorFramework/Actor/Actor Core.vi`: `whileLoop` 43 s2 `lSR` (`dco` 54, `pair` 50), s1 `rSR` (50); inside `sRN` 77 s4 (54), s3 (50) |
| panel terminal | a `fPTerm` node, one terminal, `slot` null, label from the front panel heap |

Boundary `dco` classes (tally over all corpus VIs): `selTun`, `caseSel`, `lpTun`, `lpTunConditionDCO`, `lMax`, `lSR`, `rSR`, `seqTun`, `flatSeqTun`, `commentTun`, `decomposeRecomposeTunnel`, `eventDynDCO`, `eventTimeOut`, and by pair the three feedback classes. Every other class ends the trace, including `xTunnel` (XNode, not examined), in-place element nodes' `decompose*` classes, `lCnt` and `lTst`.

**Where the trace goes on and ends.**

1. The group of a terminal is all terminals with its boundary `dco`, merged with the paired `dco`.
2. Upstream: a `sink` goes to the source of its signal. On a boundary group, continue from each member whose role is `sink`. Downstream is the mirror: `source` to every sink, then from each member whose role is `source`.
3. The queried terminal uses its own wire in the direction of its role, and the group only in the other direction (both if unwired). Never step from one frame's `sRN` to another's with the same `dco`.
4. Any other terminal is an end: a function, SubVI, panel terminal, constant, `lCnt`, `lTst`. A function is not crossed.
5. `caseSel`, `eventTimeOut`, `lMax` consumed downstream: report the structure as an end (`selector`, `timeout`, `count`) and also continue inside where it is wired. A boundary terminal with nothing on the other side is an end `boundary`.
6. Several structures: each crossing appends one `via` entry, in the order crossed from the queried terminal. A visited set stops loops.
7. Several sinks: every sink is an end, depth first in signal order.

**Crossings that are not "the same value"**, visible in `via`: `lpTun` with `tunnel.type` 1 (auto-indexing: array outside, element inside; corpus: 207 of 408 loop tunnels, 6 more have type 2, unknown); an output `selTun` gives one value per frame; a shift register gives the initial value or a fed-back one (the ends say "may"). Locals, globals, property nodes and references are not wires and are not followed.

**Not decoded today** (no join step needs them): which function a `prim` is (the row has the class only); the event specifications of an `eventStruct` frame (its chain item has no values). Enum item names of selector values are in `types.named_types`, not in the node rows; this slice leaves them out. A constant's item name is already in `const.value.item`.

## Coverage

Prototype (artifact `node.py`) on every `constant` and `terminal` use that `find-typedef-users` reports in the 14 VIs of `Validation Mode.ctl` and the 5 of `TDM Registration Mode.ctl`: 51 uses, 51 answered, one call each. All 19 trial rows with a node are answered in one call:

| Row | `--uid`, `--slot` | Answer (values, slots and uids agree with the trial) |
|---|---|---|
| T1-1 | 143, 4 | 0 "An Actor Library" to `Is Actor.vi` 331 s9 |
| T1-2 | 1246, 7 | 0 to `Is Actor.vi` 466 s9; chain `forLoop` 1228.0 |
| T1-3, T1-4 | 7, 4 / 7, 3 | 1 "A Target Tag" to `Is Actor.vi` 395 s9 / 710 s9 |
| T1-5 | 265, 4 | 1 to `Is Actor Public Method.vi` 1640 s9; `select` 160.2, string "Create Concrete Message" |
| T1-6, T1-7 | 143, 3 / 1246, 7 | 0 to the same SubVI 138 s9 / 1125 s9 (`forLoop` 1228.0) |
| T1-8 | 7, 0 | 1 to 121 s9 |
| T1-9 | 2180, 4 | 1 to `Is Message.vi` 867 s9; chain 160.1/631.0 |
| T1-10 | 143, 3 | 0 to `Is Message.vi` 336 s9 |
| T1-11 | 1363 | to `Is Actor Class or Interface.vi` 94 s6 |
| T1-12 | 460 | via `selTun` of 7188 to 798 s6; frame 7188.0 leaves it unwired |
| T1-13, T1-14 | 549 / 554 | selector of 43 / 2312, values 0, 1, default -1 |
| T2-1 | 379, 5 | 2 "Get Notifier" to `TDM Registry.vi` 607 s11; chain 409.1/994.0/296.2 |
| T2-2 | 1238 | via `lpTun` of loop 1161 to the selector of 1187 (values 0-3, default -1) |
| T2-3, T2-4, T2-5 | 342, 5 / 7, 4 / 7, 1 | 2, 0, 3 to 103 s11 / 458 s11 / 111 s11 |

Not answered: T1-15 and T2-6 are library members with no node. The "pane slot N" of T1-11 to T1-14 and T2-2 is not a node fact; it stays with the sweep's `pane` use or `read-connector-pane`.

Extra or different facts, with the bytes:

- "frame 1228.0" (T1-2, T1-7) is a loop: node 1228 has class `forLoop`, one diagram, no case values.
- T2-1: 409 is a `commentNode` (diagram disable or conditional disable), `default_frame` absent (reads as 0), shown frame 1; the call is in frame 1. The trial did not say this. Which frame LabVIEW compiles is unverified.
- Enum item names come with the constants. T2-2's unwired inner selector terminals 1199, 1040, 2345, 109 each answer "from `Action` 1238, no sink".

## Choice

A new command, not flags. The result is another shape (one node with traced ends), paging is over terminals instead of nodes, and `read-diagram-graph` carries about 13 KB of envelope, `rule` and `types` text that this question does not need.

```
read-diagram-node FILE --expect-sha256 HEX (--uid U | --at N) [--slot S] [--offset K] [--limit N]
```

- `--uid` node uid; `--at` the node ordinal (`at` of a use, `--offset` of the graph command). Exactly one.
- `--slot` one terminal. Without it: every terminal that is wired, holds a constant, or has a wired group member, in slot order. An `sRN` use must pass its `slot`, or it gets all terminals of that holder.
- `--offset`, `--limit` page those terminal rows: default 16, 1 to 64.

Envelope keys as today (`status` ... `gap`, `limits` with a short text of its own), then `diagram_node`:

1. `block`, `save_versions`
2. `node`: `uid`, `at`, `class_name`, label keys (`label`, `label_hex`, `label_bytes`, `label_truncated`), name keys as in graph rows (`node_name`, `method_name`, `xnode_name` with their `_hex`, `_truncated`), `frame_of`, `chain`, `chain_truncated`, `case_values`, `default_frame`, `terminal_count`, `unwired`
3. `terminals_total`, `offset`, `limit`, `returned`, `next_offset`, `end_limit`, `depth_limit`
4. `rows`: `slot`, `uid`, `dco`, `dco_class`, `role`, `type`, label keys, `const`, `item_names`, `from_total`, `from_truncated`, `from_depth_cut`, `from`, `to_total`, `to_truncated`, `to_depth_cut`, `to`

A `chain` item (outermost first): `uid`, `class_name`, label keys, `frame`, `frame_count`; for a `select` with values also `default` (bool: `frame` equals `default_frame`, null as 0), `ranges` (`[start,end,start_type,end_type]` of this frame), `strings`, `selector_type`; for a `commentNode` also `default`.

An end: `uid`, `at`, `slot`, `class_name`, label keys, name keys, `chain` (string, as in graph rows), `dco`, `dco_class`, `type`, `terminal_label`, `const`, `stop` (`node`, `constant`, `selector`, `timeout`, `count`, `boundary`, `unresolved`), `via` (`[{dco, dco_class, structure_uid, tunnel}]`); an end on a structure with values also `case_values`, `default_frame`. A signal ref that no node owns is an end with `uid` null and `stop` `unresolved` (not prototyped).

Caps and where the result says it was cut:

- 16 ends per row and direction: `from_total`/`to_total` count all, `*_truncated` true. No end paging; the rest needs `read-diagram-graph`. Corpus maximum is 8 sinks on one signal.
- 64 crossings per path: `*_depth_cut`. 32 chain items, the innermost kept: `chain_truncated`.
- A page ends before a row that would pass 64 listed constants (the first row always goes): `next_offset`. Each `const` keeps the 8192-byte JSON cap; labels 128/256 bytes; 64 case ranges and strings.

Refusals, in the order of `read-diagram-graph`: `usage`, `path-not-regular-file` (exit 1), `file-too-large` (2), `unsupported-family` (3), `original-hash`, heap stop reasons (2); new, exit 2: `node-not-found` (no node row with this uid, or `--at` out of range; a terminal or diagram uid is not a node), `slot-not-found` (the node has no such slot; any `--slot` on a panel terminal). Success: `status` `read`, exit 0. Of duplicate node uids the first in node order is taken.

## Cost

Prototype, 51 coverage calls (stdout is the `node` and `rows` part with fewer keys than `## Choice`, and no envelope):

| | bytes | call |
|---|---|---|
| smallest | 808 | AMM `Support/Is Actor.vi` 94 s6 |
| median | 1,069 | `Generate Trace for New Time Delayed Message.vi` 458 s11 |
| largest | 1,509 | `Generate Custom Trace.vi` 607 s11 |

Run time 0.08 s median, 0.09 s maximum. Whole `BDHb` graphs of the same 19 VIs (CLI, all pages): 47,464 / 131,881 / 307,056 bytes (smallest, median, largest), 2,807,946 together. One node today (`--offset 13 --limit 1` on `Generate Custom Trace.vi`): 18,629 bytes, of which 7,713 outside `diagram_graph`, `rule` 2,052, `types` 1,850, `nodes` 5,779, and it names no neighbour. The real command adds its envelope to the sizes above; not measured.

## Test values

Expected from the prototype; wires, `dco` sharing and constant bytes checked by reading heap entries with the walker alone (artifact `raw.py`; `@` is the entry offset).

**C1** IAPM, sha256 `a1700c178a20546ecd96a07610c670b3a9a9486ebb348af963b719dd6ad9eaa4`, `--uid 7188 --slot 6` (`at` 8, chain empty).
`from`: 460 `fPTerm` "Validation", slot null, `via` []. `to`: 798 s6 "Is Actor Class or Interface.vi", chain `7188.1`, `via` `dco` 1106 of 7188.
Entries: signal [460,1117]; t1117@2913 (`select` 7188 s6) and t1112@8146 (`sRN` 7735 s6) both `dco` 1106; signal [1112,849]; t849@4635 is 798 s6; the third `dco` 1106 terminal 1108 (`sRN` 7729, frame 0) has no signal.

**C2** same file, `--uid 798 --slot 4` (a wire with two sinks, one leaving the case). Chain: 7188 frame 1, `ranges` [[1,1,0,0]].
`to`: `prim` 282 s1 (chain `7188.1`); `fPTerm` 425 "is actor interface?" via `dco` 327 of 7188.
Entries: signal [837,323,349]; t323@4240 is 282 s1; t349@8168 and t374@2984 share `dco` 327; signal [374,425].

**C3** `Core/ActorFramework/tracing/Support/TDM Registry.vi`, sha256 `228396eedc1596104ea429efe34a9d204a5efeeb19a9022f5771f5e077ce2880`, `--uid 1238`.
`to`: one end 1187 s0 `select`, `stop` `selector`, chain `1161.0`, `via` `dco` 1318 (`lpTun`, type null) of 1161, 4 ranges, default -1.
Entries: signal [1238,1323]; t1323@455 (1161 s0) and t1320@27182 (`sRN` 1173 s2) share `dco` 1318; signal [1320,1211]; t1211@9149 is 1187 s0 `caseSel`, whose `dco` 1207 is also on `sRN` 1199, 1040, 2345, 109, none wired.

**C4** `Core/ActorFramework/tracing/Generate Custom Trace.vi`, sha256 `72487c2aa72ba7e0cbfcde91648fed21c6ee43c815789634da69578c8f34073c`, `--uid 607 --slot 11`.
`from`: `sRN` 379 s5, constant 2 "Get Notifier". Chain: 409 `commentNode` frame 1 of 2 (`default` false); 994 `select` frame 0 of 2 (default, [[0,0,0,0]]); 296 `select` frame 2 of 3 ([[1,1,0,0]], "Time-Delayed Send Message Core").
Entries: signal [666,658]; t666@7299 (`sRN` 379 s5) `dco` 664 `bDConstDCO`, `ConstValue`@8105 bytes `0002`.

**C5** `Actor Core.vi`, sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`, `--uid 43 --slot 2` (left shift register, outer). `from`: only panel 403 "Actor in". `to`: `Stop.vi` 120 s11 and `Receive Message.vi` 85 s10. `--slot 1` (right, outer): `from` 403, `Receive Message.vi` 85 s2, `Handle Error.vi` 227 s3; `to` `Stop.vi` 120 s11.
Entries: t57@7372 (43 s2) `dco` 54 with `OF__rsrDCO`@7438 = 50; t49@7286 (43 s1) `dco` 50.

**Built diagrams.** `build(sinks)` with the builders of `tests/test_read_diagram_graph_cli.py`: constant in `sRN` 40, case 10, input tunnel `dco` 30, frame 20 with `sinks` `iUse` nodes, frame 23 unwired (artifact `synth.py`):

```python
dco = lambda cls, u: obj(cls, u, tag=48)          # class ids by heapnames.class_name
node = lambda cls, u, *t: obj(cls, u, lst(268, *t))
inner = obj(27, 20, lst(303, node(SRN, 21, term(22, dco(TUN, 30))),
        *[node(IUSE, 100+k, term(200+k, ref(300+k))) for k in range(sinks)]),
        lst(233, signal(81, 22, *[200+k for k in range(sinks)])))
empty = obj(27, 23, lst(303, node(SRN, 24, term(25, ref(30)))))
case = obj(SEL, 10, lst(268, term(11, ref(30))), lst(63, inner, empty))
h = top([case], [node(SRN, 40, const(41, 42))], [signal(80, 41, 11)])
raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), h)
```

- **Tunnel** `build(1)`: `--uid 40 --slot 0` gives `to` [(100 s0, chain `10.0`, `via` `dco` 30 of 10)]; `--uid 100 --slot 0` gives `from` [constant 40 s0, `value` null, `reason` `width-mismatch`, as the builder has no type]; `--uid 24 --slot 0` gives `from` [40 s0], `to` [] (no sibling step). Payload:

```
00000127001810f502fe001bfd0001014e101902fe002cfd000a012b101902fe0015fd000b144f01fd001e0819092b005e101902fe001bfd0014014e
101902fe001dfd0015012b101902fe0015fd0016104f02fe002dfd001e084f0819092b0819101902fe0031fd0064012b101902fe0015fd00c8144f01
fd012c0819092b0819094e0108101902fe0017fd0051012b142401fd0016142401fd00c8092b081909080819101902fe001bfd0017014e101902fe00
1dfd0018012b101902fe0015fd0019144f01fd001e0819092b0819094e0819085e0819094e00c3101902fe001dfd0028012b101902fe0015fd002910
4f02fe0013fd002a253a01266c01084f0819092b081908c30108101902fe0017fd0050012b142401fd0029142401fd000b092b0819090808f50818
```

- **Several sinks** `build(3)`: `--uid 40` `to_total` 3, ends 100, 101, 102.
- **Cut** `build(17)`: `to_total` 17, 16 ends, `to_truncated` true. Derived from the rule: the prototype reads graph rows, whose 16-peer cap gives 16.
- **Unknown uid** `--uid 999` on `build(1)`: `node-not-found`, exit 2.

## Design facts

**Build from `_collect`, not from `graph()` rows**: rows cut peers at 16 and terminals at 64 per node; a trace must use every signal and terminal.

In `src/lvagent/heapgraph.py`:

- `_collect` :116 (definitions, candidates, terminals, signals); `_is_node` :218, `_order` :223 and the sort at :471 define `at`.
- `graph` :455: the `owners` and `uses` maps (:481-503) are the wire index; move them into a shared function. Type, label and constant decoding :533-594 (`heapvalues.attach_types`, one call for the listed node, rows and ends together).
- `_dco` :342, `_tunnel` :332, `_type_id` :359, `_constant_leaf` :349, `_names` :289, `_item_names` :302, `_label_keys` :264, `_chain` :383 (ends), `_frames` :369, `_row` :397 (node labels, the `fPTerm` label path).
- `_case_values` :314 lists the first 64 ranges of the structure; for a chain item filter the frame's ranges from the whole array, then cap.
- `read_diagram_graph` :632: the file, family and hash checks to share.

Elsewhere: `cli.py` `GRAPH_COMMANDS` :37, parser :586, empty result :702, dispatch :774; `xmlread.py` `ERROR_REASONS` :25, `_finish` :149.

Constants in force: `TERMINAL_LIMIT` 64, `PEER_LIMIT` 16, `TEXT_LIMIT` 256, `LABEL_LIMIT` 128, `FRAME_LIMIT` 64, `CHAIN_LIMIT` 32, `PAGE_CONSTANT_LIMIT` 64, `CONST_JSON_LIMIT` 8192, `CASE_RANGE_LIMIT` 64, `CASE_STRING_LIMIT` 64; new: `END_LIMIT` 16, `DEPTH_LIMIT` 64, row limit 16/64.

Fixture builders: `tests/test_read_diagram_graph_cli.py` `obj` :49, `lst`, `ref`, `term` :69, `signal`, `top`, `const` :81; `tests/test_read_diagram_graph_modes.py` `case` :27, `select` :49; `tests/heap_support.py` `fixture` :66, `with_heap` :102, `leaf` :230, `node` :239, `forest` :246.

## Files

- `src/lvagent/heapnode.py` (new: index, trace, result); `heapgraph.py` (shared index and opener); `cli.py`.
- Tests (new): `tests/test_read_diagram_node_cli.py` (built diagrams, refusals), `tests/test_read_diagram_node_corpus.py` (C1 to C5).
- `docs/product/cli.md`: new section "Reading slice 39: one diagram node".
- `docs/product/impact-guide.md` section 2: the line "Node class and label, `dco_class`, constant values: `read-diagram-graph ... --offset AT --limit 1`" becomes `read-diagram-node FILE --expect-sha256 H --uid U --slot S` (no `--slot` for a panel terminal); the `constant`/`terminal` line stays.
- `docs/product/reading-guide.md` section 2: add one line naming the command for one node; the border line ("A wire crosses a structure border where a `dco` ...") stays for whole-graph reading.

Unverified (no LabVIEW): what runs in a disabled frame, loop outputs at zero iterations, auto-indexing meaning, and the effect of a new enum item on a selector without default.
