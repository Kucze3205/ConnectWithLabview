# 0336 Blind trial: project and library dependencies, and what a moved file breaks

Development trial, **not a benchmark result and not evidence of product quality**. No file was moved; LabVIEW was not run. Root R = `$LABVIEW_ENVIRONMENT/actor-framework/`.

- P `Tooling/CI CD.lvproj` sha256 `8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a`
- L `Core/AFDebug/AF Debug.lvlib` sha256 `012d7216facfa8f4a8f25644961c70e25c23fc608fb9a1015a26a8c4e4b6486f`

## Method

Documents: the two guides, once each. All LabVIEW facts come from product stdout; own scripts only listed, hashed, ran and joined.

`--help` was needed (a finding: neither guide covers a project, library or class file):

- top level: which command reads project, library and class files, and whether any follows dependencies (none).
- `read-xml-outline`, `read-xml-values`: flags, paging, values over 128 characters.
- `find-declared-references`: whether it answers "who names this file" (no).

Commands: `read-xml-outline`, `read-link-entries` (`.vi`, `.vim`, `.ctl`), `read-class-private-data` (class and typedef names, all also reached by a path), `read-xml-values` (8 long values). Closure: follow every item `URL`, class `NI.Lib.ContainingLibPath`, link path and private-data name until nothing new appears. Friends are not followed. Moves: the same parse over all 480 `.lvproj .lvlib .lvclass .vi .vim .ctl` files under R.

How a stored relative path is resolved:

| file | rule | taken from |
|---|---|---|
| VI, typedef | link `components`: first `""` is the file's folder, each further `""` its parent | reading guide section 1 |
| project, library, class | `URL` or `ContainingLibPath` joined to the **file** path: the first `..` steps from the file to its folder | no guide or help text. Inferred from the file listing: of 533 such paths under R (LabVIEW places excluded), 530 hit a file this way, 0 with the folder as base (3 are a `.dll` name in other projects) |
| any | first part `<vilib>`, `<userlib>`, `<resource>`: state `LabVIEW` | the stored value |
| VI | `X.lvclass/X.ctl`: the private data control inside the class file, so the class is the dependency | inferred from the class's item of type `Class Private Data` |
| VI | absolute path (`C`, `justACS`, …): `undecided`, the file it was saved against is on another machine | the stored value |

Link paths are written below as their components joined with `/`, so `/X` is one `""` (same folder) and `//X` two.

Same names kept apart by path: P: `VIP_Post-Install Custom Action.vi` (`Tooling/` and `Tooling/deployment/`; P lists the latter). L: `Protected Actor Handle.lvclass` (`Core/AFDebug/…` and `Core/ActorFramework/Inspection API/…`); 17 base names occur twice or more in L's closure (e.g. `Create.vi`, `Do.vi`, `Generate Trace.vi`).

## Project

P is the CI/CD tooling project: 13 VIs (apply a package list, INI token, add-on JSON, package display information, source preparation and restore, test runs, package install and uninstall actions) and one packed-library build specification. All 13 VIs are in the tree and call nothing else in it. From outside they need 52 files in LabVIEW places, including add-on folders under `<userlib>` (OpenG file and zip) and `<vilib>` (JKI, Caraya, G CLI, SLL Toolkit, JSONtext); their separate installation is inferred from the names. Nothing is missing; one link of `Modify_VIPB_Display_Information.vi` names a GUID-named VI that cannot be placed.

Direct entries. All rows: state `in tree`, mark `inferred (XML rule)`, command `read-xml-outline` on P, field `@URL`, locator under `/Project/` (`I` = `Item`); the file name completes both folders. Resolved paths are under R.

| # | name (all type VI) | stored folder | resolved folder | locator |
|---|---|---|---|---|
| P1 | ApplyVIPC.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[1]/I[1] |
| P2 | Create_LV_INI_Token.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[1]/I[2] |
| P3 | CreateLVAddonJSONfile.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[1]/I[3] |
| P4 | Destroy_LV_INI_Token.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[1]/I[4] |
| P5 | Modify_VIPB_Display_Information.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[1]/I[5] |
| P6 | PrepareIESource.vi | ../ | Tooling/ | I[1]/I[1]/I[6] |
| P7 | RestoreSetupLVSource.vi | ../ | Tooling/ | I[1]/I[1]/I[7] |
| P8 | Run all tests CLI.vi | ../ | Tooling/ | I[1]/I[1]/I[8] |
| P9 | NIP Post uninstall.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[2]/I[1] |
| P10 | VIP_Pre-Uninstall Custom Action.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[3]/I[1] |
| P11 | VIP_Pre-Install Custom Action.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[3]/I[2] |
| P12 | VIP_Post-Install Custom Action.vi | ../deployment/ | Tooling/deployment/ | I[1]/I[3]/I[3] |
| P13 | Run all tests.vi | ../ | Tooling/ | I[1]/I[4] |

Entries that are no file (mark `read`):

- PE1-PE6 target `My Computer` `I[1]`; virtual folders `G-CLI` `I[1]/I[1]`, `NI Package install actions` `I[1]/I[2]`, `VI Package install actions` `I[1]/I[3]`; `Dependencies` `I[1]/I[5]` (no children); `Build Specifications` `I[1]/I[6]`.
- PE7 build specification `VIPM Install support` (Packed Library) `I[1]/I[6]/I[1]`: outputs `../builds/VIPM Install support/…` (`relativeToCommon`, not inputs). Its sources are `Source[0].itemID` `{35081879-4FB0-4AEF-A64A-5BD8095F0C7D}` (Container) and `Source[1].itemID` `/` (Library): no listed item carries either, so **what it builds is `not readable`**.

Through other files (`read-link-entries`; full list with one locator each in `closure.json`). No further file `in tree`: the 13 VIs name nothing under R. `missing`: none.

| # | LabVIEW folder or container | files | needed by (e.g.) |
|---|---|---|---|
| P14 | `<userlib>/_OpenG.lib/file/file.llb` | 10 | P6 |
| P15 | `<userlib>/_OpenG.lib/lvzip/fileutil.llb` | 1 | P12 |
| P16 | `<userlib>/_OpenG.lib/lvzip/fileutil.llb/subVIs` | 1 | P12 |
| P17 | `<userlib>/_OpenG.lib/lvzip/lvzip.llb` | 3 | P6 |
| P18 | `<userlib>/_OpenG.lib/lvzip/lvzip.llb/subVI` | 2 | P6 |
| P19 | `<vilib>/JDP Science/JSONtext/LVClass Serializer` | 1 | P5 |
| P20 | `<vilib>/JKI/VIPM API` | 7 | P1 |
| P21 | `<vilib>/JKI/VIPM API/command-line/support` | 2 | P5 |
| P22 | `<vilib>/SLL Toolkit/SLL File IO` | 2 | P6 |
| P23 | `<vilib>/Utility/config.llb` | 6 | P2 |
| P24 | `<vilib>/Utility/error.llb` | 1 | P6 |
| P25 | `<vilib>/Utility/file.llb` | 1 | P9 |
| P26 | `<vilib>/Utility/sysdir.llb` | 2 | P3 |
| P27 | `<vilib>/Wiresmith Technology/G CLI/CLI Class` | 3 | P1 |
| P28 | `<vilib>/addons/_JKI Toolkits/Caraya` | 1 | P8 |
| P29 | `<vilib>/addons/_JKI Toolkits/Caraya/classes/Test Report` | 1 | P8 |
| P30 | `<vilib>/addons/_JKI Toolkits/Caraya/classes/Test Result` | 2 | P8 |
| P31 | `<vilib>/addons/_JKI Toolkits/Caraya/classes/Test Suite` | 2 | P8 |
| P32 | `<vilib>/addons/_JKI Toolkits/Caraya/run-tests` | 2 | P8 |
| P33 | `<vilib>/zip` | 2 | P9 |

State `LabVIEW`, mark `read` (the stored path starts with that place).

- P34 **undecided**: `4199a0e4-84aa-42fd-b3f5-f9ce2ee7846d.vi` (VI), needed by `Tooling/deployment/Modify_VIPB_Display_Information.vi`, `LIbd[5]@1018 IUVI`, stored as a relative path with no leading parent step; no file of that name under R. Mark `not readable`.

**The project's own list:** its `Dependencies` node `I[1]/I[5]` has no child element (`read-xml-outline`), so it lists nothing. The files name 52 LabVIEW files and 1 undecided one: **the two do not agree**.

## Library

L is the debugging library of the Actor Framework: 3 VIs and 3 classes (`DETT Format`, `Protected Actor Handle`, `Register Actor Msg`), friend `Actor.lvclass:Launch Actor.vi`. It needs most of the framework: one member names `Actor Framework.lvlib`, which pulls in 114 files outside `Core/AFDebug/`. Outside the tree it needs 8 `<vilib>` and `<resource>` files, including NI system logging. No file is missing; 4 distinct stored paths are an absolute `C:\justACS\…` path on a developer machine (3 have the same tail in the tree, 1 only the same name).

Direct entries. All rows: state `in tree`, mark `inferred (XML rule)`, command `read-xml-outline` on L, field `@URL`, locator under `/Library/` (`I` = `Item`); the file name completes both folders. Resolved paths are under `Core/AFDebug/`.

| # | name (all type VI) | stored folder | resolved folder | locator |
|---|---|---|---|---|
| L1 | DETT Format.lvclass | ../DETT Format/ | DETT Format/ | I[2] |
| L2 | Generate Custom Trace.vi | ../ | ./ | I[3] |
| L3 | Get Actor Handles.vi | ../ | ./ | I[4] |
| L4 | Get Registry Update Event.vi | ../ | ./ | I[5] |
| L5 | Protected Actor Handle.lvclass | ../Protected Actor Handle/ | Protected Actor Handle/ | I[6] |
| L6 | Register Actor Msg.lvclass | ../Register Actor Msg/ | Register Actor Msg/ | I[7] |

Entries that are no dependency: L7 friends list `I[1]` (folder of friends); L8 friend `Actor Framework.lvlib:Actor.lvclass:Launch Actor.vi`, `I[1]/I[1]/@URL` `../../ActorFramework/Actor/Launch Actor.vi`, `in tree` (mark `inferred (XML rule)`). That VI is also a dependency, as a member of `Actor.lvclass`. L has no other property that holds a path.

Through other files: 124 `in tree` (102 vi, 14 lvclass, 7 ctl, 1 lvlib); 10 under `Core/AFDebug/`, 114 outside (one row per folder, every file named; "needed by" is one needer of the first file, each file has its own in `closure.json`). Mark `read` (stored path from product output, resolved by the rules in Method).

| # | file under AFDebug/ | needed by (under Core/) | locator |
|---|---|---|---|
| L9 | DETT Format/Generate Trace.vi | AFDebug/DETT Format/DETT Format.lvclass | /LVClass/Item[3]/ |
| L10 | Protected Actor Handle/Create.vi | AFDebug/Get Actor Handles.vi | LIvi[3] |
| L11 | Protected Actor Handle/Emergency Stop.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[3]/ |
| L12 | Protected Actor Handle/Open Block Diagram.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[4]/ |
| L13 | Protected Actor Handle/Open Front Panel.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[5]/ |
| L14 | Protected Actor Handle/Ping.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[6]/ |
| L15 | Protected Actor Handle/Read Details.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[7]/ |
| L16 | Protected Actor Handle/Stop.vi | AFDebug/Protected Actor Handle/Protected Actor Handle.lvclass | /LVClass/Item[8]/ |
| L17 | Register Actor Msg/Do.vi | AFDebug/Register Actor Msg/Register Actor Msg.lvclass | /LVClass/Item[4]/ |
| L18 | Register Actor Msg/Send Register Actor.vi | AFDebug/Register Actor Msg/Register Actor Msg.lvclass | /LVClass/Item[3]/ |

Folders are under `Core/` (`AF` = `ActorFramework`); a name without extension is a `.vi`.

| # | folder | n | files | needed by |
|---|---|---|---|---|
| L19 | AF | 1 | Actor Framework.lvlib | Generate Custom Trace |
| L20 | AF/Actor | 27 | Actor Core, Actor.lvclass, Actor, Count Actors, Handle Error, Handle Last Ack Core, Handle Last Ack, Init Actor Queues FOR TESTING ONLY, Init Check, Init Queues, Launch Actor Core, Launch Actor, Launch Nested Actor Friend Wrapper, Launch Nested Actor, Launch Root Actor, Pre Launch Init, Read Autostop Nested Actor Count, Read Caller Enqueuer, Read Self Enqueuer, Receive Message, Record Nested Actor, Send Launch Nested Actor Msg, Stop Autostop Nested Actors, Stop Core, Stop, Substitute Actor, Uninit | Actor.lvclass |
| L21 | AF/Inspection API | 2 | Get Actor Handles, Get Registry Update Event | Get Actor Handles |
| L22 | AF/Inspection API/AF Trace Format | 3 | AF Trace Format.lvclass, Generate Trace, Initialize | DETT Format.lvclass |
| L23 | AF/Inspection API/Ping msg | 4 | Do, Drop Message Core, Ping Msg.lvclass, Send Ping | Ping Msg.lvclass |
| L24 | AF/Inspection API/Protected Actor Handle | 8 | Create, Emergency Stop, Open Block Diagram, Open Front Panel, Ping, Protected Actor Handle.lvclass, Read Details, Stop | Get Actor Handles |
| L25 | AF/LastAck | 6 | Do, Last Ack.lvclass, Read Actor, Read Caller-To-Actor Enqueuer, Read Error Report, Send Last Ack | Last Ack.lvclass |
| L26 | AF/Launch Nested Actor Msg | 3 | Do, Initialize, Launch Nested Actor Msg.lvclass | Launch Nested Actor Msg.lvclass |
| L27 | AF/Message | 4 | Do, Drop Message Core, Drop Message, Message.lvclass | Message.lvclass |
| L28 | AF/Message Dequeuer | 5 | Dequeue Priority.ctl, Dequeue, Equals Not A Refnum, Init from Existing Queue, Message Dequeuer.lvclass | Message Dequeuer.lvclass |
| L29 | AF/Message Enqueuer | 6 | Enqueue Critical, Enqueue, Equals Not A Refnum, Init from Existing Queue, Message Enqueuer.lvclass, Message Priority.ctl | Message Enqueuer.lvclass |
| L30 | AF/Message Priority Queue | 8 | DVR Contents.ctl, Dequeue Timed Out, Flush, Message Priority Queue.lvclass, Obtain Priority Queue, Priority Dequeue, Priority Enqueue, Release Priority Queue | Message Priority Queue.lvclass |
| L31 | AF/Message Queue | 5 | Message Queue.lvclass, Obtain Message Queue, Read Dequeuer, Read Enqueuer, Release Message Queue | Actor Framework.lvlib |
| L32 | AF/Specialty Messages/Report Error Msg | 3 | Do, Report Error Msg.lvclass, Send Error Report | Report Error Msg.lvclass |
| L33 | AF/Specialty Messages/Self-Addressed Msg | 4 | Address Message, Do, Self-Addressed Msg.lvclass, Send Self-Addressed Message | Self-Addressed Msg.lvclass |
| L34 | AF/Stop Msg | 5 | Do, Send Emergency Stop, Send Normal Stop, Send Normal or Emergency Stop, Stop Msg.lvclass | Stop Msg.lvclass |
| L35 | AF/Time-Delayed Send Message | 3 | Time-Delay Override Options.ctl, Time-Delayed Send Message Core, Time-Delayed Send Message | Actor Framework.lvlib |
| L36 | AF/tracing | 1 | Generate Custom Trace | Generate Custom Trace |
| L37 | AF/tracing/Support | 8 | Actor Registry, Generate Trace, Get Clone Name, Localized Strings, Registration Mode.ctl, TDM Registration Mode.ctl, TDM Registry, This Actor.ctl | Generate Custom Trace |
| L38 | AF/tracing/Trace Generation | 8 | Generate Trace for Dropped Message, Generate Trace for Message, Generate Trace for New Actor, Generate Trace for New Time Delayed Message, Generate Trace for Received Message, Generate Trace for Skipped Time-Delayed Message, Generate Trace for Stopped Actor, Generate Trace for Stopped Time-Delayed Message | Actor Framework.lvlib |

The framework comes in as `Generate Custom Trace.vi` names `Actor Framework.lvlib` (`LIbd[1]@233 IUVI`, `//ActorFramework/Actor Framework.lvlib`); 47 needed files name it. Its members are then all named. 30 further LabVIEW files under `Core/ActorFramework/` are not reached, among them older copies of some classes.

State `LabVIEW`, mark `read`:

| # | stored path | needed by | locator |
|---|---|---|---|
| L39 | <resource>/dialog/lvconfig.llb/LV Config Read String.vi | Generate Trace | LIvi[6] |
| L40 | <resource>/dialog/lvconfig.llb/LV Config Read.vi | Generate Trace | LIvi[2] |
| L41 | <vilib>/Utility/High Resolution Relative Seconds.vi | Send Ping | LIbd[2] |
| L42 | <vilib>/Utility/LVClass/Get LV Class Default Value.vi | Generate Trace | LIvi[3] |
| L43 | <vilib>/Utility/LVClass/Get LV Class Name.vi | Send Register Actor | LIvi[7] |
| L44 | <vilib>/Utility/SystemLogging/NI_SystemLogging.lvlib | Generate Trace | LIbd[0] |
| L45 | <vilib>/Utility/SystemLogging/Write to System Log.vi | Generate Trace | LIbd[0] |
| L46 | <vilib>/Utility/error.llb/Error Cluster From Error Code.vi | Init Actor Queues FOR TESTING ONLY | LIbd[1] |

State `undecided`, mark `inferred (name)`; `…` is `C:\justACS\Actor Framework`:

| # | stored path | candidate | needed by | locator |
|---|---|---|---|---|
| L47 | …/Core/AFDebug/Register Actor Msg/Register Actor Msg.lvclass | same tail in tree | Send Register Actor | LIbd[4] |
| L48 | …/Core/ActorFramework/Message/Message.lvclass | same tail in tree | Send Register Actor | LIvi[3] |
| L49 | …/Core/ActorFramework/Specialty Messages/Report Error Msg/Report Error Msg.lvclass | same tail in tree | Send Error Report | LIbd[3] |
| L50 | …/Core/ActorFramework/tracing/Ping msg/Ping Msg.lvclass | no same tail; same name at `Core/ActorFramework/Inspection API/Ping msg/` | Send Ping | LIbd[4] |

`missing`: none. The `<vilib>` rows include a library, `NI_SystemLogging.lvlib`.

## Moved files

"Breaks": the stored path, resolved by Method's rules at the new place, no longer leads to the file. What LabVIEW then does is unverified. Full rows: `moves.json`.

| # | move | file | stored path | locator | mark |
|---|---|---|---|---|---|
| M1-1 | M1 | Tooling/CI CD.lvproj | ../deployment/VIP_Post-Install Custom Action.vi | xml-outline `I[1]/I[3]/I[3]/@URL` | inferred (XML rule) |

- M1-2: inside the moved VI, all 17 non-empty link paths start at a LabVIEW place: **none breaks** (`read`).
- M1-3: candidate `Tooling/VIP_Post-Install Custom Action.vi` has the same name; LabVIEW might take it for P (`inferred (same name)`, unverified). No stored path in the parsed tree leads to it.

M2, stored paths that lead to the class and no longer will (16 rows, 9 files; `read-link-entries` unless noted; member VIs are in `AFDebug/Protected Actor Handle/`). `C` stands for `Protected Actor Handle.lvclass`; `C/….ctl` is the private data control inside the class file.

| # | file (under Core/) | stored path | locator | mark |
|---|---|---|---|---|
| M2-1 | AFDebug/AF Debug.lvlib | ../Protected Actor Handle/C | xml-outline `I[6]/@URL` | inferred (XML rule) |
| M2-2 | AFDebug/Get Actor Handles.vi | /Protected Actor Handle/C | LIvi[1] LIfp[0,1] LIbd[1] | read |
| M2-3 | member Create | /C | LIvi[0] LIfp[0,1] LIbd[0,1] | read |
| M2-4 | member Emergency Stop | /C | LIvi[0] LIfp[0,1] | read |
| M2-5 | member Open Block Diagram | /C | LIvi[0,1] LIfp[0,1] | read |
| M2-6 | member Open Front Panel | /C | LIvi[0,1] LIfp[0,1] | read |
| M2-7 | member Ping | /C | LIvi[0] LIfp[0,1] | read |
| M2-8 | member Read Details | /C | LIvi[0] LIfp[0,1] | read |
| M2-9 | member Stop | /C | LIvi[0] LIfp[0,1] | read |
| M2-10 | member Create | /C/….ctl | LIvi[1] | read |
| M2-11 | member Emergency Stop | /C/….ctl | LIvi[1] | read |
| M2-12 | member Open Block Diagram | /C/….ctl | LIvi[2] | read |
| M2-13 | member Open Front Panel | /C/….ctl | LIvi[2] | read |
| M2-14 | member Ping | /C/….ctl | LIvi[1] | read |
| M2-15 | member Read Details | /C/….ctl | LIvi[1] | read |
| M2-16 | member Stop | /C/….ctl | LIvi[1] | read |

Paths inside the moved class (`read-xml-outline`, locators under `/LVClass/`; all `inferred (XML rule)`, all `missing` after the move). Last column: folders holding a file of the same name, which LabVIEW might take (`inferred`, unverified); the unmoved member in `Protected Actor Handle/` is the intended one.

| # | locator | stored path | then leads to | same name in |
|---|---|---|---|---|
| M2-17 | Prop[3]/text() | ../../AF Debug.lvlib | AF Debug.lvlib | none |
| M2-18 | I[2]/@URL | ../Create.vi | AFDebug/Create.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-19 | I[3]/@URL | ../Emergency Stop.vi | AFDebug/Emergency Stop.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-20 | I[4]/@URL | ../Open Block Diagram.vi | AFDebug/Open Block Diagram.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-21 | I[5]/@URL | ../Open Front Panel.vi | AFDebug/Open Front Panel.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-22 | I[6]/@URL | ../Ping.vi | AFDebug/Ping.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-23 | I[7]/@URL | ../Read Details.vi | AFDebug/Read Details.vi | ActorFramework/Inspection API/Protected Actor Handle |
| M2-24 | I[8]/@URL | ../Stop.vi | AFDebug/Stop.vi | ActorFramework/Actor; ActorFramework/Inspection API/Protected Actor Handle |

- M2-25: candidate `Core/ActorFramework/Inspection API/Protected Actor Handle/Protected Actor Handle.lvclass` has the moved file's name (`inferred`, unverified). Its owner is `Actor Framework.lvlib`, the moved class's is `AF Debug.lvlib`. The AFDebug member VIs name **both** classes; their paths to the Inspection API one are unaffected.

- M2-26: paths inside the encoded private data and genealogy of the moved class: `not readable`.

**Row counts** (section: state/mark count; P and L LabVIEW groups counted per file)

| section | counts | total |
|---|---|---|
| P | in tree/inferred 13 | 13 |
| P entries without file | n/a/read 6, n/a/not readable 1 | 7 |
| P through | LabVIEW/read 52, undecided/not readable 1 | 53 |
| L | in tree/inferred 6 | 6 |
| L entries without dependency | n/a/read 1, in tree/inferred 1 | 2 |
| L through | in tree/read 124, LabVIEW/read 8, undecided/inferred 4 | 136 |
| M1 broken | missing/inferred 1 | 1 |
| M1 inside | LabVIEW/read 1 | 1 |
| M1 candidate | in tree/inferred 1 | 1 |
| M2 broken inbound | missing/inferred 1, missing/read 15 | 16 |
| M2 broken inside | missing/inferred 8 | 8 |
| M2 candidate | in tree/inferred 1 | 1 |
| M2 inside | undecided/not readable 1 | 1 |

## Calls and bytes

| part | calls | stdout bytes | command wall s | non-zero exit |
|---|---|---|---|---|
| help | 3 | 7,614 | 0.2 | 0 |
| P closure | 14 | 168,902 | 1.1 | 0 |
| L closure (beyond P) | 157 | 1,567,637 | 12.4 | 0 |
| moves (rest of tree) | 366 | 3,241,158 | 29.0 | 0 |
| total | 540 | 4,985,311 | 42.7 | 0 |

Wall time is summed over product processes; every read needs the file's sha256 first. Product output put into my context: about 50 KB of selections and help text (my estimate, not measured). The moves row holds 343 parse calls, 22 class-property checks and 1 `--help`. Artifacts: `calls.jsonl` (raw log), `closure.json`, `moves.json`.

## Not readable

Statements a programmer needs and I could not make:

- The parent class of any of the classes: genealogy and parent-link payloads are not decoded (`read-xml-outline` limits).
- Paths stored inside a class's encoded private data (only type names are read), so the M2 effect on them.
- What `VIPM Install support` builds (item IDs match nothing).
- Whether `.vipb`, `.vipc`, `.mnu`, `.lvlps`, `.viancfg`, `.lvlibp`, `.zip` or scripts name a moved file: no product command reads them.
- Files opened at run time by a path string or VI Server: not stored links, not searched.
- Whether the link list is complete (`read-link-entries` says it is not known to be). 36 entries in the two closures (`H2CC`, `V2CC`) hold no path, so name nothing I can read.
- P's GUID-named VI.
- LabVIEW behaviour, all **unverified**: which same-named file it loads, what it relinks, whether add-ons are present.

Where output or guides misled or cost calls:

- Guides: nothing for project, library or class files; no base rule for XML URLs; a base that looks natural (the file's folder) is wrong.
- The guide's relative-path rule does not cover absolute paths, paths into a `.lvclass`, or a relative path with no `""` (GUID row). Taken literally, the in-class paths read as 11 `missing` files; my first run reported them so.
- Top-level help calls the tool byte-exact **edits** of XML artifacts, hiding that it reads.
- `named_types` puts typedef file names in `typedef`, enum items in `names`; easy to misjoin.
- No reverse lookup: the two moves cost 343 further calls and 2.8 MB to answer with 1 row (M1) and 24 rows (M2).

## Ranked gaps

Rows the gap blocks or makes `inferred`; rows overlap.

| rank | gap | missing thing | rows blocked | which |
|---|---|---|---|---|
| 1 | Following stored paths to a closure: one file per call, two commands by file kind, hashes and paging; resolving, de-duplicating and grouping are the reader's | join | 189 files: P 52 LabVIEW and 1 undecided; L 124 in tree, 8 LabVIEW, 4 undecided | P14 onwards, L9 onwards |
| 2 | How an XML `URL` resolves, and which command reads project and library files, are in no guide | guide text | 30 | P1-P13, L1-L6, L8, M1-1, M2-1, M2-17 to M2-24 |
| 3 | No "what names this file" over a tree for any file (only for typedefs) | command | 17 | M1-1, M2-1 to M2-16 |
| 4 | Encoded class payloads (parent, private-data paths) not decoded | decoding | 1 row, and every class's parent | M2-26 |
| 5 | Package, menu and build-support files (`.vipb`, `.mnu`, `.lvlibp`, …) are not read | command | completeness of M1 and M2 (unknown rows) | M1, M2 |
| 6 | Stored forms without a stated meaning: absolute, no-`""` relative, inside-class, build-spec item IDs | guide text | 13 | P's GUID row, 4 L undecided rows, PE7, 7 M2 paths into the class file |
