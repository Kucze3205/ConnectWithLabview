"""`read-diagram-graph` on the `actor-framework/` files of the prepared cache (slice 24 [env]).

Spec: docs/research/0321-reading-slice24-spec.md `## Tests`. Expected values come from the spec,
from the measurements file (M `## Coverage`, `## Test values`), from `heapwires`/`heapvalues` and
from the test-side second method `heap_support.second_graph`, never from the output of the command
under test. Each class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import collections
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapgraph, heapvalues, heapwires

SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.files = rsrc.cache_vi_files()["actor-framework"]
        cls.graphs = []
        for path in cls.files:
            raw = path.read_bytes()
            cls.graphs.append((path, raw, heapgraph.graph(raw, "BDHb", 0, 1000)))

    def terminals(self, graph):
        return [(row, t) for row in graph["nodes"]["nodes"] for t in row["terminals"]]

    def test_c1_totals(self):
        self.assertEqual(len(self.files), 415)
        total, listed, widest = collections.Counter(), 0, 0
        for path, _raw, graph in self.graphs:
            total.update(graph["summary"])
            self.assertIsNone(graph["nodes"]["next_offset"], path.name)
            for row in graph["nodes"]["nodes"]:
                self.assertFalse(row["terminals_truncated"])
                widest = max(widest, row["terminal_count"])
                listed += len(row["terminals"])
        self.assertEqual({k: total[k] for k in self.graphs[0][2]["summary"]},
                         {"nodes": 7224, "terminals": 30798, "signals": 9302,
                          "unowned_terminals": 0, "unresolved_refs": 0, "duplicate_term_uids": 0})
        self.assertEqual((listed, widest), (30798, 25))

    def test_c2_wires(self):
        checked = 0
        for path, raw, graph in self.graphs:
            where = collections.defaultdict(list)
            for row, t in self.terminals(graph):
                where[t["uid"]].append((row["uid"], t["slot"]))
            signals = heapwires.collect(hs.heap_of(raw, "BDHb"), 0, 1000)[2]["signals"]
            for signal in signals:
                for t in signal["terminals"]:
                    checked += 1
                    self.assertEqual(where[t["uid"]], [(t["node"]["uid"], t["term_index"])],
                                     (path.name, t["uid"]))
        self.assertEqual(checked, 19478)

    def test_c3_constants(self):
        found, reasons = 0, collections.Counter()
        for path, raw, graph in self.graphs:
            constants = [t for _row, t in self.terminals(graph) if t["const"] is not None]
            if not constants:
                continue
            page = heapvalues.values(raw, "BDHb", "OF__ConstValue", 0, 1000, types=True)
            readings = {r["enclosing"][-1]["uid"]:
                        (r["type"]["reading"], r["type"]["reading_reason"])
                        for r in page["values"]["rows"]}
            for t in constants:
                found += 1
                reasons[t["const"]["reason"]] += 1
                self.assertEqual((t["const"]["value"], t["const"]["reason"]), readings[t["dco"]],
                                 (path.name, t["uid"]))
        self.assertEqual(found, 1177)
        self.assertEqual((reasons["element-unread"], reasons["type-not-scalar"]), (11, 43))

    def test_c4_counts(self):
        fronts, labelled, unwired, widest = 0, 0, 0, 0
        pairs = collections.Counter()
        for _path, _raw, graph in self.graphs:
            for row in graph["nodes"]["nodes"]:
                if row["class_name"] == "SL__fPTerm":
                    fronts += 1
                    labelled += row["label"] is not None or row["label_hex"] is not None
            for _row, t in self.terminals(graph):
                unwired += t["signal"] is None
                widest = max(widest, t["peer_count"])
                if t["pair"] is not None:
                    pairs[t["dco_class"]] += 1
        self.assertEqual((fronts, labelled, unwired, widest), (1655, 1655, 11320, 8))
        self.assertEqual(dict(pairs), {"SL__lSR": 240, "SL__flatSeqTun": 36,
                                       "SL__leftFeedback": 2, "SL__initFeedback": 2})

    def test_c5_second_method(self):
        for path, raw, graph in self.graphs:
            summary, rows = hs.second_graph(hs.heap_of(raw, "BDHb"), hs.heap_of(raw, "FPHb"))
            got = [{**row, "terminals": [{k: v for k, v in t.items()
                                          if k not in ("type", "flat_index", "const", "label",
                                                       "label_hex", "label_bytes",
                                                       "label_truncated")}
                                         for t in row["terminals"]]}
                   for row in graph["nodes"]["nodes"]]
            self.assertEqual(graph["summary"], summary, path.name)
            self.assertEqual(got, rows, path.name)


class WorkedVIs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)

    def read(self, name, sha, nodes, terminals, signals):
        """The rows of the VI `name`, with the checks that hold for all four worked VIs."""
        path = rs.cache_root() / name
        raw = path.read_bytes()
        self.assertEqual(rsrc.sha256_bytes(raw), sha)
        code, result = hs.read_graph(path)
        self.assertEqual(code, 0, result["message"])
        graph = result["diagram_graph"]
        self.assertEqual(graph["summary"], {
            "nodes": nodes, "terminals": terminals, "signals": signals, "unowned_terminals": 0,
            "unresolved_refs": 0, "duplicate_term_uids": 0})
        return raw, graph["nodes"]["nodes"]

    def joins(self, raw, rows, wires, constants):
        """The wire and constant counts of M, each against the slice 22 and 19 readers."""
        where = collections.defaultdict(list)
        for row in rows:
            for t in row["terminals"]:
                where[t["uid"]].append((row["uid"], t["slot"]))
        ends = [t for s in heapwires.collect(hs.heap_of(raw, "BDHb"), 0, 1000)[2]["signals"]
                for t in s["terminals"]]
        self.assertEqual(len(ends), wires)
        for t in ends:
            self.assertEqual(where[t["uid"]], [(t["node"]["uid"], t["term_index"])])
        page = heapvalues.values(raw, "BDHb", "OF__ConstValue", 0, 1000, types=True)
        readings = {r["enclosing"][-1]["uid"]: r["type"]["reading"] for r in page["values"]["rows"]}
        found = [t for row in rows for t in row["terminals"] if t["const"] is not None]
        self.assertEqual(len(found), constants)
        for t in found:
            self.assertEqual(t["const"]["value"], readings[t["dco"]])

    def node(self, rows, uid):
        found = [row for row in rows if row["uid"] == uid]
        self.assertEqual(len(found), 1, uid)
        return found[0]

    def terminal(self, row, slot):
        t = next(t for t in row["terminals"] if t["slot"] == slot)
        return (t["slot"], t["uid"], t["dco"], t["dco_class"].removeprefix("SL__"), t["type"],
                t["signal"], t["role"], t["peers"])

    def assert_fields(self, row, **expected):
        self.assertEqual({k: row[k] for k in expected}, expected, row["uid"])

    def test_t1_add_dev_dist(self):
        raw, rows = self.read(
            "Tooling/support/Add dev dist if present.vi",
            "7ea716a2adc5fd3cf117a51b7adce93411f0cd9fad07e664af454b4980edaf20", 13, 43, 13)
        select = rows[3]
        self.assert_fields(select, node=3, class_name="SL__select", uid=572, diagram=3, chain="",
                           frames=[588, 594], shown_frame=1, selector_text=" True ")
        self.assertEqual([self.terminal(select, k) for k in range(4)], [
            (0, 604, 600, "caseSel", "Boolean", 7, "sink", [[752, 0]]),
            (1, 889, 879, "selTun", "Path", 6, "sink", [[323, 0]]),
            (2, 917, 907, "selTun", "Array", 5, "sink", [[72, None]]),
            (3, 948, 938, "selTun", "Array", 4, "source", [[239, None]])])
        self.assert_fields(self.node(rows, 502), class_name="SL__iUse",
                           label="Check if File or Folder Exists.vi")
        self.assert_fields(self.node(rows, 72), class_name="SL__fPTerm", label="paths in")
        self.assert_fields(self.node(rows, 239), class_name="SL__fPTerm", label="paths out")
        constant = self.node(rows, 7)
        self.assertEqual(constant["class_name"], "SL__sRN")
        self.assertEqual(self.terminal(constant, 2),
                         (2, 376, 374, "bDConstDCO", "Path", 11, "source", [[323, 1]]))
        value = next(t for t in constant["terminals"] if t["slot"] == 2)["const"]["value"]
        self.assertEqual(value["form"], "path")
        self.assertEqual(value["value"]["ident"], "PTH0")
        self.assertEqual([c["text"] for c in value["value"]["components"]], ["", "", "dist"])
        self.joins(raw, rows, 29, 1)

    def test_t2_actor_core(self):
        raw, rows = self.read(
            "Core/ActorFramework/Actor/Actor Core.vi",
            "135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c", 33, 154, 47)
        self.assert_fields(self.node(rows, 354), class_name="SL__select", chain="",
                           frames=[592, 586], selector_text=" No Error ")
        self.assert_fields(self.node(rows, 1120), class_name="SL__commentNode", chain="354.0",
                           frames=[1154, 1163], shown_frame=1)
        self.assert_fields(self.node(rows, 43), class_name="SL__whileLoop", chain="354.0")
        self.assert_fields(self.node(rows, 265), class_name="SL__select", chain="354.0/43.0",
                           frames=[565, 552])
        self.assert_fields(self.node(rows, 1187), class_name="SL__select",
                           chain="354.0/43.0/265.0", frames=[1195, 1201], selector_text=" Error ")
        self.joins(raw, rows, 97, 4)

    def test_t3_send_last_ack(self):
        raw, rows = self.read(
            "Core/ActorFramework/LastAck/Send Last Ack.vi",
            "3f9b7c47ba366ab122e848b783a2f3848054096598c11a0e51097e9713ca8d22", 12, 24, 7)
        self.assert_fields(self.node(rows, 188), class_name="SL__flatSequence", frames=[205])
        frame = self.node(rows, 200)
        self.assert_fields(frame, class_name="SL__sequenceFrame", chain="", frame_of="188.0")
        outer = self.terminal(frame, 0)
        self.assertEqual(outer[:5], (0, 322, 316, "seqTun", "Cluster"))
        inner = self.node(rows, 209)
        self.assert_fields(inner, class_name="SL__sRN", chain="188.0")
        self.assertEqual(self.terminal(inner, 0)[2], 316)
        constant = self.node(rows, 7)
        self.assertEqual(self.terminal(constant, 1),
                         (1, 357, 355, "bDConstDCO", "Refnum", 6, "source", [[361, 1]]))
        const = next(t for t in constant["terminals"] if t["slot"] == 1)["const"]
        self.assertEqual(const["value"]["form"], "class-refnum")
        self.joins(raw, rows, 14, 1)

    def test_t4_release_priority_queue(self):
        raw, rows = self.read(
            "Core/ActorFramework/Message Priority Queue/Release Priority Queue.vi",
            "906630c8a35afc06b5cbc45aa802102589c49f92e0cd5297f75e8f8a3648af36", 17, 54, 22)
        loop = self.node(rows, 853)
        self.assert_fields(loop, class_name="SL__forLoop", frames=[861])
        self.assertEqual(self.terminal(loop, 3),
                         (3, 189, 179, "lSR", "Array", 16, "sink", [[7, 3]]))
        self.assertEqual(self.terminal(loop, 5),
                         (5, 620, 610, "lSR", "Cluster", 9, "sink", [[154, 5]]))
        self.assertEqual({t["slot"]: t["pair"] for t in loop["terminals"] if t["slot"] in (3, 5)},
                         {3: 172, 5: 603})
        inner = self.node(rows, 877)
        self.assertEqual(inner["class_name"], "SL__sRN")
        for slot, uid, dco in ((4, 188, 179), (6, 619, 610)):
            t = self.terminal(inner, slot)
            self.assertEqual((t[1], t[2], t[6]), (uid, dco, "source"))
        constants = [(row, t) for row in rows for t in row["terminals"] if t["const"] is not None]
        self.assertEqual(len(constants), 1)
        row, t = constants[0]
        self.assertEqual(self.terminal(row, t["slot"]),
                         (3, 388, 386, "bDConstDCO", "Array", 16, "source", [[853, 3]]))
        self.assertEqual(t["const"], {"value": None, "reason": "type-not-scalar"})
        self.joins(raw, rows, 44, 1)

    def test_t5_indexed_tunnel_inner_type(self):
        path = rs.cache_root() / "Providers/MessageRescripter/Support/Derive Target Method Name.vi"
        raw = path.read_bytes()
        self.assertEqual(rsrc.sha256_bytes(raw),
                         "eff885922731da2cbdf5890cb13369a52083fc56010503081693686548d99c9f")
        rows = heapgraph.graph(raw, "BDHb", 0, 1000)["nodes"]["nodes"]
        got = {t["uid"]: (row["uid"], t["slot"], t["type"], t["flat_index"])
               for row in rows for t in row["terminals"]}
        # inner terminals: the element type; outer terminals: the array type
        self.assertEqual(got[95], (131, 2, "Refnum", 21))
        self.assertEqual(got[1238], (1260, 2, "Refnum", 46))
        self.assertEqual(got[92][2:], ("Array", 59))
        self.assertEqual(got[1235][2:], ("Array", 47))


if __name__ == "__main__":
    unittest.main()
