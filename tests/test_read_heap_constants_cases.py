"""`read-heap-values --types` on constants: `Actor Core.vi` and the 442 corpus files (slice 18: E1-E5).

Spec: docs/research/0304-reading-slice18-spec.md `## Tests`. Expected values come from the spec, from
the measurements file (M§Coverage, M§Layout, M§Second method) and from a test-side second method
(pylabview's own parse in a `-I -B` subprocess, `PIL` stubbed there only), never from the output of
the command under test. [env] tests: each class skips as a whole without `LABVIEW_ENVIRONMENT`.
"""
import collections
import hashlib
import json
import os
import pathlib
import struct
import subprocess
import sys
import time
import unittest

import read_support as rs
import rsrc_support as rsrc
from lvagent import heapvalues

COMMAND = "read-heap-values"
TAG = "OF__ConstValue"
ACTOR_CORE = "actor-framework/Core/ActorFramework/Actor/Actor Core.vi"
ACTOR_CORE_SHA256_PREFIX = "135d50e68f002aea"
HEAPS = ("BDHb", "FPHb")
TYPE_KEYS = ["requested", "resolved", "unresolved_reason", "top_index", "flat_index", "type_code",
             "type_label", "size", "flags"]
# M§Coverage: ConstValue rows per type code that has a reading (896 rows: 430 scalar, String 376, Path 90)
# and those that do not (301).
READ_CODES = {0x02: 4, 0x03: 88, 0x05: 1, 0x07: 14, 0x0A: 20, 0x15: 28, 0x16: 13, 0x17: 23, 0x21: 239,
              0x30: 376, 0x32: 90}
NOT_SCALAR = {0x70: 128, 0xF1: 107, 0x40: 37, 0x50: 23, 0x53: 6}
STRING_PATH = (0x30, 0x32)  # slice 19: read by the byte rule of a String or a Path, not by a width
# M§Second method: the codes pylabview's `parseRSRCContentDirect` reads (Boolean it does not).
PYLABVIEW_CODES = {0x02: 4, 0x03: 88, 0x05: 1, 0x07: 14, 0x0A: 20, 0x15: 28, 0x16: 13, 0x17: 23}
MAX_PER_FILE = 51

# The second method: pylabview's own parse of one file, run in a subprocess so that neither
# pylabview nor the PIL stub enters this process. Per ConstValue child: heap, the type code of the
# parent's first typeDesc child (`findChild`), the content length and sha256, and the value of
# `HeapNodeTDDataFill.parseRSRCContentDirect(BytesIO(content), fullType)` (null when it reads none).
SECOND_METHOD = r"""
import hashlib, io, json, os, sys
from types import SimpleNamespace
from unittest import mock
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.environ["LABVIEW_ENVIRONMENT"], "pylabview"))
sys.modules["PIL"] = mock.MagicMock()
sys.modules["PIL.Image"] = sys.modules["PIL"].Image
from pylabview.LVrsrcontainer import VI
from pylabview.LVheap import HeapNodeTDDataFill
po = SimpleNamespace(verbose=0, print_map=None, typedesc_list_limit=4095,
                     array_data_limit=2**28 - 1, store_as_data_above=4095)
with open(sys.argv[1], "rb") as fh:
    vi = VI(po, rsrc_fh=fh, text_encoding="mac_roman")
dthp = vi.blocks[b"DTHP"]
out = []
for heap in ("BDHb", "FPHb"):
    section = vi.blocks[heap.encode()].getParsedSection(None)
    for obj in section.objects:
        tds = [c for c in obj.childs if c.tagEn.name == "OF__typeDesc"]
        for child in obj.childs:
            if child.tagEn.name != "OF__ConstValue":
                continue
            full = dthp.getHeapTD(tds[0].value).fullType()
            try:
                value = HeapNodeTDDataFill.parseRSRCContentDirect(io.BytesIO(child.content), full)
            except Exception:
                value = None
            out.append([heap, int(full), len(child.content),
                        hashlib.sha256(child.content).hexdigest(), value])
json.dump(out, sys.stdout)
"""


def pylabview_rows(path):
    """pylabview's `[heap, type code, length, sha256, value]` rows of the ConstValue children."""
    proc = subprocess.run([sys.executable, "-I", "-B", "-c", SECOND_METHOD, str(path)],
                          capture_output=True, check=True, timeout=300)
    return json.loads(proc.stdout.decode("utf-8"))


def read_heap(path, heap, tag=TAG, types=True, limit=1000):
    """`(first page's heap_values, every row)` of one heap through pages of `limit`, in process."""
    raw = pathlib.Path(path).read_bytes()
    digest = rsrc.sha256_bytes(raw)
    offset, rows, first = 0, [], None
    while offset is not None:
        result, code = heapvalues.read_heap_values(COMMAND, str(path), heap, tag, digest, offset,
                                                   limit, types=types)
        assert code == 0, (str(path), heap, result["message"])
        first = first or result["heap_values"]
        page = result["heap_values"]["values"]
        rows += page["rows"]
        offset = page["next_offset"]
    return first, rows


def body_key(row):
    """`(length, sha256)` of a row's body, from its hex or the sha256 a long body carries."""
    body = row["body"]
    if body["hex"] is None:
        return body["length"], body["sha256"]
    return body["length"], hashlib.sha256(bytes.fromhex(body["hex"])).hexdigest()


def require_environment():
    if rs.cache_root() is None:
        raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")


class ActorCore(unittest.TestCase):
    """E3 [env]."""

    @classmethod
    def setUpClass(cls):
        require_environment()
        cls.path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / ACTOR_CORE
        if not cls.path.is_file():
            raise unittest.SkipTest(f"{ACTOR_CORE} is not in the prepared cache")

    def test_e3_actor_core(self):
        self.assertTrue(rsrc.sha256_bytes(self.path.read_bytes()).startswith(ACTOR_CORE_SHA256_PREFIX))
        _, rows = read_heap(self.path, "BDHb")
        by_index = {row["index"]: row for row in rows}
        _, tds = read_heap(self.path, "BDHb", tag="OF__typeDesc")
        td_offsets = {row["offset"]: row for row in tds}

        boolean = by_index[403]
        self.assertEqual((boolean["offset"], boolean["body"]["hex"]), (2524, "0000"))
        last = boolean["enclosing"][-1]
        self.assertEqual((last["name"], last["index"]), ("OF__dco", 349))
        self.assertEqual(td_offsets[2270]["value"]["typeid"], 34)
        self.assertEqual(list(boolean["type"]), TYPE_KEYS + ["reading", "reading_reason"])
        self.assertEqual((boolean["type"]["requested"], boolean["type"]["flat_index"],
                          boolean["type"]["type_code"], boolean["type"]["type_label"]),
                         (34, 23, 0x21, "Boolean"))
        self.assertEqual(boolean["type"]["reading"],
                         {"form": "boolean", "width": 1, "body_width": 2, "value": False})
        self.assertIsNone(boolean["type"]["reading_reason"])

        number = by_index[886]
        self.assertEqual((number["offset"], number["body"]["hex"]), (5030, "00000002"))
        self.assertEqual(td_offsets[4574]["value"]["typeid"], 68)
        self.assertEqual((number["type"]["requested"], number["type"]["type_label"]),
                         (68, "NumInt32"))
        self.assertEqual(number["type"]["reading"],
                         {"form": "int32", "width": 4, "body_width": 4,
                          "value": struct.unpack(">i", bytes.fromhex("00000002"))[0]})


class Corpus(unittest.TestCase):
    """E1, E2, E4, E5 [env]: the 442 files of `actor-framework/` and `pylavi/`."""

    @classmethod
    def setUpClass(cls):
        require_environment()
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        cls.root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"])
        started = time.perf_counter()
        cls.reads = {}
        for path in cls.files:
            cls.reads[path] = {heap: read_heap(path, heap) for heap in HEAPS}
        cls.seconds = time.perf_counter() - started
        print(f"\nE1 read-heap-values --types --tag {TAG} over {len(cls.files)} files: "
              f"{cls.seconds:.2f} s", flush=True)

    def rows(self, path):
        return {heap: self.reads[path][heap][1] for heap in HEAPS}

    def test_e1_the_corpus_counts(self):
        names = [p.suffix.lower() for p in self.files]
        self.assertEqual(len(names), 442)
        with_rows, most = 0, 0
        per_heap = collections.Counter()
        codes, reasons = collections.Counter(), collections.Counter()
        resolved = nulls = readings = at_width = zero_form = 0
        states = collections.Counter()
        for path in self.files:
            rows = self.rows(path)
            total = sum(len(found) for found in rows.values())
            with_rows += bool(total)
            most = max(most, total)
            for heap, found in rows.items():
                per_heap[heap] += len(found)
                for row in found:
                    kind = row["type"]
                    if kind is None:
                        nulls += 1
                        continue
                    resolved += kind["resolved"]
                    codes[kind["type_code"]] += 1
                    reasons[kind["reading_reason"]] += 1
                    reading = kind["reading"]
                    if reading is None:
                        continue
                    readings += 1
                    states[row["state"]] += 1
                    if kind["type_code"] in STRING_PATH:
                        continue
                    if reading["body_width"] == reading["width"]:
                        at_width += 1
                    elif reading["body_width"] == reading["width"] + 1:
                        zero_form += 1
                        self.assertEqual(set(bytes.fromhex(row["body"]["hex"])), {0})
        self.assertEqual((sum(per_heap.values()), per_heap["BDHb"], per_heap["FPHb"]), (1197, 1197, 0))
        self.assertEqual((with_rows, most), (265, MAX_PER_FILE))
        self.assertEqual((resolved, nulls), (1197, 0))
        self.assertEqual({code: codes[code] for code in READ_CODES}, READ_CODES)
        self.assertEqual({code: codes[code] for code in NOT_SCALAR}, NOT_SCALAR)
        self.assertEqual(sum(codes.values()), sum(READ_CODES.values()) + sum(NOT_SCALAR.values()))
        self.assertEqual((readings, at_width, zero_form), (1010, 380, 164))
        self.assertEqual(reasons["width-mismatch"], 0)
        self.assertEqual(reasons["type-not-scalar"], 171)
        self.assertEqual(reasons[None], 1010)
        self.assertEqual((states["decoded"], states["raw"]), (459, 551))

    def test_e2_the_second_method_agrees(self):
        with_rows = [p for p in self.files if any(self.rows(p).values())]
        self.assertEqual(len(with_rows), 265)
        agreed = collections.Counter()
        booleans = 0
        for path in with_rows:
            ours = [(heap, row["type"]["type_code"], *body_key(row), row)
                    for heap, found in self.rows(path).items() for row in found]
            second = pylabview_rows(path)
            self.assertEqual(collections.Counter(item[:4] for item in ours),
                             collections.Counter((h, c, n, s) for h, c, n, s, _ in second), str(path))
            # pylabview's values by the multiset key; the same key may carry several rows
            values = collections.defaultdict(list)
            for h, c, n, s, v in second:
                values[(h, c, n, s)].append(v)
            for heap, code, length, digest, row in ours:
                reading = row["type"]["reading"]
                wanted = values[(heap, code, length, digest)]
                self.assertEqual(len(set(map(repr, wanted))), 1, (str(path), row["offset"]))
                if code == 0x21:
                    # no pylabview reader: a test-side read of the body bytes
                    body = bytes.fromhex(row["body"]["hex"])
                    self.assertEqual(reading["value"], bool(body[0]), (str(path), row["offset"]))
                    self.assertIn(body[0], (0, 1))
                    booleans += 1
                elif wanted[0] is not None:
                    self.assertIsNotNone(reading, (str(path), row["offset"]))
                    self.assertEqual(reading["value"], wanted[0], (str(path), row["offset"]))
                    agreed[code] += 1
        print(f"\nE2 second method: {len(with_rows)} files, {sum(agreed.values())} readings agree, "
              f"{booleans} Booleans by struct, 0 disagreements", flush=True)
        self.assertEqual(dict(agreed), PYLABVIEW_CODES)
        self.assertEqual((sum(agreed.values()), booleans), (191, 239))

    def largest(self):
        found = [p for p in self.files if len(self.reads[p]["BDHb"][1]) == MAX_PER_FILE]
        self.assertTrue(found)
        return found

    def test_e4_the_added_size_of_the_largest_page(self):
        def compact(rows):
            return json.dumps(rows, separators=(",", ":"))

        for path in self.largest():
            rows = self.reads[path]["BDHb"][1]
            self.assertEqual(len(rows), MAX_PER_FILE)
            nulled = [dict(row, type=None) for row in rows]
            grown = len(compact(rows)) - len(compact(nulled))
            self.assertLessEqual(grown, MAX_PER_FILE * 850, str(path))
            print(f"\nE4 compact rows of {path.name}: {len(compact(nulled))} B with type null, "
                  f"{len(compact(rows))} B typed, +{grown} B", flush=True)

    def test_e5_paging_on_the_largest_file(self):
        for path in self.largest():
            _, full = self.reads[path]["BDHb"]
            _, paged = read_heap(path, "BDHb", limit=7)
            self.assertEqual(len(paged), MAX_PER_FILE)
            self.assertEqual(paged, full, str(path))


if __name__ == "__main__":
    unittest.main()
