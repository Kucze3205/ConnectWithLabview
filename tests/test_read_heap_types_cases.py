"""`read-heap-values --types` on `Actor Core.vi` and the 442 corpus files (slice 17: E1-E5).

Spec: docs/research/0301-reading-slice17-spec.md `## Tests`. Expected values come from the spec's
row table, from the measurements file (M§Coverage, M§Layout, M§Second method) and from a test-side
second method (pylabview's own parse in a `-I -B` subprocess, `PIL` stubbed there only), never from
the output of the command under test. [env] tests: each class skips as a whole without
`LABVIEW_ENVIRONMENT`.
"""
import collections
import json
import os
import pathlib
import subprocess
import sys
import time
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heapvalues

COMMAND = "read-heap-values"
ACTOR_CORE = "actor-framework/Core/ActorFramework/Actor/Actor Core.vi"
ADD_ACTOR = "Add Actor.vi"
HEAPS = ("BDHb", "FPHb")
# The spec's Actor Core rows: (heap, offset) -> (typeid, top, flat, code, label, size, flags,
# enclosing[-1] name, class_name, uid, index).
ACTOR_ROWS = {
    ("BDHb", 121): (15, 20, 4, 0x00, "Void", 4, 0, "OF__dco", "SL__iUseDCO", 143, 18),
    ("BDHb", 13945): (134, 139, 35, 0x21, "Boolean", 4, 0, "OF__loopTestDCO", "SL__lTst", 83, 2566),
    ("FPHb", 470): (1, 6, 5, 0x70, "Refnum", 56, 64, "SL__arrayElement", "SL__fPDCO", 519, 86),
    ("FPHb", 8254): (14, 19, 0, 0x21, "Boolean", 12, 64, "SL__arrayElement", "SL__stdBool", 299, 1156),
}
TYPE_KEYS = ["requested", "resolved", "unresolved_reason", "top_index", "flat_index", "type_code",
             "type_label", "size", "flags"]
# M§Coverage: the nine top type codes of the typed rows and their row counts.
TOP_CODES = {0x00: 6320, 0x50: 5514, 0x70: 5450, 0x30: 3675, 0x21: 3182, 0x32: 2245,
             0x03: 1853, 0x40: 1495, 0xF1: 841}

# The second method: pylabview's own parse of one file, run in a subprocess so that neither
# pylabview nor the PIL stub enters this process (`PIL` is stubbed there only, as in M).
SECOND_METHOD = r"""
import json, os, sys
from types import SimpleNamespace
from unittest import mock
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.environ["LABVIEW_ENVIRONMENT"], "pylabview"))
sys.modules["PIL"] = mock.MagicMock()
sys.modules["PIL.Image"] = sys.modules["PIL"].Image
from pylabview.LVrsrcontainer import VI
po = SimpleNamespace(verbose=0, print_map=None, typedesc_list_limit=4095,
                     array_data_limit=2**28 - 1, store_as_data_above=4095)
with open(sys.argv[1], "rb") as fh:
    vi = VI(po, rsrc_fh=fh, text_encoding="mac_roman")
dthp = vi.blocks[b"DTHP"]
out = []
for heap in ("BDHb", "FPHb"):
    section = vi.blocks[heap.encode()].getParsedSection(None)
    for obj in section.objects:
        for child in obj.childs:
            if child.tagEn.name == "OF__typeDesc":
                td = dthp.getHeapTD(child.value)
                out.append([heap, child.value, None if td is None else int(td.otype),
                            obj.tagEn.name])
json.dump(out, sys.stdout)
"""


def pylabview_rows(path):
    """pylabview's `[heap, typeid, type code, tag of the node with the typeDesc child]` rows."""
    proc = subprocess.run([sys.executable, "-I", "-B", "-c", SECOND_METHOD, str(path)],
                          capture_output=True, check=True, timeout=300)
    return json.loads(proc.stdout.decode("utf-8"))


def read_heap(path, heap, tag="OF__typeDesc", types=True):
    """`(first page's heap_values, every row)` of one heap through pages of 1000, in process."""
    raw = pathlib.Path(path).read_bytes()
    digest = rsrc.sha256_bytes(raw)
    offset, rows, first = 0, [], None
    while offset is not None:
        result, code = heapvalues.read_heap_values(COMMAND, str(path), heap, tag, digest, offset,
                                                   1000, types=types)
        assert code == 0, (str(path), heap, result["message"])
        first = first or result["heap_values"]
        page = result["heap_values"]["values"]
        rows += page["rows"]
        offset = page["next_offset"]
    return first, rows


def require_environment():
    if rs.cache_root() is None:
        raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")


class ActorCore(unittest.TestCase):
    """E1 [env]."""

    @classmethod
    def setUpClass(cls):
        require_environment()
        cls.path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / ACTOR_CORE
        if not cls.path.is_file():
            raise unittest.SkipTest(f"{ACTOR_CORE} is not in the prepared cache")

    def test_e1_actor_core(self):
        seen = set()
        for heap, count in (("BDHb", 114), ("FPHb", 14)):
            first, rows = read_heap(self.path, heap)
            self.assertEqual(len(rows), count, heap)
            self.assertTrue(all(r["type"]["resolved"] for r in rows))
            types = first["types"]
            self.assertEqual(types["heap_slice"], {"count": 134, "index_shift": 6})
            self.assertEqual((types["flat_count"], types["top_count"]), (58, 139))
            for row in rows:
                self.assertEqual(list(row["type"]), TYPE_KEYS)
                key = (heap, row["offset"])
                if key not in ACTOR_ROWS:
                    continue
                typeid, top, flat, code, label, size, flags, name, cls, uid, index = ACTOR_ROWS[key]
                seen.add(key)
                self.assertEqual(list(row["type"].values()),
                                 [typeid, True, None, top, flat, code, label, size, flags])
                last = row["enclosing"][-1]
                self.assertEqual((last["name"], last["class_name"], last["uid"], last["index"]),
                                 (name, cls, uid, index))
        self.assertEqual(seen, set(ACTOR_ROWS))


class Corpus(unittest.TestCase):
    """E2-E5 [env]: the 442 files of `actor-framework/` and `pylavi/`."""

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
        print(f"\nE2 read-heap-values --types over {len(cls.files)} files: {cls.seconds:.2f} s",
              flush=True)

    def rows(self, path):
        return {heap: self.reads[path][heap][1] for heap in HEAPS}

    def test_e2_every_row_resolves_and_the_code_counts(self):
        names = [p.suffix.lower() for p in self.files]
        self.assertEqual((len(names), names.count(".vi"), names.count(".ctl"),
                          names.count(".vim")), (442, 432, 9, 1))
        with_rows, per_heap = 0, collections.Counter()
        codes, reasons = collections.Counter(), collections.Counter()
        resolved = total = 0
        for path in self.files:
            rows = self.rows(path)
            if any(rows.values()):
                with_rows += 1
            for heap, found in rows.items():
                per_heap[heap] += len(found)
                for row in found:
                    total += 1
                    resolved += row["type"]["resolved"]
                    reasons[row["type"]["unresolved_reason"]] += 1
                    codes[row["type"]["type_code"]] += 1
        self.assertEqual(with_rows, 429)
        self.assertEqual((total, per_heap["BDHb"], per_heap["FPHb"]), (31962, 26037, 5925))
        self.assertEqual(resolved, total)
        self.assertEqual(reasons, {None: total})
        self.assertEqual({code: codes[code] for code in TOP_CODES}, TOP_CODES)

    def test_e3_the_second_method_agrees(self):
        with_rows = sorted((p for p in self.files if any(self.rows(p).values())),
                           key=lambda p: p.relative_to(self.root).as_posix())
        sample = with_rows[::10]
        actor = self.root / ACTOR_CORE
        if actor not in sample:
            sample.append(actor)
        compared = 0
        for path in sample:
            first = collections.Counter(
                (heap, row["value"]["typeid"], row["type"]["type_code"], row["enclosing"][-1]["name"])
                for heap, found in self.rows(path).items() for row in found)
            second = collections.Counter(tuple(r) for r in pylabview_rows(path))
            self.assertEqual(first, second, str(path))
            compared += sum(first.values())
        print(f"\nE3 second method: {len(sample)} files, {compared} rows, 0 disagreements", flush=True)
        self.assertGreater(compared, 0)

    def test_e4_one_type_desc_per_node(self):
        for path in self.files:
            for heap, found in self.rows(path).items():
                nodes = [row["enclosing"][-1]["index"] for row in found]
                self.assertEqual(len(nodes), len(set(nodes)), (str(path), heap))

    def test_e5_the_added_size_of_the_largest_page(self):
        paths = [p for p in self.files if p.name == ADD_ACTOR]
        big = [p for p in paths if len(self.reads[p]["BDHb"][1]) == 660]
        self.assertEqual(len(big), 1, [str(p) for p in paths])
        _, with_types = read_heap(big[0], "BDHb")
        _, without = read_heap(big[0], "BDHb", types=False)
        self.assertEqual(len(with_types), 660)

        def compact(rows):
            return json.dumps(rows, separators=(",", ":"))

        grown = len(compact(with_types)) - len(compact(without))
        self.assertLessEqual(grown, 660 * 160)
        for row, plain in zip(with_types, without):
            row = dict(row)
            del row["type"]
            self.assertEqual(row, plain)
        print(f"\nE5 compact rows: {len(compact(without))} B without, {len(compact(with_types))} B "
              f"with --types, +{grown} B", flush=True)


if __name__ == "__main__":
    unittest.main()
