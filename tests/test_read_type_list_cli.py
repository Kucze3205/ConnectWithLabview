"""`read-type-list` command line, envelope, registration and isolation (slice 16: T7 usage, T12, T14).

Expected values come from spec `## Interface` and `## Tests` (literals below), never from the
command's own output. Nothing here needs `LABVIEW_ENVIRONMENT`; no test skips.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import read_support as rs
import test_read_type_list_cases as tc
from lvagent import cli, typelist

COMMAND = tc.COMMAND
RESULT_KEYS = ["status", "reason", "message", "command", "path", "family", "sha256", "size", "root",
               "version_declaration", "case", "values", "native", "overall_reading", "gap",
               "limits", "type_list"]
LIMITS = ("No LabVIEW was run. The rows are the stored type descriptors of the VCTP block: an "
          "index, a size, flags and a type code as bytes, with the payload left as bytes. A "
          "type_label is the name that the parser pylabview gives the type code in its "
          "TD_FULL_TYPE enumeration: a label of that parser, not a LabVIEW type name, wire type "
          "or data type. The flags and the payload (the members of a cluster, the element of an "
          "array) are not decoded, except the name of a TypeDef (type code 0xF1): typedef is the "
          "qualified name as stored, not a claim that the file exists or that LabVIEW resolves it. "
          "A typeid join states the rule of "
          "pylabview (the DTHP count and index shift, then the top-level list): it is a parser "
          "rule checked against the file, not LabVIEW's meaning of a TypeID, and a type found is "
          "not known to be the type LabVIEW means.")
MESSAGE = "type list listed as stored; see notes"
RAW = tc.file_of(tc.vctp_data(tc.SMALL, [4, 0, 2]), tc.dthp(3, 2))


class Cli(tc.Workspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.path = self.write("x.vi", RAW)
        self.sha = tc.sha(RAW)

    def run_cli(self, *args):
        proc = rs.run_cli(COMMAND, str(self.path), *args)
        return proc, json.loads(proc.stdout.decode("utf-8"))  # one JSON object on stdout

    def test_success_is_one_json_object_with_the_slice_1_fields_and_type_list(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(proc.stdout.endswith(b"}\n"))
        self.assertEqual(set(result), rs.FIELDS | {"type_list"})
        self.assertEqual(list(result), RESULT_KEYS)
        self.assertEqual(len(result), 17)
        self.assertEqual((result["status"], result["reason"], result["message"]),
                         ("read", None, MESSAGE))
        self.assertEqual((result["command"], result["path"], result["family"], result["size"],
                          result["sha256"]),
                         (COMMAND, str(self.path), "rsrc-binary", len(RAW), self.sha))
        self.assertEqual((result["values"], result["case"], result["root"], result["gap"]),
                         ([], None, None, None))
        self.assertEqual(list(result["type_list"]),
                         ["vctp_block", "dthp_block", "save_versions", "compression",
                          "heap_slice", "flat_count", "top_count", "descriptors", "type_codes",
                          "unlabelled_descriptors", "typeid", "notes", "label_source"])

    def test_native_fields_and_the_declared_version(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(set(result["native"]), rs.NATIVE_FIELDS | {"save_version"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})

    def test_t12_the_limits_text_and_the_notes_are_the_spec_text(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(result["limits"], LIMITS)
        self.assertEqual(typelist.LIMITS, LIMITS)
        self.assertEqual(typelist.new_type_result(COMMAND)["limits"], LIMITS)
        self.assertEqual(result["type_list"]["notes"], tc.NOTES)
        self.assertEqual(len(result["type_list"]["notes"]), 8)
        self.assertFalse(tc.FORBIDDEN & tc.keys_at_any_depth(result))

    def test_the_typeid_option_reaches_the_command(self):
        proc, result = self.run_cli("--expect-sha256", self.sha, "--typeid", "2")
        joined = result["type_list"]["typeid"]
        self.assertEqual((proc.returncode, joined["requested"], joined["resolved"],
                          joined["top_index"], joined["flat_index"]), (0, 2, True, 3, 2))
        self.assertEqual(joined["descriptor"]["type_code"], 0x30)
        proc, result = self.run_cli("--expect-sha256", self.sha, "--typeid", "4294967295")
        self.assertEqual((proc.returncode, result["type_list"]["typeid"]["unresolved_reason"]),
                         (0, "typeid-out-of-range"))
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertIsNone(result["type_list"]["typeid"])

    def test_paging_options_reach_the_command(self):
        proc, result = self.run_cli("--expect-sha256", self.sha, "--offset", "1", "--limit", "2")
        page = result["type_list"]["descriptors"]
        self.assertEqual((proc.returncode, page["total"], page["offset"], page["limit"],
                          page["returned"], page["next_offset"]), (0, 5, 1, 2, 2, 3))
        self.assertEqual([r["index"] for r in page["rows"]], [1, 2])

    def test_the_default_limit_is_200_and_the_maximum_1000(self):
        proc, result = self.run_cli("--expect-sha256", self.sha)
        self.assertEqual(result["type_list"]["descriptors"]["limit"], 200)
        proc, result = self.run_cli("--expect-sha256", self.sha, "--limit", "1000")
        self.assertEqual((proc.returncode, result["type_list"]["descriptors"]["limit"]),
                         (0, 1000))

    def test_t7_usage_errors_exit_1_with_one_json_object(self):
        cases = (("--offset", "-1"), ("--limit", "0"), ("--limit", "1001"), ("--limit", "x"),
                 ("--offset", "x"), ("--typeid", "-1"), ("--typeid", "x"),
                 ("--typeid", "4294967296"), ("--typeid", "1.5"), ("--typeid", ""))
        for extra in cases:
            with self.subTest(extra):
                proc, result = self.run_cli("--expect-sha256", self.sha, *extra)
                self.assertEqual((proc.returncode, result["reason"], result["status"]),
                                 (1, "usage", "error"))
                self.assertEqual(result["command"], COMMAND)
                self.assertIsNone(result["type_list"])
                self.assertEqual(set(result), rs.FIELDS | {"type_list"})
                self.assertEqual(result["limits"], LIMITS)

    def test_t7_a_missing_or_malformed_expected_hash_is_a_usage_error(self):
        for args in ((), ("--expect-sha256", "abc"), ("--expect-sha256", "z" * 64)):
            proc = rs.run_cli(COMMAND, str(self.path), *args)
            self.assertEqual((proc.returncode, json.loads(proc.stdout)["reason"]), (1, "usage"))

    def test_the_hash_may_be_upper_case(self):
        proc, result = self.run_cli("--expect-sha256", self.sha.upper())
        self.assertEqual((proc.returncode, result["status"]), (0, "read"))

    def test_an_internal_error_is_reported_with_the_type_result(self):
        with mock.patch.object(typelist, "read_type_list", side_effect=RuntimeError("boom")), \
                mock.patch("sys.stdout") as out:
            code = cli.main([COMMAND, str(self.path), "--expect-sha256", self.sha])
        result = json.loads("".join(c.args[0] for c in out.write.call_args_list))
        self.assertEqual((code, result["reason"], result["limits"]), (1, "internal", LIMITS))
        self.assertIsNone(result["type_list"])

    def test_the_input_file_is_not_changed(self):
        before = self.path.stat().st_mtime_ns
        self.run_cli("--expect-sha256", self.sha, "--typeid", "1")
        self.assertEqual(self.path.read_bytes(), RAW)
        self.assertEqual(self.path.stat().st_mtime_ns, before)
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ["x.vi"])


class Registration(unittest.TestCase):
    """T14 [fix]: the command is registered last, `--help` names its options."""

    def test_the_command_is_registered_last(self):
        self.assertEqual(cli.TYPE_COMMANDS, (COMMAND,))
        self.assertEqual(cli.READ_COMMANDS[-6], COMMAND)
        self.assertEqual(cli.READ_COMMANDS[-7], "read-link-entries")
        proc = rs.run_cli("no-such-command")
        message = json.loads(proc.stdout)["message"].replace("'", "")
        self.assertTrue(message.endswith("find-declared-references, read-link-entries, "
                                         "read-type-list, read-diagram-graph, read-connector-pane, "
                                         "read-class-private-data, read-vi-settings, "
                                         "read-class-member-panes, "
                                         "find-typedef-users)"), message)

    def test_help_names_the_options(self):
        proc = rs.run_cli(COMMAND, "--help")
        self.assertEqual(proc.returncode, 0)
        text = proc.stdout.decode("utf-8")
        for word in ("--typeid", "--offset", "--limit", "--expect-sha256"):
            self.assertIn(word, text)


class NoPylabview(unittest.TestCase):
    """T14 [fix]: the modules import no pylabview, pylavi or inspect_vi, in source or at run time."""
    FORBIDDEN = ("pylabview", "pylavi", "inspect_vi")
    WRAPPER = (
        "import contextlib, io, json, sys\n"
        "import lvagent.typelist, lvagent.typenames\n"
        "before = sorted(sys.modules)\n"
        "from lvagent import cli\n"
        "with contextlib.redirect_stdout(io.StringIO()) as out:\n"
        "    code = cli.main(sys.argv[1:])\n"
        "sys.stderr.write(json.dumps({'code': code, 'before': before,\n"
        "                             'modules': sorted(sys.modules)}))\n"
        "sys.stdout.write(out.getvalue())\n")

    def test_no_such_module_after_an_import_and_a_run(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
        env["PYTHONPATH"] = "src"
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "x.vi"
            path.write_bytes(RAW)
            proc = subprocess.run(
                [sys.executable, "-B", "-c", self.WRAPPER, COMMAND, str(path), "--expect-sha256",
                 tc.sha(RAW), "--typeid", "1"],
                cwd=rs.REPO, env=env, capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        info = json.loads(proc.stderr.decode("utf-8"))
        self.assertEqual(info["code"], 0)
        for modules in (info["before"], info["modules"]):
            self.assertIn("lvagent.typelist", modules)
            self.assertIn("lvagent.typenames", modules)
            self.assertEqual([m for m in modules
                              if any(m.lower().startswith(f) for f in self.FORBIDDEN)], [])

    def test_no_import_line_names_them_and_typelist_does_not_import_zlib(self):
        for name in ("typelist.py", "typenames.py"):
            text = (rs.REPO / "src" / "lvagent" / name).read_text(encoding="utf-8")
            self.assertEqual(
                re.findall(r"^\s*(?:import|from)\b.*(?:pylabview|pylavi|inspect_vi).*$", text,
                           re.M | re.I), [], name)
        text = (rs.REPO / "src" / "lvagent" / "typelist.py").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\s*(?:import|from)\s+zlib\b.*$", text, re.M), [])
        self.assertIn("heapread.decompress", text)


class Docs(unittest.TestCase):
    """T14 [fix]: the new last section of `docs/product/cli.md`."""

    def setUp(self):
        text = (rs.REPO / "docs" / "product" / "cli.md").read_text(encoding="utf-8")
        marker = "## Reading slice 16: type list"
        self.text = text
        self.section = text[text.index(marker):].split("\n## ", 1)[0]

    def test_the_section_exists_once(self):
        self.assertEqual(self.text.count("## Reading slice 16: type list"), 1)
        self.assertEqual(re.findall(r"^## ", self.section, re.M), ["## "])

    def test_it_names_the_command_options_refusals_and_notes(self):
        for word in ("read-type-list", "--expect-sha256", "--typeid", "--offset", "--limit",
                     "type-list-malformed", "heap-block-missing", "heap-block-ambiguous",
                     "heap-decompression", "heap-too-large", "typeid-out-of-range",
                     "top-index-out-of-range", "No LabVIEW was run", "VCTP", "DTHP", "top_refs",
                     "index_shift", "preview_length", "label_source", "unlabelled_descriptors",
                     "4,194,302", "4,194,300"):
            self.assertIn(word, self.section, word)

    def test_it_states_the_seven_notes_topics_and_the_pinned_table_source(self):
        for topic in ("position in the flat descriptor list", "stored descriptor size",
                      "flags and the payload are not decoded", "TD_FULL_TYPE",
                      "top-level list entries", "top_index = index_shift + typeid - 1",
                      "sha256 is over the whole payload"):
            self.assertIn(topic, self.section, topic)
        for word in ("LVdatatype.py", "47-125", "78c809d038d803e4c883f7cf4c5546dfff2d83f773f9b4526c66850b7749505b",
                     "5f20e23de6a386021eb955c825cc43d221f09ff1"):
            self.assertIn(word, self.section, word)

    def test_it_records_the_dthp_version_limit_of_the_rule(self):
        self.assertIn("8.0.0.1", self.section)
        self.assertIn("LVblock.py:3190", self.section)
        self.assertIn("corpus versions", self.section)

    def test_the_text_contains_the_limits_and_the_notes_verbatim(self):
        self.assertIn(LIMITS, " ".join(self.section.split()))
        for note in tc.NOTES:
            self.assertIn(note, self.section)


if __name__ == "__main__":
    unittest.main()
