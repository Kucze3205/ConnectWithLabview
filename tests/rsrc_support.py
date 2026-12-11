"""Shared helpers of tests/test_read_rsrc_*.py (reader slice 5, spec 0259).

Expected values come from the spec's `## Measurements`, from `pins.json` and from the test-side
parser and builder below (written from the spec's table of the container, not from
`lvagent.rsrcread`). pylavi is imported only from the prepared cache, only inside tests.
"""
import hashlib
import json
import os
import pathlib
import shutil
import struct
import sys
import tempfile

import read_support as rs

REPO = rs.REPO
SPEC = REPO / "docs" / "research" / "0259-reading-slice5-spec.md"
SPEC_SHA256 = "bce6e9a4eadf5c8876a32b32878af4622a18e4d486611f17394ce895838e79f3"
FIXTURES = REPO / "docs" / "research" / "poc" / "pair" / "fixtures"
CORE_CASE = rs.CASES / "vi-actor-core-native-gap.json"
COMMAND = "read-rsrc-inventory"

RSRC_FIELDS = rs.FIELDS | {"rsrc"}
RSRC_KEYS = ["container", "save_versions", "blocks", "strings"]
CONTAINER_KEYS = ["file_type", "creator", "format_version", "data_offset", "data_size",
                  "metadata_offset", "metadata_size", "trailing_bytes", "type_count",
                  "block_count"]
STRINGS_KEYS = ["total_entries", "offset", "limit", "returned", "next_offset", "value_limit",
                "preview_length", "long_values", "omitted", "entries"]

# The eight owner VIs: name -> (size, blocks, types, block digest), from spec `## Measurements`.
OWNER = {
    "add-normal.vi": (6334, 42, 38,
                      "2c027a229430e77f2684da69637a0fb3b8ca10d2997cf0ae6cfcf33cd8a82346"),
    "add-separate.vi": (4128, 24, 24,
                        "1f5c9c6d1bc684a02e6b724c36980b9ce0d6c29d5ee8caf006f57e459162a71b"),
    "constant-1-normal.vi": (5937, 43, 39,
                             "bd44aa2bbb050e0e63ac59596a93aa82cc08c337c1922f326fc05b13639e5c77"),
    "constant-1-separate.vi": (3919, 24, 24,
                               "92924b8a73fa2f81750847ad6d09549cf4f6d710de0717dd14427cf49d560772"),
    "constant-2-normal.vi": (5941, 43, 39,
                             "9ab45a45cab50b59db6488fe6d8cbb4df52af89eef21c34b9170df6f12456edf"),
    "constant-2-separate.vi": (3923, 24, 24,
                               "c8b999f782e2e6296e646bf9db9e2400e9c309510cbd095c854f4b0001cfda5a"),
    "subtract-normal.vi": (6335, 42, 38,
                           "89b22bf5c455d031cc46e085a585085e72c28f80127f764658934020f508bf3a"),
    "subtract-separate.vi": (4129, 24, 24,
                             "d9628a6ef5ee3929f8fbf3eab860f8a58dd14e41d1c728f3c153dab0239993f1"),
}
CONTROL = "constant-1-separate-control.vi"


def pins():
    return json.loads((FIXTURES / "pins.json").read_text(encoding="utf-8"))["files"]


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def blocks_digest(blocks):
    """sha256 of the lines `type id offset length sha256\\n` of a block list (spec V1)."""
    text = "".join(f"{b['type']} {b['id']} {b['offset']} {b['length']} {b['sha256']}\n"
                   for b in blocks)
    return sha256_bytes(text.encode("ascii"))


# ---- test-side parser: struct unpacking written here, for well-formed files only ----

def parse_blocks(raw):
    """`(container fields, [(type, id, offset, length)])` in table order, no validation."""
    ver, = struct.unpack(">H", raw[6:8])
    ftype, creator = raw[8:12].decode("latin-1"), raw[12:16].decode("latin-1")
    meta_off, meta_size, data_off, data_size = struct.unpack(">4I", raw[16:32])
    base = meta_off + 52
    type_count = struct.unpack(">I", raw[base:base + 4])[0] + 1
    blocks = []
    for i in range(type_count):
        t = raw[base + 4 + 12 * i: base + 8 + 12 * i].decode("latin-1")
        n, rel = struct.unpack(">II", raw[base + 8 + 12 * i: base + 16 + 12 * i])
        for e in range(n + 1):
            pos = base + rel + 20 * e
            rid, _, _, drel, _ = struct.unpack(">5I", raw[pos:pos + 20])
            at = data_off + drel
            length, = struct.unpack(">I", raw[at:at + 4])
            blocks.append((t, rid, at + 4, length))
    fields = {"file_type": ftype, "creator": creator, "format_version": ver,
              "data_offset": data_off, "data_size": data_size, "metadata_offset": meta_off,
              "metadata_size": meta_size, "trailing_bytes": len(raw) - meta_off - meta_size,
              "type_count": type_count, "block_count": len(blocks)}
    return fields, blocks


def expected_blocks(raw):
    """The `blocks` list the command must give for `raw`, built by the test-side parser."""
    _, blocks = parse_blocks(raw)
    return [{"type": t, "id": rid, "offset": off, "length": ln,
             "sha256": sha256_bytes(raw[off:off + ln])} for t, rid, off, ln in blocks]


# ---- synthetic builder (spec appendix `build`, re-derived from the table of `## Refusals`) ----

class Layout:
    """Positions of a built file, for the mutations of V7."""

    def __init__(self, meta_off, base, types, tables):
        self.meta_off, self.base, self.types, self.tables = meta_off, base, types, tables

    def type_entry(self, i):
        return self.base + 4 + 12 * i


def build(blocks, file_type=b"LVIN", creator=b"LBVW", data_pad=0, with_layout=False):
    """A valid RSRC file from `[(type, id, payload)]`, blocks of one type adjacent.

    Data section: per block a UInt32 length and the payload padded to 4 bytes (`data_pad`
    extra zero bytes after the data section, a multiple-of-4 violation when not 0 mod 4).
    Metadata: the 32-byte header copy, the five UInt32 `0, 0, 32, 52, names_off`, the type
    count minus one, one `(type, count - 1, list_offset)` per type and one 20-byte
    `(id, 0xFFFFFFFF, 0, rel, 0)` entry per block.
    """
    order = []
    for t, rid, payload in blocks:
        if t not in order:
            order.append(t)
    data = bytearray()
    rels = {}
    for t in order:
        for tt, rid, payload in blocks:
            if tt == t:
                rels[(tt, rid)] = len(data)
                data += struct.pack(">I", len(payload)) + payload + b"\0" * (-len(payload) % 4)
    data_size = len(data)
    data += b"\0" * data_pad
    meta_off = 32 + len(data)
    count = {t: sum(1 for b in blocks if b[0] == t) for t in order}
    meta_size = 56 + 12 * len(order) + 20 * len(blocks)
    header = struct.pack(">4s2sH4s4sIIII", b"RSRC", b"\r\n", 3, file_type, creator, meta_off,
                         meta_size, 32, data_size + data_pad)
    meta = bytearray(header)
    meta += struct.pack(">5I", 0, 0, 32, 52, meta_size)
    meta += struct.pack(">I", len(order) - 1)
    offset = 4 + 12 * len(order)
    tables = {}
    for t in order:
        meta += struct.pack(">4sII", t.encode("latin-1"), count[t] - 1, offset)
        tables[t] = 52 + offset
        offset += 20 * count[t]
    for t in order:
        for tt, rid, payload in blocks:
            if tt == t:
                meta += struct.pack(">5I", rid, 0xFFFFFFFF, 0, rels[(tt, rid)], 0)
    raw = header + bytes(data) + bytes(meta)
    assert len(meta) == meta_size, (len(meta), meta_size)
    if with_layout:
        return raw, Layout(meta_off, meta_off + 52, order, tables)
    return raw


def grouped(blocks):
    """The `(type, id, payload)` list in the table order `build` gives it (types by first use)."""
    order = []
    for b in blocks:
        if b[0] not in order:
            order.append(b[0])
    return [b for t in order for b in blocks if b[0] == t]


def pstr(text):
    """A length-prefixed ASCII string as the `pascal-scan` rule reads it."""
    data = text.encode("ascii")
    assert 4 <= len(data) <= 255
    return bytes([len(data)]) + data


def version_payload(value, extra=b"\0" * 8):
    return struct.pack(">I", value) + extra


CONTROL_BLOCKS = [("LVSR", 0, version_payload(0x20008000)),
                  ("vers", 4, version_payload(0x20018007, b"\0\0\x03abc")),
                  ("TITL", 0, pstr("Hello.vi"))]


# ---- the workspace mixin and the no-native-claim assertion ----

LIMIT_WORDS = ("byte scan", "not a resolved dependency", "may differ")


class NoNativeClaim:
    """Mixin: `assert_rsrc_no_native_claim(result)` (V9) for every result of the command."""

    def assert_rsrc_no_native_claim(self, result):
        self.assertEqual(set(result), RSRC_FIELDS)
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["case"])
        self.assertIsNone(result["root"])
        self.assertEqual(result["version_declaration"],
                         {"attribute": None, "value": None, "authority": "declaration-only"})
        for name in rs.NATIVE_FIELDS:
            self.assertEqual(result["native"][name], "unexecuted")
        self.assertEqual(result["native"]["save_version"], "unverified")
        self.assertEqual(result["overall_reading"], "unverified")
        self.assertIn("No LabVIEW was run", result["limits"])
        for words in LIMIT_WORDS:
            self.assertIn(words, result["limits"])
        if result["rsrc"] is not None:
            self.assertEqual(list(result["rsrc"]), RSRC_KEYS)
            self.assertEqual(set(result["rsrc"]["save_versions"]),
                             {"declarations", "distinct_raw_hex", "note"})
            self.assertTrue(
                {"save_version", "selected"}.isdisjoint(result["rsrc"]),
                "no key of rsrc names one save version")

        def scalars(obj):
            if isinstance(obj, dict):
                for v in obj.values():
                    yield from scalars(v)
            elif isinstance(obj, list):
                for v in obj:
                    yield from scalars(v)
            else:
                yield obj
        for s in scalars(result):
            self.assertNotIn(s, ("correct", "MET"))
            self.assertNotIsInstance(s, float)


class RsrcWorkspace(NoNativeClaim):
    """A temporary workspace and `run_rsrc`: the CLI as a subprocess with an empty `TMPDIR`."""

    def setUpWorkspace(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="lvagent-rsrc-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.work = self.tmp / "work"
        self.scratch = self.tmp / "scratch"
        self.work.mkdir()
        self.scratch.mkdir()
        self.sentinel = self.write("sentinel.txt", b"sentinel")

    def write(self, name, data):
        path = self.work / name
        path.write_bytes(data)
        return path

    def run_rsrc(self, path, sha=None, *extra, code=None, reason=None, status=None):
        """Run the command on `path` (hash defaults to the file's) and check the invariants."""
        path = pathlib.Path(path)
        if sha is None:
            sha = sha256_bytes(path.read_bytes())
        args = [COMMAND, str(path), "--expect-sha256", sha, *extra]
        before_work = rs.listing(self.work)
        before_hash = {p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()}
        got, result = rs.run_json(*args, env_extra={"TMPDIR": str(self.scratch)})
        self.assertEqual(os.listdir(self.scratch), [], "the command created a temporary file")
        self.assertEqual(rs.listing(self.work), before_work)
        self.assertEqual({p: rs.sha256_file(p) for p in self.work.iterdir() if p.is_file()},
                         before_hash)
        self.assert_rsrc_no_native_claim(result)
        if code is not None:
            self.assertEqual((got, result["reason"], result["status"]), (code, reason, status),
                             result["message"])
        return result


def read_inventory(path, sha=None, *extra):
    """`(exit code, result)` through `cli.main` in this process (no subprocess)."""
    import contextlib
    import io
    from lvagent import cli
    path = pathlib.Path(path)
    if sha is None:
        sha = sha256_bytes(path.read_bytes())
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cli.main([COMMAND, str(path), "--expect-sha256", sha, *extra])
    return code, json.loads(out.getvalue())


def pylavi_modules(test):
    """Import pylavi from the prepared cache or skip the whole test (#1096)."""
    rs.require_cache(test)
    root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"]) / "pylavi"
    if not (root / "pylavi" / "file.py").is_file():
        test.skipTest("pylavi is not in the prepared cache")
    sys.path.insert(0, str(root))
    try:
        import pylavi.file
        import pylavi.resource_types
        import pylavi.validate
    except Exception as exc:  # any import failure of the cache copy skips the whole test
        test.skipTest(f"pylavi cannot be imported from the cache: {type(exc).__name__}")
    finally:
        sys.path.remove(str(root))
    return pylavi.file, pylavi.resource_types, pylavi.validate


def cache_vi_files():
    """Sorted `.vi/.ctl/.vim` files under `actor-framework/` and `pylavi/` of the cache."""
    root = pathlib.Path(os.environ["LABVIEW_ENVIRONMENT"])
    found = {}
    for repo in ("actor-framework", "pylavi"):
        files = []
        for dirpath, dirnames, filenames in os.walk(root / repo):
            dirnames[:] = sorted(d for d in dirnames if d != ".git")
            files += [pathlib.Path(dirpath) / n for n in sorted(filenames)
                      if n.lower().endswith((".vi", ".ctl", ".vim"))]
        found[repo] = files
    return found
