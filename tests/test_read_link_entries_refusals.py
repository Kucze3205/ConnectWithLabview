"""`read-link-entries` refusals and the check order (slice 14: T8).

Expected reasons and exit codes come from spec `## Refusals` and `## Tests`; the files are
hand-built bytes (`test_read_link_entries_cases` helpers, `rsrc_support.build`). Nothing here
needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import json
import os
import struct
import unittest
from unittest import mock

import read_support as rs
import rsrc_support as rsrc
import test_read_link_entries_cases as lc
from lvagent import linkinfo, rsrcread

COMMAND = lc.COMMAND
FIELDS = rs.FIELDS | {"link_entries"}
WRONG = "0" * 64


def livi(payload):
    return rsrc.build([("LIvi", 0, payload)])


GOOD = livi(lc.block(b"LVIN", [lc.entry(b"VIPI", 0, lc.pth0(1, [b"a.vi"]))]))


class Refusals(lc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def cli(self, path, sha=None, *extra):
        if sha is None:
            sha = lc.sha(path.read_bytes())
        proc = rs.run_cli(COMMAND, str(path), "--expect-sha256", sha, *extra)
        result = json.loads(proc.stdout.decode("utf-8"))  # stdout is exactly one JSON object
        return proc.returncode, result

    def check(self, result):
        self.assertEqual(set(result), FIELDS)
        self.assertEqual(len(result), 17)
        self.assertIsNone(result["link_entries"])
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (COMMAND, [], None))
        self.assertNotEqual(result["status"], "read")

    def refuse(self, name, raw, reason, code=2):
        got, result = self.cli(self.write(name, raw))
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.check(result)
        return result

    def test_count_one_under_a_header_count_of_two(self):
        raw = livi(lc.block(b"LVIN", [lc.entry(b"VIPI", 0, lc.pth0(1, [b"a.vi"]))], count=2))
        result = self.refuse("under.vi", raw, "linkinfo-count-mismatch")
        self.assertEqual(result["status"], "refused")

    def test_count_two_over_a_header_count_of_one(self):
        raw = livi(lc.block(b"LVIN", [lc.entry(b"VIPI", 0), lc.entry(b"VILB", 0)], count=1))
        self.refuse("over.vi", raw, "linkinfo-count-mismatch")

    def test_the_count_is_checked_in_every_selected_block(self):
        bad = lc.block(b"BDHP", [lc.entry(b"IUVI", 0)], count=3)
        self.refuse("libd.vi", rsrc.build([("LIvi", 0, GOOD_BLOCK), ("LIbd", 0, bad)]),
                    "linkinfo-count-mismatch")

    def test_a_block_of_nine_bytes(self):
        payload = b"\x00\x01LVIN\0\0\0"
        self.assertEqual(len(payload), 9)
        self.refuse("short.vi", livi(payload), "linkinfo-header")

    def test_first_u16_is_two(self):
        self.refuse("two.vi", livi(b"\x00\x02LVIN\0\0\0\0"), "linkinfo-header")

    def test_ident_is_not_four_alphanumerics(self):
        for ident in (b"LV N", b"LV\x00N", b"LVI-", b"\xc3\xa4VIN"):
            with self.subTest(ident):
                self.refuse("ident.vi", livi(b"\x00\x01" + ident[:4] + b"\0\0\0\0"),
                            "linkinfo-header")

    def test_the_header_of_a_block_with_any_id_is_checked(self):
        self.refuse("id7.vi", rsrc.build([("LIfp", 7, b"\x00\x01FP")]), "linkinfo-header")

    def test_a_header_ident_outside_the_corpus_four_is_read_as_stored(self):
        code, result = self.read(livi(lc.block(b"ABCD", [])))
        self.assertEqual(code, 0, result["message"])
        self.assertEqual(result["link_entries"]["blocks"][0]["header_ident"], "ABCD")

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
        self.assertEqual(result["sha256"], lc.sha(GOOD))
        self.check(result)

    def test_a_file_one_byte_over_the_bound(self):
        path = self.dir / "big.vi"
        with open(path, "wb") as f:
            f.truncate(rsrcread.MAX_SIZE + 1)
        code, result = self.cli(path, WRONG)
        self.assertEqual((code, result["reason"], result["size"]),
                         (2, "file-too-large", rsrcread.MAX_SIZE + 1))
        self.check(result)

    def test_a_file_of_exactly_the_bound_is_not_too_large(self):
        path = self.dir / "edge.vi"
        with open(path, "wb") as f:
            f.truncate(rsrcread.MAX_SIZE)
        code, result = self.cli(path)
        self.assertEqual((code, result["reason"]), (2, "rsrc-bad-magic"))

    def test_bad_magic(self):
        self.refuse("magic.vi", b"XSRC" + GOOD[4:], "rsrc-bad-magic")

    def test_a_truncated_container(self):
        self.refuse("short.vi", GOOD[:20], "rsrc-truncated")

    def test_a_valid_control_reads(self):
        got, result = self.cli(self.write("ok.vi", GOOD))
        self.assertEqual((got, result["status"]), (0, "read"))

    def test_the_check_order_hash_before_parse_and_parse_before_blocks(self):
        path = self.write("x.vi", b"XSRC" + GOOD[4:])
        with mock.patch.object(rsrcread, "parse", side_effect=AssertionError("parsed")), \
                mock.patch.object(linkinfo, "decode_block", side_effect=AssertionError("decoded")):
            result, code = linkinfo.read_link_entries(COMMAND, str(path), WRONG)
        self.assertEqual((code, result["reason"]), (2, "original-hash"))
        with mock.patch.object(linkinfo, "decode_block", side_effect=AssertionError("decoded")):
            result, code = linkinfo.read_link_entries(COMMAND, str(path), lc.sha(path.read_bytes()))
        self.assertEqual((code, result["reason"]), (2, "rsrc-bad-magic"))

    def test_the_first_refusal_wins_over_a_later_block(self):
        raw = rsrc.build([("LIvi", 0, b"\x00\x01LV"), ("LIfp", 0, lc.block(b"FPHP", [], count=5))])
        result = self.refuse("two.vi", raw, "linkinfo-header")
        self.assertIn("shorter", result["message"])

    def test_a_refusal_leaves_the_file_unchanged(self):
        path = self.write("keep.vi", livi(b"\x00\x01LV"))
        before = path.read_bytes()
        self.cli(path)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["keep.vi"])


GOOD_BLOCK = lc.block(b"LVIN", [lc.entry(b"VIPI", 0, lc.pth0(1, [b"a.vi"]))])

if __name__ == "__main__":
    unittest.main()
