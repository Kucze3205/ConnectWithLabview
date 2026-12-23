"""Reading slice 33, `read-vi-settings`: the VI settings in the `LVSR` block.

Contract: `docs/research/0332-reading-slice33-measurements.md`. Names are shown only where the
contract calls them corroborated; every other bit is reported by number. No LabVIEW was run.
"""

import hashlib
import os
import stat

from lvagent import family, rsrcread, xmlread

EXIT_OK = xmlread.EXIT_OK
MAX_SIZE = rsrcread.MAX_SIZE

LIMITS = (
    "No LabVIEW was run. The settings are bits and numbers of the LVSR block as stored. The "
    "names come from pylabview 5f20e23d and are shown only where a second stored fact in a "
    "corpus agreed; they are not verified LabVIEW names. No LabVIEW setting, execution "
    "behaviour or effect of a difference is claimed.")

NOTES = [
    "names are shown only where a second stored fact in a corpus agreed, not from a LabVIEW run",
    "null means the stored bits do not decide",
    "unnamed bits and numbers can differ between two saves of the same source",
]

# Block length by major save version.
LAYOUTS = {13: 136, 14: 137, 15: 144} | dict.fromkeys(range(16, 27), 160)

# name, offset, bits; `kind` and `reentrancy` are derived, the rest are one bit each.
SETTINGS = (
    ("kind", 34, ()),
    ("reentrancy", 4, (5, 7, 24)),
    ("inlined", 8, (17,)),
    ("debugging_allowed", 24, (9,)),
    ("run_when_opened", 4, (14,)),
    ("suspend_when_called", 4, (12,)),
    ("locked", 4, (13,)),
    ("automatic_error_handling", 8, (29,)),
    ("clear_indicators_when_called", 8, (24,)),
    ("separate_compiled_code", 8, (10,)),
    ("typedef", 4, (20,)),
    ("class_private_data", 8, (27,)),
)
KINDS = {2: "vi", 6: "control"}
# offset, width of the flag words
WORDS = ((4, 4), (8, 4), (12, 4), (16, 2), (18, 2), (20, 2), (22, 2), (24, 4))
# offset, width, signed of the numbers
NUMBERS = ((28, 4, False), (32, 2, False), (34, 2, False), (36, 4, True), (68, 4, False),
           (72, 4, False), (76, 2, False), (78, 2, False), (112, 4, False), (116, 4, True),
           (136, 1, False))


def new_settings_result(command, path=None):
    """The 17-field result of `read-vi-settings` with its limits text."""
    result = xmlread.new_result(command, path, vi_settings=True)
    result["limits"] = LIMITS
    return result


def _int(block, offset, width, signed=False):
    return int.from_bytes(block[offset:offset + width], "big", signed=signed)


def _reentrancy(word):
    by_5, by_24, shared = (word >> bit & 1 for bit in (5, 24, 7))
    if by_5 and by_24:
        return None
    if by_5 or by_24:
        return "shared" if shared else "preallocated"
    return None if shared else "none"


def decode_block(block):
    """`(settings, words, numbers)` of an `LVSR` payload of a measured length."""
    settings = []
    for name, offset, bits in SETTINGS:
        if name == "kind":
            value = KINDS.get(_int(block, offset, 2))
        elif name == "reentrancy":
            value = _reentrancy(_int(block, offset, 4))
        else:
            value = bool(_int(block, offset, 4) >> bits[0] & 1)
        settings.append({"name": name, "value": value, "offset": offset, "bits": list(bits)})
    words = []
    for offset, width in WORDS:
        value = _int(block, offset, width)
        named = {bit for _, at, bits in SETTINGS if at == offset for bit in bits}
        words.append({"offset": offset, "width": width,
                      "raw_hex": block[offset:offset + width].hex(),
                      "unnamed_bits": [bit for bit in range(8 * width)
                                       if value >> bit & 1 and bit not in named]})
    numbers = [{"offset": offset, "width": width, "signed": signed,
                "value": _int(block, offset, width, signed)}
               for offset, width, signed in NUMBERS if offset + width <= len(block)]
    return settings, words, numbers


def vi_settings(raw, blocks):
    """The `vi_settings` value of a parsed container; raises `rsrcread.Refusal`."""
    found = [b for b in blocks if b["type"] == "LVSR"]
    if not found:
        raise rsrcread.Refusal("vi-settings-no-block", "the file has no LVSR block")
    if len(found) > 1:
        raise rsrcread.Refusal("vi-settings-ambiguous",
                               f"the file has {len(found)} LVSR blocks, not one")
    offset, length = found[0]["offset"], found[0]["length"]
    block = raw[offset:offset + length]
    major = None
    if length >= 4:
        version = _int(block, 0, 4)
        major = (version >> 28 & 15) * 10 + (version >> 24 & 15)
    if major is None or block[0] & 15 > 9 or LAYOUTS.get(major) != length:
        of = "no save version" if major is None else f"major version {major}"
        raise rsrcread.Refusal("vi-settings-layout",
                               f"LVSR block of {length} bytes with {of} is not a measured layout")
    settings, words, numbers = decode_block(block)
    return {"block": {"id": found[0]["id"], "offset": offset, "length": length},
            "save_versions": rsrcread.save_versions(raw, blocks),
            "settings": settings, "words": words, "numbers": numbers, "notes": list(NOTES)}


def read_vi_settings(command, path, expect_sha256):
    """Run `read-vi-settings` on the file `path`, in the check order of `read-link-entries`."""
    result = new_settings_result(command, path)
    try:
        st = os.lstat(path)
    except OSError as exc:
        return xmlread._finish(result, "path-not-regular-file", f"cannot stat path: {exc}")
    if not stat.S_ISREG(st.st_mode):
        return xmlread._finish(result, "path-not-regular-file",
                               "path is not a regular file (symlinks and directories are refused)")
    if st.st_size > MAX_SIZE:
        result["size"] = st.st_size
        return xmlread._finish(result, "file-too-large",
                               f"{st.st_size} bytes exceed the {MAX_SIZE} byte bound")
    with open(path, "rb") as f:
        data = f.read()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["size"] = len(data)

    fam = family.detect_rsrc_read(path, data[:16])
    result["family"] = fam["family"]
    if not fam["supported"]:
        result["gap"] = fam["gap"]
        return xmlread._finish(result, "unsupported-family",
                               f"family {fam['family']!r} is not readable as an RSRC VI")
    if result["sha256"] != expect_sha256.lower():
        return xmlread._finish(result, "original-hash",
                               f"file sha256 {result['sha256']} != expected {expect_sha256}")
    try:
        _, blocks = rsrcread.parse(data)
        result["vi_settings"] = vi_settings(data, blocks)
    except rsrcread.Refusal as refusal:
        return xmlread._finish(result, refusal.reason, refusal.message)
    result["status"] = "read"
    result["message"] = "VI settings listed as stored; see notes"
    return result, EXIT_OK
