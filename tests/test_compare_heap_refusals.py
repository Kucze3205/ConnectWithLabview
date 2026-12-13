"""`compare-heap-tree` refusals, their order and the entry cap (slice 10: T12, T13).

The expected reasons and exit codes come from spec `## Refusals`; the heap mutations are the
slice 9 ones (`test_read_heap_refusals.py`), written again here as bytes. Every test here uses
repository files or synthetic bytes and never skips.
"""
import json
import struct
import unittest
from unittest import mock

import heap_support as hs
import rsrc_support as rsrc
from lvagent import heapread

RAW = hs.fixture(hs.ADD).read_bytes()
H = hs.heap_of(RAW, "BDHb")
GOOD = hs.fixture("subtract-normal.vi")
WRONG = hs.WRONG
CAP = 200000


def sha(data):
    return rsrc.sha256_bytes(data)


class Refusals(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.good = self.write("good.vi", GOOD.read_bytes())

    def call(self, argv):
        code, out, spy = rsrc.run_main_checked(argv, [p for p in argv[1:3] if p and
                                                       self.exists(p)])
        return code, json.loads(out), spy

    @staticmethod
    def exists(path):
        import pathlib
        return pathlib.Path(path).is_file()

    def refused(self, left, right, heap_name="BDHb", lsha=None, rsha=None):
        argv = [hs.COMPARE_COMMAND, str(left), str(right), "--heap", heap_name,
                "--expect-left-sha256", lsha, "--expect-right-sha256", rsha]
        return self.call(argv)

    def assert_refused(self, code, result, exit_code, reason, prefix):
        status = "error" if exit_code == 1 else "refused"  # slice 5: exit 1 is `error`
        self.assertEqual((code, result["status"], result["reason"], result["heap_compare"]),
                         (exit_code, status, reason, None), result["message"])
        self.assertTrue(result["message"].startswith(prefix), result["message"])
        self.assert_compare_envelope(result)

    def assert_compare_envelope(self, result):
        self.assertEqual(set(result), hs.COMPARE_FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual((result["command"], result["values"], result["case"]),
                         (hs.COMPARE_COMMAND, [], None))
        for name in rsrc.rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        for words in hs.COMPARE_WORDS:
            self.assertIn(words, result["limits"])

    def container(self, name, h, **kw):
        return self.write(name, hs.with_heap(RAW, h, **kw))

    # ---- T12: order -------------------------------------------------------------------

    def test_t12_left_hash_wrong_and_right_missing(self):
        missing = self.work / "missing.vi"
        code, result, spy = self.refused(self.good, missing, "BDHb", WRONG, WRONG)
        self.assert_refused(code, result, 2, "original-hash", "left: ")
        self.assertFalse(spy.touched(missing), "RIGHT touched after a LEFT refusal")
        self.assertEqual((result["path"], result["family"], result["sha256"], result["size"]),
                         (str(self.good), "rsrc-binary", sha(GOOD.read_bytes()),
                          len(GOOD.read_bytes())))

    def test_t12_both_hashes_are_checked_before_any_container_byte_is_parsed(self):
        corrupt = self.container("corrupt.vi", H[:-1])  # LEFT heap fails slice 9 framing
        data = corrupt.read_bytes()
        code, result, _ = self.refused(corrupt, self.good, "BDHb", sha(data), WRONG)
        self.assert_refused(code, result, 2, "original-hash", "right: ")
        self.assertEqual((result["path"], result["sha256"]),
                         (str(self.good), sha(GOOD.read_bytes())))
        # with the right hash the same LEFT is refused by its heap
        code, result, _ = self.refused(corrupt, self.good, "BDHb", sha(data),
                                       sha(GOOD.read_bytes()))
        self.assert_refused(code, result, 2, "heap-length-prefix", "left: ")
        self.assertEqual((result["path"], result["sha256"], result["size"]),
                         (str(corrupt), sha(data), len(data)))

    def test_t12_left_is_decided_first_when_both_sides_are_bad(self):
        a = self.container("a.vi", H[:-1])
        b = self.container("b.vi", hs.fix_prefix(H[:-1]))
        code, result, _ = self.refused(a, b, "BDHb", sha(a.read_bytes()), sha(b.read_bytes()))
        self.assert_refused(code, result, 2, "heap-length-prefix", "left: ")
        code, result, _ = self.refused(b, a, "BDHb", sha(b.read_bytes()), sha(a.read_bytes()))
        self.assert_refused(code, result, 2, "heap-truncated", "left: ")

    # ---- T12: the slice 9 heap-* mutations on either side ------------------------------

    def mutations(self):
        word = struct.unpack_from(">H", H, 4)[0]
        attr_leaf = struct.pack(">H", 1 << 12 | hs.LEAF << 10 | 5 + 31) + bytes([200])
        good = hs.payload_of(H)
        by_heap = {
            "reserved scope": (H[:4] + struct.pack(">H", word | 3 << 10) + H[6:],
                               "heap-reserved-scope", "entry_offset 4"),
            "size spec 5": (H[:4] + struct.pack(">H", (word & 0x1FFF) | 5 << 13) + H[6:],
                            "heap-sizespec-5", "entry_offset 4"),
            "truncated": (hs.fix_prefix(H[:-1]), "heap-truncated", "entry_offset 855"),
            "prefix": (H[:-1], "heap-length-prefix", "entry_offset 0"),
            "close tag": (H[:-1] + bytes([H[-1] + 1]), "heap-unbalanced", "entry_offset 855"),
            "root left open": (hs.fix_prefix(H[:-2]), "heap-unbalanced", "entry_offset 855"),
            "close first": (hs.fix_prefix(H[:4] + hs.entry(hs.CLOSE, -7) + H[4:]),
                            "heap-unbalanced", "entry_offset 4"),
            "attribute count": (hs.heap(attr_leaf), "heap-truncated", "entry_offset 4"),
        }
        out = [(label, hs.with_heap(RAW, h), reason, where)
               for label, (h, reason, where) in by_heap.items()]
        out.append(("zlib flipped", hs.rebuild(RAW, {("BDHb", 0): good[:20] + bytes(
            [good[20] ^ 0xFF]) + good[21:]}), "heap-decompression", None))
        out.append(("declared too large", hs.rebuild(RAW, {("BDHb", 0): hs.payload_of(H, 16777217)}),
                    "heap-too-large", None))
        out.append(("block missing", hs.rebuild(RAW, drop=[("BDHb", 0)]), "heap-block-missing",
                    None))
        other = hs.payload_of(hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.CLOSE, -7)))
        out.append(("block twice", hs.rebuild(RAW, extra=[("BDHb", 1, other)]),
                    "heap-block-ambiguous", None))
        return out

    def test_t12_heap_refusals_carry_the_side_prefix(self):
        good_sha = sha(GOOD.read_bytes())
        for label, raw, reason, where in self.mutations():
            bad = self.write("bad.vi", raw)
            for side in ("left", "right"):
                with self.subTest(mutation=label, side=side):
                    pair = (bad, self.good) if side == "left" else (self.good, bad)
                    hashes = (sha(raw), good_sha) if side == "left" else (good_sha, sha(raw))
                    code, result, _ = self.refused(*pair, "BDHb", *hashes)
                    self.assert_refused(code, result, 2, reason, side + ": ")
                    self.assertIn("BDHb", result["message"])
                    if where:
                        self.assertIn(where, result["message"])
                    self.assertEqual((result["path"], result["sha256"], result["size"],
                                      result["family"]),
                                     (str(bad), sha(raw), len(raw), "rsrc-binary"))

    def test_t12_the_other_heap_of_a_bad_file_is_not_read(self):
        raw = self.mutations()[0][1]
        bad = self.write("bad.vi", raw)
        code, result, _ = self.refused(bad, self.good, "FPHb", sha(raw), sha(GOOD.read_bytes()))
        self.assertEqual((code, result["status"]), (0, "read"))

    def test_t12_container_refusals_per_side(self):
        data = GOOD.read_bytes()
        plain = self.write("plain.vi", b"not a resource file at all" * 8)
        xml = self.write("p.lvproj", b"<Project/>")  # the family follows the suffix
        cases = {"no rsrc magic": (plain, plain.read_bytes(), 2, "rsrc-bad-magic"),
                 "xml": (xml, xml.read_bytes(), 3, "unsupported-family"),
                 "directory": (self.work, None, 1, "path-not-regular-file")}
        for label, (path, data_bytes, exit_code, reason) in cases.items():
            hash_ = sha(data_bytes) if data_bytes is not None else WRONG
            for side in ("left", "right"):
                with self.subTest(case=label, side=side):
                    pair = (path, self.good) if side == "left" else (self.good, path)
                    hashes = (hash_, sha(data)) if side == "left" else (sha(data), hash_)
                    code, result, _ = self.refused(*pair, "BDHb", *hashes)
                    self.assert_refused(code, result, exit_code, reason, side + ": ")
        truncated = self.write("short.vi", data[:100])
        for side in ("left", "right"):
            with self.subTest(case="truncated container", side=side):
                pair = (truncated, self.good) if side == "left" else (self.good, truncated)
                hashes = ((sha(data[:100]), sha(data)) if side == "left"
                          else (sha(data), sha(data[:100])))
                code, result, _ = self.refused(*pair, "BDHb", *hashes)
                self.assertEqual((code, result["status"], result["heap_compare"]),
                                 (2, "refused", None), result["message"])
                self.assertTrue(result["reason"].startswith("rsrc-"), result["reason"])
                self.assertTrue(result["message"].startswith(side + ": "))

    # ---- T12: usage ----------------------------------------------------------------------

    def test_t12_usage(self):
        left, right = str(self.good), str(self.good)
        h = sha(GOOD.read_bytes())
        base = ["--heap", "BDHb", "--expect-left-sha256", h, "--expect-right-sha256", h]
        cases = {
            "lowercase heap": [hs.COMPARE_COMMAND, left, right, "--heap", "bdhb",
                               "--expect-left-sha256", h, "--expect-right-sha256", h],
            "other heap": [hs.COMPARE_COMMAND, left, right, "--heap", "BDHc",
                           "--expect-left-sha256", h, "--expect-right-sha256", h],
            "no heap": [hs.COMPARE_COMMAND, left, right, "--expect-left-sha256", h,
                        "--expect-right-sha256", h],
            "no left hash": [hs.COMPARE_COMMAND, left, right, "--heap", "BDHb",
                             "--expect-right-sha256", h],
            "no right hash": [hs.COMPARE_COMMAND, left, right, "--heap", "BDHb",
                              "--expect-left-sha256", h],
            "bad hash form": [hs.COMPARE_COMMAND, left, right, "--heap", "BDHb",
                              "--expect-left-sha256", "z" * 64, "--expect-right-sha256", h],
            "short hash": [hs.COMPARE_COMMAND, left, right, "--heap", "BDHb",
                           "--expect-left-sha256", h[:63], "--expect-right-sha256", h],
            "no right path": [hs.COMPARE_COMMAND, left, *base],
            "no paths": [hs.COMPARE_COMMAND, *base],
            "expect-sha256": [hs.COMPARE_COMMAND, left, right, *base, "--expect-sha256", h],
            "under": [hs.COMPARE_COMMAND, left, right, *base, "--under", "0"],
            "case": [hs.COMPARE_COMMAND, left, right, *base, "--case", "x"],
            "locator": [hs.COMPARE_COMMAND, left, right, *base, "--locator", "x"],
            "member": [hs.COMPARE_COMMAND, left, right, *base, "--member-left", "x"],
            "limit 0": [hs.COMPARE_COMMAND, left, right, *base, "--limit", "0"],
            "limit 1001": [hs.COMPARE_COMMAND, left, right, *base, "--limit", "1001"],
            "limit text": [hs.COMPARE_COMMAND, left, right, *base, "--limit", "ten"],
            "offset -1": [hs.COMPARE_COMMAND, left, right, *base, "--offset", "-1"],
        }
        for label, argv in cases.items():
            with self.subTest(label):
                code, result, _ = self.call(argv)
                self.assertEqual((code, result["status"], result["reason"]),
                                 (1, "error", "usage"), result["message"])
                self.assertIsNone(result["heap_compare"])
                self.assert_compare_envelope(result)
                self.assertEqual(result["command"], hs.COMPARE_COMMAND)

    def test_t12_paging_bounds_are_accepted(self):
        h = sha(GOOD.read_bytes())
        for extra in (["--limit", "1"], ["--limit", "1000"], ["--offset", "0"],
                      ["--offset", "99999"]):
            with self.subTest(extra=extra):
                code, result, _ = self.call([hs.COMPARE_COMMAND, str(self.good), str(self.good),
                                             "--heap", "FPHb", "--expect-left-sha256", h,
                                             "--expect-right-sha256", h, *extra])
                self.assertEqual((code, result["status"]), (0, "read"))


class EntryCap(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = RAW

    def side(self, name, h):
        return self.write(name, hs.with_heap(self.raw, h))

    def run_pair(self, left, right, heap_name="BDHb"):
        code, out, _ = rsrc.run_main_checked(
            hs.compare_argv(left, right, heap_name), [left, right])
        return code, json.loads(out)

    def test_t13_the_cap_is_200000_entries(self):
        at_cap = self.side("cap.vi", hs.run_repeat(CAP - 2))
        over = self.side("over.vi", hs.run_repeat(CAP - 1))
        other = self.side("other.vi", hs.run_repeat(CAP - 2, tag=6))
        code, result = self.run_pair(at_cap, other)
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        hc = result["heap_compare"]
        self.assertEqual((hc["summary"]["left_entries"], hc["summary"]["right_entries"]),
                         (CAP, CAP))
        self.assertEqual(hc["left"]["framing"]["entries"], CAP)
        code, result = self.run_pair(at_cap, at_cap)
        self.assertEqual((code, result["heap_compare"]["identical"]), (0, True))
        for side, pair in (("left", (over, at_cap)), ("right", (at_cap, over))):
            with self.subTest(side=side):
                code, result = self.run_pair(*pair)
                self.assertEqual((code, result["status"], result["reason"],
                                  result["heap_compare"]), (2, "refused", "compare-entry-limit",
                                                            None), result["message"])
                self.assertTrue(result["message"].startswith(side + ": "), result["message"])
                self.assertIn("BDHb", result["message"])
                self.assertIn(str(CAP), result["message"])
                self.assertEqual(result["path"], str(pair[0] if side == "left" else pair[1]))
        # both over: LEFT decides
        code, result = self.run_pair(over, over)
        self.assertTrue(result["message"].startswith("left: "))

    def test_t13_the_walk_is_consumed_to_at_most_200001_entries(self):
        over = self.side("over.vi", hs.run_repeat(300000 - 2))
        counts = []
        real = heapread.walk

        def counting(h, cap=None):
            n = 0
            counts.append(0)
            for item in real(h, cap):
                n += 1
                counts[-1] = n
                yield item

        with mock.patch.object(heapread, "walk", counting):
            code, result = self.run_pair(over, over)
        self.assertEqual((code, result["reason"]), (2, "compare-entry-limit"))
        self.assertEqual(len(counts), 1, "RIGHT is not framed after a LEFT refusal")
        self.assertLessEqual(counts[0], CAP + 1)
        self.assertGreaterEqual(counts[0], CAP)

    def test_t13_a_malformed_entry_decides_before_the_cap(self):
        bad = struct.pack(">H", 3 << 10 | 5 + 31)  # scope bits 3 (reserved)
        leaf = hs.entry(hs.LEAF, 5)
        entries = [hs.entry(hs.OPEN, -7), leaf * 98, bad, leaf * 299897, hs.entry(hs.CLOSE, -7)]
        h = hs.heap(*entries)
        self.assertEqual(struct.unpack_from(">H", h, 4 + 2 + 98 * 2)[0] >> 10 & 3, 3)
        malformed = self.side("malformed.vi", h)  # the bad entry is entry 99 (0-based index)
        good = self.side("good.vi", hs.run_repeat(10))
        for side, pair in (("left", (malformed, good)), ("right", (good, malformed))):
            with self.subTest(side=side):
                code, result = self.run_pair(*pair)
                self.assertEqual((code, result["reason"]), (2, "heap-reserved-scope"),
                                 result["message"])
                self.assertTrue(result["message"].startswith(side + ": "))
                self.assertIn("entry_offset 202", result["message"])

    def test_t13_read_heap_tree_keeps_its_own_bound(self):
        over = self.side("over.vi", hs.run_repeat(CAP - 1))
        code, result = hs.read_tree(over, "BDHb")
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])


if __name__ == "__main__":
    unittest.main()
