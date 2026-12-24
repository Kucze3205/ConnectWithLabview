"""`find-typedef-users` on the corpus: the expected rows of contract C `## Test values` 1 to 4.

C: docs/research/0335-reading-slice35-measurements.md. The whole class skips without
`LABVIEW_ENVIRONMENT`. No LabVIEW was run.
"""
import collections
import hashlib
import json
import os
import pathlib
import unittest

import rsrc_support as rsrc
from test_find_typedef_users_cli import run_read_only

COMMAND = "find-typedef-users"
AF = "Actor Framework.lvlib:"
ENQUEUER = AF + "Message Enqueuer.lvclass:Message Priority.ctl"
CASES = [
    (ENQUEUER, 43, "f9a6b2e7c66b3face4d987c02d5c9b24c8372249eeb8f6885ec63b3a72479197",
     {"type-list": 29, "terminal": 24, "link": 18, "pane": 16, "member-pane": 14, "constant": 2,
      "class-data": 2, "member": 1},
     "Core/ActorFramework/Message Enqueuer/Message Priority.ctl",
     "dcde2cfe459fb476e51ed6b39b2bc1bfcdc4592596c70103e7a588a723d4886f"),
    (AF + "Registration Mode.ctl", 12,
     "e6b155ac4bbe66d366bcce5eab80c0885775eac80cf09dfe5e0c00a8a81e1ffc",
     {"type-list": 11, "terminal": 11, "link": 11, "constant": 10, "pane": 1, "member": 1},
     "Core/ActorFramework/tracing/Support/Registration Mode.ctl",
     "e2f35c5fdf8ae6349c935803a38b394931bf89a66257c9097cbf149ed2a73f4e"),
    (AF + "Message Priority Queue.lvclass:DVR Contents.ctl", 7,
     "1f73a0b3e9530645db5ac9e1fe7787cec57b255446e2056bf436d024dc324214",
     {"type-list": 6, "terminal": 6, "link": 2, "pane": 1, "constant": 1, "class-data": 1,
      "member-pane": 1, "member": 1},
     "Core/ActorFramework/Message Priority Queue/DVR Contents.ctl",
     "74d5cdf07b858646ac0c0de982eb9fc064862904d047b8190c2f6119298d6c6a"),
]
SAMPLE = ("Providers/MessageMakerProvider/_Message Maker/_templates/Message Template/"
          "Send Template.vi")
SAMPLE_SHA256 = "dd60457003195cbcc3acb353f5ef3336f4ebe60a5658c55f54840ce227bdb294"


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"
        cls.found = {}

    def run_json(self, argv, inputs=()):
        code, out, _ = rsrc.run_checked(self, argv, inputs=inputs)
        result = json.loads(out)
        self.assertEqual(code, 0, result["message"])
        return result

    def find(self, name):
        if name not in self.found:
            code, out = run_read_only(self, [COMMAND, str(self.root), "--typedef", name])
            self.assertEqual(code, 0, out[:400])
            self.found[name] = json.loads(out)["typedef_users"]
        return self.found[name]

    def test_the_three_typedefs(self):
        for name, files, paths_hash, by_kind, definition, sha in CASES:
            with self.subTest(name):
                found = self.find(name)
                self.assertEqual((found["total_files"], found["returned"], found["next_offset"]),
                                 (files, files, None))
                paths = sorted(row["path"] for row in found["rows"])
                self.assertEqual(hashlib.sha256("".join(p + "\n" for p in paths).encode())
                                 .hexdigest(), paths_hash)
                self.assertEqual(collections.Counter(
                    kind for row in found["rows"] for kind in {u["kind"] for u in row["uses"]}),
                    by_kind)
                self.assertEqual(found["undecided"]["total"], 0)
                self.assertEqual(found["definitions_total"], 1)
                self.assertEqual(found["definitions"],
                                 [{"path": definition, "sha256": sha, "names": [name]}])

    def test_one_row_and_its_locators(self):
        row, = [r for r in self.find(ENQUEUER)["rows"] if r["path"] == SAMPLE]
        self.assertEqual((row["sha256"], row["uses_total"]), (SAMPLE_SHA256, 5))
        uses = row["uses"]
        self.assertEqual(uses[0], {"kind": "type-list", "at": 7})
        self.assertEqual(uses[1], {"kind": "pane", "at": 2, "match": "is", "slot": 7})
        self.assertEqual((uses[2]["kind"], uses[2]["at"], uses[2]["name"]), ("link", 3, ENQUEUER))
        self.assertEqual(uses[2]["path"],
                         "<vilib>/ActorFramework/Message Enqueuer/Message Priority.ctl")
        self.assertEqual(uses[3:], [
            {"kind": "terminal", "at": 0, "match": "is", "uid": 144, "slot": 9},
            {"kind": "terminal", "at": 6, "match": "is", "uid": 157, "slot": None}])
        path = self.root / SAMPLE

        def read(command, at, *extra):
            return self.run_json([command, str(path), "--expect-sha256", SAMPLE_SHA256, "--offset",
                                  str(at), "--limit", "1", *extra], inputs=[path])

        descriptor, = read("read-type-list", 7)["type_list"]["descriptors"]["rows"]
        self.assertEqual(descriptor["typedef"]["name"][-1]["text"], "Message Priority.ctl")
        slot, = read("read-connector-pane", 2)["connector_pane"]["slots"]["rows"]
        self.assertEqual(slot["slot"], 7)
        node, = read("read-diagram-graph", 0, "--heap", "BDHb")["diagram_graph"]["nodes"]["nodes"]
        self.assertEqual(node["uid"], 144)
        entry, = read("read-link-entries", 3)["link_entries"]["entries"]["rows"]
        self.assertEqual(entry["paths"][0]["components"][-1], "Message Priority.ctl")

    def test_wrong_owner_has_no_user(self):
        found = self.find(AF + "Message Priority.ctl")
        self.assertEqual((found["total_files"], found["rows"], found["undecided"]["total"]),
                         (0, [], 0))
        self.assertEqual((found["definitions_total"], found["definitions"][0]["names"]),
                         (1, [ENQUEUER]))


if __name__ == "__main__":
    unittest.main()
