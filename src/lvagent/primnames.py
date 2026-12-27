"""Function names by stored (primResID, primIndex), made from labels of six VIs.

Source: `## Name table` of docs/research/0341-primitive-names.md, output of
`python3 -B docs/research/0321-primitive-table.py docs/research/poc/primitives`.
The table holds 1051/104 Subtract, the target of benchmark task WM4. Not checked in LabVIEW.
"""

# primIndex None: the node stores no OF__primIndex entry
NAMES = {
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

FUNCTION_NAMES = {
    "entries": len(NAMES),
    "made_from": "labels shown on functions in six actor-framework VIs",
    "declared_versions": ["26008000", "26118001"],
    "checked_in_labview": False,
}
