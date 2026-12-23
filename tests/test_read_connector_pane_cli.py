"""`read-connector-pane` on synthetic FPHb heaps (slice 25 [fix], never skipped).

Spec: docs/research/0324-reading-slice25-spec.md `## Tests`. Expected values are the spec's; the
classes 127 and 500 and part 16 are from M `## Slot rule`, the 256-byte cap from M `## Design
facts`. No LabVIEW was run.
"""
import json
import os
import re
import struct
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from test_read_heap_constants_cli import desc, dthp, vctp_block, vctp_data

REPO = hs.REPO
USAGE = ("PYTHONPATH=src python3 -B -m lvagent read-connector-pane FILE --expect-sha256 HEX "
         "[--offset N] [--limit N]")
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size",
               "root", "version_declaration", "case", "values", "native", "overall_reading",
               "gap", "limits", "connector_pane"]
PANE_KEYS = ["selected", "block", "save_versions", "compression", "framing", "rule", "summary",
             "con_id", "slot_count", "slots", "named_types"]
SLOTS_KEYS = ["total_rows", "offset", "limit", "returned", "next_offset", "text_limit", "rows"]
ROW_KEYS = ["slot", "dco", "ddo_class", "label", "label_hex", "label_truncated", "type",
            "flat_index", "direction", "obj_flags"]


def obj(cls, uid, *kids, tag=-6):
    return hs.node(tag, *kids, uid=uid, attrs=[(-2, cls)])


def elem(dco, slot=None):
    kids = [] if dco is None else [hs.leaf(0, b"", uid=dco)]
    return hs.node(-6, *kids, attrs=[(-2, 500)] + ([] if slot is None else [(-6, slot)]))


def pane(*elems, con_id=4815, count=12):
    ident = [] if con_id is None else [hs.leaf(36, struct.pack(">h", con_id))]
    cons = hs.node(42, *elems, attrs=[] if count is None else [(-5, count)])
    return obj(127, None, *ident, cons, tag=38)


def lab(part, text):
    return obj(10, None, hs.leaf(192, struct.pack(">b", part)),
               obj(1, None, hs.leaf(3, text), tag=270))


def fpdco(uid, typeid=None, flags=None, ddo=None, labels=()):
    kids = []
    if typeid is not None:
        kids.append(hs.leaf(283, struct.pack(">b", typeid)))
    if flags is not None:
        kids.append(hs.leaf(172, flags.to_bytes(3, "big")))
    if ddo is not None:
        kids.append(obj(ddo, None, hs.node(194, *labels), tag=52))
    return obj(18, uid, *kids)


def fp(*parts):
    return hs.forest(obj(76, None, *parts, tag=214))


def built(h):  # typeid 1 Boolean, typeid 2 int32
    raw = hs.with_heap(hs.fixture(hs.ADD).read_bytes(), h, "FPHb")
    data = vctp_data([desc(0x21), desc(0x03)], [0, 1])
    return hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(2, 1)})


def shape():
    return fp(pane(elem(21), elem(22), elem(23, 4), elem(99, 8), elem(None)),
              pane(elem(24), con_id=1, count=1),
              fpdco(21, 1, 66049, 79, (lab(82, b"cap"), lab(16, b"done?"), lab(16, b"later"))),
              fpdco(22, 2, 65664, 80, (lab(16, b"\xe9t\xe9"),)),
              fpdco(23),
              fpdco(21, 2, 65664, 80, (lab(16, b"dup"),)))


def worst():
    dcos = [fpdco(100 + i, 1, 66049, 79, (lab(16, b"\x01" * 257),)) for i in range(1000)]
    return fp(pane(*[elem(100 + i) for i in range(1000)]), *dcos)


F1_ROWS = [  # in row key order
    (0, 21, "SL__stdBool", "done?", None, False, "Boolean", 0, "indicator", 66049),
    (1, 22, "SL__stdNum", None, "e974e9", False, "NumInt32", 1, "control", 65664),
    (4, 23, None, None, None, None, None, None, None, None),
    (8, 99, None, None, None, None, None, None, None, None),
    (9, None, None, None, None, None, None, None, None, None)]


class Fix(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, raw, *extra):
        return hs.read_pane(self.write("synthetic.vi", raw), None, *extra)

    def test_f1_shape(self):
        code, result = self.read(built(shape()))
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(list(result), RESULT_KEYS)
        found = result["connector_pane"]
        self.assertEqual(list(found), PANE_KEYS)
        self.assertEqual(list(found["slots"]), SLOTS_KEYS)
        self.assertEqual(found["selected"], "FPHb")
        self.assertEqual(found["rule"], hs.PANE_RULE)
        self.assertEqual(result["limits"], hs.PANE_LIMITS)
        self.assertEqual((found["con_id"], found["slot_count"], found["summary"]["connected"]),
                         (4815, 12, 5))
        slots = found["slots"]
        self.assertEqual((slots["total_rows"], slots["returned"], slots["next_offset"],
                          slots["text_limit"]), (5, 5, None, 256))
        for row in slots["rows"]:
            self.assertEqual(list(row), ROW_KEYS)
        self.assertEqual([tuple(row.values()) for row in slots["rows"]], F1_ROWS)
        self.assertEqual([(slot, dco) for slot, dco, _num in hs.second_pane(shape())],
                         [(row["slot"], row["dco"]) for row in slots["rows"]])

    def test_f2_missing_pane(self):
        cases = {"a no pane": fp(fpdco(21)),
                 "b no id, no count": fp(pane(con_id=None, count=None)),
                 "c too deep": fp(obj(76, None, pane(elem(21)), tag=214))}
        for label, h in cases.items():
            with self.subTest(label):
                code, result = self.read(built(h))
                found = result["connector_pane"]
                self.assertEqual((code, found["con_id"], found["slot_count"],
                                  found["summary"]["connected"], found["slots"]["rows"]),
                                 (0, None, None, 0, []))

    def test_f3_paging(self):
        raw = built(fp(pane(*[elem(100 + i) for i in range(5)])))
        cases = [(("--offset", "1", "--limit", "2"), [1, 2], 3),
                 (("--offset", "4"), [4], None),
                 (("--offset", "9"), [], None)]
        for extra, expected, following in cases:
            with self.subTest(extra):
                code, result = self.read(raw, *extra)
                found = result["connector_pane"]
                slots = found["slots"]
                self.assertEqual(
                    (code, [row["slot"] for row in slots["rows"]], slots["returned"],
                     slots["next_offset"], slots["total_rows"], found["summary"]["connected"]),
                    (0, expected, len(expected), following, 5, 5))

    def test_f4_label_cap(self):
        cases = [(b"a" * 256, ("a" * 256, None, False)),
                 (b"a" * 257, ("a" * 256, None, True)),
                 (b"\xff" * 257, (None, "ff" * 256, True)),
                 (b"", ("", None, False))]
        for text, expected in cases:
            with self.subTest(length=len(text), head=text[:1]):
                code, result = self.read(
                    built(fp(pane(elem(21)), fpdco(21, labels=(lab(16, text),), ddo=79))))
                self.assertEqual(code, 0)
                (row,) = result["connector_pane"]["slots"]["rows"]
                self.assertEqual((row["label"], row["label_hex"], row["label_truncated"]),
                                 expected)
                self.assertEqual((row["type"], row["direction"], row["obj_flags"]),
                                 (None, None, None))

    def test_f5_worst_page(self):
        path = self.write("synthetic.vi", built(worst()))
        code, out = hs.pane_stdout(path, "--limit", "1000")
        slots = json.loads(out)["connector_pane"]["slots"]
        self.assertEqual((code, slots["returned"]), (0, 1000))
        self.assertTrue(all(row["label_truncated"] is True for row in slots["rows"]))
        self.assertLessEqual(len(out.encode()), 2_200_000)

    def test_f6_refusals(self):
        raw = built(shape())
        path = self.write("synthetic.vi", raw)
        link = self.work / "link.vi"
        os.symlink(path, link)
        short_list = hs.rebuild(raw, {("VCTP", 0): vctp_block(b"\x00\x00\x00\x01")})
        bad_prefix = hs.with_heap(raw, b"\x00\x00\x00\x09", "FPHb")
        sizespec = hs.with_heap(
            raw, hs.heap(struct.pack(">H", 5 << 13 | hs.LEAF << 10 | 36)), "FPHb")
        past = ("--offset", "100")
        cases = [
            ("no FPHb", hs.rebuild(raw, drop={("FPHb", 0)}), (), (2, "heap-block-missing")),
            ("no VCTP", hs.rebuild(raw, drop={("VCTP", 0)}), (), (2, "heap-block-missing")),
            ("prefix", bad_prefix, (), (2, "heap-length-prefix")),
            ("prefix, past", bad_prefix, past, (2, "heap-length-prefix")),
            ("sizespec", sizespec, (), (2, "heap-sizespec-5")),
            ("type list", short_list, (), (2, "type-list-malformed")),
            ("type list, past", short_list, past, (2, "type-list-malformed")),
        ]
        runs = [(label, self.write(f"case{n}.vi", data), None, extra, expected)
                for n, (label, data, extra, expected) in enumerate(cases)]
        runs += [("hash", path, hs.WRONG, (), (2, "original-hash")),
                 ("symlink", link, hs.WRONG, (), (1, "path-not-regular-file")),
                 ("family", self.write("x.bin", raw), None, (), (3, "unsupported-family"))]
        for label, target, sha, extra, expected in runs:
            with self.subTest(label):
                if label == "symlink":  # the helper hashes its inputs through the link
                    code, out, _ = rsrc.run_main_checked(hs.pane_argv(target, sha, *extra))
                    result = json.loads(out)
                else:
                    code, result = hs.read_pane(target, sha, *extra)
                self.assertEqual((code, result["reason"], result["connector_pane"]),
                                 (*expected, None))
                if label.startswith("prefix"):
                    self.assertTrue(result["message"].startswith("FPHb: "), result["message"])

    def test_f7_usage(self):
        path = hs.fixture(hs.ADD)
        sha = rsrc.sha256_bytes(path.read_bytes())
        base = [hs.PANE_COMMAND, str(path), "--expect-sha256", sha]
        for label, argv in {"no hash": base[:-2], "limit 0": base + ["--limit", "0"],
                            "limit 1001": base + ["--limit", "1001"],
                            "offset -1": base + ["--offset", "-1"],
                            "bad hash": base[:-1] + ["z" * 64],
                            "heap": base + ["--heap", "FPHb"]}.items():
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(argv)
                result = json.loads(out)
                self.assertEqual(
                    (code, result["reason"], result["status"], result["connector_pane"],
                     result["limits"]), (1, "usage", "error", None, hs.PANE_LIMITS))

    def test_f8_real_process(self):
        path = self.write("synthetic.vi", built(shape()))
        proc = rs.run_cli(*hs.pane_argv(path, None, "--limit", "2"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        text = proc.stdout.decode("utf-8")
        self.assertEqual(text, json.dumps(json.loads(text), indent=2) + "\n")
        self.assertEqual(proc.stderr, b"")

    def test_f9_docs(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings.count("## Reading slice 25: connector pane"), 1)
        self.assertEqual(headings.count("## Reading slice 24: diagram graph"), 1)
        section = text[text.index("## Reading slice 25: connector pane"):]
        self.assertIn(USAGE, section)
        self.assertIn(hs.PANE_LIMITS, section.splitlines())


if __name__ == "__main__":
    unittest.main()
