# 0336: which files does a change of one typedef affect (blind development trial)

Development trial. **Not a benchmark result and not evidence of product quality.**

R = `$LABVIEW_ENVIRONMENT/actor-framework/`

- Typedef 1 `Providers/MessageMakerProvider/AFPP Shared/Validation Mode.ctl` sha256 `d61b3696f00ce33278a17eda007321f2c7612e0d5f77379d047184c525e56b0c`
- Typedef 2 `Core/ActorFramework/tracing/Support/TDM Registration Mode.ctl` sha256 `34c1de076e29afc199a90e2c427e7c3c34a00ae3206a356d7bab18470de8b068`
- Typedef 3 `Core/ActorFramework/tracing/Support/This Actor.ctl` sha256 `c4fbf8c20837a5e5d3be6bf889de85b08aecbaf06886e9c679653de7838b6d82`

## Method

Only the two guides were read as documents. `--help` was not used. No LabVIEW was run. The three hashes above were checked with the guide's hash line.

1. `find-typedef-users R --typedef 'NAME'` per typedef (one page each).
2. `read-diagram-graph --heap BDHb --limit 1000` per affected VI; own script joined each `uses[]` uid and slot to the node, its wired peers, constants and `case_values`.
3. Cross-check over all 405 loose VIs under R (hidden folders skipped): the same graph command (enum item names, `Details` clusters, bundle labels) and `read-link-entries` (links to the `.ctl` files, callers of the VIs exposing a typedef on their pane).
4. For typedef 3: `read-class-private-data`, `read-class-member-panes`, `read-connector-pane`.

Own scripts only listed files, ran and logged commands, and selected or joined stdout. One exception to report: I once printed the tail bytes of the `preview_hex` values of `read-type-list` on `This Actor.ctl`, which is decoding by hand; no statement here rests on it. One probe, `read-diagram-graph --heap FPHb` on a `.ctl`, exited 1 (`usage`). One unneeded extra sweep (`Protected Actor Handle.ctl`) was run and is logged.

## Typedef 1

`Validation Mode.ctl` is a U16 enum typedef owned by `AFPP Shared.lvlib`, with items 0 `An Actor Library` and 1 `A Target Tag` (`named_types`). Its member access scope is not shown. It chooses which check the provider VIs run: constants in menu and command VIs pass it down to two case selectors **with no default frame**. Concrete change: append a third item `An Actor Interface`; the two case structures (rows 13, 14) each need a third frame, while the stored constants 0 and 1 would keep their meaning (`inferred`, unverified). After the change check those two structures and, if items are ever inserted or reordered, all ten constants (rows 1-10).

AMM = `Providers/ActorMessageMaker/`, MMP = `Providers/MessageMakerProvider/`, MR = `Providers/MessageRescripter/`. "Direct": the file stores the typedef itself. Locators: `uses[]` of `find-typedef-users` (kind, uid, slot); node details `read-diagram-graph --heap BDHb`.

| # | File | Direct / through | Where it is used | Locator | Change needs | Mark |
|---|---|---|---|---|---|---|
| 1 | AMM `Item_OnPopupMenu.vi` | direct | constant =0 into `Is Actor.vi` call | constant uid 143 s4; terminal 331 s9 | save; edit if reordered | read |
| 2 | AMM `Provider_OnPopupMenu.vi` | direct | constant =0 into `Is Actor.vi` call (frame 1228.0) | 1246 s7; 466 s9 | same | read |
| 3 | AMM `Support/Create Abstract Message for Actor.vi` | direct | constant =1 into `Is Actor.vi` call | 7 s4; 395 s9 | same | read |
| 4 | AMM `Support/Create Message Classes for Actor.vi` | direct | constant =1 into `Is Actor.vi` call | 7 s3; 710 s9 | same | read |
| 5 | MMP `Item_OnCommand.vi` | direct | constant =1 into `Is Actor Public Method.vi` call (160.2) | 265 s4; 1640 s9 | same | read |
| 6 | MMP `Item_OnPopupMenu.vi` | direct | constant =0 into the same subVI | 143 s3; 138 s9 | same | read |
| 7 | MMP `Provider_OnPopupMenu.vi` | direct | constant =0 into the same subVI (1228.0) | 1246 s7; 1125 s9 | same | read |
| 8 | MMP `Support/Validate Item and Invoke Message Creator.vi` | direct | constant =1 into the same subVI | 7 s0; 121 s9 | same | read |
| 9 | MR `Item_OnCommand.vi` | direct | constant =1 into `Is Message.vi` call (160.1/631.0) | 2180 s4; 867 s9 | same | read |
| 10 | MR `Item_OnPopupMenu.vi` | direct | constant =0 into `Is Message.vi` call | 143 s3; 336 s9 | same | read |
| 11 | AMM `Support/Is Actor.vi` | direct | pane slot 9; passed on to `Is Actor Class or Interface.vi` | `pane` slot 9; terminal 1363 -> 94 s6 | save | read |
| 12 | MMP `Support/Is Actor Public Method.vi` | direct | pane slot 9; through a tunnel of case 7188, frame 1, to `Is Actor Class or Interface.vi` | 460 -> 7188 s6 -> 7735 -> 798 s6 | save | read |
| 13 | MMP `_Message Maker/_support/Is Actor Class or Interface.vi` | direct | pane slot 6; **case selector** 43: values 0, 1; default -1 | 549 -> 43 s0 (`case_values`) | **edit** (new frame) | read |
| 14 | MR `Support/Is Message.vi` | direct | pane slot 9; **case selector** 2312: values 0, 1; default -1 | 554 -> 2312 s0 | **edit** (new frame) | read |
| 15 | MMP `AFPP Shared/AFPP Shared.lvlib` | direct | library member | `member` `/Library/Item[9]/@URL` | none | read |

**Tie to this file.** Every use carries `AFPP Shared.lvlib:Validation Mode.ctl`; the sweep has `names_total` 1 and `definitions_total` 1. In the 14 VIs, `read-link-entries` paths (`TDCC`/`VICC`), resolved by my script, all reach this `.ctl`. The library row is tied by the name only (the member's URL value is not printed). Undecided files: none (`undecided` empty; the sweep skipped 7 hidden folders).

**No-link dependencies.** Searched: (a) `named_types` of all 405 loose VI block diagrams for either item name: only this typedef, in the 14 VIs above, so no plain enum copy; (b) wires from every constant and panel terminal: the value reaches only subVI calls, one case tunnel and the two selectors, never a number conversion or comparison; (c) callers of the four pane VIs from link entries of all 405 VIs: all are rows above. An item count typed as an unrelated number elsewhere cannot be found this way. Panel-only enums in `.ctl` files were not searched.

**Count.** 15 rows: 15 `read`, 0 `inferred`, 0 `not readable`. Files: 14 `.vi`, 1 `.lvlib`. The "change needs" column is inferred.

## Typedef 2

`TDM Registration Mode.ctl` is a U16 enum typedef owned by `Actor Framework.lvlib` (member scope not shown), with items 0 `Register TDM`, 1 `Get ID`, 2 `Get Notifier`, 3 `Deregister TDM`. It is the "Action" input of `TDM Registry.vi`, where a case selector inside a while loop has four frames and **no default**. Concrete change: append a fifth item `Deregister All`; that case structure needs a new frame, and the four callers' constants (values 2, 2, 0, 3) keep their meaning (`inferred`, unverified). After the change check the case structure; if items are reordered, check all four constants. No caller passes `Get ID`.

T = `Core/ActorFramework/tracing/`, G = `T/Trace Generation/`. All rows direct.

| # | File | Where it is used | Locator | Change needs | Mark |
|---|---|---|---|---|---|
| 1 | `T/Generate Custom Trace.vi` | constant =2 into `TDM Registry.vi` call (frame 409.1/994.0/296.2) | constant uid 379 s5; terminal 607 s11 | save; edit if reordered | read |
| 2 | `T/Support/TDM Registry.vi` | pane slot 11; panel terminal 1238 -> while-loop tunnel 1161 -> tunnel 1173 -> **case selector** 1187, values 0-3, default -1; unwired `sRN` selector terminals 1199, 1040, 2345, 109 in its frames | `pane` slot 11; `case_values` of 1187 | **edit** (new frame) | read |
| 3 | `G/Generate Trace for Message.vi` | constant =2 into the call (296.1) | 342 s5; 103 s11 | save; edit if reordered | read |
| 4 | `G/Generate Trace for New Time Delayed Message.vi` | constant =0 into the call | 7 s4; 458 s11 | same | read |
| 5 | `G/Generate Trace for Stopped Time-Delayed Message.vi` | constant =3 into the call | 7 s1; 111 s11 | same | read |
| 6 | `Core/ActorFramework/Actor Framework.lvlib` | library member | `member` `/Library/Item[3]/Item[1]/Item[6]/@URL` | none | read |

**Tie to this file.** Uses carry `Actor Framework.lvlib:TDM Registration Mode.ctl` (`names_total` 1, `definitions_total` 1). The link entries of the five VIs resolve to this `.ctl`; the library row is tied by name only. Undecided files: none.

**No-link dependencies.** `named_types` of all 405 VI diagrams: no plain enum with any of the four item names. One sibling typedef, `Actor Framework.lvlib:Registration Mode.ctl` (other items, one shared name `Get ID`), is a different file and not affected. The value reaches only the four subVI calls, two tunnels and one selector: no number conversion or comparison. Link entries show exactly the four callers above for `TDM Registry.vi`. Unrelated numeric item counts and panel-only enums in `.ctl` files cannot be found this way.

**Count.** 6 rows: 6 `read`, 0 `inferred`, 0 `not readable`. Files: 5 `.vi`, 1 `.lvlib`.

## Typedef 3

`This Actor.ctl` is a cluster typedef owned by `Actor Framework.lvlib` (member scope not shown), with five fields: `Enqueuer` (`Message Enqueuer.lvclass` refnum), `ID`, `Alias`, `Actor Core Name` (strings) and `Details` (a cluster of `Caller ID`, `Qualified Name`). Names come from bundle/unbundle terminal labels and types from the stored constants; field order is not stated. `Actor Registry.vi` builds it and `Create.vi` copies it into a `Protected Actor Handle`. Concrete change: add a string field `Launch Time`; the two bundle nodes in `Actor Registry.vi` need a wire if it is to be filled, and the handle needs a matching field and unbundle output if it should carry it (`inferred`, unverified). After the change check those, and the unlinked copies listed below.

F = `Core/ActorFramework/`, I = `F/Inspection API/`, S = `F/tracing/Support/`, G = `F/tracing/Trace Generation/`. "Direct" here: the file links the `.ctl` or is its library; "through X": the file stores the type because it calls X. In rows 1, 3, 5 and 8-12 both outputs named are **unwired** (`All Actors` s0, `This Actor` s1), except as stated.

| # | File | Direct / through | Where it is used | Locator (uid, slot) | Change needs | Mark |
|---|---|---|---|---|---|---|
| 1 | `F/Actor/Actor Core.vi` | through `Actor Registry.vi` | call terminals (354.0/1120.1) | 1693 s0 (`holds`), s1 | save | read |
| 2 | `I/Get Actor Handles.vi` | through `Actor Registry.vi` and `Create.vi` | `All Actors` -> for loop -> each element into `Create.vi` input; `This Actor` output unwired | 57 s0 -> 155 s1; 192 s2 -> 228 s10 | save | read |
| 3 | `I/Get Registry Update Event.vi` | through `Actor Registry.vi` | call terminals | 62 s0, s1 | save | read |
| 4 | `I/Protected Actor Handle/Create.vi` | direct | pane slot 10 (control); unbundle of all six leaf names, bundled into handle class data | `pane` slot 10; 475 -> 614 s1-s6 -> 649 | save; edit if the handle should carry the field | read |
| 5 | `F/tracing/Generate Custom Trace.vi` | through `Actor Registry.vi` | call terminals (409.1/994.0/296.1) | 157 s0, s1 | save | read |
| 6 | `S/Actor Registry.vi` | direct | pane slots 0 (array of it) and 1; **constants** as base of two bundle nodes; outputs to panel | constants 1826 s2, 7 s9; bundles 1876, 1382; 1799 s6, 3633 | **edit** to fill the new field; constants: save | read |
| 7 | `I/Protected Actor Handle/Protected Actor Handle.lvclass` | through `Create.vi` | stored copy of `Create.vi` pane (may be old) | `member-pane` `/LVClass/Item[2]/Property[1]/text()` | save | read |
| 8 | `G/Generate Trace for Dropped Message.vi` | through `Actor Registry.vi` | call terminals | 178 s0, s1 | save | read |
| 9 | `G/Generate Trace for Message.vi` | through `Actor Registry.vi` | two calls | 388, 273 s0, s1 | save | read |
| 10 | `G/Generate Trace for New Time Delayed Message.vi` | through `Actor Registry.vi` | call terminals (296.1) | 198 s0, s1 | save | read |
| 11 | `G/Generate Trace for Received Message.vi` | through `Actor Registry.vi` | call terminals | 157 s0, s1 | save | read |
| 12 | `G/Generate Trace for Stopped Actor.vi` | through `Actor Registry.vi` | call terminals | 273 s0, s1 | save | read |
| 13 | `G/Generate Trace for New Actor.vi` | through `Actor Registry.vi` | three calls; call 68 `This Actor` -> **unbundle `ID`** | 322, 68; 68 s1 -> 152 s0, s1 | save (name-based access) | read |
| 14 | `F/Actor Framework.lvlib` | direct | library member | `member` `/Library/Item[3]/Item[1]/Item[8]/@URL` | none | read |

**Tie to this file.** Uses carry `Actor Framework.lvlib:This Actor.ctl` (`names_total` 1, `definitions_total` 1). Only `Create.vi` and `Actor Registry.vi` have link entries to the `.ctl`, and both resolve to it. The other rows hold the qualified name without a link; all 10 callers of `Actor Registry.vi` and the one caller of this `Create.vi` found by link entries are rows above. `Core/AFDebug/` has its own `Create.vi`, called by its own `Get Actor Handles.vi`; neither stores this typedef. The library row is tied by name only. Undecided files: none.

**No-link dependencies** (searched: bundle/unbundle labels and `Cluster` terminals labelled `...Details` in all 405 VI diagrams, class private data of the handle):

- `Protected Actor Handle.lvclass` private data holds six plain fields with the leaf names (`read-class-private-data`: `Enqueuer`, `ID`, `Caller ID`, `Qualified Name`, `Actor Core Name`, `Alias`). Renaming or adding a field does not reach it through the typedef. Its members `Read Details.vi`, `Open Block Diagram.vi`, `Open Front Panel.vi` read these fields.
- The `Details` sub-cluster is plain, not a typedef. Plain clusters labelled `Details` / `Caller Details` / `Actor Details` are on diagrams of `Actor Registry.vi`, `TDM Registry.vi`, `Send Register Actor.vi`, `Time-Delayed Send Message Core.vi`, two `Read Details.vi` (`Inspection API` and `Core/AFDebug`), `Generate Trace for Stopped Time-Delayed Message.vi` and the `Actor Registry.vi` / `TDM Registry.vi` callers above. A field added **inside** `Details` would have to be repeated there (`inferred`). Which of these have the same two fields is **not readable**, except where a bundle node names them (`Generate Trace for New Time Delayed Message.vi` 1471: `Qualified Name`, `Caller ID`).
- No field count is used: no number conversion, comparison, case selector or cluster-to-array on the value in the wires listed above. Other plain clusters with the same fields but no bundle node cannot be found.

**Count.** 14 rows: 14 `read`, 0 `inferred`, 0 `not readable`. Files: 12 `.vi`, 1 `.lvclass`, 1 `.lvlib`.

## Calls and bytes

Raw log: `calls.jsonl` artifact (command, exit, stdout bytes, sha256, file; `@/` stands for R). Wall time is the sum over command runs, not session time.

| Part | Calls | Stdout bytes | Wall s |
|---|---|---|---|
| Typedef 1 (sweep, 14 graphs, type list, FPHb probe) | 17 | 2,123,332 | 2.2 |
| Shared cross-check (391 further graphs, 405 link entries) | 796 | 38,280,192 | 83.4 |
| Typedef 2 (sweep; its graphs were already cached) | 1 | 8,745 | 0.3 |
| Typedef 3 (two sweeps, class, pane and type reads) | 7 | 85,667 | 1.2 |
| Total | 821 | 40,497,936 | 87.1 |

Cost of one typedef alone (sweep plus one graph per affected VI): typedef 1 15 calls, 2,112,236 bytes, 2.0 s; typedef 2 6 calls, 721,438 bytes, 0.9 s; typedef 3 13 calls, 1,552,490 bytes, 1.7 s. The sweep itself is 9-17 KB and under 0.5 s.

Output put into the context by my scripts: about 60,000 bytes (counted before `cut`, so an upper bound), plus the two guides (8,099 bytes).

## Not readable

Statements a programmer needs that could not be made:

- What LabVIEW does to each place after the change (broken wire or case, constant value, bundle input). All "change needs" entries are `inferred` and unverified.
- The typedef's own definition: items, field names and order, from the `.ctl`. `read-type-list` gives the qualified name, the inner type code and a hex preview; `read-diagram-graph` refuses `FPHb`. Items and fields here come from the files that use the typedef, so whether each stored copy is current was not checked.
- Cluster field names: `named_types` has `count` 0 and no `names` for the cluster typedef, and stored constant elements have types only.
- Which plain `Details` clusters have the same fields (files listed under typedef 3).
- Member access scope, strictness and description of the three typedefs.
- Calls by path or VI reference; uses inside archives.

Where the output or a guide misled or cost calls:

- Impact guide section 2 reads one node per `at` offset. That gives peer uids without the peer's node, so I fetched whole graphs (2.1 MB for typedef 1) and wrote the join.
- Section 3 says to compare `named_types` and count constants, but names no way to do it over a tree: it took 796 calls and 38 MB.
- A constant use points at a holder node (`sRN`, empty label), and a panel terminal use has no `slot`; neither is said.
- `link` uses give a relative path with empty components and sometimes an unqualified name; only the reading guide explains such paths, and for another command.
- A `member` use prints an XPath, not the member's URL.
- The sweep lists files holding a type only through a subVI call like files that link it; `uses` does not name the callee.

## Ranked gaps

`T1-3` means typedef 1, row 3.

| Rank | Gap | Rows blocked | Missing |
|---|---|---|---|
| 1 | Whether a place needs an edit or only a save after the change | 32: T1-1..14, T2-1..5, T3-1..13 | outside source (LabVIEW behaviour) |
| 2 | Definition content of the `.ctl` (items, field order), so stored copies can be compared with it | 32: the same rows | decoding |
| 3 | From a sweep use to node, wired neighbour, constant value and case frames | 31 VI rows: T1-1..14, T2-1..5, T3-1..6, 8..13 | join |
| 4 | Through which call a file without a link gets the type | 11: T3-1..3, 5, 7..13 | join |
| 5 | Field names of plain and typedef clusters, to find unlinked copies | T3-6 and 6 files outside the table (`TDM Registry.vi`, `Send Register Actor.vi`, `Time-Delayed Send Message Core.vi`, two `Read Details.vi`, `Generate Trace for Stopped Time-Delayed Message.vi`) | decoding |
| 6 | Which file a library member entry points to | 3: T1-15, T2-6, T3-14 | join (URL not printed) |
