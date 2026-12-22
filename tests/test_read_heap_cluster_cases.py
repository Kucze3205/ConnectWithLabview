"""`read-heap-values --types` on the Cluster (0x50) constants of the 442 corpus files (slice 21: K1-K4 [env]).

Spec: docs/research/0316-reading-slice21-spec.md `## Tests`. Expected values come from the spec, from the
measurements file (M§Coverage, M§Layout, M§Second method) and from a test-side walk of the VCTP bytes and the
body (own `struct` reads in this file; the product's `_cluster_row` is never called), never from the output of
the command under test. [env] tests: the class skips as a whole without `LABVIEW_ENVIRONMENT`. No pylabview.
No LabVIEW was run.
"""
import collections
import pathlib
import struct
import unittest
import zlib

import rsrc_support as rsrc
import test_read_heap_cluster_cli as texts
import test_read_heap_constants_cases as cases
import test_read_heap_typedef_cases as typedef_cases
from lvagent import heapread, rsrcread

DO_VI = "actor-framework/Core/ActorFramework/Stop Msg/Do.vi"
ATTRIBUTE_VI = "MessageMakerProvider/_Message Maker/_support/Add Abstract Message Attribute.vi"
# the scalar type codes of the spec and their widths (M§Layout), by this file's own table
SCALARS = {0x01: (1, ">b"), 0x02: (2, ">h"), 0x03: (4, ">i"), 0x04: (8, ">q"), 0x05: (1, ">B"),
           0x06: (2, ">H"), 0x07: (4, ">I"), 0x08: (8, ">Q"), 0x09: (4, ">f"), 0x0A: (8, ">d"),
           0x15: (1, ">B"), 0x16: (2, ">H"), 0x17: (4, ">I")}
FORMS = {0x01: "int8", 0x02: "int16", 0x03: "int32", 0x04: "int64", 0x05: "uint8", 0x06: "uint16",
         0x07: "uint32", 0x08: "uint64", 0x09: "float32", 0x0A: "float64", 0x15: "uint8", 0x16: "uint16",
         0x17: "uint32"}
REFNUM_KINDS = (b"\x00\x08", b"\x00\x1e")  # control refnum, class constant
u2p2 = typedef_cases.u2p2


class Vctp:
    """The descriptors of a VCTP data block, walked by hand."""

    def __init__(self, data):
        self.data, self.offsets, pos = data, [], 4
        for _ in range(struct.unpack_from(">I", data)[0]):
            size, _field = u2p2(data, pos)
            self.offsets.append(pos)
            pos += size

    def descriptor(self, flat):
        """`(code, flags, payload)` of descriptor `flat`."""
        pos = self.offsets[flat]
        size, field = u2p2(self.data, pos)
        return self.data[pos + field + 1], self.data[pos + field], self.data[pos + field + 2:pos + size]

    def cluster(self, flat):
        """`(effective code, flags, payload)`: a 0xF1 descriptor gives its nested descriptor's."""
        code, flags, payload = self.descriptor(flat)
        if code != 0xF1:
            return code, flags, payload
        at = 8
        for _ in range(struct.unpack_from(">I", payload, 4)[0]):
            at += 1 + payload[at]
        _size, field = u2p2(payload, at)
        return payload[at + field + 1], payload[at + field], payload[at + field + 2:]

    def refs(self, flat):
        """The element refs of the cluster descriptor `flat`; the label rule of M§Layout is asserted."""
        code, flags, payload = self.cluster(flat)
        assert code == 0x50, flat
        count, at = u2p2(payload, 0)
        out = []
        for _ in range(count):
            ref, field = u2p2(payload, at)
            out.append(ref)
            at += field
        if flags & 0x40:
            length = payload[at]
            at += 1 + length + ((1 + length) & 1)
        assert at == len(payload), flat
        return out

    def structure(self, flat):
        """`(levels, unread codes in order)` of the cluster `flat`: levels with the row cluster as 1."""
        levels, unread = 1, []
        for ref in self.refs(flat):
            code, _flags, payload = self.cluster(ref)
            if code == 0x70 and payload[:2] in REFNUM_KINDS:
                continue
            if code == 0x50:
                below, more = self.structure(ref)
                levels, unread = max(levels, below + 1), unread + more
            elif code not in SCALARS and code not in (0x21, 0x30, 0x32):
                unread.append(code)
        return levels, unread

    def walk(self, flat, body, pos, leaves):
        """The end position after reading the cluster `flat` from `body[pos:]`; leaf values go to `leaves`."""
        for ref in self.refs(flat):
            code, _flags, payload = self.cluster(ref)
            if code == 0x50:
                pos = self.walk(ref, body, pos, leaves)
            elif code == 0x70 and payload[:2] == REFNUM_KINDS[0]:
                leaves.append(("control-refnum", struct.unpack_from(">I", body, pos)[0]))
                pos += 4
            elif code == 0x70 and payload[:2] == REFNUM_KINDS[1]:
                size = body[pos + 4]
                block, names, at = body[pos + 5:pos + 5 + size], [], 0
                while at < size - 1:
                    names.append(block[at + 1:at + 1 + block[at]].decode("ascii"))
                    at += 1 + block[at]
                pos += 4 + (size + 4) // 4 * 4
                leaves.append(("class-refnum", (names, list(struct.unpack_from(">4H", body, pos)))))
                pos += 8
            elif code == 0x21:
                leaves.append(("boolean", bool(body[pos])))
                pos += 1
            elif code in SCALARS:
                width, fmt = SCALARS[code]
                leaves.append((FORMS[code], struct.unpack_from(fmt, body, pos)[0]))
                pos += width
            elif code == 0x30:
                length = struct.unpack_from(">I", body, pos)[0]
                raw = body[pos + 4:pos + 4 + length]
                leaves.append(("string", raw.decode("ascii") if max(raw, default=0) < 0x80 else raw.hex()))
                pos += 4 + length
            else:
                assert code == 0x32 and body[pos:pos + 4] == b"PTH0", (flat, code)
                total = struct.unpack_from(">I", body, pos + 4)[0]
                leaves.append(("path", total))
                pos += 8 + total
        return pos


def leaves_of(reading):
    """The `(form, value)` leaves of a command reading in order: string text (hex if not ASCII), path totals,
    a class refnum's `(names, version)`."""
    out = []
    for item in reading["value"]["elements"]:
        inner = item["reading"]
        if inner["form"] == "cluster":
            out += leaves_of(inner)
        elif inner["form"] == "string":
            value = inner["value"]
            out.append(("string", value["text"] if value["text"] is not None else value["hex"]))
        elif inner["form"] == "path":
            out.append(("path", inner["width"]))
        elif inner["form"] == "class-refnum":
            names = [item["text"] for item in inner["value"]["names"]]
            out.append(("class-refnum", (names, inner["value"]["version"])))
        else:
            out.append((inner["form"], inner["value"]))
    return out


class ClusterCorpus(unittest.TestCase):
    """K1-K4 [env]: the 442 files of `actor-framework/` and `pylavi/`."""

    @classmethod
    def setUpClass(cls):
        cases.require_environment()
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        cls.rows = []  # (path, heap, row, vctp, body) of every Cluster constant, direct or through a TypeDef
        for path in cls.files:
            for heap in cases.HEAPS:
                rows = [r for r in cases.read_heap(path, heap)[1]
                        if r["type"]["type_code"] == 0x50 or
                        (r["type"]["type_code"] == 0xF1 and r["type"]["typedef"] is not None
                         and r["type"]["typedef"]["inner_code"] == 0x50)]
                if not rows:
                    continue
                raw = pathlib.Path(path).read_bytes()
                _, blocks = rsrcread.parse(raw)
                _block, payload = heapread.select_block(raw, blocks, "VCTP")
                vctp = Vctp(zlib.decompress(payload[4:]))
                _block, payload = heapread.select_block(raw, blocks, heap)
                data = zlib.decompress(payload[4:])
                for row in rows:
                    where = row["body"]
                    cls.rows.append((path, heap, row, vctp, data[where["offset"]:where["offset"] + where["length"]]))

    def test_k1_counts(self):
        self.assertEqual(len(self.rows), 58)
        direct = [r for _, _, r, _, _ in self.rows if r["type"]["type_code"] == 0x50]
        self.assertEqual((len(direct), len(self.rows) - len(direct)), (23, 35))
        self.assertEqual(len({path for path, _, _, _, _ in self.rows}), 43)
        self.assertEqual({heap for _, heap, _, _, _ in self.rows}, {"BDHb"})
        reasons = collections.Counter(r["type"]["reading_reason"] for _, _, r, _, _ in self.rows)
        self.assertEqual(dict(reasons), {None: 47, "element-unread": 11})
        read = [r for _, _, r, _, _ in self.rows if r["type"]["reading"] is not None]
        self.assertEqual(len(read), 47)
        self.assertEqual(sum(1 for r in read if r["type"]["type_code"] == 0x50), 19)
        self.assertEqual(sum(1 for r in read if r["type"]["type_code"] == 0xF1), 28)
        self.assertEqual({r["type"]["reading"]["form"] for r in read}, {"cluster"})
        exact = [r for r in read if r["type"]["reading"]["body_width"] == r["type"]["reading"]["width"]]
        zero = [r for _, _, r, _, body in self.rows if r["type"]["reading"] is not None
                and r["type"]["reading"]["body_width"] == r["type"]["reading"]["width"] + 1
                and not any(body)]
        self.assertEqual((len(exact), len(zero)), (26, 21))
        for reason in ("layout-mismatch", "cluster-layout", "body-too-long"):
            self.assertNotIn(reason, reasons)
        # the new text, taken from the spec (the cli file's copy of the spec's strings)
        result = cases.read_heap(self.rows[0][0], "BDHb")[0]
        self.assertEqual(result["types"]["notes"][-1], texts.LAST_NOTE)
        full, code = cases.heapvalues.read_heap_values(
            cases.COMMAND, str(self.rows[0][0]), "BDHb", cases.TAG,
            rsrc.sha256_bytes(pathlib.Path(self.rows[0][0]).read_bytes()), 0, 1, types=True)
        self.assertEqual(code, 0)
        self.assertIn(texts.NEW_SENTENCE, full["limits"])

    def test_k2_second_method(self):
        unread = collections.Counter()
        checked = 0
        for path, _, row, vctp, body in self.rows:
            kind = row["type"]
            _levels, codes = vctp.structure(kind["flat_index"])
            if codes:
                self.assertEqual((kind["reading"], kind["reading_reason"]), (None, "element-unread"), str(path))
                unread[codes[0]] += 1
                continue
            leaves = []
            used = vctp.walk(kind["flat_index"], body, 0, leaves)
            reading = kind["reading"]
            self.assertIsNone(kind["reading_reason"], str(path))
            if used == len(body):
                self.assertEqual((reading["width"], reading["body_width"]), (used, used), str(path))
            else:
                self.assertEqual((used, any(body)), (len(body) - 1, False), str(path))
                self.assertEqual((reading["width"], reading["body_width"]), (used, used + 1), str(path))
            self.assertEqual(reading["value"]["count"], len(vctp.refs(kind["flat_index"])), str(path))
            self.assertEqual(len(reading["value"]["elements"]), reading["value"]["count"])
            self.assertEqual(leaves_of(reading), leaves, str(path))
            checked += 1
        self.assertEqual(checked, 47)
        self.assertEqual(dict(unread), {0x40: 10, 0x33: 1})

    def test_k3_examples(self):
        found = [(r, body) for path, _, r, _, body in self.rows if str(path).endswith(DO_VI) and r["ref"] == 0]
        self.assertEqual(len(found), 1)
        row, body = found[0]
        kind = row["type"]
        self.assertEqual((kind["flat_index"], kind["type_code"]), (3, 0x50))
        self.assertNotIn("typedef", kind)
        reading = kind["reading"]
        self.assertEqual((reading["width"], reading["body_width"], reading["value"]["count"]), (23, 23, 3))
        elements = reading["value"]["elements"]
        self.assertEqual([e["type_code"] for e in elements], [0x21, 0x03, 0x30])
        self.assertEqual([e["reading"]["form"] for e in elements], ["boolean", "int32", "string"])
        self.assertEqual((elements[0]["reading"]["value"], elements[1]["reading"]["value"]), (True, 0x648))
        self.assertEqual(elements[2]["reading"]["width"], 14)
        self.assertEqual(elements[2]["reading"]["value"]["text"], body[9:23].decode("ascii"))
        found = [r for path, _, r, _, _ in self.rows if str(path).endswith(ATTRIBUTE_VI) and r["ref"] == 6]
        self.assertEqual(len(found), 1)
        kind = found[0]["type"]
        self.assertEqual((kind["flat_index"], kind["type_code"]), (32, 0xF1))
        self.assertEqual(kind["typedef"]["inner_code"], 0x50)
        reading = kind["reading"]
        self.assertEqual((reading["width"], reading["body_width"], reading["value"]["count"]), (8, 8, 2))
        self.assertEqual([(e["type_code"], e["reading"]["value"]) for e in reading["value"]["elements"]],
                         [(0x03, 1), (0x03, 1)])

    def test_k4_shape_and_caps(self):
        levels = collections.Counter(vctp.structure(r["type"]["flat_index"])[0] for _, _, r, vctp, _ in self.rows)
        self.assertEqual(dict(levels), {1: 50, 2: 5, 3: 3})
        counts = collections.Counter(len(vctp.refs(r["type"]["flat_index"])) for _, _, r, vctp, _ in self.rows)
        self.assertEqual(max(counts), 30)
        self.assertEqual(counts[30], 5)
        empty = [(r, body) for _, _, r, _, body in self.rows if body == b"\x00" and r["type"]["reading"] is not None
                 and r["type"]["reading"]["value"]["count"] == 0]
        self.assertEqual(len(empty), 1)
        reading = empty[0][0]["type"]["reading"]
        self.assertEqual((reading["width"], reading["body_width"], reading["value"]["elements"]), (0, 1, []))
        long_rows = [r for _, _, r, _, body in self.rows if len(body) == 360]
        self.assertEqual(len(long_rows), 5)
        for row in long_rows:
            reading = row["type"]["reading"]
            self.assertIsNone(row["type"]["reading_reason"])
            self.assertEqual(reading["value"]["count"], 30)
            self.assertEqual({e["type_code"] for e in reading["value"]["elements"]}, {0x32})
        bigger = sorted(len(body) for _, _, _, _, body in self.rows if len(body) > 360)
        self.assertEqual(bigger, [3118, 3228, 3228])
        for _, _, row, _, body in self.rows:
            if len(body) > 360:
                self.assertEqual((row["type"]["reading"], row["type"]["reading_reason"]), (None, "element-unread"))
                self.assertIsNone(row["body"]["hex"])


if __name__ == "__main__":
    unittest.main()
