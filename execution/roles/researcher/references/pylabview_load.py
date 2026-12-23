"""Load a VI with the prepared pylabview (5f20e23d) as a second parser. Tested by Policymaker #1505.

From a script in `.session/`: sys.path.insert(0, ".session/role/references"); from pylabview_load import load, section
Do not name your own script after a pylabview or standard module. PIL is absent: icons are mocks.
Parse warnings for LIvi, LIfp, LIbd and VITS go to stderr; they do not affect VCTP, BDHb and FPHb.
"""
import os
import sys
import types
import warnings
from unittest.mock import MagicMock

warnings.simplefilter("ignore")
sys.modules.update({name: MagicMock() for name in
                    ("PIL", "PIL.Image", "PIL.ImageDraw", "PIL.ImageFont", "PIL.ImagePalette")})
sys.path.append(os.path.join(os.environ["LABVIEW_ENVIRONMENT"], "pylabview"))
from pylabview import LVrsrcontainer  # noqa: E402


def load(path):
    options = types.SimpleNamespace(
        verbose=0, file_map=None, rsrc=path, xml="", filebase="x", textcp="mac_roman", typedesc_list_limit=4095,
        array_data_limit=2**28 - 1, store_as_data_above=4095, print_map=None, password=None, raw_connectors=False,
        keep_names=False)
    with open(path, "rb") as handle:
        return LVrsrcontainer.VI(options, rsrc_fh=handle, text_encoding="mac_roman")


def section(vi, name):
    """Active section of a block: VCTP has .content (descriptors: .nested.label), heaps have .objects (.tagEn, .content)."""
    block = vi.get(name)
    return block.sections[block.active_section_num]


if __name__ == "__main__":
    loaded = load(sys.argv[1])
    print("VCTP", len(section(loaded, "VCTP").content), "BDHb", len(section(loaded, "BDHb").objects))
    for desc in section(loaded, "VCTP").content[:3]:
        print(getattr(desc, "nested", desc).fullType(), getattr(desc, "nested", desc).label)
    for node in section(loaded, "BDHb").objects[:3]:
        print(node.tagEn, node.content)
