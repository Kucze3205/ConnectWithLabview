# Make one edit

Run from the repo root; no LabVIEW is run. Edits change FILE **in place**: keep a copy. Output is one JSON object. Replace the capital words; keep the quotes.

HEX is the sha256 FILE has now:

```sh
python3 -B -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" FILE
```

## 1. Find the target

Output can be large: redirect and filter. If `next_offset` is not null, add `--offset N`.

**Project (`.lvproj`)**

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-outline FILE --expect-sha256 HEX --limit 1000
```

`outline.entries[]`: `{locator, value}`, e.g. `.../Item[n]/@Name`, `@URL`, `.../Property[n]/text()`.

- FOLDER: the Item names from `My Computer` down to the parent folder, joined by `/`.
- NAME: an Item's `@Name`. PATH: a `.vi` path relative to the project's folder, with `/`.
- LOC (an `Int` property): its `text()` locator with `/Project` written as `.` and `/text()` removed, e.g. `./Item[1]/Property[2]`. OLD is that value.
- `.lvlib`: only the version: LOC is `./Property[@Name='NI.Lib.Version']`, OLD and NEW are `n.n.n.n`.

**Diagram (`.vi`)**

```sh
PYTHONPATH=src python3 -B -m lvagent read-diagram-graph FILE --expect-sha256 HEX --heap BDHb --limit 1000
```

Rows are `diagram_graph.nodes.nodes[]`, each with `terminals[]`.

- I32 constant: a terminal with `const` not null and `type` `NumInt32`. UID is its `dco` (not the node's `uid`); OLD is `const.value.value`.
- Add function: a node with `function.name` `Add`. UID is the node's `uid`.
- Several matches: tell them apart by `peers` (wired `[node uid, slot]`) and `label`.

## 2. Dry run, then edit

If `status` is `dry-run` and `changes` is right, run again without `--dry-run`.

```sh
# Int property of a .lvproj, or .lvlib version
PYTHONPATH=src python3 -B -m lvagent set-property-text FILE --expect-sha256 HEX --locator "LOC" --expect-text OLD --new-text NEW --dry-run
# I32 block diagram constant
PYTHONPATH=src python3 -B -m lvagent set-vi-constant FILE --expect-sha256 HEX --uid UID --expect-value OLD --new-value NEW --dry-run
# Add to Subtract (no other pair)
PYTHONPATH=src python3 -B -m lvagent replace-vi-primitive FILE --expect-sha256 HEX --uid UID --expect-function add --new-function subtract --dry-run
# add an existing VI to a folder, after Item NAME
PYTHONPATH=src python3 -B -m lvagent add-project-item FILE --expect-sha256 HEX --folder "FOLDER" --item-path "PATH" --after "NAME" --dry-run
# remove the Item (the VI file stays)
PYTHONPATH=src python3 -B -m lvagent remove-project-item FILE --expect-sha256 HEX --folder "FOLDER" --item "NAME" --dry-run
# point the Item at the VI you already moved to PATH
PYTHONPATH=src python3 -B -m lvagent set-project-item-url FILE --expect-sha256 HEX --folder "FOLDER" --item "NAME" --item-path "PATH" --dry-run
```

## 3. The list of changes

`changes[]`: what is (dry run: would be) replaced: `offset`, `removed_hex`, `inserted_hex`. The two `.vi` commands also give `change_list`, the object to hand to a checker.

## 4. What the result proves

- `status` `edited` with `self_check.performed` true: the tool re-read its output and found the planned change; not an independent check.
- `accepted_task` is `none` (`coverage`: no accepted check) unless file and request are exactly those of an accepted task.
- **Nothing is from LabVIEW**: it is not shown that LabVIEW loads or runs the edited file (`native` stays `unexecuted`/`unverified`).

## 5. Refusals

`status` `refused` or `error`, with `reason`, `message`. The file is unchanged (except after `restore-failed`).

- **Most real VIs are refused**, usually `libn-block` (VI in a library): of 405 `.vi` in the actor-framework corpus, 358 have that block; only 20 pass every file check.
- `.vi` also: `compiled-code-not-separated`, `password`, `data-type` (not I32), `target-kind`, `expected-value`, `expected-function`.
- Project: only `VI` Items in plain folders; names of ASCII letters, digits, space, `_.()&-`; an added VI must exist and be in no library.
- `unsupported-family`: wrong file kind. `original-hash`: HEX is stale.
