"""`read-link-entries` on save versions below 14 (defect D1 of docs/research/0330-heldout-check.md).

Expected values come from the rule and the test values of that document and from the hand-built
bytes below, never from the command's own output.
"""
import struct
import unittest
import zipfile

import read_support as rs
import rsrc_support as rsrc
import test_read_link_entries_cases as lc

ARCHIVE = "Documentation/Test Plan/Test Harness Master.zip"
# sha256 prefix: {block: (count offset, entry marker offsets)}, payload offsets (0330 D1).
MEMBERS = {
    "b4b9ea28a808": {"LIvi": (40, [44, 209, 395, 573]),
                     "LIfp": (40, [44, 224, 404, 676, 864, 984, 1104]), "LIbd": (40, [])},
    "a5f201221673": {"LIvi": (76, [80, 142, 305, 491]),
                     "LIfp": (76, [80, 260, 440, 712, 864]), "LIbd": (76, [])},
    "564a04581063": {"LIvi": (36, [40, 205]), "LIfp": (36, [40, 220, 400]), "LIbd": (36, [])},
    "222940e10e56": {"LIvi": (42, [46, 209, 395]),
                     "LIfp": (42, [46, 224, 404, 676, 796]), "LIbd": (42, [])},
}
V13, V14 = 0x13008000, 0x14008000
EMPTY_13 = b"\x00\x01LVIN\x05ab.vi\x00\x00\x00\x00\x00\x00\x00\x03"


def named(name, entries, pad, count=None, extra=0):
    """The layout below 14.0: u16 1, ident, Pascal name, pad, u16 N, 2N bytes, u32 count."""
    return (b"\x00\x01LVIN" + bytes([len(name)]) + name + pad
            + struct.pack(">H", extra) + b"\0\0" * extra
            + struct.pack(">I", len(entries) if count is None else count)
            + b"".join(entries) + b"\x00\x03")


def vi(payload, version=V13):
    blocks = [] if version is None else [("LVSR", 0, rsrc.version_payload(version))]
    return rsrc.build(blocks + [("LIvi", 0, payload)])


class NamedHeader(lc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def summary(self, raw):
        code, result = self.read(raw)
        self.assertEqual(code, 0, result["message"])
        return result["link_entries"]["blocks"][0]

    def assert_refused(self, raw, reason):
        code, result = self.read(raw)
        self.assertEqual((code, result["reason"], result["link_entries"]), (2, reason, None))

    def test_the_count_after_an_even_name_end(self):
        got = self.summary(vi(EMPTY_13))
        self.assertEqual((got["header_ident"], got["header_count"], got["entries_found"]),
                         ("LVIN", 0, 0))

    def test_entries_after_a_padded_name(self):
        path = lc.pth0(1, [b"x.ctl"])
        entries = [lc.entry(b"TDCC", 7, path), lc.entry(b"VIVI", 8, path)]
        rows = self.rows(vi(named(b"abc.vi", entries, b"\0")))
        self.assertEqual([(r["offset"], r["length"], r["ident"], r["n"]) for r in rows],
                         [(20, 28, "TDCC", 7), (48, 30, "VIVI", 8)])
        self.assertEqual([p["components"] for r in rows for p in r["paths"]], [["x.ctl"]] * 2)

    def test_a_count_that_differs_from_the_markers_is_refused(self):
        self.assert_refused(vi(named(b"ab.vi", [lc.entry(b"TDCC", 0)], b"", count=2)),
                            "linkinfo-count-mismatch")

    def test_a_u16_list_before_the_count_is_refused(self):
        self.assert_refused(vi(named(b"ab.vi", [], b"", extra=1)), "linkinfo-header")

    def test_a_name_past_the_end_of_the_block_is_refused(self):
        self.assert_refused(vi(b"\x00\x01LVIN\x1fProto"), "linkinfo-header")
        self.assert_refused(vi(EMPTY_13[:16]), "linkinfo-header")

    def test_the_layout_follows_the_lvsr_version(self):
        self.assert_refused(vi(EMPTY_13, V14), "linkinfo-count-mismatch")
        self.assert_refused(vi(EMPTY_13, None), "linkinfo-count-mismatch")
        blocks = [("vers", 0, rsrc.version_payload(V14)), ("LVSR", 0, rsrc.version_payload(V13))]
        self.summary(rsrc.build(blocks + [("LIvi", 0, EMPTY_13)]))


class CorpusNamedHeader(lc.Workspace, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = rs.cache_root()
        if root is None:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set: the corpus is needed")
        with zipfile.ZipFile(root / ARCHIVE) as archive:
            cls.files = {}
            for info in archive.infolist():
                raw = archive.read(info)
                prefix = lc.sha(raw)[:12]
                if prefix in MEMBERS:
                    cls.files[prefix] = raw

    def setUp(self):
        self.setUpWorkspace()

    def test_counts_and_entry_offsets_of_the_four_files(self):
        self.assertEqual(sorted(self.files), sorted(MEMBERS))
        entries = paths = 0
        for prefix, expected in MEMBERS.items():
            raw = self.files[prefix]
            payload = {t: raw[off:off + length] for t, _, off, length in rsrc.parse_blocks(raw)[1]}
            code, result = self.read(raw)
            self.assertEqual(code, 0, result["message"])
            got = result["link_entries"]
            for block in got["blocks"]:
                at, marks = expected[block["block"]]
                self.assertEqual(struct.unpack_from(">I", payload[block["block"]], at)[0],
                                 len(marks))
                self.assertEqual((block["header_count"], block["entries_found"],
                                  block["unparsed_paths"]), (len(marks), len(marks), 0))
                self.assertEqual([r["offset"] for r in got["entries"]["rows"]
                                  if r["block"] == block["block"]], marks)
                paths += block["paths"]
            entries += got["entries"]["total_entries"]
        self.assertEqual((entries, paths), (33, 37))
