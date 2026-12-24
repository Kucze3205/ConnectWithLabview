"""`compare-heap-tree` command line, envelope, output bound, corpus mutation and cost (T14-T18).

Expected values come from spec `## Interface`, `## Cost bound` and `## Tests` (copied below as
literals) and from `difflib` and test-side builders, never from the command's own output. The
corpus test (T17) skips as a whole without `LABVIEW_ENVIRONMENT`; the others never skip.
"""
import ast
import json
import pathlib
import random
import sys
import time
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapcompare

REPO = hs.REPO
LIMITS = ("No LabVIEW was run. The alignment pairs the framed entries of two heaps by tag, scope, "
          "class and uid attributes and by content and lists which nodes are changed, only on "
          "one side or moved, as bytes. It states which entries differ, not what a difference "
          "means: no primitive, wire, type or behaviour is claimed, a changed uid or body is not "
          "known to be an edit, and a pairing marked ordinal is a heuristic. Names are labels "
          "from pylabview 5f20e23d, not verified LabVIEW names.")
ALIGNMENT = {
    "method": "hierarchical: children of paired nodes are paired by key and subtree digest; "
              "see spec",
    "key": "tag, scope, class attribute -2, uid attribute -3",
    "row_order": "pre-order over the right list; a moved row at its right position; before a "
                 "stable sibling, the left_only siblings preceding it in the left list; the "
                 "remaining left_only rows last",
    "note": "rows count nodes, not entries; positional_entries_differing is a positional count, "
            "not a count of edits"}
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size",
               "root", "version_declaration", "case", "values", "native", "overall_reading",
               "gap", "limits", "heap_compare"]
HC_KEYS = ["selected", "left", "right", "names", "identical", "alignment", "summary",
           "differences"]
SIDE_KEYS = ["path", "sha256", "size", "block", "save_versions", "compression", "framing"]
SUMMARY_KEYS = ["left_entries", "right_entries", "rows", "left_only_entries",
                "right_only_entries", "not_equal_entries", "rows_by_field", "uid_only_rows",
                "ordinal_rows", "positional_entries_differing"]
DIFF_KEYS = ["total_rows", "offset", "limit", "returned", "next_offset", "value_limit",
             "preview_length", "rows"]
ADD = hs.fixture("add-normal.vi")
SUBTRACT = hs.fixture("subtract-normal.vi")


class Envelope(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def check(self, result, read):
        self.assertEqual(set(result), hs.COMPARE_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.COMPARE_COMMAND, [], None))
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["limits"], LIMITS)
        for words in hs.COMPARE_WORDS:
            self.assertIn(words, result["limits"])
        if read:
            self.assertEqual((result["status"], result["reason"], result["path"],
                              result["family"], result["sha256"], result["size"], result["gap"],
                              result["message"]),
                             ("read", None, None, "rsrc-binary", None, None, None,
                              "heap alignment listed as computed; see limits"))
        else:
            self.assertIsNone(result["heap_compare"])
            self.assertNotEqual(result["status"], "read")

    def test_t16_read_result(self):
        code, result = hs.compare_trees(ADD, SUBTRACT, "BDHb")
        self.assertEqual(code, 0)
        self.check(result, True)
        hc = result["heap_compare"]
        self.assertEqual(list(hc), HC_KEYS)
        for side, path in (("left", ADD), ("right", SUBTRACT)):
            self.assertEqual(list(hc[side]), SIDE_KEYS)
            self.assertEqual((hc[side]["path"], hc[side]["size"], hc[side]["sha256"]),
                             (str(path), len(path.read_bytes()), rsrc.sha256_bytes(path.read_bytes())))
            self.assertEqual(hc[side]["framing"]["entries"], 163)
            self.assertIn("heap_sha256", hc[side]["framing"])
        self.assertEqual(hc["selected"], "BDHb")
        self.assertEqual(hc["alignment"], ALIGNMENT)
        self.assertEqual(list(hc["summary"]), SUMMARY_KEYS)
        self.assertEqual(list(hc["differences"]), DIFF_KEYS)
        self.assertEqual(hc["names"]["source"], "pylabview 5f20e23d")
        self.assertEqual(hc["names"]["unnamed_entries"].keys(), {"left", "right"})
        self.assertEqual(hc["identical"],
                         hc["left"]["framing"]["heap_sha256"] == hc["right"]["framing"]["heap_sha256"])
        self.assertFalse({"save_version", "selected_version", "meaning", "type", "primitive",
                          "wire"} & set(hc))

    def test_t16_usage_and_refusals(self):
        out = rsrc.run_main_checked([hs.COMPARE_COMMAND, "a", "b"])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (1, "usage"))
        self.check(result, False)
        wrong = "0" * 64
        out = rsrc.run_main_checked(hs.compare_argv(ADD, SUBTRACT, "BDHb", wrong), [ADD, SUBTRACT])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "original-hash"))
        self.check(result, False)
        bad = self.write("bad.vi", hs.with_heap(ADD.read_bytes(), hs.heap_of(ADD.read_bytes())[:-1]))
        out = rsrc.run_main_checked(hs.compare_argv(bad, SUBTRACT, "BDHb"), [bad, SUBTRACT])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "heap-length-prefix"))
        self.check(result, False)

    def test_t16_the_real_process_prints_one_json_object(self):
        argv = hs.compare_argv(ADD, SUBTRACT, "BDHb", None, None, "--limit", "3")
        proc = rs.run_cli(*argv)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        result = json.loads(text)
        self.assertEqual(text, json.dumps(result, indent=2) + "\n")
        self.assertEqual(result["heap_compare"]["differences"]["returned"], 3)
        self.assertEqual(proc.stderr, b"")


class CommandLine(unittest.TestCase):
    def test_t15_help_and_the_command_list(self):
        proc = rs.run_cli(hs.COMPARE_COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for flag in ("--heap", "--expect-left-sha256", "--expect-right-sha256", "--offset",
                     "--limit"):
            self.assertIn(flag, text)
        for absent in ("--under", "--expect-sha256", "--case", "--locator"):
            self.assertNotIn(absent, text)
        proc = rs.run_cli("no-such-command")
        message = json.loads(proc.stdout)["message"].replace("'", "")
        self.assertTrue(message.endswith("read-heap-tree, compare-heap-tree, "
                                         "read-heap-refs, read-heap-wires, read-heap-values, "
                                         "find-declared-references, read-link-entries, "
                                         "read-type-list, read-diagram-graph, read-connector-pane, "
                                         "read-class-private-data, read-vi-settings, "
                                         "read-class-member-panes, "
                                         "find-typedef-users)"), message)

    def test_t15_the_command_is_a_read_command_and_not_a_rsrc_compare(self):
        from lvagent import cli
        self.assertIn(hs.COMPARE_COMMAND, cli.READ_COMMANDS)
        self.assertNotIn(hs.COMPARE_COMMAND, cli.COMPARE_COMMANDS)
        self.assertNotIn(hs.COMPARE_COMMAND, cli.RSRC_COMMANDS)

    def test_product_code_is_stdlib_only(self):
        source = (REPO / "src" / "lvagent" / "heapcompare.py").read_text(encoding="utf-8")
        imported = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0] if node.level == 0 else "lvagent")
        self.assertLessEqual(imported, set(sys.stdlib_module_names) | {"lvagent"})
        self.assertTrue({"hashlib", "bisect"} <= imported)
        self.assertFalse({"difflib", "pylavi", "pylabview", "inspect_vi"} & imported)
        for path in ("heapread.py", "xmlread.py", "cli.py"):
            text = (REPO / "src" / "lvagent" / path).read_text(encoding="utf-8")
            self.assertNotIn("difflib", text)


# ---- T14: the output bound -----------------------------------------------------------------

TAG = -2147483648
ROW_BOUND = 6200


def bound_heap(count, side):
    """13 nested open nodes, then `count` uid-bearing extended-tag leaves under the deepest."""
    uid = TAG if side == "left" else 2147483647
    base = (1000000000 if side == "left" else 1100000000)
    body = (b"\x11" if side == "left" else b"\x22") * 128
    leaves = []
    for _ in range(count):
        attrs = [(2000000000 + i, base + i) for i in range(17)]
        leaves.append(hs.leaf(TAG, body, uid=uid, attrs=attrs, extended=True, size_spec=6))
    inner = b"".join(leaves)
    for _ in range(13):
        inner = hs.node(TAG, inner, extended=True)
    return hs.heap(inner)


class OutputBound(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = ADD.read_bytes()

    def run_bound(self, count, *extra):
        left = self.write("left.vi", hs.with_heap(self.raw, bound_heap(count, "left")))
        right = self.write("right.vi", hs.with_heap(self.raw, bound_heap(count, "right")))
        code, out = hs.compare_stdout(left, right, "BDHb", *extra)
        self.assertEqual(code, 0, out[:300])
        result = json.loads(out)
        rows = result["heap_compare"]["differences"]["rows"]
        sizes = [len(json.dumps({"heap_compare": {"differences": {"rows": [row]}}}, indent=2))
                 for row in rows]
        return result, rows, sizes, len(out.encode("utf-8"))

    def check_rows(self, rows, count):
        row = rows[0]
        self.assertEqual((row["state"], row["match"], row["fields"], row["scope"], row["tag"]),
                         ("changed", "ordinal", ["uid", "attributes", "body"], "leaf", TAG))
        self.assertTrue(row["path"].startswith("…/"), row["path"])
        self.assertEqual(len(row["path"].split("/")), 13)  # the ellipsis segment and 12 more
        self.assertTrue(row["path"].endswith("/-2147483648[0]"))
        self.assertEqual(row["detail"]["left"]["uid"], TAG)
        self.assertEqual(row["detail"]["right"]["uid"], 2147483647)
        self.assertEqual(row["detail"]["left"]["attributes"]["count"], 17)
        self.assertEqual(len(row["detail"]["left"]["attributes"]["pairs"]), 16)
        self.assertEqual(row["detail"]["left"]["body"]["length"], 128)
        self.assertEqual(row["detail"]["left"]["body"]["hex"], "11" * 128)
        self.assertEqual(rows[-1]["path"].split("/")[-1], f"-2147483648[{len(rows) - 1}]")

    def test_t14_default_page_of_200(self):
        result, rows, sizes, stdout = self.run_bound(200)
        self.assertEqual((len(rows), result["heap_compare"]["differences"]["total_rows"]),
                         (200, 200))
        self.check_rows(rows, 200)
        print(f"\nT14 N=200 largest row {max(sizes)} bytes, stdout {stdout} bytes")
        self.assertLessEqual(max(sizes), ROW_BOUND)
        self.assertLessEqual(max(sizes), 6115)
        self.assertLessEqual(stdout, 200 * ROW_BOUND + 6000)

    def test_t14_page_of_1000(self):
        result, rows, sizes, stdout = self.run_bound(1000, "--limit", "1000")
        self.assertEqual(len(rows), 1000)
        self.check_rows(rows, 1000)
        print(f"\nT14 N=1000 largest row {max(sizes)} bytes, stdout {stdout} bytes")
        self.assertLessEqual(max(sizes), ROW_BOUND)
        self.assertLessEqual(stdout, 1000 * ROW_BOUND + 6000)


# ---- T17: the corpus mutation test ([env]) ---------------------------------------------------

def mutated(tuples, rng, kind):
    """`(mutated copy, expected not equal (left, right))` of the entry tuples: one body change
    (the first byte replaced), one deleted leaf, or one inserted copy of a leaf with a changed
    body (seed 274 of M§5; the choice of the leaf is this test's own)."""
    leaves = [i for i, t in enumerate(tuples) if t[0] == "leaf"]
    with_body = [i for i in leaves if tuples[i][4]]
    out = list(tuples)
    if kind == "delete":
        del out[rng.choice(leaves)]
        return out, (1, 0)
    i = rng.choice(with_body)
    s, tag, spec, attrs, body, off, end = tuples[i]
    changed = (s, tag, spec, attrs, bytes([body[0] ^ 0xFF]) + body[1:], off, end)
    if kind == "body":
        out[i] = changed
        return out, (1, 1)
    out.insert(i + 1, changed)
    return out, (0, 1)


class CorpusMutation(unittest.TestCase):
    EXPECTED = {"body": {"changed": 1, "left_only": 0, "right_only": 0, "moved": 0},
                "delete": {"changed": 0, "left_only": 1, "right_only": 0, "moved": 0},
                "insert": {"changed": 0, "left_only": 0, "right_only": 1, "moved": 0}}

    def test_t17_single_mutations_of_the_corpus_heaps(self):
        rs.require_cache(self)
        found = rsrc.cache_vi_files()
        paths = found["actor-framework"] + found["pylavi"]
        rng = random.Random(274)
        runs = bad = moved = difflib_checked = difflib_agree = 0
        heaps = 0
        problems = []
        for path in paths:
            raw = path.read_bytes()
            for heap_name in ("BDHb", "FPHb"):
                tuples = hs.entry_tuples(hs.heap_of(raw, heap_name))
                heaps += 1
                for kind in ("body", "delete", "insert"):
                    right, expected_unequal = mutated(tuples, rng, kind)
                    al = heapcompare.align(tuples, right)
                    summary = heapcompare._summary(al)
                    runs += 1
                    moved += summary["rows"]["moved"]
                    unequal = (summary["not_equal_entries"]["left"],
                               summary["not_equal_entries"]["right"])
                    # the invariant: what is not reported as unequal is the same count on both sides
                    invariant = (summary["left_entries"] - unequal[0]
                                 == summary["right_entries"] - unequal[1])
                    if summary["rows"] != self.EXPECTED[kind] or unequal != expected_unequal \
                            or not invariant:
                        bad += 1
                        problems.append((str(path), heap_name, kind, summary["rows"], unequal))
                    if len(tuples) <= 3000:
                        difflib_checked += 1
                        difflib_agree += hs.difflib_unmatched(tuples, right) == unequal
        print(f"\nT17 heaps {heaps} runs {runs} bad {bad} moved rows {moved} "
              f"difflib {difflib_agree}/{difflib_checked}")
        self.assertEqual(problems[:5], [])
        self.assertEqual((heaps, runs), (884, 2652))
        self.assertEqual((bad, moved), (0, 0))
        self.assertEqual(difflib_agree, difflib_checked)
        self.assertEqual(difflib_checked, 2445)


# ---- T18: the cost guard -----------------------------------------------------------------

class CostGuard(unittest.TestCase):
    def test_t18_200000_entries_every_body_changed(self):
        n = 200000
        left = [("leaf", 172, 4, (), i.to_bytes(4, "big"), 0, 0) for i in range(n)]
        right = [("leaf", 172, 4, (), (i ^ 0x55555555).to_bytes(4, "big"), 0, 0)
                 for i in range(n)]
        started = time.perf_counter()
        al = heapcompare.align(left, right)
        elapsed = time.perf_counter() - started
        print(f"\nT18 align of 2 x {n} entries, every body changed: {elapsed:.2f} s")
        self.assertEqual(al.counts["changed"], n)
        self.assertEqual(len(al.rows), n)
        self.assertEqual({row[0] for row in al.rows}, {"changed"})
        self.assertLess(elapsed, 60)


if __name__ == "__main__":
    unittest.main()
