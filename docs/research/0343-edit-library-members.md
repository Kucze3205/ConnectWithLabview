# 0343: VI edits on library members

## Question

Family 1 of `0342-writing-direction.md`: which file conditions of `set-vi-constant` and `replace-vi-primitive` can go, and which must stay, so that a VI with a `LIBN` block can be edited?

Answer from the files: drop `libn-block` and the zero-salt requirement; keep `hash_1`, check and recompute `hash_2` only; keep the other conditions. 390 of 405 corpus `.vi` then pass (20 today). **Whether LabVIEW accepts such a file is unverified**; two files are ready for that check.

Marks: **[M]** measured here, **[R]** read, **[I]** inferred. Corpus: actor-framework `371c631c16155d88f02be11a953e4964d7452fd8`. Second reader: pylabview `5f20e23de6a386021eb955c825cc43d221f09ff1`, paths below relative to `pylabview/`. Scripts are release assets (`.session/artifacts/`), run with `python3 -B` from the repository root.

## Rule

`hash_2 = md5(hash_1 + md5(BDHb content))`; content = the inflated heap without its 4-byte length. `BDPW` = password md5 [0:16], `hash_1` [16:32], `hash_2` [32:48].

**Second reader** (`0343-second.py`, pylabview's `recalculateHash1`/`2`, not `viedit._hashes`) **[M]**:

| VIs with a 48-byte `BDPW` | count | `hash_2` | `hash_1` | zero salt |
|---|---|---|---|---|
| with `LIBN` | 352 | 352 | 352 | 38 |
| without | 47 | 47 | 47 | 20 |

The other 6 of 405 have no `BDPW`. All 399 salts came from the connector pane, none from a search.

**`hash_1` does not depend on `BDHb`.** It is `md5(password md5 + LIBN names joined ':' + LVSR + salt)` (`LVblock.py:4586-4604`) **[R]**; the salt is the number, string and path terminal counts of the connector pane (`CPC2`/`VCTP`, `:4430-4511`) **[R]**. The edit writes none of these, and on both edited copies pylabview reproduces the unchanged `hash_1` and the new `hash_2` **[M]**.

**What an edit must change** (`0343-build.py`) **[M]**. Heap offsets count the 4-byte length; file offsets are from the file start.

| | `Get Clone Name.vi` | `Add Abstract Message Attribute.vi` |
|---|---|---|
| `BDHb` heap bytes | 1350 `01`>`02` (entry at 1345) | 5391, 5454, 5506, 5536 `67`>`68` (`primIndex`); 5533 `1a`>`1b` (`primResID`) |
| `hash_2`, file offset | 380: `8badbc96…`>`08b788e1…` | 1320: `82b4243c…`>`f57c477d…` |
| `BDHb` payload at | 2860 | 5612 |

`BDHb` is deflated again; if its packed size changes, block offsets, `data_size` and `metadata_offset` move (`viedit.py:271-289`) **[R]**. Here the sizes did not change.

**What it must keep** **[M]**: heap length (2442 and 19485 bytes), so positions stored elsewhere (such as link offset lists) stay valid **[I]**; `BDPW` [0:32]; every other block, including `LIBN`, `LVSR`, `CPC2`, `VCTP`, `DTHP`, `RTSG`, `HIST`, `LIbd`. All seven `viedit.verify` checks pass for both files with `_hashes` replaced by the kept-`hash_1` form.

**Other values derived from the diagram: none found** (`0343-derived.py`) **[M]**. For the 399 VIs, six digests each (md5 of content, heap, block payload, zlib stream and file; `hash_2`) were searched as bytes, hex and base64 in all 1476 corpus files, every block raw and inflated (`LVSR`, `RTSG`, `HIST`, `LIBN`, `DTHP` included): 0 hits, apart from `hash_2` in its own `BDPW`. CRC32/Adler-32 of the content in those five blocks: 0 hits. `LIBN` holds names, `DTHP` is 4 bytes, `RTSG` 16, `HIST` 40. This does not cover salted or unknown digests: a LabVIEW save of a constant edit changes `LVSR` `viSignature`, `field50_md5`, `field78_md5`, one flag byte, `RTSG` and `HIST`, with no known rule (`0300-binary-edit-recheck.md`) **[R]**. The edit leaves them as they were.

**Library files and callers** of the two members (`0343-callers.py`) **[M]**: no other file holds their `hash_1`, `hash_2`, `viSignature`, `field50_md5`, `field78_md5` or `RTSG` (only `libpass_md5`, the md5 of an empty password, is common). The `.lvlib` items hold `Name`, `Type`, `URL` only: no hash, no date. Callers (7 and 1 VIs) name them in `BDHb`/`LIbd`/`LIvi`; pylabview's VI link fields are name, path, flags, connector type id and library version (`LVlinkinfo.py:117-145, 208-232, 306-326`) **[R]**: no digest or date.

**A wrong stored `hash_1`.** Today it gives `integrity-mismatch`; a check of `hash_2` alone does not see it. That hides a file whose password field, library names, `LVSR` or connector pane were changed without updating `hash_1`, for example a password removed by rewriting only `BDPW` [0:16] **[I]**. A tool can still report it: parse the `LIBN` names and try each salt. Largest corpus counts are 11, 16 and 30, and all triples 0..31 cost 32768 md5, 0.012 s per file (`0343-salt-cost.py`) **[M]**. A miss means "wrong `hash_1` or a count above the bound".

## Coverage

| Conditions | VIs that pass, of 405 |
|---|---|
| today | 20 (`libn-block` 352, `integrity-mismatch` 23, `block-count` 6, code 3, password 1; first reason only) |
| new | 390 |

The 15 excluded (`0343-inspect.py`, which also reports the diagram places named in `## Owner steps`) **[M]**:

- No `BDPW` (6): `Localized Strings.vi` in `Core/ActorFramework/tracing/Support` (also has `VICD`), and under `Providers/`: `AddActor/Support`, `MessageMakerProvider/Support`, `MessageMakerProvider/_Message Maker/_support`, `MessageRescripter/Support`; `MessageMakerProvider/AFPP Shared/Constants.vi`.
- Compiled code inside (3): `Core/Install Support/Restore Framework.vi`, `.../Stash Framework.vi`, `Tooling/VIP_Post-Install Custom Action.vi`.
- Password (6): `Get Linked Files.vi`, `Get Project Item from ID.vi`, `Inline SubVI.vi`, `Resolve Symbolic Paths.vi` (all in `.../AFPP Shared`), `.../MessageMakerProvider/Support/Is Actor Public Method.vi`, `Tooling/Post Build Icon Editor PPL.vi`.

With the two existing edits this reaches 78 four-byte I32 constants in 54 files and 9 Add nodes in 3 files, all in `Message Maker.lvlib` (`0343-targets.py`) **[M]**. Save versions of those files: `20008000` 52, `21008000` 2.

## Conditions

Stop and write nothing when (in this order; reason codes of `viedit`):

| Reason | Test |
|---|---|
| `container-layout` | the reader does not cover the file byte for byte |
| `block-count` | not exactly one each of `LVSR`, `BDPW`, `BDHb`, `FPHb`, `VCTP`, `DTHP` |
| `integrity-block` | `BDPW` is not 48 bytes |
| `password` | `BDPW[0:16] != md5("")` |
| `compiled-code-not-separated` | `LVSR` word at 8 lacks `0x400`, or a `VICD` block exists |
| heap reason | `BDHb` or `FPHb` does not walk to its end |
| `integrity-mismatch` | `BDPW[32:48] != md5(BDPW[16:32] + md5(BDHb content))` |
| target reasons | unchanged: uid absent or repeated, wrong class, type not I32, old value or function not as expected |
| verify | a check of `viedit.verify` fails |

The draft task must change three uses of `_hashes` (`viedit.py:245, 293-294, 332`): `plan` checks only `hash_2`; `build` writes only [32:48]; `verify` compares [0:32] with the original and recomputes `hash_2`. The `libn-block` test (`:231-232`) goes.

## Targets

Library members that pass the new conditions, each with one I32 constant; neither file name occurs elsewhere in `docs/research/` **[M]** (`0343-wiring.py`).

1. `Providers/AddActor/CreateNewWizard_GetWeight.vi` (`Add Actor.lvlib`), sha256 `c762789d1874c91dc1d0b17f25f56b02d6a7215be19669d2f036caa3d5bd81a7`, uid 92, old 80200, wired to indicator `Weight`. Request: "Make this wizard report weight 80205 instead of 80200." The `AddActorInterface` VI of the same name holds 80210: give the path.
2. `Providers/AddActor/Classes/Actor Store/Retrieve Root Actor.vi` (`Actor Store.lvclass`), sha256 `128c6629c60db1f828caabe3910143f2e9ee3020f3c1504466f2c758ec7ab366`, uid 289, old 19, wired to `error code` of `Error Cluster From Error Code.vi`. Request: "Retrieve Root Actor should raise error 7 instead of 19."

## Owner steps

Needed: only LabVIEW can show that it opens and saves a library member with kept `hash_1` and stale `LVSR`/`RTSG`/`HIST`.

Files (release assets of this task; a name may carry a prefix):

| Asset | sha256 |
|---|---|
| `constant-original.vi` | `2db325b4adfdfb12931d907b206b7a5d753867339d4f9af889d526a61747ff49` |
| `constant-edited.vi` | `e7645b8fc97e35c0bde824de6570695ebd5ce7d7f831853b8d81a0d2dab4189e` |
| `subtract-original.vi` | `b276b5f7b43f0574f8999ec682dfd18b86aa6816de6e4fe512bdfb92928a6d7d` |
| `subtract-edited.vi` | `c4978dca7e1ce50460cddaf6a7d5862e065c883542a3f832ca69186c58229461` |

LabVIEW: the files are saved in `20008000` (LabVIEW 2020), so 2020 or later is needed; 2026 is fine **[I]**.

1. Make two fresh copies of Actor Framework at commit `371c631c`: folders `control` and `test`.
2. Copy the files over the members, **keeping the member's file name**: `constant-*` to `Core\ActorFramework\tracing\Support\Get Clone Name.vi`; `subtract-*` to `Providers\MessageMakerProvider\_Message Maker\_support\Add Abstract Message Attribute.vi`. `-original` goes into `control`, `-edited` into `test`. Check with `certutil -hashfile "<file>" SHA256`.
3. Do all of `control`, close LabVIEW completely, then do the same in `test`.
4. Constant: open `Core\Actor Framework Core.lvproj`, then `Get Clone Name.vi` from the project. Subtract: close that project, open `Providers\AFPP 2024 for 2020.lvproj`, then File > Open the `Add Abstract Message Attribute.vi` of this folder. **Do not run it** (it is a scripting tool).
5. For each VI, first check File > VI Properties > General: the path must be inside this folder, not `vi.lib` or `resource`. A wrong path or a same-name conflict means no result: report it.
6. Record every load dialog (error, password, missing file), and whether the Run arrow is solid or broken.
7. Look at the block diagram. Constant: the number wired to the index input of Index Array is **1** in control, **2** in test. Subtract: inside the While Loop, in the case shown on opening, the node with constant 2 on its lower input is **Add** in control, **Subtract** in test.
8. Move any object with an arrow key and back, File > Save, close, reopen, record again.

**Yes** = in `test`, both VIs open with no dialog or Run-arrow difference from `control`, show 2 and Subtract, save, and reopen the same way. A save prompt that `control` also shows is not a difference. Anything else = **no**: send the VI name and the exact message.

## Open

- LabVIEW behaviour is unverified: load, lock or password prompt, recompile, save, and any check of the kept `LVSR` digests, `RTSG` and `HIST`. `cli.md` records owner checks of research outputs (#1436, #1463), none on a library member.
- The check covers two `.lvlib` members of save version `20008000`; no `.lvclass` member and no `21008000` file.
- Choice for the draft task: the proposal drops the `hash_1` test. Keeping it as a refusal with a salt search over 0..31 would lose no corpus VI (399 of 399) and close the blind spot above, at the cost of reading `LIBN`.
- Add to Subtract targets for a method task are thin: of the 3 files with an Add, one is the owner-check file and one shares its name with a trial subject; `Clean Up Panel.vi` has 7 Add nodes, so a request needs a longer description.
