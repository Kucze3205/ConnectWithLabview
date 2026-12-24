# What a project, library or class needs, and what a moved file breaks

Run from the repo root; no LabVIEW is run. HEX: section 0 of `docs/product/reading-guide.md`. Page with `--offset` until `next_offset` is null.

## 1. What a file needs

```sh
PYTHONPATH=src python3 -B -m lvagent find-needed-files ROOT SUBJECT > needed.json
```

- SUBJECT: path under ROOT to a `.lvproj`, `.lvlib`, `.lvclass`, VI or typedef. `--limit` up to 200.
- `needed_files.rows[]`: `state` `missing`, `undecided` (see `reason`), `in tree` or `LabVIEW` (the installation, not checked); `distance` 1 is direct; `needed_by`: first namer; `needed_by_total`: how many (1 at `distance` 1: only SUBJECT).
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
- Link with no leading `""`: inside the VI itself (an embedded instance VI, block `VINS`), not a missing file. What that instance names is not read.
- First part a drive letter (`C`): the disk of whoever saved it. Undecided; look for the same tail in the tree.

## 3. Who names a file (before a move)

```python
# manifest.py ROOT > man.json
import hashlib, json, pathlib, sys
K = '.vi .vim .ctl .lvproj .lvlib .lvclass'.split()
print(json.dumps({'files': [{'path': str(p), 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
      for p in sorted(pathlib.Path(sys.argv[1]).rglob('*')) if p.is_file() and p.suffix in K]}))
```

```sh
PYTHONPATH=src python3 -B -m lvagent find-declared-references 'NAME.vi' --manifest man.json --limit 1000 > refs.json
```

- NAME is a file name, so files of one name are mixed. For each of `references.files[]` read its paths (section 2) and keep those that lead to the moved file.
- Not searched: `NI.Lib.ContainingLibPath`. For a moved library, read its member classes and libraries.
- Paths inside the moved file change too: resolve each from the new place.

## 4. Not read

- Paths in a class's private data (if any: `not_decoded`, `private-data-paths`); a move can break them.
- Path constants (`const` in `read-diagram-graph`): run-time files or folders, no link.
- Packages, menus, scripts, `.lvlibp`, `.llb`. How LabVIEW searches for a moved file.
