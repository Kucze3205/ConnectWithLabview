"""`read-heap-values` command line, envelope, output bound, cost guard and docs (slice 12: T1, T10, T11, T14).

Expected values come from spec `## Interface`, `## Cost bound` and `## Tests` (copied into
`heap_support` and below as literals) and from test-side builders, never from the command's own
output. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import ast
import json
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
               "limits", "heap_values"]
NAMES = {"source": "pylabview 5f20e23d", "source_file": "LVheap.py",
         "source_sha256": "379d6645839ade727257387be4529c47dcd6481cb7cf177ae11e782ec996a7f0",
         "note": "labels as defined in the pinned source; not verified LabVIEW names"}


class Envelope(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def check(self, result, read):
        self.assertEqual(set(result), hs.VALUES_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.VALUES_COMMAND, [], None))
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["limits"], hs.VALUES_LIMITS)
        for words in hs.VALUES_WORDS:
            self.assertIn(words, result["limits"])
        if read:
            self.assertEqual((result["status"], result["reason"], result["gap"], result["message"]),
                             ("read", None, None, hs.VALUES_MESSAGE))
        else:
            self.assertIsNone(result["heap_values"])
            self.assertNotEqual(result["status"], "read")

    def test_t1_read_result(self):
        code, result = hs.read_values(ADD, "BDHb")
        self.assertEqual(code, 0)
        self.check(result, True)
        self.assertEqual((result["path"], result["family"], result["size"], result["sha256"]),
                         (str(ADD), "rsrc-binary", len(ADD.read_bytes()),
                          rsrc.sha256_bytes(ADD.read_bytes())))
        values = result["heap_values"]
        self.assertEqual(list(values), hs.VALUES_KEYS)
        self.assertEqual(list(values["framing"]), hs.VALUES_FRAMING_KEYS)
        self.assertEqual(list(values["summary"]), hs.VALUES_SUMMARY_KEYS)
        self.assertEqual(list(values["values"]), hs.VALUES_BLOCK_KEYS)
        self.assertEqual(values["names"], NAMES)
        self.assertEqual(values["selected"], "BDHb")
        self.assertTrue(values["framing"]["balanced"])
        self.assertEqual(values["values"]["enclosing_limit"], 4)
        for row in values["values"]["rows"]:
            self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
        self.assertFalse({"save_version", "selected_version", "meaning", "type", "primitive",
                          "wire", "entries", "heap", "references"} & set(values))

    def test_t1_rules_equal_the_table(self):
        code, result = hs.read_values(ADD, "FPHb")
        self.assertEqual(code, 0)
        rules = result["heap_values"]["rules"]
        self.assertEqual(rules, hs.VALUES_RULES)
        self.assertEqual([r["tag"] for r in rules], [14, 266, 283, 191, 202, 203, 6, 589, 3])
        self.assertEqual([list(r) for r in rules], [["name", "tag", "kind", "decoded_when",
                                                     "source"]] * 9)

    def test_t1_framing_of_the_owner_files_equals_read_heap_tree(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(name, heap=heap_name):
                    path = hs.fixture(name)
                    code, values = hs.read_values(path, heap_name)
                    self.assertEqual(code, 0, values["message"])
                    self.check(values, True)
                    _, tree = hs.read_tree(path, heap_name)
                    framing = tree["heap"]["framing"]
                    self.assertEqual(values["heap_values"]["framing"],
                                     {k: framing[k] for k in hs.VALUES_FRAMING_KEYS})
                    self.assertEqual(values["heap_values"]["rules"], hs.VALUES_RULES)
                    for key in ("selected", "block", "save_versions", "compression"):
                        self.assertEqual(values["heap_values"][key], tree["heap"][key])

    def test_t1_usage_and_refusal_results(self):
        out = rsrc.run_main_checked([hs.VALUES_COMMAND, "a"])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (1, "usage"))
        self.check(result, False)
        out = rsrc.run_main_checked(hs.values_argv(ADD, "BDHb", hs.WRONG), [ADD])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "original-hash"))
        self.check(result, False)
        bad = self.write("bad.vi", hs.with_heap(ADD.read_bytes(), hs.heap_of(ADD.read_bytes())[:-1]))
        out = rsrc.run_main_checked(hs.values_argv(bad, "BDHb"), [bad])
        result = json.loads(out[1])
        self.assertEqual((out[0], result["reason"]), (2, "heap-length-prefix"))
        self.check(result, False)

    def test_t1_the_real_process_prints_one_json_object(self):
        proc = rs.run_cli(*hs.values_argv(ADD, "FPHb", None, "--limit", "2"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        result = json.loads(text)
        self.assertEqual(text, json.dumps(result, indent=2) + "\n")
        self.assertEqual(result["heap_values"]["values"]["returned"], 2)
        self.assertEqual(proc.stderr, b"")


class CommandLine(unittest.TestCase):
    def test_t14_help_and_the_command_list(self):
        proc = rs.run_cli(hs.VALUES_COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for flag in ("--heap", "--tag", "--expect-sha256", "--offset", "--limit"):
            self.assertIn(flag, text)
        self.assertIn("OF__text", text)
        self.assertIn("all nine", " ".join(text.split()))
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

    def test_t14_the_command_is_a_read_command_in_its_own_tuple(self):
        self.assertIn(hs.VALUES_COMMAND, cli.READ_COMMANDS)
        self.assertEqual(cli.HEAP_VALUES_COMMANDS, (hs.VALUES_COMMAND,))
        for name in ("MEMBER_COMMANDS", "OUTLINE_COMMANDS", "COMPARE_COMMANDS", "RSRC_COMMANDS",
                     "INDEX_COMMANDS", "HEAP_COMMANDS", "HEAP_COMPARE_COMMANDS",
                     "HEAP_REFS_COMMANDS"):
            self.assertNotIn(hs.VALUES_COMMAND, getattr(cli, name), name)

    def test_product_code_is_stdlib_only(self):
        source = (REPO / "src" / "lvagent" / "heapvalues.py").read_text(encoding="utf-8")
        imported = set()
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.Import):
                imported |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add((node.module or "").split(".")[0] if node.level == 0 else "lvagent")
        self.assertLessEqual(imported, set(sys.stdlib_module_names) | {"lvagent"})
        self.assertTrue({"hashlib", "os", "stat"} <= imported)
        self.assertFalse({"pylavi", "pylabview", "inspect_vi"} & imported)

    def test_the_files_the_spec_names_are_the_only_new_modules(self):
        # heapread, heaprefs, heapcompare, heapnames, family, rsrcread and rsrccompare do not
        # know the new command
        for name in ("heapread", "heaprefs", "heapcompare", "heapnames", "family", "rsrcread",
                     "rsrccompare"):
            text = (REPO / "src" / "lvagent" / f"{name}.py").read_text(encoding="utf-8")
            self.assertNotIn("read-heap-values", text, name)
            self.assertNotIn("heapvalues", text, name)


# ---- T10: the output bound -----------------------------------------------------------------

LONG_TAG = 466  # OF__decomposeArraySplitNodeSplitDimension, 41 characters (heapnames FIELD_TAGS)
LONG_CLASS = 333  # SL__decomposeRecomposeStructure
WIDE = -2147483648
ROW_BOUND = 2800  # slice 13: 1,846 + 768 + 64 = 2,678, rounded up (spec ## Output bound)
FILLER_SMALL = 1800000  # two-byte leaves: seven-digit entry indexes
FILLER_BIG = 100000  # 128-byte leaves: offsets in the eight-digit range (heap < 16 MiB)
NEST = 12


def bound_heap(count, variant):
    """Root, the fillers, `NEST` open entries (the innermost four are the enclosing window) and
    `count` leaves of tag 589 with a 128-byte body (the longest body whose `hex` is kept).
    `names`: 41-character names and class 333 (31-character class name); `wide`: extended tags,
    class 2,147,483,647 and uid -2,147,483,648 on every open entry; `text` (slice 13): the
    `names` nesting with class 1 on the innermost open entry and `count` leaves of tag 3 whose
    128-byte body of `\x01` is decoded text (768 escaped characters)."""
    extended = variant == "wide"
    tag = WIDE if extended else LONG_TAG
    attrs = [(-2, 2147483647 if extended else LONG_CLASS), (-3, WIDE)]
    inner = (hs.leaf(3, b"\x01" * 128) if variant == "text" else hs.leaf(589, b"\x01" * 128)) * count
    for level in range(NEST):
        pairs = [(-2, 1), (-3, WIDE)] if variant == "text" and level == 0 else attrs
        inner = hs.node(tag, inner, attrs=pairs, extended=extended)
    return hs.heap(hs.node(-7, hs.leaf(5, b"") * FILLER_SMALL,
                           hs.leaf(5, b"\x00" * 125) * FILLER_BIG, inner))


class OutputBound(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = ADD.read_bytes()

    def run_bound(self, path, *extra):
        code, out = hs.values_stdout(path, "BDHb", *extra)
        self.assertEqual(code, 0, out[:300])
        result = json.loads(out)
        rows = result["heap_values"]["values"]["rows"]
        sizes = [len(json.dumps({"heap_values": {"values": {"rows": [row]}}}, indent=2))
                 for row in rows]
        return rows, sizes, len(out.encode("utf-8"))

    def test_t10_default_page_and_page_of_1000(self):
        for variant in ("names", "wide", "text"):
            h = bound_heap(1000, variant)
            self.assertLess(len(h), heapread.MAX_HEAP)
            path = self.write(variant + ".vi", hs.with_heap(self.raw, h))
            for count, extra, stdout_bound in ((200, (), 568000),
                                               (1000, ("--limit", "1000"), 2808000)):
                with self.subTest(variant=variant, rows=count):
                    rows, sizes, stdout = self.run_bound(path, *extra)
                    self.assertEqual(len(rows), count)
                    row = rows[0]
                    want = (("OF__text", "decoded", None) if variant == "text"
                            else ("OF__ConstValue", "raw", "length"))
                    self.assertEqual((row["name"], row["state"], row["reason"], row["depth"],
                                      row["body"]["length"], len(row["body"]["hex"])),
                                     (*want, NEST + 1, 128, 256))
                    if variant == "text":
                        self.assertEqual(row["value"], {"text": "\x01" * 128})
                        self.assertEqual(row["enclosing"][-1]["class"], 1)
                    self.assertEqual(len(row["enclosing"]), 4)
                    self.assertGreaterEqual(row["offset"], 16000000)
                    self.assertGreaterEqual(row["index"], 1900000)
                    if variant in ("names", "text"):
                        self.assertEqual([len(e["name"]) for e in row["enclosing"]], [41] * 4)
                        self.assertEqual(row["enclosing"][0]["class_name"],
                                         "SL__decomposeRecomposeStructure")
                    else:
                        self.assertEqual([(e["name"], e["class"], e["uid"])
                                          for e in row["enclosing"]],
                                         [(None, 2147483647, WIDE)] * 4)
                    print(f"\nT10 {variant} rows {count}: largest row {max(sizes)} bytes "
                          f"(stdout {stdout} bytes); row 0: {json.dumps(row)[:200]}...")
                    self.assertLessEqual(max(sizes), ROW_BOUND)
                    self.assertLessEqual(stdout, stdout_bound)


# ---- T11: the cost guard ---------------------------------------------------------------------

class CostGuard(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def test_t11_a_heap_of_2000000_entries(self):
        leaves = hs.entry(hs.LEAF, 283, 1, (), b"\x01") * (heapread.MAX_ENTRIES - 2)
        h = hs.heap(hs.node(-7, leaves))
        self.assertLess(len(h), heapread.MAX_HEAP)
        path = self.write("big.vi", hs.with_heap(ADD.read_bytes(), h))
        started = time.perf_counter()
        code, result = hs.read_values(path, "BDHb", None, "--limit", "1")
        elapsed = time.perf_counter() - started
        print(f"\nT11 {heapread.MAX_ENTRIES} entries: {elapsed:.2f} s")
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        values = result["heap_values"]
        self.assertEqual(values["framing"]["entries"], 2000000)
        s = values["summary"]
        self.assertEqual((s["rows"], s["decoded"], s["raw"]), (1999998, 1999998, 0))
        self.assertEqual(values["values"]["total_rows"], 1999998)
        self.assertEqual(values["values"]["returned"], 1)
        self.assertEqual(values["values"]["next_offset"], 1)
        self.assertEqual(values["values"]["rows"][0]["enclosing"][0]["index"], 0)
        self.assertLess(elapsed, 60)


# ---- the documentation item -------------------------------------------------------------------

class Docs(unittest.TestCase):
    def test_slice_13_section_documents_the_ninth_row(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        title = "## Reading slice 13: heap text labels"
        self.assertIn(title, text)
        section = text.split(title, 1)[1].split("\n## ", 1)[0]
        for word in ("OF__text", "ASCII", "encoding", "code page", "2,800 bytes", "raw",
                     "No LabVIEW was run"):
            self.assertIn(word.lower(), section.lower(), word)
        slice_12 = text.split("## Reading slice 12: heap body values", 1)[1].split("\n## ", 1)[0]
        self.assertIn("2,800 bytes", slice_12)

    def test_slice_12_section_documents_the_command(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        title = "## Reading slice 12: heap body values"
        self.assertIn(title, text)
        section = text.split(title, 1)[1].split("\n## ", 1)[0]
        for word in ("read-heap-values", "--heap {BDHb,FPHb}", "--tag", "heap_values",
                     "OF__bounds", "OF__termBounds", "OF__typeDesc", "OF__parmIndex",
                     "OF__primIndex", "OF__primResID", "OF__ddoUID", "OF__ConstValue",
                     "be_signed", "be_unsigned", "enclosing", "No LabVIEW was run",
                     "no new reason", "corpus rule", "raw"):
            self.assertIn(word.lower(), section.lower(), word)


if __name__ == "__main__":
    unittest.main()
