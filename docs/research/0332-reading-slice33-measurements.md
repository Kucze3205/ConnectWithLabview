# 0332: reader slice 33, the VI settings in `LVSR` (measurements and contract)

Task #1547; `impl-slice33` builds from this file. Parser names: pylabview `5f20e23d` (`LVinstrument.py:137-300`), not
NI's. No LabVIEW was run. Sources: `actor-framework` `371c631c` (loose, three `Documentation/Test Plan/*.zip`, the
2020 `.vip`), `pylavi` `35d2a031`. Artifacts `lvsr-check.py` and `lvsr-listing.tsv` of #1547 reproduce the block lengths,
the bit 5/24 counts and the test values. The scripts for the class-item joins and the Cost prototype were lost when a
rate limit stopped the first session; those numbers were not re-run.
Recovered in 0333 from the session stream of #1547; text unchanged.

## Layout rule

All integers are big-endian; offsets are from the start of the `LVSR` payload.

| save version (bytes 0-3) | block length | measured unique files |
|---|---|---|
| 13.x | 136 | 4 |
| 14.x | 137 | 37 |
| 15.x | 144 | 16 |
| 16.x to 26.x (seen: 16, 20, 21, 23, 24, 26) | 160 | 1, 534, 35, 5, 2, 5 |

All 639 unique files (650 entries), loose and held-out, fit: 0 misses. A shorter layout is a prefix of a longer one.

| offset | width | content | output |
|---|---|---|---|
| 0 | 4 | save version (`rsrcread.decode_version`) | `save_versions` |
| 4, 8, 12 | 4 | flag words | `words` |
| 16, 18, 20, 22 | 2 | flag words | `words` |
| 24 | 4 | flag word | `words` |
| 28 | 4 u | values 0 (47), 1 (592) | `numbers` |
| 32 | 2 u | 1 in all | `numbers` |
| 34 | 2 u | 2 (616), 4 (7), 6 (16) | `numbers`, `kind` |
| 36 | 4 signed | -1 (636), 0 (3) | `numbers` |
| 68, 72 | 4 u | 12 / 16 in all but 3 | `numbers` |
| 76, 78 | 2 u | 0; 0 (564), 2 (22), 3 (53) | `numbers` |
| 112 | 4 u | 0 (581), 4096 (58) | `numbers` |
| 116 | 4 signed | 0 (637), -1 (1), 3 (1) | `numbers` |
| 136 | 1 u | 0 (11), 1 (495), 2 (129); absent at length 136 | `numbers` |

Not output: 40-51 (zero), 52-67 (signature), 80-111, 120-135 and 144-159 (16-byte digests, one of them the password
hash by pylabview's name), 137-139 and 140-143 (padding; `ffffffff`).

### Evidence

Counts are unique files of 639 with the bit set. "Class" items: the 368 member items with `NI.ClassItem.*` in all
containers (209 loose, 56 zip, 103 vip; all joined to a VI). "Named file": a `pylavi/tests` VI whose file name states the
setting (27 files, 21.0, 23.0, 26.0); this is a third party's claim, not a LabVIEW run. "Inner": the 93 private-data
controls inside `.lvclass` files (not in the 639). Class: **C** corroborated, **N** named only, **X** contradicted.

| offset.bit | pylabview name | set | class | other stored fact |
|---|---|---|---|---|
| 4.24 | `SaveParallel` | 135 | C as reentrant; name X | named: set in all 8 `*Reentrant`/`Inline*` reentrant files of 23.0/26.0, clear in both `Non-Reentrant` |
| 4.5 | `IsReentrant` | 132 | C | interchangeable with 4.24, see below |
| 4.7 | `PooledReentrancy` | 95 | C as shared clone | named: set in `Shared-Reentrant` and `Inline.vi`, clear in `Preallocate-*`; class `Flags` bit 7 equal 368/368 (87 set) |
| 8.17 | `ShouldInline` | 133 | C | byte 136 = 2 exactly when set, 129/129 (4 files of 13.x lack the byte); 4 named `Inline*` files set |
| 24.9 | `DebugCapable` | 448 | C | named: `empty_no_debugging.vi` clears it; class `State` bit 9 equal 368/368 (218 set) |
| 4.14 | `RunOnOpen` | 11 | C | named: `empty_run_on_open.vi` 1/1, 26 others clear |
| 4.12 | `HasSetBP` | 1 | C as suspend when called; name X | named: `empty_suspend_when_called.vi` sets it, `add_breakpoints.vi` does not |
| 4.13 | `LibProtected` | 8 | C as locked | named: `empty_locked.vi`, `empty_password.vi` 2/2; no library-lock property to check the "library" part |
| 8.29 | `DefaultErrorHandling` | 89 | C | named: `empty_no_auto_err.vi` clears it, the other 21.0 files set it |
| 8.24 | `ClearIndMask` | 1 | C | named: `empty_clear_indicators.vi` 1/1 |
| 8.10 | `SourceOnly` | 574 | C | named `empty_separate_code.vi`; library `NI.LV.All.SourceOnly` agrees 532, differs 15; no `VICD` block in 561/574 set, `VICD` in 65/65 clear |
| 4.20 | `TypeDefVI` | 16 | C | 16/16 `.ctl`, 0/623 `.vi`/`.vim`; 93/93 inner; all 9 `.ctl` names linked by `TDCC` (type definition link) set it; class `Flags` bit 20 equal 366, differs 2 |
| 8.27 | `IsPrivateDataForUDClass` | 0 | C | inner 93/93 set, standalone 0/639 |
| 34 = 6, 2 | `viType` Control, Standard | 16, 616 | C | 6: 16/16 `.ctl`, 93/93 inner; 2: every `.vi`/`.vim` except the 7 with value 4 |
| 34 = 4 | Global | 7 | N | |
| 4.21 | `StrictTypeDefVI` | 2 | N | also 93/93 inner; no independent fact |
| 4.11 | `DynamicDispatch` | 0 | X | 151 class items with `IsStaticMethod=false`, none set |
| 8.6 | `SuppressXaction` (template) | 283 | X | the corpus holds no template file |
| 8.7 | `AlwaysCallsParent` | 11 | N | only on `IsStaticMethod=false` (11 of 151, 0 of 217): consistent, not proof |
| 4.8 | `LoadFP` | 8 | N | class `Flags` bit 8 copies it (368/368), which names nothing |
| 4.0, 4.1, 4.3, 4.30 | `BadSignal`, `BadNode`, `BadSubVI`, `PropTypesIssues` | 8, 25, 30, 77 | N | |
| 4.6, 4.15, 4.27 | `CloseAfterCall`, `ShowFPOnCall`, `EvalWatermark` | 3, 3, 1 | N | |
| 8.5, 8.9, 12.2 | `TemplateMask`, `InlinableDiagram`, `AutoHndlMenus` | 2, 571, 617 | N | |
| 22, 20 | window flags, hidden buttons | most, 29 | N | |
| 32 | `execPrio` | - | N | `NI.ClassItem.Priority` equal 368/368, but one value (1): cannot tell offsets apart |
| 36 | `prefExecSyst` | - | N | `NI.ClassItem.ExecutionSystem` equal 368/368, one value (-1) |
| 28, 68, 72, 78 | `execState`, grid sizes, control style | - | N | |

### Bits 5 and 24

- Never both set (0 of 639). "4.5 or 4.24" in the VI equals "bit 5 or bit 24" of the class item's `NI.ClassItem.Flags`
  in 368/368 (212 set, 156 clear). The items use both too: 3 have bit 5 where the VI has bit 24.
- Bit 7 occurs without either in 2 files only (`Generate Trace.vi`, source and package copy).
- Source and package copies of one VI: 53 of 122 path-matched pairs have 24 in the source and 5 in the package.
- Bit 24 = reentrant rests on the named files; bit 5 = reentrant rests on the two equivalences above. What makes a
  saver choose one over the other is **undecided** (not the save version: 20.0.1f7 files have either).
- So the output derives `reentrancy` from `5 or 24` and bit 7, and gives `null` for both set, or bit 7 alone.

## Coverage

650 VI/CTL entries, 639 unique; 0 container refusals. Every file has exactly one `LVSR`, id 0. Lengths as above.
No value is outside pylabview's stated ranges (priority 0-4, exec state under `0xF`, inline 0-2). Set bits that the
output does not name (unique files): offset 4: 0:8, 1:25, 3:30, 6:3, 8:8, 15:3, 21:2, 27:1, 30:77; offset 8: 5:2,
6:283, 7:11, 9:571; 12: 2:617; 16: 0:639, 1:629; 18: 0:6, 2:639, 3:639, 4:633, 5:633; 20: 2,3,4:23, 5,7:29; 22:
0-4:633, 5,8:6; 24: 4:360, 12:13, 13:363, 18:61, 21:10, 23:630, 29:1, 30:449.
Limits of the evidence: several C rows rest on one named file; 13.x-16.x have no named file, so their names carry
over by the shared offsets only; no `.ctl` without the typedef bit exists here; every file's password digest is the
empty-string MD5, `empty_password.vi` included.

## Choice

New command `read-vi-settings FILE --expect-sha256 HEX` (`.vi`, `.vim`, `.ctl`). No paging, no new compare command.
The result is the `read-link-entries` envelope with key `vi_settings` instead of `link_entries` (`null` on refusal),
keys in this order:

1. `block`: `id`, `offset` (of the payload in the file), `length`.
2. `save_versions`: `rsrcread.save_versions` as other commands give it.
3. `settings`: list of `{name, value, offset, bits}`, always all 12, in this order:

| name | offset, bits | value |
|---|---|---|
| `kind` | 34, `[]` | 2 `"vi"`, 6 `"control"`, else `null` |
| `reentrancy` | 4, `[5,7,24]` | neither 5 nor 24 and no 7: `"none"`; one of 5/24: `"preallocated"`, with 7 `"shared"`; 5 and 24, or 7 alone: `null` |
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

4. `words`: offsets 4, 8, 12, 16, 18, 20, 22, 24 as `{offset, width, raw_hex, unnamed_bits}`; `unnamed_bits` are the set
   bit numbers (0 = least significant) in no `bits` list above for that offset.
5. `numbers`: offsets 28, 32, 34, 36, 68, 72, 76, 78, 112, 116, 136 as `{offset, width, signed, value}`; 136 is omitted
   when the block has 136 bytes.
6. `notes`: (a) names are shown only where a second stored fact in a corpus agreed, not from a LabVIEW run;
   (b) `null` means the stored bits do not decide; (c) unnamed bits and numbers can differ between two saves of the
   same source.

Only corroborated names are shown, with no class field: pylabview has at least four names the bytes speak against
(4.11, 4.12, 4.24, 8.6), so an unchecked name would be read by an agent as fact. Left out: names for every N and X
row (priority and execution system are numbers at 32 and 36), the digests, the signature, any hex dump of the block.

Refusals, in order: the existing `path-not-regular-file`, `file-too-large`, `unsupported-family`, `original-hash`,
`rsrc-*`; then `vi-settings-no-block` (no `LVSR`), `vi-settings-ambiguous` (more than one `LVSR` block),
`vi-settings-layout` (under 4 bytes, or length and major version not a row of the first Layout table; message gives
both). New reasons are `refused`, exit 2.

**Comparing two versions of one VI:** run the command on both, compare `settings` by `name` and report changed values;
this removes the 5/24 swap. Then compare `numbers` by offset and `words` by offset, reporting other differences as
unnamed. In the 122 source/package pairs the usual unnamed differences were 24.13 (70 pairs) and 8.6 (48), and the raw
word at offset 4 differed by the 5/24 swap (52); they are observations, not a filter to apply.

Unverified LabVIEW behaviour: that LabVIEW shows any of these names' settings as stored, the meaning of `null` cases,
what selects bit 5 or 24, and whether any difference between two saves changes execution.

## Cost

Prototype of the result, `json.dumps(indent=2)` as the CLI prints, `limits` stand-in of 500 characters, 442 loose
files: `Core/ActorFramework/Actor/Actor Core.vi` 6,660 bytes; median 7,290; largest 7,389
(`…/Coupled Message Scripter/Make.vi`). Input cap: the existing 16 MiB and 1,024 blocks; lists have fixed lengths
except `unnamed_bits` (at most 32 per word).

## Test values

`set` lists the `settings` that are not `false`; `words` give `raw_hex` at 4 / 8 / 24 and `unnamed_bits`.

| # | file, sha256 | payload offset, length | set | words |
|---|---|---|---|---|
| 1 | `actor-framework/Core/ActorFramework/Message Enqueuer/Message Priority.ctl` `dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f` | 92, 160 | kind control, reentrancy none, debugging_allowed, automatic_error_handling, separate_compiled_code, typedef | `00100000` [] / `20000440` [6] / `40802200` [13,23,30] |
| 2 | `actor-framework/Core/ActorFramework/Actor/Actor Core.vi` `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c` (bit 24) | 80, 160 | kind vi, reentrancy shared, debugging_allowed, separate_compiled_code | `01000080` [] / `00000600` [9] / `40a02210` [4,13,21,23,30] |
| 3 | `actor-framework/Core/ActorFramework/Actor/Casting Utility For Actors.vim` `b9e24bd166805b46c46dcb2723474035bbc1fc62f76d3ae756813fea56efd059` (bit 5) | 36, 160 | kind vi, reentrancy preallocated, inlined, separate_compiled_code | `08000020` [27] / `00020620` [5,9] / `00800000` [23] |
| 4 | `pylavi/tests/reentrancy/26.0/Inline - preallocate.vi` `51584424621474f62eabc83489e5bbbe7a2250132af45e79943b754d1b7ffd4b` | 36, 160 | kind vi, reentrancy preallocated, inlined, separate_compiled_code | `01000000` [] / `00020600` [9] / `00802000` [13,23] |
| 5 | member `Test Harness/VI Prototypes/Prototype Send Data Abstract.vi` of `actor-framework/Documentation/Test Plan/Test Harness Master.zip`, `b4b9ea28a808970b1ac63555a946d0ea2fc05e3a31a5c28ff8c67a49433729d0` (13.0) | 36, 136 | kind vi, reentrancy preallocated, inlined; no `numbers` entry 136 | `40000020` [30] / `00020200` [9] / `00800000` [23] |
| 6 | member `File Group 0/vi.lib/ActorFramework/Actor/Actor Core.vi` of `actor-framework/Builds/actor_framework_2024_for_2020-2.0.0.23.vip`, `8bbee41c366c626c25ea4876f0a4be5620bbcc2b0414b149685ff457d2e63a14` | 80, 160 | same `settings` as case 2 although word 4 differs | `000000a0` [] / `00000600` [9] / `40800210` [4,23,30] |

Built payloads. `B` is these 40 bytes:
`2000800001000080 0000060000000004 0003003c0000001f 4080020000000001 00010002ffffffff`; `P(n)` is `B` padded with
zeros (or cut) to `n` bytes. Put each in an `LVSR` block of id 0 with `rsrc_support.build`.

| case | payload | expected |
|---|---|---|
| base | `P(160)` | kind vi, reentrancy shared, debugging_allowed, separate_compiled_code; unnamed: 4 [], 8 [9], 12 [2], 16 [0,1], 18 [2,3,4,5], 20 [], 22 [0,1,2,3,4], 24 [23,30]; numbers 28=1, 32=1, 34=2, 36=-1, rest 0 |
| short / extra | `P(159)`, `P(161)`, `P(136)`, `P(3)` | `vi-settings-layout` |
| unmeasured version | `P(136)` with bytes 0-3 `12008000` | `vi-settings-layout` |
| no block / two | only a `vers` block / `LVSR` ids 0 and 1 | `vi-settings-no-block` / `vi-settings-ambiguous` |
| unknown bits | `P(160)`, offset 4 `80000800`, offset 8 `20000440` | reentrancy none, automatic_error_handling true; unnamed 4 [11,31], 8 [6] |
| undecided | offset 4 `00000080`; offset 4 `01000020` | `reentrancy` `null` in both |
| other type | offset 34 `0004` | `kind` `null` |

## Design facts

- `src/lvagent/rsrcread.py`: `Refusal` :34, `parse` :40, `decode_version` :113, `save_versions` :122; `MAX_SIZE` = 16 MiB
  :18, `MAX_BLOCKS` = 1024 :19.
- Command template: `src/lvagent/linkinfo.py` `new_link_result` :62, `read_link_entries` :239 (check order: regular
  file, size, `family.detect_rsrc_read` (`family.py`:120), sha256, `rsrcread.parse`).
- `src/lvagent/xmlread.py`: `new_result` :52 (add `vi_settings=True`, same version declaration as `linkinfo`),
  `_finish` :144, `ERROR_REASONS` :25, `UNSUPPORTED_REASONS` :26 (no change to either).
- `src/lvagent/cli.py`: `LINK_COMMANDS` :33 (same kind of tuple), aggregate :41, parser :544, internal-error branch
  :637, dispatch :695, output :651.
- Fixtures: `tests/rsrc_support.py` `build(blocks)` :124, `RsrcWorkspace` :240.
- Refusal reasons in force are reused unchanged; only the three `vi-settings-*` are new.

## Files

- New `src/lvagent/visettings.py` (limits text, decode, `read_vi_settings`).
- Change `src/lvagent/cli.py`, `src/lvagent/xmlread.py`.
- New `tests/test_read_vi_settings.py` (built payloads; real-file cases 1 and 2 as the suite reads other corpus files).
- `docs/product/cli.md`: new section `## Reading slice 33: VI settings` at the end of the reading slices.
