"""`read-diagram-graph` stored names (slice 27: V1-V5 on the corpus, S1-S11 on built heaps).

Contract: docs/research/0327-reading-slice27-measurements.md `## Test values` and `## Choice`.
Expected values are the contract's, never the output of the command under test. The corpus classes
skip as a whole without `LABVIEW_ENVIRONMENT`; the built cases never skip. No LabVIEW was run.
"""
import collections
import hashlib
import json
import struct
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapgraph
from test_read_diagram_graph_cli import built, lst, obj, rec, ref, s_fp, signal, term, top

SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"
NODE_NAME, METH_NAME, ITEM_NAME, DISPLAY, STATE, PROP_LIST = 165, 151, 530, 318, 574, 206
PROP_NODE, PROP_ITEM, PROP_INFO, XNODE, PRIM = 140, 141, 272, 261, 47
ERROR_RING = b"Error Ring"
NONE3 = (None, None, None)


def triple(d, key):
    return d[key], d[key + "_hex"], d[key + "_truncated"]


def items(t):
    """The names of a terminal, None without a list."""
    return None if t["item_names"] is None else [n["name"] for n in t["item_names"]]


FILES = {
    "V1": ("Providers/MessageRescripter/Support/Derive Target Method Name.vi",
           "eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f"),
    "V2": ("Providers/MessageMakerProvider/_Message Maker/_support/"
           "Add Abstract Message Attribute.vi",
           "b276b5f7b43f0574f8999ec682dfd18b86aa6816de6e4fe512bdfb92928a6d7d"),
    "V3": ("Core/ActorFramework/Actor/Count Actors.vi",
           "aac561d5d37599302c34778c1f3928ddd86ee6f1ed843a953f948519cde65d27"),
    "V4": ("Core/ActorFramework/Testing Support/"
           "Test Launch For Nested Actor Without Caller.vi",
           "587f1488be77af0d34abdacfaef1e03202ba8d2ae3c1202305894ef0ac745331"),
    "V5": ("Core/ActorFramework/tracing/Support/Actor Registry.vi",
           "d05b27ff3bb9e407b17ea60df98bb456e9118046558ae024a7d3bebdf7dbd3f0"),
}
RING_1639 = ("1639: The test harness actor executed for longer time than the timeout specified. "
             "\n<b>Actor Class Name:</b> %s\n<b>Debug Alias:</b> %s")
# name entries of the contract: (case, index, offset, tag, body)
ENTRIES = [
    ("V1", 3060, 16007, NODE_NAME, b"Library"), ("V1", 3024, 15825, ITEM_NAME, b"Children[]"),
    ("V1", 3041, 15919, ITEM_NAME, b"Path"), ("V1", 2713, 14232, NODE_NAME, b"ProjectItem"),
    ("V1", 2676, 14047, ITEM_NAME, b"Reference"), ("V1", 2694, 14144, ITEM_NAME, b"Name"),
    ("V1", 1589, 8412, NODE_NAME, b"SubVI"), ("V1", 1571, 8327, ITEM_NAME, b"VIName"),
    ("V1", 832, 4338, DISPLAY, ERROR_RING), ("V1", 433, 2179, DISPLAY, ERROR_RING),
    ("V5", 9062, 48064, NODE_NAME, b"Reg Events"),
]


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.raw, cls.rows = {}, {}
        for key, (name, sha) in FILES.items():
            raw = (rs.cache_root() / name).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == sha, name
            cls.raw[key] = raw
            code, result = hs.read_graph(rs.cache_root() / name, "BDHb", None, "--limit", "1000")
            assert code == 0, result["message"]
            cls.rows[key] = {r["uid"]: r for r in result["diagram_graph"]["nodes"]["nodes"]}

    def row(self, key, uid, index, offset):
        row = self.rows[key][uid]
        self.assertEqual((row["index"], row["offset"]), (index, offset))
        return row

    def test_v0_entries_by_the_test_parser(self):
        parsed = {k: hs.second_parse(hs.heap_of(self.raw[k], "BDHb")) for k in ("V1", "V5")}
        for key, index, offset, tag, body in ENTRIES:
            e = parsed[key][index]
            self.assertEqual((e["start"], e["tag"], bytes(e["body"])), (offset, tag, body))

    def test_v1_property_nodes_and_rings(self):
        nodes = [(43, 2979, 15557, "Library", [(4, 75, 76, "Children[]"), (5, 836, 832, "Path")]),
                 (136, 2632, 13783, "ProjectItem",
                  [(4, 150, 151, "Reference"), (5, 156, 157, "Name")]),
                 (1432, 1527, 8070, "SubVI", [(4, 1452, 1453, "VIName")])]
        for uid, index, offset, class_name, listed in nodes:
            row = self.row("V1", uid, index, offset)
            self.assertEqual(triple(row, "node_name"), (class_name, None, False))
            got = [(t["slot"], t["uid"], t["dco"], *items(t)) for t in row["terminals"]
                   if t["item_names"] is not None]
            self.assertEqual(got, listed)
            for t in row["terminals"]:
                if t["item_names"] is None:
                    self.assertEqual((t["item_name_count"], t["item_names_truncated"]),
                                     (None, None))
                else:
                    self.assertEqual((t["item_name_count"], t["item_names_truncated"]),
                                     (1, False))
        for uid, index, offset, text, state in (
                (743, 436, 2244, "20: LabVIEW: Configuration token not found.", 79),
                (1082, 4, 33, "0: No Error", 47)):
            row = self.row("V1", uid, index, offset)
            self.assertEqual(triple(row, "xnode_name"), ("Error Ring", None, False))
            self.assertEqual(triple(row, "xnode_text"), (text, None, False))
            self.assertEqual(row["xnode_state_bytes"], state)
            self.assertEqual(triple(row, "node_name"), NONE3)
            self.assertEqual([t for t in row["terminals"] if t["item_names"] is not None], [])

    def test_v2_nested_property(self):
        row = self.row("V2", 845, 307, 1667)
        self.assertEqual(row["node_name"], "Ctl")
        t = row["terminals"][4]
        self.assertEqual((t["slot"], t["uid"], t["dco"], t["item_name_count"], items(t),
                          t["item_names_truncated"]), (4, 864, 865, 2, ["Label", "Text"], False))

    def test_v3_invoke_node(self):
        row = self.row("V3", 596, 230, 1573)
        self.assertEqual((row["node_name"], row["method_name"]), ("VI", "FP.Close"))
        self.assertEqual([items(t) for t in row["terminals"]], [None] * 6)
        self.assertEqual((triple(row, "xnode_name"), triple(row, "xnode_text"),
                          row["xnode_state_bytes"]), (NONE3, NONE3, None))

    def test_v4_ring_text_differs_from_first_string(self):
        row = self.row("V4", 494, 1896, 10518)
        self.assertEqual((row["xnode_name"], row["xnode_state_bytes"]), ("Error Ring", 525))
        self.assertEqual(len(RING_1639), 133)
        self.assertEqual(triple(row, "xnode_text"), (RING_1639, None, False))

    def test_v5_event_registration(self):
        row = self.row("V5", 2990, 9006, 47747)
        self.assertEqual((row["class_name"], row["node_name"]),
                         ("SL__eventRegNode", "Reg Events"))


class CorpusSeparateParse(unittest.TestCase):
    """Every name of the corpus by the test-side parser against the listed ones."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.found = []  # (path, names by the test parser, graph)
        for path in rsrc.cache_vi_files()["actor-framework"]:
            raw = path.read_bytes()
            want = {tag: collections.Counter() for tag in (NODE_NAME, METH_NAME, ITEM_NAME,
                                                           DISPLAY)}
            for e in hs.second_parse(hs.heap_of(raw, "BDHb")):
                if e["tag"] in want and e["scope"] != 2:
                    want[e["tag"]][bytes(e["body"]).decode("ascii")] += 1
            cls.found.append((path, want, heapgraph.graph(raw, "BDHb", 0, 1000)))

    def test_names_per_file(self):
        total = collections.Counter()
        for path, want, graph in self.found:
            rows = graph["nodes"]["nodes"]
            got = {tag: collections.Counter(r[key] for r in rows if r[key] is not None)
                   for tag, key in ((NODE_NAME, "node_name"), (METH_NAME, "method_name"),
                                    (DISPLAY, "xnode_name"))}
            got[ITEM_NAME] = collections.Counter(
                name for r in rows for t in r["terminals"] for name in items(t) or ())
            self.assertEqual(got, want, path.name)
            total.update({tag: sum(c.values()) for tag, c in got.items()})
        self.assertEqual(total, {NODE_NAME: 457, METH_NAME: 184, ITEM_NAME: 335, DISPLAY: 22})

    def test_coverage_counts(self):
        per_terminal, widest_file, texts, state = collections.Counter(), 0, 0, 0
        for _path, _want, graph in self.found:
            rows = graph["nodes"]["nodes"]
            counts = [t["item_name_count"] for r in rows for t in r["terminals"]
                      if t["item_name_count"] is not None]
            per_terminal.update(counts)
            widest_file = max(widest_file, sum(counts))
            texts += sum(r["xnode_text"] is not None for r in rows)
            state = max([state] + [r["xnode_state_bytes"] or 0 for r in rows])
        self.assertEqual(per_terminal, {1: 311, 2: 12})
        self.assertEqual((widest_file, texts, state), (21, 22, 525))


def body(tag, raw):
    return hs.leaf(tag, raw)


def element(*kids):
    return obj(PROP_INFO, None, *kids)


def named(*names):
    return lst(PROP_LIST, *[element(body(ITEM_NAME, n)) for n in names])


def prop_term(uid, dco, *kids):
    """A terminal with its DCO definition held inline."""
    return term(uid, obj(PROP_ITEM, dco, *kids, tag=48))


def state(*strings):
    return b"".join(struct.pack(">I", len(s)) + s for s in strings)


class Built(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, nodes, *extra, code=0):
        got, result = hs.graph_of_bytes(self, built(top(nodes), s_fp()), *extra)
        self.assertEqual(got, code, result["message"])
        return result["diagram_graph"]["nodes"]

    def node(self, cls, *kids, terms=()):
        return self.read([obj(cls, 10, *kids, lst(268, *terms))])["nodes"][0]

    def xnode(self, display, blob):
        return self.node(XNODE, body(DISPLAY, display), body(STATE, blob))

    def terminal(self, *dco_kids):
        return self.node(PROP_NODE, terms=[prop_term(11, 12, *dco_kids)])["terminals"][0]

    def test_keys_and_limits(self):
        page = self.read([obj(PRIM, 10, lst(268, term(11)))])
        self.assertEqual((page["item_name_limit"], page["page_item_name_limit"]), (8, 512))
        keys = list(page)
        at = keys.index("page_constant_limit")
        self.assertEqual(keys[at + 1:], ["item_name_limit", "page_item_name_limit", "case_range_limit",
                                       "case_string_limit", "page_case_value_limit", "nodes"])
        row = page["nodes"][0]
        keys = list(row)
        self.assertEqual(keys[keys.index("selector_text_truncated") + 1:keys.index("terminal_count")],
                         [k + s for k in ("node_name", "method_name", "xnode_name", "xnode_text")
                          for s in ("", "_hex", "_truncated")] + ["xnode_state_bytes"])
        keys = list(row["terminals"][0])
        self.assertEqual(keys[keys.index("dco_class") + 1:keys.index("type")],
                         ["tunnel", "item_name_count", "item_names", "item_names_truncated"])
        for key in ("node_name", "method_name", "xnode_name", "xnode_text"):
            self.assertEqual(triple(row, key), NONE3)
        self.assertIsNone(row["xnode_state_bytes"])
        t = row["terminals"][0]
        self.assertEqual((t["item_name_count"], t["item_names"], t["item_names_truncated"]), NONE3)

    def test_first_direct_name_of_any_class(self):
        row = self.node(PRIM, body(NODE_NAME, b"A"), body(NODE_NAME, b"B"), body(METH_NAME, b"m"),
                        lst(127, body(METH_NAME, b"inner")))
        self.assertEqual((row["node_name"], row["method_name"]), ("A", "m"))

    def test_empty_body(self):
        row = self.node(PRIM, body(NODE_NAME, b""), lst(METH_NAME))
        self.assertEqual(triple(row, "node_name"), ("", None, False))
        self.assertEqual(triple(row, "method_name"), ("", None, False))

    def test_s1_non_ascii_name(self):
        row = self.node(PRIM, body(NODE_NAME, bytes.fromhex("4c6962c3a9")))
        self.assertEqual(triple(row, "node_name"), (None, "4c6962c3a9", False))

    def test_s2_long_name(self):
        row = self.node(PRIM, body(NODE_NAME, b"A" * 257))
        self.assertEqual(triple(row, "node_name"), ("A" * 256, None, True))

    def test_s3_length_overrun(self):
        row = self.xnode(ERROR_RING, bytes.fromhex("0000000130000000ff41"))
        self.assertEqual((triple(row, "xnode_text"), row["xnode_state_bytes"]), (NONE3, 10))

    def test_s4_short_blob(self):
        row = self.xnode(ERROR_RING, bytes(3))
        self.assertEqual((triple(row, "xnode_text"), row["xnode_state_bytes"]), (NONE3, 3))

    def test_s5_non_ascii_text_empty_first_string(self):
        row = self.xnode(ERROR_RING, bytes.fromhex("0000000000000001e9"))
        self.assertEqual((triple(row, "xnode_text"), row["xnode_state_bytes"]),
                         ((None, "e9", False), 9))

    def test_s6_other_xnode(self):
        row = self.xnode(b"Other", bytes.fromhex("00000000000000024f4b"))
        self.assertEqual((row["xnode_name"], triple(row, "xnode_text"), row["xnode_state_bytes"]),
                         ("Other", NONE3, 10))

    def test_long_ring_text(self):
        row = self.xnode(ERROR_RING, state(b"1", b"x" * 257, b"rest"))
        self.assertEqual(triple(row, "xnode_text"), ("x" * 256, None, True))

    def test_s7_nine_items(self):
        t = self.terminal(named(*[b"n%d" % k for k in range(9)]))
        self.assertEqual((t["item_name_count"], items(t), t["item_names_truncated"]),
                         (9, [f"n{k}" for k in range(8)], True))

    def test_s8_empty_list(self):
        for empty in (lst(PROP_LIST), body(PROP_LIST, b"")):
            t = self.terminal(empty)
            self.assertEqual((t["item_name_count"], t["item_names"], t["item_names_truncated"]),
                             (0, [], False))

    def test_s9_unnamed_element(self):
        t = self.terminal(lst(PROP_LIST, element()))
        self.assertEqual((t["item_name_count"], t["item_names"]),
                         (1, [{"name": None, "name_hex": None, "name_truncated": None}]))

    def test_leaf_elements_keep_their_place(self):
        t = self.terminal(lst(PROP_LIST, hs.leaf(-6, b""), hs.leaf(-6, b"", uid=77),
                              hs.leaf(-6, b"", attrs=[(-2, PROP_INFO)]),
                              element(body(ITEM_NAME, b"z")), body(ITEM_NAME, b"not an element")))
        self.assertEqual((t["item_name_count"], items(t)), (4, [None, None, None, "z"]))

    def test_s10_wrong_class(self):
        row = self.node(PRIM, body(DISPLAY, ERROR_RING), body(STATE, state(b"a", b"b")))
        self.assertEqual((triple(row, "xnode_name"), triple(row, "xnode_text"),
                          row["xnode_state_bytes"]), (NONE3, NONE3, None))

    def budget_heap(self, per_node):
        """Two prop nodes of 64 terminals, `per_node[j]` names on each terminal of node j."""
        nodes = []
        for j, names in enumerate(per_node):
            dco = 5000 + j
            first = prop_term(1000 + 100 * j, dco, named(*[b"p"] * names))
            rest = [term(1000 + 100 * j + k, ref(dco)) for k in range(1, 64)]
            nodes.append(obj(PROP_NODE, 100 + j, lst(268, first, *rest)))
        return nodes

    def test_s11_page_budget(self):
        page = self.read(self.budget_heap((5, 5)))
        self.assertEqual((page["returned"], page["next_offset"]), (1, 1))
        page = self.read(self.budget_heap((5, 5)), "--offset", "1")
        self.assertEqual((page["returned"], page["next_offset"]), (1, None))
        page = self.read(self.budget_heap((4, 4)))
        self.assertEqual((page["returned"], page["next_offset"]), (2, None))

    def test_output_bound_of_a_non_ascii_page(self):
        path = self.write("worst.vi", built(worst_names_heap(), s_fp()))
        code, out = hs.graph_stdout(path, "BDHb", "--offset", "32", "--limit", "1000")
        self.assertEqual(code, 0)
        page = json.loads(out)["diagram_graph"]["nodes"]
        self.assertEqual((page["returned"], page["next_offset"]), (1000, 1032))
        row = page["nodes"][0]
        for key in ("node_name", "method_name", "xnode_text"):
            self.assertEqual(len(row[key + "_hex"]), 512)
        self.assertEqual(sum(len(t["item_names"] or ()) for r in page["nodes"]
                             for t in r["terminals"]), 512)
        # bound for non-ASCII texts; control characters print larger
        self.assertLessEqual(len(out), 17300000)


def worst_names_heap():
    """The slice 24 worst page with xNodes, all row texts at their caps and 512 item names."""
    sinks = [8000000 + k for k in range(16)]
    high = b"\xe9" * 300
    elements = named(*[high] * 9)
    nodes, signals = [], []
    for j in range(1000):
        uids = [100000 + 4 * j + k for k in range(4)]
        text = rec(high)
        terms = [term(u, ref(700000)) if j < 16 else term(u) for u in uids]
        if j == 0:
            terms[0] = prop_term(uids[0], 700000, elements)
        nodes.append(obj(XNODE, 10000 + j, hs.node(127, text, attrs=[(-2, 10)]),
                         obj(149, None, text, tag=227), body(NODE_NAME, high),
                         body(METH_NAME, high), body(DISPLAY, ERROR_RING),
                         body(STATE, state(b"", high)), lst(268, *terms),
                         lst(63, *[obj(27, 200000 + 64 * j + k) for k in range(64)])))
        signals += [signal(400000 + u, u, *sinks) for u in uids]
    nodes.append(obj(47, 9000000, lst(268, *[term(u) for u in sinks])))
    for j in range(32):
        nodes = [obj(44, 500 + j, lst(268), lst(63, obj(27, 600 + j, lst(303, *nodes))))]
    return top(nodes, [], signals)


if __name__ == "__main__":
    unittest.main()
