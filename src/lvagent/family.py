"""Artifact family detection by magic bytes and extension, with refusal gap text.

`.lvproj` XML text and the `.lvlib` `NI.Lib.Version` text are writable here; the two `.vi` edits
of `viedit.py` check their own file. Every other family is refused with a named gap; a family is
never assumed writable from its extension alone.
"""
import os
import re

RSRC_MAGIC = b"RSRC"

RSRC_EXTENSIONS = {".vi", ".vim", ".vit", ".ctl", ".ctt", ".llb", ".gbl", ".glb"}
COMPILED_EXTENSIONS = {".lvlibp", ".exe", ".dll", ".so", ".rtexe"}

RSRC_GAP = (
    "Binary RSRC resource file (.vi/.ctl/.vim/...): this command does not edit it. The only "
    "offline edits are set-vi-constant (one I32 block-diagram constant of a .vi) and "
    "replace-vi-primitive (Add to Subtract in a .vi); docs/research/poc/edit-readiness.md:3,7-15 "
    "records the state before them. Native object maps and keys for WC1/WM1/WM2 are absent "
    "(benchmark/writing/method.json matrix rows task-WC1-create-vi, task-WM1-diagram-not, "
    "task-WM2-typedef-cluster reason).")
COMPILED_GAP = (
    "Compiled output: change it through its source and a rebuild, never by binary "
    "patching (benchmark/writing/method.json requirement W6 requirement); WB1 source and "
    "builder are "
    "missing (benchmark/writing/method.json matrix row task-WB1-source-rebuild reason).")
CLASS_GAP = (
    ".lvclass has no accepted writing task: uncovered family-03 "
    "(benchmark/writing/method.json matrix row family-03 reason).")
LIBRARY_SCOPE_GAP = (
    ".lvlib: only the NI.Lib.Version Str text (WP2-library-version-text, "
    "benchmark/writing/method.json WP2-library-version-text id) is an accepted writing task; "
    "other .lvlib properties, "
    "item changes and direct creation are uncovered family-04 "
    "(benchmark/writing/method.json matrix row family-04 reason)")
UNKNOWN_GAP = (
    "No writing task covers this family: limitation-unsupported-family-or-version "
    "(benchmark/writing/method.json); an unknown family is never inferred from an extension.")

# Per-family write contract (`tree_locator`: a path that must match exactly once anywhere in the
# tree, or None): root tag, required root `Type` (None: not checked), target
# Property `Type` and the shape of the old and new text (D2-D4 of
# docs/research/0247-writing-slice2-spec.md). The type is a function of the family, never a flag.
WRITE_SPECS = {
    "lvproj": {"root_tag": "Project", "root_type": "Project", "property_type": "Int",
               "text_pattern": re.compile(r"-?[0-9]+"), "text_desc": "-?[0-9]+",
               "check_old_text": False, "tree_locator": None},
    "lvlib": {"root_tag": "Library", "root_type": None, "property_type": "Str",
              "text_pattern": re.compile(r"[0-9]+(\.[0-9]+){3}"),
              "text_desc": "[0-9]+(\\.[0-9]+){3}", "check_old_text": True,
              "tree_locator": ".//Property[@Name='NI.Lib.Version']"},
}
# WP2-library-version-text text_contract (benchmark/writing/method.json).
LVLIB_LOCATOR = "./Property[@Name='NI.Lib.Version']"


def detect(path, head):
    """Classify `path` from its extension and first bytes `head`.

    Returns a dict with `family`, `supported` and `gap` (None when supported).
    RSRC magic wins over any extension.
    """
    ext = os.path.splitext(path)[1].lower()
    if head.startswith(RSRC_MAGIC) or ext in RSRC_EXTENSIONS:
        return {"family": "rsrc-binary", "supported": False, "gap": RSRC_GAP}
    if ext in COMPILED_EXTENSIONS:
        return {"family": "compiled", "supported": False, "gap": COMPILED_GAP}
    if ext == ".lvclass":
        return {"family": "lvclass", "supported": False, "gap": CLASS_GAP}
    if ext == ".lvlib":
        return {"family": "lvlib", "supported": True, "gap": None}
    if ext == ".lvproj":
        return {"family": "lvproj", "supported": True, "gap": None}
    return {"family": "unknown", "supported": False, "gap": UNKNOWN_GAP}


RSRC_READ_GAP = (
    "Binary RSRC resource file (.vi/.ctl/.vim/...): the read-xml-* commands read XML text "
    "only. Use the read-rsrc-*, read-heap-* and read-diagram-* commands; none of them shows "
    "what LabVIEW does with the VI (docs/research/poc/delivery.md:3,11-12,30-33 records the "
    "state before those commands).")
READ_EXTENSIONS = {".lvproj": "lvproj", ".lvlib": "lvlib", ".lvclass": "lvclass"}


def detect_read(path, head):
    """Like `detect`, for the read-only XML reader: .lvproj, .lvlib and .lvclass are readable.

    RSRC magic and compiled output keep their refusals and gap text.
    """
    fam = detect(path, head)
    if fam["family"] == "rsrc-binary":
        return {"family": "rsrc-binary", "supported": False, "gap": RSRC_READ_GAP}
    if fam["family"] == "compiled":
        return fam
    ext = os.path.splitext(path)[1].lower()
    if ext in READ_EXTENSIONS:
        return {"family": READ_EXTENSIONS[ext], "supported": True, "gap": None}
    return fam


RSRC_VI_EXTENSIONS = {".vi", ".vim", ".ctl"}
RSRC_INVENTORY_GAP = (
    "read-rsrc-inventory reads .vi, .vim and .ctl files only; those extensions were measured "
    "(docs/research/0259-reading-slice5-spec.md). Other RSRC extensions (.vit, .ctt, .llb, "
    ".gbl, .glb) and RSRC bytes under another extension are not read.")
RSRC_XML_FAMILY_GAP = (
    "read-rsrc-inventory reads binary RSRC .vi/.vim/.ctl files; this family is XML text: use "
    "read-xml-values, read-xml-inventory or read-xml-outline.")
RSRC_NOT_VI_GAP = (
    "read-rsrc-inventory reads binary RSRC .vi/.vim/.ctl files; this file is not an RSRC VI "
    "(compiled output or an unknown family).")


RSRC_MEMBER_GAP = (
    "read-rsrc-member-inventory reads members named .vi, .vim or .ctl only; the member name "
    "decides before its bytes are read. Other RSRC names (.vit, .ctt, .gbl, .glb, ...) and RSRC "
    "bytes under another name are not read.")
RSRC_MEMBER_XML_GAP = (
    "this member is XML text: use read-xml-member-values, read-xml-member-inventory or "
    "read-xml-member-outline.")
RSRC_MEMBER_NOT_VI_GAP = (
    "read-rsrc-member-inventory reads members named .vi, .vim or .ctl; this member name is "
    "compiled output or an unknown family (its bytes are not read).")


def detect_rsrc_read(path, head, member=False):
    """Family for `read-rsrc-inventory`: `.vi`, `.vim` and `.ctl` (any bytes) are supported.

    A file that does not start with RSRC is refused later by the container check.
    `member=True` (`read-rsrc-member-inventory`) decides the same way but names the member
    command in the three gap texts.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext in RSRC_VI_EXTENSIONS:
        return {"family": "rsrc-binary", "supported": True, "gap": None}
    if head.startswith(RSRC_MAGIC) or ext in RSRC_EXTENSIONS:
        gap = RSRC_MEMBER_GAP if member else RSRC_INVENTORY_GAP
        return {"family": "rsrc-binary", "supported": False, "gap": gap}
    fam = detect_read(path, head)
    if fam["supported"] or fam["family"] == "lvclass":
        gap = RSRC_MEMBER_XML_GAP if member else RSRC_XML_FAMILY_GAP
    else:
        gap = RSRC_MEMBER_NOT_VI_GAP if member else RSRC_NOT_VI_GAP
    return {"family": fam["family"], "supported": False, "gap": gap}


INDEX_GAP = (
    "find-declared-references reads .vi, .vim, .ctl, .lvproj, .lvlib and .lvclass files only. "
    "Zip members, .llb, .lvlibp, .vit, .ctt and other RSRC extensions are not read.")


def detect_index(path, head):
    """Family for `find-declared-references`: the six extensions of the index are supported.

    `.vi/.vim/.ctl` are `rsrc-binary` (any bytes; a non-RSRC file is refused later by the
    container check). `.lvproj/.lvlib/.lvclass` are that family unless the bytes start with
    RSRC (refused as `detect_read` does). Anything else is unsupported with `INDEX_GAP`.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext in RSRC_VI_EXTENSIONS:
        return {"family": "rsrc-binary", "supported": True, "gap": None}
    fam = detect_read(path, head)
    if ext in READ_EXTENSIONS:
        return fam
    return {"family": fam["family"], "supported": False, "gap": INDEX_GAP}
