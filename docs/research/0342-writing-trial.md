# 0342: Writing trial (development trial, not a benchmark result)

## Method

A development trial, **not a benchmark result and not evidence of product quality**. One session (researcher #1641, model `claude-sonnet-5-6`), checkout `030465d473d0baf33e1dc23fa224351cf612703d`, no LabVIEW.

- Guides (sha256). Read whole: `editing-guide.md` `4bd1d94b5c68eac3be46fef4d21d6373f6589c86e51246ab8282f3ceaab68135`, `reading-guide.md` `9538bd26b91d816e93857044de2854e7b2eb3f6222cd4cc26233f8efc476011e`. Hashed, not opened: `impact-guide.md` `51ef50d9568ac96830936db554fd2f150984a930499ebaa96326e39b1803fa54`, `project-guide.md` `386d424846c5fd04103ea271ad8faa63c330cfd44c9cd2ea08394d021557eb8f`.
- No other document, `src/`, `tests/`, journal or history was opened, and `--help` was not used. The session's startup text showed five recent commit subjects. Product output names two `benchmark/writing/` drafts; they were not opened.
- Copies in a fresh `/tmp` directory (request 1: the whole corpus tree, 1501 files). At the end the corpus originals and `add-separate.vi` had their starting sha256, and the request 1 copy differed only in the project. No `__pycache__`.
- Own scripts only copy, hash, run and log product commands, and select from or diff their stdout.
- Artifacts: `request{1,2,3}-output.*`, `request{1,2,3}-changes.json`, `calls.jsonl`, `subtract-operands.json`.

## Request 1

**Edited, on a copy.** `actor-framework/Tooling/CI CD.lvproj`, original sha256 `8fdfee30…c233a`, output `d5bc7206…3cb5` (5812 to 5896 bytes).

- Target: `read-xml-outline` showed one `G-CLI` Item under `My Computer`, with `ApplyVIPC.vi` as its first child and no `BuildVIPackage` name in the project.
- Calls: hash; `read-xml-outline`; `add-project-item --folder "My Computer/G-CLI" --item-path "deployment/BuildVIPackage.vi" --after ApplyVIPC.vi --dry-run`; the same without `--dry-run`; `read-xml-outline` again.
- Product's change: one insertion of 84 bytes at offset 1120, `<Item Name="BuildVIPackage.vi" Type="VI" URL="../deployment/BuildVIPackage.vi"/>`; `self_check` all true; `LVVersion` `20008000` preserved. The second outline shows it as `G-CLI` child 2 of 9.
- `accepted_task` came back as `WP3-project-item-add`, so this request coincides with an accepted task of the product: it is a weaker trial of a cold edit than it looks.
- Not verified: that LabVIEW loads the project or resolves the VI (`native` all `unexecuted`); callers, library membership and build specifications (the product says it checks none of them after the edit).

## Request 2

**Edited, on a copy; the operand order is an inference.** `add-separate.vi`, original `ae30143d…d15e`, output `bf4443e0…7c6e` (4128 bytes both).

- Target: `read-diagram-graph` showed one `Add` (uid 285): slot 0 to `result`, slot 1 from `y`, slot 2 from `x`.
- Calls: hash; graph; `replace-vi-primitive --uid 285 --expect-function add --new-function subtract --dry-run`; the same without it; graph again; then the operand search below.
- Product's change: 5 spans (`request2-changes.json`): `OF__primIndex` 103 to 104 (`67` to `68`) in 4 entries and `OF__primResID` 1050 to 1051 (`041a` to `041b`); `change_list` names the `OF__primIndex` entries at uid 292, 295, 298 among its rows. The second graph shows `Subtract` with unchanged wiring. `accepted_task` is `WM4-vi-primitive-replace`: again an accepted task of the product.
- **Gap:** neither guide nor any output says which slot `Subtract` subtracts from. A scan of the 405 corpus VIs through the graph command found 4 `Subtract` nodes, none with a constant operand. In `actor-framework/.../Ping msg/Send Ping.vi` (node 860) slot 1 traces to the top-level `High Resolution Relative Seconds.vi` call (uid 248, also feeding the send) and slot 2 to the reply taken from a queue inside the following case (uid 514). Elapsed time is later minus earlier, so slot 2 is the first operand, and the edit gives `x - y`. This rests on one VI and on its author having meant elapsed time.
- Compare commands: 22 of 24 blocks equal; `BDHb` (5 entries: `OF__primIndex` and `OF__primResID`) and `BDPW` differ; `FPHb` 0 differences.
- Not verified: operand order in LabVIEW; loading, running, the result value; the save version LabVIEW reports.

## Request 3

**Edited, on a copy.** `Core/Testing/Tests/Stop Autostop Nested Actors_Stops Nested Actors.vi`, original `2d7a82bb…7e35`, output `19973741…8e14` (17779 to 17783 bytes).

- Target: the graph showed one `Assert.vi` call (uid 173). `read-diagram-node --uid 173` traced `Label` to the string constant `Actors stopped`, `X` to the iteration count terminal of loop 983 (through a non-indexing tunnel) and `Y` to an I32 constant of value 2 (dco 1546) at top level. The graph shows that constant feeding only this input, through the flat sequence's tunnel.
- Calls: hash; graph; `read-diagram-node` (first with a wrong flag); `set-vi-constant --uid 1546 --expect-value 2 --new-value -1234567 --dry-run`; the same without it; graph again; `read-rsrc-compare`, `compare-heap-tree` for `BDHb` and `FPHb`.
- Product's change: 4 bytes `00000002` to `ffed2979` in the decoded block diagram (`request3-changes.json`, `change_list`: `OF__ConstValue` uid 1546, `BDHb`, `BDPW`). Compare: 22 of 24 blocks equal, `BDHb` (one entry, that constant) and `BDPW` differ, `FPHb` 0 differences. In the second graph the only changed node value is that constant.
- `accepted_task` is `none`: only the tool's self-check covers this edit.
- Not verified: that LabVIEW loads or runs the VI, that the assertion then fails, the save version LabVIEW reports. No guide says why `BDPW` is rewritten.

## Calls and bytes

| Part | Logged calls | Failed | stdout bytes | Bytes into context |
|---|---|---|---|---|
| Request 1 | 5 | 0 | 57,684 | 5,230 |
| Request 2, edit and compare | 8 | 0 | 82,006 | 6,000 |
| Request 2, operand search | 405 | 0 | 37,584,858 | about 9,300 |
| Request 3 | 10 | 1 | 368,386 | 12,418 |
| Guides | - | - | - | 10,221 (editing 4,077; reading 6,144) |

Context bytes are what the selections printed, counted before `cut`/`head`, so an upper bound; they leave out my own command text. One further hash call ran before the log existed and is not in `calls.jsonl`.

## Wrong steps and refusals

- The product refused no edit. All three files passed, although the editing guide warns that most real VIs are refused.
- Failed, call 418: `read-diagram-node ... --heap BDHb`, `usage`. Led by the reading guide: the neighbouring graph commands take `--heap BDHb`, and the line "`read-diagram-node --uid U` (`--limit` up to 64)" does not say this one takes none.
- Costly, mostly needless: 405 graph calls to find 4 `Subtract` nodes, one of them informative. Led by the editing guide's "Add to Subtract (no other pair)", which says nothing of operand order.
- Logger's first run crashed (its artifact folder was missing): the unlogged hash call above.
- The session's shell refused three commands before they ran (braces or nested quotes), among them the guides' hash one-liner held in a variable; the same code went into a script file. Not a product refusal.

## Not possible

- Establishing from guides or product output which input `Subtract` subtracts from.
- Showing that any output loads or runs in LabVIEW, or that request 3's assertion now fails.
- A cold test of requests 1 and 2: both came back as accepted tasks of the product (`WP3-project-item-add`, `WM4-vi-primitive-replace`). Only request 3 was outside them.

## Ranked gaps

1. **Operand roles of a function's terminals** (missing decoding and output). Graph rows give slot numbers, not which input is the first operand. Cost 405 calls and still ends in an inference; a session that trusts control names can report a reversed subtraction as right.
2. **From a wanted constant to what it feeds** (missing guide text). The editing guide picks constants by type and `peers`/`label`; across a structure border that needs `read-diagram-node`, which only the reading guide names. Request 3 depended on it.
3. **Compact selection of graph output** (missing output). 157 KB for an 18-node diagram; request 1 needed a self-written selection script; `show.py` of the reading guide covers the graph, and the constant search is by hand.
4. **Checking "nothing else changed"** (missing guide text). `changes[]` is offsets and hex; the editing guide does not point to `read-rsrc-compare` or `compare-heap-tree`, nor explain the `BDPW` change they show.
5. **`read-diagram-node` flags** (missing guide text). One failed call.

