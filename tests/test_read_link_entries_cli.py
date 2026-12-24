"""`read-link-entries` command line and envelope (slice 14: T10, with the docs check).

Expected values come from spec `## Interface` and `## Tests` (literals below), never from the
command's own output. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import json
import unittest

import read_support as rs
import rsrc_support as rsrc
import test_read_link_entries_cases as lc
from lvagent import cli, linkinfo

COMMAND = lc.COMMAND
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
               "version_declaration", "case", "values", "native", "overall_reading", "gap",
               "limits", "link_entries"]
LIMITS = ("No LabVIEW was run. The entries are the stored linker records of the LIvi, LIfp and "
          "LIbd blocks, found by a byte scan: an ident, a number and a stored path, as bytes. A "
          "path is not a resolved file, a dependency, a class or library membership, a typedef "
          "or a behaviour. An ident_label is the class name that the parser pylabview gives the "
          "stored ident in its newLinkObject function: a label of that parser, not a LabVIEW "
          "name, dependency, sub-VI call or typedef claim. The meaning of idents and of the "
          "bytes between them is not decoded, and the list is not known to be complete.")
MESSAGE = "linker entries listed as stored; see notes"
RAW = rsrc.build([("LIvi", 0, lc.block(b"LVIN", [lc.entry(b"VILB", 0, lc.pth0(1, [b"", b"A.lvclass"]))])),
                  ("LIfp", 0, lc.block(b"FPHP", [])),
                  ("LIbd", 0, lc.block(b"BDHP", [lc.entry(b"IUVI", 2, lc.pth0(1, [b"b.vi"])),
                                                 lc.entry(b"H2CC", 0, lc.empty_path())]))])


class Cli(lc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.path = self.write("x.vi", RAW)
        self.sha = lc.sha(RAW)

    def run_cli(self, *args):
        proc = rs.run_cli(COMMAND, str(self.path), *args)
        return proc, json.loads(proc.stdout.decode("utf-8"))  # one JSON object on stdout

    def test_success_is_one_json_object_with_the_slice_1_fields_and_link_entries(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.endswith(b"}\n"))
        self.assertEqual(set(result), rs.FIELDS | {"link_entries"})
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual(len(result), 17)
        self.assertEqual((result["status"], result["reason"], result["message"]),
                         ("read", None, MESSAGE))
        self.assertEqual((result["command"], result["path"], result["family"], result["size"],
                          result["sha256"]),
                         (COMMAND, str(self.path), "rsrc-binary", len(RAW), self.sha))
        self.assertEqual((result["values"], result["case"], result["root"], result["gap"]),
                         ([], None, None, None))

    def test_native_fields_and_the_declared_version(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(set(result["native"]), rs.NATIVE_FIELDS | {"save_version"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})

    def test_the_limits_text_is_the_spec_text(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(result["limits"], LIMITS)
        self.assertEqual(linkinfo.LIMITS, LIMITS)
        self.assertEqual(linkinfo.new_link_result(COMMAND)["limits"], LIMITS)

    def test_paging_options_reach_the_command(self):
        proc, result = self.run_cli("--expect-sha256", self.sha, "--offset", "1", "--limit", "1")
        page = result["link_entries"]["entries"]
        self.assertEqual((proc.returncode, page["total_entries"], page["offset"], page["limit"],
                          page["returned"], page["next_offset"]), (0, 3, 1, 1, 1, 2))
        self.assertEqual((page["rows"][0]["block"], page["rows"][0]["ident"]), ("LIbd", "IUVI"))

    def test_the_default_limit_is_200_and_the_maximum_1000(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(result["link_entries"]["entries"]["limit"], 200)
        proc, result = self.run_cli("--expect-sha256", self.sha, "--limit", "1000")
        self.assertEqual((proc.returncode, result["link_entries"]["entries"]["limit"]), (0, 1000))

    def test_usage_errors_exit_1_with_one_json_object(self):
        cases = (("--offset", "-1"), ("--limit", "0"), ("--limit", "1001"), ("--limit", "x"),
                 ("--offset", "x"))
        for extra in cases:
            with self.subTest(extra):
                proc, result = self.run_cli("--expect-sha256", self.sha, *extra)
                self.assertEqual((proc.returncode, result["reason"], result["status"]),
                                 (1, "usage", "error"))
                self.assertEqual(result["command"], COMMAND)
                self.assertIsNone(result["link_entries"])
                self.assertEqual(set(result), rs.FIELDS | {"link_entries"})

    def test_a_missing_or_malformed_expected_hash_is_a_usage_error(self):
        proc = rs.run_cli(COMMAND, str(self.path))
        self.assertEqual((proc.returncode, json.loads(proc.stdout)["reason"]), (1, "usage"))
        proc, result = self.run_cli("--expect-sha256", "abc")
        self.assertEqual((proc.returncode, result["reason"]), (1, "usage"))

    def test_the_command_is_registered_last(self):
        self.assertEqual(cli.LINK_COMMANDS, (COMMAND,))
        self.assertEqual(cli.READ_COMMANDS[-7], COMMAND)
        proc = rs.run_cli("no-such-command")
        message = json.loads(proc.stdout)["message"].replace("'", "")
        self.assertTrue(message.endswith("find-declared-references, read-link-entries, "
                                         "read-type-list, read-diagram-graph, read-connector-pane, "
                                         "read-class-private-data, read-vi-settings, "
                                         "read-class-member-panes, "
                                         "find-typedef-users)"), message)

    def test_an_internal_error_is_reported_with_the_link_result(self):
        from unittest import mock
        with mock.patch.object(linkinfo, "read_link_entries", side_effect=RuntimeError("boom")), \
                mock.patch("sys.stdout") as out:
            code = cli.main([COMMAND, str(self.path), "--expect-sha256", self.sha])
        text = "".join(c.args[0] for c in out.write.call_args_list)
        result = json.loads(text)
        self.assertEqual((code, result["reason"], result["limits"]), (1, "internal", LIMITS))
        self.assertIsNone(result["link_entries"])

    def test_the_input_file_is_not_changed(self):
        self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(self.path.read_bytes(), RAW)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["x.vi"])


class Docs(unittest.TestCase):
    def test_the_cli_document_has_a_read_link_entries_section(self):
        text = (rs.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        self.assertIn("read-link-entries", text)
        start = text.index("read-link-entries")
        for word in ("linkinfo-header", "linkinfo-count-mismatch", "--expect-sha256", "--offset",
                     "--limit", "No LabVIEW was run", "LIvi", "LIfp", "LIbd", "PTH0"):
            self.assertIn(word, text[start:], word)


if __name__ == "__main__":
    unittest.main()
