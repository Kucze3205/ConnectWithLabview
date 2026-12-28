# 0342: next edits of LabVIEW files

## Question

Which edits should an agent be able to make next, offline and keeping the save version? Task #1646; report only.

Marks: **[M]** measured in this session, **[R]** read in a named document or source, **[I]** inferred. No LabVIEW was run: everything about loading, running or saving an edited file is unverified.

Corpus **[M]**: NI Actor Framework, commit `371c631c16155d88f02be11a953e4964d7452fd8`, 405 `.vi`. The #1633 scan (`corpus-scan.json`, sha256 `1434ca64...`) has 448: these 405 plus 43 test files of `pylavi`, `docs` and `pylabview`. Counts below use the 405 unless marked "scan". **[I]** This is one object-oriented project by one author, mostly save version `20008000`: library membership and refnums are probably over-represented and numeric code under-represented (no DBL constant at all). The counts rank edits for this code, not for LabVIEW projects in general.

Scripts **[M]** (repository root, `python3 -B`, this order; release assets of #1646): `0342-scan.py` (exclusions), `0342-hash.py` (password hashes), `0342-count.py` (targets), `0342-more.py` (value forms, trial rebuild), `0342-last.py` (callers, Add nodes), `0342-dup.py` (copies in other blocks). Each reads with `rsrcread.parse`, `heapvalues.values(types=True)` and `heapgraph.graph(texts=...)`, the functions behind `read-heap-values --types` and `read-diagram-graph`. They expect to sit in `.session/m/`.

## Candidates

"Today" means VIs that meet the current file conditions (20 of 405); "lifted" means the 390 of `## File conditions`. Unmarked cells under unknowns and owner evidence are **[I]**.

| Candidate | Targets **[M]**, script | Readers decode **[R]** cli.md | Unknown byte rules | Must change with it | Owner evidence |
|---|---|---|---|---|---|
| String constant | 376 in 117 files; lifted 358, today 26 (`count`) | value: length + bytes (slice 19) | constant bounds; role of copies | **[M]** of 170 values of 12+ bytes, 57 also occur in `VCTP`, 49 in `DFDS`; **[I]** some may be constant data | before/after pair |
| Boolean constant | 239 in 107 files; lifted 232, today 11 (`count`) | value (slice 18) | **[M]** stored as 1 byte `01` (156) or 2 bytes `0000` (83), so a flip changes length **[I]** | not known | pair |
| DBL constant | **0** (`count`) | yes (slice 18) | none measured | none known | none |
| Comment text (diagram) | 437 in 216 files; lifted 426, today 15 (`count`) | `--texts` (slice 30) | whether label bounds and text record follow the length | **[M]** 0 of 408 texts of 12+ bytes found in another block | pair |
| Label text | 916 constant terminals carry a label string, visibility not checked; 113 VI descriptions (`count`) | slices 28, 30 | bounds; description block not examined | **[I]** a front-panel label also names a terminal in `VCTP`, the connector pane and callers | pair per label kind |
| Function replaced, same terminals | 1023 function nodes in 199 files; 216 (106 files) share roles and type labels with another `primResID` seen: 15 groups, largest 55, 27, 17, 16, 13, 13 (`count`). Add: 9, all I32; lifted 9, **today 0** (`last`) | ids, types, 26 names (slice 41) | **[I]** equal signature does not show interchangeability; only Add to Subtract is established (`differences.md`) | `primResID`, `primIndex`, hashes | evidence per group |
| New node on a wire (`WM1-diagram-not`) | 737 Boolean source terminals on wires, 179 files (`count`) | graph, wire forms (slices 22, 24) | new objects, uids, signal and wire geometry | several `BDHb` structures; **[I]** `VCTP`, `DTHP` | before/after pair |
| Library or class membership | 12 `.lvlib`, 48 `.lvclass`, 367 `VI` items (`count`); 358 VIs have `LIBN`, 47 do not (`hash`) | `LIBN` names are plain strings; linker entries (slice 14); member commands | writing `LIBN`; linker entries of callers | **[M]** library XML; class items carry `NI.ClassItem.ConnectorPane`; **[M, byte proxy]** 346 of 358 members and 12 of 47 non-members have their file name in another VI (median 2 and 0, max 35 and 2) (`last`) | pair including a caller |

## File conditions

Scan, 448 files **[M]** (`scan`); 36 meet all conditions.

| Condition | Excludes alone or with others | Excludes it only | Meet if this one is lifted |
|---|---|---|---|
| `LIBN` block | 364 | 0 | 36 |
| compiled code not separated | 25 | 16 | 52 |
| password not shown empty (6 unreadable) | 13 | 0 | 36 |
| hash rule not reproduced | 395 | 23 | 59 |

Together: `LIBN`+rule 353, rule only 23, code only 16, `LIBN`+password+rule 10, code+rule 7, three other combinations 3. Lifting `LIBN` and rule together gives 412.

**`LIBN` is not a real unknown.** The scan and `viedit._hashes` use no library name and a zero salt. **[R]** pylabview 5f20e23d `LVblock.py:4586-4605`: `hash_1 = md5(password_md5 + names joined by ':' + LVSR + salt)`; the salt is three little-endian u32 terminal counts (`:4430-4434`). **[M]** (`hash`) With salt counts searched in 0..31, `hash_1` reproduces on **352 of 352** `LIBN` VIs and 47 of 47 others; the salt is zero in only 38 and 20 of them. `hash_2 = md5(hash_1 + md5(BDHb content))` reproduces on 399 of 399 (6 VIs have no `BDPW`).

**[I]** An edit of `BDHb` leaves password, names, `LVSR` and salt as they are, so `hash_1` stays. The tool only has to check `hash_2` against the stored `hash_1` and recompute `hash_2`; it needs neither `LIBN` nor the salt. For zero-salt VIs without `LIBN` the output is the same as today's.

**[M]** VIs meeting the remaining conditions (empty password, separated code, `hash_2`): **390 of 405** against 20 today. Excluded: password 6, code 4, no `BDPW` 6 (one VI has two). **[M]** (`more`) In memory, one I32 constant was changed in each of the 54 such VIs that has a 4-byte one (45 library members) and rebuilt with `viedit.build`, `hash_1` kept: all seven checks of `viedit.verify` pass in all 54. **[M]** `VI` items of the library files have no property named as a digest; **[I]** they need no change for a value edit. Unverified: that LabVIEW accepts an edited library member.

**Compiled code not separated** (4 of 405; scan 25). Unknown: `VICD` would hold code for the old diagram, and whether LabVIEW recompiles, runs it stale or rejects the file is unverified; **[R]** `DFDS` also differs in this save mode (`0300-binary-edit-recheck.md`, citing 0106 P8). Lifting it adds at most a few VIs, far less than one new edit kind.

`LVSR`, `RTSG` and `HIST` stay unexplained **[R]** (0300). The owner's checks of single edit outputs (cli.md limits, #1436, #1463) cover no library member.

## Proposed package

In this order:

1. **File conditions**: drop `libn-block` and the zero-salt requirement. No new byte rule. **[M]** 20 to 390 VIs; I32 constants from 6 in 5 files to 85 in 56 files (some are the 5-byte form, refused today); Add nodes from 0 to 9. An agent can then use the two existing edits in library and class members, which is where this project's code is. It also multiplies families 2 and 3.
2. **String and Boolean constant values**. **[M]** 590 targets after family 1 (358 + 232; 37 without it), against 85 for I32. An agent can change messages, names, keys and flags written in the diagram. DBL is left out: no target.
3. **Diagram comment text**. **[M]** 426 targets after family 1 (15 without), in the most files of any candidate (216 before conditions), and no copy found outside `BDHb`. An agent can keep comments true when it changes code. **[I]** Comments should not affect execution, so an owner check is cheaper.

## First unknowns

The questions, failure signs and owner steps here are proposals **[I]**.

**Family 1.** Question: does LabVIEW accept a library member whose `hash_1` is kept and `hash_2` recomputed? Offline files cannot answer it. Not a pair but one owner check of the implemented tool:

1. Copy the whole Actor Framework folder twice (control and test).
2. In the test copy run `set-vi-constant` on `Core/ActorFramework/tracing/Support/Get Clone Name.vi` (sha256 starts `2db325b4adfdfb12`, uid 91, value 1 to 2; `LIBN`, non-zero salt).
3. In LabVIEW 2026 open the VI from its project in each copy. Record: load errors or password prompt, Run arrow, the constant's value. Save, close, reopen and record again.
4. A save prompt may come from the older save version alone **[I]**; compare with the control.

It would fail if LabVIEW rejects or locks only the edited copy.

**Family 2.** Question: are the `DFDS` (and `VCTP`) copies of a string part of the constant, so that they must change too? Files: the corpus VIs found by `dup`, the `DFDS` and `VCTP` classes of pylabview, the pair below. Not possible offline if the constant's copy cannot be located by a rule, or the pair changes another block with a value that cannot be derived. Booleans: the pair shows whether the two body forms are all that changes.

**Family 3.** Question: must the label bounds or other text-record fields change with the length? Files: stored bounds against texts of the corpus comments, `LVheap.py`, the pair. Not possible offline if LabVIEW refuses stale fields and no rule derives them; bounds that merely clip the text would be a cosmetic limit (all unverified).

**One owner pair set for families 2 and 3** (LabVIEW 2026, new VI, "Separate compiled code from source file" on):

1. Place a String constant `alpha-text-0001` and a Boolean constant False, each wired to its own indicator, and a free comment `short comment`. Save as `v0.vi`. Close.
2. Open `v0.vi`, change nothing, File > Save As `control.vi`. Close.
3. From a fresh open of `v0.vi`, change only the string to `beta-text-much-longer-0000000002`; Save As `string.vi`. Close.
4. From `v0.vi` again, change only the Boolean to True; Save As `bool.vi`. Close.
5. From `v0.vi` again, change only the comment to `a much longer comment that needs a second line of text`; Save As `comment.vi`. Close.
6. Send all five files and the LabVIEW version.

## Not proposed

- **DBL constants**: no target in this corpus **[M]**. Reconsider with numeric code.
- **Path constants** (lifted 86) **[M]**: a natural follow-up to family 2; the value form has its own structure **[R]** (slice 19). Typedef constants (107, 72 files) need their typedef's rules **[I]**.
- **Function replacement**: **[M]** at most 212 nodes after lifting, split over 15 groups, and each pair needs its own evidence that it is a valid swap.
- **New node on a wire**: many targets, but the most unknown structures **[I]**.
- **Library membership**: the hash input is now known (salt found for 399 of 399), but callers and library files change too **[I]**, so it is a multi-file edit.
- **Label text** other than comments: ripples to panes and callers **[I]**.
- **Lifting compiled code not separated**: see above. **Passwords**: keep the refusal; it is the file owner's protection.
