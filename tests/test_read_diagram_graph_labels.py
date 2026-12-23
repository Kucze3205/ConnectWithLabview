"""`read-diagram-graph` terminal labels (slice 28: descriptor rule, built files, corpus values).

Contract: docs/research/0327-reading-slice28-measurements.md `## Layout rule` and `## Test values`.
Expected values are the contract's or are written from its table, never the output of the command
under test. The corpus classes skip as a whole without `LABVIEW_ENVIRONMENT`; the others never skip.
No LabVIEW was run.
"""
import collections
import hashlib
import struct
import unittest
import zlib

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapgraph, heapvalues, typelist
from test_read_diagram_graph_cli import lst, obj, s_fp, term, top
from test_read_heap_constants_cli import desc, dthp, vctp_block, vctp_data

SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"
KEYS = ("label", "label_hex", "label_bytes", "label_truncated")
NULLS = (None, None, None, None)
TYPEDEF_HEAD = bytes(4) + struct.pack(">I", 1) + b"\x05x.ctl"


def of(t):
    return tuple(t[k] for k in KEYS)


def plain(label, size=None):
    """The four keys of a whole ASCII label."""
    return label, None, len(label) if size is None else size, False


def pascal(raw):
    """A stored label: length, bytes, one pad byte when 1 + length is odd."""
    return bytes([len(raw)]) + raw + bytes((1 + len(raw)) & 1)


def flagged(code, before=b"", raw=b"nm"):
    """A descriptor with flag 0x40 whose label follows the `before` bytes."""
    return desc(code, 0x40, before + pascal(raw))


def typedef(nested):
    """A 0xF1 descriptor around `nested`, whose stored size is its length + 4."""
    return desc(0xF1, 0, TYPEDEF_HEAD + be(len(nested) + 4) + nested[2:])


def be(*values):
    return struct.pack(">" + "H" * len(values), *values)


def read_label(raw):
    return typelist.parse_vctp(vctp_data([raw], [0])).label(0)


# The `## Test values` synthetic table: (case, descriptor hex, four keys, counted unread).
TABLE = [
    ("non-ASCII", "00064000018e", (None, "8e", 1, False), 0),
    ("pad byte", "000c40210673746174757300", plain("status"), 0),
    ("search trap", "001a40400001ffffffff000e0d4e6573746564204163746f7273",
     plain("Nested Actors"), 0),
    ("over the cap", "00ce4000c8" + "41" * 200 + "00", ("A" * 128, None, 200, True), 0),
    ("no rule", "000640370141", NULLS, 1),
    ("misfit", "000640210541", NULLS, 1),
    ("no flag", "00040021", NULLS, 0),
    ("typedef", "001800f1000000000000000105782e63746c000a40210141", plain("A"), 0),
]

# One descriptor per line of the offset table: the bytes before the label.
RULES = [(code, b"") for code in (0x00, 0x21, 0x53, 0x80)]
RULES += [(code, b"\x07") for code in range(0x01, 0x0F)]
RULES += [(code, be(2) + b"\x01a\x01b" + b"\x00") for code in (0x15, 0x16, 0x17)]  # end 6
RULES += [(0x15, be(1) + b"\x02ab" + b"\x00\x00")]  # end 5, rounded up to 6, then 1
RULES += [(code, bytes(4)) for code in (0x30, 0x31, 0x32, 0x33, 0x3F)]
RULES += [(code, be(2) + b"\xff" * 8 + be(5)) for code in (0x40, 0x4F)]
RULES += [(0x40, be(1) + bytes(4) + struct.pack(">I", 0x80000005))]  # wide element index
RULES += [(0x50, be(0)), (0x50, be(2, 1, 2)), (0x50, be(1) + struct.pack(">I", 0x80000001))]
RULES += [(0x54, bytes(2)), (0x70, be(0x02))]
RULES += [(0x70, be(rt, 2, 7, 8)) for rt in (0x01, 0x11, 0x12, 0x19)]
RULES += [(0x70, be(0x20, 2, 7, 8) + b"\x00")]
RULES += [(0x70, be(0x08, 1, 7) + bytes(4))]
RULES += [(0x70, be(0x17, 0, 2) + bytes(16))]
RULES += [(0x70, be(0x1E, 0) + b"\x02ab\x00"), (0x70, be(0x1E, 0) + b"\x01a")]

UNREAD = [
    desc(0x37, 0x40, pascal(b"nm")),  # no rule for the code
    desc(0x70, 0x40, be(0x99) + pascal(b"nm")),  # no rule for the reftype
    desc(0x21, 0x40, b"\x02abcd"),  # 1 + L + pad does not end the payload
    desc(0x21, 0x40, b"\x02ab"),  # the pad byte is missing
    desc(0x40, 0x40, be(0xFFFF) + pascal(b"nm")),  # `o` outside the payload
    desc(0x15, 0x40, be(9) + b"\x01a"),  # enum strings past the end
    desc(0x70, 0x40, be(0x17)),
    desc(0x70, 0x40, be(0x1E)),
    desc(0x70, 0x40, be(0x01)),
    desc(0xF1, 0x40, bytes(3)),  # typedef header not fitting
    desc(0xF1, 0, TYPEDEF_HEAD + be(99) + b"\x40\x21\x01A"),  # nested size not fitting
    typedef(flagged(0x37)),
    typedef(desc(0xF1, 0x40)),  # no rule for a typedef inside a typedef
]


class Descriptors(unittest.TestCase):
    def test_contract_table(self):
        want = {"non-ASCII": b"\x8e", "pad byte": b"status", "search trap": b"Nested Actors",
                "over the cap": b"A" * 200, "typedef": b"A", "no flag": None,
                "no rule": typelist.UNREAD, "misfit": typelist.UNREAD}
        for case, raw, _keys, _unread in TABLE:
            with self.subTest(case):
                self.assertEqual(read_label(bytes.fromhex(raw)), want[case])

    def test_every_offset_rule(self):
        for code, before in RULES:
            with self.subTest(code=hex(code), before=before.hex()):
                self.assertEqual(read_label(flagged(code, before)), b"nm")
                self.assertEqual(read_label(typedef(flagged(code, before))), b"nm")

    def test_unread(self):
        for raw in UNREAD:
            with self.subTest(raw.hex()):
                self.assertIs(read_label(raw), typelist.UNREAD)

    def test_short_payloads_do_not_raise(self):
        for code in range(256):
            for payload in (b"", b"\x00", b"\x00\x01", b"\xff\xff\xff", b"\x00\x1e\x00\x00"):
                with self.subTest(code=hex(code), payload=payload.hex()):
                    got = read_label(desc(code, 0x40, payload))
                    self.assertTrue(got is typelist.UNREAD or isinstance(got, bytes), got)
                    if code != 0xF1:
                        self.assertIsNone(read_label(desc(code, 0, payload)))

    def test_empty_label(self):
        self.assertEqual(read_label(flagged(0x21, raw=b"")), b"")


def built_types(descs, terminals):
    """A built file: one node whose terminal k has typeid `terminals[k]` (None: no typeDesc)."""
    terms = []
    for k, typeid in enumerate(terminals):
        kids = [] if typeid is None else [hs.leaf(283, struct.pack(">h", typeid))]
        terms.append(term(1000 + k, obj(19, 2000 + k, *kids, tag=48)))
    raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), top([obj(47, 10, lst(268, *terms))]),
                       "BDHb")
    raw = hs.with_heap(raw, s_fp(), "FPHb")
    data = vctp_data(descs, list(range(len(descs))))
    return hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(len(descs), 1)})


class Built(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, descs, terminals):
        code, result = hs.graph_of_bytes(self, built_types(descs, terminals))
        self.assertEqual(code, 0, result["message"])
        return result["diagram_graph"]

    def test_contract_table_in_rows(self):
        descs = [bytes.fromhex(raw) for _case, raw, _keys, _unread in TABLE]
        graph = self.read(descs, [*range(1, len(TABLE) + 1), None])
        rows = graph["nodes"]["nodes"][0]["terminals"]
        for t, (case, _raw, keys, _unread) in zip(rows, TABLE):
            with self.subTest(case):
                self.assertEqual(of(t), keys)
        self.assertEqual((rows[-1]["flat_index"], of(rows[-1])), (None, NULLS))
        self.assertEqual((graph["nodes"]["label_limit"], graph["nodes"]["labels_unread"]), (128, 2))
        keys = list(rows[0])
        at = keys.index("flat_index") + 1
        self.assertEqual(keys[at:at + 5], [*KEYS, "const"])
        self.assertIn("VCTP", graph["rule"]["label"])

    def test_cap_edges_and_empty(self):
        descs = [flagged(0x21, raw=b"a" * 128), flagged(0x21, raw=b"a" * 129),
                 flagged(0x21, raw=b"\xe9" * 130), flagged(0x21, raw=b""),
                 flagged(0x21, raw=b"a\nb"), flagged(0x21, raw=b"a" * 128 + b"\xe9")]
        rows = self.read(descs, range(1, 7))["nodes"]["nodes"][0]["terminals"]
        self.assertEqual([of(t) for t in rows],
                         [("a" * 128, None, 128, False), ("a" * 128, None, 129, True),
                          (None, "e9" * 128, 130, True), ("", None, 0, False),
                          plain("a\nb"), ("a" * 128, None, 129, True)])

    def test_unread_counts_listed_terminals_only(self):
        graph = self.read([desc(0x37, 0x40, pascal(b"nm"))], [1] * 70)
        self.assertEqual(graph["nodes"]["nodes"][0]["terminal_count"], 70)
        self.assertEqual(graph["nodes"]["labels_unread"], 64)

    def test_heap_values_types_has_no_label(self):
        raw = built_types([flagged(0x21)], [1])
        rows = heapvalues.values(raw, "BDHb", "OF__typeDesc", 0, 100, True)["values"]["rows"]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["type"]["flat_index"], 0)
        self.assertEqual(set(KEYS) & (set(rows[0]) | set(rows[0]["type"])), set())


def block(raw, name):
    found = [p for t, _, p in hs.block_payloads(raw) if t == name]
    assert len(found) == 1
    return found[0]


def flat_descriptors(raw):
    """`[(flags, code, payload)]` of the VCTP block, by zlib and struct only."""
    data = zlib.decompress(block(raw, "VCTP")[4:])
    out, p = [], 4
    for _ in range(struct.unpack_from(">I", data)[0]):
        size, head = struct.unpack_from(">H", data, p)[0], 2
        if size & 0x8000:
            size, head = struct.unpack_from(">I", data, p)[0] & 0x7FFFFFFF, 4
        out.append((data[p + head], data[p + head + 1], data[p + head + 2:p + size]))
        p += size
    return out


def outer_or_nested(flags, code, payload):
    """`(flags, payload)` of the descriptor that holds the label: the nested one of a typedef."""
    if code != 0xF1:
        return flags, payload
    pos = 8
    for _ in range(struct.unpack_from(">I", payload, 4)[0]):
        pos += 1 + payload[pos]
    return payload[pos + 2], payload[pos + 4:]


def heap_name_labels(raw):
    """`{terminal uid: stored bytes}` of the name label of every constant, by the test parser."""
    def child(n, tag):
        return None if n is None else next((k for k in n["kids"] if k["tag"] == tag), None)

    def number(n):
        return None if n is None else int.from_bytes(n["body"], "big")

    entries, defs = hs._graph_tree(hs.heap_of(raw, "BDHb"))
    out = {}
    for e in entries:
        if e["cls"] != 21 and e["cls"] != 22 or e["uid"] is None:
            continue
        dco = child(e, 48)
        if dco is None or dco["cls"] != 19:
            continue
        parts = child(child(dco, 52), 194)
        for label in parts["kids"] if parts is not None else ():
            if label["cls"] == 10 and number(child(label, 192)) == 16:
                text = child(child(label, 270), 3)
                if text is not None:
                    out[e["uid"]] = text["body"]
                break
    return out


def pages(raw):
    """Every page of the graph of the file bytes `raw`."""
    offset = 0
    while offset is not None:
        page = heapgraph.graph(raw, "BDHb", offset, 1000)["nodes"]
        yield page
        offset = page["next_offset"]


class CorpusSeparateParse(unittest.TestCase):
    """Every listed label against a test-side VCTP read and the heap name labels."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.total = collections.Counter()
        cls.wrong, cls.differ = [], []
        for path in rsrc.cache_vi_files()["actor-framework"]:
            raw = path.read_bytes()
            descs, names = flat_descriptors(raw), heap_name_labels(raw)
            for page in pages(raw):
                cls.total["unread"] += page["labels_unread"]
                for t in (t for row in page["nodes"] for t in row["terminals"]):
                    cls.check(path, t, descs, names)

    @classmethod
    def check(cls, path, t, descs, names):
        cls.total["terminals"] += 1
        if t["flat_index"] is None:
            cls.wrong.append((path.name, t["uid"], "no flat index"))
            return
        flags, payload = outer_or_nested(*descs[t["flat_index"]])
        if t["label_bytes"] is None:
            cls.total["none"] += 1
            if flags & 0x40:
                cls.wrong.append((path.name, t["uid"], "flagged but null"))
        else:
            cls.total["labelled"] += 1
            stored = bytes.fromhex(t["label_hex"]) if t["label"] is None else t["label"].encode()
            tail = pascal(stored)
            if not (flags & 0x40 and not t["label_truncated"] and payload.endswith(tail)):
                cls.wrong.append((path.name, t["uid"], "not the stored label"))
        if t["const"] is not None:
            cls.total["constants"] += 1
            name = names.get(t["uid"])
            if name not in (None, b"", b"\x00"):
                cls.total["heap names"] += 1
                if t["label"] != name.decode("ascii"):
                    cls.differ.append((path.name, t["uid"], name, t["label"]))

    def test_labels_are_the_stored_strings(self):
        self.assertEqual(self.wrong[:5], [])

    def test_constant_labels_equal_the_heap_name_labels(self):
        self.assertEqual(self.differ[:5], [])
        self.assertEqual((self.total["constants"], self.total["heap names"]), (1177, 916))

    def test_coverage_counts(self):
        self.assertEqual([self.total[k] for k in ("terminals", "labelled", "none", "unread")],
                         [30798, 20920, 9878, 0])


AF = "Core/ActorFramework/"
FILES = {
    "V1": (AF + "Report Error Msg/Send Error Report.vi",
           "ff132a7fadc885c92af5e78352521e42f3b772b4001439d95ff6e11ac9c5c340"),
    "V2": ("Providers/MessageRescripter/Support/Derive Target Method Name.vi",
           "eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f"),
    "V3": (AF + "Actor/Launch Actor Core.vi",
           "b86ebb66c9c47c1725329e693e611f82e6d6aa08dd445b70525875291894d03d"),
    "V4": (AF + "Inspection API/Ping msg/Drop Message Core.vi",
           "4d84cce57449b64a9d51022d3a9be20cfa58bf30d79f2c40dfb9c5d1a7ade2c0"),
}
# (case, node uid, slot, flat index or None for "not stated", label or None)
VALUES = [
    ("V1", 331, 2, 11, "error from sender"), ("V1", 331, 0, 27, "Report Error Msg in"),
    ("V1", 127, 2, 27, "Report Error Msg in"),
    ("V2", 900, 11, 57, "VI Refnum"), ("V2", 900, 2, 47, "References"),
    ("V2", 900, 3, 45, "dup VI Refnum"), ("V2", 900, 4, 4, None),
    ("V2", 1260, 7, 41, "regular expression"), ("V2", 1260, 5, 20, None),
    ("V2", 131, 5, 61, "element"), ("V2", 7, 0, 55, "Traverse Target"),
    ("V2", 759, 1, 34, "show call chain? (False)"), ("V2", 759, 2, 36, "error code (0)"),
    ("V2", 759, 3, 33, "is warning? (False)"), ("V2", 1169, 1, 3, "error out"),
    ("V3", 560, 1, 44, "options: Multiple Clones,\n  Fire & Forget"),
    ("V4", 151, 5, 14, "error out"),
]


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.graphs, cls.rows = {}, {}
        for key, (name, sha) in FILES.items():
            path = rs.cache_root() / name
            assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, name
            code, result = hs.read_graph(path, "BDHb", None, "--limit", "1000")
            assert code == 0, result["message"]
            cls.graphs[key] = result["diagram_graph"]["nodes"]
            cls.rows[key] = {r["uid"]: r for r in cls.graphs[key]["nodes"]}

    def at(self, case, uid, slot):
        return next(t for t in self.rows[case][uid]["terminals"] if t["slot"] == slot)

    def test_contract_values(self):
        for case, uid, slot, flat, label in VALUES:
            with self.subTest(case=case, node=uid, slot=slot):
                t = self.at(case, uid, slot)
                self.assertEqual((t["slot"], t["flat_index"]), (slot, flat))
                self.assertEqual(of(t), NULLS if label is None else plain(label))

    def test_constant_of_v1_and_file_counts(self):
        t = self.at("V1", 127, 2)
        self.assertEqual((t["uid"], t["dco"]), (237, 233))
        self.assertEqual(self.at("V1", 331, 2)["dco"], 346)
        for key, total, labelled in (("V1", 21, 15), ("V2", 165, 118)):
            terminals = [t for r in self.graphs[key]["nodes"] for t in r["terminals"]]
            self.assertEqual((len(terminals), sum(t["label_bytes"] is not None
                                                  for t in terminals)), (total, labelled))
            self.assertEqual(self.graphs[key]["labels_unread"], 0)


if __name__ == "__main__":
    unittest.main()
