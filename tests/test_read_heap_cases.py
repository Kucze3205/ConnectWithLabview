"""`read-heap-tree` on the owner fixtures, paging and pair comparison (slice 9: H1, H7, H8).

Expected values come from spec `## Measurements` (tables in `heap_support.OWNER_HEAPS`) and from
the test-side second parser and upstream reader of `heap_support`, never from the command.
"""
import collections
import unittest

import heap_support as hs
import rsrc_support as rsrc


def _by_name(name, heap_name="BDHb"):
    code, result = hs.read_tree(hs.fixture(name), heap_name, None, "--limit", "1000")
    assert code == 0, result["message"]
    return result


class OwnerFixtures(hs.HeapWorkspace, unittest.TestCase):
    def test_h1_every_fixture_and_heap_matches_the_measured_table(self):
        pins = rsrc.pins()
        self.assertEqual(len(hs.OWNER_HEAPS), 9)
        for name, heaps in hs.OWNER_HEAPS.items():
            for heap_name, (entries, size, sha, pairs, compressed, depth) in heaps.items():
                with self.subTest(file=name, heap=heap_name):
                    code, result = hs.read_tree(hs.fixture(name), heap_name)
                    self.assertEqual(code, 0, result["message"])
                    self.assert_heap_envelope(result)
                    if name in pins:
                        self.assertEqual(result["sha256"], pins[name])
                    h = result["heap"]
                    self.assertEqual(h["selected"], heap_name)
                    self.assertEqual(h["block"]["type"], heap_name)
                    self.assertEqual(h["block"]["id"], 0)
                    self.assertEqual(h["compression"], {"algorithm": "zlib", "declared_size": size,
                                                        "compressed_length": compressed})
                    self.assertEqual(h["block"]["length"], compressed + 4)
                    f = h["framing"]
                    self.assertEqual((f["entries"], f["heap_bytes"], f["end_offset"]),
                                     (entries, size, size))
                    self.assertEqual(f["heap_sha256"], sha)
                    self.assertEqual((f["balanced"], f["max_depth"], f["attribute_pairs"],
                                      f["extended_tag_entries"]), (True, depth, pairs, 0))
                    self.assertNotIn("5", f["size_spec_counts"])
                    self.assertEqual(sum(f["size_spec_counts"].values()), entries)
                    self.assertEqual(h["names"]["unnamed_entries"], 0)

    def test_h1_entries_agree_with_the_second_parser_and_the_upstream_reader(self):
        for name in ("add-normal.vi", "constant-2-separate.vi", "subtract-separate.vi"):
            raw = hs.fixture(name).read_bytes()
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(file=name, heap=heap_name):
                    h = hs.heap_of(raw, heap_name)
                    expected = hs.second_parse(h)
                    upstream = hs.upstream_walk(h)
                    got = hs.all_entries(hs.fixture(name), heap_name)
                    self.assertEqual(len(got), len(expected))
                    self.assertEqual(len(got), len(upstream))
                    for i, (e, s, u) in enumerate(zip(got, expected, upstream)):
                        self.assertEqual((e["index"], e["offset"], e["end"], e["tag"], e["depth"],
                                          e["size_spec"], e["scope"]),
                                         (i, s["start"], s["end"], s["tag"], s["depth"],
                                          s["size_spec"], hs_scope(s["scope"])))
                        self.assertEqual((u[0], u[1]), (s["start"], s["end"]))
                        self.assertEqual([(a["id"], a["value"]) for a in e["attributes"]],
                                         s["attrs"])
                        self.assertEqual({a["id"]: a["value"] for a in e["attributes"]}, u[2])
                        if e["size_spec"] in (0, 7):
                            self.assertIsNone(e["body"])
                            self.assertIs(e["inline_bool"], u[3])
                        else:
                            self.assertIsNone(e["inline_bool"])
                            self.assertEqual(e["body"]["offset"], s["body_offset"])
                            self.assertEqual(bytes.fromhex(e["body"]["hex"]), s["body"])
                            self.assertEqual(s["body"] or None, u[3])

    def test_h1_first_entry_of_add_normal_bdhb(self):
        first = _by_name("add-normal.vi")["heap"]["entries"]["entries"][0]
        self.assertEqual((first["index"], first["offset"], first["end"], first["depth"],
                          first["scope"], first["tag"], first["tag_form"]),
                         (0, 4, 13, 0, "open", -7, "compact"))
        self.assertEqual((first["name"], first["name_source"]), ("SL__rootObject",
                                                                 "pylabview 5f20e23d"))


def hs_scope(value):
    return ("open", "leaf", "close")[value]


class Paging(hs.HeapWorkspace, unittest.TestCase):
    def pages(self, heap_name, *extra):
        code, result = hs.read_tree(hs.fixture(hs.ADD), heap_name, None, *extra)
        self.assertEqual(code, 0, result["message"])
        return result

    def test_h7_pages_of_200_on_fpHb_and_the_whole_list_in_one_page(self):
        first = self.pages("FPHb")
        self.assertEqual(first["heap"]["framing"]["entries"], 551)
        got, offset, seen = [], 0, []
        while offset is not None:
            result = self.pages("FPHb", "--offset", str(offset))
            page = result["heap"]["entries"]
            seen.append((page["offset"], page["limit"], page["returned"], page["next_offset"]))
            self.assertEqual(page["total_entries"], 551)
            self.assertEqual((page["value_limit"], page["preview_length"]), (128, 40))
            for key in ("framing", "block", "save_versions", "names", "compression"):
                self.assertEqual(result["heap"][key], first["heap"][key])
            got += page["entries"]
            offset = page["next_offset"]
        self.assertEqual(seen, [(0, 200, 200, 200), (200, 200, 200, 400), (400, 200, 151, None)])
        whole = self.pages("FPHb", "--limit", "1000")["heap"]["entries"]
        self.assertEqual((whole["returned"], whole["next_offset"]), (551, None))
        self.assertEqual(got, whole["entries"])

    def test_h7_bdhb_is_one_page(self):
        page = self.pages("BDHb")["heap"]["entries"]
        self.assertEqual((page["total_entries"], page["returned"], page["next_offset"]),
                         (163, 163, None))

    def test_h7_offset_at_or_past_the_end_returns_nothing(self):
        for offset in (551, 9999):
            with self.subTest(offset=offset):
                page = self.pages("FPHb", "--offset", str(offset))["heap"]["entries"]
                self.assertEqual((page["returned"], page["next_offset"], page["entries"]),
                                 (0, None, []))
                self.assertEqual(page["total_entries"], 551)

    def test_h7_body_over_128_bytes_is_summarised_and_128_is_in_full(self):
        self.setUpWorkspace()
        raw = hs.fixture(hs.ADD).read_bytes()
        for length, full in ((128, True), (129, False), (0, True)):
            body = bytes(range(256))[:length] if length else b""
            h = hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.LEAF, 5, 6, body=body),
                        hs.entry(hs.CLOSE, -7))
            path = self.write(f"b{length}.vi", hs.with_heap(raw, h))
            code, result = hs.read_tree(path, "BDHb")
            self.assertEqual(code, 0, result["message"])
            leaf = result["heap"]["entries"]["entries"][1]
            self.assertEqual(leaf["size_spec"], 6)
            self.assertEqual(leaf["body"]["length"], length)
            self.assertEqual(leaf["body"]["offset"], 4 + 2 + 2 + 1)
            if full:
                self.assertEqual(list(leaf["body"]), ["offset", "length", "hex"])
                self.assertEqual(leaf["body"]["hex"], body.hex())
                self.assertIsNone(leaf["inline_bool"])
            else:
                self.assertEqual(list(leaf["body"]),
                                 ["offset", "length", "hex", "preview_hex", "sha256"])
                self.assertIsNone(leaf["body"]["hex"])
                self.assertEqual(len(leaf["body"]["preview_hex"]), 80)
                self.assertEqual(leaf["body"]["preview_hex"], body[:40].hex())
                self.assertEqual(leaf["body"]["sha256"], rsrc.sha256_bytes(body))


class PairComparison(hs.HeapWorkspace, unittest.TestCase):
    """H8: a positional comparison of two read outputs; it asserts no meaning."""

    @staticmethod
    def differences(left, right):
        attr_only, body_only, other = [], [], []
        for i, (a, b) in enumerate(zip(left, right)):
            if a == b:
                continue
            assert a["offset"] == b["offset"] and a["end"] == b["end"], i
            same_but = {k for k in a if a[k] != b[k]}
            if same_but == {"attributes"} and [x["id"] for x in a["attributes"]] == \
                    [x["id"] for x in b["attributes"]] and {
                        x["id"] for x, y in zip(a["attributes"], b["attributes"]) if x != y} == {-3}:
                attr_only.append(i)
            elif same_but == {"body"}:
                body_only.append(i)
            else:
                other.append(i)
        return attr_only, body_only, other

    def test_h8_add_vs_subtract_bdhb(self):
        add = _by_name("add-normal.vi")["heap"]
        sub = _by_name("subtract-normal.vi")["heap"]
        self.assertEqual((add["framing"]["entries"], sub["framing"]["entries"]), (163, 163))
        left, right = add["entries"]["entries"], sub["entries"]["entries"]
        attr_only, body_only, other = self.differences(left, right)
        self.assertEqual(attr_only, [4, 7, 8, 21, 23, 30, 32, 123, 128, 138, 147])
        self.assertEqual(body_only, [13, 26, 36, 44, 45, 58, 79, 141, 150, 159])
        self.assertEqual(other, [])
        self.assertEqual(collections.Counter(left[i]["tag"] for i in body_only),
                         {202: 4, 203: 1, 14: 2, 456: 2, 45: 1})
        a, b = left[13], right[13]
        self.assertEqual((a["offset"], a["tag"], a["name"]), (92, 202, "OF__primIndex"))
        self.assertEqual((a["body"]["hex"], b["body"]["hex"]), ("67", "68"))

    def test_h8_front_panels_are_identical_and_separate_differs(self):
        add, sub = _by_name("add-normal.vi", "FPHb"), _by_name("subtract-normal.vi", "FPHb")
        self.assertEqual(add["heap"]["framing"]["entries"], 551)
        self.assertEqual(add["heap"]["entries"]["entries"], sub["heap"]["entries"]["entries"])
        self.assertEqual(add["heap"]["framing"]["heap_sha256"],
                         sub["heap"]["framing"]["heap_sha256"])
        sep = _by_name("add-separate.vi", "BDHb")["heap"]
        self.assertEqual(sep["framing"]["heap_sha256"],
                         _by_name(hs.ADD)["heap"]["framing"]["heap_sha256"])
        self.assertEqual(sep["entries"]["entries"],
                         _by_name(hs.ADD)["heap"]["entries"]["entries"])
        sep_fp = _by_name("add-separate.vi", "FPHb")["heap"]["framing"]
        self.assertEqual((sep_fp["entries"], add["heap"]["framing"]["entries"]), (550, 551))
        self.assertNotEqual(sep_fp["heap_sha256"], add["heap"]["framing"]["heap_sha256"])


if __name__ == "__main__":
    unittest.main()
