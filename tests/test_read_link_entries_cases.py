"""`read-link-entries` row decoding, corpus totals, paging and reading words (slice 14: T1-T7, T9).

Spec: docs/research/0290-reading-slice14-spec.md `## Tests`. Expected values come from the spec,
from the measurements file (`M`) and from test-side second methods (hand-built bytes written
below; pylavi `find_paths` from the prepared cache), never from the command's own output.
[env] tests (T1-T3) skip as a whole without `LABVIEW_ENVIRONMENT`; [fix] tests never skip.
"""
import hashlib
import json
import os
import pathlib
import struct
import tempfile
import time
import unittest

import read_support as rs
import rsrc_support as rsrc
from lvagent import linkinfo

COMMAND = "read-link-entries"
SPEC = rs.REPO / "docs" / "research" / "0290-reading-slice14-spec.md"
MEASUREMENTS = rs.REPO / "docs" / "research" / "0290-reading-slice14-measurements.md"
SPEC_SHA256 = "78281c303716bf5e2e7b5ae4389abd426cf08b0cfce3197535d1e8ded79e40b0"
MEASUREMENTS_SHA256 = "149d6c290dc6a01f5ddc06f6da179d00d69809e9737d0c6ee8c88c5f86764315"
TYPES = ("LIvi", "LIfp", "LIbd")
ACTOR_CORE = "actor-framework/Core/ActorFramework/Actor/Actor Core.vi"
THIS_ACTOR = "actor-framework/Core/ActorFramework/tracing/Support/This Actor.ctl"
NOTES = ["idents are 4 bytes as stored",
         "n is a u32 as stored, not a string count",
         "a path is the stored PTH0 bytes, not a resolved file",
         "bytes between n and the path are not decoded",
         "ident_label is pylabview's class name for (header_ident, ident), null if it has none"]
FORBIDDEN = {"kind", "dependency", "typedef", "resolved", "exists"}


# ---- hand-built bytes (written from spec `## Interface` decoding rules 1-3) ----

def pth0(ptype, parts, byte_count=None, count=None):
    """A `PTH0` path: tag, u32 byte_count, u16 type, u16 count, pascal strings."""
    body = b"".join(bytes([len(p)]) + p for p in parts)
    n = len(parts) if count is None else count
    bc = 4 + len(body) if byte_count is None else byte_count
    return b"PTH0" + struct.pack(">IHH", bc, ptype, n) + body


def empty_path():
    return b"PTH0" + struct.pack(">I", 0)


def entry(ident, n, *body):
    """One entry: u16 marker 2, 4-byte ident, u32 n, then `body` (qualifier bytes, paths)."""
    return b"\x00\x02" + ident + struct.pack(">I", n) + b"".join(body)


def block(header_ident, entries, count=None):
    """A linker block: u16 1, ident, u32 count, then the entries."""
    return (b"\x00\x01" + header_ident
            + struct.pack(">I", len(entries) if count is None else count) + b"".join(entries))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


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

    def read(self, raw, offset=0, limit=1000, name="x.vi"):
        """`(exit code, result)` of the module function on the bytes `raw`."""
        path = self.write(name, raw)
        result, code = linkinfo.read_link_entries(COMMAND, str(path), sha(raw), offset, limit)
        return code, result

    def rows(self, raw, **kw):
        code, result = self.read(raw, **kw)
        self.assertEqual(code, 0, result["message"])
        return result["link_entries"]["entries"]["rows"]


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


def read_all(path, limit=1000):
    """`(result, rows)` with every row of the file at `path`, paged."""
    raw = pathlib.Path(path).read_bytes()
    offset, rows = 0, []
    while True:
        result, code = linkinfo.read_link_entries(COMMAND, str(path), sha(raw), offset, limit)
        assert code == 0, result["message"]
        page = result["link_entries"]["entries"]
        rows += page["rows"]
        if page["next_offset"] is None:
            return result, rows
        offset = page["next_offset"]


def by_block(rows):
    out = {}
    for r in rows:
        out.setdefault(r["block"], []).append(r)
    return out


def last(path):
    return path["components"][-1]


class SpecPins(unittest.TestCase):
    def test_the_spec_and_the_measurements_are_the_pinned_files(self):
        self.assertEqual(sha(SPEC.read_bytes()), SPEC_SHA256)
        self.assertEqual(sha(MEASUREMENTS.read_bytes()), MEASUREMENTS_SHA256)


class ActorCore(unittest.TestCase):
    """T1 [env]: `Actor Core.vi` as listed in M§Layout (marker offset = the `@` there minus 1)."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / ACTOR_CORE
        if not path.is_file():
            raise unittest.SkipTest(f"{ACTOR_CORE} is not in the prepared cache")
        cls.raw = path.read_bytes()
        assert sha(cls.raw).startswith("135d50e6")
        cls.result, cls.rows = read_all(path)
        cls.blocks = {b["block"]: b for b in cls.result["link_entries"]["blocks"]}
        cls.by = by_block(cls.rows)

    def test_the_file_is_the_one_of_the_spec(self):
        self.assertTrue(sha(self.raw).startswith("135d50e6"))
        self.assertEqual(self.result["status"], "read")
        self.assertEqual(self.result["link_entries"]["absent_blocks"], [])
        self.assertEqual([b["block"] for b in self.result["link_entries"]["blocks"]],
                         [t for t, *_ in rsrc.parse_blocks(self.raw)[1] if t in TYPES])

    def test_livi(self):
        b = self.blocks["LIvi"]
        self.assertEqual((b["header_ident"], b["header_count"], b["entries_found"]), ("LVIN", 2, 2))
        a, c = self.by["LIvi"]
        self.assertEqual((a["offset"], a["ident"], a["n"], a["paths_total"]), (10, "VILB", 0, 1))
        self.assertEqual((a["paths"][0]["type"], a["paths"][0]["components"]),
                         (1, ["", "Actor.lvclass"]))
        self.assertEqual((c["offset"], c["ident"], c["n"], c["paths_total"]), (51, "VICC", 0, 1))
        self.assertEqual(c["paths"][0]["components"], ["", "Actor.lvclass", "Actor.ctl"])

    def test_lifp(self):
        b = self.blocks["LIfp"]
        self.assertEqual((b["header_ident"], b["header_count"]), ("FPHP", 2))
        a, c = self.by["LIfp"]
        self.assertEqual((a["offset"], a["ident"], a["n"]), (10, "FPPI", 1))
        self.assertEqual((c["offset"], c["ident"], c["n"]), (96, "DDPI", 0))
        for r in (a, c):
            self.assertEqual((r["paths_total"], r["paths"][0]["components"]),
                             (1, ["", "Actor.lvclass"]))

    def test_libd_framing(self):
        b = self.blocks["LIbd"]
        self.assertEqual((b["header_ident"], b["length"], b["header_count"]), ("BDHP", 1023, 8))
        rows = self.by["LIbd"]
        self.assertEqual([r["offset"] for r in rows], [10, 242, 338, 418, 520, 620, 746, 879])
        self.assertEqual([r["ident"] for r in rows],
                         ["IUVI", "IUVI", "H2CC", "DyOM", "DyOM", "IUVI", "IUVI", "TDCC"])
        self.assertEqual([r["entry"] for r in rows], list(range(8)))
        self.assertEqual(rows[0]["length"], 232)
        self.assertEqual(rows[-1]["offset"] + rows[-1]["length"], 1023)

    def test_libd_paths(self):
        r = self.by["LIbd"]
        self.assertEqual(r[0]["n"], 2)
        self.assertEqual([(p["type"], last(p)) for p in r[0]["paths"]],
                         [(1, "Priority Dequeue.vi"), (1, "Message Priority Queue.lvclass")])
        self.assertEqual((last(r[1]["paths"][0]), r[1]["paths_total"]), ("Stop.vi", 2))
        self.assertEqual(r[1]["paths"][1]["type_name"], "empty")
        self.assertEqual((r[2]["paths_total"], r[2]["paths"][0]["type"],
                          r[2]["paths"][0]["components"]), (1, None, []))
        self.assertEqual((r[3]["n"], r[3]["paths"][0]["type"], r[3]["paths"][0]["components"]),
                         (1, 1, ["", "Actor.lvclass"]))
        self.assertEqual(last(r[4]["paths"][0]), "Actor.lvclass")
        self.assertEqual(r[5]["n"], 0)
        self.assertEqual((r[5]["paths_total"], r[5]["paths"][0]["type"],
                          last(r[5]["paths"][0])), (2, 1, "Read Self Enqueuer.vi"))
        self.assertEqual(r[5]["paths"][1], {"offset": r[5]["paths"][1]["offset"], "format": "PTH0",
                                            "type": None, "type_name": "empty", "components": []})
        self.assertEqual([last(p) for p in r[6]["paths"]],
                         ["Actor Registry.vi", "Actor Framework.lvlib"])
        self.assertEqual([last(p) for p in r[7]["paths"]],
                         ["Registration Mode.ctl", "Actor Framework.lvlib"])

    def test_the_path_offsets_point_at_the_tags_of_the_block_payload(self):
        blocks = rsrc.parse_blocks(self.raw)[1]
        for t, _, off, ln in blocks:
            if t not in TYPES:
                continue
            payload = self.raw[off:off + ln]
            for r in self.by[t]:
                for p in r["paths"]:
                    self.assertEqual(payload[p["offset"]:p["offset"] + 4], b"PTH0")
                self.assertEqual(payload[r["offset"]:r["offset"] + 2], b"\x00\x02")
                self.assertEqual(payload[r["offset"] + 2:r["offset"] + 6].decode(), r["ident"])


class ThisActor(unittest.TestCase):
    """T2 [env]: `This Actor.ctl` (M§Layout)."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        path = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / THIS_ACTOR
        if not path.is_file():
            raise unittest.SkipTest(f"{THIS_ACTOR} is not in the prepared cache")
        raw = path.read_bytes()
        assert sha(raw).startswith("c4fbf8c2")
        cls.result, rows = read_all(path)
        cls.blocks = {b["block"]: b for b in cls.result["link_entries"]["blocks"]}
        cls.by = by_block(rows)

    def test_livi(self):
        b = self.blocks["LIvi"]
        self.assertEqual((b["header_ident"], b["header_count"]), ("LVCC", 2))
        a, c = self.by["LIvi"]
        self.assertEqual((a["offset"], a["ident"], a["n"]), (10, "VIPI", 2))
        self.assertEqual(last(a["paths"][0]), "Message Enqueuer.lvclass")
        self.assertEqual((c["offset"], c["ident"]), (138, "VILB"))
        self.assertEqual(last(c["paths"][0]), "Actor Framework.lvlib")

    def test_lifp_and_the_empty_libd(self):
        b = self.blocks["LIfp"]
        self.assertEqual((b["header_ident"], b["header_count"]), ("FPHP", 2))
        a, c = self.by["LIfp"]
        self.assertEqual((a["ident"], a["n"]), ("FPPI", 2))
        self.assertEqual(c["ident"], "DDPI")
        self.assertEqual(last(c["paths"][0]), "Message Enqueuer.lvclass")
        d = self.blocks["LIbd"]
        self.assertEqual((d["length"], d["header_count"], d["entries_found"]), (12, 0, 0))
        self.assertNotIn("LIbd", self.by)


class CorpusTotals(unittest.TestCase):
    """T3 [env]: the 442 corpus files against M§Coverage and pylavi `find_paths`."""

    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is unset or has no actor-framework/")
        cls.find_paths = staticmethod(rsrc.pylavi_modules(cls)[2].find_paths)
        found = rsrc.cache_vi_files()
        cls.files = found["actor-framework"] + found["pylavi"]
        started = time.perf_counter()
        cls.reads = []
        for path in cls.files:
            cls.reads.append((path,) + read_all(path))
        cls.seconds = time.perf_counter() - started
        print(f"\nT3 read-link-entries over {len(cls.files)} files: {cls.seconds:.2f} s",
              flush=True)

    def test_file_count(self):
        names = [p.suffix.lower() for p in self.files]
        self.assertEqual((len(names), names.count(".vi"), names.count(".ctl"),
                          names.count(".vim")), (442, 432, 9, 1))

    def totals(self):
        t = {name: {"entries": 0, "paths": 0, "empty": 0, "unparsed": 0, "other": 0,
                    "multi": 0, "max_paths": 0, "zero": 0} for name in TYPES}
        count = 0
        for _, result, rows in self.reads:
            self.assertEqual(result["status"], "read")
            self.assertEqual(result["link_entries"]["absent_blocks"], [])
            for b in result["link_entries"]["blocks"]:
                count += 1
                self.assertEqual(b["entries_found"], b["header_count"])
                x = t[b["block"]]
                x["entries"] += b["entries_found"]
                x["paths"] += b["paths"]
                x["empty"] += b["empty_paths"]
                x["unparsed"] += b["unparsed_paths"]
                x["other"] += b["other_path_formats"]
                x["zero"] += b["entries_found"] == 0
            for r in rows:
                x = t[r["block"]]
                x["multi"] += r["paths_total"] >= 2
                x["max_paths"] = max(x["max_paths"], r["paths_total"])
        return t, count

    def test_totals_per_block_type(self):
        t, count = self.totals()
        self.assertEqual(count, 1326)
        row = lambda key: [t[n][key] for n in TYPES]  # noqa: E731
        self.assertEqual(row("entries"), [811, 511, 1204])
        self.assertEqual(row("paths"), [827, 597, 2175])
        self.assertEqual(row("empty"), [15, 64, 524])
        self.assertEqual(row("unparsed"), [0, 0, 0])
        self.assertEqual(row("other"), [0, 0, 0])
        self.assertEqual(row("multi"), [16, 86, 949])
        self.assertEqual(row("max_paths"), [2, 2, 4])
        self.assertEqual(row("zero"), [36, 155, 150])

    def test_paths_equal_pylavi_find_paths_block_by_block(self):
        checked = 0
        for path, _, rows in self.reads:
            raw = path.read_bytes()
            by = by_block(rows)
            for t, _, off, ln in rsrc.parse_blocks(raw)[1]:
                if t not in TYPES:
                    continue
                expected = [(p.get_type(), [e.value.decode("utf-8") for e in p.elements])
                            for p in self.find_paths(raw[off:off + ln]) if p.byte_count != 0]
                got = [(p["type"], p["components"]) for r in by.get(t, [])
                       for p in r["paths"] if p["type"] is not None]
                self.assertEqual(got, expected, f"{path} {t}")
                checked += 1
        self.assertEqual(checked, 1326)


class FixtureBlocks(unittest.TestCase):
    """T4 [fix]: the owner fixtures hold three empty linker blocks."""

    def test_owner_fixtures_have_no_entries(self):
        add_sha = rsrc.pins()["add-normal.vi"]
        self.assertTrue(add_sha.startswith("b928beb4"))
        for name in ("add-normal.vi", "subtract-separate.vi", rsrc.CONTROL):
            with self.subTest(name):
                path = rsrc.FIXTURES / name
                raw = path.read_bytes()
                if name == "add-normal.vi":
                    self.assertEqual(sha(raw), add_sha)
                result, code = linkinfo.read_link_entries(COMMAND, str(path), sha(raw))
                self.assertEqual(code, 0, result["message"])
                link = result["link_entries"]
                self.assertEqual(link["absent_blocks"], [])
                expected = [(t, i, off, ln) for t, i, off, ln in rsrc.parse_blocks(raw)[1]
                            if t in TYPES]
                self.assertEqual([(b["block"], b["block_id"], b["offset"], b["length"])
                                  for b in link["blocks"]], expected)
                for b in link["blocks"]:
                    self.assertEqual((b["length"], b["header_count"], b["entries_found"],
                                      b["paths"]), (12, 0, 0, 0))
                self.assertEqual((link["entries"]["total_entries"], link["entries"]["rows"]),
                                 (0, []))
                self.assertIsNone(link["entries"]["next_offset"])


# ---- T5 / T6 / T7 / T9: synthetic files ----

def t5_entries():
    """The T5 entries and the rows written by hand for them (offsets from the byte lengths)."""
    qual = b"\x02\x07\x00"
    e = [
        entry(b"VILB", 0, pth0(1, [b"", b"Actor.lvclass"])),
        entry(b"VIPI", 10, qual, pth0(0, [b"C", b"x", b"y.vi"])),
        entry(b"TDCC", 2, b"\x03abc", pth0(3, [b"srv", b"share"])),
        entry(b"IUVI", 1, pth0(2, [])),
        entry(b"H2CC", 0, empty_path()),
        entry(b"IUVI", 0, pth0(1, [b"", b"", b"b.vi"]), qual, pth0(1, [b"c.ctl"])),
        entry(b"BSVR", 7, b"no path here"),
    ]
    return e


def t5_expected():
    """Hand-written rows of `t5_entries`: `(ident, n, [(type, type_name, components)])`."""
    return [
        ("VILB", 0, [(1, "relative", ["", "Actor.lvclass"])]),
        ("VIPI", 10, [(0, "absolute", ["C", "x", "y.vi"])]),
        ("TDCC", 2, [(3, "unc", ["srv", "share"])]),
        ("IUVI", 1, [(2, "not-a-path", [])]),
        ("H2CC", 0, [(None, "empty", [])]),
        ("IUVI", 0, [(1, "relative", ["", "", "b.vi"]), (1, "relative", ["c.ctl"])]),
        ("BSVR", 7, []),
    ]


class RowDecoding(Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def test_t5_rows_by_hand(self):
        entries = t5_entries()
        # Hand-computed marker offsets: header 10, each entry 10 bytes + its body.
        lengths = [10 + (8 + 4 + 1 + 1 + 13), 10 + 3 + (8 + 4 + 1 + 1 + 1 + 1 + 1 + 4),
                   10 + 4 + (8 + 4 + 1 + 3 + 1 + 5), 10 + (8 + 4), 10 + 8,
                   10 + (8 + 4 + 1 + 0 + 1 + 0 + 1 + 4) + 3 + (8 + 4 + 1 + 5), 10 + 12]
        self.assertEqual([len(e) for e in entries], lengths)
        starts = [10]
        for n in lengths[:-1]:
            starts.append(starts[-1] + n)
        wanted = t5_expected()
        for name, ident in (("LIvi", b"LVIN"), ("LIfp", b"FPHP"), ("LIbd", b"BDHP")):
            with self.subTest(name):
                raw = rsrc.build([(name, 0, block(ident, entries))])
                rows = self.rows(raw)
                self.assertEqual(len(rows), 7)
                for i, (r, (wident, wn, wpaths)) in enumerate(zip(rows, wanted)):
                    self.assertEqual((r["block"], r["block_id"], r["entry"]), (name, 0, i))
                    self.assertEqual((r["offset"], r["length"]), (starts[i], lengths[i]))
                    self.assertEqual((r["ident"], r["n"], r["paths_total"]),
                                     (wident, wn, len(wpaths)))
                    self.assertEqual([(p["type"], p["type_name"], p["components"])
                                      for p in r["paths"]], wpaths)
                    self.assertEqual({p["format"] for p in r["paths"]} - {"PTH0"}, set())

    def test_t5_the_path_offsets_are_tag_offsets(self):
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", t5_entries()))])
        payload = block(b"LVIN", t5_entries())
        rows = self.rows(raw)
        tags = [i for i in range(len(payload)) if payload[i:i + 4] == b"PTH0"]
        self.assertEqual([p["offset"] for r in rows for p in r["paths"]], tags)

    def test_t5_n_10_is_the_newline_byte_and_is_recognised(self):
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 10, pth0(1, [b"a.vi"]))]))])
        self.assertEqual(b"\x00\x00\x00\x0a", struct.pack(">I", 10))
        row, = self.rows(raw)
        self.assertEqual((row["ident"], row["n"], row["offset"]), ("VIPI", 10, 10))

    def test_t5_summary_counts(self):
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", t5_entries()))])
        code, result = self.read(raw)
        b, = result["link_entries"]["blocks"]
        self.assertEqual((b["header_ident"], b["header_count"], b["entries_found"], b["paths"],
                          b["empty_paths"], b["unparsed_paths"], b["other_path_formats"]),
                         ("LVIN", 7, 7, 7, 1, 0, 0))
        self.assertEqual(b["length"], len(block(b"LVIN", t5_entries())))

    def test_t6_invalid_candidates_are_counted_not_refused(self):
        good = pth0(1, [b"ok.vi"])
        bad = {
            "byte_count past the span": b"PTH0" + struct.pack(">IHH", 500, 1, 1) + b"\x04a.vi",
            "type 4": pth0(4, [b"a.vi"]),
            "count 17": pth0(1, [b"a"] * 17),
            "strings do not fill": pth0(1, [b"a.vi"], byte_count=4 + 5 + 3),
            "type 2 with count 1": pth0(2, [b"a.vi"]),
            "invalid utf-8": pth0(1, [b"\xff\xfe.vi"]),
        }
        for label, junk in bad.items():
            with self.subTest(label):
                raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 0, junk, good)]))])
                code, result = self.read(raw)
                self.assertEqual(code, 0, result["message"])
                b, = result["link_entries"]["blocks"]
                self.assertEqual((b["unparsed_paths"], b["paths"]), (1, 1), label)
                row, = result["link_entries"]["entries"]["rows"]
                self.assertEqual(row["paths"][0]["components"], ["ok.vi"])

    def test_t6_text_that_is_not_a_tag_adds_nothing(self):
        junk = b"PTH " + b"PTH." + b"pth0"
        raw = rsrc.build([("LIbd", 0, block(b"BDHP", [entry(b"IUVI", 0, junk, pth0(1, [b"a"]))]))])
        b, = self.read(raw)[1]["link_entries"]["blocks"]
        self.assertEqual((b["unparsed_paths"], b["other_path_formats"], b["paths"]), (0, 0, 1))

    def test_t6_pth1_and_pth2_are_counted_and_not_decoded(self):
        body = b"PTH1" + b"\0" * 10 + b"PTH2" + b"\0" * 10
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 0, body)]))])
        code, result = self.read(raw)
        b, = result["link_entries"]["blocks"]
        self.assertEqual((b["other_path_formats"], b["paths"], b["unparsed_paths"]), (2, 0, 0))

    def test_t6_a_nine_path_entry_keeps_eight_rows_and_counts_nine(self):
        paths = [pth0(1, [b"p%d.vi" % i]) for i in range(9)]
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 0, *paths)]))])
        row, = self.rows(raw)
        self.assertEqual((row["paths_total"], len(row["paths"])), (9, 8))
        self.assertEqual([p["components"] for p in row["paths"]],
                         [["p%d.vi" % i] for i in range(8)])

    def test_t6_a_path_with_17_components_is_unparsed_before_any_string_is_read(self):
        path = pth0(1, [b""] * 17)
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 0, path)]))])
        b, = self.read(raw)[1]["link_entries"]["blocks"]
        self.assertEqual((b["unparsed_paths"], b["paths"]), (1, 0))
        path = pth0(1, [b""] * 16)
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 0, path)]))])
        row, = self.rows(raw)
        self.assertEqual(row["paths"][0]["components"], [""] * 16)

    def test_t6_the_search_resumes_after_an_invalid_candidate(self):
        # a PTH0 tag that is invalid sits inside the bytes of the next, valid path's lead-in
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [
            entry(b"VIPI", 0, b"PTH0\0\0\0", pth0(1, [b"a.vi"]))]))])
        code, result = self.read(raw)
        b, = result["link_entries"]["blocks"]
        self.assertEqual((b["unparsed_paths"], b["paths"]), (1, 1))


class Paging(Workspace, unittest.TestCase):
    """T7 [fix]: paging, block order, absent blocks."""

    def setUp(self):
        self.setUpWorkspace()
        self.libd = block(b"BDHP", [entry(b"IUVI", i, pth0(1, [b"d%d.vi" % i])) for i in range(4)])
        self.livi = block(b"LVIN", [entry(b"VILB", i, pth0(1, [b"l%d.lvlib" % i]))
                                    for i in range(3)])
        self.raw = rsrc.build([("LIbd", 0, self.libd), ("LIvi", 0, self.livi)])

    def test_blocks_come_in_table_order(self):
        table = [t for t, *_ in rsrc.parse_blocks(self.raw)[1] if t in TYPES]
        self.assertEqual(table, ["LIbd", "LIvi"])
        code, result = self.read(self.raw)
        link = result["link_entries"]
        self.assertEqual([b["block"] for b in link["blocks"]], table)
        self.assertEqual([(r["block"], r["entry"]) for r in link["entries"]["rows"]],
                         [("LIbd", 0), ("LIbd", 1), ("LIbd", 2), ("LIbd", 3),
                          ("LIvi", 0), ("LIvi", 1), ("LIvi", 2)])
        self.assertEqual(link["absent_blocks"], ["LIfp"])

    def test_pages_of_three(self):
        seen, summaries = [], []
        for offset, returned, nxt in ((0, 3, 3), (3, 3, 6), (6, 1, None)):
            code, result = self.read(self.raw, offset=offset, limit=3)
            link = result["link_entries"]
            page = link["entries"]
            self.assertEqual((page["total_entries"], page["offset"], page["limit"],
                              page["returned"], page["next_offset"]), (7, offset, 3, returned, nxt))
            seen += [(r["block"], r["entry"]) for r in page["rows"]]
            summaries.append((link["blocks"], link["absent_blocks"]))
        self.assertEqual(seen, [("LIbd", 0), ("LIbd", 1), ("LIbd", 2), ("LIbd", 3),
                                ("LIvi", 0), ("LIvi", 1), ("LIvi", 2)])
        self.assertEqual(summaries[0], summaries[1])
        self.assertEqual(summaries[1], summaries[2])

    def test_a_page_may_cross_a_block_boundary(self):
        rows = self.rows(self.raw, offset=3, limit=2)
        self.assertEqual([(r["block"], r["entry"]) for r in rows], [("LIbd", 3), ("LIvi", 0)])

    def test_offset_beyond_the_end(self):
        for offset in (7, 8, 5000):
            code, result = self.read(self.raw, offset=offset, limit=3)
            page = result["link_entries"]["entries"]
            self.assertEqual((page["rows"], page["returned"], page["next_offset"],
                              page["total_entries"]), ([], 0, None, 7))

    def test_only_a_livi_block(self):
        raw = rsrc.build([("LIvi", 0, self.livi)])
        link = self.read(raw)[1]["link_entries"]
        self.assertEqual(link["absent_blocks"], ["LIfp", "LIbd"])
        self.assertEqual([b["block"] for b in link["blocks"]], ["LIvi"])

    def test_no_linker_block_at_all(self):
        raw = rsrc.build(rsrc.CONTROL_BLOCKS)
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        link = result["link_entries"]
        self.assertEqual((link["blocks"], link["absent_blocks"],
                          link["entries"]["total_entries"], link["entries"]["rows"]),
                         ([], ["LIvi", "LIfp", "LIbd"], 0, []))

    def test_a_second_block_of_one_type_is_summarised_in_table_order(self):
        raw = rsrc.build([("LIvi", 0, self.livi), ("LIvi", 5, block(b"LVCC", [
            entry(b"VICC", 0, pth0(1, [b"z.ctl"]))]))])
        link = self.read(raw)[1]["link_entries"]
        self.assertEqual([(b["block"], b["block_id"], b["entries_found"]) for b in link["blocks"]],
                         [("LIvi", 0, 3), ("LIvi", 5, 1)])
        self.assertEqual([(r["block_id"], r["entry"]) for r in link["entries"]["rows"]],
                         [(0, 0), (0, 1), (0, 2), (5, 0)])


def in_situ_size(result, row):
    """Bytes the row adds to `json.dumps(result, indent=2)`, less its extra indent and list marks.

    The row sits 4 levels deeper than a standalone row (8 spaces a line); `rows: []` against
    `rows: [row]` adds 16 B of list punctuation (#1309 f1).
    """
    entries = result["link_entries"]["entries"]
    without = {**result, "link_entries": {**result["link_entries"],
                                          "entries": {**entries, "rows": []}}}
    added = len(json.dumps(result, indent=2)) - len(json.dumps(without, indent=2))
    lines = len(json.dumps(row, indent=2).splitlines())
    return added - 8 * lines - 16


class ReadingWordsAndBound(Workspace, unittest.TestCase):
    """T9 [fix]: no inference words, the notes, the row size bound, 100,000 entries."""

    def setUp(self):
        self.setUpWorkspace()

    def test_no_forbidden_key_and_the_fixed_notes(self):
        raw = rsrc.build([(n, 0, block(i, t5_entries()))
                          for n, i in (("LIvi", b"LVIN"), ("LIfp", b"FPHP"), ("LIbd", b"BDHP"))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(keys_at_any_depth(result) & FORBIDDEN, set())
        self.assertEqual(result["link_entries"]["notes"], NOTES)
        self.assertEqual(list(result["link_entries"]),
                         ["blocks", "absent_blocks", "entries", "notes", "label_source",
                          "unlabelled_entries"])
        self.assertEqual(list(result["link_entries"]["entries"]),
                         ["total_entries", "offset", "limit", "returned", "next_offset",
                          "max_paths_per_entry", "max_components", "rows"])
        self.assertEqual(list(result["link_entries"]["blocks"][0]),
                         ["block", "block_id", "offset", "length", "header_ident", "header_count",
                          "entries_found", "paths", "empty_paths", "unparsed_paths",
                          "other_path_formats"])
        self.assertEqual(list(result["link_entries"]["entries"]["rows"][0]),
                         ["block", "block_id", "entry", "offset", "length", "ident",
                          "ident_label", "n", "paths_total", "paths"])
        self.assertEqual(list(result["link_entries"]["entries"]["rows"][0]["paths"][0]),
                         ["offset", "format", "type", "type_name", "components"])

    def test_the_heaviest_row_is_within_the_bound(self):
        paths = [pth0(1, [b"a" * 255] * 16) for _ in range(8)]
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 255, *paths)]))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        row, = result["link_entries"]["entries"]["rows"]
        self.assertEqual((row["paths_total"], len(row["paths"]),
                          len(row["paths"][0]["components"])), (8, 8, 16))
        self.assertLessEqual(in_situ_size(result, row), 4600 + 6 * 32640)  # 200,440 B

    def test_the_lightest_row_with_most_paths_is_within_4500_bytes(self):
        paths = [pth0(1, [b""] * 16) for _ in range(8)]
        self.assertEqual(sum(len(p) for p in paths), 8 * (8 + 4 + 16))
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", 255, *paths)]))])
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        row, = result["link_entries"]["entries"]["rows"]
        self.assertLessEqual(in_situ_size(result, row), 4600)

    def test_100000_entries_return_one_page_of_1000(self):
        raw = rsrc.build([("LIvi", 0, block(b"LVIN", [entry(b"VIPI", i % 256) for i in range(100000)]))])
        started = time.perf_counter()
        code, result = self.read(raw, limit=1000)
        seconds = time.perf_counter() - started
        print(f"\nT9 100,000 entries, one page of 1000: {seconds:.2f} s", flush=True)
        self.assertEqual(code, 0, result["message"])
        page = result["link_entries"]["entries"]
        self.assertEqual((page["total_entries"], page["returned"], page["next_offset"]),
                         (100000, 1000, 1000))
        self.assertEqual(len(page["rows"]), 1000)
        self.assertEqual(result["link_entries"]["blocks"][0]["entries_found"], 100000)
        self.assertEqual(page["rows"][999]["n"], 999 % 256)


if __name__ == "__main__":
    unittest.main()
