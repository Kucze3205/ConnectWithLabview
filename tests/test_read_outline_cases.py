"""O1-O6, the [env] part of O8 and O4: the outline of the ten development artifacts (spec 0253).

Every test skips as a whole, with the reason, without `LABVIEW_ENVIRONMENT`; no subtest skips
and then asserts a total. Expected values come from `check_xml_keys.resolve`, the case files
and an independent `ET.iter()` count, never from `lvagent` output.
"""
import hashlib
import json
import pathlib
import tempfile
import unittest
import xml.etree.ElementTree as ET

import read_support as rs

NAMES = [name for name, _ in rs.OUTLINE_ARTIFACTS]
ENTRIES = [200, 212, 19, 22, 118, 162, 158, 758, 204, 66]
ATTRIBUTES = [149, 160, 15, 17, 90, 150, 113, 537, 151, 47]
TEXTS = [51, 52, 4, 5, 28, 12, 45, 221, 53, 19]
FINGERPRINTS = [0, 0, 1, 2, 2, 2, 9, 32, 0, 5]
WHITESPACE = [6, 7, 1, 1, 2, 9, 8, 29, 6, 5]
OUTLINE_BYTES = [22599, 23943, 2266, 2687, 11788, 17706, 17333, 80847, 23119, 7840]
OUTLINE_SHA256 = [
    "b5669dcea6d89d250002a8405a38063bea8d14d084ffb823a701088aa1df500b",
    "1daab217a3d5c3874158e26b15ee96475241526231555f23363f08cd7e6622ba",
    "9c5b33382eca7fe55af0e02f1b430e3c37815a9bc186eb1392a0113330d6d4ca",
    "00febc6a20544d3723df3c5d3244d9f756a62b0abcc77de32259ac822488631c",
    "96ea31eed7c209ccab42f78b67efa836ca8366659f297a15d271b5da02a5aa62",
    "d5df137ac96b8e5113d4c3185b6a6138da727dc131fec7d2664f97d46b9c838c",
    "06dfc8dc9129bc98269403826929f06392774c10eaa47626fde42c495805c4c1",
    "cbb5df2b19ce1224b856862df056b0b7572973e2315520a3ce24467713655dff",
    "4ce7ff7ee7f65d31f48abbd6445eca878abb341b76b1c8fa13d630fd8c87864f",
    "42b687d7e77ea17ea36a53a46c40f641ae62247823baec2db90bdeac76ae70ed"]
CITED = [170, 182, 10, 10, 27, 139, 48, 264, 176, 27]
FP_SUFFIX = "/utf8-sha256"
_cache = {}


def outline_of(test, index):
    """`(case, args, data, result)` of one artifact at `--limit 1000`; the command runs once."""
    name, member = rs.OUTLINE_ARTIFACTS[index]
    case, args, data = rs.outline_artifact(test, name, member)
    if name not in _cache:
        code, result = rs.run_json(*args, "--limit", "1000")
        test.assertEqual(code, 0, (name, result["reason"], result["message"]))
        _cache[name] = result
    return case, args, data, _cache[name]


class OutlineCases(rs.OutlineNoNativeClaim, unittest.TestCase):
    def test_o1_round_trip_against_the_independent_resolver(self):
        agreed, emitted, fingerprints = [], [], []
        for i in range(len(NAMES)):
            _, _, data, result = outline_of(self, i)
            self.assert_outline_no_native_claim(result, rs.OUTLINE_ARTIFACTS[i][1])
            root = ET.fromstring(data)
            ok = fp = 0
            for entry in result["outline"]["entries"]:
                want = rs.check_xml_keys.resolve(root, entry["locator"])
                if entry["value"] is not None:
                    ok += entry["value"] == want
                else:
                    ok += (len(want) == entry["length"] and want[:40] == entry["preview"]
                           and hashlib.sha256(want.encode("utf-8")).hexdigest()
                           == entry["utf8_sha256"])
                if entry.get("fingerprint_locator"):
                    text = rs.check_xml_keys.resolve(
                        root, entry["fingerprint_locator"][:-len(FP_SUFFIX)])
                    fp += hashlib.sha256(text.encode("utf-8")).hexdigest() == entry["utf8_sha256"]
            self.assertEqual(result["outline"]["total_entries"], len(result["outline"]["entries"]))
            agreed.append(ok)
            emitted.append(len(result["outline"]["entries"]))
            fingerprints.append(fp)
        self.assertEqual(agreed, ENTRIES)
        self.assertEqual(emitted, ENTRIES)
        self.assertEqual(sum(agreed), 1919)
        self.assertEqual(fingerprints, FINGERPRINTS)
        self.assertEqual(sum(fingerprints), 53)

    def test_o2_size_and_bytes(self):
        sizes = []
        for i, name in enumerate(NAMES):
            _, _, _, result = outline_of(self, i)
            outline = result["outline"]
            text = json.dumps(outline, indent=2)
            self.assertEqual(outline["total_entries"], ENTRIES[i], name)
            self.assertEqual(len(text), OUTLINE_BYTES[i], name)
            self.assertEqual(hashlib.sha256(text.encode("utf-8")).hexdigest(),
                             OUTLINE_SHA256[i], name)
            self.assertEqual((outline["value_limit"], outline["preview_length"]), (128, 40))
            self.assertEqual(outline["long_values"], FINGERPRINTS[i], name)
            self.assertEqual(outline["omitted"], {
                "whitespace_text": WHITESPACE[i], "tail_text": 0, "unaddressable_attribute": 0,
                "unaddressable_element": 0}, name)
            sizes.append(len(text))
        self.assertEqual(sum(sizes), 210128)
        self.assertEqual(sum(FINGERPRINTS), 53)
        self.assertEqual(sum(WHITESPACE), 74)

    def test_o3_every_cited_locator_is_listed(self):
        found, total_by_value, total_by_fp = [], 0, 0
        for i, name in enumerate(NAMES):
            case, _, _, result = outline_of(self, i)
            by_locator = {e["locator"]: e for e in result["outline"]["entries"]}
            by_fingerprint = {e["fingerprint_locator"]: e for e in result["outline"]["entries"]
                              if e.get("fingerprint_locator")}
            hits = 0
            for _, locator, fact in rs.expected_pairs(case):
                if locator.endswith("/text()" + FP_SUFFIX):
                    entry = by_fingerprint.get(locator)
                    ok = entry is not None and entry["utf8_sha256"] == fact
                    total_by_fp += ok
                else:
                    entry = by_locator.get(locator)
                    ok = entry is not None and entry["value"] == fact
                    total_by_value += ok
                hits += ok
            found.append(hits)
        self.assertEqual(found, CITED)
        self.assertEqual(sum(found), 1053)
        self.assertEqual((total_by_value, total_by_fp), (1049, 4))
        self.assertEqual(sum(found[:8]), 850)
        self.assertEqual(sum(found[8:]), 203)
        _, _, _, result = outline_of(self, 0)
        self.assertNotIn("/Library/Item[999999]/@Name",
                         {e["locator"] for e in result["outline"]["entries"]})

    def test_o4_independent_count(self):
        totals, attributes, texts = [], [], []
        for i in range(len(NAMES)):
            _, _, data, result = outline_of(self, i)
            root = ET.fromstring(data)
            attrs = sum(len(e.attrib) for e in root.iter())
            text = sum(1 for e in root.iter()
                       if e.text is not None and not (len(e) and e.text.strip() == ""))
            attributes.append(attrs)
            texts.append(text)
            totals.append(attrs + text)
            self.assertEqual(result["outline"]["total_entries"], attrs + text)
        self.assertEqual(totals, ENTRIES)
        self.assertEqual(attributes, ATTRIBUTES)
        self.assertEqual(texts, TEXTS)
        self.assertEqual((sum(attributes), sum(texts)), (1429, 490))

    def test_o5_every_locator_reads_back_through_slices_1_and_2(self):
        entries_read = long_equal = fingerprints_equal = 0
        for i in range(len(NAMES)):
            _, args, data, result = outline_of(self, i)
            entries = result["outline"]["entries"]
            locators = [e["locator"] for e in entries]
            fingerprint_locators = [e["fingerprint_locator"] for e in entries
                                    if e.get("fingerprint_locator")]
            code, read = rs.run_json(*rs.values_command(args, locators + fingerprint_locators))
            self.assertEqual(code, 0, read["message"])
            if rs.OUTLINE_ARTIFACTS[i][1]:
                self.assert_member_no_native_claim(read)
            else:
                self.assert_no_native_claim(read)
            values = read["values"]
            self.assertEqual(len(values), len(locators) + len(fingerprint_locators))
            for entry, got in zip(entries, values):
                self.assertTrue(got["found"], got)
                self.assertEqual(got["locator"], entry["locator"])
                if entry["value"] is not None:
                    entries_read += got["value"] == entry["value"]
                else:
                    long_equal += (len(got["value"]) == entry["length"] and hashlib.sha256(
                        got["value"].encode("utf-8")).hexdigest() == entry["utf8_sha256"])
                    entries_read += 1
            for entry, got in zip([e for e in entries if e.get("fingerprint_locator")],
                                  values[len(locators):]):
                self.assertEqual(got["locator"], entry["fingerprint_locator"])
                self.assertTrue(got["found"], got)
                fingerprints_equal += got["value"] == entry["utf8_sha256"]
        self.assertEqual(entries_read, 1919)
        self.assertEqual(long_equal, 53)
        self.assertEqual(fingerprints_equal, 53)

    def test_o6_member_outline_equals_the_file_outline_of_the_member_bytes(self):
        sizes = []
        for i in (8, 9):
            case, args, data, from_zip = outline_of(self, i)
            link = case["artifact"]["archive_member_chain"][0]
            with tempfile.TemporaryDirectory(prefix="lvagent-o6-") as tmp:
                extracted = pathlib.Path(tmp) / pathlib.PurePosixPath(link["member_path"]).name
                extracted.write_bytes(data)
                code, from_file = rs.run_json("read-xml-outline", str(extracted),
                                              "--expect-sha256", link["member_sha256"],
                                              "--limit", "1000")
            self.assertEqual(code, 0, from_file["message"])
            self.assert_outline_no_native_claim(from_file, False)
            self.assertEqual(from_zip["outline"], from_file["outline"])
            self.assertEqual(from_zip["member"]["sha256"], link["member_sha256"])
            sizes.append(from_zip["outline"]["total_entries"])
        self.assertEqual(sizes, [204, 66])

    def test_o8_env_class_actor_default_pages(self):
        case, args, data, whole = outline_of(self, 7)
        self.assertEqual(whole["outline"]["total_entries"], 758)
        pages, nexts, sizes, joined = [], [], [], []
        offset = 0
        while offset is not None:
            code, page = rs.run_json(*args, "--offset", str(offset))
            self.assertEqual(code, 0, page["message"])
            self.assert_outline_no_native_claim(page, False)
            outline = page["outline"]
            self.assertEqual((outline["offset"], outline["limit"]), (offset, 200))
            pages.append(outline["returned"])
            nexts.append(outline["next_offset"])
            sizes.append(len(json.dumps(page["outline"], indent=2)))
            joined += outline["entries"]
            offset = outline["next_offset"]
        self.assertEqual(pages, [200, 200, 200, 158])
        self.assertEqual(nexts, [200, 400, 600, None])
        self.assertEqual(joined, whole["outline"]["entries"])
        self.assertEqual(sizes, [22134, 21267, 21640, 16759])
        self.assertLessEqual(max(sizes), 22614)

    def test_o8_env_largest_default_page_of_any_artifact(self):
        largest = 0
        for i in range(len(NAMES)):
            _, args, _, _ = outline_of(self, i)
            code, page = rs.run_json(*args)
            self.assertEqual(code, 0, page["message"])
            self.assert_outline_no_native_claim(page, rs.OUTLINE_ARTIFACTS[i][1])
            largest = max(largest, len(json.dumps(page["outline"], indent=2)))
        self.assertEqual(largest, 22614)


if __name__ == "__main__":
    unittest.main()
