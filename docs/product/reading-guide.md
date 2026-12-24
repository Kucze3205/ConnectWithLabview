# Describe one VI

Run from the repo root. No LabVIEW is run: only stored bytes are read. Redirect output to a file; print filtered parts. Sizes are for one 23 KB VI.

Typedef use, copies: `docs/product/impact-guide.md`. Projects, moves: `docs/product/project-guide.md`.

## 0. Hash

```sh
python3 -B -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" FILE
```

Every command is `PYTHONPATH=src python3 -B -m lvagent CMD FILE --expect-sha256 HEX ...`. Continue with `--offset N` until `next_offset` is null (`--limit` up to 1000).

## 1. Call order

| # | Question | CMD and flags | Bytes |
|---|---|---|---|
| 1 | Save version | `read-rsrc-inventory` | 16,311 |
| 1a | VI description, diagram comments | `read-diagram-graph --heap BDHb --texts` | 2,450 |
| 2 | Inputs and outputs | `read-connector-pane` | 5,787 |
| 3 | Nodes, wires, constants, structures | `read-diagram-graph --heap BDHb` | 187,341 |
| 4 | Linked files | `read-link-entries` | 7,356 |
| 5 | Which primitive (number only) | `read-heap-values --heap BDHb --tag OF__primResID` | 23,398 |
| if `const.value` is null | Constant bytes | `read-heap-values --heap BDHb --tag OF__ConstValue --types` | 32,643 |
| if a type matters | One type descriptor | `read-type-list --offset FLAT_INDEX --limit 1` | 7,248 |

1a: `diagram_graph.vi_description` and `comments.entries[]` hold the `text`. If `text_truncated`, add `--text-offset 4096`, then 8192.
2: `connector_pane.slots.rows`: `slot, label, type, direction`.
4: `link_entries.entries.rows[].paths[].components`. Block `LIbd`, ident `IUVI`: the `iUse` calls (not `dynIUse`); `LIvi` rows need not be calls. Relative path: the first leading `""` is the VI's folder, each further one its parent. For a callee in the repo, match `slot` in its `read-connector-pane` to the node's `slot`.
5: in `heap_values.values.rows` the last `enclosing[].uid` is the node uid; `value.int` is the number.

## 2. Read the graph (call 3)

```python
# show.py graph.json
import json, sys
g = json.load(open(sys.argv[1]))['diagram_graph']
for n in g['nodes']['nodes']:
    print(n['uid'], (n['class_name'] or '?')[4:], n['chain'] or 'top', n['label'] or '', n['selector_text'] or '', n['frames'] or '',
          *[n[k] for k in ('node_name', 'method_name', 'xnode_name', 'xnode_text') if n[k]])
    if v := n['case_values']:
        print('  cases', v['ranges'], [x['text_hex'] or x['text'] for x in v['strings']], 'default', n['default_frame'])
    for t in n['terminals']:
        if t['signal'] is None and t['type'] == 'Void': continue
        print(' ', t['slot'], t['dco'], (t['dco_class'] or '?')[4:], t['type'], t['flat_index'], json.dumps(t['label'] or t['label_hex'] or ''),
              t['role'], t['peers'], f"pair={t['pair']}" if t['pair'] else '',
              *[json.dumps(t[k]) if t[k] else '' for k in ('tunnel', 'const')],
              *[i['name'] for i in t['item_names'] or ()])
print('next', g['nodes']['next_offset'], *[json.dumps(g['types'][k]['rows']) for k in ('named_types', 'refnum_classes')])
```

- `peers`: `[node uid, slot]`, the wiring; `[]`: unwired. `source`/`sink`: stored order.
- `chain` is `structure uid.frame position`; `frames` lists a structure's diagrams. `selector_text`: shown frame only.
- `iUse` is a SubVI call (label: file name), `prim` a primitive, `fPTerm` a front panel terminal, `sRN` the inside of a structure or holds constants.
- A wire crosses a structure border where a `dco` is on the structure node (outside) and an `sRN` (inside).
- `pair`: the partner's `dco` (e.g. shift register).
- By `flat_index`: `named_types` has enum items, class names, `typedef` (last part: file name), `refnum_classes` a control refnum's class (names not from LabVIEW) or `class_code`.

## 3. Cases and tunnels

- `case_values.ranges`: `[frame, start, end, start_type, end_type]`; `frame` is a position in `frames`. Boolean: 0 False, 1 True. Enum: item position. Error cluster: 0 No Error (also -2147483648 with types 3, 1), 1 Error, or codes. String: `start`, `end` are positions in `strings`.
- A frame without a range is the default; `default_frame` null reads as 0 (unclear for Boolean and error selectors), -1 is none.
- Loop terminal `tunnel`: `type` 1 is auto-indexing, null is not (seen in the corpus), 2 unknown.

## 4. Terminal labels

- Terminal `label` is the name in its type: an `nMux` (bundle, unbundle) element, SubVI terminal or constant. The class of a refnum constant: `--tag OF__text`, a row inside `SL__stdRefNum`.
- A class caption (`SubVI` on a class constant) is not a label.
- `label` and `label_hex` both null: none stored or read (`nodes.labels_unread`). `label_truncated`: over 128 bytes.

## 5. Other names

- `node_name`: class of a property, invoke or event registration node; `method_name`: its method.
- `xnode_name`, `xnode_text`: an XNode's name and, for `Error Ring` only, text (perhaps not the selected entry).
- Terminal `item_names`: its property (`name`); two entries (`Label`, `Text`): a nested one. `item_names_truncated`: over 8.
- `*_hex` keys hold non-ASCII values.

## Compare two versions

`CMD LEFT RIGHT --expect-left-sha256 HEX --expect-right-sha256 HEX`: first `read-rsrc-compare` (which blocks differ), then `compare-heap-tree --heap BDHb` and `--heap FPHb` (which entries differ).

- Equal heaps can still differ in types: compare terminals by `named_types`; `flat_index` moves.
- `LVSR` differs: run `read-vi-settings` on each; compare `settings`, then `words` and `numbers` (no names).

## Data of a class

`read-class-private-data` on a `.lvclass`: private data fields, none inherited (`--limit` up to 200).

`read-class-member-panes`: stored copies of member connector panes, maybe out of date (`--limit` up to 200).

## Cannot be read today

- Primitive names; what a `<vilib>` callee or an XNode does.
- Refnum strictness; a null `class_name`; the value of an output tunnel unwired in a frame.
- Range types (open or inclusive bounds); event and disable structure frames.
- If a while loop stops or continues on true.
- Panel free labels, tip strips, control documentation.
- Execution order, run-time behaviour.
