# Owner-labelled Actor Framework VIs (request #1464)

Source: https://github.com/ni/actor-framework at commit `371c631c16155d88f02be11a953e4964d7452fd8`, MIT (`LICENSE`).
The owner opened each VI in LabVIEW, switched on Visible Items > Label on functions, and saved it (2026-12-27).
No label text was typed in. These are changed copies.

The files are not the 17 of the request. They were chosen again to cover the most function uses with the fewest files:

| File | Path in the source |
|---|---|
| 01 | `Providers/MessageMakerProvider/_Message Maker/_support/Build Concrete Do.vi` |
| 02 | `Providers/AddActor/Support/Add Actor.vi` |
| 03 | `Providers/MessageMakerProvider/_Message Maker/_support/Check if Message Exists.vi` |
| 04 | `Core/ActorFramework/Actor/Launch Actor Core.vi` |
| 05 | `Providers/MessageMakerProvider/_Message Maker/_support/Controls to Connector Pane.vi` |
| 06 | `Providers/MessageMakerProvider/_Message Maker/_support/Build Read Attributes.vi` |

Result of `docs/research/0321-primitive-table.py`: 26 pairs (primResID, primIndex) with a name, no conflict. They cover
754 of the 1025 `prim` nodes counted in this source tree (73.6%).

Still without a label in these files (primResID/primIndex): 1064/29, 1340/163, 1516/136, 1112/6, 1062/96, 1188/24,
1117/4, 1057/34. They are 83 more nodes. Do not guess their names.

Not recorded: load warnings, and labels that differ from the name in Context Help.
