"""R19-R21: `find-declared-references` over the 480-file Actor Framework checkout.

Spec: docs/research/0266-reading-slice8-spec.md (`## Tests`, `## Measurements`). Every test needs the
prepared cache (`LABVIEW_ENVIRONMENT`; R20 also pylavi) and skips **as a whole** with
`self.skipTest` when it is absent (#1096); nothing is asserted from the command's own output:
the counts are the spec's measured values and R20 compares each file with a test-side second
method (a regex over the raw XML text, pylavi payloads for the binary files).
"""
import collections
import html
import json
import pathlib
import re
import time
import unittest

import read_support as rs
import refs_support as rf
import rsrc_support as su

# NAME, xml hits, rsrc hits, files with hits, raw occurrences in the binary files (spec :143-152)
NAMES = [
    ("Actor.lvclass", 6, 265, 62, 296),
    ("Message.lvclass", 15, 167, 58, 198),
    ("Actor Framework.lvlib", 35, 368, 170, 594),
    ("Message Priority.ctl", 1, 48, 19, 55),
    ("Launch Nested Actor.vi", 1, 6, 3, 9),
    ("Actor Framework.lvlib:Actor.lvclass", 3, 0, 3, 20),
    ("Get LV Class Name.vi", 4, 26, 17, 26),
    ("Error Cluster From Error Code.vi", 4, 54, 29, 55),
    ("No Such Reference.vi", 0, 0, 0, 0),
    ("actor.lvclass", 0, 0, 0, 0),
]
PASCAL = ("LIvi", "LIbd", "LIfp", "LIBN", "TITL")
ITEM = re.compile(r'<Item((?:\s+[\w:.-]+\s*=\s*"[^"]*")*)\s*/?>')
ATTR = re.compile(r'([\w:.-]+)\s*=\s*"([^"]*)"')
_CACHE = {}


def corpus(test):
    """`(manifest entries, {path: bytes})` of the checkout; skips the whole test without a cache."""
    rs.require_cache(test)
    if "corpus" not in _CACHE:
        entries = rf.corpus_manifest(test)
        _CACHE["corpus"] = (entries, {e["path"]: pathlib.Path(e["path"]).read_bytes()
                                      for e in entries})
    return _CACHE["corpus"]


class Corpus(rf.RefsWorkspace, unittest.TestCase):
    def setUp(self):
        self.entries, self.data = corpus(self)
        self.setUpWorkspace()
        self.manifest_path = self.write("af.json", rf.manifest_bytes(self.entries))

    def query(self, name, *extra, **kw):
        argv = rf.index_argv(name, self.manifest_path, "--limit", "1000", *extra)
        return rf.run_index(self, argv, [], [self.tmp], **kw)[1]

    def test_r19_the_corpus_numbers_of_the_measurements(self):
        result = self.query("Actor.lvclass", code=0, reason=None, status="read")
        summary = result["references"]["summary"]
        self.assertEqual((summary["files"], summary["bytes"]), (480, 7873984))
        self.assertEqual(summary["by_family"],
                         {"lvproj": 5, "lvlib": 12, "lvclass": 48, "rsrc-binary": 415})
        for name, xml, rsrc, files, _ in NAMES:
            with self.subTest(name):
                got = self.query(name, code=0, reason=None, status="read")["references"]["summary"]
                self.assertEqual((got["xml_hits"], got["rsrc_hits"], got["files_with_hits"],
                                  got["hits"]), (xml, rsrc, files, xml + rsrc))

    def test_r19_ignore_case_finds_the_lowercase_spelling(self):
        got = self.query("actor.lvclass", "--ignore-case")["references"]
        self.assertEqual((got["summary"]["xml_hits"], got["summary"]["rsrc_hits"],
                          got["summary"]["files_with_hits"], got["ignore_case"]), (6, 265, 62, True))

    def test_r19_case_changes_the_hit_count_of_a_mixed_spelling_name(self):
        """D3: `Split Text Into Words.vi` / `Split Text into Words.vi`: 4 hits in 1 file, with
        `--ignore-case` 9 hits in 3 files."""
        plain = self.query("Split Text Into Words.vi")["references"]["summary"]
        folded = self.query("Split Text Into Words.vi", "--ignore-case")["references"]["summary"]
        self.assertEqual((plain["hits"], plain["files_with_hits"]), (4, 1))
        self.assertEqual((folded["hits"], folded["files_with_hits"]), (9, 3))

    def test_r19_the_seven_names_have_934_declared_of_1233_raw_occurrences(self):
        seven = [n for n in NAMES if n[0] in {
            "Actor.lvclass", "Message.lvclass", "Actor Framework.lvlib", "Message Priority.ctl",
            "Launch Nested Actor.vi", "Get LV Class Name.vi", "Error Cluster From Error Code.vi"}]
        self.assertEqual(len(seven), 7)
        self.assertEqual(sum(n[2] for n in seven), 934)
        self.assertEqual(sum(n[4] for n in seven), 1233)

    def test_r21_cost_of_the_480_file_run(self):
        started = time.perf_counter()
        proc = rs.run_cli("find-declared-references", "Actor.lvclass", "--manifest",
                          str(self.manifest_path))
        elapsed = time.perf_counter() - started
        self.assertEqual(proc.returncode, 0)
        self.assertLess(elapsed, 5, f"{elapsed:.2f} s")
        self.assertLess(len(proc.stdout), 400000, f"{len(proc.stdout)} bytes")
        result = json.loads(proc.stdout)
        self.assertEqual(result["references"]["hits"]["returned"], 200)
        self.assertEqual(result["references"]["hits"]["total_entries"], 271)
        self.assertEqual(len(result["references"]["files"]), 62)
        print(f"\n[R21] 480 files: {elapsed:.3f} s, {len(proc.stdout)} bytes of stdout",
              end=" ")


class SecondMethod(rf.RefsWorkspace, unittest.TestCase):
    """R20: per file, the command agrees with a test-side second method."""

    def setUp(self):
        self.entries, self.data = corpus(self)
        self.pf = su.pylavi_modules(self)[0]
        self.setUpWorkspace()
        self.manifest_path = self.write("af.json", rf.manifest_bytes(self.entries))
        if "payloads" not in _CACHE:
            payloads = {}
            for e in self.entries:
                if e["path"].lower().endswith((".vi", ".vim", ".ctl")):
                    res = self.pf.Resources.load(e["path"])
                    rows = []
                    for t in res.types():
                        tname = t if isinstance(t, str) else t.decode("latin-1")
                        rows += [(tname, payload) for _, _, payload in res.get_resources(t)]
                    payloads[e["path"]] = rows
            _CACHE["payloads"] = payloads
        self.payloads = _CACHE["payloads"]

    @staticmethod
    def fold(text, ignore_case):
        return text.translate({c: c + 32 for c in range(65, 91)}) if ignore_case else text

    def expected_items(self, raw, name, ignore_case):
        """Multiset of `(name, url, rules)` of the `<Item ...>` start tags of one XML file."""
        want = self.fold(name, ignore_case)
        out = collections.Counter()
        for m in ITEM.finditer(raw.decode("utf-8-sig")):
            attrs = {a.group(1): html.unescape(a.group(2)) for a in ATTR.finditer(m.group(1))}
            n, u = attrs.get("Name"), attrs.get("URL")
            rules = []
            if n is not None and self.fold(n, ignore_case) == want:
                rules.append("name")
            if n is not None and ":" in n and want in [self.fold(s, ignore_case)
                                                       for s in n.split(":")]:
                rules.append("name-segment")
            if u is not None and self.fold(u.split("/")[-1], ignore_case) == want:
                rules.append("url-basename")
            if rules:
                shown = [v if v is None or len(v) <= 128 else None for v in (n, u)]
                out[(shown[0], shown[1], tuple(rules))] += 1
        return out

    def expected_rsrc(self, path, name, ignore_case):
        """Count of NAME at a Pascal boundary in the five blocks plus whole-text `STRG`."""
        nb = name.encode("latin-1", "replace")
        low = (lambda b: b.lower()) if ignore_case else (lambda b: b)
        want, count = low(nb), 0
        for tname, payload in self.payloads[path]:
            key = low(payload)
            if tname in PASCAL:
                at = key.find(want)
                while at >= 0:
                    if at >= 1 and payload[at - 1] == len(nb) and len(nb) >= 4:
                        count += 1
                    at = key.find(want, at + 1)
            elif tname == "STRG":
                if (len(payload) >= 4 and int.from_bytes(payload[:4], "big") == len(nb)
                        and key[4:4 + len(nb)] == want):
                    count += 1
        return count

    def compare(self, name, ignore_case):
        extra = ["--ignore-case"] if ignore_case else []
        argv = rf.index_argv(name, self.manifest_path, "--limit", "1000", *extra)
        result = rf.run_index(self, argv, [], [self.tmp], code=0, reason=None, status="read")[1]
        hits = result["references"]["hits"]
        self.assertEqual(hits["returned"], hits["total_entries"], "one page holds every hit")
        by_file = collections.defaultdict(list)
        for e in hits["entries"]:
            by_file[e["file_index"]].append(e)
        agree = 0
        for i, entry in enumerate(self.entries):
            path, mine = entry["path"], by_file.get(i, [])
            if path in self.payloads:
                ok = len(mine) == self.expected_rsrc(path, name, ignore_case)
            else:
                got = collections.Counter((e["name"], e["url"], tuple(e["rules"])) for e in mine)
                ok = got == self.expected_items(self.data[path], name, ignore_case)
            agree += ok
            self.assertTrue(ok, f"{name!r} disagrees on {path}")
        return agree, result

    def test_r20_every_file_agrees_for_every_name(self):
        for name, xml, rsrc, files, raw_count in NAMES:
            with self.subTest(name):
                agree, _ = self.compare(name, False)
                self.assertEqual(agree, 480)
                raw = sum(self.data[p].count(name.encode("utf-8"))
                          for p in self.payloads)
                self.assertEqual(raw, raw_count, "raw occurrences in the binary files")

    def test_r20_every_file_agrees_with_ignore_case(self):
        for name in ("actor.lvclass", "Split Text Into Words.vi", "ACTOR FRAMEWORK.LVLIB"):
            with self.subTest(name):
                agree, _ = self.compare(name, True)
                self.assertEqual(agree, 480)


if __name__ == "__main__":
    unittest.main()
