"""`read-heap-values --types` on the String and Path constants of the 442 corpus files (slice 19: G1-G10).

Spec: docs/research/0308-reading-slice19-spec.md `## Tests`. Expected values come from the spec, from
the measurements file (M§Coverage, M§Layout, M§Second method), from a test-side `struct` read of the
body bytes and from pylabview's `DataFillString` and `DataFillPath` in a `-I -B` subprocess (`PIL`
stubbed there only), never from the output of the command under test. [env] tests: each class skips
as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import collections
import hashlib
import json
import struct
import subprocess
import sys
import unittest

import heap_support as hs
import rsrc_support as rsrc
import test_read_heap_constants_cases as cases

STRING, PATH = 0x30, 0x32
# M§Coverage: String 376 rows (330 n > 0, 46 zero form), Path 90 rows; the scalar codes of slice 18.
SCALAR_CODES = {code: n for code, n in cases.READ_CODES.items() if code not in (STRING, PATH)}
NOT_SCALAR = {0x70: 128, 0xF1: 107, 0x40: 37, 0x50: 23, 0x53: 6}
TYPEDEF_READINGS = 72  # slice 20: the 0xF1 rows whose inner type is read (66 uint16, 6 int32)
CLUSTER_READINGS = 47  # slices 21 and 23: the Cluster rows that are read (19 direct, 28 typedef)
REFNUM_READINGS = 128  # slice 23: the direct Refnum rows (64 of kind 8, 64 of kind 30)

# pylabview's own parse of String and Path bodies (M§Second method): stdin is a JSON list of
# `[code, body hex]`; stdout a list of `[value hex]` (String) or `[ident, type, [component hex ...]]`.
SECOND_METHOD = r"""
import io, json, os, sys
from types import SimpleNamespace
from unittest import mock
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.environ["LABVIEW_ENVIRONMENT"], "pylabview"))
sys.modules["PIL"] = mock.MagicMock()
sys.modules["PIL.Image"] = sys.modules["PIL"].Image
from pylabview.LVdatafill import DataFillString, DataFillPath
po = SimpleNamespace(verbose=0, print_map=None, typedesc_list_limit=4095,
                     array_data_limit=2**28 - 1, store_as_data_above=4095)
out = []
for code, body in json.load(sys.stdin):
    stream = io.BytesIO(bytes.fromhex(body))
    if code == 0x30:
        fill = DataFillString(None, None, 0x30, None, po)
        fill.initWithRSRCParse(stream)
        out.append([fill.value.hex()])
    else:
        fill = DataFillPath(None, None, 0x32, None, po)
        fill.initWithRSRCParse(stream)
        out.append([fill.value.ident.decode("ascii"), fill.value.tpval,
                    [c.hex() for c in fill.value.content]])
json.dump(out, sys.stdout)
"""


def pylabview_values(items):
    """pylabview's parse of the `(code, body bytes)` items, in a `-I -B` child."""
    payload = json.dumps([[code, body.hex()] for code, body in items]).encode("ascii")
    proc = subprocess.run([sys.executable, "-I", "-B", "-c", SECOND_METHOD], input=payload,
                          capture_output=True, check=True, timeout=600)
    return json.loads(proc.stdout.decode("utf-8"))


class StringPathCorpus(unittest.TestCase):
    """G1-G6 [env]: the 442 files of `actor-framework/` and `pylavi/`."""

    @classmethod
    def setUpClass(cls):
        cases.require_environment()
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        cls.reads = {path: {heap: cases.read_heap(path, heap) for heap in cases.HEAPS}
                     for path in cls.files}

    def all_rows(self):
        for path in self.files:
            for heap in cases.HEAPS:
                for row in self.reads[path][heap][1]:
                    yield heap, row

    def of_code(self, code):
        return [row for _, row in self.all_rows() if row["type"]["type_code"] == code]

    def test_g1_the_corpus_counts(self):
        per_heap = collections.Counter()
        codes, reasons, states = collections.Counter(), collections.Counter(), collections.Counter()
        readings = 0
        for heap, row in self.all_rows():
            per_heap[heap] += 1
            kind = row["type"]
            codes[kind["type_code"]] += 1
            reasons[kind["reading_reason"]] += 1
            if kind["reading"] is not None:
                readings += 1
                states[row["state"]] += 1
        self.assertEqual((sum(per_heap.values()), per_heap["BDHb"], per_heap["FPHb"]), (1197, 1197, 0))
        self.assertEqual(readings, 1143)
        self.assertEqual(readings, sum(SCALAR_CODES.values()) + 376 + 90 + TYPEDEF_READINGS
                         + CLUSTER_READINGS + REFNUM_READINGS)
        self.assertEqual({code: codes[code] for code in cases.READ_CODES}, cases.READ_CODES)
        self.assertEqual({code: codes[code] for code in NOT_SCALAR}, NOT_SCALAR)
        strings = self.of_code(STRING)
        self.assertEqual(len(strings), 376)
        self.assertEqual(sum(1 for r in strings if r["type"]["reading"]["width"] > 0), 330)
        self.assertEqual(sum(1 for r in strings if r["type"]["reading"]["width"] == 0), 46)
        self.assertEqual((reasons["layout-mismatch"], reasons["body-too-long"]), (0, 0))
        self.assertEqual(reasons["type-not-scalar"], 43)
        self.assertEqual((states["decoded"], states["raw"]), (459, 684))

    def test_g2_string_text(self):
        strings = [r for r in self.of_code(STRING) if r["type"]["reading"]["width"] > 0]
        self.assertEqual(len(strings), 330)
        printable = newline = control = nulls = 0
        for row in strings:
            value = row["type"]["reading"]["value"]
            if value["text"] is None:
                nulls += 1
                continue
            bad = [c for c in value["text"] if ord(c) < 0x20 or ord(c) == 0x7F]
            control += len(bad)
            newline += "\n" in value["text"]
            printable += not bad
        self.assertEqual((printable, newline, control, nulls), (322, 8, 30, 0))
        lengths = [r["body"]["length"] for r in self.of_code(STRING)]
        self.assertEqual((min(lengths), max(lengths)), (5, 136))
        self.assertEqual(sum(1 for n in lengths if n > 128), 5)

    def test_g3_path_components(self):
        paths = self.of_code(PATH)
        self.assertEqual(len(paths), 90)
        types = collections.Counter(r["type"]["reading"]["value"]["path_type"] for r in paths)
        self.assertEqual(dict(types), {0: 24, 1: 66})
        components = [c for r in paths for c in r["type"]["reading"]["value"]["components"]]
        self.assertEqual(len(components), 189)
        empty = sum(1 for c in components if c["length"] == 0)
        printable = sum(1 for c in components if c["length"] > 0 and c["text"] is not None
                        and all(0x20 <= ord(ch) <= 0x7E for ch in c["text"]))
        self.assertEqual((printable, empty), (176, 13))
        lengths = [r["body"]["length"] for r in paths]
        self.assertEqual((min(lengths), max(lengths)), (12, 148))
        self.assertEqual(sum(1 for n in lengths if n > 128), 3)

    def test_g4_the_scalar_readings_are_unchanged(self):
        readings = at_width = zero_form = 0
        codes = collections.Counter()
        for _, row in self.all_rows():
            kind = row["type"]
            if kind["type_code"] not in SCALAR_CODES or kind["reading"] is None:
                continue
            readings += 1
            codes[kind["type_code"]] += 1
            reading = kind["reading"]
            if reading["body_width"] == reading["width"]:
                at_width += 1
            elif reading["body_width"] == reading["width"] + 1:
                zero_form += 1
        self.assertEqual((readings, at_width, zero_form), (430, 309, 121))
        self.assertEqual(dict(codes), SCALAR_CODES)

    def largest(self):
        found = [p for p in self.files if len(self.reads[p]["BDHb"][1]) == cases.MAX_PER_FILE]
        self.assertTrue(found)
        return found

    def test_g5_paging_on_the_largest_file(self):
        for path in self.largest():
            _, full = self.reads[path]["BDHb"]
            _, paged = cases.read_heap(path, "BDHb", limit=7)
            self.assertEqual(len(paged), cases.MAX_PER_FILE)
            self.assertEqual(paged, full, str(path))

    def test_g6_the_added_size_of_the_largest_page(self):
        def compact(rows):
            return json.dumps(rows, separators=(",", ":"))

        for path in self.largest():
            rows = self.reads[path]["BDHb"][1]
            nulled = [dict(row, type=None) for row in rows]
            grown = len(compact(rows)) - len(compact(nulled))
            print(f"\nG6 compact rows of {path.name}: {len(compact(nulled))} B with type null, "
                  f"{len(compact(rows))} B typed, +{grown} B ({grown / len(rows):.0f} B per row)",
                  flush=True)
            self.assertLessEqual(grown, cases.MAX_PER_FILE * 850, str(path))


class SecondMethod(unittest.TestCase):
    """G7-G10 [env]: all String and Path bodies against pylabview and `struct`."""

    @classmethod
    def setUpClass(cls):
        cases.require_environment()
        found = rsrc.cache_vi_files()
        cls.items = []  # (code, body bytes, row)
        for path in found["actor-framework"] + found["pylavi"]:
            _, rows = cases.read_heap(path, "BDHb")
            wanted = [r for r in rows if r["type"]["type_code"] in (STRING, PATH)]
            if not wanted:
                continue
            h = hs.heap_of(path.read_bytes(), "BDHb")
            for row in wanted:
                offset, length = row["body"]["offset"], row["body"]["length"]
                body = h[offset:offset + length]
                # the body bytes are those the row's hash or hex names, not the reading's own output
                if row["body"]["hex"] is None:
                    assert hashlib.sha256(body).hexdigest() == row["body"]["sha256"], str(path)
                else:
                    assert body.hex() == row["body"]["hex"], str(path)
                cls.items.append((row["type"]["type_code"], body, row))
        cls.second = pylabview_values([(code, body) for code, body, _ in cls.items])

    def test_g7_pylabview_agrees(self):
        self.assertEqual(len(self.items), 466)
        self.assertEqual(collections.Counter(code for code, _, _ in self.items), {STRING: 376, PATH: 90})
        zero_form = 0
        for (code, body, row), got in zip(self.items, self.second):
            value = row["type"]["reading"]["value"]
            if code == STRING:
                self.assertEqual(len(got), 1)
                self.assertEqual(bytes.fromhex(got[0]), value["text"].encode("ascii"))
                self.assertEqual(len(bytes.fromhex(got[0])), value["length"])
                zero_form += len(body) == 5 and not any(body)
            else:
                self.assertEqual((got[0], got[1]), (value["ident"], value["path_type"]))
                self.assertEqual([bytes.fromhex(c) for c in got[2]],
                                 [c["text"].encode("ascii") for c in value["components"]])
                self.assertEqual([len(bytes.fromhex(c)) for c in got[2]],
                                 [c["length"] for c in value["components"]])
        self.assertEqual(zero_form, 46)

    def test_g8_struct_over_the_body_hex(self):
        checked = 0
        for code, _, row in self.items:
            if row["body"]["hex"] is None:
                continue
            body = bytes.fromhex(row["body"]["hex"])
            reading = row["type"]["reading"]
            if code == STRING:
                n = 0 if body == bytes(5) else struct.unpack(">I", body[:4])[0]
                self.assertEqual(reading["width"], n)
                self.assertEqual(reading["value"], {"length": n, "text": body[4:4 + n].decode("ascii")})
            else:
                ident, total, path_type, count = struct.unpack(">4sIHH", body[:12])
                pos, parts = 12, []
                for _ in range(count):
                    length = body[pos]
                    parts.append({"length": length,
                                  "text": body[pos + 1:pos + 1 + length].decode("ascii")})
                    pos += 1 + length
                self.assertEqual((ident, total, pos), (b"PTH0", len(body) - 8, len(body)))
                self.assertEqual(reading["value"], {"ident": "PTH0", "path_type": path_type,
                                                    "components": parts})
                self.assertEqual(reading["width"], total)
            self.assertEqual(reading["body_width"], len(body))
            checked += 1
        self.assertEqual(checked, 466 - 8)
        self.assertEqual(sum(1 for _, _, row in self.items if row["body"]["hex"] is None), 8)

    def test_g9_pylabview_is_not_imported_here(self):
        self.assertEqual([m for m in sys.modules if m.split(".")[0] == "pylabview"], [])

    def test_g10_the_zero_form_rows(self):
        zero = [row for code, _, row in self.items
                if code == STRING and row["type"]["reading"]["body_width"] == 5
                and row["type"]["reading"]["width"] == 0]
        self.assertEqual(len(zero), 46)
        self.assertEqual({row["body"]["hex"] for row in zero}, {"0000000000"})


if __name__ == "__main__":
    unittest.main()
