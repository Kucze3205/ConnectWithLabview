"""`read-diagram-graph` on built heaps (slice 24: F1-F10 [fix], never skipped).

Spec: docs/research/0321-reading-slice24-spec.md `## Tests`, with the text corrections of
review #1467.
Expected values are the spec's, on heaps written by the test-side builders, never the output of the
command under test. No LabVIEW was run.
"""
import json
import os
import re
import struct
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from test_read_heap_constants_cli import desc, dthp, vctp_block, vctp_data

REPO = hs.REPO
ADD = hs.fixture(hs.ADD)
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
               "version_declaration", "case", "values", "native", "overall_reading", "gap",
               "limits", "diagram_graph"]
GRAPH_KEYS = ["selected", "block", "front_panel_block", "save_versions", "compression", "framing",
              "names", "types", "rule", "function_names", "summary", "nodes"]
SUMMARY_KEYS = ["nodes", "terminals", "signals", "unowned_terminals", "unresolved_refs",
                "duplicate_term_uids"]
PAGE_KEYS = ["total_nodes", "offset", "limit", "returned", "next_offset", "terminal_limit",
             "peer_limit", "text_limit", "label_limit",
             "labels_unread", "frame_limit", "chain_limit", "page_terminal_limit",
             "page_constant_limit", "item_name_limit", "page_item_name_limit",
             "case_range_limit", "case_string_limit", "page_case_value_limit", "nodes"]
ROW_KEYS = ["node", "index", "offset", "uid", "class_name", "function", "diagram", "chain",
            "chain_truncated",
            "frame_of", "frame_count", "frames", "shown_frame", "default_frame", "case_values",
            "label",
            "label_hex", "label_truncated", "selector_text", "selector_text_hex",
            "selector_text_truncated", "node_name", "node_name_hex", "node_name_truncated",
            "method_name", "method_name_hex", "method_name_truncated", "xnode_name",
            "xnode_name_hex", "xnode_name_truncated", "xnode_text", "xnode_text_hex",
            "xnode_text_truncated", "xnode_state_bytes", "terminal_count", "terminals_truncated",
            "terminals"]
TERMINAL_KEYS = ["slot", "uid", "dco", "dco_class", "tunnel", "item_name_count", "item_names",
                 "item_names_truncated", "type", "flat_index", "label", "label_hex", "label_bytes",
                 "label_truncated", "const", "i", "pair",
                 "signal", "role", "peer_count", "peers"]
USAGE = ("read-diagram-graph FILE --heap BDHb --expect-sha256 HEX [--offset N] [--limit N]")


def obj(cls, uid, *kids, tag=-6):
    return hs.node(tag, *kids, uid=uid, attrs=[(-2, cls)])


def lst(tag, *kids):
    return hs.node(tag, *kids)


def ref(uid, tag=48):
    return hs.leaf(tag, b"", uid=uid)


def s8(tag, v):
    return hs.leaf(tag, struct.pack(">b", v))


def rec(raw):
    return obj(1, None, hs.leaf(3, raw), tag=270)


def term(uid, *kids, cls=21):
    return obj(cls, uid, *kids)


def signal(uid, *uids):
    return obj(23, uid, lst(268, *[ref(u, 5) for u in uids]))


def top(z=(), n=(), s=()):
    return hs.forest(obj(27, 1, lst(303, *z), lst(164, *n), lst(233, *s), tag=214))


def const(uid, dco):
    return term(uid, obj(19, dco, s8(283, 1), hs.leaf(589, b"\x01"), tag=48))


def s_bd():
    inner = obj(27, 20, lst(303, obj(47, 21, lst(268, term(22, ref(12))))))
    select = obj(44, 10, obj(10, 9, rec(b"before"), tag=127),
                 lst(268, term(11, obj(98, 12, s8(107, 2), s8(283, 1), tag=48)), term(13, ref(15))),
                 s8(46, 1), s8(565, -1), obj(149, None, rec(b'"x"'), tag=227),
                 lst(63, inner, obj(27, 30)))
    frame_diag = obj(27, 53, lst(164, obj(29, 54, lst(268, term(55, ref(56))))))
    flat = obj(202, 50, lst(230, obj(289, 51, lst(268, term(52, ref(56))), lst(63, frame_diag))))
    z = [select, obj(10, 40, rec(b"a" * 300)), obj(10, 41, rec(b"\xe9t")), flat, obj(9, 58),
         term(59)]
    n = [obj(29, 60, lst(268, const(61, 62), term(70, ref(71), cls=22), term(61)))]
    return top(z, n, [signal(80, 61, 11, 999), signal(81, 22, 70)])


def s_fp():
    ddo = obj(80, 72, lst(194, obj(10, 73, s8(192, 16), rec(b"x in"))), tag=52)
    return hs.forest(obj(18, 71, s8(283, 2), ddo))


def built(bd, fp):   # typeid 1 Boolean, typeid 2 int32
    raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), bd, "BDHb")
    raw = hs.with_heap(raw, fp, "FPHb")
    data = vctp_data([desc(0x21), desc(0x03)], [0, 1])
    return hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(2, 1)})


def caps_heap():
    inner = obj(47, 1000, lst(268, *[term(2000 + k) for k in range(70)]))
    for j in range(33):
        inner = obj(44, 100 + j, lst(268), lst(63, obj(27, 200 + j, lst(303, inner))))
    wide = obj(44, 90, lst(268), lst(63, *[obj(27, 3000 + k) for k in range(70)]))
    return top([inner, wide], [], [signal(80, *range(2000, 2021))])


def page_heap(nodes, each):
    return top([obj(47, 100 + j, lst(268, *[term(1000 + 100 * j + k) for k in range(each)]))
                for j in range(nodes)])


def const_heap(count):
    return top(n=[obj(29, 100 + j, lst(268, const(1000 + j, 2000 + j))) for j in range(count)])


def worst_heap():
    sinks = [8000000 + k for k in range(16)]
    nodes, signals = [], []
    for j in range(1000):
        uids = [100000 + 4 * j + k for k in range(4)]
        text = rec(b"\xe9" * 300)
        nodes.append(obj(44, 10000 + j, hs.node(127, text, attrs=[(-2, 10)]),
                         obj(149, None, text, tag=227), lst(268, *[term(u) for u in uids]),
                         lst(63, *[obj(27, 200000 + 64 * j + k) for k in range(64)])))
        signals += [signal(400000 + u, u, *sinks) for u in uids]
    nodes.append(obj(47, 9000000, lst(268, *[term(u) for u in sinks])))
    for j in range(32):
        nodes = [obj(44, 500 + j, lst(268), lst(63, obj(27, 600 + j, lst(303, *nodes))))]
    return top(nodes, [], signals)


def tup(t):
    dco_class = None if t["dco_class"] is None else t["dco_class"].removeprefix("SL__")
    return (t["slot"], t["uid"], t["dco"], dco_class, t["type"], t["signal"], t["role"],
            t["peers"])


class Graph(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, bd, *extra):
        code, result = hs.graph_of_bytes(self, built(bd, s_fp()), *extra)
        self.assertEqual(code, 0, result["message"])
        return result["diagram_graph"]

    def test_f1_shape(self):
        code, result = hs.read_graph(ADD)
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(list(result), RESULT_KEYS)
        wires = hs.read_wires(ADD)[1]
        self.assertEqual(list(result),
                         ["diagram_graph" if k == "heap_wires" else k for k in wires])
        self.assertEqual((result["command"], result["status"], result["reason"], result["message"]),
                         (hs.GRAPH_COMMAND, "read", None,
                          "diagram graph listed as computed; see limits"))
        self.assertEqual(result["limits"], hs.GRAPH_LIMITS)
        graph = result["diagram_graph"]
        self.assertEqual(list(graph), GRAPH_KEYS)
        self.assertEqual(list(graph["front_panel_block"]), ["type", "id", "offset", "length"])
        self.assertEqual(graph["front_panel_block"]["type"], "FPHb")
        self.assertEqual(graph["rule"], hs.GRAPH_RULE)
        self.assertEqual(list(graph["rule"]), list(hs.GRAPH_RULE))
        self.assertEqual(list(graph["summary"]), SUMMARY_KEYS)
        self.assertEqual(list(graph["nodes"]), PAGE_KEYS)
        self.assertEqual([graph["nodes"][k] for k in PAGE_KEYS[5:16]],
                         [64, 16, 256, 128, 0, 64, 32, 4000, 64, 8, 512])
        self.assertTrue(graph["nodes"]["nodes"])
        for row in graph["nodes"]["nodes"]:
            self.assertEqual(list(row), ROW_KEYS)
            for t in row["terminals"]:
                self.assertEqual(list(t), TERMINAL_KEYS)
        self.assertEqual(hs.graph_stdout(ADD), hs.graph_stdout(ADD))

    def test_f2_synthetic_graph(self):
        graph = self.read(s_bd())
        self.assertEqual(graph["summary"], {
            "nodes": 9, "terminals": 8, "signals": 2, "unowned_terminals": 1,
            "unresolved_refs": 1, "duplicate_term_uids": 1})
        rows = graph["nodes"]["nodes"]
        self.assertEqual([(r["node"], r["class_name"], r["uid"], r["diagram"], r["chain"])
                          for r in rows], [
            (0, "SL__select", 10, 1, ""), (1, "SL__prim", 21, 20, "10.0"),
            (2, "SL__label", 40, 1, ""), (3, "SL__label", 41, 1, ""),
            (4, "SL__flatSequence", 50, 1, ""), (5, "SL__sequenceFrame", 51, 1, ""),
            (6, "SL__sRN", 54, 53, "50.0"), (7, "SL__sRN", 60, 1, ""),
            (8, "SL__fPTerm", 70, 1, "")])
        select = rows[0]
        self.assertEqual((select["frames"], select["frame_count"], select["shown_frame"],
                          select["default_frame"], select["label"], select["selector_text"]),
                         ([20, 30], 2, 1, -1, "before", '"x"'))
        self.assertEqual([tup(t) for t in select["terminals"]], [
            (0, 11, 12, "nmxDCO", "Boolean", 0, "sink", [[60, 0]]),
            (1, 13, 15, None, None, None, None, [])])
        first = select["terminals"][0]
        self.assertEqual((first["flat_index"], first["i"]), (0, 2))
        self.assertEqual([tup(t) for t in rows[1]["terminals"]],
                         [(0, 22, 12, "nmxDCO", "Boolean", 1, "source", [[70, None]])])
        self.assertEqual(rows[1]["terminals"][0]["i"], 2)
        self.assertEqual((rows[2]["label"], rows[2]["label_truncated"]), ("a" * 256, True))
        self.assertEqual((rows[3]["label"], rows[3]["label_hex"], rows[3]["label_truncated"]),
                         (None, "e974", False))
        self.assertEqual((rows[4]["frames"], rows[4]["terminals"]), ([53], []))
        frame = rows[5]
        self.assertEqual((frame["frame_of"], frame["frames"], frame["frame_count"]),
                         ("50.0", None, None))
        self.assertEqual([(t["slot"], t["uid"], t["dco"], t["dco_class"])
                          for t in frame["terminals"]], [(0, 52, 56, None)])
        self.assertEqual([(t["slot"], t["uid"]) for t in rows[6]["terminals"]], [(0, 55)])
        self.assertEqual([tup(t) for t in rows[7]["terminals"]],
                         [(0, 61, 62, "bDConstDCO", "Boolean", 0, "source",
                           [[10, 0], [None, None]])])
        self.assertEqual(rows[7]["terminals"][0]["const"], {
            "value": {"form": "boolean", "width": 1, "body_width": 1, "value": True},
            "reason": None})
        self.assertEqual(rows[8]["label"], "x in")
        self.assertEqual([tup(t) for t in rows[8]["terminals"]],
                         [(None, 70, 71, "fPDCO", "NumInt32", 1, "sink", [[21, 0]])])
        self.assertEqual(rows[8]["terminals"][0]["flat_index"], 1)
        self.assertNotIn(58, [r["uid"] for r in rows])
        self.assertNotIn(59, [r["uid"] for r in rows])

    def test_f2b_loop_tunnel_inner_type(self):
        """With the field, without it, and with a field naming a missing DCO."""
        def outer(uid, dco, *kids):
            return term(uid, obj(34, dco, s8(283, 2), *kids, tag=48))

        inner_dco = obj(35, 101, s8(283, 1), tag=117)
        inside = obj(29, 21, lst(268, term(110, ref(100)), term(120, ref(102)),
                                 term(130, ref(103))))
        loop = obj(32, 10, lst(268, outer(111, 100, inner_dco), outer(121, 102),
                               outer(131, 103, hs.leaf(117, b"", uid=999))),
                   lst(63, obj(27, 20, lst(164, inside))))
        graph = self.read(top([loop]))
        got = {t["uid"]: (t["type"], t["flat_index"])
               for row in graph["nodes"]["nodes"] for t in row["terminals"]}
        element, whole = ("Boolean", 0), ("NumInt32", 1)
        self.assertEqual(got, {110: element, 111: whole, 120: whole, 121: whole,
                               130: whole, 131: whole})

    def test_f3_caps(self):
        graph = self.read(caps_heap())
        self.assertEqual(graph["nodes"]["total_nodes"], 35)
        deep, wide = graph["nodes"]["nodes"][33:]
        self.assertEqual((deep["uid"], deep["diagram"]), (1000, 200))
        self.assertEqual(deep["chain"], "/".join(f"{uid}.0" for uid in range(131, 99, -1)))
        self.assertTrue(deep["chain_truncated"])
        self.assertEqual((deep["terminal_count"], deep["terminals_truncated"],
                          len(deep["terminals"])), (70, True, 64))
        first = deep["terminals"][0]
        self.assertEqual((first["peer_count"], first["peers"]),
                         (20, [[1000, k] for k in range(1, 17)]))
        self.assertEqual((wide["uid"], wide["frame_count"], wide["frames"]),
                         (90, 70, list(range(3000, 3064))))

    def paging(self, raw, *extra):
        code, result = hs.graph_of_bytes(self, raw, *extra)
        self.assertEqual(code, 0, result["message"])
        page = result["diagram_graph"]["nodes"]
        self.assertEqual(len(page["nodes"]), page["returned"])
        return page["returned"], page["next_offset"]

    def test_f4_paging_terminals(self):
        raw = built(page_heap(100, 64), s_fp())
        self.assertEqual(self.paging(raw, "--limit", "1000"), (62, 62))
        self.assertEqual(self.paging(raw), (62, 62))
        self.assertEqual(self.paging(raw, "--offset", "62"), (38, None))
        raw = built(page_heap(2, 64), s_fp())
        self.assertEqual(self.paging(raw, "--limit", "1"), (1, 1))
        self.assertEqual(self.paging(raw, "--offset", "5"), (0, None))

    def test_f5_paging_constants(self):
        raw = built(const_heap(70), s_fp())
        self.assertEqual(self.paging(raw), (64, 64))
        self.assertEqual(self.paging(raw, "--offset", "64"), (6, None))

    def test_f6_output_bound(self):
        path = self.write("worst.vi", built(worst_heap(), s_fp()))
        code, out = hs.graph_stdout(path, "BDHb", "--offset", "32", "--limit", "1000")
        self.assertEqual(code, 0)
        graph = json.loads(out)["diagram_graph"]
        self.assertEqual((graph["nodes"]["returned"], graph["nodes"]["next_offset"]), (1000, 1032))
        self.assertEqual([graph["summary"][k] for k in SUMMARY_KEYS[:3]], [1033, 4016, 4000])
        self.assertLessEqual(len(out), 14000000)

    def refuse(self, raw, reason, code=2, *extra):
        got, result = hs.graph_of_bytes(self, raw, *extra)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertIsNone(result["diagram_graph"])
        self.assertNotEqual(result["status"], "read")
        return result

    def test_f7_refusals(self):
        raw = built(s_bd(), s_fp())
        for name in ("BDHb", "FPHb", "VCTP"):
            with self.subTest(missing=name):
                self.refuse(hs.rebuild(raw, drop={(name, 0)}), "heap-block-missing")
        for name in ("BDHb", "FPHb"):
            with self.subTest(prefix=name):
                bad = hs.with_heap(raw, b"\x00\x00\x00\x09", name)
                result = self.refuse(bad, "heap-length-prefix")
                self.assertTrue(result["message"].startswith(f"{name}: "), result["message"])
        self.refuse(hs.with_heap(raw, b"\x00\x00\x00\x09", "FPHb"), "heap-length-prefix", 2,
                    "--offset", "100")
        size5 = hs.heap(struct.pack(">H", 5 << 13 | hs.LEAF << 10 | 36))
        self.refuse(hs.with_heap(raw, size5), "heap-sizespec-5")
        self.refuse(hs.rebuild(raw, {("VCTP", 0): vctp_block(b"\x00\x00\x00\x01")}),
                    "type-list-malformed")
        path = self.write("good.vi", raw)
        code, result = hs.read_graph(path, "BDHb", hs.WRONG)
        self.assertEqual((code, result["reason"], result["diagram_graph"]),
                         (2, "original-hash", None))
        link = self.work / "link.vi"
        os.symlink(path, link)
        code, out, _ = rsrc.run_main_checked(hs.graph_argv(link, "BDHb", hs.WRONG))
        result = json.loads(out)
        self.assertEqual((code, result["reason"], result["diagram_graph"]),
                         (1, "path-not-regular-file", None))

    def test_f8_usage(self):
        for label, heap_name in (("other heap", "FPHb"), ("lowercase", "bdhb")):
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(hs.graph_argv(ADD, heap_name, None))
                result = json.loads(out)
                self.assertEqual(
                    (code, result["status"], result["reason"], result["diagram_graph"]),
                    (1, "error", "usage", None))
                self.assertEqual(result["limits"], hs.GRAPH_LIMITS)
        sha = rsrc.sha256_bytes(ADD.read_bytes())
        base = [hs.GRAPH_COMMAND, str(ADD), "--heap", "BDHb", "--expect-sha256", sha]
        for label, argv in {"no heap": [hs.GRAPH_COMMAND, str(ADD), "--expect-sha256", sha],
                            "no hash": base[:-2], "limit 0": base + ["--limit", "0"],
                            "limit 1001": base + ["--limit", "1001"],
                            "offset -1": base + ["--offset", "-1"],
                            "bad hash": base[:-1] + ["z" * 64]}.items():
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(argv)
                result = json.loads(out)
                self.assertEqual(
                    (code, result["reason"], result["diagram_graph"], result["limits"]),
                    (1, "usage", None, hs.GRAPH_LIMITS))

    def test_f9_real_process(self):
        proc = rs.run_cli(*hs.graph_argv(ADD, "BDHb", None, "--limit", "2"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        self.assertEqual(text, json.dumps(json.loads(text), indent=2) + "\n")
        self.assertEqual(proc.stderr, b"")

    def test_f10_docs(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings.count("## Reading slice 24: diagram graph"), 1)
        section = text[text.index("## Reading slice 24: diagram graph"):]
        self.assertIn(USAGE, section)
        self.assertIn(hs.GRAPH_LIMITS, section.splitlines())


if __name__ == "__main__":
    unittest.main()
