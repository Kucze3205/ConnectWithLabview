"""Reader slice 34: the file name of a typedef on `read-type-list`, `named_types` and the class fields.

Contract: docs/research/0334-reading-slice34-measurements.md (`## Choice`, `## Test values`). Expected
values come from the contract, from test-side `struct` packing and from a separate parse of one corpus
file, never from the output of the command under test. Tests on built files never skip; the corpus
class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import hashlib
import json
import os
import pathlib
import struct
import unittest
import zlib

import heap_support as hs
import rsrc_support as rsrc
import test_read_class_private_data_cli as cd
import test_read_heap_typedef_cli as tdc
import test_read_type_list_cases as tl
import test_read_type_names_cli as tn

CONTRACT = hs.REPO / "docs" / "research" / "0334-reading-slice34-measurements.md"
CONTRACT_SHA256 = "363fe145899b089b293fa812add0fcebab8ac9ca8a0df65897d2b7c120a97432"
TYPE_ROW = ["index", "offset", "size", "header_bytes", "flags", "type_code", "type_label", "top_refs",
            "payload", "typedef", "typedef_reason"]
NAMED_ROW = ["flat_index", "kind", "typedef", "typedef_reason", "count", "names", "truncated"]
NESTED = bytes.fromhex("000a40030178")  # U32 labelled x


def ti(raw):
    return {"length": len(raw), "text": raw.decode("ascii")}


def f1(payload):
    return tl.desc(0xF1, 0, payload)


def td(parts, nested=NESTED, flag=0):
    return f1(struct.pack(">II", flag, len(parts)) + b"".join(bytes([len(p)]) + p for p in parts) + nested)


def inner_cluster():
    return tdc.nested(0x50, struct.pack(">H", 0))


BIG = [b"a" * 255] * 4  # 1020 name bytes
BAD = {"17 parts": bytes.fromhex("0000000000000011" + "0161" * 17 + "000a40030178"),
       "past the end": bytes.fromhex("0000000000000001f0616263000a40030178"),
       "1275 name bytes": struct.pack(">II", 0, 5) + (b"\xff" + b"a" * 255) * 5 + NESTED}


class Contract(unittest.TestCase):
    def test_contract_is_unchanged(self):
        self.assertEqual(hashlib.sha256(CONTRACT.read_bytes()).hexdigest(), CONTRACT_SHA256)


class TypeListRows(tl.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def page(self, descs, **kw):
        data = tl.vctp_data(descs, list(range(len(descs))))
        return self.listed(tl.file_of(data, tl.dthp(len(descs), 1)), **kw)

    def pair(self, row):
        return row["typedef"], row["typedef_reason"]

    def test_keys_and_the_typedef_object(self):
        rows = self.page([tl.desc(0x03), td([b"L.lvlib", b"T.ctl"], flag=3)])["descriptors"]["rows"]
        for row in rows:
            self.assertEqual(list(row), TYPE_ROW)
        self.assertEqual(self.pair(rows[0]), (None, None))
        self.assertEqual(list(rows[1]["typedef"]), tdc.TYPEDEF_KEYS)
        self.assertEqual(self.pair(rows[1]), ({"flag": 3, "name": [ti(b"L.lvlib"), ti(b"T.ctl")],
                                               "inner_code": 3, "inner_label": "NumInt32"}, None))

    def test_contract_payloads(self):
        no_part = bytes.fromhex("0000000000000000000a40030178")
        non_ascii = bytes.fromhex("0000000000000002074c2e6c766c696205e92e63746c000a40030178")
        descs = [f1(no_part), f1(non_ascii)] + [f1(p) for p in BAD.values()]
        rows = self.page(descs)["descriptors"]["rows"]
        self.assertEqual((rows[0]["typedef"]["name"], rows[0]["typedef_reason"]), ([], None))
        self.assertEqual(rows[1]["typedef"]["name"],
                         [ti(b"L.lvlib"), {"length": 5, "text": None, "hex": "e92e63746c"}])
        for case, row in zip(BAD, rows[2:]):
            self.assertEqual(self.pair(row), (None, "typedef-layout"), case)

    def test_page_budget(self):
        descs = [td(BIG)] * 17 + [td([b"b" * 64]), td([b"c"])]
        rows = self.page(descs)["descriptors"]["rows"]
        self.assertEqual([self.pair(r)[1] for r in rows[:16]], [None] * 16)
        self.assertEqual(rows[15]["typedef"]["name"], [ti(p) for p in BIG])
        self.assertEqual(self.pair(rows[16]), (None, "name-budget"))
        # 16 * 1020 leaves 64: a later smaller name still fits, then nothing is left
        self.assertEqual(rows[17]["typedef"]["name"], [ti(b"b" * 64)])
        self.assertEqual(self.pair(rows[18]), (None, "name-budget"))
        rows = self.page(descs, offset=16)["descriptors"]["rows"]
        self.assertEqual(rows[0]["typedef"]["name"], [ti(p) for p in BIG])

    def test_page_budget_of_name_parts(self):
        rows = self.page([td([b""] * 16)] * 65 + [td([])])["descriptors"]["rows"]
        self.assertEqual([self.pair(r)[1] for r in rows], [None] * 64 + ["name-budget", None])
        self.assertEqual(rows[63]["typedef"]["name"], [ti(b"")] * 16)

    def test_typeid_descriptor_has_its_own_budget(self):
        found = self.page([td(BIG)] * 17, typeid=17)
        self.assertEqual(found["descriptors"]["rows"][16]["typedef_reason"], "name-budget")
        row = found["typeid"]["descriptor"]
        self.assertEqual(list(row), TYPE_ROW)
        self.assertEqual((row["typedef"]["name"], row["typedef_reason"]), ([ti(p) for p in BIG], None))


class NamedRows(tdc.Typedefs):
    def table(self, descs):
        path = self.built_cases([(d, bytes(2)) for d in descs])
        result = self.read(path, "BDHb", "--types", "--tag", "OF__ConstValue")
        return result["heap_values"]["types"]["named_types"]

    def test_every_typedef_gets_a_row(self):
        cluster = tdc.typedef([b"L.lvlib", b"C.ctl"], tail=inner_cluster())
        bad = tdc.typedef([b"a"] * 17)
        enum = tn.tenum([b"E.ctl"], [b"A"])
        unread = tdc.typedef([b"R.ctl"], tail=tdc.nested(0x70, b"\x00\x1e\x00\x00\x00"))
        table = self.table([cluster, bad, enum, tn.klass(b"C.lvclass"), unread, tl.desc(0x03)])
        self.assertEqual((table["total"], table["truncated"]), (5, False))
        self.assertEqual(table["rows"], [dict(zip(NAMED_ROW, row)) for row in (
            (0, "typedef", [ti(b"L.lvlib"), ti(b"C.ctl")], None, 0, [], False),
            (1, "typedef", None, "typedef-layout", 0, [], False),
            (2, "enum", [ti(b"E.ctl")], None, 1, [ti(b"A")], False),
            (3, "class", None, None, 1, [ti(b"C.lvclass")], False),
            (4, "typedef", [ti(b"R.ctl")], None, 0, [], False))])
        for row in table["rows"]:
            self.assertEqual(list(row), NAMED_ROW)

    def test_a_typedef_without_name_parts_keeps_its_row(self):
        self.assertEqual(self.table([tdc.typedef([], tail=inner_cluster())])["rows"],
                         [dict(zip(NAMED_ROW, (0, "typedef", [], None, 0, [], False)))])

    def test_name_budget(self):
        big = tdc.typedef(BIG, tail=inner_cluster())
        table = self.table([big] * 17)
        self.assertEqual([r["typedef_reason"] for r in table["rows"]], [None] * 16 + ["name-budget"])
        self.assertEqual(table["rows"][16],
                         dict(zip(NAMED_ROW, (16, "typedef", None, "name-budget", 0, [], True))))
        self.assertTrue(table["truncated"])

    def test_typedef_rows_count_toward_the_row_cap(self):
        table = self.table([tdc.typedef([b"T.ctl"], tail=inner_cluster())] * 64 + [tn.enum([b"A"])])
        self.assertEqual((table["total"], len(table["rows"]), table["truncated"]), (65, 64, True))


def refnum(kind, refs, name=b"r", tail=b"", count=None):
    body = struct.pack(">HH", kind, len(refs) if count is None else count)
    return tl.desc(0x70, 0x40, body + b"".join(map(tl.u2p2, refs)) + tail + cd.lab(name))


class ClassRefnums(cd.Run, unittest.TestCase):
    def fields(self, descs):
        return self.built(cd.class_of(descs))["private_data"]

    def table(self, found):
        return [(r["depth"], r["position"], r["flat_index"], r["child_count"]) for r in found["fields"]["rows"]]

    def test_the_listed_kinds_are_followed(self):
        for kind in (1, 8, 17, 18, 25, 32):
            with self.subTest(kind=kind):
                found = self.fields([cd.typedef([b"T.ctl"], b"t"), refnum(kind, [0], tail=b"\0\0"),
                                     cd.cluster([1])])
                self.assertEqual((found["field_count"], found["fields"]["total"]), (1, 2))
                self.assertEqual(self.table(found), [(0, 0, 1, 1), (1, 0, 0, None)])
                first, child = found["fields"]["rows"]
                self.assertEqual((first["refnum_kind"], first["typedef_name"]), (kind, None))
                self.assertEqual((list(child), child["typedef_name"]), (cd.ROW_KEYS, [ti(b"T.ctl")]))
                self.assertEqual([(r["flat_index"], r["typedef"]) for r in found["named_types"]["rows"]],
                                 [(0, [ti(b"T.ctl")])])

    def test_new_rows_reach_refnum_classes(self):
        found = self.fields([cd.control_refnum(b"c", 0x1B), refnum(18, [0]), cd.cluster([1])])
        self.assertEqual([r["flat_index"] for r in found["refnum_classes"]["rows"]], [0])

    def test_control_refnum_without_a_target(self):
        found = self.fields([cd.control_refnum(b"c", 0x1B), cd.cluster([0])])
        self.assertEqual(self.table(found), [(0, 0, 0, 0)])

    def test_refnum_inside_a_typedef(self):
        nested = tdc.nested(0x70, struct.pack(">HHH", 32, 1, 0) + cd.lab(b"d"))
        found = self.fields([cd.boolean(b"b"), td([b"D.ctl"], nested), cd.cluster([1])])
        self.assertEqual(self.table(found), [(0, 0, 1, 1), (1, 0, 0, None)])
        self.assertEqual(found["fields"]["rows"][0]["typedef_name"], [ti(b"D.ctl")])

    def test_not_followed(self):
        cases = {"kind 23": refnum(23, [0]), "kind 30": refnum(30, [0]), "count 2": refnum(18, [0, 0]),
                 "own index": refnum(18, [1]), "higher index": refnum(18, [2]),
                 "index missing": tl.desc(0x70, 0, struct.pack(">HH", 32, 1)),
                 "count missing": tl.desc(0x70, 0, struct.pack(">H", 32))}
        for case, descriptor in cases.items():
            with self.subTest(case):
                found = self.fields([cd.boolean(b"b"), descriptor, cd.cluster([1])])
                self.assertEqual(self.table(found), [(0, 0, 1, None)])

    def test_followed_rows_count_toward_the_depth(self):
        descs = [cd.boolean(b"b")] + [refnum(18, [i]) for i in range(10)]
        rows = self.rows(descs + [cd.cluster([10])])
        self.assertEqual([(r["depth"], r["child_count"]) for r in rows], [(d, 1) for d in range(9)])

    def test_followed_rows_count_toward_the_row_bound(self):
        descs = [cd.boolean(b"b"), refnum(18, [0])]
        self.assertEqual(self.built(cd.class_of(descs + [cd.cluster([1] * 1000)]))
                         ["private_data"]["fields"]["total"], 2000)
        self.refused(cd.class_of(descs + [cd.cluster([1] * 1001)]), "private-data-too-many-rows")


# ---- corpus ----

LIB = "Actor Framework.lvlib"
AE = [LIB, "Message Enqueuer.lvclass", "Message Enqueuer.ctl"]
MP = [LIB, "Message Enqueuer.lvclass", "Message Priority.ctl"]
DQ = [LIB, "Message Priority Queue.lvclass", "DVR Contents.ctl"]


def x(name):
    return [LIB, f"{name}.lvclass", f"{name}.ctl"]


SELF = ["Self-Addressed Msg.lvclass", "Self-Addressed Msg.ctl"]
P_ROWS = {  # C `## Test values`
    "P25": ("Actor/Stop Autostop Nested Actors.vi",
            "5e9bcc94c2523e2cfb8263a43f7f2e7f31a622fe74ab97fc3935478b4658a803",
            {13: x("Actor"), 15: AE, 19: MP}),
    "P26": ("Actor/Stop Core.vi", "35eafa804963b404a521e32c670de37867c07157523909dd6c44302a4de16a8b",
            {9: x("Actor"), 11: x("Stop Msg"), 13: AE, 26: MP}),
    "P27": ("LastAck/Send Last Ack.vi", "3f9b7c47ba366ab122e848b783a2f3848054096598c11a0e51097e9713ca8d22",
            {10: x("Last Ack"), 12: AE}),
    "P28": ("Stop Msg/Send Emergency Stop.vi",
            "36e307adcc809888613eef788dc74af4ddf2b11b87ec06ae5aaa24e930580eea",
            {9: x("Stop Msg"), 11: AE}),
    "P29": ("Stop Msg/Send Normal or Emergency Stop.vi",
            "964b84b4f7699fd5c084c8dae1f0e660fd0721246230dcffb2ee0b471b21665b",
            {10: x("Stop Msg"), 12: AE, 18: MP}),
    "P30": ("Self-Addressed Msg/Do.vi", "45b85d6c74c961b20c9438e79b119fafee82be129814f7c26ac271f94c0eec08",
            {12: MP, 13: SELF}),
    "P31": ("Specialty Messages/Self-Addressed Msg/Do.vi",
            "163bd57e549b19b72229816af99742275c379e86d99b6b20e0856dd298100baa",
            {12: MP, 13: x("Self-Addressed Msg")}),
}
D_ROWS = {  # file, sha256, node uid, terminal position, terminal uid, flat_index
    "D3": ("Flush.vi", "4dd4bf593b3d2f1355bf4d8642b24c674389d55f5c64a7ba2c7964b2759caaaf", 901, 1, 1108, 32),
    "D4": ("Priority Dequeue.vi", "b78e96ec61989e41bbfceb4e30e67c79b388fb86e6f5540bb719adc316a77173",
           1302, 2, 1314, 31),
    "D5": ("Priority Enqueue.vi", "fba4e174613d28a431f60361ed9c04074ea2e129a84d5bfe3aa8ec85725677a4",
           1374, 2, 1483, 28),
    "D6": ("Release Priority Queue.vi", "906630c8a35afc06b5cbc45aa802102589c49f92e0cd5297f75e8f8a3648af36",
           642, 0, 648, 34),
}
D7 = ("Message Priority Queue/Message Priority Queue.lvclass",
      "b1461a85587554284a3224eec5baf8e76a8f5799fe4eadc32cd2ab275e349a3b",
      "bc8ef9ace4479d4eb017d0905a0f90a3585e3f4cd277bce275317375b01cb98f")
D7_ROWS = [  # depth, position, name, flat_index, type, refnum_kind, child_count, typedef_name
    (0, 0, "priority queue", 8, "Refnum", 32, 1, None),
    (1, 0, "Priority Queue Internals", 7, "Cluster", None, 4, DQ),
    (2, 0, "# Waiting", 0, "NumUInt32", None, None, None),
    (2, 1, "Buffers", 3, "Array", None, 1, None),
    (3, 0, "queue", 2, "Refnum", 18, 1, None),
    (4, 0, "Message", 1, "Refnum", 30, None, None),
    (2, 2, "Wait Msg", 4, "Refnum", 18, 1, None),
    (3, 0, "Message", 1, "Refnum", 30, None, None),
    (2, 3, "Wait Prior", 6, "Refnum", 18, 1, None),
    (3, 0, "priority", 5, "NumInt32", None, None, None),
]


def separate_typedefs(data):
    """`{flat index: name parts}` of the 0xF1 descriptors of the VCTP block of the RSRC bytes `data`,
    read with `struct` and `zlib` only."""
    u32 = lambda at: struct.unpack_from(">I", data, at)[0]
    info, start = u32(16), u32(24)
    table = info + u32(info + 32 + 12)
    for n in range(u32(table) + 1):
        ident, _sections, at = struct.unpack_from(">4sII", data, table + 4 + 12 * n)
        if ident == b"VCTP":
            body = start + u32(table + at + 12)
    block = zlib.decompress(data[body + 8:body + 4 + u32(body)])
    found, pos = {}, 4
    for index in range(struct.unpack_from(">I", block)[0]):
        size, header = struct.unpack_from(">H", block, pos)[0], 4
        if size & 0x8000:
            size, header = struct.unpack_from(">I", block, pos)[0] & 0x7FFFFFFF, 6
        if block[pos + header - 1] == 0xF1:
            at, parts = pos + header + 8, []
            for _ in range(struct.unpack_from(">I", block, pos + header + 4)[0]):
                parts.append(block[at + 1:at + 1 + block[at]].decode("ascii"))
                at += 1 + block[at]
            found[index] = parts
        pos += size
    return found


def texts(typedef):
    return None if typedef is None else [part["text"] for part in typedef]


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework" / "Core" / "ActorFramework"

    def run_read(self, command, path, sha, *extra):
        path = self.root / path
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha)
        code, out, _ = rsrc.run_checked(self, [command, str(path), "--expect-sha256", sha, *extra],
                                        inputs=[path])
        result = json.loads(out)
        self.assertEqual(code, 0, result["message"])
        return result

    def type_rows(self, path, sha):
        return self.run_read("read-type-list", path, sha, "--limit", "1000")["type_list"]["descriptors"]["rows"]

    def test_type_list_rows(self):
        for key, (path, sha, want) in P_ROWS.items():
            with self.subTest(key):
                rows = self.type_rows(path, sha)
                for index, name in want.items():
                    self.assertEqual(texts(rows[index]["typedef"]["name"]), name, index)
                    self.assertIsNone(rows[index]["typedef_reason"])
                if MP not in want.values():
                    self.assertNotIn(MP, [texts(r["typedef"]["name"]) for r in rows if r["typedef"]])

    def test_every_typedef_of_one_file_against_a_separate_parse(self):
        path, sha, _ = P_ROWS["P27"]
        want = separate_typedefs((self.root / path).read_bytes())
        self.assertGreater(len(want), 1)
        rows = self.type_rows(path, sha)
        self.assertEqual({r["index"]: texts(r["typedef"]["name"]) for r in rows if r["type_code"] == 0xF1}, want)

    def test_diagram_terminals(self):
        for key, (name, sha, node, position, uid, flat) in D_ROWS.items():
            with self.subTest(key):
                path = "Message Priority Queue/" + name
                graph = self.run_read("read-diagram-graph", path, sha, "--heap", "BDHb")["diagram_graph"]
                terminal = next(n for n in graph["nodes"]["nodes"] if n["uid"] == node)["terminals"][position]
                self.assertEqual((terminal["uid"], terminal["flat_index"], terminal["label"]),
                                 (uid, flat, "Priority Queue Internals"))
                row = next(r for r in graph["types"]["named_types"]["rows"] if r["flat_index"] == flat)
                self.assertEqual((row["kind"], texts(row["typedef"]), row["typedef_reason"]),
                                 ("typedef", DQ, None))
                self.assertEqual(texts(self.type_rows(path, sha)[flat]["typedef"]["name"]), DQ)

    def test_class_private_data(self):
        path, sha, inner = D7
        got = self.run_read("read-class-private-data", path, sha)["private_data"]
        self.assertEqual(got["container"]["inner_sha256"], inner)
        self.assertEqual((got["field_count"], got["fields"]["total"]), (1, 10))
        rows = [(r["depth"], r["position"], r["name"]["text"], r["flat_index"], r["type_label"],
                 r["refnum_kind"], r["child_count"], texts(r["typedef_name"])) for r in got["fields"]["rows"]]
        self.assertEqual(rows, D7_ROWS)

    def test_cluster_typedef_on_a_pane(self):
        pane = self.run_read("read-connector-pane", "Inspection API/Protected Actor Handle/Create.vi",
                             "86a67fa19b5bd016abf84a69e716b31dc7b9a720ae7b43fbf7a4fc357f38187b")["connector_pane"]
        slot = next(r for r in pane["slots"]["rows"] if r["slot"] == 10)
        self.assertEqual((slot["label"], slot["flat_index"], slot["type"]),
                         ("This Actor", 14, "TypeDef"))
        row = next(r for r in pane["named_types"]["rows"] if r["flat_index"] == 14)
        self.assertEqual((row["kind"], texts(row["typedef"]), row["typedef_reason"]),
                         ("typedef", [LIB, "This Actor.ctl"], None))


if __name__ == "__main__":
    unittest.main()
