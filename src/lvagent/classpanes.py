"""`read-class-member-panes`: the connector-pane copies in a `.lvclass` (reader slice 36).

Contract: docs/product/cli.md, reading slice 36; byte rule:
docs/research/0334-reading-slice36-measurements.md. The file is opened for reading only and the
copy stored in each property is decoded in memory.
"""
import hashlib

from lvagent import classdata, heapvalues, rsrcread, typelist, typenames, xmlread

PROPERTY = "NI.ClassItem.ConnectorPane"
DEFAULT_LIMIT, MAX_LIMIT = 20, 200
MAX_LIST = 64  # typedefs and terminals of one row
FUNCTION = 0xF0
# function flags that add fields this rule does not read
REFUSED_FLAGS = 0x8000 | 0x0800
OUTPUT_BIT = 0x100
KEPT = ("locator", "member", "url", "state", "reason", "text_length", "text_utf8_sha256")
ROW_KEYS = KEPT + ("decoded_length", "variant_version", "type_count", "kind", "top", "slot_count",
                   "pattern", "typedefs", "terminals", "truncated")
# the reason of this slice for each refusal of the shared decoders
REASONS = {"private-data-encoding": "member-pane-encoding",
           "private-data-layout": "member-pane-layout"}
LIMITS = (
    "No LabVIEW was run. Each row is a copy of a member's connector pane (for a .ctl member, of the "
    "control's type) stored in the .lvclass file; it can be older than the VI itself, so read the VI "
    "to know its current pane. Decoded by a byte rule measured on save version 20.0. Names are "
    "stored strings. Only the output bit of a terminal's flags is interpreted. Default values, "
    "wiring requirements, enum items and appearance are not read.")


def new_panes_result(command, path=None):
    result = xmlread.new_result(command, path)
    result["limits"] = LIMITS
    result["member_panes"] = None
    return result


def _members(root):
    """`(locator, item, property)` of every pane property of an `Item`, in document order."""
    def children(node, locator):
        counts = {}
        for child in node:
            counts[child.tag] = n = counts.get(child.tag, 0) + 1
            yield node, child, f"{locator}/{child.tag}[{n}]"

    stack = [children(root, f"/{root.tag}")]
    while stack:
        step = next(stack[-1], None)
        if step is None:
            stack.pop()
            continue
        parent, child, locator = step
        if child.tag == "Item":
            stack.append(children(child, locator))
        elif child.tag == "Property" and child.get("Name") == PROPERTY and parent is not root:
            yield f"{locator}/text()", parent, child


def _function(payload):
    """`(slot indexes, pattern, terminal flags)` of a function descriptor payload; raises
    `typelist.Malformed` unless the payload is consumed exactly."""
    count, pos = typelist._u2p2(payload, 0, "slot count")
    slots = []
    for _ in range(count):
        index, size = typelist._u2p2(payload, pos, "slot")
        slots.append(index)
        pos += size
    fixed = pos + 4 + 4 * count + 2
    if fixed > len(payload):
        raise typelist.Malformed("the terminal flags do not fit")
    if typelist._u16(payload, pos) & REFUSED_FLAGS:
        raise typelist.Malformed("function flags with fields this rule does not read")
    pattern = typelist._u16(payload, pos + 2)
    flags = [int.from_bytes(payload[at:at + 4], "big") for at in range(pos + 4, fixed - 2, 4)]
    pos = fixed
    if typelist._u16(payload, fixed - 2):
        for _ in range(count):
            pos = payload.find(0, pos) + 1
            if not pos:
                raise typelist.Malformed("a list after the terminal flags does not end")
    if pos != len(payload):
        raise typelist.Malformed(f"{len(payload) - pos} bytes after the function payload")
    return slots, pattern, flags


def _descriptor(parsed, index):
    """`(code, typedef parts, payload)` of the descriptor `index`, of the nested one for a typedef
    whose layout fits."""
    code, _flags, payload = heapvalues._descriptor(parsed, index)
    if code == typelist.TYPEDEF:
        header, inner, reason = heapvalues._typedef(payload)
        if reason is None:
            return inner, header["name"], heapvalues._nested_payload(payload)
    return code, None, payload


def _name(parsed, index):
    label = parsed.label(index)
    return None if label is None or label is typelist.UNREAD else heapvalues._text_item(label)


def _terminal(parsed, slot, index, word):
    code, parts, payload = _descriptor(parsed, index)
    classes = heapvalues._class_names(payload) if code == 0x70 else None
    return {"slot": slot, "flat_index": index, "name": _name(parsed, index), "type_code": code,
            "type_label": typenames.label(code), "typedef": parts,
            "class_names": None if classes is None else [heapvalues._text_item(c) for c in classes],
            "direction": "indicator" if word & OUTPUT_BIT else "control", "flags": f"{word:08x}"}


def _decode(row, text, cap):
    """Fill the decoded keys of `row` from the property text, `cap` entries of each list (None:
    all); raises `rsrcread.Refusal`."""
    blob = classdata.decode(text)
    inner = classdata.inner_file(blob)
    try:
        parsed = typelist.parse_vctp(inner)
        if parsed.top_count != 1:
            raise typelist.Malformed(f"top count {parsed.top_count} is not 1")
        top = parsed.top[0]
        code, flags, payload = heapvalues._descriptor(parsed, top)
        slots, pattern, words = [], None, []
        if code == FUNCTION:
            try:
                if flags & typelist.LABEL_FLAG:
                    raise typelist.Malformed("a label on the function descriptor")
                slots, pattern, words = _function(payload)
            except typelist.Malformed as exc:
                raise rsrcread.Refusal("member-pane-function-layout", str(exc))
        if slots and max(slots) >= parsed.flat_count:
            raise typelist.Malformed(f"slot index {max(slots)} is not under the flat count "
                                     f"{parsed.flat_count}")
        typedefs = [i for i in range(parsed.flat_count)
                    if heapvalues._descriptor(parsed, i)[0] == typelist.TYPEDEF]
        connected = [(slot, index, word) for slot, (index, word) in enumerate(zip(slots, words))
                     if heapvalues._descriptor(parsed, index)[0] != 0x00]
        row.update(
            decoded_length=len(blob), variant_version=blob[:4].hex(),
            type_count=parsed.flat_count, kind="pane" if code == FUNCTION else "type",
            top={"flat_index": top, "name": _name(parsed, top),
                 "type_code": _descriptor(parsed, top)[0]},
            slot_count=len(slots) if code == FUNCTION else None, pattern=pattern,
            typedefs=[{"flat_index": i, "parts": _descriptor(parsed, i)[1]}
                      for i in typedefs[:cap]],
            terminals=[_terminal(parsed, *entry) for entry in connected[:cap]],
            truncated=cap is not None and max(len(typedefs), len(connected)) > cap)
    except typelist.Malformed as exc:
        raise rsrcread.Refusal("member-pane-type-list", str(exc))


def _row(locator, item, node, cap=MAX_LIST):
    text = node.text or ""
    row = dict.fromkeys(ROW_KEYS)
    row.update(locator=locator, member=item.get("Name"), url=item.get("URL"), state="refused",
               text_length=len(text),
               text_utf8_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest())
    if node.get("Type") != "Bin":
        row["reason"] = "member-pane-not-bin"
    elif len(text) > classdata.MAX_TEXT:
        row["reason"] = "member-pane-too-large"
    else:
        try:
            _decode(row, text, cap)
            row["state"] = "decoded"
        except rsrcread.Refusal as refusal:
            row["reason"] = REASONS.get(refusal.reason, refusal.reason)
    return row


def all_rows(root):
    """Every row of the XML `root`, its lists not cut."""
    return (_row(*member, cap=None) for member in _members(root))


def member_panes(root, offset, limit):
    """The `member_panes` object of the XML `root`."""
    total = decoded = 0
    rows = []
    for member in _members(root):
        row = _row(*member)
        if offset <= total < offset + limit:
            rows.append(row)
        total += 1
        decoded += row["state"] == "decoded"
    end = offset + len(rows)
    return {"total": total, "decoded": decoded, "refused": total - decoded, "offset": offset,
            "limit": limit, "returned": len(rows), "next_offset": end if end < total else None,
            "rows": rows}


def read_class_member_panes(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-class-member-panes` on the file `path`."""
    result = new_panes_result(command, path)
    root, refused = classdata.open_class(result, path, expect_sha256)
    if refused:
        return refused
    result["member_panes"] = member_panes(root, offset, limit)
    result["status"] = "read"
    result["message"] = ("connector-pane copies listed as stored; see limits"
                         if result["member_panes"]["total"]
                         else f"the file has no {PROPERTY} property on an item")
    return result, xmlread.EXIT_OK
