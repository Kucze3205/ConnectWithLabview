"""`read-heap-values --types` on String and Path constants, built files (slice 19: S1-S13 [fix]).

Spec: docs/research/0308-reading-slice19-spec.md `## Tests`. Expected values come from the spec, from
the measurements file (M§Layout) and from test-side `struct` packing of the built bodies, never from
the output of the command under test. [fix] tests never skip. No LabVIEW was run.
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
from lvagent import heapvalues

REPO = hs.REPO
SPEC = REPO / "docs" / "research" / "0308-reading-slice19-spec.md"
MEASUREMENTS = REPO / "docs" / "research" / "0308-reading-slice19-measurements.md"
SPEC_SHA256 = "3044bd6df89b13ec2d4bb03454ba03d1ee1586c33d2348ebc378e36677ad58a4"
MEASUREMENTS_SHA256 = "09a09c0d8fd46ac07876254ed0cad543f0ce89721e2fb6d74584a9aac63ffe74"
READING_KEYS = ["form", "width", "body_width", "value"]
STRING, PATH = 0x30, 0x32
# the flat descriptors of the built files; typeid = index + 1
CODES = [0x03, 0x21, STRING, PATH, 0x70, 0xF1, 0x40, 0x50, 0x53]
CONST_LIMITS = (
    "Exception to the sentences above on the type of a constant and on the node a row types: the type "
    "of an OF__ConstValue row is its parent's first OF__typeDesc child, by the parser's rule. A reading "
    "is the parser's rule at the width of that type code, checked against the file. No LabVIEW meaning "
    "of the value, of the constant or of the type is claimed. A String or Path reading is the parser's "
    "byte rule (a 4-byte big-endian length and the bytes; PTH0, a total, a type and counted components) "
    "checked against the file. Text is ASCII only: the code page is not read, so bytes above 0x7F are "
    "given as hex. The meaning of a string or path, of path_type, and of any file, name or location is "
    "not claimed. A TypeDef constant (type code 0xF1) is given the qualified name as stored in the descriptor, not "
    "LabVIEW's meaning of it; its reading is the byte rule of the inner type; the typedef flag is not "
    "decoded."
    " Except for the count, element references and label length of a Cluster descriptor, which are read, a "
    "Cluster constant (type code 0x50, or a TypeDef of one) is read as the parser's byte rule of its elements "
    "in order, with no padding and with the count taken from the descriptor and the element references and the "
    "label length from the nested payload; the label, the element names and the meaning of the cluster are not "
    "claimed, and an element without a rule leaves the whole cluster unread."
    " Except for the kind, its first 2 bytes, and the class name that named_types gives, a Refnum descriptor payload (also one nested in a TypeDef or a "
    "Cluster) is not decoded; a Refnum constant of kind 8 is read as a 4-byte big-endian number and one of kind "
    "30 as the parser's byte rule of name parts and a version; no LabVIEW meaning of the refnum, the class, the "
    "names or the version is claimed, and other kinds are not read.")
LAST_NOTE = ("reading is null unless the type code is a fixed-width scalar, a String, a Path, a "
             "Refnum of kind 8 or 30, or a TypeDef whose "
             "inner type is one of these (typedef-layout when the descriptor does not fit) and the body "
             "matches its layout; a Cluster, or a TypeDef whose inner type is a Cluster, is read when every "
             "element is one of these or a Cluster (element-unread when one is not, cluster-layout when the "
             "descriptor does not fit)")


def sbody(raw):
    """The test-side String body: a u32 big-endian length and the bytes."""
    return struct.pack(">I", len(raw)) + raw


def pbody(components, path_type=1, ident=b"PTH0", total=None, count=None, tail=b""):
    """The test-side Path body: ident, u32 total, u16 type, u16 count, counted components, `tail`."""
    comps = b"".join(bytes([len(c)]) + c for c in components)
    total = 4 + len(comps) + len(tail) if total is None else total
    count = len(components) if count is None else count
    return ident + struct.pack(">IHH", total, path_type, count) + comps + tail


def string_item(raw):
    return {"length": len(raw), "text": raw.decode("ascii")}


def hex_item(raw):
    return {"length": len(raw), "text": None, "hex": raw.hex()}


def string_reading(n, body_width, value):
    return {"form": "string", "width": n, "body_width": body_width, "value": value}


def path_reading(total, body_width, path_type, components):
    return {"form": "path", "width": total, "body_width": body_width,
            "value": {"ident": "PTH0", "path_type": path_type, "components": components}}


class Strings(base.Case):
    """Built files typed by `CODES`."""

    def parts(self):
        """String, Path and scalar constants mixed (the fourth is an 8-byte String body)."""
        return [self.const(STRING, sbody(b"abc")), self.const(PATH, pbody([b"a"])),
                self.const(0x03, struct.pack(">i", -5)), self.const(STRING, sbody(b"wxyz")),
                self.const(0x21, b"\x01"), self.const(STRING, bytes(5))]

    def td(self, code):
        return bytes([CODES.index(code) + 1])

    def built(self, parts, name="built.vi", count=len(CODES), shift=1, top=None):
        top = list(range(len(CODES))) if top is None else top
        data = base.vctp_data([base.desc(c) for c in CODES], top)
        raw = hs.with_heap(self.raw, hs.forest(*parts), "BDHb")
        raw = hs.rebuild(raw, {("VCTP", 0): base.vctp_block(data), ("DTHP", 0): base.dthp(count, shift)})
        return self.write(name, raw)

    def const(self, code, body):
        return base.dco(base.td_leaf(self.td(code)), base.const_leaf(body))

    def types(self, cases):
        """The `type` objects of one built file with a ConstValue row per `(code, body)`."""
        rows = self.consts([self.const(c, b) for c, b in cases])
        self.assertEqual(len(rows), len(cases))
        for row, (code, _) in zip(rows, cases):
            self.assertEqual(row["type"]["type_code"], code)
        return [r["type"] for r in rows]

    def readings(self, code, bodies):
        return [(t["reading"], t["reading_reason"]) for t in self.types([(code, b) for b in bodies])]


class StringFits(Strings):
    def test_s1_string_fits(self):
        high = bytes([0x41, 0x80, 0x42])
        bodies = [bytes(4), bytes.fromhex("000000012f"), sbody(b"a" * 252), sbody(b"ab\ncd"), bytes(5),
                  sbody(high)]
        got = self.readings(STRING, bodies)
        self.assertEqual([r for _, r in got], [None] * len(bodies))
        self.assertEqual([list(r) for r, _ in got], [READING_KEYS] * len(bodies))
        self.assertEqual(got[0][0], string_reading(0, 4, {"length": 0, "text": ""}))
        self.assertEqual(got[1][0], string_reading(1, 5, {"length": 1, "text": "/"}))
        self.assertEqual(got[2][0], string_reading(252, 256, string_item(b"a" * 252)))
        self.assertEqual(got[3][0], string_reading(5, 9, string_item(b"ab\ncd")))
        self.assertEqual(got[3][0]["value"]["text"], "ab\ncd")
        self.assertEqual(got[4][0], string_reading(0, 5, {"length": 0, "text": ""}))
        self.assertEqual(got[5][0], string_reading(3, 7, hex_item(high)))
        self.assertEqual(list(got[5][0]["value"]), ["length", "text", "hex"])
        self.assertEqual(got[5][0]["value"]["hex"], "418042")

    def test_s2_string_layout_mismatch(self):
        # 3 bytes; n = 1 with 2 bytes; n = 9 with 5 bytes; n = 0 with 1 byte; 6 zero bytes
        bodies = [b"\x00\x00\x00", bytes.fromhex("000000016162"), struct.pack(">I", 9) + b"abcde",
                  bytes.fromhex("0000000001"), bytes(6)]
        for reading, reason in self.readings(STRING, bodies):
            self.assertEqual((reading, reason), (None, "layout-mismatch"))


class PathFits(Strings):
    def test_s3_path_fits(self):
        example = bytes.fromhex("50544830" "00000011" "0001" "0001" "0c" "4974656d5f496e69742e7669")
        self.assertEqual(example, pbody([b"Item_Init.vi"]))
        self.assertEqual(len(example), 25)
        odd = bytes([0x7F, 0xC3, 0xA9])
        bodies = [example, pbody([]), pbody([b"a"], path_type=0), pbody([b"a"], path_type=65535),
                  pbody([b"x", b"", b"yz"]), pbody([odd])]
        got = self.readings(PATH, bodies)
        self.assertEqual([r for _, r in got], [None] * len(bodies))
        self.assertEqual([list(r) for r, _ in got], [READING_KEYS] * len(bodies))
        self.assertEqual(got[0][0], path_reading(17, 25, 1, [string_item(b"Item_Init.vi")]))
        self.assertEqual(got[1][0], path_reading(4, 12, 1, []))
        self.assertEqual(len(bodies[1]), 12)
        self.assertEqual(got[2][0]["value"]["path_type"], 0)
        self.assertEqual(got[3][0]["value"]["path_type"], 65535)
        self.assertEqual(got[4][0], path_reading(10, 18, 1, [string_item(b"x"), string_item(b""),
                                                             string_item(b"yz")]))
        self.assertEqual(got[5][0], path_reading(8, 16, 1, [hex_item(odd)]))
        self.assertEqual(list(got[5][0]["value"]["components"][0]), ["length", "text", "hex"])

    def test_s4_path_layout_mismatch(self):
        one = pbody([b"ab"])  # total 7, 11 bytes of header and component
        bodies = [
            pbody([b"ab"], ident=b"PTH1"),
            pbody([b"ab"], total=8),
            pbody([b"ab"], total=6),
            one[:-1][:4] + struct.pack(">I", len(one) - 1 - 8) + one[:-1][8:],  # component past the end
            pbody([b"ab"], tail=b"\x00"),                                       # a spare byte
            one[:11],
            bytes(12),
        ]
        self.assertEqual(len(one), 15)
        self.assertEqual(len(bodies[5]), 11)
        for reading, reason in self.readings(PATH, bodies):
            self.assertEqual((reading, reason), (None, "layout-mismatch"))


class BodyBound(Strings):
    def test_s5_body_too_long(self):
        long_string = sbody(b"a" * 253)
        long_path = pbody([b"a" * 244])
        self.assertEqual((len(long_string), len(long_path)), (257, 257))
        rows = self.consts([self.const(STRING, long_string), self.const(PATH, long_path),
                            self.const(STRING, sbody(b"a" * 252)), self.const(0x03, bytes(257)),
                            self.const(0x70, bytes(257))])
        for row in rows[:2]:
            self.assertEqual((row["type"]["reading"], row["type"]["reading_reason"]),
                             (None, "body-too-long"))
            self.assertEqual((row["body"]["length"], row["body"]["hex"]), (257, None))
        self.assertEqual(rows[2]["type"]["reading"],
                         string_reading(252, 256, string_item(b"a" * 252)))
        self.assertEqual((rows[3]["type"]["reading"], rows[3]["type"]["reading_reason"]),
                         (None, "width-mismatch"))
        self.assertEqual((rows[4]["type"]["reading"], rows[4]["type"]["reading_reason"]),
                         (None, "type-not-scalar"))

    def test_s6_other_codes_stay_not_scalar(self):
        got = self.readings(0x70, [b"\x01\x02"]) + self.readings(0x40, [bytes(4)]) \
            + self.readings(0x50, [b"\x00"]) + self.readings(0x53, [b"\x00\x01"])
        self.assertEqual(got, [(None, "type-not-scalar")] * 2 + [(None, "cluster-layout"), (None, "type-not-scalar")])
        # slice 20: a 0xF1 descriptor with an empty payload does not fit the typedef layout
        self.assertEqual(self.readings(0xF1, [bytes(8)]), [(None, "typedef-layout")])
        rows = self.consts([base.dco(base.td_leaf(b"\x00"), base.const_leaf(sbody(b"a"))),
                            base.dco(base.td_leaf(bytes([len(CODES) + 1])), base.const_leaf(sbody(b"a")))])
        for row in rows:
            self.assertEqual((row["type"]["reading"], row["type"]["reading_reason"]),
                             (None, "type-unresolved"))


class Unchanged(Strings):
    def test_s7_without_types_the_rows_are_slice_12(self):
        path = self.built(self.parts())
        plain = self.read(path, "BDHb")
        typed = self.read(path, "BDHb", "--types")
        self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
        self.assertTrue(typed["limits"].startswith(hs.VALUES_LIMITS + " "))
        for row in plain["heap_values"]["values"]["rows"]:
            self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
        typed["limits"] = hs.VALUES_LIMITS
        del typed["heap_values"]["types"]
        for row in typed["heap_values"]["values"]["rows"]:
            self.assertEqual(list(row), hs.VALUES_ROW_KEYS + ["type"])
            del row["type"]
        self.assertEqual(typed, plain)
        # the 8-byte String rows stay decoded integers, with and without the flag
        eight = [r for r in plain["heap_values"]["values"]["rows"]
                 if r["name"] == "OF__ConstValue" and r["body"]["length"] == 8]
        self.assertEqual(len(eight), 1)
        raw = sbody(b"wxyz")
        self.assertEqual((eight[0]["state"], eight[0]["value"]),
                         ("decoded", {"be_signed": int.from_bytes(raw, "big", signed=True),
                                      "be_unsigned": int.from_bytes(raw, "big")}))

    def test_s8_pages_equal_the_full_read(self):
        path = self.built(self.parts())
        full = self.rows(path, "--tag", "OF__ConstValue")
        self.assertEqual(len(full), 6)
        self.assertEqual([r["type"]["reading"]["form"] for r in full],
                         ["string", "path", "int32", "string", "boolean", "string"])
        for size in (1, 2, 4):
            got, offset = [], 0
            while offset is not None:
                page = self.read(path, "BDHb", "--types", "--tag", "OF__ConstValue",
                                 "--offset", str(offset), "--limit", str(size))["heap_values"]
                got += page["values"]["rows"]
                offset = page["values"]["next_offset"]
            self.assertEqual(got, full)


class NotesAndLimits(Strings):
    def test_s9_notes_and_limits(self):
        result = self.read(self.built(self.parts()), "BDHb", "--types")
        self.assertEqual(result["heap_values"]["types"]["notes"][-1], LAST_NOTE)
        self.assertEqual(result["heap_values"]["types"]["notes"], base.NOTES)
        self.assertEqual(result["limits"],
                         hs.VALUES_LIMITS + " " + heapvalues.TYPES_LIMITS + " " + CONST_LIMITS)
        self.assertEqual(base.CONST_LIMITS, CONST_LIMITS)
        fixture = base.FIXTURE
        code, wrong = hs.read_values(fixture, "BDHb", hs.WRONG, "--types")
        self.assertEqual((code, wrong["reason"], wrong["limits"]), (2, "original-hash", result["limits"]))
        code, usage = hs.read_values(fixture, "BDHb", None, "--types", "--limit", "0")
        self.assertEqual((code, usage["reason"], usage["limits"]), (1, "usage", hs.VALUES_LIMITS))


class Cost(Strings):
    def test_s10_the_worst_rows(self):
        worst_string = sbody(b"\x01" * 252)
        worst_path = pbody([b""] * 244)
        self.assertEqual((len(worst_string), len(worst_path)), (256, 256))
        got = self.types([(STRING, worst_string), (PATH, worst_path)])
        for kind in got:
            self.assertIsNone(kind["reading_reason"])
            self.assertLessEqual(len(json.dumps(kind["reading"])), 7000)
        self.assertEqual(len(got[1]["reading"]["value"]["components"]), 244)
        self.assertEqual(got[0]["reading"]["value"]["text"], "\x01" * 252)
        # the kept body (slice 21): `collect` keeps up to CLUSTER_KEEP (4096) B in `_body`; `attach_types` passes
        # a non-cluster row's body to `_reading` only up to BODY_KEEP (256), so a 257 B String stays body-too-long
        for body, kept in ((worst_string, True), (sbody(b"\x01" * 253), True), (sbody(b"\x01" * 4093), False)):
            raw = hs.with_heap(self.raw, hs.forest(self.const(STRING, body)), "BDHb")
            _framing, _summary, block = heapvalues.collect(hs.heap_of(raw, "BDHb"), "OF__ConstValue",
                                                           0, 10, types=True)
            self.assertEqual(len(block["rows"]), 1)
            self.assertEqual(block["rows"][0]["_body"], body if kept else None)
        self.assertEqual(heapvalues.BODY_KEEP, 256)


class Docs(unittest.TestCase):
    HEADING = "## Reading slice 19: strings and paths of constants"

    def test_s11_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-12], self.HEADING)
        section = text[text.index(self.HEADING):]
        for word in ("--types", "String", "Path", "layout-mismatch", "body-too-long",
                     "type-not-scalar", "No LabVIEW", "corpus-scale estimate",
                     "not a guaranteed maximum"):
            self.assertIn(word, section)


class Pins(unittest.TestCase):
    def test_s12_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(base.sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(base.sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)
        self.assertEqual((SPEC.stat().st_size, MEASUREMENTS.stat().st_size), (16768, 10827))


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
assert len(rows) == 1 and rows[0]["type"]["reading"]["value"]["text"] == "abc", rows
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class NoPylabview(Strings):
    def test_s13_the_command_imports_no_pylabview(self):
        path = self.built([self.const(STRING, sbody(b"abc"))])
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(path),
                               base.sha(pathlib.Path(path).read_bytes())],
                              cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


if __name__ == "__main__":
    unittest.main()
