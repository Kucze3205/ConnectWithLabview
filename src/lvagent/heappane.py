"""`read-connector-pane`: the connected connector pane slots of one VI (spec 0324)."""

import hashlib
import os
import stat

from lvagent import family, heapnames, heapread, heapvalues, rsrcread, xmlread
from lvagent.heapgraph import NAME_PART, TEXT_LIMIT

DEFAULT_LIMIT = 200
MAX_LIMIT = 1000
CLASS, UID = -2, -3
SLOT, SLOT_COUNT = -6, -5

LIMITS = (
    "No LabVIEW was run. Slots, the pattern id, the slot count, labels, types and directions are "
    "the parser's reading of FPHb entries under the listed rules, checked on one family of files. "
    "A slot is not verified to be the connector index LabVIEW shows, con_id is a raw number with "
    "no geometry, and direction is bit 0 of the stored object flags, not LabVIEW's meaning. Empty "
    "slots are not listed. Default values and wiring requirement flags are not read. A label is "
    "stored text, not a verified terminal name. No behaviour is claimed.")

RULE = {
    "pane": "the first OF__conPane entry under SL__rootObject > OF__root; con_id is its "
            "OF__conId, slot_count the attribute -5 of its OF__cons",
    "slot": "one row per SL__arrayElement of OF__cons in stored order; attribute -6, else the "
            "previous slot + 1, the first 0",
    "dco": "uid of the OF__ConnectionDCO child, joined to the first SL__fPDCO with that uid",
    "label": "the OF__textRec text of the first SL__label with OF__partID 16 in the "
             "OF__partsList of the DCO's OF__ddo",
    "type": "the OF__typeDesc of the DCO joined to VCTP through DTHP as read-heap-values "
            "--types does",
    "direction": "bit 0 of OF__objFlags: set is indicator, clear is control",
    "named_types": "per flat_index of the page the stored item names of an enum or name parts of a class "
                   "refnum, and the name parts of every TypeDef (typedef_reason says why one is "
                   "missing); a byte rule, not LabVIEW's meaning; no class, library or file is claimed "
                   "to exist",
}


def _last(pairs, wanted):
    """Value of the last attribute pair with id `wanted`, or None."""
    for attr_id, value in reversed(pairs):
        if attr_id == wanted:
            return value
    return None


def _int(body, widest):
    if body is None or not 1 <= len(body) <= widest:
        return None
    return int.from_bytes(body, "big", signed=True)


def _scan_pane(h, offset, limit):
    """Walk 1: `(framing, con_id, slot_count, total rows, [slot, dco] of the page)`."""
    entries, depth_max, end = 0, 0, 4
    outer = []  # names of the last entry at depth 0 and at depth 1
    pane_open = cons_open = element_open = False
    pane_seen = cons_seen = id_seen = ref_seen = False
    con_id = slot_count = current = None
    slot, total, page = -1, 0, []
    for (index, _start, end, depth, scope, _tag, _form, name, _size, pairs,
         body) in heapread.walk(h):
        entries = index + 1
        if depth > depth_max:
            depth_max = depth
        if scope == "close":
            if depth == 2:
                pane_open = False
            elif depth == 3:
                cons_open = False
            elif depth == 4:
                element_open = False
            continue
        if depth < 2:
            del outer[depth:]
            outer.append(name)
        elif depth == 2:
            if (not pane_seen and scope == "open" and name == "OF__conPane"
                    and outer == ["SL__rootObject", "OF__root"]):
                pane_seen = pane_open = True
        elif depth == 3 and pane_open:
            if name == "OF__conId" and not id_seen:
                id_seen, con_id = True, _int(body, 4)
            elif name == "OF__cons" and not cons_seen:
                cons_seen, slot_count = True, _last(pairs, SLOT_COUNT)
                cons_open = scope == "open"
        elif depth == 4 and cons_open and name == "SL__arrayElement":
            stored = _last(pairs, SLOT)
            slot = slot + 1 if stored is None else stored
            element_open, ref_seen, current = scope == "open", False, None
            if offset <= total < offset + limit:
                current = [slot, None]
                page.append(current)
            total += 1
        elif depth == 5 and element_open and name == "OF__ConnectionDCO" and not ref_seen:
            ref_seen = True
            if current is not None:
                current[1] = _last(pairs, UID)
    framing = {"heap_bytes": len(h), "heap_sha256": hashlib.sha256(h).hexdigest(),
               "entries": entries, "end_offset": end, "max_depth": depth_max, "balanced": True}
    return framing, con_id, slot_count, total, page


class _Record:
    """What one SL__fPDCO gives a row."""
    __slots__ = ("typeid", "obj_flags", "ddo_class", "named", "text", "truncated")

    def __init__(self):
        self.typeid = self.obj_flags = self.ddo_class = self.text = self.truncated = None
        self.named = False


class _Label:
    __slots__ = ("record", "part", "text", "truncated")

    def __init__(self, record):
        self.record = record
        self.part = self.text = self.truncated = None


def _records(h, wanted):
    """Walk 2: the first SL__fPDCO of each uid in `wanted`.

    Each open entry holds its roles `(kind, target, names already seen)`; a role passes to at
    most one child per level and ends four levels down, so an entry holds at most five.
    """
    records, stack = {}, []

    def class_of(tag, pairs):
        value = _last(pairs, CLASS)
        return None if value is None else heapnames.class_name(tag, value)

    for (_index, _start, _end, _depth, scope, tag, _form, name, _size, pairs,
         body) in heapread.walk(h):
        if scope == "close":
            for kind, label, _seen in stack.pop():
                record = label.record if kind == "label" else None
                if record is not None and not record.named and label.part == NAME_PART:
                    record.named = True
                    record.text, record.truncated = label.text, label.truncated
            continue
        cls = class_of(tag, pairs) if pairs else None
        roles = []
        for kind, target, seen in stack[-1] if stack else ():
            if kind == "parts":
                if cls == "SL__label":
                    roles.append(("label", _Label(target), set()))
                continue
            if name in seen:
                continue
            seen.add(name)
            if kind == "dco":
                if name == "OF__typeDesc":
                    target.typeid = _int(body, 8)
                elif name == "OF__objFlags":
                    target.obj_flags = _int(body, 4)
                elif name == "OF__ddo":
                    target.ddo_class = cls
                    roles.append(("ddo", target, set()))
            elif kind == "ddo":
                if name == "OF__partsList":
                    roles.append(("parts", target, set()))
            elif kind == "label":
                if name == "OF__partID":
                    target.part = _int(body, 4)
                elif name == "OF__textRec":
                    roles.append(("textrec", target, set()))
            elif name == "OF__text":  # textrec
                text = b"" if body is None else body
                target.text, target.truncated = bytes(text[:TEXT_LIMIT]), len(text) > TEXT_LIMIT
        if cls == "SL__fPDCO":
            uid = _last(pairs, UID)
            if uid in wanted and uid not in records:
                records[uid] = _Record()
                roles.append(("dco", records[uid], set()))
        if scope == "open":
            stack.append(roles)
    return records


def _row(slot, dco, record):
    row = {"slot": slot, "dco": dco, "ddo_class": None, "label": None, "label_hex": None,
           "label_truncated": None, "type": None, "flat_index": None, "direction": None,
           "obj_flags": None}
    if record is None:
        return row
    row["ddo_class"] = record.ddo_class
    if record.text is not None:
        if record.text.isascii():
            row["label"] = record.text.decode("ascii")
        else:
            row["label_hex"] = record.text.hex()
        row["label_truncated"] = record.truncated
    if record.obj_flags is not None:
        row["direction"] = "indicator" if record.obj_flags & 1 else "control"
        row["obj_flags"] = record.obj_flags
    return row


def pane(raw, offset, limit):
    """The `connector_pane` object of a successful read; raises `rsrcread.Refusal`."""
    _, blocks = rsrcread.parse(raw)
    block, payload = heapread.select_block(raw, blocks, "FPHb")
    try:
        h, declared = heapread.decompress(payload, "FPHb")
        framing, con_id, slot_count, total, page = _scan_pane(h, offset, limit)
        wanted = {dco for _slot, dco in page if dco is not None}
        records = _records(h, wanted) if wanted else {}
    except heapread.Stop as stop:
        where = f" (entry_offset {stop.offset})" if stop.offset is not None else ""
        raise rsrcread.Refusal(stop.reason, f"FPHb: {stop.text}{where}")

    rows, typed = [], []
    for slot, dco in page:
        record = records.get(dco)
        row = _row(slot, dco, record)
        rows.append(row)
        if record is not None and record.typeid is not None:
            typed.append((row, {"kind": "typeid", "state": "decoded",
                                "value": {"typeid": record.typeid}}))
    types = heapvalues.attach_types(raw, blocks, [request for _, request in typed])
    for row, request in typed:
        if request["type"] is not None:
            row["type"] = request["type"]["type_label"]
            row["flat_index"] = request["type"]["flat_index"]

    following = offset + len(rows)
    return {
        "selected": "FPHb",
        "block": {k: block[k] for k in ("type", "id", "offset", "length")},
        "save_versions": rsrcread.save_versions(raw, blocks),
        "compression": {"algorithm": "zlib", "declared_size": declared,
                        "compressed_length": block["length"] - 4},
        "framing": framing,
        "rule": dict(RULE),
        "summary": {"connected": total},
        "con_id": con_id,
        "slot_count": slot_count,
        "slots": {"total_rows": total, "offset": offset, "limit": limit, "returned": len(rows),
                  "next_offset": following if following < total else None,
                  "text_limit": TEXT_LIMIT, "rows": rows},
        "named_types": types["named_types"],
    }


def new_pane_result(command, path=None):
    """The result of `read-connector-pane` with the pane limits text."""
    result = xmlread.new_result(command, path, connector_pane=True)
    result["limits"] = LIMITS
    return result


def read_connector_pane(command, path, expect_sha256, offset=0, limit=DEFAULT_LIMIT):
    """Run `read-connector-pane` on the file `path`, in the check order of `read-diagram-graph`."""
    result = new_pane_result(command, path)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return xmlread._finish(result, "path-not-regular-file",
                               "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > heapread.MAX_SIZE:
        result["size"] = st.st_size
        return xmlread._finish(result, "file-too-large",
                               f"{st.st_size} bytes exceed the {heapread.MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_rsrc_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return xmlread._finish(result, "unsupported-family",
                               f"family {fam['family']!r} is not readable as an RSRC VI")
    if result["sha256"] != expect_sha256.lower():
        return xmlread._finish(result, "original-hash",
                               f"file sha256 {result['sha256']} != expected {expect_sha256}")
    try:
        result["connector_pane"] = pane(data, offset, limit)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "connector pane listed as computed; see limits"
    return result, xmlread.EXIT_OK
