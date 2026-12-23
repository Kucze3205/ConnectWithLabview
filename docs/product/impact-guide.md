# Which files use a typedef

Run from the repo root; no LabVIEW is run. ROOT is the folder to search, NAME the file name (`X.ctl`). The file name must be equal, not only end in NAME.

## 1. Sweep

```python
# who.py ROOT NAME  (also writes manifest.json)
import hashlib, json, os, subprocess, sys
root, name = sys.argv[1:]
man = []
def run(cmd, p, h, *a):
    r = subprocess.run([sys.executable, '-B', '-m', 'lvagent', cmd, p, '--expect-sha256', h, *a],
                       capture_output=True, env={**os.environ, 'PYTHONPATH': 'src'})
    return json.loads(r.stdout) if r.returncode == 0 else print('UNREAD', p)
hit = lambda t: bool(t) and t[-1].get('text') == name
for d, _, fs in os.walk(root):
    for f in sorted(fs):
        p, ext = os.path.join(d, f), f.rsplit('.', 1)[-1]
        if ext not in ('vi', 'ctl', 'lvclass', 'lvlib', 'lvproj'): continue
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        man.append({'path': p, 'sha256': h})
        off, lim = 0 if ext in ('vi', 'ctl') else None, 1000
        while off is not None and (j := run('read-diagram-graph', p, h, '--heap', 'BDHb', '--offset', str(off), '--limit', str(lim))):
            g = j['diagram_graph']
            tab = g['types']['named_types']
            cut = tab['total'] > len(tab['rows'])
            if cut and lim > 1: lim //= 2; continue
            if cut or any(r['typedef_reason'] for r in tab['rows']): print('UNDECIDED', p)
            ids = {r['flat_index'] for r in tab['rows'] if hit(r['typedef'])}
            for n in g['nodes']['nodes']:
                for t in n['terminals']:
                    if t['flat_index'] in ids:
                        print(p, n['uid'], n['class_name'], n['label'], t['slot'], t['dco_class'], t['const'] and t['const']['value'])
            off = g['nodes']['next_offset']
        if ext == 'lvclass' and (j := run('read-class-private-data', p, h, '--limit', '200')):
            for r in (j['private_data']['fields'] or {'rows': []})['rows']:
                if hit(r['typedef_name']): print(p, 'class field', r['name'])
json.dump({'files': man}, open('manifest.json', 'w'))
```

Then `find-declared-references NAME --manifest manifest.json --limit 1000`: owner library or class, and files with a link record. Take both lists: each misses files.

## 2. What the sweep does not name

- A typedef that is only inside a terminal's type (cluster member, array element): page `read-type-list` and search `rows[].typedef.name`.
- `UNDECIDED p`: a name could not be given, so the file is not cleared.
- Not decoded: `NI.ClassItem.ConnectorPane` in a `.lvclass`; class fields behind refnum kinds other than 1, 8, 17, 18, 25, 32.

## 3. Places with no link

- `SL__caseSel` is a case selector (`SL__selTun` a tunnel): compare `case_values` with the items; `default_frame` -1 is no default.
- Follow the value past a conversion to a number: constants that count the items, other enums with the same items (`named_types`), a plain enum constant (`typedef` null).
- What LabVIEW changes in these files is not known.
