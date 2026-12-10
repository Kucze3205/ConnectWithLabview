# 0256 — Product specification: reader slice 4, outline subtree filter (`--under`)

Issue #1141, 2026-12-10. Specification only: no product code, test, benchmark or protocol file is changed. No session ran LabVIEW and **no LabVIEW behaviour is checked or claimed**; reading fidelity against a native reference **stays unverified** (no native reference exists for any case, `benchmark/cases/dev/README.md`). Every number below was measured this session on the prepared cache (`LABVIEW_ENVIRONMENT`, `actor-framework/`) with Python run as `python3 -B`; each artifact's sha256 was recomputed and equals the case's `artifact.sha256` (member artifacts: container and member sha256 equal the case chain). The scripts are in `.session/m/` and are not committed (this task may change only this file); the algorithm they implement is the appendix. The filter is **not implemented**: the numbers come from a prototype, not from a product command.

**Basis.** The reading method design was accepted by owner merge-acceptance #1086 (`benchmark/protocol.md`, `## Reading method: owner acceptance`, line 163; protocol sha256 `c015ab7a8b9659a22eeb15247e647a745414c3f8c496e0e12941bb67a78161b0`). That section accepts the design only: "No reader implementation is accepted by this section: it accepts no reader, tool, model or run result" (`benchmark/protocol.md:188`). This spec builds on:

| Document | sha256 | State |
|---|---|---|
| slice 1: `docs/research/0247-reading-product-spec.md` | `19dc367cf0bbcf0fbc7fa25d6488d0fcdf119fb6f0d3377f58d238af57033636` | reviewed #1092 CLEAR, implemented in `src/lvagent/xmlread.py` (`39e55b4c…4911`) |
| slice 2: `docs/research/0250-reading-slice2-spec.md` | `1ce21a945a7090bce53c451519b5c463dd69b7dae38468d617f86c0f0daea333` | reviewed #1119 CLEAR, implemented by #1123, reviewed CLEAR by #1124 (`src/lvagent/xmlmember.py` `576c067a…98fe`) |
| slice 3: `docs/research/0253-reading-slice3-spec.md` | `7cec3e6dd4ee4ebf251bedc5ca301bf73065f95e91b58e177884b2a01f6b9ee5` | reviewed #1128 CLEAR, implemented by #1131 (merged `8a5f4c49`, `src/lvagent/xmloutline.py` `5a1d9d47…b4f1`), reviewed CLEAR by #1137 |
| accepted resolver `benchmark/challenges/check_xml_keys.py` | `63f01c0ec6b90222c5587f6569a562d8d4bbcff59ee85dd41ffb8c10a4a63de3` | unchanged; the round trip below uses its `resolve` |

Slice 1-3 decisions are inherited unchanged: the output object, `native.*` fixed to `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified` (never `correct`), declared values only, the canonical locator form, entry shape, ordering, `value_limit` 128, `preview_length` 40, exit codes, check order and refusal reasons. A command without `--under` produces **byte-identical output to slice 3** (measured, `## Measurements`).

## Scope

**Problem.** Slice 3 lists every declared value of an artifact in pages of 200 (`0253` `## Gaps`: "No subtree filter or search … `--under LOCATOR-PREFIX` or a tag filter would cut that and is a possible later slice (it needs its own refusal rows)"). After a first coarse look an agent often wants one part again (one `Item`, one `Property` block) and must page through the whole outline to get it.

**In scope.** One new option, `--under LOCATOR-PREFIX`, on the two slice 3 commands (`read-xml-outline`, `read-xml-member-outline`): the outline then lists only the entries inside one element's subtree, with the same entries, order, paging and checks as slice 3.

**Out of scope.** A tag filter, search, a depth limit or element-only (structure) listing (Gaps); multiple prefixes; binary VI/RSRC reading; nested archives; writing; choosing which entries matter (the reader model's task, unmeasured); native semantics.

**What the measurements say (summary, details in `## Measurements`).** The filter is exact: on all 666 addressable elements of the 10 development artifacts the filtered outline equals the slice 3 entries at that step-boundary prefix, 6243/6243 entries in order. Its benefit is uneven: a direct child of the root cuts the outline to at most 4.3-41.9% of its bytes in seven of ten artifacts, but in the three project artifacts one child holds 95-99% of the entries and a second level is needed (61-69% of the bytes). Only three artifacts exceed one default page (212, 204 and 758 entries); the filter brings `class-actor` from four pages to one with any direct child.

## Interface

CLI form unchanged: `PYTHONPATH=src python3 -B -m lvagent <command>`, one JSON object on stdout (`json.dumps(result, indent=2)`), `--help` the only non-JSON output.

1. `lvagent read-xml-outline FILE --expect-sha256 HEX [--under PREFIX] [--offset N] [--limit N]`
2. `lvagent read-xml-member-outline CONTAINER --expect-sha256 HEX --member-index N --member-path PATH --expect-member-sha256 HEX [--under PREFIX] [--offset N] [--limit N]`

`--under` takes exactly one string. Without it both commands behave exactly as slice 3. There is still no `--case` and no `--locator` (`usage`, exit 1), so the filter cannot read a case's `atomic_fact`. The option is the only addition; there is **no tag filter** (decision 7).

### Checks reused, not duplicated

File mode runs slice 1's checks and member mode slice 2's, in their order and with their reasons and exit codes, then slice 1's parse step (encoding, well-formedness, `LVVersion`), all through the existing `finish_read` callable of `read_xml` and `read_member` (`src/lvagent/xmlread.py`, `src/lvagent/xmlmember.py`). `--under` is validated **after** that parse step, inside the callable, exactly where slice 1 validates a locator (it needs the root tag): a wrong hash, an unsupported family or a malformed file is therefore reported before an invalid prefix. The implementation must not copy any earlier check.

### Prefix grammar

A prefix names **one element**, in the canonical form that slice 3 emits for an element step:

```
PREFIX = "/" ROOT { "/" TAG "[" INDEX "]" }
ROOT   = name part of xmlread.STEP, equal to the artifact's root tag
TAG    = name part of xmlread.STEP
INDEX  = [1-9][0-9]{0,8}        one-based among same-tag siblings, always written
```

- The root takes no index; **every other step writes its index, including `[1]`**. `/Project/Item` (no index) is refused, not read as `Item[1]` (decision 2).
- A prefix has no leaf: `/@Attr`, `/text()` and `/text()/utf8-sha256` are refused (a prefix names an element, not a value).
- No trailing slash, no whitespace, no leading zeros, no more than 9 index digits (this avoids `int()` on an unbounded digit string; probed: `int("1"*5000)` raises `ValueError` on the Python of this session, 3.14.4).
- The implementation matches each step with `xmlread.STEP` and then applies the two extra rules (index present on non-root steps, `INDEX` canonical); it does not add a second name regex.

### Selection and output

The prefix is resolved to an element by the same walk as `xmlread.resolve` (children with that tag, one-based index). The outline is then the slice 3 walk started at that element with the prefix as its path. This is, by construction and by measurement, **the slice 3 entry list restricted to entries whose locator starts with `PREFIX + "/"`** (the step-boundary match: `PREFIX` followed by `/`, never a bare string prefix). Consequences:

1. **The prefix element's own attributes and `text()` are included** (their locators are `PREFIX/@A`, `PREFIX/text()`), then its children, in slice 3's pre-order document order. The entries are slice 3's entries unchanged (same shape, same locators, long values fingerprinted at 128/40); a locator in a filtered outline is the locator of the same entry in the full outline.
2. **`outline`** has slice 3's nine keys in slice 3's order, plus **`under`** (the prefix string as given, which equals its canonical form) inserted **after `limit`** and **only when `--under` was given**. Without the option `outline` has exactly slice 3's keys (an always-present `under: null` would change the sha256 of every slice 3 outline: measured, `project-ppl` `b5669dce…` becomes `f04e7def…`, `project-debug-ppl` `1daab217…` becomes `58d08247…`, which breaks slice 3's pinned test O2).
3. **Paging counts the filtered set.** `total_entries` is the number of entries in the subtree; `offset`, `limit`, `returned` and `next_offset` act on the filtered list; an `--offset` at or beyond `total_entries` is an empty page (`returned` 0, `next_offset` `null`), not an error; `--offset`/`--limit` ranges and `usage` are slice 3's. The whole-artifact count is not reported (the agent calls the command without `--under` for it).
4. **`long_values` and `omitted` count the subtree**, with the same definitions as slice 3 applied to the elements of the subtree: `whitespace_text` counts whitespace-only text of the prefix element and its descendants that have children; `unaddressable_attribute` and `unaddressable_element` count names skipped inside the subtree; `tail_text` counts non-blank tails of the children of the prefix element and of its descendants, but **not the tail of the prefix element itself** (that text belongs to its parent's content). The counts are additive: for every artifact `omitted.whitespace_text` of the root's own text plus the sum over its direct children equals the whole-outline value (measured 10/10, total 74), and likewise for entries (13 root-own entries plus 1906 child entries equal 1919).
5. **Native fields unchanged.** `native.*` stay `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`; no field takes the value `correct`, `MET` or a score; `values` is `[]`, `case` `null`, `limits` slice 3's text; the field sets are slice 3's (`FIELDS | {"outline"}`, `FIELDS | {"member", "outline"}`). The filter is not a reading trial and not a score.
6. **Member mode** is the same filter on the member bytes after slice 2's checks (container, member hash, 16 MiB bound) unchanged; the prefix cannot address the container.

### Decisions, with the measurement each rests on

1. **Name and form: `--under LOCATOR-PREFIX`**, one value, an element locator in slice 3's canonical form. Reason: it is the name the slice 3 gap list uses, an agent copies the prefix from a locator it has just read (strip the leaf), and the grammar is a strict part of the one the agent already knows. Measured: all 1053 cited locators write the index on every non-root step, so the form the agent copies equals the cited form.
2. **Index always written; no unindexed step.** `xmlread.parse_locator` reads an unindexed non-root step as `[1]`. For a filter this is a trap: `/LVClass/Item` reads like "all Items" and would silently return one. Measured on the 10 artifacts: 67 of 95 unindexed step paths name more than one element (`class-actor`: 28 of 32). The prefix is therefore **stricter than `parse_locator`** and refuses an unindexed step as `locator-invalid`, with a message that says to write the index. `[0]`, leading zeros and the root's `[1]` are refused for the same reason (one spelling per element).
3. **Step-boundary match.** The hazard is in the string form: with a bare string prefix `/LVClass/Item[1` (bracket dropped) `class-actor` returns 281 entries instead of the 14 of `/LVClass/Item[1]`, because `Item[10]`…`Item[19]` also start with it. Measured over the 95 prefixes whose last step is `[1]`: dropping the closing bracket changes the result in 8, adding 447 foreign entries. The canonical grammar closes every index with `]`, so a canonical prefix followed by `/` is already a step boundary and the implementation selects **the element** (resolve, then walk) instead of comparing strings, which excludes the hazard by construction. Both forms are tested (U3).
4. **Own attributes and text are included.** `/Project/Item[1]` returns `/Project/Item[1]/@Name` etc. as well as its descendants. Reason: the outline of "one `Item`" without its own `Name`/`Type` would be unusable, and it makes the partition exact (root-own plus children equals the whole outline: 13 + 1906 = 1919).
5. **`total` and `omitted` describe the subtree** (Interface 3, 4), so a page walk of a filtered outline is self-consistent and `returned`/`next_offset` mean the same as in slice 3.
6. **An existing element with no entries is a successful empty outline; a prefix that names no element is a refusal** (`under-not-found`, `## Refusals`). Reason: with an empty page for both, a mistyped index (`Item[7]` when there are 6) is indistinguishable from an element with nothing to list. Measured: 3 of the 666 elements list nothing (`/LVClass/Property[13]/String[1]/Name[1]` in `class-stop-msg`, `/LVClass/Property[16]/String[1]/Name[1]` in `class-actor`, `/LVClass/Property[9]/String[1]/Name[1]` in `class-archive-another-actor`; empty elements), so the case is real and must be an empty page, not a refusal.
7. **Tag filter: out.** (a) It names elements at any depth, so it needs its own semantics (own entries only or subtrees; nested same-tag elements counted twice) and its own refusal rows (unknown tag, name grammar); (b) its result is not a contiguous subtree, so the additive `total`/`omitted` partition above would not hold; (c) it cuts little where it would be used: the most frequent tag carries 63.2-87.6% of the entries of every artifact (`Property` in nine, `Item` in `library-framework`; `class-actor`: 664 of 758 entries), so a `Property` filter returns 664 of 758 entries while a direct-child prefix returns at most 30. A tag filter stays a possible later slice (Gaps).
8. **Fold #1137 finding 4 in.** `src/lvagent/xmloutline.py:21-22` restate the name parts of `xmlread.STEP`/`ATTR`. The implementation must already match prefix steps with `xmlread.STEP`, so it takes the walk's tag test from `xmlread.STEP` (a name containing `[` cannot be an XML name, so `STEP.match(tag)` accepts exactly what `TAG` accepts) and the attribute test from `xmlread.ATTR` (`ATTR.match("@" + name)`), and deletes `TAG`/`ATTR`. The ten slice 3 outline sha256 values (O2) and the 1919/1919 round trip (O1) hold the change to "no behaviour change".

### Files the implementation may change

Inside `src/lvagent/`, `tests/` and `docs/product/cli.md` only; nothing under `benchmark/`, `docs/research/`, `policy/` or `.github/`.

- `src/lvagent/xmloutline.py`: `build` starts at an element and a path (the root call is unchanged in result); prefix parse and lookup; the `under` key; `TAG`/`ATTR` replaced by `xmlread.STEP`/`ATTR` (decision 8); `read_outline`/`read_member_outline` gain `under=None`.
- `src/lvagent/xmlread.py`: only a small helper that returns the element at the steps of a prefix, used by `resolve` and by the filter (so the walk is not duplicated); `parse_locator`, `resolve` results and every refusal unchanged.
- `src/lvagent/cli.py`: `--under` on the two commands (a plain string; its syntax is checked after the parse step, not by argparse); `--help` names it.
- `src/lvagent/xmlmember.py`, `src/lvagent/family.py`: only if needed (expected not).
- `tests/test_read_outline_under_*.py` (new), `tests/read_support.py` (new helpers only; `FIELDS`, `assert_no_native_claim` untouched).
- `tests/test_read_outline_cases.py` (lines 153, 183, 198, 217) and `tests/test_read_outline_refusals.py` (lines 31, 103): only the added no-native-claim assertions of U14.
- `docs/product/cli.md`: a "reading slice 4" section and the correction of line 287 (U15).

## Refusals

Every refusal and error is a slice 1-3 reason with the slice 1-3 exit code and creates no file; `outline` is `null` on every one. Exactly one reason is new.

| Reason | Exit | When |
|---|---:|---|
| `path-not-regular-file`, `usage`, `internal` | 1 (error) | slice 1-3 meaning; `usage` also for a missing `--under` value, `--case`, `--locator` and bad paging |
| **`locator-invalid`** | 1 (error) | `--under` is not a prefix of the grammar: empty, no leading `/`, `//`, trailing `/`, whitespace, unindexed non-root step, `[0]`, leading zero, more than 9 digits, root with an index, a leaf (`/@A`, `text()`, `text()/utf8-sha256`), a name `xmlread.STEP` rejects (for example `{uri}x`), or a root tag different from the artifact's. The message names the rule broken. Same reason and exit as slice 1's bad locator. |
| `original-hash` | 2 | slice 1 meaning, checked **before** the prefix |
| `not-well-formed`, `encoding-unsupported`, `unknown-save-version` | 2 | slice 1 meaning, before the prefix |
| `container-invalid`, `member-missing`, `member-ambiguous`, `member-path-unsafe`, `member-too-large`, `member-hash` | 2 | slice 2 meaning (member mode only), before the prefix |
| **`under-not-found`** (new) | 2 (refused) | the prefix is valid but names no element: a step's tag has no such child, or the index exceeds the number of same-tag children. The message names the step and the number of such children (`no element Item[999] under /Project (3 such children)`). Status `refused`, no entries, no `outline`. |
| `unsupported-family`, `nested-archive` | 3 | slice 1/2 meaning |

**Empty result.** A prefix that names an existing element whose subtree lists nothing is **not** a refusal: `status` `read`, exit 0, `total_entries` 0, `returned` 0, `next_offset` `null`, `entries` `[]`, `omitted` of the subtree. An `--offset` at or beyond the filtered `total_entries` is likewise an empty page. `under-not-found` is the only way a prefix gives no outline. `under-not-found` needs no change to `ERROR_REASONS`/`UNSUPPORTED_REASONS` (it falls into the default exit 2).

## Tests

Run with `python3 -B -m unittest discover -s tests` from the repository root, stdlib only, no network. Tests marked **[env]** need the prepared cache and call `self.skipTest(...)` **as a whole** when `LABVIEW_ENVIRONMENT` is unset or an artifact hash differs from its case: they never skip subtests and then assert a total, and never fake a pass. Expected values come from `check_xml_keys.resolve`, the case files read by the **test**, the slice 3 outline filtered by locator in the test, and an independent `ET.iter()` count, never from the filtered `lvagent` output. Numbers refer to `## Measurements`; "artifacts" are the 10 there (8 files, 2 zip members); the prefix sets are R (root), C (direct children of the root), P (parent elements of the cited claims' locators) and A (every addressable element).

| # | Test (file) | Asserts | Exact expected |
|---|---|---|---|
| U1 | **[env]** subset equality (`tests/test_read_outline_under_cases.py`) | for each artifact and each prefix of R, C, P, A the command (`--limit 1000`) exits 0 and its `entries` equal, entry by entry and in order, the entries of the unfiltered outline (`--limit 1000`, same run) whose `locator` starts with `PREFIX + "/"`; `total_entries` equals their number; `under` equals the prefix | prefixes R 1 each (10); C 4, 4, 6, 7, 40, 17, 23, 46, 1, 13 (**161**); P 59, 63, 4, 4, 10, 49, 18, 90, 61, 11 (**369**); A 69, 73, 7, 8, 42, 57, 57, 257, 70, 26 (**666**); entries R 1919, C 1906, P 5377, A 6243; agreeing/expected = **6243/6243** over A (every prefix list equal: 666/666) |
| U2 | **[env]** independent round trip (same file) | every entry of every filtered outline of set A resolved with `check_xml_keys.resolve` on the artifact parsed by the test gives the value (short) or length, 40-code-point preview and sha256 (long); the test's own `ET.iter()` count (attributes plus text that is not whitespace on an element with children, over the prefix element and its descendants) equals `total_entries` | per artifact 872, 923, 37, 43, 238, 503, 407, 2138, 901, 181 = **6243/6243**; independent count equal for 666/666 prefixes |
| U3 | step boundary, negative control (synthetic, `tests/test_read_outline_under_values.py`, never skips; plus **[env]** pin) | on a synthetic tree with 11 same-tag siblings `Item[1]`…`Item[11]`, each with an attribute and a child: `--under /R/Item[1]` returns only the entries of `Item[1]` (none whose locator starts with `/R/Item[10]` or `/R/Item[11]`); the same prefix without the closing bracket, `/R/Item[1`, and the unindexed `/R/Item` are `locator-invalid`; the test also computes the bare-string match `locator.startswith("/R/Item[1")` on the full outline and asserts it is larger than the filtered one (the control is not vacuous). **[env]** part: over the 95 prefixes ending `[1]` of the 10 artifacts, the bare-string match without `]` differs from the step-boundary match for 8 and adds 447 entries; `/LVClass/Item[1]` on `class-actor` returns 14 entries (bare string 281) | synthetic: counts computed by the test; env: 95, 8, 447, 14 vs 281 |
| U4 | **[env]** partition and subtree counts (same env file) | per artifact the entries of the root's own attributes/text plus the sum over its direct children equal the whole outline; the sum of `omitted.whitespace_text` over the direct children plus the root's own whitespace text equals the whole-outline value; `long_values` and `omitted` of each filtered outline equal the test's independent counts over the subtree; `omitted.tail_text`, `unaddressable_*` 0 | root-own entries 2, 2, 1, 1, 1, 1, 1, 1, 2, 1 (13) plus children 198, 210, 18, 21, 117, 161, 157, 757, 202, 65 (1906) = 1919; whitespace 6, 7, 1, 1, 2, 9, 8, 29, 6, 5 (74), 10/10 artifacts; `long_values` sum over children 0, 0, 1, 2, 2, 2, 9, 32, 0, 5 (53) |
| U5 | **[env]** slice 3 unchanged (same env file) | without `--under` every artifact's `outline` serializes to the slice 3 sha256 and bytes (the `under` key is absent; `list(outline)` equals slice 3's nine keys); with `--under` the key order is the nine keys with `under` after `limit`; `--under /Root` (root prefix) gives the same `entries` as no option | sha256 as in `0253`/`tests/test_read_outline_cases.py` `OUTLINE_SHA256` (10), bytes 22599, 23943, 2266, 2687, 11788, 17706, 17333, 80847, 23119, 7840 |
| U6 | paging on the filtered set (synthetic, never skips; **[env]** part) | synthetic: a subtree of 450 entries inside a larger tree: default `limit` 200 gives pages of 200, 200, 50 with `next_offset` 200, 400, `null`; `total_entries` 450 (not the whole tree); concatenated pages equal the same prefix at `--limit 1000`; `--offset 450` and `--offset 9999` give `returned` 0, `next_offset` `null`, exit 0; `--limit 0`, `--limit 1001`, `--offset -1`, `--limit x` are `usage`. **[env]**: `class-actor` with `--under /LVClass` gives pages 200, 200, 200, 158; `--under /LVClass/Item[3]` gives one page of 30; `project-debug-ppl` with `--under /Project/Item[1]` gives pages 200, 2 | pages as listed |
| U7 | empty element and absent prefix (synthetic, never skips; **[env]** pin) | `<R LVVersion="1"><A/></R>` with `--under /R/A[1]` is `status` `read`, exit 0, `total_entries` 0, `entries` `[]`, `next_offset` `null`; a prefix naming a missing index or tag is `under-not-found`, exit 2, `outline` `null`, message names the step and the child count. **[env]**: the three listed empty elements give `total_entries` 0 and `read` | 3 empty prefixes; `/Project/Item[999]` on `project-ppl` is `under-not-found` (1 such child) |
| U8 | refusals, one per row (`tests/test_read_outline_under_refusals.py`, never skips) | the prefixes `""`, `Project`, `/Project/`, `//Project`, `/Project/Item`, `/Project/Item[0]`, `/Project/Item[01]`, `/Project/Item[1000000000]`, a 5000-digit index, `/Project[1]`, `/Wrong`, `/Project/@LVVersion`, `/Project/text()`, `/Project/Item[1]/text()/utf8-sha256`, `/Project/{u}x[1]`, `/Project/Item[1] ` (trailing space) on a synthetic `Project` file and member give `locator-invalid`, exit 1, `status` `error`, `outline` `null`, no `internal`; `/Project/Item[999]`, `/Project/Nope[1]`, `/Project/Item[1]/Item[999]` give `under-not-found`, exit 2; `--under` without a value, `--case X`, `--locator L` give `usage`, exit 1; a refusal creates no file | 16 + 3 + 3 cases; exits 1, 2, 1 |
| U9 | check order (same file) | wrong `--expect-sha256`, `RSRC` named `.vi`, `.lvlibp`, malformed XML, ISO-8859-1 declaration, root without `LVVersion`, directory and symlink each combined with an invalid or absent prefix give the **slice 3 reason and exit** (the prefix never masks them); member mode: the 13 slice 2 reasons of O12 each with an invalid prefix give slice 2's reason, `status`, exit, `family`, `gap`, `member` | same fixtures and exits as O11/O12 |
| U10 | member mode (**[env]** and synthetic) | the filtered member outline of `project-archive-ppl` and `class-archive-another-actor` equals the slice 1 filtered outline of the member bytes written by the test to a `tempfile.TemporaryDirectory` outside the repository, for the prefixes of set C; field set `FIELDS | {"member", "outline"}` | children 1 and 13 prefixes; 202 and 65 entries |
| U11 | no key peeking (`tests/test_read_outline_under_values.py`) | (a) `--case` is `usage`; (b) a call with `builtins.open` and `os.open` wrapped to record paths opens only `FILE` (and the container) and no path under `benchmark/` or ending `.json`; (c) the source of `xmloutline.py` contains neither `atomic_fact` nor `benchmark/cases`; (d) a case JSON copy next to the file has no effect | 4 assertions; the test never reads a case's `atomic_fact` |
| U12 | read-only, no temp file (same file) | sha256 of `FILE` and of a sentinel, and the listing (names, sizes, mtimes) of the test workspace and of `benchmark/`, are unchanged after every command of U3-U10; the command runs with `TMPDIR` set to a test-owned empty directory that stays empty | each path of U3-U10 |
| U13 | no native claim and field sets (`tests/test_read_outline_under_cli.py`) | in **every** result of U1-U12 (success, empty and refusal): `native.*` `unexecuted`, `save_version` `unverified`, `overall_reading` `unverified`, no field equals `correct`, `MET` or a score; field sets `FIELDS | {"outline"}` and `FIELDS | {"member", "outline"}`; slice 1 and 2 commands still output exactly `FIELDS` and `FIELDS | {"member"}`; `--help` of both outline commands names `--under` | all results |
| U14 | #1137 finding 1 (slice 3 tests) | add `assert_outline_no_native_claim` (outline results) or `assert_no_native_claim` (values results) in `tests/test_read_outline_cases.py` for the O5 values results (`:153`), the O6 file outline (`:183`) and the O8 [env] pages (`:198`, `:217`), and in `tests/test_read_outline_refusals.py` for the reference values results of O11 (`:31`) and O12 (`:103`); no other change | 5 call sites added; existing counts unchanged |
| U15 | #1137 finding 5 (`docs/product/cli.md:287`) | the test list at that line, now "(O1-O6, O4, the [env] part of O8)", reads "(O1-O6 and the [env] part of O8)"; a test reads the slice 3 section of `docs/product/cli.md` and asserts that `O4` does not appear twice in that sentence | 1 correction |
| U16 | slice 1-3 tests unchanged | `python3 -B -m unittest discover -s tests` with the cache passes all pre-existing tests unchanged (222 run, 0 skipped, 0 failures before this slice: 176 + 46); without `LABVIEW_ENVIRONMENT` the 23 existing skips (15 + 8 [env] outline tests) are unchanged and the new **[env]** tests skip as whole tests; `python3 -B benchmark/challenges/check_xml_keys.py` on the specialty and icon-tests keys still prints `xml keys: 10/10 OK` twice | existing counts 222 / 23 |

U1-U7 and U10 prove only that the filter reproduces the slice 3 entries of a subtree at locators that the accepted resolver accepts. They are not a reading trial, a score or a quality measure; the "cited" numbers are agreement with the author's inventory, which is author preparation awaiting independent checking (`benchmark/cases/dev/README.md`).

## Measurements

Run from the repository root, read-only, on the prepared cache, `python3 -B`. **Full outline:** `lvagent.xmloutline.build(root)` of the merged module (`src/lvagent/xmloutline.py`, sha256 `5a1d9d47…b4f1`, imported read-only with `sys.path.insert(0, "src")`; `root = ET.fromstring(bytes)` of the file or of the zip member read by the script with `zipfile`); its output reproduces the ten slice 3 outline sizes (22599, 23943, 2266, 2687, 11788, 17706, 17333, 80847, 23119, 7840 bytes at `--limit 1000`, `indent=2`). **Filtered outline:** the prototype `build_under(root, element, path)` of the appendix (the slice 3 `build` started at an element); it is not product code and was not placed in `src/`. For the root prefix it returns the slice 3 entries exactly (10/10). **Independent check:** every filtered entry's locator was resolved with `check_xml_keys.resolve` on a freshly parsed tree (short value equal, or length, 40-code-point preview and sha256 equal for long values), and the entry count of every prefix equals the script's own `ET.iter()` count (attributes plus text nodes that are not whitespace on an element with children). **Expected set:** the entries of the full outline whose locator starts with `PREFIX + "/"`. The measurement is therefore a comparison of two lists (prototype versus full outline, string filter) plus two independent counts (resolver, `ET.iter()`); the command itself cannot be run because it does not exist yet.

**Prefix set** (stated): R = the root; C = every direct child of the root (an element with a locator of two steps); P = the parent element of every cited claim's locator in the artifact's case (leaf `@Attr`, `text()` or `text()/utf8-sha256` stripped; unique; the root is among them because `@LVVersion` is cited); A = every addressable element (a superset of R, C and P).

### Subset property

| Artifact | Elements (A) | C prefixes / entries | P prefixes / entries | A prefixes / entries | Filtered = expected, entries agreeing / expected (A) | Round trip (`resolve`) | Prefix lists equal |
|---|---:|---:|---:|---:|---:|---:|---:|
| `project-ppl` | 69 | 4 / 198 | 59 / 843 | 69 / 872 | 872 / 872 | 872/872 | 69/69 |
| `project-debug-ppl` | 73 | 4 / 210 | 63 / 894 | 73 / 923 | 923 / 923 | 923/923 | 73/73 |
| `library-specialty` | 7 | 6 / 18 | 4 / 28 | 7 / 37 | 37 / 37 | 37/37 | 7/7 |
| `library-icon-tests` | 8 | 7 / 21 | 4 / 31 | 8 / 43 | 43 / 43 | 43/43 | 8/8 |
| `library-debug` | 42 | 40 / 117 | 10 / 147 | 42 / 238 | 238 / 238 | 238/238 | 42/42 |
| `library-framework` | 57 | 17 / 161 | 49 / 480 | 57 / 503 | 503 / 503 | 503/503 | 57/57 |
| `class-stop-msg` | 57 | 23 / 157 | 18 / 296 | 57 / 407 | 407 / 407 | 407/407 | 57/57 |
| `class-actor` | 257 | 46 / 757 | 90 / 1643 | 257 / 2138 | 2138 / 2138 | 2138/2138 | 257/257 |
| `project-archive-ppl` (member 2) | 70 | 1 / 202 | 61 / 874 | 70 / 901 | 901 / 901 | 901/901 | 70/70 |
| `class-archive-another-actor` (member 45) | 26 | 13 / 65 | 11 / 141 | 26 / 181 | 181 / 181 | 181/181 | 26/26 |
| **Total** | **666** | **161 / 1906** | **369 / 5377** | **666 / 6243** | **6243 / 6243** | **6243/6243** | **666/666** |

The same agreement holds for each of R, C and P taken alone (they are subsets of A): R 10 prefixes, 1919/1919 (equal to the whole outline: 200, 212, 19, 22, 118, 162, 158, 758, 204, 66); C 1906/1906; P 5377/5377. **Misses: 0.** Independent `ET.iter()` count equals the entry count for all 666 prefixes. Subtree `omitted.whitespace_text` equals the independent count of whitespace-only text on elements with children in the subtree for 666/666 prefixes; `tail_text`, `unaddressable_attribute` and `unaddressable_element` are 0 for all. **Partition:** the root's own entries (2, 2, 1, 1, 1, 1, 1, 1, 2, 1 = 13) plus the entries of its direct children equal the whole outline for 10/10; the whole-outline `whitespace_text` (6, 7, 1, 1, 2, 9, 8, 29, 6, 5 = 74) equals the root's own (1 each) plus the children's for 10/10.

**Step boundary** (`boundary.py`): of the 95 prefixes in A whose last step is `[1]` (8, 9, 2, 2, 3, 13, 11, 32, 7, 8 per artifact), 8 give a different result if the closing `]` is dropped from a string match, adding 30, 30, 0, 0, 30, 0, 24, 297, 30, 6 = 447 foreign entries (worst: `/LVClass/Item[1]` in `class-actor`, 14 entries against 281). The canonical form with `]` never differs from the boundary match (0 of 666), which is why the implementation selects the element, not a string. Unindexed step paths that name more than one element: 6/8, 6/9, 2/2, 2/2, 2/3, 8/13, 6/11, 28/32, 4/7, 3/8 per artifact (67 of 95).

**Empty elements:** 3 of the 666 addressable elements list no entry (the empty `Name` elements of the string properties named in decision 6, one each in `class-stop-msg`, `class-actor`, `class-archive-another-actor`).

**Slice 3 compatibility:** without the `under` key the outline bytes and sha256 equal slice 3's (`project-ppl` `b5669dce…`, `project-debug-ppl` `1daab217…` reproduced; all ten bytes above reproduced); inserting `under: null` after `limit` changes them (`f04e7def…`, `58d08247…`).

### Benefit (does the filter cut paging?)

Bytes are `len(json.dumps(outline, indent=2))` of the outline object including its `under` key at `--limit 1000`, so the numbers are comparable with slice 3's outline bytes. "Full" is the slice 3 outline; "pages" counts the default `--limit 200`. D1 = the direct children of the root (set C); D2 = the grandchildren (elements with three steps). Median and largest are over the prefixes of that level.

| Artifact | Full entries / bytes / pages | D1: prefixes | D1 largest (entries / bytes, % of full bytes) | D1 median (entries / bytes) | D2: prefixes | D2 largest (entries / bytes, %) | D2 median (entries / bytes) | Parent of a cited claim (P) median (entries / bytes) |
|---|---|---:|---|---|---:|---|---|---|
| `project-ppl` | 200 / 22599 / 1 | 4 | 190 / 21766 (96.3%) | 3 / 612.5 | 12 | 124 / 14641 (64.8%) | 3 / 652 | 3 / 718 |
| `project-debug-ppl` | 212 / 23943 / 2 | 4 | 202 / 23110 (96.5%) | 3 / 612.5 | 13 | 124 / 14661 (61.2%) | 3 / 651 | 3 / 718 |
| `library-specialty` | 19 / 2266 / 1 | 6 | 3 / 843 (37.2%) | 3 / 625.5 | 0 | – | – | 3 / 637 |
| `library-icon-tests` | 22 / 2687 / 1 | 7 | 3 / 845 (31.5%) | 3 / 610 | 0 | – | – | 3 / 613.5 |
| `library-debug` | 118 / 11788 / 1 | 40 | 5 / 864 (7.3%) | 3 / 617 | 1 | 3 / 700 (5.9%) | 3 / 700 | 3 / 635 |
| `library-framework` | 162 / 17706 / 1 | 17 | 63 / 7417 (41.9%) | 3 / 639 | 17 | 29 / 3866 (21.8%) | 3 / 672 | 3 / 690 |
| `class-stop-msg` | 158 / 17333 / 1 | 23 | 24 / 2913 (16.8%) | 3 / 636 | 31 | 3 / 898 (5.2%) | 3 / 644 | 3 / 697.5 |
| `class-actor` | 758 / 80847 / 4 | 46 | 30 / 3494 (4.3%) | 24 / 2919 | 208 | 3 / 903 (1.1%) | 3 / 647 | 3 / 647 |
| `project-archive-ppl` (member 2) | 204 / 23119 / 2 | 1 | 202 / 22998 (99.5%) | 202 / 22998 | 14 | 136 / 15986 (69.1%) | 3 / 657 | 3 / 716 |
| `class-archive-another-actor` (member 45) | 66 / 7840 / 1 | 13 | 26 / 3243 (41.4%) | 3 / 634 | 3 | 24 / 3083 (39.3%) | 3 / 716 | 3 / 867 |

Reading the table:

- **Paging.** Only three artifacts exceed one default page: `project-debug-ppl` (212, 2 pages), `project-archive-ppl` (204, 2 pages) and `class-actor` (758, 4 pages). A direct-child prefix takes `class-actor` from 4 pages to 1 (largest child 30 entries). For the two project artifacts the largest child (`/Project/Item[1]`: 202 entries) still needs 2 pages; the D2 prefixes fit in 1 (largest 124 and 136 entries). For the other seven artifacts the full outline is already one page, so the filter cuts bytes, not pages.
- **Bytes.** A direct child cuts to 4.3-41.9% of the full bytes in seven artifacts (largest child; the median child is 610-639 bytes and 3 entries, except `class-actor`: 2919 bytes, 24 entries). In the three project artifacts a single child holds 95-99% of the entries (190/200, 202/212, 202/204) and the cut needs the second level (61.2-69.1% of the bytes for the largest D2 prefix, 651-657 bytes for the median). The median parent of a cited claim has 3 entries and 613-867 bytes against 2266-80847 bytes for the full outline of the same artifact: the typical "re-read one claim's element" call is 0.8-28% of the full outline's bytes (0.8-5.4% in the seven artifacts of 118 or more entries, 11% in `class-archive-another-actor`, 23-28% in the two small libraries).
- **Limit.** The filter does not help to *find* a prefix: the agent needs the locators first (one page of the full outline, at most 22614 bytes at the default limit). That is the structure-listing gap below, not measured as a feature here.

Slice 3 numbers reused unchanged: 1919 entries, 1053/1053 cited locators listed, `value_limit` 128, default page 200, cap 1000.

## Gaps

- **No LabVIEW, no native reference.** Nothing here establishes LabVIEW behaviour. `LVVersion` is a declaration, not save-version authority. `native.*`, `save_version`, `overall_reading` stay `unexecuted`/`unverified` as in slices 1-3.
- **The filter does not exist yet.** All numbers come from a prototype compared with the merged slice 3 outline; whether the command reproduces them is for the implementation tests (U1-U7) and the review.
- **Choosing a prefix needs structure the filter does not give.** The agent still reads a page of the full outline to learn locators; a depth-limited or element-only listing (`--depth`, child tags and counts) would serve that and is a possible later slice. Unmeasured: how an agent uses it.
- **The benefit is corpus-dependent.** Seven of the ten artifacts are one default page already; only `class-actor` (4 pages to 1) and, at the second level, the two project artifacts (2 pages to 1) change page count. Unmeasured on other artifacts or on larger real projects.
- **No tag filter and no search** (decision 7): a tag filter would keep 63.2-87.6% of the entries at the dominant tag; search needs a value predicate and its own refusal rows.
- **Prefix stricter than the slice 1 locator.** `xmlread.parse_locator` reads an unindexed step as `[1]` and the resolver accepts non-canonical forms (`0253` Gaps); `--under` refuses them. An agent that supplies a slice 1 locator with an unindexed step gets `locator-invalid` and a message.
- **One prefix, one subtree.** Several subtrees need several calls; no union, no exclusion.
- **Coverage is against the author's inventory** as in slice 3; cited values are author preparation, not independently verified (independent keys cover 20 of them, `benchmark/challenges/README.md`).
- **Locator length and file size unbounded**, as in slice 3 (`0253` Gaps): a long `--under` is accepted up to the argv limit; the index is bounded to 9 digits only to avoid unbounded `int()`.
- **#1137 findings.** Finding 1 (low) and finding 5 (info) are implementation items U14 and U15; finding 4 is folded in (decision 8); findings 2 and 3 (info: the O3 control checked only on `project-ppl`; `int()` accepting ` 5 `, `1_0`, `+1` as paging values, matching slice 2's `--member-index`) are **not** changed by this spec and stay as the reviewer left them. No defect was found in slices 1-3 or in `check_xml_keys.py` during this work; the stricter prefix is a design choice, not a defect of either.
- **Slice 1-3 gaps stand:** binary VI reading, other XML families and save versions, encoded payloads, native rows (#169), R26/R29, absent thresholds, scoring and runs; the reading-method acceptance (#1086) accepts no reader.

**Decisions the reviewer should check:** (1) `--under` takes an element locator in the canonical form, index always written, unindexed steps refused rather than read as `[1]`; (2) the prefix element's own attributes and text are included; (3) selection by element, string form `PREFIX + "/"` only as the definition; (4) `under` key only when the option is given, so slice 3 bytes are unchanged; (5) `total`, `long_values` and `omitted` describe the subtree and are additive; (6) one new reason `under-not-found` (exit 2) while an existing element with nothing to list is a successful empty page; (7) syntax and lookup are checked after slice 1/2's checks; (8) no tag filter; (9) finding 4 of #1137 folded in; (10) the benefit is real for `class-actor` and, at the second level, for the project artifacts, and absent for pages of the other seven.

**Next decision:** an independent review of this spec (recheck the pins, the 6243/6243 subset run and the benefit numbers; cross-family), then one `implementation` task for `--under` citing this file and its sha256.

## Appendix: reference algorithm (prototype used for the measurements; not product code)

```python
# full outline: lvagent.xmloutline.build(root)  (merged, imported read-only)
def build_under(root, element, path):         # slice 3 build, started at `element` with locator `path`
    entries = []
    om = {"whitespace_text": 0, "tail_text": 0, "unaddressable_attribute": 0, "unaddressable_element": 0}
    stack = [(element, path)]
    while stack:
        e, p = stack.pop()
        for n, v in e.attrib.items():
            if ATTR.match(n): entries.append(entry(p + "/@" + n, v))
            else: om["unaddressable_attribute"] += 1
        if e.text is not None:
            if len(e) and e.text.strip() == "": om["whitespace_text"] += 1
            else: entries.append(entry(p + "/text()", e.text))
        cnt, ch = collections.Counter(), []
        for k in e:
            cnt[k.tag] += 1
            if k.tag and TAG.match(k.tag): ch.append((k, p + "/" + k.tag + "[" + str(cnt[k.tag]) + "]"))
            else: om["unaddressable_element"] += 1
            if k.tail and k.tail.strip(): om["tail_text"] += 1
        stack.extend(reversed(ch))
    return entries, om

def element_at(root, prefix):                 # prefix already validated: "/Root" then "/Tag[n]" steps
    node = root
    for tag, n in steps(prefix)[1:]:
        kids = [k for k in node if k.tag == tag]
        if n > len(kids): raise NotFound(tag, n, len(kids))   # under-not-found
        node = kids[n - 1]
    return node

expected = [e for e in full_entries if e["locator"].startswith(prefix + "/")]
assert build_under(root, element_at(root, prefix), prefix)[0] == expected
```
