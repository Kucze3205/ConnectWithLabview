"""Artifact family detection by magic bytes and extension, with refusal gap text.

Only `.lvproj` XML text is writable. Every other family is refused with a
named gap; a family is never assumed writable from its extension alone.
"""
import os

RSRC_MAGIC = b"RSRC"

RSRC_EXTENSIONS = {".vi", ".vim", ".vit", ".ctl", ".ctt", ".llb", ".gbl", ".glb"}
COMPILED_EXTENSIONS = {".lvlibp", ".exe", ".dll", ".so", ".rtexe"}

RSRC_GAP = (
    "Binary RSRC resource file (.vi/.ctl/.vim/...): no executable semantic edit route "
    "exists offline (docs/research/poc/edit-readiness.md:3,7-15); native object maps and "
    "keys for WC1/WM1/WM2 are absent (benchmark/writing/method.json:830-832).")
COMPILED_GAP = (
    "Compiled output: change it through its source and a rebuild, never by binary "
    "patching (W6, benchmark/writing/method.json:118); WB1 source and builder are "
    "missing (benchmark/writing/method.json:833).")
CLASS_GAP = (
    ".lvclass has no accepted writing task: uncovered family-03 "
    "(benchmark/writing/method.json:837).")
LIBRARY_GAP = (
    ".lvlib direct modification has no accepted writing task: uncovered family-04 "
    "(benchmark/writing/method.json:838).")
UNKNOWN_GAP = (
    "No writing task covers this family: limitation-unsupported-family-or-version "
    "(benchmark/writing/method.json); an unknown family is never inferred from an extension.")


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
        return {"family": "lvlib", "supported": False, "gap": LIBRARY_GAP}
    if ext == ".lvproj":
        return {"family": "lvproj", "supported": True, "gap": None}
    return {"family": "unknown", "supported": False, "gap": UNKNOWN_GAP}
