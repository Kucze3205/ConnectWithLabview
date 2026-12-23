# 0329 — Second blind development trial: two unseen VIs with the reading guide only

A development trial. It is **not a benchmark result and not evidence of product quality**.
No LabVIEW ran; no LabVIEW behaviour is claimed (all of it is unverified).

- VI 1: `Core/ActorFramework/Actor/Stop Autostop Nested Actors.vi`, sha256 `5e9bcc94c2523e2cfb8263a43f7f2e7f31a622fe74ab97fc3935478b4658a803`
- VI 2: `Providers/MessageMakerProvider/_Message Maker/_support/Check if Message Exists.vi`, sha256 `dab376bc4dc45cdeb970ae32753577880e2e1dc4bc25c470b2f24f7a09e7ed18`

Both under `$LABVIEW_ENVIRONMENT/actor-framework`.

## Method

- Only document: `docs/product/reading-guide.md`, read once, whole. `--help`, `cli.md`, other docs, `src/`, `tests/`, `benchmark/`, `journal/` and history were not read. I had seen nothing about either VI beyond the issue's paths and hashes.
- Commands are the guide's form, run through a wrapper that only runs them and logs them. Both hashes matched the issue. Graph selection is the guide's `show.py`, unchanged.
- Own scripts otherwise selected and joined saved stdout. One exception to note: the guide does not say how to turn a link path into a file, so a script listed the corpus directory by file name (no file content read).
- Callees: connector pane only (`Send Normal Stop.vi`, `Calculate Message Class Path.vi`, `Get Sibling Classes of Actor.vi`). No callee diagram was opened.
- The guide was enough to run every command. It was not enough for the path rule above, for node class names, and for unwired terminals (see `## Not readable`).
- Unverified: all LabVIEW behaviour, including execution order, default values of unwired tunnels and Merge Errors precedence.

## VI 1

This VI takes an actor object and goes through the array "Nested Actors" from its private data, one enqueuer per loop iteration. For each one it calls `Send Normal Stop.vi`. It discards the error that the call returns; a block-diagram comment says such an error only means that the nested actor stopped itself in parallel. The actor passes through unchanged, and "error out" is wired straight from "error in", so the sends do not change it. That the call asks the nested actor to stop is read from the callee's name and the comment, not from the callee's diagram.

Locators: `g` = `read-diagram-graph --heap BDHb` (node uid / terminal slot / dco), `cp` = `read-connector-pane`, `inv` = `read-rsrc-inventory`, `le` = `read-link-entries`. Marks: R `read`, I `inferred`, N `not readable`.

| # | Statement | Locator | Mark |
|---|---|---|---|
| 1 | A description is stored (370 bytes); it begins `<p>(<strong>Filename</strong>: <span cla` | inv STRG id 0, offset 1376, `preview` | R |
| 2 | What the rest of the description says | same, `text` is null | N |
| 3 | Declared save version: LVSR 20.0.0f0, vers 20.0.1f7 (declarations only) | cp `save_versions` | R |
| 4 | Input "Actor in": refnum control, slot 11, class `Actor Framework.lvlib:Actor.lvclass` | cp; g 218, flat 7 | R |
| 5 | Input "error in (no error)": error cluster control, slot 8 | cp; g 133 | R |
| 6 | Output "Actor out": refnum indicator, slot 3, same class | cp; g 262, flat 5 | R |
| 7 | Output "error out": cluster indicator, slot 0 | cp; g 136 | R |
| 8 | Diagram comment begins "NOTE: Modifying this VI will change its behavior for all users of LabVIEW on this computer. … select File>>Save As …" | g 615 `label` (cut at 128) | R |
| 9 | The rest of that comment | g 615 `label_truncated: true` | N |
| 10 | Node 116 unbundles element "Nested Actors" (array, flat 12) from "Actor in" | g 116 slot 0 sink ← 218; slot 1 source. "Unbundle" from the roles; class `nMux` is not explained | I |
| 11 | A For Loop (371) receives that array | g 371 slot 1, dco 425, ← [116,1] | R |
| 12 | The array tunnel is auto-indexing, not conditional | g 371 slot 1 `tunnel` type 1 | R |
| 13 | The count terminal N and the i terminal are unwired | g 371 slot 0 and 409 slots 0, 1: `signal` null | R |
| 14 | So the loop runs once per element of "Nested Actors" | rows 12, 13 | I |
| 15 | "error in" enters the loop through a non-indexing tunnel | g 371 slot 2, dco 447, `type` null, ← [133] | R |
| 16 | Inside the loop one element, "Nested Actor Enqueuer" (`Message Enqueuer.lvclass`), goes to SubVI slot 11 "Message Enqueuer" | g 409 slot 2 → [291,11]; flat 11 | R |
| 17 | "error in" goes to SubVI slot 8 "error in (no error)" | g 409 slot 3 → [291,8] | R |
| 18 | The SubVI is `Send Normal Stop.vi`; its slots are 0 error out, 8 error in, 11 Message Enqueuer; its other nine terminals are unwired here | g 291; cp of callee; unwired `signal` null | R |
| 19 | The callee file is `Stop Msg/Send Normal Stop.vi` | le IUVI path `['', '', 'Stop Msg', …]`; how the empty components resolve was found by a file-name lookup | I |
| 20 | The call asks each nested actor to stop normally | callee name; comment row 23 | I |
| 21 | SubVI "error out" (slot 0) goes into a sequence structure (712) with one frame | g 291 slot 0 → [712,0]; dco 518, `frames` [720] | R |
| 22 | Nothing in that frame consumes the error | g 724 slot 0: `signal` null; no other node in chain 371.0/712.0 but the comment | R |
| 23 | Frame comment: "Deliberately ignore error. An error here just means that the nested actor stopped itself in parallel to this operation." | g 726 `label` | R |
| 24 | The loop has no output tunnel: no error or value leaves it | g 371 terminals: N and two inputs | R |
| 25 | "Actor out" is wired directly from "Actor in" | g 218 → [262] | R |
| 26 | "error out" is wired directly from "error in", not through the loop | g 133 → [136] | R |
| 27 | The VI is a member of `Actor.lvclass` | le LIvi entry 0 `LinkObjVIToLib` `/Actor.lvclass` | I |
| 28 | Whether "Nested Actors" holds only the actors set to auto-stop (as the VI name suggests) | needs the VI that fills the array; not opened | N |

No constants, property or method nodes, case structures or primitives are on this diagram (13 nodes, `next_offset` null, `labels_unread` 0).

Counts: 28 rows: R 20, I 5, N 3. Not `read`: 8 of 28 (29%).

## VI 2

This VI checks whether a message class for a given actor method already exists. From "Method Name" and the path of the "Actor" class it computes a message class path. It looks for "<name>.lvclass" among the display names of the actor's sibling classes in "Target", and it also checks whether that path exists on disk and is not empty. If either check succeeds, "Message Class Exists?" is true and it raises error 6003 "Message class already exists."; with an incoming error it does nothing but pass the error on. The meaning of the combination (an OR of the two checks) is inferred, because the comparison primitives are only numbers.

| # | Statement | Locator | Mark |
|---|---|---|---|
| 1 | No description is stored (20 string entries, none of block `STRG`) | inv `rsrc.strings`, `next_offset` null | R |
| 2 | The VI is a member of `Message Maker.lvlib` | le `//Message Maker.lvlib` | I |
| 3 | Declared save version 20.0.0f0 (LVSR and vers) | cp `save_versions` | R |
| 4 | Input "error in (no error)": error cluster, slot 8 | cp; g 199 | R |
| 5 | Input "Method Name": string, slot 10 | cp; g 329 | R |
| 6 | Input "Actor": refnum, slot 11 | cp; g 395 | R |
| 7 | Input "Target": refnum, slot 7 | cp; g 731 | R |
| 8 | What class of reference "Actor" and "Target" are | cp says `Refnum`; `named_types` empty; flat 10, 7 give payload hex only | N |
| 9 | Output "error out": error cluster, slot 0 | cp; g 273 | R |
| 10 | Output "Message Class Exists?": Boolean, slot 2 | cp; g 214 | R |
| 11 | Output "Message Path": path, slot 3 | cp; g 292 | R |
| 12 | Case structure 21 selects on "error in": frame 0 No Error, frame 1 Error | g 21 `case_values`, slot 0 ← 199 | R |
| 13 | Error frame: the incoming error goes to "error out" | g 294 slot 0 → slot 4 | R |
| 14 | Error frame: the path and Boolean output tunnels are unwired | g 294 slots 3, 5 `signal` null | R |
| 15 | So on error "Message Path" and the Boolean hold default values | row 14; tunnel setting not read | I |
| 16 | A refnum constant (stored value 0) feeds primitive 534 | g 302 dco 590 → [534,2] | R |
| 17 | Which class that constant specifies | flat 25, payload hex only | N |
| 18 | Primitive 534 (`primResID` 8016) takes "Actor", the constant and the error; gives a reference and an error | g 534; heap `OF__primResID` | R |
| 19 | The function of 8016 (a cast is likely, from the next node's class) | number only | N |
| 20 | A property node of class `LVClassLibrary` reads "Path" from that reference | g 121 `node_name`, `item_names` | R |
| 21 | `Calculate Message Class Path.vi` gets "Method VI Name" = "Method Name" and "Actor Class Path" = that "Path" | g 43 slots 10, 11; cp of callee | R |
| 22 | Its output "Message Class Path" (slot 2) goes to the existence check and to primitive 515 | g 43 slot 2 → [82,11], [515,0] | R |
| 23 | `Get Sibling Classes of Actor.vi` gets "Actor" = the property node's reference out, "Target" = "Target", and its error | g 577 slots 7, 8, 11; cp of callee | R |
| 24 | For Loop 717 takes its output "Sibling Classes" through an auto-indexing tunnel; N is unwired | g 717 slot 1 type 1, slot 0 | R |
| 25 | So the loop runs once per sibling class | row 24 | I |
| 26 | A shift register carries the error through the loop | g 717 dco 1143/1136 `pair` | R |
| 27 | In each iteration a property node of class `ProjectItem` reads "Display Name" | g 676 | R |
| 28 | Indexing output tunnels collect the display names and the item references | g 717 slots 4, 5 type 1 | R |
| 29 | Primitive 1251 (8011) takes the reference array and the error, after the loop | g 1251 | R |
| 30 | The function of 8011 (closing the references?) | number only | N |
| 31 | Primitive 515 (1420) takes the class path; output "name" is used, "stripped path" is not | g 515 slots 0, 1, 2 | R |
| 32 | The function of 1420 (the labels suggest Strip Path) | number only | N |
| 33 | "name" is concatenated with the constant ".lvclass" | g 471 `concat`; dco 804 | R |
| 34 | Primitive 1189 is applied both to that string (843) and to the display-name array (653) | g 843, 653 | R |
| 35 | The function of 1189 (some case normalisation?) | number only | N |
| 36 | Primitive 1357 (1901) takes the normalised string and array; output "index of element" | g 1357 slots 0, 2, 3 | R |
| 37 | The function of 1901, used twice (the label suggests an array search) | number only | N |
| 38 | Primitive 714 (1114) turns that index into a Boolean | g 714 | R |
| 39 | The function of 1114, used twice (714, 1576) | number only | N |
| 40 | `<vilib>` `Check if File or Folder Exists.vi` gets the class path as "path" and the error from 8011 | g 82 slots 8, 11; le | R |
| 41 | It reports whether the path exists and passes the path on as "dup path" | name and terminal labels | I |
| 42 | Case structure 1222 selects on "file or folder exists?": frame 0 False, 1 True | g 1222 `case_values`, slot 0 ← [82,2] | R |
| 43 | False frame: error and "dup path" pass through; the Boolean tunnel is unwired | g 1235 | R |
| 44 | So the Boolean is False when the path does not exist | row 43; tunnel setting not read | I |
| 45 | True frame: primitive 716 (8083) takes the path and error; gives folder names, filenames, "path out" and error; "pattern" is unwired | g 716, slots 0-7 | R |
| 46 | The function of 8083 (the labels suggest List Folder) | number only | N |
| 47 | A Build Array takes "filenames" and "folder names" | g 1837 `aBuild` | R |
| 48 | It concatenates them into one 1-D list (the node it feeds returns a scalar int32) | g 1805 output type; no mode field | I |
| 49 | Primitive 1805 (1809) turns that array into an int32 | g 1805 | R |
| 50 | The function of 1809 (array size?) | number only | N |
| 51 | Primitive 1967 (1117) turns the int32 into the frame's Boolean | g 1967 → [1244,5] | R |
| 52 | The function of 1117 (a test against 0?) | number only | N |
| 53 | A second Build Array joins the name-found Boolean (714) and the folder Boolean (case 1222) | g 1124 | R |
| 54 | 532 (1901) searches that array for a constant True; 1576 (1114) turns the index into "Message Class Exists?" | g 532, dco 1515; 1576 → [302,6] | R |
| 55 | So the output is True if either check succeeds | output name, error text (row 58); 1114 unknown | I |
| 56 | Case structure 1255 selects on that Boolean: frame 0 False, 1 True | g 1255 | R |
| 57 | False frame: the error passes unchanged | g 1274 | R |
| 58 | True frame: an Error Ring XNode with text "6003: Message class already exists." | g 737 `xnode_text` | R |
| 59 | Its diagram calls `Error Cluster From Error Code.vi` with code 6003, that message, "show call chain?" True, "is warning?" False, error in unwired | g 221, 766 constants | R |
| 60 | A Merge Errors node merges the incoming error (slot 1) with the ring's error (slot 2) | g 493 | R |
| 61 | So an earlier error takes precedence over 6003 | LabVIEW merge order, unverified | I |
| 62 | "Message Path" comes from case 1222: "dup path" (False) or primitive 716 "path out" (True) | g 1222 slot 4 → [302,4] → 292 | R |
| 63 | In both frames it is the computed message class path, a folder named after the message class | rows 33, 41, 45; callee diagrams not opened | I |
| 64 | "error out" is the merged error, through case 21 | g 493 → [1281,2] → [302,5] → 273 | R |

The diagram has 43 nodes (`next_offset` null, `labels_unread` 0); it has no comment label.

Counts: 64 rows: R 44, I 9, N 11. Not `read`: 20 of 64 (31%).

## Calls and bytes

| | Calls | Stdout bytes | First trial (from the issue) |
|---|---|---|---|
| VI 1 (13 nodes) | 5 | 79,152 | 6 calls, 363,531 |
| VI 2 (43 nodes) | 12 | 295,580 | 10 calls, 2,800,340 (36 nodes) |
| Callees (3 files) | 6 | 16,919 | 4 calls, 60,965 |
| Total | 23 | 391,651 | 20 calls, 3,224,836 |

- Counts include one hash call per file. All 23 exited 0.
- VI 2 by command: graph 204,881; six type descriptors 40,440; `primResID` 21,031; inventory 14,520; link entries 7,915; connector pane 6,728.
- Put into context: 25,461 bytes of command status and selections (measured by a pipe counter), plus the guide (6,041). Not counted: the row-count script's output, two empty file searches and my own writing. First trial: about 37 KB printed.
- Not `read`: VI 1 8 of 28 (29%), VI 2 20 of 64 (31%); first trial's VI 2, 24 of 51 (47%).
- The VIs, row granularity and author differ, so none of these differences can be attributed to slices 27-29 or to the guide. What was observed: terminal labels, constant values, the Error Ring text and case values all came inside the graph call, so no `OF__ConstValue` or label call was made.

Raw log: artifacts `calls.tsv` and `context_bytes.tsv`.

## Not readable

Statements I could not make:

- Primitive functions, integer only: `primResID` 8016 (node 534), 8011 (1251), 1420 (515), 1189 (843, 653), 1901 (1357, 532), 1114 (714, 1576), 8083 (716), 1809 (1805), 1117 (1967). This also leaves the OR in VI 2 row 55 inferred.
- Classes of the refnums "Actor" and "Target" and of the class specifier constant (dco 590).
- The full VI 1 description (370 bytes, 40 shown) and the rest of comment 615 (cut at 128).
- Whether the unwired output tunnels of VI 2 (g 294, 1235) use a default value or another setting.
- Whether VI 1's array holds only auto-stop actors (outside this VI; not a tool gap).
- What the `<vilib>` file check does; what the unopened callee diagrams do.

Misleading or costly, in the output or the guide:

1. "If a type matters: `read-type-list`" cost 6 calls and 40,440 bytes and answered nothing: a refnum or array descriptor comes as `payload.preview_hex` only. `named_types` was empty for VI 2.
2. Guide call 4 is titled "Called files", but `read-link-entries` also lists files the diagram does not call (VI 1: `Enqueue.vi`, `Priority Enqueue.vi`; its one diagram SubVI is `Send Normal Stop.vi`). The guide does not say that the `LIbd` `IUVI` row is the diagram call.
3. No rule for `components` with leading empty strings; finding the callee file needed a directory listing outside the product.
4. `show.py` hides unwired terminals. Unwired output tunnels, loop N, "pattern" and SubVI inputs needed two extra selections of the saved graph.
5. The class specifier constant reads `"form": "control-refnum", "value": 0`, which looks like a control reference and names no class.
6. Node class names are not explained: `nMux` (bundle or unbundle must be taken from `source`/`sink`), `select`, `aBuild` (no concatenate mode), `mergeErrors`, `concat`, `xNode`, `sequence` (flat or stacked is not said).
7. `version_declaration.value` is null for both VIs; the save version is in `save_versions`. The guide's call 1 does not say where.
8. `read-heap-values` for `primResID` is 21,031 bytes for 11 integers.

## Ranked gaps

| Rank | Gap | Blocks | Rows | Kind of missing thing |
|---|---|---|---|---|
| 1 | Primitive functions are numbers | 10 | VI 2: 19, 30, 32, 35, 37, 39, 46, 50, 52, 55 | outside source (name table), then decoding |
| 2 | Link entries: which row is a diagram call, how its path resolves, what an ident says about membership | 3 | VI 1: 19, 27; VI 2: 2 | guide text, or a join of node to file |
| 3 | Refnum classes of terminals and class constants | 2 | VI 2: 8, 17 | decoding |
| 4 | Description and comment text past the cut | 2 | VI 1: 2, 9 | size |
| 5 | Settings of unwired output tunnels | 2 | VI 2: 15, 44 | decoding |
| 6 | Node kind and mode: unbundle versus bundle, Build Array concatenation | 2 | VI 1: 10; VI 2: 48 | guide text (`nMux`), decoding (mode) |

Not ranked: rows that depend on an unopened or `<vilib>` callee, on another VI or on LabVIEW behaviour (VI 1: 14, 20, 28; VI 2: 25, 41, 61, 63).
