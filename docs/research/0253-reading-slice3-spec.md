# 0253 — Product specification: reader slice 3, locator discovery (`read-xml-outline`)

Issue #1127, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked or claimed**; reading fidelity against a native reference **stays unverified** (no native reference exists for any case, `benchmark/cases/dev/README.md`). Every number below was measured this session by a prototype of the specified outline (kept in `.session/m/`, not committed; its algorithm is the appendix) on the prepared cache (`LABVIEW_ENVIRONMENT`, `actor-framework/`); each artifact's sha256 was recomputed and equals the case's `artifact.sha256`.

**Basis.** The reading method design was accepted by owner merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`, line 163; protocol sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0`). That section accepts the design only: "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result" (`benchmark/protocol.md:188`), and calls no row MET. This spec builds on:

| Document | sha256 | State |
|---|---|---|
| slice 1: `docs/research/0247-reading-product-spec.md` | `19dc367cf0bbcf0fbc7fa25d6488d0fcdf119fb6f0d3377f58d238af57033636` | reviewed #1092 CLEAR, implemented in `src/lvagent/xmlread.py` (`6d200a5a…c83a`) |
| slice 2: `docs/research/0250-reading-slice2-spec.md` | `1ce21a945a7090bce53c451519b5c463dd69b7dae38468d617f86c0f0daea333` | reviewed #1119 CLEAR, implemented by #1123 (merged `3e91fd94`, `src/lvagent/xmlmember.py` `10fe1562…3779`), reviewed CLEAR by #1124 |
| accepted resolver `benchmark/challenges/check_xml_keys.py` | `63f01c0ec6b90222c5587f6569a562d8d4bbcff59ee85dd41ffb8c10a4a63de3` | unchanged; the round trip below uses its `resolve` |

Slice 1/2 decisions are inherited unchanged: the output object and its 16 fields (`FIELDS`, `tests/read_support.py:24`), `native.*` fixed to `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified` (never `correct`), declared values only, exit codes, check order and refusal reasons.

## Scope

**Problem.** Slices 1-2 resolve `xml-positional-path` locators they are given. An agent reading an unseen `.lvproj`/`.lvlib`/`.lvclass` does not know the locators; both specs list "Locator-fed reading" as the open gap (`0247` `## Gaps`, `0250:150`). Slice 3 adds a **read-only listing**: for one XML artifact (a file, or one hash-pinned zip member) it lists every declared attribute and text value together with the exact locator of each, so the agent can choose what to read and then cite it.

**In scope.** Two commands: `read-xml-outline` (a file, `.lvproj`/`.lvlib`/`.lvclass`) and `read-xml-member-outline` (one member of a zip container, selected exactly as in slice 2). The outline lists **declared values only**; it is the same set of nodes the slice 1 locator grammar can address.

**Out of scope.** Binary VI/RSRC reading; nested archives; writing; subtree filters and search (Gaps); choosing which entries matter (the reader model's task, unmeasured); native semantics (`native.*`, `save_version`, `overall_reading` stay `unexecuted`/`unverified`).

**What the outline is not.** It is not the claim inventory. Of the 1919 entries measured over the 10 artifacts only 1053 (54.9%) are cited by a case; 866 listed values have no author claim and no key. Listing a value says nothing about whether it matters or is right.

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`, as `_emit` does in `src/lvagent/cli.py`), `--help` the only non-JSON output.

1. `lvagent read-xml-outline FILE --expect-sha256 HEX [--offset N] [--limit N]`
2. `lvagent read-xml-member-outline CONTAINER --expect-sha256 HEX --member-index N --member-path PATH --expect-member-sha256 HEX [--offset N] [--limit N]`

There is **no `--case` and no `--locator`** (either is an unknown argument: `usage`, exit 1). The outline therefore cannot read a case's `atomic_fact`.

### Checks reused, not duplicated

File mode runs slice 1's checks in slice 1's order (regular file; read once and hash; family; `original-hash`; then encoding, well-formedness, `LVVersion`) and member mode runs slice 2's order of checks (`read_member` in `src/lvagent/xmlmember.py`: container, family, container hash, zip parse, member lookup, path safety, kind, bounded read, member hash, then slice 1's post-hash checks) with the same reasons and exit codes. The implementation must not copy these checks. It splits `read_xml_bytes` (`src/lvagent/xmlread.py:202`) into a parse step (encoding, `ET.fromstring`, `LVVersion`, giving the root or a refusal) and the locator loop, and gives `read_member` one optional keyword (a callable replacing the final `read_xml_bytes(result, member, requests)` call); when the keyword is absent `read_member` behaves exactly as today. The slice 1/2 tests pass unchanged.

### Output

Slice 1's object, every field present, with these changes only. `command` is the new command; in member mode `path`, `sha256`, `size`, `family` and `member` are as in slice 2. `values` is always `[]` and `case` always `null`. A new field **`outline`** is `null` unless `status` is `read`. `new_result` gains a keyword `outline=False`; only `outline=True` adds the key (`null` until read). **Field sets:** slice 1 commands: the 16 `FIELDS`, unchanged; slice 2 commands: `FIELDS | {"member"}`, unchanged; `read-xml-outline`: `FIELDS | {"outline"}`; `read-xml-member-outline`: `FIELDS | {"member", "outline"}`. `FIELDS` is not edited; a helper in `tests/read_support.py` builds the new sets. `limits` is slice 1's fixed text followed by: "The outline lists every attribute and text node that has a locator; being listed says nothing about which values matter or are correct."

`outline` is an object whose keys appear in exactly this order (the tests re-serialize it, so the order is part of the contract):

| Key | Meaning |
|---|---|
| `total_entries` | number of entries in the whole outline (not the page) |
| `offset`, `limit` | the page that was requested (defaults 0 and 200) |
| `returned` | entries in this page |
| `next_offset` | `offset + returned` while that is below `total_entries`, else `null` |
| `value_limit` | `128` (code points), fixed |
| `preview_length` | `40` (code points), fixed |
| `long_values` | number of entries (whole outline) whose value is longer than `value_limit` |
| `omitted` | `{"whitespace_text", "tail_text", "unaddressable_attribute", "unaddressable_element"}`, four integers, whole outline |
| `entries` | the page, a list of entries |

**Entry.** A short value (at most 128 code points) is `{"locator": LOC, "value": STR}`. A longer value is `{"locator": LOC, "value": null, "length": N, "preview": FIRST_40_CODE_POINTS, "utf8_sha256": HEX, "fingerprint_locator": LOC_OR_NULL}`, where `length` counts code points of the parsed value, `utf8_sha256` is the lowercase hex sha256 of the value encoded as UTF-8, and `fingerprint_locator` is `LOC + "/utf8-sha256"` when `LOC` ends in `text()` and `null` for an attribute (the grammar has no hash leaf for attributes). `value: null` therefore means exactly "longer than `value_limit`", never "absent" (the outline lists only nodes that exist). Examples, measured (`project-ppl`, `class-stop-msg`):

```json
{"locator": "/Project/@LVVersion", "value": "20008000"}
{"locator": "/LVClass/Property[4]/text()", "value": null, "length": 306,
 "preview": "Message: Actor to Actor\n\nWhen the Stop m",
 "utf8_sha256": "f61ec2a2f17d47a9e7c6e6e316362cff45ffb0c78eafab91474418a77683151e",
 "fingerprint_locator": "/LVClass/Property[4]/text()/utf8-sha256"}
```

### Decisions, with the measurement each rests on

1. **Canonical locator form.** `/Root` then, for every deeper element, `/Tag[n]` with `n` the **one-based** index among same-tag siblings and **always written** (also `[1]`), ending in `/@Attr`, `/text()`, or (long text only) `/text()/utf8-sha256`; the root takes no index. Measured: all 1053 cited locators write the index on every non-root step (0 without), so the canonical form equals the cited form. An emitted locator is accepted verbatim by `check_xml_keys.resolve`, by `xmlread.parse_locator` and by `read-xml-values`/`read-xml-member-values` (1919/1919 entries read back equal through slices 1-2, `## Measurements`). The form is the **intersection** of what the accepted resolver and the product reader accept: the product reader is stricter than the resolver (Gaps), so the outline never emits a form only the resolver takes. An element or attribute whose name does not match slice 1's `STEP`/`ATTR` patterns (for example a namespaced `{uri}name`) is not listed and is counted in `omitted` (the skipped element counts once, its descendants are not counted); a locator that no command can resolve is never emitted.
2. **Nodes listed.** Every attribute of every addressable element (including the root), and `text()` where the parsed text is not `None` and is not formatting. Entities and CDATA are decoded by the parser, and newline normalization is the parser's (`\r\n` becomes `\n`); this is what `resolve` returns. **Whitespace-only text** is omitted when its element has child elements (indentation: measured 74 such nodes in the 10 artifacts, all on elements with children; 0 on leaf elements) and counted in `omitted.whitespace_text`; whitespace-only text on a leaf element would be a value and is listed (none measured; test O7). **Empty text** (`<a/>`, `<a></a>`) is `None` for the parser, is not addressable by slice 1 (`element has no text`) and is not listed. **Comments and processing instructions** are dropped by the parser (the outline uses the same `ET.fromstring` as slices 1-2), do not shift indices and are not listed; text on both sides of one merges as the parser merges it (`<x>p<!--c-->q</x>` gives `pq`; probed). **Tail text** (text after a child element) has no locator in the grammar and is not listed; non-blank tails are counted in `omitted.tail_text` (0 measured).
3. **Ordering.** Pre-order document order: for each element its attributes in parser (source) order, then its `text()`, then its children in document order. Measured: the parser keeps source order (`b="1" a="2"` gives `b`, `a`; probed). The order is deterministic for a given byte string, so pages of one pinned artifact are consistent; the entry's position is its index in the whole list.
4. **Long and binary-looking text.** No content heuristic (encoded payloads such as `')!#!!!!!!!)!"1!&!!!-…` look like text to a parser). One rule by length: values longer than **128 code points** are not inlined. Basis: the longest cited attribute is 81 and the longest cited `text()` is 57 code points (the cited values are all inlined, so all 1049 non-fingerprint cited values appear verbatim), while the four cited fingerprinted texts are 176, 263, 486 and 2266 (all four exceed 128, so all four are fingerprinted directly); of the 490 text entries 53 exceed 128 and none of the 1429 attributes does. The limit is tuned on these 10 artifacts and is a design choice, not a derived constant (Gaps). The agent gets the full value by passing the entry's `locator` unchanged to `read-xml-values` / `read-xml-member-values` (measured: 53/53 long values read back with equal length and sha256 through slices 1-2), and may cite the fingerprint by `fingerprint_locator` (the same `text()/utf8-sha256` form the cases cite). The outline never returns more than `value_limit` code points of a value plus the 40-code-point preview.
5. **Bound and paging.** The whole outline is 2266 to 80847 bytes (as emitted with `indent=2`; sum 210128 over the 10 artifacts), dominated by entry count (7 to 758 entries), not by value length: moving `value_limit` from 128 to 512 changes the sum of the ten outlines from 210128 to 213110 bytes (+1.4%) and the largest from 80847 to 82796 (+2.4%) (measured). Pages: `--offset N` (default 0, integer at least 0) and `--limit N` (default **200**, integer 1 to **1000**). A default page is at most 22614 bytes in the measurement (the cap 1000 exceeds the largest artifact, 758 entries, so every measured artifact can be taken in one call). The page order is the document order, `next_offset` continues it, and an offset at or beyond `total_entries` is an empty page (`returned` 0, `next_offset` `null`), not an error. An `--offset`/`--limit` outside its range or not an integer is `usage` (error, exit 1, the existing reason).
6. **Native fields unchanged.** `native.*` stay `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`; no field takes the value `correct`, `MET` or a score. The outline is not a reading trial and not a score.
7. **Member mode** reuses slice 2's addressing, bounds (16 MiB), in-memory extraction and refusals unchanged; the member hash is checked before anything is listed.

### Files the implementation may change

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`.

- `src/lvagent/xmloutline.py` (new): the walk and entry builder, and the two entry points.
- `src/lvagent/xmlread.py`: split of `read_xml_bytes` into parse step + locator loop; `new_result(outline=False)`. `parse_locator`, `resolve`, `load_case`, `_finish` behaviour unchanged.
- `src/lvagent/xmlmember.py`: the optional callable keyword of `read_member`, nothing else.
- `src/lvagent/cli.py`: the two commands, `--offset`/`--limit`, the paging range check as `usage`.
- `src/lvagent/family.py`: only if needed (probably not).
- `tests/test_read_outline_*.py` (new), `tests/read_support.py` (new helpers only; `FIELDS`, `assert_no_native_claim` untouched).
- `tests/test_read_member_keys.py`: only the added no-native-claim assertions of test O14.
- `docs/product/cli.md`: a "reading slice 3" section, the four-to-six command list at line 107.

## Refusals

Every refusal and error is a slice 1/2 reason with the slice 1/2 exit code and creates no file; the outline commands add **no new reason**. `FILE` is the file or the container.

| Reason | Exit | When (unchanged meaning) |
|---|---:|---|
| `path-not-regular-file` | 1 (error) | path missing, directory or symlink |
| `usage` | 1 (error) | unknown or missing argument (including `--case`, `--locator`), `--offset` below 0, `--limit` below 1 or above 1000, a non-integer paging value |
| `internal` | 1 (error) | unexpected exception, reported as JSON |
| `original-hash` | 2 | file or container sha256 differs from `--expect-sha256` |
| `not-well-formed`, `encoding-unsupported`, `unknown-save-version` | 2 | slice 1 meaning, on the file or member bytes |
| `container-invalid`, `member-missing`, `member-ambiguous`, `member-path-unsafe`, `member-too-large`, `member-hash` | 2 | slice 2 meaning (member mode only) |
| `unsupported-family`, `nested-archive` | 3 | slice 1/2 meaning (RSRC, `.vi`, `.lvlibp`, other extensions; nested archive) |

Not reachable and not emitted: `locator-invalid`, `case-invalid`, `case-mismatch` (no locator and no case are accepted). Success is exit 0 with `status` `read`; an artifact with nothing listable (every node unaddressable) is a successful empty outline with `omitted` counts, not a refusal.

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. Tests marked **[env]** need the prepared cache and `skipTest` **as a whole** (never per subtest, never a faked pass) when `LABVIEW_ENVIRONMENT` is unset or an artifact hash differs from its case. Expected values for round trip and coverage come from `check_xml_keys.resolve` (utf8-sha256 hashed in the test), the case files read by the **test**, and an independent `ET.iter()` count, never from `lvagent` output. Numbers refer to `## Measurements`. "Artifacts" are the 10 development XML artifacts there (8 files, 2 zip members).

| # | Test (file) | Asserts | Exact expected |
|---|---|---|---|
| O1 | **[env]** round trip (`tests/test_read_outline_cases.py`) | on each artifact the command exits 0 with `--limit 1000`; every entry's `locator` resolved with `check_xml_keys.resolve` on the artifact parsed by the test gives the entry's `value` (short), or a text with the entry's `length`, first 40 code points `preview` and sha256 `utf8_sha256` (long); every `fingerprint_locator` resolved (`text()` part, hashed by the test) equals `utf8_sha256` | entries/total, entries agreeing/emitted: 200, 212, 19, 22, 118, 162, 158, 758, 204, 66 (1919/1919); fingerprint locators 0, 0, 1, 2, 2, 2, 9, 32, 0, 5 (53/53) |
| O2 | **[env]** size and bytes (same file) | `total_entries` per artifact; `len(json.dumps(result["outline"], indent=2))` and its sha256 equal the table; `long_values`; `value_limit` 128, `preview_length` 40, `omitted` per artifact | outline bytes and sha256 as in the table (sum 210128 bytes); `long_values` 0, 0, 1, 2, 2, 2, 9, 32, 0, 5 (53); `omitted.whitespace_text` 6, 7, 1, 1, 2, 9, 8, 29, 6, 5 (74), other omitted counts 0 |
| O3 | **[env]** coverage (same file) | for each case the test reads `reference_inventory[].citations[].locator.expression` and `atomic_fact.value`; each cited locator appears verbatim as an entry `locator` with `value` equal (attributes and non-fingerprint `text()`), or as an entry `fingerprint_locator` with `utf8_sha256` equal (fingerprint leaves); per case and in total | 170, 182, 10, 10, 27, 139, 48, 264, 176, 27 = **1053/1053** (850 slice 1 + 203 slice 2; 1049 by `value`, 4 by `fingerprint_locator`); misses 0. A control: the wrong-citation locator `/Library/Item[999999]/@Name` of `benchmark/challenges/README.md` is not an entry |
| O4 | **[env]** independent count (same file) | `total_entries` equals the test's own count over `ET.iter()`: attributes plus text nodes that are not whitespace on an element with children | 200, 212, 19, 22, 118, 162, 158, 758, 204, 66; attribute entries 149, 160, 15, 17, 90, 150, 113, 537, 151, 47 (1429), text entries 51, 52, 4, 5, 28, 12, 45, 221, 53, 19 (490) |
| O5 | **[env]** product round trip (same file) | every emitted locator, passed to `read-xml-values` (files) or `read-xml-member-values` (members) in one call, has `found: true` and the same value, long values equal in length and sha256, fingerprint locators equal `utf8_sha256` | 1919/1919 entries, 53/53 long values, 53/53 fingerprints |
| O6 | **[env]** member = file (same file) | the member outline of `project-archive-ppl` and `class-archive-another-actor` equals the slice 1 outline of the member bytes written by the test to a `tempfile.TemporaryDirectory` outside the repository (identical `outline`) | 204 and 66 entries |
| O7 | shapes and rules, synthetic (`tests/test_read_outline_values.py`; never skips) | on small XML built by the test: attributes `b`, `a` listed in source order then `text()` then children; same-tag siblings interleaved with other tags get `[1]`, `[2]`; the index is written for `[1]`; a 128-code-point value is inline and a 129-code-point value is long (`length` 129, `preview` of 40, correct sha256, `fingerprint_locator` set for `text()` and `null` for an attribute); astral characters count as one code point; whitespace-only text on an element with children is omitted and counted, on a leaf element it is listed; `<a/>` and `<a></a>` are not listed; entities and CDATA decoded; `<x>p<!--c-->q<?pi z?>r</x>` lists `pqr`; a non-blank tail is counted, not listed; a namespaced element and attribute are counted in `omitted` and no entry contains `{`; `value: null` appears only with `length` over 128 | one assertion per rule listed |
| O8 | paging (same file) | on a synthetic outline of 450 entries: default `limit` 200 gives pages of 200, 200, 50 with `next_offset` 200, 400, `null`; concatenated pages equal the whole outline fetched with `--limit 1000`; `--offset 450` and `--offset 9999` give `returned` 0, `next_offset` `null`; `--limit 0`, `--limit 1001`, `--offset -1`, `--limit x`, `--case X`, `--locator L` give `usage`, exit 1. **[env]** part: `class-actor` at the default limit gives pages of 200, 200, 200, 158 with `next_offset` 200, 400, 600, `null`, and the largest default page of any artifact is 22614 bytes | 3 pages; 4 pages; largest default page 22614 |
| O9 | no key peeking (`tests/test_read_outline_values.py`) | (a) `--case` is `usage`; (b) a call of the module with `builtins.open` and `os.open` wrapped to record paths opens only `FILE` (and the container, in member mode) and no path under `benchmark/` or ending `.json`; (c) the source of `xmloutline.py` contains neither `atomic_fact` nor `benchmark/cases`; (d) a case JSON copy next to the file has no effect (outputs identical with the case present or absent) | 4 assertions |
| O10 | read-only (same file) | sha256 of `FILE` and of a sentinel file, and the listing (names, sizes, mtimes) of the test workspace and of `benchmark/`, are unchanged after every command; the spawned command runs with `TMPDIR` set to a test-owned empty directory that stays empty; no file is created on any success or refusal path | each path of O7-O12 |
| O11 | refusals, file mode (`tests/test_read_outline_refusals.py`; never skips) | for each fixture of slice 1's refusal tests (wrong hash, `RSRC` named `.vi`, `.lvlibp`, `.txt`, malformed XML, ISO-8859-1 declaration, root without `LVVersion`, directory, symlink) `read-xml-outline` and `read-xml-values` on the same file give equal `status`, `reason`, exit code, `family` and `gap`; `outline` is `null`; a refusal creates no file | 9 fixtures, exits 2, 3, 3, 3, 2, 2, 2, 1, 1 |
| O12 | refusals, member mode (same file) | for each fixture of S7-S13 plus a malformed member and a member without `LVVersion` (container and member hash, index out of range, name mismatch, ambiguous name, unsafe names, nested archive, non-XML member, non-zip, truncated, encrypted, over 16 MiB, BOM with ISO-8859-1) `read-xml-member-outline` and `read-xml-member-values` give equal `status`, `reason`, exit code, `family`, `gap` and `member`; the 17-key field set is `FIELDS | {"member", "outline"}` | the 13 slice 2 reasons the outline can reach (all but `case-mismatch`, `case-invalid`, `locator-invalid`, `usage`, `internal`) |
| O13 | no native claim and field sets (`tests/test_read_outline_cli.py`) | in every result of O1-O12: `native.*` `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score; field sets are exactly `FIELDS | {"outline"}` and `FIELDS | {"member", "outline"}`; slice 1 commands still output exactly `FIELDS` and slice 2 commands `FIELDS | {"member"}`; `--help` names all six reading commands | all results |
| O14 | finding 1 of #1124 (`tests/test_read_member_keys.py`) | S4 (`:24`) and S5 (`:39`) call `assert_member_no_native_claim` (`tests/read_support.py:237`) on every `read-xml-member-values` result they obtain (S4: one per case; S5: the member result per case, and `assert_no_native_claim` on the slice 1 result per case); no other change to the file | S4 still 176/176 and 27/27, S5 still 176 and 27 identical entries; 2 + 4 added assertions |
| O15 | slice 1/2 unchanged | `python3 -B -m unittest discover -s tests` with the cache passes all pre-existing tests unchanged (176 run, 0 skipped, 0 failures before this slice; the new tests add to that count); without `LABVIEW_ENVIRONMENT` the 15 existing skips are unchanged and the new **[env]** tests skip as whole tests; `python3 -B benchmark/challenges/check_xml_keys.py` on the specialty and icon-tests keys still prints `xml keys: 10/10 OK` twice | existing counts 176/15 |

O1-O6 and O8's **[env]** part prove only that the outline reproduces declared XML values at locators that the accepted resolver and the product reader accept. They are not a reading trial, a score or a quality measure, and the "cited" numbers are agreement with the author's inventory, which is author preparation awaiting independent checking (`benchmark/cases/dev/README.md`).

## Measurements

Run from the repository root, read-only, on the prepared cache. The scripts (`survey.py`, `final.py`, `numbers.py`, `viaproduct.py`, `probe.py`, in `.session/m/`) are not committed because this task may change only this file; the algorithm they implement is the appendix. Every Python run used `python3 -B -I`. The prototype is not product code and was not placed in `src/`.

| Artifact (case) | Bytes | Entries | Attr | Text | Long (>128) | Outline bytes (`--limit 1000`, `indent=2`) | Whole stdout (informational, prototype fields) | Round trip (`resolve`) | Fingerprint locators | Via slices 1-2 | Default pages |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `project-ppl` | 5806 | 200 | 149 | 51 | 0 | 22599 | 25459 | 200/200 | 0/0 | 200/200 | 1 |
| `project-debug-ppl` | 6202 | 212 | 160 | 52 | 0 | 23943 | 26905 | 212/212 | 0/0 | 212/212 | 2 |
| `library-specialty` | 1401 | 19 | 15 | 4 | 1 | 2266 | 3708 | 19/19 | 1/1 | 19/19 | 1 |
| `library-icon-tests` | 39495 | 22 | 17 | 5 | 2 | 2687 | 4188 | 22/22 | 2/2 | 22/22 | 1 |
| `library-debug` | 17022 | 118 | 90 | 28 | 2 | 11788 | 14011 | 118/118 | 2/2 | 118/118 | 1 |
| `library-framework` | 83103 | 162 | 150 | 12 | 2 | 17706 | 20295 | 162/162 | 2/2 | 162/162 | 1 |
| `class-stop-msg` | 75305 | 158 | 113 | 45 | 9 | 17333 | 19952 | 158/158 | 9/9 | 158/158 | 1 |
| `class-actor` | 187260 | 758 | 537 | 221 | 32 | 80847 | 88445 | 758/758 | 32/32 | 758/758 | 4 |
| `project-archive-ppl` (member 2) | 5955 | 204 | 151 | 53 | 0 | 23119 | 26020 | 204/204 | 0/0 | 204/204 | 2 |
| `class-archive-another-actor` (member 45) | 11013 | 66 | 47 | 19 | 5 | 7840 | 9689 | 66/66 | 5/5 | 66/66 | 1 |
| **Total** | | **1919** | 1429 | 490 | 53 | 210128 | | **1919/1919** | **53/53** | **1919/1919** | 15 |

- *Round trip* = entries whose locator, resolved with `check_xml_keys.resolve` on the freshly parsed artifact, gives the emitted value (short) or a text of the emitted length, 40-code-point preview and sha256 (long); fingerprint locators = `fingerprint_locator` whose `text()` part hashed equals `utf8_sha256`. *Via slices 1-2* = all emitted locators passed to the shipped `xmlread.read_xml` / `xmlmember.read_member` values commands (an in-process call of the shipped functions): all found, equal; the 53 long values equal in length and sha256.
- *Independent count*: `ET.iter()` attribute-plus-text count equals the entry count for all 10 (200, 212, 19, 22, 118, 162, 158, 758, 204, 66).
- *Control*: appending `x` to the first short value makes the round trip count one lower in every artifact (199, 211, 18, 21, 117, 161, 157, 757, 203, 65), so the check is not vacuous.
- *Determinism*: two builds give identical bytes for every artifact.
- *Page maxima*: pages of the default limit are at most 22614 bytes (largest: first page of `project-archive-ppl`); the four pages of `class-actor` are 22134, 21267, 21640 and 16759 bytes; the concatenation of pages equals the complete list for all 10. *Limit sensitivity* (final shape): `value_limit` 128, 256, 512 give a total of 210128, 210012, 213110 bytes; at 256 the 176-code-point cited text would be inlined and its fingerprint leaf would then be covered only by hashing `value`, which is why 128 is chosen.
- *Shape choice*: a fixed six-key entry (`locator`, `value`, `length`, `preview`, `utf8_sha256`, `fingerprint_locator`, nulls for short values) is 1.9 times larger: 156656 bytes for `class-actor` against 80847, 43497 against 22599 for `project-ppl`; so entries are variable in shape (short: two keys).

**Per-artifact sha256 of the standalone outline** (`json.dumps(outline, indent=2)` at `--limit 1000`, UTF-8 bytes; the prototype's key order is the order of the table in `## Interface`):

| Artifact | outline sha256 |
|---|---|
| `project-ppl` | `b5669dcea6d89d250002a8405a38063bea8d14d084ffb823a701088aa1df500b` |
| `project-debug-ppl` | `1daab217a3d5c3874158e26b15ee96475241526231555f23363f08cd7e6622ba` |
| `library-specialty` | `9c5b33382eca7fe55af0e02f1b430e3c37815a9bc186eb1392a0113330d6d4ca` |
| `library-icon-tests` | `00febc6a20544d3723df3c5d3244d9f756a62b0abcc77de32259ac822488631c` |
| `library-debug` | `96ea31eed7c209ccab42f78b67efa836ca8366659f297a15d271b5da02a5aa62` |
| `library-framework` | `d5df137ac96b8e5113d4c3185b6a6138da727dc131fec7d2664f97d46b9c838c` |
| `class-stop-msg` | `06dfc8dc9129bc98269403826929f06392774c10eaa47626fde42c495805c4c1` |
| `class-actor` | `cbb5df2b19ce1224b856862df056b0b7572973e2315520a3ce24467713655dff` |
| `project-archive-ppl` | `4ce7ff7ee7f65d31f48abbd6445eca878abb341b76b1c8fa13d630fd8c87864f` |
| `class-archive-another-actor` | `42b687d7e77ea17ea36a53a46c40f641ae62247823baec2db90bdeac76ae70ed` |

**Coverage of the 1053 cited locators** (the case files read by the measurement script, not by the tool; 850 slice 1 + 203 slice 2):

| Case | Cited `@Attr` | Cited `text()` | Cited `text()/utf8-sha256` | Found verbatim, value equal | Entries not cited |
|---|---:|---:|---:|---:|---:|
| `project-ppl` | 128 | 42 | 0 | 170/170 | 30 |
| `project-debug-ppl` | 139 | 43 | 0 | 182/182 | 30 |
| `library-specialty` | 9 | 1 | 0 | 10/10 | 9 |
| `library-icon-tests` | 9 | 1 | 0 | 10/10 | 12 |
| `library-debug` | 26 | 1 | 0 | 27/27 | 91 |
| `library-framework` | 134 | 5 | 0 | 139/139 | 23 |
| `class-stop-msg` | 39 | 8 | 1 | 48/48 | 110 |
| `class-actor` | 207 | 56 | 1 | 264/264 | 494 |
| `project-archive-ppl` | 132 | 44 | 0 | 176/176 | 28 |
| `class-archive-another-actor` | 21 | 4 | 2 | 27/27 | 39 |
| **Total** | 844 | 205 | 4 | **1053/1053** | 866 |

Slice 1 cases total 850 (8 cases), slice 2 cases 203 (2 cases). **Misses: 0.** The four `utf8-sha256` leaves are covered by `fingerprint_locator` (the locator is emitted verbatim by the outline: `/LVClass/Property[13]/String[1]/Val[1]/text()/utf8-sha256` and its three equivalents) with `utf8_sha256` equal to the case value; their texts are 263, 2266, 486 and 176 code points, all above `value_limit`. The locator syntax was not changed to obtain this result: 0 cited locators lacked an explicit index, and all 1053 are emitted by the unchanged canonical rule.

**Probes** (`probe.py`): parser keeps attribute source order; comment/PI-split text merges (`pqr`); `<z/>` and `<w></w>` have `text` `None`; CDATA and entities decoded; `\r\n` normalizes to `\n`. The accepted resolver and `xmlread.parse_locator` agree on the canonical form and differ on non-canonical forms (Gaps). No LabVIEW was run.

## Gaps

- **No LabVIEW, no native reference.** Nothing here establishes LabVIEW behaviour. `LVVersion` is a declaration, not save-version authority. `native.*`, `save_version`, `overall_reading` stay `unexecuted`/`unverified` as in slices 1-2.
- **Coverage is against the author's inventory.** 1053/1053 means the cited locators are listed with equal values; the cited values are author preparation, not independently verified (independent keys cover only 20 of them, `benchmark/challenges/README.md`).
- **Discovery is not selection.** The outline makes every locator available; whether an agent then chooses the relevant ones is the reader-model step, unmeasured. No adapter, run or score exists.
- **Most entries are uncited.** 866 of 1919 entries have no claim and no key: the outline can show them, nobody has checked what they mean. A case's two uncited inventory entries `N0001`, `N0002` per archive case are unrelated to this.
- **`value_limit` 128 and `preview_length` 40 are design choices tuned on these 10 artifacts** (cited attribute max 81, cited text max 57, fingerprinted texts at least 176). A corpus with long attributes would list them as long values with `fingerprint_locator` `null` (full value via the values commands); unmeasured.
- **Locator length is unbounded** by this spec; measured maximum 52 characters (`project-ppl`). A hostile deeply nested file could produce long locators; the member size bound (16 MiB) and `--limit` bound the response only indirectly, and no file-size bound exists for files (slice 1 reads the whole file).
- **Unaddressable names are counted, not listed.** Namespaced or otherwise non-`STEP`/`ATTR` names are skipped (`omitted`); their descendants are not counted. No dev artifact has one (0 measured). Whether a corpus has them is unmeasured.
- **No subtree filter or search.** An agent with a large outline pages through it; `--under LOCATOR-PREFIX` or a tag filter would cut that and is a possible later slice (it needs its own refusal rows).
- **No outline of non-XML or encoded content.** Genealogy and parent-link payloads are listed only as long values with a fingerprint, as in slices 1-2; nothing is decoded.
- **Resolver and product reader differ on non-canonical forms.** `check_xml_keys.resolve` accepts `//Project/...`, a missing leading `/`, a trailing `/` and any attribute name; `xmlread.parse_locator` refuses them (probed: `locator-invalid`/`bad step`). The product reader is stricter; this is not a defect for canonical forms and the outline emits only the intersection. `check_xml_keys.resolve` does not support `text()/utf8-sha256`, so the tests hash in the test, as slices 1-2 do.
- **#1124 finding 1** (S4/S5 miss `assert_member_no_native_claim`) is resolved by test O14, not by this spec; the other findings of #1124 were info only.
- **Slice 1/2 gaps stand:** binary VI reading, other XML families and save versions, encoded payloads, native rows (#169), R26/R29, absent thresholds, scoring and runs (`0247` `## Gaps`, `0250` `## Gaps`); the reading-method acceptance (#1086) accepts no reader.

**Decisions the reviewer should check:** (1) the canonical form is the intersection of the resolver and the product reader, with the index always written; (2) whitespace-only text on elements with children is omitted but on leaf elements listed; (3) long values by length only, 128/40, no binary-looking heuristic; (4) `fingerprint_locator` emitted so the four cited fingerprint locators appear verbatim; (5) variable-shape entries (1.9 times smaller than a fixed shape); (6) paging 200 default, 1000 cap, offset beyond the end is an empty page; (7) no new refusal reason, no `--case`/`--locator`; (8) `read_member` gets one optional callable, not a copy of its checks.

**Next decision:** an independent review of this spec (recheck the pins, the 1919/1919 and 1053/1053 runs and the shape and refusal choices; cross-family), then one `implementation` task for the two commands citing this file and its sha256.

## Appendix: reference algorithm (prototype used for the measurements; not product code)

```python
TAG = re.compile(r"^[A-Za-z_][\w.-]*$")          # slice 1 STEP name part
ATTR = re.compile(r"^[A-Za-z_][\w.:-]*$")        # slice 1 ATTR name part

def entry(loc, val):
    if len(val) <= 128:
        return {"locator": loc, "value": val}
    fp = loc + "/utf8-sha256" if loc.endswith("/text()") else None
    return {"locator": loc, "value": None, "length": len(val), "preview": val[:40],
            "utf8_sha256": hashlib.sha256(val.encode("utf-8")).hexdigest(), "fingerprint_locator": fp}

def build(root):                                 # root = ET.fromstring(bytes) after the slice 1 checks
    entries = []
    om = {"whitespace_text": 0, "tail_text": 0, "unaddressable_attribute": 0, "unaddressable_element": 0}
    def walk(e, path):
        for a, v in e.attrib.items():
            if ATTR.match(a): entries.append(entry(path + "/@" + a, v))
            else: om["unaddressable_attribute"] += 1
        if e.text is not None:
            if len(e) and e.text.strip() == "": om["whitespace_text"] += 1
            else: entries.append(entry(path + "/text()", e.text))
        cnt = collections.Counter()
        for k in e:
            cnt[k.tag] += 1
            if k.tag and TAG.match(k.tag): walk(k, path + "/" + k.tag + "[" + str(cnt[k.tag]) + "]")
            else: om["unaddressable_element"] += 1
            if k.tail and k.tail.strip(): om["tail_text"] += 1
    if TAG.match(root.tag): walk(root, "/" + root.tag)
    else: om["unaddressable_element"] += 1
    return entries, om
```
