"""Table (pair, label, file) of the `prim` nodes of saved VIs: python3 -B <this> FILE_OR_DIR...

The label is the stored text under the node's own `OF__label` child, never a guessed name.
A node without one is listed as `(no label)`; a pair with two different labels is listed
with every label and marked CONFLICT. Unreadable files are listed and make the exit status 1.
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from lvagent import heapnames, heapread, rsrcread  # noqa: E402

SUFFIXES = (".vi", ".ctl", ".vim")
NO_LABEL = "(no label)"


def prim_nodes(path):
    """One dict per `SL__prim` node of the file's `BDHb` heap; raises on a refused file."""
    raw = pathlib.Path(path).read_bytes()
    _, blocks = rsrcread.parse(raw)
    _, payload = heapread.select_block(raw, blocks, "BDHb")
    heap, _ = heapread.decompress(payload, "BDHb")
    stack, nodes, open_prims = [], [], []  # stack of (name, class name, context)
    context = heapnames.DEFAULT_CONTEXT
    for _i, offset, _e, _d, scope, tag, _f, name, _s, pairs, body in heapread.walk(heap):
        if scope == "close":
            stack.pop()
            context = stack[-1][2] if stack else heapnames.DEFAULT_CONTEXT
            if open_prims and len(stack) < open_prims[-1]["depth"]:
                open_prims.pop()
            continue
        attrs = dict(pairs)
        cls = heapnames.class_name(tag, attrs[-2]) if -2 in attrs else None
        node = open_prims[-1] if open_prims else None
        if node is not None and body is not None:
            below = [s[0] for s in stack[node["depth"]:]]
            if not below and name in ("OF__primResID", "OF__primIndex"):
                node[name[4:]] = int.from_bytes(body, "big", signed=True)
            elif name == "OF__text":
                node["texts"].append({"path": below, "offset": offset,
                                      "text": body.decode("latin-1")})
        if scope == "open":
            if -2 in attrs:
                context = heapnames.class_context(tag, attrs[-2])
            stack.append((name, cls, context))
            if cls == "SL__prim":
                open_prims.append({"depth": len(stack), "offset": offset, "uid": attrs.get(-3),
                                   "primResID": None, "primIndex": None, "texts": []})
                nodes.append(open_prims[-1])
    for node in nodes:
        own = [t for t in node["texts"] if t["path"][0] == "OF__label"]
        node["label"] = "".join(t["text"] for t in own) if own else None
        node["label_offset"] = own[0]["offset"] if own else None
        del node["depth"]
    return nodes


def files_of(arguments):
    for argument in map(pathlib.Path, arguments):
        if argument.is_dir():
            yield from sorted(p for p in argument.rglob("*") if p.suffix.lower() in SUFFIXES)
        else:
            yield argument


def main(arguments):
    rows, refused = {}, []
    for path in files_of(arguments):
        try:
            nodes = prim_nodes(path)
        except (OSError, rsrcread.Refusal, heapread.Stop) as error:
            refused.append((str(path), getattr(error, "reason", type(error).__name__)))
            continue
        for node in nodes:
            pair = (node["primResID"], node["primIndex"])
            label = node["label"] or NO_LABEL
            rows.setdefault(pair, {}).setdefault(label, set()).add(str(path))
    print("primResID\tprimIndex\tlabel\tfile\tnote")
    for pair in sorted(rows, key=str):
        conflict = len(set(rows[pair]) - {NO_LABEL}) > 1
        for label in sorted(rows[pair]):
            for file in sorted(rows[pair][label]):
                cells = [*map(str, pair), json.dumps(label) if label != NO_LABEL else label,
                         file, "CONFLICT" if conflict else ""]
                print("\t".join(cells))
    for path, reason in refused:
        print(f"refused\t{reason}\t{path}", file=sys.stderr)
    return 1 if refused else 0


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
