"""`read-heap-refs` command line, envelope, output bound, cost guard and docs (slice 11: T1, T12-T14, T17).

Expected values come from spec `## Interface`, `## Cost bound` and `## Tests` (copied into
`heap_support` and below as literals) and from test-side builders, never from the command's own
output. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import ast
import json
import re
import sys
import time
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import cli, heapread

REPO = hs.REPO
ADD = hs.fixture(hs.ADD)
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
               "version_declaration", "case", "values", "native", "overall_reading", "gap",
               "limits", "heap_refs"]


class Envelope(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def check(self, result, read):
        self.assertEqual(set(result), hs.REFS_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.REFS_COMMAND, [], None))
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["limits"], hs.REFS_LIMITS)
        for words in hs.REFS_WORDS:
            self.assertIn(words, result["limits"])
        if read:
            self.assertEqual((result["status"], result["reason"], result["gap"], result["message"]),
                             ("read", None, None, "heap uid references listed as computed; "
                                                  "see limits"))
        else:
            self.assertIsNone(result["heap_refs"])
            self.assertNotEqual(result["status"], "read")

    def test_t1_read_result(self):
        code, result = hs.read_refs(ADD, "BDHb")
        self.assertEqual(code, 0)
        self.check(result, True)
        self.assertEqual((result["path"], result["family"], result["size"],
                          result["sha256"]),
                         (str(ADD), "rsrc-binary", len(ADD.read_bytes()),
                          rsrc.sha256_bytes(ADD.read_bytes())))
        refs = result["heap_refs"]
        self.assertEqual(list(refs), hs.REFS_KEYS)
        self.assertEqual(list(refs["framing"]), hs.REFS_FRAMING_KEYS)
        self.assertEqual(list(refs["summary"]), hs.REFS_SUMMARY_KEYS)
        self.assertEqual(list(refs["references"]), hs.REFS_BLOCK_KEYS)
        self.assertEqual(refs["names"], hs.REFS_NAMES)
        self.assertEqual(refs["rule"], hs.REFS_RULE)
        self.assertEqual(refs["selected"], "BDHb")
        self.assertTrue(refs["framing"]["balanced"])
        self.assertEqual(refs["references"]["path_limit"], 64)
        s = refs["summary"]
        self.assertEqual(s["references"], s["resolved"] + s["unresolved"])
        self.assertGreaterEqual(s["definitions"], s["distinct_uids"])
        self.assertFalse({"save_version", "selected_version", "meaning", "type", "primitive",
                          "wire", "entries", "heap"} & set(refs))

    def test_t1_framing_and_rule_of_the_owner_files_equal_read_heap_tree(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(name, heap=heap_name):
                    path = hs.fixture(name)
                    code, refs = hs.read_refs(path, heap_name)
                    self.assertEqual(code, 0, refs["message"])
                    self.check(refs, True)
                    _, tree = hs.read_tree(path, heap_name)
                    framing = tree["heap"]["framing"]
                    self.assertEqual(refs["heap_refs"]["framing"],
                                     {k: framing[k] for k in hs.REFS_FRAMING_KEYS})
                    self.assertEqual(refs["heap_refs"]["rule"], hs.REFS_RULE)
                    for key in ("selected", "block", "save_versions", "compression"):
                        self.assertEqual(refs["heap_refs"][key], tree["heap"][key])

    def test_t1_usage_and_refusal_results(self):
        out = rsrc.run_main_checked([hs.REFS_COMMAND, "a"])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (1, "usage"))
        self.check(result, False)
        out = rsrc.run_main_checked(hs.refs_argv(ADD, "BDHb", hs.WRONG), [ADD])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "original-hash"))
        self.check(result, False)
        bad = self.write("bad.vi", hs.with_heap(ADD.read_bytes(), hs.heap_of(ADD.read_bytes())[:-1]))
        out = rsrc.run_main_checked(hs.refs_argv(bad, "BDHb"), [bad])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "heap-length-prefix"))
        self.check(result, False)

    def test_t1_the_real_process_prints_one_json_object(self):
        proc = rs.run_cli(*hs.refs_argv(ADD, "FPHb", None, "--limit", "2"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        result = json.loads(text)
        self.assertEqual(text, json.dumps(result, indent=2) + "\n")
        self.assertEqual(result["heap_refs"]["references"]["returned"], 2)
        self.assertEqual(proc.stderr, b"")


class CommandLine(unittest.TestCase):
    def test_t14_help_and_the_command_list(self):
        proc = rs.run_cli(hs.REFS_COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for flag in ("--heap", "--expect-sha256", "--offset", "--limit"):
            self.assertIn(flag, text)
        for absent in ("--under", "--case", "--locator", "--expect-left-sha256", "--member"):
            self.assertNotIn(absent, text)
        proc = rs.run_cli("no-such-command")
        message = json.loads(proc.stdout)["message"].replace("'", "")
        self.assertTrue(message.endswith("read-heap-tree, compare-heap-tree, read-heap-refs, "
                                         "read-heap-wires, read-heap-values, find-declared-references, "
                                         "read-link-entries, read-type-list, "
                                         "read-diagram-graph, read-connector-pane, "
                                         "read-class-private-data, read-vi-settings, "
                                         "read-class-member-panes, "
                                         "find-typedef-users)"), message)

    def test_t14_the_command_is_a_read_command_and_not_a_compare(self):
        self.assertIn(hs.REFS_COMMAND, cli.READ_COMMANDS)
        self.assertIn(hs.REFS_COMMAND, cli.HEAP_REFS_COMMANDS)
        self.assertNotIn(hs.REFS_COMMAND, cli.COMPARE_COMMANDS)
        self.assertNotIn(hs.REFS_COMMAND, cli.HEAP_COMPARE_COMMANDS)
        self.assertNotIn(hs.REFS_COMMAND, cli.RSRC_COMMANDS)

    def test_product_code_is_stdlib_only(self):
        source = (REPO / "src" / "lvagent" / "heaprefs.py").read_text(encoding="utf-8")
        imported = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0] if node.level == 0 else "lvagent")
        self.assertLessEqual(imported, set(sys.stdlib_module_names) | {"lvagent"})
        self.assertTrue({"array", "hashlib", "os", "stat"} <= imported)
        self.assertFalse({"pylavi", "pylabview", "inspect_vi"} & imported)


# ---- T12: the output bound -----------------------------------------------------------------

TAG = -2147483648
LONG_TAG = 466  # OF__decomposeArraySplitNodeSplitDimension, 41 characters (heapnames FIELD_TAGS)
LONG_CLASS = 333  # SL__decomposeRecomposeStructure
ROW_BOUND = 2500
FILLER = 1000000  # entries before the nest: seven-digit indexes and offsets


def bound_heap(count, tag, nested=69):
    """Root, `FILLER` plain leaves, one definition (uid TAG), `nested` open entries with a class
    and `count` reference leaves under the innermost: depth `nested` + 1, every number wide."""
    extended = tag == TAG
    cls = [(-2, 2147483647 if extended else LONG_CLASS)]
    definition = hs.node(tag, uid=TAG, attrs=cls, extended=extended)
    leaves = b"".join(hs.leaf(tag, b"", uid=TAG, extended=extended) for _ in range(count))
    inner = leaves
    for _ in range(nested):
        inner = hs.node(tag, inner, attrs=cls, extended=extended)
    return hs.heap(hs.node(-7, hs.leaf(5, b"") * FILLER, definition, inner))


class OutputBound(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = ADD.read_bytes()

    def run_bound(self, count, tag, *extra):
        path = self.write("bound.vi", hs.with_heap(self.raw, bound_heap(count, tag)))
        code, out = hs.refs_stdout(path, "BDHb", *extra)
        self.assertEqual(code, 0, out[:300])
        result = json.loads(out)
        rows = result["heap_refs"]["references"]["references"]
        sizes = [len(json.dumps({"heap_refs": {"references": {"references": [row]}}}, indent=2))
                 for row in rows]
        return result, rows, sizes, len(out.encode("utf-8"))

    def check_rows(self, rows, tag):
        row = rows[0]
        self.assertEqual((row["state"], row["uid"], row["tag"], row["depth"], row["path_depth"],
                          row["path_truncated"], len(row["path"])),
                         ("resolved", TAG, tag, 70, 70, True, 64))
        self.assertGreaterEqual(row["offset"], 2 * FILLER)
        self.assertEqual(row["target"]["index"], FILLER + 1)
        self.assertEqual(row["owner"]["index"], FILLER + 3 + 68)
        if tag == LONG_TAG:
            self.assertEqual(len(row["name"]), 41)
            self.assertEqual(row["name"], row["target"]["name"])
            self.assertEqual(row["target"]["class_name"], "SL__decomposeRecomposeStructure")

    def test_t12_default_page_and_page_of_1000(self):
        for tag in (LONG_TAG, TAG):
            for count, extra, rows_bound in ((200, (), 200), (1000, ("--limit", "1000"), 1000)):
                with self.subTest(tag=tag, rows=count):
                    result, rows, sizes, stdout = self.run_bound(count, tag, *extra)
                    self.assertEqual(len(rows), count)
                    self.check_rows(rows, tag)
                    print(f"\nT12 tag {tag} rows {count}: largest row {max(sizes)} bytes, "
                          f"stdout {stdout} bytes")
                    self.assertLessEqual(max(sizes), ROW_BOUND)
                    self.assertLessEqual(stdout, rows_bound * ROW_BOUND + 6000)


# ---- T13: the cost guard ---------------------------------------------------------------------

class CostGuard(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def test_t13_a_heap_of_2000000_entries(self):
        leaves = hs.leaf(172, b"", uid=300) * (heapread.MAX_ENTRIES - 2)
        h = hs.heap(hs.node(172, leaves, uid=1))
        self.assertLess(len(h), heapread.MAX_HEAP)
        path = self.write("big.vi", hs.with_heap(ADD.read_bytes(), h))
        started = time.perf_counter()
        code, result = hs.read_refs(path, "BDHb", None, "--limit", "1")
        elapsed = time.perf_counter() - started
        print(f"\nT13 {heapread.MAX_ENTRIES} entries: {elapsed:.2f} s")
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        refs = result["heap_refs"]
        self.assertEqual(refs["framing"]["entries"], 2000000)
        self.assertEqual(refs["summary"], {
            "definitions": 1, "distinct_uids": 1, "duplicate_uids": 0, "references": 1999998,
            "resolved": 0, "unresolved": 1999998, "ambiguous": 0})
        self.assertLess(elapsed, 60)


# ---- T17: the slice 10 documentation item (review #1244, carried item 2) -----------------------

class Docs(unittest.TestCase):
    def test_t17_slice_10_output_documents_unnamed_entries_per_side(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        section = text.split("## Reading slice 10: heap alignment", 1)[1].split("\n## ", 1)[0]
        output = section.split("### Output", 1)[1].split("\n### ", 1)[0]
        self.assertIn("unnamed_entries", output)
        self.assertRegex(output, r"unnamed_entries[^.]*\{\"left\": N, \"right\": N\}")
        self.assertIn("left", output)

    def test_slice_11_section_documents_the_command(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertIn("## Reading slice 11: heap uid references", text)
        section = text.split("## Reading slice 11: heap uid references", 1)[1]
        for word in ("read-heap-refs", "--heap {BDHb,FPHb}", "heap_refs", "unresolved",
                     "No LabVIEW was run", "path_truncated", "2,500 bytes", "no new reason"):
            self.assertIn(word.lower(), section.lower())
        self.assertTrue(re.search(r"G4.*second call", section))


if __name__ == "__main__":
    unittest.main()
