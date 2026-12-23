"""`read-connector-pane` on the `actor-framework/` files of the prepared cache (slice 25 [env]).

Spec: docs/research/0324-reading-slice25-spec.md `## Tests`. Expected values come from the spec,
from the measurements file (M `## Coverage`, `## Test values`, `## Slot rule`) and from the
test-side second method `heap_support.second_pane`, never from the output of the command under
test. Each class skips as a whole without `LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import collections
import unittest

import heap_support as hs
import read_support as rs
import rsrc_support as rsrc
from lvagent import heappane

SKIP = "LABVIEW_ENVIRONMENT is unset or has no actor-framework/"

AF = "Core/ActorFramework/"
WORKED = {  # name: (sha256, con_id, slot_count, rows)
    # rows of e3: (slot, label, type, direction, ddo_class, dco, obj_flags, flat_index)
    AF + "Message Priority Queue/Priority Dequeue.vi": (
        "b78e96ec61989e41bbfceb4e30e67c79b388fb86e6f5540bb719adc316a77173", 4815, 12, [
            (0, "error out", "Cluster", "indicator", "SL__stdClust", 1229, 66049, 3),
            (1, "timed out?", "Boolean", "indicator", "SL__stdBool", 1990, 66049, 4),
            (2, "element", "Refnum", "indicator", "SL__udClassDDO", 847, 66049, 5),
            (3, "Priority Queue out", "Refnum", "indicator", "SL__udClassDDO", 698, 66049, 6),
            (4, "priority", "NumInt32", "indicator", "SL__stdNum", 737, 66049, 7),
            (8, "error in (no error)", "Cluster", "control", "SL__stdClust", 1173, 66048, 9),
            (9, "timeout in ms (-1)", "NumInt32", "control", "SL__stdNum", 466, 66048, 10),
            (11, "Priority Queue in", "Refnum", "control", "SL__udClassDDO", 589, 65664, 11)]),
    # rows of e4, e5: (slot, label, type, direction)
    # e4: an empty caption comes before the name label
    "Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi": (
        "377610a77d0bcbd6ed09dd23651192cf0c2fcd13f9bdfe99ee1cb7f3dfd53180", 4815, 12, [
            (0, "Path out", "Path", "indicator"), (1, "Cancelled?", "Boolean", "indicator"),
            (2, "Name", "String", "indicator"),
            (3, "Use Reference Method out", "Boolean", "indicator"),
            (8, "Start Path", "Path", "control")]),
    # e5: another pattern, gaps in attribute -6
    AF + "Actor/Handle Last Ack Core.vi": (
        "76488862cf3f78d1f03dcccb5eecad7abfbf83e210470c4ac8260f0b29f332d2", 4812, 8, [
            (0, "error out", "Cluster", "indicator"), (3, "Actor out", "Refnum", "indicator"),
            (4, "error in (no error)", "Cluster", "control"),
            (6, "Last Ack", "Refnum", "control"), (7, "Actor in", "Refnum", "control")]),
    # e6: empty pane
    "Tooling/Run all tests.vi": (
        "2837e001b12bfdfb03a759ab54d8d5c94b36340cadcf83142145b48386e033a3", 4815, 12, []),
}
SHORT = ("slot", "label", "type", "direction")


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)
        cls.files = rsrc.cache_vi_files()["actor-framework"]
        cls.panes = []
        for path in cls.files:
            raw = path.read_bytes()
            cls.panes.append((path, raw, heappane.pane(raw, 0, 1000)))

    def test_e1_totals(self):
        self.assertEqual(len(self.files), 415)
        directions, con_ids, pairs = collections.Counter(), collections.Counter(), set()
        rows_total = slot_count_sum = with_row = equal_labels = 0
        for path, _raw, pane in self.panes:
            rows = pane["slots"]["rows"]
            self.assertIsNone(pane["slots"]["next_offset"], path.name)
            rows_total += len(rows)
            slot_count_sum += pane["slot_count"]
            con_ids[pane["con_id"]] += 1
            pairs.add((pane["con_id"], pane["slot_count"]))
            with_row += bool(rows)
            for row in rows:
                directions[row["direction"]] += 1
                for key in ("label", "type", "ddo_class"):
                    self.assertIsNotNone(row[key], (path.name, row["slot"], key))
            labels = collections.Counter(row["label"] for row in rows)
            equal_labels += any(count == 2 for count in labels.values())
        self.assertEqual((rows_total, dict(directions)),
                         (1564, {"indicator": 655, "control": 909}))
        self.assertEqual(slot_count_sum, 4962)
        self.assertEqual(dict(con_ids), {4815: 412, 4812: 2, 4801: 1})
        self.assertEqual(pairs, {(4815, 12), (4812, 8), (4801, 2)})
        self.assertEqual((with_row, equal_labels), (380, 7))

    def test_e2_second_method(self):
        for path, raw, pane in self.panes:
            second = hs.second_pane(hs.heap_of(raw, "FPHb"))
            self.assertEqual([(row["slot"], row["dco"]) for row in pane["slots"]["rows"]],
                             [(slot, dco) for slot, dco, _num in second], path.name)
            self.assertEqual([slot for slot, _dco, _num in second],
                             [num for _slot, _dco, num in second], path.name)


class WorkedVIs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if rs.cache_root() is None:
            raise unittest.SkipTest(SKIP)

    def check(self, name, keys):
        sha, con_id, slot_count, rows = WORKED[name]
        path = rs.cache_root() / name
        self.assertEqual(rsrc.sha256_bytes(path.read_bytes()), sha)
        code, result = hs.read_pane(path)
        self.assertEqual(code, 0, result["message"])
        pane = result["connector_pane"]
        self.assertEqual((pane["con_id"], pane["slot_count"]), (con_id, slot_count))
        self.assertEqual([tuple(row[k] for k in keys) for row in pane["slots"]["rows"]], rows)

    def test_e3_priority_dequeue(self):
        self.check(AF + "Message Priority Queue/Priority Dequeue.vi",
                   ("slot", "label", "type", "direction", "ddo_class", "dco", "obj_flags",
                    "flat_index"))

    def test_e4_empty_caption_before_name(self):
        self.check("Providers/ActorMessageMaker/Support/Abstract Message Name Dialog.vi", SHORT)

    def test_e5_other_pattern(self):
        self.check(AF + "Actor/Handle Last Ack Core.vi", SHORT)

    def test_e6_empty_pane(self):
        self.check("Tooling/Run all tests.vi", SHORT)


if __name__ == "__main__":
    unittest.main()
