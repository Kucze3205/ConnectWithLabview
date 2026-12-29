"""Function names in the diagram commands (contract docs/research/0341-primitive-names.md)."""
import json
import pathlib
import re
import runpy
import unittest

import heap_support as hs
import rsrc_support as rsrc
from lvagent import heapnode
from test_read_diagram_graph_cli import built, lst, obj, ref, s_fp, signal, term, top

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs/research/0341-primitive-names.md"
POC = ROOT / "docs/research/poc"
SIX = POC / "primitives"
AUTHORING = POC / "pair/fixtures/authoring.md"
ADD = {(1050, 103): "Add"}  # no label: named by AUTHORING
FIVE = SIX / "05-Controls to Connector Pane.vi"
KEYS = ["primResID", "primIndex", "name", "operand_slots"]
ORDER = ("function.operand_slots is [slot of the first operand, slot of the second], null when "
         "not known. Only Subtract is entered: first minus second, from one file the owner ran in "
         "LabVIEW 2026 26.1.1f1 (#1463: x = 7, y = 3 gave 4; x is on slot 2)")
PROVENANCE = {"entries": 27,
              "made_from": ("labels shown on functions in six actor-framework VIs; "
                            "Add: the owner's authoring record of two fixture VIs"),
              "declared_versions": ["26008000", "26118001"], "checked_in_labview": False,
              "operand_order": ORDER}

# (file, sha256, uid, function, label); the label is checked only where C states it
FILES = (
    ("primitives/01-Build Concrete Do.vi",
     "b940df7837ce9a2ae9eda25a0fd50aede749a70d5dd41655e05f70f7adca8366",
     1240, (1419, 193, "Build Path")),
    ("primitives/04-Launch Actor Core.vi",
     "3f04340420537a0f4fd17622d1796337efa23d996699e9dee658741ff1e19ae1",
     673, (1113, None, "Equal To 0?")),
    ("primitives/04-Launch Actor Core.vi",
     "3f04340420537a0f4fd17622d1796337efa23d996699e9dee658741ff1e19ae1",
     628, (1064, 29, None)),
    ("primitives/05-Controls to Connector Pane.vi",
     "e9ac9ca5a870a30bc918a6d3ddc45c96f3ab68edb296cca548034f8db98d92e4",
     442, (1058, 35, "Decrement")),
    ("pair/fixtures/subtract-normal.vi",
     "5edd0ebd79313b982b38b80616d5e58984e405f791245a1369fc94179ccc82c4",
     355, (1051, 104, "Subtract")),
    ("pair/fixtures/add-normal.vi",
     "b928beb485b0cd8a7a54453a610e515d6e591ffee31a8ed17c89f23c4a8c7698",
     285, (1050, 103, "Add")),
    ("pair/fixtures/add-separate.vi",
     "ae30143dae74c4665d5286cc2183d9cbbbf2ec9c01365f36aab724d4fe5ed15e",
     285, (1050, 103, "Add")),
)

# (OF__primResID body, OF__primIndex body, function); None is an absent entry
SYNTHETIC = (
    ("058b", "00c1", (1419, 193, "Build Path")),
    ("058b", "00c2", (1419, 194, None)),
    ("058b", "c1", (1419, -63, None)),
    ("058b", None, (1419, None, None)),
    ("0459", None, (1113, None, "Equal To 0?")),
    ("0459", "0000000001", (1113, None, None)),
    (None, "00c1", (None, 193, None)),
    ("0422", "23", (1058, 35, "Decrement")),
)


def pair_leaves(res, index):
    return [hs.leaf(tag, bytes.fromhex(body)) for tag, body in ((203, res), (202, index))
            if body is not None]


def prim(uid, res, index, *kids, cls=47):
    return obj(cls, uid, *pair_leaves(res, index), *kids)


def function(values):
    slots = [2, 1] if values[:2] == (1051, 104) else None
    return dict(zip(KEYS, (*values, slots)))


def slots_by_second_parser(raw):
    """`{panel label: slot}` of the one function node, by the test support's own heap walk."""
    def tree(kind):
        root = {"attrs": {}, "tag": None, "body": b"", "kids": []}
        stack = [root]
        for e in hs.second_parse(hs.heap_of(raw, kind)):
            if e["scope"] == 2:
                stack.pop()
                continue
            node = {"attrs": dict(e["attrs"]), "tag": e["tag"], "body": e["body"], "kids": []}
            stack[-1]["kids"].append(node)
            if e["scope"] == 0:
                stack.append(node)
        return root

    def every(node):
        yield node
        for kid in node["kids"]:
            yield from every(kid)

    def terms(node):  # the uids in the termList (tag 268)
        return [t["attrs"][-3] for k in node["kids"] if k["tag"] == 268 for t in k["kids"]]

    diagram, panel = list(every(tree("BDHb"))), list(every(tree("FPHb")))
    prim, = [n for n in diagram if n["attrs"].get(-2) == 47]
    signals = [terms(n) for n in diagram if n["attrs"].get(-2) == 23]
    found = {}
    for slot, uid in enumerate(terms(prim)):
        ends, = [s for s in signals if uid in s]
        other, = [u for u in ends if u != uid]
        front, = [n for n in diagram if n["attrs"].get(-3) == other and n["kids"]]
        dco, = [k["attrs"][-3] for k in front["kids"] if k["tag"] == 48]
        owner, = [n for n in panel
                  if n["attrs"].get(-3) == dco and n["attrs"].get(-2) == 18]
        name = next(n for n in every(owner) if n["attrs"].get(-2) == 10)  # its first label
        label, = [n["body"] for n in every(name) if n["tag"] == 3]
        found[label.decode("ascii")] = slot
    return found


def after(keys, name):
    return keys[keys.index(name) + 1]


class Table(unittest.TestCase):
    def names(self):
        from lvagent import primnames
        return primnames.NAMES

    def test_a_label_read_without_the_product(self):
        h = hs.heap_of(FIVE.read_bytes())
        at = 7459  # C `## Name table`, the row of Subtract
        self.assertEqual(h[at:at + 2], b"\xc4\x22")  # an OF__text leaf with a counted body
        self.assertEqual(h[at + 3:at + 3 + h[at + 2]], self.names()[1051, 104].encode("ascii"))

    def test_equals_the_contract_table(self):
        rows = re.findall(r'^\| (\d+) \| (\d+|null) \| `"(.*)"` \|', CONTRACT.read_text(), re.M)
        want = {(int(r), None if i == "null" else int(i)): name for r, i, name in rows}
        self.assertEqual((len(rows), len(want)), (26, 26))
        self.assertEqual(self.names(), {**want, **ADD})

    def test_equals_the_labels_of_the_six_files(self):
        script = runpy.run_path(str(ROOT / "docs/research/0321-primitive-table.py"))
        labels = {}
        files = list(script["files_of"]([SIX]))
        for path in files:
            for node in script["prim_nodes"](path):
                if node["label"]:
                    labels.setdefault((node["primResID"], node["primIndex"]), set()).add(
                        node["label"])
        self.assertEqual((len(files), len(labels)), (6, 26))
        self.assertEqual(labels, {pair: {name} for pair, name in self.names().items()
                                  if pair not in ADD})

    def test_add_is_in_the_authoring_record(self):
        record = AUTHORING.read_text()
        self.assertRegex(record, r"\| `add-normal\.vi` \|.*, Add, ")
        self.assertRegex(record, r"\| `add-separate\.vi` \|.*diagram unchanged")
        self.assertEqual({k: self.names().get(k) for k in ADD}, ADD)


class Commands(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def node_of(self, path, uid, sha=None):
        sha = sha or rsrc.sha256_bytes(path.read_bytes())
        code, out, _ = rsrc.run_main_checked(
            ["read-diagram-node", str(path), "--expect-sha256", sha, "--uid", str(uid)], [path])
        result = json.loads(out)
        self.assertEqual(code, 0, result["message"])
        return result

    def graph_of(self, path, sha=None):
        code, result = hs.read_graph(path, "BDHb", sha, "--limit", "1000")
        self.assertEqual(code, 0, result["message"])
        return result

    def synthetic(self, *nodes, signals=()):
        return self.write("synthetic.vi", built(top(list(nodes), [], list(signals)), s_fp()))

    def test_the_files(self):
        for name, sha, uid, values in FILES:
            with self.subTest(file=name, uid=uid):
                path = POC / name
                rows = self.graph_of(path, sha)["diagram_graph"]["nodes"]["nodes"]
                row, = [r for r in rows if r["uid"] == uid]
                head = self.node_of(path, uid, sha)["diagram_node"]["node"]
                for found in (row, head):
                    self.assertEqual(found["function"], function(values))
                    self.assertEqual(list(found["function"]), KEYS)
                if values[2] == "Subtract":
                    self.assertIsNone(row["label"])

    def test_operand_slots_against_a_second_parser(self):
        for name, uid in (("add-separate", 285), ("subtract-separate", 139),
                          ("subtract-normal", 355)):
            with self.subTest(file=name):
                path = POC / "pair/fixtures" / (name + ".vi")
                slots = slots_by_second_parser(path.read_bytes())
                self.assertEqual(slots, {"result": 0, "y": 1, "x": 2})  # x: the upper input
                head = self.node_of(path, uid)["diagram_node"]["node"]
                want = [slots["x"], slots["y"]] if name.startswith("subtract") else None
                self.assertEqual(head["function"]["operand_slots"], want)

    def test_the_synthetic_pairs(self):
        path = self.synthetic(*[prim(100 + k, res, index, lst(268))
                                for k, (res, index, _) in enumerate(SYNTHETIC)])
        rows = self.graph_of(path)["diagram_graph"]["nodes"]["nodes"]
        found = {r["uid"]: r["function"] for r in rows if r["class_name"] == "SL__prim"}
        for k, (res, index, values) in enumerate(SYNTHETIC):
            with self.subTest(res=res, index=index):
                self.assertEqual(found[100 + k], function(values))
                head = self.node_of(path, 100 + k)["diagram_node"]["node"]
                self.assertEqual(head["function"], function(values))

    def test_other_class_and_stored_label(self):
        label = obj(10, 9, obj(1, None, hs.leaf(3, b"Critical Priority"), tag=270), tag=127)
        path = self.synthetic(prim(100, "058b", "00c1", lst(268), cls=29),
                              prim(101, "0421", "22", label, lst(268)))
        rows = {r["uid"]: r for r in self.graph_of(path)["diagram_graph"]["nodes"]["nodes"]}
        self.assertNotEqual(rows[100]["class_name"], "SL__prim")
        self.assertIsNone(rows[100]["function"])
        self.assertEqual((rows[101]["label"], rows[101]["function"]),
                         ("Critical Priority", function((1057, 34, None))))

    def test_places_and_order(self):
        inner = obj(27, 20, lst(303, prim(21, "0422", "23", lst(268, term(22, ref(12))))))
        case = obj(44, 10, lst(268, term(11)), lst(63, inner))
        path = self.synthetic(case, prim(30, "041b", "68", lst(268, term(31))),
                              signals=[signal(80, 31, 11, 999), signal(81, 22, 12)])
        result = self.graph_of(path)
        graph = result["diagram_graph"]
        self.assertEqual(after(list(graph), "rule"), "function_names")
        self.assertEqual(graph["function_names"], PROVENANCE)
        for row in graph["nodes"]["nodes"]:
            self.assertEqual(after(list(row), "class_name"), "function")
            for item in row["chain"]:
                self.assertNotIn("function", item)

        code, texts = hs.read_graph(path, "BDHb", None, "--texts")
        self.assertEqual(code, 0, texts["message"])
        self.assertNotIn("function_names", texts["diagram_graph"])  # no `rule`, no node rows

        result = self.node_of(path, 30)
        node = result["diagram_node"]
        self.assertEqual(after(list(node), "save_versions"), "function_names")
        self.assertEqual(node["function_names"], PROVENANCE)
        self.assertEqual(after(list(node["node"]), "class_name"), "function")
        self.assertEqual(node["node"]["function"], function((1051, 104, "Subtract")))
        ends = [end for row in node["rows"] for d in ("from", "to") for end in row[d]]
        for end in ends:
            self.assertEqual(after(list(end), "class_name"), "function")
        self.assertIn((None, None), [(e["uid"], e["function"]) for e in ends])  # the ref 999
        self.assertIn((10, None), [(e["uid"], e["function"]) for e in ends])
        inner_node = self.node_of(path, 21)["diagram_node"]["node"]
        self.assertEqual(inner_node["function"]["name"], "Decrement")
        for item in inner_node["chain"]:
            self.assertNotIn("function", item)

    def test_a_prim_end_and_the_limit_texts(self):
        path = self.synthetic(prim(30, "041b", "68", lst(268, term(31))),
                              prim(40, "0422", "23", lst(268, term(41))),
                              signals=[signal(80, 31, 41)])
        result = self.node_of(path, 30)
        end, = result["diagram_node"]["rows"][0]["to"]
        self.assertEqual((end["uid"], end["function"]), (40, function((1058, 35, "Decrement"))))
        clause = ("a function is named only by function.name, from a table made from labels of one "
                  "LabVIEW version and an authoring record, not checked in LabVIEW,")
        self.assertIn(clause, heapnode.LIMITS)
        self.assertEqual(result["limits"], heapnode.LIMITS)
        limits = self.graph_of(path)["limits"]
        self.assertIn("A node is not given a callee name, function.name is looked up from two stored "
                      "numbers in a table made from labels of one LabVIEW version and an authoring "
                      "record (not read from this file, not checked in LabVIEW),", limits)


if __name__ == "__main__":
    unittest.main()
