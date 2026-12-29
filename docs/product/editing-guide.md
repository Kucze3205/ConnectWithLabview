# Make one edit

Run from the repo root. Edits change FILE **in place**: keep a copy. Output: one JSON object. Replace capital words; keep quotes.

HEX: the sha256 FILE has now:

```sh
python3 -B -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" FILE
```

## 1. Find the target

Redirect and filter the output. `next_offset` not null: add `--offset N`.

**Project (`.lvproj`)**

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-outline FILE --expect-sha256 HEX --limit 1000
```

`outline.entries[]`: `{locator, value}`, e.g. `.../Item[n]/@Name`, `@URL`, `.../Property[n]/text()`.

- FOLDER: Item names from `My Computer` to the parent folder, joined by `/`.
- NAME: an Item's `@Name`. PATH: a `.vi` path from the project's folder, with `/`.
- LOC (an `Int` property): its `text()` locator, `/Project` written as `.`, `/text()` removed, e.g. `./Item[1]/Property[2]`. OLD: that value.
- `.lvlib`: only the version: LOC is `./Property[@Name='NI.Lib.Version']`, OLD and NEW are `n.n.n.n`.

**Diagram (`.vi`)**

```sh
PYTHONPATH=src python3 -B -m lvagent read-diagram-graph FILE --expect-sha256 HEX --heap BDHb --limit 1000
```

Rows: `diagram_graph.nodes.nodes[]`, each with `terminals[]`.

- I32 constant: a terminal with `const` not null and `type` `NumInt32`. UID is its `dco` (not the node's `uid`); OLD: `const.value.value`.
- Add function: a node with `function.name` `Add`. UID: the node's `uid`.
- Operand order: `function.operand_slots`, `[first, second]`.
- Several matches: use `peers` (wired `[node uid, slot]`) and `label`. Across a structure border: `read-diagram-node FILE --expect-sha256 HEX --uid U` (U: the fed node); UID is `from[].dco`.

## 2. Dry run, then edit

`status` `dry-run`, `changes` right: run again without `--dry-run`.

```sh
# Int property of a .lvproj, or .lvlib version
PYTHONPATH=src python3 -B -m lvagent set-property-text FILE --expect-sha256 HEX --locator "LOC" --expect-text OLD --new-text NEW --dry-run
# I32 block diagram constant
PYTHONPATH=src python3 -B -m lvagent set-vi-constant FILE --expect-sha256 HEX --uid UID --expect-value OLD --new-value NEW --dry-run
# Add to Subtract (no other pair); `operands`: `first` minus `second`
PYTHONPATH=src python3 -B -m lvagent replace-vi-primitive FILE --expect-sha256 HEX --uid UID --expect-function add --new-function subtract --dry-run
# add an existing VI to a folder after Item NAME
PYTHONPATH=src python3 -B -m lvagent add-project-item FILE --expect-sha256 HEX --folder "FOLDER" --item-path "PATH" --after "NAME" --dry-run
# remove the Item (the VI stays)
PYTHONPATH=src python3 -B -m lvagent remove-project-item FILE --expect-sha256 HEX --folder "FOLDER" --item "NAME" --dry-run
# point the Item at the VI already moved to PATH
PYTHONPATH=src python3 -B -m lvagent set-project-item-url FILE --expect-sha256 HEX --folder "FOLDER" --item "NAME" --item-path "PATH" --dry-run
```

## 3. Changes

`changes[]`: what is (or would be) replaced: `offset`, `removed_hex`, `inserted_hex`. In a `.vi`, `offset` is the entry's start in the decompressed `BDHb`, not a file position; `BDPW` changes too. `change_list` (`.vi`) is the object for a checker.

## 4. What the result proves

- `status` `edited`, `self_check.performed` true: the tool re-read its own output; no independent check.
- `accepted_task`: `none` unless file and request are an accepted task's.
- **Nothing is from LabVIEW**: not shown that it loads or runs the file.

## 5. Refusals

`status` `refused` or `error`, with `reason`, `message`. The file is unchanged (except after `restore-failed`).

- **Most real VIs are refused**, usually `libn-block` (VI in a library): 358 of 405 `.vi` in actor-framework; 20 pass every file check.
- `.vi` also: `integrity-mismatch` (23), `block-count`, `compiled-code-not-separated`, `password`, `data-type` (not I32), `data-space-copy` (I32: a second copy of the value may exist), `zero-value` (I32: NEW is 0), `target-kind`, `expected-value`, `expected-function`.
- Project: only `VI` Items in plain folders; names of ASCII letters, digits, space, `_.()&-`; an added VI exists, in no library.
- `unsupported-family`: wrong file kind. `original-hash`: stale HEX.
