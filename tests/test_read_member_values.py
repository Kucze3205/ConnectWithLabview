"""S6, S14 and the success paths of S15/S16: members of synthetic zips (spec 0250).

The member is a copy of `benchmark/real-project-0107/original.lvproj`; expected values come
from `benchmark/cases/dev/project-ppl.json`, never from `lvagent`. Nothing here needs the cache.
"""
import json
import unittest

import read_support as rs

MEMBER_NAME = "Inner/AF PPL.lvproj"


class MemberValues(rs.MemberWorkspace, unittest.TestCase):
    def setUp(self):
        self.setUpWorkspace()
        self.container_bytes = rs.build_zip([("Inner/decoy.txt", b"decoy"),
                                             (MEMBER_NAME, self.project_bytes),
                                             ("Inner/tail.txt", b"tail")])
        self.container = self.write("Test Plan.zip", self.container_bytes)
        self.link = rs.chain_link("Test Plan.zip", self.container_bytes, 1, MEMBER_NAME,
                                  self.project_bytes)
        self.pairs = rs.expected_pairs(self.project_case)[:5]

    def test_s6_five_locators_by_index_path_and_hashes(self):
        self.assertEqual(rs.sha256_bytes(self.project_bytes), rs.PROJECT_SHA256)
        result = self.run_member(*self.values_args(self.container, self.link,
                                                   *[loc for _, loc, _ in self.pairs]),
                                 code=0, reason=None, status="read")
        self.assertEqual(result["command"], "read-xml-member-values")
        self.assertEqual(result["family"], "lvproj")
        self.assertEqual(result["path"], str(self.container))
        self.assertEqual((result["sha256"], result["size"]),
                         (rs.sha256_bytes(self.container_bytes), len(self.container_bytes)))
        self.assertEqual(result["root"]["tag"], "Project")
        self.assertEqual(result["member"]["index"], 1)
        self.assertEqual(result["member"]["path"], MEMBER_NAME)
        self.assertEqual(result["member"]["size"], len(self.project_bytes))
        self.assertEqual(result["member"]["sha256"], rs.PROJECT_SHA256)
        self.assertEqual(result["member"]["compress_type"], 8)
        self.assertEqual(result["member"]["kind"], "xml-text")
        self.assertEqual(len(result["values"]), 5)
        for got, (_, loc, want) in zip(result["values"], self.pairs):
            self.assertEqual((got["claim_id"], got["locator"], got["found"], got["value"]),
                             (None, loc, True, want))

    def test_inventory_on_a_synthetic_chain(self):
        case_path = self.write("case.json", json.dumps(
            rs.archive_case(self.project_case, self.link)).encode("utf-8"))
        result = self.run_member(*self.inventory_args(self.container, case_path),
                                 code=0, reason=None, status="read")
        self.assertEqual(result["case"]["container_sha256"], self.link["container_sha256"])
        self.assertEqual(result["case"]["member_sha256"], self.link["member_sha256"])
        want = rs.expected_pairs(self.project_case)
        self.assertEqual(len(result["values"]), len(want))
        self.assertEqual(sum(1 for got, (_, _, v) in zip(result["values"], want)
                             if got["found"] and got["value"] == v), len(want))

    def test_s14_case_values_are_never_peeked(self):
        outputs = []
        for value in (None, "X"):
            case = rs.archive_case(self.project_case, self.link, value=value)
            case_path = self.write(f"case-{value}.json", json.dumps(case).encode("utf-8"))
            result = self.run_member(*self.inventory_args(self.container, case_path),
                                     code=0, reason=None, status="read")
            outputs.append(json.dumps(result["values"], sort_keys=True))
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotIn('"value": "X"', outputs[1])

    def test_a_bom_member_reads_without_the_bom_in_values(self):
        xml = (b'<?xml version="1.0" encoding="UTF-8"?>\n<Project LVVersion="15008000">'
               b"<A>t</A></Project>\n")
        data = rs.BOM + xml
        container = self.write("bom.zip", rs.build_zip([("a/x.lvproj", data)]))
        link = rs.chain_link("bom.zip", container.read_bytes(), 0, "a/x.lvproj", data)
        result = self.run_member(*self.values_args(container, link, "/Project/A/text()",
                                                   "/Project/@LVVersion"),
                                 code=0, reason=None, status="read")
        self.assertEqual([v["value"] for v in result["values"]], ["t", "15008000"])
        self.assertEqual(result["member"]["sha256"], rs.sha256_bytes(data))
        self.assertTrue(all("﻿" not in v["value"] for v in result["values"]))

    def test_absent_locator_is_found_false_with_exit_0(self):
        result = self.run_member(*self.values_args(self.container, self.link,
                                                   "/Project/Item[999999]/@Name"),
                                 code=0, reason=None, status="read")
        self.assertFalse(result["values"][0]["found"])
        self.assertIsNone(result["values"][0]["value"])


if __name__ == "__main__":
    unittest.main()
