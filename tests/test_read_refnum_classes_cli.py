"""`types.refnum_classes`: the class of a control refnum (reading slice 31).

Contract: docs/research/0330-reading-slice31-measurements.md (`## Layout rule`, `## Choice`, `## Test values`).
Expected values come from that file (the name table is parsed from its `## Coverage`), from test-side `struct`
packing and from this file's own parse of the file bytes, never from the output of the command under test. The
corpus classes skip as a whole without `LABVIEW_ENVIRONMENT`; the built ones never skip. No LabVIEW was run.
"""
import os
import pathlib
import re
import struct
import unittest
import zlib

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
import test_read_diagram_graph_cli as graphs
import test_read_heap_constants_cli as base
import test_read_heap_typedef_cli as typedefs
from lvagent import heapvalues

REPO = hs.REPO
CONTRACT = REPO / "docs" / "research" / "0330-reading-slice31-measurements.md"
SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"
NOTE = ("class_name is the node_name that property and invoke nodes of one measured corpus store beside this "
        "class_code; not a list from LabVIEW")


def refnum(hexes):
    return base.desc(0x70, payload=bytes.fromhex(hexes))


def typedef_refnum(hexes):
    return typedefs.typedef([b"T.ctl"], tail=typedefs.nested(0x70, bytes.fromhex(hexes), flags=0))


def table(*rows, total=None):
    total = len(rows) if total is None else total
    return {"total": total, "truncated": total > len(rows),
            "rows": [{"flat_index": f, "class_code": c, "class_name": n} for f, c, n in rows]}


def coverage():
    """`[(code, name)]` of the contract's `## Coverage` table."""
    text = CONTRACT.read_text(encoding="utf-8")
    section = text[text.index("## Coverage"):text.index("## Choice")]
    return [(int(c, 16), n) for c, n in re.findall(r"^\| (0x[0-9a-f]+) \| (\w+) \|", section, re.M)]


class Built(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def build(self, descs, bd):
        raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), bd, "BDHb")
        data = base.vctp_data(descs, list(range(len(descs))))
        return hs.rebuild(raw, {("VCTP", 0): base.vctp_block(data), ("DTHP", 0): base.dthp(len(descs), 1)})

    def types(self, descs, flats=None):
        """`heap_values.types` of one typeid row per item of `flats` (default: one per descriptor)."""
        flats = range(len(descs)) if flats is None else flats
        bd = hs.forest(*[base.dco(base.td_leaf(bytes([flat + 1]))) for flat in flats])
        path = self.write("synthetic.vi", self.build(descs, bd))
        code, result = hs.read_values(path, "BDHb", None, "--types", "--tag", "OF__typeDesc")
        self.assertEqual(code, 0, result["message"])
        return result["heap_values"]["types"]

    def write(self, name, raw):
        path = self.work / name
        path.write_bytes(raw)
        return path

    def test_b1_the_synthetic_payloads(self):
        cases = [("00080000004a0000", 74, "ProjectItem"), ("000800018000000f004a0000", 74, "ProjectItem"),
                 ("00080000ffff0000", 65535, None), ("00080000", None, None), ("00080002000f", None, None),
                 ("0008000000", None, None), ("0008", None, None)]
        descs = [refnum(payload) for payload, _c, _n in cases] + [typedef_refnum("00080000004a0000")]
        want = [(flat, c, n) for flat, (_p, c, n) in enumerate(cases)] + [(len(cases), 74, "ProjectItem")]
        self.assertEqual(self.types(descs)["refnum_classes"], table(*want))

    def test_b2_no_row_for_other_descriptors(self):
        short_typedef = base.desc(0xF1, payload=bytes(4))
        descs = [refnum("001e0000004a0000"), base.desc(0x21), short_typedef, refnum("00"), refnum("")]
        self.assertEqual(self.types(descs)["refnum_classes"], table())

    def test_b3_distinct_flats_in_ascending_order(self):
        descs = [refnum("00080000004a0000"), refnum("0008000000550000")]
        self.assertEqual(self.types(descs, [1, 0, 1, 0])["refnum_classes"],
                         table((0, 74, "ProjectItem"), (1, 85, "LVClassLibrary")))

    def test_b4_the_table_of_the_contract(self):
        pairs = coverage()
        self.assertEqual((len(pairs), dict(pairs)[8]), (35, "Bool"))
        descs = [refnum("00080000%04x0000" % code) for code, _n in pairs]
        self.assertEqual(self.types(descs)["refnum_classes"],
                         table(*[(flat, code, name) for flat, (code, name) in enumerate(pairs)]))

    def test_b5_the_cap(self):
        for count in (64, 65):
            got = self.types([refnum("0008000000010000")] * count)["refnum_classes"]
            self.assertEqual(got, table(*[(flat, 1, "App") for flat in range(64)], total=count))

    def test_b6_keys_note_and_sentences(self):
        types = self.types([refnum("00080000004a0000")])
        self.assertEqual(list(types)[-2:], ["named_types", "refnum_classes"])
        self.assertEqual(list(types["refnum_classes"]), ["total", "truncated", "rows"])
        self.assertEqual(list(types["refnum_classes"]["rows"][0]), ["flat_index", "class_code", "class_name"])
        self.assertEqual(types["notes"].count(NOTE), 1)
        self.assertNotEqual(types["notes"][-1], NOTE)
        for sentence in (heapvalues.TYPES_LIMITS, heapvalues.CONST_LIMITS, " ".join(types["notes"][:3])):
            self.assertIn("class code", sentence)

    def test_b7_the_terminals_and_constants_of_a_diagram_graph(self):
        obj, lst, term = graphs.obj, graphs.lst, graphs.term
        dco = obj(98, 12, graphs.s8(283, 1), tag=48)
        bd = graphs.top(n=[obj(29, 60, lst(268, term(11, dco), graphs.const(61, 62)))])
        raw = hs.with_heap(self.build([refnum("00080000005f0000")], bd), graphs.s_fp(), "FPHb")
        code, result = hs.graph_of_bytes(self, raw)
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(result["diagram_graph"]["types"]["refnum_classes"], table((0, 95, "TargetItem")))


class WorkedVIs(unittest.TestCase):
    """The five test values of the contract."""

    MAKER = "Providers/MessageMakerProvider/_Message Maker/_support/"

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / "actor-framework"

    def check(self, name, sha, offset, *rows):
        page = [] if offset is None else ["--offset", str(offset), "--limit", "1"]
        code, result = hs.read_graph(self.root / name, "BDHb", sha, *page)
        self.assertEqual(code, 0, result["message"])
        graph = result["diagram_graph"]
        self.assertEqual(graph["types"]["refnum_classes"], table(*rows))
        return graph

    def terminals(self, graph, uid):
        found = [t for node in graph["nodes"]["nodes"] for t in node["terminals"] if t["uid"] == uid]
        self.assertEqual(len(found), 1, uid)
        return found[0]

    def test_v1_the_default_page(self):
        graph = self.check(self.MAKER + "Check if Message Exists.vi",
                           "dab376bc4dc45cdeb970ae32753577880e2e1dc4bc25c470b2f24f7a09e7ed18", None,
                           (7, 95, "TargetItem"), (10, 80, "Library"), (24, 74, "ProjectItem"),
                           (25, 85, "LVClassLibrary"), (60, 85, "LVClassLibrary"))
        self.assertEqual([self.terminals(graph, uid)["flat_index"] for uid in (682, 685, 123, 126)],
                         [24, 24, 25, 25])

    def test_v2_an_invoke_node(self):
        graph = self.check("Providers/ActorMessageMaker/Support/Create Message Classes for Actor.vi",
                           "12f19d3f0b1ef78fffa8c5e67091845c723641a458f27aaf6133fe87ca0094c3", 13,
                           (20, 80, "Library"))
        self.assertEqual(self.terminals(graph, 384)["flat_index"], 20)

    def test_v3_a_labelled_target(self):
        graph = self.check("Providers/ActorMessageMaker/Item_OnPopupMenu.vi",
                           "6e0894d6b1f984077f0783f0dfcfe73fabeedef4e3402239b5bdebc65ecb50da", 12,
                           (54, 95, "TargetItem"))
        self.assertEqual(self.terminals(graph, 1144)["flat_index"], 54)

    def test_v4_an_unknown_code(self):
        graph = self.check(self.MAKER + "Add Abstract Message Attribute.vi",
                           "b276b5f7b43f0574f8999ec682dfd18b86aa6816de6e4fe512bdfb92928a6d7d", 0,
                           (21, 102, "LVClassControl"), (34, 3, None))
        self.assertEqual(self.terminals(graph, 2435)["flat_index"], 34)

    def test_v5_one_client_type(self):
        graph = self.check("Core/ActorFramework/Actor/Count Actors.vi",
                           "aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27", 19,
                           (16, 8, "Bool"))
        self.assertEqual(self.terminals(graph, 663)["flat_index"], 16)


def vctp_of(raw):
    """The decompressed VCTP block, found by walking the RSRC tables here."""
    meta, data = struct.unpack_from(">I", raw, 16)[0], struct.unpack_from(">I", raw, 24)[0]
    types = meta + struct.unpack_from(">I", raw, meta + 44)[0]
    for k in range(struct.unpack_from(">I", raw, types)[0] + 1):
        name, _count, offset = struct.unpack_from(">4sII", raw, types + 4 + 12 * k)
        if name == b"VCTP":
            start = data + struct.unpack_from(">I", raw, types + offset + 12)[0]
            size = struct.unpack_from(">I", raw, start)[0]
            return zlib.decompress(raw[start + 8:start + 4 + size])
    return None


def number(data, pos):
    """`(value, width)` of a u2 field, u4 when the high bit is set."""
    if data[pos] & 0x80:
        return struct.unpack_from(">I", data, pos)[0] & 0x7FFFFFFF, 4
    return struct.unpack_from(">H", data, pos)[0], 2


def class_codes(raw):
    """`{flat index: class code}` of the control refnum descriptors, by the layout rule."""
    data, found, pos = vctp_of(raw), {}, 4
    for flat in range(struct.unpack_from(">I", data, 0)[0]):
        size, width = number(data, pos)
        code, payload = data[pos + width + 1], data[pos + width + 2:pos + size]
        pos += size
        if code == 0xF1:
            at = 8
            for _ in range(struct.unpack_from(">I", payload, 4)[0]):
                at += 1 + payload[at]
            width = number(payload, at)[1]
            code, payload = payload[at + width + 1], payload[at + width + 2:]
        if code != 0x70 or payload[:2] != b"\x00\x08":
            continue
        count, at = number(payload, 2)
        at += 2
        for _ in range(count):
            at += number(payload, at)[1]
        found[flat] = struct.unpack_from(">H", payload, at)[0]
    return found


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.files = rsrc.cache_vi_files()["actor-framework"]

    def test_k1_the_class_codes_agree_with_a_separate_parse(self):
        names, rows = dict(coverage()), 0
        for path in self.files:
            code, result = hs.read_values(path, "BDHb", None, "--types", "--tag", "OF__typeDesc",
                                          "--limit", "1000")
            self.assertEqual(code, 0, (path.name, result["message"]))
            values = result["heap_values"]
            flats = {r["type"]["flat_index"] for r in values["values"]["rows"] if r["type"]}
            codes = class_codes(path.read_bytes())
            want = [(flat, codes[flat], names.get(codes[flat])) for flat in sorted(flats & set(codes))]
            self.assertEqual(values["types"]["refnum_classes"], table(*want[:64], total=len(want)), path.name)
            rows += len(want)
        self.assertGreater(rows, 0)


if __name__ == "__main__":
    unittest.main()
