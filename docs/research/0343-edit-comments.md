# 0343: editing the text of a free diagram comment

Task #1653, family 3 of `0342-writing-direction.md`. No LabVIEW was run. Marks: **[M]** measured, **[R]** read (file:line), **[I]** inferred. Every statement about LabVIEW behaviour is unverified.

Corpus: `@environment/actor-framework`, 415 files with a `BDHb`, 5,635 `SL__label` entries. Scripts in `.session/artifacts/`, run from the repository root:

- `0343-dump.py` (run first): label dump.
- `0343-checks.py`: placement, length forms, flags, coverage.
- `0343-record.py`: text record values and runs.
- `0343-bounds.py`, then `0343-width.py` and `0343-pitch.py`: bounds.
- `0343-edit.py`: in-memory edit and re-read.
- `0343-pick.py`: targets.

## Question

When a free comment's text changes, which bytes besides the text must change?

COMMENT: rule settled

"Settled" covers the bytes a tool writes, for a comment with at most one font run. Whether LabVIEW accepts them and how it draws the kept bounds is unverified (`## Owner steps`).

## Rule

**What a free comment is [M].** An `SL__label` whose parent entry is the `OF__zPlaneList` of an `SL__diag`, with no `OF__partID` child and with an `OF__attachment` child.

| `SL__label` placement | `OF__partID` | count |
|---|---|---|
| diagram `OF__zPlaneList`, with attachment: **free comment** | none | 410 |
| diagram `OF__zPlaneList`, no attachment: subdiagram label (**[I]** by the id) | 8024 | 30 |
| direct child of a node (node or terminal name) | 16 | 2,728 |
| `OF__partsList` of an object: name label | 16 | 1,640 |
| `OF__partsList`: other parts | 11 / 84 | 761 / 66 |

Id 16 is `NAME_LABEL` and a caption is 82 **[R]** pylabview `LVparts.py:38,104`; no `BDHb` label has 82. A case selector is another class (`SL__selLabel`, 364 entries), so the class test excludes it **[M]**. Free-comment uids are unique within their heap **[M]**.

**Text record [M]** (`OF__textRec`, class `SL__textHair`, 410 comments):

| field | depends on text | values seen | tool |
|---|---|---|---|
| `OF__text`: raw bytes, no own count or terminator | is the text | 3..714 bytes, all ASCII, LF in 124; no CR, NUL or other control byte | replace |
| `OF__fr` (attribute -5 = run count) of `SL__fontRun`: `fontid`, `fontofst`, `fontcolor` | yes with 2+ runs: `fontofst` is a text position **[I]** | no `OF__fr` 225; 1 run 102; 2 runs 8; 3 runs 4; 4 runs 1; 6 runs 70 | keep 0 or 1; refuse 2+ |
| `OF__flags` | not a function of the text: 4 of 62 repeated texts differ | 0x600, 0x200, 0x400, absent | keep |
| `OF__mode` | no link seen **[I]** | 0x814404 (403), 0x14404, 0x800404 | keep |
| `OF__bgColor`, `OF__ImageResID` | no **[I]** | | keep |

A single run has no `fontofst` (it starts at 0). In all 185 run-bearing comments the last offset is inside the text. **Hyperlinks:** the 2 comments containing `http` each have 2 runs, the second starting exactly at the URL (offsets 283, 284), so both are **refused**. No separate link field was seen.

**Bounds: no rule predicts them.** `OF__bounds` (child of the label, outside the text record) is read as int16 top, left, bottom, right **[I]**.

- `OF__objFlags` 0x170002 (180 comments), **[I]** size-to-text: height is 4 + 13 × lines in 143, 4 + 14 × lines in 23, neither in 14 (lines = LF count + 1) **[M]**. Width is 4.6..6.3 px per character of the longest line; a fitted per-character width table still misses by up to 2.5 px on 101 single-style 13 px comments **[M]**.
- 0x110002 (227), **[I]** user-sized with wrapping: no height equals 4 + 13 × lines; 0.5..6.3 px per character **[M]**.
- Identical texts have different sizes in 7 of 61 repeats **[M]**.
- LabVIEW-saved files hold 3 boxes too small for their text at 4.6 px per character (**[I]**, an estimate).

So a tool **keeps the bounds** and says so in its result. Unverified, what a reader could see: in a user-sized box longer text is clipped or runs past it and shorter text leaves space; a size-to-text box may be recomputed on load or redraw, or stay stale and clip.

**What an edit changes** (keep everything else byte for byte):

1. The `OF__text` entry. Keep the header word's low 13 bits and the attributes. The top 3 bits are the length for 1..4 bytes, else 6 followed by the length: one byte up to 253, `FF` + uint16 from 254. **[M]** over all `BDHb` bodies (none is exactly 254); **[R]** `heapread.py:44-54,154-157`, pylabview `LVmisc.py:444`.
2. The heap's first 4 bytes (heap length - 4). Containers are delimited by open and close entries; no other heap count or offset depends on the length (**[I]**, both readers accept the edit).
3. The `BDHb` block: uncompressed size, zlib stream, block length and padding; later block offsets and header sizes **[R]** `viedit.py:271-295`.
4. `BDPW` `hash_2` = md5(stored `hash_1` + md5(heap[4:])). Keep the password hash and `hash_1` **[R]** 0342 family 1. `viedit.build` alone recomputes `hash_1` for zero salt, so it needs that change.

Line ends are LF. Non-ASCII: none in the corpus and the encoding is unknown, so refuse.

**In-memory test [M]** (`0343-edit.py`): in each case the repository walker and pylabview read the new text and differ from the original in exactly one entry; only the `BDHb` and `BDPW` payloads change; editing back gives the original heap.

| case | file, `OF__text` heap offset | text bytes | heap entries |
|---|---|---|---|
| longer (3-byte length) | `Retrieve Root Actor.vi`, 143 | 36 → 296 | 579 |
| shorter (inline size) | `Get Parent Actor Starting Folder Path.vi`, 2444 | 88 → 2 | 1,236 |
| two-line | `AddActor/CreateNewWizard_GetWeight.vi`, 142 | 86 → 47 | 196 |

## Coverage

The 426 of 0342 are the `.vi` diagram labels passing family 1's file conditions: 400 free comments + 26 subdiagram labels **[M]**.

- **319 covered**, in 160 VIs: free comments with at most one run (172 size-to-text, 147 others). Only 6 of them without family 1's change.
- 81 refused: 2 or more font runs.
- 26 left out: subdiagram labels are not free comments, and no edit of one was tested.

## Conditions

Stop and change nothing when:

| testable condition | reason |
|---|---|
| a family 1 file condition fails: container layout, single blocks, empty password, separate code and no `VICD`, heaps walk to their end, stored `hash_2` reproduces | the file cannot be rewritten safely |
| the uid does not match exactly one free comment by the rule above | it may be a label, caption or subdiagram label |
| stored text differs from the expected old text | stale request |
| new text equals the old, or is empty | no-op; no empty free comment in the corpus |
| run count (`OF__fr` attribute -5) is 2 or more | offsets would point into other text |
| old or new text contains `://` | link styling is untested |
| old or new text has a byte other than LF or 0x20..0x7E | encoding and line ends unknown |
| new text is over 4,096 bytes | tool cap **[I]**; LabVIEW's limit unknown |

## Targets

Each VI has one free comment, at most one run, size-to-text, and passes the file conditions. All are `LIBN` members with a salt, so they need family 1. No other `docs/research/` file names them (searched by base name). Paths are under `actor-framework/Providers/AddActor/`.

1. `Support/Get Parent Actor Starting Folder Path.vi`, sha256 `06a86bd1411cf650a06a957182224754caeb1c97eb5e23a22e806ef8b314286f`, uid 1512. Old: `This should be adequate for clearing out the token if the indicated class doesn't exist.` Request: "Replace the block diagram comment with: Clears the token if the class does not exist."
2. `Classes/Target Store/Retrieve Root Actor.vi`, sha256 `29d505e456bcfc1c0c25fc0da21d61648390663cddae644babee26d27bc1a56c`, uid 233. Old: `Retrieve root actor from target tag.` Request: "Make the diagram comment say: Retrieve the root actor from the given target tag."
3. `CreateNewWizard_GetWeight.vi`, sha256 `c762789d1874c91dc1d0b17f25f56b02d6a7215be19669d2f036caa3d5bd81a7`, uid 75. Old: `sets the location of the newly added  menu option "Actor"\nunder the "New" pop-up menu.` (`\n` = LF; two spaces after "added"). Request: "In the diagram comment, call the menu option "Actor Class" instead of "Actor"; change nothing else."

## Owner steps

One check of the implemented tool; no new pair.

1. Copy the Actor Framework folder twice (control, test).
2. In the test copy, give target 2 a text of about 200 characters and edit target 3 as requested.
3. In LabVIEW 2026 open both VIs from the project in each copy. Record load errors, the Run arrow, the comment text and whether the box fits or clips it.
4. Click into the comment and out; record whether the box resizes. Close without saving.

## Open

- Whether LabVIEW accepts stale bounds and whether it recomputes them (unverified).
- 2+ runs: an edit that leaves the text up to the last `fontofst` unchanged might keep the runs; not proposed.
- Meanings of `OF__flags` and the `OF__objFlags` bits; non-ASCII encoding; subdiagram labels.
