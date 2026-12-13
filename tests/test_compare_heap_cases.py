"""`compare-heap-tree` on the owner pairs and on synthetic forests (slice 10: T1-T11).

Expected values come from spec `## Tests` and the measurements file (M§2, M§3.2: hard-coded
below), from `difflib` over the entry tuples of the test-side parser and from test-side byte
scans, never from the command's own output. Every test here uses repository files or synthetic
bytes and never skips.
"""
import os
import unittest

import heap_support as hs
import rsrc_support as rsrc
from lvagent import heapread

OWNER_FILES = tuple(hs.OWNER_HEAPS)
EMPTY_ROWS = {"changed": 0, "left_only": 0, "right_only": 0, "moved": 0}
LEFT_ROW_KEYS = ["row", "state", "match", "path", "depth", "tag", "name", "scope", "left",
                 "right", "fields", "detail"]


def rows_of(c, lo, ro, m=0):
    return {"changed": c, "left_only": lo, "right_only": ro, "moved": m}


# M§2 / M§3.2: (left, right, heap) -> entries L/R, entry positional, rows, not equal L/R,
# rows by field, uid-only rows, ordinal rows. Pairs not listed are byte-identical heaps.
DIFFERING = {
    ("add-normal.vi", "add-separate.vi", "FPHb"):
        (551, 550, 15, rows_of(8, 1, 0), (9, 8), {"body": 8}, 0, 8),
    ("add-normal.vi", "subtract-normal.vi", "BDHb"):
        (163, 163, 21, rows_of(21, 0, 0), (21, 21), {"uid": 11, "body": 10}, 11, 21),
    ("add-separate.vi", "subtract-separate.vi", "BDHb"):
        (163, 161, 130, rows_of(16, 2, 0), (18, 16), {"uid": 11, "body": 5}, 11, 16),
    ("constant-1-normal.vi", "constant-1-separate.vi", "FPHb"):
        (252, 252, 1, rows_of(1, 0, 0), (1, 1), {"body": 1}, 0, 1),
    ("constant-1-normal.vi", "constant-2-normal.vi", "BDHb"):
        (133, 134, 81, rows_of(1, 0, 1), (1, 2), {"body": 1}, 0, 1),
    ("constant-1-separate.vi", "constant-2-separate.vi", "BDHb"):
        (133, 134, 81, rows_of(1, 0, 1), (1, 2), {"body": 1}, 0, 1),
    ("constant-2-normal.vi", "constant-2-separate.vi", "FPHb"):
        (252, 252, 1, rows_of(1, 0, 0), (1, 1), {"body": 1}, 0, 1),
    ("subtract-normal.vi", "subtract-separate.vi", "BDHb"):
        (163, 161, 127, rows_of(16, 2, 0), (18, 16), {"uid": 11, "body": 5}, 11, 16),
    ("subtract-normal.vi", "subtract-separate.vi", "FPHb"):
        (551, 550, 15, rows_of(8, 1, 0), (9, 8), {"body": 8}, 0, 8),
}
PAIR_FILES = (("add-normal.vi", "add-separate.vi"), ("add-normal.vi", "subtract-normal.vi"),
              ("add-separate.vi", "subtract-separate.vi"),
              ("constant-1-normal.vi", "constant-1-separate.vi"),
              ("constant-1-normal.vi", "constant-2-normal.vi"),
              ("constant-1-separate.vi", "constant-2-separate.vi"),
              ("constant-2-normal.vi", "constant-2-separate.vi"),
              ("subtract-normal.vi", "subtract-separate.vi"))


def owner(left, right, heap_name, *extra):
    code, result = hs.compare_trees(hs.fixture(left), hs.fixture(right), heap_name, None, None,
                                    *extra)
    assert code == 0, result["message"]
    return result["heap_compare"]


def all_rows(left, right, heap_name):
    return owner(left, right, heap_name, "--limit", "1000")["differences"]["rows"]


class WalkEqualsFraming(unittest.TestCase):
    def test_t1_walk_equals_the_test_parser_and_frame_on_the_owner_files(self):
        for name in OWNER_FILES:
            raw = hs.fixture(name).read_bytes()
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(file=name, heap=heap_name):
                    h = hs.heap_of(raw, heap_name)
                    walked = list(heapread.walk(h))
                    second = hs.second_parse(h)
                    self.assertEqual(len(walked), len(second))
                    self.assertEqual(len(walked), hs.OWNER_HEAPS[name][heap_name][0])
                    for index, (w, s) in enumerate(zip(walked, second)):
                        (i, offset, end, depth, scope, tag, _form, _name, size_spec, attrs,
                         body) = w
                        expected_body = None if s["size_spec"] in (0, 7) else s["body"]
                        self.assertEqual(
                            (i, offset, end, depth, scope, tag, size_spec, tuple(attrs), body),
                            (index, s["start"], s["end"], s["depth"], hs.SCOPES[s["scope"]],
                             s["tag"], s["size_spec"], tuple(s["attrs"]), expected_body))
                    framing, _unnamed, page = heapread.frame(h, 0, 10 ** 6)
                    self.assertEqual(framing["entries"], len(walked))
                    self.assertEqual(
                        [(e["index"], e["offset"], e["end"], e["depth"], e["scope"], e["tag"],
                          e["size_spec"]) for e in page],
                        [(w[0], w[1], w[2], w[3], w[4], w[5], w[8]) for w in walked])


class OwnerPairs(unittest.TestCase):
    def test_t2_eight_pairs_two_heaps(self):
        pins = rsrc.pins()
        seen = 0
        for left, right in PAIR_FILES:
            for heap_name in ("BDHb", "FPHb"):
                seen += 1
                with self.subTest(left=left, right=right, heap=heap_name):
                    code, result = hs.compare_trees(hs.fixture(left), hs.fixture(right),
                                                    heap_name)
                    self.assertEqual((code, result["status"], result["reason"]),
                                     (0, "read", None), result["message"])
                    hc = result["heap_compare"]
                    self.assertEqual((hc["selected"], hc["left"]["sha256"], hc["right"]["sha256"]),
                                     (heap_name, pins[left], pins[right]))
                    lh, rh = (hs.OWNER_HEAPS[n][heap_name] for n in (left, right))
                    summary = hc["summary"]
                    self.assertEqual((summary["left_entries"], summary["right_entries"]),
                                     (lh[0], rh[0]))
                    # second method: difflib and the index-wise count over the test parser's tuples
                    lt, rt = (hs.entry_tuples(hs.heap_of(hs.fixture(n).read_bytes(), heap_name))
                              for n in (left, right))
                    self.assertEqual(summary["positional_entries_differing"],
                                     hs.positional_differing(lt, rt))
                    dl = hs.difflib_unmatched(lt, rt)
                    self.assertEqual(
                        (summary["not_equal_entries"]["left"], summary["not_equal_entries"]["right"]),
                        dl)
                    key = (left, right, heap_name)
                    if key not in DIFFERING:
                        self.assertEqual(lh[2], rh[2])
                        self.assertTrue(hc["identical"])
                        self.assertEqual(summary["rows"], EMPTY_ROWS)
                        self.assertEqual(hc["differences"]["total_rows"], 0)
                        self.assertEqual(hc["differences"]["rows"], [])
                        self.assertEqual(summary["positional_entries_differing"], 0)
                        self.assertEqual(dl, (0, 0))
                        continue
                    (el, er, positional, rows, not_equal, by_field, uid_only,
                     ordinal) = DIFFERING[key]
                    self.assertNotEqual(lh[2], rh[2])
                    self.assertFalse(hc["identical"])
                    self.assertEqual((summary["left_entries"], summary["right_entries"]), (el, er))
                    self.assertEqual(summary["positional_entries_differing"], positional)
                    self.assertEqual(summary["rows"], rows)
                    self.assertEqual(sum(rows.values()), hc["differences"]["total_rows"])
                    self.assertEqual(rows["moved"], 0)
                    self.assertEqual((summary["not_equal_entries"]["left"],
                                      summary["not_equal_entries"]["right"]), not_equal)
                    self.assertEqual(dl, not_equal)
                    self.assertEqual(summary["rows_by_field"], by_field)
                    self.assertEqual(list(summary["rows_by_field"]), list(by_field))
                    self.assertEqual((summary["uid_only_rows"], summary["ordinal_rows"]),
                                     (uid_only, ordinal))
        self.assertEqual(seen, 16)
        self.assertEqual(len(DIFFERING), 9)

    def test_t3_constant_pair_rows(self):
        hc = owner("constant-1-normal.vi", "constant-2-normal.vi", "BDHb")
        rows = hc["differences"]["rows"]
        self.assertEqual(len(rows), 2)
        first, second = rows
        self.assertEqual(list(first), LEFT_ROW_KEYS)
        self.assertEqual((first["row"], first["state"], first["match"], first["tag"],
                          first["scope"], first["left"], first["fields"], first["detail"]),
                         (0, "right_only", None, 1, "leaf", None, None, None))
        self.assertEqual(first["right"], {"index": 53, "offset": 312, "end": 316, "entries": 1})
        self.assertEqual((second["row"], second["state"], second["match"], second["tag"],
                          second["scope"], second["fields"]),
                         (1, "changed", "ordinal", 589, "leaf", ["body"]))
        self.assertEqual(second["left"], {"index": 105, "offset": 540, "end": 546, "entries": 1})
        self.assertEqual(second["right"], {"index": 106, "offset": 544, "end": 550, "entries": 1})
        self.assertEqual(second["detail"], {"left": {"body": {"length": 4, "hex": "00000001"}},
                                            "right": {"body": {"length": 4, "hex": "00000002"}}})
        self.assertEqual(hc["summary"]["positional_entries_differing"], 81)
        # test-side check of the inserted entry: the bytes at its offset are `44200200` (M§3.2)
        lh = hs.heap_of(hs.fixture("constant-1-normal.vi").read_bytes(), "BDHb")
        rh = hs.heap_of(hs.fixture("constant-2-normal.vi").read_bytes(), "BDHb")
        self.assertEqual(rh[312:316].hex(), "44200200")
        self.assertEqual(rh[544 + 2:550], bytes.fromhex("00000002"))
        self.assertEqual(lh[540 + 2:546], bytes.fromhex("00000001"))
        self.assertTrue(owner("constant-1-normal.vi", "constant-2-normal.vi", "FPHb")["identical"])

    def test_t4_front_panel_pair_and_the_byte_scan(self):
        hc = owner("constant-1-normal.vi", "constant-1-separate.vi", "FPHb")
        self.assertEqual(len(hc["differences"]["rows"]), 1)
        row = hc["differences"]["rows"][0]
        self.assertEqual((row["state"], row["tag"], row["fields"]), ("changed", 177, ["body"]))
        self.assertEqual(row["left"], row["right"])
        self.assertEqual(row["left"], {"index": 247, "offset": 1255, "end": 1261, "entries": 1})
        self.assertEqual(row["detail"], {"left": {"body": {"length": 4, "hex": "01120aa8"}},
                                         "right": {"body": {"length": 4, "hex": "00920a5b"}}})
        lh, rh = (hs.heap_of(hs.fixture(n).read_bytes(), "FPHb")
                  for n in ("constant-1-normal.vi", "constant-1-separate.vi"))
        self.assertEqual(len(lh), len(rh))
        differing = [i for i, (a, b) in enumerate(zip(lh, rh)) if a != b]
        self.assertEqual(len(differing), 3)
        self.assertTrue(all(1255 <= i < 1261 for i in differing), differing)
        self.assertTrue(owner("constant-1-normal.vi", "constant-1-separate.vi", "BDHb")
                        ["identical"])

    def test_t5_add_to_subtract_rows(self):
        hc = owner("add-normal.vi", "subtract-normal.vi", "BDHb", "--limit", "1000")
        rows = hc["differences"]["rows"]
        self.assertEqual(len(rows), 21)
        self.assertEqual({r["state"] for r in rows}, {"changed"})
        uid_rows = [r for r in rows if r["fields"] == ["uid"]]
        body_rows = [r for r in rows if r["fields"] == ["body"]]
        self.assertEqual((len(uid_rows), len(body_rows)), (11, 10))
        self.assertEqual(hc["summary"]["uid_only_rows"], 11)
        self.assertEqual(hc["summary"]["rows_by_field"], {"uid": 11, "body": 10})
        self.assertEqual(hc["summary"]["positional_entries_differing"], 21)
        by_index = {r["left"]["index"]: r for r in body_rows}
        expected = {13: (202, 92, 95, "67", "68"), 26: (202, 151, 154, "67", "68"),
                    36: (202, 203, 206, "67", "68"), 44: (203, 234, 238, "041a", "041b"),
                    45: (202, 238, 241, "67", "68")}
        for index, (tag, offset, end, old, new) in expected.items():
            row = by_index[index]
            self.assertEqual(row["right"]["index"], index)
            self.assertEqual((row["tag"], row["left"]["offset"], row["left"]["end"]),
                             (tag, offset, end))
            self.assertEqual(row["detail"]["left"]["body"]["hex"], old)
            self.assertEqual(row["detail"]["right"]["body"]["hex"], new)
        # the findings-0105.md byte positions are the bodies of those rows (test-side scan)
        lh = hs.heap_of(hs.fixture("add-normal.vi").read_bytes(), "BDHb")
        rh = hs.heap_of(hs.fixture("subtract-normal.vi").read_bytes(), "BDHb")
        self.assertEqual(sum(a != b for a, b in zip(lh, rh)), 30)
        for offset, old, new in ((94, 0x67, 0x68), (153, 0x67, 0x68), (205, 0x67, 0x68),
                                 (240, 0x67, 0x68), (237, 0x1a, 0x1b)):
            self.assertEqual((lh[offset], rh[offset]), (old, new))


class Synthetic(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = hs.fixture(hs.ADD).read_bytes()

    def compare(self, left, right, *extra):
        """`heap_compare` of two synthetic BDHb heaps, written into valid containers."""
        lp = self.write("left.vi", hs.with_heap(self.raw, left))
        rp = self.write("right.vi", hs.with_heap(self.raw, right))
        code, result = hs.compare_trees(lp, rp, "BDHb", None, None, *extra)
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        return result["heap_compare"]

    def check_rows(self, hc, expected):
        """`expected`: (state, match, left index, right index) per row."""
        rows = hc["differences"]["rows"]
        got = [(r["state"], r["match"], r["left"] and r["left"]["index"],
                r["right"] and r["right"]["index"]) for r in rows]
        self.assertEqual(got, expected)
        return rows

    @staticmethod
    def leaves(*bodies):
        return [hs.leaf(172, bytes([b]) * 4) for b in bodies]

    def test_t6_insertion_and_deletion(self):
        base = self.leaves(1, 2, 3, 4, 5)
        left = hs.forest(*base)
        inserted = hs.forest(*self.leaves(9, 1, 2, 3, 4, 5))
        hc = self.compare(left, inserted)
        self.check_rows(hc, [("right_only", None, None, 1)])
        self.assertEqual((hc["summary"]["left_entries"], hc["summary"]["right_entries"]), (7, 8))
        self.assertEqual(hc["summary"]["positional_entries_differing"], 7)
        deleted = hs.forest(*self.leaves(1, 2, 4, 5))
        hc = self.compare(left, deleted)
        self.check_rows(hc, [("left_only", None, 3, None)])
        self.assertEqual((hc["summary"]["left_entries"], hc["summary"]["right_entries"]), (7, 6))
        self.assertEqual(hc["summary"]["positional_entries_differing"], 4)
        # second method for both counts
        for a, b, n in ((left, inserted, 7), (left, deleted, 4)):
            self.assertEqual(hs.positional_differing(hs.entry_tuples(a), hs.entry_tuples(b)), n)

    def test_t7_repeated_siblings_are_not_moved(self):
        a, b = hs.leaf(172, b"\x01\x01\x01\x01"), hs.leaf(172, b"\x02\x02\x02\x02")
        b2 = hs.leaf(172, b"\x03\x03\x03\x03")
        hc = self.compare(hs.forest(a, b, a, b), hs.forest(a, b2, a, b))
        self.check_rows(hc, [("changed", "ordinal", 2, 2)])
        self.assertEqual(hc["summary"]["rows"], rows_of(1, 0, 0))
        self.assertEqual(hc["summary"]["positional_entries_differing"], 1)

    def test_t8_move_and_rekey(self):
        def three(order, uids=(1, 2, 3)):
            nodes = {u: hs.node(300, hs.leaf(172, bytes([u]) * 4), hs.leaf(173, bytes([u + 10]) * 4),
                                uid=u) for u in uids}
            return hs.forest(*(nodes[u] for u in order))
        hc = self.compare(three((1, 2, 3)), three((2, 1, 3)))
        rows = self.check_rows(hc, [("moved", "uid", 1, 5)])
        self.assertEqual(rows[0]["fields"], [])
        self.assertEqual(rows[0]["detail"], {"left": {}, "right": {}})
        self.assertEqual((hc["summary"]["left_entries"], hc["summary"]["right_entries"]), (14, 14))
        self.assertEqual(hc["summary"]["positional_entries_differing"], 6)
        self.assertEqual(hc["summary"]["rows"], rows_of(0, 0, 0, 1))

        def keyed(uid):
            return hs.forest(hs.node(300, hs.leaf(172, b"\x07\x07\x07\x07"), uid=uid,
                                     attrs=((-2, 5),)))
        hc = self.compare(keyed(10), keyed(20))
        rows = self.check_rows(hc, [("changed", "ordinal", 1, 1)])
        self.assertEqual(rows[0]["fields"], ["uid"])
        self.assertEqual((rows[0]["detail"]["left"]["uid"], rows[0]["detail"]["right"]["uid"]),
                         (10, 20))
        self.assertEqual(set(rows[0]["detail"]["left"]), {"uid"})
        self.assertEqual((hc["summary"]["left_entries"], hc["summary"]["right_entries"]), (5, 5))
        self.assertEqual(hc["summary"]["positional_entries_differing"], 1)
        self.assertEqual(hc["summary"]["uid_only_rows"], 1)

    def test_t9_row_order(self):
        def side(middle, last):
            return hs.forest(hs.leaf(172, b"\x01"), hs.leaf(middle, b"\x09"),
                             hs.leaf(172, bytes([last])))
        hc = self.compare(side(300, 2), side(301, 3))
        self.check_rows(hc, [("right_only", None, None, 2), ("left_only", None, 2, None),
                             ("changed", "ordinal", 3, 3)])
        self.assertEqual([r["row"] for r in hc["differences"]["rows"]], [0, 1, 2])
        self.assertEqual(hc["differences"]["rows"][2]["fields"], ["body"])
        self.assertEqual(hc["summary"]["positional_entries_differing"], 2)

    def test_t10_same_file_twice_and_a_copy(self):
        path = hs.fixture(hs.ADD)
        copy = self.write("copy.vi", path.read_bytes())
        for other in (path, copy):
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(other=other.name, heap=heap_name):
                    code, result = hs.compare_trees(path, other, heap_name)
                    self.assertEqual((code, result["status"]), (0, "read"))
                    hc = result["heap_compare"]
                    self.assertTrue(hc["identical"])
                    self.assertEqual(hc["differences"]["rows"], [])
                    self.assertEqual(hc["differences"]["total_rows"], 0)
                    self.assertEqual(hc["summary"]["rows"], EMPTY_ROWS)
                    self.assertEqual(hc["summary"]["positional_entries_differing"], 0)
        link = self.work / "link.vi"
        try:
            os.link(path, link)
        except OSError:
            return
        code, result = hs.compare_trees(path, link, "BDHb")
        self.assertEqual((code, result["heap_compare"]["identical"]), (0, True))

    def test_t11_paging(self):
        left, right = "add-separate.vi", "subtract-separate.vi"
        full = owner(left, right, "BDHb", "--limit", "1000")
        self.assertEqual(full["differences"]["total_rows"], 18)
        page = owner(left, right, "BDHb", "--offset", "1", "--limit", "1")
        diff = page["differences"]
        self.assertEqual((diff["total_rows"], diff["offset"], diff["limit"], diff["returned"],
                          diff["next_offset"]), (18, 1, 1, 1, 2))
        self.assertEqual([r["row"] for r in diff["rows"]], [1])
        self.assertEqual(diff["rows"], full["differences"]["rows"][1:2])
        end = owner(left, right, "BDHb", "--offset", "18")
        self.assertEqual((end["differences"]["returned"], end["differences"]["rows"],
                          end["differences"]["next_offset"]), (0, [], None))
        last = owner(left, right, "BDHb", "--offset", "17", "--limit", "5")
        self.assertEqual((last["differences"]["returned"], last["differences"]["next_offset"]),
                         (1, None))
        for other in (page, end, last):
            self.assertEqual(other["summary"], full["summary"])
            self.assertEqual(other["left"], full["left"])
            self.assertEqual(other["alignment"], full["alignment"])
        default = owner(left, right, "BDHb")
        self.assertEqual((default["differences"]["limit"], default["differences"]["returned"],
                          default["differences"]["value_limit"],
                          default["differences"]["preview_length"]), (200, 18, 128, 40))


if __name__ == "__main__":
    unittest.main()
