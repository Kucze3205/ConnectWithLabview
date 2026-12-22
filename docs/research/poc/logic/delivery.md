# POC logic edit (#1451): Add changed to Subtract in add-separate.vi

**Outcome:** the edited VI was built offline. Every LabVIEW-side claim (loads, no broken arrow, computes x - y, no
version prompt) is **unverified**: no session ran LabVIEW.

## Files

| File | sha256 |
|---|---|
| input `../pair/fixtures/add-separate.vi` (4,128 B) | `ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e` |
| reference only `../pair/fixtures/subtract-separate.vi` (4,129 B) | `97c2a34a894fd5c263128397b38647a19baf8449ab1519dea49c00033de2077f` |
| tool [edit_primitive.py](edit_primitive.py) | `3137ca51164a7bc236907cd36a1abd181b318d8609f5520ffb73fcacfc09c865` |
| checks [check.py](check.py) | `033529b619ac2697e819d76b41cdd2fe61d13c6278efacea9bcc43a2612414cf` |
| **asset `poc-logic-subtract.vi`** (4,128 B) | `bf4443e08ad0e72edf4921a37c2637f1204edb925fe6f62e5e7795fe661a7c6e` |
| alternate `poc-logic-subtract-alt.vi` (4,124 B) | `3d35d512a67c1bd36bf9dacc8d77f99624cb819affcff57338c0f30a5ca341cd` |

Rebuild: `python3 -B edit_primitive.py ../pair/fixtures/add-separate.vi --out poc-logic-subtract.vi` (add `--alt`
for the alternate). Differences and marks: [differences.md](differences.md).

## What was measured offline

- The tool finds the node through the reader (`primResID` 1050 inside `SL__prim`, its four `primIndex` rows) and
  writes the container and BDPW with `../retry/edit_constant.py`, imported and unchanged (its find and heap-edit
  functions are swapped for the call). It does not read the Subtract file or copy its heap.
- Re-read of the asset: exactly 5 heap entries changed (four `primIndex` 103 -> 104, `primResID` 1050 -> 1051); only
  BDHb and BDPW blocks differ; LVSR and `vers` equal; BDPW recomputes; wires 325 [291, 179], 314 [115, 294],
  303 [75, 297] and their table bytes are unchanged.
- Asset vs `subtract-separate` BDHb (857 vs 849 B): remaining differences are (1) the 7 renumbered uids, because
  LabVIEW's Replace made new objects and the tool keeps the old ones; (2) `clumpNum` on the node and (3)
  `firstNodeIdx` on the diagram, which this Subtract file lacks but `subtract-normal` has. Nothing else differs.
- Alternate: (2) and (3) removed; its BDHb differs from `subtract-separate` in uid values only.
- Refusals (`check.py`, exit 1, no output written): `constant-1-separate.vi` "0 Add nodes"; built input with the Add
  node duplicated "2 Add nodes"; `add-normal.vi` "no separate compiled code" (LVSR word `20000200`, VICD present).

## Criterion table

| Criterion | Status | Evidence |
|---|---|---|
| Pinned inputs | measured | both sha256 match |
| Primitive changed in bytes | measured | 5 entries, above |
| Wires, LVSR, `vers` kept; BDPW valid | measured | `check.py` |
| Opens without broken arrow | **unverified** | owner step 3 |
| Node shows as Subtract; 7, 3 give 4 | **unverified** | owner step 4 |
| No version prompt | **unverified** | owner step 3 |

Open risks: LabVIEW may check the kept LVSR/HIST data against the diagram, or recompile with a warning. The meaning
of `primIndex`/`primResID` comes from two file pairs, not from a format specification.

## Owner instruction

1. Fetch with `gh`, not a browser (a browser download marks the file untrusted, and LabVIEW then shows a broken
   arrow): `gh release download iter-0321 -R Kucze3205/ConnectWithLabview -p 1451-poc-logic-subtract.vi`
2. Check the sha256 (`certutil -hashfile 1451-poc-logic-subtract.vi SHA256`) is `bf4443e0...7c6e`.
3. Open it in LabVIEW 2026 26.1.1f1 32-bit. Expect no version prompt or load warning, and no broken Run arrow.
4. Set x = 7, y = 3, run. Expect `result` = **4** (the unedited Add gives 10). The diagram should show Subtract.
5. Close **without saving**.
6. If it fails to load, shows a broken arrow or gives another value, try the alternate the same way
   (`-p 1451-poc-logic-subtract-alt.vi`, sha256 `3d35d512...41cd`); report which file and any message.
