# 0338: dependencies of a project and a library, and what a moved file breaks (second blind trial)

A development trial, **not a benchmark result and not evidence of product quality**. Issue #1598.

## Method

Documents: only the three guides of this checkout, each read once, whole. No `--help`, no other document, source, test, history or Markdown under R. sha256:

- `reading-guide.md` `7bbd2ab04ab979fc44fe24d83aa9543a90a304d236c579f89c6289159ddacae2`
- `impact-guide.md` `e60ec3b063f4e8aad89baeb37f264748f4e9c44d37ab26e5fee6e58d7a27a21c`
- `project-guide.md` `3528cd75b318375cc7237d9587d225f1abcdb5efcff17fc849aaa9e4d51c8a2a`

Facts about LabVIEW files come from `find-needed-files`, `read-xml-outline`, `read-xml-values`, `read-link-entries` and `find-declared-references`. Own scripts list and hash files, run and log commands, and select, join and compare stdout. The `impact-guide.md` typedef sweep was not needed: neither moved file is a typedef.
Full lists: artifact `closure.json`.

**Row counts**

| section | state | mark | rows |
|---|---|---|---|
| Project direct P1-P20 | in tree 19, undecided 1 | read | 20 |
| Project direct, grouped | LabVIEW | read | 180 |
| Project through files | in tree 246, LabVIEW 17 (grouped) | read | 263 |
| Project through files PT1-PT7 | undecided | inferred | 7 |
| Library direct L1-L23 | in tree | read | 23 |
| Library through files (grouped) | in tree 154, LabVIEW 62 | read | 216 |
| M1.1-M1.6 | path no longer leads | read | 6 |
| M2.1-M2.14 | path no longer leads | read | 14 |
| M2.15 | unknown | not readable | 1 |

- Subject P sha256 `29851185825299dd2ede390d2e68d6d3e1c4f281a1efb713efa8d92bc1f1fc35`
- Subject L sha256 `ce7a23277fbbfc876f264dc3dcf9e3c975c6d47ca78df75d04e5ddb15954d40e`

## Project

P is the LabVIEW 2020 project of the Actor Framework provider tools: 7 libraries, 3 classes, 4 VIs and 5 `.ini` files listed as its own items, which pull in 246 further files of the tree through libraries and classes. From outside the tree it needs LabVIEW's `vi.lib` and `resource` folders (197 files, not checked) and a `systemLogging.dll` stored without any folder. No file is reported missing; 8 paths are undecided (the DLL, 4 instances embedded in VIs, 3 absolute paths of the author's disk). The list is not complete (`complete` false, see below).

### Direct entries (200 file entries, 10 items that are no file)

Locator: `read-xml-outline`, `/Project/<item>/@URL`; `[1]/[4]` means `Item[1]/Item[4]`. Prefixes: `Pr/` = `Providers/`, `MMP/` = `Providers/MessageMakerProvider/`, `MMk/` = `MMP/_Message Maker/`, `MC/` = `MMk/_Maker Classes/`, `MR/` = `Providers/MessageRescripter/`.

| # | stored path | resolved | state | item | mark |
|---|---|---|---|---|---|
| P1 | `systemLogging.dll` | none | undecided | [1]/[11]/[44] | read |
| P2 | `../MessageRescripter/Message Rescripter.lvlib` | MR/Message Rescripter.lvlib | in tree | [1]/[10] | read |
| P3 | `../GProviders/ActorMessageMaker.ini` | Pr/GProviders/ActorMessageMaker.ini | in tree | [1]/[1]/[1] | read |
| P4 | `../GProviders/AddActor.ini` | Pr/GProviders/AddActor.ini | in tree | [1]/[1]/[2] | read |
| P5 | `../GProviders/AddActorInterface.ini` | Pr/GProviders/AddActorInterface.ini | in tree | [1]/[1]/[3] | read |
| P6 | `../GProviders/MessageMaker.ini` | Pr/GProviders/MessageMaker.ini | in tree | [1]/[1]/[4] | read |
| P7 | `../GProviders/MessageRescripter.ini` | Pr/GProviders/MessageRescripter.ini | in tree | [1]/[1]/[5] | read |
| P8 | `../Install Support/AFPP Post-Uninstall Custom Action.vi` | Pr/Install Support/AFPP Post-Uninstall Custom Action.vi | in tree | [1]/[2]/[1] | read |
| P9 | `../Install Support/AFPP Pre-Install Custom Action.vi` | Pr/Install Support/AFPP Pre-Install Custom Action.vi | in tree | [1]/[2]/[2] | read |
| P10 | `../MessageMakerProvider/_Message Maker/_templates/Abstract Message Template/Abstract Message Template.lvclass` | MMk/_templates/Abstract Message Template/Abstract Message Template.lvclass | in tree | [1]/[3]/[1]/[1] | read |
| P11 | `../MessageMakerProvider/_Message Maker/_templates/Concrete Message Template/Concrete Message Template.lvclass` | MMk/_templates/Concrete Message Template/Concrete Message Template.lvclass | in tree | [1]/[3]/[2]/[1] | read |
| P12 | `../MessageMakerProvider/_Message Maker/_templates/Concrete Message Template/Dummy Read Attributes.vi` | MMk/_templates/Concrete Message Template/Dummy Read Attributes.vi | in tree | [1]/[3]/[2]/[2] | read |
| P13 | `../MessageMakerProvider/_Message Maker/_templates/Message Template/Dummy Actor Method.vi` | MMk/_templates/Message Template/Dummy Actor Method.vi | in tree | [1]/[3]/[3]/[1] | read |
| P14 | `../MessageMakerProvider/_Message Maker/_templates/Message Template/Message Template.lvclass` | MMk/_templates/Message Template/Message Template.lvclass | in tree | [1]/[3]/[3]/[2] | read |
| P15 | `../ActorMessageMaker/Actor Message Maker Provider.lvlib` | Pr/ActorMessageMaker/Actor Message Maker Provider.lvlib | in tree | [1]/[4] | read |
| P16 | `../AddActorInterface/Add Actor Interface.lvlib` | Pr/AddActorInterface/Add Actor Interface.lvlib | in tree | [1]/[5] | read |
| P17 | `../AddActor/Add Actor.lvlib` | Pr/AddActor/Add Actor.lvlib | in tree | [1]/[6] | read |
| P18 | `../MessageMakerProvider/AFPP Shared/AFPP Shared.lvlib` | MMP/AFPP Shared/AFPP Shared.lvlib | in tree | [1]/[7] | read |
| P19 | `../MessageMakerProvider/Message Maker Provider.lvlib` | MMP/Message Maker Provider.lvlib | in tree | [1]/[8] | read |
| P20 | `../MessageMakerProvider/_Message Maker/Message Maker.lvlib` | MMk/Message Maker.lvlib | in tree | [1]/[9] | read |

Direct LabVIEW entries, 180 (all under Dependencies, `Item[1]/Item[11]`; stored path read, target not checked): <vilib> (loose) 31; <vilib> error.llb 28; <resource> (loose) 27; <vilib> picture.llb 15; <vilib> libraries and classes 14; <resource> lvconfig.llb 13; <vilib> libraryn.llb 6; <vilib> traverseref.llb 6; <vilib> pictutil.llb 6; <vilib> cursorutil.llb 5; <vilib> miscctls.llb 5; <vilib> _analyzerutils.llb 4; <vilib> PictureSupport.llb 3; <resource> libraries and classes 2; <vilib> colorconv.llb 2; <vilib> file.llb 2; <vilib> jpeg.llb 2; <vilib> pixmap.llb 2; <vilib> CFURL.llb 1; <vilib> system.llb 1; <vilib> lvfile.llb 1; <vilib> dlg_ctls.llb 1; <vilib> event_ctls.llb 1; <vilib> FileDialogBlock.llb 1; <vilib> png.llb 1.
No file (`read-xml-outline`, items without `@URL`): My Computer 1, folders 7 (one inside Dependencies), Dependencies 1, Build Specifications 1. `not_followed`: build_specifications 1, friends 0.

### Through other files (distance over 1): 270 rows

in tree 246, LabVIEW 17, missing 0, undecided 7. Whole closure (direct and through files): missing 0, undecided 8, in tree 265, LabVIEW 197.
Mark: `read` (stored path and state from `find-needed-files`, fields `path`, `state`, `needed_by`); LabVIEW targets are not checked.

In tree by folder: MC/Abstract Icon Prototyper 2; MC/Abstract Message Scripter 8; MC/Concrete Message Scripter 6; MC/Concrete Send Builder 4; MC/Concrete Send Renamer 2; MC/Coupled Message Scripter 7; MC/Message Scripter 37; MC/Prototyper 4; MC/Reference Method Prototyper 2; MC/Send Builder 2; MC/Target Method Icon Reader 2; MC/Target Method Prototyper 2; MC/User Defined Prototype 2; MMP 8; MMP/AFPP Shared 9; MMP/Support 6; MMk/_support 48; MMk/_templates/Abstract Message Template 2; MMk/_templates/Concrete Message Template 1; MMk/_templates/Message Template 2; MR 4; MR/Classes/Abstract Message Rescripter 6; MR/Classes/Concrete Message Rescripter 6; MR/Classes/Coupled Message Rescripter 6; MR/Support 16; Pr/ActorMessageMaker 8; Pr/ActorMessageMaker/Support 4; Pr/AddActor 7; Pr/AddActor/Classes/Actor Store 4; Pr/AddActor/Classes/INI Store 4; Pr/AddActor/Classes/Target Store 5; Pr/AddActor/Support 11; Pr/AddActorInterface 7; Pr/AddActorInterface/Support 2.

LabVIEW by container: <vilib> (loose) 11; <vilib> libraries and classes 3; <resource> (loose) 1; <vilib> lvfile.llb 1; <vilib> traverseref.llb 1.

PT1-PT4: by project guide section 2 a path without a leading step is an instance inside the VI, not a missing file (inferred from a relative `LIbd IUVI` link).

| # | file (stored) | state, reason | one file that needs it (`read-link-entries` offset) | mark |
|---|---|---|---|---|
| PT1 | `0` | undecided: embedded instance (note above) | Pr/AddActor/Support/Select an Actor.vi (2) | inferred |
| PT2 | `1` | undecided: embedded instance (note above) | MMP/Support/Create Concrete Message for Method.vi (1) | inferred |
| PT3 | `34700b1e-4b1b-4205-ab4b-28631ba2a4c6.vi` | undecided: embedded instance (note above) | MMk/_templates/Concrete Message Template/Do.vi (7) | inferred |
| PT4 | `9ef47adc-f318-494c-9b8b-6df3216d6863.vi` | undecided: embedded instance (note above) | MMk/_templates/Message Template/Do.vi (6) | inferred |
| PT5 | `C/justACS/Actor Framework/…/Actor Store.lvclass` | undecided: absolute path of the saving computer; same tail `Pr/AddActor/Classes/Actor Store/Actor Store.lvclass` is in this closure (inferred same file) | Pr/AddActor/Support/Add Actor.vi (2) | inferred |
| PT6 | `C/justACS/Actor Framework/…/INI Store.lvclass` | undecided: absolute path of the saving computer; same tail `Pr/AddActor/Classes/INI Store/INI Store.lvclass` is in this closure (inferred same file) | Pr/AddActor/Support/Add Actor.vi (32) | inferred |
| PT7 | `C/justACS/Actor Framework/…/Target Store.lvclass` | undecided: absolute path of the saving computer; same tail `Pr/AddActor/Classes/Target Store/Target Store.lvclass` is in this closure (inferred same file) | Pr/AddActor/Support/Add Actor.vi (33) | inferred |

### What the project lists as dependencies, against what files name

`Item[1]/Item[11]` (Dependencies) holds 181 file entries (180 LabVIEW, `systemLogging.dll`) and 1 folder; no in-tree file. Three URLs exceed 128 characters (`Item[7]`, `[8]`, `[10]`: `value` null in the outline; `find-needed-files` resolves them).
Own join: LabVIEW entries of that list against the LabVIEW rows of `find-needed-files` on each of the 14 project LabVIEW items (lists in `closure.json`):

- 67 are both listed and named by a file of the tree.
- 113 are listed, and no file of the tree names them (`needed_by_total` 1 in P agrees). Probably needed by LabVIEW files that are not opened (inferred, unverified).
- 17 are named by files and not listed: API_User Layer Data.ctl, Actor.lvclass, CLSUIP_CreateNewAccessor.vi, Enqueue.vi, Error Ring.xnode, Get Exported File Path.vi, Get LabVIEW Class Information.vi, Get Library Icon.vi, Get VI Icon.vi, LVFileType.ctl, Message Enqueuer.lvclass, Message Priority.ctl, Message.lvclass, Save All This Library.vi, Set VI Icon.vi, Traverse for GObjects.vi, Unzip.vi. Each except `Error Ring.xnode` sits in or below the folder of a listed library, so LabVIEW may list it through its owner (inferred from folders; no output gives the owner of an installation file).
- In tree: all 246 files reached through files are members (`Item/@URL`) of a needed library or class (own join of 29 outlines), so their absence from Dependencies is no disagreement.

Completeness: neither list can be called complete. The project list is what was saved in 2020. The product list stops at: 4 VIs with embedded instance VIs (`Select an Actor.vi`, `Create Concrete Message for Method.vi`, two `Do.vi` templates; kind `embedded-vi`), `Message Scripter.lvclass` (`private-data-paths`), 1 build specification, the unopened LabVIEW files, and path constants (project guide section 4).

## Library

L is the Message Rescripter provider library: 3 classes and 20 VIs in 2 folders, needing 154 further files of the tree (mostly the Message Maker classes and support VIs and AFPP Shared). From outside the tree it needs 62 `vi.lib` and `resource` files (not checked), all through its members, none named by the `.lvlib` itself. No file is reported missing or undecided, but `complete` is false: the private data of `Message Scripter.lvclass` holds paths that are not read.

### Direct entries (23 files, 2 folders)

Locator: `read-xml-outline`, `/Library/<item>/@URL`; prefixes as above.

| # | stored path | resolved | state | item | mark |
|---|---|---|---|---|---|
| L1 | `../Classes/Abstract Message Rescripter/Abstract Message Rescripter.lvclass` | MR/Classes/Abstract Message Rescripter/Abstract Message Rescripter.lvclass | in tree | [1]/[1] | read |
| L2 | `../Classes/Concrete Message Rescripter/Concrete Message Rescripter.lvclass` | MR/Classes/Concrete Message Rescripter/Concrete Message Rescripter.lvclass | in tree | [1]/[2] | read |
| L3 | `../Classes/Coupled Message Rescripter/Coupled Message Rescripter.lvclass` | MR/Classes/Coupled Message Rescripter/Coupled Message Rescripter.lvclass | in tree | [1]/[3] | read |
| L4 | `../Support/Is Send VI.vi` | MR/Support/Is Send VI.vi | in tree | [2]/[10] | read |
| L5 | `../Support/Localized Strings.vi` | MR/Support/Localized Strings.vi | in tree | [2]/[11] | read |
| L6 | `../Support/Reference Method Dialog.vi` | MR/Support/Reference Method Dialog.vi | in tree | [2]/[12] | read |
| L7 | `../Support/Replace Diagram Contents.vi` | MR/Support/Replace Diagram Contents.vi | in tree | [2]/[13] | read |
| L8 | `../Support/Replace Message Template Control.vi` | MR/Support/Replace Message Template Control.vi | in tree | [2]/[14] | read |
| L9 | `../Support/Rescript Warning Dialog.vi` | MR/Support/Rescript Warning Dialog.vi | in tree | [2]/[15] | read |
| L10 | `../Support/Scripter Cleanup.vi` | MR/Support/Scripter Cleanup.vi | in tree | [2]/[16] | read |
| L11 | `../Support/Copy Template Method.vi` | MR/Support/Copy Template Method.vi | in tree | [2]/[1] | read |
| L12 | `../Support/Delete Private Data.vi` | MR/Support/Delete Private Data.vi | in tree | [2]/[2] | read |
| L13 | `../Support/Derive Send Method Path.vi` | MR/Support/Derive Send Method Path.vi | in tree | [2]/[3] | read |
| L14 | `../Support/Derive Target Method Name.vi` | MR/Support/Derive Target Method Name.vi | in tree | [2]/[4] | read |
| L15 | `../Support/Determine Message Type.vi` | MR/Support/Determine Message Type.vi | in tree | [2]/[5] | read |
| L16 | `../Support/Find Target Actor.vi` | MR/Support/Find Target Actor.vi | in tree | [2]/[6] | read |
| L17 | `../Support/Get Item Info.vi` | MR/Support/Get Item Info.vi | in tree | [2]/[7] | read |
| L18 | `../Support/Get Target Method Path.vi` | MR/Support/Get Target Method Path.vi | in tree | [2]/[8] | read |
| L19 | `../Support/Is Message.vi` | MR/Support/Is Message.vi | in tree | [2]/[9] | read |
| L20 | `../Item_Init.vi` | MR/Item_Init.vi | in tree | [3] | read |
| L21 | `../Item_Interface.vi` | MR/Item_Interface.vi | in tree | [4] | read |
| L22 | `../Item_OnCommand.vi` | MR/Item_OnCommand.vi | in tree | [5] | read |
| L23 | `../Item_OnPopupMenu.vi` | MR/Item_OnPopupMenu.vi | in tree | [6] | read |

Direct LabVIEW entries: 0. No file: folders 2. No friends, no `NI.Lib.ContainingLibPath` (no owning library).

### Through other files (distance over 1): 216 rows

in tree 154, LabVIEW 62, missing 0, undecided 0. Whole closure (direct and through files): missing 0, undecided 0, in tree 177, LabVIEW 62.
Mark and locator as in Project.

In tree by folder: MC/Abstract Icon Prototyper 2; MC/Abstract Message Scripter 8; MC/Concrete Message Scripter 6; MC/Concrete Send Builder 4; MC/Concrete Send Renamer 2; MC/Coupled Message Scripter 7; MC/Message Scripter 37; MC/Prototyper 4; MC/Reference Method Prototyper 2; MC/Send Builder 2; MC/Target Method Icon Reader 2; MC/Target Method Prototyper 2; MC/User Defined Prototype 2; MMP/AFPP Shared 10; MMk 1; MMk/_support 48; MR/Classes/Abstract Message Rescripter 5; MR/Classes/Concrete Message Rescripter 5; MR/Classes/Coupled Message Rescripter 5.

LabVIEW by container: <vilib> (loose) 16; <resource> (loose) 8; <resource> lvconfig.llb 6; <vilib> libraries and classes 6; <vilib> traverseref.llb 5; <vilib> libraryn.llb 4; <vilib> miscctls.llb 4; <vilib> error.llb 3; <vilib> _analyzerutils.llb 3; <vilib> lvfile.llb 2; <vilib> picture.llb 2; <vilib> file.llb 1; <resource> libraries and classes 1; <vilib> dlg_ctls.llb 1.

No `missing` and no `undecided` file.

## Moved files

Inbound: `find-declared-references NAME` over 480 files (`.vi .vim .ctl .lvproj .lvlib .lvclass` of 1501; `.mnu`, `.zip`, `.ini` and the rest are not searched), then the stored paths of every hit file. Inside: the stored paths of the moved file, resolved from the old and the new folder.
Mark `read` is for the stored path; that it stops leading to its target is own path arithmetic by project guide section 2. In link paths a leading `/` stands for the empty first part.

### M1: `Get Project Item from ID.vi` to `MMP/Support/`

| # | dir | file | stored path | locator | mark |
|---|---|---|---|---|---|
| M1.1 | to it | Pr/AddActor/Support/Add Actor.vi | `///MessageMakerProvider/AFPP Shared/Get Project Item from ID.vi` | `read-link-entries` LIbd 1964 | read |
| M1.2 | to it | Pr/AddActor/Support/CreateNewWizard_Invoke Core.vi | `///MessageMakerProvider/AFPP Shared/Get Project Item from ID.vi` | `read-link-entries` LIbd 807 | read |
| M1.3 | to it | Pr/AddActorInterface/CreateNewWizard_Invoke.vi | `//MessageMakerProvider/AFPP Shared/Get Project Item from ID.vi` | `read-link-entries` LIbd 690 | read |
| M1.4 | to it | Pr/AddActorInterface/Support/Add Interface Dialog.vi | `///MessageMakerProvider/AFPP Shared/Get Project Item from ID.vi` | `read-link-entries` LIbd 905 | read |
| M1.5 | to it | MMP/AFPP Shared/AFPP Shared.lvlib | `../Get Project Item from ID.vi` | `read-xml-outline` `/Library/Item[4]/@URL` | read |
| M1.6 | inside | moved file | `/AFPP Shared.lvlib` | `read-link-entries` LIvi 10 | read |

### M2: `Abstract Message Rescripter.lvclass` to `MR/Classes/`

| # | dir | file | stored path | locator | mark |
|---|---|---|---|---|---|
| M2.1 | to it | MR/Classes/Abstract Message Rescripter/Add to Project.vi | `/Abstract Message Rescripter.lvclass` | `read-link-entries` LIvi 10, LIfp 10 | read |
| M2.2 | to it | MR/Classes/Abstract Message Rescripter/Cleanup.vi | `/Abstract Message Rescripter.lvclass` | `read-link-entries` LIvi 10, LIfp 10, LIbd 392 | read |
| M2.3 | to it | MR/Classes/Abstract Message Rescripter/Create Class.vi | `/Abstract Message Rescripter.lvclass` | `read-link-entries` LIvi 10, LIfp 10, LIbd 1757, LIbd 2669, LIbd 3040, LIbd 3396 | read |
| M2.4 | to it | MR/Classes/Abstract Message Rescripter/Make.vi | `/Abstract Message Rescripter.lvclass` | `read-link-entries` LIvi 10, LIfp 10, LIbd 2424 | read |
| M2.5 | to it | MR/Classes/Abstract Message Rescripter/Prototype.vi | `/Abstract Message Rescripter.lvclass` | `read-link-entries` LIvi 10, LIfp 10, LIbd 1529 | read |
| M2.6 | to it | MR/Item_OnCommand.vi | `/Classes/Abstract Message Rescripter/Abstract Message Rescripter.lvclass` | `read-link-entries` LIbd 1188, LIbd 3673 | read |
| M2.7 | to it | MR/Message Rescripter.lvlib | `../Classes/Abstract Message Rescripter/Abstract Message Rescripter.lvclass` | `read-xml-outline` `/Library/Item[1]/Item[1]/@URL` | read |
| M2.8 | inside | moved file | `../../../Message Rescripter.lvlib` | `read-xml-outline` `/LVClass/Property[2]` (NI.Lib.ContainingLibPath) | read |
| M2.9 | inside | moved file | `../../../../MessageMakerProvider/_Message Maker/_Maker Classes/Abstract Message Scripter/Abstract Message Scripter.lvclass` | `read-xml-outline` `/LVClass/Item[1]/Item[1]/@URL` | read |
| M2.10 | inside | moved file | `../Add to Project.vi` | `read-xml-outline` `/LVClass/Item[3]/@URL` | read |
| M2.11 | inside | moved file | `../Cleanup.vi` | `read-xml-outline` `/LVClass/Item[4]/@URL` | read |
| M2.12 | inside | moved file | `../Create Class.vi` | `read-xml-outline` `/LVClass/Item[5]/@URL` | read |
| M2.13 | inside | moved file | `../Make.vi` | `read-xml-outline` `/LVClass/Item[6]/@URL` | read |
| M2.14 | inside | moved file | `../Prototype.vi` | `read-xml-outline` `/LVClass/Item[7]/@URL` | read |
| M2.15 | inside | moved file | private data and genealogy payloads | `read-xml-outline` `Property[8]`, `Property[9]` (values over 128 characters, encoded) | not readable |

No other file in the tree has either name (own listing of all 1501 files), so there is no namesake in the tree for LabVIEW to take. A copy elsewhere on a user's disk is not known (inferred, unverified).
M1: `AFPP Shared.lvlib` is both a naming file (M1.5) and the target of the one inside path (M1.6). The namer count 5 agrees with `needed_by_total` in the P closure.
M2: the 7 naming files agree with `needed_by_total` 7. The other inside item, `Abstract Message Rescripter.ctl`, is inside the class file and moves with it. M2.1-7 point at the old place; the 5 member URLs inside the class break too, because the members stay. Concrete and Coupled Message Rescripter are not children of this class (their `Parent` items name the Scripter classes), so no parent link to it was found. `find-needed-files` on each moved file gives the same direct paths (1 and 7).

## Calls and bytes

| part | calls | stdout bytes | wall s |
|---|---|---|---|
| P: closure, outline, undecided | 11 | 550080 | 1.3 |
| P: project list comparison | 47 | 1345671 | 5.0 |
| L | 3 | 188245 | 0.4 |
| M1 | 14 | 199356 | 1.4 |
| M2 | 19 | 420825 | 1.9 |
| all | 94 | 2704177 | 9.9 |

One failed (`--limit 1000`). Wall time is commands only; a rerun of the move script repeats 6 (M1) and 8 (M2) reads. Output put into context: 31283 bytes counted from the selection scripts, about 8000 more from inline prints (estimate), plus the three guides (11881 bytes). Log: artifact `calls.jsonl`.

## Not readable

Statements a programmer would need that could not be made:

1. Which library owns a `<vilib>` or `<resource>` file: the rows and link entries seen give paths only, so it is unknown whether the 17 unlisted files are covered by a listed library.
2. Why 113 listed LabVIEW files are listed, and what the 197 (P) and 62 (L) installation files need in turn: the installation is not opened, and the counts are lower bounds.
3. What the embedded instance VIs of 4 VIs name, and what the private data of `Message Scripter.lvclass` holds as paths (both subjects `complete` false).
4. Whether the encoded private data or genealogy of the moved class holds a path (M2.15).
5. Paths built at run time (path constants), menus (`.mnu`), packages: not searched.
6. Unverified, no LabVIEW ran: whether LabVIEW finds a moved file by search, prompts or breaks the VI; whether a listed dependency is really loaded; whether `systemLogging.dll` is found; whether embedded instance paths load.

Where output or guide misled or cost calls:

- `find-needed-files --limit` allows 200; the reading guide says `--limit` up to 1000 and the project guide gives none. 1 failed call, then 3 pages for P.
- The 4 embedded-instance paths are reported `undecided` (`no leading parent step`), while project guide section 2 says such a path is inside the VI and not missing (the guide names block `VINS`; these are `LIbd`).
- `needed_by_total`, `distance` of repeat namers and `not_followed` are not explained in the guide; `needed_by` shows one namer only, so "which files name X" needs another command.
- `read-xml-outline` is a flat attribute list: item name, type and URL need own grouping, and URLs over 128 characters are null (`find-needed-files` resolves them; the guide does not say to prefer it).
- Project guide section 3 leaves the manifest script, the per-file reading and the path arithmetic to the reader.

## Ranked gaps

| rank | gap | blocks or costs | missing thing |
|---|---|---|---|
| 1 | Installation files are not opened and have no owner names, so the project list cannot be explained or called complete | 130 entries of the P comparison (113 listed only, 17 named only); 197 + 62 targets unchecked | outside source; decoding (owner names) |
| 2 | No command compares the project's Dependencies list with what files name | 180 LabVIEW entries; 47 of 58 P calls and own code | join |
| 3 | No command says which stored paths stop leading when one file moves | 20 rows (M1.1-6, M2.1-14); 2 searches, 14 reads, own path arithmetic | command |
| 4 | Embedded instance VIs and one class's private data paths are not decoded | `complete` false for P and L; 5 files; M2.15 | decoding |
| 5 | Paths left `undecided` that stored facts narrow: inside-VI instances, author-disk paths with a matching tail | 7 of 8 undecided rows (PT1-PT7) | join (classification) |
| 6 | Guide text: page limit of `find-needed-files`, meaning of its row fields | 1 failed call | guide text |
