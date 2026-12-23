"""`read-diagram-graph` case values and tunnel modes (reading slice 29).

Expected values are those of docs/research/0328-reading-slice29-measurements.md `## Test values`
or follow from the rules of its `## Choice` on built heaps; none is taken from the output of the
command under test. The corpus classes skip as a whole without `LABVIEW_ENVIRONMENT`; the others
never skip.
"""
import collections
import hashlib
import struct
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapgraph, heapread
from test_read_diagram_graph_cli import built, lst, obj, ref, s_fp, term, top
from test_read_diagram_graph_labels import pages

SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"
NO_STRINGS = {"string_count": 0, "strings": [], "strings_truncated": False}
CASE_KEYS = ["range_count", "ranges", "ranges_truncated", "string_count", "strings",
             "strings_truncated"]
RANGES32, RANGES64, STRINGS, DEFAULT = 567, 568, 569, 565


def case(ranges, strings=()):
    """The `case_values` object of at most 64 ranges and strings; strings are ASCII."""
    return {"range_count": len(ranges), "ranges": ranges, "ranges_truncated": False,
            "string_count": len(strings), "strings": [string(s) for s in strings],
            "strings_truncated": False}


def string(text, size=None):
    return {"text": text, "text_hex": None,
            "text_bytes": len(text) if size is None else size,
            "text_truncated": size is not None and size > 128}


def number(tag, value, width=1):
    return hs.leaf(tag, value.to_bytes(width, "big", signed=True))


def entry_range(frame, start, end, start_type=0, end_type=0, width=1):
    return obj(930, None, number(0, start, width), number(1, end, width), number(2, start_type, width),
               number(3, end_type, width), number(4, frame))


def select(uid, *kids):
    return obj(44, uid, lst(268), *kids)


def texts(*raws):
    return lst(STRINGS, *[hs.leaf(-6, raw) for raw in raws])


class Built(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def graph(self, z, *extra):
        code, result = hs.graph_of_bytes(self, built(top(z), s_fp()), *extra)
        self.assertEqual(code, 0, result["message"])
        return result["diagram_graph"]["nodes"]

    def values(self, *kids):
        """`case_values` of one case structure with the children `kids`."""
        return self.graph([select(10, *kids)])["nodes"][0]["case_values"]

    def tunnel(self, *kids):
        """`tunnel` of the two terminals that share one SL__lpTun DCO with the children `kids`."""
        outer = obj(47, 100, lst(268, term(101, obj(34, 500, *kids, tag=48))))
        inner = obj(29, 200, lst(268, term(201, ref(500))))
        rows = self.graph([outer, inner])["nodes"]
        first, second = (row["terminals"][0] for row in rows)
        self.assertEqual((first["dco_class"], second["dco_class"]), ("SL__lpTun", "SL__lpTun"))
        self.assertEqual(first["tunnel"], second["tunnel"])
        keys = list(first)
        self.assertEqual(keys[keys.index("dco_class") + 1], "tunnel")
        return first["tunnel"]

    def test_the_built_names_are_the_stored_names(self):
        heap = top([select(10, lst(RANGES32, entry_range(0, 1, 2)), texts(b"a")),
                    obj(34, 11, number(607, 1), hs.leaf(610, size_spec=7, body=b""))])
        names = [e[7] for e in heapread.walk(heap)]
        for name in ("OF__SelectRangeArray32", "OF__SelectStringArray", "OF__start", "OF__end",
                     "OF__startRangeType", "OF__endRangeType", "OF__diagramIdx",
                     "OF__TunnelType", "OF__IsConditional"):
            self.assertIn(name, names)

    def test_row_and_page_keys(self):
        page = self.graph([select(10, lst(RANGES32)), obj(10, 20)])
        keys = list(page)
        at = keys.index("page_item_name_limit")
        self.assertEqual(keys[at + 1:], ["case_range_limit", "case_string_limit",
                                         "page_case_value_limit", "nodes"])
        self.assertEqual([page[k] for k in keys[at + 1:-1]], [64, 64, 512])
        for row in page["nodes"]:
            keys = list(row)
            self.assertEqual(keys[keys.index("default_frame") + 1], "case_values")
        self.assertEqual(list(page["nodes"][0]["case_values"]), CASE_KEYS)

    def test_ranges_and_strings_in_stored_order(self):
        got = self.values(lst(RANGES32, entry_range(1, 1, 1), entry_range(0, 0, 0, 3, 1)),
                          texts(b"b", b"a"), number(DEFAULT, -1))
        self.assertEqual(got, case([[1, 1, 1, 0, 0], [0, 0, 0, 3, 1]], ("b", "a")))

    def test_synthetic_entries_of_the_contract(self):
        wide = bytes.fromhex("0257101901fe03a2c41f05012a05f200c42005012a05f20024210024220024"
                             "230108190a57")
        self.assertEqual(self.values(wide), case([[1, 5000000000, 5000000000, 0, 0]]))
        odd = bytes.fromhex("0256101901fe03a2c41f0901020304050607080924230008190a56")
        self.assertEqual(self.values(odd), case([[0, None, None, None, None]]))
        got = self.values(lst(RANGES32), bytes.fromhex("02584419c3a904190a58"))
        self.assertEqual(got["strings"],
                         [{"text": None, "text_hex": "c3a9", "text_bytes": 2,
                           "text_truncated": False}, string("")])
        self.assertEqual((got["string_count"], got["range_count"]), (2, 0))

    def test_source_array_and_nulls(self):
        both = (lst(RANGES32, entry_range(0, 1, 1)), lst(RANGES64, entry_range(0, 2, 2)))
        self.assertEqual(self.values(*both), case([[0, 1, 1, 0, 0]]))
        self.assertEqual(self.values(lst(RANGES32), both[1]), case([[0, 2, 2, 0, 0]]))
        self.assertEqual(self.values(lst(RANGES32), lst(RANGES64)), case([]))
        self.assertIsNone(self.values(texts(b"a")))
        other = obj(47, 10, lst(268), lst(RANGES32, entry_range(0, 1, 1)))
        self.assertIsNone(self.graph([other])["nodes"][0]["case_values"])

    def test_malformed_content_gives_nulls(self):
        got = self.values(lst(RANGES32, hs.leaf(-6, b"\x01"), obj(10, None),
                              hs.leaf(-6, b"", size_spec=0)),
                          lst(STRINGS, lst(-6), hs.leaf(-6, b"x")))
        self.assertEqual(got["ranges"], [[None] * 5] * 3)
        self.assertEqual(got["range_count"], 3)
        self.assertEqual(got["strings"], [dict.fromkeys(string("")), string("x")])

    def test_element_caps(self):
        got = self.values(lst(RANGES32, *[entry_range(0, k, k) for k in range(65)]),
                          texts(*[b"s"] * 64 + [b"z" * 200]))
        self.assertEqual((got["range_count"], len(got["ranges"]), got["ranges_truncated"]),
                         (65, 64, True))
        self.assertEqual(got["ranges"][-1], [0, 63, 63, 0, 0])
        self.assertEqual((got["string_count"], len(got["strings"]), got["strings_truncated"]),
                         (65, 64, True))
        got = self.values(lst(RANGES32), texts(b"z" * 200, b"z" * 128))
        self.assertEqual(got["strings"], [string("z" * 128, 200), string("z" * 128, 128)])

    def test_page_budget(self):
        def full(uid):
            return select(uid, lst(RANGES32, *[entry_range(0, k, k) for k in range(64)]),
                          texts(*[b"s"] * 64))

        one = select(14, lst(RANGES32, entry_range(0, 0, 0)))
        z = [full(10), full(11), full(12), full(13), one]
        page = self.graph(z)
        self.assertEqual((page["returned"], page["next_offset"]), (4, 4))  # 512 values, then 1
        page = self.graph(z, "--offset", "4")
        self.assertEqual((page["returned"], page["next_offset"]), (1, None))
        page = self.graph([one] + z[:4])
        self.assertEqual((page["returned"], page["next_offset"]), (4, 4))  # 1 + 3 * 128

    def test_tunnel(self):
        flag = hs.leaf(610, b"", size_spec=7)
        for kids, want in (
                ((bytes.fromhex("267e030681"),), (3, False)),
                ((bytes.fromhex("e681"),), (None, True)),
                ((number(607, 1), flag), (1, True)),
                ((number(607, 2),), (2, False)),
                ((), (None, False)),
                ((hs.leaf(607, bytes(5)), hs.leaf(610, b"\x01")), (None, None))):
            with self.subTest(want=want):
                self.assertEqual(self.tunnel(*kids), dict(zip(("type", "conditional"), want)))

    def test_no_tunnel_for_another_dco(self):
        node = obj(47, 100, lst(268, term(101, obj(10, 500, number(607, 1), tag=48)), term(102)))
        terminals = self.graph([node])["nodes"][0]["terminals"]
        self.assertEqual([t["tunnel"] for t in terminals], [None, None])

    def test_stdout_bound_of_a_worst_page(self):
        def stdout(z, *extra):
            path = self.write("bound.vi", built(top(z), s_fp()))
            code, out = hs.graph_stdout(path, "BDHb", "--limit", "1000", *extra)
            self.assertEqual(code, 0)
            return out

        low = -2 ** 63
        strings = texts(*[b"\x01" * 128] * 64)
        ranges = lst(RANGES32, *[entry_range(0, low, low, low, low, width=8)] * 64)
        # per value: a string is 128 * 6 escaped bytes plus under 200 of framing, a range of five
        # 20-character numbers under 250
        for kids, rows, listed, bound in (((lst(RANGES32), strings), 8, 512, 500000),
                                          ((ranges, strings), 4, 256, 315000)):
            with self.subTest(rows=rows):
                full = stdout([select(10 + k, *kids) for k in range(rows + 1)])
                bare = stdout([select(10 + k) for k in range(rows)])
                self.assertIn('"returned": %d' % rows, full)
                added = len(full.encode()) - len(bare.encode())
                self.assertLessEqual(added, bound)
                self.assertGreater(added, listed * 128 * 6)
                self.assertLessEqual(len(full.encode()), bound + 20000)

    def test_docs(self):
        text = (hs.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        heading = "## Reading slice 29: case values and tunnel modes"
        self.assertEqual(text.count(heading), 1)
        section = text[text.index(heading):]
        for word in ("case_values", "range_count", "ranges_truncated", "text_hex", "tunnel",
                     "conditional", "case_range_limit", "page_case_value_limit", "No LabVIEW"):
            self.assertIn(word, section)
        self.assertGreater(text.index(heading), text.index("## Reading slice 28: terminal labels"))
        guide = (hs.REPO / "docs" / "product" / "reading-guide.md").read_bytes()
        self.assertLessEqual(len(guide), 6144)
        for word in (b"case_values", b"tunnel"):
            self.assertIn(word, guide)


AF = "Core/ActorFramework/"
MAKER = "Providers/MessageMakerProvider/_Message Maker/"
FILES = {
    "T1": ("Providers/MessageRescripter/Support/Derive Target Method Name.vi",
           "eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f"),
    "T2": (MAKER + "_templates/Concrete Message Template/Do.vi",
           "6a2a5d25c7d64ca46e7c1ef4a89c15d80acc204011533ed0bba518f75c72d078"),
    "T3": (AF + "tracing/Support/Actor Registry.vi",
           "d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0"),
    "T4": ("Core/Install Support/Post-Uninstall Custom Action.vi",
           "660ae43d94b284431d3b1f2f09de8d25b9ad884e2402b362dcd841a845c7cc0f"),
    "T5": ("Providers/ActorMessageMaker/Support/Is Actor.vi",
           "e5059ba384bbc36d8a65143d3325ab09e72dd3767d64f8aa6199c5b28cd2d2a4"),
    "T6": (MAKER + "_support/Get Sibling Classes of Actor.vi",
           "93e68d8b8ec9ae966747e47e26409afbafccb54dfbbc47aaae1706e4d693ba63"),
}
INT_MIN, INT_MAX = -2 ** 31, 2 ** 31 - 1
# (case, row, node uid or None, default_frame, case_values)
CASES = [
    ("T1", 22, 2177, None, case([[0, 0, 0, 0, 0], [1, 1, 1, 0, 0]])),
    ("T2", 6, 269, -1, case([[i, i, i, 0, 0] for i in range(6)], tuple("abcdef"))),
    ("T3", 72, 171, -1, case([[0, INT_MIN, -1, 3, 1], [1, 0, INT_MAX, 1, 3]])),
    ("T4", 11, 1234, -1, case([[0, INT_MIN, INT_MIN, 3, 1], [1, INT_MIN, INT_MAX, 3, 3]])),
]
# (case, DCO, tunnel, [(row, slot, terminal uid)])
TUNNELS = [
    ("T1", 93, (1, False), [(21, 1, 92), (29, 2, 95)]),
    ("T1", 1236, (1, False), [(11, 1, 1235), (18, 2, 1238)]),
    ("T5", 787, (1, True), [(8, 5, 793), (16, 7, 789)]),
    ("T6", 542, (2, False), [(5, 4, 545), (15, 5, 544)]),
]
TYPES = {(93, 92): ("Array", 59), (93, 95): ("Refnum", 21),
         (1236, 1235): ("Array", 47), (1236, 1238): ("Refnum", 46)}


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)

    def row(self, key, ordinal):
        name, sha = FILES[key]
        path = rs.cache_root() / name
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha, name)
        code, result = hs.read_graph(path, "BDHb", None, "--offset", str(ordinal), "--limit", "1")
        self.assertEqual(code, 0, result["message"])
        return result["diagram_graph"]["nodes"]["nodes"][0]

    def test_case_values(self):
        for key, ordinal, uid, default, want in CASES:
            with self.subTest(case=key):
                row = self.row(key, ordinal)
                self.assertEqual((row["uid"], row["default_frame"]), (uid, default))
                self.assertEqual(row["case_values"], want)
        self.assertEqual(self.row("T1", 22)["offset"], 12093)
        self.assertEqual(self.row("T1", 22)["frames"], [4693, 4699])

    def test_tunnels(self):
        for key, dco, want, ends in TUNNELS:
            for ordinal, slot, uid in ends:
                with self.subTest(case=key, terminal=uid):
                    t = next(t for t in self.row(key, ordinal)["terminals"] if t["slot"] == slot)
                    self.assertEqual((t["uid"], t["dco"]), (uid, dco))
                    self.assertEqual(t["tunnel"], dict(zip(("type", "conditional"), want)))
                    if (dco, uid) in TYPES:
                        self.assertEqual((t["type"], t["flat_index"]), TYPES[dco, uid])


class CorpusSeparateParse(unittest.TestCase):
    """Every row and terminal against `heap_support.second_graph`; counts from the contract."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.total, cls.wrong, tunnels = collections.Counter(), [], {}
        for path in rsrc.cache_vi_files()["actor-framework"]:
            raw = path.read_bytes()
            _, rows = hs.second_graph(hs.heap_of(raw, "BDHb"), hs.heap_of(raw, "FPHb"))
            listed = [row for page in pages(raw) for row in page["nodes"]]
            if len(listed) != len(rows):
                cls.wrong.append((path.name, "rows", len(listed), len(rows)))
            for row, other in zip(listed, rows):
                if row["case_values"] != other["case_values"]:
                    cls.wrong.append((path.name, row["uid"]))
                cls.count_case(row)
                for t, u in zip(row["terminals"], other["terminals"]):
                    if t["tunnel"] != u["tunnel"]:
                        cls.wrong.append((path.name, t["uid"]))
                    if t["tunnel"] is not None:
                        tunnels[path, t["dco"]] = (t["tunnel"]["type"], t["tunnel"]["conditional"])
        cls.types = collections.Counter(t for t, _ in tunnels.values())
        cls.conditional = collections.Counter(c for _, c in tunnels.values())

    @classmethod
    def count_case(cls, row):
        values = row["case_values"]
        if values is None:
            return
        cls.total["structures"] += 1
        cls.total["ranges"] += values["range_count"]
        cls.total["strings"] += values["string_count"]
        default = row["default_frame"] or 0
        without = set(range(row["frame_count"])) - {r[0] for r in values["ranges"]}
        if not without <= {default}:
            cls.total["other frames without a range"] += 1

    def test_values_equal_the_separate_parse(self):
        self.assertEqual(self.wrong[:5], [])

    def test_case_counts(self):
        self.assertEqual(self.total, {"structures": 318, "ranges": 618, "strings": 47})

    def test_tunnel_counts(self):
        self.assertEqual(self.types, {1: 207, 2: 6, None: 195})
        self.assertEqual(self.conditional, {False: 394, True: 14})


if __name__ == "__main__":
    unittest.main()
