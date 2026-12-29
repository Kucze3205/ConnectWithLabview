#!/usr/bin/env python3
"""Offline checks of the draft VI-edit tasks WM5-WM8 (vi-edit-package-draft-0343.md). Accepts nothing.

usage: vi_edit_package_check.py TASK ORIGINAL OUTPUT
       vi_edit_package_check.py --controls

Prints `pass-offline` or `fail <first failed check>: <detail>`. Standard library and key only,
no code of src/. No result says anything about LabVIEW behaviour.
"""
import hashlib
import json
import struct
import sys
import tempfile
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEY_PATH = HERE / "vi-edit-package-key-0343.json"
LIMIT = 16 * 1024 * 1024


class Fail(Exception):
    def __init__(self, check, detail):
        super().__init__("%s: %s" % (check, detail))
        self.check = check


def need(ok, check, detail):
    if not ok:
        raise Fail(check, detail)


def aligned(n):
    return (n + 3) // 4 * 4


def read(path, check):
    need(Path(path).is_file() and not Path(path).is_symlink(), check, "not a regular file")
    with open(path, "rb") as f:
        raw = f.read(LIMIT + 1)
    need(len(raw) <= LIMIT, check, "file exceeds %d bytes" % LIMIT)
    return raw


class Rsrc:
    """The RSRC container, accepted only when its blocks cover the data section without gaps."""

    def __init__(self, raw):
        need(raw[:8] == b"RSRC\r\n\x00\x03", "container", "not an RSRC version 3 file")
        meta, msize, start, size = struct.unpack_from(">4I", raw, 16)
        need(start == 32 and start + size == meta and meta + msize == len(raw) and msize >= 68,
             "container", "header offsets or sizes are wrong")
        need(raw[meta:meta + 32] == raw[:32], "container", "the two headers differ")
        base = meta + 52
        self.raw, self.meta, self.data_size = raw, meta, size
        self.blocks, self.fields, spans = {}, [], []
        for i in range(struct.unpack_from(">I", raw, base)[0] + 1):
            kind, last, table = struct.unpack_from(">4sII", raw, base + 4 + i * 12)
            for e in range(last + 1):
                at = base + table + e * 20
                need(at + 20 <= len(raw) and len(spans) < 1024, "container", "bad resource table")
                rid = struct.unpack_from(">I", raw, at)[0]
                loc = start + struct.unpack_from(">I", raw, at + 12)[0]
                need(loc + 4 <= meta, "container", "block offset outside the data section")
                length = struct.unpack_from(">I", raw, loc)[0]
                need(loc + 4 + length <= meta, "container", "block ends after the data section")
                key = (kind.decode("latin-1"), rid)
                need(key not in self.blocks, "container", "duplicate block")
                self.blocks[key] = (loc, length)
                self.fields.append((at + 12, loc))
                spans.append((loc, loc + 4 + length))
        end = start
        for loc, stop in sorted(spans) + [(meta, None)]:
            need(loc == aligned(end) and not any(raw[end:loc]), "container",
                 "gap, overlap or non-zero padding before offset %d" % loc)
            end = stop

    def payload(self, key):
        loc, length = self.blocks[key]
        return self.raw[loc + 4:loc + 4 + length]

    def one(self, kind):
        found = [k for k in self.blocks if k[0] == kind]
        need(len(found) == 1, "container", "%d %s blocks" % (len(found), kind))
        return found[0]

    def order(self):
        return sorted(self.blocks, key=lambda k: self.blocks[k][0])

    def metadata(self):
        """Header and metadata section with every field a moved block may change blanked."""
        out = bytearray(self.raw[self.meta:])
        for at, _ in self.fields:
            out[at - self.meta:at - self.meta + 4] = bytes(4)
        out[16:20] = out[28:32] = bytes(4)
        return self.raw[:16] + bytes(out)


def parse(raw):
    try:
        return Rsrc(raw)
    except (struct.error, IndexError, ValueError) as exc:
        raise Fail("container", str(exc))


def inflate(payload):
    need(len(payload) > 4, "bdhb-stream", "no compressed stream")
    size = struct.unpack_from(">I", payload)[0]
    need(size <= LIMIT, "bdhb-stream", "declared size too large")
    d = zlib.decompressobj()
    try:
        heap = d.decompress(payload[4:], LIMIT + 1)
    except zlib.error as exc:
        raise Fail("bdhb-stream", str(exc))
    need(d.eof and not d.unused_data, "bdhb-stream", "stream is cut or has trailing bytes")
    need(len(heap) == size and size >= 4, "bdhb-stream", "declared size differs from the stream")
    return heap


def apply(heap, changes):
    """`(expected heap, [(change, offset in the expected heap)])` for the non-length changes."""
    out, places, at = bytearray(heap[:4]), [], 4
    for c in changes:
        if c["what"] == "heap-length":
            continue
        old = bytes.fromhex(c["old"])
        need(heap[c["offset"]:c["offset"] + len(old)] == old, "key-inconsistent", "old bytes")
        out += heap[at:c["offset"]]
        places.append((c, len(out)))
        out += bytes.fromhex(c["new"])
        at = c["offset"] + len(old)
    out += heap[at:]
    out[:4] = struct.pack(">I", len(out) - 4)
    return bytes(out), places


def md5(data):
    return hashlib.md5(data).digest()


def digest(data):
    return {"size": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def expected(task, old):
    heap = inflate(old.payload(old.one("BDHb")))
    need(digest(heap) == task["heap_original"], "key-inconsistent", "original heap")
    new, places = apply(heap, task["changes"])
    need(digest(new) == task["heap_expected"], "key-inconsistent", "expected heap")
    stored = old.payload(old.one("BDPW"))
    need(stored.hex() == task["bdpw_original"] and task["bdpw_expected"] ==
         (stored[:32] + md5(stored[16:32] + md5(new[4:]))).hex(), "key-inconsistent", "BDPW")
    return new, places


def check(task, original, output):
    """Raises `Fail` at the first failed check."""
    raw = read(original, "original-identity")
    want = task["original"]
    need(len(raw) == want["size"] and hashlib.sha256(raw).hexdigest() == want["sha256"],
         "original-identity", "size or sha256 differs from the key")
    old = parse(raw)
    exp, places = expected(task, old)

    need(Path(output).name == Path(want["upstream_path"]).name, "output-name",
         "file name differs from the original")
    new = parse(read(output, "output-name"))
    need(new.metadata() == old.metadata(), "metadata", "header, names or block table changed")
    need(new.order() == old.order(), "metadata", "block order changed")
    for key in old.blocks:
        if key[0] in ("LVSR", "vers"):
            need(new.payload(key) == old.payload(key), "save-version", "%s %d changed" % key)
    for key in old.blocks:
        if key[0] not in ("BDHb", "BDPW"):
            need(new.payload(key) == old.payload(key), "other-blocks", "%s %d changed" % key)

    heap = inflate(new.payload(new.one("BDHb")))
    need(struct.unpack_from(">I", heap)[0] == len(heap) - 4, "heap-length",
         "length word is not heap bytes - 4")
    for c, at in places:
        want_new = bytes.fromhex(c["new"])
        need(heap[at:at + len(want_new)] == want_new, "target-entry",
             "expected %s at offset %d" % (c["new"], at))
    need(heap == exp, "heap-other-bytes", "a byte outside the listed entries differs")
    need(digest(heap) == task["heap_expected"], "heap-digest", "size or sha256")

    stored, before = new.payload(new.one("BDPW")), old.payload(old.one("BDPW"))
    need(len(stored) == 48 and stored[:16] == before[:16], "password-hash", "length or bytes 0..15")
    need(stored[16:32] == before[16:32], "hash_1", "bytes 16..31 are not kept")
    need(stored.hex() == task["bdpw_expected"], "hash_2", "bytes 32..47 do not match the heap")


def verdict(task, original, output):
    try:
        check(task, original, output)
    except Fail as exc:
        return exc.check, "fail %s" % exc
    except Exception as exc:  # any other damage is a failed check, never a traceback
        return "error", "fail error: %s: %s" % (type(exc).__name__, str(exc)[:160])
    return "pass-offline", "pass-offline"


# Controls: they build outputs from the original and the key. They show that the checker tells
# right from wrong outputs, not that the key is right.

def build(old, heap, level=6, move_offsets=True):
    loc, length = old.blocks[old.one("BDHb")]
    end = aligned(loc + 4 + length)
    payload = struct.pack(">I", len(heap)) + zlib.compress(heap, level)
    block = struct.pack(">I", len(payload)) + payload
    block += bytes(aligned(len(block)) - len(block))
    delta = len(block) - (end - loc)
    out = bytearray(old.raw[:loc] + block + old.raw[end:])
    if move_offsets:
        for header in (0, old.meta + delta):
            struct.pack_into(">I", out, header + 16, old.meta + delta)
            struct.pack_into(">I", out, header + 28, old.data_size + delta)
        for at, block_loc in old.fields:
            if block_loc > loc:
                struct.pack_into(">I", out, at + delta, block_loc + delta - 32)
    return out, delta


def patch(out, kind, offset, data):
    """Overwrite bytes of the payload of the one block of `kind` in a finished output."""
    new = Rsrc(bytes(out))
    loc, _ = new.blocks[new.one(kind)]
    out[loc + 4 + offset:loc + 4 + offset + len(data)] = data
    return out


def flip(data, at):
    out = bytearray(data)
    out[at] ^= 1
    return bytes(out)


def shifted(changes, offset):
    """Position in the expected heap of an unchanged byte at `offset` of the original heap."""
    return offset + sum((len(c["new"]) - len(c["old"])) // 2 for c in changes
                        if c["what"] != "heap-length" and c["offset"] <= offset)


def controls(task, old):
    """`[(name, expected check, output bytes)]`."""
    heap, places = expected(task, old)
    original_heap = inflate(old.payload(old.one("BDHb")))
    stored = old.payload(old.one("BDPW"))

    def signed(h, first=stored[:32]):
        return first + md5(first[16:32] + md5(h[4:]))

    def output(h, level=6, bdpw=None):
        out, _ = build(old, h, level)
        return patch(out, "BDPW", 0, signed(h) if bdpw is None else bdpw)

    good = output(heap)
    out = [("right-level%d" % n, "pass-offline", output(heap, n)) for n in (6, 9, 0)]
    out.append(("no-change", "target-entry", old.raw))
    info = task["controls"]
    other = shifted(task["changes"], info["other_offset"])
    out.append(("another-value-changed", "heap-other-bytes", output(flip(heap, other))))
    bounds = shifted(task["changes"], info["bounds_offset"])
    out.append(("bounds-changed", "heap-other-bytes", output(flip(heap, bounds))))
    # The main target is the entry that holds the value or text: the last listed change.
    main, at = places[-1]
    # Byte 2 is the size byte of a long entry; byte 0 holds the size bits of a short one.
    field = 2 if main["new"].startswith("c4") or main["new"].startswith("c6") else 0
    out.append(("wrong-length-field", "target-entry",
                output(flip(heap, at + field) if field else
                       heap[:at] + bytes([heap[at] ^ 0x20]) + heap[at + 1:])))
    out.append(("wrong-type-tag", "target-entry", output(flip(heap, at + 1))))
    moved = original_heap[:main["offset"] + 2] + bytes.fromhex(main["new"]) + \
        original_heap[main["offset"] + 2 + len(main["old"]) // 2:]
    moved = struct.pack(">I", len(moved) - 4) + moved[4:]
    out.append(("stale-heap-offset", "target-entry", output(moved)))
    if len(places) > 1:
        partial = apply(original_heap, [c for c in task["changes"] if c is main])[0]
        out.append(("value-without-index", "target-entry", output(partial)))
    out.append(("wrong-heap-length", "heap-length",
                output(struct.pack(">I", len(heap) - 3) + heap[4:])))
    out.append(("old-BDPW", "hash_2", output(heap, bdpw=stored)))
    out.append(("changed-password-hash", "password-hash",
                output(heap, bdpw=signed(heap, flip(stored[:32], 0)))))
    out.append(("changed-hash_1", "hash_1",
                output(heap, bdpw=signed(heap, flip(stored[:32], 16)))))
    version = old.payload(old.one("LVSR"))
    out.append(("changed-save-version", "save-version",
                patch(bytearray(good), "LVSR", 0, flip(version, 0)[:4])))
    fp = old.payload(old.one("FPHb"))
    out.append(("changed-other-block", "other-blocks",
                patch(bytearray(good), "FPHb", len(fp) - 1, bytes([fp[-1] ^ 1]))))
    stale, delta = build(old, heap, 0, move_offsets=False)
    assert delta, "the stale-offset control needs a new block length"
    out.append(("stale-block-offsets", "container", stale))
    return out


def run_controls():
    key = json.loads(KEY_PATH.read_text())
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        for name, task in sorted(key["tasks"].items()):
            original = ROOT / task["original"]["path"]
            raw = read(original, "original-identity")
            cases = controls(task, parse(raw))
            directory = Path(tmp) / name
            directory.mkdir()
            output = directory / original.name
            results = []
            for case, want, data in cases:
                output.write_bytes(data)
                results.append((case, want, verdict(task, original, output)))
            output.write_bytes(cases[0][2])
            (directory / "renamed.vi").write_bytes(cases[0][2])
            results.append(("renamed-output", "output-name",
                            verdict(task, original, directory / "renamed.vi")))
            results.append(("wrong-original", "original-identity",
                            verdict(task, output, output)))
            wrong = 0
            for case, want, (got, message) in results:
                wrong += want != "pass-offline"
                if got != want:
                    bad += 1
                    print("UNEXPECTED %s %s: wanted %s, got %s" % (name, case, want, message))
            print("%s: %d right, %d wrong outputs" % (name, len(results) - wrong, wrong))
    print("controls: %s" % ("fail (%d unexpected)" % bad if bad else "all as expected"))
    return 1 if bad else 0


def main(argv):
    if argv == ["--controls"]:
        return run_controls()
    tasks = json.loads(KEY_PATH.read_text())["tasks"]
    if len(argv) != 3 or argv[0] not in tasks:
        print(__doc__ + "\ntasks: " + ", ".join(sorted(tasks)))
        return 2
    got, message = verdict(tasks[argv[0]], argv[1], argv[2])
    print(message)
    return 0 if got == "pass-offline" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
