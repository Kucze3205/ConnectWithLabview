"""`lvagent read-diagram-node`: one block diagram node with the traced ends of its wires.

Contract: docs/research/0338-reading-slice39-measurements.md. Nodes, terminals, signals, types,
constants and labels are decoded by `heapgraph`; this module only joins them.
"""
from lvagent import heapgraph, heapvalues, primnames, rsrcread, typelist, xmlread

EXIT_OK = xmlread.EXIT_OK
DEFAULT_LIMIT, MAX_LIMIT = 16, 64
END_LIMIT = 16
DEPTH_LIMIT = 64

LIMITS = (
    "No LabVIEW was run. The ends are a trace of stored wires and structure borders, not LabVIEW's "
    "data flow: locals, globals, property nodes and references are not followed, a function or "
    "subVI is not crossed, a function is named only by function.name, from a table made from "
    "labels of one LabVIEW version and an authoring record, not checked in LabVIEW, and event "
    "frames are not decoded. Through a "
    "shift register or a tunnel of a structure an end may, not must, give the value. A frame that "
    "leaves a tunnel unwired is not named. No execution order or behaviour is claimed, except "
    "function_names.operand_order.")

_BOUNDARY = frozenset("SL__" + name for name in (
    "selTun", "caseSel", "lpTun", "lpTunConditionDCO", "lMax", "lSR", "rSR", "seqTun",
    "flatSeqTun", "commentTun", "decomposeRecomposeTunnel", "eventDynDCO", "eventTimeOut",
    "leftFeedback", "initFeedback", "rightFeedback"))
_PAIRED = frozenset("SL__" + name for name in (
    "lSR", "rSR", "leftFeedback", "initFeedback", "rightFeedback"))
_CONSUMED = {"SL__caseSel": "selector", "SL__eventTimeOut": "timeout", "SL__lMax": "count"}
_WANTED_ROLE = {"from": "sink", "to": "source"}  # the group members that a crossing goes on from
_END_KEYS = ("uid", "at", "slot", "class_name", "function")
_NAMES = (("node_name", "OF__nodeName"), ("method_name", "OF__methName"),
          ("xnode_name", "OF__displayName"))


def new_node_result(command, path=None):
    """The envelope of `read-diagram-graph` with `diagram_node` in place of `diagram_graph`."""
    result = heapgraph.new_graph_result(command, path)
    del result["diagram_graph"]
    result["limits"] = LIMITS
    result["diagram_node"] = None
    return result


class _Missing(Exception):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


class _Index:
    """The full wire index of a block diagram, with the boundary groups of its terminals."""

    def __init__(self, raw):
        blocks, read = heapgraph._heaps(raw, "BDHb")
        self.block, _, (self.defs, cands, terminals, signals, _) = read["BDHb"]
        self.fp_defs = read["FPHb"][2][0]
        self.raw, self.blocks = raw, blocks
        self.nodes, self.owners, self.uses, _ = heapgraph._wire_index(cands, terminals, signals)
        self.at = {node.index: ordinal for ordinal, node in enumerate(self.nodes)}
        self.terms, self.dcos = {}, {}
        parents = {}

        def root(uid):
            while parents.get(uid, uid) != uid:
                parents[uid] = parents.get(parents[uid], parents[uid])
                uid = parents[uid]
            return uid

        boundary = []
        for term, _owner, _slot in terminals:
            if term.uid in self.terms or self.owners[term.uid][0] is None:
                continue
            self.terms[term.uid] = term
            dco, d = self.dcos[term.uid] = heapgraph._dco(term, self.defs, self.fp_defs)
            if term.cls == "SL__fPTerm" or d is None or d.cls not in _BOUNDARY:
                continue
            boundary.append((term.uid, dco))
            if d.cls in _PAIRED:
                pair = heapgraph._uid_of(d.kid("OF__rsrDCO"))
                if pair is None:
                    pair = heapgraph._uid_of(d.kid("OF__mate"))
                if pair is not None:
                    parents[root(dco)] = root(pair)
        self.group_of, self.groups = {}, {}
        for uid, dco in boundary:
            self.group_of[uid] = root(dco)
            self.groups.setdefault(root(dco), []).append(uid)

    def role(self, uid):
        use = self.uses.get(uid)
        return None if use is None else "source" if use[2] == 0 else "sink"

    def far(self, uid, direction):
        """The other ends of the wire of `uid` in `direction`, in signal order."""
        if self.role(uid) != _WANTED_ROLE[direction]:
            return []
        refs = self.uses[uid][1]
        return refs[:1] if direction == "from" else refs[1:]

    def members(self, uid, direction):
        """The group members of `uid` that a crossing goes on from; never a sibling frame."""
        node = self.owners[uid][0]
        dco = self.dcos[uid][0]
        found = []
        for other in self.groups.get(self.group_of.get(uid), ()):
            if other == uid or self.role(other) != _WANTED_ROLE[direction]:
                continue
            owner = self.owners[other][0]
            if node.cls == "SL__sRN" and owner.cls == "SL__sRN" and self.dcos[other][0] == dco:
                continue
            found.append(other)
        return found

    def structure(self, uid):
        """The uid of the structure whose border the terminal `uid` is on."""
        node = self.owners[uid][0]
        if node.cls in ("SL__sRN", "SL__sequenceFrame"):
            return None if node.chain is None else node.chain[0]
        return node.uid

    def via(self, uid):
        dco, d = self.dcos[uid]
        return {"dco": dco, "dco_class": d.cls, "structure_uid": self.structure(uid),
                "tunnel": heapgraph._tunnel(d)}

    def trace(self, start, direction):
        """`(ends, depth_cut)`; an end is `(terminal uid, stop, via)`, depth first."""
        ends, visited, cut = [], {start}, [False]

        def cross(uid, via):
            """Go on from the other side of the border at `uid`; False when there is none."""
            members = self.members(uid, direction)
            if not members:
                return False
            if len(via) >= DEPTH_LIMIT:
                cut[0] = True
                return True
            step = via + [self.via(uid)]
            for member in members:
                if member not in visited:
                    visited.add(member)
                    for other in self.far(member, direction):
                        arrive(other, step)
            return True

        def arrive(uid, via):
            if uid in visited:
                return
            visited.add(uid)
            if uid not in self.terms:
                ends.append((uid, "unresolved", via))
                return
            node = self.owners[uid][0]
            if uid not in self.group_of:
                constant = heapgraph._constant_leaf(node, self.terms[uid]) is not None
                ends.append((uid, "constant" if constant else "node", via))
                return
            stop = _CONSUMED.get(self.dcos[uid][1].cls)
            consumed = direction == "to" and stop is not None and node.cls != "SL__sRN"
            if consumed:
                ends.append((uid, stop, via))
            if not cross(uid, via) and not consumed:
                ends.append((uid, "boundary", via))

        if self.role(start) == _WANTED_ROLE[direction]:
            for other in self.far(start, direction):
                arrive(other, [])
        elif start in self.group_of:
            cross(start, [])
        return ends, cut[0]

    def listable(self, uid):
        node = self.owners[uid][0]
        return (uid in self.uses
                or heapgraph._constant_leaf(node, self.terms[uid]) is not None
                or any(other in self.uses for other in self.groups.get(self.group_of.get(uid), ())))


def _label(index, node, key="label"):
    leaf = None if node is None else heapgraph._label_leaf(node, index.fp_defs)
    return heapgraph._label_keys(heapgraph._body(leaf), key, heapgraph.TEXT_LIMIT)


def _names(node):
    out = {}
    for key, name in _NAMES:
        entry = None
        if node is not None and (key != "xnode_name" or node.cls == "SL__xNode"):
            entry = node.kid(name)
        out.update(heapgraph._stored(entry, key))
    return out


class _Typing:
    """The one `attach_types` call for the node, the rows and the ends."""

    def __init__(self, index):
        self.index = index
        self.targets = []  # (dict to fill, terminal uid, key of the type, label key or None)
        self.requests = {}  # terminal uid -> (type request or None, const request or None)

    def add(self, out, uid, label_key=None):
        self.targets.append((out, uid, label_key))
        if uid in self.requests or uid not in self.index.terms:
            return
        term, node = self.index.terms[uid], self.index.owners[uid][0]
        d = self.index.dcos[uid][1]
        typeid = None if d is None else heapgraph._type_id(node, d, self.index.defs)
        typed = None if typeid is None else {"kind": "typeid", "state": "decoded",
                                             "value": {"typeid": typeid}, "_label": True}
        leaf = heapgraph._constant_leaf(node, term)
        const = None if leaf is None else heapgraph._const_request(leaf, typeid)
        self.requests[uid] = typed, const

    def fill(self):
        heapvalues.attach_types(self.index.raw, self.index.blocks,
                                [r for pair in self.requests.values() for r in pair if r is not None])
        for out, uid, label_key in self.targets:
            typed, const = self.requests.get(uid, (None, None))
            found = None if typed is None else typed["type"]
            key = "selector_type" if "selector_type" in out else "type"
            out[key] = None if found is None else found["type_label"]
            if label_key is not None:
                label = None if found is None else typed["label"]
                out.update(heapgraph._label_keys(None if label is typelist.UNREAD else label,
                                                 label_key))
            if "const" in out:
                out["const"] = None if const is None else heapgraph._const_object(const)


def _chain_item(index, typing, uid, frame):
    node = index.defs.get(uid)
    item = {"uid": uid, "class_name": None if node is None else node.cls or None,
            **_label(index, node), "frame": frame,
            "frame_count": None if node is None else heapgraph._frames(node)[0]}
    if node is None:
        return item
    if node.cls == "SL__commentNode":
        item["default"] = frame == (heapgraph._int(node.kid("OF__defaultDiag")) or 0)
    values = heapgraph._case_values(node)
    if values is None:
        return item
    ranges = [fields[1:] for fields in map(heapgraph._range_fields, heapgraph._ranges(node))
              if fields[0] == frame]
    listed = node.kid(heapgraph._STRING_ARRAY)
    strings = [] if listed is None else listed.items
    positions = dict.fromkeys(p for fields in ranges for p in fields[:2]
                              if p is not None and 0 <= p < len(strings))
    item["default"] = frame == (heapgraph._int(node.kid("OF__SelectDefaultCase")) or 0)
    item["ranges"] = ranges[:heapgraph.CASE_RANGE_LIMIT]
    if len(ranges) > heapgraph.CASE_RANGE_LIMIT:
        item["ranges_truncated"] = True
    item["strings"] = [heapgraph._label_keys(strings[p], "text")
                       for p in list(positions)[:heapgraph.CASE_STRING_LIMIT]]
    if len(positions) > heapgraph.CASE_STRING_LIMIT:
        item["strings_truncated"] = True
    item["selector_type"] = None
    for term, _slot in node.terms or ():
        d = index.dcos.get(term.uid, (None, None))[1]
        if d is not None and d.cls == "SL__caseSel":
            typing.add(item, term.uid)
            break
    return item


def _head(index, typing, node, listable):
    link = node.chain
    if node.in_sequence:
        link = link[2]
    truncated = link is not None and link[3] > heapgraph.CHAIN_LIMIT
    items = []
    while link is not None and len(items) < heapgraph.CHAIN_LIMIT:
        items.append(_chain_item(index, typing, link[0], link[1]))
        link = link[2]
    default = None
    if node.cls == "SL__select":
        default = heapgraph._int(node.kid("OF__SelectDefaultCase"))
    elif node.cls == "SL__commentNode":
        default = heapgraph._int(node.kid("OF__defaultDiag"))
    return {"uid": node.uid, "at": index.at[node.index], "class_name": node.cls or None,
            "function": heapgraph._function(node), **_label(index, node), **_names(node),
            "frame_of": heapgraph._chain(node)[2],
            "chain": items[::-1], "chain_truncated": truncated,
            "case_values": heapgraph._case_values(node), "default_frame": default,
            "terminal_count": len(node.terms), "unwired": len(node.terms) - listable}


def _end(index, typing, uid, stop, via):
    if uid not in index.terms:
        return {**dict.fromkeys(_END_KEYS), **_label(index, None), **_names(None),
                **dict.fromkeys(("chain", "dco", "dco_class", "type")),
                **heapgraph._label_keys(None, "terminal_label"), "const": None, "stop": stop,
                "via": via}
    node, slot = index.owners[uid]
    dco, d = index.dcos[uid]
    chain, truncated, _ = heapgraph._chain(node)
    end = {"uid": node.uid, "at": index.at[node.index], "slot": slot,
           "class_name": node.cls or None, "function": heapgraph._function(node),
           **_label(index, node), **_names(node), "chain": chain}
    if truncated:
        end["chain_truncated"] = True
    end.update({"dco": dco, "dco_class": None if d is None else d.cls or None, "type": None,
                **heapgraph._label_keys(None, "terminal_label"), "const": None, "stop": stop,
                "via": via})
    values = heapgraph._case_values(node)
    if values is not None:
        end["case_values"] = values
        end["default_frame"] = heapgraph._int(node.kid("OF__SelectDefaultCase"))
    typing.add(end, uid, "terminal_label")
    return end


def _row(index, typing, uid):
    """`(row, listed constants)` of one terminal of the queried node."""
    node, slot = index.owners[uid]
    dco, d = index.dcos[uid]
    row = {"slot": slot, "uid": uid, "dco": dco,
           "dco_class": None if d is None else d.cls or None, "role": index.role(uid),
           "type": None, **heapgraph._label_keys(None), "const": None, **heapgraph._item_names(d)}
    typing.add(row, uid, "label")
    constants = heapgraph._constant_leaf(node, index.terms[uid]) is not None
    for direction in ("from", "to"):
        ends, cut = index.trace(uid, direction)
        shown = ends[:END_LIMIT]
        constants += sum(end in index.terms and heapgraph._constant_leaf(
            index.owners[end][0], index.terms[end]) is not None for end, _, _ in shown)
        row[direction + "_total"] = len(ends)
        row[direction + "_truncated"] = len(ends) > END_LIMIT
        row[direction + "_depth_cut"] = cut
        row[direction] = [(end, stop, via) for end, stop, via in shown]
    return row, constants


def node_object(raw, uid, at, slot, offset, limit):
    """The `diagram_node` object; raises `rsrcread.Refusal` and `_Missing`."""
    index = _Index(raw)
    if uid is not None:
        node = next((n for n in index.nodes if n.uid == uid), None)
    else:
        node = index.nodes[at] if at < len(index.nodes) else None
    if node is None:
        raise _Missing("node-not-found", "no diagram node row with this uid or ordinal")
    terms = sorted(node.terms, key=lambda pair: pair[1] or 0)
    listable = [term.uid for term, _ in terms if index.listable(term.uid)]
    if slot is None:
        selected = listable
    else:
        selected = [term.uid for term, found in terms if found == slot]
        if not selected:
            raise _Missing("slot-not-found", "the node has no terminal in this slot")

    typing = _Typing(index)
    head = _head(index, typing, node, len(listable))
    rows, listed = [], 0
    for terminal in selected[offset:offset + limit]:
        kept = len(typing.targets)
        row, constants = _row(index, typing, terminal)
        if rows and listed + constants > heapgraph.PAGE_CONSTANT_LIMIT:
            del typing.targets[kept:]
            break
        listed += constants
        rows.append(row)
    for row in rows:
        for direction in ("from", "to"):
            row[direction] = [_end(index, typing, *end) for end in row[direction]]
    typing.fill()

    following = offset + len(rows)
    return {
        "block": {k: index.block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, index.blocks),
        "function_names": dict(primnames.FUNCTION_NAMES),
        "node": head,
        "terminals_total": len(selected), "offset": offset, "limit": limit,
        "returned": len(rows), "next_offset": following if following < len(selected) else None,
        "end_limit": END_LIMIT, "depth_limit": DEPTH_LIMIT,
        "rows": rows,
    }


def operand_sources(raw, uid, pair):
    """Which traced sources are the operands once node `uid` is the function `pair`; None when
    the wires cannot be read."""
    try:
        index = _Index(raw)
    except rsrcread.Refusal:
        return None
    node = next((n for n in index.nodes if n.uid == uid), None)
    terminals = {} if node is None else {slot: term.uid for term, slot in node.terms}
    if not terminals.keys() >= set(primnames.OPERAND_SLOTS[pair]):  # a repeated or missing uid
        return None
    out = {"operand_order": primnames.OPERAND_ORDER}
    for key, slot in zip(("first", "second"), primnames.OPERAND_SLOTS[pair]):
        ends, cut = index.trace(terminals[slot], "from")
        sources = []
        for end, stop, _via in ends[:END_LIMIT]:
            source, found = index.owners[end] if end in index.terms else (None, None)
            sources.append({"uid": None if source is None else source.uid, "slot": found,
                            "class_name": None if source is None else source.cls or None,
                            "function": heapgraph._function(source), **_label(index, source),
                            "stop": stop})
        out[key] = {"slot": slot, "from": sources, "from_total": len(ends),
                    "from_truncated": len(ends) > END_LIMIT, "from_depth_cut": cut}
    return out


def read_diagram_node(command, path, expect_sha256, uid=None, at=None, slot=None, offset=0,
                      limit=DEFAULT_LIMIT):
    """Run `read-diagram-node` on the file `path`, in the check order of `read-diagram-graph`."""
    result = new_node_result(command, path)
    data, refused = heapgraph._open_checked(result, path, expect_sha256)
    if data is None:
        return refused
    try:
        result["diagram_node"] = node_object(data, uid, at, slot, offset, limit)
    except (rsrcread.Refusal, _Missing) as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "diagram node traced as computed; see limits"
    return result, EXIT_OK
