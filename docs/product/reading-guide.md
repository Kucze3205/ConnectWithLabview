# Describe one VI

Run from the repo root. No LabVIEW is run: results are readings of stored bytes. Redirect output to a scratch file; print only filtered parts. Sizes: stdout bytes on one 23 KB VI.

## 0. Hash (65 bytes)

```sh
python3 -B -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" FILE
```

Every command is `PYTHONPATH=src python3 -B -m lvagent CMD FILE --expect-sha256 HEX ...`. Never make up a hash. Continue with `--offset N` until `next_offset` is null (`--limit` up to 1000).

## 1. Call order

| # | Question | CMD and flags | Bytes |
|---|---|---|---|
| 1 | Save version | `read-rsrc-inventory` | 16,311 |
| 1a | VI description, diagram comments | `read-diagram-graph --heap BDHb --texts` | 2,450 |
| 2 | Inputs and outputs | `read-connector-pane` | 5,754 |
| 3 | Nodes, wires, constants, structures | `read-diagram-graph --heap BDHb` | 187,305 |
| 4 | Linked files | `read-link-entries` | 7,356 |
| 5 | Which primitive (number only) | `read-heap-values --heap BDHb --tag OF__primResID` | 23,398 |
| if `const.value` is null | Constant bytes | `read-heap-values --heap BDHb --tag OF__ConstValue --types` | 32,625 |
| if a type matters | One type descriptor | `read-type-list --offset FLAT_INDEX --limit 1` | 6,819 |

1a: `diagram_graph.vi_description` and `comments.entries[]` hold the whole `text` (`text_hex` if non-ASCII). If `text_truncated`, add `--text-offset 4096`, then 8192. Calls 1 and 3 cut these texts.
2: `connector_pane.slots.rows`: `slot, label, type, direction`.
4: `link_entries.entries.rows[].paths[].components`. Block `LIbd`, ident `IUVI` holds the `iUse` calls (not `dynIUse`); `LIvi` rows need not be calls. Relative path: the first leading `""` is the VI's folder, each further one its parent. For a callee in the repo, hash it, run `read-connector-pane` and match its `slot` to the node's terminal `slot`.
5: in `heap_values.values.rows` the last `enclosing[].uid` is the node uid; `value.int` is the number.

## 2. Read the graph (call 3)

```python
# show.py graph.json  (about 12 KB printed)
import json, sys
g = json.load(open(sys.argv[1]))['diagram_graph']
for n in g['nodes']['nodes']:
    print(n['uid'], (n['class_name'] or '?')[4:], n['chain'] or 'top', n['label'] or '',
          n['selector_text'] or '', n['frames'] or '',
          *[n[k] for k in ('node_name', 'method_name', 'xnode_name', 'xnode_text') if n[k]])
    if v := n['case_values']:
        print('  cases', v['ranges'], [x['text'] if x['text_hex'] is None else x['text_hex'] for x in v['strings']], 'default', n['default_frame'])
    for t in n['terminals']:
        names = [i['name'] for i in t['item_names'] or ()]
        if t['signal'] is None and t['type'] == 'Void':
            continue
        print(' ', t['slot'], t['dco'], (t['dco_class'] or '?')[4:], t['type'], t['flat_index'], json.dumps(t['label'] or t['label_hex'] or ''),
              t['role'], t['peers'], f"pair={t['pair']}" if t['pair'] else '',
              json.dumps(t['tunnel']) if t['tunnel'] else '',
              json.dumps(t['const']) if t['const'] else '', *names)
print('next', g['nodes']['next_offset'], *[json.dumps(g['types'][k]['rows']) for k in ('named_types', 'refnum_classes')])
```

- `peers` are `[node uid, slot]`: this is the wiring; `[]` is unwired. `source`/`sink` come from stored order.
- `chain` is `structure uid.frame position`; `frames` lists a structure's diagrams. `selector_text` is that of the shown frame only.
- `iUse` is a SubVI call (label: file name), `prim` a primitive, `fPTerm` a front panel terminal, `sRN` the inside of a structure or a holder of constants.
- A wire crosses a structure border where the same `dco` is on the structure node (outside) and on an `sRN` node (inside).
- `pair`: the partner's `dco` (e.g. shift register).
- By `flat_index`: `named_types` has enum items, class names, `refnum_classes` a control refnum's class (names not from LabVIEW) or, if null, `class_code`.

## 3. Case values and tunnel modes

- Case structure row `case_values.ranges`: `[frame, start, end, start_type, end_type]`; `frame` is a position in `frames`. Booleans: 0 False, 1 True. Enum: item position. Error cluster: 0 No Error (also -2147483648 with types 3, 1), 1 Error, or codes. String selector: `start`, `end` are positions in `strings`.
- A frame without a range is the default; `default_frame` null reads as 0 (meaning unknown for Boolean and error selectors), -1 is none.
- Loop terminal `tunnel`: `type` 1 is auto-indexing, null is not (both as seen in the corpus), 2 is unknown; `conditional` as stored.

## 4. Terminal labels

- Terminal `label` is the name stored in that terminal's type: an `nMux` (bundle, unbundle) element, a SubVI terminal, a constant. The class of a refnum constant: `--tag OF__text`, a row inside `SL__stdRefNum`.
- On a SubVI terminal it normally, not always, equals the callee's terminal name.
- A class caption (such as `SubVI` on a class constant) is not a label.
- `label` and `label_hex` both null: none is stored or read (`nodes.labels_unread` counts the unread). `label_truncated`: over 128 bytes.

## 5. Property, method and XNode names

- Row `node_name`: the class on a property, invoke or event registration node; `method_name`: the invoked method.
- Row `xnode_name`, `xnode_text`: an XNode's name and, for `Error Ring` only, its stored text (not verified to be the selected entry).
- Terminal `item_names`: the property (`name`) on that terminal; two entries (`Label`, `Text`) mean a nested one. `item_names_truncated`: over 8.
- `*_hex` keys hold non-ASCII values. Names are stored bytes, not what LabVIEW displays.

## Cannot be read today

Say so instead of guessing.

- Primitive names: only the `primResID` number.
- What a `<vilib>` callee or an XNode does.
- Refnum strictness; a null `class_name`; what an output tunnel gives when a frame leaves it unwired.
- What range types mean (open or inclusive bounds); event and disable structure frames.
- A while loop's stop condition (stop or continue if true).
- Front panel free labels, tip strips, control documentation.
- Execution order and run-time behaviour.
