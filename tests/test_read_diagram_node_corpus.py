"""C1-C5 of `read-diagram-node` on the Actor Framework checkout.

Expected values: docs/research/0338-reading-slice39-measurements.md, `## Test values`. The whole
class skips without the prepared cache (`LABVIEW_ENVIRONMENT`, #1096).
"""
import contextlib
import hashlib
import io
import json
import unittest

import read_support as rs
from lvagent import cli

IAPM = ("Providers/MessageMakerProvider/Support/Is Actor Public Method.vi",
        "a1700c178a20546ecd96a07610c670b3a9a9486ebb348af963b719dd6ad9eaa4")
REGISTRY = ("Core/ActorFramework/tracing/Support/TDM Registry.vi",
            "228396eedc1596104ea429efe34a9d204a5efeeb19a9022f5771f5e077ce2880")
TRACE = ("Core/ActorFramework/tracing/Generate Custom Trace.vi",
         "72487c2aa72ba7e0cbfcde91648fed21c6ee43c815789634da69578c8f34073c")
CORE = ("Core/ActorFramework/Actor/Actor Core.vi",
        "135d50e68f002aea9c6a08d0265cc6178b326f1af99353755064c953eaec063c")


def brief(ends):
    return [(e["uid"], e["slot"], e["stop"], e["chain"]) for e in ends]


def vias(end):
    return [(v["dco"], v["structure_uid"]) for v in end["via"]]


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")

    def node(self, entry, uid, slot):
        name, sha = entry
        path = rs.cache_root() / name
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), sha)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cli.main(["read-diagram-node", str(path), "--expect-sha256", sha,
                             "--uid", str(uid),
                             *([] if slot is None else ["--slot", str(slot)])])
        self.assertEqual(code, 0)
        found = json.loads(out.getvalue())["diagram_node"]
        self.assertEqual([row["slot"] for row in found["rows"]], [slot])
        return found["node"], found["rows"][0]

    def test_c1_panel_terminal_and_subvi_through_a_case_tunnel(self):
        node, row = self.node(IAPM, 7188, 6)
        self.assertEqual((node["at"], node["chain"]), (8, []))
        self.assertEqual([(e["uid"], e["class_name"], e["label"], e["slot"], e["via"])
                          for e in row["from"]], [(460, "SL__fPTerm", "Validation", None, [])])
        self.assertEqual(brief(row["to"]), [(798, 6, "node", "7188.1")])
        self.assertEqual(row["to"][0]["label"], "Is Actor Class or Interface.vi")
        self.assertEqual(vias(row["to"][0]), [(1106, 7188)])

    def test_c2_two_sinks_one_of_them_leaving_the_case(self):
        node, row = self.node(IAPM, 798, 4)
        self.assertEqual([(c["uid"], c["frame"], c["ranges"]) for c in node["chain"]],
                         [(7188, 1, [[1, 1, 0, 0]])])
        self.assertEqual([(e["uid"], e["slot"]) for e in row["to"]], [(282, 1), (425, None)])
        self.assertEqual((row["to"][0]["class_name"], row["to"][0]["chain"], row["to"][0]["via"]),
                         ("SL__prim", "7188.1", []))
        self.assertEqual((row["to"][1]["class_name"], row["to"][1]["label"]),
                         ("SL__fPTerm", "is actor interface?"))
        self.assertEqual(vias(row["to"][1]), [(327, 7188)])

    def test_c3_loop_tunnel_to_a_case_selector(self):
        _, row = self.node(REGISTRY, 1238, None)  # a panel terminal: no slot
        self.assertEqual(brief(row["to"]), [(1187, 0, "selector", "1161.0")])
        end = row["to"][0]
        self.assertEqual(end["class_name"], "SL__select")
        self.assertEqual([(v["dco"], v["dco_class"], v["structure_uid"]) for v in end["via"]],
                         [(1318, "SL__lpTun", 1161)])
        self.assertEqual((len(end["case_values"]["ranges"]), end["default_frame"]), (4, -1))

    def test_c4_constant_in_three_nested_structures(self):
        node, row = self.node(TRACE, 607, 11)
        self.assertEqual(brief(row["from"])[0][:3], (379, 5, "constant"))
        const = row["from"][0]["const"]["value"]
        self.assertEqual((const["value"], const["item"]["text"]), (2, "Get Notifier"))
        chain = node["chain"]
        self.assertEqual([(c["uid"], c["class_name"], c["frame"], c["frame_count"], c["default"])
                          for c in chain],
                         [(409, "SL__commentNode", 1, 2, False),
                          (994, "SL__select", 0, 2, True),
                          (296, "SL__select", 2, 3, False)])
        self.assertEqual((chain[1]["ranges"], chain[2]["ranges"]),
                         ([[0, 0, 0, 0]], [[1, 1, 0, 0]]))
        self.assertEqual([s["text"] for s in chain[2]["strings"]], ["Time-Delayed Send Message Core"])

    def test_c5_left_shift_register_from_outside(self):
        _, row = self.node(CORE, 43, 2)
        self.assertEqual([(e["uid"], e["label"]) for e in row["from"]], [(403, "Actor in")])
        self.assertEqual([(e["label"], e["uid"], e["slot"]) for e in row["to"]],
                         [("Stop.vi", 120, 11), ("Receive Message.vi", 85, 10)])

    def test_c5_right_shift_register_from_outside(self):
        _, row = self.node(CORE, 43, 1)
        self.assertEqual(sorted((e["uid"], e["slot"]) for e in row["from"]),
                         [(85, 2), (227, 3), (403, None)])
        self.assertEqual([(e["label"], e["uid"], e["slot"]) for e in row["to"]],
                         [("Stop.vi", 120, 11)])


if __name__ == "__main__":
    unittest.main()
