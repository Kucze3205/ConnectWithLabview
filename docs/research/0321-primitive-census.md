# Primitive census and how to get primitive names

Parser facts only (reader `src/lvagent`, base `8f985325`); no LabVIEW was run. Sources: actor-framework
`371c631c` (MIT), pylavi `35d2a031` (Unlicense), the nine fixtures in `poc/pair/fixtures/`.
Full table: release asset `primitive-pairs.json`. Pairs are written `primResID/primIndex`.

## Counts

451 files (415 actor-framework, 27 pylavi, 9 fixtures; no two byte-identical), all read from `BDHb`.
**1041 `prim` nodes** in 216 files, **94 distinct pairs** (all occur in actor-framework).

| Family | files with `prim` | nodes | pairs |
|---|---|---|---|
| actor-framework | 200 | 1025 | 94 |
| pylavi | 12 | 12 | 1 |
| fixtures | 4 | 4 | 2 |

No `primResID` occurs with two `primIndex` values, and no `primIndex` with two `primResID`.
One exception in form: 6 nodes of `primResID` 1113 store no `primIndex` (counted as one of the 94).
17 pairs occur once. 30 most common, as `pair (nodes)`:

8011/350 (176), 1419/193 (90), 8205/375 (74), 1420/194 (71), 8016/455 (68), 1901/208 (38),
1102/109 (30), 1516/136 (28), 1050/103 (23), 1809/139 (21), 8010/349 (20), 1114/1 (19),
8056/391 (18), 1535/128 (17), 1077/31 (16), 1112/6 (15), 9109/480 (15), 1128/13 (14),
1340/163 (13), 1900/207 (11), 9113/485 (11), 1189/25 (10), 1061/94 (9), 1352/138 (9),
9108/479 (9), 9111/482 (9), 1062/96 (8), 1078/32 (8), 1302/165 (8), 1425/199 (8).

Only class `SL__prim` is counted. Other node classes in pylabview's list (e.g. `SL__aBuild`,
`SL__aIndx`, `SL__cpdArith`, `SL__concat`, `SL__nMux`) were not counted.

## Coverage

| Most common pairs | nodes | share of 1041 |
|---|---|---|
| 10 | 619 | 59.5% |
| 30 | 866 | 83.2% |
| 50 | 965 | 92.7% |

## Labels

10 `prim` nodes store label text (`OF__label/OF__textRec/OF__text`); the other 1031 store none,
including the fixtures' Add and Subtract. **A user can edit a label**, so it is evidence, not a name.
Offsets are in the decompressed `BDHb` heap; paths are under actor-framework.

| Pair | Stored label | File: offset |
|---|---|---|
| 1057/34 | `Critical Priority` | `Core/ActorFramework/Message Enqueuer/Enqueue Critical.vi`: 3433 |
| 1420/194 | `Strip Path` | `Core/Install Support/Populate Zip File.vi`: 351; `…/Pre-Install Custom Action.vi`: 4780; `Providers/Install Support/AFPP Pre-Install Custom Action.vi`: 8873 |
| 8016/455 | `To More Specific Class` | `Providers/MessageMakerProvider/_Message Maker/_templates/Message Template/Do.vi`: 9121, 10918; `…/Concrete Message Template/Do.vi`: 10064, 11774 |
| 23063/521 | `Empty Array?` | `Tooling/Unit tests/Missing VIs or controls on LV project.vi`: 2967 |
| 8011/350 | `Close Reference` | same file: 3272 |

`Critical Priority` looks user-typed (inference). The other owner-authored source is `authoring.md`:
1050/103 = Add (23 nodes), 1051/104 = Subtract (6 nodes).

## Owner steps

Every step is **[unchecked]** (no LabVIEW here).

**A. Recommended: label existing functions.** Coverage is known in advance. The file list is
`0321-primitive-cover.txt`: 17 VIs (45 `prim` nodes) hold the 30 most common pairs (83.2%);
49 VIs (281 nodes) hold all 94. Start with the 17.

1. Get a fresh copy of NI Actor Framework at commit `371c631c16155d88f02be11a953e4964d7452fd8` in a
   new empty folder. Use LabVIEW 2026 with the English UI.
2. Open VI 01 from the list; show the block diagram (Ctrl+E).
3. On **every** function, in every case, event and disabled-structure frame: right-click >
   Visible Items > Label. Do not type in any label. File > Save (Ctrl+S).
4. Copy the saved file to a new folder `primitives`, renamed `NN-<original name>.vi` (NN from the list).
5. Trial: run the table script (below) on that folder. If the rows still say `(no label)`, stop and report.
6. Repeat steps 2-4 for the other listed VIs. Skip and note any VI that does not open (e.g. a
   conflict with the Actor Framework installed in `vi.lib`).
7. Add `note.md`: LabVIEW version, OS, warnings, and any label that differs from the name in
   Context Help (Ctrl+H).
8. Commit the folder as `docs/research/poc/primitives/` on `main`, with the Actor Framework `LICENSE`.
   This publishes modified MIT files in the public repository; committing them is your approval.

**B. Alternative: palette VIs** (no third-party files, more placing). For each palette below, make
a blank VI, place every function of the palette, show each label as in step 3, and save in LabVIEW
2026 as `prim-<palette>.vi`; then steps 5, 7 and 8. Under Programming: Numeric, Boolean, String,
Comparison, Array, "Cluster, Class, & Variant", File I/O, Timing, Dialog & User Interface,
Application Control, Synchronization. Palette names are **[unchecked]**. Unwired (broken) VIs are
fine to save **[unchecked]**. The share of counted nodes these palettes cover is **unknown** until
the files exist.

Unverified LabVIEW behaviour both ways depend on: showing a label stores its default text; that
text is the function's name; saving in 2026 keeps the pair of an older node.

## Table script

`docs/research/0321-primitive-table.py FILE_OR_DIR...` prints tab-separated rows. A node without a
label gives `(no label)`. A pair with two different labels gives all its rows, each marked
`CONFLICT`; no name is chosen (checked with synthetic nodes). An unreadable file goes to stderr as
`refused` and the exit status is 1.

```
$ python3 -B docs/research/0321-primitive-table.py docs/research/poc/pair/fixtures
primResID	primIndex	label	file	note
1050	103	(no label)	docs/research/poc/pair/fixtures/add-normal.vi	
1050	103	(no label)	docs/research/poc/pair/fixtures/add-separate.vi	
1051	104	(no label)	docs/research/poc/pair/fixtures/subtract-normal.vi	
1051	104	(no label)	docs/research/poc/pair/fixtures/subtract-separate.vi	
```
