"""`read-heap-values --types` refusals of the VCTP and DTHP blocks and their order (slice 17: U12).

Spec: docs/research/0301-reading-slice17-spec.md `## Refusals`, `## Tests` U12. Each file is built
from the fixture `constant-2-separate.vi` with the helpers of `heap_support`. The exit code of each
case is the one `read-type-list` returns for the same file (a reviewed command), and the reason is
the literal of the spec's refusal table. No test here skips.
"""
import json
import struct
import unittest
import zlib

import heap_support as hs
import rsrc_support as rsrc

FIXTURE = hs.fixture("constant-2-separate.vi")


def vctp_block(data):
    return struct.pack(">I", len(data)) + zlib.compress(data)


def good_payload(raw, block_type):
    return [p for t, _, p in hs.block_payloads(raw) if t == block_type][0]


class Refusals(hs.HeapWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.raw = FIXTURE.read_bytes()
        self.vctp = good_payload(self.raw, "VCTP")
        self.dthp = good_payload(self.raw, "DTHP")

    def cases(self):
        """`(label, reason, file bytes)` of the seven built files of U12."""
        raw = self.raw
        return [
            ("no VCTP", "heap-block-missing", hs.rebuild(raw, drop={("VCTP", 0)})),
            ("two VCTP", "heap-block-ambiguous", hs.rebuild(raw, extra=[("VCTP", 1, self.vctp)])),
            ("no DTHP", "heap-block-missing", hs.rebuild(raw, drop={("DTHP", 0)})),
            ("two DTHP", "heap-block-ambiguous", hs.rebuild(raw, extra=[("DTHP", 1, self.dthp)])),
            ("bad zlib", "heap-decompression",
             hs.rebuild(raw, {("VCTP", 0): struct.pack(">I", 40) + b"not a zlib stream"})),
            # a flat count of 5 with one descriptor (size 4, flags 0, code 0x21) and nothing after it
            ("descriptors do not fit", "type-list-malformed",
             hs.rebuild(raw, {("VCTP", 0): vctp_block(struct.pack(">I", 5) + b"\x00\x04\x00\x21")})),
            ("short DTHP", "type-list-malformed", hs.rebuild(raw, {("DTHP", 0): b"\x00"})),
        ]

    def run_command(self, command, path, *extra):
        argv = [command, str(path), "--expect-sha256", rsrc.sha256_bytes(path.read_bytes())]
        if command == hs.VALUES_COMMAND:
            argv[2:2] = ["--heap", "BDHb"]
        code, out, _ = rsrc.run_main_checked(argv + list(extra), [path])
        return code, json.loads(out)

    def test_u12_each_case_is_refused_with_its_reason_and_the_exit_code_of_read_type_list(self):
        plain_rows = hs.read_values(FIXTURE, "BDHb")[1]["heap_values"]["values"]
        for label, reason, data in self.cases():
            with self.subTest(label):
                path = self.write("case.vi", data)
                list_code, listed = self.run_command("read-type-list", path)
                self.assertEqual(listed["reason"], reason, listed["message"])
                self.assertNotEqual(list_code, 0)
                code, result = self.run_command(hs.VALUES_COMMAND, path, "--types")
                self.assertEqual((code, result["status"], result["reason"]),
                                 (list_code, "refused", reason), result["message"])
                self.assertEqual(listed["status"], "refused")
                self.assertEqual(result["message"], listed["message"])
                self.assertIsNone(result.get("heap_values"))
                self.assertTrue(result["limits"].startswith(hs.VALUES_LIMITS + " "))
                # the same file without the flag reads, with the rows of slice 12
                code, result = self.run_command(hs.VALUES_COMMAND, path)
                self.assertEqual((code, result["status"]), (0, "read"), result["message"])
                self.assertEqual(result["heap_values"]["values"], plain_rows)
                self.assertNotIn("types", result["heap_values"])
                self.assertEqual(result["limits"], hs.VALUES_LIMITS)

    def test_u12_a_broken_heap_wins_over_a_broken_vctp(self):
        h = hs.heap_of(self.raw)[:-1]
        both = hs.rebuild(hs.with_heap(self.raw, h), drop={("VCTP", 0)})
        path = self.write("both.vi", both)
        code, result = self.run_command(hs.VALUES_COMMAND, path, "--types")
        self.assertEqual((code, result["reason"]), (2, "heap-length-prefix"), result["message"])
        only_heap = self.write("heap.vi", hs.with_heap(self.raw, h))
        code, result = self.run_command(hs.VALUES_COMMAND, only_heap, "--types")
        self.assertEqual((code, result["reason"]), (2, "heap-length-prefix"))
        code, result = self.run_command(hs.VALUES_COMMAND, only_heap)
        self.assertEqual((code, result["reason"]), (2, "heap-length-prefix"))

    def test_u12_a_page_without_typed_rows_still_reads_the_type_blocks(self):
        path = self.write("novctp.vi", hs.rebuild(self.raw, drop={("VCTP", 0)}))
        code, result = self.run_command(hs.VALUES_COMMAND, path, "--types", "--tag", "OF__bounds")
        self.assertEqual((code, result["reason"]), (2, "heap-block-missing"))


if __name__ == "__main__":
    unittest.main()
