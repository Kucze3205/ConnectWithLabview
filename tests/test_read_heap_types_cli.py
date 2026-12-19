"""`read-heap-values --types`: rows, object, paging, flag form, limits, docs, pins, no pylabview and the
suite without the environment (slice 17: U1-U11).

Spec: docs/research/0301-reading-slice17-spec.md `## Tests`. Expected values come from the spec's row
table (M§Layout, [C]), from hand-computed joins through the fixture's DTHP (count 4, shift 3) and its
top list as the table states them, and from test-side builders, never from the output of the
command under test. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc

REPO = hs.REPO
NAME = "constant-2-separate.vi"
FIXTURE = hs.fixture(NAME)
FIXTURE_SHA256 = "e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7"
SPEC = REPO / "docs" / "research" / "0301-reading-slice17-spec.md"
MEASUREMENTS = REPO / "docs" / "research" / "0301-reading-slice17-measurements.md"
SPEC_SHA256 = "1bc4abdb04cf8ac1355e5875fb6b81795a4f9ef9fa310f454fe2b717efb5d62a"
MEASUREMENTS_SHA256 = "818ccd04840642bcbdde7dbb0869a0a260de46f3bc90113412998a24f7fc5fab"
TYPE_KEYS = ["requested", "resolved", "unresolved_reason", "top_index", "flat_index", "type_code",
             "type_label", "size", "flags"]
TYPES_KEYS = ["vctp_block", "dthp_block", "heap_slice", "flat_count", "top_count", "notes"]
BLOCK_KEYS = ["type", "id", "offset", "length"]
NOTES = [
    "typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry "
    "top_index of the top-level list; pylabview's rule, not LabVIEW's meaning",
    "type is null for rows that are not decoded typeid rows",
    "flags and descriptor payloads are not decoded",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
]
# The spec's row table: (heap, offset) -> (typeid, top, flat, code, label, size, flags,
# enclosing[-1] name, class_name, uid, index).
TABLE = {
    ("BDHb", 210): (3, 5, 4, 3, "NumInt32", 5, 0, "OF__dco", "SL__bDConstDCO", 118, 34),
    ("BDHb", 536): (4, 6, 4, 3, "NumInt32", 5, 0, "OF__ddo", "SL__stdNum", 125, 37),
    ("FPHb", 448): (1, 3, 3, 3, "NumInt32", 13, 64, "SL__arrayElement", "SL__fPDCO", 68, 83),
    ("FPHb", 1140): (2, 4, 3, 3, "NumInt32", 13, 64, "OF__ddo", "SL__stdNum", 53, 86),
}
# The join of the fixture for typeids 1..4 (DTHP count 4, shift 3): typeid -> (top, flat, size, flags),
# the four rows of the table above.
JOIN = {1: (3, 3, 13, 64), 2: (4, 3, 13, 64), 3: (5, 4, 5, 0), 4: (6, 4, 5, 0)}
UNRESOLVED = {"resolved": False, "flat_index": None, "type_code": None, "type_label": None,
              "size": None, "flags": None}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def typed_row(typeid, top_index, flat, code, label, size, flags):
    return dict(zip(TYPE_KEYS, [typeid, True, None, top_index, flat, code, label, size, flags]))


def joined_type(typeid):
    top, flat, size, flags = JOIN[typeid]
    return typed_row(typeid, top, flat, 3, "NumInt32", size, flags)


def unresolved_type(typeid, reason, top_index):
    return {"requested": typeid, "resolved": False, "unresolved_reason": reason,
            "top_index": top_index, "flat_index": None, "type_code": None, "type_label": None,
            "size": None, "flags": None}


class Case(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = FIXTURE.read_bytes()
        self.assertEqual(sha(self.raw), FIXTURE_SHA256)

    def read(self, path, heap, *extra):
        code, result = hs.read_values(path, heap, None, *extra)
        self.assertEqual(code, 0, result["message"])
        return result

    def built(self, h, heap="BDHb", dthp=None, name="built.vi"):
        """The fixture with its heap `heap` replaced by `h` and, if given, its DTHP block."""
        raw = hs.with_heap(self.raw, h, heap)
        if dthp is not None:
            raw = hs.rebuild(raw, {("DTHP", 0): dthp})
        return self.write(name, raw)

    def type_desc_heap(self, bodies):
        return hs.forest(*[hs.leaf(283, body) for body in bodies])


class DefaultUnchanged(Case):
    def test_u1_without_the_flag_nothing_changes(self):
        for heap in ("BDHb", "FPHb"):
            plain = self.read(FIXTURE, heap)
            typed = self.read(FIXTURE, heap, "--types")
            self.assertEqual(set(plain), hs.VALUES_FIELDS)
            self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
            self.assertNotIn("types", plain["heap_values"])
            for row in plain["heap_values"]["values"]["rows"]:
                self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
            self.assertEqual(list(typed["heap_values"]), list(plain["heap_values"]) + ["types"])
            for row in typed["heap_values"]["values"]["rows"]:
                self.assertEqual(list(row), hs.VALUES_ROW_KEYS + ["type"])
                del row["type"]
            del typed["heap_values"]["types"]
            self.assertTrue(typed["limits"].startswith(hs.VALUES_LIMITS + " "))
            typed["limits"] = hs.VALUES_LIMITS
            self.assertEqual(typed, plain)

    def test_u1_a_broken_vctp_still_reads_without_the_flag(self):
        path = self.write("novctp.vi", hs.rebuild(self.raw, drop={("VCTP", 0)}))
        self.read(path, "BDHb")
        code, result = hs.read_values(path, "BDHb", None, "--types")
        self.assertEqual((code, result["reason"]), (2, "heap-block-missing"))


class FixtureRows(Case):
    def test_u2_the_fixture_rows_equal_the_spec_table(self):
        seen = set()
        for heap in ("BDHb", "FPHb"):
            result = self.read(FIXTURE, heap, "--types")
            values = result["heap_values"]
            for row in values["values"]["rows"]:
                if row["kind"] != "typeid":
                    continue
                typeid, top, flat, code, label, size, flags, name, cls, uid, index = \
                    TABLE[(heap, row["offset"])]
                seen.add((heap, row["offset"]))
                self.assertEqual(list(row["type"]), TYPE_KEYS)
                self.assertEqual(row["type"], typed_row(typeid, top, flat, code, label, size, flags))
                self.assertEqual(row["value"], {"typeid": typeid})
                last = row["enclosing"][-1]
                self.assertEqual((last["name"], last["class_name"], last["uid"], last["index"]),
                                 (name, cls, uid, index))
            types = values["types"]
            self.assertEqual(list(types), TYPES_KEYS)
            self.assertEqual(list(types["vctp_block"]), BLOCK_KEYS)
            self.assertEqual(list(types["dthp_block"]), BLOCK_KEYS)
            self.assertEqual((types["vctp_block"]["type"], types["dthp_block"]["type"]),
                             ("VCTP", "DTHP"))
            self.assertEqual((types["vctp_block"]["length"], types["dthp_block"]["length"]), (70, 4))
            self.assertEqual(types["heap_slice"], {"count": 4, "index_shift": 3})
            self.assertEqual((types["flat_count"], types["top_count"]), (5, 6))
            self.assertEqual(types["notes"], NOTES)
        self.assertEqual(seen, set(TABLE))

    def test_u2_the_blocks_are_those_of_the_container(self):
        _, blocks = rsrc.parse_blocks(self.raw)
        where = {t: (t, rid, off, ln) for t, rid, off, ln in blocks if t in ("VCTP", "DTHP")}
        types = self.read(FIXTURE, "BDHb", "--types")["heap_values"]["types"]
        self.assertEqual(tuple(types["vctp_block"].values()), where["VCTP"])
        self.assertEqual(tuple(types["dthp_block"].values()), where["DTHP"])

    def test_u3_other_rows_are_null(self):
        for heap in ("BDHb", "FPHb"):
            for tag in (None, "OF__bounds", "OF__text", "OF__ConstValue"):
                extra = ["--types"] + ([] if tag is None else ["--tag", tag])
                values = self.read(FIXTURE, heap, *extra)["heap_values"]
                self.assertEqual(list(values["types"]), TYPES_KEYS)
                for row in values["values"]["rows"]:
                    if row["kind"] != "typeid":
                        self.assertIsNone(row["type"], (heap, tag, row["name"]))
                    else:
                        self.assertIsInstance(row["type"], dict)
            only = self.read(FIXTURE, heap, "--types", "--tag", "OF__typeDesc")["heap_values"]
            full = self.read(FIXTURE, heap, "--types")["heap_values"]
            by_index = {r["index"]: r for r in full["values"]["rows"] if r["name"] == "OF__typeDesc"}
            self.assertEqual(len(only["values"]["rows"]), len(by_index))
            self.assertEqual(len(by_index), 2)
            for row in only["values"]["rows"]:
                other = dict(by_index[row["index"]])
                mine = dict(row)
                other.pop("ref"), mine.pop("ref")
                self.assertEqual(mine, other)
            self.assertEqual(only["types"], full["types"])


class Paging(Case):
    def test_u4_pages_concatenate_on_the_fixture_and_a_built_file(self):
        bodies = [b"\x01", b"\x02", b"\x03", b"\x04", b"\x00", b"\x05", b"\xff"]
        built = self.built(self.type_desc_heap(bodies))
        for path in (FIXTURE, built):
            for heap in ("BDHb",) if path == built else ("BDHb", "FPHb"):
                whole = self.read(path, heap, "--types", "--limit", "1000")["heap_values"]
                rows = whole["values"]["rows"]
                if path == built:
                    self.assertEqual(len(rows), 7)
                    self.assertTrue(all(isinstance(r["type"], dict) for r in rows))
                for size in (1, 3):
                    joined, offset, types = [], 0, []
                    while offset is not None:
                        page = self.read(path, heap, "--types", "--limit", str(size),
                                         "--offset", str(offset))["heap_values"]
                        joined += page["values"]["rows"]
                        types.append(page["types"])
                        offset = page["values"]["next_offset"]
                    self.assertEqual(joined, rows, (heap, size))
                    self.assertTrue(all(t == whole["types"] for t in types))


class FlagForm(Case):
    def test_u5_help_lists_the_flag(self):
        proc = rs.run_cli(hs.VALUES_COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for flag in ("--heap", "--tag", "--expect-sha256", "--offset", "--limit", "--types"):
            self.assertIn(flag, text)
        self.assertIn("all nine", " ".join(text.split()))
        for absent in ("--under", "--case", "--locator", "--expect-left-sha256", "--member"):
            self.assertNotIn(absent, text)

    def test_u5_a_value_for_the_flag_is_a_usage_error(self):
        argv = hs.values_argv(FIXTURE, "BDHb", None, "--types=1")
        code, out, _ = rsrc.run_main_checked(argv, [FIXTURE])
        result = json.loads(out)
        self.assertEqual((code, result["status"], result["reason"]), (1, "error", "usage"))
        argv = hs.values_argv(FIXTURE, "BDHb", None, "--types", "1")
        code, out, _ = rsrc.run_main_checked(argv, [FIXTURE])
        self.assertEqual((code, json.loads(out)["reason"]), (1, "usage"))


class JoinFailures(Case):
    def test_u6_join_failures_and_raw_rows(self):
        built = self.built(self.type_desc_heap([b"\x00", b"\xff", b"\x05", b"\x01" * 9]))
        rows = self.read(built, "BDHb", "--types")["heap_values"]["values"]["rows"]
        self.assertEqual([r["state"] for r in rows], ["decoded", "decoded", "decoded", "raw"])
        # count 4: typeid below 1 or above 4 is out of range and has no top index
        self.assertEqual(rows[0]["type"], unresolved_type(0, "typeid-out-of-range", None))
        self.assertEqual(rows[1]["type"], unresolved_type(-1, "typeid-out-of-range", None))
        self.assertEqual(rows[2]["type"], unresolved_type(5, "typeid-out-of-range", None))
        self.assertIsNone(rows[3]["type"])
        for row in rows[:3]:
            self.assertEqual({k: row["type"][k] for k in UNRESOLVED if k != "resolved"},
                             {k: v for k, v in UNRESOLVED.items() if k != "resolved"})

    def test_u6_a_shift_beyond_the_top_list(self):
        built = self.built(self.type_desc_heap([b"\x01", b"\x04"]), dthp=b"\x00\x04\x00\x64")
        values = self.read(built, "BDHb", "--types")["heap_values"]
        # shift 100: top_index = 100 + typeid - 1; the top list has 6 entries
        self.assertEqual([r["type"] for r in values["values"]["rows"]],
                         [unresolved_type(1, "top-index-out-of-range", 100),
                          unresolved_type(4, "top-index-out-of-range", 103)])
        self.assertEqual(values["types"]["heap_slice"], {"count": 4, "index_shift": 100})

    def test_u6_a_zero_count_resolves_nothing(self):
        built = self.built(self.type_desc_heap([b"\x01"]), dthp=b"\x00\x00")
        values = self.read(built, "BDHb", "--types")["heap_values"]
        self.assertEqual(values["values"]["rows"][0]["type"],
                         unresolved_type(1, "typeid-out-of-range", None))
        self.assertEqual(values["types"]["heap_slice"], {"count": 0, "index_shift": None})

    def test_u6_the_joined_rows_of_a_built_file(self):
        built = self.built(self.type_desc_heap([b"\x01", b"\x02", b"\x03", b"\x04", b"\x00\x03"]))
        rows = self.read(built, "BDHb", "--types")["heap_values"]["values"]["rows"]
        self.assertEqual([r["type"] for r in rows[:4]], [joined_type(n) for n in (1, 2, 3, 4)])
        self.assertEqual(rows[4]["value"], {"typeid": 3})
        self.assertEqual(rows[4]["type"], joined_type(3))


class LimitsText(Case):
    def test_u7_the_limits_text(self):
        result = self.read(FIXTURE, "BDHb", "--types")
        self.assertTrue(result["limits"].startswith(hs.VALUES_LIMITS + " "))
        tail = result["limits"][len(hs.VALUES_LIMITS) + 1:]
        positions = [tail.index(word) for word in
                     ("join rule", "TD_FULL_TYPE", "not claimed", "flags", "payloads")]
        self.assertEqual(positions, sorted(positions))
        code, wrong = hs.read_values(FIXTURE, "BDHb", hs.WRONG, "--types")
        self.assertEqual((code, wrong["reason"]), (2, "original-hash"))
        self.assertEqual(wrong["limits"], result["limits"])
        code, plain = hs.read_values(FIXTURE, "BDHb", hs.WRONG)
        self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
        code, out, _ = rsrc.run_main_checked(hs.values_argv(FIXTURE, "BDHb", None, "--types", "--limit", "0"))
        usage = json.loads(out)
        self.assertEqual((code, usage["reason"], usage["limits"]), (1, "usage", hs.VALUES_LIMITS))


class Docs(unittest.TestCase):
    HEADING = "## Reading slice 17: types on heap values"

    def test_u8_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-1], self.HEADING)
        section = text[text.index(self.HEADING):]
        for word in ("--types", "read-heap-values", "type", "heap_values.types",
                     "typeid-out-of-range", "top-index-out-of-range", "type-list-malformed",
                     "No LabVIEW was run", "TD_FULL_TYPE", "enclosing"):
            self.assertIn(word, section)


class Pins(unittest.TestCase):
    def test_u9_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)
        self.assertEqual((SPEC.stat().st_size, MEASUREMENTS.stat().st_size), (21715, 11188))


CHILD = r"""
import sys, io, json, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, "src")
from lvagent import cli
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = cli.main(["read-heap-values", sys.argv[1], "--heap", "BDHb", "--expect-sha256", sys.argv[2],
                     "--types"])
result = json.loads(out.getvalue())
assert code == 0, result["message"]
assert result["heap_values"]["types"]["flat_count"] == 5
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class NoPylabview(unittest.TestCase):
    def test_u10_the_command_imports_no_pylabview(self):
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(FIXTURE), FIXTURE_SHA256],
                              cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


def _count_tests(module, with_set_up_class=False):
    """Test methods of the module file (or classes with `setUpClass`) by its syntax tree."""
    tree = ast.parse((REPO / "tests" / module).read_text(encoding="utf-8"))
    if with_set_up_class:
        return sum(1 for c in tree.body if isinstance(c, ast.ClassDef)
                   and any(isinstance(f, ast.FunctionDef) and f.name == "setUpClass" for f in c.body))
    return sum(1 for c in tree.body if isinstance(c, ast.ClassDef)
               for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test_"))


class SuiteWithoutEnvironment(unittest.TestCase):
    def test_u11_the_suite_without_the_environment(self):
        if os.environ.get("LVAGENT_SUITE_CHILD"):
            return
        env = {k: v for k, v in os.environ.items()
               if k != "LABVIEW_ENVIRONMENT" and not k.startswith("PYTHON")}
        env["LVAGENT_SUITE_CHILD"] = "1"
        proc = subprocess.run([sys.executable, "-I", "-B", "-m", "unittest", "discover", "-s", "tests"],
                              cwd=REPO, env=env, capture_output=True, timeout=3000)
        lines = proc.stderr.decode("utf-8").strip().splitlines()
        self.assertEqual(proc.returncode, 0, "\n".join(lines[-15:]))
        s = _count_tests("test_read_heap_types_cases.py", with_set_up_class=True)
        f = (_count_tests("test_read_heap_types_cli.py")
             + _count_tests("test_read_heap_types_refusals.py"))
        self.assertEqual(lines[-1], f"OK (skipped={71 + s})")
        ran = int(re.search(r"^Ran (\d+) tests?", "\n".join(lines), re.M).group(1))
        self.assertGreaterEqual(ran, 846 + f)


if __name__ == "__main__":
    unittest.main()
