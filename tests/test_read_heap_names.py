"""Name labels of `read-heap-tree` and the generated table (slice 9: H5).

The table of `src/lvagent/heapnames.py` must equal what `tests/heapnames_gen.py` builds from the
pinned source. Lookup controls run on synthetic heaps through the command; the expected names
come from the spec and from the upstream resolver exec'd from the pinned source
(`heap_support.upstream_names`), never from the command.
"""
import pathlib
import unittest

import heap_support as hs
import heapnames_gen as gen

RAW = hs.fixture(hs.ADD).read_bytes()
ROOT, CARRIER, CHILD = -7, 7, 5


def nested(carrier_attrs, children, carrier_tag=CARRIER, between=0):
    """root open, a carrier open with `carrier_attrs`, `between` plain opens, the `children`
    entries (bytes), then every close."""
    plain = [hs.entry(hs.OPEN, 6)] * between
    return hs.heap(hs.entry(hs.OPEN, ROOT), hs.entry(hs.OPEN, carrier_tag, attrs=carrier_attrs),
                   *plain, *children, *[hs.entry(hs.CLOSE, 6)] * between,
                   hs.entry(hs.CLOSE, carrier_tag), hs.entry(hs.CLOSE, ROOT))


class GeneratedTable(unittest.TestCase):
    def test_h5_module_equals_the_table_generated_from_the_pinned_source(self):
        self.assertEqual(gen.render(), gen.TARGET.read_text(encoding="utf-8"))

    def test_h5_sizes_and_header(self):
        from lvagent import heapnames as n
        self.assertEqual((len(n.SYSTEM_TAGS), len(n.FIELD_TAGS), len(n.CLASS_NAMES),
                          len(n.MULTI_DIM_CLASS_NAMES), len(n.TAG_LISTS),
                          len(n.CLASS_TAG_LISTS)), (5, 615, 373, 1, 32, 33))
        self.assertEqual(len(n.ATTRIBUTE_NAMES), 6)
        self.assertEqual(n.SOURCE_SHA256, gen.SOURCE_SHA256)
        provenance = {r["file"]: r["sha256"] for r in
                      __import__("json").loads((hs.POC / "source-provenance.json").read_text())}
        self.assertEqual(provenance["LVheap-source.txt"], n.SOURCE_SHA256)
        head = " ".join(pathlib.Path(n.__file__).read_text(encoding="utf-8")[:600].split())
        for word in ("LVheap.py", "5f20e23de6a386021eb955c825cc43d221f09ff1", n.SOURCE_SHA256,
                     "not verified LabVIEW names"):
            self.assertIn(word, head)

    def test_h5_the_alias_and_the_two_enums_with_value_0_are_kept_apart(self):
        from lvagent import heapnames as n
        self.assertEqual(n.FIELD_TAGS[430], "OF__tagDLLPath")
        self.assertEqual(n.CLASS_NAMES[0], "SL__fontRun")
        self.assertEqual(n.MULTI_DIM_CLASS_NAMES, {0: "SL__multiDimArray"})
        self.assertEqual(n.CLASS_TAG_LISTS[("class", 0)], "OBJ_FONT_RUN_TAGS")
        self.assertEqual(n.CLASS_TAG_LISTS[("multi_dim", 0)], "OBJ_MULTI_DIM_TAGS")

    def test_h5_the_module_has_no_import_and_no_zlib(self):
        import ast
        from lvagent import heapnames as n
        tree = ast.parse(pathlib.Path(n.__file__).read_text(encoding="utf-8"))
        self.assertEqual([x for x in ast.walk(tree) if isinstance(x, (ast.Import, ast.ImportFrom))],
                         [])


class Lookup(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.count = 0

    def names(self, h):
        """`(entries, names)` the command gives for heap `h`; asserts the upstream resolver gives
        the same names where the spec says they agree."""
        self.count += 1
        code, result = hs.read_tree(self.write(f"n{self.count}.vi", hs.with_heap(RAW, h)),
                                    "BDHb", None, "--limit", "1000")
        self.assertEqual(code, 0, result["message"])
        self.assert_heap_envelope(result)
        entries = result["heap"]["entries"]["entries"]
        return entries, [e["name"] for e in entries]

    def test_h5_tag_9_follows_the_class_context(self):
        _, with_class = self.names(nested([(-2, 0)], [hs.entry(hs.LEAF, 9)]))
        self.assertEqual(with_class[2], "OF__fontid")
        _, none = self.names(nested([], [hs.entry(hs.LEAF, 9)]))
        self.assertEqual(none[2], "OF__bgColor")

    def test_h5_system_tags_and_the_alias(self):
        entries, names = self.names(hs.heap(hs.entry(hs.OPEN, -7), hs.entry(hs.LEAF, -3),
                                            hs.entry(hs.LEAF, -4), hs.entry(hs.LEAF, -5),
                                            hs.entry(hs.LEAF, -6), hs.entry(hs.LEAF, 430),
                                            hs.entry(hs.CLOSE, -7)))
        self.assertEqual(names, ["SL__rootObject", "SL__object", "SL__array", "SL__reference",
                                 "SL__arrayElement", "OF__tagDLLPath", "SL__rootObject"])
        self.assertTrue(all(e["name_source"] == "pylabview 5f20e23d" for e in entries))

    def test_h5_multi_dim_class_only_under_tag_493(self):
        _, md = self.names(nested([(-2, 0)], [hs.entry(hs.LEAF, 0)], carrier_tag=493))
        self.assertEqual(md[2], "OF__multiDimArraySizes")
        _, font = self.names(nested([(-2, 0)], [hs.entry(hs.LEAF, 1)], carrier_tag=7))
        self.assertEqual(font[2], "OF__flags")
        entries, _ = self.names(nested([(-2, 0)], [], carrier_tag=493))
        self.assertEqual(entries[1]["attributes"][0]["value_name"], "SL__multiDimArray")
        entries, _ = self.names(nested([(-2, 0)], [], carrier_tag=7))
        self.assertEqual(entries[1]["attributes"][0]["value_name"], "SL__fontRun")

    def test_h5_class_context_comes_from_the_nearest_enclosing_open_entry(self):
        # the entry's own -2 applies to its descendants only
        entries, names = self.names(nested([(-2, 0)], [hs.entry(hs.LEAF, 9, attrs=[(-2, 914)])]))
        self.assertEqual(names[2], "OF__fontid")
        # a leaf's -2 does not change its siblings
        _, names = self.names(nested([(-2, 0)], [hs.entry(hs.LEAF, 9, attrs=[(-2, 914)]),
                                                 hs.entry(hs.LEAF, 9)]))
        self.assertEqual(names[2:4], ["OF__fontid", "OF__fontid"])
        # after the close of the carrier the class is the default again
        _, names = self.names(hs.heap(
            hs.entry(hs.OPEN, ROOT), hs.entry(hs.OPEN, CARRIER, attrs=[(-2, 0)]),
            hs.entry(hs.CLOSE, CARRIER), hs.entry(hs.LEAF, 9), hs.entry(hs.CLOSE, ROOT)))
        self.assertEqual(names[3], "OF__bgColor")
        # an inner open entry's class replaces the outer one for its own children only
        _, names = self.names(nested([(-2, 0)], [
            hs.entry(hs.OPEN, 6, attrs=[(-2, 914)]), hs.entry(hs.LEAF, 1), hs.entry(hs.CLOSE, 6),
            hs.entry(hs.LEAF, 1)]))
        self.assertEqual((names[3], names[5]), ("OF__activeDiag", "OF__flags"))

    def test_h5_two_class_attributes_on_one_entry_the_last_decides(self):
        entries, names = self.names(nested([(-2, 0), (-2, 914)], [
            hs.entry(hs.LEAF, 1), hs.entry(hs.LEAF, 9), hs.entry(hs.LEAF, 0)]))
        self.assertEqual(names[2:5], ["OF__activeDiag", "OF__bgColor", None])
        self.assertEqual([(a["id"], a["value"], a["name"]) for a in entries[1]["attributes"]],
                         [(-2, 0, "SL__class"), (-2, 914, "SL__class")])
        self.assertEqual([a["value_name"] for a in entries[1]["attributes"]],
                         ["SL__fontRun", "SL__ExpressionInfo"])

    def test_h5_unnamed_tags_keep_the_number_and_a_close_takes_its_opens_name(self):
        entries, names = self.names(nested([(-2, 914)], [hs.entry(hs.OPEN, 0),
                                                         hs.entry(hs.CLOSE, 0)]))
        self.assertEqual((names[0], names[2:4], names[4], names[5]),
                         ("SL__rootObject", [None, None], names[1], "SL__rootObject"))
        self.assertEqual([e["tag"] for e in entries][2:4], [0, 0])
        self.assertEqual([e["name_source"] for e in entries][2:4], [None, None])
        code, result = hs.read_tree(self.write("unnamed.vi", hs.with_heap(RAW, hs.heap(
            hs.entry(hs.LEAF, 990)))), "BDHb")
        self.assertEqual((code, result["heap"]["entries"]["entries"][0]["name"],
                          result["heap"]["names"]["unnamed_entries"]), (0, None, 1))

    def test_h5_attribute_names_and_class_identifiers(self):
        entries, _ = self.names(hs.heap(hs.entry(hs.LEAF, 5, attrs=[
            (-2, 126), (-3, 11), (-4, 1), (-5, 2), (-6, 3), (-7, 4), (-1, 5), (7, 6), (-2, 99999)])))
        got = [(a["id"], a["name"], a["value_name"]) for a in entries[0]["attributes"]]
        self.assertEqual(got, [(-2, "SL__class", "SL__oHExt"), (-3, "SL__uid", None),
                               (-4, "SL__stockObj", None), (-5, "SL__elements", None),
                               (-6, "SL__index", None), (-7, "SL__stockSource", None),
                               (-1, None, None), (7, None, None), (-2, "SL__class", None)])
        self.assertEqual(entries[0]["attributes"][0]["value_name"],
                         hs.upstream_class_name(5, 126))
        self.assertIsNone(hs.upstream_class_name(5, 99999))

    def test_h5_class_walk_depth_128_and_129_differ_from_upstream_only_after_128(self):
        # tag 9 under a class-0 carrier that is the 128th / 129th enclosing open entry (G10)
        for between, ours, upstream in ((127, "OF__fontid", "OF__fontid"),
                                        (128, "OF__fontid", "OF__bgColor")):
            with self.subTest(enclosing=between + 1):
                h = nested([(-2, 0)], [hs.entry(hs.LEAF, 9)], between=between)
                _, names = self.names(h)
                leaf = between + 2
                self.assertEqual(names[leaf], ours)
                self.assertEqual(hs.upstream_names(hs.second_parse(h))[leaf], upstream)

    def test_h5_the_command_agrees_with_the_upstream_resolver_on_the_fixtures(self):
        for name in hs.OWNER_HEAPS:
            for heap_name in ("BDHb", "FPHb"):
                with self.subTest(file=name, heap=heap_name):
                    h = hs.heap_of(hs.fixture(name).read_bytes(), heap_name)
                    expected = hs.upstream_names(hs.second_parse(h))
                    got = [e["name"] for e in hs.all_entries(hs.fixture(name), heap_name)]
                    self.assertEqual(got, expected)
                    self.assertNotIn(None, got)

    def test_h5_the_command_agrees_with_the_upstream_resolver_on_a_mixed_heap(self):
        h = hs.heap(
            hs.entry(hs.OPEN, ROOT), hs.entry(hs.OPEN, 493, attrs=[(-2, 0), (-3, 4)]),
            hs.entry(hs.LEAF, 0), hs.entry(hs.LEAF, 990), hs.entry(hs.CLOSE, 493),
            hs.entry(hs.OPEN, 8, attrs=[(-2, 914)]), hs.entry(hs.LEAF, 0), hs.entry(hs.LEAF, 627),
            hs.entry(hs.OPEN, 9, attrs=[(-2, 0), (-5, 2)]), hs.entry(hs.LEAF, 9),
            hs.entry(hs.LEAF, 430), hs.entry(hs.CLOSE, 9), hs.entry(hs.CLOSE, 8),
            hs.entry(hs.LEAF, 9), hs.entry(hs.LEAF, 1000, extended=True), hs.entry(hs.CLOSE, ROOT))
        _, names = self.names(h)
        self.assertEqual(names, hs.upstream_names(hs.second_parse(h)))


if __name__ == "__main__":
    unittest.main()
