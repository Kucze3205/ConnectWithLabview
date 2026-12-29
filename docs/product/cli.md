# lvagent CLI — writing slices 1 and 2

To make an edit without reading this reference, use `docs/product/editing-guide.md`.

`lvagent set-property-text` changes the text of exactly one `Type="Int"` `Property` in a LabVIEW `.lvproj` file (slice 1) or the `.lvlib` `NI.Lib.Version` `Type="Str"` text (slice 2, see the writing slice 2 section). It does this offline, without LabVIEW. It splices bytes in place: the tool never re-serializes the XML, and every byte outside the target text stays as it was.

Specification: `docs/research/0233-writing-product-spec.md` (sha256 `75db1b16b8c6aee8c51786d5dfe030f8dd8aacd1a39a30159529b0ea13dfe534`), reviewed CLEAR by #1010. Authorization: the owner accepted the writing method in merge-acceptance #998 (`benchmark/protocol.md:132-161`; acceptance #1086 extends it to WP2). The package uses only the standard library (`src/lvagent/`).

## What this tool does not establish

No session that built or tested this tool could run LabVIEW. Each item below is an **unverified gap**, not a claim:

- **Native validity.** Nobody has checked whether LabVIEW opens the edited project without errors, conversion or repairs.
- **Build effect.** Nobody has checked whether a property change (for example `Bld_version.build`, including any interaction with `Bld_autoIncrement`) has its intended effect in a build.
- **Dependency resolution and behaviour.** Neither has been executed.
- **Save-version authority.** `LVVersion` is only a declaration in the root element. The tool checks that its bytes are unchanged and reports it with `authority: "declaration-only"`. The native save version stays `unverified`.

These gaps are recorded as `limitation-missing-runtime` (`benchmark/writing/method.json` matrix row `limitation-missing-runtime`, `reason`) and native capability #169. Passing the tests proves offline artifact fidelity only. It is not a benchmark trial, and it is not a quality measurement.

**Save versions checked on files no slice used** (`docs/research/0330-heldout-check.md`, by `LVSR`; second parser pylabview): 224 files, of which 85 are new (13.0: 4, 14.0: 37, 15.0: 16, 16.0: 1, 21.0: 17, 23.0: 5, 26.0: 5) and 139 are 20.0 near copies of corpus files, not new evidence. `read-rsrc-inventory`, `read-diagram-graph`, `read-connector-pane`, `read-link-entries`, `read-type-list` and `read-heap-values` ran on each. The one defect found, link entries of the 13.0 files, is corrected. Not every field was compared, and the new 13.0-16.0 and 21.0-26.0 files hold no loops, loop tunnels or case string selectors. Equal values show that two byte parsers agree, not what LabVIEW means; other save versions are unchecked.

## Invocation

```sh
PYTHONPATH=src python3 -B -m lvagent set-property-text FILE \
  --locator XPATH --expect-sha256 HEX --expect-text OLD --new-text NEW [--dry-run]
```

Run it from the repository root, or set `PYTHONPATH` to the absolute path of `src/`. Do not pass `-I`: isolated mode ignores `PYTHONPATH` and `src/` cannot be found (#1010 N6). `-B` keeps `__pycache__` out of the tree. `tests/test_cli.py` spawns exactly this form.

| Argument | Meaning |
|---|---|
| `FILE` | Working-copy `.lvproj` or `.lvlib` path. The tool edits this file in place. Keep the original outside the workspace. |
| `--locator` | An ElementTree path relative to the root, for example `./Item[@Name='My Computer']/Item[@Name='Build Specifications']/Item[@Name='AF PPL']/Property[@Name='Bld_version.build']`. |
| `--expect-sha256` | The sha256 the file must have before the edit (64 hex characters). |
| `--expect-text` | The current text of the property. |
| `--new-text` | The new text. It must match `-?[0-9]+` for `.lvproj`, and `[0-9]+(\.[0-9]+){3}` for `.lvlib` (`WRITE_SPECS` in `src/lvagent/family.py`). |
| `--dry-run` | Run every check and compute the result, but write nothing. |

Example (WP1): `--expect-sha256 1d5e140df788ce1f91c89241bbdb1227c5e4cc6fdf6efbbd820974bbe6082dcf --expect-text 2 --new-text 3` on a copy of `benchmark/real-project-0107/original.lvproj`. This gives sha256 `8d984c2efd827a7b16f0f44fbaaf89adba0e031e2af743444f09f674c96e0e42`, 5806 bytes and one change `{offset 3347, line 42, 32→33}`.

## Checks, in order

1. `FILE` is a regular file. Symlinks and directories are refused.
2. Family: RSRC magic or extension decides it. Only `.lvproj` and `.lvlib` without RSRC magic are writable.
3. The file sha256 equals `--expect-sha256`.
4. The XML is well-formed. If it has a declared encoding, that encoding is UTF-8.
5. The root is `<Project>`, has `Type="Project"` and has an `LVVersion` attribute (#1010 N2). The value is read from the file, not fixed. For `.lvlib` (WP2) the root is `<Library>` with an `LVVersion` attribute and no required root `Type` (`WRITE_SPECS` in `src/lvagent/family.py`; `check_root` in `src/lvagent/xmltext.py`).
6. The locator matches exactly one element.
7. That element is a `Property` with `Type="Int"`, has no child elements and its text equals `OLD`. For `.lvlib` (WP2) the `Property` has `Type="Str"` (`WRITE_SPECS` in `src/lvagent/family.py`; `find_property` in `src/lvagent/xmltext.py`); the locator must be `family.LVLIB_LOCATOR` (in `src/lvagent/family.py`; checked in `set_property_text` in `src/lvagent/cli.py`, else `lvlib-scope`).
8. The raw bytes between its start tag and end tag equal `OLD`: no entity, no CDATA and no comment. Offsets come from `xml.parsers.expat` byte indices.
9. `NEW` matches `-?[0-9]+` for `.lvproj`, and `NEW` differs from `OLD`. For `.lvlib` both `OLD` and `NEW` must match `[0-9]+(\.[0-9]+){3}` (`WRITE_SPECS` in `src/lvagent/family.py`; `check_texts` in `src/lvagent/xmltext.py`).

The tool writes only after every check passes. It writes a temp file (`.lvagent-*.tmp`) in the same directory, keeps the file mode and swaps the file in with `os.replace`. It then re-reads the file and checks each of these:

- the size;
- the bytes before the span;
- the spliced span;
- the bytes after the span;
- that the locator still matches once and has the new text at the same offset;
- that `LVVersion` is unchanged.

If any check fails, the tool restores the original bytes and reports `error`. No temp file is left behind, and no other path is touched.

## Output

Stdout carries one JSON object, and every field is always present.

| Field | Meaning |
|---|---|
| `status` | `edited`, `dry-run`, `refused` or `error` (#1010 N3) |
| `reason` | Reason code (table below), or `null` on success |
| `message` | Human-readable detail |
| `command` | `set-property-text` |
| `path`, `family` | Input path. `family` is one of `lvproj`, `rsrc-binary`, `compiled`, `lvlib`, `lvclass` or `unknown` |
| `accepted_task` | `WP1-project-build-text` (or, for `.lvlib`, `WP2-library-version-text`) only when the original hash, the locator, `OLD` and `NEW` all equal the WP1 contract (`method.json` `WP1-project-build-text` `text_contract`; WP2: `WP2-library-version-text` `text_contract`) **and** the result is `edited` or `dry-run`. A refused or `error` result is always `none` (#1010 N8; #1014 F1) |
| `coverage` | What accepted check exists for this target. For any other target it says "no accepted check" and cites family-04 (`method.json` matrix row `family-04`, `reason`) |
| `before_sha256`, `size_before` | Input file |
| `after_sha256`, `size_after` | The written file (`edited`), the computed output (`dry-run`), the restored file (`error` after a restore), or `null` |
| `changes` | `[{offset, line, removed_hex, inserted_hex}]`: one entry for the replaced text span. Empty when nothing changed |
| `locator`, `before_text`, `after_text` | Echo of the request |
| `version_declaration` | `{attribute: "LVVersion", value, preserved, authority: "declaration-only"}` |
| `text_correctness`, `root_version_declaration` | Fields from `method.json` `WP1-project-build-text` `planned_results.text_correctness` and `planned_results.root_version_declaration` (#1010 N7). `unverified` after an edit, `unexecuted` otherwise. The tool never sets `correct` |
| `self_check` | `{performed, basis, checks}`: the named post-write checks. The basis says it is not an independent check |
| `native` | `native_validity`, `dependency_resolution`, `build` and `behavior` are always `unexecuted`; `save_version` is always `unverified` |
| `overall_writing` | Always `unverified`. A correct text delta never yields an overall pass (`method.json` `WP1-project-build-text` `result_rule`) |
| `gap` | Gap text for `unsupported-family` and `unknown-save-version` |
| `restored` | `true` when a failed post-write check led to restoring the original bytes |
| `limits` | Fixed statement of what was not run |

## Exit codes and reasons

| Exit | Status | Reasons |
|---|---|---|
| 0 | `edited`, `dry-run` | — |
| 1 | `error` | `usage` (bad or missing arguments, malformed `--expect-sha256`), `path-not-regular-file`, `locator-invalid`, `write-failed`, `post-write-verification`, `restore-failed`, `internal` |
| 2 | `refused` | `original-hash`, `lvlib-scope`, `not-well-formed`, `root-precondition`, `unknown-save-version`, `locator-count`, `property-precondition`, `text-encoding-unsupported`, `new-text-invalid`, `no-op` |
| 3 | `refused` | `unsupported-family` |

A refusal or an error never leaves the file changed, except `restore-failed`. In that case the message says so, and `before_sha256` identifies the original bytes.

## Limits

- `set-property-text` writes only `.lvproj` XML (one `Type="Int"` property text per call) and the `.lvlib` `NI.Lib.Version` `Type="Str"` text. The other writers are the three project item commands and the two VI edit commands (last two sections). `set-property-text` refuses the other families with a named gap:
  - RSRC binaries (`.vi`, `.ctl`, `.vim`, …; only `set-vi-constant` and `replace-vi-primitive` edit a `.vi`);
  - compiled outputs such as `.lvlibp` (`method.json` requirement `W6`, `requirement`);
  - `.lvlib` other than the WP2 `NI.Lib.Version` text (family-04, exit 2 `lvlib-scope`) and `.lvclass` (family-03, exit 3) (`method.json` matrix rows `family-03` and `family-04`, `reason`);
  - anything unknown (`limitation-unsupported-family-or-version`).
- Of the changes `set-property-text` can make, only two map to an accepted method task: WP1 (`Bld_version.build` 2→3 on the pinned `.lvproj` original; label `WP1-project-build-text`, `set_property_text` in `src/lvagent/cli.py`) and WP2 (`.lvlib` `NI.Lib.Version` `1.0.0.0`→`1.1.0.0` on the pinned original; label `WP2-library-version-text`, `set_property_text` in `src/lvagent/cli.py`). Any other `.lvproj` property or value, and any other `.lvlib` edit, has **no accepted check**: the output says so in `accepted_task: "none"` and `coverage`.
- WP1's text key is still `proposed-awaiting-separate-check` (`method.json` `WP1-project-build-text` `oracle.text_key_status`).
- The XML reading commands are `read-xml-values` and `read-xml-inventory` (reading slice 1), `read-xml-member-values` and `read-xml-member-inventory` (reading slice 2), and `read-xml-outline` and `read-xml-member-outline` (reading slice 3; both take `--under` since reading slice 4), documented in the reading sections below, with the binary and class readers of later slices. The XML commands resolve nothing and decode no payloads; the owner accepted the reading method design in #1086 but no reader.
- Non-UTF-8 declared encodings, entities, CDATA and comments inside the target text are refused rather than rewritten.

## Deviations from spec

The spec file is unchanged. These items handle the non-blocking findings of review #1010 (N1 and N9 concern pins and wording outside this task and are left open) and of review #1014 (F2, F3; F4 and F5 stay carried and unchanged):

| Item | Spec | What was done |
|---|---|---|
| N2 | Root tag `Project` plus presence of `LVVersion` (spec:98) | The tool also requires `Type="Project"`. A wrong root tag or `Type` gives the new refusal `root-precondition` (exit 2). A missing `LVVersion` still gives `unknown-save-version`. Tests: `tests/test_refusals.py` `RootRefusals` |
| N3 | Status enum has no `error`, and `error` has no exit code (spec:104,117,121) | `error` is added, with exit 1. It covers usage and internal errors, a failed write and a post-write verification failure (with restore). Tests: T8 in `tests/test_wp1_edit.py`, plus `tests/test_cli.py` |
| N4 | T5 states "hash passed" only for the duplicate case (spec:162) | Every mutated-file case in `tests/test_refusals.py` passes the mutated file's own sha256 (`Refusals.mutate`). `Type="Str"` therefore gives `property-precondition`, not `original-hash` |
| N5 | No test for `text-encoding-unsupported` or `--dry-run` | Added tests: `&#50;`, CDATA, a comment inside the text and a non-UTF-8 declaration all give `text-encoding-unsupported`. Dry-run tests in-process and via the CLI check exit 0, an unchanged file and the predicted hash |
| N6 | `python3 -I -m lvagent` cannot find `src/` (spec:31,87,154) | The documented invocation is `PYTHONPATH=src python3 -B -m lvagent`, without `-I`. `tests/test_cli.py` spawns this form from the repository root |
| N7 | `text_correctness` and `root_version_declaration` omitted (spec:110) | Both fields are reported. Their value is `unverified` after an edit and `unexecuted` otherwise; the tool never reports `correct`. In the accepted vocabulary, `correct` is the independent checker's outcome, and "candidate output must never establish its own expectation" (`method.json` `WP1-project-build-text` `oracle.method`). The tool's own post-write checks appear separately in `self_check` |
| N8 | Any `.lvproj` and any `Int` locator are accepted with no coverage label | The output has `accepted_task` (`WP1-project-build-text` or `none`) and a `coverage` text. Every non-WP1 target is labelled as having no accepted check (family-04) |
| F2 (#1014) | "Whitespace variance" is grouped with `text-encoding-unsupported` (spec:101,130) | Whitespace around the target text (for example `> 2<`) gives `property-precondition`, not `text-encoding-unsupported`. The check that the parsed text equals `OLD` (spec:100) runs before the raw-byte check, and the parsed text then differs from `OLD`. Both readings of the spec are defensible; this one keeps `text-encoding-unsupported` for entities, CDATA, comments and non-UTF-8 declarations. Test: `tests/test_refusals.py` |
| F3 (#1014) | Stdout carries one JSON object (spec:103) | `--help` prints the argparse help text and exits 0. It is the only invocation whose stdout is not JSON. Reason: the help text is for a human and is not a result of an edit; every other path, including usage errors, prints the JSON object. Test: `tests/test_cli.py` `test_help_names_the_command` |
| — | Refusal list (spec:125-134) | Added `not-well-formed` (exit 2) for input that does not parse. Added `locator-invalid`, `path-not-regular-file`, `write-failed` and `restore-failed` as `error` reasons (exit 1). The spec has no code for these cases |

## Tests

Run `python3 -I -B -m unittest discover -s tests -v`. The tests cover T1–T9 of the spec, plus the N-items above. They copy the original into a temporary workspace and never write under `benchmark/`.

# lvagent CLI — reading slice 1

`lvagent read-xml-values` and `lvagent read-xml-inventory` return the **declared** text of XML artifacts (`.lvproj`, `.lvlib`, `.lvclass`) at `xml-positional-path` locators. They are read-only: `FILE` and `--case` are opened for reading, nothing is written.

Specification: `docs/research/0247-reading-product-spec.md` (sha256 `19dc367cf0bbcf0fbc7fa25d6488d0fcdf119fb6f0d3377f58d238af57033636`), reviewed CLEAR by #1092. Design authorization: the owner accepted the reading method design in merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`). That section accepts no reader (`protocol.md:188`), so this slice is product code under review, not an accepted reader. #1096 was the first attempt (nothing kept); this is the redo (#1103).

**No LabVIEW behaviour was checked.** No session ran LabVIEW. Reading fidelity against a native reference is an unverified gap (#1092 F6). The tests prove that the tool reproduces declared XML values at supplied locators (850/850 equal to the author inventory for the 8 non-archive cases, 20/20 equal to independent keys) and refuses what it cannot read. It is not a reading benchmark trial, not a score and not a quality measure. Native fields stay `unexecuted`, `save_version` stays `unverified`, `overall_reading` is always `unverified`, and the tool never emits `correct`.

## Reader invocation

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-values FILE --expect-sha256 HEX --locator LOC [--locator LOC ...]
PYTHONPATH=src python3 -B -m lvagent read-xml-inventory FILE --expect-sha256 HEX --case CASE.json
```

Same form as the writer (run from the repository root, no `-I`). Locators: `/Root/Child[n]/.../@Attr`, `/.../text()` or `/.../text()/utf8-sha256`. `[n]` is one-based among same-tag siblings (default 1; the root step takes no index). `text()` is the XML-parsed text (entities decoded, whitespace kept); `utf8-sha256` is the lowercase hex sha256 of that text in UTF-8.

## Reader output

One JSON object, every field always present: `status` (`read`, `refused`, `error`), `reason`, `message`, `command`, `path`, `family`, `sha256`, `size`, `root` (`{tag, attributes: {LVVersion}}`), `version_declaration` (`{attribute, value, authority: "declaration-only"}`), `case` (`{artifact_path, artifact_sha256}` in inventory mode, else `null`), `values`, `native`, `overall_reading`, `gap`, `limits`.

`values` is a list in request order of `{claim_id, locator, found, value, error}`. `claim_id` is `null` in values mode. A locator that resolves to no node, no attribute, or an element without text has `found: false`, `value: null` and an `error`; the exit code stays 0. Refused and error results carry `values: []`.

## Reader exit codes and reasons

| Exit | Status | Reasons |
|---|---|---|
| 0 | `read` | — |
| 1 | `error` | `usage`, `path-not-regular-file`, `locator-invalid`, `case-invalid`, `internal` |
| 2 | `refused` | `original-hash`, `not-well-formed`, `encoding-unsupported`, `case-mismatch`, `unknown-save-version` |
| 3 | `refused` | `unsupported-family` (RSRC magic or extension, `.lvlibp`/compiled, any other extension; the RSRC gap cites `docs/research/poc/delivery.md`); `nested-archive` (reading slice 2 member commands only: the member, or a case chain of more than one link, is itself an archive; `src/lvagent/xmlread.py:26,73`) |

Check order: regular file, family, file hash, case (hash, archive chain), declared encoding, well-formedness, `LVVersion` on the root, locators. A refused or error result never changes any file.

## Decisions on #1092 findings

| Finding | Decision |
|---|---|
| F1 (spec:59 vs the CLI contract) | `locator-invalid` is an `error` with exit 1, like the writer (`ERROR_REASONS` in `src/lvagent/cli.py`, the exit-code table above). The spec's refusal table put it at exit 2; the existing contract wins. `tests/test_read_refusals.py` asserts the exit code and that one invalid locator returns no values at all. A locator is invalid when it lacks one of the three leaf forms, has an index below 1 or on the root, names a root tag other than the file's, or (in a case) has a scheme other than `xml-positional-path`. |
| F2 (fields read from the case) | Inventory mode reads exactly: `artifact.sha256`, `artifact.path` (echoed in `case`, not compared with `FILE`, whose name may differ in a copy), `artifact.archive_member_chain` and each citation's `archive_member_chain` (a non-empty chain gives `case-mismatch`), `reference_inventory[].claim_id`, and `reference_inventory[].citations[].locator.scheme` and `.expression`. It emits one `values` entry per citation. It never reads `atomic_fact` (R7 replaces every `atomic_fact.value` with `"X"` and compares the output). |
| F3 (R4 locator) | R4 uses a locator under the real root: `/Project/Item[999999]/@Name` on the repository project, `/Library/Item[999999]/@Name` on a synthetic library, and on the real `library-specialty.json` artifact when the cache is available. All give `found: false`, not `locator-invalid`. |

## Reader N-table (#1092 F4-F7 and implementation notes)

| Item | Finding | What was done |
|---|---|---|
| F4 | Spec:16 quotes `protocol.md:198` as "reader, run, …"; the file reads "reader implementation, run, …" | Not edited (`docs/research/` is out of scope). This section quotes `protocol.md:188` only for "accepts no reader". Same class as N9 of the writing section |
| F5 | R10 "never skips" vs "skips its cache-dependent half" | R10 is split in two tests. The key-vs-inventory test uses repository files and never skips. The key-vs-artifact test skips as a whole without the cache. R10 runs the unchanged checker, so it cannot detect divergence of the new resolver; R2 and R6 (which compare to `check_xml_keys.resolve` in the test) cover that |
| F6 | `reading_fidelity` for XML slots understates the native reference requirement (`protocol.md:34`, `cases/dev/README.md:29`) | Reading fidelity stays unverified: no native reference exists. Only the declared XML text is compared |
| F7 | Spec:27 cites delivery.md:12 ("Not attempted"); "reading before writing" uncited; "tests/test_cli.py unchanged" is a review check | The RSRC gap cites `docs/research/poc/delivery.md:3,11-12,30-33`, as the spec's refusal table says. `tests/test_cli.py`, `test_refusals.py` and `test_wp1_*.py` are not edited; this is checked by review, not by a test |
| N-a | R7 is tied to `library-specialty.json`, which needs the cache | R7 runs on the repository project original with `project-ppl.json`, so it never skips |
| N-b | The spec has no code for an unreadable case JSON or an element with no text | `case-invalid` (error, exit 1). An existing element without text under `text()` or `text()/utf8-sha256` is `found: false` (`element has no text`), never an invented empty string |
| N-c | `family.detect` is the writing-side classifier | `detect_read` is added. It marks `.lvproj`, `.lvlib` and `.lvclass` readable, keeps RSRC magic and compiled outputs refused and uses a reader-specific RSRC gap text. `detect` is unchanged |
| N-d | Declared encoding other than UTF-8 | Reason `encoding-unsupported` (the writer's reason is `text-encoding-unsupported`; the spec names the former for the reader). It is also returned for a UTF-16/UTF-32 byte-order mark (`FF FE`, `FE FF`, `00 00 FE FF`) or any NUL byte in the first 200 bytes; a UTF-8 BOM is stripped before the declared-encoding match (`src/lvagent/xmlread.py:185-191`) |
| N-e | The two archive cases (203 claims) | Refused with `case-mismatch`; zip members are a later slice |

## Reader tests

`tests/test_read_repo.py` (R1), `test_read_keys.py` (R2, R10), `test_read_refusals.py` (R3), `test_read_values.py` (R4, R7, R8), `test_read_cases.py` (R6), `test_read_cli.py` (R9), with `tests/read_support.py` as the shared helper. R5 is asserted on the results of R1, R3, R4, R6 and R9. Tests that need the prepared cache (R2, R6, the artifact half of R10, one R3 and one R4 test) skip as a whole, with a reason, when `LABVIEW_ENVIRONMENT` is unset; with it set they run. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

# lvagent CLI — writing slice 2

`set-property-text` also accepts `.lvlib` files for one accepted task: WP2, the `NI.Lib.Version` `Type="Str"` text of `Core/ActorFramework/AF Specialty Messages.lvlib` (`1.0.0.0` → `1.1.0.0`). No new flag and no new subcommand. Atomic write, post-write verification, restore, the JSON fields and the native fields are those of slice 1.

Specification: `docs/research/0247-writing-slice2-spec.md` (sha256 `fca763ac613987d1950df0c03f17f7a6c33cd72f0052eb91f5d2f363a9bfd9de`, corrected by #1098, reviewed CLEAR by #1099). Authorization: the owner accepted the writing method in #998, with WP2 added by #1086 (`benchmark/protocol.md:132-161`).

**No LabVIEW behaviour was checked.** No session ran LabVIEW. Whether LabVIEW opens the edited `.lvlib`, what it does with `NI.Lib.Version` `1.1.0.0`, and member-class dependency resolution (`Batch Msg.lvclass`, `Reply Msg.lvclass`) are unverified gaps. The WP2 text key is `proposed-awaiting-separate-check` (`method.json` `WP2-library-version-text` `oracle.text_key_status`); the tests prove offline text fidelity only. Native fields stay `unexecuted`, `save_version` stays `unverified`, `overall_writing` stays `unverified`, and the tool never emits `correct`.

## Slice 2 contract

- **Scope.** After the hash check, a `.lvlib` locator must equal exactly `./Property[@Name='NI.Lib.Version']`; any other locator is refused with `lvlib-scope` (exit 2) and the `family-04` gap text (`method.json` `WP2-library-version-text` `id`, matrix row `family-04` `reason`). Item changes and creation are not expressible.
- **Structure.** Root tag `Library` (no root `Type` is required) with an `LVVersion` attribute (reported, never validated). The locator matches exactly one root-level element and `NI.Lib.Version` occurs exactly once anywhere in the tree (`locator-count` otherwise). The element is a `Property` with `Type="Str"`, no children, and text equal to `OLD`.
- **Text shape (design choice D3, no LabVIEW basis).** `OLD` and `NEW` each match `[0-9]+(\.[0-9]+){3}`; `NEW` differs from `OLD`.
- **Refusal order.** Path, family (exit 3), `--expect-sha256` (`original-hash`, `src/lvagent/cli.py` line 146 before this slice (689a6219); the hash comparison and `original-hash` return are now in `set_property_text`; spec:34 says `:141-144`, #1099 N1), `lvlib-scope`, then structure. A content-dependent refusal is reachable only with the file's own sha256; a changed file with the pinned hash gives `original-hash`.
- **Label.** `accepted_task: "WP2-library-version-text"` only for the pinned original hash `83bd104933f209b839fa8438fbff3e380f6a5ad2e7289e76cb6c38dd1a6287d0`, the WP2 locator, `1.0.0.0` → `1.1.0.0`, and a passed edit and self-check. Any other `.lvlib` edit is `none` with a "no accepted check" coverage text.
- **`changes`.** Unchanged text-span report (D4): `[{offset: 1094, line: 5, removed_hex: "312e302e302e30", inserted_hex: "312e312e302e30"}]`. For a version text the entry spans the whole text, e.g. `1.0.0.0`→`1.1.0.0`; the one differing byte (offset 1096, `30`→`31`) is not reported separately. The test checks it by comparing input and output bytes.
- **Expected output on the pinned original:** sha256 `5c2e4f843a861a18cb8c1257ef9f0b59a269f9ee9e0d484dceb6e510f96b6a92`, 1401 bytes.

## How `verify` receives the family (#1099 N2)

`family.WRITE_SPECS` holds one contract per writable family (`root_tag`, `root_type`, `property_type`, `text_pattern`, `check_old_text`, `tree_locator`). `xmltext.find_property` takes the contract and stores it on the `Target`; `xmltext.verify` and `check_root` read it from `target.spec`. The `verify` signature is unchanged, and a target without a contract defaults to the `.lvproj` contract, so slice 1 behaviour is identical (the WP1 tests pass unchanged). The type is a function of the family, never a flag.

## Slice 2 anchor updates

The spec's `## Anchor updates` are applied by row id in `benchmark/writing/method.json`: `NO_COVERAGE` and the family-04 gap name matrix row `family-04`; the limitations name rows `limitation-missing-runtime` and `limitation-unknown-save-version`; WC1/WM1/WM2, WB1 and family-03 name rows `task-WC1-create-vi`, `task-WM1-diagram-not`, `task-WM2-typedef-cluster`, `task-WB1-source-rebuild` and `family-03`, each by `reason`. WP2 is named by task `WP2-library-version-text` (`id`, `text_contract`, `oracle.text_key_status`) and matrix row `task-WP2-library-version-text`. The acceptance reference for WP2 is #1086 (was #998); the protocol anchor became `benchmark/protocol.md:132-161`. The slice 1 anchors the spec lists as still correct are unchanged.

## Slice 2 tests

`tests/test_wp2_edit.py` covers T10 (exact original edit), T11 (synthetic), T12 (dry run), T13 (refusals; every test passes the file's own sha256 unless it names the pinned hash, #1099 N4), T14 (wrong outputs W1-W5 fail `xmltext.verify`), T15 (slice 1 intact) and T16 (no native claim). `tests/test_refusals.py` T7 now keeps only `.lvclass` in `test_class`. Tests needing the original (`LABVIEW_ENVIRONMENT`, key `:49`; accepted only at sha256 `83bd1049…87d0`) skip as a whole with a reason without it; a skip is not a pass. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

# lvagent CLI — reading slice 2

`lvagent read-xml-member-values` and `lvagent read-xml-member-inventory` return the **declared** XML text at `xml-positional-path` locators from **one zip member** (`.lvproj`, `.lvlib` or `.lvclass`) of a container file. They are read-only and in memory: the container is read once, hashed and parsed from those bytes, and the member is read into memory. Nothing is extracted, no temporary file is created and nothing is written.

Specification: `docs/research/0250-reading-slice2-spec.md` (sha256 `1ce21a945a7090bce53c451519b5c463dd69b7dae38468d617f86c0f0daea333`, corrected by #1118, reviewed CLEAR by #1119). Design authorization: #1086 accepted the reading method design and no reader (`benchmark/protocol.md`, `## Reading method: owner acceptance`), so this slice is product code awaiting its own independent review.

**No LabVIEW behaviour was checked.** No session ran LabVIEW. Reading fidelity against a native reference stays an unverified gap for both archive cases (176 + 27 = 203 claims equal the author inventory; independent checker status is `pending`). Native fields stay `unexecuted`, `save_version` stays `unverified`, `overall_reading` is always `unverified`, and the tool never emits `correct`.

## Member commands

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-member-values CONTAINER --expect-sha256 HEX \
  --member-index N --member-path PATH --expect-member-sha256 HEX --locator LOC [--locator LOC ...]
PYTHONPATH=src python3 -B -m lvagent read-xml-member-inventory CONTAINER --expect-sha256 HEX \
  --expect-member-sha256 HEX --case CASE.json
```

A member is the triple `(member_index, member_path, member_sha256)`; `member_index` is the zero-based position in the zip's entry order. In inventory mode the triple comes from the case's one-link `archive_member_chain`, and the caller still passes `--expect-member-sha256`, which must equal the case's `member_sha256` (`--expect-sha256` must equal its `container_sha256`; `artifact.sha256` must equal the member hash and every citation chain must equal the artifact chain, else `case-mismatch`). A case chain of length 0 is `case-mismatch`; of length > 1 it is `nested-archive`. `container_path` is echoed, not opened.

Check order (first failure wins): container is a regular file, container bytes hashed, container family (`.zip` or `PK\x03\x04` magic, else `container-invalid`), container sha256, case checks, zip central directory, member lookup (index in range, name at the index equals `--member-path`, no second entry with that name), path safety, member kind, member bytes read (bounded), member sha256, then slice 1's checks on the member bytes (declared encoding, well-formedness, `LVVersion`, locators). A leading UTF-8 BOM is stripped by slice 1's code before the encoding check; the member hash covers the BOM.

## Member output

Slice 1's object with these changes: `path`, `sha256` and `size` describe the **container**; `family` is the member's family (`lvproj`, `lvlib`, `lvclass`) once known, `archive` for a nested archive, `zip` or `unknown` for container refusals; `root` and `version_declaration` describe the member; in inventory mode `case` also has `container_sha256` and `member_sha256`. A new field `member` is `{index, path, size, sha256, compress_type, kind}`, `null` until the member bytes are read (`kind` is `xml-text`, `nested-archive` or the refused family). The member commands output the 16 slice 1 fields plus `member` (17), on the usage and `internal` paths too (#1119 N1: `src/lvagent/cli.py` passes `member=True` to `new_result`). The slice 1 commands output exactly the 16 fields and no `member`.

## Member exit codes and reasons

Slice 1's table, plus:

| Exit | Status | New reasons |
|---|---|---|
| 2 | `refused` | `container-invalid` (not a zip, truncated, encrypted member, unsupported compression, corrupt deflate stream: `zlib.error` is mapped here, #1119 N2), `member-missing`, `member-hash`, `member-ambiguous`, `member-path-unsafe`, `member-too-large` (above 16 MiB declared or decompressed) |
| 3 | `refused` | `nested-archive` (member name ends `.zip`/`.lvlibp`/`.llb` or its bytes start `PK\x03\x04`; a case chain of more than one link), `unsupported-family` (non-XML member, RSRC magic) |

`nested-archive` widens exit 3 (a contract change from slice 1, which gave exit 3 to `unsupported-family` only): `xmlread._finish` maps both reasons through `UNSUPPORTED_REASONS`. Slice 1 never emits `nested-archive`, so its behaviour is unchanged, and slice 1 commands still refuse a case with a member chain (`case-mismatch`).

## Reading slice 2 limits and tests

One-link chains of XML text members only; nested archives, binary members, `.lvlibp`, tar and 7z are refused. The NUL rule of `member-path-unsafe` cannot be reached through `zipfile` names and the backslash case holds on POSIX only; both stay as defence. The 16 MiB bound is a design choice. Tests: `tests/test_read_member_cases.py` (S1-S3), `test_read_member_keys.py` (S4-S5), `test_read_member_values.py` (S6, S14, success paths of S15/S16), `test_read_member_refusals.py` (S7-S13, #1119 N1 and N2), `test_read_member_cli.py` (S17); S18 is the unchanged `tests/test_read_refusals.py` `test_case_with_an_archive_chain`. S1-S5 skip as a whole without `LABVIEW_ENVIRONMENT`; the others build small zips with `zipfile` and never skip. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

# lvagent CLI — reading slice 3

`lvagent read-xml-outline` (a `.lvproj`, `.lvlib` or `.lvclass` file) and `lvagent read-xml-member-outline` (one member of a zip container, addressed as in slice 2) list **every addressable declared value** of one XML artifact with the exact locator of each, so that an agent that has never seen the file can choose locators and then read or cite them with slices 1-2. They are read-only and in memory, like slices 1-2. The outline lists values; being listed says nothing about which values matter or are correct.

Specification: `docs/research/0253-reading-slice3-spec.md` (sha256 `7cec3e6dd4ee4ebf251bedc5ca301bf73065f95e91b58e177884b2a01f6b9ee5`, reviewed CLEAR by #1128, wording corrections M1, L1-L3, I3 applied in code and tests). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review.

**No LabVIEW behaviour was checked.** No session ran LabVIEW. Reading fidelity against a native reference stays an unverified gap. Native fields stay `unexecuted`, `save_version` stays `unverified`, `overall_reading` is always `unverified`, and the tool never emits `correct`.

## Outline commands

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-outline FILE --expect-sha256 HEX [--offset N] [--limit N]
PYTHONPATH=src python3 -B -m lvagent read-xml-member-outline CONTAINER --expect-sha256 HEX \
  --member-index N --member-path PATH --expect-member-sha256 HEX [--offset N] [--limit N]
```

There is no `--case` and no `--locator`; either is `usage` (exit 1). `--offset` is an integer of at least 0 (default 0), `--limit` an integer from 1 to 1000 (default 200); anything else is `usage`. The checks before the outline are slice 1's (file) and slice 2's (member), unchanged and in the same order: `xmlread.read_xml` and `xmlmember.read_member` take an optional `finish_read(result, data)` callable that replaces the final locator step, and `xmlread.parse_xml_bytes` is the shared parse step (encoding, well-formedness, `LVVersion`). The outline commands add no refusal reason; every refusal has `outline: null`, also on the usage and `internal` paths.

## Outline output

Slice 1's object with `values` always `[]`, `case` always `null` and a new field `outline` (`null` unless `status` is `read`): the 16 slice 1 fields plus `outline` (17) for `read-xml-outline`, plus `member` as well (18) for `read-xml-member-outline`. `limits` is slice 1's text followed by a sentence saying that being listed says nothing about which values matter. `outline` has the keys, in this order, `total_entries`, `offset`, `limit`, `returned`, `next_offset` (`null` after the last page), `value_limit` (128), `preview_length` (40), `long_values`, `omitted` (`whitespace_text`, `tail_text`, `unaddressable_attribute`, `unaddressable_element`) and `entries`.

Entries are in pre-order document order: the attributes of an element in source order, then its `text()`, then its children. A locator is `/Root/Tag[n]/.../@Attr` or `/.../text()`, with the one-based index always written for every element below the root. A value of at most 128 code points is `{"locator", "value"}`. A longer one is `{"locator", "value": null, "length", "preview" (first 40 code points), "utf8_sha256", "fingerprint_locator"}`; `fingerprint_locator` is the locator plus `/utf8-sha256` for text and `null` for an attribute. The full value is read by passing the entry's `locator` to `read-xml-values` / `read-xml-member-values`. Whitespace-only text on an element with children, empty text, comments, processing instructions and tail text are not listed (the first and the tail text are counted in `omitted`); names that slice 1's locator grammar cannot address (for example namespaced ones) are counted in `omitted` and never emitted. An offset at or beyond `total_entries` is an empty page, not an error.

## Reading slice 3 limits and tests

The value limit 128 and preview length 40 are design choices tuned on the ten development artifacts. The outline is not the claim inventory: 866 of its 1919 entries over those artifacts are not cited by any case. Locator length is unbounded and files are read whole, as in slice 1. A subtree filter exists since reading slice 4 (`--under`, below); no search or tag filter exists. Tests: `tests/test_read_outline_cases.py` (O1-O6 and the [env] part of O8), `test_read_outline_values.py` (O7-O10), `test_read_outline_refusals.py` (O11-O12), `test_read_outline_cli.py` (O13) and the added assertions of `test_read_member_keys.py` (O14). O1-O6 and the [env] part of O8 skip as a whole without `LABVIEW_ENVIRONMENT`; the others never skip. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

# lvagent CLI — reading slice 4

`--under LOCATOR-PREFIX` on `read-xml-outline` and `read-xml-member-outline` lists only the entries inside one element's subtree, with slice 3's entries, order, paging and checks. Spec: `docs/research/0256-reading-slice4-spec.md`. No LabVIEW was run: the filter reproduces slice 3's entries at a prefix; it says nothing about which values matter or are correct, and reading fidelity against a native reference stays unverified.

```sh
PYTHONPATH=src python3 -B -m lvagent read-xml-outline FILE --expect-sha256 HEX [--under PREFIX] [--offset N] [--limit N]
PYTHONPATH=src python3 -B -m lvagent read-xml-member-outline CONTAINER --expect-sha256 HEX \
  --member-index N --member-path PATH --expect-member-sha256 HEX [--under PREFIX] [--offset N] [--limit N]
```

## Prefix

A prefix names one element in the canonical form of slice 3's locators: `/Root` followed by `/Tag[n]` steps. The root takes no index; every other step writes its one-based index (1 to 9 ASCII digits, no leading zero, no `[0]`), also `[1]`. `/Project/Item` (no index) is refused, not read as `Item[1]`. A prefix has no leaf (`/@Attr`, `/text()`, `/text()/utf8-sha256` are refused), no trailing slash and no whitespace, and its root tag must be the artifact's. The prefix is parsed with `xmlread.STEP` and then compared as a whole string with its re-rendered canonical form, so a final newline or a non-ASCII digit is refused. Selection is by element (`xmlread.find_element`), never by string prefix: `/R/Item[1]` does not match `Item[10]`.

## Output and refusals

The outline is slice 3's walk started at that element: its own attributes and `text()` first, then its children in document order; a locator is the locator of the same entry in the full outline. `outline` has slice 3's keys plus `under` (the prefix as given) after `limit`, only when `--under` is given; without the option the output is byte-identical to slice 3. `total_entries`, paging, `long_values` and `omitted` describe the subtree (the tail text of the prefix element itself is not counted). An existing element with nothing to list is a successful empty outline; an offset at or beyond `total_entries` is an empty page.

The prefix is checked after slice 1's and slice 2's checks and the parse step, so a wrong hash, an unsupported family or a malformed file is reported before an invalid prefix. An invalid prefix is `locator-invalid` (exit 1, the message names the rule). A valid prefix naming no element is the new reason `under-not-found` (exit 2, status `refused`; the message names the step and the number of such children); `outline` is `null` on both. `--under` without a value, `--case` and `--locator` are `usage` (exit 1). There is no tag filter and no search.

## Reading slice 4 limits and tests

Choosing a prefix still needs a page of the full outline to learn locators; several subtrees need several calls. Tests: `tests/test_read_outline_under_cases.py` (U1-U7, U10, U12; skip as a whole without `LABVIEW_ENVIRONMENT`), `test_read_outline_under_values.py` (U3, U6, U7, U10-U12 on synthetic input), `test_read_outline_under_refusals.py` (U8, U9), `test_read_outline_under_cli.py` (U13, U15) and the added no-native-claim assertions of slice 3's tests (U14). Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 5: binary RSRC inventory

Spec: `docs/research/0259-reading-slice5-spec.md` (sha256 `bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3`). No LabVIEW was run: nothing here says what a block, a string or a version means in LabVIEW, and `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`.

```
PYTHONPATH=src python3 -B -m lvagent read-rsrc-inventory FILE --expect-sha256 HEX [--offset N] [--limit N]
```

`FILE` is a `.vi`, `.vim` or `.ctl` file (extension, case-insensitive). The file is opened for reading only, read once into memory, never written, no temporary file; the command makes no network call and imports no pylavi, pylabview or research parser. `--offset` (integer from 0, default 0) and `--limit` (1 to 1000, default 200) page the string list only. `--case`, `--locator`, `--under`, `--member-*` and any unknown option are `usage` (exit 1).

Checks, in order (the first failing one decides): arguments (`usage`); `os.lstat` not a regular file (`path-not-regular-file`, symlinks refused); more than 16 MiB (`file-too-large`, `size` set, `sha256` `null`); family from `family.detect_rsrc_read` (`unsupported-family`, exit 3, with `gap`); `sha256` against `--expect-sha256` (`original-hash`); then the container (below).

### Output

The slice 1 object with a 17th field `rsrc`, `null` unless `status` is `read`; `values` is `[]`, `case` `null`, `version_declaration.attribute` `null`. `rsrc` has, in order:

- `container`: `file_type`, `creator`, `format_version`, `data_offset`, `data_size`, `metadata_offset`, `metadata_size`, `trailing_bytes`, `type_count`, `block_count`.
- `save_versions`: `declarations` (every `LVSR` and `vers` block with 4 or more bytes: `source`, `id`, `offset`, `raw_hex`, `decoded`), `distinct_raw_hex` and a `note`. The two sources may differ in one file (151 of 451 measured files) and none is chosen: there is no "the save version" and no agreement flag. `decoded` follows pylavi's nibble layout and is not an NI specification; `raw_hex` is what the file holds.
- `blocks`: every block in table order with `type`, `id`, `offset` (first payload byte), `length` and `sha256` of the payload; at most 1024.
- `strings`: the paged list of clear-text strings found by a **byte scan**: `total_entries`, `offset`, `limit`, `returned`, `next_offset`, `value_limit` (128), `preview_length` (40), `long_values`, `omitted` (`strg_unusable`, `non_ascii_candidates`) and `entries` (`block`, `id`, `offset`, `length`, `rule`, `text`; a text over 128 characters is `text: null` with `preview` and `utf8_sha256`). Rule `pascal-scan` (blocks `LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL`): a length byte of 4 or more followed by that many bytes in `0x20..0x7E`. Rule `u32-text` (`STRG`): a big-endian UInt32 length and that many strict UTF-8 bytes. A string is not a resolved dependency, a library or class membership or a call, and the list is not known to be complete.

### Reasons

New reasons, all exit 2 (`status` `refused`, `rsrc` `null`), in check order: `file-too-large`, `rsrc-truncated` (under 32 bytes), `rsrc-bad-magic` (not `RSRC 0D 0A`), `rsrc-unknown-version` (format version not 3), `rsrc-bounds` (header and metadata offsets, sizes or the header copy), `rsrc-table` (metadata header, type list or resource tables), `rsrc-block-range` (a block outside the data section), `rsrc-block-limit` (over 1024 blocks in all type tables, checked before any block entry is read), `rsrc-block-overlap` (the byte ranges `[loc, loc + 4 + length)` of two table entries share or overlap bytes; checked after every entry passed `rsrc-block-range` and before any payload is hashed; correction of slice 6, spec `0262-reading-slice6-spec.md`). `usage`, `path-not-regular-file`, `unsupported-family` and `original-hash` keep their slice 1 meaning. An unusual save version, an unknown `file_type`, duplicate `(type, id)`, trailing bytes and a short `LVSR`/`vers` are not refusals. The XML reasons do not occur.

`family.detect_rsrc_read` is an addition: `detect`, `detect_read`, `RSRC_READ_GAP` and every `read-xml-*` refusal were not changed by this slice (the `RSRC_READ_GAP` text was reworded when the VI edit commands were added).

### Reading slice 5 limits and tests

Archive and `.llb` member mode, other RSRC extensions (`.vit`, `.ctt`, `.llb`, `.gbl`, `.glb`), heap, diagram, connector pane and type decoding are not read. Unverified: what any string or version means in LabVIEW, completeness of the string list, strings shorter than 4 characters or with bytes of `0x80` and above (counted in `non_ascii_candidates`, not emitted), behaviour on corrupt but structurally valid files beyond the refusal controls. Work is bounded by the file: at most `data_size` (at most 16 MiB) payload bytes are hashed once more after the whole-file hash, the string scan is linear in the block size and only the requested page of strings is built (slice 6 corrections; the earlier wording that no byte is hashed twice was false, #1172 finding 3). Tests: `tests/test_read_rsrc_cases.py` (V1, V2 on the owner VIs; V3-V6b, V10b skip as a whole without `LABVIEW_ENVIRONMENT` or pylavi in the cache), `test_read_rsrc_refusals.py` (V7, V8), `test_read_rsrc_cli.py` (V9-V14), helpers in `tests/rsrc_support.py`. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 6: binary RSRC compare

Spec: `docs/research/0262-reading-slice6-spec.md` (sha256 `57b8c89a46fa13fa2a8bbc7eec66973800c9c56480f9de6328f369e6e471fd59`). No LabVIEW was run: the command says which resources and bytes of two files differ, **not what a difference means**; a difference is not known to be a diagram change, and saving alone may change bytes. `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`.

```
PYTHONPATH=src python3 -B -m lvagent read-rsrc-compare LEFT RIGHT --expect-left-sha256 HEX --expect-right-sha256 HEX [--offset N] [--limit N]
```

`LEFT` and `RIGHT` are `.vi`, `.vim` or `.ctl` files, each opened for reading only and read once into memory (at most 16 MiB each), never written, no temporary file, no network call. `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page the resource list only; the sides, `whole_file` and `summary` are complete on every page. `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*` and any unknown option are `usage` (exit 1).

Checks, in order: arguments (`usage`); each side in turn, LEFT first, the slice 5 steps (`path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`); when LEFT is refused RIGHT is not touched; only when both sides passed, so after **both** expected hashes, the container of LEFT and then of RIGHT (`rsrc-*` reasons of slice 5 including `rsrc-block-overlap`). A refusal keeps the slice 5 reason and exit code, prefixes the message with `left: ` or `right: ` and sets the top-level `path`, `family`, `sha256`, `size` and `gap` to the refused side. The comparison itself has no refusal: the same path twice, identical files, files of different `file_type` or save version, a repeated `(type, id)` and trailing bytes are all compared. Exit 0 whatever the comparison says.

### Output

The slice 5 17-field object; `path`, `sha256` and `size` are `null` on success (each side's are in `rsrc.compare`), `rsrc` is `{"compare": {...}}` with, in order:

- `left`, `right`: `path`, `size`, `sha256`, `container` and `save_versions` as in slice 5 (no side is "the" save version).
- `same_file`: the two paths are the same file (`os.path.samestat`).
- `whole_file`: `identical`, `first_difference` (zero-based file offset, `null` when identical), `differing_bytes` (positional count, the length difference counted).
- `summary`: `left_blocks`, `right_blocks`, `both`, `equal`, `different`, `left_only`, `right_only`, `changed`, `changed_types`.
- `note`: `differing_bytes` is a positional count, not a count of edits (shifted data counts as many bytes).
- `resources`: `total_entries`, `offset`, `limit`, `returned`, `next_offset` and `entries`, sorted by `(type, id, occurrence)`; `occurrence` is the position among the blocks of the same `(type, id)` in the file's own table order. Each entry has `type`, `id`, `occurrence`, `state` (`equal`, `different`, `left_only`, `right_only`), `left` and `right` (`null` or `offset`, `length`, `sha256` of the payload) and, for `different`, `first_difference` and `differing_bytes` relative to the payload.

Not compared: heap content (no decompression), resource names and the container metadata, strings. A change only in a name or the metadata looks like no difference at resource level (`whole_file` shows it).

### Reading slice 6 limits and tests

Unverified: what any difference means in LabVIEW, whether serialization churn (`BDPW`, `HIST`, `LVSR` change in every logic pair) is separated from an edit, occurrence matching on real data (no repeated `(type, id)` exists in the 451 measured files), member and archive mode. Tests: `tests/test_read_rsrc_compare_cases.py` (C1-C3, C9, C10, C16 on the owner pairs and synthetic bytes; C4, C5 skip as a whole without `LABVIEW_ENVIRONMENT` or pylavi in the cache), `test_read_rsrc_compare_refusals.py` (C6-C8), `test_read_rsrc_compare_cli.py` (C11-C15), helpers in `tests/rsrc_support.py`. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 7: binary RSRC inventory of a zip member

Spec: `docs/research/0264-reading-slice7-spec.md` (sha256 `2c5ef1043c52524ef134a3e2fdbfaee89f49225b851d26560d70df38d8692d95`). No LabVIEW was run: nothing here says what a block, a string or a save version means in LabVIEW, and `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`. The command exists because the only VIs of the corpus saved below 20.0 are zip members (66 of 208 `.vi/.ctl/.vim` members: `LVSR` 13.0 to 16.0); that reads five more `LVSR` majors from one source and does **not** establish "all LabVIEW versions".

```
PYTHONPATH=src python3 -B -m lvagent read-rsrc-member-inventory CONTAINER --expect-sha256 HEX --member-index N --member-path PATH --expect-member-sha256 HEX [--offset N] [--limit N]
```

The container is a zip when its extension is `.zip` or its first four bytes are `PK\x03\x04` (slice 2's rule: `zipfile` decides, the extension does not). It is opened read-only, read once into memory, hashed and parsed from those bytes; the member is read into memory (`zipfile` over `BytesIO`, at most 16 MiB). Nothing is extracted or written, no temporary file, no network call, no pylavi, pylabview or research parser. `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page the string list only. `--case`, `--locator`, `--under` and any unknown option are `usage` (exit 1): no `--case` mode exists because none of the 211 `archive_member_chain` members of `benchmark/cases/` is a `.vi/.ctl/.vim`. A nested archive is not read; a real LLB (RSRC bytes) is `container-invalid`, and a container named `.llb` is not special (zip bytes under it read like any zip). Members named `.llb`, `.lvlibp` or `.zip` are `nested-archive`.

Checks, in order (the first failing one decides): arguments (`usage`); `os.lstat` of the container (`path-not-regular-file`); container read and hashed; container family (`container-invalid`, `family` `unknown`); container `sha256` (`original-hash`); central directory (`container-invalid`); member lookup (`member-missing`, `member-ambiguous`); name safety (`member-path-unsafe`); name ending `.zip`, `.lvlibp` or `.llb` (`nested-archive`, exit 3, `family` `archive`); the member **name** (`family.detect_rsrc_read(name, b"", member=True)`): not `.vi`, `.vim` or `.ctl` (case-insensitive) is `unsupported-family` (exit 3, with `gap`) **before any member byte is read**; the bounded read (encrypted or corrupt stream is `container-invalid`, above 16 MiB is `member-too-large`); member bytes starting `PK\x03\x04` (`nested-archive`, `member.kind` `nested-archive`); member `sha256` against `--expect-member-sha256` (`member-hash`); then the slice 5 and 6 container checks on the member bytes (`rsrc-*` reasons including `rsrc-block-overlap`, text unchanged). No reason is new.

### Output

The slice 5 object with the slice 2 `member` field: **18 fields** (the 16 of slice 1 plus `member` and `rsrc`, in that order). `path`, `sha256` and `size` describe the **container**. `member` is `{index, path, size, sha256, compress_type, kind}` and is `null` until the member bytes are read; `kind` is `rsrc-binary` or `nested-archive`. `family` is `rsrc-binary` only once the member bytes are read (an `rsrc-*` refusal, `member-hash` or a read): `member-too-large` and an encrypted or corrupt member give `family` `zip`, a container refusal `zip` or `unknown`, a nested archive `archive`, and `unsupported-family` the family of the name (`rsrc-binary` for `.vit`, `.ctt`, `.gbl`, `.glb`; `unknown` for `.mnu`, extension-less names and other names; `lvlib`, `lvproj`, `lvclass`; `compiled`). `rsrc` is slice 5's object (`container`, `save_versions`, `blocks`, `strings`) and `null` unless `status` is `read`; it equals what `read-rsrc-inventory` returns for the same bytes written to a file. Every offset in `rsrc` is a byte offset and **offsets are inside the member** (the decompressed bytes that `member.sha256` identifies), not inside the container file. Output size at the default limit was at most 45,542 bytes on the 208 corpus members.

### Reasons

Slice 2 and slice 5 reasons and exit codes are reused. `unsupported-family` means something else here than in `read-xml-member-*`: the member **name** is not `.vi`, `.vim` or `.ctl`, and the three `gap` texts name `read-rsrc-member-inventory` (RSRC and compiled or unknown names) or `read-xml-member-values`, `-inventory` and `-outline` (XML families). For `read-xml-member-*` an RSRC member stays `unsupported-family` with `family` `rsrc-binary` and the unchanged gap text (the row in "Member exit codes and reasons" is not changed). A wrong `--expect-member-sha256` on a name that is refused by name does not matter.

### Reading slice 7 limits and tests

Work is bounded by the member: at most 16 MiB of member bytes are hashed once, then each block payload once (at most `data_size` bytes, hashed once more after the member hash); the string scan is linear and only the requested page of strings is built. Unverified (spec `## Gaps`): what any string, block or save version means in LabVIEW; that a VI saved by LabVIEW 13.0 to 19.x opens or runs; corpus bias (66 members below 20.0, all from three zips of one repository, none of 17.x to 19.x, none below 13.0); `.llb`, `.lvlibp` and nested archives (no `.llb` in the corpus); other RSRC names (`.vit`, `.ctt`, `.gbl`, `.glb`, `.mnu`); compare of two members; no size bound on the container itself (`xmlmember.py` reads it whole; measured only on 22.8 MB); zip64, a central directory that disagrees with the local headers and non-ASCII member names. Tests: `tests/test_read_rsrc_member_cases.py` (M1, M2, M9 [fix]; M14-M19 skip as a whole without `LABVIEW_ENVIRONMENT`, a container that differs from the spec's table, or, for M15, pylavi in the cache), `test_read_rsrc_member_refusals.py` (M3-M7), `test_read_rsrc_member_cli.py` (M8, M10-M13), helpers in `tests/rsrc_support.py`. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 8: declared-reference index

Spec: `docs/research/0266-reading-slice8-spec.md` (sha256 `10d775c049e211f9a3eb7b5233e5e14c28f46d0b5fb170221f75f416cb0ab00c`, independent review #1193 VERDICT CLEAR). No LabVIEW was run: a hit is a **declared string**, never a resolved dependency, a callee identity, a class or library membership, a load order or the effect of a change, and `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`. "No hit" says only that this scan found no equal string in these files. The reading-method design is owner-accepted but accepts no reader: the command stays unreviewed product code until the owner decides.

```
PYTHONPATH=src python3 -B -m lvagent find-declared-references NAME --manifest PATH [--ignore-case] [--offset N] [--limit N]
```

`NAME` is 1 to 128 characters, none of `/`, `\` or a control character (`U+0000` to `U+001F`, `U+007F`); otherwise `usage`. A `:` is allowed: a NAME with `:` can only equal a whole `@Name`. `--manifest PATH` is a regular file (symlinks refused) of at most 4,194,304 bytes, UTF-8 JSON (a leading BOM is tolerated), exactly `{"files": [{"path": STR, "sha256": 64 hex}, ...]}` with 1 to 2000 entries and no other key. `path` is used as given (no resolution, no glob; relative to the working directory) and echoed unchanged; hex case is not significant; two entries with the same path string, or two paths that are the same file, are `manifest-invalid`, and so is a key repeated within one JSON object at any level (two `"files"` keys, or a repeated `"path"` or `"sha256"` in an entry; carried correction S1 of the slice 9 spec, exit 1 like every `manifest-invalid`). `--ignore-case` folds ASCII `A-Z` on both sides. `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page the **hit list** only. `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*`, any unknown option and an extra positional are `usage`. Every file is opened with `open(path, "rb")`, read once into memory and never written; no temporary file, no network call, no pylavi, pylabview or `inspect_vi`.

### Match rules

A string **equals** NAME (never a substring, never a path match). Only `<Item>` elements are looked at, at any depth, in document order.

| rule | applies to | holds when |
|---|---|---|
| `name` | `Item/@Name` | the whole value equals NAME |
| `name-segment` | `Item/@Name` | the value contains `:` and one of its `:`-separated segments equals NAME |
| `url-basename` | `Item/@URL` | the text after the last `/` equals NAME (the whole value without `/`; `\` is not a separator) |
| `pascal-scan` | `LIvi`, `LIbd`, `LIfp`, `LIBN`, `TITL` payloads | a slice 5 Pascal string equals NAME (bytes, after the fold) |
| `u32-text` | `STRG` payload | the slice 5 `STRG` text equals NAME |

One `Item` is one hit and lists every rule that holds (table order). `Property` values (such as `NI.Lib.ContainingLib`), comments, `Bin` text, `VITS`, `VINS`, heap blocks and strings under 4 characters are not searched. Case: the default is case-sensitive; `--ignore-case` folds **ASCII `A-Z` only** (`Ä` and `ä` stay different; no `str.casefold`). Non-ASCII NAME (#1193 F2): it can match XML text (`Item` attributes) and `STRG` text (`u32-text` decodes UTF-8) when the text is equal, and never a `pascal-scan` string (a Pascal string is ASCII by the slice 5 rule); the result still says `status` `read`.

### Checks, in order

The first failing check decides; nothing is hashed or parsed after it. 1. Arguments and NAME shape (`usage`). 2. Manifest: `lstat` regular, size, read, UTF-8, JSON shape, entry shape, duplicate path strings (`manifest-invalid`), then the count (`too-many-files`, so 2001 **distinct** paths; 2001 copies of one path are `manifest-invalid`). 3. Stat pass, manifest order, no file opened: every file is `lstat`-ed (`path-not-regular-file`), its size checked (`file-too-large`) and compared with the earlier files (`manifest-invalid` for the same file); only after every file passed does the running total of sizes decide (`total-too-large`, at the file where it first exceeds 134,217,728; so nine 16 MiB files followed by a missing tenth are refused as `path-not-regular-file` at the tenth). 4. Hash pass, manifest order: read, sha256, family (`unsupported-family`), compare with the manifest hash (`original-hash`); **every input is read and hashed before any parse**. 5. Parse pass, manifest order: XML by the slice 1 parser (`encoding-unsupported`, `not-well-formed`, `unknown-save-version`), RSRC by the slice 5 parser (the eight `rsrc-*` reasons); a file is scanned right after its own parse. Any file that cannot be read refuses the whole command (first failure in manifest order wins); there is no partial index.

### Output

The slice 1 object with a 17th field `references`: `family`, `sha256`, `size` and `path` are `null` on success, `values` is `[]`, `case` is `null`. On a refusal `path` is the path of the failing file (the manifest for a manifest reason), `sha256` and `size` are set when known, a file reason's message starts `files[<i>]: ` (zero-based manifest position) and `references` is `null`. `references` has, in order: `name`, `ignore_case`, `rules`, `manifest` (`path`, `sha256`, `size`, `files`), `summary` (`files`, `bytes`, `by_family` with all four keys `lvproj`, `lvlib`, `lvclass`, `rsrc-binary`, `files_with_hits`, `hits`, `xml_hits`, `rsrc_hits`), `files` (every file with a hit, manifest order, complete on every page), `hits` (`total_entries`, `offset`, `limit`, `returned`, `next_offset`, `entries`) and `note` ("declared strings, not resolved dependencies"). An XML entry has `file_index`, `path`, `family`, `kind` `xml-item`, `locator` (the slice 3 outline locator of the `Item`: `read-xml-outline --under LOCATOR` continues from it), `rules`, `item_type`, `name`, `name_preview`, `name_utf8_sha256`, `url`, `url_preview`, `url_utf8_sha256` (a value over 128 characters is `null` with a 40-character preview and the sha256 of its UTF-8 bytes; an absent attribute is `null` with `null` fingerprints). An RSRC entry has `file_index`, `path`, `family` `rsrc-binary`, `kind` `rsrc-string`, `block`, `id`, `offset` (file offset of the first text byte), `length`, `rule`, `text`. Hits are in manifest order, then document order (XML) or table order and increasing offset (RSRC). Hits are counted always and built only for the requested page.

### Exit codes and reasons

| exit | `status` | reasons |
|---|---|---|
| 0 | `read` | (hits or none) |
| 1 | `error` | `usage`, `path-not-regular-file`, `manifest-invalid` (new), `internal` |
| 2 | `refused` | `too-many-files` (new), `total-too-large` (new), `file-too-large`, `original-hash`, `not-well-formed`, `encoding-unsupported`, `unknown-save-version`, and the eight slice 5 `rsrc-*` reasons |
| 3 | `refused` | `unsupported-family` |

`unsupported-family`: an extension other than `.vi .vim .ctl .lvproj .lvlib .lvclass`, or an XML-extension file that starts with `RSRC`; the `gap` names the supported extensions and says zip members and other RSRC extensions are not read (`family.detect_index`; `detect`, `detect_read`, `detect_rsrc_read` are unchanged). `internal`: any exception inside the command gives `error`/`internal`, `path` the manifest, the 17-field object, no traceback. The `usage` message of an unknown command now lists `find-declared-references` at the end of the valid commands; every other output of slices 1-7 is byte-identical.

### Reading slice 8 limits and tests

Bounds: 2000 files, 134,217,728 total bytes, 16 MiB per file, 4 MiB manifest, no bound on hits (paged). Measured on the 480-file Actor Framework checkout (7,873,984 bytes): 0.13 s end to end, 108,758 bytes of stdout at the default page. Unverified (spec `## Gaps`): what any declared string means in LabVIEW; corpus bias (one framework and ten repository fixtures; no `vilib`/`user.lib` or LLB-member URLs outside the 0134 project, no Windows `\` separators, no non-ASCII names, no very long files); blind spots by design (`VITS`, which held 198 of 1,233 raw occurrences of the seven measured names, `VINS`, the heap, `Property` and `Bin` text, strings under 4 characters, non-ASCII binary strings); whole-command refusal (one unreadable file blocks the index; the choice is open for the reviewer); `url-basename` splits on `/` only; zip members, `.llb`, `.lvlibp` and the container size bound are out of scope; no path-existence lookup; the 32,767-character Windows command-line limit behind the manifest design is general knowledge, not measured. Tests: `tests/test_read_refs_cases.py` (R1-R7, R16-R18, F2, F3; never skip), `test_read_refs_refusals.py` (R8-R15, F1, F4; never skip, the 8 x 16 MiB case uses sparse files, takes about a second and has no skip switch), `test_read_refs_corpus.py` (R19-R21; skip as a whole without `LABVIEW_ENVIRONMENT`, R20 also without pylavi in the cache), helpers in `tests/refs_support.py` and `tests/rsrc_support.py`. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 9: binary heap tree

Spec: `docs/research/0270-reading-slice9-spec.md` (sha256 `aefd2309f7168d0cfeaecfcfc91057ddbae1a0b0252e59550e77fbc96dab923b`, independent review #1209 VERDICT CLEAR). No LabVIEW was run: the tree lists **framed heap entries** (offsets, tag ids, attributes, raw body bytes). Names are labels taken from pylabview `5f20e23d` (`LVheap.py`, sha256 `379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0`), not verified LabVIEW names; no tag, class, attribute or body is interpreted (no primitive, wire, type or behaviour is claimed, a body is never decoded), `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`. "Block diagram heap" for `BDHb` and "front panel heap" for `FPHb` are the pinned parser's naming, not a verified LabVIEW fact.

```
PYTHONPATH=src python3 -B -m lvagent read-heap-tree FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--offset N] [--limit N]
```

`FILE` is a `.vi`, `.vim` or `.ctl` (slice 5's `detect_rsrc_read`). `--heap` is required and exact: `BDHb` or `FPHb`; `bdhb`, `BDHc`, `""` and anything else is `usage`. One heap per call; the block of that type must be unique. `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page the **entry list only**; every other field is complete on every page. `--case`, `--locator`, `--under`, `--member-*`, any unknown option and a missing or malformed `--expect-sha256` are `usage` (exit 1; the file is not opened). The file is opened for reading, read once into memory, never written; no temporary file, no network call; `src/` imports no pylavi, pylabview or `inspect_vi`, and `zlib` only in `heapread.py` (and the existing `xmlmember.py`).

### Check order

The first failing check decides. 1. Arguments (`usage`). 2. `lstat` (`path-not-regular-file`). 3. Size over 16 MiB (`file-too-large`, before any read). 4. Read and hash. 5. Family (`unsupported-family`, exit 3, slice 5's `gap` text, which names `read-rsrc-inventory`). 6. Hash (`original-hash`). 7. Container (`rsrc-*` of slice 5). 8. Block selection (`heap-block-missing`, `heap-block-ambiguous`). 9. Payload: under 6 bytes, zlib error, an incomplete stream, bytes after the stream or a length that differs from the declared size (`heap-decompression`); declared size above 16,777,216 (`heap-too-large`, checked before any decompression; decompression is capped at declared + 1 bytes). 10. One framing pass over the decompressed bytes. 11. The page is built from the framed entries.

### Output and the offset convention

The slice 1 object with a 17th field `heap` (`null` unless `status` is `read`); `values` is `[]`, `case` `null`. `heap` has, in order: `selected`, `block` (`type`, `id`, `offset`, `length`), `save_versions` (slice 5's object), `compression` (`algorithm`, `declared_size`, `compressed_length`), `framing` (`heap_bytes`, `heap_sha256`, `entries`, `end_offset`, `max_depth`, `attribute_pairs`, `extended_tag_entries`, `size_spec_counts`, `balanced`, `offset_convention`), `names` (`source` `pylabview 5f20e23d`, `source_file`, `source_sha256`, `unnamed_entries`, `note`) and `entries` (`total_entries`, `offset`, `limit`, `returned`, `next_offset`, `value_limit` 128, `preview_length` 40, `entries`). **Offset convention:** every `offset`, `end`, body `offset` and `entry_offset` is a decimal position in the **decompressed heap including its 4-byte length prefix**; the first entry is at 4. These are not file offsets (`block.offset` is the file offset of the first payload byte after the 4-byte declared-size word). An entry has `index`, `offset`, `end`, `depth`, `scope` (`open`, `leaf`, `close`), `tag` (signed; the raw 10-bit field minus 31, or the signed UInt32 after the header when the field is 1023), `tag_form` (`compact` or `extended`), `name` and `name_source` (`null` when the tag is unnamed in its context; a `close` takes its `open`'s name; the identifier is the source's, such as `OF__root`), `size_spec`, `attributes` (stored order, repeated ids kept: `id`, `value`, `name` for ids -2 to -7, `value_name` for id -2 only), `inline_bool` (`false` for `size_spec` 0, `true` for 7, else `null`) and `body` (`null` for `size_spec` 0 and 7, else `offset`, `length` and `hex`; over 128 bytes `hex` is `null` and `preview_hex` (40 bytes) and `sha256` are given). Offsets are positions in the heap, not LabVIEW object identities.

The `limits` words: "No LabVIEW was run. The tree lists framed heap entries: offsets, tag ids, attributes and raw body bytes. Names are labels taken from pylabview 5f20e23d, not verified LabVIEW names. No tag, class, attribute or body is interpreted: no primitive, wire, type or behaviour is claimed, and a body is not decoded." Tests assert `raw body bytes`, `not verified LabVIEW names` and `no primitive`.

### Exit codes and reasons

| exit | `status` | reasons |
|---|---|---|
| 0 | `read` | |
| 1 | `error` | `usage`, `path-not-regular-file`, `internal` |
| 2 | `refused` | `file-too-large`, `original-hash`, the eight slice 5 `rsrc-*` reasons, and the ten new reasons below |
| 3 | `refused` | `unsupported-family` |

New reasons (all exit 2, `heap` `null`, the message carries the heap type and, where it exists, `entry_offset`): `heap-block-missing` (no block of the selected type), `heap-block-ambiguous` (two or more), `heap-decompression` (see check 9), `heap-too-large` (declared size above 16,777,216), `heap-length-prefix` (the inner UInt32 at offset 0 is not `heap_bytes - 4`), `heap-reserved-scope` (header scope bits 3), `heap-sizespec-5` (header sizeSpec 5; upstream's reader warns and continues, this command refuses because later offsets would be a guess), `heap-truncated` (a header, tag id, attribute, body length or body runs past the end, or an attribute count above `remaining // 3`), `heap-unbalanced` (a close with no open, a close whose tag differs from the innermost open tag, or open entries left at the end, `entry_offset` = `heap_bytes`) and `heap-entry-limit` (more than 2,000,000 entries). Not refused: an unusual save version, an unrecognized tag or class id (`name` `null`), a repeated attribute id, an extended tag id, `size_spec` 6 with length 0, trailing container bytes, `BDHb` and `FPHb` with different entry counts. The `usage` message of an unknown command lists `read-heap-tree`; every output of slices 1-8 is otherwise unchanged. The carried correction S1 is in slice 8's `--manifest` (a repeated JSON key is `manifest-invalid`).

### Reading slice 9 limits and tests

Bounds: 16 MiB file, 16 MiB declared heap, 2,000,000 entries, 1000 entries per page; memory is the page plus the open-entry stack. Measured with the prepared cache (451 files, 902 heaps, 1,137,130 entries): every heap frames and agrees with the pinned upstream reader (`parseRSRCData`, extracted by AST) and every name with the upstream resolver; 340 entries in 32 `BDHb` heaps have `name` `null`; 208 zip members (416 heaps) agree as well. Output sizes with names: at most about 109 KB for a default page and 524 KB for `--limit 1000` (the bounds are 150,000 and 650,000 bytes). Unverified (spec `## Gaps`): G1 names are a parser's identifiers, not LabVIEW facts; G2 what any primitive index, wire or body value means; G3 bodies are raw; G4 attribute values (`uid`, `elements`, `index`) are integers whose use is unverified; G5 header grammar and balance have no second method (the pinned snapshot has no heap loop); G6 version coverage (the 451 files are `LVSR` 20.0 to 26.0, 13.0 to 16.0 only in zip members, nothing older; no `BDHc`/`FPHc`); G7 environment; G8 locked or password-protected VIs; G9 no diff or alignment of two heaps (a positional comparison misaligns after one insertion); G10 two documented differences from upstream's name lookup on synthetic heaps (128 parent levels, repeated attribute -2); G11 research-code defects found, not fixed. Tests: `tests/test_read_heap_cases.py` (H1, H7, H8 never skip; H2, H3, H3b and H6 skip as a whole without `LABVIEW_ENVIRONMENT`), `test_read_heap_refusals.py` (H4, H4b), `test_read_heap_names.py` (H5), `test_read_heap_cli.py` (H9 to H12, help; the H9 largest-heap size check skips as a whole without the cache), `test_read_refs_refusals.py` (R10, the carried correction), helpers in `tests/heap_support.py`; `src/lvagent/heapnames.py` is generated by `python3 -B tests/heapnames_gen.py`. Run `python3 -B -m unittest discover -s tests` (never `-t .`).

## Reading slice 10: heap alignment

Spec: `docs/research/0274-reading-slice10-spec.md` (sha256 `59c79819739b3167cc7cf1f3846d9e6cc4860892d238117e8d2813e1682962bf`, review #1235 CLEAR), measurements `docs/research/0274-reading-slice10-measurements.md` (sha256 `317b5d69eb8e33807a04dad7dbd3e1066df289a2e62f6feaadc9d93975e5063e`, cited M§n). No LabVIEW was run. The command aligns the framed entries of one heap type of two files and lists which **nodes** (a leaf entry, or an open entry through its close) are `changed`, `left_only`, `right_only` or `moved`, as bytes. It does not say what a difference means: no primitive, wire, type or behaviour is claimed, a changed uid or body is not known to be an edit, a pairing marked `ordinal` is a heuristic, names are pylabview `5f20e23d` labels, not verified LabVIEW names. `native.*` stay `unexecuted`/`unverified`, `overall_reading` `unverified`. It closes slice 9 gap G9 (a positional comparison misaligns after one insertion).

```
PYTHONPATH=src python3 -B -m lvagent compare-heap-tree LEFT RIGHT --heap {BDHb,FPHb} --expect-left-sha256 HEX --expect-right-sha256 HEX [--offset N] [--limit N]
```

`--heap` is required and exact (`bdhb` is `usage`). `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page `differences.rows` only; every other field is complete on every page. `--expect-sha256`, `--case`, `--locator`, `--under`, `--member-*`, a missing `LEFT`, `RIGHT`, `--heap` or `--expect-*-sha256` and a malformed hash are `usage` (exit 1). Both files are opened for reading, read once, never written; no temporary file, no network call; stdlib only (`hashlib`, `struct`, `bisect`), no `difflib`, pylavi, pylabview or `inspect_vi` in `src/`. The command is in `READ_COMMANDS`, not in `COMPARE_COMMANDS`.

### Check order

The first failing check decides. 1. Arguments (`usage`). 2. Each side in turn, LEFT first: `lstat`, 16 MiB bound, read and hash, family, hash (slice 6 step 2); a refused LEFT leaves RIGHT unopened. 3. Only when both sides passed step 2 (so both hashes are checked before any container byte is parsed): LEFT then RIGHT, each through `rsrc-*`, block selection, decompression and `heapread.walk` framing with a cap of 200,000 entries. 4. The alignment, the summary and the page are built from the framed entries; they cannot fail. A refusal of one side keeps slice 5/9's reason and exit code, the message starts `left: ` or `right: `, `heap_compare` is `null`, and `path`, `family`, `sha256`, `size`, `gap` describe the refused side. The same path twice, hard links and byte-identical files are not refused (`identical` true, no rows).

### Output

The slice 1 object with a 17th field `heap_compare` (`null` unless `status` is `read`). `path`, `sha256` and `size` are `null` on `read` (per side below); `message` is "heap alignment listed as computed; see limits". `heap_compare`, in order: `selected`, `left` and `right` (`path`, `sha256`, `size`, `block`, `save_versions`, `compression`, `framing`, the last four as in slice 9), `names` (as slice 9, but `unnamed_entries` is an object `{"left": N, "right": N}`, one count per side), `identical` (equal `heap_sha256`), `alignment` (fixed strings `method`, `key`, `row_order`, `note`), `summary` (`left_entries`, `right_entries`, `rows` by state, `left_only_entries`, `right_only_entries`, `not_equal_entries` `{left,right}`, `rows_by_field`, `uid_only_rows`, `ordinal_rows`, `positional_entries_differing`) and `differences` (`total_rows`, `offset`, `limit`, `returned`, `next_offset`, `value_limit` 128, `preview_length` 40, `rows`).

A row has `row`, `state`, `match` (`uid` or `ordinal`; `null` on `left_only`/`right_only`), `path` (`tag[k]` segments from the root; more than 13 segments show `…/` plus the last 12), `depth`, `tag`, `name`, `scope`, `left`/`right` (`index`, `offset`, `end`, `entries`; `null` on the absent side; offsets are positions in the decompressed heap including its 4-byte prefix, as in slice 9), `fields` (`uid`, `attributes`, `size_spec`, `body`, `close`; `null` unless `changed`/`moved`) and `detail` (`{"left": {...}, "right": {...}}` for the listed fields, bodies as in slice 9). Pairing: children of paired nodes are paired by prefix/suffix, then by key and subtree digest, then by key, then by tag, scope and class (`ordinal`); a move is detected within one parent only. Rows are pre-order over the right list; between two stable siblings the `right_only` rows come before the `left_only` rows.

The `limits` words: "No LabVIEW was run. The alignment pairs the framed entries of two heaps by tag, scope, class and uid attributes and by content and lists which nodes are changed, only on one side or moved, as bytes. It states which entries differ, not what a difference means: no primitive, wire, type or behaviour is claimed, a changed uid or body is not known to be an edit, and a pairing marked ordinal is a heuristic. Names are labels from pylabview 5f20e23d, not verified LabVIEW names."

### Exit codes and reasons

Slice 5, 6 and 9 reasons and exit codes, per side: `usage` and `internal` 1 (`error`), `path-not-regular-file` 1, `unsupported-family` 3, `original-hash`, `file-too-large`, `rsrc-*` and `heap-*` 2 (`refused`). One new reason: `compare-entry-limit` (exit 2): a side has more than 200,000 entries; it is raised when framing reaches entry 200,001, so an earlier malformed entry still decides with its `heap-*` reason and a side is never framed beyond 200,001 entries. `read-heap-tree` keeps its 2,000,000 bound. Not refused: different save versions or entry counts, identical heaps, a repeated uid, trailing container bytes. The `usage` message of an unknown command lists `compare-heap-tree` after `read-heap-tree`.

### Reading slice 10 limits and tests

Tests: `tests/test_compare_heap_cases.py` (T1-T11: `walk` equals the test parser and `frame`; the eight owner pairs by two heaps against M§2 and `difflib`; the constant pair rows; insertion, repeated siblings, move, row order, paging), `tests/test_compare_heap_refusals.py` (T12, T13) and `tests/test_compare_heap_cli.py` (T14-T18; T17 skips as a whole without `LABVIEW_ENVIRONMENT`). Measured by those tests: 9 of 16 owner heap pairs differ, the other 7 are byte-identical; the aligned not-equal counts equal `difflib` on 16 of 16; the corpus mutation (884 heaps, 2,652 single mutations, seed 274) gives the expected rows in 2,652 of 2,652, 0 `moved`, `difflib` agrees on 2,445 of 2,445; 200,000 entries per side with every body changed take about 2.6 s and a peak RSS of 511 MB through the command (a 100,000-deep chain: 1.8 s, 233 MB); the largest row measured by T14 is 5,807 bytes (bound 6,200), a default page at most 1,151,754 bytes and a page of 1000 at most 5,733,803 bytes (bounds 1,246,000 and 6,206,000). Unverified (spec `## Gaps`): G1 names and the meaning of a difference; G2 uid as an identity key and uid references not resolved; G3 `ordinal` pairing is a heuristic with no ground truth beyond the owner pairs and synthetic mutations; G4 moves across parents are `left_only` plus `right_only`, offsets, `tag_form`, names and other blocks are not compared; G5 pairs across save versions, `.ctl`/`.vim` pairs and pairs from a repository history are unmeasured; G6 cost measured on constructed pairs and the corpus, a crafted heap that collides dictionary keys is not measured; G7 memory above the measured 511 MB for other shapes is not measured.

## Reading slice 11: heap uid references

Spec: `docs/research/0280-reading-slice11-spec.md` (sha256 `2627ffd8d6d6f07452ad11f113bbffe1cf1a6f2f084cdf283b11b102ad0bb4d6`, review #1248 CLEAR), measurements `docs/research/0280-reading-slice11-measurements.md` (sha256 `b617a8891d1e0712f409d082505e64ae53a4e11cb59658eb8e4febc5d05c57ec`, cited M§n). No LabVIEW was run. The command lists the uid references of **one heap** of one file: each `leaf` entry that carries attribute -3 (`uid`) is resolved to the `open` entry of the same heap that carries the same -3 value. This is the parser's reading of attribute -3, a regularity of the corpus (M§3, M§4), not an upstream rule and not LabVIEW dataflow: no wire direction, execution order, data type or behaviour is claimed, and no body is decoded.

```
PYTHONPATH=src python3 -B -m lvagent read-heap-refs FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--offset N] [--limit N]
```

`--heap` is required and exact (`bdhb` is `usage`). `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page `references.references` only; every other field is complete on every page. `--case`, `--locator`, `--under`, `--member-*`, `--expect-left-sha256`, a missing `--heap` or `--expect-sha256` and a malformed hash are `usage` (exit 1). The file is opened for reading, read once, never written; no temporary file, no network call; stdlib only (`array`, `hashlib`, `os`, `stat`), no pylavi, pylabview or `inspect_vi`. The command is in `READ_COMMANDS` (through `HEAP_REFS_COMMANDS`), not in `COMPARE_COMMANDS`.

### Rule

Over the entries of one heap in heap order: a **definition** is an `open` entry with an attribute pair of id -3 (the uid is the value of the last such pair); a **reference** is a `leaf` entry with such a pair (the tag is not used; a leaf with a body or other attributes is still a reference); a `close` entry never defines or refers, and an `open` or `leaf` without -3 takes no part. The **target** of a reference is the definition with the equal uid in the same heap, the lowest entry index when several (`definitions` counts them); no target is `unresolved`. A target may come after its reference. The **owner** of a reference is the innermost open entry around it; `path` lists the indexes of the enclosing open entries from the outermost, the last 64 only.

### Output

The slice 1 object with a 17th field `heap_refs` (`null` unless `status` is `read`); `message` is "heap uid references listed as computed; see limits". `heap_refs`, in order: `selected`, `block`, `save_versions`, `compression` (as slice 9), `framing` (`heap_bytes`, `heap_sha256`, `entries`, `end_offset`, `max_depth`, `balanced`, equal to the same keys of `read-heap-tree`), `names` (`source`, `source_file`, `source_sha256`, `note`), `rule` (four fixed strings), `summary` (`definitions`, `distinct_uids`, `duplicate_uids`, `references`, `resolved`, `unresolved`, `ambiguous`) and `references` (`total_references`, `offset`, `limit`, `returned`, `next_offset`, `path_limit` 64, `references`).

| Row key | Meaning |
|---|---|
| `ref` | 0-based position among the references (the paging unit) |
| `index`, `offset`, `depth` | entry number, heap offset of its header, number of enclosing open entries (slice 9) |
| `tag`, `name` | as slice 9 (`name` `null` when unnamed) |
| `uid` | the -3 value |
| `state` | `resolved` or `unresolved` |
| `target` | `null` when unresolved, else `index`, `offset`, `tag`, `name`, `class` (last -2 value or `null`), `class_name` (`null` when none), `definitions` |
| `owner` | `null` at depth 0, else `index`, `tag`, `name`, `class`, `class_name` of the innermost open entry |
| `path`, `path_depth`, `path_truncated` | enclosing open entries (at most 64), `depth`, `depth` > 64 |

Output bound: 2,500 bytes per row; a default page at most 506,000 bytes, a page of 1000 at most 2,506,000.

The `limits` words: "No LabVIEW was run. The references are the parser's reading of attribute -3: a leaf entry that carries a uid and the open entry of the same heap that carries the same uid, as bytes. A reference not found in this heap may be defined in the other heap or nowhere. No wire direction, execution order, data type or behaviour is claimed, and no body is decoded."

### Exit codes and reasons

Slice 5 and 9 reasons and exit codes, no new reason: `usage` and `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash`, `file-too-large`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced` and `heap-entry-limit` (2,000,000 entries) 2. Framing is one pass; the first failing entry decides and a refusal carries no partial list. Not refused: unresolved or forward references, a duplicate uid, a leaf with -3 and a body, `--offset` past the end (0 rows, `next_offset` `null`), a heap without -3. The `usage` message of an unknown command lists `read-heap-refs` after `compare-heap-tree`.

### Reading slice 11 limits and tests

Tests: `tests/test_read_heap_refs_cases.py` (T2-T9, T15), `tests/test_read_heap_refs_refusals.py` (T10, T11) and `tests/test_read_heap_refs_cli.py` (T1, T12-T14, T17). Unverified (spec `## Gaps`): G1 the rule is a corpus regularity, not upstream's; G2 no direction, order, type or behaviour; G3 a uid is not an identity across saves; G4 the references of one heap to the other heap (1,712 of 1,735 unresolved `BDHb` references) need a second call and a join by uid value; G5 body values that may hold indexes are not examined; G6 pairs of commits; G7 coverage is the 451-file corpus (LVSR 20.0-26.0), duplicate uids and leaves with a body are tested on synthetic heaps only; G8 cost measured on a prototype, see the measurement of the product in the implementation report.

## Reading slice 12: heap body values

Spec: `docs/research/0282-reading-slice12-spec.md` (sha256 `96827d0c53d25b098a77ea0aaa15e4914c205ed4ba6d963efddd416750139bb8`, changed-scope review #1265 CLEAR), measurements `docs/research/0282-reading-slice12-measurements.md` (sha256 `9914d8dc0d4c1169c265834728976561b9a7e730c44d5667e91684b6b18d774c`, cited M§n). No LabVIEW was run. The command decodes the **selected bodies of one heap** of one file by nine fixed rules (eight of big-endian integers of a stated width; the ninth, slice 13, reads ASCII text) and lists them with the innermost four open entries around each. Every value is the parser's reading of bytes, not a LabVIEW value: the type of a constant, the axes of a rectangle, the meaning of a term index, of a primitive number and of a TypeID are not claimed, and no input, output, operand order or behaviour is claimed.

```
PYTHONPATH=src python3 -B -m lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--tag NAME] [--offset N] [--limit N]
```

`--heap` is required and exact (`bdhb` is `usage`). `--tag` is optional and is exactly one of the nine names below (any other value, a number or another case is `usage`). `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page `values.rows` only; `summary` and `framing` are complete on every page and with every `--tag`. `--case`, `--locator`, `--under`, `--member-*`, `--expect-left-sha256`, a missing `--heap` or `--expect-sha256` and a malformed hash are `usage` (exit 1). The file is opened for reading, read once, never written; no temporary file, no network call; stdlib only (`hashlib`, `os`, `stat`), no pylavi, pylabview or `inspect_vi`. The command is in `READ_COMMANDS` (through `HEAP_VALUES_COMMANDS`) and in no other command tuple.

### Rules

A **selected entry** is a `leaf` entry with a body whose tag id and resolved name are one row of the table; an `open` entry with such a tag and a `close` entry are never rows (tag 6 is `OF__ddoUID` only under the event context, elsewhere `OF__activeYScale` and no row). Rows are in heap order; `ref` counts the rows of the (`--tag`-filtered) list from 0.

| Name | Tag | Kind | Decoded when | `value` | Source |
|---|---|---|---|---|---|
| `OF__bounds` | 14 | `rect` | length 8 | `{"ints": [a, b, c, d]}`, four signed big-endian int16 in body order | pylabview |
| `OF__termBounds` | 266 | `rect` | length 8 | as above | pylabview |
| `OF__typeDesc` | 283 | `typeid` | length 1..8 | `{"typeid": n}`, signed big-endian | pylabview |
| `OF__parmIndex` | 191 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__primIndex` | 202 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__primResID` | 203 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__ddoUID` | 6 | `int` | length 1..8 | `{"int": n}` | pylabview |
| `OF__ConstValue` | 589 | `const` | length 1, 2, 4 or 8 | `{"be_signed": n, "be_unsigned": m}` | corpus rule |
| `OF__text` | 3 | `text` | length 1..128, bytes 0x00..0x7F | `{"text": s}` (slice 13, see below) | pylabview |

`OF__ConstValue` has no upstream decoder: the width rule is a corpus rule (spec G1). A selected entry whose length is outside "Decoded when" is a row with `state` `raw`, `value` `null`, `reason` `"length"` (not a refusal). `a, b, c, d` are not axes; the command names none.

### Output

The slice 1 object with a 17th field `heap_values` (`null` unless `status` is `read`); `message` is "heap body values decoded as computed; see limits". `heap_values`, in order: `selected`, `block`, `save_versions`, `compression` (as slice 9), `framing` (`heap_bytes`, `heap_sha256`, `entries`, `end_offset`, `max_depth`, `balanced`, equal to the same keys of `read-heap-tree`), `names` (as slice 11), `rules` (the table as nine objects `name`, `tag`, `kind`, `decoded_when`, `source`), `summary` (`rows`, `decoded`, `raw`, `by_name`: nine objects `name`, `kind`, `decoded`, `raw`, zero counts included) and `values` (`tag`, `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `enclosing_limit` 4, `rows`).

| Row key | Meaning |
|---|---|
| `ref` | 0-based position in the filtered list (the paging unit) |
| `index`, `offset`, `depth` | entry number, heap offset of its 2-byte header, number of enclosing open entries (slice 9) |
| `tag`, `name`, `kind` | the table columns |
| `state`, `reason` | `decoded` with `null`, or `raw` with `"length"` |
| `body` | `{"offset", "length", "hex"}`; over 128 bytes `hex` is `null` and `preview_hex` (40 bytes) and `sha256` are added (slice 9) |
| `value` | the table's object, `null` for `raw` |
| `enclosing` | the innermost four open entries around the row, outermost first (fewer at small depth, `[]` at depth 0): `index`, `name` (`null` when unnamed), `class` (last -2 value or `null`), `class_name` (`null` when none), `uid` (last -3 value or `null`) |

The command does not join rows: for example the terms of a node that carry no `OF__parmIndex` row are found by grouping the rows by their class-21 `enclosing` entry (spec M§6); that is a count-level regularity, not a mapping of names.

Output bound: 2,800 bytes per row since slice 13 (it was 2,000; the largest measured nested row of slice 12 is 1,846 bytes); a default page at most 568,000 bytes, a page of 1000 at most 2,808,000.

The `limits` words: "No LabVIEW was run. Each value is the parser's reading of body bytes under a fixed rule: big-endian integers of the stated width, as bytes. The type of a constant, the axes of a rectangle, the meaning of a term index, of a primitive number and of a TypeID are not claimed. No input, output, operand order or behaviour is claimed. Bodies not selected stay raw in read-heap-tree." Slice 13 appends: "A text value is the parser's reading of ASCII bytes; the code page of the file is not read, so bytes above 0x7F stay raw. No claim is made of which object a text belongs to, or whether it is a label, a caption or a free label."

### Exit codes and reasons

Slice 5 and 9 reasons and exit codes, no new reason: `usage` and `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash`, `file-too-large`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced` and `heap-entry-limit` (2,000,000 entries) 2. Framing is one pass; the first failing entry decides and a refusal carries no partial list. Not refused: a body of the wrong length (a `raw` row), `--offset` past the end (0 rows, `next_offset` `null`), a heap without selected rows. The `usage` message of an unknown command lists `read-heap-values` after `read-heap-wires`.

### Reading slice 12 limits and tests

Tests: `tests/test_read_heap_values_cases.py` (T2-T7, T12, T13), `tests/test_read_heap_values_refusals.py` (T8, T9) and `tests/test_read_heap_values_cli.py` (T1, T10, T11, T14). T12 and T13 need `LABVIEW_ENVIRONMENT` and skip as a whole without it. Unverified (spec `## Gaps`): G1 the constant rule is a corpus rule (465 of 1,202 corpus constants have a decodable width); G2 a TypeID is not a type; G3 "inputs and outputs" is a count of terms with a `parmIndex` row, not a fact; G4 466,746 other body entries stay raw; G5 numbers of a primitive have no names; G6 rectangle axes are not verified; G7 uids are not identity across saves; G8 coverage is the 451-file corpus (LVSR 20.0-26.0); G9 cost measured on a prototype, see the measurement of the product in the implementation report; G10 no research-code defect is fixed here.

## Reading slice 13: heap text labels

Spec: `docs/research/0286-reading-slice13-spec.md` (sha256 `b9f4209db7717ca40b670ca81b0e7480bca232238854c2708ca57d2f01beebc7`, corrected by #1286, changed-scope review #1287 CLEAR), measurements `docs/research/0286-reading-slice13-measurements.md` (sha256 `ca400a10c6b6ccf956b4c31fee6c175f7b34abfc7bbc1dcbf09c2b14b4aad33c`, cited M§name). No LabVIEW was run. `read-heap-values` has a **ninth rule row**, `OF__text` (tag 3, kind `text`); no command, flag or reason is added, and `--tag OF__text` filters because the `--tag` names come from the table. Slice 12's check order, paging, result envelope and refusals are unchanged.

**The rule.** A row is a `leaf` entry with a body whose tag is 3 and whose innermost open entry that carries a class attribute has the class context `("class", 1)` (`SL__textHair`, `OBJ_TEXT_HAIR_TAGS`); the command derives that context from its own stack of open entries with `heapnames.class_context`, as `heapread.walk` does. Tag 3 under class 0 (named `OF__text` by `heapnames` too) and under the default context (`OF__activePlot`) is no row. The rule is by class, not by parent: in the corpus every one of the 9,015 rows lies under `OF__textRec` (tag 270, class 1), a fact the command does not test.

**Decoding** of a body of length `n`, in this order: `n > 128` is `raw` with `reason` `"length"` and `value` `null`; else any byte >= 0x80 is `raw` with `reason` `"encoding"` (the code page of the file is not read; 0 corpus rows); else `decoded` with `{"text": body.decode("ascii")}`. ASCII includes NUL and every control byte, which JSON escapes (a one-NUL body, 790 corpus rows, is `"\u0000"`, a placeholder, not empty text). `"encoding"` is a field of a `raw` row of a successful read, never a refusal. In `summary`, `OF__text` is slot 8 of `by_name` (appended last) and an `encoding` row counts in `raw`.

Output bound: 2,800 bytes per row (computed: 1,846 + 768 + 64 B for a 128-byte control-byte text under the worst nesting; the largest corpus row is 1,663 bytes); default page at most 568,000 bytes, page of 1000 at most 2,808,000. Cost: +10% on the corpus pass, linear (prototype); the 2,000,000-entry test of slice 12 is unchanged.

Tests: `tests/test_read_heap_values_cases.py` (T1-T6), `tests/test_read_heap_values_cli.py` (T7, T9) and `tests/test_read_heap_values_refusals.py` (T8). T6 needs `LABVIEW_ENVIRONMENT` and skips as a whole without it. Unverified (spec `## Gaps`): no LabVIEW run, a text is bytes under a fixed rule and not a displayed label; a text is not claimed to be a label, to belong to an object (6,069 rows have no `OF__ddo` among the four innermost entries) or to be in any code page above 0x7F; a NUL-only body is a placeholder; `x` is a text equal to the authors' name, not a claim of a control or of I32; a TypeID is still not a type (G2 stays open until `LVblock.py` and `LVdatatype.py` are pinned); the 2,800-byte bound comes from a synthetic nesting and the 2,000,000-entry cost is scaled, not run; slice 12 gaps G1, G3, G6, G7, G8 and G10 carry over.

## Reading slice 14: linker entries

Spec: `docs/research/0290-reading-slice14-spec.md` (sha256 `78281c303716bf5e2e7b5ae4389abd426cf08b0cfce3197535d1e8ded79e40b0`, corrected by #1300, changed-scope review #1305 CLEAR), measurements `docs/research/0290-reading-slice14-measurements.md` (sha256 `149d6c290dc6a01f5ddc06f6da179d00d69809e9737d0c6ee8c88c5f86764315`, cited M§name). No LabVIEW was run. `PYTHONPATH=src python3 -B -m lvagent read-link-entries <path> --expect-sha256 <hex> [--offset N] [--limit N]` lists the **entries** of the linker blocks `LIvi`, `LIfp` and `LIbd` of a `.vi`, `.vim` or `.ctl` file: per entry the 4-character ident as stored, the u32 `n` as stored and every `PTH0` path inside the entry (path type and components as stored). The entry framing is a corpus regularity (1,326 of 1,326 blocks, header count equals entry markers), not a documented format. The command never says that an ident is a typedef or a sub-VI, never resolves a path and never says a file exists; no field is named `kind`, `dependency`, `typedef`, `resolved` or `exists`.

### Check order

`os.lstat` (`path-not-regular-file`), size above 16 MiB (`file-too-large`), read and sha256, family (`unsupported-family`), expected hash (`original-hash`), `rsrcread.parse` (`rsrc-*`), then per selected block (type `LIvi`, `LIfp` or `LIbd`, any id, table order) the header and the entries. The first refusal ends the command and `link_entries` stays `null`. `--offset` is >= 0 and `--limit` is 1 to 1000 (default 200), as for `read-rsrc-inventory`.

### Output

The 16 fields of slice 1 plus `link_entries` (17 keys); `version_declaration` is `{"attribute": null, "value": null, "authority": "declaration-only"}`, the seven `native.*` fields are `unexecuted` and `overall_reading` is `unverified`. On success `status` is `read` and `message` is `"linker entries listed as stored; see notes"`. `limits` is: "No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and LIbd blocks, found by a byte scan: an ident, a number and a stored path, as bytes. A path is not a resolved file, a dependency, a class or library membership, a typedef or a behaviour. An ident_label is the class name that the parser pylabview gives the stored ident in its newLinkObject function: a label of that parser, not a LabVIEW name, dependency, sub-VI call or typedef claim. The meaning of idents and of the bytes between them is not decoded, and the list is not known to be complete." (the slice 14 text, with the `ident_label` sentence added in slice 15)

`link_entries` has `blocks`, `absent_blocks`, `entries`, `notes`, `label_source` and `unlabelled_entries`, in this order (slice 15 added the last two). `blocks` (not paged) has one summary per linker block: `block`, `block_id`, `offset`, `length`, `header_ident`, `header_count`, `entries_found`, `paths` (decoded `PTH0` paths including empty ones), `empty_paths`, `unparsed_paths`, `other_path_formats`. `absent_blocks` names the types of `LIvi`, `LIfp`, `LIbd` with no block. `entries` has `total_entries`, `offset`, `limit`, `returned`, `next_offset` (`null` at the end), `max_paths_per_entry` (8), `max_components` (16) and `rows`; a row has `block`, `block_id`, `entry` (0-based within its block), `offset` (of the u16 marker in the block payload), `length`, `ident`, `ident_label` (slice 15), `n`, `paths_total` and `paths` (the first 8); a path has `offset` (of the `PTH0` tag), `format` (`"PTH0"`), `type` (0-3, `null` for the empty path), `type_name` (`absolute`, `relative`, `not-a-path`, `unc`, `empty`) and `components` (`""` is a parent element as stored). `notes` is fixed: idents are 4 bytes as stored; `n` is a u32 as stored, not a string count; a path is the stored `PTH0` bytes, not a resolved file; bytes between `n` and the path are not decoded; slice 15 adds a fifth line: `ident_label` is pylabview's class name for (header_ident, ident), `null` if it has none.

**Decoding.** Header: `00 01`, a 4-character `[A-Za-z0-9]` ident, a u32 count (10 bytes). When the major save version of the first `LVSR` block is below 14, a Pascal string (the VI's name, with its owner's name when it has one), padding to an even offset and a u16 `N` stand between the ident and the count (defect D1 of `docs/research/0330-heldout-check.md`); only `N` = 0 is read. Entry marker: `00 02`, ident, `00 00 00` and the byte `n` (searched from the end of the count; an entry with `n` >= 256 is not recognised). The marker count must equal the header count. Inside an entry span `PTH0` is searched; a candidate is valid when its byte_count is 0 (empty path) or covers a u16 type (<= 3), a u16 count (<= 16) and exactly `count` pascal strings, valid UTF-8, with type 2 having no component. An invalid candidate adds 1 to `unparsed_paths` and is never a refusal; `PTH1` and `PTH2` tags add to `other_path_formats` and are not decoded.

### Exit codes and reasons

Reused: `path-not-regular-file` 1, `unsupported-family` 3, `original-hash` 2, `file-too-large` 2, every `rsrc-*` 2; usage and internal errors 1. New, both 2: `linkinfo-header` (a selected block is shorter than 10 bytes, its first u16 is not 1 or its ident is not 4 characters of `[A-Za-z0-9]`; below save version 14 also when the name runs past the block or `N` is not 0) and `linkinfo-count-mismatch` (marker count differs from the header count). An absent block, a block with 0 entries, an unparsed path and an unsupported path format are results, not refusals.

### Reading slice 14 limits and tests

Cost: linear in the file size (at most 16 MiB), one regex pass and one `PTH0` search per selected block; a row is at most 4,600 B + 6 B per component byte in `indent=2` form, measured in situ (200,440 B for the heaviest possible row; slice 14 said 4,500 B and 200,340 B before the label), a page at most 1000 rows. Tests: `tests/test_read_link_entries_cases.py` (T1-T7, T9), `tests/test_read_link_entries_refusals.py` (T8), `tests/test_read_link_entries_cli.py` (T10) and `tests/test_read_link_entries_2013.py` (the header below save version 14; its corpus class also needs `LABVIEW_ENVIRONMENT`). T1-T3 need `LABVIEW_ENVIRONMENT` and skip as a whole without it (slice 15 edits this file's notes, key lists and the row bound; `tests/test_read_link_entries_refusals.py` only moves `GOOD_BLOCK`). Unverified (spec `## Gaps`): no LabVIEW run, the framing is a corpus regularity of 442 files and not a documented format; save versions other than the corpus's and those of the held-out check (see `## What this tool does not establish`), `PTH1`/`PTH2` and other path encodings are untested; a path is not a resolved file and which entry is a typedef is not stated; the meaning of idents, of a second path and of `n`, the qualifier and flag bytes between `n` and the path, the two bytes after the header of an empty block and the link save flags are undecoded; entries with `n` >= 256 and a marker-like byte pattern inside an entry are undetected unless the header count disagrees, and a `PTH0` text inside a qualifier string would be read as a path; the corpus has one block id 0 of each type and several blocks of a type are untested on real files; T11 (the one-line edit of `tests/test_read_heap_values_cases.py`) is carried from review #1291.

## Reading slice 15: linker ident labels

Spec: `docs/research/0295-reading-slice15-spec.md` (sha256 `41f3c76b5d4a8f6900ddab9c6e28e565b7e76b40509b20a7ae65c1599b618dd7`, review #1322 CLEAR), measurements `docs/research/0295-reading-slice15-measurements.md` (sha256 `8d54051c3f50bdc477aa34c8c6ca09ba1a51a562605c9cf969a92ae253aad8ae`). No LabVIEW was run. `read-link-entries` keeps every slice 14 field, check, refusal and exit code and adds one fact per row, `ident_label`: the class name that pylabview's `newLinkObject` (`LVlinkinfo.py` :4235-4469, commit `5f20e23de6a386021eb955c825cc43d221f09ff1`, file sha256 `43afc0286fedf1949e45283ef1d115a8c058c04e4bf2278159952611e44b6615`) gives the stored pair (`header_ident` of the row's block, `ident` of the row), as `"LinkObj"` plus the name, for example `IUVI` is `LinkObjIUseToVILink`. It is `null` when `newLinkObject` has no class for the pair (never a guess; idents are case-sensitive); there is no second reason field. The block summary has no label: its `header_ident` is a dispatch condition in pylabview, not a key.

**A label is not a LabVIEW name.** It is the name pylabview gives a stored 4-byte pair. It is not a dependency, not a sub-VI call, not a typedef claim, and not evidence that pylabview can parse the entry or that a link target exists.

`link_entries.label_source` is one object of seven strings (`source`, `source_file`, `source_function`, `source_lines`, `source_sha256`, `source_commit`, `note`), present on every successful page. `link_entries.unlabelled_entries` is an integer: the number of entries of all selected blocks (not only the page) whose `ident_label` is `null`; over the 442-file corpus it is 82 in total, all `TCPI` under header `BDHP` (62 files). The table is `src/lvagent/linknames.py`, generated by `tests/linknames_gen.py` from the pinned source (never edited by hand; `python3 -B tests/linknames_gen.py` with `LABVIEW_ENVIRONMENT` rewrites it): 113 unconditional idents (`.2TD` is left out, slice 14's marker regex cannot match it) and `CONDITIONAL`, 9 conditional branches giving 10 entries over 9 idents (`LVCC` has two). An unconditional ident ignores the header; a conditional ident needs the header in the branch's list (for example `LVIN` under `LVIN` or `BDHP` is `LinkObjVIToStdVILink`, under `FPHP` `null`). The command imports no pylabview.

Cost: one dict lookup per entry (at most two tuple tests for the nine conditional idents) and one pass over the decoded entries for `unlabelled_entries`; a row grows by at most 100 B (the label, bound 4,500 B to 4,600 B; 200,340 B to 200,440 B for the heaviest row). Tests: `tests/test_read_link_entries_labels.py` (T1-T13); T11 (corpus counts and the 24 pairs) and T12 (the pinned source's own conditions evaluated, and the generator text equal to the module) need `LABVIEW_ENVIRONMENT` and skip as a whole without it. Unverified (spec `## Gaps`): no LabVIEW run; a label is not LabVIEW's name or meaning; `TCPI` (82 rows) and any ident of other LabVIEW versions have no class in this 2014-era table; the conditional rule and the `FPHP`+`LVCC` branch occur in no corpus row (only synthetic blocks and the source-condition evaluation test them); `.2TD` is invisible and a block holding one would be refused `linkinfo-count-mismatch` (a reading of the regex, not run); the generator and T11/T12 were run by the implementer of slice 15 only, not by an independent review yet; remaining reading candidates (TypeID types, both heaps) are not started.

## Reading slice 16: type list

Spec: `docs/research/0298-reading-slice16-spec.md` (sha256 `cf8d7b907007ee4689754008702e45e7f1be7978f3657fc11b85bac221c6b588`, review #1332 CLEAR), measurements `docs/research/0298-reading-slice16-measurements.md` (sha256 `3039a93094edd8e8cd3cf1c3b02acbd7e8a068802c56afd65ece3005f27f13c3`). No LabVIEW was run for the spec, the measurements or the implementation; every statement about what a type means in LabVIEW is a gap (listed at the end).

`PYTHONPATH=src python3 -B -m lvagent read-type-list FILE --expect-sha256 HEX [--typeid N] [--offset K] [--limit M]` lists the type descriptors of the binary `VCTP` block of a `.vi`, `.vim` or `.ctl` file, and with `--typeid N` joins one heap `typeid` (the `typeid` integer of the `OF__typeDesc` rows of `read-heap-values`) to a descriptor. It reads the file once, writes nothing, imports no pylabview, pylavi or `inspect_vi`, and needs no LabVIEW. `--expect-sha256` is 64 hex digits and required; `--offset` is an integer >= 0 (default 0); `--limit` is 1 to 1000 (default 200); `--typeid` is a decimal integer 0 to 4,294,967,295. A bad value is a usage error (exit 1, `reason: usage`). A `typeid` outside the heap slice is a result (`typeid-out-of-range`), not a refusal.

### Check order and refusals

`os.lstat` (`path-not-regular-file`), size above 16 MiB (`file-too-large`), read and sha256, family (`unsupported-family`), expected hash (`original-hash`), `rsrcread.parse` (`rsrc-*`), then the one `VCTP` block and the one `DTHP` block (`heap-block-missing`, `heap-block-ambiguous`; a file without `DTHP` is refused although `DTHP` matters only to `--typeid`), then the `VCTP` payload is decompressed by `heapread.decompress` (`heap-decompression`; a declared size above 16 MiB is `heap-too-large`), then the parse below. The new reason `type-list-malformed` (exit 2, 0 occurrences on the 442 corpus files) names the first rule that failed and its offset: a u2p2 field or the flat count not fitting in the data; a descriptor size smaller than its header or running past the data; the top count field missing; the top entries not fitting; a top entry not below the flat count; any byte after the last top entry; a `DTHP` block too short for its fields. `typeid-out-of-range`, `top-index-out-of-range`, an unlabelled code (`type_label: null`), nonzero `heap_slice.trailing_bytes` and an `--offset` past the total (empty `rows`, `next_offset: null`) are not refusals. The refused result keeps `type_list: null`. Exit codes as slice 14.

### Output

The 16 fields of slice 1 plus `type_list` (17 keys); `version_declaration` is `{"attribute": null, "value": null, "authority": "declaration-only"}`, the seven `native.*` fields are `unexecuted` and `save_version` is `unverified`, `overall_reading` is `unverified`. On success `status` is `read` and `message` is `type list listed as stored; see notes`. `type_list` has, in this order: `vctp_block` and `dthp_block` (`type`, `id`, `offset`, `length`), `save_versions`, `compression` (`algorithm`, `declared_size`, `compressed_length`), `heap_slice` (`count`, `index_shift`, `trailing_bytes`), `flat_count`, `top_count`, `descriptors`, `type_codes`, `unlabelled_descriptors`, `typeid`, `notes` and `label_source`.

`descriptors` has `total`, `offset`, `limit`, `returned`, `next_offset` (`null` when the page reaches `total`), `preview_length` (40) and `rows`. A row has `index` (0-based position in the flat list), `offset` (of the size field in the decompressed `VCTP` data; the first row is at 4), `size` (stored, header included), `header_bytes` (4 or 6), `flags` (an integer 0..255, not decoded), `type_code` (0..255), `type_label` (pylabview's `TD_FULL_TYPE` name, or `null`), `top_refs` (the number of top-level list entries equal to the index, over the whole list) `payload` (`length`, `preview_hex` of the first 40 bytes, `sha256` of all of them) and, since slice 34, `typedef` and `typedef_reason`. `type_codes` has one object per distinct code over all descriptors, ascending (`type_code`, `type_label`, `descriptors`); `unlabelled_descriptors` counts the descriptors whose code has no label. Payloads of clusters, arrays and all others stay bytes: the payload is what pylabview reads as the members of a cluster or the element of an array, and this command does not decode it. The one exception is the name of a TypeDef (`0xF1`), given in `typedef` (slice 34).

**Reading rules.** The decompressed `VCTP` data is a u32 big-endian flat count `n`, `n` descriptors, a u2p2 top count `m`, `m` u2p2 entries, and nothing more. A u2p2 field is a u16 when bit 15 is clear, else 4 bytes with the value in the low 31 bits (pylabview `LVmisc.py:372-382`). A descriptor is a u2p2 size (header included), a flags byte and a type-code byte, then the payload; the header is 4 bytes, or 6 bytes with the 4-byte size form (no corpus descriptor has one; decoded on hand-built bytes only, pylabview `LVdatatype.py:451-455`). `DTHP` holds a u2p2 `count` and, when `count > 0`, a u2p2 `index_shift`. At the 16 MiB heap bound a block holds at most 4,194,302 descriptors of 4 bytes ((16,777,216 - 6) / 4); the largest test block has 4,194,300 descriptors and 5 top entries (4 + 16,777,200 + 2 + 10 bytes).

**The typeid join.** `top_index = index_shift + typeid - 1`, counted from 1, and `flat_index = top_list[top_index - 1]` (0-based). `typeid` below 1 or above `count` (every `typeid` when `count` is 0) is `typeid-out-of-range`; a `top_index` below 1 or above the top count is `top-index-out-of-range`. The `typeid` object has `requested`, `resolved`, `unresolved_reason`, `top_index` (set whenever `1 <= typeid <= count`), `flat_index` (set only when resolved) and `descriptor` (the row of `flat_index`); it is independent of `--offset` and `--limit`. This is the rule that pylabview reads (`LVblock.py:3270-3278`, `:5976-5989`); it held for 31,962 of 31,962 corpus `typeid` values. The `DTHP` rule is measured only on the corpus versions, and pylabview reads the `DTHP` count and shift only for a file version >= 8.0.0.1 (`LVblock.py:3190`); the command reads them for every version and does not check the version.

**Limits text** (`limits`, exact):

> No LabVIEW was run. The rows are the stored type descriptors of the VCTP block: an index, a size, flags and a type code as bytes, with the payload left as bytes. A type_label is the name that the parser pylabview gives the type code in its TD_FULL_TYPE enumeration: a label of that parser, not a LabVIEW type name, wire type or data type. The flags and the payload (the members of a cluster, the element of an array) are not decoded, except the name of a TypeDef (type code 0xF1): typedef is the qualified name as stored, not a claim that the file exists or that LabVIEW resolves it. A typeid join states the rule of pylabview (the DTHP count and index shift, then the top-level list): it is a parser rule checked against the file, not LabVIEW's meaning of a TypeID, and a type found is not known to be the type LabVIEW means.

**Notes** (`type_list.notes`, exact, in order):

1. `index is the position in the flat descriptor list, counted from 0`
2. `size is the stored descriptor size and includes its header`
3. `flags and the payload are not decoded, except the typedef object of a TypeDef (0xF1) payload`
4. `typedef is null with typedef_reason typedef-layout (the payload does not fit) or name-budget (over 1024 name parts or 16384 name bytes on the page); both are null for another type code`
5. `type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none`
6. `top_refs is the number of top-level list entries that name the descriptor`
7. `typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry top_index of the top-level list; pylabview's rule, not LabVIEW's meaning`
8. `payload shows at most preview_length bytes as hex; sha256 is over the whole payload`

**Label source.** `type_list.label_source` is one object of seven strings (`source`, `source_file`, `source_class`, `source_lines`, `source_sha256`, `source_commit`, `note`): pylabview `5f20e23de6a386021eb955c825cc43d221f09ff1`, `LVdatatype.py` sha256 `78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b`, class `TD_FULL_TYPE` lines 47-125 (59 members, 57 non-negative codes copied, `Unknown` and `EnumValue` are not file codes). `src/lvagent/typenames.py` is generated by `python3 -B tests/typenames_gen.py`, which checks the sha256 before any `ast` parse; it is never edited by hand. A label is pylabview's name for a byte value: `Array`, `Cluster`, `TypeDef` and `Refnum` are labels, not LabVIEW type names. The corpus uses 33 codes, all labelled; 24 labelled codes are never seen.

Cost: one read of the file (at most 16 MiB), one decompression (at most 16 MiB), one pass over the descriptors and one over the top list, O(decompressed size) in time and memory; a page is at most 1000 rows. Without names a row is about 250 B plus at most 80 hex characters; since slice 34 a row can also carry up to 16 name parts, within the page budget of 1,024 name parts and 16,384 name bytes. A built page of 1,000 TypeDefs with 16 one-byte control characters each prints 675,570 bytes (499,853 before slice 34); one with 64 names of 16 parts of 16 control characters and 936 empty names prints 875,665. The test at the bound is a guard (under 120 s), not a timing claim.

Tests: `tests/test_read_type_list_cases.py` (T1-T8, T10, T13, T12 in-process), `tests/test_read_type_list_labels.py` (T9), `tests/test_read_type_list_refusals.py` (T11) and `tests/test_read_type_list_cli.py` (T7 usage errors, T12, T14). T1-T5 and T9 need `LABVIEW_ENVIRONMENT` and skip as a whole without it; the second method (pylabview's parse of `Actor Core.vi`, `PIL` stubbed) runs in a subprocess.

**Gaps (unverified).** No LabVIEW was run. A code label is not LabVIEW's meaning; flags and payloads are bytes, except the TypeDef name; the join is a parser rule (95 of 95 checkable content comparisons agree, 365 of 460 pairs are unchecked); `DTHP` bytes after `count` and `shift` are reported in `trailing_bytes`, not asserted; the 6-byte descriptor header is not in the corpus; time and memory at the bound were not measured; the corpus is 442 files of two sources and one save-version family.

## Reading slice 17: types on heap values

Spec: `docs/research/0301-reading-slice17-spec.md` (sha256 `1bc4abdb04cf8ac1355e5875fb6b81795a4f9ef9fa310f454fe2b717efb5d62a`, review #1350 CLEAR), measurements `docs/research/0301-reading-slice17-measurements.md` (sha256 `818ccd04840642bcbdde7dbb0869a0a260de46f3bc90113412998a24f7fc5fab`). No LabVIEW was run for the spec, the measurements or the implementation; every `type` is the parser's rule applied to bytes, not LabVIEW's meaning of a TypeID.

`PYTHONPATH=src python3 -B -m lvagent read-heap-values FILE --heap {BDHb,FPHb} --expect-sha256 HEX [--tag NAME] [--offset N] [--limit N] [--types]` is the slice 12 command with one flag, `--types` (no value, default off). Without it the output is byte-identical to slices 12 to 15: no `type` key in any row, no `types` key in `heap_values`, the base `limits` text, and the VCTP and DTHP blocks are not read.

**Row field `type`.** With the flag every row gains `type` after `enclosing`. A row is typed when `kind` is `typeid` and `state` is `decoded` (an `OF__typeDesc` row with a body of 1 to 8 bytes); then `type` is an object with the keys `requested` (the `value.typeid`), `resolved`, `unresolved_reason`, `top_index`, `flat_index`, `type_code`, `type_label`, `size` and `flags`, in this order. The first five are the join of `read-type-list --typeid` (DTHP count and index shift, then the top list); `type_code`, `type_label` (the pylabview `TD_FULL_TYPE` name, `null` if it has none), `size` (the stored size including the header) and `flags` (an undecoded integer) are those of the descriptor row and are `null` unless resolved. Every other row, and every `raw` typeid row, has `"type": null`, except `OF__ConstValue` rows (see slice 18). A join failure is a row field, never a refusal: `unresolved_reason` is `typeid-out-of-range` (`typeid` below 1 or above the DTHP count; `top_index` is `null`) or `top-index-out-of-range`.

The node a row types is its parent, the last entry of its `enclosing`; the command does not name it and pairs an `OF__ConstValue` row with the typeDesc of its parent only under slice 18.

**Object `heap_values.types`.** Present with the flag, after `values`, for any `--tag` and on every page with equal content: `vctp_block` and `dthp_block` (`type`, `id`, `offset`, `length`), `heap_slice` (`count`, `index_shift`, `null` when `count` is 0), `flat_count`, `top_count`, `notes` and, since slice 26, `named_types` and, since slice 31, `refnum_classes`; the last two depend on the page.

**Refusals.** No new reason. After the heap is read, the VCTP and DTHP blocks can be refused with the reasons and messages of `read-type-list`: `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large` and `type-list-malformed`. A heap refusal wins over a type-list refusal. `--types=1` is a `usage` refusal; a usage error keeps the base `limits` text.

**Limits text.** With the flag `limits` is the base text, one space, then: a `type` is the parser's join rule (DTHP count and index shift, then the top list) checked against the file; the label is pylabview's `TD_FULL_TYPE` name and not a LabVIEW type name; the node a row types and the meaning of a TypeID are not claimed; descriptor flags are not decoded, and of descriptor payloads only what named_types, item, refnum_classes (slice 31) and the constant sentences state is read. Refusal results of a read made with the flag carry the same text.

**Not verified.** No LabVIEW run; agreement with pylabview is agreement of two parsers. The `TypeList.row` cost per row and the printed (indented) page size with the flag are not measured; a file with typeDesc rows and no DTHP or VCTP is tested with built files only; `OF__ConstValue` rows are typed only under slice 18.

## Reading slice 18: types and readings of constants

Spec: `docs/research/0304-reading-slice18-spec.md` (sha256 `06a16782acec4d5d2e69b53071db14add02b2f88b203a3fd33463894d8c8adca`, review #1364 CLEAR), measurements `docs/research/0304-reading-slice18-measurements.md` (sha256 `8c9befa804d6b8261f2b9a494f8f437626489e84c426737c209381fe6477ed62`). No LabVIEW was run for the spec, the measurements or the implementation; a type and a reading are the parser's rule applied to bytes, not LabVIEW's meaning of a constant, its value or its type.

No new flag, command, envelope field or refusal. With `--types` (slice 17) each `OF__ConstValue` row (`kind` `const`, whatever its `state`) is also typed, and a fixed-width scalar body gets a `reading`. Without `--types` the output is byte-identical to slice 17 and slices 12 to 15.

**Typing.** `type` of an `OF__ConstValue` row is built from the first `OF__typeDesc` child of the constant's parent (the last entry of `enclosing`; the command does not require it to be an `OF__dco`) that precedes the constant in the heap, read as a slice 17 `typeid` row (1 to 8 bytes, big-endian signed) and joined as in slice 17. A typeDesc nested in a sibling is not a child and is not used. `type` is `null` when the parent has no such row, when it follows the constant, or when the first one is `raw` (longer than 8 bytes); a constant with `type` `null` has no `reading`. Otherwise `type` has the nine slice 17 keys followed by `reading` and `reading_reason`. Rows that are not `OF__ConstValue` are unchanged.

**Reading.** `reading` is `null` or `{"form", "width", "body_width", "value"}` (an enum also has `item` since slice 26); `reading_reason` is `null` when `reading` is an object. Forms by `type_code`: `0x01`-`0x04` `int8`, `int16`, `int32`, `int64` (width 1, 2, 4, 8, big-endian signed); `0x05`-`0x08` `uint8` to `uint64` (unsigned); `0x09`, `0x0A` `float32`, `float64` (IEEE 754 big-endian); `0x15`, `0x16`, `0x17` `uint8`, `uint16`, `uint32`; `0x21` `boolean` (width 1, `false` for byte 0, `true` for byte 1). The body is `width` bytes, or `width + 1` bytes that are all zero (value 0, `0.0` or `false`; an observed form in 121 corpus rows, not a documented encoding); `body_width` is the body length. A reading does not depend on `state`: a 3-byte Int16 body is a `raw` row with a reading. `reading_reason`, the first that applies: `type-unresolved` (the join failed), `type-not-scalar` (the code is not in the table), `width-mismatch`, `boolean-range` (a Boolean byte above 1) and `float-nonfinite` (NaN or infinity). They are field values, not refusals.

**Paging.** The command remembers the first typeDesc body of each open entry before the `--tag` filter and the page window, so `--tag OF__ConstValue`, `--offset` and `--limit` give the same `type` and `reading` as the full read. Cost: O(depth) extra memory and at most 9 body bytes kept per page ConstValue row. The page growth is a corpus-scale estimate, not a guaranteed maximum: about 250 KB for a page of 1,000 constant rows and about 12.8 KB for the file with the most constant rows in the corpus (51); a test bounds the corpus case, wall time is not measured.

**`heap_values.types` and `limits`.** `notes` item 2 is `type is null for rows that are neither decoded typeid rows nor OF__ConstValue rows` and two notes are added at the end: `type of an OF__ConstValue row is the first OF__typeDesc child of its parent` and `reading is null unless the type code is a fixed-width scalar and the body matches its width`. With the flag `limits` is the slice 17 text, one space, then: Exception to the sentences above on the type of a constant and on the node a row types: the type of an `OF__ConstValue` row is its parent's first `OF__typeDesc` child, by the parser's rule. A reading is the parser's rule at the width of that type code, checked against the file. No LabVIEW meaning of the value, of the constant or of the type is claimed.

**Tests.** `tests/test_read_heap_constants_cli.py` ([fix], C1-C11, never skip) and `tests/test_read_heap_constants_cases.py` ([env], E1-E5, skip as a whole without `LABVIEW_ENVIRONMENT`; the second method is pylabview in a subprocess with `PIL` stubbed). C11 runs the suite once without the environment and replaces the slice 17 `test_u11`.

**Not verified.** No LabVIEW run. A type label is pylabview's name, not LabVIEW's; the zero form is an observation; agreement with pylabview covers 191 of the 430 corpus readings and the Booleans and five codes with no corpus row (`0x01`, `0x04`, `0x06`, `0x08`, `0x09`) rest on built bytes and `struct`; pylabview takes the first typeDesc child even after the constant and typeid 0 when none, this command gives `null`; all corpus constants are in `BDHb` under an `OF__dco`, other parents are tested with built files only; wall time of the new branch is not measured. The 767 constants of cluster, array, string, path, refnum, typedef and variant types stay raw by code.

## Reading slice 19: strings and paths of constants

Spec: `docs/research/0308-reading-slice19-spec.md` (sha256 `3044bd6df89b13ec2d4bb03454ba03d1ee1586c33d2348ebc378e36677ad58a4`, changed-scope review #1383 CLEAR), measurements `docs/research/0308-reading-slice19-measurements.md` (sha256 `09a09c0d8fd46ac07876254ed0cad543f0ce89721e2fb6d74584a9aac63ffe74`). No LabVIEW was run for the spec, the measurements or the implementation; a reading is the parser's byte rule checked against the file, not LabVIEW's meaning of a string or a path.

No new flag, command, envelope field or refusal. With `--types` the `OF__ConstValue` rows of type code `0x30` String and `0x32` Path also get a `reading`; without `--types` the output is byte-identical to slice 18. `reading` keeps the four keys `form`, `width`, `body_width`, `value`; `width` is the declared length, `body_width` the length of the ConstValue body.

**String** (`0x30`). The body is a 4-byte big-endian length `n` and `n` bytes; it fits when its length is `4 + n`, or when it is exactly 5 zero bytes (the zero form: width 0, an observed form in 46 corpus rows, not a documented encoding). `value` is `{"length": n, "text": T}`: `text` is the bytes as ASCII when all are at most 0x7F (control bytes stay and JSON escapes them), else `null` and the item gets a third key `hex`. Any other body is `layout-mismatch`.

**Path** (`0x32`). The body is `PTH0`, a 4-byte total, a 2-byte `path_type` and a 2-byte count, then `count` components of a 1-byte length and the bytes. It fits when the body has at least 12 bytes, the ident is `PTH0`, the total is the body length minus 8 and the components end exactly at the end of the body. `value` is `{"ident": "PTH0", "path_type": n, "components": [{"length", "text"} ...]}` with the String `text` and `hex` rule per component; `width` is the total. `path_type` is a number (0 and 1 seen) with no label. `PTH1`, `PTH2` and any other layout are `layout-mismatch`.

**Bound and reasons.** `BODY_KEEP` is 256 bytes: a String or Path body longer than 256 bytes gives `reading` `null` and `reading_reason` `body-too-long`; a scalar body keeps its rule (more than width + 1 bytes is `width-mismatch`). The reasons are `type-unresolved`, `type-not-scalar` (now the codes `0x70` Refnum, `0xF1` TypeDef, `0x40` Array, `0x50` Cluster and `0x53` LVVariant: 301 corpus rows), `width-mismatch`, `boolean-range`, `float-nonfinite` and the two new field values `layout-mismatch` and `body-too-long` (0 corpus rows each); they are not refusals. Row `state`, `value` and `body` are unchanged.

**Cost.** At most 256 bytes are kept for each ConstValue row of a page, only with `--types`: up to 256 KB for 1,000 rows. A String reading carries at most 252 characters of text and a Path reading at most 244 bytes of components; the printed `reading` is at most 7,000 bytes per row, so at most 7 MB for 1,000 rows (an adversarial bound the corpus does not reach). The corpus growth is a corpus-scale estimate, not a guaranteed maximum: the file with the most constant rows (51) is bounded by 850 bytes per row in a test; wall time is not measured.

**`heap_values.types` and `limits`.** The last `notes` item is now `reading is null unless the type code is a fixed-width scalar, a String or a Path and the body matches its layout`. `limits` is the slice 18 text, one space, then: A String or Path reading is the parser's byte rule (a 4-byte big-endian length and the bytes; PTH0, a total, a type and counted components) checked against the file. Text is ASCII only: the code page is not read, so bytes above 0x7F are given as hex. The meaning of a string or path, of path_type, and of any file, name or location is not claimed.

**Tests.** `tests/test_read_heap_strings_cli.py` ([fix], S1-S13, never skip) and `tests/test_read_heap_strings_cases.py` ([env], G1-G10, skip as a whole without `LABVIEW_ENVIRONMENT`; the second method is pylabview's `DataFillString` and `DataFillPath` in a subprocess and `struct` over the body bytes). The slice 18 test C11 counts both new files.

**Not verified.** No LabVIEW run. A text is ASCII only: the code page is not read and no corpus row separates ASCII from a code page. What a string or path names, and whether a path is absolute or relative, is not claimed; `path_type` has no label. The zero form is an observation; pylabview reads 4 of its 5 bytes. Eight corpus bodies (5 String, 3 Path) are longer than 128 bytes, so their row `hex` is `null` and only pylabview covers them; nothing above 148 bytes is measured, and `body-too-long` and `layout-mismatch` are tested with built bodies only. All corpus constants are in `BDHb` of 442 files from two sets; other versions and families are not covered. TypeDef, Refnum, Array, Cluster and LVVariant constants keep `type-not-scalar`.

## Reading slice 20: typedef constants

Spec: `docs/research/0311-reading-slice20-spec.md` (sha256 `c88db8e0273abbe1cbd00be9e750fb21063b345139ec4f3fc4ade4305086cb68`, changed-scope review #1405 CLEAR), measurements `docs/research/0311-reading-slice20-measurements.md` (sha256 `8d2e0870e95cf5eca358d4a46eb8bc8085a12d4acd9ed5a0004c9e0ac124f153`). No LabVIEW was run for the spec, the measurements or the implementation; a name and a reading are the parser's rules checked against the file, not LabVIEW's meaning of a typedef.

No new flag, command, envelope field or refusal. With `--types` the `OF__ConstValue` rows of type code `0xF1` (TypeDef; 107 corpus rows in 72 files, all `BDHb`) get one new key `typedef` in their `type` object, after the nine slice 17 keys and before `reading`; every other row is byte-identical to slice 19, and without `--types` the output is byte-identical to slice 12.

**`typedef`.** `{"flag": u32, "name": [{"length", "text"} ...], "inner_code": n, "inner_label": str or null}`. `flag` is the u32 at the start of the descriptor payload, not interpreted. `name` is the qualified name as stored, one item per part, with the String `text` and `hex` rule (a byte above 0x7F gives `text` `null` and `hex`). `inner_code` is the type code of the nested descriptor and `inner_label` its pylabview `TD_FULL_TYPE` name. The `reading` is the byte rule of `inner_code` through the same reader as slice 18 and 19 (`form`, `width`, `body_width`, `value`; no key about the typedef; item for an enum since slice 26): 66 corpus rows read as uint16 (65 with inner `0x16`, 1 with `0x06`) and 6 as int32; the 35 Cluster rows (inner `0x50`) get a name and `reading` `null` with `type-not-scalar`.

**`typedef-layout`.** A new `reading_reason` value, not a refusal: `typedef` and `reading` are `null` and the command still exits 0 when the descriptor payload is under 12 bytes, has more than 16 parts or more than 1024 name bytes, a part or the nested header runs past the payload, or the nested size minus 4 differs from the bytes left. The corpus has 0 such rows. An inner code without a reading rule (including a typedef of a typedef) is `type-not-scalar`.

**Bound.** The name holds at most 16 parts and 1024 bytes of source text, so a `typedef` object is about 100 bytes in the corpus (names up to 70 bytes) and at most about 8 KB as printed with `indent=2` (control bytes escaped as `\u00XX`).

**`heap_values.types` and `limits`.** The last `notes` item now also names the TypeDef inner rule and `typedef-layout`. `limits` ends with one more sentence: A TypeDef constant (type code 0xF1) is given the qualified name as stored in the descriptor, not LabVIEW's meaning of it; its reading is the byte rule of the inner type; the typedef flag is not decoded.

**Tests.** `tests/test_read_heap_typedef_cli.py` ([fix], T6-T15, never skip) and `tests/test_read_heap_typedef_cases.py` ([env], T1-T4, skip as a whole without `LABVIEW_ENVIRONMENT`; the second method is a byte walk of the descriptor in the test). The slice 18 test C11 counts both new files.

**Not verified.** No LabVIEW run. The `flag` (9 distinct values) is not decoded; a `0x16` value (pylabview's `UnitUInt16`) and a `0x06` value are numbers with no LabVIEW meaning (slice 26 gives an enum's stored item name in item). Cluster, Refnum, Array and LVVariant constants stay unread. Files older than the corpus may store the name or the nested size differently and most likely end `typedef-layout`; unverified. Inner String and Path are tested on built bytes only; `BDHP` rows with `0xF1` are 0 and untested.

## Reading slice 21: cluster constants

Spec: `docs/research/0316-reading-slice21-spec.md` (sha256 `4826341f04108c8062d9d2032a1f09a0f5d8c9b1555a70d270b014ee86bd518b`, changed-scope review #1421 CLEAR), measurements `docs/research/0316-reading-slice21-measurements.md` (sha256 `64100b9fc64169b11c2bc73ddf701051e1448fef4ea2b3413f7285a83f4dc28d`). No LabVIEW was run for the spec, the measurements or the implementation; a cluster reading is the parser's byte rule of its elements checked against the file, not LabVIEW's meaning of a cluster.

No new flag, command, envelope field, refusal or exit code. With `--types` an `OF__ConstValue` row whose type code is `0x50` (Cluster), or `0xF1` (TypeDef) with inner code `0x50`, gets a `reading` that is the ordered readings of its elements. Without `--types` the output is byte-identical to slice 20; rows of other codes are unchanged (a 257-byte String is still `body-too-long`, a 257-byte int32 `width-mismatch`).

**Shape.** `reading` is `{"form": "cluster", "width": W, "body_width": B, "value": {"count": N, "elements": [E, ...]}}` with `E` = `{"type_code", "type_label", "reading", "reading_reason"}`. An element `reading` has the slice 18-20 shape (scalar, String, Path), a Cluster element has the same cluster shape with `body_width` equal to `width`, and a TypeDef element has `type_code` `0xF1` and the reading of its inner type. `W` is the bytes consumed, `B` is `W` (exact) or `W + 1` (zero form: the same walk on zero bytes plus one trailing `0x00`; an empty cluster is body `00`). The elements follow one another with no padding; the count, the element references and the label length come from the descriptor. A Path element has no zero form, so a zero body with a Path element is `layout-mismatch`.

**All or nothing.** When any element, at any depth, has no rule (Array `0x40`, Refnum `0x70`, Picture `0x33`, LVVariant `0x53`, any other code) the cluster `reading` is `null` with `reading_reason` `element-unread`: after an unread element the next offset is unknown. An element `reading_reason` is always `null` in the output; the key is kept for a later slice. On the corpus (58 rows, 43 files, all `BDHb`): 42 are read (16 direct, 26 through a TypeDef; 23 exact, 19 zero form), 16 are `element-unread` (10 Array, 5 Refnum, 1 Picture), and none is `layout-mismatch` or `cluster-layout`; `type-not-scalar` goes from 229 to 171 rows and the readings from 968 to 1,010.

**Reasons.** New field values, not refusals: `element-unread` and `cluster-layout` (the descriptor does not fit: a count above 64, an element reference not below the cluster's own index, a label that does not fit or payload bytes left, more than 4 levels, or more than 256 element objects in the row). In force for clusters: `type-unresolved`, `typedef-layout` (the row, or a TypeDef element), `body-too-long`, `boolean-range`, `float-nonfinite`, `width-mismatch` and `layout-mismatch` (short or trailing body, String or Path length past the end); an element's own reason becomes the cluster's. The order is `type-unresolved`, `typedef-layout`, the plan (`cluster-layout`, `typedef-layout`), `element-unread`, `body-too-long`, then the byte walk.

**Caps and cost.** `CLUSTER_KEEP` is 4096 bytes for cluster bodies (a larger body is `body-too-long` unless it is `element-unread`); `BODY_KEEP` stays 256 for every other row. `CLUSTER_MAX_DEPTH` 4, `CLUSTER_MAX_ELEMENTS` 64 and `CLUSTER_MAX_ROW` 256 guard only malformed files (the corpus has at most 30 elements and 3 levels). At most 4096 bytes are kept for each ConstValue row of a page, only with `--types` (4 MB for 1,000 rows). The printed `reading` of the largest shape (4 levels, 252 Boolean and one Path of 3,832 empty components, 256 element objects, 4,096 bytes) is 805,084 bytes with `indent=2` and 121,617 bytes compact in a test; the bound stated is at most 810,000 and 125,000 bytes per row. Path components are not capped, so a page of 1,000 such rows is about 810 MB with `indent=2`; `--limit` lowers it, and no page byte cap is added.

**`heap_values.types` and `limits`.** The last `notes` item now also names the Cluster rule, `element-unread` and `cluster-layout`. `limits` ends with one more sentence: a Cluster constant is read as the parser's byte rule of its elements in order, with no padding; the label, the element names and the meaning of the cluster are not claimed, and an element without a rule leaves the whole cluster unread.

**Tests.** `tests/test_read_heap_cluster_cli.py` ([fix], F1-F7, never skip) and `tests/test_read_heap_cluster_cases.py` ([env], K1-K4, skip as a whole without `LABVIEW_ENVIRONMENT`; the second method is a test-side walk of the VCTP descriptor and the body). The slice 18 test C11 counts both new files.

**Not verified.** No LabVIEW run. The label, the element names and the order of elements on a front panel are not read; a value is a number or text with no LabVIEW meaning. Array, Refnum, Picture and LVVariant elements stay unread (the next slices). A Path element in a zero-form body has no corpus instance and is refused by rule. The caps are chosen from the corpus maximum, not from LabVIEW limits. FPHb has no cluster constant row in the corpus.

## Reading slice 22: heap wires

Spec: `docs/research/0317-reading-slice22-spec.md` (sha256 `ed2965bc7305cf41a75f3662e02f918b8d390954b5a9fe4cc5b71c426f831c22`, changed-scope review #1432 CLEAR), measurements `docs/research/0317-reading-slice22-measurements.md` (sha256 `609ac3339c1803e8debfbbdbd27624df964650948eabd0a895a0862a60301387`, cited M§n). No LabVIEW was run for the spec, the measurements or the implementation. The command `read-heap-wires` lists the signals of the `BDHb` heap of one file, each with its terminals (the first listed is called the source, the rest sinks), the node each terminal belongs to, the terminal's `OF__objFlags` value and the bytes of the signal's `OF__compressedWireTable` with a form label. It is a byte rule fitted on one corpus family (415 files of `actor-framework/`), not LabVIEW's meaning of a wire, a source or a sink. No wire table field is decoded; no geometry, wire direction as dataflow, execution order or data type is claimed.

```
PYTHONPATH=src python3 -B -m lvagent read-heap-wires FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]
```

`--heap` is required and has one choice, `BDHb` (`FPHb` and `bdhb` are `usage`, exit 1). `--offset` (from 0, default 0) and `--limit` (1 to 1000, default 200) page `heap_wires.signals.signals` only; every other field is complete on every page. Stdout is one JSON object written with `json.dumps(result, indent=2)`. The file is opened for reading, read once, never written; stdlib only, no `zlib` outside `heapread.py`, no pylabview. The command is in `READ_COMMANDS` (through `HEAP_WIRES_COMMANDS`). The `usage` message of an unknown command lists `read-heap-wires` after `read-heap-refs`.

### Rule

One pass over the entries of the heap. A **term definition** is an open entry with tag -6, class (last attribute -2) 21 (`SL__term`) or 22 (`SL__fPTerm`) and an attribute -3; the lowest entry index of a uid defines it and each later one adds 1 to `duplicate_term_uids`. Its **node** is itself for class 22; for class 21 the parent of its parent when its parent is an open `OF__termList` (tag 268) entry; else none. `term_index` is the number of entries before it among the children of that list (null for class 22 and without a node). `obj_flags` is the big-endian value of the last child leaf with tag 172 and a body of 1 to 4 bytes. A **signal** is an open entry with tag -6 and class 23; its terminals are the leaf children with attribute -3 of its first child open entry with tag 268, in order (the first 16 are listed, `terminal_count` counts all). A terminal is `resolved` when it has a definition and a node, else `unresolved`; a signal is `tied` when it has at least one terminal and all are resolved. The **wire table** is the first child leaf with tag 456; its `form` is `S` (the body `01` and two terminals), `G` (two terminals, first byte b0 at least 2, and 2*(b0-2) varints from offset 2 end exactly at the length), `T` (at least two terminals, b0 at least 1 and b0-1 varints from offset 2+(b0-1) end exactly at the length), else `unparsed`; a varint is a byte below 0xff, or 0xff and two bytes. A class 21, 22 or 23 on another tag is ignored.

### Output

The slice 1 object with a 17th field `heap_wires` (`null` unless `status` is `read`); `message` is "heap wires listed as computed; see limits". `heap_wires`, in order: `selected`, `block`, `save_versions`, `compression`, `framing`, `names` (as slice 11), `rule` (eight fixed strings), `summary` and `signals`. `summary` counts every signal of the heap, not the page: `signals`, `terminal_refs`, `tied`, `untied`, `same_node_signals` (tied signals with two terminals on one node, counted and unexplained), `source_flag_agree` (tied signals whose first terminal has no objFlags bit 0xC000 and every other has one), `duplicate_term_uids`, `wire_forms` (`none`, `S`, `G`, `T`, `unparsed`). `signals`: `total_signals`, `offset`, `limit`, `returned`, `next_offset`, `terminal_limit` 16, `hex_limit` 64 and the rows in heap order: `signal` (ordinal), `index`, `offset`, `uid`, `state`, `terminal_count`, `terminals_truncated`, `terminals` (`uid`, `role`, `state`, `class_name`, `node` {`index`, `uid`, `class_name`}, `term_index`, `obj_flags`) and `wire_table` (`index`, `offset`, `length`, `hex` of the first 64 bytes, `form`; null without a table).

The `limits` words: "No LabVIEW was run. A signal, its terminals and its wire table are the parser's reading of a byte rule fitted on one family of files. The first listed terminal is called the source because it agrees with the objFlags bits 0xC000 in the files read; this is not LabVIEW's meaning of a source, a sink or a wire. The wire table form is a fitted length rule; its flag byte, point section and numbers are not understood and no geometry is claimed. Two terminals of one signal on one node are counted and unexplained. No execution order, data type or behaviour is claimed."

### Exit codes and reasons

Slice 5 and 9 reasons and exit codes, no new reason: `usage` and `internal` 1, `path-not-regular-file` 1, `unsupported-family` 3, `original-hash`, `file-too-large`, `rsrc-*`, `heap-block-missing`, `heap-block-ambiguous`, `heap-decompression`, `heap-too-large`, `heap-length-prefix`, `heap-reserved-scope`, `heap-sizespec-5`, `heap-truncated`, `heap-unbalanced` and `heap-entry-limit` (2,000,000 entries) 2. The first failing entry decides and a refusal carries no partial list. Not refused: an unresolved terminal, a duplicate term uid, a signal with no term list or no wire table, a wire table no form fits, a heap without a signal (zero counts), `--offset` past the end (0 rows, `next_offset` `null`).

### Reading slice 22 limits and tests

Caps: heap 16 MiB, 2,000,000 entries, `--limit` 1000, 16 terminals and 64 hex bytes per row. Cost: time is O(entries), about one million entries per second without decompression (M§Cost, prototype); memory is O(term definitions + terminal references + signals + depth + page). Output bound: a page of 1,000 rows of 16 terminals with 4-byte objFlags on class 47 nodes is at most 6,800,000 bytes with `indent=2` and 3,200,000 bytes compact (test T6). Tests: `tests/test_read_heap_wires_cases.py` ([env], W1-W4, skips as a whole without `LABVIEW_ENVIRONMENT`) and `tests/test_read_heap_wires_cli.py` ([fix], T1-T9, never skip); the slice 18 test C11 counts both. Unverified (spec `## Gaps`): no LabVIEW was run, so "source", "sink", "node" and "wire" are byte rules; the rule is fitted on one corpus family with no held-out set and the mask 0xC000 was chosen after seeing the data; the wire table fields are not understood and `form` is a length rule; the 640 same-node signals are not explained; `term_index` of a class 22 terminal is null; the cost figures are from a prototype, and a full page beside about 990,000 definitions was not measured.

## Reading slice 23: refnum constants

Spec: `docs/research/0320-reading-slice23-spec.md` (sha256 `864e27ebd7dc1e46c7222f315a2b1c69e5220686accf152acb87ebcf14c36565`, with the text corrections of spec review #1446), measurements `docs/research/0320-reading-slice23-measurements.md` (sha256 `31c878aa27823fb98a14f8609f5738c6675a3206636abe02ab4e2dc070233f8c`). No LabVIEW was run for the spec, the measurements or the implementation; a refnum reading is the parser's byte rule, not LabVIEW's meaning of a refnum or a class.

No new command, flag, row field, `reading_reason`, refusal or exit code. With `--types` a Refnum (`0x70`) constant of kind 8 (control refnum) or 30 (class constant) is read as a direct row, through a TypeDef (`0xF1`) and as a Cluster element (which keeps `type_code` `0x70` or `0xF1`). The kind is the first 2 bytes of the descriptor payload (also of one nested in a TypeDef); of the rest, only the class name that slice 26 gives and the class code that slice 31 gives are decoded. Output without `--types` is byte-identical. This replaces the statements of slices 18-21 that a Refnum is not read, for these two kinds.

**Kind 8.** `{"form": "control-refnum", "width": 4, "body_width": 4|5, "value": u32}`: a 4-byte big-endian number, or five zero bytes (value 0); any other body is `width-mismatch`.

**Kind 30.** `{"form": "class-refnum", "width": W, "body_width": W, "value": {"names": [{"length", "text"}, ...], "version": [0, 0, 0, 0]}}`; a part that is not ASCII has `text` `null` plus `hex`. The body is `[u32 BE 1][u8 L][name block, L bytes][zero pad until 1+L is a multiple of 4][8 zero bytes]`; the name block is one or more parts `[u8 length >= 1][bytes]` followed by one `0x00`, all inside `L`. Any other body (including `n` other than 1, no part, a nonzero pad or version, a byte short or left, five zero bytes) is `layout-mismatch`. A direct body above 256 bytes (`BODY_KEEP`) is `body-too-long`; a Cluster body is limited by `CLUSTER_KEEP` (4096) as before.

**Reasons.** `type-not-scalar` (direct) and `element-unread` (element) remain for other refnum kinds and for a descriptor payload shorter than 2 bytes. An element that does not fit is `layout-mismatch` and leaves the whole cluster unread. A TypeDef of a Refnum that does not fit is `typedef-layout`.

**Corpus.** All in `BDHb`: 128 direct rows (64 of each kind) and 5 Cluster rows (2 hold kind 30, 3 hold kind 8) gain a reading; constant readings go from 1010 to 1143, `type-not-scalar` from 171 to 43, `element-unread` from 16 to 11 (10 Array, 1 Picture). All 133 new readings are on `raw` rows. No TypeDef of a Refnum occurs in the corpus (synthetic tests only).

**Tests.** `tests/test_read_heap_refnum_cli.py` ([fix], F1-F9, never skip) and `tests/test_read_heap_refnum_cases.py` ([env], K1-K7, skips as a whole without `LABVIEW_ENVIRONMENT`). The slice 18 test C11 counts both new files.

**Not verified.** No LabVIEW was run, and no LabVIEW meaning of the refnum, the class, the names or the version is claimed. Not observed in the corpus, so untested against files: `n` 0 or above 1, a nonzero version, per-level data, a nonzero kind-8 value (given as a number) and a TypeDef of a Refnum. Rejecting a name block with no part is a choice of the spec. `FPHb` and other refnum kinds have no constant rows in the corpus.

## Reading slice 24: diagram graph

Spec: `docs/research/0321-reading-slice24-spec.md` (sha256 `30fb4a236d16f40e7ce4cc9f8865695e399a8c17cbd3a13fa590e811785bc934`, with the text corrections of spec review #1467), measurements `docs/research/0321-reading-slice24-measurements.md` (sha256 `f1d5854b257415b12ab9623a25d1204dcd958b358ff620b57f74133bd4c5ae57`). No LabVIEW was run. The command `read-diagram-graph` lists in one call the block diagram's nodes with terminals, types, constants, labels, frames and signal peers. Left out: callee names, geometry, flags; function nodes carry `primResID`, `primIndex` and a name from a table since slice 41; enum item names are given since slice 26, stored frame case values and loop tunnel modes since slice 29.

```
PYTHONPATH=src python3 -B -m lvagent read-diagram-graph FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]
```

`--limit` is 1 to 1000 (default 200) and `--offset` is 0 or more (default 0); both count nodes (comments with `--texts`, see Reading slice 30). The limits text of the result is:

No LabVIEW was run. Nodes, terminals, diagrams, frames and peers are the parser's reading of heap entries under the listed rules, checked on one family of files. A node is not given a callee name, function.name is looked up from two stored numbers in a table made from labels of one LabVIEW version and an authoring record (not read from this file, not checked in LabVIEW), a slot is not a verified connector index, and source and sink come from the listed order of a signal, not from LabVIEW's meaning of wire direction. A label is stored text, not a verified callee or terminal name; a terminal label is the one stored in the terminal's VCTP type descriptor, the stored name of a type, which for a subVI terminal normally but not always equals the callee's terminal name. Frame values, default frames, tunnel modes and paired registers are unverified. No execution order or behaviour is claimed, except function_names.operand_order. Node, method, XNode and item names are stored bytes, not what LabVIEW displays; XNode text is read for Error Ring only.

**Keys.** `diagram_graph` without `--texts`: `selected, block, front_panel_block, save_versions, compression, framing, names, types, rule, function_names, summary, nodes` (`function_names` since slice 41). `summary`: `nodes, terminals, signals, unowned_terminals, unresolved_refs, duplicate_term_uids`. `nodes`: `total_nodes, offset, limit, returned, next_offset`, the caps, `labels_unread` (since slice 28) and the rows `nodes`. Row: `node, index, offset, uid, class_name, function, diagram, chain, chain_truncated, frame_of, frame_count, frames, shown_frame, default_frame, case_values, label, label_hex, label_truncated, selector_text, selector_text_hex, selector_text_truncated, node_name, node_name_hex, node_name_truncated, method_name, method_name_hex, method_name_truncated, xnode_name, xnode_name_hex, xnode_name_truncated, xnode_text, xnode_text_hex, xnode_text_truncated, xnode_state_bytes, terminal_count, terminals_truncated, terminals`. Terminal: `slot, uid, dco, dco_class, tunnel, item_name_count, item_names, item_names_truncated, type, flat_index, label, label_hex, label_bytes, label_truncated, const, i, pair, signal, role, peer_count, peers`. `case_values` and `tunnel` are since slice 29. Absent values are null.

**Rules in short.** A node is a classed array element of a diagram's node lists or of a sequence list that owns a term list or sequence list or is a label, and every front panel terminal. `chain` lists `<structure uid>.<frame position>` per enclosing frame, outermost first; a flat sequence frame reports its own component as `frame_of`. `slot` is the position in the node's term list (null for a front panel terminal). The first listed terminal of a signal is called the source; a peer is `[node uid, slot]`. A terminal's `type` and `flat_index` are those of the `OF__typeDesc` of its DCO, with one exception: for a terminal of an `sRN` node whose DCO names a DCO by `OF__innerLpTunDCO` that has a `OF__typeDesc` (the inner side of a loop tunnel), they are those of the named DCO, so an auto-indexed tunnel shows the element type inside the loop and the array type outside; a missing named DCO changes nothing and refuses nothing. `dco` and `dco_class` stay those of the tunnel. In the corpus 288 tunnels hold the field, all inline, and 207 inner terminals differ from the outer type. A front panel terminal's type and label come from the `FPHb` heap; since slice 26 the label is that of the first `SL__label` with `OF__partID` 16, null without one. Since slice 28 a terminal's `label` is the one stored in the type descriptor of its `flat_index` (see Reading slice 28). A constant is given for a terminal of an `sRN` node that holds a `ConstValue`, read as `read-heap-values --types` does; one whose compact JSON exceeds 8,192 bytes is `reading-too-long`.

**Caps.** Per row 64 terminals, 16 peers, 256 text bytes (128 for a terminal's type label), 64 frames and the innermost 32 chain components. A page ends before a row that would pass 4,000 listed terminals, 64 constants, (since slice 27) 512 listed item names or (since slice 29) 512 listed case ranges and strings; the first row is always listed. Before slice 26 a page within all the caps could reach 18,606,093 bytes of stdout; its name table adds at most 228,165, and the stored names of slice 27 added 6,391,919 bytes to a page at their caps whose texts are all control characters (2,795,631 with non-ASCII bytes).

Refusals and exit codes are those of `read-heap-wires`, `heap-sizespec-5` among them; no reason is new. A symlink or other non-regular path is `path-not-regular-file`, exit 1. Both heaps and the type list are read for every node page (`--texts` reads no types). Unverified: slot as connector index, signal direction, frame and default values, label as callee name, `pair` as the other register side.

## Reading slice 30: VI description and whole comments

Contract: `docs/research/0329-reading-slice30-measurements.md` (sha256 `1b5877f8f1f040958421d5f250c9016c1769824c253c5d6633d6d664bcfb6530`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1526 VERDICT CLEAR. No LabVIEW was run.

```
PYTHONPATH=src python3 -B -m lvagent read-diagram-graph FILE --heap BDHb --expect-sha256 HEX --texts [--text-offset N] [--offset I] [--limit L]
```

With `--texts`, `diagram_graph` holds the VI description and the diagram comments instead of the node listing; without it the output is as before. `--text-offset` is 0 or more (default 0) and is a `usage` error without `--texts`. `--offset` (default 0) and `--limit` (1 to 1000, default 200) page the comments. The envelope, the limits text, the checks and the refusals are those of the plain command up to and including the reads of both heaps; types are not read, and no reason is new.

**Keys.** `diagram_graph`: `selected, block, compression, text_offset, text_limit, page_text_limit, vi_description, comments`. `vi_description`: `strg_blocks, offset, text, text_hex, text_bytes, text_truncated`. `comments`: `total_comments, offset, limit, returned, next_offset, entries`. Entry: `node, uid, diagram, text, text_hex, text_bytes, text_truncated`.

**Description.** The first `STRG` block in table order (`strg_blocks` counts all): a UInt32 length, then the text; bytes after it are not text. `offset` is the file offset of the text. Without a block, with a payload under 4 bytes, or with a length that passes the payload, the five other keys are null.

**Comments.** The entries are the `SL__label` rows of the plain listing, in the same order, with its `node`, `uid` and `diagram`; the text is the `OF__text` leaf of the label's `OF__textRec`, its four keys null without one. A single `00` byte is returned as stored. A malformed body is never a refusal.

**Window and page.** Each text is its stored bytes from `--text-offset` N, at most 4,096: an all-ASCII window gives `text` and a null `text_hex`, otherwise hex and a null `text`; no decoding or line-end conversion. `text_bytes` is the whole stored length; `text_truncated` means it passes N + 4096, and N past the end gives `""`. N applies to every text of the call. A page of comments ends before an entry that would take the sum of window bytes over 16,384; the first entry is always listed. The description does not count and is on every page. For the rest of a long text call again with `--text-offset 4096`, `8192`, ...; for one comment add `--offset I --limit 1`, `I` its position among the comments.

**Cost.** Stdout on `Send Error Report.vi`: 3,607 bytes, with the description and comment whole. At the caps with control characters only (6 bytes each in JSON) a description and four comments of 4,096 bytes are about 126,000 bytes; each entry adds about 200 bytes besides its text, which matters only with a large `--limit`.

**Left out:** front panel free labels, node, terminal and structure labels, primitive names, tip strips, control documentation, selector strings.

Unverified (needs LabVIEW): that `STRG` is the text shown as VI Description; that every `SL__label` row is a visible free comment; the encoding of non-ASCII bytes; how LabVIEW renders CR, `00` or markup; LabVIEW's own length limits.

## Reading slice 25: connector pane

Spec: `docs/research/0324-reading-slice25-spec.md`, measurements `docs/research/0324-reading-slice25-measurements.md`. No LabVIEW was run. The command `read-connector-pane` lists the connected connector pane slots of one VI file: slot number, control label, type, direction. It reads the `FPHb` heap only, so there is no `--heap`.

```
PYTHONPATH=src python3 -B -m lvagent read-connector-pane FILE --expect-sha256 HEX [--offset N] [--limit N]
```

`--limit` is 1 to 1000 (default 200) and `--offset` is 0 or more (default 0); both count rows. The limits text of the result is:

No LabVIEW was run. Slots, the pattern id, the slot count, labels, types and directions are the parser's reading of FPHb entries under the listed rules, checked on one family of files. A slot is not verified to be the connector index LabVIEW shows, con_id is a raw number with no geometry, and direction is bit 0 of the stored object flags, not LabVIEW's meaning. Empty slots are not listed. Default values and wiring requirement flags are not read. A label is stored text, not a verified terminal name. No behaviour is claimed.

**Keys.** `connector_pane`: `selected, block, save_versions, compression, framing, rule, summary, con_id, slot_count, slots, named_types`. `summary`: `connected`. `slots`: `total_rows, offset, limit, returned, next_offset, text_limit, rows`. Row: `slot, dco, ddo_class, label, label_hex, label_truncated, type, flat_index, direction, obj_flags`. Absent values are null. A label is the first 256 bytes, ASCII as `label`, otherwise hex in `label_hex`.

**Naming the slots of a called VI.** The command reads one file and does no callee lookup. Find the callee file with `read-link-entries` on the caller (the path whose file name is the node label), run `read-connector-pane` on it, and join `rows[].slot` to the node's terminal `slot` from `read-diagram-graph`.

Refusals and exit codes are those of `read-diagram-graph`, with `FPHb` as the only heap; no reason is new. Unverified: that slot numbers, `con_id`, `slot_count` and the direction bit mean what the connector pane shows.

## Reading slice 26: type names

Spec: `docs/research/0325-reading-slice26-spec.md`, measurements `docs/research/0325-reading-slice26-measurements.md`, with the text corrections of spec review #1493. No LabVIEW was run. Three commands give the names stored in the type descriptors: `read-diagram-graph`, `read-connector-pane` and `read-heap-values --types`. No new command, flag, `reading_reason`, refusal or exit code. Output of `read-heap-values` without `--types` is byte-identical.

**Names.** Enum items (codes `0x15`, `0x16`, `0x17`) and the name parts of a class refnum (code `0x70`, subtype `0x1E`), direct or inside one TypeDef (`0xF1`); since slice 34 also the name parts of every other TypeDef. A class name block that does not end in 0 is one name (pylabview's rule; 18 corpus descriptors, all `LabVIEW Object`). An enum or class refnum that does not fit the layout is not named: no `item` and, outside a TypeDef, no table row, never a refusal.

**Keys.** `types` (`read-diagram-graph`, `read-heap-values --types`) holds `named_types` (followed only by `refnum_classes`, slice 31), and `connector_pane` ends with it, after `slots`. `named_types`: `total`, `truncated`, `rows`, over the `flat_index` of every row of the page. Row: `flat_index, kind, typedef, typedef_reason, count, names, truncated`; `kind` is `enum`, `class` or, since slice 34, `typedef` (a TypeDef without readable enum or class names, `count` 0), `typedef` the name parts of the TypeDef or null, `count` the true number of names. Names are `{"length", "text"}`, with `text` null and `hex` for a byte above 0x7F. Join a terminal's or slot's `flat_index` with `rows[].flat_index`.

**`item`.** The last key of the `reading` of an enum constant: the stored item at index `value`, or null when `value` is out of range. It is read from the full item list and spends no page budget. Cluster readings and their elements have none.

**Caps.** 128 names per row, 64 rows, 1,024 names and 16,384 name bytes per page, spent in row order; typedef parts count toward the page budgets, not the 128. At the caps the table added at most 228,165 bytes of stdout in slice 26; the `typedef_reason` key of slice 34 adds 2,304 more on 64 rows where it is null, and 122,519 was the slice 26 size of an all-ASCII table without typedefs. An `item` counts toward the 8,192 bytes of a graph constant. Only a TypeDef name near its 1,024-byte cap together with a long item, both of control characters, passes it (1,024 and 255 bytes do); the constant is then `{"value": null, "reason": "reading-too-long"}`, as for any constant over the limit. `item` adds 117 bytes for a 19-character name and at most 1,629 bytes per enum constant (255 control characters) in `read-heap-values`, so at most 1,629,000 bytes on a page of 1,000 rows; in `read-diagram-graph` a page is limited by 64 constants (a first row may hold up to 64) and the 8,192 bytes of each.

**Sizes.** As measured in slice 26, added stdout on `Actor Core.vi` at the default limit, fixed texts included: graph 5,848 bytes (11 rows), pane 1,107 (2), `read-heap-values --types` 5,732 (9), with `--tag OF__ConstValue` 1,830 (1). Page maxima in the corpus: 22 rows, 90 names, 1,286 bytes; widest enum 67 items.

**Label correction.** The label of a front panel terminal in `read-diagram-graph` is that of the first `SL__label` with `OF__partID` 16 in the `OF__partsList`, null without one, as in `read-connector-pane`. 9 labels in 4 corpus files differ from slice 24.

**Corpus counts.** 415 files: 352 enums and 1,128 class refnums, all named; 129 enum constants, none out of range.

**Left out.** Enum items and class names on `read-type-list` rows (slice 34 gives only the TypeDef name); element types of arrays, clusters, queues, data value refs and events (an array of `Actor` still shows `Array`); enum members inside cluster constants; control refnum classes (given since slice 31 in refnum_classes); the other refnum subtypes; the extra u32 that pylabview reads below 8.6.1 (not seen in the corpus, 20.0-24.0).

**Not verified.** No LabVIEW was run: what LabVIEW displays for these names or items; that a named class, library or typedef file exists; that a class name is the wire's type in LabVIEW's sense; that the part-16 label is the label LabVIEW shows.

## Reading slice 27: stored names

Spec: `docs/research/0327-reading-slice27-measurements.md`. No LabVIEW was run. `read-diagram-graph` shows the names the block diagram heap stores as bare bytes: the class and method names of nodes, the property names of terminals, and the name and text of XNodes. No new command, flag, refusal, `reading_reason` or exit code; every key is always present. `read-connector-pane`, `compare-heap-tree` and `read-heap-tree` are unchanged.

**Row keys**, between `selector_text_truncated` and `terminal_count`. Each text is three keys, `X`, `X_hex`, `X_truncated`.

- `node_name`: the first direct `OF__nodeName` of any node (the class name on property, invoke and event registration nodes).
- `method_name`: the first direct `OF__methName` of any node.
- `xnode_name`: the first direct `OF__displayName`, of an `SL__xNode` only.
- `xnode_text`: of an `SL__xNode` whose whole name is `Error Ring`, the second of the two strings (each a 4-byte big-endian length and its bytes) that open `OF__StateData`; all three null when either does not fit in the body. The first string and the rest are not read.
- `xnode_state_bytes`: the length of the `OF__StateData` body of an `SL__xNode`, else null. A number with both `xnode_text` and `xnode_text_hex` null means state that is present and not decoded.

**Terminal keys**, between `dco_class` and `type` (since slice 29 between `tunnel` and `type`), from the first direct `OF__propList` of the terminal's DCO definition. `item_name_count` is the number of its elements, `item_names` the first 8 in file order as `{name, name_hex, name_truncated}` (from `OF__PropItemName`; three nulls for an element without one), `item_names_truncated` whether there are more than 8. All three are null without a list.

**Text rule**, as for labels: the first 256 bytes; all ASCII gives the string and a null `_hex`, otherwise hex and a null string; `_truncated` means the body is longer than 256 bytes. An absent field is three nulls, an empty one `""`, null, false. A malformed body is never a refusal.

**Caps.** `nodes` gives `item_name_limit` (8) and `page_item_name_limit` (512). A page ends before a row that would pass 512 listed item names; the first row is always listed. On a page at the caps the new keys added 6,391,919 bytes of stdout with texts of control characters, 2,795,631 with non-ASCII bytes.

**Sizes.** On `Derive Target Method Name.vi` (22,941 bytes) the graph's stdout grew from 117,292 to 153,982 bytes.

**Left out.** `OF__PropItemCode`, `OF__methCode`, the XNode code and category strings, the state of any other XNode, joining the two names of a nested property, invoke parameter names (not in the block diagram heap; slice 28 shows the type label stored for these terminals).

**Not verified.** No LabVIEW was run: that LabVIEW shows these bytes as the node header, property rows, method row or ring value; the meaning of a two-name item; the encoding of non-ASCII names; the `OF__StateData` layout for other LabVIEW or Error Ring versions (all 22 blobs come from one corpus); that the stored entry is the selected one.

## Reading slice 28: terminal labels

Spec: `docs/research/0327-reading-slice28-measurements.md`. No LabVIEW was run. `read-diagram-graph` shows on every terminal the label stored in the terminal's own type descriptor: bundle and unbundle elements, subVI terminals, constants and all others. No new command, flag, refusal, `reading_reason` or exit code. The output of `read-heap-values` and `read-connector-pane` is unchanged.

**Terminal keys**, between `flat_index` and `const`, in this order. `label`: the first 128 stored bytes when these are all ASCII, else null. `label_hex`: the hex of these bytes when one is not ASCII, else null. `label_bytes`: the stored length. `label_truncated`: `label_bytes` is over 128; `label` or `label_hex` then holds the first 128 bytes. All four are null when `flat_index` is null, the descriptor stores no label (flag `0x40` clear) or the label is unread. An empty stored label is `""` with `label_bytes` 0.

**`nodes` keys.** `label_limit` (128) and `labels_unread`: the listed terminals whose descriptor says it stores a label (flag `0x40`; the nested descriptor for a TypeDef) that no rule reads, because its code or reftype has no rule or its bytes do not fit the rule. A TypeDef whose nested header does not fit counts too. It is never a refusal.

**Rule.** The label is a length byte, the bytes and a pad byte when needed, ending the descriptor payload. Its offset is computed from the type code (the table of the spec) and is never searched for from the end. For a TypeDef (`0xF1`) it is the nested descriptor's label. Codes and reftypes outside that table have no rule; no corpus descriptor of one stores a label. Codes `0x09`, `0x0B` to `0x0E` and `0x31` have a rule but no corpus descriptor, and `0x01` has no labelled one.

**Meaning.** It is the stored name of a type. For a constant it equalled the heap name label in the 916 corpus constants that have a non-empty one. For a subVI terminal it normally, not always, equals the callee's terminal name (2,267 connected pane slots equal, 10 differ). A class caption (the text `SubVI` on a class constant) is not a type label and is not shown.

**Sizes.** No page budget: page boundaries do not change. Per terminal the four keys add 136 bytes of stdout when null, at most 390 with non-ASCII bytes and at most 902 with control characters, so at most 3,608,000 bytes on a page of 4,000 terminals. Stdout at slice 28 on `Send Error Report.vi` 36,407 bytes, `Derive Target Method Name.vi` 177,778, `Actor Core.vi` 165,038 (32,787, 153,982 and 142,929 before this slice).

**Corpus counts.** 415 files, 30,798 listed terminals: 20,920 labelled, 9,878 without a label flag, 0 unread.

**Not verified.** No LabVIEW was run: that LabVIEW shows these bytes on a terminal or constant; that the slot is the connector pane slot; that `OF__i` in depth-first order is LabVIEW's element numbering; why five `Enqueue.vi` calls differ from their callee; how newline or non-ASCII labels are encoded and displayed (the corpus has no non-ASCII one).

## Reading slice 29: case values and tunnel modes

Spec: `docs/research/0328-reading-slice29-measurements.md`. No LabVIEW was run. `read-diagram-graph` shows the selector values stored for the frames of a case structure and the mode stored for a loop tunnel. No new command, option, refusal, `reading_reason` or exit code; both keys are always present. The other commands are unchanged.

**Row key `case_values`**, after `default_frame`. Null unless the row is an `SL__select` with a range list (`OF__SelectRangeArray32` or `OF__SelectRangeArray64`). Keys in order:

- `range_count`: the range elements stored.
- `ranges`: the first 64 in stored order, each `[frame, start, end, start_type, end_type]` (`OF__diagramIdx`, `OF__start`, `OF__end`, `OF__startRangeType`, `OF__endRangeType`), signed big-endian. A value is null if its field is missing, has no body or is longer than 8 bytes; an element that is not a range object is five nulls. The list is that of the 32-bit array if it has an element, else of the 64-bit one (no corpus file holds that one, so its layout is inferred from its name).
- `ranges_truncated`: `range_count` is over 64.
- `string_count`, `strings`, `strings_truncated`: the same for `OF__SelectStringArray`, the first 64 as `{text, text_hex, text_bytes, text_truncated}`: the first 128 bytes, a string in `text` when all ASCII, else hex in `text_hex`; an empty string is `""`. An element that is not stored bytes is four nulls.

**Reading the values.** `frame` is a position in the row's `frames` (which is cut at 64 and is not checked against it). Several ranges can name one frame, and they are not sorted by frame. Numbers, Booleans (0 False, 1 True), enums (the item position) and error clusters (0 No Error, also -2147483648 with types 3, 1; 1 Error, or codes) are stored in `start` and `end`. For a string selector both are positions in `strings`. The range types are printed as stored and not interpreted. A frame without a range is the default frame; `default_frame` stays as stored (-1: none), and null reads as 0. For a Boolean or error selector what that 0 means is unknown.

**Terminal key `tunnel`**, after `dco_class`. Null unless `dco_class` is `SL__lpTun`, else `{type, conditional}`; both sides of a tunnel carry the same one.

- `type`: `OF__TunnelType` as a signed number of 1 to 4 bytes, else null. In the corpus it was 1 on the 207 auto-indexing tunnels and absent on tunnels that do not index; 2 (6 loop outputs) is not named, and no other number has a meaning here.
- `conditional`: true when `OF__IsConditional` is stored as true (a header without a body), false when it is absent or stored as false, null when it has a body.

**`nodes` keys**, after `page_item_name_limit`: `case_range_limit` (64), `case_string_limit` (64), `page_case_value_limit` (512). A page ends before a row that would pass 512 listed ranges and strings together; the first row is always listed.

**Sizes.** Per row `case_values` adds 31 bytes of stdout when null; per terminal `tunnel` adds 30 when null and at most 117 as an object (107 for type 1, 110 for a null type), so at most 468,000 bytes on a page of 4,000 terminals. On built pages at the caps, against the same rows without case values: 8 rows of 64 strings of 128 control characters add 481,999 bytes, 4 rows of 64 ranges (8-byte values) and 64 such strings add 293,029. Stdout at slice 31 on `Send Error Report.vi` 38,249 bytes, `Derive Target Method Name.vi` 187,305, `Actor Core.vi` 173,495.

**Corpus counts.** 415 files: 318 case structures with 618 ranges and 47 strings; 408 loop tunnels, `type` 1 on 207, 2 on 6, absent on 195; 14 conditional.

**Left out.** Rendered selector labels, names of range types, enum item names of a case (see `named_types` for a terminal's enum), a resolved default frame, `OF__DefaultTunnelType`, the stop condition of a while loop, event and disable structures.

**Not verified.** No LabVIEW was run: what LabVIEW displays or executes for any of these values; range types 1 and 3; the default of a Boolean or error selector without a stored field; the reading of `TunnelType`; 64-bit ranges; the stop condition of a while loop.

## Reading slice 31: the class of refnum terminals

Contract: `docs/research/0330-reading-slice31-measurements.md` (sha256 `10a135eab7b5fa84f27c7b555d5667acace2415eea1f51a98a0c8a470ffd14d6`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1536 VERDICT CLEAR. No LabVIEW was run.

No new command or flag. `types` (`read-diagram-graph`, `read-heap-values --types`) ends with `refnum_classes`, after `named_types`; `read-connector-pane` does not have it.

**Object.** `{"total": n, "truncated": bool, "rows": [{"flat_index": n, "class_code": n, "class_name": str or null}]}`. One row for each distinct `flat_index` among the page's typed terminals and constants whose descriptor is a control refnum (type code `0x70`, kind `0x0008`, direct or inside one TypeDef), ascending. Join a terminal's `flat_index` with `rows[].flat_index`. At most 64 rows; `total` counts all and `truncated` is `total > 64` (a corpus default page of `read-diagram-graph` has at most 25).

**Rule.** The descriptor payload is `u16 kind | u2p2 n | n x u2p2 client type index | u16 class code | ...`; `class_code` is that u16. A payload of kind `0x0008` too short for its client list or code gives `class_code` and `class_name` null. A TypeDef that does not fit gives no row. There is no new refusal. A code outside the table below gives `class_name` null, so it shows as its number only.

**Note.** `types.notes` has one more item (not the last): `class_name is the node_name that property and invoke nodes of one measured corpus store beside this class_code; not a list from LabVIEW`. The limits text and the note on descriptor payloads name the class code.

**Table and counts.** The corpus is the 415 loose `actor-framework/` files. A name was taken from property and invoke nodes: nodes / files whose slot 0 has the code; the last column is all block diagram terminals of that code / files.

| code | class name | property nodes / files | invoke nodes / files | terminals / files |
|---|---|---|---|---|
| 0x1 | `App` | 34 / 27 | 36 / 28 | 402 / 97 |
| 0x2 | `VI` | 32 / 27 | 56 / 30 | 613 / 69 |
| 0x5 | `Txt` | 0 / 0 | 4 / 4 | 12 / 4 |
| 0x6 | `Ctl` | 25 / 12 | 6 / 6 | 189 / 18 |
| 0x8 | `Bool` | 14 / 5 | 0 / 0 | 37 / 7 |
| 0xb | `Path` | 6 / 4 | 0 / 0 | 16 / 4 |
| 0x1b | `Str` | 5 / 4 | 0 / 0 | 16 / 5 |
| 0x1d | `CmbBox` | 6 / 1 | 0 / 0 | 19 / 1 |
| 0x1e | `Clust` | 8 / 8 | 0 / 0 | 44 / 8 |
| 0x1f | `Pnl` | 7 / 7 | 0 / 0 | 26 / 7 |
| 0x24 | `GObj` | 1 / 1 | 7 / 7 | 136 / 25 |
| 0x38 | `ConPane` | 3 / 3 | 2 / 1 | 29 / 4 |
| 0x41 | `SubPanel` | 0 / 0 | 4 / 1 | 8 / 1 |
| 0x49 | `Project` | 9 / 9 | 4 / 4 | 66 / 12 |
| 0x4a | `ProjectItem` | 38 / 28 | 10 / 7 | 419 / 59 |
| 0x4b | `Pane` | 3 / 2 | 0 / 0 | 11 / 2 |
| 0x4d | `BuildSpec` | 0 / 0 | 4 / 1 | 13 / 1 |
| 0x50 | `Library` | 16 / 15 | 10 / 7 | 221 / 33 |
| 0x55 | `LVClassLibrary` | 18 / 17 | 7 / 7 | 140 / 26 |
| 0x5b | `LVTarget` | 0 / 0 | 1 / 1 | 7 / 1 |
| 0x5f | `TargetItem` | 9 / 9 | 9 / 8 | 288 / 54 |
| 0x66 | `LVClassControl` | 5 / 5 | 1 / 1 | 32 / 6 |
| 0x4000 | `Diag` | 3 / 2 | 0 / 0 | 11 / 2 |
| 0x4001 | `Term` | 9 / 7 | 5 / 5 | 69 / 8 |
| 0x400b | `CtrlTerm` | 1 / 1 | 1 / 1 | 20 / 3 |
| 0x400e | `Lcl` | 1 / 1 | 0 / 0 | 5 / 1 |
| 0x4011 | `SubVI` | 8 / 8 | 2 / 2 | 50 / 9 |
| 0x4018 | `CaseSel` | 3 / 2 | 3 / 2 | 41 / 3 |
| 0x402a | `Tun` | 1 / 1 | 0 / 0 | 4 / 1 |
| 0x4037 | `Wire` | 2 / 2 | 3 / 2 | 22 / 3 |
| 0x4039 | `InrTerm` | 0 / 0 | 1 / 1 | 6 / 1 |
| 0x405c | `Bundler` | 1 / 1 | 3 / 2 | 27 / 2 |
| 0x405d | `Unbundler` | 2 / 2 | 4 / 2 | 24 / 2 |
| 0x405e | `NmdUnbndl` | 0 / 0 | 1 / 1 | 12 / 1 |
| 0x4075 | `LVClassConstant` | 2 / 2 | 0 / 0 | 10 / 2 |

`0x8` also appears as `Bool (strict)` (1 property node); the table takes `Bool`. Codes seen on terminals with no name: `0x3` (39 terminals / 21 files), `0x11` (3 / 1), `0x4017` (1 / 1). Of 3,088 control refnum terminals 3,045 get a name. Class refnums (kind `0x1E`) are named by `named_types`; other refnum kinds have no class code and no row.

**Cost.** Added stdout on `Check if Message Exists.vi` (5 rows), fixed texts included: `read-diagram-graph` 916 bytes, `read-heap-values --tag OF__typeDesc --types` 1,011. A table at the cap (64 rows, 5-digit indexes and codes, 15-character names) adds 8,931 bytes to a graph page.

**Left out.** Strictness and its client type, TypeDef names in `refnum_classes` (slice 34 gives them in `named_types`), control refnums that are only array or cluster elements, `read-connector-pane`, other refnum kinds.

**Not verified.** No LabVIEW was run: the meaning of the field and of the names, that LabVIEW shows these class names, what strictness is, and that a code means the same class in other save versions or in files outside this corpus.

Tests: `tests/test_read_refnum_classes_cli.py` (built files never skip; the worked VIs and the separate parse of the corpus need `LABVIEW_ENVIRONMENT`).

## Reading slice 32: class private data

Contract: `docs/research/0331-reading-slice32-measurements.md` (sha256 `3328f6c11d17b9cf0826a6b3ddd1f798f5d90f66448e4fbb915cfd62435ba4b9`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1543 VERDICT CLEAR. No LabVIEW was run.

```sh
PYTHONPATH=src python3 -B -m lvagent read-class-private-data FILE --expect-sha256 HEX [--offset N] [--limit N]
```

`FILE` is a `.lvclass`, opened for reading only. The control file stored in its property `NI.LVClass.FlattenedPrivateDataCTL` is decoded in memory; nothing is extracted or written. `--limit` is 1 to 200 (default 200) rows; `--offset` is the first row.

**Result.** The `read-xml-values` fields (`values` stays `[]`, own `limits` text) and one last key, `private_data`, null on a refusal or usage error. Its keys, in order:

1. `present`: whether the property exists. When false, `status` is `read` and every other key is null.
2. `locator`: `/LVClass/Property[n]/text()`, `n` 1-based among the root's `Property` children.
3. `text_length` (characters after XML unescape) and `text_utf8_sha256`.
4. `container`: `variant_version` (8 hex, reported and not checked), `decoded_length`, `inner_offset` (33), `inner_length`, `inner_sha256`.
5. `save_versions` of the stored control file.
6. `vctp`: `length` and `sha256` of the decompressed block, `flat_count`, `typeid` (1), `flat_index` of the private data cluster.
7. `field_count`: the top-level fields, whatever the page.
8. `fields`: `total`, `offset`, `limit`, `returned`, `next_offset`, `rows`. `total` counts the rows at every depth.
9. `named_types` and `refnum_classes` over the page's `flat_index` values, with the shapes and caps of slices 26 and 31.

A field points back into the file by `locator` and `text_utf8_sha256`, the byte rule of the contract, `container.inner_sha256`, `vctp.sha256` and the row's `flat_index`.

**Rows** are in preorder, members in stored order: `depth` (0 = field), `position` (in its parent, from 0), `name` (`length` and `text`; `text` null with `hex` when not ASCII; null without a readable label), `flat_index`, `type_code`, `type_label` (null when unnamed), `typedef`, `dims` (number of array dimensions, else null), `refnum_kind` (the u16 of type code `0x70`, else null; no name is guessed), `child_count` (cluster members, 1 for an array, 0 or 1 for a refnum of a followed kind (slice 34), else null), `typedef_name` (name parts or null). A TypeDef whose descriptor fits has `typedef: true` and the inner `type_code`; one that does not keeps code 241 and `typedef: false`. Clusters, arrays and, since slice 34, the referenced type of some refnum kinds are descended. The `typedef_name` parts of a page share 16,384 stored bytes; a row over that has `typedef_name` null.

**Caps.** File 16 MiB (checked before reading), property text 4 MiB characters (checked before decoding), 16 MiB inflated type list. A row at depth 8 keeps `child_count` and its members are not listed. A walk of more than 2,000 rows is refused.

**Refusals,** in check order: `path-not-regular-file` (exit 1), `file-too-large`, `unsupported-family` (exit 3; anything but a `.lvclass`), `original-hash`, `encoding-unsupported`, `not-well-formed`, `unknown-save-version`, `private-data-ambiguous` (two such properties), `private-data-not-bin`, `private-data-too-large`, `private-data-encoding` (a character outside `0x21`-`0x60`, a length of 1 over a multiple of 4, or non-zero unused bits), `private-data-layout` (the decoded bytes are not the measured variant), the `rsrc-*`, `heap-*` and `type-list-malformed` reasons of the stored file, `private-data-cluster-missing` (TypeID 1 does not name a cluster labelled `Cluster of class private data`), `private-data-too-many-rows`. Refusals without a named exit code exit 2.

**Cost.** Stdout on `Message Scripter.lvclass` (13 fields, 15 rows): 11,591 bytes in slice 32, 11,837 since slice 34. The contract's prototype printed 382,044 bytes for a built page at the caps.

**Corpus counts.** 48 `.lvclass` files: 47 have the property, 1 has none; 60 top-level fields, 19 classes have none; 76 rows in slice 32 and 89 since slice 34, at most 15 in one class.

**Left out.** Default values; fields of parent classes (read the parent's file); the referenced type of refnum kinds other than those of slice 34; element types of codes other than `0x40` and `0x50`; the control's appearance; class history; writing.

**Not verified.** No LabVIEW was run: how LabVIEW writes or reads the property; that the listed fields are those LabVIEW shows; other save versions than 20.0; password-protected classes; a non-English label of the cluster.

Tests: `tests/test_read_class_private_data_cli.py` (built files never skip; the worked classes and the separate parse need `LABVIEW_ENVIRONMENT`).

## Reading slice 36: connector-pane copies of a class

Contract: `docs/research/0334-reading-slice36-measurements.md` (sha256 `8e8df939bbc7aa2c6cf92c7e93c11f759d32b649d9cbf8d90be6711099707598`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1573 VERDICT CLEAR. No LabVIEW was run.

A `.lvclass` file stores, on an `Item`, a copy of that member's connector pane in the property `NI.ClassItem.ConnectorPane` (for a `.ctl` member it can be the control's type). The copy can be older than the VI itself, so read the VI (`read-connector-pane`) to know its current pane.

```
PYTHONPATH=src python3 -B -m lvagent read-class-member-panes FILE --expect-sha256 HEX [--offset N] [--limit N]
```

The envelope is that of `read-class-private-data`, with `member_panes` in place of `private_data`. The file is opened for reading only.

**Keys.** `member_panes`: `total, decoded, refused, offset, limit, returned, next_offset, rows`; `total`, `decoded` and `refused` count all values, not the page. Row: `locator, member, url, state, reason, text_length, text_utf8_sha256, decoded_length, variant_version, type_count, kind, top, slot_count, pattern, typedefs, terminals, truncated`. `state` is `decoded` or `refused`. `locator` is `/LVClass/Item[i]/Property[m]/text()`, one `Item[..]` per folder level, 1-based among siblings of the same tag. `member` and `url` are the `Item`'s `Name` and `URL` as stored (null when absent).

- `kind` is `pane` (the top descriptor is a function, `0xF0`) or `type`; `top` is `flat_index, name, type_code`. A `type` row has `slot_count` and `pattern` null and `terminals` `[]`. `pattern` is the stored u16 (`(con_id - 4800) * 8` in the measured files).
- `typedefs`: `flat_index, parts` of every `0xF1` descriptor of the list, in index order; `parts` are `length` and `text` (`text` null with `hex` when not ASCII), null when the layout does not fit.
- `terminals` (connected slots only, slot order): `slot, flat_index, name, type_code, type_label, typedef, class_names, direction, flags`. `name` is `length` and `text`, `typedef` and `class_names` are lists of the same form; each is null when absent. `type_code` is the code inside a typedef; when the typedef's layout does not fit it is 241 and `typedef` is null. `direction` is `indicator` when bit `0x100` of `flags` (8 hex digits) is set, else `control`; no other bit is interpreted.

**Order and caps.** Rows are in document order; a second property of the name on one item has its own row. `--offset` is 0 and `--limit` 20 by default, 200 at most. A row has at most 64 `typedefs` and 64 `terminals`; `truncated` is true when either was cut. File 16 MiB, property text 4 MiB characters.

**Refusals.** Per row, the command still reads (`status` `read`, exit 0) and the row keeps `locator` to `text_utf8_sha256`, the rest null: `member-pane-not-bin`, `member-pane-too-large`, `member-pane-encoding`, `member-pane-layout` (header, length or tail), `member-pane-type-list` (malformed list, top count not 1, a slot index out of range), `member-pane-function-layout` (not consumed exactly, function flags `0x8000` or `0x0800`, a label on the function descriptor). A value that is cut or too long is refused, not read in part. The whole command is refused as `read-class-private-data` is for path, size, family, hash and XML. A file without the property has `total` 0.

**Cost.** Stdout with an absolute path: `Ping Msg.lvclass` (3 rows) 11,505 bytes; `Message Scripter.lvclass` 44,079 bytes for the first 20 of 36 rows, 84,399 for all.

**Corpus counts.** 209 values in 48 `.lvclass` files, 209 decoded.

**Left out.** Comparison with the VI, default values, wiring requirement, function flags, thrall lists, enum items, refnum element types, cluster members of a terminal, resolving `url`; the property in other file families (not measured).

**Not verified.** No LabVIEW was run: what LabVIEW does with the copy, when it updates it, the meaning of the fields, other save versions than 20.0.

Tests: `tests/test_read_class_member_panes_cli.py` (built files never skip; the worked files and the separate parse need `LABVIEW_ENVIRONMENT`).

## Reading slice 33: VI settings

Contract: `docs/research/0332-reading-slice33-measurements.md` (sha256 `8f370941fac26b16bb9d427652f57cf4784bef9ac20cdc8eece969b087a8130b`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1558 VERDICT CLEAR. No LabVIEW was run.

```sh
PYTHONPATH=src python3 -B -m lvagent read-vi-settings FILE --expect-sha256 HEX
```

`FILE` is a `.vi`, `.vim` or `.ctl`, opened for reading only. There is no paging and no compare command. The result is the `read-link-entries` envelope with the key `vi_settings` in place of `link_entries` (null on a refusal or error), keys in this order:

1. `block`: `id`, `offset` of the `LVSR` payload in the file, `length`.
2. `save_versions`: as other commands give it.
3. `settings`: always these 12 rows `{name, value, offset, bits}`, in this order. Offsets are in the `LVSR` payload; bit 0 is the least significant.

| name | offset, bits | value |
|---|---|---|
| `kind` | 34, `[]` | 2 is `"vi"`, 6 is `"control"`, else null |
| `reentrancy` | 4, `[5,7,24]` | none of 5, 24, 7: `"none"`; 5 or 24: `"preallocated"`, with 7 `"shared"`; 5 and 24 both, or 7 alone: null |
| `inlined` | 8, `[17]` | bool |
| `debugging_allowed` | 24, `[9]` | bool |
| `run_when_opened` | 4, `[14]` | bool |
| `suspend_when_called` | 4, `[12]` | bool |
| `locked` | 4, `[13]` | bool |
| `automatic_error_handling` | 8, `[29]` | bool |
| `clear_indicators_when_called` | 8, `[24]` | bool |
| `separate_compiled_code` | 8, `[10]` | bool |
| `typedef` | 4, `[20]` | bool |
| `class_private_data` | 8, `[27]` | bool |

4. `words`: the flag words at offsets 4, 8, 12, 16, 18, 20, 22, 24 as `{offset, width, raw_hex, unnamed_bits}`; `unnamed_bits` are the set bits that no `bits` list above names at that offset.
5. `numbers`: offsets 28, 32, 34, 36, 68, 72, 76, 78, 112, 116, 136 as `{offset, width, signed, value}`; 136 is absent when the block has 136 bytes.
6. `notes`: three sentences. A name is shown only where a second stored fact in a corpus agreed, not from a LabVIEW run; null means the stored bits do not decide; unnamed bits and numbers can differ between two saves of the same source.

The names come from pylabview `5f20e23d`. Flags and numbers that the contract calls named only or contradicted (among them dynamic dispatch, template, strict typedef, Global, priority and execution system) have no name here; priority and execution system are the unnamed numbers at 32 and 36. The signature and the 16-byte digests are not output.

**Refusals,** in check order: `path-not-regular-file` (exit 1), `file-too-large`, `unsupported-family` (exit 3), `original-hash`, `rsrc-*`, then `vi-settings-no-block` (no `LVSR`), `vi-settings-ambiguous` (more than one `LVSR` block) and `vi-settings-layout` (exit 2). The layout is refused unless the major save version and the block length are one of: 13 with 136 bytes, 14 with 137, 15 with 144, 16 to 26 with 160. A version digit above 9 is refused too; the message then shows the number that the digits add up to (`1a` gives 20).

**Comparing two versions of one VI.** Run the command on both and compare `settings` by `name`; this removes the swap between bits 5 and 24, which are read as the same setting: a VI and its class item agree on "5 or 24" in 368 of 368 cases, but no file named for its setting has bit 5. Then compare `numbers` and `words` by offset and report other differences as unnamed. In 122 source and package copy pairs, offset 24 bit 13 differed in 90, offset 8 bit 6 in 49, and bits 5 and 24 at offset 4 were swapped in 53; these are observations, not a filter to apply.

**Cost.** Input: at most 16 MiB and 1,024 blocks. Stdout on 442 loose corpus files: 6,110 to 6,911 bytes, median 6,812; none was refused. In those files `kind` is null in 6 and `reentrancy` in 1.

**Not verified.** No LabVIEW was run: that LabVIEW shows these settings as stored, the meaning of the null cases, what selects bit 5 or 24, whether a difference between two saves changes execution, and save versions 17, 18, 19, 22 and 25, which are read with the 160-byte layout although no such file was measured. `locked` has no check of the "library" part of pylabview's name, and 13.x to 16.x names carry over by the shared offsets only.

Tests: `tests/test_read_vi_settings.py` (built payloads never skip; the six real files of the contract and the separate parse need `LABVIEW_ENVIRONMENT`).

## Reading slice 34: typedef file names

Contract: `docs/research/0334-reading-slice34-measurements.md` (sha256 `363fe145899b089b293fa812add0fcebab8ac9ca8a0df65897d2b7c120a97432`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code; independent review #1571 VERDICT CLEAR. One count of the contract is wrong: the corpus holds 271 refnums of kind 1, not 281. No LabVIEW was run.

No new command, flag, refusal or exit code. Files are opened for reading only. A TypeDef (`0xF1`) descriptor stores a qualified name whose last part is the file name; all parts are given as stored, as `{"length", "text"}` with `text` null and `hex` for a byte above 0x7F. A name has at most 16 parts and 1,024 bytes.

**`read-type-list`.** Every row, and `typeid.descriptor`, ends with `typedef` (null, or the object that `read-heap-values --types` gives for a TypeDef constant: `flag`, `name` (the parts), `inner_code`, `inner_label`; in `named_types` below `typedef` is the list of parts; in the rows of `read-class-private-data` it is a boolean and `typedef_name` holds the parts) and `typedef_reason`: null (name given, or not a TypeDef), `typedef-layout` (the payload does not fit) or `name-budget` (the rows of the page hold at most 1,024 name parts and 16,384 name bytes, spent in row order; a later smaller name may still fit; `typeid.descriptor` has its own budget).

**`named_types`** (`read-diagram-graph`, `read-connector-pane`, `read-heap-values --types`, `read-class-private-data`). Every TypeDef of the page has a row. `typedef_reason` follows `typedef`, with the same values. A TypeDef without readable enum or class names has `kind: "typedef"` and no names; a payload that does not fit gives `typedef: null` with `typedef-layout`. The caps of slice 26 (64 rows, 1,024 names, 16,384 name bytes) are unchanged and count the new rows, so a page can cut rows it showed before; `truncated` says so.

**`read-class-private-data`.** A refnum (`0x70`) of kind 1, 8, 17, 18, 25 or 32 with one referenced type has it as a child row, with `child_count` 1; with none, `child_count` is 0; with more, a list that does not fit or an index not below the refnum's own, `child_count` is null. The depth cap of 8 and the row cap of 2,000 apply as for clusters. Kind 23 is not followed.

**Cost.** Stdout bytes before and after: `read-type-list` on `Send Last Ack.vi` 20,471 and 23,799; `read-class-private-data` on `Message Priority Queue.lvclass` 4,090 and 8,992; `read-connector-pane` on `Send Last Ack.vi` 6,302 and 6,437.

**Left out.** The meaning of the typedef `flag`; whether a typedef is strict; the control file itself; the connector-pane copy in a `.lvclass` (read since slice 36); the referenced type of other refnum kinds.

**Not verified.** No LabVIEW was run: that the stored qualified name is the file LabVIEW resolves, that the file exists, and what LabVIEW calls the followed refnum kinds.

Tests: `tests/test_read_typedef_names_cli.py` (built files never skip; the corpus class needs `LABVIEW_ENVIRONMENT`).

## Reading slice 35: users of a typedef

Contract: `docs/research/0335-reading-slice35-measurements.md` (sha256 `56496bc959d36e23cd8c5a1d3dab512d4bcbdeb634d81e4464ea6d3886f00637`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run.

```sh
PYTHONPATH=src python3 -B -m lvagent find-typedef-users FOLDER --typedef NAME [--offset N] [--limit N]
```

`NAME` is a qualified name (`A.lvlib:B.lvclass:C.ctl`) or a file name (`C.ctl`, every owner): 1 to 16 non-empty parts joined by `:`, compared per part; only the ASCII letters are compared without case. No manifest and no `--expect-sha256`: each file is opened once, for reading only, and hashed and decoded from the same bytes.

**Envelope.** That of `find-declared-references`, with `typedef_users` in place of `references`: `typedef, files_read, bytes_read, skipped {symlinks, hidden_folders}, names_total, names, definitions_total, definitions, total_files, offset, limit, returned, next_offset, rows, undecided {total, returned, rows}`.

- `rows`: `path` (relative to `FOLDER`, `/`), `sha256`, `names`, `uses_total`, `uses`; ordered by the bytes of `path`.
- `names` (top level): `{name, files, definitions}` over the user rows of all pages. A row's names come from type lists, stored copies and member entries, not from links. A member entry is named `containing library:library file:leaf`, without the first part when none is stored (`.lvproj`: `leaf`).
- `definitions`: `{path, sha256, names}` of each `.ctl` or `.ctt` whose file name is the asked one, of any owner. It is a user row only when it has a use and one of its own `names` does not match `NAME`; for a file name alone every name matches, so read `definitions[].names`.
- `undecided.rows`: `{path, reason}`: the file (or folder) was not fully read, or a name in it could not be decided. It can also be a user row. One bad file never stops the search.

**Uses.** `kind` and `at`, in this order, then by `at`. `at` is what the named command takes, with the row's `sha256` as `--expect-sha256`.

| kind | found in | more keys | `at` is taken by |
|---|---|---|---|
| `type-list` | a TypeDef of the file's type list; one per distinct name | | `read-type-list --offset AT --limit 1` |
| `class-data` | the type list of the `.lvclass` private data control | | `read-xml-values --locator AT` |
| `member-pane` | a stored pane copy of a member (slice 36), may be old | `member` | `read-xml-values --locator AT` |
| `member` | an item of a `.lvclass`, `.lvlib` or `.lvproj` | | `read-xml-values --locator AT` |
| `pane` | a connected front panel slot | `match, slot` | `read-connector-pane --offset AT --limit 1` |
| `link` | a linker entry | `name, path` (stored, not resolved) | `read-link-entries --offset AT --limit 1` |
| `constant`, `terminal` | a block diagram terminal; one per node, kind and match | `match, uid, slot` | `read-diagram-graph --heap BDHb --offset AT --limit 1` |

`match` is `is` (the typedef) or `holds` (a type that contains it through clusters, arrays or refnums of kind 1, 8, 17, 18, 25 or 32; function, variant, set and map types are not followed).

- `member`: the last part of `URL` (without one, `Name`) is the file name. Its owner parts are the library file's name and, before it, the library that contains that file (`NI.Lib.ContainingLib`), when stored. They are compared like a type list name: with fewer or more parts than `NAME` the entry is undecided (`partial-name`). A `.lvproj` stores no owner, so it counts for a file name only and is undecided for a longer name.
- `link`: a short stored name (a suffix of the asked one) counts when the file's type list has a matching typedef; when no typedef of the file ends with the short name it is `link-name` undecided, as is a path ending in the file name with no readable name. A stored name with more owner parts than `NAME` is `partial-name` undecided.

**Caps.** `--offset` 0; `--limit` 100 by default, 200 at most; each page searches the folder again. Lists: 32 `names`, 32 `definitions`, 32 `uses` per row, 200 `undecided` rows, each with its total. The whole run is refused over 2,000 LabVIEW files (`too-many-files`), 128 MiB (`total-too-large`), 100,000 directory entries (`too-many-entries`) or 32 folder levels (`folder-too-deep`). A file over 16 MiB is undecided (`file-too-large`).

**Walk.** `FOLDER` is a directory, not a symlink. Files with the extension `.vi .vim .vit .ctl .ctt .lvclass .lvlib .lvproj`, any case. Symlinks are not followed, and folders whose name starts with `.` are skipped; both are counted in `skipped`.

**Undecided reasons.** `unreadable`, `file-too-large`, the `rsrc-*` and type list block reasons, `type-list-malformed`, `typedef-layout`, `partial-name` (a stored typedef name is `NAME` with fewer or more owner parts, or a `.lvproj`, which stores no owner, has an entry of the file name: the owner cannot be told, ask for the file name alone to list it), `linkinfo-*`, `link-name`, `pane:<reason>`, `diagram:<reason>`, the XML reasons of the reading commands, `member-pane-*`, `private-data-*`, and `internal` (an unexpected failure on that file). A file without a pane or diagram heap is not undecided for that.

**Exit codes.** 0 `read` (also with undecided files or no user), 1 `usage`, `path-not-directory`, `internal`, 2 the four caps.

**Cost** on the 480 files of `actor-framework/` (7,873,984 bytes, none undecided), in one run each: `Message Priority.ctl` (full name) 43 files, 38,821 bytes of stdout, 0.6 s; `Registration Mode.ctl` 12 files, 15,934 bytes, 0.5 s; `DVR Contents.ctl` 7 files, 19,311 bytes, 0.5 s.

**Left out.** Values that depend on the typedef without a link, names in string constants, front panel objects off the pane (only `type-list`), archive members, other file types; VIs embedded in a file (`VINS` blocks) are not read; node classes and constant values (read them at `at`), which file a stored name loads. Old heaps (`BDHc`, `BDHP`) are not read. Only the first 64 terminals of a diagram node are seen, so a larger node can lose a `constant` or `terminal` use (the file is still listed by `type-list`). Names outside ASCII are read as UTF-8, else Windows-1252; the stored encoding is not measured.

**Not verified.** No LabVIEW was run: that LabVIEW recompiles or breaks exactly these files after a typedef change, how it compares names, what an empty path component means, which copy of a `<vilib>` path it loads, and other save versions than those of this corpus.

Tests: `tests/test_find_typedef_users_cli.py` (built files, with a separate test-side parse; never skip) and `tests/test_find_typedef_users_cases.py` (the contract's corpus values; skips as a class without `LABVIEW_ENVIRONMENT`).

## Reading slice 37: which files a subject needs

`python3 -B -m lvagent find-needed-files ROOT SUBJECT [--offset N] [--limit N]` lists the files that `SUBJECT` needs, directly and through other files. `SUBJECT` is a `/`-separated path under `ROOT` ending `.lvproj .lvlib .lvclass .vi .vim .vit .ctl .ctt` (any case). Files are opened for reading only.

Contract: `docs/research/0337-reading-slice37-measurements.md` (sha256 `8a2d16e2f5d6a13544cc19aadcd161dc7ab93721a79b3edcacdfc6f0b0eaa81a`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run.

Slice 41 adds embedded VIs, `VITS` tags and `HLPP`: `docs/research/0340-reading-slice41-measurements.md` (sha256 `659026a40fc0c910d9801041aa62c456b95a18e075d622d20c1d88a1e13970a5`) and `docs/research/0342-vits-hlpp-measurements.md` (sha256 `533374ba615c68855a31195b3fde9263c3774217c53d3429eee5cd4a9f7b8c90`; it applies where they differ). Authorization as above; it awaits its own independent review.

**What is followed.** Item `URL`s, the parent class and `NI.Lib.ContainingLibPath` of `.lvproj`, `.lvlib` and `.lvclass` files; every path of every link record (`LIvi`, `LIfp`, `LIbd`) of VI and control files. A path starts at the storing file: each leading up step removes one part, the first one the file name. `Friended …` items and `Build` items are not followed.

**Embedded VIs.** A `VINS` block is read when its ids are exactly 0 and 1, section 0 is 260 bytes (u32 1, a name of at least one byte, zeros) and section 1 parses as an RSRC file. The link records of that embedded VI are then read, and count for the host file. In it, the link to its owner (`IVOV`, path `[""]`) gives no row, and any relative path without a `<...>` token is `undecided`, not resolved. The host's own link to an instance that was read is no row. A `VINS` block inside an embedded VI is not opened. A private data control's `VINS` block is not read.

**Tags and help paths.** In `.vi .vim .vit .ctl .ctt` files and in the VI embedded in one, a `VITS` tag whose whole value is one path (type code `0x32`) and the path of the `HLPP` block are listed, never resolved or followed. A `<...>` token gives a `LabVIEW` row (also when it names the file itself); any other path is `undecided`; a path with no non-empty part gives no row. Paths inside other tag values (such as icon editor data) are not listed. That LabVIEW needs a file listed this way is not verified.

**Output.** The `find-typedef-users` envelope with `needed_files` in place of `typedef_users`: `subject`, `complete`, `files_read`, `bytes_read`, `counts` (`total` and `direct` per state), `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `rows`, `not_decoded`, `not_read` (200 rows each at most, with `total`) and `not_followed` (`friends`, `build_specifications`, `links_without_path`; occurrences; `build_specifications` counts the `Build` containers of the projects, also an empty one, not the specifications in them).

Row: `path`, `state`, `reason`, `distance` (1 is direct), `sha256`, `needed_by`, `needed_by_total` (distinct needing files), `stored` (the path as stored), `case_differs` (a reference found the file only by ignoring ASCII case). `needed_by` is the first needing file (`path`), its `sha256` and where the reference is:

| reference | further keys of `needed_by` |
|---|---|
| link record | `command` `read-link-entries`, `offset` (entry index) |
| XML file | `command` `read-xml-values`, `locator` |
| `VITS` tag | `block`, `tag` (first 200 characters), `byte_offset` |
| help path | `block` `HLPP`, `byte_offset` |
| link record of an embedded VI | `embedded_vi`, `entry` |
| tag or help path of an embedded VI | `embedded_vi`, then `block`, `tag`, `byte_offset` |

`byte_offset` is that of `PTH0` in the RSRC bytes that hold the block. `embedded_vi` is `{name, offset, length, sha256}`: bytes `[offset, offset+length)` of the file are an RSRC file. No command opens it in place; save those bytes and run `read-link-entries` on them (`entry` is the index there). No command decodes `VITS` or `HLPP`. Sources within one file are taken in this order: its links, tags, help path, then the same of its embedded VI. The walk is breadth first, each level in path byte order. Rows are ordered by state, `distance`, path bytes. The subject is never a row, and a file that names itself is not counted.

| state | meaning |
|---|---|
| `missing` | the path leads to a place under `ROOT` with no file |
| `undecided` | with `reason`: `outside the root` (not looked at), `absolute path of the saving computer`, `no leading parent step`, `relative path in an embedded VI`, `relative path in a tag or help path`, `symbolic link` (never followed), `unreadable folder`, `a folder, not a file`, `not a regular file`, `inside an archive`, `several names differ only in case`, `not a path` |
| `in tree` | a regular file under `ROOT`; a path into a `.lvclass`, `.lvlib` or VI file names that file |
| `LabVIEW` | a `<vilib>`, `<userlib>`, ... path; the installation is not looked at. Rows that differ only in case are one row |

**Not fully read.** `complete` is false when a file is in `not_read` (a needed file that cannot be read or parsed, with the reason; its references are not used, the run goes on) or in `not_decoded`: `embedded-vi` (a `VINS` block that was not read, or read only in part: it does not have the form above, its embedded VI does not decode, it holds a further `VINS` block, or it is in a class private data control; a host keeps all its own references), `vits-unread` (a `VITS` block or one of its values is not of the known form), `help-path-unread` (an `HLPP` block is not one path), `private-data-paths` (the link records of the class private data control store paths; its `VITS` and `HLPP` blocks are not looked at and give no kind), `private-data-unread` (that control cannot be decoded), `parent-class-link` (the property `NI.LVClass.ParentClassLinkInfo`, a parent class in a binary form), `link-path-unparsed` (a path that does not decode, or one of the form `PTH1` or `PTH2`), `link-without-path`, `folder-url`, `type-not-read` (`.xctl .xnode .lvlibp .llb`). `undecided` and `missing` rows do not change `complete`.

**Caps.** `--limit` 1 to 200, default 100; each page walks again, with no snapshot across files. The whole run is refused over 2,000 files read (`too-many-files`), 128 MiB (`total-too-large`), 100,000 directory entries (`too-many-entries`) or 10,000 rows (`too-many-rows`). A needed file over 16 MiB is in `not_read` (`file-too-large`). Only folders on a stored path are listed, hidden ones included.

**Exit codes.** 0 `read` (also with `missing`, `undecided` or `not_read`); 1 `usage` (`SUBJECT` absolute or with `..`, bad paging), `path-not-directory`, `path-not-regular-file` (absent or through a symlink); 2 the subject is `unreadable`, `file-too-large` or not parseable (that reason, or `internal`), or a run cap; 3 `unsupported-family`.

**Cost** on `actor-framework/`, one run each with a warm cache: a project of 14 files read, 69 rows, 44,138 bytes of stdout, under 0.1 s; a library of 131 files read, 143 rows, 69,546 and 31,901 bytes on two pages, under 0.1 s a page (in process, without interpreter start).

**Not verified.** No LabVIEW was run: that it resolves paths this way, that Windows loads a file whose name differs only in case, that `<…>` files exist in an installation, that `Dependencies` items are current, what `H2CC` and `V2CC` entries are, whether private data paths are loaded, that it loads an instance from `VINS`, where its relative paths start, what `IVOV`, the `VITS` tags and `HLPP` mean at run time, and whether instances nest or repeat.

Tests: `tests/test_find_needed_files_cli.py` (built files, with a separate test-side parse; never skip) and `tests/test_find_needed_files_cases.py` (the contract's corpus values; skips as a class without `LABVIEW_ENVIRONMENT`). `tests/test_find_needed_files_embedded.py`: embedded VIs, tags and help paths (built files never skip; corpus values skip).

## Reading slice 38: copies of a typedef without a link

`find-typedef-copies FOLDER --definition FILE --expect-sha256 HEX [--offset N] [--limit N]` lists the places under `FOLDER` that hold the enum items or cluster field names of the typedef `FILE` without a link to it. A row is a candidate with equal names, not proof that the place belongs to the typedef. Every file is opened for reading only.

Contract: `docs/research/0337-reading-slice38-measurements.md` (sha256 `b77511efcd18cada63c9fe3aa2516d80c129822f8eed358ac5dd311bf263e228`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run.

**Definition.** `FILE` is a regular RSRC file inside or outside `FOLDER` (suffix not checked). Its TypeDef descriptors whose last name part equals the file name (ASCII case ignored) are the roots. A compared level is every enum or cluster of their content, at any depth, with 2 or more different stored names; equal kind and names count once. A TypeDef of `FILE` that cannot be read refuses the run. The same file on disk is not searched.

**Search.** Folder walk and file kinds as `find-typedef-users`. Every enum or cluster of a type list that is not a TypeDef is compared with the levels of its kind, names as exact bytes. A place is such a descriptor that an `OF__typeDesc` of a panel control (`SL__fPDCO`) or diagram constant (`SL__bDConstDCO`), or of an object in one, names, with no `SL__typeDef` object at or above it; in class private data, on the heaps of the inner resource. `FPHb` and `BDHb` are read only for a file with a matching descriptor or a cluster with an unnamed element.

**Output.** The `find-typedef-users` envelope with `typedef_copies` in place of `typedef_users`: `definition` (`path`, `sha256`, `name`), `compared_total`, `compared` (`kind`, `level` = depth, `count` of items or elements, `names`), `files_read`, `bytes_read`, `skipped`, `matches` (rows per `match`, over all pages), `unplaced` (matching descriptors that are no place, see Not found), `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `rows`, `uncompared` (places that are clusters with unnamed elements: `path`, `place`, `flat_index`, `fields` = elements), `undecided` (`path`, `reason`).

Row: `path`, `sha256`, `place` (`type-list` or `class-data`), `match`, `level`, `shared` (distinct names in common), `of` (distinct names of the level), `count`, `types_differ` (shared names with another type code), `names` (the first 32; null if unnamed), `label`, `flat_index`, `heap`, `heap_entry` (the object, `FPHb` first; both null for class data). One row per place, that is per stored type: `heap_entry` is its first object, and other controls and constants of the file that share the type are not named. The level is the one with most shared names, then the order of `match`, then the upper level. Rows are ordered by `match`, `level`, path bytes, `flat_index`.

| match | the place has |
|---|---|
| `same` | all names of the level, in order, no more; `count` can be lower than that of the level, if the level has unnamed elements |
| `reordered` | the same names in another order |
| `holds` | all names of the level and more names or elements |
| `part` | only names of the level, not all (2 or more) |
| `shares` | some names of the level and others (2 or more shared) |

**Check a row** (each with `--expect-sha256` of the row): `read-type-list FILE --offset FLAT --limit 1` and `read-heap-tree FILE --heap HEAP --offset HEAP_ENTRY --limit 1`. Class data: `read-class-private-data FILE` (its field rows carry `flat_index`; the flattened root is no field row).

**Caps.** `--limit` 1 to 200, default 100; a page also ends before the row that would take its name bytes past 16,384. 32 names per row, 32 `compared` entries, 200 rows in `uncompared` and `undecided`. Refused over 2,000 files, 128 MiB together, 100,000 directory entries or folder depth 32. Each run searches again.

**Omissions.** `undecided`: a file that is not read or not fully read (`unreadable`, `file-too-large`, `type-list-malformed`, `typedef-layout`, heap and container reasons, `heap-block-missing` for a matching file with neither heap, private data reasons, `internal`); the search goes on, and a place found in a heap that does decode stays a row. A file with a failed heap adds nothing to `unplaced`.

**Exit codes.** 0 `read` (also with no rows); 1 `usage`, `path-not-directory`, `path-not-regular-file`; 2 refused: `original-hash`, `file-too-large`, `definition-not-typedef`, `definition-nothing-to-compare` (no level), a reason of reading `FILE`, or a folder cap; 3 `unsupported-family` (`FILE` does not start as RSRC).

**Not found** (also in `limits`): further controls and constants of a file that share the type of a row; what `unplaced` counts and does not list: wire types (subVI terminals), so a VI reached only so is missing, types inside an instance of `FILE` or of another typedef, types of class data that no object uses, and types of an object whose TypeID does not resolve; a numeric constant that counts the items; VIs embedded in a file (`VINS` blocks), not read and not counted; ring items (only in `OF__buf`); a place with one shared name; a `.ctl` private to a `.lvclass` cannot be `FILE`; names in strings, archives (`.llb`, `.lvlibp`, `.zip`), other file types (such as `.xctl`) and files outside `FOLDER`. A common inner cluster (an error cluster, say) would match every like one (inference, not measured).

**Cost** on `actor-framework/`, 480 files, 7,873,984 bytes, one run each: `This Actor.ctl` 9 rows, 10,228 bytes of stdout, 1.2 s; `Validation Mode.ctl` no row, 2,734 bytes, 1.1 s.

**Not verified.** No LabVIEW was run: that it treats these places as copies, and what follows a change of the typedef.

Tests: `tests/test_find_typedef_copies_cli.py` (arguments, refusals, paging, key order) and `tests/test_find_typedef_copies_cases.py` (built trees of the contract with a separate test-side parse, never skip; corpus values, skip as a class without `LABVIEW_ENVIRONMENT`).

## Reading slice 39: one diagram node

`read-diagram-node FILE --expect-sha256 HEX (--uid U | --at N) [--slot S] [--offset K] [--limit N]` shows one block diagram node of a `.vi`, `.vim` or `.ctl` file and, for its terminals, where their wires come from and go to, across structure borders. The file is opened for reading only.

Contract: `docs/research/0338-reading-slice39-measurements.md` (sha256 `69b242c8e0816adcda851dc4cab39eec3376a9697e79196a9d45a4a64166f72b`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run.

**Arguments.** Exactly one of `--uid` (node uid) and `--at` (node ordinal: `at` of a `find-typedef-users` use, `--offset` of `read-diagram-graph`). `--slot` selects one terminal; without it, every terminal that is wired, holds a constant or has a wired terminal in its border group, in slot order. `--limit` 1 to 64, default 16. An `sRN` holds several constants and borders: pass `--slot`.

**Output.** The `read-diagram-graph` envelope with its own `limits`, then `diagram_node`: `block`, `save_versions`, `function_names`, `node`, `terminals_total`, `offset`, `limit`, `returned`, `next_offset`, `end_limit`, `depth_limit`, `rows`.

- `node`: `uid`, `at`, `class_name`, `function` (slice 41), label keys, `node_name`, `method_name`, `xnode_name`, `frame_of`, `chain`, `chain_truncated`, `case_values`, `default_frame`, `terminal_count`, `unwired` (terminals not listed without `--slot`).
- `chain`, outermost first: `uid`, `class_name`, label keys, `frame`, `frame_count`. A case structure with values adds `default`, `ranges` (`[start, end, start_type, end_type]` of this frame), `strings`, `selector_type`; a disable structure (`commentNode`) adds `default`.
- `rows`: `slot`, `uid`, `dco`, `dco_class`, `role`, `type`, label keys, `const`, `item_name_count`, `item_names`, `item_names_truncated`, then for `from` and `to`: `*_total`, `*_truncated`, `*_depth_cut` and the list of ends.
- An end: `uid`, `at`, `slot`, `class_name`, `function` (slice 41), label and name keys, `chain` (a string, as in graph rows), `dco`, `dco_class`, `type`, `terminal_label` (with `_hex`, `_bytes`, `_truncated`), `const`, `stop`, `via`; on a case structure with values also `case_values`, `default_frame`.

| `stop` | the end is |
|---|---|
| `node` | a function, subVI, panel terminal or other node; the trace does not cross it. Also a border of another class: `xTunnel` (XNode), `lCnt` and `lTst` (loop), `decompose*` other than the tunnel named below |
| `constant` | a terminal that holds a constant |
| `selector`, `timeout`, `count` | a structure that consumes the value (case selector, event timeout, loop count); the trace also goes on inside where it is wired |
| `boundary` | a structure border with nothing wired on the other side |
| `unresolved` | a wire reference that no node owns (`uid` null) |

**Trace.** A border is a terminal whose `dco` class is `selTun`, `caseSel`, `lpTun`, `lpTunConditionDCO`, `lMax`, `lSR`, `rSR`, `seqTun`, `flatSeqTun`, `commentTun`, `decomposeRecomposeTunnel`, `eventDynDCO`, `eventTimeOut` or one of the three feedback node classes. Its group is the terminals with the same `dco`, joined with the paired `dco` of shift registers and feedback nodes. Two flat sequence frames are joined by the stored wire between their borders, not by the pair that the contract also names. Backwards, a wire is followed to its source and on from the group's sinks; forwards, to every sink and on from the group's sources. It never steps from one frame's inner side to another's. A frame that leaves a tunnel unwired is not named: `from` lists only the frames that feed an output tunnel, `to` only those that read an input tunnel. Each crossing adds one `via` item (`dco`, `dco_class`, `structure_uid`, `tunnel`), in order from the queried terminal. A visited terminal is not entered again, so loops of wires end.

**Caps.** 16 ends per row and direction (`*_total` counts all; the rest needs `read-diagram-graph`); 64 crossings per path (`*_depth_cut`); 32 chain items, the innermost (`chain_truncated`); 64 ranges and strings per chain item (`ranges_truncated`, `strings_truncated`, only when cut); a page ends before a row that would pass 64 listed constants (`next_offset`); labels, names and constants as in `read-diagram-graph`.

**Exit codes.** Those of `read-diagram-graph`, in its order, and two new refusals with exit 2: `node-not-found` (no node with this uid, or `--at` out of range; a terminal or diagram uid is not a node) and `slot-not-found` (no such slot; any `--slot` on a panel terminal). Success is `read`, exit 0. Of duplicate node uids the first in node order is taken. Of duplicate terminal uids only the first entry is seen, and a terminal in two wires is traced along the first; the result does not say so (`actor-framework/` has none of the three; `summary.duplicate_term_uids` of `read-diagram-graph` counts the second).

**Cost** on `actor-framework/`, one run at slice 39: the 19 questions of the typedef impact trial that name a node, one call each, 4,654 / 5,706 / 6,829 bytes of stdout (smallest, median, largest, envelope included), 0.09 s median per call. Over all 7,224 nodes of 415 files, the largest `diagram_node` at `--limit 64` was 75,190 bytes of compact JSON.

**Not verified.** No LabVIEW was run: that an end gives or gets the value, what runs in a disabled frame, loop outputs at zero iterations, what auto-indexing means and what a new enum item does to a selector without default.

Tests: `tests/test_read_diagram_node_cli.py` (built diagrams, refusals, a separate test-side parse, never skip) and `tests/test_read_diagram_node_corpus.py` (contract values C1 to C5, skip as a class without `LABVIEW_ENVIRONMENT`).

## Reading slice 40: stored paths that one file move breaks

`python3 -B -m lvagent find-paths-broken-by-move ROOT OLD NEW [--offset N] [--limit N]` lists the stored relative paths that lead to a file under `ROOT` now and would not lead to it if `OLD` moved to `NEW`. `OLD` and `NEW` are `/`-separated paths under `ROOT`; `OLD` is one regular file, `NEW` must be free. Members of a moved library or class stay. Files are opened for reading only; nothing is moved or written.

Contract: `docs/research/0339-reading-slice40-measurements.md` (sha256 `aff35e2f4b0d727c7e2e73aad0e95a297ee1d455308d37b06a4a788b7e331305`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run.

**Rule.** The paths are those that `find-needed-files` reads: item `URL`s, `NI.Lib.ContainingLibPath` and link records, decoded and resolved the same way; paths of `VITS` tags, help paths and relative paths of embedded VIs are never resolved (those without a `<...>` token count in `unresolved`, and `vits-unread` and `help-path-unread` can appear in `not_decoded`). For each relative path stored in a file that leads to a file now: if the storing file is `OLD`, or the path leads to `OLD`, it is resolved again in a tree held in memory, without `OLD` and with `NEW` (from `NEW` when the storing file is `OLD`). It is a row unless it then leads to the same file, `OLD` counting as `NEW`. A path that reaches it only by letter case is no row and is counted in `case_only`. A path that led nowhere, or that could not be followed (`undecided` in `find-needed-files`), is never a row. Installation paths (`<vilib>`, ...) are never rows.

**Output.** The `find-needed-files` envelope with `broken_paths` in place of `needed_files` (null on refusal): `moved` (`from`, `to`, `sha256`; null when `OLD` has no LabVIEW suffix, and then there are no `inside` rows), `complete` (no `not_decoded` and no `not_read`), `files_read`, `bytes_read`, `counts` (`to_moved`, `inside`; all rows, not the page), `total_rows`, `offset`, `limit`, `returned`, `next_offset`, `rows`, `not_decoded` (`path`, `kinds`), `not_read` (`path`, `reason`), `already_broken` (distinct stored paths of `OLD` that lead to no file now), `undecided_inside` (`stored`, `reason`: relative paths of `OLD` that could not be followed, for example out of `ROOT` or through a symlink; the move can break them; this key is not in the contract), `case_only`, `unresolved` (count per reason over all files read), `not_followed` (`friends`, `build_specifications`, `links_without_path`), `skipped` (`symlinks`, `hidden_folders`). `not_decoded`, `not_read`, `already_broken` and `undecided_inside` each have `total`, `returned` and at most 200 `rows`.

Row, one per storing file and stored path: `direction` (`to_moved`: another file's path to `OLD`; `inside`: a path of `OLD`), `file` (as it is now), `sha256` (of `file`), `stored`, `locators` (`read-link-entries` with `offset`, or `read-xml-values` with `locator`; the first 32) and `locators_total`, `before` (the file it led to), `after` (`state`, `reason`, `path`), `url_after`. Order: `to_moved` before `inside`, then `file`, then `stored`, by path bytes.

| `after.state` | meaning |
|---|---|
| `missing` | `path` is the place with no file that it would lead to |
| `in tree` | `path` is another file that it would lead to |
| `undecided` | `reason` is set as in `find-needed-files`, `path` is null |

**`url_after`.** For `read-xml-values` rows, the attribute or property value that would lead from the new place to the file: one `..` for each part of the storing path below the common folders, then the rest of the target, then what went on into a container file. Unescaped, like `stored`. Null for link rows, and when the value would hold a character other than ASCII letters, digits, space, `. - _ ( ) & /`. The command edits nothing; that LabVIEW accepts a hand-edited value is not verified.

**Not searched.** Paths in class private data, a `VINS` block inside an embedded VI, paths inside other `VITS` values, names without a path, absolute paths, build specifications, friends (their `URL`s break like the others and are only counted, over all files, in `not_followed`), path constants and files of other kinds (`.xctl .xnode .lvlibp .llb` contents, `.mnu`, `.ini`, scripts).

**Caps.** `--limit` 1 to 200, default 100; each page reads every file again, with no snapshot across files. Every `.lvproj .lvlib .lvclass .vi .vim .vit .ctl .ctt` file under `ROOT` is read; symlinks and folders that start with `.` are not entered and are counted. Refused over 2,000 such files (`too-many-files`), 128 MiB (`total-too-large`), 100,000 directory entries (`too-many-entries`), 32 folder levels (`folder-too-deep`) or 10,000 rows (`too-many-rows`). A file over 16 MiB is in `not_read`.

**Refusals, in this order.** `usage` (exit 1: `OLD` or `NEW` absolute, empty, with an empty part or a part that starts with `.`, `..` included; `NEW` equal to `OLD`; bad paging), `path-not-directory` (1), `path-not-regular-file` (1: `OLD` absent or through a symlink), `unsupported-family` (3: `OLD` ends `.xctl .xnode .lvlibp .llb`), `destination-not-free` (1: `NEW` exists, a parent is not a real folder or cannot be listed, or a part matches an existing name only by case; `OLD`'s own name in its own folder is excepted, so a case-only rename is accepted), then exit 2: a run cap, or the reason why `OLD` cannot be read (`unreadable`, `file-too-large`, the parse reason, or `internal`). Success is `read`, exit 0, also with no rows.

**Cost** on `actor-framework/` (480 files, 7,873,984 bytes), one run each of four moves: 6, 14, 1 and 24 rows, 9,747, 18,002, 6,008 and 24,446 bytes of stdout, about 0.1 s each (in process, without interpreter start).

**Not verified.** No LabVIEW was run: what LabVIEW does with a path that no longer leads to its file, how it searches for a moved file, how the saving system treats letter case, whether it accepts `url_after`, and the base folder of the paths in class private data. Nor is it settled how a `URL` stores a character outside the `url_after` set: if it is escaped, the path counts as leading nowhere and is no row.

Tests: `tests/test_find_broken_paths_cli.py` (built trees, refusals, a separate test-side parse against a really moved copy; never skip) and `tests/test_find_broken_paths_cases.py` (the contract's corpus values; skips as a class without `LABVIEW_ENVIRONMENT`).

## Reading slice 41: function names

`read-diagram-graph` and `read-diagram-node` name the function of a function node (`SL__prim`) where a table has one. Contract: `docs/research/0341-primitive-names.md` (sha256 `37b6a8f0438a4730844f8164acf09ac3593251489ed5396ab19da560f58bacb1`). Design authorization: #1086 accepted the reading method design and no reader, so this slice is product code awaiting its own independent review. No LabVIEW was run. No new command, option, refusal or cap.

**Key `function`**, directly after `class_name`, in every row of `diagram_graph.nodes.nodes`, in `diagram_node.node` and in every end of `diagram_node.rows` (null when the end is not found). Chain items have no such key. It is null unless `class_name` is `SL__prim`, else `{"primResID", "primIndex", "name", "operand_slots"}` (the last: `## Operand order`).

- `primResID`, `primIndex`: the node's own stored `OF__primResID` and `OF__primIndex`, signed big-endian numbers of 1 to 4 bytes; null when absent or of another length.
- `name`: the table string for exactly this pair. **null means that no name is known**; only the numbers are shown. It is null for a pair outside the table, a null `primResID` or an unreadable `OF__primIndex`. The one row without a `primIndex` (1113) matches only a node that stores none. There is no fallback by `primResID` alone and no name is taken from a label; `label` keeps its value.

**`function_names`**, in `diagram_graph` directly after `rule` and in `diagram_node` directly after `save_versions`: `{"entries": 27, "made_from": "labels shown on functions in six actor-framework VIs; Add: the owner's authoring record of two fixture VIs", "declared_versions": ["26008000", "26118001"], "checked_in_labview": false, "operand_order": "..."}` (`checked_in_labview` is about the names; `operand_order`: `## Operand order`). The two versions are what each of the six files declares (`LVSR`, `vers`), and each of the two fixture VIs too. The names are English. A name is given whatever version the read file declares. `read-diagram-graph --texts` lists no nodes and has neither key.

**Table.** 27 pairs, in `src/lvagent/primnames.py`. 26 come from labels. Add (`1050/103`) has no label in the six files: the owner recorded in `docs/research/poc/pair/fixtures/authoring.md` that `add-normal.vi` and `add-separate.vi` hold one Add, and each holds one function node with that pair. **Disclosure:** both functions of benchmark task `WM4-vi-primitive-replace`, Add and Subtract (`1051/104`), are in the table, and Add's name rests on fixtures of that task; it is a development case only (`benchmark/writing/vi-edit-draft-0321.md`, `## Common terms`): a run of this tool on it shows no withholding and no unfamiliarity. The 26 labelled names come from six copies of corpus files, not from the WM fixtures.

**Coverage** on `actor-framework/` (415 distinct VI files): 763 of 1,025 function nodes get a name (9 of them Add), 27 of 94 pairs.

**Sizes.** Added stdout, fixed texts included: `read-diagram-graph` on `Send Error Report.vi` 708 bytes, `Actor Core.vi` 1,584, `Derive Target Method Name.vi` 2,936; with `--texts` 164 on each (the limits text).

**Not verified.** No LabVIEW was run: that a shown label or the authoring record gives the function's own name, that it is the same in other versions, that saving in 26.x keeps the meaning of an older pair, and that one pair means one function in every version.

Tests: `tests/test_primitive_names.py` (the six files, built nodes, the table against the contract, the six files and the authoring record; never skip).

## Operand order

Which input of a function is the first operand. **`function.operand_slots`** is `[slot of the first operand, slot of the second]`, the `slot` of the node's terminals in `terminals[]` or `rows[]`; **null: the order is not known**, never a guess. One function is entered: `Subtract` (`1051/104`), `[2, 1]`, **first minus second**. Every other function has null, `Add` included. `function_names.operand_order` states this once per result. The node's own wiring is not looked at: the value is that of the stored pair.

**Evidence, all of it.** In `add-separate.vi`, `subtract-separate.vi` and `subtract-normal.vi` of `docs/research/poc/pair/fixtures/` the result is slot 0, `y` slot 1, `x` slot 2; `authoring.md` records `x` as the upper input of Add and that the replacement by Subtract kept the input order. The owner's check #1463 of the edited `add-separate.vi` (`docs/research/poc/logic/delivery.md`: x = 7, y = 3, expected result 4) passed on 2026-12-27, LabVIEW 2026 26.1.1f1. That file is byte for byte what `replace-vi-primitive` writes (sha256 `bf4443e08ad0e72edf4921a37c2637f1204edb925fe6f62e5e7795fe661a7c6e`). It is one file in one LabVIEW version: that every Subtract, in every version, stores its operands in these slots is not shown.

**Size.** Added stdout on `docs/research/poc/primitives/01-Build Concrete Do.vi` (45 nodes, 5 of them functions): `read-diagram-graph` 478 bytes, with `--texts` 37 (the limits text, which now ends "except function_names.operand_order"; `read-diagram-node` has the same clause). On `subtract-separate.vi`: `read-diagram-graph` 382, `read-diagram-node --uid 139` 366, and the dry run of `replace-vi-primitive` on `add-separate.vi` 1,128.

# Project item commands (add, remove, new URL of an Item)

`add-project-item`, `remove-project-item` and `set-project-item-url` change which VI files a folder of a `.lvproj` lists. They handle only the forms of `benchmark/writing/project-structure-draft-0339.md` (accepted by the owner for `WP3-project-item-add`, `WP4-project-item-remove` and `WP5-project-item-url`, #1618) and refuse the rest. No LabVIEW was run: **it is not shown that LabVIEW loads an edited project.** Whether it adds `Dependencies` entries, reorders items or rewrites a `URL` on load or save is unverified.

## Arguments

```sh
PYTHONPATH=src python3 -B -m lvagent add-project-item FILE --expect-sha256 HEX \
  --folder 'My Computer/G-CLI' --item-path deployment/BuildVIPackage.vi --after ApplyVIPC.vi [--dry-run]
PYTHONPATH=src python3 -B -m lvagent remove-project-item FILE --expect-sha256 HEX \
  --folder 'My Computer/G-CLI' --item Destroy_LV_INI_Token.vi [--dry-run]
PYTHONPATH=src python3 -B -m lvagent set-project-item-url FILE --expect-sha256 HEX \
  --folder 'My Computer/G-CLI' --item PrepareIESource.vi --item-path support/PrepareIESource.vi [--dry-run]
```

| Argument | Meaning |
|---|---|
| `FILE`, `--expect-sha256` | The `.lvproj`, edited in place, and the sha256 it must have |
| `--folder` | `Item` names from the root to the parent folder, joined by `/`. A name that holds `/` cannot be addressed |
| `--item` | `Name` of the `Item` to remove or re-point |
| `--item-path` | The VI file, relative to the folder of `FILE`, with `/`. The new `URL` is `../` and this path; for an add the new `Name` is its last part |
| `--after` | Add only: `Name` of the `Item` after whose line the new line goes. No name order is applied |
| `--dry-run` | Run every check and compute the result, but write nothing |

The commands never create, move or delete a file. For `set-project-item-url` the VI must already be moved.

## Checks, in order

1. `FILE` is a regular file (`path-not-regular-file`), its family is `.lvproj` (exit 3 `unsupported-family`) and its sha256 is `--expect-sha256` (`original-hash`).
2. `--item` and `--after` hold only ASCII letters, digits, space and `_.()&-` (`name-form`). `--item-path` is made of such parts, without `.` or `..`, and ends in `.vi` (`path-form`).
3. The XML is well-formed with a `<Project Type="Project" LVVersion=...>` root in UTF-8 (the reasons of `set-property-text`), with BOM, the single-quoted declaration, LF only and `</Project>` plus a final newline (`file-form`).
4. Each name of `--folder` matches exactly one `Item` (`folder-count`). The first has `Type="My Computer"`, every later one `Type="Folder"`, there is at least one folder, and none has another attribute such as `URL` (`folder-form`).
5. Add: exactly one anchor (`anchor-count`); no `Item` of the folder has the new `Name` or `URL`, case ignored (`item-exists`); the anchor has no children (`item-has-children`) and has the shown line form (`item-form`); the VI is a regular file reached through no symlink (`target-missing`); it is a readable VI (`owner-unreadable`) without a `LIBN` resource (`library-owner`).
6. Remove: exactly one item (`item-count`), without children, in the shown line form; no `Type="Ref"` property names `/<folder>/<item>` (`item-referenced`); it is not the only `Item` of the folder (`folder-would-be-empty`).
7. New URL: exactly one item (`item-count`), without children, in the shown line form; the old and new paths end in its `Name` (`name-mismatch`); the URL changes (`no-op`); no other `Item` of the folder has the new URL (`item-exists`); the new file is a regular file (`target-missing`); nothing is left at the old path (`old-file-present`).

The shown line form is one line of its own, one tab per level, `<Item Name="..." Type="VI" URL="../..."/>`, attributes in this order, `&`, `<`, `>` escaped, and a `URL` at or below the folder of `FILE`.

## Output

One JSON object with the fields of `set-property-text`, except that `folder`, `item`, `item_path`, `after`, `url_before` and `url_after` stand in place of `locator`, `before_text` and `after_text`. `changes` holds one entry: an add inserts a line, a remove takes out a line, a new URL replaces the `URL` value. `self_check.checks` are `size`, `bytes_before_span`, `spliced_span`, `bytes_after_span`, `folder_items_as_planned` and `lvversion_unchanged`. Writing uses the same path as `set-property-text`: temporary file, `os.replace`, read back, restore on a failed check. So a read-only `FILE` in a writable folder is edited too and keeps its mode.

`accepted_task` is `WP3-project-item-add`, `WP4-project-item-remove` or `WP5-project-item-url` only when the file is named `CI CD.lvproj`, its original hash, the whole request and the output hash equal the contract and the result is `edited` or `dry-run`. For any other project or request it is `none` and `coverage` says that there is no accepted check.

## Refusals

Exit 2 with status `refused`: `original-hash`, `name-form`, `path-form`, `not-well-formed`, `root-precondition`, `unknown-save-version`, `text-encoding-unsupported`, `file-form`, `folder-count`, `folder-form`, `anchor-count`, `item-count`, `item-exists`, `item-has-children`, `item-form`, `target-missing`, `owner-unreadable`, `library-owner`, `item-referenced`, `folder-would-be-empty`, `name-mismatch`, `no-op`, `old-file-present`. Exit 3: `unsupported-family`. Exit 1 with status `error`: `usage`, `path-not-regular-file`, `write-failed`, `post-write-verification`, `restore-failed`, `internal`. A refusal changes no file.

## Limits

- Refused because the forms do not show them, not because LabVIEW forbids them: quotes, apostrophes, non-ASCII and other characters in a name or path; a `URL` above the folder of `FILE`, symbolic (`/<vilib>/`) or bare; an empty folder, as a result or as a place to add to; a folder with a `URL`, or below `Dependencies` or another `Item` that is no folder; an added file whose name does not end in `.vi`; an `Item` to remove, re-point or add after whose `Type` is not `VI`.
- `.lvlib` and `.lvclass` membership is not covered. Only the added VI is checked for a library owner; a removed or re-pointed VI is not.
- Build specifications, `Dependencies`, other listings of the same `URL`, and callers and links of a moved VI are not checked or changed.
- The saved version of an added VI is not compared with the project's `LVVersion`. Whether the LabVIEW version of the project loads a VI saved by a newer one is unverified.

# VI edit commands (one I32 constant, Add to Subtract)

`set-vi-constant` changes the value of one I32 block-diagram constant of a binary `.vi`. `replace-vi-primitive` turns one Add function into Subtract. They handle only the forms of the two accepted tasks of `benchmark/writing/vi-edit-draft-0321.md` (`WM3-vi-i32-constant`, `WM4-vi-primitive-replace`) and refuse the rest. **The Add to Subtract rule (the function and index numbers) was learned from the public fixtures of that task** (its `## Common terms`), so a result on those fixtures shows no unfamiliarity. No LabVIEW was run: **it is not shown that LabVIEW loads or runs an edited VI.**

## Arguments

```sh
PYTHONPATH=src python3 -B -m lvagent set-vi-constant FILE --expect-sha256 HEX \
  --uid 118 --expect-value 1 --new-value -123456 [--dry-run]
PYTHONPATH=src python3 -B -m lvagent replace-vi-primitive FILE --expect-sha256 HEX \
  --uid 285 --expect-function add --new-function subtract [--dry-run]
```

| Argument | Meaning |
|---|---|
| `FILE`, `--expect-sha256` | The `.vi`, edited in place, and the sha256 it must have |
| `--uid` | The object id in `BDHb`: for a constant, the id of its data object (`SL__bDConstDCO`); for a function, the id of its node (`SL__prim`). `read-heap-values FILE --expect-sha256 HEX --heap BDHb --tag OF__ConstValue` (or `OF__primResID`) shows it as the `uid` of the last `enclosing` entry of a row |
| `--expect-value`, `--new-value` | The value now and the new one, `-?[0-9]+` |
| `--expect-function`, `--new-function` | Only `add` and `subtract` |
| `--dry-run` | Run every check and compute the result, but write nothing |

## Checks, in order

1. `FILE` is a regular file (`path-not-regular-file`), is named `.vi` and starts with `RSRC` (exit 3 `unsupported-family`), and has the sha256 `--expect-sha256` (`original-hash`).
2. The request: the new value fits I32 (`value-range`) and differs from the expected one (`no-op`) and, for a constant, is not 0 (`zero-value`: the corpus stores 0 with one more `00`, and the heap length is not changed yet); the function pair is `add` to `subtract` (`function-pair`).
3. The file is read whole: the container parses (`rsrc-*`), its blocks follow each other with only zero padding and nothing follows the metadata (`container-layout`), and there is exactly one `LVSR`, `BDPW`, `BDHb`, `FPHb`, `VCTP` and `DTHP` (`block-count`).
4. No `LIBN` block (`libn-block`); `BDPW` is 48 bytes (`integrity-block`); its first 16 bytes are those of an empty password (`password`).
5. Compiled code is separated: bit `0x400` of the `LVSR` word at byte 8 is set and there is no `VICD` block (`compiled-code-not-separated`).
6. `BDHb` and `FPHb` decompress and their entries walk to the end (`heap-*`).
7. The `BDPW` rule (`docs/research/0300-binary-edit-recheck.md`, zero salt) reproduces both stored hashes of the original (`integrity-mismatch`; a non-zero salt ends here).
8. Exactly one object has `--uid` (`target-not-found`, `target-ambiguous`) and it has the class above (`target-kind`).
9. Constant: it has one `OF__ConstValue` (`target-kind`) of type code I32 in four bytes (`data-type`; a typedef, enum or other number type is refused) holding `--expect-value` (`expected-value`), and no second copy of its value may exist in the data space (`data-space-copy`): no `TM80` entry below the `DTHP` index shift has the `VCTP` descriptor of the `OF__typeDesc` of the dco or of its `OF__ddo` and flags `& 0x2001`; a `TM80`, `DTHP` or `VCTP` that does not parse, or an index out of range, refuses too; a file without `TM80` has no copy (rule: `docs/research/0343-edit-string-boolean.md`). Function: its `primResID` is that of Add (`expected-function`), the node and its three terminals have the four `primIndex` of Add (`target-kind`), and all three terminals are I32 (`data-type`).
10. The result passes the self-check below (`post-write-verification`). A dry run checks the computed bytes and writes nothing. An edit writes the file first, checks what it reads back, and restores the original bytes when a check fails.

## Output

One JSON object with the common fields of `set-property-text`. `uid`, `expected` and `requested` stand in place of `locator`, `before_text` and `after_text`; `edit_correctness` stands in place of `text_correctness`; there is no `root_version_declaration`; `version_declaration` is the `LVSR` version word.

The edit: the four value bytes (constant), or `primResID` and the four `primIndex` (function), in `BDHb`; `BDHb` compressed again with its offsets moved; the two hashes of `BDPW`. Every other block, object id and the save version stay. `changes` lists the heap entries with `offset` (start of the entry in the decompressed `BDHb`), `uid`, `removed_hex` and `inserted_hex`. `change_list` is the change list of the contract (`## Change-list format`) for this edit, with `native` as `not-verified`; save that object to give it to a checker. It is `null` after a refusal or an error.

`replace-vi-primitive` alone has one more key, `operands`, after a dry run and an edit: which source becomes which operand of the new Subtract, by `## Operand order`. It is `{"operand_order", "first", "second"}`; `first` and `second` are `{"slot", "from", "from_total", "from_truncated", "from_depth_cut"}`, the terminal slot and the sources of its wire, traced across structure borders as `read-diagram-node` traces them (at most 16; `from` is empty for an unwired input). A source is `{"uid", "slot", "class_name", "function", "label", "label_hex", "label_bytes", "label_truncated", "stop"}` of its node, `label` being the node's (a panel control's name). It is read from the original file; the edit keeps wires and slots. It is null after a refusal or an error, and when the wires of the file cannot be read (the edit is not refused for that). The bytes written are those of an edit without this key.

`self_check.checks` are `reads_whole`, `metadata_unchanged_but_offsets`, `block_order_unchanged`, `other_blocks_unchanged`, `save_version_unchanged`, `heap_as_planned` and `integrity_hashes_reproduce`. It is the tool's own re-read, not the checker of the task. Writing uses the same path as `set-property-text`: temporary file, `os.replace`, read back, restore on a failed check.

`accepted_task` is `WM3-vi-i32-constant` or `WM4-vi-primitive-replace` only when the file keeps the name of the task (`constant-1-separate.vi`, `add-separate.vi`), its original hash and the whole request equal the contract and the result is `edited` or `dry-run`. For any other VI or request it is `none` and `coverage` says that there is no accepted check.

## Refusals

Exit 2 with status `refused`: `original-hash`, `value-range`, `no-op`, `zero-value`, `function-pair`, `rsrc-*`, `container-layout`, `block-count`, `libn-block`, `integrity-block`, `password`, `compiled-code-not-separated`, `heap-*`, `integrity-mismatch`, `target-not-found`, `target-ambiguous`, `target-kind`, `data-type`, `expected-value`, `data-space-copy`, `expected-function`, and the reader's reasons for a type list it cannot read. Exit 3: `unsupported-family`. Exit 1 with status `error`: `usage`, `path-not-regular-file`, `write-failed`, `post-write-verification`, `restore-failed`, `internal`. A refusal changes no file.

## Limits

- Unverified, all of it: that LabVIEW loads the VI without a broken Run arrow, conversion or a save prompt; what Run shows; the save version LabVIEW reports; save and re-open; whether LabVIEW checks the `LVSR` hash fields, `RTSG` and `HIST`, which are kept; whether the stored bounds of a constant clip a longer number; whether kept object ids, `clumpNum` and `firstNodeIdx` are accepted after a function change.
- The owner opened one output of each research script in LabVIEW (#1436, #1463). That says nothing about other files or about this code.
- The byte rules come from the owner's public fixtures, save version word `26008000`. Other save versions are not refused by number and are untried.
- Only I32. A VI in a library, with a password, with a salted hash or with compiled code inside is refused, not handled.
- No function other than Add is replaced, and only by Subtract. No constant, node or wire is added or removed. Front panel defaults and connector panes are not touched.
