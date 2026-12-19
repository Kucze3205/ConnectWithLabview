"""`read-type-list` refusals and the check order (slice 16: T11).

Expected reasons and exit codes come from spec `## Refusals` and `## Tests` (as slice 14); the files
are hand-built bytes (`test_read_type_list_cases` helpers, `rsrc_support.build`). Nothing here needs
`LABVIEW_ENVIRONMENT`; no test skips.
"""
import json
import os
import struct
import unittest
import zlib

import read_support as rs
import rsrc_support as rsrc
import test_read_type_list_cases as tc
from lvagent import heapread, rsrcread

COMMAND = tc.COMMAND
FIELDS = rs.FIELDS | {"type_list"}
WRONG = "0" * 64
GOOD_DATA = tc.vctp_data(tc.SMALL, [0, 1])
GOOD = tc.file_of(GOOD_DATA, tc.dthp(2, 1))


def with_blocks(*blocks):
    return rsrc.build(list(blocks))


class Refusals(tc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def cli(self, path, sha=None, *extra):
        if sha is None:
            sha = tc.sha(path.read_bytes())
        proc = rs.run_cli(COMMAND, str(path), "--expect-sha256", sha, *extra)
        result = json.loads(proc.stdout.decode("utf-8"))  # stdout is exactly one JSON object
        return proc.returncode, result

    def check(self, result):
        self.assertEqual(set(result), FIELDS)
        self.assertEqual(len(result), 17)
        self.assertIsNone(result["type_list"])
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (COMMAND, [], None))
        self.assertNotEqual(result["status"], "read")

    def refuse(self, name, raw, reason, code=2, *extra):
        got, result = self.cli(self.write(name, raw), None, *extra)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.check(result)
        self.assertEqual(result["status"], "refused")
        return result

    # ---- the slice 14 reasons ----

    def test_a_symlink_a_directory_and_a_missing_path(self):
        target = self.write("real.vi", GOOD)
        link = self.dir / "link.vi"
        os.symlink(target, link)
        directory = self.dir / "dir.vi"
        directory.mkdir()
        for path in (link, directory, self.dir / "missing.vi"):
            with self.subTest(path.name):
                code, result = self.cli(path, WRONG)
                self.assertEqual((code, result["reason"], result["status"]),
                                 (1, "path-not-regular-file", "error"))
                self.check(result)

    def test_a_file_one_byte_over_the_bound(self):
        path = self.dir / "big.vi"
        with open(path, "wb") as f:
            f.truncate(rsrcread.MAX_SIZE + 1)
        code, result = self.cli(path, WRONG)
        self.assertEqual((code, result["reason"], result["size"]),
                         (2, "file-too-large", rsrcread.MAX_SIZE + 1))
        self.check(result)

    def test_a_txt_file_is_an_unsupported_family(self):
        code, result = self.cli(self.write("notes.txt", GOOD))
        self.assertEqual((code, result["reason"], result["status"]),
                         (3, "unsupported-family", "refused"))
        self.check(result)
        self.assertIsNotNone(result["gap"])

    def test_a_wrong_expected_hash(self):
        path = self.write("x.vi", GOOD)
        code, result = self.cli(path, WRONG)
        self.assertEqual((code, result["reason"]), (2, "original-hash"))
        self.assertEqual(result["sha256"], tc.sha(GOOD))
        self.check(result)

    def test_an_rsrc_reason_bad_magic_and_a_truncated_container(self):
        self.assertEqual(self.refuse("magic.vi", b"XXXX" + GOOD[4:], "rsrc-bad-magic")["reason"],
                         "rsrc-bad-magic")
        got, result = self.cli(self.write("short.vi", GOOD[:40]))
        self.assertEqual(got, 2)
        self.assertTrue(result["reason"].startswith("rsrc-"), result["reason"])
        self.check(result)

    # ---- the heap reasons ----

    def test_no_vctp_block(self):
        result = self.refuse("novctp.vi", with_blocks(("DTHP", 0, tc.dthp(0))), "heap-block-missing")
        self.assertIn("VCTP", result["message"])

    def test_vctp_without_dthp(self):
        result = self.refuse("nodthp.vi", with_blocks(("VCTP", 0, tc.vctp_block(GOOD_DATA))),
                             "heap-block-missing")
        self.assertIn("DTHP", result["message"])

    def test_two_vctp_blocks(self):
        payload = tc.vctp_block(GOOD_DATA)
        result = self.refuse("two.vi", with_blocks(("VCTP", 0, payload), ("VCTP", 1, payload),
                                                   ("DTHP", 0, tc.dthp(0))),
                             "heap-block-ambiguous")
        self.assertIn("VCTP", result["message"])

    def test_two_dthp_blocks(self):
        result = self.refuse("twod.vi", with_blocks(("VCTP", 0, tc.vctp_block(GOOD_DATA)),
                                                    ("DTHP", 0, tc.dthp(0)),
                                                    ("DTHP", 1, tc.dthp(0))),
                             "heap-block-ambiguous")
        self.assertIn("DTHP", result["message"])

    def test_bad_zlib_and_a_declared_size_mismatch(self):
        bad = struct.pack(">I", 10) + b"not zlib data"
        self.refuse("zlib.vi", with_blocks(("VCTP", 0, bad), ("DTHP", 0, tc.dthp(0))),
                    "heap-decompression")
        for declared in (len(GOOD_DATA) - 1, len(GOOD_DATA) + 1):
            with self.subTest(declared=declared):
                payload = tc.vctp_block(GOOD_DATA, declared=declared)
                self.refuse(f"size{declared}.vi",
                            with_blocks(("VCTP", 0, payload), ("DTHP", 0, tc.dthp(0))),
                            "heap-decompression")

    def test_a_payload_under_six_bytes_and_a_declared_size_under_four(self):
        for name, payload in (("short", b"\x00\x00\x00\x08\x78"),
                              ("tiny", struct.pack(">I", 3) + zlib.compress(b"abc"))):
            self.refuse(f"{name}.vi", with_blocks(("VCTP", 0, payload), ("DTHP", 0, tc.dthp(0))),
                        "heap-decompression")

    def test_a_declared_size_over_the_heap_bound(self):
        payload = struct.pack(">I", heapread.MAX_HEAP + 1) + zlib.compress(b"x")
        result = self.refuse("huge.vi", with_blocks(("VCTP", 0, payload), ("DTHP", 0, tc.dthp(0))),
                             "heap-too-large")
        self.assertIn("VCTP", result["message"])

    # ---- the new reason ----

    def malformed(self, name, data, dthp_bytes=None, expect=None):
        result = self.refuse(name, tc.file_of(data, dthp_bytes), "type-list-malformed")
        if expect:
            self.assertIn(expect, result["message"])
        return result

    def test_a_descriptor_size_under_its_header(self):
        self.malformed("size3.vi", struct.pack(">I", 1) + b"\x00\x03\x00\x21" + b"\x00\x00",
                       expect="descriptor 0 at offset 4")
        self.malformed("wide5.vi", struct.pack(">I", 1) + b"\x80\x00\x00\x05\x00\x21\x00\x00",
                       expect="size 5")

    def test_a_descriptor_running_past_the_end(self):
        self.malformed("past.vi", struct.pack(">I", 1) + b"\x00\x30\x00\x21\x00\x00",
                       expect="runs past")

    def test_a_top_entry_equal_to_the_flat_count(self):
        data = tc.vctp_data(tc.SMALL, [5])
        self.malformed("top5.vi", data, expect="flat index 5")

    def test_one_byte_after_the_top_list(self):
        self.malformed("extra.vi", GOOD_DATA + b"\x00", expect="1 bytes after the last top entry")

    def test_the_top_count_field_missing(self):
        data = struct.pack(">I", 1) + tc.desc(0x21)
        self.malformed("notop.vi", data, expect="top count")

    def test_a_top_count_larger_than_the_data(self):
        data = struct.pack(">I", 1) + tc.desc(0x21) + tc.u2p2(7) + b"\x00\x00"
        self.malformed("manytop.vi", data, expect="top count 7")

    def test_a_flat_count_larger_than_the_data(self):
        self.malformed("manyflat.vi", struct.pack(">I", 100) + tc.desc(0x21) + b"\x00\x00",
                       expect="flat count 100")
        with self.assertRaises(tc.typelist.Malformed) as caught:  # decompress refuses under 4 bytes
            tc.typelist.parse_vctp(b"\x00\x00\x00")
        self.assertIn("flat count", str(caught.exception))

    def test_a_u2p2_field_cut_in_half(self):
        first = tc.desc(0x21, 0, b"\x00\x00", wide=True)  # 8 bytes: the n check passes
        data = struct.pack(">I", 2) + first + b"\x80\x00"
        self.malformed("cut.vi", data, expect="u2p2 field at offset 12")

    def test_a_u2p2_top_count_cut_in_half(self):
        data = struct.pack(">I", 1) + tc.desc(0x21) + b"\x80\x00"
        self.malformed("cuttop.vi", data, expect="u2p2")

    def test_dthp_of_one_byte(self):
        self.malformed("dthp1.vi", GOOD_DATA, b"\x00", expect="DTHP")

    def test_dthp_count_without_a_shift(self):
        self.malformed("dthp2.vi", GOOD_DATA, b"\x00\x03", expect="DTHP index shift")

    def test_dthp_empty(self):
        self.malformed("dthp0.vi", GOOD_DATA, b"", expect="DTHP count")

    def test_a_truncated_top_entry_in_the_wide_form(self):
        data = struct.pack(">I", 1) + tc.desc(0x21) + tc.u2p2(1) + b"\x80\x00"
        self.malformed("cutentry.vi", data, expect="top entry 0")

    # ---- not refusals, and the check order ----

    def test_a_valid_file_reads_and_nonzero_trailing_dthp_bytes_are_not_a_refusal(self):
        code, result = self.cli(self.write("good.vi", GOOD))
        self.assertEqual((code, result["status"]), (0, "read"))
        raw = tc.file_of(GOOD_DATA, tc.dthp(2, 1) + b"\xff\xff")
        code, result = self.cli(self.write("trail.vi", raw))
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(result["type_list"]["heap_slice"]["trailing_bytes"], 2)

    def test_an_offset_past_the_total_and_an_unlabelled_code_are_not_refusals(self):
        raw = tc.file_of(tc.vctp_data([tc.desc(0xEE)], [0]))
        code, result = self.cli(self.write("x.vi", raw), None, "--offset", "9")
        self.assertEqual((code, result["type_list"]["descriptors"]["rows"]), (0, []))

    def test_the_hash_is_checked_before_the_container_is_parsed(self):
        code, result = self.cli(self.write("x.vi", b"XXXX" + GOOD[4:]), WRONG)
        self.assertEqual((code, result["reason"]), (2, "original-hash"))

    def test_blocks_are_selected_before_decompression_and_decompression_before_parsing(self):
        bad_zlib = struct.pack(">I", 10) + b"not zlib data"
        r = self.refuse("a.vi", with_blocks(("VCTP", 0, bad_zlib)), "heap-block-missing")
        self.assertIn("DTHP", r["message"])
        self.refuse("b.vi", with_blocks(("VCTP", 0, bad_zlib), ("DTHP", 0, b"\x00")),
                    "heap-decompression")
        self.refuse("c.vi", with_blocks(("VCTP", 0, tc.vctp_block(b"\x00\x00\x00\x00")),
                                        ("DTHP", 0, b"\x00")), "type-list-malformed")

    def test_the_first_malformed_rule_wins_over_a_bad_dthp(self):
        result = self.refuse("d.vi", tc.file_of(GOOD_DATA + b"\x00", b"\x00"), "type-list-malformed")
        self.assertIn("after the last top entry", result["message"])

    def test_a_refusal_leaves_the_file_unchanged(self):
        path = self.write("x.vi", tc.file_of(GOOD_DATA + b"\x00", tc.dthp(2, 1)))
        before = (path.read_bytes(), path.stat().st_mtime_ns, sorted(os.listdir(self.dir)))
        code, _ = self.cli(path)
        self.assertEqual(code, 2)
        self.assertEqual(before, (path.read_bytes(), path.stat().st_mtime_ns,
                                  sorted(os.listdir(self.dir))))


if __name__ == "__main__":
    unittest.main()
