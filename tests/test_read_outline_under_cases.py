"""U1-U7, U10 and U12 [env] parts: `--under` on the ten development artifacts (spec 0256).

Every test skips as a whole, with the reason, without `LABVIEW_ENVIRONMENT`; no subtest skips
and then asserts a total. Expected values come from `check_xml_keys.resolve`, the case files,
the unfiltered slice 3 outline filtered by locator in the test and an independent `ET.iter()`
count, never from the filtered `lvagent` output. Sweeps over hundreds of prefixes call
`lvagent.cli.main` in this process; the pins at the end spawn the documented CLI.
"""
import hashlib
import json
import os
import pathlib
import tempfile
import unittest
import xml.etree.ElementTree as ET

import read_support as rs
import test_read_outline_cases as slice3

NAMES = [name for name, _ in rs.OUTLINE_ARTIFACTS]
R_COUNT = [1] * 10
C_COUNT = [4, 4, 6, 7, 40, 17, 23, 46, 1, 13]
P_COUNT = [59, 63, 4, 4, 10, 49, 18, 90, 61, 11]
A_COUNT = [69, 73, 7, 8, 42, 57, 57, 257, 70, 26]
A_ENTRIES = [872, 923, 37, 43, 238, 503, 407, 2138, 901, 181]
ROOT_OWN = [2, 2, 1, 1, 1, 1, 1, 1, 2, 1]
CHILD_ENTRIES = [198, 210, 18, 21, 117, 161, 157, 757, 202, 65]
ENDING_1 = [8, 9, 2, 2, 3, 13, 11, 32, 7, 8]
_state = {}


def state(test, i):
    """`(case, args, st)` of artifact `i`: the test's own tree and the unfiltered outline."""
    name, member = rs.OUTLINE_ARTIFACTS[i]
    case, args, data = rs.outline_artifact(test, name, member)
    if name not in _state:
        code, whole = rs.run_inproc(*args, "--limit", "1000")
        test.assertEqual(code, 0, (name, whole["message"]))
        root = ET.fromstring(data)
        elements = rs.elements_with_locators(root)
        cited = {rs.parent_prefix(loc) for _, loc, _ in rs.expected_pairs(case)}
        _state[name] = {"root": root, "data": data, "whole": whole["outline"],
                        "elements": elements, "by_locator": dict(elements), "runs": {},
                        "A": [loc for loc, _ in elements],
                        "R": ["/" + root.tag],
                        "C": [loc for loc, _ in elements if loc.count("/") == 2],
                        "P": [loc for loc, _ in elements if loc in cited]}
        test.assertEqual(len(_state[name]["P"]), len(cited), name)
    return case, args, _state[name]


def run_under(test, i, prefix):
    """The `--under PREFIX --limit 1000` result of artifact `i` (one run per prefix)."""
    _, args, st = state(test, i)
    if prefix not in st["runs"]:
        code, result = rs.run_inproc(*args, "--under", prefix, "--limit", "1000")
        test.assertEqual(code, 0, (NAMES[i], prefix, result["reason"], result["message"]))
        st["runs"][prefix] = result
    return st["runs"][prefix]


def expected_entries(st, prefix):
    """The unfiltered outline's entries inside the step boundary `prefix + "/"` (the spec)."""
    return [e for e in st["whole"]["entries"] if e["locator"].startswith(prefix + "/")]


def independent_count(element):
    """Attributes plus text that is not whitespace on an element with children, in the subtree."""
    count = 0
    for e in element.iter():
        count += len(e.attrib)
        if e.text is not None and not (len(e) and e.text.strip() == ""):
            count += 1
    return count


def subtree_counts(element):
    """`(long_values, whitespace_text, tail_text)` over the prefix element and its descendants."""
    long = whitespace = tail = 0
    for e in element.iter():
        long += sum(1 for v in e.attrib.values() if len(v) > 128)
        if e.text is not None:
            if len(e) and e.text.strip() == "":
                whitespace += 1
            elif len(e.text) > 128:
                long += 1
        tail += sum(1 for k in e if k.tail and k.tail.strip())
    return long, whitespace, tail


class UnderCases(rs.UnderNoNativeClaim, unittest.TestCase):
    def test_u1_subset_equality_on_r_c_p_and_a(self):
        sets = {"R": [], "C": [], "P": [], "A": []}
        entries = {"R": 0, "C": 0, "P": 0, "A": 0}
        agreeing = expected = lists_equal = 0
        for i, name in enumerate(NAMES):
            _, _, st = state(self, i)
            for key in sets:
                self.assertEqual(len(st[key]), {"R": R_COUNT, "C": C_COUNT, "P": P_COUNT,
                                                "A": A_COUNT}[key][i], (name, key))
                sets[key].append(len(st[key]))
            for prefix in st["A"]:
                result = run_under(self, i, prefix)
                self.assert_outline_no_native_claim(result, rs.OUTLINE_ARTIFACTS[i][1])
                outline, want = result["outline"], expected_entries(st, prefix)
                self.assertEqual(outline["under"], prefix)
                self.assertEqual(outline["total_entries"], len(want), (name, prefix))
                same = outline["entries"] == want
                lists_equal += same
                expected += len(want)
                agreeing += sum(1 for got, exp in zip(outline["entries"], want) if got == exp)
                self.assertTrue(same, (name, prefix))
                for key in sets:
                    if prefix in st[key]:
                        entries[key] += len(want)
        self.assertEqual([sum(sets[k]) for k in ("R", "C", "P", "A")], [10, 161, 369, 666])
        self.assertEqual(entries, {"R": 1919, "C": 1906, "P": 5377, "A": 6243})
        self.assertEqual((agreeing, expected), (6243, 6243))
        self.assertEqual(lists_equal, 666)

    def test_u2_every_filtered_entry_resolves_independently(self):
        agreed, per_artifact, counted = 0, [], 0
        for i, name in enumerate(NAMES):
            _, _, st = state(self, i)
            ok = 0
            for prefix in st["A"]:
                outline = run_under(self, i, prefix)["outline"]
                for entry in outline["entries"]:
                    want = rs.check_xml_keys.resolve(st["root"], entry["locator"])
                    if entry["value"] is not None:
                        ok += entry["value"] == want
                    else:
                        ok += (len(want) == entry["length"] and want[:40] == entry["preview"]
                               and hashlib.sha256(want.encode("utf-8")).hexdigest()
                               == entry["utf8_sha256"])
                counted += (outline["total_entries"]
                            == independent_count(st["by_locator"][prefix]))
            per_artifact.append(ok)
            agreed += ok
        self.assertEqual(per_artifact, A_ENTRIES)
        self.assertEqual(agreed, 6243)
        self.assertEqual(counted, 666)

    def test_u3_env_step_boundary_against_the_bare_string(self):
        ending, differing, added, per_artifact = 0, 0, 0, []
        for i, name in enumerate(NAMES):
            _, _, st = state(self, i)
            locators = [e["locator"] for e in st["whole"]["entries"]]
            count = 0
            for prefix in st["A"]:
                if not (prefix.endswith("[1]") and prefix.count("/") >= 2):
                    continue
                count += 1
                bare = sum(1 for loc in locators if loc.startswith(prefix[:-1]))
                boundary = sum(1 for loc in locators if loc.startswith(prefix + "/"))
                self.assertEqual(run_under(self, i, prefix)["outline"]["total_entries"],
                                 boundary, (name, prefix))
                differing += bare != boundary
                added += bare - boundary
            per_artifact.append(count)
            ending += count
        self.assertEqual(per_artifact, ENDING_1)
        self.assertEqual((ending, differing, added), (95, 8, 447))
        _, _, st = state(self, 7)
        bare = sum(1 for e in st["whole"]["entries"] if e["locator"].startswith("/LVClass/Item[1"))
        self.assertEqual((run_under(self, 7, "/LVClass/Item[1]")["outline"]["total_entries"],
                          bare), (14, 281))

    def test_u4_partition_and_subtree_counts(self):
        long_sum, whitespace_total = [], 0
        for i, name in enumerate(NAMES):
            _, _, st = state(self, i)
            whole = st["whole"]
            root_own = [e for e in whole["entries"] if e["locator"].count("/") == 2]
            children = [run_under(self, i, prefix)["outline"] for prefix in st["C"]]
            self.assertEqual(len(root_own), ROOT_OWN[i], name)
            self.assertEqual(sum(o["total_entries"] for o in children), CHILD_ENTRIES[i], name)
            self.assertEqual(len(root_own) + sum(o["total_entries"] for o in children),
                             whole["total_entries"], name)
            root = st["root"]
            own_whitespace = int(root.text is not None and len(root) > 0
                                 and root.text.strip() == "")
            self.assertEqual(own_whitespace + sum(o["omitted"]["whitespace_text"]
                                                  for o in children),
                             whole["omitted"]["whitespace_text"], name)
            whitespace_total += whole["omitted"]["whitespace_text"]
            long_sum.append(sum(o["long_values"] for o in children))
            for prefix in st["A"]:
                outline = run_under(self, i, prefix)["outline"]
                long, whitespace, tail = subtree_counts(st["by_locator"][prefix])
                self.assertEqual(outline["long_values"], long, (name, prefix))
                self.assertEqual(outline["omitted"], {
                    "whitespace_text": whitespace, "tail_text": 0,
                    "unaddressable_attribute": 0, "unaddressable_element": 0}, (name, prefix))
                self.assertEqual(tail, 0)
        self.assertEqual(long_sum, slice3.FINGERPRINTS)
        self.assertEqual(sum(long_sum), 53)
        self.assertEqual(whitespace_total, 74)

    def test_u5_slice_3_output_is_unchanged_without_the_option(self):
        sizes = []
        for i, name in enumerate(NAMES):
            _, args, st = state(self, i)
            code, plain = rs.run_inproc(*args, "--limit", "1000")
            self.assertEqual(code, 0)
            outline = plain["outline"]
            self.assertEqual(list(outline), rs.OUTLINE_KEYS)
            self.assertNotIn("under", outline)
            text = json.dumps(outline, indent=2)
            self.assertEqual(len(text), slice3.OUTLINE_BYTES[i], name)
            self.assertEqual(hashlib.sha256(text.encode("utf-8")).hexdigest(),
                             slice3.OUTLINE_SHA256[i], name)
            sizes.append(len(text))
            rooted = run_under(self, i, st["R"][0])["outline"]
            self.assertEqual(list(rooted), rs.UNDER_OUTLINE_KEYS)
            self.assertEqual(rooted["entries"], outline["entries"])
        self.assertEqual(sum(sizes), 210128)

    def test_u6_env_pages_of_the_filtered_set(self):
        for i, prefix, pages, nexts in (
                (7, "/LVClass", [200, 200, 200, 158], [200, 400, 600, None]),
                (7, "/LVClass/Item[3]", [30], [None]),
                (1, "/Project/Item[1]", [200, 2], [200, None])):
            _, args, st = state(self, i)
            got, got_nexts, joined, offset = [], [], [], 0
            while offset is not None:
                code, page = rs.run_inproc(*args, "--under", prefix, "--offset", str(offset))
                self.assertEqual(code, 0, page["message"])
                outline = page["outline"]
                self.assertEqual((outline["offset"], outline["limit"]), (offset, 200))
                got.append(outline["returned"])
                got_nexts.append(outline["next_offset"])
                joined += outline["entries"]
                offset = outline["next_offset"]
            self.assertEqual((got, got_nexts), (pages, nexts), prefix)
            self.assertEqual(joined, expected_entries(st, prefix))

    def test_u7_env_empty_elements_and_an_absent_prefix(self):
        empty = ((6, "/LVClass/Property[13]/String[1]/Name[1]"),
                 (7, "/LVClass/Property[16]/String[1]/Name[1]"),
                 (9, "/LVClass/Property[9]/String[1]/Name[1]"))
        for i, prefix in empty:
            _, _, st = state(self, i)
            element = st["by_locator"][prefix]
            self.assertEqual((len(element.attrib), element.text, len(element)), (0, None, 0))
            result = run_under(self, i, prefix)
            self.assertEqual((result["status"], result["outline"]["total_entries"],
                              result["outline"]["entries"], result["outline"]["next_offset"]),
                             ("read", 0, [], None))
        _, args, st = state(self, 0)
        code, result = rs.run_inproc(*args, "--under", "/Project/Item[999]")
        children = len([k for k in st["root"] if k.tag == "Item"])
        self.assertEqual((code, result["status"], result["reason"]), (2, "refused",
                                                                      "under-not-found"))
        self.assertIsNone(result["outline"])
        self.assertIn("Item[999]", result["message"])
        self.assertIn(f"({children} such children)", result["message"])

    def test_u10_env_member_outline_equals_the_file_outline_of_the_member_bytes(self):
        entries = []
        for i in (8, 9):
            case, args, st = state(self, i)
            link = case["artifact"]["archive_member_chain"][0]
            total = 0
            with tempfile.TemporaryDirectory(prefix="lvagent-u10-") as tmp:
                extracted = pathlib.Path(tmp) / pathlib.PurePosixPath(link["member_path"]).name
                extracted.write_bytes(st["data"])
                for prefix in st["C"]:
                    code, from_zip = rs.run_inproc(*args, "--under", prefix, "--limit", "1000")
                    self.assertEqual(code, 0, from_zip["message"])
                    self.assert_outline_no_native_claim(from_zip, True)
                    self.assertEqual(from_zip["member"]["sha256"], link["member_sha256"])
                    code, from_file = rs.run_inproc("read-xml-outline", str(extracted),
                                                    "--expect-sha256", link["member_sha256"],
                                                    "--under", prefix, "--limit", "1000")
                    self.assertEqual(code, 0, from_file["message"])
                    self.assertEqual(from_zip["outline"], from_file["outline"], prefix)
                    total += from_zip["outline"]["total_entries"]
            entries.append((len(st["C"]), total))
        self.assertEqual(entries, [(1, 202), (13, 65)])

    def test_u12_env_the_artifact_and_benchmark_do_not_change_and_no_temp_file(self):
        calls = [(7, "/LVClass/Item[3]"), (8, "/Project/Item[1]"), (9, "/LVClass/Property[1]")]
        with tempfile.TemporaryDirectory(prefix="lvagent-u12-") as scratch:
            for i, prefix in calls:
                _, args, st = state(self, i)
                target = pathlib.Path(args[1])
                before = (rs.sha256_file(target), rs.listing(rs.REPO / "benchmark"))
                code, result = rs.run_json(*args, "--under", prefix, "--limit", "1000",
                                           env_extra={"TMPDIR": scratch})
                self.assertEqual(code, 0, result["message"])
                self.assert_outline_no_native_claim(result, rs.OUTLINE_ARTIFACTS[i][1])
                self.assertEqual(os.listdir(scratch), [])
                self.assertEqual((rs.sha256_file(target), rs.listing(rs.REPO / "benchmark")),
                                 before)
                self.assertEqual(result["outline"]["entries"], expected_entries(st, prefix))


if __name__ == "__main__":
    unittest.main()
