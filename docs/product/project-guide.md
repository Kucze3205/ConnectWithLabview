# What a project, library or class needs, and what a moved file breaks

Run from the repo root; no LabVIEW is run. HEX: section 0 of `docs/product/reading-guide.md`. Page with `--offset` until `next_offset` is null.

## 1. What a file needs

```sh
PYTHONPATH=src python3 -B -m lvagent find-needed-files ROOT SUBJECT > needed.json
```

- SUBJECT: path under ROOT to a `.lvproj`, `.lvlib`, `.lvclass`, VI or typedef. `--limit` up to 200.
- `needed_files.rows[]`: `state` `missing`, `undecided` (see `reason`), `in tree` or `LabVIEW` (the installation, not checked); `distance` 1 is direct; `needed_by`: first namer (`block`: a tag or help path, maybe not needed to load); `needed_by_total`: count (if 1 at `distance` 1, only SUBJECT).
- Before "all" or "none missing", read `complete`, `not_decoded`, `not_read`, `undecided`.

## 2. Paths a file stores, and where they lead

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-outline FILE --expect-sha256 HEX --limit 1000 > out.json
PYTHONPATH=src python3 -B -m lvagent read-link-entries FILE --expect-sha256 HEX --limit 1000 > links.json
```

- `.lvproj`, `.lvlib`, `.lvclass`: the first. In `outline.entries[]` take each `Item[n]/@URL` and the `NI.Lib.ContainingLibPath` property text. `@Type` `Parent` is the parent class, `Friended ...` are friends. `value` null: over 128 characters, use `read-xml-values --locator LOCATOR`.
- `.vi`, `.vim`, `.ctl`: the second, `paths[].components`.

A path starts at the storing FILE, not its folder: the first `..` (link: first `""`) gives its folder, each further one a parent.

- First part `<vilib>`, `<resource>`...: the LabVIEW installation.
- `X.lvclass/X.ctl`, or a `Class Private Data` item without `..`: in the class file, not missing.
- Link with no leading `""`: inside the VI itself (block `VINS`), not a missing file. `find-needed-files` reads what that embedded VI names.
- First part a drive letter (`C`): the disk of whoever saved it. Undecided; look for the same tail in the tree.

## 3. What a move breaks

```sh
PYTHONPATH=src python3 -B -m lvagent find-paths-broken-by-move ROOT OLD NEW
```

- OLD: one file under ROOT; NEW: its new, free path. Nothing is moved or written. One call per moved file; `--limit` up to 200.
- `broken_paths.rows[]`: `direction` `to_moved` (`file` names OLD) or `inside` (stored in OLD); `stored`, `locators` (command and place), `before`, `after` (`state` `missing`, `in tree`: another file, or `undecided`).
- `url_after`: the new URL or library path value (not tried in LabVIEW); null: a link record, or unsettled characters.
- Members of a moved library or class do not move with it.
- Before "breaks nothing", read `complete` and every key after `rows`.

## 4. Not read

- Paths in a class's private data (if any: `not_decoded`, `private-data-paths`); a move can break them.
- Path constants (`const` in `read-diagram-graph`): run-time files, no link.
- Build specification paths, friends: only counted (`not_followed`); a move can break them.
- Packages, menus, scripts, `.lvlibp`, `.llb`. LabVIEW's search for a moved file.
