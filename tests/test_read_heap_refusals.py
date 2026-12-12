"""`read-heap-tree` refusals at the heap level and accepted oddities (slice 9: H4, H4b).

Every mutation is rebuilt into a valid RSRC container (`heap_support.rebuild`, zlib level
default) so it reaches the command through the container checks. The expected reasons and
`entry_offset` values come from spec `## Tests` H4 and `## Measurements`, "Refusal controls".
"""
import struct
import unittest
import zlib
from unittest import mock

import heap_support as hs

RAW = hs.fixture(hs.ADD).read_bytes()
H = hs.heap_of(RAW, "BDHb")
assert len(H) == 857


class HeapRefusals(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def refuse(self, name, raw, reason, entry_offset=None, heap_name="BDHb"):
        code, result = hs.read_tree(self.write(name + ".vi", raw), heap_name)
        self.assertEqual((code, result["status"], result["reason"], result["heap"]),
                         (2, "refused", reason, None), result["message"])
        self.assert_heap_envelope(result)
        self.assertIn(heap_name, result["message"])
        if entry_offset is None:
            self.assertNotIn("entry_offset", result["message"])
        else:
            self.assertIn(f"entry_offset {entry_offset}", result["message"])
        return result

    def mutated(self, h, **kw):
        return hs.with_heap(RAW, h, **kw)

    def test_h4_valid_control_and_front_panel_selection_read(self):
        for heap_name in ("BDHb", "FPHb"):
            code, result = hs.read_tree(self.write("ok.vi", self.mutated(H)), heap_name)
            self.assertEqual(code, 0, result["message"])
        _, result = hs.read_tree(self.write("ok.vi", self.mutated(H)), "BDHb")
        self.assertEqual(result["heap"]["framing"]["heap_sha256"],
                         "8fa30b0cdcf821a492b97f27ce3ae331e7aa9d8e099f98839b80dd8d7d7e9a1a")

    def test_h4_scope_3_on_entry_0(self):
        word = struct.unpack_from(">H", H, 4)[0]
        h = H[:4] + struct.pack(">H", word | 3 << 10) + H[6:]
        self.refuse("scope3", self.mutated(h), "heap-reserved-scope", 4)

    def test_h4_sizespec_5_on_entry_0(self):
        word = struct.unpack_from(">H", H, 4)[0]
        h = H[:4] + struct.pack(">H", (word & 0x1FFF) | 5 << 13) + H[6:]
        self.refuse("size5", self.mutated(h), "heap-sizespec-5", 4)

    def test_h4_last_byte_removed_with_the_prefix_corrected(self):
        self.refuse("trunc", self.mutated(hs.fix_prefix(H[:-1])), "heap-truncated", 855)

    def test_h4_prefix_not_corrected(self):
        self.refuse("prefix", self.mutated(H[:-1]), "heap-length-prefix", 0)

    def test_h4_close_tag_low_byte_plus_one(self):
        h = H[:-1] + bytes([H[-1] + 1])
        self.refuse("mismatch", self.mutated(h), "heap-unbalanced", 855)

    def test_h4_final_close_removed_leaves_the_root_open(self):
        result = self.refuse("unclosed", self.mutated(hs.fix_prefix(H[:-2])), "heap-unbalanced",
                             855)
        self.assertIn("offset 4", result["message"])
        self.assertIn("tag -7", result["message"])

    def test_h4_close_inserted_first(self):
        h = hs.fix_prefix(H[:4] + hs.entry(hs.CLOSE, -7) + H[4:])
        self.refuse("closefirst", self.mutated(h), "heap-unbalanced", 4)

    def test_h4_attribute_count_without_data(self):
        word = 1 << 12 | hs.LEAF << 10 | 5 + 31
        h = hs.heap(struct.pack(">H", word) + bytes([200]))
        self.refuse("attrcount", self.mutated(h), "heap-truncated", 4)

    def test_h4_truncation_inside_each_field(self):
        cases = {"header": hs.entry(hs.LEAF, 5)[:1],
                 "extended id": hs.entry(hs.LEAF, 1000, extended=True)[:4],
                 "body length": struct.pack(">H", 6 << 13 | hs.LEAF << 10 | 36) + b"\xff\x00",
                 "body": hs.entry(hs.LEAF, 5, 4, body=b"abcd")[:-1],
                 "attribute value": hs.entry(hs.LEAF, 5, attrs=[(-3, 7)])[:-1]}
        for label, data in cases.items():
            with self.subTest(label):
                self.refuse("trunc-" + label.replace(" ", ""), self.mutated(hs.heap(data)),
                            "heap-truncated", 4)

    def test_h4_decompression_failures(self):
        good = hs.payload_of(H)
        cases = {
            "flipped": good[:20] + bytes([good[20] ^ 0xFF]) + good[21:],
            "cut by 3": good[:-3],
            "one trailing byte": good + b"\0",
            "declared + 1": hs.payload_of(H, len(H) + 1),
            "declared - 1": hs.payload_of(H, len(H) - 1),
            "under 6 bytes": b"\0\0\0\4\x78",
            "declared 3": hs.payload_of(H, 3),
        }
        for label, payload in cases.items():
            with self.subTest(label):
                raw = hs.rebuild(RAW, {("BDHb", 0): payload})
                self.refuse("zlib-" + label.replace(" ", ""), raw, "heap-decompression")

    def test_h4_declared_size_above_the_bound_is_refused_before_zlib_runs(self):
        raw = hs.rebuild(RAW, {("BDHb", 0): hs.payload_of(H, 16777217)})
        with mock.patch("zlib.decompressobj", side_effect=AssertionError("zlib was called")), \
                mock.patch("zlib.decompress", side_effect=AssertionError("zlib was called")):
            self.refuse("toolarge", raw, "heap-too-large")
        # the bound itself is not refused as too large (it fails later: the size is wrong)
        raw = hs.rebuild(RAW, {("BDHb", 0): hs.payload_of(H, 16777216)})
        self.refuse("atbound", raw, "heap-decompression")

    def test_h4_block_missing_and_ambiguous(self):
        self.refuse("nobd", hs.rebuild(RAW, drop=[("BDHb", 0)]), "heap-block-missing")
        self.refuse("nofp", hs.rebuild(RAW, drop=[("FPHb", 0)]), "heap-block-missing",
                    heap_name="FPHb")
        # reading BDHb says nothing about FPHb
        code, _ = hs.read_tree(self.write("fp.vi", hs.rebuild(RAW, drop=[("FPHb", 0)])), "BDHb")
        self.assertEqual(code, 0)
        other = hs.payload_of(hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.CLOSE, -7)))
        raw = hs.rebuild(RAW, extra=[("BDHb", 1, other)])
        self.refuse("twobd", raw, "heap-block-ambiguous")
        code, _ = hs.read_tree(self.write("twobd.vi", raw), "FPHb")
        self.assertEqual(code, 0)


class AcceptedOddities(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def read(self, name, h, *extra):
        code, result = hs.read_tree(self.write(name + ".vi", hs.with_heap(RAW, h)), "BDHb", None,
                                    *extra)
        self.assertEqual(code, 0, result["message"])
        self.assert_heap_envelope(result)
        return result["heap"]

    def test_h4b_extended_tag_id_reads(self):
        heap = self.read("ext", hs.heap(hs.entry(hs.LEAF, 1000, extended=True)))
        e, = heap["entries"]["entries"]
        self.assertEqual((e["offset"], e["end"], e["tag"], e["tag_form"], e["name"],
                          e["name_source"], e["scope"]), (4, 10, 1000, "extended", None, None,
                                                          "leaf"))
        self.assertEqual(heap["framing"]["extended_tag_entries"], 1)
        self.assertEqual(heap["names"]["unnamed_entries"], 1)

    def test_h4b_repeated_attribute_ids_are_all_kept_in_order(self):
        heap = self.read("rep", hs.heap(hs.entry(hs.LEAF, 5, attrs=[(5, 1), (-3, 9), (5, 2)])))
        e, = heap["entries"]["entries"]
        self.assertEqual([(a["id"], a["value"]) for a in e["attributes"]],
                         [(5, 1), (-3, 9), (5, 2)])
        self.assertEqual([a["name"] for a in e["attributes"]], [None, "SL__uid", None])
        self.assertEqual(heap["framing"]["attribute_pairs"], 3)

    def test_h4b_size_spec_6_with_length_0(self):
        heap = self.read("empty6", hs.heap(hs.entry(hs.LEAF, 5, 6, body=b"")))
        e, = heap["entries"]["entries"]
        self.assertEqual((e["size_spec"], e["inline_bool"]), (6, None))
        self.assertEqual(e["body"], {"offset": 7, "length": 0, "hex": ""})

    def test_h4b_inline_booleans_have_no_body(self):
        heap = self.read("bools", hs.heap(hs.entry(hs.LEAF, 5, 0), hs.entry(hs.LEAF, 5, 7)))
        a, b = heap["entries"]["entries"]
        self.assertEqual((a["inline_bool"], a["body"], b["inline_bool"], b["body"]),
                         (False, None, True, None))
        self.assertEqual(heap["framing"]["size_spec_counts"], {"0": 1, "7": 1})

    def test_h4b_entry_limit_is_2_000_000(self):
        heap = self.read("limit", hs.run_repeat(1999998))
        self.assertEqual(heap["framing"]["entries"], 2000000)
        self.assertEqual(heap["entries"]["returned"], 200)
        last = self.read("limitlast", hs.run_repeat(1999998), "--offset", "1999999")
        e, = last["entries"]["entries"]
        self.assertEqual((e["index"], e["scope"], e["depth"], e["name"], e["end"]),
                         (1999999, "close", 0, "SL__rootObject", 4000004))
        self.assertIsNone(last["entries"]["next_offset"])
        self.assertEqual(last["framing"]["max_depth"], 1)

    def test_h4b_one_entry_more_is_refused(self):
        raw = hs.with_heap(RAW, hs.run_repeat(1999999))
        code, result = hs.read_tree(self.write("limit1.vi", raw), "BDHb")
        self.assertEqual((code, result["status"], result["reason"], result["heap"]),
                         (2, "refused", "heap-entry-limit", None), result["message"])
        self.assertIn("entry_offset 4000004", result["message"])


if __name__ == "__main__":
    unittest.main()
