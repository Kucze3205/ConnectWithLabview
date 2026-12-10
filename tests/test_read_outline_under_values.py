"""U3, U6, U7, U10, U11 and U12 on synthetic input: `--under` (spec 0256).

Nothing here needs the prepared cache; no test skips. Expected values are computed by the
test from the unfiltered outline of the same synthetic file or from the tree it wrote.
"""
import builtins
import contextlib
import io
import json
import os
import pathlib
import unittest
from unittest import mock

import read_support as rs

from lvagent import cli

OPEN = '<?xml version="1.0" encoding="UTF-8"?>\n<R LVVersion="1"'
MEMBER_NAME = "Inner/Synth.lvlib"


def doc(body, attrs=""):
    return (OPEN + attrs + ">" + body + "</R>\n").encode("utf-8")


class Synthetic(rs.UnderWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()

    def file_args(self, xml, name="Synth.lvlib"):
        path = self.write(name, xml)
        return ["read-xml-outline", str(path), "--expect-sha256", rs.sha256_bytes(xml)]

    def member_args(self, xml, name="c.zip"):
        container = self.write(name, rs.build_zip([(MEMBER_NAME, xml)]))
        return ["read-xml-member-outline", str(container), "--expect-sha256",
                rs.sha256_bytes(container.read_bytes()), "--member-index", "0",
                "--member-path", MEMBER_NAME, "--expect-member-sha256", rs.sha256_bytes(xml)]

    def read(self, args, *extra):
        return self.run_outline(*args, *extra, code=0, reason=None, status="read")["outline"]

    # U3: the step boundary, with a negative control
    def test_u3_the_prefix_selects_the_element_not_a_string(self):
        body = "".join(f'<Item n="{i}"><Sub m="{i}"/></Item>' for i in range(1, 12))
        args = self.file_args(doc(body))
        whole = self.read(args, "--limit", "1000")["entries"]
        self.assertEqual(len(whole), 1 + 11 * 2)
        outline = self.read(args, "--under", "/R/Item[1]")
        self.assertEqual([e["locator"] for e in outline["entries"]],
                         ["/R/Item[1]/@n", "/R/Item[1]/Sub[1]/@m"])
        for entry in outline["entries"]:
            self.assertFalse(entry["locator"].startswith(("/R/Item[10]", "/R/Item[11]")))
        want = [e for e in whole if e["locator"].startswith("/R/Item[1]/")]
        self.assertEqual(outline["entries"], want)
        bare = [e for e in whole if e["locator"].startswith("/R/Item[1")]
        self.assertGreater(len(bare), len(outline["entries"]))
        self.assertEqual(len(bare), 2 + 2 * 2)
        for prefix in ("/R/Item[1", "/R/Item"):
            result = self.run_outline(*args, "--under", prefix, code=1, reason="locator-invalid",
                                      status="error")
            self.assertIsNone(result["outline"])

    # U6: paging on the filtered set
    def test_u6_paging_counts_the_subtree(self):
        attrs = "".join(f' a{i}="{i}"' for i in range(449))
        other = "".join(f' b{i}="{i}"' for i in range(100))
        xml = doc(f"<S{attrs}>t</S><O{other}/>")
        for args in (self.file_args(xml), self.member_args(xml)):
            whole = self.read(args, "--under", "/R/S[1]", "--limit", "1000")
            self.assertEqual((whole["total_entries"], whole["returned"], whole["next_offset"]),
                             (450, 450, None))
            pages, nexts, joined, offset = [], [], [], 0
            while offset is not None:
                outline = self.read(args, "--under", "/R/S[1]", "--offset", str(offset))
                self.assertEqual((outline["offset"], outline["limit"], outline["under"]),
                                 (offset, 200, "/R/S[1]"))
                self.assertEqual(outline["total_entries"], 450)
                pages.append(outline["returned"])
                nexts.append(outline["next_offset"])
                joined += outline["entries"]
                offset = outline["next_offset"]
            self.assertEqual(pages, [200, 200, 50])
            self.assertEqual(nexts, [200, 400, None])
            self.assertEqual(joined, whole["entries"])
            for offset in (450, 9999):
                outline = self.read(args, "--under", "/R/S[1]", "--offset", str(offset))
                self.assertEqual((outline["returned"], outline["next_offset"],
                                  outline["entries"], outline["total_entries"]),
                                 (0, None, [], 450))
            for extra in (["--limit", "0"], ["--limit", "1001"], ["--offset", "-1"],
                          ["--limit", "x"]):
                self.run_outline(*args, "--under", "/R/S[1]", *extra, code=1, reason="usage",
                                 status="error")

    # U7: an empty element is a read, an absent prefix is a refusal
    def test_u7_an_empty_element_is_a_successful_empty_outline(self):
        xml = b'<R LVVersion="1"><A/></R>'
        for args in (self.file_args(xml), self.member_args(xml)):
            result = self.run_outline(*args, "--under", "/R/A[1]", code=0, reason=None,
                                      status="read")
            outline = result["outline"]
            self.assertEqual((outline["total_entries"], outline["entries"], outline["returned"],
                              outline["next_offset"], outline["under"]),
                             (0, [], 0, None, "/R/A[1]"))
            self.assertEqual(outline["omitted"], {"whitespace_text": 0, "tail_text": 0,
                                                  "unaddressable_attribute": 0,
                                                  "unaddressable_element": 0})

    def test_u7_a_missing_index_or_tag_is_under_not_found(self):
        xml = doc('<A><B/></A><A/>')
        for args in (self.file_args(xml), self.member_args(xml)):
            for prefix, step, parent, count in (("/R/A[3]", "A[3]", "/R", 2),
                                                ("/R/Z[1]", "Z[1]", "/R", 0),
                                                ("/R/A[1]/B[2]", "B[2]", "/R/A[1]", 1),
                                                ("/R/A[2]/B[1]", "B[1]", "/R/A[2]", 0)):
                result = self.run_outline(*args, "--under", prefix, code=2,
                                          reason="under-not-found", status="refused")
                self.assertIsNone(result["outline"])
                self.assertEqual(result["message"],
                                 f"no element {step} under {parent} ({count} such children)")

    def test_u7_the_prefix_is_checked_after_the_file(self):
        xml = doc("<A/>")
        args = self.file_args(xml)
        args[args.index("--expect-sha256") + 1] = "0" * 64
        self.run_outline(*args, "--under", "nonsense", code=2, reason="original-hash",
                         status="refused")

    # U10: member mode equals the file mode of the same bytes
    def test_u10_member_outline_equals_the_file_outline(self):
        xml = doc('<A n="1"><B>x</B></A><A n="2"/>', ' k="v"')
        member = self.member_args(xml)
        plain = self.file_args(xml)
        for prefix in ("/R", "/R/A[1]", "/R/A[1]/B[1]", "/R/A[2]"):
            from_zip = self.run_outline(*member, "--under", prefix, code=0, reason=None,
                                        status="read")
            from_file = self.run_outline(*plain, "--under", prefix, code=0, reason=None,
                                         status="read")
            self.assertEqual(from_zip["outline"], from_file["outline"], prefix)
            self.assertEqual(set(from_zip), rs.FIELDS | {"member", "outline"})
            self.assertEqual(set(from_file), rs.FIELDS | {"outline"})
        sub = self.read(member, "--under", "/R/A[1]")
        self.assertEqual([e["locator"] for e in sub["entries"]],
                         ["/R/A[1]/@n", "/R/A[1]/B[1]/text()"])

    # the subtree counts on synthetic input: the tail of the prefix element is not counted
    def test_the_tail_of_the_prefix_element_is_not_counted_but_its_children_are(self):
        xml = doc("<A>\n<B/>tail1<C/></A>tail0<D/>")
        args = self.file_args(xml)
        whole = self.read(args)
        self.assertEqual(whole["omitted"]["tail_text"], 2)
        under = self.read(args, "--under", "/R/A[1]")
        self.assertEqual(under["omitted"]["tail_text"], 1)
        self.assertEqual(under["omitted"]["whitespace_text"], 1)
        self.assertEqual(under["entries"], [])

    def test_the_under_key_is_present_only_with_the_option(self):
        args = self.file_args(doc("<A/>"))
        plain = self.read(args)
        self.assertEqual(list(plain), rs.OUTLINE_KEYS)
        under = self.read(args, "--under", "/R")
        self.assertEqual(list(under), rs.UNDER_OUTLINE_KEYS)
        self.assertEqual(under["under"], "/R")
        self.assertEqual(under["entries"], plain["entries"])

    def test_u12_the_workspace_is_unchanged_by_every_path(self):
        xml = doc('<A n="1"/>')
        args = self.file_args(xml)
        before = rs.sha256_file(self.sentinel), rs.sha256_bytes(xml)
        for prefix, code, reason, status in (("/R/A[1]", 0, None, "read"),
                                             ("/R/A[9]", 2, "under-not-found", "refused"),
                                             ("R", 1, "locator-invalid", "error")):
            self.run_outline(*args, "--under", prefix, code=code, reason=reason, status=status)
        self.assertEqual((rs.sha256_file(self.sentinel), rs.sha256_file(args[1])),
                         before)


class NoKeyPeeking(rs.UnderWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.xml = doc("<A>x</A>")
        self.path = self.write("Peek.lvlib", self.xml)
        self.args = ["read-xml-outline", str(self.path), "--expect-sha256",
                     rs.sha256_bytes(self.xml), "--under", "/R/A[1]"]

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

    def test_u11_a_case_argument_is_a_usage_error(self):
        self.run_outline(*self.args, "--case", str(rs.PROJECT_CASE), code=1, reason="usage",
                         status="error")
        self.run_outline(*self.args, "--locator", "/R/@LVVersion", code=1, reason="usage",
                         status="error")

    def test_u11_only_the_file_is_opened(self):
        code, result, opened = self.call(self.args)
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(opened, [str(self.path)])

    def test_u11_only_the_container_is_opened(self):
        container = self.write("p.zip", rs.build_zip([(MEMBER_NAME, self.xml)]))
        code, result, opened = self.call([
            "read-xml-member-outline", str(container), "--expect-sha256",
            rs.sha256_bytes(container.read_bytes()), "--member-index", "0", "--member-path",
            MEMBER_NAME, "--expect-member-sha256", rs.sha256_bytes(self.xml),
            "--under", "/R/A[1]"])
        self.assertEqual((code, result["status"]), (0, "read"))
        self.assertEqual(opened, [str(container)])
        for path in opened:
            self.assertNotIn("benchmark", pathlib.PurePath(path).parts)
            self.assertFalse(path.endswith(".json"))

    def test_u11_the_module_source_names_neither_the_key_nor_the_case_directory(self):
        source = (rs.REPO / "src" / "lvagent" / "xmloutline.py").read_text(encoding="utf-8")
        self.assertNotIn("atomic_fact", source)
        self.assertNotIn("benchmark/cases", source)

    def test_u11_a_case_json_next_to_the_file_has_no_effect(self):
        without = self.run_outline(*self.args, code=0, reason=None, status="read")
        case = self.write("Peek.json", json.dumps(rs.load_json(rs.PROJECT_CASE)).encode("utf-8"))
        with_case = self.run_outline(*self.args, code=0, reason=None, status="read")
        self.assertEqual(without, with_case)
        self.assertTrue(case.exists())


if __name__ == "__main__":
    unittest.main()
