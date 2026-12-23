# 0331: difference trial on three version pairs

Development trial (issue #1539). **Not a benchmark result and not evidence of product quality.**
No LabVIEW was run: every statement about run-time behaviour is unverified.

## Inputs

A = member of `actor-framework/Builds/actor_framework_2024_for_2020-2.0.0.23.vip`, under `File Group 0/vi.lib/ActorFramework/`.
B = loose file under `actor-framework/Core/ActorFramework/`.

| pair | file | sha256 A | sha256 B |
|---|---|---|---|
| 1 | `Time-Delayed Send Message/Time-Delayed Send Message Core.vi` | `eb38045a6a0192b10192f3f3c71d8414ac9c4f5ddc21b1767a0e3eaa161b48e9` | `831edd0fd4c7e3f5e91cca79ffc7d639ecb6c6deda3f37c8894fb61b8a0f07b4` |
| 2 | `Time-Delayed Send Message/Time-Delayed Send Message.vi` | `f96addfe20cce471751e37122f7c53ae553c240f00e5bc74e2b5d2c84206c949` | `4f489c0ba144e203674e3f8f74646c5affd21339e8f1eb3815105805e410c791` |
| 3 | `tracing/Trace Generation/Generate Trace for New Time Delayed Message.vi` | `efcb79c89514b2d097eb65019ec8e9ae309338ec0c81f039c46d77498840d2dc` | `56452fdbe843fdc4a8177e82a1a9c098ebbea2e675a59d65d6843ac6fe54b12a` |

## Method

- Extracted the three members with Python `zipfile` to a new temporary directory as `a1.vi`-`a3.vi`; all six sha256 matched.
- Document read: `docs/product/reading-guide.md` only. Calls: its steps 1-5 on both sides, plus `read-type-list --limit 1000`.
- **Help used, a finding on the guide** (`cli.md` was not read):
  - `read-heap-values --help` ("can the 13 extra diagram heap entries of A1 be listed?"): without `--tag` it lists nine tags, including `OF__bounds`, and takes `--heap FPHb`.
  - `lvagent --help` ("is there a command for what the graph does not show?"): `read-rsrc-compare` and `compare-heap-tree` exist; the guide names neither.
  - `compare-heap-tree --help`, `read-rsrc-compare --help` (their arguments).
  - These four help outputs are not in the call log; about 6 KB of their text entered context. `read-heap-tree`, found in the same list, was also used (rows 2.17, 2.18).
- Matching: nodes by `uid`, terminals by (`uid`, `slot`, `dco`), wires by the terminal's `peers` `[uid, slot]`. `flat_index` was dropped and each index replaced by its `named_types`/`refnum_classes` rows before comparing. `compare-heap-tree` (pairs by tag, class, uid and subtree digest) cross-checks the whole heap.
- Locators: `cN` = call N in the log (`.session/artifacts/calls.jsonl`). In "no difference" rows the kind names the area compared.
- Uncertainty: node uids were equal on both sides in all pairs, so node and wire matching is firm (`compare-heap-tree` also keys on uid, so it is not fully independent). Heap value rows matched by enclosing chain, tag and occurrence; link rows by (block, ident, path). Type descriptors only by (label, size) as multisets, so rows 1.17, 2.20, 3.17 are `inferred`. A type is compared by its label and named type / refnum class, not by nested elements.

## Pair 1

**No change of logic was found** in `Time-Delayed Send Message Core.vi`. Description, connector pane, diagram (nodes, wires, constants, case values, positions) and front panel are the same, and both declare LabVIEW 20.0. B stores a shorter dependency and type list and different `clumpNum`/`firstNodeIdx` entries; what causes that is not established. The stored interface gives a caller no reason to change anything.

| # | Statement | A | B | mark | kind |
|---|---|---|---|---|---|
| 1.1 | Save version the same: `LVSR` 20.0.0f0, `vers` 20.0.1f7 (declarations only) | c0 off 68, 252 | c6 off 68, 252 | read | layout or save |
| 1.2 | VI description the same (490 characters) | c1 off 1352 | c7 off 404 | read | interface |
| 1.3 | Same 4 diagram comments | c1 uid 477, 178, 1787, 68 | c7 same uids | read | layout or save |
| 1.4 | Connector pane the same: 12 slots, inputs in slots 4, 6-11 with equal labels and types | c2 | c8 | read | interface |
| 1.5 | Front panel terminals: the same 7 `fPTerm` nodes | c3 | c9 | read | interface |
| 1.6 | Front panel heap identical (1342 entries, 0 differences) | c20 left | c20 right | read | layout or save |
| 1.7 | Called VIs the same: `iUse` Generate Trace for Stopped / New / Skipped, Get LV Class Name, Enqueue; `LIbd` link rows equal | c3 uid 2721, 913, 2395, 822, 1144; c4 | c9, c10 same | read | logic |
| 1.8 | Nodes the same: 50, equal uids and classes | c3 | c9 | read | logic |
| 1.9 | Primitive numbers the same: uid 1889=9102, 1038=1113, 1017=1058, 145=9105 | c5 | c11 | read | logic |
| 1.10 | What those 4 primitives do | c5 | c11 | not readable | unclear |
| 1.11 | Wires the same: 64 signals, 219 terminals, equal peers | c3 | c9 | read | logic |
| 1.12 | Structures the same: while loop 768; case 1263, 234, 825, 1279, 940 with equal ranges and frames; `commentNode` 2631, 778, 2441 | c3 | c9 | read | logic |
| 1.13 | Constants the same: 11 Booleans with equal values | c3 uid 1648, 837, 1568, 1619, 843, 318 | c9 same | read | logic |
| 1.14 | Type label and named type / refnum class of all 219 diagram terminals equal (nested elements not compared) | c3 | c9 | read | logic |
| 1.15 | No property, invoke or XNode names in either | c3 | c9 | read | logic |
| 1.16 | Positions and other listed heap values the same (429 rows: bounds, typeDesc, constants, text, ...) | c14 | c15 | read | layout or save |
| 1.17 | Type list: A 53 flat / 176 top, B 45 / 171; B lacks 3 TypeDef, 3 Refnum, 1 Function, 1 NumInt32 descriptors (by label and size), none used by a diagram terminal | c12 | c13 | inferred (multiset of c12/c13; c3/c9) | unclear |
| 1.18 | `LIvi` (1009 to 62 bytes): only A lists 2 `VIPI`, 3 `VICC`, 2 `VIVI` (Enqueue, Priority Enqueue), 1 `V2CC`; only `VILB` (the library) is in both | c4 `LIvi` entries 1-8 | c10 | read | unclear |
| 1.19 | Diagram heap: 0 changed entries; only A has 17 `OF__firstNodeIdx` and 3 `OF__clumpNum`, only B 7 `OF__clumpNum` (3876 to 3863 entries) | c19 rows, e.g. off 451, 474 | c19, e.g. off 1129 | read | unclear |
| 1.20 | 9 resource blocks differ (`BDHb LIvi LIbd VCTP DTHP LVSR BDPW CPC2 HIST`), 17 are equal | c18 | c18 | read | layout or save |
| 1.21 | What differs inside `LVSR`, `BDPW`, `CPC2`, `HIST` and `LIbd` (whose link rows are equal) | c18 | c18 | not readable | unclear |
| 1.22 | Behaviour when run, including whether the callees behave the same | - | - | not readable | logic |

## Pair 2

**No change of logic was found** in `Time-Delayed Send Message.vi`: same description, connector pane, nodes, wires, constants, case values, positions and front panel, both declaring LabVIEW 20.0. Unlike Pair 1, two stored diagram values differ, on the `Name` property node and the `Start Asynchronous Call` node; what they encode is not decoded. The stored interface gives a caller no reason to change anything.

| # | Statement | A | B | mark | kind |
|---|---|---|---|---|---|
| 2.1 | Save version the same: `LVSR` 20.0.0f0, `vers` 20.0.1f7 (declarations only) | c21 | c27 | read | layout or save |
| 2.2 | VI description the same ("Waits for the specified amount of time and then sends a message ...") | c22 off 1024 | c28 off 404 | read | interface |
| 2.3 | Same 5 diagram comments | c22 uid 646, 3285, 1302, 302, 308 | c28 same | read | layout or save |
| 2.4 | Connector pane the same: 12 slots; outputs in 0, 2; inputs in 6-11 (only `flat_index` numbers differ) | c23 | c29 | read | interface |
| 2.5 | Front panel terminals: the same 8 `fPTerm` nodes | c24 uid 59, 79, 104, 119, 134, 297, 498, 566 | c30 same | read | interface |
| 2.6 | Front panel heap identical (1999 entries, 0 differences) | c35 left | c35 right | read | layout or save |
| 2.7 | Called VIs the same: `iUse` Get Clone Name; static VI reference to Time-Delayed Send Message Core; `LIbd` link rows equal | c24 uid 625, 1523; c25 | c30; c31 | read | logic |
| 2.8 | Nodes the same: 39, equal uids and classes | c24 | c30 | read | logic |
| 2.9 | Primitive numbers the same: uid 1294=1113, 1249=1064, 1193=8010, 1112=9102, 372=9101 | c26 | c32 | read | logic |
| 2.10 | What those 5 primitives do | c26 | c32 | not readable | unclear |
| 2.11 | Wires the same: 56 signals, 164 terminals, equal peers | c24 | c30 | read | logic |
| 2.12 | Structures the same: case 880, 1024, 1108; for loop 965; `commentNode` 2094; equal ranges and frames | c24 | c30 | read | logic |
| 2.13 | Constants the same: int32 192 and 2, a control refnum, an enum (uint16 3, "Stop all ...") | c24 uid 1179, 945, 7 | c30 same | read | logic |
| 2.14 | Type label and named type / refnum class of all 164 diagram terminals equal (nested elements not compared) | c24 | c30 | read | logic |
| 2.15 | Property and call names the same: property node 1221 (`VI`, `Name`), `Start Asynchronous Call` 1039 | c24 | c30 | read | logic |
| 2.16 | Positions and other listed heap values the same (370 rows) | c36 | c37 | read | layout or save |
| 2.17 | `OF__oMId` in property node 1221 is 4 in A, 3 in B | c34 row 6, off 6999; c40 | c34 off 7003 | read | unclear |
| 2.18 | `OF__oMId` in call-by-reference node 1039 is 6 in A, 4 in B | c34 row 8, off 10021; c41 | c34 off 10022 | read | unclear |
| 2.19 | What `OF__oMId` selects, so whether 2.17-2.18 can change behaviour | c34 | c34 | not readable | unclear |
| 2.20 | Type list: A 49 flat / 151 top, B 47 / 149; B lacks 2 TypeDef descriptors (by label and size), none used by a diagram terminal | c42 | c43 | inferred (multiset of c42/c43; c24/c30) | unclear |
| 2.21 | `LIvi`: only A lists 2 `VIPI`, 2 `VICC`, 1 `BSVR` (the Core VI), 1 `V2CC`; only `VILB` is in both | c25 `LIvi` 1-6 | c31 | read | unclear |
| 2.22 | Diagram heap, rest: only A has 9 `OF__firstNodeIdx` and 1 `OF__clumpNum`, only B 3 `OF__clumpNum` (3185 to 3178 entries) | c34 | c34 | read | unclear |
| 2.23 | 9 resource blocks differ (same types as 1.20), 21 are equal | c33 | c33 | read | layout or save |
| 2.24 | What differs inside `LVSR`, `BDPW`, `CPC2`, `HIST`, `LIbd` | c33 | c33 | not readable | unclear |
| 2.25 | Behaviour when run | - | - | not readable | logic |

## Pair 3

**No change of logic was found** in `Generate Trace for New Time Delayed Message.vi`: the diagram and front panel heaps are identical entry for entry (the `BDHb` and `FPHb` blocks are byte-equal). Only other stored blocks differ (dependency list, type list, save records). The stored interface gives a caller no reason to change anything. This VI is the callee at uid 913 of Pair 1.

| # | Statement | A | B | mark | kind |
|---|---|---|---|---|---|
| 3.1 | Save version the same: `LVSR` 20.0.0f0, `vers` 20.0.1f7 (declarations only) | c44 | c50 | read | layout or save |
| 3.2 | VI description the same ("Generates a DETT User Generated Trace for a time-delayed message being created.") | c45 off 1120 | c51 off 404 | read | interface |
| 3.3 | Same 2 diagram comments | c45 uid 861, 241 | c51 same | read | layout or save |
| 3.4 | Connector pane the same: 12 slots, inputs in 9, 10, 11 | c46 | c52 | read | interface |
| 3.5 | Front panel terminals: the same 3 `fPTerm` nodes | c47 uid 349, 751, 1203 | c53 same | read | interface |
| 3.6 | Front panel heap identical (854 entries; block byte-equal) | c58, c56 | c58, c56 | read | layout or save |
| 3.7 | Diagram heap identical (1901 entries; block byte-equal) | c57, c56 | c57, c56 | read | logic |
| 3.8 | Called VIs the same: Generate Trace, TDM Registry, Get Clone Name, Actor Registry | c47 uid 324, 458, 1375, 198; c48 | c53; c54 | read | logic |
| 3.9 | Nodes the same: 22, incl. 5 `gRef`, 1 `nMux`, 1 `concat`, 1 `printf` | c47 | c53 | read | logic |
| 3.10 | Primitive number the same: uid 121=1535 | c49 | c55 | read | logic |
| 3.11 | What that primitive does | c49 | c55 | not readable | unclear |
| 3.12 | Wires the same: 23 signals, 96 terminals | c47 | c53 | read | logic |
| 3.13 | Structure the same: case 296, one selector string `...Actor.lvclass:Actor`, equal ranges and frames | c47 | c53 | read | logic |
| 3.14 | Constants the same: 2 strings (`\.vi:` and a space), 2 enums (values 2 and 0) | c47 uid 352, 7 | c53 same | read | logic |
| 3.15 | Type label and named type / refnum class of all 96 diagram terminals equal (nested elements not compared) | c47 | c53 | read | logic |
| 3.16 | No property, invoke or XNode names in either | c47 | c53 | read | logic |
| 3.17 | Type list: A 76 flat / 120 top, B 75 / 112; B lacks 1 TypeDef descriptor (by label and size), none used by a diagram terminal | c63 | c64 | inferred (multiset of c63/c64; c47/c53) | unclear |
| 3.18 | `LIvi`: only A lists 3 `VICC`, 5 `VIVI`; only `VILB` is in both | c48 `LIvi` 1-8 | c54 | read | unclear |
| 3.19 | 8 resource blocks differ (`LIvi LIbd VCTP DTHP LVSR BDPW CPC2 HIST`), 20 are equal | c56 | c56 | read | layout or save |
| 3.20 | What differs inside `LVSR`, `BDPW`, `CPC2`, `HIST`, `LIbd` | c56 | c56 | not readable | unclear |
| 3.21 | Behaviour when run | - | - | not readable | logic |

### Row counts

| pair | rows | read: logic / interface / layout or save / unclear | inferred: unclear | not readable: logic / unclear |
|---|---|---|---|---|
| 1 | 22 | 8 / 3 / 5 / 2 | 1 | 1 / 2 |
| 2 | 25 | 8 / 3 / 5 / 4 | 1 | 1 / 3 |
| 3 | 21 | 9 / 3 / 4 / 1 | 1 | 1 / 2 |

## Calls and bytes

65 logged product calls, all exit 0, 5,568,955 stdout bytes. Callees apart: 0 calls (no callee was opened; no call site changed).

| command (calls per pair) | pair 1 bytes | pair 2 bytes | pair 3 bytes |
|---|---|---|---|
| `read-rsrc-inventory` (2) | 40,051 | 34,379 | 30,648 |
| `read-diagram-graph`, texts and full (4) | 500,136 | 386,733 | 227,725 |
| `read-connector-pane` (2) | 15,273 | 15,942 | 9,543 |
| `read-link-entries` (2) | 32,090 | 28,178 | 25,868 |
| `read-heap-values`, `primResID` and all tags of both heaps (6) | 1,412,527 | 1,376,452 | 914,309 |
| `read-type-list --limit 1000` (2) | 55,402 | 53,984 | 79,225 |
| `read-rsrc-compare` (1) | 19,772 | 22,078 | 20,909 |
| `compare-heap-tree`, both heaps (2) | 26,266 | 20,941 | 12,562 |
| `read-heap-tree` (0, 2, 0) | 0 | 207,962 | 0 |
| **total (21, 23, 21 calls)** | **2,101,517** | **2,146,649** | **1,320,789** |

Put into context: about 60 KB of printed selections and help text (an estimate, not measured), plus the 6 KB guide. Not logged: 4 help calls and the sha256 computations in my scripts.

## Not readable

Statements a programmer would need and I could not make:

- What the 4, 5 and 1 primitives do (1.10, 2.10, 3.11).
- Why B's dependency and type lists are shorter, and whether that matters (1.17, 1.18, 2.20, 2.21, 3.17, 3.18). Compiled code kept in the file or apart is one possible cause; nothing read here shows it.
- What differs inside `LVSR`, `BDPW`, `CPC2`, `HIST`, `LIbd` (1.21, 2.24, 3.20). Equal save versions do not show equal save settings.
- What `OF__clumpNum`, `OF__firstNodeIdx`, `OF__oMId` mean (1.19, 2.17-2.19, 2.22). The names come from pylabview and are not verified.
- Behaviour when run (1.22, 2.25, 3.21). Callees other than pairs 1 and 3 were not compared.
- What a `commentNode` structure is (1.12, 2.12): the guide does not say. It did not block the comparison.

Where the output or the guide misled or cost bytes:

- The guide describes one VI. It names no compare command. `read-rsrc-compare` plus `compare-heap-tree` on both heaps take 3 calls (33-46 KB per pair) and show at once that the front panel is unchanged and which diagram entries changed. Types still needed the graph, because type indexes move.
- I found them only after the guide's calls and about 1.4 MB of all-tag heap dumps (pair 1); the all-tag `read-heap-values` calls (3.6 MB over three pairs) added nothing that `compare-heap-tree` does not show.
- `compare-heap-tree` rows give a tag path but no owning uid. Naming two nodes (2.17, 2.18) cost 2 `read-heap-tree` calls, 208 KB.
- `flat_index` differs between A and B for equal types, and the guide's `show.py` prints it: comparing needs a join to `named_types` that the guide does not describe.
- `positional_entries_differing` (3207 in pair 1, against 27 differing rows) and `read-rsrc-compare`'s `differing_bytes` (15,861) look like large changes and are not.
- Noise: over the guide's six calls, 645 / 539 / 337 JSON values differed (pairs 1 / 2 / 3), of which 210 / 162 / 133 were not path, size, offset, index or hash fields. These are inflated by row-by-row list comparison. The content found in them is 8 / 6 / 8 `LIvi` rows (and their strings); no node, wire or constant.

## Ranked gaps

| rank | gap | statements blocked | rows | what is missing |
|---|---|---|---|---|
| 1 | Cause and meaning of shorter dependency and type lists | 6 | 1.17, 1.18, 2.20, 2.21, 3.17, 3.18 | outside source |
| 2 | Meaning of `clumpNum`, `firstNodeIdx`, `oMId` | 5 | 1.19, 2.17, 2.18, 2.19, 2.22 | decoding (and an outside source to verify) |
| 3 | Contents of `LVSR`, `BDPW`, `CPC2`, `HIST`, `LIbd` | 3 | 1.21, 2.24, 3.20 | decoding |
| 4 | Primitive functions | 3 | 1.10, 2.10, 3.11 | decoding |
| 5 | Run-time behaviour | 3 | 1.22, 2.25, 3.21 | outside source (native LabVIEW) |
| 6 | A route for differences: compare commands, type-index join, owning uid of a differing entry | 0 (cost only) | 1.14, 2.14, 2.17, 2.18, 3.15 needed own scripts or extra calls | guide text and a join |
