# Which files use a typedef

Run from the repo root; no LabVIEW is run. ROOT is the folder to search. NAME is the typedef's file name (`X.ctl`, every owner) or qualified name (`A.lvlib:B.lvclass:X.ctl`), matched whole.

## 1. Sweep

```sh
PYTHONPATH=src python3 -B -m lvagent find-typedef-users ROOT --typedef 'NAME' > users.json
```

- `typedef_users.rows[]`: one per file: `path`, `sha256`, stored `names`, `uses`. Continue with `--offset` until `next_offset` is null.
- `uses[].kind`: `type-list`, `class-data`, `member-pane` (stored copy, may be old), `member`, `pane`, `link` (the one kind with a `path`), `constant` (check it after a change), `terminal` (wiring).
- `match`: `is` the typedef, or `holds` it inside a larger type.
- `names`: check that one typedef is meant. `definitions`: files named like it (`.ctl`, `.ctt`).
- `undecided.rows`: not cleared. `partial-name`: stored with fewer or more owner parts than NAME; run `X.ctl` alone to list it. Other reasons: not fully read. `uses_total` over 32: uses are cut.

## 2. Not in the result

The two commands below also need the file and `--expect-sha256 SHA` (`sha256` of the row).

- Node class and label, `dco_class`, constant values: `read-diagram-graph --heap BDHb --offset AT --limit 1` (`at` of the use).
- Private data field names: `read-class-private-data`.
- `holds` follows clusters, arrays and refnum kinds 1, 8, 17, 18, 25, 32. A terminal holding it only through a function, variant, set, map or another refnum is not listed (the file is, by `type-list`).
- Terminals after the first 64 of one diagram node.
- The output's `limits`: what is not seen at all.

## 3. Places with no link

- `SL__caseSel` is a case selector (`SL__selTun` a tunnel): compare `case_values` with the items; `default_frame` -1 is no default.
- Follow the value past a number conversion: constants that count the items, enums with the same items (`named_types`; `typedef` null: a plain one).
- What LabVIEW changes here is not known.
