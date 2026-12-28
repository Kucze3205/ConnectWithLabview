"""R1-R7, R16-R18 and the #1193 corrections F2, F3: results of `find-declared-references`.

Spec: docs/research/0266-reading-slice8-spec.md (`## Tests`). All [fix]: synthetic files built in
the test (`refs_support`); expected values come from the spec, the test-side block parser or the
independent 0134 inventory, never from the command's own output. Nothing here needs the cache
and nothing skips.
"""
import hashlib
import json
import unittest

import read_support as rs
import refs_support as rf
import rsrc_support as su


class Cases(rf.RefsWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.pair = [self.lib, self.vi]

    def rsrc_rows(self, result):
        return [rf.row_of(e) for e in self.hits(result) if e["kind"] == "rsrc-string"]

    def xml_rows(self, result):
        return [(e["locator"], e["rules"]) for e in self.hits(result) if e["kind"] == "xml-item"]

    def test_synthetic_bytes_are_the_spec_bytes(self):
        self.assertEqual((len(rf.LIB), hashlib.sha256(rf.LIB).hexdigest()), (634, rf.LIB_SHA256))
        self.assertEqual((len(rf.VI), hashlib.sha256(rf.VI).hexdigest()), (468, rf.VI_SHA256))

    def test_r1_foo_lvclass_over_a_library_and_a_vi(self):
        code, result = self.index("Foo.lvclass", self.pair, code=0, reason=None, status="read")
        ref = result["references"]
        self.assertEqual(ref["summary"], {
            "files": 2, "bytes": 1102,
            "by_family": {"lvproj": 0, "lvlib": 1, "lvclass": 0, "rsrc-binary": 1},
            "files_with_hits": 2, "hits": 9, "xml_hits": 4, "rsrc_hits": 5})
        self.assertEqual(self.xml_rows(result), rf.R1_XML)
        self.assertEqual(self.rsrc_rows(result), rf.R1_RSRC)
        self.assertEqual(ref["hits"]["total_entries"], 9)
        # absent: the Property text, `.bak`, the backslash URL, `Foo.lvclass.vi`, `foo.lvclass`,
        # `Abstract Foo.lvclass`, the `LIfp` run and `VITS`
        self.assertEqual({e["locator"] for e in self.hits(result) if e["kind"] == "xml-item"},
                         {"/Library/Item[1]", "/Library/Item[2]", "/Library/Item[5]/Item[1]",
                          "/Library/Item[7]"})
        self.assertNotIn("LIfp", {e["block"] for e in self.hits(result) if "block" in e})
        self.assertNotIn("VITS", {e["block"] for e in self.hits(result) if "block" in e})
        # the stored text and the fields of the first entries
        first = self.hits(result)[0]
        self.assertEqual((first["file_index"], first["path"], first["family"], first["kind"],
                          first["item_type"], first["name"], first["url"]),
                         (0, str(self.lib), "lvlib", "xml-item", "LVClass", "Foo.lvclass",
                          "../Foo/Foo.lvclass"))
        for e in self.hits(result)[4:]:
            self.assertEqual((e["file_index"], e["path"], e["family"], e["text"]),
                             (1, str(self.vi), "rsrc-binary", "Foo.lvclass"))
        self.assertEqual(ref["files"], [
            {"file_index": 0, "path": str(self.lib), "family": "lvlib", "size": 634,
             "sha256": rf.LIB_SHA256, "hits": 4},
            {"file_index": 1, "path": str(self.vi), "family": "rsrc-binary", "size": 468,
             "sha256": rf.VI_SHA256, "hits": 5}])
        self.assertEqual(ref["manifest"]["files"], 2)
        self.assertEqual(ref["manifest"]["size"], len(self.tmp.joinpath("manifest.json").read_bytes()))
        self.assertEqual(ref["manifest"]["sha256"],
                         hashlib.sha256(self.tmp.joinpath("manifest.json").read_bytes()).hexdigest())
        self.assertEqual(ref["manifest"]["path"], str(self.tmp / "manifest.json"))
        self.assertEqual((ref["name"], ref["ignore_case"], ref["rules"], ref["note"]),
                         ("Foo.lvclass", False, rf.RULES, rf.NOTE))

    def test_r1_offsets_agree_with_the_test_side_block_parser(self):
        _, blocks = su.parse_blocks(rf.VI)
        starts = {(t, rid): off for t, rid, off, _ in blocks}
        self.assertEqual(starts[("LIvi", 0)] + 1, 37)          # first text byte of the first string
        self.assertEqual(starts[("LIBN", 0)] + 1, 97)
        self.assertEqual(starts[("TITL", 0)] + 1, 129)
        self.assertEqual(starts[("STRG", 0)] + 4, 148)         # after the UInt32 length
        for t, rid, off, n, rule in rf.R1_RSRC:
            self.assertEqual(rf.VI[off:off + n], b"Foo.lvclass", (t, off))

    def test_r2_case_sensitive_by_default_and_ascii_fold_with_the_flag(self):
        _, plain = self.index("foo.lvclass", self.pair, code=0, reason=None, status="read")
        self.assertEqual(self.xml_rows(plain), [("/Library/Item[4]", ["name", "url-basename"])])
        self.assertEqual(self.rsrc_rows(plain), [])
        self.assertFalse(plain["references"]["ignore_case"])
        want_xml = [("/Library/Item[1]", ["name", "url-basename"]),
                    ("/Library/Item[2]", ["name-segment"]),
                    ("/Library/Item[4]", ["name", "url-basename"]),
                    ("/Library/Item[5]/Item[1]", ["url-basename"]),
                    ("/Library/Item[7]", ["name-segment"])]
        for spelling in ("foo.lvclass", "FOO.LVCLASS"):
            with self.subTest(spelling):
                _, folded = self.index(spelling, self.pair, "--ignore-case", code=0, reason=None,
                                     status="read")
                self.assertTrue(folded["references"]["ignore_case"])
                self.assertEqual(self.xml_rows(folded), want_xml)
                self.assertEqual(self.rsrc_rows(folded), rf.R1_RSRC)
                texts = {e["text"] for e in self.hits(folded) if e["kind"] == "rsrc-string"}
                self.assertEqual(texts, {"Foo.lvclass"})           # the stored spelling
                self.assertEqual(folded["references"]["summary"]["hits"], 10)

    def test_r3_segments_and_qualified_names(self):
        _, bar = self.index("Bar.lvlib", self.pair)
        self.assertEqual(self.xml_rows(bar), [("/Library/Item[2]", ["name-segment"])])
        self.assertEqual(self.rsrc_rows(bar), [("LIvi", 0, 71, 9, "pascal-scan")])
        _, zed = self.index("Zed.vi", self.pair)
        self.assertEqual(self.xml_rows(zed), [("/Library/Item[7]", ["name-segment"])])
        self.assertEqual(self.rsrc_rows(zed), [])
        _, qualified = self.index("Bar.lvlib:Foo.lvclass", self.pair)
        self.assertEqual(self.xml_rows(qualified), [("/Library/Item[2]", ["name"])])
        self.assertEqual(self.rsrc_rows(qualified), [])
        _, colon = self.index("Foo.lvclass:Zed.vi", self.pair)         # a NAME with `:` is a whole @Name
        self.assertEqual(colon["references"]["summary"]["hits"], 0)

    def test_r4_no_hit_is_a_read_with_an_empty_list(self):
        _, result = self.index("Nothing.vi", self.pair, code=0, reason=None, status="read")
        ref = result["references"]
        self.assertEqual(ref["hits"], {"total_entries": 0, "offset": 0, "limit": 200,
                                       "returned": 0, "next_offset": None, "entries": []})
        self.assertEqual((ref["files"], ref["summary"]["files_with_hits"]), ([], 0))
        self.assertEqual(ref["summary"]["files"], 2)

    def test_r5_envelope_and_entry_key_sets(self):
        _, result = self.index("Foo.lvclass", self.pair)
        self.assertEqual(list(result), [
            "status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
            "version_declaration", "case", "values", "native", "overall_reading", "gap", "limits",
            "references"])
        self.assertEqual((result["path"], result["family"], result["sha256"], result["size"]),
                         (None, None, None, None))
        self.assertEqual(result["values"], [])
        ref = result["references"]
        self.assertEqual(list(ref["manifest"]), rf.MANIFEST_KEYS)
        self.assertEqual(list(ref["summary"]), rf.SUMMARY_KEYS)
        self.assertEqual(list(ref["summary"]["by_family"]), rf.FAMILY_KEYS)
        self.assertEqual(list(ref["hits"]), rf.HITS_KEYS)
        for f in ref["files"]:
            self.assertEqual(list(f), rf.FILE_KEYS)
        for e in self.hits(result):
            self.assertEqual(list(e), rf.XML_ENTRY_KEYS if e["kind"] == "xml-item"
                             else rf.RSRC_ENTRY_KEYS)

    def test_r5_a_long_url_is_a_preview_and_a_missing_name_is_null(self):
        url = "a" * (129 - len("/Long.vi")) + "/Long.vi"
        self.assertEqual(len(url), 129)
        text = ("<?xml version='1.0' encoding='UTF-8'?>\n<Library LVVersion=\"20008000\">\n"
                f'<Item Name="Long.vi" Type="VI" URL="{url}"/>\n'
                '<Item Type="VI" URL="Long.vi"/>\n</Library>\n').encode("utf-8")
        path = self.write("long.lvlib", text)
        _, result = self.index("Long.vi", [path], code=0, reason=None, status="read")
        long_item, nameless = self.hits(result)
        self.assertEqual((long_item["url"], long_item["url_preview"]), (None, url[:40]))
        self.assertEqual(len(long_item["url_preview"]), 40)
        self.assertEqual(long_item["url_utf8_sha256"], hashlib.sha256(url.encode()).hexdigest())
        self.assertEqual((long_item["name"], long_item["name_preview"],
                          long_item["name_utf8_sha256"]), ("Long.vi", None, None))
        self.assertEqual(long_item["rules"], ["name", "url-basename"])
        self.assertEqual((nameless["name"], nameless["name_preview"], nameless["name_utf8_sha256"]),
                         (None, None, None))
        self.assertEqual((nameless["url"], nameless["url_preview"], nameless["url_utf8_sha256"]),
                         ("Long.vi", None, None))
        self.assertEqual(nameless["rules"], ["url-basename"])
        self.assertEqual(nameless["locator"], "/Library/Item[2]")

    def test_r5_a_long_name_with_a_matching_segment_is_a_preview(self):
        name = "x" * 130 + ":Seg.vi"
        text = ("<?xml version='1.0' encoding='UTF-8'?>\n<Library LVVersion=\"20008000\">\n"
                f'<Item Name="{name}" Type="VI"/>\n</Library>\n').encode("utf-8")
        path = self.write("longname.lvlib", text)
        _, result = self.index("Seg.vi", [path])
        (hit,) = self.hits(result)
        self.assertEqual((hit["name"], hit["name_preview"], hit["rules"]),
                         (None, name[:40], ["name-segment"]))
        self.assertEqual(hit["name_utf8_sha256"], hashlib.sha256(name.encode()).hexdigest())

    def test_r6_paging_over_the_hit_list_only(self):
        _, full = self.index("Foo.lvclass", self.pair, "--limit", "9")
        self.assertEqual((full["references"]["hits"]["returned"],
                          full["references"]["hits"]["next_offset"]), (9, None))
        _, page = self.index("Foo.lvclass", self.pair, "--limit", "3", "--offset", "2")
        hits = page["references"]["hits"]
        self.assertEqual((hits["total_entries"], hits["returned"], hits["next_offset"],
                          hits["offset"], hits["limit"]), (9, 3, 5, 2, 3))
        self.assertEqual(hits["entries"], full["references"]["hits"]["entries"][2:5])
        self.assertEqual([e.get("locator") or e["block"] for e in hits["entries"]],
                         ["/Library/Item[5]/Item[1]", "/Library/Item[7]", "LIvi"])
        self.assertEqual(rf.row_of(hits["entries"][2]), ("LIvi", 0, 37, 11, "pascal-scan"))
        _, past = self.index("Foo.lvclass", self.pair, "--offset", "9")
        self.assertEqual((past["references"]["hits"]["returned"],
                          past["references"]["hits"]["next_offset"],
                          past["references"]["hits"]["entries"]), (0, None, []))
        for other in (page, past):
            self.assertEqual(other["references"]["files"], full["references"]["files"])
            self.assertEqual(other["references"]["summary"], full["references"]["summary"])

    def test_r7_manifest_order_decides_the_order_of_files_and_hits(self):
        _, result = self.index("Foo.lvclass", [self.vi, self.lib])
        entries = self.hits(result)
        self.assertEqual([e["file_index"] for e in entries], [0] * 5 + [1] * 4)
        self.assertEqual(self.rsrc_rows(result), rf.R1_RSRC)
        self.assertEqual(self.xml_rows(result), rf.R1_XML)
        self.assertEqual([(f["file_index"], f["path"]) for f in result["references"]["files"]],
                         [(0, str(self.vi)), (1, str(self.lib))])

    def test_f2_a_non_ascii_name_matches_xml_text_and_strg_text_not_pascal_strings(self):
        name = "Zażółć.vi"
        vi = su.build([("LIvi", 0, rf.pas("Foo.lvclass")),
                       ("STRG", 0, rf.strg(name)),
                       ("STRG", 1, rf.strg("Zazolc.vi")),
                       ("LVSR", 0, bytes(8))])
        raw_xml = ("<?xml version='1.0' encoding='UTF-8'?>\n<Library LVVersion=\"20008000\">\n"
                   f'<Item Name="{name}" Type="VI" URL="{name}"/>\n</Library>\n').encode("utf-8")
        vi_path, lib_path = self.write("n.vi", vi), self.write("n.lvlib", raw_xml)
        _, result = self.index(name, [vi_path, lib_path], code=0, reason=None, status="read")
        self.assertEqual(result["references"]["summary"]["xml_hits"], 1)
        self.assertEqual(self.xml_rows(result), [("/Library/Item[1]", ["name", "url-basename"])])
        _, blocks = su.parse_blocks(vi)
        strg0 = [off for t, rid, off, _ in blocks if (t, rid) == ("STRG", 0)][0]
        self.assertEqual(self.rsrc_rows(result), [("STRG", 0, strg0 + 4, len(name), "u32-text")])
        (rsrc_hit,) = [e for e in self.hits(result) if e["kind"] == "rsrc-string"]
        self.assertEqual(rsrc_hit["text"], name)
        # the same text as a Pascal string is never matched: a binary Pascal string is ASCII
        pascal = su.build([("LIvi", 0, bytes([len(name.encode())]) + name.encode()),
                           ("LVSR", 0, bytes(8))])
        _, none = self.index(name, [self.write("p.vi", pascal)])
        self.assertEqual(none["references"]["summary"]["hits"], 0)

    def test_f3_the_ignore_case_fold_is_ascii_only(self):
        upper, lower = "Ärger.vi", "ärger.vi"
        self.assertEqual(upper.casefold(), lower.casefold())
        text = ("<?xml version='1.0' encoding='UTF-8'?>\n<Library LVVersion=\"20008000\">\n"
                f'<Item Name="{lower}" Type="VI"/>\n<Item Name="{upper}" Type="VI"/>\n'
                '<Item Name="Plain.vi" Type="VI"/>\n</Library>\n').encode("utf-8")
        vi = su.build([("STRG", 0, rf.strg(lower)), ("LVSR", 0, bytes(8))])
        paths = [self.write("c.lvlib", text), self.write("c.vi", vi)]
        _, folded = self.index(upper, paths, "--ignore-case")
        self.assertEqual(self.xml_rows(folded), [("/Library/Item[2]", ["name"])])
        self.assertEqual(self.rsrc_rows(folded), [])
        self.assertEqual(folded["references"]["summary"]["hits"], 1)
        _, other = self.index(lower, paths, "--ignore-case")
        self.assertEqual(self.xml_rows(other), [("/Library/Item[1]", ["name"])])
        self.assertEqual(self.rsrc_rows(other), [("STRG", 0, other["references"]["hits"]
                                                  ["entries"][1]["offset"], len(lower),
                                                  "u32-text")])
        # ASCII letters still fold next to a non-ASCII one
        _, ascii_fold = self.index("PLAIN.VI", paths, "--ignore-case")
        self.assertEqual(self.xml_rows(ascii_fold), [("/Library/Item[3]", ["name"])])

    def test_r17_two_runs_give_identical_bytes(self):
        manifest = self.manifest(self.pair)
        argv = rf.index_argv("Foo.lvclass", manifest)
        first = su.run_main_checked(argv, self.pair)[1]
        second = su.run_main_checked(argv, self.pair)[1]
        self.assertEqual(first, second)
        self.assertTrue(first.endswith("\n"))
        self.assertEqual(json.loads(first)["references"]["summary"]["hits"], 9)

    def test_an_lvproj_and_an_lvclass_are_read_like_a_library(self):
        project = ("<?xml version='1.0' encoding='UTF-8'?>\n<Project LVVersion=\"20008000\">\n"
                   '<Item Name="My Computer" Type="My Computer">\n'
                   '<Item Name="Foo.lvclass" Type="Class" URL="../Foo.lvclass"/>\n</Item>\n'
                   "</Project>\n").encode("utf-8")
        cls = ("<?xml version='1.0' encoding='UTF-8'?>\n<LVClass LVVersion=\"20008000\">\n"
               '<Item Name="Foo.ctl" Type="Class Private Data" URL="Foo.ctl"/>\n'
               "</LVClass>\n").encode("utf-8")
        paths = [self.write("p.lvproj", project), self.write("c.lvclass", cls)]
        _, result = self.index("Foo.lvclass", paths, code=0, reason=None, status="read")
        self.assertEqual(result["references"]["summary"]["by_family"],
                         {"lvproj": 1, "lvlib": 0, "lvclass": 1, "rsrc-binary": 0})
        self.assertEqual(self.xml_rows(result),
                         [("/Project/Item[1]/Item[1]", ["name", "url-basename"])])
        _, ctl = self.index("Foo.ctl", paths)
        self.assertEqual(self.xml_rows(ctl), [("/LVClass/Item[1]", ["name", "url-basename"])])
        self.assertEqual([f["family"] for f in ctl["references"]["files"]], ["lvclass"])


class RepositoryFixtures(rf.RefsWorkspace, unittest.TestCase):
    """R16 and R18: slices 1-7 unchanged and the repository project against the 0134 inventory."""

    def setUp(self):
        self.setUpWorkspace()

    def test_r18_the_eleven_declarations_of_the_independent_0134_inventory(self):
        inventory = json.loads((rs.REPO / "docs" / "research"
                                / "0134-project-dependency-bytes.json").read_text("utf-8"))
        declarations = inventory["declarations"]
        self.assertEqual(len(declarations), 11)
        project = rs.PROJECT
        self.assertEqual(rf.sha256_bytes(project.read_bytes()), rs.PROJECT_SHA256)
        for row in declarations:
            with self.subTest(row["id"]):
                _, result = self.index(row["name"], [project], code=0, reason=None, status="read")
                (hit,) = self.hits(result)
                self.assertEqual(hit["url"], row["url"])
                self.assertEqual(hit["name"], row["name"])
                self.assertEqual(hit["rules"], ["name", "url-basename"])
                self.assertEqual(hit["kind"], "xml-item")

    def test_r18_actor_lvclass_over_the_project_and_the_fixture_vis_has_no_hit(self):
        fixtures = sorted(p for p in su.FIXTURES.iterdir() if p.suffix == ".vi")
        self.assertEqual(len(fixtures), 9)
        _, result = self.index("Actor.lvclass", [rs.PROJECT, *fixtures], code=0, reason=None,
                             status="read")
        self.assertEqual(result["references"]["summary"]["hits"], 0)
        self.assertEqual(result["references"]["summary"]["bytes"],
                         sum(p.stat().st_size for p in [rs.PROJECT, *fixtures]))
        for name in ("Actor Framework.lvlib", "Get LV Class Name.vi", "Foo.lvclass", "Main.vi"):
            _, result = self.index(name, fixtures, code=0, reason=None, status="read")
            self.assertEqual(result["references"]["summary"]["rsrc_hits"], 0, name)

    def test_r16_slices_one_to_seven_and_the_unknown_command_message(self):
        fx = "docs/research/poc/pair/fixtures/"
        lp = "benchmark/real-project-0107/original.lvproj"

        def sha(p):
            return rs.sha256_file(rs.REPO / p)
        rows = [
            (["read-xml-values", lp, "--expect-sha256", sha(lp), "--locator", "/Project/@LVVersion"],
             0, 1373, "e3d6e341c592eb65596b105fa9527fe78427bbff3691e0b4b3ac97c32e3d3a01"),
            (["read-xml-outline", lp, "--expect-sha256", sha(lp), "--limit", "5"],
             0, 2182, "9f638d29d91f8e7d723be13f5b0aae1746ed2df29094bbdfe5297dc41a121e04"),
            (["read-rsrc-inventory", fx + "add-normal.vi", "--expect-sha256",
              sha(fx + "add-normal.vi")],
             0, 11004, "061469a6bac3792a849abbec40c02404a688893b5a0fbf7389f478ac3477d55b"),
            (["read-rsrc-compare", fx + "add-normal.vi", fx + "add-separate.vi",
              "--expect-left-sha256", sha(fx + "add-normal.vi"), "--expect-right-sha256",
              sha(fx + "add-separate.vi")],
             0, 27410, "ca09006c08dead8cacaa7533ec87ce7ceab95f48e8a629f7bcd8d1958b5124bf"),
            (["read-rsrc-inventory"],
             1, 1112, "5f9ef3e75f585450b012a23c3cada37e7b71170cd319ba295da36c59f81ab505"),
            (["read-xml-values", lp, "--expect-sha256", "0" * 64, "--locator",
              "/Project/@LVVersion"],
             2, 1264, "250c6439851d94942f78292c718f58274445a1c03d512c021f40d073993ff539"),
        ]
        for argv, code, size, digest in rows:
            with self.subTest(argv[0], code=code):
                proc = rs.run_cli(*argv)
                self.assertEqual((proc.returncode, len(proc.stdout),
                                  hashlib.sha256(proc.stdout).hexdigest()), (code, size, digest))
        proc = rs.run_cli("no-such-command")
        result = json.loads(proc.stdout)
        self.assertEqual((proc.returncode, result["reason"]), (1, "usage"))
        # argparse quotes the choices from Python 3.12 or 3.14 on, not before: compare unquoted
        message = result["message"].replace("'", "")
        self.assertEqual(message, (
            "argument command: invalid choice: no-such-command (choose from set-property-text, "
            "read-xml-values, read-xml-inventory, read-xml-member-values, "
            "read-xml-member-inventory, read-xml-outline, read-xml-member-outline, "
            "read-rsrc-inventory, read-rsrc-member-inventory, read-rsrc-compare, "
            "read-heap-tree, compare-heap-tree, read-heap-refs, read-heap-wires, read-heap-values, "
            "find-declared-references, read-link-entries, read-type-list, read-diagram-graph, "
            "read-diagram-node, read-connector-pane, "
            "read-class-private-data, read-vi-settings, read-class-member-panes, "
            "find-typedef-users, find-needed-files, find-paths-broken-by-move, find-typedef-copies, "
            "add-project-item, remove-project-item, set-project-item-url, set-vi-constant, "
            "replace-vi-primitive)"))


if __name__ == "__main__":
    unittest.main()
