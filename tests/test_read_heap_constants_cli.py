"""`read-heap-values --types` on `OF__ConstValue` rows: type, reading, paging, limits, docs, pins, no
pylabview and the suite without the environment (slice 18: C1-C11).

Spec: docs/research/0304-reading-slice18-spec.md `## Tests`. Expected values come from the spec's
fixture row (M§Layout), from a test-side `struct` read of bytes the tests build and from test-side
VCTP/DTHP builders (copied from tests/test_read_type_list_cases.py), never from the output of the
command under test. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import ast
import hashlib
import json
import math
import os
import pathlib
import re
import struct
import subprocess
import sys
import unittest
import zlib

import heap_support as hs
import rsrc_support as rsrc

REPO = hs.REPO
NAME = "constant-2-separate.vi"
FIXTURE = hs.fixture(NAME)
FIXTURE_SHA256 = "e5844746b85654e4a4c77acb0f4b282fe75ace925e276bcb2db3edbb0227b2d7"
SPEC = REPO / "docs" / "research" / "0304-reading-slice18-spec.md"
MEASUREMENTS = REPO / "docs" / "research" / "0304-reading-slice18-measurements.md"
SPEC_SHA256 = "06a16782acec4d5d2e69b53071db14add02b2f88b203a3fd33463894d8c8adca"
MEASUREMENTS_SHA256 = "8c9befa804d6b8261f2b9a494f8f437626489e84c426737c209381fe6477ed62"
TYPE_KEYS = ["requested", "resolved", "unresolved_reason", "top_index", "flat_index", "type_code",
             "type_label", "size", "flags"]
READING_KEYS = ["form", "width", "body_width", "value"]
TYPES_KEYS = ["vctp_block", "dthp_block", "heap_slice", "flat_count", "top_count", "notes", "named_types"]
NOTES = [
    "typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry "
    "top_index of the top-level list; pylabview's rule, not LabVIEW's meaning",
    "type is null for rows that are neither decoded typeid rows nor OF__ConstValue rows",
    "flags are not decoded; a descriptor payload is read only for typedef, named_types, item and reading",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
    "type of an OF__ConstValue row is the first OF__typeDesc child of its parent",
    "reading is null unless the type code is a fixed-width scalar, a String, a Path, a Refnum of "
    "kind 8 or 30, or a TypeDef whose inner type is "
    "one of these (typedef-layout when the descriptor does not fit) and the body matches its layout; "
    "a Cluster, or a TypeDef whose inner type is a Cluster, is read when every element is one of these or a "
    "Cluster (element-unread when one is not, cluster-layout when the descriptor does not fit)",
]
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
TYPE_DESC, CONST_VALUE = 283, 589
DCO, DDO = 48, 52  # tag ids of OF__dco and OF__ddo (src/lvagent/heapnames.py)

# The forms of the spec's table: code -> (form, width, struct format; None for the Boolean).
FORMS = {
    0x01: ("int8", 1, ">b"), 0x02: ("int16", 2, ">h"), 0x03: ("int32", 4, ">i"),
    0x04: ("int64", 8, ">q"), 0x05: ("uint8", 1, ">B"), 0x06: ("uint16", 2, ">H"),
    0x07: ("uint32", 4, ">I"), 0x08: ("uint64", 8, ">Q"), 0x09: ("float32", 4, ">f"),
    0x0A: ("float64", 8, ">d"), 0x15: ("uint8", 1, ">B"), 0x16: ("uint16", 2, ">H"),
    0x17: ("uint32", 4, ">I"), 0x21: ("boolean", 1, None),
}
NOT_SCALAR = 0x70
CODES = list(FORMS) + [NOT_SCALAR]  # the flat descriptors of the built files; typeid = index + 1


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


# ---- hand-built VCTP and DTHP bytes (copied from tests/test_read_type_list_cases.py:88-115) ----

def u2p2(value, wide=False):
    """A u2p2 field: u16 when `value` < 0x8000 and not `wide`, else u32 with bit 31 set."""
    if value < 0x8000 and not wide:
        return struct.pack(">H", value)
    return struct.pack(">I", value | 0x80000000)


def desc(code, flags=0, payload=b"", wide=False):
    """A descriptor: size u2p2 (header included), flags u8, type code u8, payload."""
    header = 6 if wide else 4
    return u2p2(header + len(payload), wide) + bytes([flags, code]) + payload


def vctp_data(descs, top, wide_top=False):
    """Decompressed VCTP data: u32 flat count, descriptors, u2p2 top count, u2p2 entries."""
    return (struct.pack(">I", len(descs)) + b"".join(descs) + u2p2(len(top), wide_top)
            + b"".join(u2p2(t, wide_top) for t in top))


def vctp_block(data, declared=None):
    """A VCTP block payload: u32 declared size, then the zlib stream."""
    return struct.pack(">I", len(data) if declared is None else declared) + zlib.compress(data)


def dthp(count, shift=None):
    """DTHP block bytes: u2p2 count, and u2p2 shift when the count is above 0."""
    return u2p2(count) + (u2p2(shift) if count > 0 else b"")


def typeid_of(code):
    return CODES.index(code) + 1


def td(code):
    """The body of an `OF__typeDesc` leaf typing as `code` in the built files."""
    return bytes([typeid_of(code)])


def dco(*children):
    return hs.node(DCO, *children)


def const_leaf(body):
    return hs.leaf(CONST_VALUE, body)


def td_leaf(body):
    return hs.leaf(TYPE_DESC, body)


def pack(code, value):
    """The test-side bytes of `value` at the form of `code` (Boolean: one byte)."""
    fmt = FORMS[code][2]
    return bytes([int(value)]) if fmt is None else struct.pack(fmt, value)


def extremes(code):
    """`[(body, value)]` for the extremes of the form of `code`, packed by `struct`."""
    form, width, fmt = FORMS[code]
    if fmt is None:
        return [(b"\x01", True), (b"\x00", False)]
    if form.startswith("float"):
        return [(pack(code, 2.0), 2.0), (pack(code, -0.5), -0.5)]
    bits = 8 * width
    if form.startswith("uint"):
        return [(pack(code, 0), 0), (pack(code, 2 ** bits - 1), 2 ** bits - 1)]
    return [(pack(code, -2 ** (bits - 1)), -2 ** (bits - 1)), (pack(code, 2 ** (bits - 1) - 1), 2 ** (bits - 1) - 1)]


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

    def rows(self, path, *extra, heap="BDHb"):
        return self.read(path, heap, "--types", *extra)["heap_values"]["values"]["rows"]

    def built(self, parts, name="built.vi", count=len(CODES), shift=1, top=None):
        """The fixture with its BDHb replaced by a heap of `parts` and a VCTP/DTHP of `CODES`."""
        top = list(range(len(CODES))) if top is None else top
        data = vctp_data([desc(c) for c in CODES], top)
        raw = hs.with_heap(self.raw, hs.forest(*parts), "BDHb")
        raw = hs.rebuild(raw, {("VCTP", 0): vctp_block(data), ("DTHP", 0): dthp(count, shift)})
        return self.write(name, raw)

    def consts(self, parts, *extra, **kw):
        """The `OF__ConstValue` rows of a built heap of `parts`."""
        return self.rows(self.built(parts, **kw), "--tag", "OF__ConstValue", *extra)


class FixtureRow(Case):
    def test_c1_without_the_flag_nothing_changes(self):
        for heap in ("BDHb", "FPHb"):
            for tag in (None, "OF__bounds", "OF__termBounds", "OF__typeDesc", "OF__parmIndex",
                        "OF__primIndex", "OF__primResID", "OF__ddoUID", "OF__ConstValue", "OF__text"):
                extra = [] if tag is None else ["--tag", tag]
                plain = self.read(FIXTURE, heap, *extra)
                typed = self.read(FIXTURE, heap, "--types", *extra)
                self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
                self.assertTrue(typed["limits"].startswith(hs.VALUES_LIMITS + " "))
                self.assertTrue(typed["limits"].endswith(CONST_LIMITS))
                typed["limits"] = hs.VALUES_LIMITS
                self.assertIn("types", typed["heap_values"])
                del typed["heap_values"]["types"]
                for row in typed["heap_values"]["values"]["rows"]:
                    self.assertEqual(list(row), hs.VALUES_ROW_KEYS + ["type"])
                    del row["type"]
                self.assertEqual(typed, plain)
                for row in plain["heap_values"]["values"]["rows"]:
                    self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
        values = self.read(FIXTURE, "BDHb", "--tag", "OF__ConstValue")["heap_values"]["values"]["rows"]
        self.assertEqual([r["value"] for r in values], [{"be_signed": 2, "be_unsigned": 2}])

    def test_c2_the_fixture_constant(self):
        rows = self.rows(FIXTURE, "--tag", "OF__ConstValue")
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["index"], row["offset"], row["kind"], row["state"]),
                         (106, 544, "const", "decoded"))
        self.assertEqual(row["body"]["hex"], struct.pack(">i", 2).hex())
        last = row["enclosing"][-1]
        self.assertEqual((last["name"], last["class_name"], last["index"]),
                         ("OF__dco", "SL__bDConstDCO", 34))
        self.assertEqual(list(row["type"]), TYPE_KEYS + ["reading", "reading_reason"])
        self.assertEqual(list(row["type"].values())[:9], [3, True, None, 5, 4, 3, "NumInt32", 5, 0])
        self.assertEqual(row["type"]["reading"], {"form": "int32", "width": 4, "body_width": 4,
                                                  "value": struct.unpack(">i", b"\x00\x00\x00\x02")[0]})
        self.assertEqual(list(row["type"]["reading"]), READING_KEYS)
        self.assertIsNone(row["type"]["reading_reason"])
        self.assertEqual(row["value"], {"be_signed": 2, "be_unsigned": 2})
        self.assertEqual(self.rows(FIXTURE, "--tag", "OF__ConstValue", heap="FPHb"), [])
        full = [r for r in self.rows(FIXTURE) if r["name"] == "OF__ConstValue"]
        self.assertEqual(full[0]["type"], row["type"])


class BuiltForms(Case):
    def test_c3_every_form_at_its_width_and_one_more(self):
        parts, expected = [], []
        for code, (form, width, _fmt) in FORMS.items():
            for body, value in extremes(code):
                parts.append(dco(td_leaf(td(code)), const_leaf(body)))
                expected.append((code, form, width, width, value))
            zero = {"float32": 0.0, "float64": 0.0, "boolean": False}.get(form, 0)
            parts.append(dco(td_leaf(td(code)), const_leaf(bytes(width + 1))))
            expected.append((code, form, width, width + 1, zero))
        rows = self.consts(parts)
        self.assertEqual(len(rows), len(expected))
        for row, (code, form, width, body_width, value) in zip(rows, expected):
            self.assertEqual(row["type"]["type_code"], code)
            reading = row["type"]["reading"]
            self.assertEqual(list(reading), READING_KEYS, (code, row["body"]))
            self.assertEqual(reading, {"form": form, "width": width, "body_width": body_width,
                                       "value": value}, (code, row["body"]))
            self.assertIs(type(reading["value"]), type(value), (code, row["body"]))
            self.assertIsNone(row["type"]["reading_reason"])
        self.assertEqual(sorted({e[0] for e in expected}), sorted(FORMS))
        self.assertEqual({e[0] for e in expected} & {0x01, 0x04, 0x06, 0x08, 0x09},
                         {0x01, 0x04, 0x06, 0x08, 0x09})

    def test_c3_the_spec_examples(self):
        rows = self.consts([dco(td_leaf(td(0x0A)), const_leaf(bytes.fromhex("4000000000000000"))),
                            dco(td_leaf(td(0x09)), const_leaf(bytes.fromhex("40000000"))),
                            dco(td_leaf(td(0x21)), const_leaf(b"\x01")),
                            dco(td_leaf(td(0x21)), const_leaf(b"\x00\x00"))])
        self.assertEqual([r["type"]["reading"]["value"] for r in rows], [2.0, 2.0, True, False])
        self.assertEqual([r["type"]["reading"]["body_width"] for r in rows], [8, 4, 1, 2])

    def test_c4_each_reason_in_order(self):
        cases = [
            (0x70, b"\x01\x02\x03", "type-not-scalar"),
            (0x70, bytes(9), "type-not-scalar"),
            (0x70, bytes(12), "type-not-scalar"),
            (0x03, b"\x00\x00\x01", "width-mismatch"),
            (0x03, b"\x00\x00\x00\x00\x01", "width-mismatch"),
            (0x03, b"\x01\x00\x00\x00\x00", "width-mismatch"),
            (0x03, bytes(10), "width-mismatch"),
            (0x03, b"\x00\x00\x00\x00\x00\x00\x00\x01", "width-mismatch"),
            (0x21, b"\x02", "boolean-range"),
            (0x21, b"\xff", "boolean-range"),
            (0x21, b"\x02\x00", "width-mismatch"),
            (0x0A, bytes.fromhex("7FF8000000000000"), "float-nonfinite"),
            (0x0A, bytes.fromhex("7FF0000000000000"), "float-nonfinite"),
            (0x0A, bytes.fromhex("FFF0000000000000"), "float-nonfinite"),
            (0x09, bytes.fromhex("7FC00000"), "float-nonfinite"),
            (0x09, bytes.fromhex("7F800000"), "float-nonfinite"),
        ]
        rows = self.consts([dco(td_leaf(td(c)), const_leaf(b)) for c, b, _ in cases])
        self.assertEqual(len(rows), len(cases))
        for row, (code, body, reason) in zip(rows, cases):
            self.assertEqual(row["type"]["type_code"], code)
            self.assertEqual((row["type"]["reading"], row["type"]["reading_reason"]), (None, reason),
                             (code, body.hex()))
            self.assertEqual(list(row["type"]), TYPE_KEYS + ["reading", "reading_reason"])
        # The test-side float values are what the reasons claim: not finite.
        self.assertTrue(all(not math.isfinite(struct.unpack(f, bytes.fromhex(h))[0])
                            for f, h in ((">d", "7FF8000000000000"), (">d", "7FF0000000000000"),
                                         (">f", "7FC00000"))))

    def test_c4_unresolved_types_have_no_reading(self):
        rows = self.consts([dco(td_leaf(b"\x00"), const_leaf(b"\x00\x00\x00\x02")),
                            dco(td_leaf(bytes([len(CODES) + 1])),
                                const_leaf(b"\x00\x00\x00\x02"))])
        self.assertEqual(rows[0]["type"], {**unresolved_type(0, "typeid-out-of-range", None),
                                           "reading": None, "reading_reason": "type-unresolved"})
        self.assertEqual(rows[1]["type"], {**unresolved_type(len(CODES) + 1, "typeid-out-of-range", None),
                                           "reading": None, "reading_reason": "type-unresolved"})
        # top-index-out-of-range: shift 3 puts the last typeid past the top list.
        rows = self.consts([dco(td_leaf(bytes([len(CODES)])), const_leaf(b"\x00\x00\x00\x02"))], shift=3)
        self.assertEqual(rows[0]["type"],
                         {**unresolved_type(len(CODES), "top-index-out-of-range", 3 + len(CODES) - 1),
                          "reading": None, "reading_reason": "type-unresolved"})
        # The fixture's own join: typeids 0 and 5 against count 4.
        parts = [dco(td_leaf(b"\x00"), const_leaf(b"\x00\x00\x00\x02")),
                 dco(td_leaf(b"\x05"), const_leaf(b"\x00\x00\x00\x02"))]
        raw = hs.with_heap(self.raw, hs.forest(*parts), "BDHb")
        rows = self.rows(self.write("fixture-join.vi", raw), "--tag", "OF__ConstValue")
        self.assertEqual([r["type"]["requested"] for r in rows], [0, 5])
        for row, typeid in zip(rows, (0, 5)):
            self.assertFalse(row["type"]["resolved"])
            self.assertEqual((row["type"]["reading"], row["type"]["reading_reason"]),
                             (None, "type-unresolved"))
            self.assertEqual(row["type"]["unresolved_reason"], "typeid-out-of-range")
            self.assertEqual(row["type"], {**unresolved_type(typeid, "typeid-out-of-range", None),
                                           "reading": None, "reading_reason": "type-unresolved"})

    def test_c4_a_three_byte_int16_body_is_a_raw_row_with_a_reading(self):
        rows = self.consts([dco(td_leaf(td(0x02)), const_leaf(b"\x00\x00\x00"))])
        row = rows[0]
        self.assertEqual((row["state"], row["reason"], row["value"]), ("raw", "length", None))
        self.assertEqual(row["type"]["reading"], {"form": "int16", "width": 2, "body_width": 3, "value": 0})
        self.assertIsNone(row["type"]["reading_reason"])


class ParentRule(Case):
    BODY = b"\x00\x00\x00\x07"

    def test_c5_null_types(self):
        long_td = bytes(9)
        parts = [
            dco(const_leaf(self.BODY)),                                    # no typeDesc
            dco(const_leaf(self.BODY), td_leaf(td(0x03))),                 # typeDesc after
            dco(td_leaf(long_td), td_leaf(td(0x03)), const_leaf(self.BODY)),  # first one raw
            dco(hs.node(DDO, td_leaf(td(0x03))), const_leaf(self.BODY)),   # nested in a sibling
            dco(td_leaf(td(0x03)), hs.node(DDO, const_leaf(self.BODY))),   # constant one level down
        ]
        rows = self.consts(parts)
        self.assertEqual(len(rows), 5)
        for row in rows:
            self.assertIsNone(row["type"])
            self.assertEqual(row["kind"], "const")

    def test_c5_typed_parents(self):
        parts = [
            dco(td_leaf(td(0x03)), td_leaf(td(0x0A)), const_leaf(self.BODY)),  # two: the first
            hs.node(DDO, td_leaf(td(0x03)), const_leaf(self.BODY)),             # non-dco parent
            hs.node(DCO, hs.leaf(172, b"\x00\x00\x00\x00"), td_leaf(td(0x05)), const_leaf(b"\x07")),
        ]
        rows = self.consts(parts)
        self.assertEqual([r["type"]["type_code"] for r in rows], [0x03, 0x03, 0x05])
        self.assertEqual([r["type"]["reading"]["value"] for r in rows], [7, 7, 7])
        self.assertEqual([r["enclosing"][-1]["name"] for r in rows], ["OF__dco", "OF__ddo", "OF__dco"])
        self.assertEqual([r["type"]["requested"] for r in rows],
                         [typeid_of(0x03), typeid_of(0x03), typeid_of(0x05)])

    def test_c5_each_constant_has_its_own_parent(self):
        parts = [dco(td_leaf(td(0x03)), const_leaf(self.BODY), const_leaf(b"\x00\x00\x00\x09")),
                 dco(td_leaf(td(0x21)), const_leaf(b"\x01")),
                 dco(const_leaf(self.BODY))]
        rows = self.consts(parts)
        self.assertEqual([r["type"] and r["type"]["type_code"] for r in rows], [0x03, 0x03, 0x21, None])
        self.assertEqual([r["type"] and r["type"]["reading"]["value"] for r in rows], [7, 9, True, None])


class Paging(Case):
    def parts(self):
        out = []
        for code, body in ((0x03, b"\x00\x00\x00\x01"), (0x21, b"\x01"), (0x0A, pack(0x0A, 2.0)),
                           (0x70, b"\xaa\xbb"), (0x02, b"\x00\x00\x00"), (0x05, b"\x00\x00"),
                           (0x07, b"\xff\xff\xff\xff")):
            out.append(dco(td_leaf(td(code)), hs.leaf(172, b"\x00\x00\x00\x00"), const_leaf(body)))
        return out

    def test_c6_pages_equal_the_full_read(self):
        for path, expected in ((FIXTURE, 1), (self.built(self.parts()), 7)):
            full = self.read(path, "BDHb", "--types")["heap_values"]
            by_index = {r["index"]: r for r in full["values"]["rows"]}
            consts = [r for r in full["values"]["rows"] if r["name"] == "OF__ConstValue"]
            self.assertEqual(len(consts), expected)
            for size in (1, 3):
                got, offset = [], 0
                while offset is not None:
                    page = self.read(path, "BDHb", "--types", "--tag", "OF__ConstValue",
                                     "--offset", str(offset), "--limit", str(size))["heap_values"]
                    self.assertEqual(page["types"], full["types"])
                    got += page["values"]["rows"]
                    offset = page["values"]["next_offset"]
                self.assertEqual(len(got), expected)
                for mine, other in zip(got, consts):
                    self.assertEqual(mine["type"], other["type"])
                    self.assertEqual({k: v for k, v in mine.items() if k != "ref"},
                                     {k: v for k, v in other.items() if k != "ref"})
            total = len(full["values"]["rows"])
            for offset, limit in ((0, 2), (2, 3), (max(total - 2, 0), 5), (1, 1)):
                window = self.read(path, "BDHb", "--types", "--offset", str(offset), "--limit",
                                   str(limit))["heap_values"]
                self.assertEqual(window["types"], full["types"])
                for row in window["values"]["rows"]:
                    other = by_index[row["index"]]
                    self.assertEqual(row["type"], other["type"])
                    self.assertEqual({k: v for k, v in row.items() if k != "ref"},
                                     {k: v for k, v in other.items() if k != "ref"})

    def test_c6_the_typed_rows_of_the_built_file(self):
        rows = self.consts(self.parts())
        self.assertEqual([r["type"]["reading_reason"] for r in rows],
                         [None, None, None, "type-not-scalar", None, None, None])
        self.assertEqual([r["type"]["reading"] and r["type"]["reading"]["value"] for r in rows],
                         [1, True, 2.0, None, 0, 0, 4294967295])


class LimitsAndNotes(Case):
    def test_c7_notes_and_limits(self):
        result = self.read(FIXTURE, "BDHb", "--types")
        self.assertEqual(result["heap_values"]["types"]["notes"], NOTES)
        self.assertEqual(list(result["heap_values"]["types"]), TYPES_KEYS)
        self.assertTrue(result["limits"].startswith(hs.VALUES_LIMITS + " "))
        self.assertTrue(result["limits"].endswith(CONST_LIMITS))
        self.assertTrue(CONST_LIMITS.startswith("Exception to the sentences above"))
        code, wrong = hs.read_values(FIXTURE, "BDHb", hs.WRONG, "--types")
        self.assertEqual((code, wrong["reason"]), (2, "original-hash"))
        self.assertEqual(wrong["limits"], result["limits"])
        code, plain = hs.read_values(FIXTURE, "BDHb", hs.WRONG)
        self.assertEqual(plain["limits"], hs.VALUES_LIMITS)
        code, out, _ = rsrc.run_main_checked(hs.values_argv(FIXTURE, "BDHb", None, "--types", "--limit", "0"))
        usage = json.loads(out)
        self.assertEqual((code, usage["reason"], usage["limits"]), (1, "usage", hs.VALUES_LIMITS))
        self.assertEqual(self.read(FIXTURE, "BDHb")["limits"], hs.VALUES_LIMITS)


class Docs(unittest.TestCase):
    HEADING = "## Reading slice 18: types and readings of constants"

    def test_c8_the_last_section_of_cli_md(self):
        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(self.HEADING), 1)
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings[-13], self.HEADING)
        section = text[text.index(self.HEADING):]
        section = section[:section.index("\n## ", 1)]
        for word in ("--types", "OF__ConstValue", "reading", "reading_reason", "type-not-scalar",
                     "width-mismatch", "boolean-range", "float-nonfinite", "type-unresolved",
                     "No LabVIEW"):
            self.assertIn(word, section)
        self.assertIn("corpus-scale estimate", section)
        self.assertIn("not a guaranteed maximum", section)


class Pins(unittest.TestCase):
    def test_c9_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)
        self.assertEqual((SPEC.stat().st_size, MEASUREMENTS.stat().st_size), (21969, 10812))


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
assert len(rows) == 1 and rows[0]["type"]["reading"]["value"] == 2
assert not [m for m in sys.modules if m.split(".")[0] == "pylabview"], "pylabview imported"
print("ok")
"""


class NoPylabview(unittest.TestCase):
    def test_c10_the_command_imports_no_pylabview(self):
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(FIXTURE), FIXTURE_SHA256],
                              cwd=REPO, capture_output=True, timeout=120)
        self.assertEqual((proc.returncode, proc.stdout.strip()), (0, b"ok"), proc.stderr)


def _count(path, with_set_up_class=False, built_only=False):
    """Test methods of the file (or classes with `setUpClass`) by its syntax tree; `built_only`
    leaves out the methods of classes with `setUpClass`."""
    tree = ast.parse(pathlib.Path(path).read_text(encoding="utf-8"))
    classes = [(c, any(isinstance(f, ast.FunctionDef) and f.name == "setUpClass" for f in c.body))
               for c in tree.body if isinstance(c, ast.ClassDef)]
    if with_set_up_class:
        return sum(corpus for _c, corpus in classes)
    return sum(1 for c, corpus in classes if not (built_only and corpus)
               for f in c.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test_"))


class SuiteWithoutEnvironment(unittest.TestCase):
    def test_c11_the_suite_without_the_environment(self):
        if os.environ.get("LVAGENT_SUITE_CHILD"):
            return
        env = {k: v for k, v in os.environ.items()
               if k != "LABVIEW_ENVIRONMENT" and not k.startswith("PYTHON")}
        env["LVAGENT_SUITE_CHILD"] = "1"
        proc = subprocess.run([sys.executable, "-I", "-B", "-m", "unittest", "discover", "-s", "tests"],
                              cwd=REPO, env=env, capture_output=True, timeout=3000)
        lines = proc.stderr.decode("utf-8").strip().splitlines()
        self.assertEqual(proc.returncode, 0, "\n".join(lines[-15:]))
        s = _count(REPO / "tests" / "test_read_heap_constants_cases.py", with_set_up_class=True)
        f = _count(__file__)
        s += _count(REPO / "tests" / "test_read_heap_strings_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_heap_strings_cli.py")
        s += _count(REPO / "tests" / "test_read_heap_typedef_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_heap_typedef_cli.py")
        s += _count(REPO / "tests" / "test_read_heap_cluster_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_heap_cluster_cli.py")
        s += _count(REPO / "tests" / "test_read_heap_wires_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_heap_wires_cli.py")
        s += _count(REPO / "tests" / "test_read_heap_refnum_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_heap_refnum_cli.py")
        s += _count(REPO / "tests" / "test_read_diagram_graph_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_diagram_graph_cli.py")
        s += _count(REPO / "tests" / "test_read_connector_pane_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_connector_pane_cli.py")
        s += _count(REPO / "tests" / "test_read_type_names_cases.py", with_set_up_class=True)
        f += _count(REPO / "tests" / "test_read_type_names_cli.py")
        names = REPO / "tests" / "test_read_diagram_graph_names.py"  # corpus and built classes
        s += _count(names, with_set_up_class=True)
        f += _count(names, built_only=True)
        labels = REPO / "tests" / "test_read_diagram_graph_labels.py"
        s += _count(labels, with_set_up_class=True)
        f += _count(labels, built_only=True)
        modes = REPO / "tests" / "test_read_diagram_graph_modes.py"
        s += _count(modes, with_set_up_class=True)
        f += _count(modes, built_only=True)
        texts = REPO / "tests" / "test_read_diagram_graph_texts.py"
        s += _count(texts, with_set_up_class=True)
        f += _count(texts, built_only=True)
        named = REPO / "tests" / "test_read_link_entries_2013.py"
        s += _count(named, with_set_up_class=True)
        f += _count(named, built_only=True)
        self.assertEqual(lines[-1], f"OK (skipped={73 + s})")
        ran = int(re.search(r"^Ran (\d+) tests?", "\n".join(lines), re.M).group(1))
        self.assertEqual(ran, 865 + f)


if __name__ == "__main__":
    unittest.main()
