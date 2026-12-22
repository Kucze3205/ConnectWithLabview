# 0320: reading direction after slices 1-22

This is the author's own trial on two development files. It is **not a quality measurement and not blind**, and **no LabVIEW was run**: every LabVIEW meaning below is unverified. Raw output and join scripts' results are in `.session/artifacts/` (not in git).

## Trial

Corpus root `$LABVIEW_ENVIRONMENT/actor-framework`. Both files declare save version `20008000`.

- **AC** `Core/ActorFramework/Actor/Actor Core.vi`, sha256 `135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c`, 47 signals.
- **DD** `Tooling/support/Add dev dist if present.vi`, sha256 `7ea716a2adc5fd3cf117a51b7adce93411f0cd9fad07e664af454b4980edaf20`, 13 signals.

Commands, each `PYTHONPATH=src python3 -B -m lvagent CMD FILE --expect-sha256 HEX` (calls / stdout bytes; all exit 0):

| Key | CMD and flags | AC | DD |
|---|---|---|---|
| - | `read-rsrc-inventory` (not used below) | 1 / 15,050 | 1 / 9,457 |
| L | `read-link-entries` | 1 / 11,669 | 1 / 5,027 |
| W | `read-heap-wires --heap BDHb` | 1 / 59,883 | 1 / 20,271 |
| T | `read-heap-tree --heap BDHb --limit 1000` | 3 / 1,484,074 | 1 / 396,777 |
| - | `read-heap-refs --heap BDHb --limit 1000` (not used) | 1 / 263,874 | 1 / 61,059 |
| V | `read-heap-values --heap BDHb --types --limit 1000` | 1 / 457,779 | 1 / 175,463 |
| Y | `read-type-list --limit 1000` | 1 / 31,966 | 1 / 15,083 |
| FP | `read-heap-values --heap FPHb --types`; `read-heap-tree --heap FPHb` (page 1) | 2 / 628,936 | 2 / 522,147 |
| | **total for the VI** | **11 / 2,953,231** | **9 / 1,205,284** |
| C | FPHb tree and values of the 6 called VIs, for terminal names | 17 / 5,228,144 | 0 (callee absent) |

No command joins these outputs; the author joined them with scripts. `read` below means: stored in CLI output at the given offset or uid, after that join. `sN` is a signal of W.

### AC

| Statement | Mark |
|---|---|
| Panel terminals `Actor in`, `error in`, `Actor out`, `error out` | read: FP text offsets 979, 1383, 575, 4916; BD `fPTerm` DCO uid = FP DCO uid (T 332, 390, 403, 521) |
| Outer case `select#354`, selector `error in` (s46); frames `diag#592`, `diag#586`; ranges 0 and 1 map to them in that order | read: T 14785-14820 |
| Value 0 = no error runs `diag#592`; `diag#586` passes actor and error through (s40, s41) | frames read; **value meaning not readable** (assumption) |
| In `diag#592`: conditional disable `commentNode#1120`, text ` AF_Debug_Trace==TRUE `, frames `diag#1154` (constant False, s0) and `diag#1163` | read: V 6491, V 2524, T |
| Which of the two frames is compiled | **not readable** |
| `diag#1163`: `prim#1647` output array -> `prim#1659` -> `aIndx#1667` (Index Array) with constant I32 2 (s5, s6, s3) -> one string | read: s3, s5, s6; V 5030; `aIndx` is a pylabview class name |
| What `prim#1647` (1999/305) and `prim#1659` (1900/207) do (`primResID`/`primIndex`) | **not readable**: V 3805, 3712 give integers |
| `Read Self Enqueuer.vi` (`Actor`) -> `Self Enqueuer` -> `Actor Registry.vi` `Actor Enqueuer`; the string -> `Actor Core Name`; output `Found` leaves the disable structure (s2, s7, s8, s1) | read: V 4425, 3283; names from C |
| `Actor Registry.vi` `Action` = 6, U16 in typedef `Actor Framework.lvlib:Registration Mode.ctl` (s4) | read: V 5984 |
| Item name of value 6 | **not readable** (`VCTP` holds the item strings, see gaps) |
| `nMux#643` takes element index 1 of the actor object and feeds loop tunnel 46 (s36, s39) | read: s39; `i` = `01` T 6812 |
| Field name of that element | **not readable** |
| Its class is `Message Priority Queue` (type label is only `Refnum`) | **not readable** (truncated `preview_hex` in Y) |
| `whileLoop#43`: actor object in a shift register (`lSR#54`, `rSR#50`; s36, s34, s29, s38); error leaves through tunnel 845 (s37); `Found` enters by tunnel 2085 and no signal uses it inside (s35) | read: W, T |
| Each iteration: `Priority Dequeue.vi` (`Priority Queue in`) -> `error out` selects `select#265`; `element` and `priority` go into its frames (s30-s33) | read: V 13197; names from C |
| `select#265` error frame `diag#552`: comment "Error from dequeue is a framework-level error and should stop the loop", constant True to the stop terminal `lTst#83`, actor and error pass (s24-s26, s28) | read: V 11719, 12192; frame-to-"error" mapping (assumption) |
| Other frame `diag#565`: `Receive Message.vi` (`Actor in`, `Message in`, `priority`) -> `Actor out`, `error out` -> case `select#1187` (s19-s23) | read: V 10937; names from C |
| `select#1187` value 1 (`diag#1201`): `Handle Error.vi` (`Actor in`, `error in`) -> `error out`, `Actor out`, `stop actor?` (s11-s15); value 0 (`diag#1195`) passes error and actor (s9, s10) | read: V 9649, T 10254-10289 |
| Loop stops when `lTst` is True; the unwired stop output of `diag#1195` is False | **not readable** (assumption) |
| After the loop: error -> `error out` and `Stop.vi` `error in`; actor -> `Stop.vi` `Actor in`; `Stop.vi` `Actor out` -> `Actor out` (s42-s45) | read: V 695; names from C |

Comment also read at V 1784 ("Assign Actor Core name to this actor. ..."). Call names are node label text; that a label equals the called file name is an assumption (L lists four of the six; the two dynamic-dispatch calls have only class entries).

### DD

| Statement | Mark |
|---|---|
| Panel `paths in` (array) and `paths out`, each with element `Path` | read: FP 2453, 555 |
| Constant relative path, components `""`, `""`, `dist` -> `prim#323.t1` (s11) | read: V 3555; that empty components mean "up" is assumption |
| `prim#305` (1425/199, no input) -> `prim#323.t2` (s12); `prim#323` (1419/193) outputs a path P | wiring read; **both functions not readable** |
| P -> `Check if File or Folder Exists.vi`, `prim#626` and tunnel 879 (s6); the VI is in `<vilib>` | read: V 2487, L |
| Its two terminal names (t11, t2) | **not readable**: file not in the environment |
| `prim#626` (1901/208: path, array -> I32) -> `prim#767` (1118/5: I32 -> Boolean) -> `prim#752` (1061/94) with the VI's Boolean -> selector of `select#572` (s5, s10, s8, s9, s7) | wiring and types read; **three functions not readable** |
| Frame 0 (`diag#588`) passes `paths in` to `paths out` (s0, s4); frame 1 (`diag#594`) builds an array (`aBuild#843`) from P and `paths in` (s1-s3) | read: T 1809-1844; value 0 = False (assumption) |

So DD's shape is readable ("in one case, P is added to the paths"), but not the condition under which it happens.

## Blocking gaps

| # | Missing piece (`not readable`) | AC | DD | Bytes or source in the prepared environment |
|---|---|---|---|---|
| G1 | Joined node graph (nodes, frames, tunnels, types, constants per signal) | 47 signals | 13 | yes, all in T, V, W; no command. Tunnels join on the shared DCO uid |
| G2 | Output size: bytes an agent must read | 2.95 MB | 1.21 MB | yes (follows G1) |
| G3 | Primitive function names | 2 | 5 | **no source found**: pylabview has only the tag names (`LVheap.py:316-317`); none elsewhere (assumption) |
| G4 | Called VI terminal names (from the VI alone) | 23 | 2 | callee FPHb connector pane: AC 23/23 after 17 calls; DD 0/2, `vi.lib` absent |
| G5 | Class of `Refnum` wires | 21 signals | 0 | yes: `VCTP` payload (preview starts `Actor Framework.lvlib`) |
| G6 | Enum item name of a constant | 1 | 0 | yes: an ad-hoc zlib scan (not product output) found `Register Actor` ... `Set Actor Core Name` in `VCTP` |
| G7 | Meaning of case value 0/1 (frame membership itself is raw bytes in T) | 3 structures | 1 | ranges yes; meaning no (assumption: 0 = False / No Error) |
| G8 | Active conditional-disable frame; loop stop polarity; unwired tunnel default | 3 | 0 | (assumption) flags and project symbols exist; no meaning source |
| G9 | Unbundled field name | 1 | 0 | (assumption) class private data inside `Actor.lvclass` |

Not blocking here: constant types (5 of 5 constants read: Boolean x2, I32, enum U16, path); structure nesting (in T); sub-VI names (label text); execution order beyond wire dependencies (not examined).

Connector rule found: the FP heap's `ConpaneConnection` elements (class 500) give the slot in attribute -6, **omitted when it is previous + 1** (first is 0). The slot equalled the caller's `term_index` types and wiring, and matched `OF__conNum` 30 of 30 times in the 6 callees (`callee-slots.txt`). One corpus family, byte rule, not LabVIEW's meaning.

## Ranked next slices

Line numbers are in `src/lvagent/` at this task's base commit. A slice chain is measure, spec, review, implement, review.

**1. Joined node graph, `read-diagram-graph FILE` (first choice).** Scope: one row per `BDHb` node with its structure/frame chain, label text and terminals (slot, DCO uid, type label, constant reading, peer terminals); frame ranges and `nMux` `i` as raw integers, no primitive or callee names. Closes G1, G2; exposes the data of G7. Reuses `heapread.walk` (`heapread.py:101`), `heapwires.collect` (`heapwires.py:105`), `heapvalues.collect` and `attach_types` (`heapvalues.py:136`, `:479`). Offline check: every W terminal appears once with the same node and `term_index`; constants equal V; AC and DD reproduce the tables above; corpus run over the 415 slice 22 files (self-consistency only, no independent oracle). Risk: medium: spec size and cost bound; if it does not fit 25 KB, move frame ranges to a follow-up. Sessions: 5.

**2. Connector pane, `read-connector-pane FILE`.** Scope: slot, control label and type for one VI's front panel; the caller joins callee slot to `term_index`. Closes G4 (23 of 25 terminals here). Reuses `heapread.walk` (`heapread.py:101`), `heapvalues.collect` (`heapvalues.py:136`). Offline check: slot equals `OF__conNum` wherever stored; corpus callers' terminal types equal the callee slot types. Risk: low to medium: the slot rule rests on 6 files; `vi.lib` callees stay unnamed. Sessions: 4.

**3. Type names: `Refnum` class names and enum items.** Scope: decode the name list of class-refnum descriptors and the item list of enum descriptors in `read-type-list`, and add the item name to enum constant readings. Closes G5, G6. Reuses `typelist.parse_vctp` (`typelist.py:117`), `heapvalues._typedef` (`heapvalues.py:292`). Offline check: pylabview `VCTP` parse as second implementation. Risk: medium: several refnum subtypes. Sessions: 5.

**4. Array `0x40` constants (37 rows).** Scope: decode count and elements for element types already read. Closes no item in this trial. Reuses `heapvalues._walk`, `_cluster_row` (`heapvalues.py:428`, `:452`). Offline check: pylabview comparison on the corpus. Risk: medium (dimensions, nesting). Sessions: 4.

**5. Variant `0x53` constants (6 rows).** Scope: decode the variant's inner type and value. Closes no item; few rows, nested format. Reuses `heapvalues.py:452`. Offline check as 4. Risk: medium-high. Sessions: 4.

**First choice: 1, the joined node graph.** It is what turns 2.95 MB and a private script into one paged answer, and slices 2 and 3 add names to its rows. **Refnum constants (slice 23) need not be implemented before it:** neither VI has an unread constant and the graph does not depend on it (if slice 23 lands later, the graph should pick its readings up through `heapvalues`, assumption).

G3 (primitive names) is now the largest gap in meaning and no reader slice can close it. It needs a source from outside, for example the owner naming the primitives behind stored `primResID` values; the Policymaker decides whether to ask.

## Writing

Proposal only; `benchmark/writing/method.json` and its pins are unchanged.

**Family:** `.vi` modification that changes the value of one existing block-diagram constant, with no topology change. `docs/research/poc/retry/delivery.md` did this offline: 98 bytes differ, all in the `BDHb` payload or `BDPW` hash, and a re-read shows one changed entry; loading and behaviour in LabVIEW are unverified there.

**Task needed first:** `method.json` has none for this alone. `WB1-source-rebuild` changes a constant 1 to 2 but also requires a packed-library rebuild; `WM1-diagram-not` adds a node and wires (wire table not decoded). Propose a new task: in a matched `Increment.vi`, change the I32 constant 1 to 2, keep the save version, no rebuild. Before asking the owner to adopt it, get the owner's load-and-run result for the delivered asset.
