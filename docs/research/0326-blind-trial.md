# Blind trial 0326: two unseen VIs, product commands only

A development trial. It is **not a benchmark result and not evidence of product quality**. No LabVIEW was run, and no LabVIEW behaviour is claimed.

## Method

- VI 1: `actor-framework/Core/ActorFramework/Report Error Msg/Send Error Report.vi`, sha256 `ff132a7fadc885c92af5e78352521e42f3b772b4001439d95ff6e11ac9c5c340`
- VI 2: `actor-framework/Providers/MessageRescripter/Support/Derive Target Method Name.vi`, sha256 `eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f`
- Every fact comes from `PYTHONPATH=src python3 -B -m lvagent CMD FILE --expect-sha256 HEX`. Scripts in `.session/m/` only ran a command, logged it, and selected or joined its JSON (including the nesting of `read-heap-tree` rows by their own `depth` and `uid`).
- Guide: `docs/product/cli.md` only (invocation and output, slices 9, 11, 13, 24, 25, 26). No other research file, test, benchmark, journal or history was read.
- Seen from elsewhere: nothing about either VI. The session start showed recent commit subjects, none naming them. I have general training knowledge of LabVIEW and of NI's Actor Framework; no `read` row rests on it.
- One disclosure: `read-type-list` prints `preview_hex` for refnum descriptors, and I could see by eye that it holds ASCII text. No statement or summary uses it, and no hex body was decoded.
- The hash of the callee `Enqueue.vi` came from the product's `original-hash` refusal, not from hashing the file.
- Locators: `[n]` is the call number (see `## Calls and bytes`). `uN.sK` is node uid N, terminal slot K, in `read-diagram-graph`; `sig` is a signal; `pane K` a connector pane slot; `text i` a `read-heap-values` row index; `tree uN` the nesting in `read-heap-tree`.
- Marks: `read` (in the output), `inferred` (basis given), `not readable`. `G1`-`G6` point to `## Ranked gaps`.

## VI 1

`Send Error Report.vi` sends an error report as a message. It puts the cluster from `Error From Sender` into a `Report Error Msg` object (inferred: the node is a Bundle By Name) and passes that object to `Enqueue.vi` with the given Message Enqueuer and priority. `error in` goes to `Enqueue.vi`, and its error output is the VI's `error out`. The diagram has no structure and no other subVI call.

| # | Statement | Evidence | Mark |
|---|---|---|---|
| A1 | Panel: `error out` (indicator, pane 0), `error in (no error)` (8), `Message Priority (Normal)` (9), `Error From Sender` (10), `Message Enqueuer` (11) | [03] pane | read |
| A2 | Priority is typedef enum `Message Priority.ctl` (Low, Normal, High); Message Enqueuer is class `Actor Framework.lvlib:Message Enqueuer.lvclass` | [03] named_types 6, 8 | read |
| A3 | 9 nodes, all on diagram u126; no structure or frame | [01] summary, `chain` empty | read |
| A4 | One subVI node, `Enqueue.vi`, linked to `Message Enqueuer/Enqueue.vi` | [01] u792; [05] LIbd entry 1 | read |
| A5 | A class constant of `Report Error Msg.lvclass`, labelled `Report Error Msg in` | [01] u127.s2; [07] i279; [20] tree u189 under u127 | read (G3) |
| A6 | Constant → u331.s1; `Error From Sender` → u331.s2; u331.s0 → u792.s10 | [01] sig6, sig5, sig1 | read |
| A7 | u331 is Bundle By Name | class `SL__nMux`, two sinks and one source | inferred (G4) |
| A8 | Which private data element receives `Error From Sender` | u331.s2, type Cluster /11 | not readable (G4) |
| A9 | `Enqueue.vi` inputs: `Message` ← the bundled object; `Message Enqueuer in`, `Message Priority (Normal)`, `error in (no error)` ← the three controls | [17] callee pane 10, 11, 9, 8 joined to u792 | read |
| A10 | Its `Message Enqueuer out` (pane 3) is unwired | [01] u792.s3; [17] | read |
| A11 | `error out` ← `Enqueue.vi` `error out` (pane 0); no other source | [01] sig0; [17] | read |
| A12 | `Report Error Msg` inherits from `Message` | linker paths name both classes, [05] LIvi entry 3; [17] pane 10 is class `Message` | inferred |
| A13 | Diagram comment starts "NOTE: Modifying this VI will change its behavior for all users of LabVIEW on this computer. To prevent this issue, select File>>Save As..." | [01] u831, 256 bytes | read |
| A14 | The last 48 of the comment's 304 bytes | [07] i23: `raw`, reason `length` | not readable |
| A15 | `Enqueue.vi` itself calls `Priority Enqueue.vi` (and two more VIs), which is why the caller's linker lists it without a node here | [18] callee graph u133; [05] LIvi entry 7 | read |

## VI 2

`Derive Target Method Name.vi` takes a `Library` reference and returns `Likely Target Method`, apparently the method that the library's `do.vi` calls and that the library's name mentions. It searches the library's items for `do.vi`, then searches that VI's block diagram for SubVI nodes. From each SubVI name it removes `.vi`, takes the part after `lvclass:`, and looks for it in the library's file name without `.lvclass`; the loop appears to stop at the first hit. If a search fails, an Error Ring error with code 20 appears to be selected and merged into `error out`. Property names, primitive functions and loop modes are not readable, so much of this is inference.

| # | Statement | Evidence | Mark |
|---|---|---|---|
| B1 | Panel: `Library` (refnum control, pane 11), `error in (no error)` (8), `Likely Target Method` (String indicator, 2), `error out` (0) | [04] pane | read |
| B2 | 36 nodes: For Loops u86 and u863, case u2177 inside u86, XNodes u743 and u1082, property nodes u43, u136, u1432, subVIs u765 and u900, merge errors u484, 14 primitives, 4 panel terminals, 7 frame terminal nodes | [02] | read |
| B3 | The reference class of `Library` | type Refnum /7, no name | not readable (G6) |
| B4 | u43 (property node) takes `Library` and `error in`; outputs Array /59 (s4), Path /67 (s5) and error | [02] u43, sig58, sig39 | read |
| B5 | The two properties are the library's items and its file path | types, and use in B6, B10 | inferred (G5) |
| B6 | Path → u1066.s0; u1066.s2 (String) → u1098.s0; u1066.s1 unwired | [02] sig40, sig51 | read |
| B7 | u1066 (primResID 1420) is Strip Path, giving the file name | terminal types | inferred (G1) |
| B8 | u1098 (1535) takes that name and the constant `\.lvclass$` (labelled `regular expression`); s3 → into loop u863 → u1130.s0 | [02] sig50, sig49, sig5; [15] tree u1338 | read |
| B9 | 1535 is Match Pattern and s3 is "before substring": the name without the extension | 7-terminal shape, the pattern | inferred (G1) |
| B10 | Loop u86: the Array /59 enters a tunnel; inside, it feeds u136.s0 (Refnum /21); N unwired; error in a shift register | [02] u86, u131, sig57, sig32 | read |
| B11 | That tunnel auto-indexes (its inner terminal still reports Array /59) | element-type refnum on the other end | inferred (G2) |
| B12 | u136 (property node) outputs a Refnum /60 (s4) and a String /64 (s5) | [02] u136 | read |
| B13 | They are the item's VI reference and name | types and use | inferred (G5) |
| B14 | String → u195 (1189) → u260 (1102), whose other input is `do.vi` (labelled `element`); the Boolean goes to the case selector, the loop's conditional terminal and an output tunnel | [02] sig30, sig28, sig29, sig27; [08] i2763 | read |
| B15 | u195 lowers the case and u260 is Equal? | shapes, lower-case constant | inferred (G1) |
| B16 | Loop u86 stops at the first match | `SL__lTst` terminal, no stop/continue mode given | inferred (G2) |
| B17 | Case u2177 has two frames (u4693, u4699) and a stored selector text ` False ` | [02] u2177 | read |
| B18 | Frame position 0: the reference goes to u2046 (8011), the reference output tunnel is unwired, error passes through | [02] sig20, sig19 | read |
| B19 | Frame position 1: reference and error pass through | [02] sig22, sig21 | read |
| B20 | Position 0 is False (not `do.vi`), position 1 is True | B18/B19 logic | inferred (G2) |
| B21 | u2046 is Close Reference, closing items that do not match | shape, 8011 | inferred (G1) |
| B22 | Loop u86 outputs the reference to `Traverse` s11 and the Boolean to u165.s1 | [02] sig38, sig46 | read |
| B23 | Both outputs are last-iteration values, not arrays | outer types are scalar | inferred (G2) |
| B24 | u184 (8011) takes the whole Array /59 and the loop's final error; its error output → `Traverse` `error in` | [02] sig57, sig56, sig53 | read |
| B25 | u184 closes the array of item references | same primResID as B21 | inferred (G1) |
| B26 | `Traverse for GObjects.vi` (`<vilib>`): s7 ← enum `BD` of `TRef TravTarget.ctl`, labelled `Traverse Target`; s10 ← `SubVI`, labelled `Class Name` | [06]; [02] u7; [08] named_types, i3090, i3246; [15] tree | read (G3) |
| B27 | Its s11 is the VI reference in, s2 the found objects, s3 a VI reference out; the callee is outside the corpus | types and wiring | inferred (G6) |
| B28 | Loop u863: `Traverse` s2 (Array /47) enters a tunnel to u1669.s3; N unwired; error in a shift register | [02] u863, u1260, sig36, sig18 | read |
| B29 | That tunnel auto-indexes | element refnum inside | inferred (G2) |
| B30 | u1669 (8016) takes the element, a control-refnum constant labelled `SubVI` and the error; its reference → u1432 | [02] u1260.s5, sig13, sig16; [08] i1639 | read (G3) |
| B31 | u1669 is To More Specific Class | shape, class constant | inferred (G1) |
| B32 | u1432 (property node) outputs a String /48 to u2179 | [02] sig9 | read |
| B33 | The property is the SubVI's (qualified) name | the patterns applied to it | inferred (G5) |
| B34 | u2179 (1535) applies `\.vi` and passes s3 to u2211 (1535), which applies `lvclass:` (labelled `regular expression`) and passes s5 to u1130.s1 and to a loop output tunnel | [02] sig10, sig12, sig11, sig8 | read |
| B35 | So the text is the name without `.vi`, after `lvclass:` | Match Pattern output order | inferred (G1) |
| B36 | u1130 (1535) searches the class name (B8) with that text; only s6 is used → u1250 (1114) → Boolean → conditional terminal and output tunnel | [02] sig5, sig8, sig7, sig6 | read |
| B37 | The Boolean is true when the text was found | s6 as "offset past match" compared with 0 | inferred (G1) |
| B38 | Loop u863 stops at the first such SubVI | `SL__lTst`, mode not given | inferred (G2) |
| B39 | `Likely Target Method` ← loop u863 output tunnel ← u2211.s5; no other source | [02] sig48 | read |
| B40 | It is the last iteration's value | scalar outer type | inferred (G2) |
| B41 | u165 (1061) combines the Booleans of loop u863 and loop u86 and drives u2550.s2 | [02] sig47, sig46, sig45 | read |
| B42 | u2550 (1516) has s1 ← XNode u743, s3 ← XNode u1082, s0 → merge errors | [02] sig35, sig34, sig42 | read |
| B43 | Under which result of the two searches the code 20 error is chosen (needs u165's function and Select's terminal order) | u165, u2550 | not readable (G1) |
| B44 | u743 holds `Error Cluster From Error Code.vi` with `show call chain?` = TRUE (s5), `error code` = 20 (s9), `is warning?` = FALSE (s4) | [02] u759, u765; [15] tree u873, u883, u896 under those constants | read (G3) |
| B45 | u743 is an Error Ring | linker lists `Error Ring.xnode` [06] | inferred (G4) |
| B46 | The error's message text | u743; `error message` input is not fed | not readable (G4) |
| B47 | u1082 outputs a constant no-error cluster (FALSE, 0, empty), labelled `error out` | [02] u1169.s1; [15] tree u1286 | read (G3) |
| B48 | `error out` ← u484 merge errors: s1 ← u1486, s2 ← u2550 | [02] sig43, sig44, sig42 | read |
| B49 | u1486 (8011) takes `Traverse` s3 and loop u863's final error | [02] sig33, sig52 | read |
| B50 | u1486 is Close Reference | shape, 8011 | inferred (G1) |
| B51 | Error chain: `error in` → u43 → loop u86 → u184 → `Traverse` → loop u863 → u1486 → merge | [02] sig39, 41, 56, 53, 37, 52, 44 | read |

## Calls and bytes

| Subject | Calls | Stdout bytes | Printed into context (about) |
|---|---|---|---|
| VI 1 itself | 6 | 363,531 | 9 KB |
| VI 1 callee (`Enqueue.vi`) | 4 | 60,965 | 2 KB |
| VI 2 itself | 10 | 2,800,340 | 26 KB |
| VI 2 callees | 0 | 0 | 0 |
| Total | 20 | 3,224,836 | 37 KB |

The context figures are re-measured output of the selection scripts, with small one-off prints estimated; `cli.md` reading is not included. Study 0320 (`Actor Core.vi`) used 11 calls and 2,953,231 bytes for the VI, 17 calls and 5,228,144 bytes for callees. The VIs differ, so the comparison is only indicative.

Log (call, command, exit, stdout bytes; all `vi` unless marked). Raw log: artifact `calls.jsonl`.

| Call | VI 1 | Call | VI 2 |
|---|---|---|---|
| 01 | diagram-graph 0, 25,959 | 02 | diagram-graph 0, 117,179 |
| 03 | connector-pane 0, 6,633 | 04 | connector-pane 0, 5,754 |
| 05 | link-entries 0, 14,043 | 06 | link-entries 0, 7,356 |
| 07 | heap-values text 0, 9,645 | 08 | heap-values text 0, 28,841 |
| 11 | heap-values all 0, 74,394 | 10 | heap-values all 0, 704,532 |
| 20 | heap-tree 0, 232,857 | 12 | heap-tree 0, 499,581 |
| 09 | callee connector-pane **2**, 1,578 | 13 | heap-tree 0, 508,829 |
| 16 | callee connector-pane **2**, 1,578 | 14 | heap-tree 0, 511,698 |
| 17 | callee connector-pane 0, 7,729 | 15 | heap-tree 0, 379,328 |
| 18 | callee diagram-graph 0, 50,080 | 19 | type-list 0, 37,242 |

## Not readable

What a programmer needs and could not get:

- **Primitive functions** (integers only): u1066 = 1420, u1098/u1130/u2179/u2211 = 1535, u195 = 1189, u260 = 1102, u1669 = 8016, u184/u1486/u2046 = 8011, u1250 = 1114, u165 = 1061, u2550 = 1516. Their terminal order is unknown too (B9, B35, B43). This blocks the VI's error condition.
- **Property nodes** u43 (s4, s5), u136 (s4, s5), u1432 (s4): neither class nor property. The tree shows an undecoded `OF__nodeName` on each.
- **Structure modes:** which case frame is True (u2177); stop or continue on true (u86, u863); auto-index, last value or conditional on each loop tunnel.
- **Node contents:** the bundled element (VI 1 u331.s2); the XNodes' names and error text (u743, u1082).
- **Refnum classes** (types /7, /20, /21, /45, /46, /57, /60) and the terminal names of the `<vilib>` callee `Traverse for GObjects.vi` (outside the corpus).
- **Comment tail** of VI 1 (u831): 48 bytes past the 256-byte graph cap; `read-heap-values` returns `null` over 128 bytes.

Where the output misled or cost needless calls or bytes:

- **Constant labels are missing from the graph.** They name the Error Ring inputs and the class specifier. Finding their owner took four tree pages (1,899,436 bytes) on VI 2 and one on VI 1. This was the largest cost.
- **A loop tunnel's inner terminal reports the array type** (u131.s2 Array /59, u1260.s2 Array /47), although the signal's other end is one refnum. It suggests no auto-indexing.
- **`primResID` is absent from graph rows.** It needed all heap values (704,532 bytes for VI 2), mostly bounds and type ids. The same read on VI 1 (74,394 bytes) gave nothing used.
- **The linker lists differ from the diagram:** VI 1 lists `Priority Enqueue.vi` with no node (explained only by reading the callee, A15), and VI 2 has one `Error Ring.xnode` entry for two XNodes.
- **XNode rows have no name**, so u743 and u1082 look alike until their frames are read.
- **A callee hash needs a wrong-hash call** (1,578 bytes). I made it twice for `Enqueue.vi` (09, 16); the second was my script's waste.

## Ranked gaps

Counted as rows of the two tables that are `inferred`, `not readable` or (G3) needed an extra join, by their tag. A12 and A14 fall outside these six.

| Rank | Gap | Rows blocked | Kind |
|---|---|---|---|
| G1 | Primitive function and terminal order | 10 (B7, B9, B15, B21, B25, B31, B35, B37, B43, B50) | outside source (`primResID` → name; request already with the owner) |
| G2 | Structure modes: case frame value, conditional terminal, tunnel mode | 7 (B11, B16, B20, B23, B29, B38, B40) | decoding |
| G3 | Constant labels not in the graph | 5 (A5, B26, B30, B44, B47); read, but only through the tree | join |
| G4 | Node contents: Bundle By Name element, XNode identity and text | 4 (A7, A8, B45, B46) | decoding |
| G5 | Property node class and item names | 3 (B5, B13, B33) | decoding |
| G6 | Reference classes and callee terminal names outside the corpus | 2 (B3, B27) | decoding (classes); outside source (`<vilib>` terminals) |

By count G5 is low, but it hides what VI 2 reads from the library, so it weighs more for understanding than its rank shows.
