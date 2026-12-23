# Describe one VI

Run from the repo root. No LabVIEW is run: every result is a reading of stored bytes. Redirect every output to a file in your scratch directory and print only filtered parts. Sizes are stdout bytes measured once on one 23 KB VI of the corpus.

## 0. Hash (65 bytes)

```sh
python3 -B -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" FILE
```

Every command is `PYTHONPATH=src python3 -B -m lvagent CMD FILE --expect-sha256 HEX ...`. Never pass a made-up hash. Paged outputs have `next_offset`; continue with `--offset N` until it is null (`--limit` up to 1000).

## 1. Call order

| # | Question | CMD and flags | Bytes |
|---|---|---|---|
| 1 | Description, save version | `read-rsrc-inventory` | 16,311 |
| 2 | Inputs and outputs | `read-connector-pane` | 5,754 |
| 3 | Nodes, wires, constants, structures | `read-diagram-graph --heap BDHb` | 153,982 |
| 4 | Called files | `read-link-entries` | 7,356 |
| 5 | Which primitive (number only) | `read-heap-values --heap BDHb --tag OF__primResID` | 23,398 |
| 6 | Labels of constants | `read-heap-values --heap BDHb --tag OF__typeDesc` | 194,002 |
| 6 | (and) stored texts | `read-heap-values --heap BDHb --tag OF__text` | 28,841 |
| if `const.value` is null | Constant bytes | `read-heap-values --heap BDHb --tag OF__ConstValue --types` | 32,117 |
| if a type matters | One type descriptor | `read-type-list --offset FLAT_INDEX --limit 1` | 6,819 |

1: in `rsrc.strings.entries` an entry of block `STRG` is the description; over 128 characters only `preview` (first 40) is given.
2: `connector_pane.slots.rows`: `slot, label, type, direction`.
4: `link_entries.entries.rows[].paths[].components`. For a callee present in the repo, hash it, run `read-connector-pane` on it and match its `slot` to the node's terminal `slot`. `<vilib>` paths cannot be opened.
5: in `heap_values.values.rows` the last `enclosing[].uid` is the node uid; `value.int` is the number.

## 2. Read the graph (call 3)

```python
# show.py graph.json  (about 8 KB printed)
import json, sys
g = json.load(open(sys.argv[1]))['diagram_graph']
for n in g['nodes']['nodes']:
    print(n['uid'], (n['class_name'] or '?')[4:], n['chain'] or 'top', n['label'] or '',
          n['selector_text'] or '', n['frames'] or '',
          *[n[k] for k in ('node_name', 'method_name', 'xnode_name', 'xnode_text') if n[k]])
    for t in n['terminals']:
        names = [i['name'] for i in t['item_names'] or ()]
        if t['signal'] is None and t['const'] is None and not names:
            continue
        print(' ', t['slot'], t['dco'], (t['dco_class'] or '?')[4:], t['type'], t['flat_index'],
              t['role'], t['peers'], f"pair={t['pair']}" if t['pair'] else '',
              json.dumps(t['const']) if t['const'] else '', *names)
print('next', g['nodes']['next_offset'], json.dumps(g['types']['named_types']['rows']))
```

- `peers` are `[node uid, slot]`: this is the wiring. `source`/`sink` come from stored order.
- `chain` is `structure uid.frame position`; `frames` lists a structure's diagrams. `selector_text` is that of the shown frame only.
- `iUse` is a SubVI call (label: file name), `prim` a primitive, `fPTerm` a front panel terminal, `sRN` the inside of a structure or a holder of constants.
- A wire crosses a structure border where the same `dco` is on the structure node (outside) and on an `sRN` node (inside). On a loop tunnel, element type inside and `Array` outside means auto-indexing.
- `pair` names the `dco` of the partner (shift register and similar).
- `named_types` gives enum items and class names for a `flat_index`.

## 3. Constant labels (call 6)

```python
# labels.py typedesc.json text.json  (under 1 KB): constant dco, uids, text
import json, sys
load = lambda f: json.load(open(f))['heap_values']['values']['rows']
own = {}
for r in load(sys.argv[1]):
    u = {e['name']: e['uid'] for e in r['enclosing']}
    if 'OF__ddo' in u and 'OF__dco' in u:
        own[u['OF__ddo']] = u['OF__dco']
for r in load(sys.argv[2]):
    ddo = [e['uid'] for e in r['enclosing'] if e['name'] == 'OF__ddo']
    print('dco', own.get(ddo[-1]) if ddo else None,
          [e['uid'] for e in r['enclosing'] if e['uid']][-2:], r['value'])
```

## 4. Property, method and XNode names (in call 3)

- Row `node_name`: the class on a property, invoke or event registration node; `method_name`: the invoked method.
- Row `xnode_name`, `xnode_text`: an XNode's name and, for `Error Ring` only, its selected text.
- Terminal `item_names`: the property (`name`) on that terminal; two entries (`Label`, `Text`) mean a nested one. `item_names_truncated`: over 8.
- A `name_hex` or `*_hex` key holds a non-ASCII value. These are stored bytes, not what LabVIEW displays.

## Cannot be read today

Say so instead of guessing.

- Primitive names: only the `primResID` number.
- What a `<vilib>` callee or an XNode does, its terminal names, and invoke parameter names.
- Which values select which case frame; the default frame is an unverified number.
- Loop and tunnel modes beyond the type hint above.
- Description or comment text past the cut.
- Execution order and run-time behaviour. Nothing here was checked in LabVIEW.
