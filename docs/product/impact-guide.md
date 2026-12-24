# Which files use a typedef

Run from the repo root; no LabVIEW is run. ROOT is the folder to search. NAME is the typedef's file name (`X.ctl`, every owner) or qualified name (`A.lvlib:B.lvclass:X.ctl`), matched whole.

## 1. Sweep

```sh
PYTHONPATH=src python3 -B -m lvagent find-typedef-users ROOT --typedef 'NAME' > users.json
```

- `typedef_users.rows[]`: one per file: `path`, `sha256`, stored `names`, `uses`. Continue with `--offset` until `next_offset` is null.
- `uses[].kind`: `type-list`, `class-data`, `member-pane` (stored copy, may be old), `member`, `pane`, `link` (the one kind with a `path`), `constant` (check it after a change; the node is the `sRN` that holds it), `terminal` (wiring; `slot` null: a panel terminal). A file with `terminal` but no `link` may have the type only through a subVI it calls: the label of the `iUse` node.
- `match`: `is` the typedef, or `holds` it inside a larger type.
- `names`: check that one typedef is meant. `definitions`: files named like it (`.ctl`, `.ctt`).
- `undecided.rows`: not cleared. `partial-name`: stored with fewer or more owner parts than NAME; run `X.ctl` alone to list it. Other reasons: not fully read. `uses_total` over 32: uses are cut.

## 2. Not in the result

The commands below also need the file and `--expect-sha256 SHA` (`sha256` of the row or definition).

- Node class and label, `dco_class`, constant values: `read-diagram-graph --heap BDHb --offset AT --limit 1` (`at` of the use).
- Private data field names: `read-class-private-data`. A class with a plain copy of a cluster is not in the result.
- Field names of a cluster `.ctl`, or of a plain cluster on a VI's panel: `read-heap-values --heap FPHb --tag OF__text --limit 1000` (`enclosing` nests them; the order is not stated). Enum items: `named_types` of a file that uses it.
- File of a `member`: `read-xml-values --locator AT`. Stored scope: `NI.LibItem.Scope` of the item or a folder above it, `read-xml-outline`.
- `holds` follows clusters, arrays and refnum kinds 1, 8, 17, 18, 25, 32. A terminal holding it only through a function, variant, set, map or another refnum is not listed (the file is, by `type-list`).
- Terminals after the first 64 of one diagram node.
- The output's `limits`: what is not seen at all.

## 3. Places with no link

- Unlinked items or field names (needs the `.ctl`):
  `PYTHONPATH=src python3 -B -m lvagent find-typedef-copies ROOT --definition FILE.ctl --expect-sha256 SHA >copies.json`
  `typedef_copies.rows`: candidates, not proof; see `match`. Check: `read-type-list --offset FLAT_INDEX --limit 1` (class data: `read-class-private-data`). Read `undecided`.
- Still by hand: constants that count the items (follow the value past number conversions; one `read-diagram-graph` per file). Not listed: `unplaced` (wire types: a VI reached only by subVI terminals is missing), ring items, one shared name, a class-private `.ctl`.
- `SL__caseSel` is a case selector (`SL__selTun` a tunnel): compare `case_values` with the items; `default_frame` -1 is no default.
- LabVIEW's change here is unknown.
