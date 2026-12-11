"""V7 and V8: refusal controls and check order of `read-rsrc-inventory` (spec 0259).

[fix] tests on synthetic bytes built by `rsrc_support.build`; nothing here needs the cache,
and none skips except the symlink method where `os.symlink` is unsupported.
"""
import contextlib
import hashlib
import io
import json
import os
import struct
import time
import unittest
from unittest import mock

import rsrc_support as su
import read_support as rs

from lvagent import cli

WRONG = "0" * 64


def patch(raw, pos, value, fmt=">I"):
    return raw[:pos] + struct.pack(fmt, value) + raw[pos + struct.calcsize(fmt):]


def both_headers(raw, pos, value, fmt=">I"):
    """Patch a header field in the file header and in its copy at the metadata offset."""
    meta_off = struct.unpack(">I", raw[16:20])[0]
    return patch(patch(raw, pos, value, fmt), meta_off + pos, value, fmt)


def u32(raw, pos):
    return struct.unpack(">I", raw[pos:pos + 4])[0]


class Refusals(su.RsrcWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw, self.lay = su.build(su.CONTROL_BLOCKS, with_layout=True)

    def refuse(self, name, raw, reason, code=2):
        path = self.write(name + ".vi", raw)
        result = self.run_rsrc(path, code=code, reason=reason, status="refused")
        self.assertIsNone(result["rsrc"], name)
        self.assertNotEqual(result["reason"], "internal")
        self.assertEqual(result["family"], "rsrc-binary")
        self.assertEqual(os.listdir(self.scratch), [])
        return result

    def test_v7_valid_control_parses_with_the_blocks_as_built(self):
        path = self.write("control.vi", self.raw)
        result = self.run_rsrc(path, code=0, reason=None, status="read")
        built = su.grouped(su.CONTROL_BLOCKS)
        blocks = result["rsrc"]["blocks"]
        self.assertEqual([(b["type"], b["id"], b["length"]) for b in blocks],
                         [(t, i, len(p)) for t, i, p in built])
        for b, (_, _, payload) in zip(blocks, built):
            self.assertEqual(self.raw[b["offset"]:b["offset"] + b["length"]], payload)
            self.assertEqual(b["sha256"], su.sha256_bytes(payload))
        self.assertEqual(blocks, su.expected_blocks(self.raw))
        self.assertEqual(result["rsrc"]["container"]["trailing_bytes"], 0)

    def test_v7_trailing_bytes_and_names_offset_at_the_end_still_read(self):
        path = self.write("trail.vi", self.raw + b"\0" * 4)
        result = self.run_rsrc(path, code=0, reason=None, status="read")
        self.assertEqual(result["rsrc"]["container"]["trailing_bytes"], 4)
        meta_size = u32(self.raw, 20)
        same = patch(self.raw, self.lay.meta_off + 48, meta_size)
        self.run_rsrc(self.write("names-end.vi", same), code=0, reason=None, status="read")

    def test_v7_truncated(self):
        self.refuse("first-31-bytes", self.raw[:31], "rsrc-truncated")
        self.refuse("empty", b"", "rsrc-truncated")

    def test_v7_bad_magic(self):
        self.refuse("rsrx", b"RSRX" + self.raw[4:], "rsrc-bad-magic")
        self.refuse("bytes-4-5", self.raw[:4] + b"\x0d\x0d" + self.raw[6:], "rsrc-bad-magic")

    def test_v7_unknown_version(self):
        for version in (2, 4):
            self.refuse(f"version-{version}", patch(self.raw, 6, version, ">H"),
                        "rsrc-unknown-version")

    def test_v7_bounds(self):
        raw = self.raw
        self.refuse("data-off-36", both_headers(raw, 24, 36), "rsrc-bounds")
        self.refuse("data-size-plus-1", both_headers(raw, 28, u32(raw, 28) + 1), "rsrc-bounds")
        self.refuse("meta-off-plus-4", patch(raw, 16, u32(raw, 16) + 4), "rsrc-bounds")
        self.refuse("one-byte-short", raw[:-1], "rsrc-bounds")
        self.refuse("meta-size-60", both_headers(raw, 20, 60), "rsrc-bounds")
        copy = bytearray(raw)
        copy[self.lay.meta_off + 12] ^= 0x01
        self.refuse("second-header-differs", bytes(copy), "rsrc-bounds")

    def test_v7_data_size_not_a_multiple_of_4_alone(self):
        for pad in (1, 2, 3):
            raw = su.build(su.CONTROL_BLOCKS, data_pad=pad)
            self.assertEqual(u32(raw, 28) % 4, pad)
            self.assertEqual(u32(raw, 24) + u32(raw, 28), u32(raw, 16))
            self.refuse(f"data-size-mod4-{pad}", raw, "rsrc-bounds")

    def test_v7_table(self):
        raw, lay = self.raw, self.lay
        self.refuse("file-header-size-33", patch(raw, lay.meta_off + 40, 33), "rsrc-table")
        self.refuse("type-count-100000", patch(raw, lay.base, 100000), "rsrc-table")
        second = lay.type_entry(1) + 8
        self.refuse("offsets-not-increasing", patch(raw, second, u32(raw, lay.type_entry(0) + 8)),
                    "rsrc-table")
        meta_size = u32(raw, 20)
        self.refuse("table-starts-at-meta-size", patch(raw, lay.type_entry(0) + 8, meta_size - 52),
                    "rsrc-table")
        self.refuse("table-before-type-list", patch(raw, lay.type_entry(0) + 8, 0), "rsrc-table")
        self.refuse("names-off-beyond", patch(raw, lay.meta_off + 48, meta_size + 1), "rsrc-table")

    def test_v7_block_range(self):
        raw, lay = self.raw, self.lay
        entry = lay.meta_off + lay.tables[lay.types[0]] + 12
        self.assertEqual(entry, lay.base + 4 + 12 * len(lay.types) + 12)
        self.refuse("data-offset-far", patch(raw, entry, 0x00FFFF00), "rsrc-block-range")
        self.refuse("length-word-huge", patch(raw, 32, 0x7FFFFFF0), "rsrc-block-range")

    def test_v7_block_limit(self):
        blocks = [("TITL", i, b"x") for i in range(1025)]
        self.refuse("1025-blocks", su.build(blocks), "rsrc-block-limit")
        path = self.write("1024.vi", su.build(blocks[:1024]))
        result = self.run_rsrc(path, code=0, reason=None, status="read")
        self.assertEqual(result["rsrc"]["container"]["block_count"], 1024)

    def test_v7_file_too_large(self):
        path = self.work / "big.vi"
        with open(path, "wb") as f:
            f.truncate(16777217)
        result = self.run_rsrc(path, WRONG, code=2, reason="file-too-large", status="refused")
        self.assertEqual((result["size"], result["sha256"], result["rsrc"]), (16777217, None, None))
        with open(path, "wb") as f:
            f.truncate(16777216)
        result = self.run_rsrc(path, WRONG, code=2, reason="original-hash", status="refused")
        self.assertEqual(result["size"], 16777216)


class CheckOrder(su.RsrcWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = su.build(su.CONTROL_BLOCKS)

    def test_v8_hash_before_container_and_container_after_hash(self):
        short = self.raw[:20]
        path = self.write("short.vi", short)
        self.run_rsrc(path, WRONG, code=2, reason="original-hash", status="refused")
        self.run_rsrc(path, su.sha256_bytes(short).upper(), code=2, reason="rsrc-truncated",
                      status="refused")

    def test_v8_family_before_hash(self):
        cases = {"x.lvproj": ("lvproj", b"<Project/>"), "x.lvlib": ("lvlib", b"<Library/>"),
                 "x.lvclass": ("lvclass", b"<LVClass/>"), "x.vit": ("rsrc-binary", self.raw),
                 "x.exe": ("compiled", b"MZ\0\0"), "x.txt": ("unknown", b"text")}
        for name, (family, data) in cases.items():
            result = self.run_rsrc(self.write(name, data), WRONG, code=3,
                                   reason="unsupported-family", status="refused")
            self.assertEqual(result["family"], family, name)
            self.assertTrue(result["gap"], name)
            self.assertIsNone(result["rsrc"])
        for name in ("x.VI", "x.Vim", "x.CTL"):
            result = self.run_rsrc(self.write(name, self.raw), WRONG, code=2,
                                   reason="original-hash", status="refused")
            self.assertEqual(result["family"], "rsrc-binary")

    def test_v8_rsrc_magic_under_another_extension_is_unsupported_family(self):
        result = self.run_rsrc(self.write("magic.lvproj", self.raw), code=3,
                               reason="unsupported-family", status="refused")
        self.assertEqual(result["family"], "rsrc-binary")
        self.assertIn(".vi", result["gap"])

    def test_v8_not_rsrc_vi_is_refused_by_the_container_check(self):
        data = b"<xml/>" * 10
        self.run_rsrc(self.write("text.vi", data), code=2, reason="rsrc-bad-magic",
                      status="refused")

    def test_v8_missing_path_and_directory(self):
        for path in (self.work / "missing.vi", self.work):
            result = self.run_rsrc(path, WRONG, code=1, reason="path-not-regular-file",
                                   status="error")
            self.assertIsNone(result["sha256"])
            self.assertIsNone(result["family"])

    def test_v8_symlinks_are_refused_before_family_hash_and_read(self):
        target = self.write("target.vi", self.raw)
        proj = self.write("target.lvproj", b"<Project/>")
        links = {"to-vi-right-hash": (target, su.sha256_bytes(self.raw)),
                 "to-vi-wrong-hash": (target, WRONG),
                 "to-lvproj": (proj, su.sha256_bytes(b"<Project/>")),
                 "dangling": (self.work / "nowhere.vi", WRONG)}
        for name, (dest, sha) in links.items():
            link = self.work / (name + ".vi")
            try:
                os.symlink(dest, link)
            except (OSError, NotImplementedError, AttributeError):
                self.skipTest("os.symlink is not supported here")
            result = self.run_rsrc(link, sha, code=1, reason="path-not-regular-file",
                                   status="error")
            self.assertIsNone(result["sha256"], name)
            self.assertIsNone(result["family"], name)

    def test_v8_too_large_with_a_wrong_hash(self):
        path = self.work / "big.vi"
        with open(path, "wb") as f:
            f.truncate(16777217)
        self.run_rsrc(path, WRONG, code=2, reason="file-too-large", status="refused")


class BoundControls(su.RsrcWorkspace, unittest.TestCase):
    """V15 [fix] (spec 0262 `## Slice 5 corrections`): the block limit first and the overlap bound."""

    def setUp(self):
        self.setUpWorkspace()

    def test_v15_overlap_controls(self):
        for name, data, reason in su.overlap_controls():
            with self.subTest(name):
                path = self.write(name + ".vi", data)
                if reason is None:
                    self.run_rsrc(path, code=0, reason=None, status="read")
                else:
                    result = self.run_rsrc(path, code=2, reason=reason, status="refused")
                    self.assertIsNone(result["rsrc"])
                    self.assertEqual(result["family"], "rsrc-binary")

    def test_v15_the_overlap_check_comes_after_the_range_check(self):
        raw, lay = su.build(su.OVERLAP_BLOCKS, with_layout=True)
        entry = lay.meta_off + lay.tables["TITL"] + 12
        shared = su.patched(raw, entry + 20, su.u32_at(raw, entry))
        self.run_rsrc(self.write("shared.vi", shared), code=2, reason="rsrc-block-overlap",
                      status="refused")
        both = su.patched(shared, entry + 20, 0x00FFFF00)
        self.run_rsrc(self.write("range.vi", both), code=2, reason="rsrc-block-range",
                      status="refused")

    def test_v15_1025_blocks_with_a_later_bad_range_are_a_block_limit(self):
        result = self.run_rsrc(self.write("late.vi", su.late_bad_range_file()), code=2,
                               reason="rsrc-block-limit", status="refused")
        self.assertIn("1025", result["message"])

    def test_v15_a_file_with_shared_entries_is_refused_fast_and_no_payload_is_hashed(self):
        raw = su.c8_file()
        path = self.write("shared.vi", raw)
        sha = su.sha256_bytes(raw)
        out = io.StringIO()
        with su.empty_tmpdir(), mock.patch.object(hashlib, "sha256", wraps=hashlib.sha256) as spy, \
                contextlib.redirect_stdout(out):
            start = time.perf_counter()
            code = cli.main([su.COMMAND, str(path), "--expect-sha256", sha])
            elapsed = time.perf_counter() - start
        result = json.loads(out.getvalue())
        self.assertEqual((code, result["reason"], result["status"]),
                         (2, "rsrc-block-overlap", "refused"), result["message"])
        self.assertLess(elapsed, 5)
        self.assertEqual(spy.call_count, 1, "only the whole-file hash occurs")
        self.assertIsNone(result["rsrc"])


if __name__ == "__main__":
    unittest.main()
