"""`read-heap-wires` on synthetic heaps: values, caps, shapes, refusals, output bound, wiring, docs
(slice 22: T1-T9, spec docs/research/0317-reading-slice22-spec.md `## Tests`).

Expected values come from the spec (`## Tests` T1-T3, `## Cost bound`), from M `## Test values` and
from the test-side second method `heap_support.second_wires` (a walk of `second_parse`), never from
the output of the command under test alone. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import ast
import json
import re
import subprocess
import sys
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import cli, heapread

REPO = hs.REPO
ADD = hs.fixture(hs.ADD)
RAW = ADD.read_bytes()
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
               "version_declaration", "case", "values", "native", "overall_reading", "gap",
               "limits", "heap_wires"]
NAMES = {21: "SL__term", 22: "SL__fPTerm", 29: "SL__sRN", 47: "SL__prim"}


# ---- builders ------------------------------------------------------------------------------

def signal(uid, refs, wire=None, tag=-6, with_list=True):
    """A signal: its term list of `refs` (leaves of tag 5), the wire table leaf, a state leaf."""
    parts = []
    if with_list:
        parts.append(hs.node(268, *[hs.leaf(5, b"", uid=r) for r in refs]))
    if wire is not None:
        parts.append(hs.leaf(456, wire))
    parts.append(hs.leaf(246, b"\x00\x00"))
    return hs.node(tag, *parts, uid=uid, attrs=[(-2, 23)])


def term(uid, flags=None, cls=21, tag=-6):
    """A term definition, with an `OF__objFlags` leaf of the bytes `flags` when given."""
    return hs.node(tag, *([hs.leaf(172, flags)] if flags is not None else []), uid=uid,
                   attrs=[(-2, cls)])


def holder(uid, cls, *terms, tag=-6):
    """A node entry of class `cls` that holds the term list of `terms`."""
    return hs.node(tag, hs.node(268, *terms), uid=uid, attrs=[(-2, cls)])


def t1_heap():
    """The spec's T1 heap: 81 entries, six signals and a decoy on tag -5."""
    return hs.forest(
        signal(101, [11, 21], bytes.fromhex("040800004b13")),
        signal(104, [11, 999], b"\x01"),
        holder(10, 29, term(11, bytes(4)), term(12, bytes.fromhex("00008000")),
               term(13, bytes.fromhex("4000")), term(14)),
        holder(20, 47, term(21, bytes.fromhex("4000")), term(22, b"\x01")),
        term(30, bytes(3), cls=22),
        signal(102, [14, 13], bytes.fromhex("0208")),
        signal(103, [12, 22, 30], bytes.fromhex("05000805000312570f4a")),
        signal(105, [], None),
        signal(106, [21, 22], bytes.fromhex("0c00ff")),
        hs.node(-5, hs.node(268, hs.leaf(5, b"", uid=11)), uid=107, attrs=[(-2, 23)]))


def view(row):
    """A compact tuple of a signal row: uid, index, state, terminals, wire (index, length, form)."""
    terminals = [(t["uid"], t["role"], t["state"], None if t["node"] is None else t["node"]["uid"],
                  t["term_index"], t["obj_flags"]) for t in row["terminals"]]
    wire = row["wire_table"]
    return (row["uid"], row["index"], row["state"], terminals,
            None if wire is None else (wire["index"], wire["length"], wire["form"]))


class Wires(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, h, *extra):
        code, result = hs.wires_of_bytes(self, h, *extra)
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        return result["heap_wires"]

    def check_second(self, h, wires):
        """The page of `wires` equals the rows of the second method, the summary equals its."""
        summary, signals = hs.second_wires(h)
        self.assertEqual(wires["summary"], summary)
        self.assertEqual(wires["signals"]["signals"], hs.wires_expected_rows(
            signals[wires["signals"]["offset"]:wires["signals"]["offset"]
                    + wires["signals"]["limit"]], NAMES.get, wires["signals"]["offset"]))

    # ---- T1 ---------------------------------------------------------------------------------

    def test_t1_the_synthetic_heap(self):
        h = t1_heap()
        self.assertEqual(len(hs.second_parse(h)), 81)
        wires = self.read(h)
        self.assertEqual(wires["summary"], {
            "signals": 6, "terminal_refs": 11, "tied": 4, "untied": 2, "same_node_signals": 2,
            "source_flag_agree": 2, "duplicate_term_uids": 0,
            "wire_forms": {"none": 1, "S": 1, "G": 2, "T": 1, "unparsed": 1}})
        page = wires["signals"]
        self.assertEqual((page["total_signals"], page["returned"], page["next_offset"]), (6, 6, None))
        node10 = (11, "source", "resolved", 10, 0, 0)
        expected = [
            (101, 1, "tied", [node10, (21, "sink", "resolved", 20, 0, 0x4000)], (6, 6, "G")),
            (104, 9, "untied", [node10, (999, "sink", "unresolved", None, None, None)], (14, 1, "S")),
            (102, 45, "tied", [(14, "source", "resolved", 10, 3, None),
                               (13, "sink", "resolved", 10, 2, 0x4000)], (50, 2, "G")),
            (103, 53, "tied", [(12, "source", "resolved", 10, 1, 0x8000),
                               (22, "sink", "resolved", 20, 1, 1),
                               (30, "sink", "resolved", 30, None, 0)], (59, 10, "T")),
            (105, 62, "untied", [], None),
            (106, 67, "tied", [(21, "source", "resolved", 20, 0, 0x4000),
                               (22, "sink", "resolved", 20, 1, 1)], (72, 3, "unparsed")),
        ]
        self.assertEqual([view(r) for r in page["signals"]], expected)
        self.assertEqual([r["signal"] for r in page["signals"]], list(range(6)))
        rows = page["signals"]
        self.assertEqual([t["node"]["index"] for t in rows[0]["terminals"]], [17, 32])
        self.assertEqual(rows[3]["terminals"][2]["node"]["index"], 42)
        self.assertEqual(rows[0]["terminals"][0]["node"]["class_name"], "SL__sRN")
        self.assertEqual(rows[0]["terminals"][1]["node"]["class_name"], "SL__prim")
        self.assertEqual(rows[3]["terminals"][2]["node"]["class_name"], "SL__fPTerm")
        self.assertEqual(rows[3]["terminals"][2]["class_name"], "SL__fPTerm")
        self.assertEqual(rows[0]["terminals"][0]["class_name"], "SL__term")
        unresolved = rows[1]["terminals"][1]
        self.assertEqual((unresolved["class_name"], unresolved["node"]), (None, None))
        self.assertEqual(rows[0]["wire_table"]["hex"], "040800004b13")
        self.assertIsNone(rows[4]["wire_table"])
        self.check_second(h, wires)

    # ---- T2 ---------------------------------------------------------------------------------

    def part_t2_caps(self):
        uids = list(range(11, 28))
        long_body = bytes(range(1, 71))
        body64 = bytes(range(1, 65))
        h = hs.forest(
            holder(10, 29, *[term(u) for u in uids]),
            signal(201, uids, long_body),
            signal(202, [11, 12], body64),
            signal(203, [11, 12], bytes(70)))
        wires = self.read(h)
        rows = wires["signals"]["signals"]
        self.assertEqual(wires["summary"]["terminal_refs"], 17 + 2 + 2)
        wide = rows[0]
        self.assertEqual((wide["terminal_count"], len(wide["terminals"]), wide["terminals_truncated"],
                          wide["state"]), (17, 16, True, "tied"))
        self.assertEqual([t["uid"] for t in wide["terminals"]], uids[:16])
        self.assertEqual((wide["wire_table"]["length"], len(wide["wire_table"]["hex"]),
                          wide["wire_table"]["hex"], wide["wire_table"]["form"]),
                         (70, 128, long_body[:64].hex(), "unparsed"))
        exact = rows[1]["wire_table"]
        self.assertEqual((exact["length"], exact["hex"]), (64, body64.hex()))
        self.assertFalse(rows[1]["terminals_truncated"])
        zeros = rows[2]["wire_table"]
        self.assertEqual((zeros["length"], zeros["hex"], zeros["form"]), (70, "00" * 64, "unparsed"))
        self.check_second(h, wires)

    def part_t2_paging(self):
        h = t1_heap()
        full = self.read(h)
        for offset, limit, first, nxt in ((2, 2, 2, 4), (0, 6, 0, None), (5, 10, 5, None)):
            page = self.read(h, "--offset", str(offset), "--limit", str(limit))
            block = page["signals"]
            self.assertEqual((block["offset"], block["limit"]), (offset, limit))
            self.assertEqual([r["signal"] for r in block["signals"]],
                             list(range(first, min(6, offset + limit))))
            self.assertEqual(block["next_offset"], nxt)
            self.assertEqual(block["signals"], full["signals"]["signals"][offset:offset + limit])
            self.assertEqual(page["summary"], full["summary"])
        for offset in (6, 100):
            page = self.read(h, "--offset", str(offset))
            self.assertEqual((page["signals"]["returned"], page["signals"]["signals"],
                              page["signals"]["next_offset"], page["signals"]["total_signals"]),
                             (0, [], None, 6))
            self.assertEqual(page["summary"], full["summary"])

    def test_t2_caps_and_paging(self):
        self.part_t2_caps()
        self.part_t2_paging()

    # ---- T3 ---------------------------------------------------------------------------------

    def part_t3_duplicate(self):
        h = hs.forest(holder(10, 29, term(11)), term(11, cls=21), signal(1, [11]))
        wires = self.read(h)
        self.assertEqual(wires["summary"]["duplicate_term_uids"], 1)
        row = wires["signals"]["signals"][0]
        self.assertEqual((row["state"], row["terminals"][0]["node"]["uid"]), ("tied", 10))
        self.check_second(h, wires)

    def part_t3_no_node(self):
        h = hs.forest(term(5), signal(1, [5]))
        wires = self.read(h)
        row = wires["signals"]["signals"][0]
        t = row["terminals"][0]
        self.assertEqual((row["state"], t["state"], t["class_name"], t["node"], t["term_index"],
                          t["obj_flags"]), ("untied", "unresolved", "SL__term", None, None, None))
        self.assertEqual((wires["summary"]["tied"], wires["summary"]["untied"]), (0, 1))
        self.check_second(h, wires)

    def part_t3_no_signal(self):
        h = hs.forest(holder(10, 29, term(11)))
        wires = self.read(h)
        self.assertEqual(wires["summary"], {
            "signals": 0, "terminal_refs": 0, "tied": 0, "untied": 0, "same_node_signals": 0,
            "source_flag_agree": 0, "duplicate_term_uids": 0,
            "wire_forms": {"none": 0, "S": 0, "G": 0, "T": 0, "unparsed": 0}})
        page = wires["signals"]
        self.assertEqual((page["total_signals"], page["returned"], page["signals"],
                          page["next_offset"]), (0, 0, [], None))

    def part_t3_two_lists(self):
        two = hs.node(-6, hs.node(268, hs.leaf(5, b"", uid=5), hs.leaf(5, b"", uid=11)),
                      hs.node(268, hs.leaf(5, b"", uid=12), hs.leaf(5, b"", uid=11)),
                      hs.leaf(456, b"\x01"), uid=1, attrs=[(-2, 23)])
        h = hs.forest(holder(10, 29, term(11)), two)
        wires = self.read(h)
        row = wires["signals"]["signals"][0]
        self.assertEqual(row["terminal_count"], 2)
        self.assertEqual([t["uid"] for t in row["terminals"]], [5, 11])
        self.assertEqual(row["wire_table"]["form"], "S")
        self.check_second(h, wires)

    def part_t3_other_tag(self):
        h = hs.forest(hs.node(268, term(7, tag=-5)), signal(1, [7]),
                      signal(2, [7], tag=-5), term(8, cls=22, tag=-5), signal(3, [8]))
        wires = self.read(h)
        self.assertEqual(wires["summary"]["signals"], 2)
        for row in wires["signals"]["signals"]:
            t = row["terminals"][0]
            self.assertEqual((t["state"], t["class_name"]), ("unresolved", None))
        self.check_second(h, wires)

    def part_t3_five_bytes(self):
        h = hs.forest(holder(10, 29, term(11, bytes(5)), term(12, bytes.fromhex("0102"))),
                      signal(1, [11, 12]))
        wires = self.read(h)
        terminals = wires["signals"]["signals"][0]["terminals"]
        self.assertEqual([t["obj_flags"] for t in terminals], [None, 0x0102])
        self.check_second(h, wires)

    def part_t3_last_flags(self):
        first, last = hs.leaf(172, bytes.fromhex("0001")), hs.leaf(172, bytes.fromhex("00000003"))
        long = hs.leaf(172, bytes(6))
        node = hs.node(-6, first, last, long, uid=11, attrs=[(-2, 21)])
        h = hs.forest(holder(10, 29, node), signal(1, [11]))
        terminal = self.read(h)["signals"]["signals"][0]["terminals"][0]
        self.assertEqual(terminal["obj_flags"], 3)

    def test_t3_other_shapes(self):
        for part in (self.part_t3_duplicate, self.part_t3_no_node, self.part_t3_no_signal,
                     self.part_t3_two_lists, self.part_t3_other_tag, self.part_t3_five_bytes,
                     self.part_t3_last_flags):
            with self.subTest(part.__name__):
                part()

    # ---- T4 ---------------------------------------------------------------------------------

    def refuse(self, name, raw, reason, code=2):
        path = self.write(name + ".vi", raw)
        got, result = hs.read_wires(path)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.assertEqual(set(result), hs.WIRES_FIELDS)
        self.assertIsNone(result["heap_wires"])
        self.assertNotEqual(result["status"], "read")
        return result

    def part_t4_refusals(self):
        h = hs.heap_of(RAW, "BDHb")
        code, out, _ = rsrc.run_main_checked(hs.wires_argv(ADD, "BDHb", hs.WRONG), [ADD])
        result = json.loads(out)
        self.assertEqual((code, result["reason"], result["heap_wires"]), (2, "original-hash", None))
        code, out, _ = rsrc.run_main_checked(hs.wires_argv(self.work, "BDHb", hs.WRONG))
        result = json.loads(out)
        self.assertEqual((code, result["reason"], result["heap_wires"]),
                         (1, "path-not-regular-file", None))
        code, result = hs.read_wires(self.write("text.xml", b"<?xml version='1.0'?><LVSR/>\n"))
        self.assertEqual((code, result["reason"], result["heap_wires"]),
                         (3, "unsupported-family", None))
        big = self.write("big.vi", b"\0" * (16 * 1024 * 1024 + 1))
        code, out, _ = rsrc.run_main_checked(hs.wires_argv(big, "BDHb", hs.WRONG))
        result = json.loads(out)
        self.assertEqual((code, result["reason"], result["heap_wires"]), (2, "file-too-large", None))
        self.refuse("nobd", hs.rebuild(RAW, drop=[("BDHb", 0)]), "heap-block-missing")
        unclosed = hs.heap(hs.entry(hs.OPEN, -7), hs.node(172, uid=5), hs.leaf(172, uid=5))
        self.refuse("unbalanced", hs.with_heap(RAW, unclosed), "heap-unbalanced")
        self.refuse("prefix", hs.with_heap(RAW, h[:-1]), "heap-length-prefix")

    def part_t4_entry_limit(self):
        code, result = hs.wires_of_bytes(self, hs.run_repeat(1999998))
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        self.assertEqual(result["heap_wires"]["framing"]["entries"], 2000000)
        self.assertEqual(result["heap_wires"]["summary"]["signals"], 0)
        code, result = hs.wires_of_bytes(self, hs.run_repeat(1999999))
        self.assertEqual((code, result["reason"], result["heap_wires"]), (2, "heap-entry-limit", None))

    def part_t4_usage(self):
        for label, heap_name in (("other heap", "FPHb"), ("lowercase", "bdhb")):
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(hs.wires_argv(ADD, heap_name, None))
                result = json.loads(out)
                self.assertEqual((code, result["status"], result["reason"], result["heap_wires"]),
                                 (1, "error", "usage", None))
                self.assertEqual(result["limits"], hs.WIRES_LIMITS)
        sha = rsrc.sha256_bytes(RAW)
        base = [hs.WIRES_COMMAND, str(ADD), "--heap", "BDHb", "--expect-sha256", sha]
        for label, argv in {"no heap": [hs.WIRES_COMMAND, str(ADD), "--expect-sha256", sha],
                            "no hash": base[:-2], "limit 0": base + ["--limit", "0"],
                            "limit 1001": base + ["--limit", "1001"],
                            "offset -1": base + ["--offset", "-1"],
                            "bad hash": base[:-1] + ["z" * 64]}.items():
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(argv)
                self.assertEqual((code, json.loads(out)["reason"]), (1, "usage"))

    def test_t4_refusals(self):
        self.part_t4_refusals()
        self.part_t4_usage()
        self.part_t4_entry_limit()

    # ---- T5 ---------------------------------------------------------------------------------

    def test_t5_shape(self):
        self.part_t5_real_process()
        code, result = hs.wires_of_bytes(self, t1_heap())
        self.assertEqual(code, 0)
        self.assertEqual(set(result), hs.WIRES_FIELDS)
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.WIRES_COMMAND, [], None))
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual((result["native"]["save_version"], result["overall_reading"]),
                         ("unverified", "unverified"))
        self.assertEqual((result["status"], result["reason"], result["gap"], result["message"]),
                         ("read", None, None, "heap wires listed as computed; see limits"))
        self.assertEqual(result["limits"], hs.WIRES_LIMITS)
        for words in hs.WIRES_WORDS:
            self.assertIn(words, result["limits"])
        wires = result["heap_wires"]
        self.assertEqual(list(wires), hs.WIRES_KEYS)
        self.assertEqual(wires["selected"], "BDHb")
        self.assertEqual(list(wires["framing"]),
                         ["heap_bytes", "heap_sha256", "entries", "end_offset", "max_depth",
                          "balanced"])
        self.assertEqual((wires["framing"]["entries"], wires["framing"]["balanced"]), (81, True))
        self.assertEqual(list(wires["names"]), ["source", "source_file", "source_sha256", "note"])
        self.assertEqual(wires["names"]["note"], hs.WIRES_NAMES_NOTE)
        self.assertEqual(list(wires["rule"]), hs.WIRES_RULE_KEYS)
        self.assertTrue(all(isinstance(v, str) and v for v in wires["rule"].values()))
        self.assertEqual(list(wires["summary"]), hs.WIRES_SUMMARY_KEYS)
        self.assertEqual(list(wires["summary"]["wire_forms"]), hs.WIRES_FORMS)
        page = wires["signals"]
        self.assertEqual(list(page), hs.WIRES_PAGE_KEYS)
        self.assertEqual((page["terminal_limit"], page["hex_limit"]), (16, 64))
        for row in page["signals"]:
            self.assertEqual(list(row), hs.WIRES_ROW_KEYS)
            for t in row["terminals"]:
                self.assertEqual(list(t), hs.WIRES_TERMINAL_KEYS)
                if t["node"] is not None:
                    self.assertEqual(list(t["node"]), hs.WIRES_NODE_KEYS)
            if row["wire_table"] is not None:
                self.assertEqual(list(row["wire_table"]), hs.WIRES_WIRE_KEYS)
        refused = rsrc.run_main_checked(hs.wires_argv(ADD, "BDHb", hs.WRONG), [ADD])
        refused = json.loads(refused[1])
        self.assertEqual(list(refused), RESULT_KEYS)
        self.assertEqual(refused["limits"], hs.WIRES_LIMITS)

    def part_t5_real_process(self):
        proc = rs.run_cli(*hs.wires_argv(ADD, "BDHb", None, "--limit", "2"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        self.assertEqual(text, json.dumps(json.loads(text), indent=2) + "\n")
        self.assertEqual(proc.stderr, b"")


# ---- T6: the output bound ------------------------------------------------------------------

CASE_R_NODES = 100
CASE_R_SIGNALS = 1000
STDOUT_BOUND = 6800000
COMPACT_BOUND = 3200000


def case_r_heap():
    """100 nodes of class 47 with one term each (objFlags `ffffffff`, uids 2000000000 + i) and
    1,000 signals that reference the 100 terminals, each with a 70-byte wire body."""
    nodes = [holder(2000001000 + i, 47, term(2000000000 + i, b"\xff\xff\xff\xff"))
             for i in range(CASE_R_NODES)]
    refs = [2000000000 + i for i in range(CASE_R_NODES)]
    signals = [signal(2000005000 + i, refs, bytes(70)) for i in range(CASE_R_SIGNALS)]
    return hs.forest(*nodes, *signals)


class OutputBound(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def test_t6_a_page_of_1000_rows_of_16_terminals(self):
        h = case_r_heap()
        path = self.write("caser.vi", hs.with_heap(RAW, h))
        code, out = hs.wires_stdout(path, "BDHb", "--limit", "1000")
        self.assertEqual(code, 0, out[:300])
        result = json.loads(out)
        compact = len(json.dumps(result, separators=(",", ":")).encode("utf-8"))
        size = len(out.encode("utf-8"))
        print(f"\nT6 case R: stdout {size} bytes (bound {STDOUT_BOUND}), compact {compact} bytes "
              f"(bound {COMPACT_BOUND})")
        rows = result["heap_wires"]["signals"]["signals"]
        self.assertEqual(len(rows), 1000)
        self.assertEqual({(len(r["terminals"]), r["terminal_count"], r["terminals_truncated"])
                          for r in rows}, {(16, 100, True)})
        self.assertEqual({t["obj_flags"] for r in rows for t in r["terminals"]}, {0xFFFFFFFF})
        self.assertEqual({t["node"]["class_name"] for r in rows for t in r["terminals"]},
                         {"SL__prim"})
        self.assertEqual(result["heap_wires"]["summary"]["tied"], 1000)
        self.assertLessEqual(size, STDOUT_BOUND)
        self.assertLessEqual(compact, COMPACT_BOUND)


# ---- T7: wiring -----------------------------------------------------------------------------

class CommandLine(unittest.TestCase):
    def test_t7_wiring(self):
        self.part_t7_help()
        self.assertIn(hs.WIRES_COMMAND, cli.READ_COMMANDS)
        self.assertEqual(cli.HEAP_WIRES_COMMANDS, (hs.WIRES_COMMAND,))
        others = [v for k, v in vars(cli).items()
                  if k.endswith("_COMMANDS") and k != "HEAP_WIRES_COMMANDS" and k != "READ_COMMANDS"]
        for group in others:
            self.assertNotIn(hs.WIRES_COMMAND, group)

    def part_t7_help(self):
        proc = rs.run_cli(hs.WIRES_COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for flag in ("--heap", "--expect-sha256", "--offset", "--limit"):
            self.assertIn(flag, text)
        for absent in ("--under", "--case", "--locator", "--expect-left-sha256", "--member"):
            self.assertNotIn(absent, text)
        proc = rs.run_cli("no-such-command")
        message = json.loads(proc.stdout)["message"].replace("'", "")
        self.assertIn("read-heap-refs, read-heap-wires, read-heap-values", message)


# ---- T8: the documentation ------------------------------------------------------------------

class Docs(unittest.TestCase):
    HEADING = "## Reading slice 22: heap wires"

    def test_t8_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-2], self.HEADING)
        section = text[text.index(self.HEADING):]
        for word in ("read-heap-wires", "indent=2", "6,800,000", "3,200,000", "2,000,000",
                     "16 terminals", "64 hex bytes", "No LabVIEW was run", "a byte rule",
                     "not LabVIEW's meaning", "--heap", "BDHb", "same_node_signals",
                     "source_flag_agree", "Unverified", "ed2965bc", "609ac333"):
            self.assertIn(word, section)
        self.assertIn("lists `read-heap-wires` after `read-heap-refs`", section)
        self.assertIn("lists `read-heap-values` after `read-heap-wires`", text)
        self.assertIn("output is byte-identical to slice 20", text)


# ---- T9: stdlib only ------------------------------------------------------------------------

CHILD = r"""
import sys, io, json, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, "src")
from lvagent import cli
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = cli.main(["read-heap-wires", sys.argv[1], "--heap", "BDHb", "--expect-sha256", sys.argv[2]])
result = json.loads(out.getvalue())
assert code == 0, result["message"]
assert result["heap_wires"]["signals"]["total_signals"] >= 0
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class StdlibOnly(unittest.TestCase):
    def test_t9_stdlib_only(self):
        self.part_t9_no_pylabview()
        source = (REPO / "src" / "lvagent" / "heapwires.py").read_text(encoding="utf-8")
        imported = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0] if node.level == 0 else "lvagent")
        self.assertLessEqual(imported, set(sys.stdlib_module_names) | {"lvagent"})
        self.assertFalse({"zlib", "pylavi", "pylabview", "inspect_vi"} & imported)

    def part_t9_no_pylabview(self):
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(ADD),
                               rsrc.sha256_bytes(RAW)], cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


if __name__ == "__main__":
    unittest.main()
