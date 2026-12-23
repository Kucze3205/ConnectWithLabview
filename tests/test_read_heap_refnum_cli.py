"""`read-heap-values --types` on Refnum (0x70) constants of kinds 8 and 30, built files (slice 23: F1-F9 [fix]).

Spec: docs/research/0320-reading-slice23-spec.md `## Tests`, texts as replaced by review #1446. Expected values
come from the spec, from the measurements file (M§Layout, M§Choice) and from test-side `struct` packing of the
built descriptors and bodies, never from the output of the command under test. [fix] tests never skip. No
LabVIEW was run.
"""
import re
import struct
import unittest

import test_read_heap_cluster_cli as clusters
import test_read_heap_constants_cli as base
import test_read_heap_typedef_cli as typedefs
from lvagent import heapvalues, typenames

REPO = base.hs.REPO
K8, K30 = b"\x00\x08", b"\x00\x1e"
P1 = bytes.fromhex("00000001" "03" "01" "43" "00" "0000000000000000")
# the spec's exact texts (`## Interface`, fixed texts)
NEW_SENTENCE = (" Except for the kind, its first 2 bytes, the class code that refnum_classes gives, and the class name "
                "that named_types gives, a Refnum descriptor payload (also one nested in a "
                "TypeDef or a Cluster) is not decoded; a Refnum constant of kind 8 is read as a 4-byte "
                "big-endian number and one of kind 30 as the parser's byte rule of name parts and a version; no "
                "LabVIEW meaning of the refnum, the class, the names or the version is claimed, and other kinds "
                "are not read.")
LAST_NOTE = ("reading is null unless the type code is a fixed-width scalar, a String, a Path, a Refnum of kind 8 "
             "or 30, or a TypeDef whose inner type is one of these (typedef-layout when the descriptor does not "
             "fit) and the body matches its layout; a Cluster, or a TypeDef whose inner type is a Cluster, is "
             "read when every element is one of these or a Cluster (element-unread when one is not, "
             "cluster-layout when the descriptor does not fit)")


def refnum(payload):
    return base.desc(0x70, payload=payload)


def typedef_refnum(payload):
    return typedefs.typedef([b"T.ctl"], tail=typedefs.nested(0x70, payload, flags=0))


def class_body(parts, n=1, version=bytes(8)):
    """A kind 30 body of M§Layout: u32 n, u8 L, the name block, zero pad to a multiple of 4, the version."""
    block = b"".join(bytes([len(p)]) + p for p in parts) + b"\x00"
    return struct.pack(">IB", n, len(block)) + block + bytes(-(1 + len(block)) % 4) + version


def raw_block(block):
    """A kind 30 body around a name block given byte by byte."""
    return struct.pack(">IB", 1, len(block)) + block + bytes(-(1 + len(block)) % 4) + bytes(8)


def control(value, body_width=4):
    return {"form": "control-refnum", "width": 4, "body_width": body_width, "value": value}


def classed(size, *names):
    items = [{"length": len(p), "text": p.decode("ascii")} for p in names]
    return {"form": "class-refnum", "width": size, "body_width": size,
            "value": {"names": items, "version": [0, 0, 0, 0]}}


def element(code, reading):
    return {"type_code": code, "type_label": typenames.label(code), "reading": reading, "reading_reason": None}


class Refnums(clusters.Clusters):
    def build(self, pool, name="refnum.vi"):
        # an empty body needs the explicit zero length (size_spec 6); `hs.leaf` would give no body at all
        parts = [base.dco(base.td_leaf(bytes([flat + 1])),
                          base.hs.leaf(base.CONST_VALUE, body, size_spec=None if body else 6))
                 for flat, body in pool.rows]
        data = base.vctp_data(pool.descs, list(range(len(pool.descs))))
        raw = base.hs.with_heap(self.raw, base.hs.forest(*parts), "BDHb")
        raw = base.hs.rebuild(raw, {("VCTP", 0): base.vctp_block(data), ("DTHP", 0): base.dthp(len(pool.descs), 1)})
        return self.write(name, raw)

    def read_each(self, cases):
        """The `(reading, reading_reason)` of `(descriptor, body)` cases."""
        pool = clusters.Pool()
        for desc, body in cases:
            pool.row(desc, body)
        return self.outcomes(pool)


class Kind8(Refnums):
    def test_f1_the_value_and_the_zero_form(self):
        got = self.read_each([(refnum(K8), struct.pack(">I", 7)), (refnum(K8), bytes(5)),
                              (refnum(K8), b"\xff" * 4)])
        self.assertEqual(got, [(control(7), None), (control(0, 5), None),
                               (control(0xFFFFFFFF), None)])

    def test_f2_width_mismatch(self):
        bodies = [bytes(3), bytes.fromhex("0000000001"), bytes(6), bytes(257)]
        got = self.read_each([(refnum(K8), body) for body in bodies])
        self.assertEqual(got, [(None, "width-mismatch")] * len(bodies))


class Kind30(Refnums):
    def test_f3_accepted_shapes(self):
        cases = [([b"C"], 16), ([b"CC"], 20), ([b"CCC"], 20), ([b"CCCC"], 20), ([b"AB", b"C"], 20)]
        bodies = [P1] + [class_body(parts) for parts, _ in cases] + [class_body([b"\xff"])]
        self.assertEqual([len(b) for b in bodies], [16] + [size for _, size in cases] + [16])
        got = self.read_each([(refnum(K30), body) for body in bodies])
        high = {"form": "class-refnum", "width": 16, "body_width": 16,
                "value": {"names": [{"length": 1, "text": None, "hex": "ff"}], "version": [0, 0, 0, 0]}}
        want = [classed(16, b"C")] + [classed(size, *parts) for parts, size in cases] + [high]
        self.assertEqual(got, [(reading, None) for reading in want])

    def test_f4_layout_mismatch(self):
        cases = {
            "empty body": b"", "4 bytes": bytes(4), "five zeros": bytes(5),
            "n 0": class_body([b"C"], n=0), "n 2": class_body([b"C"], n=2),
            "L 0": raw_block(b""), "L 1": raw_block(b"\x00"), "part length 0": raw_block(b"\x00\x00"),
            "part overrun": raw_block(b"\x02C\x00"), "last block byte": raw_block(b"\x01C\x01"),
            "nonzero pad": struct.pack(">IB", 1, 4) + b"\x02CC\x00" + b"\x00\x00\x01" + bytes(8),
            "nonzero version": class_body([b"C"], version=bytes(7) + b"\x01"),
            "one extra byte": P1 + b"\x00", "one byte short": P1[:-1],
        }
        got = self.read_each([(refnum(K30), body) for body in cases.values()])
        self.assertEqual(dict(zip(cases, got)), {name: (None, "layout-mismatch") for name in cases})

    def test_f5_body_too_long(self):
        longest, over = class_body([b"a" * 241]), class_body([b"a" * 245])
        self.assertEqual((len(longest), len(over)), (256, 260))
        got = self.read_each([(refnum(K30), over), (refnum(K30), bytes(257)), (refnum(K30), longest)])
        self.assertEqual(got, [(None, "body-too-long"), (None, "body-too-long"),
                               (classed(256, b"a" * 241), None)])


class OtherKinds(Refnums):
    def test_f6_type_not_scalar(self):
        payloads = [b"\x00\x01", b"", b"\x00"]
        cases = [(make(payload), bytes(4)) for payload in payloads for make in (refnum, typedef_refnum)]
        self.assertEqual(self.read_each(cases), [(None, "type-not-scalar")] * len(cases))


class TypeDefs(Refnums):
    def test_f7_a_typedef_of_a_refnum(self):
        pool = clusters.Pool()
        pool.row(typedef_refnum(K8), struct.pack(">I", 7))
        pool.row(typedef_refnum(K30), P1)
        kinds = self.kinds(pool)
        self.assertEqual([(k["reading"], k["reading_reason"]) for k in kinds],
                         [(control(7), None), (classed(16, b"C"), None)])
        self.assertEqual([(k["type_code"], k["typedef"]["inner_code"]) for k in kinds], [(0xF1, 0x70)] * 2)


class Elements(Refnums):
    def test_f8_cluster_elements(self):
        pool = clusters.Pool()
        i32, eight, thirty, wrapped = (pool.add(d) for d in (
            base.desc(0x03), refnum(K8), refnum(K30), typedef_refnum(K8)))
        inner = pool.add(clusters.cluster([thirty]))
        body = struct.pack(">i", -2) + P1 + struct.pack(">II", 7, 9) + class_body([b"AB", b"C"])
        row = pool.row(clusters.cluster([i32, thirty, eight, wrapped, inner]), body)
        other = pool.row(clusters.cluster([i32, pool.add(refnum(b"\x00\x01"))]), bytes(8))
        cut = pool.row(clusters.cluster([thirty]), P1[:-1])
        two = pool.row(clusters.cluster([thirty]), class_body([b"C"], n=2))
        got = self.outcomes(pool)
        nested = {"form": "cluster", "width": 20, "body_width": 20,
                  "value": {"count": 1, "elements": [element(0x70, classed(20, b"AB", b"C"))]}}
        elements = [clusters.int32(-2), element(0x70, classed(16, b"C")), element(0x70, control(7)),
                    element(0xF1, control(9)), element(0x50, nested)]
        self.assertEqual(got[row], (clusters.clustered(len(body), len(body), elements), None))
        self.assertEqual(got[other], (None, "element-unread"))
        self.assertEqual(got[cut], (None, "layout-mismatch"))
        self.assertEqual(got[two], (None, "layout-mismatch"))


class TextsAndDocs(Refnums):
    HEADING = "## Reading slice 23: refnum constants"

    def test_f9_texts_docs_and_no_types(self):
        self.assertEqual(heapvalues.TYPES_NOTES[-1], LAST_NOTE)
        self.assertTrue(heapvalues.CONST_LIMITS.endswith(NEW_SENTENCE))
        pool = clusters.Pool()
        pool.row(refnum(K30), P1)
        path = self.build(pool)
        result = self.read(path, "BDHb", "--types")
        self.assertEqual(result["heap_values"]["types"]["notes"][-1], LAST_NOTE)
        self.assertTrue(result["limits"].endswith(NEW_SENTENCE))
        plain = self.read(path, "BDHb")["heap_values"]["values"]["rows"]
        self.assertTrue(plain)
        self.assertEqual([r for r in plain if "type" in r], [])

        text = (REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        headings = re.findall(r"^## .*$", text, re.M)
        self.assertEqual(headings.count(self.HEADING), 1)
        section = text[text.index(self.HEADING):]
        for word in ("--types", "control-refnum", "class-refnum", "layout-mismatch", "type-not-scalar",
                     "No LabVIEW"):
            self.assertIn(word, section)


if __name__ == "__main__":
    unittest.main()
