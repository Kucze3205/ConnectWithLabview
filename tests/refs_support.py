"""Support of the slice 8 tests (`find-declared-references`, spec 0266): synthetic files, manifests
and `run_index`, the in-process runner with the read-only guarantees.

Nothing here needs the prepared cache; the corpus helpers skip the whole test when it is absent.
"""
import json
import os
import pathlib
import shutil
import tempfile

import read_support as rs
import rsrc_support as su

REPO = rs.REPO
SPEC = REPO / "docs" / "research" / "0266-reading-slice8-spec.md"
SPEC_SHA256 = "10d775c049e211f9a3eb7b5233e5e14c28f46d0b5fb170221f75f416cb0ab00c"
COMMAND = "find-declared-references"
FIELDS = rs.FIELDS | {"references"}
RULES = ["name", "name-segment", "url-basename", "pascal-scan", "u32-text"]
REFERENCES_KEYS = ["name", "ignore_case", "rules", "manifest", "summary", "files", "hits", "note"]
MANIFEST_KEYS = ["path", "sha256", "size", "files"]
SUMMARY_KEYS = ["files", "bytes", "by_family", "files_with_hits", "hits", "xml_hits", "rsrc_hits"]
FAMILY_KEYS = ["lvproj", "lvlib", "lvclass", "rsrc-binary"]
HITS_KEYS = ["total_entries", "offset", "limit", "returned", "next_offset", "entries"]
FILE_KEYS = ["file_index", "path", "family", "size", "sha256", "hits"]
XML_ENTRY_KEYS = ["file_index", "path", "family", "kind", "locator", "rules", "item_type", "name",
                  "name_preview", "name_utf8_sha256", "url", "url_preview", "url_utf8_sha256"]
RSRC_ENTRY_KEYS = ["file_index", "path", "family", "kind", "block", "id", "offset", "length",
                   "rule", "text"]
NOTE = "declared strings, not resolved dependencies"
LIMIT_WORDS = ("No LabVIEW was run", "not resolved dependencies")
FORBIDDEN_KEYS = {"resolved", "callee", "correct", "verdict", "meaning"}
WRONG = su.WRONG
MIB16 = 16 * 1024 * 1024

# The exact bytes of the spec's `lib.lvlib` (634 bytes) and `f.vi` (468 bytes).
LIB = (b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>\n"
       b'<Library LVVersion="20008000">\n'
       b'\t<Property Name="NI.Lib.ContainingLib" Type="Str">Foo.lvclass</Property>\n'
       b'\t<Item Name="Foo.lvclass" Type="LVClass" URL="../Foo/Foo.lvclass"/>\n'
       b'\t<Item Name="Bar.lvlib:Foo.lvclass" Type="Parent" URL="x/Foo.lvclass.bak"/>\n'
       b'\t<Item Name="Other.vi" Type="VI" URL="..\\Win\\Foo.lvclass"/>\n'
       b'\t<Item Name="foo.lvclass" Type="LVClass" URL="foo.lvclass"/>\n'
       b'\t<Item Name="Folder" Type="Folder">\n'
       b'\t\t<Item Name="Inner" Type="VI" URL="../Foo.lvclass"/>\n'
       b'\t</Item>\n'
       b'\t<Item Name="Foo.lvclass.vi" Type="VI" URL="Foo.lvclass.vi"/>\n'
       b'\t<Item Name="NoUrl:Foo.lvclass:Zed.vi" Type="VI"/>\n'
       b'</Library>\n')
LIB_SHA256 = "e55579eb729bbf164fb68a0eb2ca7c4b018d51676350c52d51c8bd6f8eefd455"
VI_SHA256 = "f0bb250d8b744dc736c7b313e2d325dd7b257b7e6394e1dfddab9c4136e35697"


def pas(text):
    """A Pascal string: one length byte, then the ASCII text."""
    return bytes([len(text)]) + text.encode("ascii")


def strg(text):
    """A `STRG` payload: UInt32 length (bytes), then the UTF-8 text."""
    data = text.encode("utf-8")
    return len(data).to_bytes(4, "big") + data


VI = su.build([
    ("LIvi", 0, pas("Foo.lvclass") + b"\x00" + pas("Abstract Foo.lvclass") + pas("Bar.lvlib")
     + pas("Foo.lvclass")),
    ("LIBN", 0, pas("Foo.lvclass")),
    ("LIfp", 0, b"\x00Foo.lvclass"),                       # no length byte: not a pascal string
    ("TITL", 0, pas("Foo.lvclass")),
    ("STRG", 0, strg("Foo.lvclass")),
    ("VITS", 0, pas("Foo.lvclass")),                       # not a declared-string block
    ("LVSR", 0, bytes(8)),
])

# R1: the nine hits of NAME `Foo.lvclass` over `[lib.lvlib, f.vi]`
R1_XML = [("/Library/Item[1]", ["name", "url-basename"]), ("/Library/Item[2]", ["name-segment"]),
          ("/Library/Item[5]/Item[1]", ["url-basename"]), ("/Library/Item[7]", ["name-segment"])]
R1_RSRC = [("LIvi", 0, 37, 11, "pascal-scan"), ("LIvi", 0, 81, 11, "pascal-scan"),
           ("LIBN", 0, 97, 11, "pascal-scan"), ("TITL", 0, 129, 11, "pascal-scan"),
           ("STRG", 0, 148, 11, "u32-text")]


def sha256_bytes(data):
    return su.sha256_bytes(data)


def entry_of(path, sha=None):
    """A manifest entry; the hash defaults to the file's sha256 (`WRONG` when it is no file)."""
    path = pathlib.Path(path)
    if sha is None:
        sha = sha256_bytes(path.read_bytes()) if path.is_file() else WRONG
    return {"path": str(path), "sha256": sha}


def manifest_bytes(entries):
    return json.dumps({"files": list(entries)}).encode("utf-8")


def index_argv(name, manifest, *extra):
    return [COMMAND, name, "--manifest", str(manifest), *extra]


def row_of(entry):
    """`(block, id, offset, length, rule)` of an RSRC entry."""
    return (entry["block"], entry["id"], entry["offset"], entry["length"], entry["rule"])


class RefsNoNativeClaim:
    """Mixin: `assert_refs_no_native_claim(result)` for every result of the command."""

    def assert_refs_no_native_claim(self, result):
        self.assertEqual(set(result), FIELDS)
        self.assertEqual(len(result), 17)
        self.assertEqual(list(result)[-1], "references")
        self.assertEqual(result["command"], COMMAND)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        for words in LIMIT_WORDS:
            self.assertIn(words, result["limits"])
        if result["references"] is None:
            self.assertNotEqual(result["status"], "read")
        else:
            self.assertEqual(result["status"], "read")
            self.assertEqual(list(result["references"]), REFERENCES_KEYS)

        def walk(obj):
            if isinstance(obj, dict):
                self.assertTrue(FORBIDDEN_KEYS.isdisjoint(obj), sorted(obj))
                for v in obj.values():
                    yield from walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from walk(v)
            else:
                yield obj
        for s in walk(result):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)


class RefsWorkspace(RefsNoNativeClaim):
    """A temporary workspace and `run`/`write`/`manifest` helpers around `run_index`."""

    def setUpWorkspace(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-refs-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.lib = self.write("lib.lvlib", LIB)
        self.vi = self.write("f.vi", VI)

    def write(self, name, data):
        path = self.tmp / name
        path.write_bytes(data)
        return path

    def manifest(self, paths, name="manifest.json", hashes=None):
        """Write a manifest of `paths` (hash of each file unless `hashes[i]` is given)."""
        entries = [entry_of(p, (hashes or {}).get(i)) for i, p in enumerate(paths)]
        return self.write(name, manifest_bytes(entries))

    def index(self, name, paths, *extra, code=None, reason=None, status=None, hashes=None,
            watch=None):
        """`(exit code, result)` of the command on a manifest of `paths`."""
        manifest = self.manifest(paths, hashes=hashes)
        inputs = [p for p in paths if pathlib.Path(p).is_file()]
        return run_index(self, index_argv(name, manifest, *extra), inputs, watch, code, reason,
                         status)

    def hits(self, result):
        return result["references"]["hits"]["entries"]


def run_index(test, argv, inputs=(), watch=None, code=None, reason=None, status=None):
    """`(exit code, result)` of `cli.main(argv)` in this process, with the slice 8 guarantees.

    The guarantees of `rsrc_support.run_checked`: `TMPDIR` is a test-owned empty directory that
    must stay empty, the sha256 of every input and of the manifest is the same before and after,
    no file is opened for writing, and the listing of every directory in `watch` (default: the
    parents of `inputs` and of the manifest) is the same before and after. The result passes
    `assert_refs_no_native_claim`; the `OpenSpy` of the call is left in `test.spy`.
    """
    argv = list(argv)
    inputs = [pathlib.Path(p) for p in inputs]
    if "--manifest" in argv:
        manifest = pathlib.Path(argv[argv.index("--manifest") + 1])
        if manifest.is_file() and manifest not in inputs:
            inputs.append(manifest)
    if watch is None:
        watch = {p.parent for p in inputs}
    got, out, test.spy = su.run_checked(test, argv, inputs, watch)
    result = json.loads(out)
    test.assert_refs_no_native_claim(result)
    if code is not None:
        test.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                         result["message"])
    return got, result


def corpus_manifest(test):
    """`(manifest entries, bytes)` of every `.lvproj/.lvlib/.lvclass/.vi/.vim/.ctl` file of the
    Actor Framework checkout outside `.git`, in sorted `os.walk` order; skips when no cache."""
    rs.require_cache(test)
    root = rs.cache_root()
    exts = (".lvproj", ".lvlib", ".lvclass", ".vi", ".vim", ".ctl")
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for n in sorted(filenames):
            if n.lower().endswith(exts):
                p = pathlib.Path(dirpath) / n
                entries.append({"path": str(p), "sha256": sha256_bytes(p.read_bytes())})
    return entries
