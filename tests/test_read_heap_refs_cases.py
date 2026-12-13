"""`read-heap-refs` rows, summaries, paging and the corpus (slice 11: T2-T9, T15).

Expected values come from spec `## Tests` and the measurements file (M§4, M§6, copied below as
literals), from test-side builders (`heap_support.forest`, `leaf`, `node`) and from a test-side
scan of `read-heap-tree` pages (`heap_support.scan_refs`), never from the command's own output.
Owner-fixture and synthetic tests never skip; the corpus test (T15) skips as a whole without
`LABVIEW_ENVIRONMENT`.
"""
import unittest

import heap_support as hs
import read_support as rs

FIX = {name: hs.fixture(name) for name in hs.OWNER_HEAPS}
ADD = FIX["add-normal.vi"]
HEAP_NAMES = ("BDHb", "FPHb")
SUMMARY = ("definitions", "distinct_uids", "duplicate_uids", "references", "resolved",
           "unresolved", "ambiguous")


def summary(*values):
    return dict(zip(SUMMARY, values))


def refs(path, heap_name="BDHb"):
    """`(heap_refs of the first page, every row)` of the command."""
    return hs.refs_rows(path, heap_name)


class AddNormal(unittest.TestCase):
    """T2 and T3 (M§6.1)."""

    def test_t2_bdhb_summary_and_rows(self):
        first, rows = refs(ADD, "BDHb")
        self.assertEqual(first["summary"], summary(19, 19, 0, 13, 10, 3, 0))
        self.assertEqual(hs.triples(rows), [
            (47, 179, 97), (48, 115, 76), (49, 75, 55), (57, 73, None), (78, 113, None),
            (99, 177, None), (123, 285, 4), (128, 291, 7), (129, 179, 97), (137, 115, 76),
            (138, 294, 21), (146, 75, 55), (147, 297, 30)])
        self.assertEqual([r["ref"] for r in rows], list(range(13)))
        owners = [3, 3, 3, 55, 76, 97, 51, 127, 127, 136, 136, 145, 145]
        self.assertEqual([r["owner"]["index"] for r in rows], owners)
        for r in rows[:3]:
            self.assertEqual(r["path"], [0, 1, 3])
        row57 = rows[3]
        self.assertEqual((row57["state"], row57["target"], row57["depth"], row57["tag"],
                          row57["name"], row57["path"], row57["path_depth"],
                          row57["path_truncated"]),
                         ("unresolved", None, 6, 48, "OF__dco", [0, 1, 51, 52, 54, 55], 6, False))
        self.assertEqual(rows[8]["path"], [0, 1, 125, 126, 127])
        self.assertEqual(rows[8]["owner"]["name"], "OF__termList")
        self.assertEqual(rows[8]["name"], "SL__arrayElement")
        for r in rows:
            self.assertEqual(list(r), hs.REFS_ROW_KEYS)
            self.assertEqual(r["state"], "unresolved" if r["target"] is None else "resolved")
            self.assertEqual(r["path_depth"], r["depth"])
            if r["target"] is not None:
                self.assertEqual(list(r["target"]), hs.REFS_TARGET_KEYS)
                self.assertEqual(r["target"]["definitions"], 1)
            self.assertEqual(list(r["owner"]), hs.REFS_OWNER_KEYS)
        for ref in (0, 1, 2, 8, 9, 11):  # the three front-panel terminal entries
            self.assertEqual((rows[ref]["target"]["class"], rows[ref]["target"]["class_name"],
                              rows[ref]["target"]["name"]), (22, "SL__fPTerm", "SL__arrayElement"))
        self.assertEqual((rows[6]["target"]["class"], rows[6]["target"]["class_name"]),
                         (47, "SL__prim"))
        for ref in (7, 10, 12):
            self.assertEqual((rows[ref]["target"]["class"], rows[ref]["target"]["class_name"]),
                             (21, "SL__term"))
        self.assertEqual(rows[6]["owner"]["name"], "OF__nodeList")

    def test_t3_fphb_and_the_join(self):
        first, rows = refs(ADD, "FPHb")
        self.assertEqual(first["summary"], summary(38, 38, 0, 3, 3, 0, 0))
        self.assertEqual(hs.triples(rows), [(6, 73, 382), (7, 113, 234), (8, 177, 85)])
        for r in rows:
            self.assertEqual((r["owner"]["index"], r["owner"]["name"], r["path"]),
                             (5, "OF__ddoList", [0, 1, 5]))
            self.assertEqual((r["target"]["class"], r["target"]["class_name"]),
                             (18, "SL__fPDCO"))
        self.assertEqual(rows[0]["offset"], 47)
        # a test-side join of two commands: the BDHb uids that did not resolve are these uids
        _, bd = refs(ADD, "BDHb")
        unresolved = [r["uid"] for r in bd if r["target"] is None]
        self.assertEqual(unresolved, [r["uid"] for r in rows])


class ConstantPair(unittest.TestCase):
    """T4 (M§6.2)."""

    def test_t4_constant_1_normal(self):
        path = FIX["constant-1-normal.vi"]
        first, rows = refs(path, "BDHb")
        self.assertEqual(first["summary"], summary(13, 13, 0, 5, 4, 1, 0))
        self.assertEqual(hs.triples(rows), [(4, 124, 32), (5, 70, 11), (13, 68, None),
                                            (117, 124, 32), (118, 70, 11)])
        self.assertEqual([r["owner"]["index"] for r in rows], [3, 3, 11, 116, 116])
        self.assertEqual(rows[2]["path"], [0, 1, 7, 8, 10, 11])
        self.assertEqual(rows[4]["path"], [0, 1, 114, 115, 116])
        self.assertEqual((rows[0]["target"]["class"], rows[1]["target"]["class"]), (21, 22))
        first, rows = refs(path, "FPHb")
        self.assertEqual(first["summary"], summary(20, 20, 0, 1, 1, 0, 0))
        self.assertEqual(hs.triples(rows), [(6, 68, 83)])
        self.assertEqual(rows[0]["target"]["class"], 18)

    def test_t4_constant_2_normal(self):
        _, rows = refs(FIX["constant-2-normal.vi"], "BDHb")
        self.assertEqual(hs.triples(rows), [(4, 124, 32), (5, 70, 11), (13, 68, None),
                                            (118, 124, 32), (119, 70, 11)])


class OwnerPairs(unittest.TestCase):
    """T5: the table of M§6.2 and the lists of M§6.1."""

    COUNTS = {  # file -> (BDHb definitions, references, unresolved; FPHb the same)
        "add-normal.vi": ((19, 13, 3), (38, 3, 0)),
        "subtract-normal.vi": ((19, 13, 3), (38, 3, 0)),
        "add-separate.vi": ((19, 13, 3), (38, 3, 0)),
        "subtract-separate.vi": ((19, 13, 3), (38, 3, 0)),
        "constant-1-normal.vi": ((13, 5, 1), (20, 1, 0)),
        "constant-1-separate.vi": ((13, 5, 1), (20, 1, 0)),
        "constant-1-separate-control.vi": ((13, 5, 1), (20, 1, 0)),
        "constant-2-normal.vi": ((13, 5, 1), (20, 1, 0)),
        "constant-2-separate.vi": ((13, 5, 1), (20, 1, 0)),
    }

    def test_t5_counts_of_every_owner_file_and_heap(self):
        self.assertEqual(set(self.COUNTS), set(hs.OWNER_HEAPS))
        for name, per_heap in self.COUNTS.items():
            for heap_name, (definitions, references, unresolved) in zip(("BDHb", "FPHb"),
                                                                       per_heap):
                with self.subTest(name, heap=heap_name):
                    first, _ = refs(FIX[name], heap_name)
                    s = first["summary"]
                    self.assertEqual((s["definitions"], s["references"], s["unresolved"]),
                                     (definitions, references, unresolved))
                    self.assertEqual(first["framing"]["entries"],
                                     hs.OWNER_HEAPS[name][heap_name][0])

    def test_t5_the_entry_target_lists_and_the_uids(self):
        lists = {}
        for name in ("add-normal.vi", "subtract-normal.vi", "add-separate.vi"):
            for heap_name in ("BDHb", "FPHb"):
                _, rows = refs(FIX[name], heap_name)
                lists[name, heap_name] = rows
        for heap_name in ("BDHb", "FPHb"):
            pairs = [[(i, t) for i, _, t in hs.triples(lists[name, heap_name])]
                     for name in ("add-normal.vi", "subtract-normal.vi", "add-separate.vi")]
            self.assertEqual(pairs[0], pairs[1])
            self.assertEqual(pairs[0], pairs[2])
        # the uids of subtract-normal differ from add-normal in BDHb only (review #1248, finding 6)
        add, sub = lists["add-normal.vi", "BDHb"], lists["subtract-normal.vi", "BDHb"]
        self.assertEqual([(a["index"], a["uid"], b["uid"]) for a, b in zip(add, sub)
                          if a["uid"] != b["uid"]],
                         [(123, 285, 355), (128, 291, 374), (138, 294, 377), (147, 297, 380)])
        self.assertEqual([r["uid"] for r in lists["add-normal.vi", "FPHb"]],
                         [r["uid"] for r in lists["subtract-normal.vi", "FPHb"]])

    def test_t5_subtract_separate(self):
        _, rows = refs(FIX["subtract-separate.vi"], "BDHb")
        self.assertEqual([(i, t) for i, _, t in hs.triples(rows)], [
            (46, 96), (47, 75), (48, 54), (56, None), (77, None), (98, None), (122, 4),
            (127, 7), (128, 96), (136, 75), (137, 21), (145, 54), (146, 30)])


class SyntheticHeaps(hs.HeapWorkspace, unittest.TestCase):
    """T6-T8: heaps built with `heap_support.forest`, `leaf` and `node`."""

    def setUp(self):
        self.setUpWorkspace()

    def read(self, h, *extra):
        code, result = hs.refs_of_bytes(self, h, "BDHb", *extra)
        self.assertEqual((code, result["status"]), (0, "read"), result["message"])
        return result["heap_refs"]

    def test_t6_scope_not_tag_forward_unresolved(self):
        h = hs.forest(hs.leaf(172, uid=9), hs.node(172, uid=9), hs.leaf(172, uid=9),
                      hs.leaf(172, uid=77), hs.leaf(172))
        r = self.read(h)
        rows = r["references"]["references"]
        self.assertEqual(hs.triples(rows), [(1, 9, 2), (4, 9, 2), (5, 77, None)])
        self.assertEqual([x["state"] for x in rows], ["resolved", "resolved", "unresolved"])
        self.assertEqual(r["summary"], summary(1, 1, 0, 3, 2, 1, 0))
        self.assertEqual(r["references"]["total_references"], 3)
        self.assertEqual([x["target"]["definitions"] for x in rows[:2]], [1, 1])
        self.assertEqual([x["owner"]["index"] for x in rows], [0, 0, 0])

    def test_t7_duplicate_uid(self):
        h = hs.forest(hs.node(172, uid=5), hs.node(172, uid=5), hs.leaf(172, uid=5))
        r = self.read(h)
        rows = r["references"]["references"]
        self.assertEqual(hs.triples(rows), [(5, 5, 1)])
        self.assertEqual(rows[0]["target"]["definitions"], 2)
        self.assertEqual(r["summary"], summary(2, 1, 1, 1, 1, 0, 1))

    def test_t7_repeated_pairs_the_last_one_decides(self):
        h = hs.forest(hs.node(172, attrs=[(-3, 6)], uid=7), hs.leaf(172, uid=6),
                      hs.leaf(172, uid=7))
        r = self.read(h)
        self.assertEqual(hs.triples(r["references"]["references"]), [(3, 6, None), (4, 7, 1)])
        self.assertEqual(r["summary"], summary(1, 1, 0, 2, 1, 1, 0))
        # the same rule for a leaf: its last pair is its uid
        h = hs.forest(hs.node(172, uid=7), hs.leaf(172, attrs=[(-3, 7)], uid=8))
        r = self.read(h)
        self.assertEqual(hs.triples(r["references"]["references"]), [(3, 8, None)])

    def test_t7_a_close_entry_carrying_a_uid_neither_defines_nor_refers(self):
        h = hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.OPEN, 172),
                    hs.entry(hs.CLOSE, 172, 0, [(-3, 5)]), hs.leaf(172, uid=5),
                    hs.entry(hs.CLOSE, -7))
        r = self.read(h)
        self.assertEqual(hs.triples(r["references"]["references"]), [(3, 5, None)])
        self.assertEqual(r["summary"], summary(0, 0, 0, 1, 0, 1, 0))

    def test_t7_a_leaf_with_a_body_or_other_attributes_is_a_reference(self):
        h = hs.forest(hs.node(172, uid=5), hs.leaf(172, body=b"abcd", uid=5),
                      hs.leaf(172, attrs=[(-5, 3)], uid=5))
        r = self.read(h)
        self.assertEqual(hs.triples(r["references"]["references"]), [(3, 5, 1), (4, 5, 1)])
        self.assertEqual(r["summary"], summary(1, 1, 0, 2, 2, 0, 0))

    def test_t7_cases_in_separate_heaps_keep_their_own_summaries(self):
        h = hs.forest(hs.node(172, uid=5), hs.node(172, uid=5), hs.leaf(172, uid=5),
                      hs.leaf(172, body=b"abcd", uid=5))
        self.assertEqual(self.read(h)["summary"], summary(2, 1, 1, 2, 2, 0, 2))

    def test_t8_owner_and_path(self):
        h = hs.heap(hs.node(172, uid=4), hs.leaf(172, uid=4))
        rows = self.read(h)["references"]["references"]
        self.assertEqual((rows[0]["index"], rows[0]["depth"], rows[0]["owner"], rows[0]["path"],
                          rows[0]["path_depth"], rows[0]["path_truncated"]),
                         (2, 0, None, [], 0, False))
        for opens, truncated in ((70, True), (64, False), (65, True)):
            with self.subTest(opens=opens):
                inner = hs.leaf(172, uid=5)
                for _ in range(opens):
                    inner = hs.node(172, inner)
                row = self.read(hs.heap(inner))["references"]["references"][0]
                self.assertEqual((row["index"], row["depth"], row["path_depth"],
                                  row["path_truncated"]), (opens, opens, opens, truncated))
                self.assertEqual(row["path"], list(range(opens))[-64:])
                self.assertEqual(len(row["path"]), min(opens, 64))
                self.assertEqual(row["owner"]["index"], opens - 1)


class Paging(unittest.TestCase):
    """T9."""

    def call(self, *extra, heap_name="BDHb"):
        code, result = hs.read_refs(ADD, heap_name, None, *extra)
        self.assertEqual(code, 0, result["message"])
        return result["heap_refs"]

    def test_t9_offset_3_limit_2(self):
        r = self.call("--offset", "3", "--limit", "2")
        page = r["references"]
        self.assertEqual((page["total_references"], page["offset"], page["limit"],
                          page["returned"], page["next_offset"], page["path_limit"]),
                         (13, 3, 2, 2, 5, 64))
        self.assertEqual([(x["ref"], x["index"]) for x in page["references"]], [(3, 57), (4, 78)])

    def test_t9_past_the_end_and_the_largest_limit(self):
        r = self.call("--offset", "13")
        self.assertEqual((r["references"]["returned"], r["references"]["next_offset"],
                          r["references"]["references"]), (0, None, []))
        r = self.call("--offset", "99")
        self.assertEqual((r["references"]["returned"], r["references"]["next_offset"]), (0, None))
        r = self.call("--limit", "1000")
        self.assertEqual((r["references"]["returned"], r["references"]["next_offset"]),
                         (13, None))
        r = self.call("--offset", "12", "--limit", "1")
        self.assertEqual((r["references"]["returned"], r["references"]["next_offset"]), (1, None))

    def test_t9_summary_and_framing_do_not_depend_on_the_page(self):
        whole = self.call()
        for extra in (("--offset", "3", "--limit", "2"), ("--offset", "13"), ("--limit", "1")):
            with self.subTest(extra):
                r = self.call(*extra)
                for key in hs.REFS_KEYS[:-1]:
                    self.assertEqual(r[key], whole[key])


class Corpus(unittest.TestCase):
    """T15: every corpus heap against a scan of `read-heap-tree` pages (the second method)."""

    EXPECTED = {"BDHb": (87365, 52703, 50968, 1735, 0), "FPHb": (37593, 5157, 5157, 0, 0)}

    def test_t15_coverage_and_second_method(self):
        rs.require_cache(self)
        paths = hs.corpus_paths()
        self.assertEqual(len(paths), 451)
        totals = {name: [0, 0, 0, 0, 0] for name in HEAP_NAMES}
        with_refs = same = 0
        problems = []
        for path in paths:
            for heap_name in HEAP_NAMES:
                first, rows = hs.refs_rows(path, heap_name)
                expected, scanned = hs.scan_refs(hs.all_entries(path, heap_name))
                got = [(r["index"], r["uid"], None if r["target"] is None else r["target"]["index"],
                        None if r["owner"] is None else r["owner"]["index"], r["path"])
                       for r in rows]
                if first["summary"] == expected and got == scanned:
                    same += 1
                else:
                    problems.append((path.name, heap_name))
                s = first["summary"]
                for slot, key in enumerate(("definitions", "references", "resolved", "unresolved",
                                            "duplicate_uids")):
                    totals[heap_name][slot] += s[key]
                with_refs += s["references"] > 0
        self.assertEqual(problems[:5], [])
        self.assertEqual(same, 902)
        self.assertEqual({k: tuple(v) for k, v in totals.items()}, self.EXPECTED)
        self.assertEqual(with_refs, 837)


if __name__ == "__main__":
    unittest.main()
