"""`read-heap-values` refusals, usage errors, the check order and the entry cap (slice 12: T8, T9).

The mutations are those of slice 9 (`test_read_heap_refusals.py`), rebuilt into a valid RSRC
container with `heap_support.rebuild`; the expected reasons and exit codes come from spec
`## Refusals` and `## Tests`. Nothing here needs `LABVIEW_ENVIRONMENT`.
"""
import json
import struct
import unittest
from unittest import mock

import heap_support as hs
import rsrc_support as rsrc
from lvagent import heapread, rsrcread

RAW = hs.fixture(hs.ADD).read_bytes()
H = hs.heap_of(RAW, "BDHb")
GOOD = hs.fixture(hs.ADD)
SELECTED = hs.leaf(191, b"\x01")


class Refusals(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def check(self, result):
        self.assertEqual(set(result), hs.VALUES_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.VALUES_COMMAND, [], None))
        self.assertEqual(result["limits"], hs.VALUES_LIMITS)
        self.assertIsNone(result["heap_values"])
        self.assertNotEqual(result["status"], "read")

    def refuse(self, name, raw, reason, heap_name="BDHb", code=2):
        got, result = hs.read_values(self.write(name + ".vi", raw), heap_name)
        self.assertEqual((got, result["reason"]), (code, reason), result["message"])
        self.check(result)
        return result

    def mutated(self, h, **kw):
        return hs.with_heap(RAW, h, **kw)

    def test_t8_the_hash_is_checked_before_any_container_byte_is_parsed(self):
        with mock.patch.object(rsrcread, "parse", side_effect=AssertionError("parsed")), \
                mock.patch.object(heapread, "walk", side_effect=AssertionError("walked")):
            code, result = hs.read_values(GOOD, "BDHb", hs.WRONG)
        self.assertEqual((code, result["status"], result["reason"]), (2, "refused", "original-hash"))
        self.check(result)
        self.assertEqual(result["sha256"], rsrc.sha256_bytes(RAW))

    def test_t8_a_valid_control_reads(self):
        for heap_name in ("BDHb", "FPHb"):
            code, result = hs.read_values(self.write("ok.vi", self.mutated(H)), heap_name)
            self.assertEqual(code, 0, result["message"])

    def test_t8_heap_framing_reasons_of_slice_9(self):
        word = struct.unpack_from(">H", H, 4)[0]
        cases = {
            "scope3": (H[:4] + struct.pack(">H", word | 3 << 10) + H[6:], "heap-reserved-scope"),
            "size5": (H[:4] + struct.pack(">H", (word & 0x1FFF) | 5 << 13) + H[6:],
                      "heap-sizespec-5"),
            "truncated": (hs.fix_prefix(H[:-1]), "heap-truncated"),
            "prefix": (H[:-1], "heap-length-prefix"),
            "mismatch": (H[:-1] + bytes([H[-1] + 1]), "heap-unbalanced"),
            "unclosed": (hs.fix_prefix(H[:-2]), "heap-unbalanced"),
            "close first": (hs.fix_prefix(H[:4] + hs.entry(hs.CLOSE, -7) + H[4:]),
                            "heap-unbalanced"),
            "attribute count": (hs.heap(struct.pack(">H", 1 << 12 | hs.LEAF << 10 | 36)
                                        + bytes([200])), "heap-truncated"),
        }
        for label, (h, reason) in cases.items():
            with self.subTest(label):
                result = self.refuse(label.replace(" ", ""), self.mutated(h), reason)
                self.assertIn("BDHb", result["message"])

    def test_t8_decompression_and_block_reasons(self):
        good = hs.payload_of(H)
        payloads = {
            "flipped": good[:20] + bytes([good[20] ^ 0xFF]) + good[21:],
            "trailing": good + b"\0",
            "declared+1": hs.payload_of(H, len(H) + 1),
            "under 6": b"\0\0\0\4\x78",
        }
        for label, payload in payloads.items():
            with self.subTest(label):
                self.refuse("z" + label.replace(" ", ""), hs.rebuild(RAW, {("BDHb", 0): payload}),
                            "heap-decompression")
        self.refuse("big", hs.rebuild(RAW, {("BDHb", 0): hs.payload_of(H, 16777217)}),
                    "heap-too-large")
        self.refuse("nobd", hs.rebuild(RAW, drop=[("BDHb", 0)]), "heap-block-missing")
        self.refuse("nofp", hs.rebuild(RAW, drop=[("FPHb", 0)]), "heap-block-missing", "FPHb")
        other = hs.payload_of(hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.CLOSE, -7)))
        self.refuse("two", hs.rebuild(RAW, extra=[("BDHb", 1, other)]), "heap-block-ambiguous")
        # reading BDHb says nothing about FPHb
        code, _ = hs.read_values(self.write("nofp2.vi", hs.rebuild(RAW, drop=[("FPHb", 0)])), "BDHb")
        self.assertEqual(code, 0)

    def test_t8_a_malformed_entry_after_selected_rows_gives_no_partial_list(self):
        good = hs.forest(SELECTED, hs.leaf(202, b"\x02"), hs.leaf(283, b"\x03"))
        _, result = hs.values_of_bytes(self, good)
        self.assertEqual(result["heap_values"]["summary"]["rows"], 3)
        bad = good[:-2] + hs.entry(hs.LEAF, 5)[:1]  # the root close replaced by a cut header
        code, result = hs.values_of_bytes(self, hs.fix_prefix(bad))
        self.assertEqual((code, result["reason"]), (2, "heap-truncated"))
        self.check(result)
        unbalanced = hs.heap(hs.entry(hs.OPEN, -7), SELECTED, hs.node(172), SELECTED)
        code, result = hs.values_of_bytes(self, unbalanced)
        self.assertEqual((code, result["reason"]), (2, "heap-unbalanced"))
        self.check(result)
        # the first failing entry decides: a reserved scope before an unclosed root
        word = struct.unpack_from(">H", SELECTED, 0)[0]
        reserved = struct.pack(">H", word | 3 << 10) + SELECTED[2:]
        code, result = hs.values_of_bytes(self, hs.heap(hs.entry(hs.OPEN, -7), SELECTED, reserved))
        self.assertEqual((code, result["reason"]), (2, "heap-reserved-scope"))
        self.check(result)

    def test_t8_a_filtered_call_refuses_like_an_unfiltered_one(self):
        bad = hs.fix_prefix(hs.forest(SELECTED)[:-1])
        for extra in ((), ("--tag", "OF__parmIndex"), ("--offset", "5")):
            with self.subTest(extra):
                code, result = hs.values_of_bytes(self, bad, "BDHb", *extra)
                self.assertEqual((code, result["reason"]), (2, "heap-truncated"))
                self.check(result)

    def test_t8_a_malformed_entry_after_text_rows_gives_no_partial_list(self):
        # slice 13: text rows (also raw ones) change no refusal; a `--tag OF__text` call refuses too
        text = hs.node(270, hs.leaf(3, b"x"), hs.leaf(3, b"\xe9"), hs.leaf(3, b"A" * 129),
                       attrs=[(-2, 1)])
        good = hs.forest(text, SELECTED)
        _, result = hs.values_of_bytes(self, good, "BDHb", "--tag", "OF__text")
        self.assertEqual(result["heap_values"]["values"]["total_rows"], 3)
        bad = hs.fix_prefix(good[:-2] + hs.entry(hs.LEAF, 5)[:1])  # the root close, cut
        for extra in ((), ("--tag", "OF__text"), ("--tag", "OF__text", "--offset", "9")):
            with self.subTest(extra):
                code, result = hs.values_of_bytes(self, bad, "BDHb", *extra)
                self.assertEqual((code, result["reason"]), (2, "heap-truncated"))
                self.check(result)
        unbalanced = hs.heap(hs.entry(hs.OPEN, -7), text, hs.node(172), text)
        code, result = hs.values_of_bytes(self, unbalanced, "BDHb", "--tag", "OF__text")
        self.assertEqual((code, result["reason"]), (2, "heap-unbalanced"))
        self.check(result)

    def test_t8_path_and_family_reasons(self):
        for path in (self.work, self.work / "missing.vi"):
            code, out, _ = rsrc.run_main_checked(hs.values_argv(path, "BDHb", hs.WRONG))
            result = json.loads(out)
            self.assertEqual((code, result["reason"]), (1, "path-not-regular-file"))
            self.check(result)
        text = self.write("text.xml", b"<?xml version='1.0'?><LVSR/>\n")
        code, result = hs.read_values(text, "BDHb")
        self.assertEqual((code, result["reason"]), (3, "unsupported-family"))
        self.check(result)
        junk = self.write("junk.vi", b"RSRC\r\n\0\x03LVIN" + b"\0" * 8)
        code, result = hs.read_values(junk, "BDHb")
        self.assertEqual(code, 2)
        self.assertTrue(result["reason"].startswith("rsrc-"), result["reason"])
        self.check(result)

    def test_t8_usage(self):
        h = rsrc.sha256_bytes(RAW)
        path = str(GOOD)
        c = hs.VALUES_COMMAND
        base = [c, path, "--heap", "BDHb", "--expect-sha256", h]
        cases = {
            "lowercase heap": [c, path, "--heap", "bdhb", "--expect-sha256", h],
            "other heap": [c, path, "--heap", "BDHc", "--expect-sha256", h],
            "no heap": [c, path, "--expect-sha256", h],
            "no hash": [c, path, "--heap", "BDHb"],
            "bad hash form": [c, path, "--heap", "BDHb", "--expect-sha256", "z" * 64],
            "short hash": [c, path, "--heap", "BDHb", "--expect-sha256", h[:63]],
            "no path": [c, "--heap", "BDHb", "--expect-sha256", h],
            "tag outside the names": base + ["--tag", "OF__flags"],
            "tag number": base + ["--tag", "14"],
            "tag lowercase": base + ["--tag", "of__bounds"],
            "under": base + ["--under", "0"],
            "case": base + ["--case", "x"],
            "locator": base + ["--locator", "/a/@b"],
            "member": base + ["--member-index", "0"],
            "left hash": base + ["--expect-left-sha256", h],
            "limit 0": base + ["--limit", "0"],
            "limit 1001": base + ["--limit", "1001"],
            "limit text": base + ["--limit", "ten"],
            "offset -1": base + ["--offset", "-1"],
        }
        for label, argv in cases.items():
            with self.subTest(label):
                code, out, _ = rsrc.run_main_checked(argv)
                result = json.loads(out)
                self.assertEqual((code, result["status"], result["reason"]),
                                 (1, "error", "usage"), result["message"])
                self.check(result)
        for extra in (["--limit", "1"], ["--limit", "1000"], ["--offset", "0"]):
            with self.subTest(extra):
                code, _ = hs.read_values(GOOD, "BDHb", None, *extra)
                self.assertEqual(code, 0)
        for name in hs.VALUES_NAMES:
            with self.subTest(name):
                code, _ = hs.read_values(GOOD, "BDHb", None, "--tag", name)
                self.assertEqual(code, 0)


class EntryCap(hs.HeapWorkspace, unittest.TestCase):
    """T9: the cap is `heapread.MAX_ENTRIES`; patched to 50 for the tests."""

    def setUp(self):
        self.setUpWorkspace()

    def test_t9_the_unpatched_bound_is_slice_9s(self):
        self.assertEqual(heapread.MAX_ENTRIES, 2000000)

    def test_t9_fifty_entries_read_and_fifty_one_are_refused(self):
        real, seen = heapread.walk, []

        def counting(h, cap=None):
            for item in real(h, cap):
                seen.append(item[0])
                yield item

        with mock.patch.object(heapread, "MAX_ENTRIES", 50), \
                mock.patch.object(heapread, "walk", counting):
            code, result = hs.values_of_bytes(self, hs.run_repeat(48, 191))
            self.assertEqual((code, result["status"]), (0, "read"), result["message"])
            self.assertEqual(result["heap_values"]["framing"]["entries"], 50)
            seen.clear()
            code, result = hs.values_of_bytes(self, hs.run_repeat(49, 191))
            self.assertEqual((code, result["reason"]), (2, "heap-entry-limit"))
            self.assertIsNone(result["heap_values"])
            self.assertLessEqual(len(seen), 51)
            self.assertIn("50", result["message"])

    def test_t9_a_malformed_entry_decides_before_the_cap(self):
        with mock.patch.object(heapread, "MAX_ENTRIES", 50):
            bad = hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.LEAF, 5) * 10, hs.entry(hs.CLOSE, 5))
            code, result = hs.values_of_bytes(self, bad)
        self.assertEqual((code, result["reason"]), (2, "heap-unbalanced"))


if __name__ == "__main__":
    unittest.main()
