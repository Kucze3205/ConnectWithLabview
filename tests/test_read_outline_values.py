"""O7-O10: shapes, rules, paging, no key peeking and read-only, on synthetic input (spec 0253).

Nothing here needs the prepared cache; no test skips.
"""
import builtins
import contextlib
import hashlib
import io
import json
import os
import pathlib
import unittest
from unittest import mock

import read_support as rs

from lvagent import cli

OPEN = '<?xml version="1.0" encoding="UTF-8"?>\n<R LVVersion="1"'


def doc(body, attrs=""):
    return (OPEN + attrs + ">" + body + "</R>\n").encode("utf-8")


class Rules(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def entries(self, xml, **paging):
        return self.outline_of(xml, **paging)["entries"]

    def locators(self, xml):
        return [e["locator"] for e in self.entries(xml)]

    def test_o7_attributes_in_source_order_then_text_then_children(self):
        xml = (OPEN + ' b="1" a="2">txt<C x="1">u</C></R>\n').encode()
        self.assertEqual(self.entries(xml), [
            {"locator": "/R/@LVVersion", "value": "1"}, {"locator": "/R/@b", "value": "1"},
            {"locator": "/R/@a", "value": "2"}, {"locator": "/R/text()", "value": "txt"},
            {"locator": "/R/C[1]/@x", "value": "1"}, {"locator": "/R/C[1]/text()", "value": "u"}])

    def test_o7_same_tag_siblings_are_indexed_from_one_and_the_index_is_always_written(self):
        xml = doc('<A n="1"/><B n="2"/><A n="3"><D m="4"/></A>')
        self.assertEqual(self.locators(xml), [
            "/R/@LVVersion", "/R/A[1]/@n", "/R/B[1]/@n", "/R/A[2]/@n", "/R/A[2]/D[1]/@m"])

    def test_o7_value_limit_is_128_code_points(self):
        for char in ("a", "\U0001F600"):
            entries = self.entries(doc("", f' s="{char * 128}" t="{char * 129}"'))
            self.assertEqual(entries[1], {"locator": "/R/@s", "value": char * 128})
            self.assertEqual(entries[2], {
                "locator": "/R/@t", "value": None, "length": 129, "preview": char * 40,
                "utf8_sha256": hashlib.sha256((char * 129).encode("utf-8")).hexdigest(),
                "fingerprint_locator": None})

    def test_o7_long_text_gets_a_fingerprint_locator(self):
        text = "".join(chr(0x61 + i % 26) for i in range(129))
        outline = self.outline_of(doc(f"<A>{text}</A>"))
        long_entry = outline["entries"][1]
        self.assertEqual(long_entry, {
            "locator": "/R/A[1]/text()", "value": None, "length": 129, "preview": text[:40],
            "utf8_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "fingerprint_locator": "/R/A[1]/text()/utf8-sha256"})
        self.assertEqual(outline["long_values"], 1)

    def test_o7_whitespace_only_text(self):
        outline = self.outline_of(doc("\n  <A> </A>\n  <B/>\n"))
        self.assertEqual(outline["entries"], [{"locator": "/R/@LVVersion", "value": "1"},
                                              {"locator": "/R/A[1]/text()", "value": " "}])
        self.assertEqual(outline["omitted"]["whitespace_text"], 1)

    def test_o7_empty_elements_are_not_listed(self):
        self.assertEqual(self.locators(doc("<a/><b></b><c>x</c>")),
                         ["/R/@LVVersion", "/R/c[1]/text()"])

    def test_o7_entities_and_cdata_are_decoded(self):
        entries = self.entries(doc("<A>x &amp; &lt;y&gt;<![CDATA[<z>]]></A>"))
        self.assertEqual(entries[1]["value"], "x & <y><z>")

    def test_o7_comments_and_processing_instructions_are_dropped_and_do_not_shift_indices(self):
        entries = self.entries(doc("<!--c--><A n=\"1\"/><?pi y?><A n=\"2\"/><x>p<!--c-->q<?pi z?>r</x>"))
        self.assertEqual([(e["locator"], e["value"]) for e in entries], [
            ("/R/@LVVersion", "1"), ("/R/A[1]/@n", "1"), ("/R/A[2]/@n", "2"),
            ("/R/x[1]/text()", "pqr")])

    def test_o7_non_blank_tail_text_is_counted_not_listed(self):
        outline = self.outline_of(doc("<A/>tail<B/>  <C/>"))
        self.assertEqual(outline["omitted"]["tail_text"], 1)
        self.assertEqual([e["locator"] for e in outline["entries"]], ["/R/@LVVersion"])

    def test_o7_namespaced_names_are_counted_in_omitted(self):
        xml = (OPEN + ' xmlns:n="urn:x" n:a="1"><n:E><C z="1">t</C></n:E><A k="2"/></R>\n').encode()
        outline = self.outline_of(xml)
        self.assertEqual(outline["omitted"]["unaddressable_attribute"], 1)
        self.assertEqual(outline["omitted"]["unaddressable_element"], 1)
        self.assertEqual([e["locator"] for e in outline["entries"]],
                         ["/R/@LVVersion", "/R/A[1]/@k"])
        for e in outline["entries"]:
            self.assertNotIn("{", e["locator"] + e["value"])

    def test_o7_a_root_without_a_plain_lvversion_is_refused_before_listing(self):
        xml = b'<n:R xmlns:n="urn:x" n:LVVersion="1"/>\n'
        path = self.write("Ns.lvlib", xml)
        self.run_outline("read-xml-outline", str(path), "--expect-sha256", rs.sha256_bytes(xml),
                         code=2, reason="unknown-save-version", status="refused")

    def test_o7_null_value_only_with_a_length_over_128(self):
        text = "x" * 200
        entries = self.entries(doc(f'<A>{text}</A><B>short</B>', f' s="{text}" t="u"'))
        for e in entries:
            if e["value"] is None:
                self.assertGreater(e["length"], 128)
            else:
                self.assertNotIn("length", e)
        self.assertEqual(sum(1 for e in entries if e["value"] is None), 2)

    def test_o7_nothing_listable_is_a_successful_empty_outline(self):
        outline = self.outline_of(b'<n:R xmlns:n="urn:x" LVVersion="1"><A k="2"/></n:R>\n')
        self.assertEqual((outline["total_entries"], outline["entries"], outline["returned"],
                          outline["next_offset"]), (0, [], 0, None))
        self.assertEqual(outline["omitted"]["unaddressable_element"], 1)


class Paging(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        attrs = "".join(f' a{i}="{i}"' for i in range(449))
        self.xml = doc("", attrs)
        self.path = self.write("Big.lvlib", self.xml)
        self.args = ["read-xml-outline", str(self.path), "--expect-sha256",
                     rs.sha256_bytes(self.xml)]

    def page(self, *extra):
        return self.run_outline(*self.args, *extra, code=0, reason=None, status="read")["outline"]

    def test_o8_default_pages_200_200_50(self):
        whole = self.page("--limit", "1000")
        self.assertEqual((whole["total_entries"], whole["returned"], whole["next_offset"]),
                         (450, 450, None))
        pages, nexts, joined, offset = [], [], [], 0
        while offset is not None:
            outline = self.page("--offset", str(offset))
            self.assertEqual((outline["offset"], outline["limit"]), (offset, 200))
            pages.append(outline["returned"])
            nexts.append(outline["next_offset"])
            joined += outline["entries"]
            offset = outline["next_offset"]
        self.assertEqual(pages, [200, 200, 50])
        self.assertEqual(nexts, [200, 400, None])
        self.assertEqual(joined, whole["entries"])

    def test_o8_offset_at_or_beyond_the_end_is_an_empty_page(self):
        for offset in (450, 9999):
            outline = self.page("--offset", str(offset))
            self.assertEqual((outline["returned"], outline["next_offset"], outline["entries"],
                              outline["total_entries"]), (0, None, [], 450))

    def test_o8_limit_one_and_the_cap(self):
        self.assertEqual(self.page("--limit", "1")["next_offset"], 1)
        self.assertEqual(self.page("--limit", "1000")["returned"], 450)

    def test_o8_paging_and_key_arguments_out_of_range_are_usage_errors(self):
        for extra in (["--limit", "0"], ["--limit", "1001"], ["--offset", "-1"],
                      ["--limit", "x"], ["--offset", "1.5"], ["--case", "X"],
                      ["--locator", "/R/@LVVersion"]):
            result = self.run_outline(*self.args, *extra, code=1, reason="usage", status="error")
            self.assertEqual(result["command"], "read-xml-outline")
            self.assertIsNone(result["outline"])

    def test_o8_member_command_has_the_same_paging(self):
        container, link = self.zip_with(self.xml)
        args = ["read-xml-member-outline", str(container), "--expect-sha256",
                rs.sha256_bytes(container.read_bytes()), "--member-index", "0",
                "--member-path", link["member_path"], "--expect-member-sha256",
                link["member_sha256"]]
        outline = self.run_outline(*args, "--offset", "400", code=0, reason=None,
                                   status="read")["outline"]
        self.assertEqual((outline["returned"], outline["next_offset"]), (50, None))
        for extra in (["--limit", "0"], ["--limit", "1001"], ["--offset", "-1"], ["--case", "X"],
                      ["--locator", "L"]):
            self.run_outline(*args, *extra, code=1, reason="usage", status="error")

    def zip_with(self, xml, name="c.zip"):
        member = "Inner/Big.lvlib"
        container = self.write(name, rs.build_zip([(member, xml)]))
        return container, rs.chain_link(name, container.read_bytes(), 0, member, xml)


class NoKeyPeeking(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.xml = doc("<A>x</A>")
        self.path = self.write("Peek.lvlib", self.xml)

    def call(self, argv):
        """Run `cli.main` in this process, recording every path passed to open."""
        opened = []
        real_open, real_os_open = builtins.open, os.open

        def spy_open(file, *a, **k):
            opened.append(os.fspath(file) if not isinstance(file, int) else file)
            return real_open(file, *a, **k)

        def spy_os_open(path, *a, **k):
            opened.append(os.fspath(path))
            return real_os_open(path, *a, **k)

        out = io.StringIO()
        with mock.patch("builtins.open", spy_open), mock.patch("os.open", spy_os_open), \
                contextlib.redirect_stdout(out):
            code = cli.main(argv)
        return code, json.loads(out.getvalue()), opened

    def test_o9_a_case_argument_is_a_usage_error(self):
        args = ["read-xml-outline", str(self.path), "--expect-sha256", rs.sha256_bytes(self.xml)]
        self.run_outline(*args, "--case", str(rs.PROJECT_CASE), code=1, reason="usage",
                         status="error")

    def test_o9_only_the_file_is_opened(self):
        code, result, opened = self.call(["read-xml-outline", str(self.path), "--expect-sha256",
                                          rs.sha256_bytes(self.xml)])
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(opened, [str(self.path)])

    def test_o9_only_the_container_is_opened(self):
        member = "Inner/Peek.lvlib"
        container = self.write("p.zip", rs.build_zip([(member, self.xml)]))
        code, result, opened = self.call([
            "read-xml-member-outline", str(container), "--expect-sha256",
            rs.sha256_bytes(container.read_bytes()), "--member-index", "0", "--member-path",
            member, "--expect-member-sha256", rs.sha256_bytes(self.xml)])
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(opened, [str(container)])
        for path in opened:
            self.assertNotIn("benchmark", pathlib.PurePath(path).parts)
            self.assertFalse(path.endswith(".json"))

    def test_o9_the_module_source_names_neither_the_key_nor_the_case_directory(self):
        source = (rs.REPO / "src" / "lvagent" / "xmloutline.py").read_text(encoding="utf-8")
        self.assertNotIn("atomic_fact", source)
        self.assertNotIn("benchmark/cases", source)

    def test_o9_a_case_json_next_to_the_file_has_no_effect(self):
        args = ["read-xml-outline", str(self.path), "--expect-sha256", rs.sha256_bytes(self.xml)]
        without = self.run_outline(*args, code=0, reason=None, status="read")
        case = self.write("Peek.json", json.dumps(rs.load_json(rs.PROJECT_CASE)).encode("utf-8"))
        with_case = self.run_outline(*args, code=0, reason=None, status="read")
        self.assertEqual(without, with_case)
        self.assertTrue(case.exists())


class ReadOnly(rs.OutlineWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def test_o10_the_input_the_sentinel_and_the_workspace_do_not_change(self):
        xml = doc("<A>x</A>")
        path = self.write("Ro.lvlib", xml)
        sentinel_hash = rs.sha256_file(self.sentinel)
        args = ["read-xml-outline", str(path), "--expect-sha256", rs.sha256_bytes(xml)]
        self.run_outline(*args, code=0, reason=None, status="read")
        self.run_outline(*args, "--offset", "999", code=0, reason=None, status="read")
        self.run_outline(*args[:3], "0" * 64, code=2, reason="original-hash", status="refused")
        self.assertEqual(rs.sha256_file(path), rs.sha256_bytes(xml))
        self.assertEqual(rs.sha256_file(self.sentinel), sentinel_hash)


if __name__ == "__main__":
    unittest.main()
