"""`read-heap-values` decoding, rows, summaries, paging and the corpus (slice 12: T2-T7, T12, T13).

Expected values come from spec `## Tests` and the measurements file (M§3-M§6, copied below as
literals), from test-side builders (`heap_support.forest`, `leaf`, `node`) and from a test-side
scan of `read-heap-tree` pages (`heap_support.scan_values`, the rule table typed again), never
from the command's own output. Owner-fixture and synthetic tests never skip; the corpus tests
(T12, T13) skip as a whole without `LABVIEW_ENVIRONMENT`.
"""
import unittest

import heap_support as hs
import read_support as rs
from lvagent import heapnames

FIX = {name: hs.fixture(name) for name in hs.OWNER_HEAPS}
ADD = FIX["add-normal.vi"]
SUBTRACT = FIX["subtract-normal.vi"]
ADDS = ("add-normal.vi", "add-separate.vi", "subtract-normal.vi", "subtract-separate.vi")
CONSTS = ("constant-1-normal.vi", "constant-1-separate.vi", "constant-1-separate-control.vi",
          "constant-2-normal.vi", "constant-2-separate.vi")
DEFAULT_CONTEXT_TAG = 6  # OF__activeYScale outside the event context
TEXT_CLASS = 1  # SL__textHair: the class context of the text row
EVENT_CLASS = 929  # SL__eventSpec: the class whose tag list names tag 6 OF__ddoUID


def values(path, heap_name="BDHb", tag=None):
    """`(heap_values of the first page, every row)` of the command."""
    return hs.values_rows(path, heap_name, tag)


def by_index(rows):
    return {r["index"]: r for r in rows}


def enclosing(row, key="index"):
    return [e[key] for e in row["enclosing"]]


class SyntheticRules(hs.HeapWorkspace, unittest.TestCase):
    """T2: the decode table on synthetic leaves (entry 0 is the root, leaves follow)."""

    def setUp(self):
        self.setUpWorkspace()

    def rows(self, *parts):
        code, result = hs.values_of_bytes(self, hs.forest(*parts))
        self.assertEqual(code, 0, result["message"])
        return result["heap_values"]["values"]["rows"]

    def test_t2_rect_tags(self):
        body = bytes.fromhex("ff3800000010 7fff".replace(" ", ""))
        for tag, name in ((14, "OF__bounds"), (266, "OF__termBounds")):
            with self.subTest(name):
                row, = self.rows(hs.leaf(tag, body))
                self.assertEqual((row["name"], row["kind"], row["state"], row["reason"]),
                                 (name, "rect", "decoded", None))
                self.assertEqual(row["value"], {"ints": [-200, 0, 16, 32767]})
                self.assertEqual(row["body"], {"offset": row["body"]["offset"], "length": 8,
                                               "hex": "ff380000" "00107fff"})
                row, = self.rows(hs.leaf(tag, body[:7]))
                self.assertEqual((row["state"], row["reason"], row["value"]),
                                 ("raw", "length", None))
                self.assertEqual(row["body"]["hex"], body[:7].hex())

    def test_t2_integer_tags(self):
        for tag, name in ((191, "OF__parmIndex"), (202, "OF__primIndex"), (203, "OF__primResID")):
            with self.subTest(name):
                self.assertEqual(self.rows(hs.leaf(tag, b"\xff"))[0]["value"], {"int": -1})
                self.assertEqual(self.rows(hs.leaf(tag, b"\x80" + b"\x00" * 7))[0]["value"],
                                 {"int": -9223372036854775808})
                self.assertEqual(self.rows(hs.leaf(tag, b"\x01\x02\x03"))[0]["value"],
                                 {"int": 0x010203})
                row = self.rows(hs.leaf(tag, b"\x00" * 9))[0]
                self.assertEqual((row["name"], row["state"], row["reason"], row["value"]),
                                 (name, "raw", "length", None))

    def test_t2_type_id(self):
        row, = self.rows(hs.leaf(283, b"\x01\x00"))
        self.assertEqual((row["name"], row["kind"], row["value"]),
                         ("OF__typeDesc", "typeid", {"typeid": 256}))
        row, = self.rows(hs.leaf(283, b"\x80"))
        self.assertEqual(row["value"], {"typeid": -128})
        row, = self.rows(hs.leaf(283, b"\x01" * 9))
        self.assertEqual((row["state"], row["value"]), ("raw", None))

    def test_t2_constant_widths(self):
        cases = {b"\xff": (-1, 255), bytes(4 * [255]): (-1, 4294967295),
                 bytes(8 * [255]): (-1, 18446744073709551615), b"\x00\x01": (1, 1),
                 b"\x80\x00": (-32768, 32768)}
        for body, (signed, unsigned) in cases.items():
            with self.subTest(body.hex()):
                row, = self.rows(hs.leaf(589, body))
                self.assertEqual((row["name"], row["kind"], row["state"], row["value"]),
                                 ("OF__ConstValue", "const", "decoded",
                                  {"be_signed": signed, "be_unsigned": unsigned}))
        for length in (3, 5, 6, 7, 9, 200):
            with self.subTest(length=length):
                row, = self.rows(hs.leaf(589, b"\x01" * length))
                self.assertEqual((row["state"], row["reason"], row["value"]),
                                 ("raw", "length", None))
                self.assertEqual(row["body"]["length"], length)

    def test_t2_open_close_and_bodyless_entries_are_no_rows(self):
        self.assertEqual(self.rows(hs.node(283, hs.leaf(5, b""))), [])
        self.assertEqual(self.rows(hs.leaf(283, b"")), [])
        self.assertEqual(self.rows(hs.leaf(5, b"\x01")), [])  # an unselected tag with a body
        code, result = hs.values_of_bytes(self, hs.forest(hs.node(14, hs.leaf(5, b""))))
        self.assertEqual((code, result["heap_values"]["summary"]["rows"]), (0, 0))

    def test_t2_tag_6_is_a_row_only_under_the_event_context(self):
        self.assertEqual(self.rows(hs.leaf(DEFAULT_CONTEXT_TAG, b"\x05")), [])
        row, = self.rows(hs.node(5, hs.leaf(DEFAULT_CONTEXT_TAG, b"\x05"),
                                 attrs=[(-2, EVENT_CLASS)]))
        self.assertEqual((row["name"], row["tag"], row["kind"], row["value"]),
                         ("OF__ddoUID", 6, "int", {"int": 5}))
        self.assertEqual(row["depth"], 2)
        # the context ends with the open entry that set it
        rows = self.rows(hs.node(5, attrs=[(-2, EVENT_CLASS)]), hs.leaf(DEFAULT_CONTEXT_TAG, b"\x05"))
        self.assertEqual(rows, [])

    def test_t2_a_selected_name_with_another_tag_is_no_row_and_the_name_must_match(self):
        # tag 191 under the default context is OF__parmIndex; an extended tag form is the same row
        row, = self.rows(hs.leaf(191, b"\x07", extended=True))
        self.assertEqual((row["tag"], row["name"], row["value"]), (191, "OF__parmIndex", {"int": 7}))

    def test_t2_rows_in_heap_order_with_index_offset_and_depth(self):
        rows = self.rows(hs.leaf(191, b"\x01"), hs.node(5, hs.leaf(202, b"\x02")),
                         hs.leaf(203, b"\x00\x03"))
        self.assertEqual([(r["ref"], r["index"], r["depth"], r["name"]) for r in rows],
                         [(0, 1, 1, "OF__parmIndex"), (1, 3, 2, "OF__primIndex"),
                          (2, 5, 1, "OF__primResID")])
        self.assertEqual([enclosing(r) for r in rows], [[0], [0, 2], [0]])
        self.assertEqual([r["offset"] for r in rows], sorted(r["offset"] for r in rows))
        for r in rows:
            self.assertEqual(list(r), hs.VALUES_ROW_KEYS)
            for e in r["enclosing"]:
                self.assertEqual(list(e), hs.VALUES_ENCLOSING_KEYS)

    def test_t2_enclosing_is_the_innermost_four_outermost_first(self):
        deep = hs.leaf(191, b"\x01")
        for uid in range(6):
            deep = hs.node(5, deep, uid=100 + uid, attrs=[(-2, 21)])
        rows = self.rows(deep)
        row, = rows
        self.assertEqual(row["depth"], 7)
        self.assertEqual(len(row["enclosing"]), 4)
        # entries 0 (root) and 1..6 (the six nodes, outermost first): the innermost four are 3..6
        self.assertEqual(enclosing(row), [3, 4, 5, 6])
        self.assertEqual([e["uid"] for e in row["enclosing"]], [103, 102, 101, 100])
        self.assertEqual([e["class"] for e in row["enclosing"]], [21] * 4)
        self.assertEqual([e["class_name"] for e in row["enclosing"]], ["SL__term"] * 4)
        row, = self.rows(hs.leaf(191, b"\x01"))
        self.assertEqual(row["enclosing"], [{"index": 0, "name": "SL__rootObject", "class": None,
                                             "class_name": None, "uid": None}])

    def test_t2_enclosing_closes_pop(self):
        rows = self.rows(hs.node(5, hs.node(5, hs.leaf(191, b"\x01")), hs.leaf(191, b"\x02")))
        self.assertEqual([enclosing(r) for r in rows], [[0, 1, 2], [0, 1]])

    def test_t2_a_depth_zero_row_has_no_enclosing(self):
        h = hs.heap(hs.leaf(191, b"\x01"))
        code, result = hs.values_of_bytes(self, h)
        self.assertEqual(code, 0, result["message"])
        row, = result["heap_values"]["values"]["rows"]
        self.assertEqual((row["depth"], row["enclosing"]), (0, []))

    def test_t2_a_close_entry_with_a_selected_tag_and_body_is_no_row(self):
        close = hs.entry(hs.CLOSE, 283, 1, (), b"\x01")
        h = hs.heap(hs.entry(hs.OPEN, 283), close)
        code, result = hs.values_of_bytes(self, h)
        self.assertEqual((code, result["heap_values"]["summary"]["rows"]), (0, 0))


class Constants(unittest.TestCase):
    """T3: the constants of the owner files (M§5)."""

    def test_t3_constant_rows(self):
        cases = {"constant-1-normal.vi": (105, 540, "00000001", 1),
                 "constant-1-separate.vi": (105, 540, "00000001", 1),
                 "constant-1-separate-control.vi": (105, 540, "00000001", 1),
                 "constant-2-normal.vi": (106, 544, "00000002", 2),
                 "constant-2-separate.vi": (106, 544, "00000002", 2)}
        for name, (index, offset, hex_, number) in cases.items():
            with self.subTest(name):
                first, rows = values(FIX[name], "BDHb", "OF__ConstValue")
                self.assertEqual(first["values"]["total_rows"], 1)
                self.assertEqual(first["values"]["tag"], "OF__ConstValue")
                row, = rows
                self.assertEqual((row["ref"], row["index"], row["offset"], row["depth"],
                                  row["tag"], row["name"], row["kind"], row["state"]),
                                 (0, index, offset, 7, 589, "OF__ConstValue", "const", "decoded"))
                self.assertEqual(row["body"], {"offset": offset + 2, "length": 4, "hex": hex_})
                self.assertEqual(row["value"], {"be_signed": number, "be_unsigned": number})
                self.assertEqual(enclosing(row), [8, 10, 32, 34])
                self.assertEqual(enclosing(row, "class"), [29, None, 21, 19])
                self.assertEqual(enclosing(row, "uid"), [7, None, 124, 118])
                self.assertEqual(enclosing(row, "name")[1:2], ["OF__termList"])
                self.assertEqual(enclosing(row, "name")[0], "SL__arrayElement")
                self.assertEqual(enclosing(row, "name")[3], "OF__dco")
                self.assertEqual(enclosing(row, "class_name")[3], "SL__bDConstDCO")
                self.assertEqual(enclosing(row, "class_name")[2], "SL__term")

    def test_t3_the_front_panel_heap_has_no_constant_row(self):
        for name in CONSTS:
            with self.subTest(name):
                first, rows = values(FIX[name], "FPHb", "OF__ConstValue")
                self.assertEqual((first["values"]["total_rows"], rows), (0, []))
                self.assertEqual(first["values"]["next_offset"], None)

    def test_t3_the_typeid_rows_beside_the_constant(self):
        _, rows = values(FIX["constant-1-normal.vi"], "BDHb", "OF__typeDesc")
        self.assertEqual([(r["index"], r["value"]) for r in rows if r["index"] in (35, 102)],
                         [(35, {"typeid": 3}), (102, {"typeid": 4})])


class AddTerms(unittest.TestCase):
    """T4: the Add node of `add-normal` (M§6)."""

    def test_t4_parm_index_rows(self):
        _, rows = values(ADD, "BDHb", "OF__parmIndex")
        self.assertEqual(hs.pairs(rows), [(27, "OF__parmIndex", {"int": 1}),
                                          (37, "OF__parmIndex", {"int": 2})])
        self.assertEqual([enclosing(r) for r in rows], [[4, 6, 21, 23], [4, 6, 30, 32]])
        self.assertEqual([r["offset"] for r in rows], [154, 206])
        self.assertEqual([r["body"]["hex"] for r in rows], ["01", "02"])

    def test_t4_prim_index_rows(self):
        _, rows = values(ADD, "BDHb", "OF__primIndex")
        self.assertEqual([(r["index"], r["value"]) for r in rows],
                         [(13, {"int": 103}), (26, {"int": 103}), (36, {"int": 103}),
                          (45, {"int": 103})])
        self.assertEqual([enclosing(r)[2] for r in rows[:3]], [7, 21, 30])
        self.assertEqual(enclosing(rows[3]), [0, 1, 3, 4])
        self.assertEqual({r["body"]["hex"] for r in rows}, {"67"})

    def test_t4_prim_res_id_row(self):
        _, rows = values(ADD, "BDHb", "OF__primResID")
        row, = rows
        self.assertEqual((row["index"], row["value"], row["body"]["hex"]),
                         (44, {"int": 1050}, "041a"))

    def test_t4_term_bounds_rows(self):
        _, rows = values(ADD, "BDHb", "OF__termBounds")
        self.assertEqual([(r["index"], r["value"]["ints"]) for r in rows],
                         [(12, [0, 10, 21, 21]), (25, [10, 0, 21, 10]), (35, [0, 0, 10, 10])])
        self.assertEqual(rows[0]["body"]["hex"], "0000000a00150015")

    def test_t4_the_term_of_a_prim_index_row_without_a_parm_index_row(self):
        _, prim = values(ADD, "BDHb", "OF__primIndex")
        _, parm = values(ADD, "BDHb", "OF__parmIndex")

        def terms(rows):
            return {e["index"] for r in rows for e in r["enclosing"] if e["class"] == 21}

        self.assertEqual(terms(prim) - terms(parm), {7})
        self.assertEqual(terms(parm), {21, 30})


class SubtractVersusAdd(unittest.TestCase):
    """T5: Subtract against Add (M§6)."""

    def test_t5_subtract_normal(self):
        _, add = values(ADD, "BDHb")
        _, sub = values(SUBTRACT, "BDHb")
        self.assertEqual([(i, n) for i, n, _ in hs.pairs(sub)], [(i, n) for i, n, _ in hs.pairs(add)])
        self.assertEqual(len(sub), 21)
        got, want = by_index(sub), by_index(add)
        for index in (13, 26, 36, 45):
            self.assertEqual(got[index]["value"], {"int": 104})
            self.assertEqual(want[index]["value"], {"int": 103})
        self.assertEqual(got[44]["value"], {"int": 1051})
        self.assertEqual(got[58]["value"]["ints"], [328, 247, 366, 285])
        self.assertEqual(got[79]["value"]["ints"], [380, 248, 418, 286])
        self.assertEqual(want[58]["value"]["ints"], [309, 248, 347, 286])
        self.assertEqual(want[79]["value"]["ints"], [382, 246, 420, 284])
        differing = {13, 26, 36, 45, 44, 58, 79}
        same = [i for i in got if i not in differing]
        self.assertEqual(len(same), 14)
        for index in same:
            self.assertEqual(got[index]["value"], want[index]["value"], index)

    def test_t5_add_separate_equals_add_normal(self):
        _, add = values(ADD, "BDHb")
        _, separate = values(FIX["add-separate.vi"], "BDHb")
        self.assertEqual(hs.pairs(separate), hs.pairs(add))

    def test_t5_subtract_separate(self):
        _, add = values(ADD, "BDHb")
        _, sep = values(FIX["subtract-separate.vi"], "BDHb")
        self.assertEqual(len(sep), 21)
        self.assertEqual([n for _, n, _ in hs.pairs(sep)], [n for _, n, _ in hs.pairs(add)])
        want = hs.pairs(add)
        for (index, name, value), (_, _, expect) in zip(hs.pairs(sep), want):
            if name == "OF__primIndex":
                expect = {"int": 104}
            elif name == "OF__primResID":
                expect = {"int": 1051}
            self.assertEqual(value, expect, (index, name))
        got = by_index(sep)
        self.assertEqual([i for i, n, _ in hs.pairs(sep) if n == "OF__primIndex"], [13, 26, 36, 44])
        self.assertEqual((got[43]["name"], got[43]["offset"], got[43]["value"]),
                         ("OF__primResID", 229, {"int": 1051}))
        # entries after entry 40 are one lower than in add-normal
        self.assertEqual([i for i, _, _ in hs.pairs(sep)][-9:],
                         [i - 1 for i, _, _ in hs.pairs(add)][-9:])


class Summaries(unittest.TestCase):
    """T6: summaries of the nine owner files and both heaps (M§4)."""

    def test_t6_counts(self):
        for name in ADDS + CONSTS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(name, heap=heap_name):
                    code, result = hs.read_values(FIX[name], heap_name)
                    self.assertEqual(code, 0)
                    s = result["heap_values"]["summary"]
                    adds = name in ADDS
                    want = {"BDHb": (21, 21, 0) if adds else (10, 10, 0),
                            "FPHb": (34, 34, 0) if adds else (16, 16, 0)}[heap_name]
                    # slice 13: the text rows of the second method (M§Fixtures) come on top
                    texts = hs.second_text_rows(hs.heap_of(FIX[name].read_bytes(), heap_name))
                    want = (want[0] + len(texts), want[1] + len(texts), want[2])
                    self.assertEqual((s["rows"], s["decoded"], s["raw"]), want)
                    self.assertEqual(s["rows"], s["decoded"] + s["raw"])
                    self.assertEqual(list(s), hs.VALUES_SUMMARY_KEYS)
                    self.assertEqual([list(b) for b in s["by_name"]],
                                     [hs.VALUES_BY_NAME_KEYS] * 9)
                    self.assertEqual([b["name"] for b in s["by_name"]], hs.VALUES_NAMES)
                    self.assertEqual([b["kind"] for b in s["by_name"]],
                                     ["rect", "rect", "typeid", "int", "int", "int", "int", "const",
                                      "text"])
                    self.assertEqual(sum(b["decoded"] + b["raw"] for b in s["by_name"]), s["rows"])

    def test_t6_by_name(self):
        def counts(path, heap_name):
            _, result = hs.read_values(path, heap_name)
            return {b["name"]: (b["decoded"], b["raw"])
                    for b in result["heap_values"]["summary"]["by_name"]}

        want = {"OF__bounds": (8, 0), "OF__termBounds": (3, 0), "OF__typeDesc": (3, 0),
                "OF__parmIndex": (2, 0), "OF__primIndex": (4, 0), "OF__primResID": (1, 0),
                "OF__ddoUID": (0, 0), "OF__ConstValue": (0, 0), "OF__text": (0, 0)}
        self.assertEqual(counts(ADD, "BDHb"), want)
        self.assertEqual(counts(FIX["constant-1-normal.vi"], "BDHb"),
                         {"OF__bounds": (7, 0), "OF__termBounds": (0, 0), "OF__typeDesc": (2, 0),
                          "OF__parmIndex": (0, 0), "OF__primIndex": (0, 0),
                          "OF__primResID": (0, 0), "OF__ddoUID": (0, 0),
                          "OF__ConstValue": (1, 0), "OF__text": (0, 0)})
        fp = counts(ADD, "FPHb")
        self.assertEqual((fp["OF__bounds"], fp["OF__typeDesc"]), ((28, 0), (6, 0)))
        self.assertEqual(fp["OF__text"], (4, 0))  # M§Fixtures: Pane, result, y, x
        self.assertEqual(sum(v[0] + v[1] for v in fp.values()), 34 + 4)

    def test_t6_a_raw_row_counts_in_raw(self):
        # synthetic: one decoded and two raw constants
        import tempfile
        import pathlib
        import shutil
        tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-values-"))
        self.addCleanup(shutil.rmtree, tmp)
        raw = ADD.read_bytes()
        h = hs.forest(hs.leaf(589, b"\x00\x00\x00\x01"), hs.leaf(589, b"\x01\x02\x03"),
                      hs.leaf(589, b"\x01" * 130))
        path = tmp / "synthetic.vi"
        path.write_bytes(hs.with_heap(raw, h))
        code, result = hs.read_values(path, "BDHb")
        self.assertEqual(code, 0)
        s = result["heap_values"]["summary"]
        self.assertEqual((s["rows"], s["decoded"], s["raw"]), (3, 1, 2))
        self.assertEqual(s["by_name"][7], {"name": "OF__ConstValue", "kind": "const",
                                           "decoded": 1, "raw": 2})
        big = result["heap_values"]["values"]["rows"][2]
        self.assertEqual((big["state"], big["reason"], big["value"]), ("raw", "length", None))
        self.assertEqual(list(big["body"]), ["offset", "length", "hex", "preview_hex", "sha256"])
        self.assertIsNone(big["body"]["hex"])
        self.assertEqual(big["body"]["preview_hex"], "01" * 40)


class Paging(unittest.TestCase):
    """T7: the page and the filter."""

    def test_t7_offset_5_limit_4(self):
        code, result = hs.read_values(ADD, "BDHb", None, "--offset", "5", "--limit", "4")
        self.assertEqual(code, 0)
        page = result["heap_values"]["values"]
        self.assertEqual(list(page), hs.VALUES_BLOCK_KEYS)
        self.assertEqual((page["tag"], page["total_rows"], page["offset"], page["limit"],
                          page["returned"], page["next_offset"], page["enclosing_limit"]),
                         (None, 21, 5, 4, 4, 9, 4))
        self.assertEqual([r["ref"] for r in page["rows"]], [5, 6, 7, 8])

    def test_t7_filtered_pages_count_filtered_rows(self):
        code, result = hs.read_values(ADD, "BDHb", None, "--tag", "OF__parmIndex", "--offset", "1")
        self.assertEqual(code, 0)
        page = result["heap_values"]["values"]
        self.assertEqual((page["tag"], page["total_rows"], page["returned"], page["next_offset"]),
                         ("OF__parmIndex", 2, 1, None))
        row, = page["rows"]
        self.assertEqual((row["ref"], row["index"]), (1, 37))

    def test_t7_past_the_end_and_the_last_page(self):
        code, result = hs.read_values(ADD, "BDHb", None, "--offset", "21")
        page = result["heap_values"]["values"]
        self.assertEqual((code, page["returned"], page["rows"], page["next_offset"],
                          page["total_rows"]), (0, 0, [], None, 21))
        code, result = hs.read_values(ADD, "BDHb", None, "--offset", "20", "--limit", "5")
        page = result["heap_values"]["values"]
        self.assertEqual((page["returned"], page["next_offset"]), (1, None))
        code, result = hs.read_values(ADD, "BDHb", None, "--offset", "20", "--limit", "1")
        self.assertIsNone(result["heap_values"]["values"]["next_offset"])
        code, result = hs.read_values(ADD, "BDHb", None, "--offset", "19", "--limit", "1")
        self.assertEqual(result["heap_values"]["values"]["next_offset"], 20)

    def test_t7_a_heap_without_selected_rows(self):
        code, result = hs.read_values(FIX["constant-1-normal.vi"], "FPHb", None, "--tag",
                                      "OF__primIndex")
        page = result["heap_values"]["values"]
        self.assertEqual((code, page["total_rows"], page["returned"], page["next_offset"]),
                         (0, 0, 0, None))

    def test_t7_summary_and_framing_do_not_depend_on_page_or_tag(self):
        _, base = hs.read_values(ADD, "BDHb")
        for extra in (("--offset", "5", "--limit", "4"), ("--tag", "OF__bounds"),
                      ("--tag", "OF__ddoUID"), ("--tag", "OF__ConstValue", "--offset", "3"),
                      ("--offset", "100")):
            with self.subTest(extra=extra):
                _, other = hs.read_values(ADD, "BDHb", None, *extra)
                for key in ("summary", "framing", "rules", "names", "selected", "block",
                            "save_versions", "compression"):
                    self.assertEqual(other["heap_values"][key], base["heap_values"][key], key)

    def test_t7_pages_join_to_the_whole_list(self):
        _, whole = values(ADD, "BDHb")
        joined, offset = [], 0
        while offset is not None:
            _, result = hs.read_values(ADD, "BDHb", None, "--offset", str(offset), "--limit", "4")
            page = result["heap_values"]["values"]
            joined += page["rows"]
            offset = page["next_offset"]
        self.assertEqual(joined, whole)
        self.assertEqual([r["ref"] for r in whole], list(range(21)))

    def test_t7_every_tag_name_filters_its_own_rows(self):
        _, whole = values(ADD, "BDHb")
        for name in hs.VALUES_NAMES:
            with self.subTest(name):
                first, rows = values(ADD, "BDHb", name)
                self.assertEqual(hs.pairs(rows), [p for p in hs.pairs(whole) if p[1] == name])
                self.assertEqual(first["values"]["total_rows"], len(rows))
                self.assertEqual([r["ref"] for r in rows], list(range(len(rows))))


class SecondMethod(unittest.TestCase):
    """The rows of the owner files against a scan of `read-heap-tree` pages."""

    def test_rows_equal_the_scan_of_tree_pages(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(name, heap=heap_name):
                    first, rows = values(FIX[name], heap_name)
                    scanned = hs.scan_values(hs.all_entries(FIX[name], heap_name))
                    self.assertEqual([(i, n, v) for i, n, v, _ in scanned], hs.pairs(rows))
                    rows_, decoded, raw, by_name = hs.values_summary(scanned)
                    s = first["summary"]
                    self.assertEqual((s["rows"], s["decoded"], s["raw"]), (rows_, decoded, raw))
                    self.assertEqual({b["name"]: (b["decoded"], b["raw"]) for b in s["by_name"]},
                                     by_name)


class TextRules(hs.HeapWorkspace, unittest.TestCase):
    """Slice 13, T1-T4: the ninth row `OF__text` on synthetic leaves (class 1 names tag 3)."""

    def setUp(self):
        self.setUpWorkspace()

    def values(self, parts, *extra):
        code, result = hs.values_of_bytes(self, hs.forest(*parts), "BDHb", *extra)
        self.assertEqual(code, 0, result["message"])
        return result["heap_values"]

    def rows(self, *parts):
        return self.values(parts)["values"]["rows"]

    def text_rows(self, *leaves):
        """The rows of `leaves` placed under a tag 270 node with class 1."""
        return self.rows(hs.node(270, *leaves, attrs=[(-2, TEXT_CLASS)]))

    def test_t1_decoding(self):
        bodies = [(b"x", "decoded", None, {"text": "x"}), (b"\x00", "decoded", None, {"text": "\u0000"}),
                  (b"a\nb", "decoded", None, {"text": "a\nb"}),
                  (b"A" * 128, "decoded", None, {"text": "A" * 128}),
                  (b"\x7f", "decoded", None, {"text": "\x7f"}),
                  (b"A" * 129, "raw", "length", None), (b"\xe9", "raw", "encoding", None),
                  (b"A" * 127 + b"\x80", "raw", "encoding", None),
                  (b"A" * 128 + b"\xe9", "raw", "length", None)]  # the order: length first
        rows = self.text_rows(*[hs.leaf(3, body) for body, *_ in bodies])
        self.assertEqual(len(rows), len(bodies))
        for row, (body, state, reason, value) in zip(rows, bodies):
            with self.subTest(body[:6]):
                self.assertEqual(list(row), hs.VALUES_ROW_KEYS)
                self.assertEqual((row["tag"], row["name"], row["kind"]), (3, "OF__text", "text"))
                self.assertEqual((row["state"], row["reason"], row["value"]), (state, reason, value))
                self.assertEqual(row["body"]["length"], len(body))
                if len(body) <= 128:
                    self.assertEqual(row["body"]["hex"], body.hex())
                else:
                    self.assertIsNone(row["body"]["hex"])
                    self.assertEqual(row["body"]["preview_hex"], body[:40].hex())
        self.assertEqual(len(rows[3]["body"]["hex"]), 256)
        # the same states from the test-side restatement of the spec's steps
        self.assertEqual([(r["state"], r["reason"], r["value"]) for r in rows],
                         [hs.text_state(body) for body, *_ in bodies])

    def test_t2_the_name_rule(self):
        self.assertEqual(self.rows(hs.leaf(3, b"x")), [])  # default context: OF__activePlot
        self.assertEqual(self.rows(hs.node(270, hs.leaf(3, b"x"), attrs=[(-2, 0)])), [])
        self.assertEqual(heapnames.tag_name(3, ("class", 0)), "OF__text")  # named, but no row
        self.assertEqual(self.rows(hs.node(270, hs.leaf(3, b"x"), attrs=[(-2, 2)])), [])
        row, = self.text_rows(hs.leaf(3, b"x"))
        self.assertEqual((row["name"], row["value"], row["depth"]), ("OF__text", {"text": "x"}, 2))
        # the extended tag form and a parent other than tag 270
        row, = self.text_rows(hs.leaf(3, b"y", extended=True))
        self.assertEqual((row["tag"], row["value"]), (3, {"text": "y"}))
        row, = self.rows(hs.node(5, hs.leaf(3, b"z"), attrs=[(-2, TEXT_CLASS)]))
        self.assertEqual(row["value"], {"text": "z"})
        # no body, an open entry and a close entry with tag 3 are no rows
        self.assertEqual(self.text_rows(hs.leaf(3, b"")), [])
        self.assertEqual(self.rows(hs.node(5, hs.node(3, hs.leaf(5, b"")), attrs=[(-2, 1)])), [])
        close = hs.entry(hs.CLOSE, 3, 1, (), b"x")
        h = hs.heap(hs.entry(hs.OPEN, 3, 0, [(-2, 1)]), close)
        code, result = hs.values_of_bytes(self, h)
        self.assertEqual((code, result["heap_values"]["summary"]["rows"]), (0, 0))
        # the class context ends with the open entry that set it
        self.assertEqual(self.rows(hs.node(270, attrs=[(-2, 1)]), hs.leaf(3, b"x")), [])
        # a node without class inside a class 1 node keeps the class; a class 0 node inside ends it
        rows = self.rows(hs.node(270, hs.node(5, hs.leaf(3, b"a")),
                                 hs.node(6, hs.leaf(3, b"b"), attrs=[(-2, 0)]), hs.leaf(3, b"c"),
                                 attrs=[(-2, 1)]))
        self.assertEqual([r["value"]["text"] for r in rows], ["a", "c"])
        # depth and enclosing (innermost four, outermost first) under an OF__ddo
        ddo = hs.node(52, hs.node(6, hs.node(7, hs.node(270, hs.leaf(3, b"result"), uid=9,
                                                         attrs=[(-2, 1)]), uid=8), uid=7),
                      uid=62)
        row, = self.rows(ddo)
        self.assertEqual((row["depth"], row["value"]), (5, {"text": "result"}))
        self.assertEqual(enclosing(row), [1, 2, 3, 4])
        self.assertEqual([e["uid"] for e in row["enclosing"]], [62, 7, 8, 9])
        self.assertEqual(row["enclosing"][-1]["class"], 1)
        self.assertEqual(row["enclosing"][-1]["name"], "OF__textRec")

    def test_t3_summary(self):
        leaves = [hs.leaf(3, b) for b in (b"x", b"\x00", b"A" * 129, b"\xe9", b"A" * 128)]
        mixed = [hs.leaf(191, b"\x01"), hs.leaf(589, b"\x01" * 3), hs.leaf(283, b"\x03")]
        values = self.values([hs.node(270, *leaves, attrs=[(-2, 1)])] + mixed)
        s = values["summary"]
        self.assertEqual((s["rows"], s["decoded"], s["raw"]), (8, 5, 3))
        self.assertEqual([b["name"] for b in s["by_name"]], hs.VALUES_NAMES)
        self.assertEqual(len(s["by_name"]), 9)
        self.assertEqual(s["by_name"][8], {"name": "OF__text", "kind": "text", "decoded": 3, "raw": 2})
        self.assertEqual(s["by_name"][7]["name"], "OF__ConstValue")
        self.assertEqual([(b["decoded"], b["raw"]) for b in s["by_name"][:8]],
                         [(0, 0), (0, 0), (1, 0), (1, 0), (0, 0), (0, 0), (0, 0), (0, 1)])

    def test_t4_table_and_filter(self):
        parts = [hs.leaf(191, b"\x01"), hs.node(270, hs.leaf(3, b"a"), hs.leaf(3, b"\xe9"),
                                                   hs.leaf(3, b"c"), attrs=[(-2, 1)]),
                 hs.leaf(202, b"\x02")]
        values = self.values(parts)
        self.assertEqual(values["rules"], hs.VALUES_RULES)
        self.assertEqual(len(values["rules"]), 9)
        page = self.values(parts, "--tag", "OF__text")["values"]
        self.assertEqual([r["name"] for r in page["rows"]], ["OF__text"] * 3)
        self.assertEqual((page["tag"], page["total_rows"], page["offset"], page["limit"],
                          page["returned"], page["next_offset"]), ("OF__text", 3, 0, 200, 3, None))
        page = self.values(parts, "--tag", "OF__text", "--offset", "1", "--limit", "1")["values"]
        self.assertEqual((page["total_rows"], page["returned"], page["next_offset"], page["rows"][0]["ref"]),
                         (3, 1, 2, 1))
        # pages join to the whole list; the other names still filter their own rows
        joined, offset = [], 0
        while offset is not None:
            page = self.values(parts, "--tag", "OF__text", "--offset", str(offset),
                               "--limit", "2")["values"]
            joined += page["rows"]
            offset = page["next_offset"]
        self.assertEqual([r["index"] for r in joined], [3, 4, 5])
        for name, count in (("OF__parmIndex", 1), ("OF__primIndex", 1), ("OF__bounds", 0)):
            self.assertEqual(self.values(parts, "--tag", name)["values"]["total_rows"], count)
        code, result = hs.values_of_bytes(self, hs.forest(*parts), "BDHb", "--tag", "OF__tenth")
        self.assertEqual((code, result["reason"]), (1, "usage"))


class TextFixtures(unittest.TestCase):
    """T5: the owner fixtures, FPHb (M§Fixtures); the second method is `second_text_rows`."""

    def check(self, name, want, ddos):
        path = FIX[name]
        first, rows = values(path, "FPHb", "OF__text")
        self.assertEqual([(r["index"], r["value"]["text"]) for r in rows], want)
        second = hs.second_text_rows(hs.heap_of(path.read_bytes(), "FPHb"))
        self.assertEqual([(i, b.decode()) for i, b in second], want)
        self.assertEqual(first["values"]["total_rows"], len(want))
        for row in rows:
            found = [(e["index"], e["uid"]) for e in row["enclosing"] if e["name"] == "OF__ddo"]
            self.assertEqual(found, ddos.get(row["index"], []), row["index"])
        _, bd_rows = values(path, "BDHb", "OF__text")
        self.assertEqual(bd_rows, [])
        code, result = hs.read_values(path, "BDHb", None, "--tag", "OF__text")
        self.assertEqual(result["heap_values"]["values"]["total_rows"], 0)

    def test_t5_add_normal(self):
        self.check("add-normal.vi", [(28, "Pane"), (106, "result"), (254, "y"), (401, "x")],
                   {106: [(88, 162)], 254: [(236, 98)], 401: [(384, 58)]})

    def test_t5_subtract_normal(self):
        self.check("subtract-normal.vi", [(28, "Pane"), (106, "result"), (254, "y"), (401, "x")],
                   {106: [(88, 162)], 254: [(236, 98)], 401: [(384, 58)]})

    def test_t5_constant_1_normal(self):
        self.check("constant-1-normal.vi", [(26, "Pane"), (103, "Numeric")], {103: [(86, 53)]})


# ---- T12 and T13: the corpus (skip as a whole without LABVIEW_ENVIRONMENT) -----------------

# M§3: name -> (BDHb decoded, BDHb raw, FPHb decoded, FPHb raw)
M3 = {"OF__bounds": (20284, 0, 27031, 0), "OF__termBounds": (22612, 0, 0, 0),
      "OF__typeDesc": (26059, 0, 5959, 0), "OF__parmIndex": (3087, 0, 0, 0),
      "OF__primIndex": (5152, 0, 0, 0), "OF__primResID": (1041, 0, 0, 0),
      "OF__ddoUID": (29, 0, 0, 0), "OF__ConstValue": (465, 737, 0, 0),
      "OF__text": (3452, 156, 5406, 1)}  # slice 13: M§Coverage


class Corpus(unittest.TestCase):
    """T12: every corpus heap against a scan of `read-heap-tree` pages (the second method)."""

    def test_t12_coverage_and_second_method(self):
        rs.require_cache(self)
        paths = hs.corpus_paths()
        self.assertEqual(len(paths), 451)
        totals = {(n, h): [0, 0] for n in hs.VALUES_NAMES for h in ("BDHb", "FPHb")}
        same, problems, ddo_files = 0, [], []
        text = {"rows": 0, "raw_reasons": {}, "nul": [0, 0], "newline": 0, "longest": 0,
                "high": 0, "not_textrec": 0}
        for path in paths:
            for heap_name in ("BDHb", "FPHb"):
                first, rows = hs.values_rows(path, heap_name)
                # T6 text: the command's list equals the second method of M§Coverage (raw tag 3
                # leaf under the innermost open raw tag 270)
                texts = [r for r in rows if r["name"] == "OF__text"]
                second = hs.second_text_rows(hs.heap_of(path.read_bytes(), heap_name))
                if [r["index"] for r in texts] != [i for i, _ in second]:
                    problems.append((path.name, heap_name, "second_text_rows"))
                for r, (_, body) in zip(texts, second):
                    state, reason, value = hs.text_state(body)
                    if (r["state"], r["reason"], r["value"]) != (state, reason, value):
                        problems.append((path.name, heap_name, "text", r["index"]))
                    if reason:
                        text["raw_reasons"][reason] = text["raw_reasons"].get(reason, 0) + 1
                    text["nul"][heap_name == "FPHb"] += body == b"\x00"
                    text["newline"] += b"\n" in body
                    text["longest"] = max(text["longest"], len(body))
                    text["high"] += any(b >= 0x80 for b in body)
                    last = r["enclosing"][-1] if r["enclosing"] else {}
                    text["not_textrec"] += not (last.get("name") == "OF__textRec"
                                                and last.get("class") == 1)
                    text["rows"] += 1
                scanned = hs.scan_values(hs.all_entries(path, heap_name))
                rows_, decoded, raw, by_name = hs.values_summary(scanned)
                s = first["summary"]
                got = {b["name"]: (b["decoded"], b["raw"]) for b in s["by_name"]}
                if ([(i, n, v) for i, n, v, _ in scanned] == hs.pairs(rows) and got == by_name
                        and (s["rows"], s["decoded"], s["raw"]) == (rows_, decoded, raw)):
                    same += 1
                else:
                    problems.append((path.name, heap_name))
                for name, (d, r) in got.items():
                    totals[(name, heap_name)][0] += d
                    totals[(name, heap_name)][1] += r
                if heap_name == "BDHb" and got["OF__ddoUID"][0]:
                    ddo_files.append((path, got["OF__ddoUID"][0]))
        self.assertEqual(problems[:5], [])
        self.assertEqual(same, 902)
        for name, (bd, bd_raw, fp, fp_raw) in M3.items():
            self.assertEqual((totals[(name, "BDHb")], totals[(name, "FPHb")]),
                             ([bd, bd_raw], [fp, fp_raw]), name)
        self.assertEqual(sum(sum(v) for v in totals.values()), 112456 + 9015)  # 121,471
        self.assertEqual(text, {"rows": 9015, "raw_reasons": {"length": 157}, "nul": [135, 655],
                                "newline": 128, "longest": 714, "high": 0, "not_textrec": 0})
        self.assertEqual(sum(v[0] + v[1] for (n, _), v in totals.items() if n == "OF__ConstValue"),
                         1202)
        found = 0
        for path, count in ddo_files:
            first, rows = values(path, "BDHb", "OF__ddoUID")
            self.assertEqual((first["values"]["total_rows"], len(rows)), (count, count))
            found += len(rows)
        self.assertEqual((len(ddo_files), found), (6, 29))

    def test_t13_term_regularity(self):
        rs.require_cache(self)
        paths = hs.corpus_paths()
        self.assertEqual(len(paths), 451)
        nodes = with_one_missing = 0
        for path in paths:
            _, rows = hs.values_rows(path, "BDHb")
            terms = {}  # class-47 node index -> {term index: has a parmIndex row}
            for row in rows:
                chain = row["enclosing"]
                for position, e in enumerate(chain):
                    if e["class"] != 47:
                        continue
                    node = terms.setdefault(e["index"], {})
                    for term in chain[position + 1:]:
                        if term["class"] == 21:
                            node[term["index"]] = (node.get(term["index"], False)
                                                   or row["name"] == "OF__parmIndex")
                            break
            nodes += len(terms)
            with_one_missing += sum(1 for t in terms.values()
                                    if sum(1 for has in t.values() if not has) == 1)
        self.assertEqual((nodes, with_one_missing), (1041, 1039))


if __name__ == "__main__":
    unittest.main()
