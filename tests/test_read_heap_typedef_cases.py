"""`read-heap-values --types` on the TypeDef (0xF1) constants of the 442 corpus files (slice 20: T1-T4).

Spec: docs/research/0311-reading-slice20-spec.md `## Tests`. Expected values come from the spec, from the
measurements file (M§Coverage, M§Layout, M§Second method) and from a test-side byte walk of the VCTP
descriptor (own u32/u8 reads in this file; the product's `_typedef` is not called), never from the output
of the command under test. [env] tests: the class skips as a whole without `LABVIEW_ENVIRONMENT`.
No LabVIEW was run.
"""
import collections
import pathlib
import struct
import unittest
import zlib

import rsrc_support as rsrc
import test_read_heap_constants_cases as cases
from lvagent import heapread, rsrcread

EXAMPLE = "actor-framework/Core/AFDebug/Register Actor Msg/Send Register Actor.vi"
# M§Coverage: inner codes of the 107 rows, and the forms of the 100 that are read (slice 23).
INNER_CODES = {0x16: 65, 0x03: 6, 0x06: 1, 0x50: 35}
FORMS = {"uint16": 66, "int32": 6, "cluster": 28}
# width, signedness and form name of the scalar inner codes of the TypeDef rows, by the test's own table
INNER_SCALARS = {0x16: (2, False, "uint16"), 0x06: (2, False, "uint16"), 0x03: (4, True, "int32")}


def vctp_data(raw):
    """The decompressed VCTP data of a file, by this file's own read of the block."""
    _, blocks = rsrcread.parse(raw)
    _block, payload = heapread.select_block(raw, blocks, "VCTP")
    return zlib.decompress(payload[4:])


def u2p2(data, pos):
    """`(value, field size)` of a u2p2 field, by the test's own rule: 2 bytes, or 4 with the high bit set."""
    first = struct.unpack_from(">H", data, pos)[0]
    if first & 0x8000:
        return struct.unpack_from(">I", data, pos)[0] & 0x7FFFFFFF, 4
    return first, 2


def walk(data, flat):
    """`(flag, names, inner code)` of descriptor `flat` of VCTP `data`: the layout of M§Layout, walked by hand."""
    pos = 4
    for _ in range(flat):
        size, _field = u2p2(data, pos)
        pos += size
    size, field = u2p2(data, pos)
    assert data[pos + field + 1] == 0xF1
    payload = data[pos + field + 2:pos + size]
    flag, count = struct.unpack_from(">II", payload, 0)
    names, at = [], 8
    for _ in range(count):
        names.append(payload[at + 1:at + 1 + payload[at]])
        at += 1 + payload[at]
    nested, nested_field = u2p2(payload, at)
    assert nested - 4 == len(payload) - at
    return flag, names, payload[at + nested_field + 1]


class TypedefCorpus(unittest.TestCase):
    """T1-T4 [env]: the 442 files of `actor-framework/` and `pylavi/`."""

    @classmethod
    def setUpClass(cls):
        cases.require_environment()
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        cls.rows = []  # (path, heap, row) of every 0xF1 constant
        for path in cls.files:
            for heap in cases.HEAPS:
                for row in cases.read_heap(path, heap)[1]:
                    if row["type"]["type_code"] == 0xF1:
                        cls.rows.append((path, heap, row))

    def test_t1_corpus_counts(self):
        self.assertEqual(len(self.rows), 107)
        self.assertEqual(len({path for path, _, _ in self.rows}), 72)
        self.assertEqual({heap for _, heap, _ in self.rows}, {"BDHb"})
        reasons = collections.Counter(row["type"]["reading_reason"] for _, _, row in self.rows)
        self.assertEqual(dict(reasons), {None: 100, "element-unread": 7})
        self.assertEqual(sum(1 for _, _, row in self.rows if row["type"]["reading"] is not None), 100)
        self.assertEqual(sum(1 for _, _, row in self.rows if row["type"]["reading"] is None), 7)
        for _, _, row in self.rows:
            self.assertIsNotNone(row["type"]["typedef"])
            self.assertEqual(list(row["type"])[9], "typedef")

    def test_t2_inner_codes(self):
        inner = collections.Counter(row["type"]["typedef"]["inner_code"] for _, _, row in self.rows)
        self.assertEqual(dict(inner), INNER_CODES)
        forms = collections.Counter(row["type"]["reading"]["form"] for _, _, row in self.rows
                                    if row["type"]["reading"] is not None)
        self.assertEqual(dict(forms), FORMS)
        unit = [row["type"]["reading"] for _, _, row in self.rows
                if row["type"]["typedef"]["inner_code"] == 0x16]
        self.assertEqual(sum(1 for r in unit if r["body_width"] == r["width"] == 2), 41)
        self.assertEqual(sum(1 for r in unit if (r["body_width"], r["width"]) == (3, 2)), 24)

    def test_t3_names(self):
        shapes = collections.Counter()
        longest_part = longest_sum = 0
        for _, _, row in self.rows:
            names = row["type"]["typedef"]["name"]
            texts = [item["text"] for item in names]
            self.assertNotIn(None, texts)
            self.assertEqual([item["length"] for item in names], [len(t) for t in texts])
            shape = tuple(t.rsplit(".", 1)[1] for t in texts)
            shapes[shape] += 1
            longest_part = max(longest_part, *(len(t) for t in texts))
            longest_sum = max(longest_sum, sum(len(t) for t in texts))
        self.assertEqual(dict(shapes), {("ctl",): 70, ("lvlib", "ctl"): 34, ("lvlib", "lvclass", "ctl"): 3})
        self.assertEqual(longest_part, 47)
        self.assertEqual(longest_sum, 70)  # the sum of the part lengths, the quantity the 1024 cap bounds
        # the example of M§Layout
        found = [(heap, row) for path, heap, row in self.rows if str(path).endswith(EXAMPLE)
                 and row["index"] == 571]
        self.assertEqual(len(found), 1)
        heap, row = found[0]
        self.assertEqual(heap, "BDHb")
        kind = row["type"]
        self.assertEqual(kind["flat_index"], 18)
        self.assertEqual(kind["typedef"], {
            "flag": 0,
            "name": [{"length": 21, "text": "Actor Framework.lvlib"},
                     {"length": 24, "text": "Message Enqueuer.lvclass"},
                     {"length": 20, "text": "Message Priority.ctl"}],
            "inner_code": 0x16, "inner_label": "UnitUInt16"})
        self.assertEqual(row["body"]["hex"], "0002")
        self.assertEqual({k: v for k, v in kind["reading"].items() if k != "item"}, {"form": "uint16", "width": 2, "body_width": 2, "value": 2})

    def test_t4_second_method(self):
        walked = {}
        for path in sorted({path for path, _, _ in self.rows}):
            walked[path] = vctp_data(pathlib.Path(path).read_bytes())
        checked = scalars = 0
        for path, _, row in self.rows:
            kind = row["type"]
            flag, names, inner = walk(walked[path], kind["flat_index"])
            typedef = kind["typedef"]
            self.assertEqual((typedef["flag"], typedef["inner_code"]), (flag, inner), str(path))
            self.assertEqual([item["text"].encode("ascii") for item in typedef["name"]], names, str(path))
            checked += 1
            reading = kind["reading"]
            if reading is None or reading["form"] == "cluster":
                self.assertEqual(inner, 0x50)
                continue
            body = bytes.fromhex(row["body"]["hex"])
            width, signed, form = INNER_SCALARS[inner]
            self.assertEqual(reading["form"], form, str(path))
            if len(body) == width + 1:
                self.assertFalse(any(body), str(path))  # the zero form
            else:
                self.assertEqual(len(body), width, str(path))
            self.assertEqual(reading["value"],
                             0 if len(body) > width else int.from_bytes(body, "big", signed=signed), str(path))
            scalars += 1
        self.assertEqual((checked, scalars), (107, 72))


if __name__ == "__main__":
    unittest.main()
