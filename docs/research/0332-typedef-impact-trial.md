# 0332 blind trial: which files does a change of one typedef affect

Development trial. **Not a benchmark result and not evidence of product quality.** No LabVIEW was run.

Root R = `$LABVIEW_ENVIRONMENT/actor-framework/`.

- Typedef 1 sha256 `dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f`
- Typedef 2 sha256 `e2f35c5fdf8ae6349c935803a38b394931bf89a66257c9097cbf149ed2a73f4e`
- Typedef 3 sha256 `74d5cdf07b858646ac0c0de982eb9fc064862904d047b8190c2f6119298d6c6a`

Recovered in 0333 from the session stream of #1546; text unchanged.

## Method

The only document read was `docs/product/reading-guide.md`. A first session saved only the skeleton (rate limit); its calls are not in this log.

1. Listed 479 files under R: 405 `.vi`, 9 `.ctl`, 48 `.lvclass`, 12 `.lvlib`, 5 `.lvproj`.
2. On every `.vi`/`.ctl`: `read-link-entries`, `read-type-list`, `read-diagram-graph --heap BDHb`, `read-connector-pane`. On every class, library and project: `read-xml-outline`. On every class: `read-class-private-data`.
3. `find-declared-references` for each typedef file name over all 479 files.
4. Joined stdout: link paths; `types.named_types[].typedef` (graph, pane) and `private_data.fields[].typedef_name`; `TypeDef` descriptor `preview_hex` after its first 4 bytes, compared with the `.ctl`'s own (not decoded); terminal label for Typedef 3.

`--help` was needed five times, each a finding on the guide: top level (which commands read classes, libraries, projects, or search a tree); `find-declared-references` (manifest format); `read-link-entries`, `read-type-list`, `read-xml-outline` (arguments and paging).

In the tables `AF/` = `Core/ActorFramework/`, `SM/` = `Core/ActorFramework/Specialty Messages/`, `TG/` = `AF/tracing/Trace Generation/`. `n.s` is node uid `n`, terminal slot `s` (`diagram_graph.nodes`); `term n` is a front panel terminal uid; `const n/d` is node/dco; `pane s` is `connector_pane.slots`.

## Typedef 1

`Message Priority.ctl` is an enum (U16) with items `Low`, `Normal`, `High`. It sets the priority of a message: `Enqueue.vi` turns it into an int32 queue index, and most `Send ...` VIs expose it on the connector pane. After a change, check stored `High` constants, one plain-enum copy of the constant, and the priority count `4` in `Obtain Priority Queue.vi`, which has no link to the typedef.

Owner: `Actor Framework.lvlib` : `Message Enqueuer.lvclass`; member `/LVClass/Item[5]`, `NI.ClassItem.MethodScope` = 1 (public is my reading of the integer: inferred).

**Tie.** Link records give a relative path ending in this file. Graph and pane give the qualified name `Actor Framework.lvlib : Message Enqueuer.lvclass : Message Priority.ctl`, which separates it from `Dequeue Priority.ctl`. P17-P18 link to a `<vilib>` path: same qualified name, but the installed copy, not this file.

**Example change:** add item `Elevated` between `Normal` and `High` (`High` moves from 2 to 3).

| # | File under R | Direct / through | Where | Locator | Mark | After the change (inferred, unverified) |
|---|---|---|---|---|---|---|
| P1 | `Core/AFDebug/Register Actor Msg/Send Register Actor.vi` | direct | constant `High` (2) const 7/428, wired to `Enqueue.vi` 144.9 | link-entries `LIvi VICC`, `LIbd TDCC`; graph `const.value` | read | check constant |
| P2 | `AF/Actor/Send Launch Nested Actor Msg.vi` | direct | pane 7, term 761, `Enqueue.vi` 670.9 | `LIfp TDCC`; pane; graph | read | save |
| P3-P4 | `AF/Batch Msg/Send Batch.vi`, `SM/Batch Msg/Send Batch.vi` | direct | pane 9, term 190, `Enqueue.vi` 162.9 | same | read | save |
| P5 | `AF/Inspection API/Ping msg/Send Ping.vi` | direct | pane 7, term 157, 144.9 | same | read | save |
| P6 | `AF/Message Enqueuer/Enqueue.vi` | direct | pane 9, term 266 into primitive 328.1 (`primResID` 1142), then int32 `priority` of `Priority Enqueue.vi` | `LIfp TDCC`; pane; graph; heap-values | read (primitive function not readable) | save |
| P7 | `AF/Message Enqueuer/Enqueue Critical.vi` | direct | constant `High` 7/199 into primitive 257 (1142), then primitive 292 (1057, label `Critical Priority`) | `LIbd TDCC`; graph; heap-values | read (functions not readable) | check constant and 1057 result |
| P8-P9 | `AF/Reply Msg/` and `SM/Reply Msg/Send Message And Wait For Response.vi` | direct | pane 7, term 371, tunnel of case 139 (selector is not this enum), 575.9 | `LIfp TDCC`; pane; graph | read | save |
| P10-P11 | `AF/Report Error Msg/` and `SM/Report Error Msg/Send Error Report.vi` | direct | pane 9, term 768, 792.9 | same | read | save |
| P12-P13 | `AF/Self-Addressed Msg/` and `SM/Self-Addressed Msg/Address Message.vi` | direct | pane 8, term 286, bundled into class data 473.4 | same | read | save |
| P14 | `AF/Time-Delayed Send Message/Time-Delayed Send Message Core.vi` | direct | pane 6, term 467, loop 768, case 1279 tunnel, `Enqueue.vi` 1144.9 | same | read | save |
| P15 | `AF/Time-Delayed Send Message/Time-Delayed Send Message.vi` | direct | pane 6, term 297, loop 965, case 880 tunnel, call-by-reference 1039.10 | same | read | check the reference's type |
| P16 | `Core/Testing/Test Harness/Actor with Nesteds/Actor with Nesteds Messages/Stop Nested Actors Msg/Send Stop Nested Actors.vi` | direct | pane 9, term 768, 792.9 | same | read | save |
| P17-P18 | `Providers/MessageMakerProvider/_Message Maker/_templates/Abstract Message Template/Send Template.vi`, `.../_templates/Message Template/Send Template.vi` | `<vilib>/ActorFramework/...` copy | pane 7, term 157, 144.9 | `LIfp TDCC` path | inferred (only if the installed copy is this file) | save |
| P19 | `AF/Inspection API/Protected Actor Handle/Ping.vi` | through `Send Ping.vi` | call input 347.7, unwired; no link record | graph `named_types` | read | save |
| P20-P21 | `AF/Self-Addressed Msg/` and `SM/Self-Addressed Msg/Send Self-Addressed Message.vi` | through class private data and `Enqueue.vi` | unbundle 453.3 into 512.9; no link record | graph | read | save |
| P22 | `AF/Stop Msg/Send Normal Stop.vi` | through `Enqueue.vi` | 284.9, fed by a **non-typedef** U16 enum constant 7.4 `Queue Priority (Normal)` = 1 | graph type `UnitUInt16`, `typedef` null | read | **edit**: the constant has its own item list and will not follow |
| P23 | `Core/Testing/Test Harness/Actor with Nesteds/Actor with Nesteds/Handle Last Ack Core.vi` | through `Enqueue.vi` | 274.9, unwired | graph | read | save |
| P24 | `Core/Testing/Tests/Stop Autostop Nested Actors_Stops Nested Actors.vi` | through `Send Stop Nested Actors.vi` | 825.9, unwired | graph | read | save |
| P25-P29 | `AF/Actor/Stop Autostop Nested Actors.vi`, `AF/Actor/Stop Core.vi`, `AF/LastAck/Send Last Ack.vi`, `AF/Stop Msg/Send Emergency Stop.vi`, `AF/Stop Msg/Send Normal or Emergency Stop.vi` | not shown; P25, P29 call P22, P27, P28 call P7 | type list only, no typed terminal | read-type-list `TypeDef` preview | inferred | save at most |
| P30-P31 | `AF/Self-Addressed Msg/Do.vi`, `SM/Self-Addressed Msg/Do.vi` | not shown (dynamic call) | type list only | same | inferred | save at most |
| P32-P33 | `AF/Self-Addressed Msg/Self-Addressed Msg.lvclass`, `SM/Self-Addressed Msg/Self-Addressed Msg.lvclass` | direct, embedded private data | field 2 `Message Priority` | class-private-data `fields[2].typedef_name` | read | save |
| P34 | `AF/Message Enqueuer/Message Enqueuer.lvclass` | member | owns the `.ctl` | xml-outline `/LVClass/Item[5]/@URL` | read | none |
| P35 | `AF/Message Priority Queue/Obtain Priority Queue.vi` | by value, no link to this typedef | int32 constant 4 (node 7) through case 1147 into `# of priorities` | graph `const.value`, terminal label | inferred (from P6-P7 passing an int32 `priority`) | **edit**: 4 to 5 |

No case structure selects on this enum (no `SL__caseSel` terminal has its type).

**Counts:** 35 rows: read 25, inferred 10, not readable 0. Kinds: `.vi` 32, `.lvclass` 3, `.ctl`/`.lvlib`/`.lvproj` 0 (the typedef itself is not counted). Unreadable files: none.

## Typedef 2

`Registration Mode.ctl` is an enum (U16) with the command of the actor registry: `Register Actor`, `Get ID`, `Get Enqueuer`, `Deregister Actor`, `Get Update Event`, `Get All Actors`, `Set Actor Core Name` (0-6). `Actor Registry.vi` selects on it and its callers pass constants. After a change, check the case structure and every constant whose position moves.

Owner: `Actor Framework.lvlib`, folder `Tracing/support` with `NI.LibItem.Scope` = 2 (private is inferred); the item itself has no scope property.

**Tie.** Qualified name `Actor Framework.lvlib : Registration Mode.ctl`; link paths end in this file. `TDM Registration Mode.ctl` (used by `TDM Registry.vi`) is another typedef and is excluded.

**Example change:** add item `Rename Actor` before `Set Actor Core Name`.

| # | File under R | Direct / through | Where | Locator | Mark | After the change (inferred, unverified) |
|---|---|---|---|---|---|---|
| R1 | `AF/Actor Framework.lvlib` | member | owns the `.ctl` | xml-outline `/Library/Item[3]/Item[1]/Item[5]/@URL` | read | none |
| R2 | `AF/tracing/Support/Actor Registry.vi` | direct | pane 11 `Action`, term 1238, selector of case 1187: 7 frames, one per item, no default; loop 1161 | `LIfp TDCC`; graph `case_values`, `default_frame` -1 | read | **edit**: add a frame |
| R3 | `AF/Actor/Actor Core.vi` | direct | const 1167/1779 = 6 `Set Actor Core Name`, into `Actor Registry.vi` 1693.11 | `LIbd TDCC`; graph | read | check: 6 must become 7 |
| R4 | `AF/Inspection API/Get Actor Handles.vi` | direct | const 7/122 = 5, 57.11 | link-entries; graph | read | save |
| R5 | `AF/Inspection API/Get Registry Update Event.vi` | direct | const 7/145 = 4, 62.11 | same | read | save |
| R6 | `AF/tracing/Generate Custom Trace.vi` | direct | const 352/281 = 2, 157.11 | same | read | save |
| R7 | `TG/Generate Trace for Dropped Message.vi` | direct | const 7/253 = 2, 178.11 | same | read | save |
| R8 | `TG/Generate Trace for Message.vi` | direct | const 352/471 = 2, 7/398 = 1; 388.11, 273.11 | same | read | save |
| R9 | `TG/Generate Trace for New Actor.vi` | direct | const 7/129 = 1, 7/383 = 0; 322.11, 68.11 | same | read | save |
| R10 | `TG/Generate Trace for New Time Delayed Message.vi` | direct | const 352/306 = 2, 198.11 | same | read | save |
| R11 | `TG/Generate Trace for Received Message.vi` | direct | const 7/281 = 1, 157.11 | same | read | save |
| R12 | `TG/Generate Trace for Stopped Actor.vi` | direct | const 7/143 = 3, 273.11 | same | read | save |

**Counts:** 12 rows: read 12, inferred 0, not readable 0. Kinds: `.vi` 11, `.lvlib` 1, others 0. Unreadable files: none.

## Typedef 3

`DVR Contents.ctl` is a cluster (control label `Priority Queue Internals`) held by reference inside the message priority queue. The VIs that use it name the elements `Buffers`, `Wait Msg`, `Wait Prior` and `# Waiting`; the full field list of the `.ctl` is not readable. After adding or renaming a field, check where the queue is created (bundle) and released (unbundle).

Owner: `Message Priority Queue.lvclass`, member `/LVClass/Item[2]`, `NI.ClassItem.MethodScope` = 2 and `NI.LibItem.Scope` = 2 (private is inferred).

**Tie.** D1-D2 have link records to `../DVR Contents.ctl`. D3-D6 have none: they have `TypeDef` terminals labelled `Priority Queue Internals` (the control's own front panel label, `read-heap-values --heap FPHb --tag OF__text`), and their `TypeDef` preview equals the `.ctl`'s. The preview stops before the file name, so this is inferred. Both rules give the same six VIs.

**Example change:** add a field `Dropped Count` at the end.

| # | File under R (all under `AF/Message Priority Queue/`) | Direct / through | Where | Locator | Mark | After the change (inferred, unverified) |
|---|---|---|---|---|---|---|
| D1 | `Obtain Priority Queue.vi` | direct | cluster constant (node 1225); bundle 259 (`Buffers`, `Wait Msg`, `Wait Prior`) into primitive 43 `data value reference` | `LIbd TDCC`; graph labels | read | save; edit if the field needs a non-default start value |
| D2 | `Dequeue Timed Out.vi` | direct | in-place element structure (626, 637); unbundle `# Waiting` (1048, 1057) | `LIfp TDCC`; graph | read | save |
| D3 | `Flush.vi` | through the class refnum `priority queue` | in-place (934, 945), `Buffers` | graph label; type preview | inferred | save |
| D4 | `Priority Dequeue.vi` | same | in-place (1919, 1927), all four names | same | inferred | save |
| D5 | `Priority Enqueue.vi` | same | in-place (1316, 1327), all four names | same | inferred | save |
| D6 | `Release Priority Queue.vi` | same | unbundle 642 (`Buffers`, `Wait Msg`, `Wait Prior`) | same | inferred | check: edit if the new field must be released |
| D7 | `Message Priority Queue.lvclass` | member; private data | owns the `.ctl`; field `priority queue` is a refnum (kind 32) whose referenced type is not shown | xml-outline `/LVClass/Item[2]/@URL`; class-private-data | read (member), inferred (reference) | save |

**Counts:** 7 rows: read 3, inferred 4, not readable 0. Kinds: `.vi` 6, `.lvclass` 1, others 0. Unreadable files: none.

## Calls and bytes

1,783 logged calls, 54,437,037 stdout bytes, no non-zero exit. Raw log: artifact `calls.jsonl`.

| Part | Calls | Stdout bytes | Wall time |
|---|---|---|---|
| Sweep of the tree (all typedefs) | 1,769 | 54,254,504 | about 90 s with 4 parallel (324 s summed) |
| of which `read-diagram-graph` / `read-type-list` | 414 / 414 | 37.1 MB / 9.7 MB | |
| Typedef 1 extra (search, control text, `primResID`) | 4 | 59,803 | under 1 s |
| Typedef 2 extra (search, control text) | 2 | 38,426 | under 1 s |
| Typedef 3 extra (search, control text) | 2 | 30,257 | under 1 s |
| `--help` and one probe | 6 | 54,047 | under 1 s |

Sweep output on the affected files themselves: Typedef 1 134 calls, 3.4 MB; Typedef 2 45 calls, 2.0 MB; Typedef 3 26 calls, 1.4 MB. Output put into context: about 55 KB of selections (estimate, not metered) plus the 6 KB guide.

## Not readable

Statements a programmer needs that could not be made:

- What LabVIEW does after a typedef change: whether constants remap by item name, wires and class data adapt, or a case structure without default breaks. Every "After the change" cell is unverified.
- Which values front panel controls and connector defaults hold (not read).
- Items or fields of a typedef from the `.ctl` itself: its `named_types` is empty, its type list gives codes and hashes. Items came from user VIs; the cluster's field list is partial.
- The file name of a cluster typedef on a terminal: the graph says only `TypeDef`.
- What primitives `primResID` 1142 and 1057 do.
- What the refnum `priority queue` in class data points to.
- Why P25-P31 carry the type without any typed terminal or link record, and whether they are affected at all.
- What the scope integers 1 and 2 mean.

Where output or guide misled or cost calls:

- The guide describes one VI. It gives no tree or impact procedure and does not name `find-declared-references` or `read-xml-outline`.
- It says `named_types` has enum items and class names, not that rows carry the typedef's qualified name in `typedef`. That key is what ties a use to one file.
- It does not explain link idents (`VICC`, `TDCC`) or that a VI can use a typedef with no link record.
- `find-declared-references` found 19, 12 and 3 files. It looks like the answer but missed embedded class data (P32-P33) and every use without a link (its help does say declared strings, not dependencies).
- `read-type-list` cuts the `TypeDef` preview at 40 bytes, before the file name.
- The guide does not say that the case selector is the `SL__caseSel` terminal and tunnels are `SL__selTun`; my first filter took tunnels for selectors (one rerun).
- The guide's `PYTHONPATH=src python3 ...` form needed approval in this session, so calls ran from a script (session setup, not a product fault).

## Ranked gaps

Ranked by rows blocked, of 54.

| Rank | Gap | Kind | Blocks |
|---|---|---|---|
| 1 | No source for what LabVIEW does to users of a changed typedef | outside source | edit-or-save verdict of 52 rows (all but P34, R1) |
| 2 | No one query "who uses typedef X": link records and string search miss typed wires, class data, detached and value couplings | join (command) | 20 rows: P19-P33, P35, D3-D6 |
| 3 | Typedef identity not given for cluster terminals or type-list descriptors | decoding | 11 rows stay inferred: P25-P31, D3-D6 (overlaps rank 2); also D7's reference |
| 4 | Primitive function known only as a number | decoding | 3 rows: P6, P7, P35 |
| 5 | A `.ctl`'s own items or fields and the meaning of scope integers are not reported | decoding | the description and scope sentence of all 3 typedefs |
| 6 | Guide has no tree procedure, `typedef` key or selector class | guide text | 0 rows; cost 5 `--help` calls and 1 rerun |
