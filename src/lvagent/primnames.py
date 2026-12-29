"""Function names by stored (primResID, primIndex), from two kinds of evidence.

Labels of six VIs: `## Name table` of docs/research/0341-primitive-names.md, output of
`python3 -B docs/research/0321-primitive-table.py docs/research/poc/primitives`.
Add (1050, 103) has no label there: the owner recorded in
docs/research/poc/pair/fixtures/authoring.md that add-normal.vi and add-separate.vi hold one Add.
Both functions of benchmark task WM4 (Add, Subtract) are in the table. Not checked in LabVIEW.
"""

# primIndex None: the node stores no OF__primIndex entry
NAMES = {
    (1050, 103): "Add",
    (1051, 104): "Subtract",
    (1058, 35): "Decrement",
    (1077, 31): "Path To String",
    (1102, 109): "Equal?",
    (1111, 114): "Less?",
    (1113, None): "Equal To 0?",
    (1114, 1): "Greater Or Equal To 0?",
    (1128, 13): "Not A Number/Path/Refnum?",
    (1189, 25): "To Lower Case",
    (1419, 193): "Build Path",
    (1420, 194): "Strip Path",
    (1535, 128): "Match Pattern",
    (1809, 139): "Array Size",
    (1900, 207): "Reverse 1D Array",
    (1901, 208): "Search 1D Array",
    (8010, 349): "Open VI Reference",
    (8011, 350): "Close Reference",
    (8016, 455): "To More Specific Class",
    (8056, 391): "Delete",
    (8083, 452): "List Folder",
    (8204, 374): "Set Variant Attribute",
    (8205, 375): "Get Variant Attribute",
    (8206, 376): "Delete Variant Attribute",
    (9108, 479): "Obtain Queue",
    (9109, 480): "Release Queue",
    (9113, 485): "Dequeue Element",
}

# terminal slots of (first operand, second operand). Subtract: x, the upper input in authoring.md,
# is on slot 2 of the pair fixtures, and the owner's run #1463 of the edited one gave x - y
OPERAND_SLOTS = {(1051, 104): (2, 1)}
OPERAND_ORDER = (
    "function.operand_slots is [slot of the first operand, slot of the second], null when not "
    "known. Only Subtract is entered: first minus second, from one file the owner ran in LabVIEW "
    "2026 26.1.1f1 (#1463: x = 7, y = 3 gave 4; x is on slot 2)")

FUNCTION_NAMES = {
    "entries": len(NAMES),
    "made_from": ("labels shown on functions in six actor-framework VIs; "
                  "Add: the owner's authoring record of two fixture VIs"),
    "declared_versions": ["26008000", "26118001"],
    "checked_in_labview": False,
    "operand_order": OPERAND_ORDER,
}
