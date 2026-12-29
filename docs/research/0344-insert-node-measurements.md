# 0344: what must be written to insert one `Not` into a Boolean wire

Marks: **[M]** measured in this task, **[R]** read (source given), **[I]** inferred. No LabVIEW was run: nothing here is LabVIEW behaviour.

## Question

Which bytes must an offline tool write to insert one Boolean `Not` into an existing wire (task `WM1-diagram-not`), and which follow from a rule? Report only; no VI was written.

## Evidence

- Corpus: the 405 `.vi` files of `actor-framework` `371c631c16155d88f02be11a953e4964d7452fd8` (**[R]** `@environment/readiness.json`), repository `9d9f84c3`. **[M]**
- **No repository evidence names `Not`.** `primResID 1064 / primIndex 29` is listed as unnamed (**[R]** `0341-primitive-names.md:48`). It is `Not` **[I]**: among two-terminal functions it is the only stored pair with one Boolean input and one Boolean output. **[M]**
- **6 nodes** in 6 files, each with both terminals wired; 4 take a Boolean, 2 a cluster (probably an error cluster, not checked). All give a Boolean. **[M]**

| # | File under `actor-framework/` | node uid | input | sha256 (first 16) |
|---|---|---|---|---|
| 0 | `Core/ActorFramework/Actor/Launch Actor Core.vi` | 628 | cluster | `b86ebb66c9c47c17` |
| 1 | `Core/ActorFramework/Time-Delayed Send Message/Time-Delayed Send Message.vi` | 1249 | cluster | `4f489c0ba144e203` |
| 2 | `Providers/MessageMakerProvider/_Message Maker/_support/Add to Project.vi` | 2146 | Boolean | `63b36894897d2ae7` |
| 3 | `Tooling/Force Icon Editor to Unload.vi` | 2009 | Boolean | `f3a7616bff5f70ac` |
| 4 | `Tooling/Run all tests CLI.vi` | 4082 | Boolean | `f1b9e68f9d82c6dc` |
| 5 | `Tooling/support/Delete Icon Editor from LV Installation.vi` | 674 | Boolean | `884dc2f4cbcc1bb1` |

WM1 original (`Core/ActorFramework/Message Dequeuer/Equals Not A Refnum.vi`, sha256 `19b5dcd98b3b2e83…`): the wire to split is signal 221, `Equal?` output (terminal 182) to indicator terminal 83, stored straight (`02 08`). `MUID` 221, `DTHP` count 9 and shift 9, `VCTP` top count 17. It has `TM80`, `DFDS`, `BDPW`, `LIBN` and **no** `NUID`, `SUID`, `BNID`, `BFAL`, `VICD`. **[M]**

Listings and scripts are session artifacts: `node-fields.txt`, `refs-signals.txt`, `corpus-rules.txt`, `uid-blocks.txt`, `type-blocks.txt`, `wire-rules.txt`.

## Parts of one inserted node

Six of six agree unless stated **[M]**. Tag names are pylabview's labels. "class" is attribute -2, "uid" attribute -3, "count" attribute -5.

| Object / field (stored order) | Value | Kind |
|---|---|---|
| node: class | 47 | constant |
| node: uid | new | derived (Rules 1) |
| node: `OF__objFlags` | absent (468 of the corpus's 1023 function nodes have one) | constant for `Not` |
| `OF__termList` count 2 | output terminal first, then input | constant |
| output terminal: class, uid | 21, new | constant, derived |
| output terminal: `OF__objFlags` | absent | constant |
| its `OF__dco`: class, uid | 48, new | constant, derived |
| dco `OF__objFlags` | `01` | constant |
| dco `OF__typeDesc` | T (one byte in all six) | derived (Rules 4) |
| dco `OF__termBounds` | `0000000a00110015` | constant |
| dco `OF__primIndex` | `1d` | derived: node's |
| dco `OF__inplace` | `02` | constant |
| input terminal: class, uid | 21, new | constant, derived |
| input terminal `OF__objFlags` | `008000` | constant (wired sink) |
| its `OF__dco`: class, uid | 48, new | constant, derived |
| dco `OF__objFlags` | `010000` | constant |
| dco `OF__typeDesc` | T+1 | derived |
| dco `OF__termBounds` | `000000000011000a` | constant |
| dco `OF__primIndex`, `OF__parmIndex` | `1d`, `01` | constant |
| `OF__bounds` (top, left, bottom, right; int16) | 32 by 32 | size constant; position free (Rules 3) |
| `OF__shortCount` | `04`, `08`, `08`, `08`, `0a`, `0e` | **unknown** |
| `OF__clumpNum` | absent in 2; `020003`, `070003`, `080003`, `0d0003` | **unknown**; omission allowed **[I]** (570 of 1023 functions have none) |
| `OF__primResID`, `OF__primIndex` | `0428`, `1d` | constant |

Outside the node **[M]**:

| Object | Content | Kind |
|---|---|---|
| diagram `OF__nodeList` | one leaf element holding the node uid | derived |
| wire (two) | class 23, uid; `OF__objFlags` `10` or absent; `OF__termList` (uids, source first); `OF__state` `01` (12 of 12 wires); `OF__compressedWireTable`; `OF__lastSignalKind` | see Rules 3 |
| list counts | `nodeList`, `zPlaneList`, `signalList` count attributes | derived: length (4203 of 4203 lists) |

Nothing else in `BDHb` or `FPHb` refers to the node, its terminals or its dco uids (6 of 6). **[M]**

## Rules

**1. uids.** `MUID` equals the largest uid of `BDHb` and `FPHb`: 405 agree, 0 exceptions; uids are unique within `BDHb`: 405, 0 **[M]**. pylabview says the same of `MUID` (**[R]** `LVblock.py:1283-1288`). Rule **[I]**: the six new objects (node, 2 terminals, 2 dco, 1 wire) take `MUID+1 … MUID+6`, and `MUID` becomes `MUID+6`. The node uid is the lowest of its five in 6 of 6; terminal/dco order varies, so the order is free. WM1: 222-227.

**2. Place in the heap.** The node is defined as an element of the diagram's `OF__zPlaneList` and referenced once in its `OF__nodeList` (6, 0). Index within the lists: **unknown**. In diagrams with over two entries the largest uid (a proxy for the newest object) sits first / middle / last: `zPlaneList` 323 / 426 / 49, `nodeList` 75 / 263 / 318, `signalList` 356 / 466 / 123. **[M]** No list is consistently sorted by uid. Each new heap entry must be encoded as the reader reads it, and the heap length prefix, zlib stream and block offsets rewritten (**[R]** `0343-edit-library-members.md`).

**3. The split wire.**
- Terminal lists **[I]**: one wire becomes `[old source, new input]`, the other `[new output, old sink]`. Source-first is the reader's reading (**[R]** `docs/product/cli.md`, wire section); all 4872 `SUID` wire terminals are first-listed ones (0 exceptions) **[M]**. Which half keeps the old uid and list place: **unknown**. Old terminals do not change.
- `lastSignalKind`: a Boolean-source wire holds `0121` (493) or `4121` (244); every `0121` wire with a typed source is Boolean (493, 0). Copy the old wire's value to both **[I]**; WM1 holds `0121`. The meaning of `4121` is unknown.
- `OF__objFlags` `10`: all wires of a diagram agree in 985 diagrams, differ in 146. Copy the old wire's **[I]**; WM1 has none.
- Geometry: the table `02 08` stores no coordinates. A straight old wire can give two straight wires if the node sits on the line **[I]**; 7 of the 12 wires at the examples are `02 08`.
- Where "on the line" is: between two function terminals on a `02 08` wire, the `termBounds` rectangle centres have equal y in 95 of 153 wires (67 of 74 when the rectangles have equal height). So the centre is **not** the general attachment rule: **unknown**. One example has `Not`'s shape of WM1 (21-high source rectangle into the 17-high input): there the two node tops are equal. **[M]** For WM1 **[I]**: bounds `(83, 308, 115, 340)` (`Equal?` is `(83, 273, 115, 305)`, the indicator terminal starts at x 344).
- Bent or branched old wire: the table would have to be re-cut; forms `G` and `T` are not understood (**[R]** `0316-wire-decoding-study.md`, Layout). Out of the smallest edit.

**4. Type indices.**
- Each function dco has its own heap type index: used once, 4070 of 4070. Input = output + 1: 6, 0. **[M]**
- The heap types are the tail of the `VCTP` top list (`IndexShift + count - 1 == top count`): 405, 0. No heap index exceeds the `DTHP` count: 405, 0 (it equals it in 353). **[M]**
- Rule **[I]**: append two `VCTP` top entries, raise the `DTHP` count by 2, give the dcos `count+1` and `count+2`. No renumbering. WM1: 10 and 11; count 11; top count 19.
- Both entries point to one unlabelled Boolean descriptor that already exists: the two share a descriptor in 4 of 4 Boolean examples **[M]**. WM1 has one (flat 16, the `Equal?` output). Which to take if several exist: free **[I]**.
- `OF__typeDesc` bodies: one byte for these values; wider indices not measured.
- `TM80`/`DFDS`: none of 2552 function dco indices (in files with `TM80`) has a `TM80` entry, so no data space entry is needed. **[M]**

**5. Blocks outside `BDHb`.**

| Block | Refers to nodes, terminals, wires | Action for the insert |
|---|---|---|
| `MUID` | largest uid | update (405, 0) |
| `DTHP`, `VCTP` | type indices | update (Rules 4) |
| `BDPW` | hash over `BDHb` | recompute (**[R]** `0343-edit-library-members.md`, Rule) |
| `NUID` | u32 count, then node uids grouped by diagram | only if present (190 of 405; not WM1) |
| `BNID` | count, then pairs (first uid of a group, end index in `NUID`) | same |
| `SUID` | count, then pairs (wire source terminal uid, `NUID` index of its node), sorted by index | same |
| `BFAL` | holds some terminal uids; layout **unknown** | 22 files; not WM1 |
| `LIbd` | link offset lists hold heap uids, not byte offsets (82 of 82 values in a sample of 80 files and the 6 examples; WM1 has none) | unchanged **[I]** |
| `BDSE` | "Block Diagram Size Estimate" (**[R]** `LVblock.py:1391`) | **unknown**: no count matched (`BDSE` minus classed objects runs -228 to 2204, 405 files) |
| `TM80`, `DFDS`, `FPHb` | no entry for the new objects | unchanged **[I]** |

Support for the three uid tables **[M]**: `NUID` count 190, 0; diagram node uids found in `NUID` 2535, missing 75; a `BNID` group equals one `nodeList` 543, 1; `SUID` uids that are wire sources 4872, 0; `SUID` sorted 190, 0; for wired function outputs `SUID` index = `NUID` index of the node 635, 0; functions in `NUID` 567, missing 13. All 5 examples that have the tables list the node and its output. To insert: add the uid to its `NUID` group, shift later `BNID` ends and `SUID` indices, add the output's `SUID` pair **[I]**.

A 4-byte search of the other blocks (icons excluded, zlib inflated) for the six nodes' uids hit only `NUID`, `SUID`, `BFAL` **[M]**. It cannot exclude a count, checksum or other encoding in `LVSR`, `HIST`, `VITS`, `GCDI`.

## Unknown

| Open fact | Can the corpus still answer it? |
|---|---|
| `shortCount`, `clumpNum` of a new node; what LabVIEW does with a wrong one | Value rule perhaps (1023 functions; no rule tried beyond the 6). Acceptance: LabVIEW only |
| `BDSE` change | No count found; pair |
| Index in `zPlaneList`, `nodeList`, `signalList`; which wire keeps the uid | Pair |
| Wire attachment point of a terminal | Perhaps (fit per function); pair confirms WM1's position |
| Whether LabVIEW accepts the result, recompiles it, or asks to save (code is separated: no `VICD` in WM1) | LabVIEW only |
| Whether `NUID`/`SUID`/`BNID` must be kept in step | LabVIEW only; not needed for WM1 |
| `BFAL` layout; `lastSignalKind` `4121`; bent and branch tables | Perhaps; not needed for WM1 |
| `HIST`, `LVSR`, diagram `objFlags` and `firstNodeIdx` changes | Pair (WM1's diagram has no `firstNodeIdx`) |

## Owner pair

Not sent. The menu wording is unverified.

1. In LabVIEW 2026, make a new VI with "Separate compiled code from source file" on.
2. Wire two Boolean controls straight to two Boolean indicators, save it as `v0.vi` and close.
3. Open `v0.vi`, change nothing, Save As `control.vi` and close.
4. Open `v0.vi` again, insert `Not` on the upper wire, move nothing, Save As `not.vi`.
5. Send all three files and the LabVIEW version.

`control.vi` separates save noise from the insert. The second wire shows where new list entries go.

## Recommendation

INSERT-NODE: needs owner pair

The objects, uid, type-index and reference rules are settled enough to draft, and WM1 needs no uid table. `shortCount`, `BDSE`, list position and the wire attachment point have no rule, and only LabVIEW can say whether a file is accepted **[I]**. The smallest first edit is still `Not`: WM1's wire is straight with one source and one sink. A tool could copy an existing `Not` node's entries and change uids, type indices, bounds, `shortCount` and `clumpNum` **[I]**.
