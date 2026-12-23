"""`read-heap-values --types` on TypeDef (0xF1) constants, built files (slice 20: T6-T15 [fix]).

Spec: docs/research/0311-reading-slice20-spec.md `## Tests`. Expected values come from the spec, from
the measurements file (M§Layout) and from test-side `struct` packing of the built descriptors and
bodies, never from the output of the command under test. [fix] tests never skip. No LabVIEW was run.
"""
import json
import pathlib
import re
import struct
import subprocess
import sys
import unittest

import heap_support as hs
import test_read_heap_constants_cli as base
import test_read_heap_strings_cli as strings
from lvagent import heapvalues

REPO = hs.REPO
SPEC = REPO / "docs" / "research" / "0311-reading-slice20-spec.md"
MEASUREMENTS = REPO / "docs" / "research" / "0311-reading-slice20-measurements.md"
SPEC_SHA256 = "c88db8e0273abbe1cbd00be9e750fb21063b345139ec4f3fc4ade4305086cb68"
MEASUREMENTS_SHA256 = "8d2e0870e95cf5eca358d4a46eb8bc8085a12d4acd9ed5a0004c9e0ac124f153"
READING_KEYS = ["form", "width", "body_width", "value"]
TYPEDEF_KEYS = ["flag", "name", "inner_code", "inner_label"]
LAST_NOTE = ("reading is null unless the type code is a fixed-width scalar, a String, a Path, a "
             "Refnum of kind 8 or 30, or a TypeDef whose "
             "inner type is one of these (typedef-layout when the descriptor does not fit) and the body "
             "matches its layout; a Cluster, or a TypeDef whose inner type is a Cluster, is read when every "
             "element is one of these or a Cluster (element-unread when one is not, cluster-layout when the "
             "descriptor does not fit)")
NEW_SENTENCE = ("A TypeDef constant (type code 0xF1) is given the qualified name as stored in the descriptor, "
                "not LabVIEW's meaning of it; its reading is the byte rule of the inner type; the typedef "
                "flag is not decoded.")
LAYOUT = "typedef-layout"


def nested(inner, payload=bytes(4), size=None, flags=0x40):
    """The nested descriptor of M§Layout: u2p2 S, flags, code, payload; `S - 4` is the bytes left."""
    size = len(payload) + 8 if size is None else size
    return base.u2p2(size) + bytes([flags, inner]) + payload


def typedef(parts, inner=0x16, flag=0, tail=None, count=None):
    """A 0xF1 descriptor: u32 flag, u32 part count, parts of `[u8 length][bytes]`, the nested descriptor."""
    names = b"".join(bytes([len(p)]) + p for p in parts)
    tail = nested(inner) if tail is None else tail
    return base.desc(0xF1, payload=struct.pack(">II", flag, len(parts) if count is None else count)
                     + names + tail)


def item(raw):
    return {"length": len(raw), "text": raw.decode("ascii")}


def uint16(value, body_width=2):
    return {"form": "uint16", "width": 2, "body_width": body_width, "value": value}


class Typedefs(base.Case):
    """Built files: one flat descriptor and one ConstValue row per case."""

    def built_cases(self, cases, name="typedef.vi"):
        descs = [d for d, _ in cases]
        parts = [base.dco(base.td_leaf(bytes([i + 1])), base.const_leaf(body)) for i, (_, body) in enumerate(cases)]
        data = base.vctp_data(descs, list(range(len(descs))))
        raw = hs.with_heap(self.raw, hs.forest(*parts), "BDHb")
        raw = hs.rebuild(raw, {("VCTP", 0): base.vctp_block(data), ("DTHP", 0): base.dthp(len(descs), 1)})
        return self.write(name, raw)

    def types(self, cases):
        """The `type` objects of the ConstValue rows of one built file, one per `(descriptor, body)`."""
        rows = self.rows(self.built_cases(cases), "--tag", "OF__ConstValue")
        self.assertEqual(len(rows), len(cases))
        return [r["type"] for r in rows]

    def one(self, descriptor, body=b"\x00\x02"):
        return self.types([(descriptor, body)])[0]


class ScalarThroughTypedef(Typedefs):
    def test_t6_scalar_through_typedef(self):
        two = [b"A.lvlib", b"B.ctl"]
        got = self.types([(typedef(two), b"\x00\x02"), (typedef(two), bytes(3)), (typedef(two), b"\x02"),
                          (typedef(two, inner=0x03), struct.pack(">i", -7))])
        first = got[0]
        self.assertEqual(list(first), base.TYPE_KEYS + ["typedef", "reading", "reading_reason"])
        self.assertEqual(first["type_code"], 0xF1)
        self.assertEqual(list(first["typedef"]), TYPEDEF_KEYS)
        self.assertEqual(first["typedef"], {"flag": 0, "name": [item(b"A.lvlib"), item(b"B.ctl")],
                                            "inner_code": 22, "inner_label": "UnitUInt16"})
        self.assertEqual(len(first["typedef"]["name"]), 2)
        self.assertEqual((first["reading"], first["reading_reason"]), (dict(uint16(2), item=None), None))
        self.assertEqual(list(first["reading"]), READING_KEYS + ["item"])
        self.assertEqual((got[1]["reading"], got[1]["reading_reason"]), (dict(uint16(0, 3), item=None), None))
        self.assertEqual((got[2]["reading"], got[2]["reading_reason"]), (None, "width-mismatch"))
        self.assertEqual(got[2]["typedef"], first["typedef"])
        self.assertEqual((got[3]["reading"], got[3]["reading_reason"]),
                         ({"form": "int32", "width": 4, "body_width": 4, "value": -7}, None))
        self.assertEqual(got[3]["typedef"]["inner_label"], "NumInt32")

        self.check_flag_and_unknown_inner()

    def check_flag_and_unknown_inner(self):
        got = self.types([(typedef([b"X.ctl"], flag=0xDEADBEEF), b"\x00\x02"),
                          (typedef([b"X.ctl"], inner=0xEE), b"\x00\x02")])
        self.assertEqual(got[0]["typedef"]["flag"], 0xDEADBEEF)
        self.assertEqual((got[1]["typedef"]["inner_code"], got[1]["typedef"]["inner_label"]), (0xEE, None))
        self.assertEqual((got[1]["reading"], got[1]["reading_reason"]), (None, "type-not-scalar"))


class InnerStringAndPath(Typedefs):
    def test_t7_inner_string_path(self):
        parts = [b"S.ctl"]
        got = self.types([
            (typedef(parts, inner=0x30), strings.sbody(b"AB")),
            (typedef(parts, inner=0x32), strings.pbody([b"a", b"bc"])),
            (typedef(parts, inner=0x30), bytes(300)),
            (typedef(parts, inner=0x50), bytes(300)),
            (typedef(parts, inner=0x50), b"\x00"),
            (typedef(parts, inner=0xF1), b"\x00\x02"),
            (typedef(parts, inner=0x30), b"\x00"),
        ])
        self.assertEqual((got[0]["reading"], got[0]["reading_reason"]),
                         (strings.string_reading(2, 6, {"length": 2, "text": "AB"}), None))
        self.assertEqual((got[1]["reading"], got[1]["reading_reason"]),
                         (strings.path_reading(9, 17, 1,
                                               [{"length": 1, "text": "a"}, {"length": 2, "text": "bc"}]), None))
        self.assertEqual((got[2]["reading"], got[2]["reading_reason"]), (None, "body-too-long"))
        self.assertEqual((got[3]["reading"], got[3]["reading_reason"]), (None, "layout-mismatch"))
        self.assertEqual((got[4]["reading"], got[4]["reading_reason"]),
                         ({"form": "cluster", "width": 0, "body_width": 1,
                           "value": {"count": 0, "elements": []}}, None))
        self.assertEqual((got[5]["reading"], got[5]["reading_reason"]), (None, "type-not-scalar"))
        self.assertEqual((got[6]["reading"], got[6]["reading_reason"]), (None, "layout-mismatch"))
        for kind in got:
            self.assertEqual(list(kind["typedef"]), TYPEDEF_KEYS)


class Layout(Typedefs):
    def test_t8_typedef_layout(self):
        word = struct.pack(">II", 0, 1)
        variants = {
            "one byte": base.desc(0xF1, payload=b"\x00"),
            "eleven bytes": base.desc(0xF1, payload=bytes(11)),
            "17 parts": typedef([b"a"] * 17),
            "1025 name bytes": typedef([b"a" * 255] * 4 + [b"a" * 5]),
            "a part past the end": base.desc(0xF1, payload=word + bytes([200]) + b"abcdefghij"),
            "the second part is missing": base.desc(0xF1, payload=struct.pack(">II", 0, 2) + b"\x03abc"),
            "size one above": typedef([b"ab"], tail=nested(0x16, size=len(bytes(4)) + 9)),
            "size one below": typedef([b"ab"], tail=nested(0x16, size=len(bytes(4)) + 7)),
            "size at zero": typedef([b"ab"], tail=nested(0x16, size=0)),
            "nested size field past the end": base.desc(0xF1, payload=word + b"\x03abc" + b"\x00"),
            "nested header past the end": base.desc(0xF1, payload=word + b"\x03abc" + b"\x00\x04\x40"),
            "no nested descriptor": base.desc(0xF1, payload=word + b"\x03abc" + b"\x00" * 0 + b"\x00\x00\x00"),
        }
        got = self.types([(d, b"\x00\x02") for d in variants.values()])
        for label, kind in zip(variants, got):
            self.assertEqual((kind["type_code"], kind["typedef"], kind["reading"], kind["reading_reason"]),
                             (0xF1, None, None, LAYOUT), label)
            self.assertEqual(list(kind), base.TYPE_KEYS + ["typedef", "reading", "reading_reason"], label)

        self.check_cap_reads_normally()
        self.check_exit_zero()

    def check_cap_reads_normally(self):
        got = self.types([(typedef([b"a" * 64] * 16), b"\x00\x02"),
                          (typedef([b"a" * 255] * 4 + [b"a" * 4]), b"\x00\x02"),
                          (typedef([]), b"\x00\x02"),
                          (typedef([b""]), b"\x00\x02")])
        for kind in got:
            self.assertEqual((kind["reading"], kind["reading_reason"]), (dict(uint16(2), item=None), None))
        self.assertEqual(len(got[0]["typedef"]["name"]), 16)
        self.assertEqual(sum(i["length"] for i in got[0]["typedef"]["name"]), 1024)
        self.assertEqual(sum(i["length"] for i in got[1]["typedef"]["name"]), 1024)
        self.assertEqual(got[2]["typedef"]["name"], [])
        self.assertEqual(got[3]["typedef"]["name"], [{"length": 0, "text": ""}])

    def check_exit_zero(self):
        path = self.built_cases([(base.desc(0xF1, payload=b"\x00"), b"\x00\x02")])
        code, result = hs.read_values(path, "BDHb", None, "--types", "--tag", "OF__ConstValue")
        self.assertEqual(code, 0)
        self.assertIn("types", result["heap_values"])


class Cost(Typedefs):
    def test_t9_cost_at_the_cap(self):
        for label, byte in (("ascii", b"a"), ("control byte", b"\x01")):
            kind = self.one(typedef([byte * 64] * 16))
            name = kind["typedef"]["name"]
            self.assertEqual(len(name), 16, label)
            self.assertEqual([i["length"] for i in name], [64] * 16, label)
            self.assertEqual(kind["reading_reason"], None, label)
            printed = json.dumps(kind["typedef"], indent=2)
            compact = json.dumps(kind["typedef"], separators=(",", ":"))
            self.assertLess(len(printed), 8 * 1024, f"{label}: {len(printed)} B printed")
            self.assertLess(len(compact), 7 * 1024, f"{label}: {len(compact)} B compact")
        self.assertIn("\\u0001", printed)


class NonAscii(Typedefs):
    def test_t10_non_ascii_part(self):
        kind = self.one(typedef([b"A\xe9B", b"C.ctl"]))
        self.assertEqual(kind["typedef"]["name"], [{"length": 3, "text": None, "hex": "41e942"}, item(b"C.ctl")])
        self.assertEqual((kind["reading"], kind["reading_reason"]), (dict(uint16(2), item=None), None))


class OtherRows(Typedefs):
    def descs(self):
        return [base.desc(0x03), base.desc(0x21), base.desc(0x30), base.desc(0x50), typedef([b"T.ctl"])]

    def built_mixed(self):
        bodies = [struct.pack(">i", 5), b"\x01", strings.sbody(b"x"), b"\x00", b"\x00\x02"]
        return self.built_cases(list(zip(self.descs(), bodies)), name="mixed.vi")

    def test_t11_other_rows_unchanged(self):
        path = self.built_mixed()
        rows = self.rows(path)
        consts = [r for r in rows if r["kind"] == "const"]
        self.assertEqual(len(consts), 5)
        for row in consts[:4]:
            self.assertNotIn("typedef", row["type"])
            self.assertEqual(list(row["type"]), base.TYPE_KEYS + ["reading", "reading_reason"])
        self.assertEqual(list(consts[4]["type"]), base.TYPE_KEYS + ["typedef", "reading", "reading_reason"])
        typeids = [r for r in rows if r["kind"] == "typeid" and r["state"] == "decoded"]
        self.assertTrue(any(r["type"]["type_code"] == 0xF1 for r in typeids))
        for row in typeids:
            self.assertNotIn("typedef", row["type"])
        self.assertTrue(all(r["type"] is None for r in rows if r["kind"] not in ("const", "typeid")))
        self.check_without_types()

    def check_without_types(self):
        path = self.built_mixed()
        code, text = hs.values_stdout(path, "BDHb")
        self.assertEqual(code, 0)
        for word in ('"typedef"', '"types"'):
            self.assertNotIn(word, text)
        plain = json.loads(text)
        self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
        # the plain const rows against the bodies packed by this test, not against the typed output
        bodies = [struct.pack(">i", 5), b"\x01", strings.sbody(b"x"), b"\x00", b"\x00\x02"]
        plain_consts = [r for r in plain["heap_values"]["values"]["rows"] if r["kind"] == "const"]
        self.assertEqual([r["body"]["hex"] for r in plain_consts], [b.hex() for b in bodies])
        for row, body in zip(plain_consts, bodies):
            self.assertEqual(row["value"], None if row["state"] == "raw" else
                             {"be_signed": int.from_bytes(body, "big", signed=True),
                              "be_unsigned": int.from_bytes(body, "big")})
        for row in plain["heap_values"]["values"]["rows"]:
            self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
        # with --types only `type`, `types` and `limits` are added
        typed = self.read(path, "BDHb", "--types")
        del typed["heap_values"]["types"]
        typed["limits"] = plain["limits"]
        for row in typed["heap_values"]["values"]["rows"]:
            del row["type"]
        self.assertEqual(typed, plain)


class NotesAndLimits(Typedefs):
    def test_t12_notes_and_limits(self):
        result = self.read(self.built_cases([(typedef([b"T.ctl"]), b"\x00\x02")]), "BDHb", "--types")
        notes = result["heap_values"]["types"]["notes"]
        self.assertEqual(len(notes), 6)
        self.assertEqual(notes[-1], LAST_NOTE)
        self.assertEqual(notes[:5], base.NOTES[:5])
        self.assertEqual(notes, list(heapvalues.TYPES_NOTES))
        self.assertIn(" " + NEW_SENTENCE + " ", result["limits"])
        self.assertEqual(result["limits"],
                         hs.VALUES_LIMITS + " " + heapvalues.TYPES_LIMITS + " " + heapvalues.CONST_LIMITS)
        self.assertEqual(heapvalues.CONST_LIMITS, base.CONST_LIMITS)
        self.assertEqual((heapvalues.TYPEDEF_MAX_PARTS, heapvalues.TYPEDEF_MAX_NAME_BYTES), (16, 1024))


class Docs(unittest.TestCase):
    HEADING = "## Reading slice 20: typedef constants"

    def test_t13_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-11], self.HEADING)
        section = text[text.index(self.HEADING):]
        for word in ("--types", "typedef", "typedef-layout", "inner_code", "16 parts", "1024 bytes",
                     "type-not-scalar", "No LabVIEW"):
            self.assertIn(word, section)


class Pins(unittest.TestCase):
    def test_t14_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(base.sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(base.sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)
        self.assertEqual((SPEC.stat().st_size, MEASUREMENTS.stat().st_size), (17453, 9612))


CHILD = r"""
import sys, io, json, contextlib
sys.dont_write_bytecode = True
sys.path.insert(0, "src")
from lvagent import cli
out = io.StringIO()
with contextlib.redirect_stdout(out):
    code = cli.main(["read-heap-values", sys.argv[1], "--heap", "BDHb", "--expect-sha256", sys.argv[2],
                     "--types", "--tag", "OF__ConstValue"])
result = json.loads(out.getvalue())
assert code == 0, result["message"]
rows = result["heap_values"]["values"]["rows"]
assert len(rows) == 1 and rows[0]["type"]["typedef"]["inner_code"] == 22, rows
assert rows[0]["type"]["reading"]["value"] == 2, rows
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class NoPylabview(Typedefs):
    def test_t15_the_command_imports_no_pylabview(self):
        path = self.built_cases([(typedef([b"T.ctl"]), b"\x00\x02")])
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(path),
                               base.sha(pathlib.Path(path).read_bytes())],
                              cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


if __name__ == "__main__":
    unittest.main()
