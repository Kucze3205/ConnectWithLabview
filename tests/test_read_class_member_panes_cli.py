"""`read-class-member-panes` (reader slice 36: the connector-pane copies in a class file).

Contract C: docs/research/0334-reading-slice36-measurements.md. Expected values come from C's
`## Test values`, from test-side packing of built files and from a test-side parse of one corpus
class, never from the output of the command under test. Built-file tests never skip; the corpus
class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import json
import os
import pathlib
import struct
import tempfile
import unittest
import xml.etree.ElementTree as ET

import rsrc_support as rsrc
import test_read_type_list_cases as tl
from test_read_class_private_data_cli import container, encode, lvclass
from test_read_heap_typedef_cli import typedef

COMMAND = "read-class-member-panes"
PROPERTY = "NI.ClassItem.ConnectorPane"
KEYS = ["total", "decoded", "refused", "offset", "limit", "returned", "next_offset", "rows"]
ROW_KEYS = ["locator", "member", "url", "state", "reason", "text_length", "text_utf8_sha256",
            "decoded_length", "variant_version", "type_count", "kind", "top", "slot_count",
            "pattern", "typedefs", "terminals", "truncated"]
TERMINAL_KEYS = ["slot", "flat_index", "name", "type_code", "type_label", "typedef",
                 "class_names", "direction", "flags"]
KEPT = ROW_KEYS[:ROW_KEYS.index("text_utf8_sha256") + 1]
ME = ["Actor Framework.lvlib", "Message Enqueuer.lvclass"]

# C `## Test values` 6, decoded bytes.
EMPTY_PANE = bytes.fromhex(
    "20008000000000020005000500000c00400001ffffffff00000001000100000024000000020004000000"
    "1800f000020000000002000008000000000000000000000001000100000000")
TYPEDEF_PANE = bytes.fromhex(
    "20008000000000020005000500000c00400001ffffffff00000001000100000046000000030004000000"
    "2200f10000000000000002074c2e6c766c696205542e63746c000c401600000000001800f00002000100"
    "0002000008000009000000000000000001000200000000")


def u32(value):
    return struct.pack(">I", value)


def function(slots, flags=None, fflags=0x200, pattern=8, thrall=0, tail=b"", label=None):
    flags = [0] * len(slots) if flags is None else flags
    payload = (tl.u2p2(len(slots)) + b"".join(map(tl.u2p2, slots))
               + struct.pack(">HH", fflags, pattern) + b"".join(map(u32, flags))
               + struct.pack(">H", thrall) + tail)
    if label is None:
        return tl.desc(0xF0, payload=payload)
    return tl.desc(0xF0, 0x40, payload + bytes([len(label)]) + label)


def boolean(name):
    data = bytes([len(name)]) + name
    return tl.desc(0x21, 0x40, data + bytes(len(data) & 1))


def pane(descs, top=None):
    return container(tl.vctp_data(descs, [len(descs) - 1] if top is None else top))


def cprop(text, kind="Bin", name=PROPERTY):
    escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<Property Name="{name}" Type="{kind}">{escaped}</Property>'


def item(name, body, url=None, kind="VI"):
    url = "" if url is None else f' URL="{url}"'
    return f'<Item Name="{name}" Type="{kind}"{url}>{body}</Item>'


def one(blob):
    return lvclass(item("A.vi", cprop(encode(blob)), "../A.vi"))


class Run:
    def write(self, raw, name="Built.lvclass"):
        if not hasattr(self, "dir"):
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.dir = pathlib.Path(tmp.name)
        path = self.dir / name
        path.write_bytes(raw)
        return path

    def run_path(self, path, *extra, sha=None, code=0, reason=None):
        sha = sha or rsrc.sha256_bytes(pathlib.Path(path).read_bytes())
        got, out, _ = rsrc.run_checked(
            self, [COMMAND, str(path), "--expect-sha256", sha, *extra], inputs=[path])
        result = json.loads(out)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(list(result)[-1], "member_panes")
        self.assertEqual(result["values"], [])
        self.assertEqual(result["command"], COMMAND)
        if reason is None:
            self.assertEqual(result["status"], "read")
            self.assertEqual(list(result["member_panes"]), KEYS)
            for row in result["member_panes"]["rows"]:
                self.assertEqual(list(row), ROW_KEYS)
                for terminal in row["terminals"] or []:
                    self.assertEqual(list(terminal), TERMINAL_KEYS)
        else:
            self.assertIsNone(result["member_panes"])
        return result

    def panes(self, raw, *extra):
        return self.run_path(self.write(raw), *extra)["member_panes"]

    def row(self, raw):
        panes = self.panes(raw)
        self.assertEqual(panes["total"], 1)
        return panes["rows"][0]

    def refused(self, raw, reason):
        panes = self.panes(raw)
        self.assertEqual((panes["total"], panes["decoded"], panes["refused"]), (1, 0, 1))
        row = panes["rows"][0]
        self.assertEqual((row["state"], row["reason"]), ("refused", reason))
        self.assertEqual([k for k in ROW_KEYS if row[k] is not None and k not in KEPT], [])
        return row


def text(value):
    return {"length": len(value), "text": value}


def texts(values):
    return None if values is None else [text(v) for v in values]


class BuiltPaneTests(Run, unittest.TestCase):
    def test_empty_pane(self):
        self.assertEqual(len(EMPTY_PANE), 73)
        stored = encode(EMPTY_PANE)
        row = self.row(one(EMPTY_PANE))
        self.assertEqual(row, {
            "locator": "/LVClass/Item[1]/Property[1]/text()", "member": "A.vi", "url": "../A.vi",
            "state": "decoded", "reason": None, "text_length": len(stored),
            "text_utf8_sha256": rsrc.sha256_bytes(stored.encode()), "decoded_length": 73,
            "variant_version": "20008000", "type_count": 2, "kind": "pane",
            "top": {"flat_index": 1, "name": None, "type_code": 0xF0}, "slot_count": 2,
            "pattern": 8, "typedefs": [], "terminals": [], "truncated": False})

    def test_typedef_terminal(self):
        self.assertEqual(len(TYPEDEF_PANE), 107)
        row = self.row(one(TYPEDEF_PANE))
        self.assertEqual((row["slot_count"], row["type_count"], row["top"]["flat_index"]), (2, 3, 2))
        parts = texts(["L.lvlib", "T.ctl"])
        self.assertEqual(row["typedefs"], [{"flat_index": 1, "parts": parts}])
        self.assertEqual(row["terminals"], [{
            "slot": 0, "flat_index": 1, "name": None, "type_code": 22,
            "type_label": row["terminals"][0]["type_label"], "typedef": parts,
            "class_names": None, "direction": "indicator", "flags": "00000900"}])

    def test_refused_values(self):
        self.refused(one(EMPTY_PANE[:-1]), "member-pane-layout")
        self.refused(one(EMPTY_PANE + b"\0"), "member-pane-layout")
        bad = "a" + encode(EMPTY_PANE)[1:]
        self.refused(lvclass(item("A.vi", cprop(bad))), "member-pane-encoding")
        row = self.refused(lvclass(item("A.vi", cprop(encode(EMPTY_PANE), "String"))),
                           "member-pane-not-bin")
        self.assertEqual(row["text_length"], len(encode(EMPTY_PANE)))
        self.assertIsNone(row["url"])

    def test_too_large(self):
        self.refused(lvclass(item("A.vi", cprop("!" * (4 * 1024 * 1024 + 1)))),
                     "member-pane-too-large")

    def test_type_list_refusals(self):
        descs = [boolean(b"a"), function([0, 0xFFFF & 7])]
        self.refused(one(pane(descs)), "member-pane-type-list")  # slot index not under n
        good = [boolean(b"a"), function([0])]
        self.refused(one(pane(good, top=[0, 1])), "member-pane-type-list")  # top count 2
        self.refused(one(container(tl.vctp_data(good, [1]) + b"\0")), "member-pane-type-list")

    def test_function_layout_refusals(self):
        for bad in (function([0], fflags=0x8200), function([0], fflags=0x0A00),
                    function([0], label=b"f"), function([0], tail=b"\0"),
                    tl.desc(0xF0, payload=tl.u2p2(5))):
            self.refused(one(pane([boolean(b"a"), bad])), "member-pane-function-layout")

    def test_thrall_lists_are_skipped(self):
        descs = [boolean(b"a"), tl.desc(0x00), function([0, 1], [0x100, 0], thrall=0x0D,
                                                        tail=b"\x01\x02\0\0")]
        row = self.row(one(pane(descs)))
        self.assertEqual(row["slot_count"], 2)
        self.assertEqual([(t["slot"], t["name"], t["direction"]) for t in row["terminals"]],
                         [(0, text("a"), "indicator")])

    def test_type_copy_and_typedef_below_the_top(self):
        descs = [typedef([b"C.lvclass", b"D.ctl"]),
                 tl.desc(0x50, 0x40, tl.u2p2(1) + tl.u2p2(0) + b"\x01K")]
        row = self.row(one(pane(descs)))
        self.assertEqual((row["kind"], row["slot_count"], row["pattern"], row["terminals"]),
                         ("type", None, None, []))
        self.assertEqual(row["top"], {"flat_index": 1, "name": text("K"), "type_code": 0x50})
        self.assertEqual(row["typedefs"],
                         [{"flat_index": 0, "parts": texts(["C.lvclass", "D.ctl"])}])

    def test_bad_typedef_layout_has_null_parts(self):
        row = self.row(one(pane([tl.desc(0xF1, 0, bytes(4)), function([0])])))
        self.assertEqual(row["typedefs"], [{"flat_index": 0, "parts": None}])
        self.assertIsNone(row["terminals"][0]["typedef"])

    def test_caps(self):
        descs = [typedef([b"D.ctl"]) for _ in range(65)] + [function(list(range(65)))]
        row = self.row(one(pane(descs)))
        self.assertEqual((len(row["typedefs"]), len(row["terminals"]), row["truncated"]),
                         (64, 64, True))
        self.assertEqual(row["slot_count"], 65)

    def test_locators_order_and_paging(self):
        value = encode(EMPTY_PANE)
        raw = lvclass(
            cprop(value),  # not on an Item: no row
            item("P", '<Property Name="x" Type="Str">y</Property>', kind="Parent"),
            item("Folder", item("B.vi", cprop(value) + cprop("!"), "../B.vi"), kind="Folder"),
            item("C.vi", cprop(value), "../C&amp;.vi"))
        panes = self.panes(raw)
        self.assertEqual((panes["total"], panes["decoded"], panes["refused"]), (3, 2, 1))
        self.assertEqual((panes["offset"], panes["limit"], panes["returned"],
                          panes["next_offset"]), (0, 20, 3, None))
        self.assertEqual([r["locator"] for r in panes["rows"]], [
            "/LVClass/Item[2]/Item[1]/Property[1]/text()",
            "/LVClass/Item[2]/Item[1]/Property[2]/text()",
            "/LVClass/Item[3]/Property[1]/text()"])
        self.assertEqual([(r["member"], r["url"]) for r in panes["rows"]],
                         [("B.vi", "../B.vi"), ("B.vi", "../B.vi"), ("C.vi", "../C&.vi")])
        page = self.panes(raw, "--offset", "1", "--limit", "1")
        self.assertEqual((page["total"], page["decoded"], page["refused"], page["returned"],
                          page["next_offset"]), (3, 2, 1, 1, 2))
        self.assertEqual(page["rows"], panes["rows"][1:2])
        self.assertEqual(self.panes(raw, "--offset", "9")["rows"], [])

    def test_no_property(self):
        result = self.run_path(self.write(lvclass()))
        self.assertEqual(result["member_panes"]["total"], 0)
        self.assertIn(PROPERTY, result["message"])
        self.assertIn("No LabVIEW was run", result["limits"])

    def test_whole_command_refusals(self):
        path = self.write(one(EMPTY_PANE))
        self.run_path(path, sha="0" * 64, code=2, reason="original-hash")
        self.run_path(path, "--limit", "201", code=1, reason="usage")
        self.run_path(self.write(b"<LVClass", "Bad.lvclass"), code=2, reason="not-well-formed")
        self.run_path(self.write(lvclass(attributes=""), "NoVersion.lvclass"), code=2,
                      reason="unknown-save-version")
        self.run_path(self.write(one(EMPTY_PANE), "Built.lvlib"), code=3,
                      reason="unsupported-family")


# ---- a parse of the corpus bytes that shares no code with the product ----

def own_bytes(stored):
    bits = "".join(f"{ord(c) - 0x21:06b}" for c in stored)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits) // 8 * 8, 8))


def own_u2p2(data, pos):
    if data[pos] & 0x80:
        return struct.unpack_from(">I", data, pos)[0] & 0x7FFFFFFF, pos + 4
    return struct.unpack_from(">H", data, pos)[0], pos + 2


def own_strings(data, pos, count):
    out = []
    for _ in range(count):
        out.append(data[pos + 1:pos + 1 + data[pos]].decode("ascii"))
        pos += 1 + data[pos]
    return out, pos


def own_descriptors(inner):
    pos, descs = 4, []
    for _ in range(struct.unpack_from(">I", inner)[0]):
        size, at = own_u2p2(inner, pos)
        descs.append((inner[at], inner[at + 1], inner[at + 2:pos + size]))
        pos += size
    top_count, pos = own_u2p2(inner, pos)
    top, pos = own_u2p2(inner, pos)
    assert (top_count, pos) == (1, len(inner))
    return descs, top


def own_typedef(payload):
    """`(parts, inner flags, inner code, inner payload)` of a 0xF1 payload."""
    parts, pos = own_strings(payload, 8, struct.unpack_from(">I", payload, 4)[0])
    _size, at = own_u2p2(payload, pos)
    return parts, payload[at], payload[at + 1], payload[at + 2:]


def own_pane(stored):
    """The function descriptor of a copy: slot count, pattern, typedefs and connected terminals."""
    blob = own_bytes(stored)
    descs, top = own_descriptors(blob[33:33 + struct.unpack_from(">I", blob, 29)[0]])
    payload = descs[top][2]
    n, pos = own_u2p2(payload, 0)
    slots = []
    for _ in range(n):
        index, pos = own_u2p2(payload, pos)
        slots.append(index)
    pattern = struct.unpack_from(">H", payload, pos + 2)[0]
    flags = struct.unpack_from(f">{n}I", payload, pos + 4)
    terminals = []
    for slot, (index, word) in enumerate(zip(slots, flags)):
        desc_flags, code, body = descs[index]
        if code == 0:
            continue
        parts = None
        if code == 0xF1:
            parts, desc_flags, code, body = own_typedef(body)
        classes = None
        if code == 0x70 and body[:2] == b"\x00\x1e":
            block = body[5:5 + body[4]]
            classes, at = [], 0
            while block[at]:
                names, at = own_strings(block, at, 1)
                classes += names
        terminals.append((slot, index, code, "indicator" if word & 0x100 else "control",
                          f"{word:08x}", parts, classes, desc_flags, body))
    typedefs = [(i, own_typedef(d[2])[0]) for i, d in enumerate(descs) if d[1] == 0xF1]
    return n, pattern, top, len(descs), typedefs, terminals


class CorpusPaneTests(Run, unittest.TestCase):
    """C `## Test values` 1-5; `AF` is `Core/ActorFramework/`."""

    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework" / "Core" / "ActorFramework"

    def case(self, path, sha, total, member, n, length, text_sha, decoded, types):
        panes = self.run_path(self.root / path, sha=sha)["member_panes"]
        self.assertEqual((panes["total"], panes["decoded"], panes["refused"]), (total, total, 0))
        row, = [r for r in panes["rows"] if r["member"] == member]
        self.assertEqual((row["locator"], row["text_length"], row["text_utf8_sha256"][:16],
                          row["decoded_length"], row["type_count"], row["truncated"]),
                         (f"/LVClass/Item[{n}]/Property[1]/text()", length, text_sha, decoded,
                          types, False))
        return row

    def assert_pane(self, row, top, slots, pattern, typedefs, terminals):
        self.assertEqual((row["kind"], row["top"]["flat_index"], row["top"]["type_code"],
                          row["slot_count"], row["pattern"]), ("pane", top, 0xF0, slots, pattern))
        self.assertEqual(row["typedefs"],
                         [{"flat_index": i, "parts": texts(p)} for i, p in typedefs])
        self.assertEqual(
            [(t["slot"], t["flat_index"], t["name"], t["type_code"], t["direction"], t["flags"],
              t["typedef"], t["class_names"]) for t in row["terminals"]],
            [(s, f, text(name), code, direction, flags, texts(td), texts(cls))
             for s, f, name, code, direction, flags, td, cls in terminals])

    def test_1_missed_file(self):
        row = self.case("Inspection API/Ping msg/Ping Msg.lvclass",
                        "b7f1dbb1aae9974c424193a1f8020d30567bcd4172c1795455d341a1d7762432", 3,
                        "Send Ping.vi", 3, 838, "ad2f3e4a791f36be", 628, 14)
        td = ME + ["Message Priority.ctl"]
        out, inp = "indicator", "control"
        self.assert_pane(row, 13, 12, 120, [(9, td)], [
            (0, 3, "error out", 80, out, "00000d08", None, None),
            (1, 4, "delay in seconds", 10, out, "00000900", None, None),
            (2, 5, "timed out?", 33, out, "00000900", None, None),
            (3, 6, "Message Enqueuer out", 112, out, "00000d0b", None, ME),
            (4, 7, "actor quit before receiving ping?", 33, out, "00000900", None, None),
            (7, 9, "Message Priority (Normal)", 22, inp, "00000800", td, None),
            (8, 10, "error in (no error)", 80, inp, "00000a00", None, None),
            (9, 11, "timeout in ms (5000)", 3, inp, "00000800", None, None),
            (11, 12, "Message Enqueuer", 112, inp, "00001000", None, ME)])

    def test_2_control_member_type_copy(self):
        row = self.case(
            "Message Priority Queue/Message Priority Queue.lvclass",
            "b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b", 7,
            "DVR Contents.ctl", 2, 438, "103e6f00d3dad6ad", 328, 8)
        self.assertEqual((row["kind"], row["slot_count"], row["pattern"], row["terminals"]),
                         ("type", None, None, []))
        self.assertEqual(row["top"], {"flat_index": 7, "name": text("Priority Queue Internals"),
                                      "type_code": 80})
        self.assertEqual(row["typedefs"], [
            {"flat_index": i, "parts": texts(p)} for i, p in (
                (0, ["Priority Queue.lvclass", "Data.ctl"]), (3, ["Data.ctl"]),
                (7, ["Priority Queue.lvclass", "DVR Contents.ctl"]))])

    def test_3_no_typedef(self):
        row = self.case("Actor/Actor.lvclass",
                        "65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e", 25,
                        "Count Actors.vi", 5, 199, "e683c77d7a684728", 149, 3)
        self.assert_pane(row, 2, 12, 120, [],
                         [(10, 1, "Increment?", 33, "control", "00001000", None, None)])

    def test_4_out_of_date_copy(self):
        row = self.case("Message Enqueuer/Message Enqueuer.lvclass",
                        "e4f792df4694156191e80b07f7582bb145c922a89a80bbc750d9894a69e1e7c3", 5,
                        "Message Priority.ctl", 5, 112, "4639e5d44bfe56c9", 84, 1)
        self.assertEqual((row["kind"], row["typedefs"], row["terminals"]), ("type", [], []))
        self.assertEqual(row["top"], {"flat_index": 0, "name": text("Queue Priority"),
                                      "type_code": 22})

    def test_5_smallest_pane(self):
        row = self.case("LastAck/Last Ack.lvclass",
                        "91b74a2aee9846b39a109b48d0044bd4b7ff3b24889e83458cf7f6dc8e565e87", 5,
                        "Read Error Report.vi", 7, 259, "9722702f312a7f85", 194, 6)
        self.assert_pane(row, 5, 2, 8, [], [
            (0, 3, "error report", 80, "indicator", "00000900", None, None),
            (1, 4, "Last Ack", 112, "control", "00001000", None,
             ["Actor Framework.lvlib", "Last Ack.lvclass"])])

    def test_one_file_against_a_separate_parse(self):
        path = self.root / "Inspection API/Ping msg/Ping Msg.lvclass"
        stored = [p.text for p in ET.parse(path).getroot().iter("Property")
                  if p.get("Name") == PROPERTY]
        rows = self.run_path(path)["member_panes"]["rows"]
        self.assertEqual((len(rows), len(stored)), (3, 3))
        for row, value in zip(rows, stored):
            n, pattern, top, types, typedefs, terminals = own_pane(value)
            self.assertEqual((row["slot_count"], row["pattern"], row["top"]["flat_index"],
                              row["type_count"]), (n, pattern, top, types))
            self.assertEqual(row["typedefs"],
                             [{"flat_index": i, "parts": texts(p)} for i, p in typedefs])
            self.assertEqual(
                [(t["slot"], t["flat_index"], t["type_code"], t["direction"], t["flags"],
                  t["typedef"], t["class_names"]) for t in row["terminals"]],
                [(s, f, code, d, w, texts(td), texts(cls))
                 for s, f, code, d, w, td, cls, _, _ in terminals])
            for terminal, (*_, desc_flags, body) in zip(row["terminals"], terminals):
                name = terminal["name"]["text"].encode()
                self.assertTrue(desc_flags & 0x40)
                stored_name = bytes([len(name)]) + name
                self.assertTrue(body.endswith(stored_name + bytes(len(stored_name) & 1)))


if __name__ == "__main__":
    unittest.main()
