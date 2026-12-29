"""`lvagent read-diagram-graph`: the block diagram nodes of a binary VI with their terminals.

Contract: docs/product/cli.md (reading slices 24 and 30). Spec: docs/research/0321-reading-slice24-spec.md.
Read-only and stdlib only. One pass over `heapread.walk` per heap (`BDHb`, `FPHb`) keeps the
entries the rules name; each open entry inherits its nearest diagram and frame list, so no row
walks to the root. This is the parser's reading of byte rules, not LabVIEW's meaning.
"""
import hashlib
import json
import os
import stat

from lvagent import (family, heapnames, heapread, heapvalues, heapwires, primnames, rsrcread,
                     typelist, xmlread)

EXIT_OK = xmlread.EXIT_OK
DEFAULT_LIMIT = heapread.DEFAULT_LIMIT
MAX_LIMIT = heapread.MAX_LIMIT
HEAPS = ("BDHb",)
CLASS, UID = -2, -3
TERMINAL_LIMIT = 64
PEER_LIMIT = 16
TEXT_LIMIT = 256
LABEL_LIMIT = 128  # bytes of a terminal label
NAME_PART = 16  # OF__partID of the name label of a front panel object
TEXT_WINDOW = 4096  # bytes of a VI description or diagram comment per call (`--texts`)
PAGE_TEXT_LIMIT = 16384  # comment window bytes on one `--texts` page
FRAME_LIMIT = 64
CHAIN_LIMIT = 32
PAGE_TERMINAL_LIMIT = 4000
PAGE_CONSTANT_LIMIT = 64
CONST_JSON_LIMIT = 8192
ITEM_NAME_LIMIT = 8
PAGE_ITEM_NAME_LIMIT = 512
CASE_RANGE_LIMIT = 64
CASE_STRING_LIMIT = 64
PAGE_CASE_VALUE_LIMIT = 512  # listed case ranges plus listed case strings

LIMITS = (
    "No LabVIEW was run. Nodes, terminals, diagrams, frames and peers are the parser's reading of "
    "heap entries under the listed rules, checked on one family of files. A node is not given a "
    "callee name, function.name is looked up from two stored numbers in a table made from labels "
    "of one LabVIEW version and an authoring record (not read from this file, not checked in "
    "LabVIEW), a slot is not a "
    "verified connector index, and source and sink come "
    "from the listed order of a signal, not from LabVIEW's meaning of wire direction. A label is "
    "stored text, not a verified callee or terminal name; a terminal label is the one stored in "
    "the terminal's VCTP type descriptor, the stored name of a type, which for a subVI terminal "
    "normally but not always equals the callee's terminal name. Frame values, default frames, tunnel modes and paired "
    "registers are unverified. No execution order or behaviour is claimed, except "
    "function_names.operand_order. Node, method, XNode and "
    "item names are stored bytes, not what LabVIEW displays; XNode text is read for Error Ring only.")
RULE = {
    "node": "a classed array element of a diagram's zPlaneList or nodeList, or of a sequenceList, "
            "that owns a termList or sequenceList or is a label; and every front panel terminal",
    "order": "rows in the order the termList of each node opens; a node without one, and a front "
             "panel terminal, at its own entry",
    "diagram": "the uid of the nearest enclosing diagram; chain lists structure uid and frame "
               "position, outermost first",
    "terminal": "a term or fPTerm entry of a node's termList; the slot is its position there",
    "signal": "the first listed terminal of a signal's first termList is called the source, the "
              "others sinks",
    "type": "the typeDesc of the terminal's DCO, or for a terminal of an sRN node that of the DCO "
            "named by its OF__innerLpTunDCO when that one has a typeDesc, joined to VCTP through "
            "DTHP as read-heap-values --types does",
    "constant": "the ConstValue of a bDConstDCO held inline by a terminal of an sRN node",
    "label": "stored text, ASCII as a string, otherwise hex; the first 256 bytes; of a front panel "
             "terminal the first SL__label with OF__partID 16 in the OF__partsList of the DCO's OF__ddo, "
             "null without one; of a terminal the label stored in the VCTP type descriptor of its "
             "flat_index (the nested one of a typedef), the first 128 bytes, at an offset computed "
             "from the type code: for a constant it matched the heap name label in the corpus, for "
             "a subVI terminal it normally, not always, equals the callee's terminal name",
    "case_values": "of an SL__select, from OF__SelectRangeArray32, or 64 when that is empty: "
                   "ranges are [frame, start, end, start_type, end_type] as stored, frame a "
                   "position in frames; for a string selector start and end are positions in "
                   "strings; range types are not interpreted; a frame without a range is the "
                   "default, default_frame null reading as 0",
    "tunnel": "of an SL__lpTun DCO: type is OF__TunnelType as stored, null when absent; 1 was "
              "auto-indexing in every corpus case, 2 is not named; conditional is "
              "OF__IsConditional",
    "reading": "a byte rule fitted on one family of files, not LabVIEW's meaning",
}

_RANGE_ARRAYS = ("OF__SelectRangeArray32", "OF__SelectRangeArray64")
_STRING_ARRAY = "OF__SelectStringArray"
_RANGE_FIELDS = ("OF__diagramIdx", "OF__start", "OF__end", "OF__startRangeType",
                 "OF__endRangeType")
_LISTS = frozenset(("OF__termList", "OF__diagramList", "OF__sequenceList", "OF__propList",
                    _STRING_ARRAY, *_RANGE_ARRAYS))
_WANTED = _LISTS | frozenset((
    "OF__textRec", "OF__text", "OF__label", "OF__selString", "OF__dco", "OF__i", "OF__rsrDCO",
    "OF__mate", "OF__typeDesc", "OF__dIdx", "OF__SelectDefaultCase", "OF__defaultDiag",
    "OF__ConstValue", "OF__ddo", "OF__partsList", "OF__partID", "OF__innerLpTunDCO",
    "OF__nodeName", "OF__methName", "OF__displayName", "OF__StateData", "OF__PropItemName",
    "OF__TunnelType", "OF__IsConditional", "OF__primResID", "OF__primIndex", *_RANGE_FIELDS))


class _Entry:
    """One kept entry; `kids` holds the first direct child per wanted name."""
    __slots__ = ("index", "offset", "name", "cls", "uid", "body", "size", "kids", "items", "count",
                 "diag", "chain", "step", "in_sequence", "terms")

    def kid(self, name):
        return None if self.kids is None else self.kids.get(name)

    def add_kid(self, key, child):
        if self.kids is None:
            self.kids = {}
        self.kids.setdefault(key, child)


def _last(pairs, wanted):
    """Value of the last attribute pair with id `wanted`, or None."""
    for attr_id, value in reversed(pairs):
        if attr_id == wanted:
            return value
    return None


def _collect(h):
    """`(definitions by uid, candidate nodes, terminals, signals, framing counters)` of `h`.

    A chain is `None` or `(owner uid, position, outer chain, length)`.
    """
    defs, cands, terminals, signals = {}, [], [], []
    stack = []
    count, depth_max, end = 0, 0, 4
    for (index, start, end, depth, scope, tag, _form, name, size, pairs, body) in heapread.walk(h):
        count = index + 1
        if depth > depth_max:
            depth_max = depth
        if scope == "close":
            e = stack.pop()
            # A label is chosen at its close, when its OF__partID child has been read.
            if (e.cls == "SL__label" and stack and stack[-1].name == "OF__partsList"
                    and _int(e.kid("OF__partID")) == NAME_PART):
                stack[-1].add_kid("name label", e)
            continue
        parent = stack[-1] if stack else None
        cls = uid = None
        position = 0
        if pairs:
            value = _last(pairs, CLASS)
            uid = _last(pairs, UID)
            if value is not None:
                # an unknown class is still classed
                cls = heapnames.class_name(tag, value) or ""
        wanted = parent is not None and name in _WANTED
        if parent is not None:
            position = parent.count
            parent.count += 1
        if scope == "leaf" and not wanted and cls is None:
            if parent is not None and parent.items is not None:
                if parent.name == "OF__sequenceList":
                    parent.items.append(None)
                elif parent.name == "OF__propList" or parent.name in _RANGE_ARRAYS:
                    if name == "SL__arrayElement":
                        parent.items.append(None)
                elif parent.name == _STRING_ARRAY:
                    if name == "SL__arrayElement":
                        parent.items.append(bytes(body or b""))
                elif parent.name == "OF__diagramList" or uid is not None:
                    parent.items.append(uid)
            continue
        e = _Entry()
        e.index, e.offset, e.name, e.cls, e.uid, e.body = index, start, name, cls, uid, body
        e.size = size
        e.kids = e.terms = e.diag = e.chain = e.step = None
        e.items = [] if name in _LISTS else None
        e.count = 0
        e.in_sequence = False
        if parent is not None:
            e.diag = parent.uid if parent.cls == "SL__diag" else parent.diag
            e.chain = parent.chain
            if parent.step is not None:
                length = 1 if parent.chain is None else parent.chain[3] + 1
                e.chain = (parent.step, position, parent.chain, length)
                e.in_sequence = parent.name == "OF__sequenceList"
            if wanted:
                parent.add_kid(name, e)
            if parent.name == "OF__diagramList":
                parent.items.append(uid)
                if cls == "SL__diag":
                    parent.add_kid("diag class", e)
            elif (parent.name == "OF__sequenceList"
                  or ((parent.name == "OF__propList" or parent.name in _RANGE_ARRAYS)
                      and name == "SL__arrayElement")):
                parent.items.append(e)
            elif parent.name == _STRING_ARRAY and name == "SL__arrayElement":
                parent.items.append(bytes(body or b"") if scope == "leaf" else None)
            elif parent.name == "OF__termList" and scope == "leaf" and uid is not None:
                parent.items.append(uid)
            if (name == "OF__sequenceList"
                    or (name == "OF__diagramList" and parent.cls != "SL__sequenceFrame")):
                e.step = "?" if parent.uid is None else parent.uid
        if cls is not None and uid is not None:
            defs.setdefault(uid, e)
        if scope != "open":
            continue
        if cls is not None and name == "SL__arrayElement":
            listed = parent is not None and (
                parent.name == "OF__sequenceList"
                or (parent.name in ("OF__zPlaneList", "OF__nodeList") and len(stack) >= 2
                    and stack[-2].cls == "SL__diag"))
            if listed or (cls == "SL__fPTerm" and uid is not None):
                cands.append(e)
            if cls in ("SL__term", "SL__fPTerm") and uid is not None:
                if cls == "SL__fPTerm":
                    terminals.append((e, e, None))
                elif parent is not None and parent.name == "OF__termList" and len(stack) >= 2:
                    terminals.append((e, stack[-2], position))
                else:
                    terminals.append((e, None, None))
            if cls == "SL__signal":
                signals.append(e)
        stack.append(e)
    framing = {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
               "entries": count, "end_offset": end, "max_depth": depth_max, "balanced": True}
    return defs, cands, terminals, signals, framing


def _is_node(e):
    return ((e.cls == "SL__fPTerm" and e.uid is not None) or e.cls == "SL__label"
            or e.kid("OF__termList") is not None or e.kid("OF__sequenceList") is not None)


def _order(e):
    terms = e.kid("OF__termList")
    return e.index if terms is None or e.cls == "SL__fPTerm" else terms.index


def _uid_of(e):
    return None if e is None else e.uid


def _int(e, widest=4):
    if e is None or e.body is None or not 1 <= len(e.body) <= widest:
        return None
    return int.from_bytes(e.body, "big", signed=True)


def _function(node):
    """The `function` value of a node: null unless it is an `SL__prim`."""
    if node is None or node.cls != "SL__prim":
        return None
    index = node.kid("OF__primIndex")
    pair = _int(node.kid("OF__primResID")), _int(index)
    # an unreadable primIndex is not the absent one of the (1113, None) row
    name = None if index is not None and pair[1] is None else primnames.NAMES.get(pair)
    slots = primnames.OPERAND_SLOTS.get(pair)
    return {"primResID": pair[0], "primIndex": pair[1], "name": name,
            "operand_slots": None if slots is None else list(slots)}


def _text(e, key):
    """The keys `key`, `key_hex`, `key_truncated` of the text of the entry `e`."""
    rec = None if e is None else e.kid("OF__textRec")
    return _stored(None if rec is None else rec.kid("OF__text"), key)


def _body(leaf):
    """The body of the entry `leaf`, empty without one; None without the entry."""
    return None if leaf is None else leaf.body or b""


def _stored(leaf, key):
    return _bytes_keys(_body(leaf), key)


def _bytes_keys(body, key):
    """The keys `key`, `key_hex`, `key_truncated` of the stored bytes `body`."""
    if body is None:
        return {key: None, key + "_hex": None, key + "_truncated": None}
    head = bytes(body[:TEXT_LIMIT])
    ascii_text = head.isascii()
    return {key: head.decode("ascii") if ascii_text else None,
            key + "_hex": None if ascii_text else head.hex(),
            key + "_truncated": len(body) > TEXT_LIMIT}


def _label_keys(label, key="label", limit=LABEL_LIMIT, start=0):
    """The keys `key`, `key_hex`, `key_bytes`, `key_truncated` of the window of `limit` bytes at
    `start` of the stored bytes `label`, all None without one."""
    if label is None:
        return dict.fromkeys((key, key + "_hex", key + "_bytes", key + "_truncated"))
    head = bytes(label[start:start + limit])
    ascii_text = head.isascii()
    return {key: head.decode("ascii") if ascii_text else None,
            key + "_hex": None if ascii_text else head.hex(),
            key + "_bytes": len(label), key + "_truncated": len(label) > start + limit}


def _second_string(blob):
    """The second of the two u32-length strings opening `blob`, None when they do not fit."""
    end = 0
    for _ in range(2):
        start = end + 4
        if start > len(blob):
            return None
        end = start + int.from_bytes(blob[end:start], "big")
        if end > len(blob):
            return None
    return blob[start:end]


def _names(node):
    """The row keys of the stored node, method and XNode names."""
    xnode = node.cls == "SL__xNode"
    display = node.kid("OF__displayName") if xnode else None
    state = _body(node.kid("OF__StateData")) if xnode else None
    ring = display is not None and display.body == b"Error Ring"
    text = _second_string(state) if ring and state is not None else None
    return {**_stored(node.kid("OF__nodeName"), "node_name"),
            **_stored(node.kid("OF__methName"), "method_name"),
            **_stored(display, "xnode_name"), **_bytes_keys(text, "xnode_text"),
            "xnode_state_bytes": None if state is None else len(state)}


def _item_names(d):
    """The terminal keys of the property item names of the DCO definition `d`."""
    listed = None if d is None else d.kid("OF__propList")
    if listed is None:
        return {"item_name_count": None, "item_names": None, "item_names_truncated": None}
    count = len(listed.items)
    names = [_stored(None if element is None else element.kid("OF__PropItemName"), "name")
             for element in listed.items[:ITEM_NAME_LIMIT]]
    return {"item_name_count": count, "item_names": names,
            "item_names_truncated": count > ITEM_NAME_LIMIT}


def _ranges(node):
    """The range elements of a case structure, from the first range array that has any."""
    arrays = (node.kid(name) for name in _RANGE_ARRAYS)
    return next((array.items for array in arrays if array is not None and array.items), [])


def _range_fields(element):
    """`[frame, start, end, start_type, end_type]` of a range element, as stored."""
    return [_int(element.kid(name), 8)
            if element is not None and element.cls == "SL__SelectorRange" else None
            for name in _RANGE_FIELDS]


def _case_values(node):
    """The row key `case_values`, None unless `node` is a case structure with a range array."""
    arrays = [node.kid(name) for name in _RANGE_ARRAYS]
    if node.cls != "SL__select" or all(array is None for array in arrays):
        return None
    ranges = _ranges(node)
    listed = node.kid(_STRING_ARRAY)
    strings = [] if listed is None else listed.items
    return {"range_count": len(ranges),
            "ranges": [_range_fields(element) for element in ranges[:CASE_RANGE_LIMIT]],
            "ranges_truncated": len(ranges) > CASE_RANGE_LIMIT,
            "string_count": len(strings),
            "strings": [_label_keys(body, "text") for body in strings[:CASE_STRING_LIMIT]],
            "strings_truncated": len(strings) > CASE_STRING_LIMIT}


def _tunnel(d):
    """The terminal key `tunnel` of the DCO definition `d`, None unless it is a loop tunnel."""
    if d is None or d.cls != "SL__lpTun":
        return None
    flag = d.kid("OF__IsConditional")
    # a Boolean held by the size code of a header without a body
    conditional = False if flag is None else {7: True, 0: False}.get(flag.size)
    return {"type": _int(d.kid("OF__TunnelType")), "conditional": conditional}


def _dco(term, defs, fp_defs):
    """`(uid, definition)` of the DCO of a terminal, each None when not found."""
    dco = _uid_of(term.kid("OF__dco"))
    found = fp_defs if term.cls == "SL__fPTerm" else defs
    return dco, None if dco is None else found.get(dco)


def _constant_leaf(node, term):
    """The `OF__ConstValue` entry of a constant terminal, or None."""
    if node.cls != "SL__sRN":
        return None
    dco = term.kid("OF__dco")
    if dco is None or dco.cls != "SL__bDConstDCO":
        return None
    return dco.kid("OF__ConstValue")


def _type_id(node, d, defs):
    """The type id of a terminal of `node` whose DCO is `d`."""
    if node.cls == "SL__sRN":  # the inner side of a structure tunnel
        inner = defs.get(_uid_of(d.kid("OF__innerLpTunDCO")))
        found = None if inner is None else _int(inner.kid("OF__typeDesc"), 8)
        if found is not None:
            return found
    return _int(d.kid("OF__typeDesc"), 8)


def _frames(node):
    """`(frame_count, frames)` of a node, both None for a node without frames."""
    diagrams, sequence = node.kid("OF__diagramList"), node.kid("OF__sequenceList")
    if diagrams is not None and node.cls != "SL__sequenceFrame":
        return len(diagrams.items), diagrams.items[:FRAME_LIMIT]
    if sequence is None:
        return None, None
    frames = []
    for child in sequence.items[:FRAME_LIMIT]:
        inner = None if child is None else child.kid("OF__diagramList")
        frames.append(_uid_of(None if inner is None else inner.kid("diag class")))
    return len(sequence.items), frames


def _chain(node):
    """`(chain, chain_truncated, frame_of)` of a node."""
    link, frame_of = node.chain, None
    if node.in_sequence:
        frame_of = f"{link[0]}.{link[1]}"
        link = link[2]
    truncated = link is not None and link[3] > CHAIN_LIMIT
    parts = []
    while link is not None and len(parts) < CHAIN_LIMIT:
        parts.append(f"{link[0]}.{link[1]}")
        link = link[2]
    return "/".join(reversed(parts)), truncated, frame_of


def _label_leaf(node, fp_defs):
    """The OF__text entry of the label of a node, or None."""
    if node.cls == "SL__fPTerm":
        d = fp_defs.get(_uid_of(node.kid("OF__dco")))
        ddo = None if d is None else d.kid("OF__ddo")
        parts = None if ddo is None else ddo.kid("OF__partsList")
        label = None if parts is None else parts.kid("name label")
    else:
        label = node if node.cls == "SL__label" else node.kid("OF__label")
    rec = None if label is None else label.kid("OF__textRec")
    return None if rec is None else rec.kid("OF__text")


def _row(ordinal, node, fp_defs, case_values):
    chain, truncated, frame_of = _chain(node)
    frame_count, frames = _frames(node)
    default = None
    if node.cls == "SL__select":
        default = _int(node.kid("OF__SelectDefaultCase"))
    elif node.cls == "SL__commentNode":
        default = _int(node.kid("OF__defaultDiag"))
    label = _stored(_label_leaf(node, fp_defs), "label")
    selector = _text(None if node.cls == "SL__fPTerm" else node.kid("OF__selString"),
                     "selector_text")
    return {"node": ordinal, "index": node.index, "offset": node.offset, "uid": node.uid,
            "class_name": node.cls or None, "function": _function(node), "diagram": node.diag,
            "chain": chain,
            "chain_truncated": truncated, "frame_of": frame_of, "frame_count": frame_count,
            "frames": frames, "shown_frame": _int(node.kid("OF__dIdx")),
            "default_frame": default, "case_values": case_values, **label, **selector, **_names(node),
            "terminal_count": len(node.terms),
            "terminals_truncated": len(node.terms) > TERMINAL_LIMIT, "terminals": []}


def _description(raw, blocks, start):
    """`vi_description`: the text of the first `STRG` block, nulls when absent or unusable."""
    found = [b for b in blocks if b["type"] == "STRG"]
    offset = body = None
    if found:
        payload = raw[found[0]["offset"]:found[0]["offset"] + found[0]["length"]]
        size = int.from_bytes(payload[:4], "big")
        if len(payload) >= 4 and size <= len(payload) - 4:
            offset, body = found[0]["offset"] + 4, payload[4:4 + size]
    return {"strg_blocks": len(found), "offset": offset,
            **_label_keys(body, "text", TEXT_WINDOW, start)}


def _comments(nodes, offset, limit, start):
    """The page of the `SL__label` entries of the ordered `nodes`."""
    found = [(ordinal, e) for ordinal, e in enumerate(nodes) if e.cls == "SL__label"]
    entries, listed = [], 0
    for ordinal, node in found[offset:offset + limit]:
        rec = node.kid("OF__textRec")
        body = _body(None if rec is None else rec.kid("OF__text"))
        window = 0 if body is None else len(body[start:start + TEXT_WINDOW])
        if entries and listed + window > PAGE_TEXT_LIMIT:
            break
        listed += window
        entries.append({"node": ordinal, "uid": node.uid, "diagram": node.diag,
                        **_label_keys(body, "text", TEXT_WINDOW, start)})
    following = offset + len(entries)
    return {"total_comments": len(found), "offset": offset, "limit": limit,
            "returned": len(entries),
            "next_offset": following if following < len(found) else None, "entries": entries}


def _const_request(leaf, typeid):
    """The `attach_types` request of the OF__ConstValue entry `leaf`."""
    body = leaf.body
    request = {"kind": "const", "state": "decoded",
               "_body": bytes(body) if body is not None
               and len(body) <= heapvalues.CLUSTER_KEEP else None}
    if typeid is not None:
        request["_td"] = typeid
    return request


def _const_object(request):
    """The `const` object of a request that `attach_types` has answered."""
    found = request["type"]
    if found is None:
        const = {"value": None, "reason": "type-unresolved"}
    else:
        const = {"value": found["reading"], "reason": found["reading_reason"]}
        if "typedef" in found:
            const["typedef"] = found["typedef"]
    if len(json.dumps(const, separators=(",", ":"))) > CONST_JSON_LIMIT:
        const = {"value": None, "reason": "reading-too-long"}
    return const


def _heaps(raw, heap):
    """`(blocks, {name: (block, declared size, collected)})` of `heap` and FPHb; raises
    `rsrcread.Refusal`."""
    _, blocks = rsrcread.parse(raw)
    read = {}
    for name in (heap, "FPHb"):
        block, payload = heapread.select_block(raw, blocks, name)
        try:
            h, declared = heapread.decompress(payload, name)
            read[name] = (block, declared, _collect(h))
        except heapread.Stop as stop:
            where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
            raise rsrcread.Refusal(stop.reason, f"{name}: {stop.text}{where}")
    return blocks, read


def _wire_index(cands, terminals, signals):
    """`(nodes, owners, uses, counts)`: the nodes in row order with their `terms`, the owner and
    slot of each terminal uid, the first signal of each, and the three counts of the summary."""
    nodes = sorted((e for e in cands if _is_node(e)), key=_order)
    for node in nodes:
        node.terms = []
    owners = {}  # terminal uid -> (owner or None, slot)
    unowned = duplicates = 0
    for term, owner, slot in terminals:
        if term.uid in owners:
            duplicates += 1
        elif owner is None or owner.terms is None:
            owners[term.uid] = (None, None)
            unowned += 1
        else:
            owners[term.uid] = (owner, slot)
            owner.terms.append((term, slot))

    uses = {}  # terminal uid -> (signal ordinal, refs, position)
    unresolved = 0
    for ordinal, signal in enumerate(signals):
        listed = signal.kid("OF__termList")
        refs = [] if listed is None else listed.items
        for position, uid in enumerate(refs):
            uses.setdefault(uid, (ordinal, refs, position))
            if uid not in owners:
                unresolved += 1
    return nodes, owners, uses, {"unowned_terminals": unowned, "unresolved_refs": unresolved,
                                 "duplicate_term_uids": duplicates}


def graph(raw, heap, offset, limit, texts=False, text_offset=0):
    """The `diagram_graph` object of a successful read; raises `rsrcread.Refusal`. With `texts`
    it holds the VI description and the diagram comments instead of the node listing."""
    blocks, read = _heaps(raw, heap)
    block, declared, (defs, cands, terminals, signals, framing) = read[heap]
    fp_block, _, (fp_defs, *_rest) = read["FPHb"]

    selected = {k: block[k] for k in ("type", "id", "offset", "length")}
    compression = {"algorithm": "zlib", "declared_size": declared,
                   "compressed_length": block["length"] - 4}
    if texts:
        nodes = sorted((e for e in cands if _is_node(e)), key=_order)
        return {"selected": heap, "block": selected, "compression": compression,
                "text_offset": text_offset, "text_limit": TEXT_WINDOW,
                "page_text_limit": PAGE_TEXT_LIMIT,
                "vi_description": _description(raw, blocks, text_offset),
                "comments": _comments(nodes, offset, limit, text_offset)}
    nodes, owners, uses, counts = _wire_index(cands, terminals, signals)

    def peer(uid):
        owner, slot = owners.get(uid, (None, None))
        return [None, None] if owner is None else [owner.uid, slot]

    rows, typed, constants = [], [], []  # the requests for attach_types with their targets
    listed_terminals = listed_constants = listed_names = listed_values = 0
    for ordinal in range(offset, len(nodes)):
        if len(rows) >= limit:
            break
        node = nodes[ordinal]
        shown = node.terms[:TERMINAL_LIMIT]
        found = sum(_constant_leaf(node, term) is not None for term, _slot in shown)
        dcos = [_dco(term, defs, fp_defs) for term, _slot in shown]
        items = [_item_names(d) for _uid, d in dcos]
        named = sum(len(item["item_names"] or ()) for item in items)
        case_values = _case_values(node)
        valued = 0 if case_values is None else (len(case_values["ranges"])
                                               + len(case_values["strings"]))
        if rows and (listed_terminals + len(shown) > PAGE_TERMINAL_LIMIT
                     or listed_constants + found > PAGE_CONSTANT_LIMIT
                     or listed_names + named > PAGE_ITEM_NAME_LIMIT
                     or listed_values + valued > PAGE_CASE_VALUE_LIMIT):
            break
        listed_terminals += len(shown)
        listed_constants += found
        listed_names += named
        listed_values += valued
        row = _row(ordinal, node, fp_defs, case_values)
        for (term, slot), (dco, d), item in zip(shown, dcos, items):
            front = term.cls == "SL__fPTerm"
            dco_class = None if d is None else d.cls or None
            i = pair = typeid = None
            if d is not None:
                typeid = _type_id(node, d, defs)
                if not front:
                    if dco_class == "SL__nmxDCO":
                        i = _int(d.kid("OF__i"))
                    pair = _uid_of(d.kid("OF__rsrDCO"))
                    if pair is None:
                        pair = _uid_of(d.kid("OF__mate"))
            use = uses.get(term.uid)
            signal_ordinal = role = None
            count, peers = 0, []
            if use is not None:
                signal_ordinal, refs, position = use
                if position == 0:
                    role, count = "source", len(refs) - 1
                    peers = [peer(uid) for uid in refs[1:PEER_LIMIT + 1]]
                else:
                    role, count, peers = "sink", 1, [peer(refs[0])]
            out = {"slot": slot, "uid": term.uid, "dco": dco, "dco_class": dco_class,
                   "tunnel": _tunnel(d), **item,
                   "type": None, "flat_index": None, **_label_keys(None), "const": None, "i": i, "pair": pair,
                   "signal": signal_ordinal, "role": role, "peer_count": count, "peers": peers}
            row["terminals"].append(out)
            if typeid is not None:
                typed.append((out, {"kind": "typeid", "state": "decoded",
                                    "value": {"typeid": typeid}, "_label": True}))
            leaf = _constant_leaf(node, term)
            if leaf is not None:
                constants.append((out, _const_request(leaf, typeid)))
        rows.append(row)

    types = heapvalues.attach_types(raw, blocks, [r for _, r in typed + constants])
    labels_unread = 0
    for out, request in typed:
        if request["type"] is not None:
            out["type"] = request["type"]["type_label"]
            out["flat_index"] = request["type"]["flat_index"]
            if request["label"] is typelist.UNREAD:
                labels_unread += 1
            else:
                out.update(_label_keys(request["label"]))
    for out, request in constants:
        out["const"] = _const_object(request)

    total = len(nodes)
    following = offset + len(rows)
    return {
        "selected": heap,
        "block": selected,
        "front_panel_block": {k: fp_block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": compression,
        "framing": framing,
        "names": {"source": heapnames.SOURCE, "source_file": heapnames.SOURCE_FILE,
                  "source_sha256": heapnames.SOURCE_SHA256, "note": heapwires.NAMES_NOTE},
        "types": types,
        "rule": dict(RULE),
        "function_names": dict(primnames.FUNCTION_NAMES),
        "summary": {"nodes": total, "terminals": len(owners), "signals": len(signals), **counts},
        "nodes": {"total_nodes": total, "offset": offset, "limit": limit, "returned": len(rows),
                  "next_offset": following if following < total else None,
                  "terminal_limit": TERMINAL_LIMIT, "peer_limit": PEER_LIMIT,
                  "text_limit": TEXT_LIMIT, "label_limit": LABEL_LIMIT,
                  "labels_unread": labels_unread, "frame_limit": FRAME_LIMIT,
                  "chain_limit": CHAIN_LIMIT, "page_terminal_limit": PAGE_TERMINAL_LIMIT,
                  "page_constant_limit": PAGE_CONSTANT_LIMIT, "item_name_limit": ITEM_NAME_LIMIT,
                  "page_item_name_limit": PAGE_ITEM_NAME_LIMIT,
                  "case_range_limit": CASE_RANGE_LIMIT, "case_string_limit": CASE_STRING_LIMIT,
                  "page_case_value_limit": PAGE_CASE_VALUE_LIMIT, "nodes": rows},
    }


def new_graph_result(command, path=None):
    """The result of `read-diagram-graph` with the graph limits text."""
    result = xmlread.new_result(command, path, diagram_graph=True)
    result["limits"] = LIMITS
    return result


def read_diagram_graph(command, path, heap, expect_sha256, offset=0, limit=DEFAULT_LIMIT,
                       texts=False, text_offset=0):
    """Run `read-diagram-graph` on the file `path`; see the check order of the spec."""
    result = new_graph_result(command, path)
    data, refused = _open_checked(result, path, expect_sha256)
    if data is None:
        return refused
    try:
        result["diagram_graph"] = graph(data, heap, offset, limit, texts, text_offset)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "diagram graph listed as computed; see limits"
    return result, EXIT_OK


def _open_checked(result, path, expect_sha256):
    """`(data, None)` of a readable file with the expected hash, else `(None, refusal)`; fills
    `sha256`, `size`, `family` and `gap` of `result`."""
    try:
        st = os.lstat(path)
    except OSError as exc:
        return None, xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return None, xmlread._finish(result, "path-not-regular-file",
                               "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > heapread.MAX_SIZE:
        result["size"] = st.st_size
        return None, xmlread._finish(result, "file-too-large",
                               f"{st.st_size} bytes exceed the {heapread.MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_rsrc_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return None, xmlread._finish(result, "unsupported-family",
                               f"family {fam['family']!r} is not readable as an RSRC VI")
    if result["sha256"] != expect_sha256.lower():
        return None, xmlread._finish(result, "original-hash",
                               f"file sha256 {result['sha256']} != expected {expect_sha256}")
    return data, None
