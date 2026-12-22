# add-separate.vi vs subtract-separate.vi (#1451)

Parser reading (`heapread.walk`, `rsrcread.parse`); no LabVIEW was run. Inputs in `../pair/fixtures/`:
add `ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e`, subtract `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f`.
Authoring (`fixtures/authoring.md`): Subtract was made with the Replace menu; terminals, wires, input order kept.

## BDHb: all 18 differing entries (857 B / 163 entries vs 849 B / 161)

`#` = entry index in the Add heap, `@` = offset in the decompressed heap. FPHb is equal.

| # | @ | Entry | Add -> Subtract | Mark |
|---|---|---|---|---|
| 4 | 33 | prim element, uid attr | 285 -> 139 | uid noise |
| 7 | 53 | output term, uid | 291 -> 165 | uid noise |
| 8 | 62 | output dco, uid | 292 -> 163 | uid noise |
| 13 | 92 | output dco `primIndex` | 103 -> 104 | **identity** |
| 21 | 114 | parm 1 term, uid | 294 -> 175 | uid noise |
| 23 | 128 | parm 1 dco, uid | 295 -> 166 | uid noise |
| 26 | 151 | parm 1 dco `primIndex` | 103 -> 104 | **identity** |
| 30 | 161 | parm 2 term, uid | 297 -> 181 | uid noise |
| 32 | 175 | parm 2 dco, uid | 298 -> 176 | uid noise |
| 36 | 203 | parm 2 dco `primIndex` | 103 -> 104 | **identity** |
| 43 | 229 | prim `clumpNum` | 131075 -> absent | **unknown** |
| 44 | 234 | prim `primResID` | 1050 -> 1051 | **identity** |
| 45 | 238 | prim `primIndex` | 103 -> 104 | **identity** |
| 123 | 656 | uid reference | 285 -> 139 | uid noise |
| 128 | 685 | uid reference | 291 -> 165 | uid noise |
| 138 | 735 | uid reference | 294 -> 175 | uid noise |
| 147 | 782 | uid reference | 297 -> 181 | uid noise |
| 155 | 816 | diagram (uid 3) `firstNodeIdx` | 1 -> absent | **unknown** |

The uid map is one-to-one (7 values). Wire tables are equal.

## Evidence for the marks

- Control pair `add-normal` vs `subtract-normal`: same 163 entries; besides uids and positions (`bounds`, `dBounds`,
  wire tables) only the four `primIndex` and `primResID` differ, with the same values.
- `clumpNum`, `firstNodeIdx`: `subtract-normal` has both (131075 on the Subtract node, 1), so they do not identify
  Add. `subtract-separate` lacks them; why LabVIEW omitted them is not known. Hence the alternate file.

## Other blocks (separate pair)

| Part | Difference | Tool |
|---|---|---|
| LVSR (160 B) | 48 bytes: byte 26 (`02` -> `22`) and 47 in 52..135, not decoded | left alone |
| RTSG | equal | left alone |
| HIST (40 B) | byte 11, `02` -> `04` (looks like a save counter; inference) | left alone |
| name table | `add-separate.vi` -> `subtract-separate.vi` (file 1 B longer) | left alone |
| BDPW | both hashes | **recomputed** for the new BDHb |

Byte 26 of LVSR also differs between `constant-1-separate` and `constant-2-separate`, so it is not specific to
Subtract.

## Rule applied

Smallest rule: `primResID` 1050 -> 1051 and the node's four `primIndex` 103 -> 104. `--alt` also deletes the two
`unknown` leaves.
