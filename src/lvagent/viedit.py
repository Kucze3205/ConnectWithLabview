"""Plan, build and verify the two offline edits of a binary `.vi`: the value of one I32
block-diagram constant and Add to Subtract. Nothing here writes; `cli.edit_vi` does.

Contract: docs/product/cli.md. BDPW rule: docs/research/0300-binary-edit-recheck.md.
"""
import hashlib
import os
import struct
import zlib
from typing import NamedTuple

from lvagent import heapnames, heapread, heapvalues, rsrcread, typelist

SET_CONSTANT, REPLACE_PRIMITIVE = "set-vi-constant", "replace-vi-primitive"
COMMANDS = (SET_CONSTANT, REPLACE_PRIMITIVE)

CONSTANT_CLASS, PRIMITIVE_CLASS = "SL__bDConstDCO", "SL__prim"
I32_TYPE_CODE = 0x03
# (primResID, primIndex of the node and of each of its three terminals)
PRIMITIVES = {"add": (1050, 103), "subtract": (1051, 104)}
SINGLE_BLOCKS = ("LVSR", "BDPW", "BDHb", "FPHb", "VCTP", "DTHP")
SEPARATE_CODE_BIT = 0x400  # of the LVSR word at byte 8
EMPTY_PASSWORD = hashlib.md5(b"").digest()

# (task, file name, original sha256, (uid, expected, new)) of benchmark/writing/vi-edit-draft-0321.md
ACCEPTED = {
    SET_CONSTANT: ("WM3-vi-i32-constant", "constant-1-separate.vi",
                   "5fb16358439de9b2b49ae3eb829bba227565ec6e86993f7b7a1a8fcdc352e6d8",
                   (118, 1, -123456)),
    REPLACE_PRIMITIVE: ("WM4-vi-primitive-replace", "add-separate.vi",
                        "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e",
                        (285, "add", "subtract")),
}


class Refusal(Exception):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


class Entry(NamedTuple):
    index: int
    offset: int
    end: int
    scope: str
    name: str
    class_name: str
    uid: int
    parent: int
    body: bytes


class Change(NamedTuple):
    tag: str
    uid: int
    offset: int
    before: bytes
    after: bytes


class Plan(NamedTuple):
    heap: bytes
    changes: list
    lvsr_version: str


def accepted_task(command, path, uid, expect, new, before_sha256):
    task, name, sha256, request = ACCEPTED[command]
    matches = (os.path.basename(path) == name and before_sha256 == sha256
               and (uid, expect, new) == request)
    return task if matches else None


def _aligned(offset):
    return (offset + 3) // 4 * 4


def _payload(raw, block):
    return raw[block["offset"]:block["offset"] + block["length"]]


def _open(raw):
    """`(container, blocks, one)` of a file the container reader covers byte for byte."""
    try:
        container, blocks = rsrcread.parse(raw)
    except rsrcread.Refusal as refusal:
        raise Refusal(refusal.reason, refusal.message)
    if container["trailing_bytes"]:
        raise Refusal("container-layout", "bytes follow the metadata section")
    end = container["data_offset"]
    bounds = [(b["offset"] - 4, b["offset"] + b["length"])
              for b in sorted(blocks, key=lambda b: b["offset"])]
    for start, stop in bounds + [(container["metadata_offset"], None)]:
        if start != _aligned(end) or any(raw[end:start]):
            raise Refusal("container-layout",
                          f"a gap or non-zero padding before offset {start} of the data section")
        end = stop
    one = {}
    for kind in SINGLE_BLOCKS:
        found = [b for b in blocks if b["type"] == kind]
        if len(found) != 1:
            raise Refusal("block-count", f"{len(found)} {kind} blocks; exactly one is handled")
        one[kind] = found[0]
    return container, blocks, one


def _heap(raw, one, kind):
    """`(heap, entries)`: the whole decompressed heap, walked to its end."""
    entries, stack = [], []
    try:
        heap, _ = heapread.decompress(_payload(raw, one[kind]), kind)
        for index, start, end, _depth, scope, tag, _form, name, _size, pairs, body in \
                heapread.walk(heap):
            if scope == "close":
                stack.pop()
                continue
            attributes = dict(pairs)
            cls = attributes.get(heapread.CLASS_ATTRIBUTE)
            entries.append(Entry(index, start, end, scope, name,
                                 None if cls is None else heapnames.class_name(tag, cls),
                                 attributes.get(heapvalues.UID), stack[-1] if stack else None,
                                 body))
            if scope == "open":
                stack.append(index)
    except heapread.Stop as stop:
        raise Refusal(stop.reason, f"{kind}: {stop.text}")
    return heap, entries


def _hashes(password, lvsr, heap):
    """hash_1 and hash_2 of BDPW for a VI without LIBN and with a zero salt."""
    one = hashlib.md5(password + lvsr + bytes(12)).digest()
    return one + hashlib.md5(one + hashlib.md5(heap[4:]).digest()).digest()


def _type_codes(raw, tag):
    """`{entry index: type code or None}` of the BDHb rows of `tag`, through the reader."""
    codes, offset = {}, 0
    try:
        while offset is not None:
            page = heapvalues.values(raw, "BDHb", tag, offset, heapread.MAX_LIMIT,
                                     types=True)["values"]
            for row in page["rows"]:
                codes[row["index"]] = (row["type"] or {}).get("type_code")
            offset = page["next_offset"]
    except rsrcread.Refusal as refusal:
        raise Refusal(refusal.reason, refusal.message)
    return codes


def _target(entries, uid, class_name):
    found = [e for e in entries if e.scope == "open" and e.uid == uid]
    if not found:
        raise Refusal("target-not-found", f"no object with uid {uid} in BDHb")
    if len(found) > 1:
        raise Refusal("target-ambiguous", f"{len(found)} objects with uid {uid} in BDHb")
    if found[0].class_name != class_name:
        raise Refusal("target-kind", f"uid {uid} is a {found[0].class_name}, not a {class_name}")
    return found[0]


def _children(entries, parent, name):
    return [e for e in entries if e.parent == parent.index and e.name == name]


def data_space_copies(raw, blocks, entries, dco):
    """TM80 data space indices that may hold a second copy of the value of the constant `dco`;
    refuses when that cannot be told. Rule: docs/research/0343-edit-string-boolean.md."""
    chosen = [b for b in blocks if b["type"] == "TM80"]
    if not chosen:
        return []

    def impossible(why):
        return Refusal("data-space-copy", f"a second copy of the value cannot be ruled out: {why}")

    if len(chosen) > 1:
        raise impossible(f"{len(chosen)} TM80 blocks")
    try:
        table = heapread.decompress(_payload(raw, chosen[0]), "TM80")[0]
        vctp = heapread.select_block(raw, blocks, "VCTP")[1]
        top = typelist.parse_vctp(heapread.decompress(vctp, "VCTP")[0]).top
        count, shift, trailing = typelist.parse_dthp(
            heapread.select_block(raw, blocks, "DTHP")[1])
        if trailing or not count:
            raise impossible("DTHP gives no index shift or has bytes left over")

        mine = set()
        for owner in [dco] + _children(entries, dco, "OF__ddo"):
            for entry in _children(entries, owner, "OF__typeDesc"):
                joined = typelist.resolve_typeid(int.from_bytes(entry.body or b"", "big"),
                                                 count, shift, top)
                if not joined["resolved"]:
                    raise impossible("a type index of the constant is out of range")
                mine.add(joined["flat_index"])
        if not mine:
            raise impossible("the constant has no type index")

        number, at = typelist._u2p2(table, 0, "TM80 count")
        first = 0
        if number:
            first, size = typelist._u2p2(table, at, "TM80 first index")
            at += size
        found = []
        for index in range(first, first + number):
            flags, size = typelist._u2p2(table, at, "TM80 flags")
            at += size
            if not 1 <= index <= len(top):
                raise impossible(f"TM80 index {index} is out of range")
            if index < shift and top[index - 1] in mine and flags & 0x2001:
                found.append(index)
        if at != len(table):
            raise impossible("TM80 has bytes left over")
    except (heapread.Stop, typelist.Malformed, rsrcread.Refusal) as error:
        raise impossible(str(error))
    return found


def _constant(raw, entries, uid, expect, new):
    """`[(entry, new body)]` for the value of the I32 constant whose dco has `uid`."""
    dco = _target(entries, uid, CONSTANT_CLASS)
    values = _children(entries, dco, "OF__ConstValue")
    if len(values) != 1:
        raise Refusal("target-kind", f"the constant has {len(values)} values; one is handled")
    value = values[0]
    code = _type_codes(raw, "OF__ConstValue").get(value.index)
    if code != I32_TYPE_CODE or value.body is None or len(value.body) != 4:
        raise Refusal("data-type", f"the constant is not a plain I32 (type code {code})")
    old = int.from_bytes(value.body, "big", signed=True)
    if old != expect:
        raise Refusal("expected-value", f"the constant holds {old}, not {expect}")
    copies = data_space_copies(raw, rsrcread.parse(raw)[1], entries, dco)
    if copies:
        raise Refusal("data-space-copy", "the value may have a second copy in the data space "
                                         f"(TM80 index {', '.join(map(str, copies))})")
    return [(value, new.to_bytes(4, "big", signed=True))]


def _primitive(raw, entries, uid, expect, new):
    """`[(entry, new body)]` for the primResID and the four primIndex of the node `uid`."""
    node = _target(entries, uid, PRIMITIVE_CLASS)
    res = _children(entries, node, "OF__primResID")
    if len(res) != 1 or res[0].body is None:
        raise Refusal("target-kind", "the node has no single primResID")
    by_index = {e.index: e for e in entries}

    def inside(entry):
        while entry.parent is not None:
            if entry.parent == node.index:
                return True
            entry = by_index[entry.parent]
        return False

    old_res, old_index = PRIMITIVES[expect]
    current = int.from_bytes(res[0].body, "big")
    if current != old_res:
        raise Refusal("expected-function",
                      f"the node has primResID {current}, not {old_res} ({expect})")
    indexes = [e for e in entries if e.name == "OF__primIndex" and inside(e)]
    terminals = {e.parent for e in indexes} - {node.index}
    if (len(indexes) != 4 or len(terminals) != 3
            or any(e.body is None or int.from_bytes(e.body, "big") != old_index for e in indexes)):
        raise Refusal("target-kind", f"the node and three terminals do not all have primIndex "
                                     f"{old_index}")
    codes = _type_codes(raw, "OF__typeDesc")
    for terminal in terminals:
        found = [codes.get(e.index) for e in _children(entries, by_index[terminal], "OF__typeDesc")]
        if found != [I32_TYPE_CODE]:
            raise Refusal("data-type", f"a terminal of the node is not a plain I32 (type codes "
                                       f"{found})")
    new_res, new_index = PRIMITIVES[new]
    return ([(res[0], new_res.to_bytes(len(res[0].body), "big"))]
            + [(e, new_index.to_bytes(len(e.body), "big")) for e in indexes])


def plan(command, raw, uid, expect, new):
    """Check the request against `raw` and return the `Plan`; raises `Refusal`."""
    if command == SET_CONSTANT:
        if not -2 ** 31 <= new < 2 ** 31:
            raise Refusal("value-range", f"{new} does not fit I32")
        if new == expect:
            raise Refusal("no-op", "the new value equals the expected value")
        if new == 0:  # the corpus stores 0 with one more 00; the heap length is not changed here
            raise Refusal("zero-value", "a new value of 0 is not handled")
    elif (expect, new) != ("add", "subtract"):
        raise Refusal("function-pair", f"only add to subtract is handled, not {expect} to {new}")

    _, blocks, one = _open(raw)
    if any(b["type"] == "LIBN" for b in blocks):
        raise Refusal("libn-block", "the VI has a LIBN block (it belongs to a library)")
    stored = _payload(raw, one["BDPW"])
    if len(stored) != 48:
        raise Refusal("integrity-block", f"BDPW has {len(stored)} bytes, not 48")
    if stored[:16] != EMPTY_PASSWORD:
        raise Refusal("password", "the VI has a password")
    lvsr = _payload(raw, one["LVSR"])
    if (len(lvsr) < 12 or not struct.unpack_from(">I", lvsr, 8)[0] & SEPARATE_CODE_BIT
            or any(b["type"] == "VICD" for b in blocks)):
        raise Refusal("compiled-code-not-separated",
                      "compiled code is not separated from the VI")
    heap, entries = _heap(raw, one, "BDHb")
    _heap(raw, one, "FPHb")
    if stored[16:] != _hashes(stored[:16], lvsr, heap):
        raise Refusal("integrity-mismatch",
                      "the BDPW rule does not reproduce the stored hashes (salt or unknown rule)")

    target = _constant if command == SET_CONSTANT else _primitive
    edits = sorted(target(raw, entries, uid, expect, new), key=lambda edit: edit[0].offset)
    by_index = {e.index: e for e in entries}
    out, changes = bytearray(heap), []
    for entry, body in edits:
        out[entry.end - len(body):entry.end] = body
        owner = by_index[entry.parent]
        while owner.uid is None:
            owner = by_index[owner.parent]
        changes.append(Change(entry.name, owner.uid, entry.offset, entry.body, body))
    return Plan(bytes(out), changes, lvsr[:4].hex())


def _offset_fields(raw, metadata):
    """Absolute position of the data offset field of every resource table entry."""
    base = metadata + 52
    for i in range(struct.unpack_from(">I", raw, base)[0] + 1):
        _, minus1, table = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
        for entry in range(minus1 + 1):
            yield base + table + entry * 20 + 12


def build(raw, planned):
    """The whole output file: the new BDHb, moved offsets and the BDPW hashes."""
    container, _, one = _open(raw)
    start, metadata = container["data_offset"], container["metadata_offset"]
    location = one["BDHb"]["offset"] - 4
    old_end = _aligned(one["BDHb"]["offset"] + one["BDHb"]["length"])
    payload = struct.pack(">I", len(planned.heap)) + zlib.compress(planned.heap, 6)
    block = struct.pack(">I", len(payload)) + payload
    block += bytes(_aligned(len(block)) - len(block))
    delta = len(block) - (old_end - location)

    out = bytearray(raw[:location] + block + raw[old_end:])
    for header in (0, metadata + delta):
        struct.pack_into(">I", out, header + 16, metadata + delta)
        struct.pack_into(">I", out, header + 28, container["data_size"] + delta)
    for position in _offset_fields(raw, metadata):
        relative = struct.unpack_from(">I", raw, position)[0]
        if start + relative > location:
            struct.pack_into(">I", out, position + delta, relative + delta)

    _, _, moved = _open(bytes(out))
    at = moved["BDPW"]["offset"]
    out[at + 16:at + 48] = _hashes(bytes(out[at:at + 16]), _payload(out, moved["LVSR"]),
                                   planned.heap)
    return bytes(out)


def _without_offsets(raw, container):
    """Header and metadata section with every field a moved block may change blanked."""
    metadata = container["metadata_offset"]
    out = bytearray(raw[metadata:metadata + container["metadata_size"]])
    for position in _offset_fields(raw, metadata):
        out[position - metadata:position - metadata + 4] = bytes(4)
    out[16:20] = out[28:32] = bytes(4)
    return bytes(out)


def verify(original, written, planned):
    """Named checks of `written` against `original` and the plan."""
    names = ("reads_whole", "metadata_unchanged_but_offsets", "block_order_unchanged",
             "other_blocks_unchanged", "save_version_unchanged", "heap_as_planned",
             "integrity_hashes_reproduce")
    try:
        before_container, before, _ = _open(original)
        after_container, after, one = _open(written)
        heap, _entries = _heap(written, one, "BDHb")
        order = lambda blocks: [(b["type"], b["id"])
                                for b in sorted(blocks, key=lambda b: b["offset"])]
        kept = lambda raw, blocks, kinds: [(b["type"], b["id"], _payload(raw, b))
                                           for b in blocks if b["type"] in kinds]
        others = {b["type"] for b in before + after} - {"BDHb", "BDPW"}
        stored = _payload(written, one["BDPW"])
        lvsr = _payload(written, one["LVSR"])
        values = (
            True,
            _without_offsets(original, before_container) == _without_offsets(written,
                                                                            after_container),
            order(before) == order(after),
            kept(original, before, others) == kept(written, after, others),
            kept(original, before, ("LVSR", "vers")) == kept(written, after, ("LVSR", "vers")),
            heap == planned.heap,
            stored == EMPTY_PASSWORD + _hashes(stored[:16], lvsr, heap),
        )
    except Refusal:
        values = (False,) * len(names)
    return dict(zip(names, values))


def change_list(command, planned):
    """The change list of `## Change-list format` for this edit; nothing native is claimed."""
    changes = [{"tag": c.tag, "original": {"uid": c.uid, "offset": c.offset},
                "output": {"uid": c.uid, "offset": c.offset}} for c in planned.changes]
    last = ("whether the stored bounds of the constant clip the new number"
            if command == SET_CONSTANT else
            "whether LabVIEW accepts the kept object ids, clumpNum and firstNodeIdx after "
            "this replacement")
    return {"changes": changes + [{"block": "BDHb"}, {"block": "BDPW"}],
            "native": {"load": "not-verified", "run": "not-verified"},
            "unverified": [
                "LabVIEW load: broken Run arrow, conversion, repair or save prompts",
                "Run result", "save version LabVIEW reports, save and re-open",
                "whether LabVIEW checks the kept LVSR hash fields, RTSG and HIST", last]}
