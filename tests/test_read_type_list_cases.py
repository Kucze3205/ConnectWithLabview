"""`read-type-list` decoding, the TypeID join, corpus totals, paging and the bound (slice 16: T1-T8, T10, T13).

Spec: docs/research/0298-reading-slice16-spec.md `## Tests`. Expected values come from the spec,
from the measurements file (`M`), from hand-built bytes written below from `## Interface`, and
from a test-side second method (pylabview's own parse in a subprocess, `PIL` stubbed there only),
never from the command's own output. [env] tests (T1-T5) skip as a whole without
`LABVIEW_ENVIRONMENT`; [fix] tests never skip.
"""
import hashlib
import json
import os
import pathlib
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib

import read_support as rs
import rsrc_support as rsrc
from lvagent import heapread, heapvalues, rsrcread, typelist

COMMAND = "read-type-list"
SPEC = rs.REPO / "docs" / "research" / "0298-reading-slice16-spec.md"
MEASUREMENTS = rs.REPO / "docs" / "research" / "0298-reading-slice16-measurements.md"
SPEC_SHA256 = "cf8d7b907007ee4689754008702e45e7f1be7978f3657fc11b85bac221c6b588"
MEASUREMENTS_SHA256 = "3039a93094edd8e8cd3cf1c3b02acbd7e8a068802c56afd65ece3005f27f13c3"
ACTOR_CORE = "actor-framework/Core/ActorFramework/Actor/Actor Core.vi"
# M Coverage: descriptors per type code over the 442 files, and the pylabview name of each.
COVERAGE = {
    0x00: ("Void", 889), 0x01: ("NumInt8", 21), 0x02: ("NumInt16", 85), 0x03: ("NumInt32", 983),
    0x04: ("NumInt64", 34), 0x05: ("NumUInt8", 310), 0x06: ("NumUInt16", 313),
    0x07: ("NumUInt32", 439), 0x08: ("NumUInt64", 31), 0x0A: ("NumFloat64", 56),
    0x15: ("UnitUInt8", 16), 0x16: ("UnitUInt16", 127), 0x17: ("UnitUInt32", 66),
    0x21: ("Boolean", 1450), 0x30: ("String", 1973), 0x32: ("Path", 1111), 0x33: ("Picture", 3),
    0x3F: ("SubString", 13), 0x40: ("Array", 614), 0x4F: ("SubArray", 24),
    0x50: ("Cluster", 2200), 0x53: ("LVVariant", 86), 0x54: ("MeasureData", 10),
    0x60: ("Block", 23), 0x62: ("VoidBlock", 222), 0x63: ("AlignedBlock", 150),
    0x64: ("RepeatedBlock", 841), 0x65: ("AlignmntMarker", 2), 0x70: ("Refnum", 2673),
    0x80: ("Ptr", 79), 0xF0: ("Function", 1699), 0xF1: ("TypeDef", 432), 0xF2: ("PolyVI", 30),
}
FLAGS = {0: 7873, 64: 9101, 65: 6, 66: 5, 128: 2, 192: 12, 193: 6}
NOTES = [
    "index is the position in the flat descriptor list, counted from 0",
    "size is the stored descriptor size and includes its header",
    "flags and the payload are not decoded, except the typedef object of a TypeDef (0xF1) payload",
    "typedef is null with typedef_reason typedef-layout (the payload does not fit) or name-budget "
    "(over 1024 name parts or 16384 name bytes on the page); both are null for another type code",
    "type_label is pylabview's TD_FULL_TYPE name for type_code, null if it has none",
    "top_refs is the number of top-level list entries that name the descriptor",
    "typeid rule: top_index = index_shift + typeid - 1 counted from 1, flat index = entry "
    "top_index of the top-level list; pylabview's rule, not LabVIEW's meaning",
    "payload shows at most preview_length bytes as hex; sha256 is over the whole payload",
]
# (offset, size, flags, type_code) per index of `Actor Core.vi`: the staged 1330 listing (M Layout).
ACTOR_ROWS = (
    (4,12,64,0x21), (16,11,64,0x03), (27,16,64,0x30), (43,22,64,0x50), (65,4,0,0x00),
    (69,56,64,0x70), (125,22,64,0x50), (147,56,64,0x70), (203,84,0,0xF0), (287,82,64,0x70),
    (369,86,64,0x70), (455,80,64,0x70), (535,26,64,0x40), (561,100,0,0xF1), (661,84,0,0xF0),
    (745,15,64,0x03), (760,60,64,0x70), (820,84,0,0xF0), (904,16,64,0x21), (920,32,64,0x50),
    (952,84,0,0xF0), (1036,97,0,0xF0), (1133,22,64,0x50), (1155,10,64,0x21), (1165,68,64,0x70),
    (1233,12,64,0x30), (1245,14,64,0x30), (1259,24,64,0x30), (1283,24,64,0x30), (1307,18,64,0x30),
    (1325,18,64,0x50), (1343,79,0,0xF1), (1422,24,64,0x40), (1446,77,0,0xF1), (1523,24,64,0x30),
    (1547,4,0,0x21), (1551,24,64,0x70), (1575,44,64,0x70), (1619,20,64,0x30), (1639,74,64,0x70),
    (1713,18,64,0x30), (1731,175,0,0xF1), (1906,84,0,0xF0), (1990,8,0,0x30), (1998,12,0,0x4F),
    (2010,5,0,0x03), (2015,24,64,0x40), (2039,72,64,0x70), (2111,52,64,0x70), (2163,84,0,0xF0),
    (2247,11,64,0x03), (2258,111,0,0x16), (2369,56,64,0x70), (2425,16,64,0x21), (2441,84,64,0x70),
    (2525,25,64,0x03), (2550,82,64,0x70), (2632,97,0,0xF0),
)
# The whole top list of `Actor Core.vi` (139 entries), from the same listing.
ACTOR_TOP = (
    8,13,14,17,20,5,5,7,7,6,6,2,1,0,3,3,2,1,0,4,4,4,5,4,4,4,4,6,4,4,7,21,22,22,7,7,7,23,23,23,32,33,
    4,23,34,37,38,27,30,39,40,41,42,44,43,45,44,46,46,4,4,47,4,4,4,4,4,4,4,4,48,49,50,50,41,51,41,7,
    10,10,7,7,22,23,22,7,52,22,18,15,7,22,3,5,5,18,3,4,18,5,4,4,4,4,19,4,4,7,20,3,4,5,4,4,4,15,4,4,4
    ,7,16,17,35,35,3,53,52,54,15,4,4,4,19,55,4,56,57,45,35,
)
FORBIDDEN = {"kind", "type_name", "datatype", "wire", "dependency"}
ROW_KEYS = ["index", "offset", "size", "header_bytes", "flags", "type_code", "type_label",
            "top_refs", "payload", "typedef", "typedef_reason"]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


# ---- hand-built bytes (written from spec `## Interface` reading rules 2-5) ----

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


def file_of(data, dthp_bytes=None, extra=()):
    """A valid RSRC file with one VCTP and one DTHP block."""
    return rsrc.build([("VCTP", 0, vctp_block(data)),
                       ("DTHP", 0, dthp(0) if dthp_bytes is None else dthp_bytes), *extra])


SMALL = [desc(0x21, 64), desc(0x03, 0, b"\x01\x02"), desc(0x30, 0), desc(0x50, 64, b"\xaa" * 8),
         desc(0x40, 1)]


class Workspace:
    """A test-owned directory for the files the tests write."""

    def setUpWorkspace(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = pathlib.Path(self._tmp.name)

    def write(self, name, raw):
        path = self.dir / name
        path.write_bytes(raw)
        return path

    def read(self, raw, typeid=None, offset=0, limit=1000, name="x.vi"):
        """`(exit code, result)` of the module function on the bytes `raw`."""
        path = self.write(name, raw)
        result, code = typelist.read_type_list(COMMAND, str(path), sha(raw), typeid, offset, limit)
        return code, result

    def listed(self, raw, **kw):
        code, result = self.read(raw, **kw)
        self.assertEqual(code, 0, result["message"])
        return result["type_list"]


def keys_at_any_depth(value):
    found = set()
    if isinstance(value, dict):
        for k, v in value.items():
            found.add(k)
            found |= keys_at_any_depth(v)
    elif isinstance(value, list):
        for v in value:
            found |= keys_at_any_depth(v)
    return found


def corpus_file(test, relative):
    rs.require_cache(test)
    path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / relative
    if not path.is_file():
        test.skipTest(f"{relative} is not in the prepared cache")
    return path


def read_all(path, typeid=None, limit=1000):
    """`(result, rows)` with every row of the file at `path`, paged."""
    raw = pathlib.Path(path).read_bytes()
    offset, rows = 0, []
    while True:
        result, code = typelist.read_type_list(COMMAND, str(path), sha(raw), typeid, offset, limit)
        assert code == 0, result["message"]
        page = result["type_list"]["descriptors"]
        rows += page["rows"]
        if page["next_offset"] is None:
            return result, rows
        offset = page["next_offset"]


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
vctp, dthp = vi.blocks[b"VCTP"], vi.blocks[b"DTHP"]
section, heap = vctp.getParsedSection(None), dthp.getParsedSection(None)
out = {"content": [[c.nested.otype, c.nested.oflags] for c in section.content],
       "top": list(section.topLevel), "count": heap.tdCount, "shift": heap.indexShift,
       "heap": {}}
for typeid in range(0, heap.tdCount + 3):
    td = dthp.getHeapTD(typeid)
    out["heap"][str(typeid)] = None if td is None else td.index
json.dump(out, sys.stdout)
"""


def pylabview_parse(path):
    """pylabview's parse of the file `path`: content `[type, flags]`, top list, DTHP, heap map."""
    proc = subprocess.run([sys.executable, "-I", "-B", "-c", SECOND_METHOD, str(path)],
                          capture_output=True, check=True, timeout=300)
    return json.loads(proc.stdout.decode("utf-8"))


class SpecPins(unittest.TestCase):
    def test_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)


class ActorCore(unittest.TestCase):
    """T1-T3 [env]: `Actor Core.vi` as listed in M Layout and by pylabview."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        cls.path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / ACTOR_CORE
        if not cls.path.is_file():
            raise unittest.SkipTest(f"{ACTOR_CORE} is not in the prepared cache")
        cls.raw = cls.path.read_bytes()
        assert sha(cls.raw).startswith("135d50e6")
        cls.result, cls.rows = read_all(cls.path)
        cls.tl = cls.result["type_list"]
        cls.second = pylabview_parse(cls.path)

    def test_t1_blocks_counts_and_the_first_row(self):
        tl = self.tl
        self.assertEqual(self.result["status"], "read")
        self.assertEqual((tl["vctp_block"]["type"], tl["vctp_block"]["offset"],
                          tl["vctp_block"]["length"]), ("VCTP", 12252, 1037))
        self.assertEqual(tl["dthp_block"]["type"], "DTHP")
        self.assertEqual(tl["compression"], {"algorithm": "zlib", "declared_size": 3009,
                                             "compressed_length": 1033})
        self.assertEqual((tl["flat_count"], tl["top_count"]), (58, 139))
        self.assertEqual(tl["heap_slice"], {"count": 134, "index_shift": 6, "trailing_bytes": 0})
        row = self.rows[0]
        self.assertEqual(list(row), ROW_KEYS)
        self.assertEqual((row["index"], row["offset"], row["size"], row["flags"],
                          row["type_code"], row["type_label"]), (0, 4, 12, 64, 33, "Boolean"))
        self.assertEqual(row["header_bytes"], 4)

    def test_t1_rows_tile_and_the_last_row_ends_at_2729(self):
        rows = self.rows
        self.assertEqual(len(rows), 58)
        for a, b in zip(rows, rows[1:]):
            self.assertEqual(b["offset"], a["offset"] + a["size"])
        self.assertEqual(rows[-1]["offset"] + rows[-1]["size"], 2729)
        self.assertEqual(sum(r["top_refs"] for r in rows), 139)
        self.assertEqual(self.tl["descriptors"]["total"], 58)

    def test_t1_rows_agree_with_the_staged_listing_and_the_top_list(self):
        self.assertEqual((len(ACTOR_ROWS), len(ACTOR_TOP)), (58, 139))
        for (offset, size, flags, code), row in zip(ACTOR_ROWS, self.rows):
            self.assertEqual((row["offset"], row["size"], row["flags"], row["type_code"]),
                             (offset, size, flags, code))
        for row in self.rows:
            self.assertEqual(row["top_refs"], ACTOR_TOP.count(row["index"]))
        self.assertEqual(list(ACTOR_TOP), self.second["top"])

    def test_t2_every_row_equals_the_pylabview_parse_paged_by_20(self):
        offset, rows = 0, []
        chain = []
        while offset is not None:
            result, code = typelist.read_type_list(COMMAND, str(self.path), sha(self.raw), None,
                                                   offset, 20)
            self.assertEqual(code, 0)
            page = result["type_list"]["descriptors"]
            chain.append(page["next_offset"])
            rows += page["rows"]
            offset = page["next_offset"]
        self.assertEqual(chain, [20, 40, None])
        self.assertEqual(rows, self.rows)
        self.assertEqual(self.second["count"], 134)
        self.assertEqual(len(self.second["content"]), 58)
        for row in rows:
            self.assertEqual([row["type_code"], row["flags"]], self.second["content"][row["index"]])
            self.assertEqual(row["top_refs"], self.second["top"].count(row["index"]))
        one_page = self.listed_page(58)
        self.assertEqual(one_page, rows)

    def listed_page(self, limit):
        result, code = typelist.read_type_list(COMMAND, str(self.path), sha(self.raw), None, 0,
                                               limit)
        self.assertEqual(code, 0)
        return result["type_list"]["descriptors"]["rows"]

    def test_t3_the_join_for_every_typeid_equals_pylabview(self):
        for typeid in range(1, 135):
            with self.subTest(typeid=typeid):
                result, code = typelist.read_type_list(COMMAND, str(self.path), sha(self.raw),
                                                       typeid, 0, 1)
                joined = result["type_list"]["typeid"]
                self.assertEqual(joined["top_index"], 6 + typeid - 1)
                self.assertEqual(joined["flat_index"], self.second["heap"][str(typeid)])
                self.assertTrue(joined["resolved"])
                self.assertEqual(joined["descriptor"]["index"], joined["flat_index"])
                self.assertEqual([joined["descriptor"]["type_code"], joined["descriptor"]["flags"]],
                                 self.second["content"][joined["flat_index"]])

    def test_t3_the_values_of_m_and_the_edges(self):
        def join(typeid):
            return self.listed_join(typeid)
        for typeid, top_index, flat in ((1, 6, 5), (2, 7, 5), (3, 8, 7), (134, 139, 35)):
            j = join(typeid)
            self.assertEqual((j["top_index"], j["flat_index"], j["resolved"]),
                             (top_index, flat, True))
        for typeid in (135, 0):
            j = join(typeid)
            self.assertEqual((j["resolved"], j["unresolved_reason"], j["top_index"],
                              j["flat_index"], j["descriptor"]),
                             (False, "typeid-out-of-range", None, None, None))
        self.assertIsNone(self.second["heap"]["135"])
        self.assertIsNone(self.second["heap"]["0"])

    def listed_join(self, typeid):
        result, code = typelist.read_type_list(COMMAND, str(self.path), sha(self.raw), typeid, 0, 1)
        self.assertEqual(code, 0)
        return result["type_list"]["typeid"]

    def test_t3_every_typeid_of_the_heap_rows_resolves(self):
        ids = {}
        _, blocks = rsrcread.parse(self.raw)
        for heap in heapvalues.HEAPS:
            offset, values = 0, []
            while offset is not None:
                page = heapvalues.values(self.raw, heap, "OF__typeDesc", offset, 1000)["values"]
                values += [r["value"]["typeid"] for r in page["rows"]]
                offset = page["next_offset"]
            ids[heap] = values
        self.assertEqual(len(ids["BDHb"]) + len(ids["FPHb"]), 128)
        self.assertEqual((min(ids["BDHb"]), max(ids["BDHb"]), len(set(ids["BDHb"]))), (15, 134, 114))
        self.assertEqual((min(ids["FPHb"]), max(ids["FPHb"]), len(set(ids["FPHb"]))), (1, 14, 14))
        for typeid in sorted(set(ids["BDHb"]) | set(ids["FPHb"])):
            self.assertTrue(self.listed_join(typeid)["resolved"], typeid)


class Corpus(unittest.TestCase):
    """T4, T5 [env]: the 442 corpus files against M Layout, M Coverage and M TypeID mapping."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        started = time.perf_counter()
        cls.reads = [(path,) + read_all(path) for path in cls.files]
        cls.seconds = time.perf_counter() - started
        print(f"\nT4 read-type-list over {len(cls.files)} files: {cls.seconds:.2f} s", flush=True)

    def test_file_count(self):
        names = [p.suffix.lower() for p in self.files]
        self.assertEqual((len(names), names.count(".vi"), names.count(".ctl"),
                          names.count(".vim")), (442, 432, 9, 1))

    def test_t4_totals_codes_labels_flags_and_the_dthp_slice(self):
        flat = top = refs = with_rows = no_rows = 0
        per_code, labels, flags = {}, {}, {}
        for _, result, rows in self.reads:
            tl = result["type_list"]
            self.assertEqual((result["status"], result["reason"]), ("read", None))
            flat += tl["flat_count"]
            top += tl["top_count"]
            refs += sum(r["top_refs"] for r in rows)
            self.assertEqual(len(rows), tl["flat_count"])
            self.assertEqual(tl["unlabelled_descriptors"], 0)
            self.assertEqual(sum(c["descriptors"] for c in tl["type_codes"]), tl["flat_count"])
            for c in tl["type_codes"]:
                per_code[c["type_code"]] = per_code.get(c["type_code"], 0) + c["descriptors"]
                labels[c["type_code"]] = c["type_label"]
            for r in rows:
                flags[r["flags"]] = flags.get(r["flags"], 0) + 1
            hs = tl["heap_slice"]
            if hs["count"] > 0:
                with_rows += 1
                self.assertLessEqual(hs["index_shift"] + hs["count"] - 1, tl["top_count"])
            else:
                no_rows += 1
                self.assertIsNone(hs["index_shift"])
        self.assertEqual((flat, top, refs), (17005, 38585, 38585))
        self.assertEqual(len(per_code), 33)
        self.assertEqual(per_code, {c: n for c, (_, n) in COVERAGE.items()})
        self.assertEqual(labels, {c: name for c, (name, _) in COVERAGE.items()})
        self.assertEqual(flags, FLAGS)
        self.assertEqual((with_rows, no_rows), (429, 13))

    def test_t4_the_totals_named_in_the_spec(self):
        counts = {}
        for _, result, _ in self.reads:
            for c in result["type_list"]["type_codes"]:
                counts[c["type_code"]] = counts.get(c["type_code"], 0) + c["descriptors"]
        self.assertEqual([counts[c] for c in (0x21, 0x30, 0x50, 0x70, 0xF0)],
                         [1450, 1973, 2200, 2673, 1699])

    def test_t5_every_heap_typeid_of_the_corpus_resolves(self):
        total = unresolved = 0
        for path, _, _ in self.reads:
            raw = path.read_bytes()
            _, blocks = rsrcread.parse(raw)
            _, vctp = heapread.select_block(raw, blocks, "VCTP")
            _, dthp_bytes = heapread.select_block(raw, blocks, "DTHP")
            parsed = typelist.parse_vctp(heapread.decompress(vctp, "VCTP")[0])
            count, shift, _ = typelist.parse_dthp(dthp_bytes)
            for heap in heapvalues.HEAPS:
                offset = 0
                while offset is not None:
                    page = heapvalues.values(raw, heap, "OF__typeDesc", offset, 1000)["values"]
                    for row in page["rows"]:
                        total += 1
                        joined = typelist.resolve_typeid(row["value"]["typeid"], count, shift,
                                                         parsed.top)
                        unresolved += not joined["resolved"]
                    offset = page["next_offset"]
        self.assertEqual((total, unresolved), (31962, 0))


class Decoding(Workspace, unittest.TestCase):
    """T6 [fix]: decoding on hand-built blocks."""

    def setUp(self):
        self.setUpWorkspace()

    def test_a_four_byte_header_with_and_without_payload_and_the_offsets(self):
        raw = file_of(vctp_data([desc(0x21, 64), desc(0x50, 3, bytes(range(8)))], [0, 1]))
        rows = self.listed(raw)["descriptors"]["rows"]
        self.assertEqual(rows[0]["offset"], 4)
        self.assertEqual(list(rows[0]), ROW_KEYS)
        self.assertEqual((rows[0]["size"], rows[0]["header_bytes"], rows[0]["flags"],
                          rows[0]["type_code"], rows[0]["type_label"]),
                         (4, 4, 64, 0x21, "Boolean"))
        self.assertEqual(rows[0]["payload"], {"length": 0, "preview_hex": "",
                                              "sha256": sha(b"")})
        self.assertEqual((rows[1]["offset"], rows[1]["size"], rows[1]["header_bytes"],
                          rows[1]["flags"], rows[1]["type_label"]), (8, 12, 4, 3, "Cluster"))
        self.assertEqual(rows[1]["payload"], {"length": 8, "preview_hex": "0001020304050607",
                                              "sha256": sha(bytes(range(8)))})

    def test_a_six_byte_header(self):
        data = vctp_data([desc(0x21), desc(0x40, 7, b"\x01\x02\x03\x04", wide=True)], [1])
        self.assertIn(b"\x80\x00\x00\x0a\x07\x40\x01\x02\x03\x04", data)
        row = self.listed(file_of(data))["descriptors"]["rows"][1]
        self.assertEqual((row["offset"], row["size"], row["header_bytes"], row["flags"],
                          row["type_code"]), (8, 10, 6, 7, 0x40))
        self.assertEqual(row["payload"], {"length": 4, "preview_hex": "01020304",
                                          "sha256": sha(b"\x01\x02\x03\x04")})

    def test_a_payload_longer_than_the_preview(self):
        payload = bytes(i % 251 for i in range(100))
        row = self.listed(file_of(vctp_data([desc(0x50, 0, payload)], [0])))["descriptors"]["rows"][0]
        self.assertEqual(row["payload"]["length"], 100)
        self.assertEqual(row["payload"]["preview_hex"], payload[:40].hex())
        self.assertEqual(len(row["payload"]["preview_hex"]), 80)
        self.assertEqual(row["payload"]["sha256"], sha(payload))
        self.assertEqual(self.listed(file_of(vctp_data([desc(0x50, 0, payload)], [0])))
                         ["descriptors"]["preview_length"], 40)

    def test_top_refs_count_the_top_entries_naming_each_descriptor(self):
        rows = self.listed(file_of(vctp_data([desc(1), desc(2), desc(3)], [1, 1, 0])))[
            "descriptors"]["rows"]
        self.assertEqual([r["top_refs"] for r in rows], [1, 2, 0])

    def test_the_u2p2_forms_of_every_field(self):
        big = b"\x07" * (0x7FFF - 4)  # size 0x7FFF: the largest 2-byte value
        huge = b"\x09" * (0x8005 - 6)  # size 0x8005 needs the 4-byte form (6-byte header)
        data = vctp_data([desc(0x21, 0, big), desc(0x30, 0, huge, wide=True), desc(0x03)],
                         [2, 0, 1], wide_top=True)
        self.assertIn(b"\x7f\xff\x00\x21", data)
        self.assertIn(b"\x80\x00\x80\x05\x00\x30", data)
        self.assertTrue(data.endswith(b"\x80\x00\x00\x03" + b"\x80\x00\x00\x02"
                                      + b"\x80\x00\x00\x00" + b"\x80\x00\x00\x01"))
        tl = self.listed(file_of(data))
        rows = tl["descriptors"]["rows"]
        self.assertEqual([(r["offset"], r["size"], r["header_bytes"]) for r in rows],
                         [(4, 0x7FFF, 4), (4 + 0x7FFF, 0x8005, 6), (4 + 0x7FFF + 0x8005, 4, 4)])
        self.assertEqual(rows[0]["payload"]["sha256"], sha(big))
        self.assertEqual(rows[1]["payload"]["sha256"], sha(huge))
        self.assertEqual((tl["flat_count"], tl["top_count"]), (3, 3))
        self.assertEqual([r["top_refs"] for r in rows], [1, 1, 1])

    def test_the_type_code_summary_is_ascending_and_counts_all_descriptors(self):
        tl = self.listed(file_of(vctp_data([desc(0x30), desc(0x21), desc(0x30), desc(0x03)], [0])))
        self.assertEqual(tl["type_codes"],
                         [{"type_code": 3, "type_label": "NumInt32", "descriptors": 1},
                          {"type_code": 0x21, "type_label": "Boolean", "descriptors": 1},
                          {"type_code": 0x30, "type_label": "String", "descriptors": 2}])
        self.assertEqual(tl["unlabelled_descriptors"], 0)

    def test_the_dthp_block_and_its_trailing_bytes(self):
        raw = file_of(vctp_data(SMALL, [4, 0]), dthp(2, 1) + b"\x00\x00\x00")
        tl = self.listed(raw)
        self.assertEqual(tl["heap_slice"], {"count": 2, "index_shift": 1, "trailing_bytes": 3})
        wide = file_of(vctp_data(SMALL, [4, 0]), u2p2(2, True) + u2p2(1, True))
        self.assertEqual(self.listed(wide)["heap_slice"],
                         {"count": 2, "index_shift": 1, "trailing_bytes": 0})
        self.assertEqual(tl["dthp_block"]["type"], "DTHP")


class Paging(Workspace, unittest.TestCase):
    """T7 [fix]: paging on a hand-built list of 5 descriptors."""

    def setUp(self):
        self.setUpWorkspace()
        self.raw = file_of(vctp_data(SMALL, [0]))

    def test_pages_of_two(self):
        seen = []
        for offset, returned, next_offset in ((0, 2, 2), (2, 2, 4), (4, 1, None)):
            page = self.listed(self.raw, offset=offset, limit=2)["descriptors"]
            self.assertEqual((page["total"], page["offset"], page["limit"], page["returned"],
                              page["next_offset"]), (5, offset, 2, returned, next_offset))
            seen += [r["index"] for r in page["rows"]]
        self.assertEqual(seen, [0, 1, 2, 3, 4])

    def test_an_offset_at_or_past_the_total_is_empty(self):
        for offset in (5, 99):
            page = self.listed(self.raw, offset=offset)["descriptors"]
            self.assertEqual((page["rows"], page["returned"], page["next_offset"], page["total"]),
                             ([], 0, None, 5))

    def test_the_summary_does_not_depend_on_the_page(self):
        whole = self.listed(self.raw)
        part = self.listed(self.raw, offset=3, limit=1)
        for key in ("type_codes", "unlabelled_descriptors", "flat_count", "top_count"):
            self.assertEqual(whole[key], part[key])
        self.assertEqual(part["descriptors"]["rows"][0]["top_refs"], 0)
        self.assertEqual(whole["descriptors"]["rows"][0]["top_refs"], 1)


class Join(Workspace, unittest.TestCase):
    """T8 [fix]: the join rules. The hand-built block has 5 flat descriptors (at least 5)."""

    def setUp(self):
        self.setUpWorkspace()

    def join(self, typeid, count=3, shift=2, top=(4, 0, 2)):
        raw = file_of(vctp_data(SMALL, list(top)), dthp(count, shift))
        return self.listed(raw, typeid=typeid, limit=1)["typeid"]

    def test_the_flat_list_has_at_least_five_descriptors(self):
        self.assertGreaterEqual(len(SMALL), 5)

    def test_typeids_one_to_three(self):
        one = self.join(1)
        self.assertEqual((one["requested"], one["resolved"], one["unresolved_reason"],
                          one["top_index"], one["flat_index"]), (1, True, None, 2, 0))
        self.assertEqual(one["descriptor"]["index"], 0)
        self.assertEqual(one["descriptor"]["type_code"], 0x21)
        two = self.join(2)
        self.assertEqual((two["resolved"], two["top_index"], two["flat_index"]), (True, 3, 2))
        self.assertEqual(two["descriptor"]["type_code"], 0x30)
        three = self.join(3)
        self.assertEqual((three["resolved"], three["unresolved_reason"], three["top_index"],
                          three["flat_index"], three["descriptor"]),
                         (False, "top-index-out-of-range", 4, None, None))

    def test_typeid_zero_and_above_the_count(self):
        for typeid in (0, 4):
            j = self.join(typeid)
            self.assertEqual((j["resolved"], j["unresolved_reason"], j["top_index"],
                              j["flat_index"], j["descriptor"]),
                             (False, "typeid-out-of-range", None, None, None))

    def test_count_zero_makes_every_typeid_out_of_range(self):
        raw = file_of(vctp_data(SMALL, [4, 0, 2]), b"\x00\x00")
        for typeid in (0, 1, 2, 4294967295):
            tl = self.listed(raw, typeid=typeid)
            self.assertEqual(tl["heap_slice"], {"count": 0, "index_shift": None,
                                                "trailing_bytes": 0})
            self.assertEqual((tl["typeid"]["resolved"], tl["typeid"]["unresolved_reason"],
                              tl["typeid"]["top_index"]), (False, "typeid-out-of-range", None))

    def test_shift_zero_gives_top_index_zero(self):
        j = self.join(1, shift=0)
        self.assertEqual((j["resolved"], j["unresolved_reason"], j["top_index"], j["flat_index"]),
                         (False, "top-index-out-of-range", 0, None))

    def test_the_join_is_independent_of_the_page(self):
        raw = file_of(vctp_data(SMALL, [4, 0, 2]), dthp(3, 2))
        a = self.listed(raw, typeid=2, offset=4, limit=1)
        b = self.listed(raw, typeid=2, offset=0, limit=1000)
        self.assertEqual(a["typeid"], b["typeid"])
        self.assertEqual(a["typeid"]["descriptor"]["index"], 2)

    def test_without_typeid_the_object_is_null(self):
        raw = file_of(vctp_data(SMALL, [4, 0, 2]), dthp(3, 2))
        self.assertIsNone(self.listed(raw)["typeid"])

    def test_the_pure_function(self):
        top = [4, 0, 2]
        self.assertEqual(typelist.resolve_typeid(1, 3, 2, top)["flat_index"], 0)
        self.assertEqual(typelist.resolve_typeid(5, 0, None, top)["unresolved_reason"],
                         "typeid-out-of-range")


class Unlabelled(Workspace, unittest.TestCase):
    """T10 [fix]: a type code that pylabview has no name for."""

    def test_code_0xee(self):
        self.setUpWorkspace()
        tl = self.listed(file_of(vctp_data([desc(0xEE, 5, b"\x01"), desc(0x21)], [0])))
        row = tl["descriptors"]["rows"][0]
        self.assertEqual((row["type_code"], row["type_label"], row["flags"]), (0xEE, None, 5))
        self.assertEqual(tl["unlabelled_descriptors"], 1)
        self.assertIn({"type_code": 238, "type_label": None, "descriptors": 1}, tl["type_codes"])


class Bound(Workspace, unittest.TestCase):
    """T13 [fix]: a block at the 16 MiB heap bound (a guard on the bound, not a timing claim)."""

    def test_the_largest_block_reads(self):
        self.setUpWorkspace()
        n = (heapread.MAX_HEAP - 6) // 4 - 2  # 4,194,300: the f3 bound is 4,194,302 descriptors
        self.assertEqual((n, typelist.MAX_DESCRIPTORS), (4194300, 4194302))
        top = [0, 1, 2, 3, 4]
        data = (struct.pack(">I", n) + b"\x00\x04\x00\x00" * n + u2p2(len(top))
                + b"".join(u2p2(t) for t in top))
        self.assertEqual(len(data), heapread.MAX_HEAP)
        raw = file_of(data)
        started = time.perf_counter()
        code, result = self.read(raw, limit=10)
        seconds = time.perf_counter() - started
        self.assertEqual(code, 0, result["message"])
        tl = result["type_list"]
        self.assertEqual((tl["descriptors"]["total"], tl["descriptors"]["returned"],
                          tl["descriptors"]["next_offset"], tl["top_count"]), (n, 10, 10, 5))
        self.assertEqual(tl["compression"]["declared_size"], heapread.MAX_HEAP)
        self.assertEqual([r["top_refs"] for r in tl["descriptors"]["rows"][:6]], [1] * 5 + [0])
        self.assertLess(seconds, 120)

    def test_one_byte_over_is_too_large(self):
        self.setUpWorkspace()
        payload = struct.pack(">I", heapread.MAX_HEAP + 1) + zlib.compress(b"x")
        raw = rsrc.build([("VCTP", 0, payload), ("DTHP", 0, dthp(0))])
        code, result = self.read(raw)
        self.assertEqual((code, result["reason"]), (2, "heap-too-large"))


class Envelope(Workspace, unittest.TestCase):
    """T12 [fix], the in-process part: keys, texts, no forbidden words, the file untouched."""

    def test_keys_limits_notes_and_native_fields(self):
        self.setUpWorkspace()
        raw = file_of(vctp_data(SMALL, [0]), dthp(1, 1))
        code, result = self.read(raw, typeid=1)
        self.assertEqual(code, 0)
        self.assertEqual(set(result), rs.FIELDS | {"type_list"})
        self.assertEqual(list(result)[-1], "type_list")
        self.assertEqual(len(result), 17)
        self.assertEqual(result["limits"], typelist.LIMITS)
        self.assertEqual(result["type_list"]["notes"], NOTES)
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["message"], "type list listed as stored; see notes")
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for key in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][key], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertFalse(FORBIDDEN & keys_at_any_depth(result))

    def test_the_file_is_unchanged_and_nothing_is_created(self):
        self.setUpWorkspace()
        raw = file_of(vctp_data(SMALL, [0]), dthp(1, 1))
        path = self.write("x.vi", raw)
        before = (sha(path.read_bytes()), path.stat().st_mtime_ns, sorted(os.listdir(self.dir)))
        typelist.read_type_list(COMMAND, str(path), sha(raw), 1, 0, 10)
        after = (sha(path.read_bytes()), path.stat().st_mtime_ns, sorted(os.listdir(self.dir)))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
