"""`lvagent compare-heap-tree`: a read-only alignment of the heap entries of two binary VIs.

Contract: docs/product/cli.md (reading slice 10). Spec: docs/research/0274-reading-slice10-spec.md.
Read-only and stdlib only: each file is read once into memory, nothing is written, no pylavi,
pylabview or inspect_vi. The framed entries of one heap (`BDHb` or `FPHb`) of each side form a
forest of nodes (a leaf entry, or an open entry through its close); the nodes are paired by tag,
scope, class and uid attributes and by subtree digest, and the command lists which nodes are
changed, only on one side or moved, as bytes. It states which entries differ, not what a
difference means, and claims no LabVIEW behaviour. `read_heap_compare` returns
`(result, exit_code)` and never raises for a refusal; `align` is pure over entry tuples.
"""
import bisect
import hashlib
import os
import struct
from collections import defaultdict, deque

from lvagent import heapnames, heapread, rsrccompare, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_ENTRIES = 200000
DEFAULT_LIMIT = heapread.DEFAULT_LIMIT
MAX_LIMIT = heapread.MAX_LIMIT
VALUE_LIMIT = heapread.VALUE_LIMIT
PREVIEW_LENGTH = heapread.PREVIEW_LENGTH
HEAPS = heapread.HEAPS
CLASS, UID = -2, -3
FIELD_NAMES = ("uid", "attributes", "size_spec", "body", "close")
DETAIL_PAIRS = 16
PATH_SEGMENTS = 13

COMPARE_HEAP_LIMITS = (
    "No LabVIEW was run. The alignment pairs the framed entries of two heaps by tag, scope, "
    "class and uid attributes and by content and lists which nodes are changed, only on one side "
    "or moved, as bytes. It states which entries differ, not what a difference means: no "
    "primitive, wire, type or behaviour is claimed, a changed uid or body is not known to be an "
    "edit, and a pairing marked ordinal is a heuristic. Names are labels from pylabview "
    "5f20e23d, not verified LabVIEW names.")
ALIGNMENT = {
    "method": "hierarchical: children of paired nodes are paired by key and subtree digest; "
              "see spec",
    "key": "tag, scope, class attribute -2, uid attribute -3",
    "row_order": "pre-order over the right list; a moved row at its right position; before a "
                 "stable sibling, the left_only siblings preceding it in the left list; the "
                 "remaining left_only rows last",
    "note": "rows count nodes, not entries; positional_entries_differing is a positional "
            "count, not a count of edits",
}


def new_compare_result(command, path=None):
    """The 17-field result of `compare-heap-tree` with the compare limits text."""
    result = xmlread.new_result(command, path, heap_compare=True)
    result["limits"] = COMPARE_HEAP_LIMITS
    return result


def _sig(t):
    """The compared content of an entry: scope, tag, size_spec, attributes, body."""
    return t[:5]


class Side:
    """The nodes of one heap: arrays indexed by node number; a node is a leaf or open..close."""

    def __init__(self, ents, names=None):
        self.ents, self.names = ents, names
        self.first, self.last, self.kids, self.key = [], [], [], []
        self.kd, self.size, self.depth, self.parent, self.sibling = [], [], [], [], []
        self.digest, self.roots = [], []
        stack = []  # node numbers of the open nodes
        counts = [{}]  # per open parent: tag -> children seen so far
        sha = hashlib.sha256
        for i, t in enumerate(ents):
            scope = t[0]
            if scope == "close":
                v = stack.pop()
                counts.pop()
                self.last[v] = i
                self.size[v] += 1
                m = sha(repr((_sig(ents[self.first[v]]), _sig(t))).encode())
                for c in self.kids[v]:
                    m.update(self.digest[c])
                self._finish(v, m.digest())
                if stack:
                    self.size[stack[-1]] += self.size[v]
                continue
            tag, attrs = t[1], t[3]
            cls = uid = None
            for a, val in attrs:
                if a == CLASS:
                    cls = val
                elif a == UID:
                    uid = val
            v = len(self.first)
            seen = counts[-1]
            self.sibling.append(seen.get(tag, 0))
            seen[tag] = seen.get(tag, 0) + 1
            self.first.append(i)
            self.last.append(i)
            self.kids.append([])
            self.key.append((tag, scope, cls, uid))
            self.kd.append(struct.pack(">iBiBiB", tag, scope == "open", cls or 0,
                                       cls is not None, uid or 0, uid is not None))
            self.size.append(1)
            self.depth.append(len(stack))
            self.parent.append(stack[-1] if stack else None)
            self.digest.append(None)
            if stack:
                self.kids[stack[-1]].append(v)
            else:
                self.roots.append(v)
            if scope == "open":
                stack.append(v)
                counts.append({})
            else:
                self._finish(v, sha(repr(_sig(t)).encode()).digest())
                if stack:
                    self.size[stack[-1]] += 1
        if stack:
            raise ValueError("unbalanced entry list")

    def _finish(self, v, digest):
        self.digest[v] = digest
        self.kd[v] += digest  # 15 key bytes, then the 32 digest bytes

    def own(self, v):
        """Own content: the first entry, plus the close entry of an open node."""
        first = _sig(self.ents[self.first[v]])
        if self.last[v] == self.first[v]:
            return first
        return first, _sig(self.ents[self.last[v]])

    def span(self, v):
        """`(index of the first entry, index of the last entry)` of the node."""
        return self.first[v], self.last[v]


def lis_keep(seq):
    """Indexes (into seq) of one longest strictly increasing subsequence (patience sorting)."""
    tails, tail_idx, prev = [], [], [-1] * len(seq)
    for i, x in enumerate(seq):
        k = bisect.bisect_left(tails, x)
        if k == len(tails):
            tails.append(x)
            tail_idx.append(i)
        else:
            tails[k] = x
            tail_idx[k] = i
        prev[i] = tail_idx[k - 1] if k else -1
    keep, i = set(), tail_idx[-1] if tail_idx else -1
    while i >= 0:
        keep.add(i)
        i = prev[i]
    return keep


def match_children(L, R, cl, cr):
    """`(pairs [(l, r)] in left order, left_only, right_only, moved set of left nodes)`."""
    pair = {}
    top = min(len(cl), len(cr))
    a = b = 0  # common prefix, then suffix, of equal (key, digest): paired in place
    while a < top and L.kd[cl[a]] == R.kd[cr[a]]:
        pair[cl[a]] = cr[a]
        a += 1
    while b < top - a and L.kd[cl[-1 - b]] == R.kd[cr[-1 - b]]:
        pair[cl[-1 - b]] = cr[-1 - b]
        b += 1
    rest_l, rest_r = cl[a:len(cl) - b], cr[a:len(cr) - b]
    by_kd = defaultdict(deque)
    for r in rest_r:
        by_kd[R.kd[r]].append(r)
    left = []
    for l in rest_l:
        q = by_kd.get(L.kd[l])
        if q:
            pair[l] = q.popleft()
        else:
            left.append(l)
    for width in (15, 10):  # by key, then by loose key (the first three key parts)
        used = set(pair.values())
        by_key = defaultdict(deque)
        for r in rest_r:
            if r not in used:
                by_key[R.kd[r][:width]].append(r)
        remaining = []
        for l in left:
            q = by_key.get(L.kd[l][:width])
            if q:
                pair[l] = q.popleft()
            else:
                remaining.append(l)
        left = remaining
    used = set(pair.values())
    right_only = [r for r in cr if r not in used]
    order = [l for l in cl if l in pair]
    keep = lis_keep([pair[l] for l in order])
    moved = {l for k, l in enumerate(order) if k not in keep}
    return [(l, pair[l]) for l in order], left, right_only, moved


def _kind(L, l, R, r):
    return "uid" if L.key[l][3] is not None and L.key[l] == R.key[r] else "ordinal"


def merged(L, R, cl, cr):
    """Children of a paired pair in row order: `(state, l, r, match)`; state None = stable."""
    pairs, left_only, right_only, moved = match_children(L, R, cl, cr)
    inverse = {r: l for l, r in pairs}
    position = {l: i for i, l in enumerate(cl)}
    pending = sorted(left_only, key=position.get)
    k = 0
    out = []
    for r in cr:
        l = inverse.get(r)
        if l is None:
            out.append(("right_only", None, r, None))
        elif l in moved:
            out.append(("moved", l, r, _kind(L, l, R, r)))
        else:
            while k < len(pending) and position[pending[k]] < position[l]:
                out.append(("left_only", pending[k], None, None))
                k += 1
            out.append((None, l, r, _kind(L, l, R, r)))
    for l in pending[k:]:
        out.append(("left_only", l, None, None))
    return out


def _uid_free(pairs):
    return tuple(p for p in pairs if p[0] != UID)


def _fields(L, l, R, r):
    """The names that differ between the own content of two paired nodes."""
    a, b = L.ents[L.first[l]], R.ents[R.first[r]]
    names = []
    if L.key[l][3] != R.key[r][3]:
        names.append("uid")
    if _uid_free(a[3]) != _uid_free(b[3]):
        names.append("attributes")
    if a[2] != b[2]:
        names.append("size_spec")
    if a[4] != b[4]:
        names.append("body")
    if L.last[l] != L.first[l] and R.last[r] != R.first[r] \
            and _sig(L.ents[L.last[l]]) != _sig(R.ents[R.last[r]]):
        names.append("close")
    return tuple(names)


class Alignment:
    """Rows `(state, l, r, match, fields)` in row order over the two sides, and counters."""

    def __init__(self, L, R, rows, counts):
        self.L, self.R, self.rows, self.counts = L, R, rows, counts


def align(left_entries, right_entries, left_names=None, right_names=None):
    """Align two entry lists of tuples `(scope, tag, size_spec, attributes, body, offset, end)`.

    Raises ValueError for a list whose open and close entries do not balance. Only the pairs
    whose subtree digests differ are entered.
    """
    L, R = Side(left_entries, left_names), Side(right_entries, right_names)
    rows = []
    counts = {"left_only": 0, "right_only": 0, "changed": 0, "moved": 0,
              "left_only_entries": 0, "right_only_entries": 0}
    stack = [iter(merged(L, R, L.roots, R.roots))]
    while stack:
        item = next(stack[-1], None)
        if item is None:
            stack.pop()
            continue
        state, l, r, how = item
        if state == "left_only":
            rows.append((state, l, None, None, None))
            counts[state] += 1
            counts["left_only_entries"] += L.size[l]
            continue
        if state == "right_only":
            rows.append((state, None, r, None, None))
            counts[state] += 1
            counts["right_only_entries"] += R.size[r]
            continue
        fields = _fields(L, l, R, r)
        if state is None and L.own(l) != R.own(r):
            state = "changed"
        if state is not None:
            rows.append((state, l, r, how, fields))
            counts[state] += 1
        if L.digest[l] != R.digest[r]:
            stack.append(iter(merged(L, R, L.kids[l], R.kids[r])))
    return Alignment(L, R, rows, counts)


def _union_count(spans, singles):
    """Entries covered by the union of `spans` and the `singles` outside them."""
    spans.sort()
    starts, ends, total = [], [], 0
    for a, b in spans:
        if ends and a <= ends[-1] + 1:
            if b > ends[-1]:
                total += b - ends[-1]
                ends[-1] = b
            continue
        starts.append(a)
        ends.append(b)
        total += b - a + 1
    outside = set()
    for i in singles:
        k = bisect.bisect_right(starts, i) - 1
        if k < 0 or i > ends[k]:
            outside.add(i)
    return total + len(outside)


def _positional(le, re):
    count = abs(len(le) - len(re))
    for a, b in zip(le, re):
        if a[:5] != b[:5]:
            count += 1
    return count


def _summary(al):
    L, R, rows = al.L, al.R, al.rows
    lspans, rspans, lone, rone = [], [], [], []
    by_field = {name: 0 for name in FIELD_NAMES}
    uid_only = ordinal = 0
    for state, l, r, how, fields in rows:
        if how == "ordinal":
            ordinal += 1
        if state == "left_only":
            lspans.append(L.span(l))
        elif state == "right_only":
            rspans.append(R.span(r))
        elif state == "moved":
            lspans.append(L.span(l))
            rspans.append(R.span(r))
        else:
            a, b = L.ents[L.first[l]], R.ents[R.first[r]]
            if _sig(a) != _sig(b):
                lone.append(L.first[l])
                rone.append(R.first[r])
            if L.last[l] != L.first[l] and _sig(L.ents[L.last[l]]) != _sig(R.ents[R.last[r]]):
                lone.append(L.last[l])
                rone.append(R.last[r])
        if state in ("changed", "moved"):
            for name in fields:
                by_field[name] += 1
            if state == "changed" and fields == ("uid",):
                uid_only += 1
    counts = al.counts
    return {
        "left_entries": len(L.ents), "right_entries": len(R.ents),
        "rows": {k: counts[k] for k in ("changed", "left_only", "right_only", "moved")},
        "left_only_entries": counts["left_only_entries"],
        "right_only_entries": counts["right_only_entries"],
        "not_equal_entries": {"left": _union_count(lspans, lone),
                              "right": _union_count(rspans, rone)},
        "rows_by_field": {k: v for k, v in by_field.items() if v},
        "uid_only_rows": uid_only, "ordinal_rows": ordinal,
        "positional_entries_differing": _positional(L.ents, R.ents),
    }


def _path(S, v):
    """`tag[k]` segments from the root; more than 13 segments are `…/` plus the last 12."""
    total = S.depth[v] + 1
    keep = total if total <= PATH_SEGMENTS else PATH_SEGMENTS - 1
    parts = []
    for _ in range(keep):
        parts.append(f"{S.key[v][0]}[{S.sibling[v]}]")
        v = S.parent[v]
    parts.reverse()
    return ("…/" if total > PATH_SEGMENTS else "") + "/".join(parts)


def _body(body):
    if body is None:
        return None
    if len(body) > VALUE_LIMIT:
        return {"length": len(body), "preview_hex": body[:PREVIEW_LENGTH].hex(),
                "sha256": hashlib.sha256(body).hexdigest()}
    return {"length": len(body), "hex": body.hex()}


def _detail_side(S, v, fields):
    t = S.ents[S.first[v]]
    out = {}
    for name in fields:
        if name == "uid":
            out[name] = S.key[v][3]
        elif name == "attributes":
            pairs = _uid_free(t[3])
            out[name] = {"count": len(pairs),
                         "pairs": [{"id": i, "value": x} for i, x in pairs[:DETAIL_PAIRS]]}
        elif name == "size_spec":
            out[name] = t[2]
        elif name == "body":
            out[name] = _body(t[4])
    return out


def _end(S, v):
    return S.ents[S.last[v]][6]


def _node(S, v):
    if v is None:
        return None
    return {"index": S.first[v], "offset": S.ents[S.first[v]][5], "end": _end(S, v),
            "entries": S.size[v]}


def _row(al, index):
    state, l, r, how, fields = al.rows[index]
    L, R = al.L, al.R
    S, v = (R, r) if r is not None else (L, l)
    first = S.ents[S.first[v]]
    detail = None
    if fields is not None:
        detail = {"left": _detail_side(L, l, fields), "right": _detail_side(R, r, fields)}
    return {"row": index, "state": state, "match": how, "path": _path(S, v),
            "depth": S.depth[v], "tag": first[1],
            "name": S.names[S.first[v]] if S.names is not None else None,
            "scope": first[0], "left": _node(L, l), "right": _node(R, r),
            "fields": None if fields is None else list(fields), "detail": detail}


def differences(al, offset, limit):
    """The `differences` object: counters of the page and the rows `offset <= row < offset + limit`."""
    total = len(al.rows)
    page = [_row(al, i) for i in range(offset, min(total, offset + limit))]
    return {"total_rows": total, "offset": offset, "limit": limit, "returned": len(page),
            "next_offset": offset + len(page) if offset + len(page) < total else None,
            "value_limit": VALUE_LIMIT, "preview_length": PREVIEW_LENGTH, "rows": page}


def _frame_side(raw, heap, path):
    """The side object, the entry tuples and the label of every entry of one heap.

    Raises `rsrcread.Refusal`; the heap is framed through `heapread.walk` with the compare cap.
    """
    _, blocks = rsrcread.parse(raw)
    block, payload = heapread.select_block(raw, blocks, heap)
    try:
        h, declared = heapread.decompress(payload, heap)
        ents, names = [], []
        depth_max = pairs = extended = unnamed = 0
        end = 4
        sizes = [0] * 8
        for (index, start, end, depth, scope, tag, tag_form, name, size_spec, attrs,
             body) in heapread.walk(h, MAX_ENTRIES):
            ents.append((scope, tag, size_spec, attrs, body, start, end))
            names.append(name)
            depth_max = max(depth_max, depth)
            pairs += len(attrs)
            extended += tag_form == "extended"
            unnamed += name is None
            sizes[size_spec] += 1
    except heapread.Stop as stop:
        where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
        raise rsrcread.Refusal(stop.reason, f"{heap}: {stop.text}{where}")
    framing = heapread.framing_object(h, {
        "entries": len(ents), "end_offset": end, "max_depth": depth_max,
        "attribute_pairs": pairs, "extended_tag_entries": extended,
        "size_spec_counts": {str(i): c for i, c in enumerate(sizes) if c}, "balanced": True})
    side = {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "size": len(raw),
            "block": {k: block[k] for k in ("type", "id", "offset", "length")},
            "save_versions": rsrcread.save_versions(raw, blocks),
            "compression": {"algorithm": "zlib", "declared_size": declared,
                            "compressed_length": block["length"] - 4},
            "framing": framing}
    return side, ents, names, unnamed


def read_heap_compare(command, left_path, right_path, heap, expect_left_sha256,
                      expect_right_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `compare-heap-tree` on the files `left_path` and `right_path`; see the spec."""
    result = new_compare_result(command)
    loaded, refusal = rsrccompare._load(result, "left", left_path, expect_left_sha256)
    if refusal:
        return refusal
    ldata, _ = loaded
    hashes = {"left": result["sha256"]}
    loaded, refusal = rsrccompare._load(result, "right", right_path, expect_right_sha256)
    if refusal:
        return refusal
    rdata, _ = loaded
    hashes["right"] = result["sha256"]
    sides = []
    for side, path, data in (("left", left_path, ldata), ("right", right_path, rdata)):
        try:
            sides.append(_frame_side(data, heap, path))
        except rsrcread.Refusal as refused:
            result.update(path=path, family="rsrc-binary", sha256=hashes[side], size=len(data),
                          gap=None)
            return xmlread._finish(result, refused.reason, f"{side}: {refused.message}")
    (lside, lents, lnames, lunnamed), (rside, rents, rnames, runnamed) = sides
    al = align(lents, rents, lnames, rnames)
    result["heap_compare"] = {
        "selected": heap, "left": lside, "right": rside,
        "names": {"source": heapnames.SOURCE, "source_file": heapnames.SOURCE_FILE,
                  "source_sha256": heapnames.SOURCE_SHA256,
                  "unnamed_entries": {"left": lunnamed, "right": runnamed},
                  "note": heapread.NAMES_NOTE},
        "identical": lside["framing"]["heap_sha256"] == rside["framing"]["heap_sha256"],
        "alignment": dict(ALIGNMENT),
        "summary": _summary(al),
        "differences": differences(al, offset, limit),
    }
    result.update(path=None, family="rsrc-binary", sha256=None, size=None, status="read",
                  message="heap alignment listed as computed; see limits")
    return result, EXIT_OK
