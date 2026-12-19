"""`read-link-entries` linker ident labels (slice 15: T1-T13).

Spec: docs/research/0295-reading-slice15-spec.md `## Tests`; measurements `M`:
docs/research/0295-reading-slice15-measurements.md. Expected values come from the spec, from M, from the
hand-written matrix below, from the staged coverage data of the review (T11) and from a test-side
second method (T12), never from the command's own output. [fix] tests never skip; [env] tests (T11,
T12) skip as a whole without `LABVIEW_ENVIRONMENT`. Nothing here imports pylabview.
"""
import ast
import collections
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
import unittest
from unittest import mock

import linknames_gen as gen
import read_support as rs
import rsrc_support as rsrc
import test_read_link_entries_cases as lc
import test_read_link_entries_cli as cli_tests
from lvagent import cli, linkinfo, linknames

COMMAND = lc.COMMAND
SPEC = rs.REPO / "docs" / "research" / "0295-reading-slice15-spec.md"
MEASUREMENTS = rs.REPO / "docs" / "research" / "0295-reading-slice15-measurements.md"
SPEC_SHA256 = "41f3c76b5d4a8f6900ddab9c6e28e565b7e76b40509b20a7ae65c1599b618dd7"
MEASUREMENTS_SHA256 = "8d54051c3f50bdc477aa34c8c6ca09ba1a51a562605c9cf969a92ae253aad8ae"
SOURCE_SHA256 = "43afc0286fedf1949e45283ef1d115a8c058c04e4bf2278159952611e44b6615"
SOURCE_COMMIT = "5f20e23de6a386021eb955c825cc43d221f09ff1"
WRONG = "0" * 64
HEADERS = ("LVIN", "LVCC", "FPHP", "BDHP", "VIDS")
BLOCK_OF = {"LVIN": "LIvi", "LVCC": "LIvi", "FPHP": "LIfp", "BDHP": "LIbd", "VIDS": "LIbd"}
CONDITIONAL_IDENTS = ("LVCC", "CCCC", "LVIN", "LVPR", "POLY", "LVSB", "XFun", "SFTB", "VIDS")
FORBIDDEN = {"kind", "dependency", "typedef", "resolved", "exists"}

LIMITS = (
    "No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and LIbd "
    "blocks, found by a byte scan: an ident, a number and a stored path, as bytes. A path is not a "
    "resolved file, a dependency, a class or library membership, a typedef or a behaviour. An "
    "ident_label is the class name that the parser pylabview gives the stored ident in its "
    "newLinkObject function: a label of that parser, not a LabVIEW name, dependency, sub-VI call or "
    "typedef claim. The meaning of idents and of the bytes between them is not decoded, and the "
    "list is not known to be complete.")
NOTES = [
    "idents are 4 bytes as stored",
    "n is a u32 as stored, not a string count",
    "a path is the stored PTH0 bytes, not a resolved file",
    "bytes between n and the path are not decoded",
    "ident_label is pylabview's class name for (header_ident, ident), null if it has none",
]
LABEL_SOURCE = {
    "source": "pylabview 5f20e23d",
    "source_file": "LVlinkinfo.py",
    "source_function": "newLinkObject",
    "source_lines": "4235-4469",
    "source_sha256": SOURCE_SHA256,
    "source_commit": SOURCE_COMMIT,
    "note": "labels are pylabview class names (LinkObj + name) for (header_ident, ident), not "
            "LabVIEW names and not a dependency, sub-VI call or typedef claim; null: "
            "newLinkObject has no class for the pair",
}
ROW_KEYS = ["block", "block_id", "entry", "offset", "length", "ident", "ident_label", "n",
            "paths_total", "paths"]
SUMMARY_KEYS = ["block", "block_id", "offset", "length", "header_ident", "header_count",
                "entries_found", "paths", "empty_paths", "unparsed_paths", "other_path_formats"]
RESULT_KEYS = cli_tests.RESULT_KEYS
LINK_KEYS = ["blocks", "absent_blocks", "entries", "notes", "label_source", "unlabelled_entries"]

# T3: M Table "Conditional", written by hand; `-` is None, names without the `LinkObj` prefix.
MATRIX = {
    "LVCC": ("VIToCCLink", "VIToCCLink", "TypeDefToCCLink", "VIToCCLink", None),
    "CCCC": ("VIToCCLink", "VIToCCLink", None, "VIToCCLink", None),
    "LVIN": ("VIToStdVILink", None, None, "VIToStdVILink", None),
    "LVPR": ("VIToProgRetLink", None, None, None, None),
    "POLY": ("VIToPolyLink", None, None, "VIToPolyLink", None),
    "LVSB": (None, None, None, "DSToCINLink", "DSToCINLink"),
    "XFun": (None, None, None, "DSToExtFuncLink", "DSToExtFuncLink"),
    "SFTB": (None, None, None, None, "DSToScriptLink"),
    "VIDS": (None, None, None, None, "DSToDSLink"),
}

# T11: the 24 (header, ident) pairs of `1316-coverage.tsv` (cross-checked with the review's
# `1322-corpus-out.txt`, identical): block, header, ident, label, rows over the 442 files.
PAIRS = (
    ("LIbd", "BDHP", "DDPI", "LinkObjDDODefaultDataToUDClassAPILink", 27),
    ("LIbd", "BDHP", "DyOM", "LinkObjDynInfoToUDClassAPILink", 83),
    ("LIbd", "BDHP", "FPPI", "LinkObjUDClassDDOToUDClassAPILink", 67),
    ("LIbd", "BDHP", "H2CC", "LinkObjHeapToCCSymbolLink", 25),
    ("LIbd", "BDHP", "IUVI", "LinkObjIUseToVILink", 770),
    ("LIbd", "BDHP", "PUPV", "LinkObjPIUseToPolyLink", 30),
    ("LIbd", "BDHP", "SVVI", "LinkObjStaticVIRefToVILink", 3),
    ("LIbd", "BDHP", "TCPI", None, 82),
    ("LIbd", "BDHP", "TDCC", "LinkObjTypeDefToCCLink", 94),
    ("LIbd", "BDHP", "VRPI", "LinkObjHeapObjToUDClassAPILink", 4),
    ("LIbd", "BDHP", "XNXI", "LinkObjXNodeToXInterface", 19),
    ("LIfp", "FPHP", "DDPI", "LinkObjDDODefaultDataToUDClassAPILink", 110),
    ("LIfp", "FPHP", "FPPI", "LinkObjUDClassDDOToUDClassAPILink", 315),
    ("LIfp", "FPHP", "TDCC", "LinkObjTypeDefToCCLink", 86),
    ("LIvi", "LVIN", "BSVR", "LinkObjVIToStaticVILink", 1),
    ("LIvi", "LVIN", "V2CC", "LinkObjVIToCCSymbolLink", 15),
    ("LIvi", "LVIN", "VICC", "LinkObjVIToCCLink", 114),
    ("LIvi", "LVCC", "VILB", "LinkObjVIToLib", 9),
    ("LIvi", "LVIN", "VILB", "LinkObjVIToLib", 358),
    ("LIvi", "LVCC", "VIPI", "LinkObjVIToUDClassAPILink", 1),
    ("LIvi", "LVIN", "VIPI", "LinkObjVIToUDClassAPILink", 85),
    ("LIvi", "LVIN", "VIPV", "LinkObjVIToPolyLink", 11),
    ("LIvi", "LVIN", "VIVI", "LinkObjVIToStdVILink", 216),
    ("LIvi", "LVIN", "VIXN", "LinkObjVIToXNodeInterface", 1),
)


def one(header, ident, n=3, block_type=None):
    """`(row, expected row without the label)` of a one-entry file under `header`."""
    body = lc.entry(ident.encode(), n, lc.pth0(1, [b"a.vi"]))
    block_type = block_type or BLOCK_OF.get(header, "LIbd")
    raw = lc.block(header.encode(), [body])
    expected = {"block": block_type, "block_id": 0, "entry": 0, "offset": 10, "length": len(body),
                "ident": ident, "n": n, "paths_total": 1,
                "paths": [{"offset": 20, "format": "PTH0", "type": 1, "type_name": "relative",
                           "components": ["a.vi"]}]}
    return rsrc.build([(block_type, 0, raw)]), expected


class Labels(lc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def label(self, header, ident):
        raw, _ = one(header, ident)
        row, = self.rows(raw)
        return row["ident_label"]


class Shape(Labels):
    def test_t1_keys_and_order(self):
        raw, _ = one("LVIN", "VIPI")
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual(len(result), 17)
        link = result["link_entries"]
        self.assertEqual(list(link), LINK_KEYS)
        self.assertEqual(list(link["entries"]["rows"][0]), ROW_KEYS)
        self.assertEqual(list(link["blocks"][0]), SUMMARY_KEYS)
        self.assertEqual(lc.keys_at_any_depth(result) & FORBIDDEN, set())
        self.assertEqual(link["entries"]["rows"][0]["ident_label"], "LinkObjVIToUDClassAPILink")

    def test_t7_limits_and_notes(self):
        raw, _ = one("LVIN", "VIPI")
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(result["limits"], LIMITS)
        self.assertEqual(result["link_entries"]["notes"], NOTES)
        self.assertEqual(cli_tests.LIMITS, LIMITS)

    def test_t7_refusals_carry_the_new_limits(self):
        missing, code = linkinfo.read_link_entries(COMMAND, str(self.dir / "nope"), WRONG)
        self.assertEqual((code, missing["reason"], missing["limits"]),
                         (1, "path-not-regular-file", LIMITS))
        raw, _ = one("LVIN", "VIPI")
        path = self.write("x.vi", raw)
        wrong, code = linkinfo.read_link_entries(COMMAND, str(path), WRONG)
        self.assertEqual((code, wrong["reason"], wrong["limits"]), (2, "original-hash", LIMITS))
        self.assertNotIn("link_entries", {k for k, v in wrong.items() if v is not None})

    def test_t7_the_internal_result_carries_the_new_limits(self):
        raw, _ = one("LVIN", "VIPI")
        path = self.write("x.vi", raw)
        with mock.patch.object(linkinfo, "read_link_entries", side_effect=RuntimeError("boom")), \
                mock.patch("sys.stdout") as out:
            code = cli.main([COMMAND, str(path), "--expect-sha256", lc.sha(raw)])
        result = json.loads("".join(c.args[0] for c in out.write.call_args_list))
        self.assertEqual((code, result["reason"], result["limits"]), (1, "internal", LIMITS))

    def test_t8_label_source(self):
        raw, _ = one("LVIN", "VIPI")
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        source = result["link_entries"]["label_source"]
        self.assertEqual(list(source), list(LABEL_SOURCE))
        self.assertEqual(source, LABEL_SOURCE)
        self.assertEqual(source["note"], LABEL_SOURCE["note"])
        self.assertEqual(result["link_entries"]["unlabelled_entries"], 0)


class Module(unittest.TestCase):
    def test_t2_counts_and_values(self):
        u, c = linknames.UNCONDITIONAL, linknames.CONDITIONAL
        self.assertEqual((len(u), len(c)), (113, 10))
        self.assertEqual({i for i, _, _ in c}, set(CONDITIONAL_IDENTS))
        self.assertEqual(len(linknames.ALL_IDENTS), 122)
        self.assertEqual(set(linknames.ALL_IDENTS), set(u) | set(CONDITIONAL_IDENTS))
        self.assertFalse(set(u) & {i for i, _, _ in c})
        self.assertTrue(all(re.fullmatch(r"[A-Za-z0-9]{4}", i) for i in linknames.ALL_IDENTS))
        self.assertTrue(all(re.fullmatch(r"[A-Za-z0-9]+", n) for n in u.values()))
        self.assertTrue(all(re.fullmatch(r"[A-Za-z0-9]+", n) for _, _, n in c))
        self.assertNotIn(".2TD", linknames.ALL_IDENTS)
        spot = {"IUVI": "LinkObjIUseToVILink", "HOPI": "LinkObjHeapToUDClassAPILink",
                "UDPI": "LinkObjHeapToUDClassAPILink", "VIFl": "LinkObjVIToFileLink",
                "VIFN": "LinkObjVIToFileNoWarnLink", "C2VI": "LinkObjUDClassLibToMemberVILink",
                "C2vi": "LinkObjUDClassLibToVILink",
                "DDPI": "LinkObjDDODefaultDataToUDClassAPILink"}
        for ident, name in spot.items():
            self.assertEqual(linknames.label("ZZZZ", ident), name, ident)
        self.assertEqual(len(spot["DDPI"]), 37)

    def test_t2_constants_equal_the_label_source(self):
        values = {"source": linknames.SOURCE, "source_file": linknames.SOURCE_FILE,
                  "source_function": linknames.SOURCE_FUNCTION,
                  "source_lines": linknames.SOURCE_LINES,
                  "source_sha256": linknames.SOURCE_SHA256,
                  "source_commit": linknames.SOURCE_COMMIT}
        self.assertEqual(values, {k: LABEL_SOURCE[k] for k in values})
        self.assertEqual(linknames.PREFIX, "LinkObj")

    def test_t3_the_conditional_matrix(self):
        for ident, names in MATRIX.items():
            for header, name in zip(HEADERS, names):
                expected = None if name is None else "LinkObj" + name
                self.assertEqual(linknames.label(header, ident), expected, (header, ident))

    def test_t3_an_unconditional_ident_ignores_the_header(self):
        for header in HEADERS + ("ZZZZ",):
            self.assertEqual(linknames.label(header, "IUVI"), "LinkObjIUseToVILink", header)


class Conditional(Labels):
    CASES = (
        ("LVIN", "LVCC", "LinkObjVIToCCLink"),
        ("FPHP", "LVCC", "LinkObjTypeDefToCCLink"),
        ("LVIN", "LVIN", "LinkObjVIToStdVILink"),
        ("LVIN", "LVPR", "LinkObjVIToProgRetLink"),
        ("BDHP", "LVPR", None),
        ("VIDS", "VIDS", "LinkObjDSToDSLink"),
        ("LVIN", "VIDS", None),
    )

    def test_t4_the_rule_through_the_command(self):
        for header, ident, expected in self.CASES:
            raw, plain = one(header, ident)
            row, = self.rows(raw)
            self.assertEqual(row["ident_label"], expected, (header, ident))
            del row["ident_label"]
            self.assertEqual(row, plain, (header, ident))

    def test_t4_the_header_is_any_four_characters(self):
        raw, _ = one("LVCC", "VILB", block_type="LIvi")
        row, = self.rows(raw)
        self.assertEqual(row["ident_label"], "LinkObjVIToLib")
        raw, _ = one("VIDS", "LVSB", block_type="LIbd")
        row, = self.rows(raw)
        self.assertEqual(row["ident_label"], "LinkObjDSToCINLink")

    def test_t5_unmatched_and_case(self):
        entries = [lc.entry(i, 1, lc.pth0(1, [b"p%d.vi" % k]))
                   for k, i in enumerate((b"TCPI", b"ZZZZ", b"iuvi", b"VIFl", b"VIFN", b"IUVI"))]
        raw = rsrc.build([("LIbd", 0, lc.block(b"BDHP", entries))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        rows = result["link_entries"]["entries"]["rows"]
        self.assertEqual([r["ident_label"] for r in rows],
                         [None, None, None, "LinkObjVIToFileLink", "LinkObjVIToFileNoWarnLink",
                          "LinkObjIUseToVILink"])
        self.assertEqual([r["paths_total"] for r in rows], [1] * 6)
        self.assertEqual(rows[0]["paths"][0]["components"], ["p0.vi"])
        self.assertEqual(result["link_entries"]["unlabelled_entries"],
                         sum(r["ident_label"] is None for r in rows))
        self.assertEqual(result["link_entries"]["unlabelled_entries"], 3)

    def test_t5_the_count_covers_every_selected_block(self):
        raw = rsrc.build([
            ("LIvi", 0, lc.block(b"LVIN", [lc.entry(b"LVPR", 0), lc.entry(b"ZZZZ", 0)])),
            ("LIfp", 0, lc.block(b"FPHP", [lc.entry(b"LVPR", 0)])),
            ("LIbd", 0, lc.block(b"BDHP", [lc.entry(b"TCPI", 0), lc.entry(b"IUVI", 0)]))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        labels = [r["ident_label"] for r in result["link_entries"]["entries"]["rows"]]
        self.assertEqual(labels, ["LinkObjVIToProgRetLink", None, None, None,
                                  "LinkObjIUseToVILink"])
        self.assertEqual(result["link_entries"]["unlabelled_entries"], 3)

    def test_t6_paging(self):
        idents = (b"IUVI", b"TCPI", b"VIPI", b"ZZZZ", b"H2CC")
        raw = rsrc.build([("LIbd", 0, lc.block(b"BDHP", [lc.entry(i, 0) for i in idents]))])
        code, whole = self.read(raw, limit=1000)
        self.assertEqual(code, 0, whole["message"])
        expected = [r["ident_label"] for r in whole["link_entries"]["entries"]["rows"]]
        self.assertEqual(expected, ["LinkObjIUseToVILink", None, "LinkObjVIToUDClassAPILink", None,
                                    "LinkObjHeapToCCSymbolLink"])
        got, sources, offset = [], [], 0
        while offset is not None:
            code, page = self.read(raw, offset=offset, limit=2)
            self.assertEqual(code, 0, page["message"])
            link = page["link_entries"]
            got += [r["ident_label"] for r in link["entries"]["rows"]]
            self.assertEqual(link["unlabelled_entries"], 2)
            sources.append(json.dumps(link["label_source"]))
            offset = link["entries"]["next_offset"]
        self.assertEqual(got, expected)
        self.assertEqual(len(sources), 3)
        self.assertEqual(len(set(sources)), 1)


class Bounds(Labels):
    def test_t9_the_heaviest_row_in_situ(self):
        paths = [lc.pth0(1, [b"a" * 255] * 16) for _ in range(8)]
        raw = rsrc.build([("LIfp", 0, lc.block(b"FPHP", [lc.entry(b"DDPI", 255, *paths)]))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        row, = result["link_entries"]["entries"]["rows"]
        self.assertEqual((row["ident_label"], row["paths_total"], len(row["paths"]),
                          len(row["paths"][0]["components"])),
                         ("LinkObjDDODefaultDataToUDClassAPILink", 8, 8, 16))
        self.assertLessEqual(lc.in_situ_size(result, row), 4600 + 6 * 32640)  # 200,440 B

    def test_t9_the_lightest_row_with_most_paths_in_situ(self):
        paths = [lc.pth0(1, [b""] * 16) for _ in range(8)]
        raw = rsrc.build([("LIfp", 0, lc.block(b"FPHP", [lc.entry(b"DDPI", 255, *paths)]))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        row, = result["link_entries"]["entries"]["rows"]
        self.assertLessEqual(lc.in_situ_size(result, row), 4600)

    def test_t9_100000_entries_one_page_of_1000_with_labels(self):
        entries = [lc.entry(b"IUVI" if i % 2 else b"TCPI", i % 256) for i in range(100000)]
        raw = rsrc.build([("LIbd", 0, lc.block(b"BDHP", entries))])
        started = time.perf_counter()
        code, result = self.read(raw, limit=1000)
        seconds = time.perf_counter() - started
        print(f"\nT9 slice 15: 100,000 entries, one page of 1000, labelled: {seconds:.2f} s",
              flush=True)
        self.assertEqual(code, 0, result["message"])
        page = result["link_entries"]["entries"]
        self.assertEqual((page["total_entries"], page["returned"]), (100000, 1000))
        self.assertEqual([r["ident_label"] for r in page["rows"][:4]],
                         [None, "LinkObjIUseToVILink", None, "LinkObjIUseToVILink"])
        self.assertEqual(sum(r["ident_label"] is None for r in page["rows"]), 500)
        self.assertEqual(result["link_entries"]["unlabelled_entries"], 50000)


class NoPylabview(unittest.TestCase):
    WRAPPER = (
        "import contextlib, io, json, sys\n"
        "from lvagent import cli\n"
        "with contextlib.redirect_stdout(io.StringIO()) as out:\n"
        "    code = cli.main(sys.argv[1:])\n"
        "sys.stderr.write(json.dumps({'code': code, 'modules': sorted(sys.modules)}))\n"
        "sys.stdout.write(out.getvalue())\n")

    def run_wrapper(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONPATH"] = "src"
        return subprocess.run([sys.executable, "-B", "-c", self.WRAPPER, *args], cwd=rs.REPO,
                              env=env, capture_output=True, timeout=120)

    def test_t10_no_pylabview_module_after_a_run(self):
        with lc.tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.vi"
            path.write_bytes(cli_tests.RAW)
            proc = self.run_wrapper(COMMAND, str(path), "--expect-sha256", lc.sha(cli_tests.RAW))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        info = json.loads(proc.stderr.decode("utf-8"))
        self.assertEqual(info["code"], 0)
        self.assertIn("lvagent.linknames", info["modules"])
        self.assertEqual([m for m in info["modules"]
                          if m.startswith("pylabview") or m == "LVlinkinfo"], [])
        rows = json.loads(proc.stdout.decode("utf-8"))["link_entries"]["entries"]["rows"]
        self.assertEqual([r["ident_label"] for r in rows],
                         ["LinkObjVIToLib", "LinkObjIUseToVILink", "LinkObjHeapToCCSymbolLink"])

    def test_t10_no_import_line_names_pylabview(self):
        for name in ("linkinfo.py", "linknames.py"):
            text = (rs.REPO / "src" / "lvagent" / name).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r"^\s*(?:import|from)\b.*pylabview.*$", text, re.M | re.I),
                             [], name)

    def test_t10_the_cli_json_has_the_labels(self):
        with lc.tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.vi"
            path.write_bytes(cli_tests.RAW)
            proc = rs.run_cli(COMMAND, str(path), "--expect-sha256", lc.sha(cli_tests.RAW))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        result = json.loads(proc.stdout.decode("utf-8"))
        rows = result["link_entries"]["entries"]["rows"]
        self.assertEqual([(r["ident"], r["ident_label"]) for r in rows],
                         [("VILB", "LinkObjVIToLib"), ("IUVI", "LinkObjIUseToVILink"),
                          ("H2CC", "LinkObjHeapToCCSymbolLink")])
        self.assertEqual(result["link_entries"]["unlabelled_entries"], 0)


class CorpusLabels(unittest.TestCase):
    """T11 [env]: the 442 corpus files against M Coverage and the 24 pairs of `PAIRS`."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        cls.reads = [lc.read_all(path) for path in cls.files]

    def test_t11_rows_labels_and_pairs(self):
        self.assertEqual(len(self.files), 442)
        seen, unlabelled, files_with_null, idents = collections.Counter(), 0, 0, {}
        for result, rows in self.reads:
            link = result["link_entries"]
            header = {b["block"]: b["header_ident"] for b in link["blocks"]}
            unlabelled += link["unlabelled_entries"]
            files_with_null += link["unlabelled_entries"] > 0
            self.assertEqual(link["unlabelled_entries"],
                             sum(r["ident_label"] is None for r in rows))
            for r in rows:
                seen[(r["block"], header[r["block"]], r["ident"], r["ident_label"])] += 1
                idents.setdefault(r["block"], set()).add(r["ident"])
        self.assertEqual(seen, collections.Counter({(b, h, i, label): n
                                                    for b, h, i, label, n in PAIRS}))
        self.assertEqual(len(seen), 24)
        for block, rows, matched in (("LIvi", 811, 811), ("LIfp", 511, 511), ("LIbd", 1204, 1122)):
            self.assertEqual(sum(n for k, n in seen.items() if k[0] == block), rows, block)
            self.assertEqual(sum(n for k, n in seen.items() if k[0] == block and k[3]), matched,
                             block)
        self.assertEqual(sum(seen.values()), 2526)
        self.assertEqual(sum(n for k, n in seen.items() if k[3]), 2444)
        self.assertEqual((unlabelled, files_with_null), (82, 62))
        self.assertEqual([len(idents[b]) for b in ("LIvi", "LIfp", "LIbd")], [8, 3, 11])
        self.assertEqual(len(set().union(*idents.values())), 19)
        self.assertFalse({k[2] for k in seen} & set(CONDITIONAL_IDENTS))


class SecondMethod(unittest.TestCase):
    """T12 [env]: evaluate the pinned source's own conditions; regenerate the module."""

    @classmethod
    def setUpClass(cls):
        env = os.environ.get("LABVIEW_ENVIRONMENT")
        if not env:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset")
        cls.path = pathlib.Path(env) / "pylabview" / "pylabview" / "LVlinkinfo.py"
        if not cls.path.is_file():
            raise unittest.SkipTest("pylabview/LVlinkinfo.py is not in the prepared environment")

    def pinned_text(self):
        """The source text, read only after its sha256 equals the pin (before any parse or eval)."""
        raw = self.path.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        return raw.decode("utf-8")

    def test_t12_c_the_pin(self):
        self.pinned_text()

    def test_t12_a_the_conditions_of_the_source_agree_with_label(self):
        tree = ast.parse(self.pinned_text())
        func, = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "newLinkObject"]
        node, chain = [n for n in func.body if isinstance(n, ast.If)][0], []
        while True:
            chain.append(node)
            if not (len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)):
                break
            node = node.orelse[0]
        self.assertEqual(len(chain), 114)
        branches, idents = [], set()
        for node in chain:
            ctor = node.body[0].value.id
            branches.append((compile(ast.Expression(node.test), "<condition>", "eval"), ctor))
            for sub in ast.walk(node.test):
                if (isinstance(sub, ast.Compare) and isinstance(sub.left, ast.Name)
                        and sub.left.id == "ident"):
                    idents |= {e.value.decode("ascii") for e in sub.comparators[0].elts}
        self.assertEqual(len(idents), 123)
        self.assertIn(".2TD", idents)
        checked = unreachable = 0
        for ident in sorted(idents | {"ZZZZ"}):
            for header in HEADERS + ("ZZZZ",):
                scope = {"ident": ident.encode(), "list_ident": header.encode()}
                expected = next((c for code, c in branches if eval(code, {}, scope)), None)
                got = linknames.label(header, ident)
                if ident == ".2TD":
                    self.assertEqual((expected, got), ("LinkObjNonVINonHeapToTypedefLink", None))
                    unreachable += 1
                else:
                    self.assertEqual(got, expected, (header, ident))
                    checked += 1
        self.assertEqual((checked, unreachable), (123 * 6, 6))

    def test_t12_b_the_generator_text_equals_the_module(self):
        module = rs.REPO / "src" / "lvagent" / "linknames.py"
        self.assertEqual(gen.render(), module.read_text(encoding="utf-8"))


class SpecPins(unittest.TestCase):
    def test_t13_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(lc.sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(lc.sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)


if __name__ == "__main__":
    unittest.main()
