"""`find-needed-files` (reader slice 37) on the pinned corpus: the class skips as a whole without
`LABVIEW_ENVIRONMENT` (#1096).

Expected values are C `## Test values` 1 and 2 and the two other subjects
(docs/research/0337-reading-slice37-measurements.md). No LabVIEW was run.
"""
import collections
import hashlib
import json
import os
import pathlib
import unittest
import xml.etree.ElementTree as ET

from test_find_typedef_users_cli import run_read_only

STATES = ("missing", "undecided", "in tree", "LabVIEW")


def digest(lines):
    return hashlib.sha256("".join(line + "\n" for line in lines).encode()).hexdigest()


class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = os.environ.get("LABVIEW_ENVIRONMENT")
        if not root:
            raise unittest.SkipTest("LABVIEW_ENVIRONMENT is not set")
        cls.root = pathlib.Path(root) / "actor-framework"

    def run_all(self, subject, sha):
        """The first result with the rows of every page."""
        rows, offset, first = [], 0, None
        while offset is not None:
            code, out = run_read_only(self, ["find-needed-files", str(self.root), subject,
                                             "--offset", str(offset), "--limit", "200"])
            self.assertEqual(code, 0)
            needed = json.loads(out)["needed_files"]
            first = first or needed
            rows += needed["rows"]
            offset = needed["next_offset"]
        self.assertEqual(first["subject"], {"path": subject, "sha256": sha})
        self.assertEqual(len(rows), first["total_rows"])
        for row in rows:  # each hash is that of the bytes on disk
            if row["sha256"] is not None:
                data = (self.root / row["path"]).read_bytes()
                self.assertEqual(row["sha256"], hashlib.sha256(data).hexdigest(), row["path"])
        return first, rows

    def check(self, needed, rows, counts, direct=None):
        got = collections.Counter(row["state"] for row in rows)
        self.assertEqual([got[state] for state in STATES], counts)
        self.assertEqual([needed["counts"][state]["total"] for state in STATES], counts)
        if direct:
            self.assertEqual([needed["counts"][state]["direct"] for state in STATES], direct)

    def tree_hash(self, rows):
        return digest(sorted((r["path"] for r in rows if r["state"] == "in tree"),
                             key=os.fsencode))

    def all_hash(self, rows):
        return digest(f"{r['state']}\t{r['path']}" for r in
                      sorted(rows, key=lambda r: (r["state"], os.fsencode(r["path"]))))

    def take_the_tag_row(self, rows, holder, at):
        """The one row that M `## Coverage` adds here; the other rows stay as slice 37 pinned."""
        path = ("C/justACS/Actor Framework/Core/ActorFramework/tracing/AF Trace Format/"
                "Generate Trace.vi")
        new = next(r for r in rows if r["path"] == path)
        self.assertEqual(
            (new["state"], new["needed_by"]["path"], new["needed_by"]["tag"],
             new["needed_by"]["byte_offset"]),
            ("undecided", holder, "_OriginalInstancePath", at))
        return [r for r in rows if r is not new]

    def kinds(self, needed):
        return collections.Counter(k for row in needed["not_decoded"]["rows"] for k in row["kinds"])

    def test_the_project_of_the_trial(self):
        # M `## Test values` 3 (docs/research/0342-vits-hlpp-measurements.md)
        needed, rows = self.run_all(
            "Tooling/CI CD.lvproj",
            "8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a")
        self.check(needed, rows, [0, 0, 13, 56], [0, 0, 13, 0])
        self.assertEqual((needed["total_rows"], needed["files_read"], needed["complete"]),
                         (69, 14, True))
        self.assertEqual(needed["not_decoded"]["rows"], [])
        self.assertEqual(needed["not_followed"],
                         {"friends": 0, "build_specifications": 1, "links_without_path": 22})
        self.assertEqual(self.tree_hash(rows),
                         "bbaa00fb21f7952edb5e46ee49feb974dcf859ce4c93ce2caf22a141f9858f9f")
        self.assertEqual(self.all_hash(rows),
                         "a7c28d9b18e5869f10bcad3ec2059ff18a08fdd4792b5be077afa7efc2ee1b2b")
        help_row = next(r for r in rows if r["path"].endswith("From JSON Text_VIM.html"))
        need = help_row["needed_by"]
        self.assertEqual(
            (help_row["distance"], need["path"], need["block"], need["byte_offset"],
             need["embedded_vi"]["offset"]),
            (2, "Tooling/deployment/Modify_VIPB_Display_Information.vi", "HLPP", 1976, 300))

    def test_the_library_of_the_trial(self):
        needed, rows = self.run_all(
            "Core/AFDebug/AF Debug.lvlib",
            "012d7216facfa8f4a8f25644961c70e25c23fc608fb9a1015a26a8c4e4b6486f")
        self.check(needed, rows, [0, 5, 130, 8], [0, 0, 6, 0])
        self.assertEqual((needed["total_rows"], needed["files_read"]), (143, 131))
        rows = self.take_the_tag_row(rows, "Core/AFDebug/DETT Format/Generate Trace.vi", 5181)
        self.assertEqual(self.kinds(needed), {"private-data-paths": 11})
        # C says 6 friends: that is the number of `Friends List` containers. Its rule counts the
        # `Friended …` items, counted here by a separate parse.
        read = [needed["subject"]["path"]] + [r["path"] for r in rows if r["state"] == "in tree"]
        friends = sum(item.get("Type", "").startswith("Friended ")
                      for path in read if path.endswith((".lvlib", ".lvclass", ".lvproj"))
                      for item in ET.parse(self.root / path).getroot().iter("Item"))
        self.assertEqual(friends, 14)
        self.assertEqual(needed["not_followed"], {
            "friends": friends, "build_specifications": 0, "links_without_path": 14})
        self.assertEqual(self.tree_hash(rows),
                         "e7c9083f9498c10f059290e1cfe0002443ed2bee8c624aee5ed3428f9651e05b")
        self.assertEqual(self.all_hash(rows),
                         "ea32555d045c5edb21443e19e08e1d1dc1e5091ccf04e1197f2c14360db70aa7")

    def test_a_class(self):
        needed, rows = self.run_all(
            "Core/ActorFramework/Actor/Actor.lvclass",
            "65e9c455596c6d028bf0f9320fd2416b4e0fadad27af17f3520e584e4ab5ec0e")
        self.check(needed, rows, [0, 4, 113, 6])
        self.take_the_tag_row(
            rows, "Core/ActorFramework/Inspection API/AF Trace Format/Generate Trace.vi", 10194)
        self.assertEqual(needed["not_decoded"]["total"], 9)
        self.assertEqual(self.tree_hash(rows),
                         "c9a74399981ba455b76aa06db58046026204d2c40d1cab778e73e51d38091c2e")

    def test_a_vi(self):
        needed, rows = self.run_all(
            "Tooling/PrepareIESource.vi",
            "e920b0e23ded90d0e58c7c876232e7dd4f0b0ea0d7e439d7ff67255cca839e36")
        self.check(needed, rows, [0, 0, 0, 12])


if __name__ == "__main__":
    unittest.main()
