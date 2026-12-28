"""`read-diagram-node` on built heaps (reading slice 39, never skipped).

Contract: docs/research/0338-reading-slice39-measurements.md. Expected values are those of its
`## Test values` and `## Choice`, or follow from its `## Layout rule` on heaps written by the
test-side builders; none is taken from the output of the command under test. No LabVIEW was run.
"""
import contextlib
import io
import json
import unittest
from unittest import mock

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import cli, heapnames, heapread
from test_read_diagram_graph_cli import built, const, lst, obj, ref, s_fp, signal, term, top
from test_read_diagram_graph_modes import entry_range, number, select, texts

COMMAND = "read-diagram-node"
SEL, SRN, IUSE, TUN, SELECTOR = 44, 29, 49, 45, 46
LPTUN, LSR, RSR, LMAX, TIMEOUT, FLOOP = 34, 39, 40, 38, 216, 32
RSR_DCO = next(tag for tag, name in heapnames.FIELD_TAGS.items() if name == "OF__rsrDCO")
NODE_KEYS = ["block", "save_versions", "function_names", "node", "terminals_total", "offset", "limit",
             "returned",
             "next_offset", "end_limit", "depth_limit", "rows"]
NAME_KEYS = [name + suffix for name in ("node_name", "method_name", "xnode_name")
             for suffix in ("", "_hex", "_truncated")]
LABEL_KEYS = ["label", "label_hex", "label_bytes", "label_truncated"]
ITEM_KEYS = ["item_name_count", "item_names", "item_names_truncated"]
HEAD_KEYS = (["uid", "at", "class_name", "function"] + LABEL_KEYS + NAME_KEYS
             + ["frame_of", "chain", "chain_truncated", "case_values", "default_frame",
                "terminal_count", "unwired"])
ROW_KEYS = (["slot", "uid", "dco", "dco_class", "role", "type"] + LABEL_KEYS + ["const"]
            + ITEM_KEYS + ["from_total", "from_truncated", "from_depth_cut", "from",
                           "to_total", "to_truncated", "to_depth_cut", "to"])
END_KEYS = (["uid", "at", "slot", "class_name", "function"] + LABEL_KEYS + NAME_KEYS
            + ["chain", "dco", "dco_class", "type", "terminal_label", "terminal_label_hex",
               "terminal_label_bytes", "terminal_label_truncated", "const", "stop", "via"])


def dco(cls, uid):
    return obj(cls, uid, tag=48)


def node(cls, uid, *terms):
    return obj(cls, uid, lst(268, *terms))


def diagram(uid, nodes=(), signals=()):
    return obj(27, uid, lst(303, *nodes), lst(233, *signals))


def structure(cls, uid, terms, *diagrams, extra=()):
    return obj(cls, uid, lst(268, *terms), lst(63, *diagrams), *extra)


def heap_of_build(sinks):
    inner = diagram(20, [node(SRN, 21, term(22, dco(TUN, 30))),
                         *[node(IUSE, 100 + k, term(200 + k, ref(300 + k))) for k in range(sinks)]],
                    [signal(81, 22, *[200 + k for k in range(sinks)])])
    empty = obj(27, 23, lst(303, node(SRN, 24, term(25, ref(30)))))
    case = obj(SEL, 10, lst(268, term(11, ref(30))), lst(63, inner, empty))
    return top([case], [node(SRN, 40, const(41, 42))], [signal(80, 41, 11)])


def raw_of(h):
    return hs.with_heap(hs.fixture(hs.ADD).read_bytes(), h)


class Workspace(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def run_node(self, raw, *extra, code=0, reason=None, sha=None):
        path = self.write("synthetic.vi", raw)
        got, out, _ = rsrc.run_main_checked(
            [COMMAND, str(path), "--expect-sha256", sha or rsrc.sha256_bytes(raw), *extra], [path])
        result = json.loads(out)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        return result

    def read(self, raw, uid, slot=None, *extra):
        argv = ["--uid", str(uid)] + ([] if slot is None else ["--slot", str(slot)])
        return self.run_node(raw, *argv, *extra)["diagram_node"]

    def row(self, raw, uid, slot=0):
        found = self.read(raw, uid, slot)
        self.assertEqual((found["returned"], len(found["rows"])), (1, 1))
        return found["rows"][0]


def brief(ends):
    return [(e["uid"], e["slot"], e["stop"], e["chain"],
             [(v["dco"], v["structure_uid"]) for v in e["via"]]) for e in ends]


class Built(Workspace):
    """C `## Test values`, "Built diagrams"."""

    def test_the_builder_writes_the_bytes_of_the_contract(self):
        self.assertEqual(heap_of_build(1).hex(), "".join("""
00000127001810f502fe001bfd0001014e101902fe002cfd000a012b101902fe0015fd000b144f01fd001e0819092b005e101902fe001bfd0014014e
101902fe001dfd0015012b101902fe0015fd0016104f02fe002dfd001e084f0819092b0819101902fe0031fd0064012b101902fe0015fd00c8144f01
fd012c0819092b0819094e0108101902fe0017fd0051012b142401fd0016142401fd00c8092b081909080819101902fe001bfd0017014e101902fe00
1dfd0018012b101902fe0015fd0019144f01fd001e0819092b0819094e0819085e0819094e00c3101902fe001dfd0028012b101902fe0015fd002910
4f02fe0013fd002a253a01266c01084f0819092b081908c30108101902fe0017fd0050012b142401fd0029142401fd000b092b0819090808f50818
""".split()))

    def test_tunnel_from_the_constant(self):
        found = self.read(raw_of(heap_of_build(1)), 40, 0)
        row = found["rows"][0]
        self.assertEqual((row["role"], row["dco_class"], row["from"], row["from_total"]),
                         ("source", "SL__bDConstDCO", [], 0))
        self.assertEqual(brief(row["to"]), [(100, 0, "node", "10.0", [(30, 10)])])
        self.assertEqual(row["to"][0]["via"], [{"dco": 30, "dco_class": "SL__selTun",
                                                "structure_uid": 10, "tunnel": None}])

    def test_tunnel_from_the_sink_inside(self):
        row = self.row(raw_of(heap_of_build(1)), 100)
        self.assertEqual(brief(row["from"]), [(40, 0, "constant", "", [(30, 10)])])
        self.assertEqual(row["from"][0]["const"], {"value": None, "reason": "width-mismatch"})
        self.assertEqual((row["to"], row["const"]), ([], None))

    def test_no_step_from_one_frame_to_its_sibling(self):
        row = self.row(raw_of(heap_of_build(1)), 24)
        self.assertEqual((row["role"], [(e["uid"], e["slot"]) for e in row["from"]], row["to"]),
                         (None, [(40, 0)], []))

    def test_several_sinks(self):
        row = self.row(raw_of(heap_of_build(3)), 40)
        self.assertEqual((row["to_total"], row["to_truncated"], [e["uid"] for e in row["to"]]),
                         (3, False, [100, 101, 102]))

    def test_seventeen_sinks_are_cut_to_sixteen(self):
        row = self.row(raw_of(heap_of_build(17)), 40)
        self.assertEqual((row["to_total"], row["to_truncated"], [e["uid"] for e in row["to"]]),
                         (17, True, list(range(100, 116))))

    def test_a_ref_that_no_node_owns_is_an_unresolved_end(self):
        raw = raw_of(top(n=[node(IUSE, 100, term(200))], s=[signal(80, 200, 999)]))
        row = self.row(raw, 100)
        self.assertEqual(row["to_total"], 1)
        end = row["to"][0]
        self.assertEqual(list(end), END_KEYS)
        self.assertEqual((end["uid"], end["at"], end["slot"], end["class_name"], end["stop"]),
                         (None, None, None, None, "unresolved"))

    def test_keys_and_order(self):
        result = self.run_node(raw_of(heap_of_build(1)), "--uid", "100")
        self.assertEqual(list(result)[-3:], ["gap", "limits", "diagram_node"])
        self.assertEqual((result["status"], result["command"]), ("read", COMMAND))
        self.assertIn("No LabVIEW was run", result["limits"])
        found = result["diagram_node"]
        self.assertEqual(list(found), NODE_KEYS)
        self.assertEqual(list(found["node"]), HEAD_KEYS)
        self.assertEqual(list(found["rows"][0]), ROW_KEYS)
        self.assertEqual(list(found["rows"][0]["from"][0]), END_KEYS)
        self.assertEqual((found["offset"], found["limit"], found["next_offset"],
                          found["end_limit"], found["depth_limit"]), (0, 16, None, 16, 64))
        head = found["node"]
        self.assertEqual((head["uid"], head["class_name"], head["terminal_count"], head["unwired"]),
                         (100, "SL__iUse", 1, 0))
        self.assertEqual(head["chain"], [
            {"uid": 10, "class_name": "SL__select", "label": None, "label_hex": None,
             "label_bytes": None, "label_truncated": None, "frame": 0, "frame_count": 2}])

    def test_at_is_the_node_ordinal_of_the_graph_command(self):
        raw = raw_of(heap_of_build(1))
        _, graph = hs.graph_of_bytes(self, raw, "--limit", "100")
        for row in graph["diagram_graph"]["nodes"]["nodes"]:
            found = self.run_node(raw, "--at", str(row["node"]))["diagram_node"]["node"]
            self.assertEqual((found["at"], found["uid"]), (row["node"], row["uid"]))

    def test_node_not_found(self):
        raw = raw_of(heap_of_build(1))
        for argv in (["--uid", "999"], ["--uid", "41"], ["--uid", "20"], ["--at", "500"]):
            result = self.run_node(raw, *argv, code=2, reason="node-not-found")
            self.assertEqual((result["status"], result["diagram_node"]), ("refused", None))

    def test_slot_not_found(self):
        self.run_node(raw_of(heap_of_build(1)), "--uid", "100", "--slot", "1",
                      code=2, reason="slot-not-found")

    def test_usage(self):
        raw = raw_of(heap_of_build(1))
        for argv in ([], ["--uid", "1", "--at", "1"], ["--uid", "1", "--limit", "0"],
                     ["--uid", "1", "--limit", "65"], ["--uid", "1", "--offset", "-1"],
                     ["--uid", "1", "--slot", "-1"]):
            result = self.run_node(raw, *argv, code=1, reason="usage")
            self.assertEqual(list(result)[-1], "diagram_node")

    def test_file_refusals_in_the_order_of_the_graph_command(self):
        raw = raw_of(heap_of_build(1))
        for argv, code, reason in (
                ([str(self.workdir_path("gone.vi")), "0" * 64], 1, "path-not-regular-file"),
                ([str(self.write("a.txt", b"no")), "0" * 64], 3, "unsupported-family"),
                ([str(self.write("b.vi", raw)), "0" * 64], 2, "original-hash")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                got = cli.main([COMMAND, argv[0], "--expect-sha256", argv[1], "--uid", "1"])
            self.assertEqual((got, json.loads(out.getvalue())["reason"]), (code, reason))
        with mock.patch.object(heapread, "MAX_SIZE", 8):
            self.run_node(raw, "--uid", "100", code=2, reason="file-too-large")

    def workdir_path(self, name):
        return self.write("here", b"").parent / name

    def test_offered(self):
        self.assertIn(COMMAND, rs.offered_commands())


class Stops(Workspace):
    def test_a_selector_is_an_end_and_the_trace_goes_on_inside(self):
        inner = diagram(20, [node(SRN, 21, term(22, dco(SELECTOR, 30))),
                             node(IUSE, 100, term(200))], [signal(81, 22, 200)])
        case = structure(SEL, 10, [term(11, ref(30))], inner,
                         extra=[lst(567, entry_range(0, 1, 1), entry_range(1, 2, 3)),
                                number(565, -1)])
        raw = raw_of(top([case, node(IUSE, 50, term(51))], s=[signal(80, 51, 11)]))
        ends = self.row(raw, 50)["to"]
        self.assertEqual(brief(ends), [(10, 0, "selector", "", []),
                                       (100, 0, "node", "10.0", [(30, 10)])])
        self.assertEqual(list(ends[0]), END_KEYS + ["case_values", "default_frame"])
        self.assertEqual((ends[0]["case_values"]["range_count"], ends[0]["default_frame"]), (2, -1))
        item = self.read(raw, 100)["node"]["chain"][0]
        self.assertEqual({k: item[k] for k in ("frame", "frame_count", "default", "ranges",
                                              "strings", "selector_type")},
                         {"frame": 0, "frame_count": 1, "default": False,
                          "ranges": [[1, 1, 0, 0]], "strings": [], "selector_type": None})

    def test_a_chain_item_lists_the_strings_of_its_frame(self):
        inner = [diagram(20 + k, [node(IUSE, 100 + k, term(200 + k))]) for k in range(2)]
        case = structure(SEL, 10, [], *inner,
                         extra=[lst(567, entry_range(0, 0, 0), entry_range(1, 1, 1)),
                                texts(b"first", b"second")])
        item = self.read(raw_of(top([case])), 101)["node"]["chain"][0]
        self.assertEqual([s["text"] for s in item["strings"]], ["second"])
        self.assertEqual((item["default"], item["ranges"]), (False, [[1, 1, 0, 0]]))

    def test_count_timeout_and_boundary(self):
        for cls, stop in ((LMAX, "count"), (TIMEOUT, "timeout")):
            inner = diagram(20, [node(SRN, 21, term(22, dco(cls, 30))), node(IUSE, 100, term(200))],
                            [signal(81, 22, 200)])
            raw = raw_of(top([structure(FLOOP, 10, [term(11, ref(30))], inner),
                              node(IUSE, 50, term(51))], s=[signal(80, 51, 11)]))
            self.assertEqual([(e["uid"], e["stop"]) for e in self.row(raw, 50)["to"]],
                             [(10, stop), (100, "node")])
        inner = diagram(20, [node(SRN, 21, term(22, dco(TUN, 30))), node(IUSE, 100, term(200))],
                        [signal(81, 22, 200)])
        raw = raw_of(top([structure(SEL, 10, [term(11, ref(30))], inner)]))
        self.assertEqual(brief(self.row(raw, 100)["from"]), [(21, 0, "boundary", "10.0", [])])

    def test_shift_register_by_pair(self):
        left = obj(LSR, 54, ref(50, RSR_DCO), tag=48)
        inner = diagram(20, [node(SRN, 77, term(78, ref(50)), term(79, left)),
                             node(IUSE, 100, term(200), term(201))],
                        [signal(81, 79, 200), signal(82, 201, 78)])
        loop = structure(FLOOP, 10, [term(11, obj(RSR, 50, tag=48)), term(12, ref(54))], inner)
        raw = raw_of(top([loop, node(IUSE, 50, term(51), term(52))],
                         s=[signal(80, 51, 12), signal(83, 11, 52)]))
        row = self.row(raw, 10, 1)                       # left, outer: the initial value
        self.assertEqual([(e["uid"], e["slot"]) for e in row["from"]], [(50, 0)])
        self.assertEqual(sorted((e["uid"], e["slot"]) for e in row["to"]), [(50, 1), (100, 0)])
        row = self.row(raw, 10, 0)                       # right, outer: initial or fed back
        self.assertEqual(sorted((e["uid"], e["slot"]) for e in row["from"]), [(50, 0), (100, 1)])
        self.assertEqual([(e["uid"], e["slot"]) for e in row["to"]], [(50, 1)])

    def test_a_flat_sequence_tunnel_left_unused_by_the_other_frame_is_a_boundary(self):
        # the wire between the frames joins the paired terminals: neither is past the other's border
        mate = next(tag for tag, name in heapnames.FIELD_TAGS.items() if name == "OF__mate")
        side = lambda uid, pair: obj(203, uid, obj(203, pair, tag=mate), tag=48)

        def flat(wired):
            frames = []
            for k, (outer, own, other) in enumerate(((11, 30, 31), (12, 31, 30))):
                inner = [node(SRN, 21 + 20 * k, term(22 + 20 * k, side(own, other)))]
                nets = []
                if outer == wired:
                    inner.append(node(IUSE, 100, term(200)))
                    nets = [signal(81, 200, 22) if k == 0 else signal(81, 42, 200)]
                frames.append(obj(289, 51 + k, lst(268, term(outer, side(own, other))),
                                  lst(63, diagram(20 + 20 * k, inner, nets))))
            return raw_of(top([obj(202, 50, lst(230, *frames))], s=[signal(80, 11, 12)]))

        down = self.row(flat(wired=11), 100)["to"]    # frame 0 feeds, frame 1 does not
        self.assertEqual([(e["uid"], e["slot"], e["stop"]) for e in down], [(52, 0, "boundary")])
        up = self.row(flat(wired=12), 100)["from"]    # frame 1 reads, frame 0 is empty
        self.assertEqual([(e["uid"], e["slot"], e["stop"]) for e in up], [(51, 0, "boundary")])

    def test_flat_sequence_frames_are_joined_by_the_wire_between_them(self):
        mate = next(tag for tag, name in heapnames.FIELD_TAGS.items() if name == "OF__mate")
        side = lambda uid, pair: obj(203, uid, obj(203, pair, tag=mate), tag=48)

        def flat(nets):  # frame 0: node 100 and border 30; frame 1: node 101 and border 31
            frames = []
            for k, (outer, own, other) in enumerate(((11, 30, 31), (12, 31, 30))):
                inner = [node(SRN, 21 + 20 * k, term(22 + 20 * k, side(own, other))),
                         node(IUSE, 100 + k, term(200 + k))]
                frames.append(obj(289, 51 + k, lst(268, term(outer, side(own, other))),
                                  lst(63, diagram(20 + 20 * k, inner, nets[k]))))
            return raw_of(top([obj(202, 50, lst(230, *frames))], s=[signal(80, 11, 12)]))

        feeds, reads = [signal(81, 200, 22)], [signal(82, 42, 201)]
        end = self.row(flat((feeds, reads)), 100)["to"]
        self.assertEqual([(e["uid"], [v["dco"] for v in e["via"]]) for e in end], [(101, [30, 31])])
        end = self.row(flat((feeds, reads)), 101)["from"]
        self.assertEqual([(e["uid"], [v["dco"] for v in e["via"]]) for e in end], [(100, [31, 30])])
        row = self.row(flat((feeds, ())), 41)  # frame 1 does not read: its border feeds nothing
        self.assertEqual((row["role"], [e["uid"] for e in row["from"]], row["to"]), (None, [100], []))

    def test_an_unwired_tunnel_type_and_depth_cut(self):
        deep = 70
        inner = diagram(2000, [node(SRN, 3000, term(4000, dco(LPTUN, 5000 + deep - 1))),
                               node(IUSE, 100, term(200))], [signal(6000, 4000, 200)])
        for level in range(deep - 1, -1, -1):
            loop = structure(FLOOP, 1000 + level, [term(7000 + level, ref(5000 + level))], inner)
            if level:
                inner = diagram(2000 + level, [loop, node(SRN, 3000 + level,
                                term(4000 + level, dco(LPTUN, 5000 + level - 1)))],
                                [signal(6000 + level, 4000 + level, 7000 + level)])
        raw = raw_of(top([loop, node(IUSE, 50, term(51))], s=[signal(80, 51, 7000)]))
        row = self.row(raw, 50)
        self.assertEqual((row["to"], row["to_total"], row["to_depth_cut"], row["from_depth_cut"]),
                         ([], 0, True, False))
        found = self.read(raw, 100)
        self.assertEqual((len(found["node"]["chain"]), found["node"]["chain_truncated"]), (32, True))
        self.assertEqual(found["node"]["chain"][-1]["uid"], 1000 + deep - 1)
        self.assertEqual((found["rows"][0]["from"], found["rows"][0]["from_depth_cut"]), ([], True))

    def test_a_loop_of_wires_ends(self):
        left = obj(LSR, 54, ref(50, RSR_DCO), tag=48)
        inner = diagram(20, [node(SRN, 77, term(79, left), term(78, obj(RSR, 50, tag=48)))],
                        [signal(81, 79, 78)])
        loop = structure(FLOOP, 10, [term(11, ref(50)), term(12, ref(54))], inner)
        row = self.row(raw_of(top([loop])), 77)
        self.assertEqual((row["to"], row["to_depth_cut"]),
                         ([], False))


class Paging(Workspace):
    def test_terminals_are_listed_when_wired_constant_or_in_a_wired_group(self):
        raw = raw_of(top(n=[node(IUSE, 100, term(200), term(201), term(202)),
                            node(IUSE, 101, term(203))], s=[signal(80, 201, 203)]))
        found = self.read(raw, 100)
        self.assertEqual(([r["slot"] for r in found["rows"]], found["terminals_total"],
                          found["node"]["terminal_count"], found["node"]["unwired"]),
                         ([1], 1, 3, 2))
        self.assertEqual(self.read(raw, 100, 2)["rows"][0]["role"], None)

    def test_offset_and_limit(self):
        uids = list(range(200, 220))
        raw = raw_of(top(n=[node(IUSE, 100, *[term(u) for u in uids]),
                            node(IUSE, 101, term(300))], s=[signal(80, 300, *uids)]))
        found = self.read(raw, 100)
        self.assertEqual((found["returned"], found["next_offset"], found["terminals_total"]),
                         (16, 16, 20))
        found = self.read(raw, 100, None, "--offset", "18", "--limit", "64")
        self.assertEqual(([r["slot"] for r in found["rows"]], found["next_offset"]), ([18, 19], None))

    def test_a_page_ends_before_the_sixty_fifth_constant(self):
        raw = raw_of(top(n=[node(SRN, 100, *[const(200 + k, 400 + k) for k in range(70)])]))
        found = self.read(raw, 100, None, "--limit", "64")
        self.assertEqual((found["returned"], found["next_offset"]), (64, 64))
        found = self.read(raw, 100, None, "--limit", "64", "--offset", "64")
        self.assertEqual((found["returned"], found["next_offset"]), (6, None))


class Types(Workspace):
    def test_constant_value_type_and_panel_terminal(self):
        front = obj(22, 59, hs.leaf(48, b"", uid=71))
        raw = built(top([front], [node(SRN, 40, const(41, 42))], [signal(80, 41, 59)]), s_fp())
        end = self.row(raw, 40)["to"][0]
        self.assertEqual((end["uid"], end["slot"], end["class_name"], end["label"], end["dco"]),
                         (59, None, "SL__fPTerm", "x in", 71))
        row = self.read(raw, 59)["rows"][0]
        self.assertEqual((row["slot"], row["from"][0]["type"], row["from"][0]["const"]["value"]["value"]),
                         (None, "Boolean", True))
        self.run_node(raw, "--uid", "59", "--slot", "0", code=2, reason="slot-not-found")


class SeparateParse(Workspace):
    """The neighbours of one built diagram, found again from `hs.second_parse` alone."""

    def neighbours(self, h):
        """`{terminal uid: {terminal uids of the far ends}}`, upstream from each sink."""
        terminals, signals, stack = {}, [], []
        for e in hs.second_parse(h):
            if e["scope"] == 2:
                stack.pop()
                continue
            attrs = dict(e["attrs"])
            item = {"cls": attrs.get(-2), "uid": attrs.get(-3), "tag": e["tag"], "dco": None,
                    "refs": [], "owner": None}
            parent = stack[-1] if stack else None
            if parent is not None and item["tag"] == 48:
                parent["dco"] = item["uid"]
            if len(stack) > 1 and parent["tag"] == 268:
                if stack[-2]["cls"] == 23:
                    stack[-2]["refs"].append(item["uid"])
                else:
                    item["owner"] = stack[-2]
                    terminals[item["uid"]] = item
            if item["cls"] == 23:
                signals.append(item)
            if e["scope"] == 0:
                stack.append(item)
        source = {uid: s["refs"][0] for s in signals for uid in s["refs"][1:]}

        def upstream(uid):
            far = source[uid]
            end = terminals[far]
            outside = [u for u, t in terminals.items() if end["owner"]["cls"] == SRN
                       and t["dco"] == end["dco"] and t["owner"]["cls"] != SRN]
            if not outside:
                return {far}
            return set().union(*(upstream(u) for u in outside if u in source))

        return {uid: upstream(uid) for uid, t in terminals.items()
                if uid in source and t["owner"]["cls"] == IUSE}, terminals

    def test_the_sources_of_each_subvi_input(self):
        h = heap_of_build(3)
        found, terminals = self.neighbours(h)
        self.assertEqual(sorted(found), [200, 201, 202])
        for uid, sources in found.items():
            owner = terminals[uid]["owner"]["uid"]
            row = self.row(raw_of(h), owner)
            self.assertEqual({(e["uid"], e["slot"]) for e in row["from"]},
                             {(terminals[u]["owner"]["uid"], 0) for u in sources})


if __name__ == "__main__":
    unittest.main()
