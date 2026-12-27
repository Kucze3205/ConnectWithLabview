"""Add, remove or re-point one VI Item of a folder in a `.lvproj`: preconditions and byte plan.

Only the forms of benchmark/writing/project-structure-draft-0339.md are handled; every other
form is refused. Nothing is written here; `cli.edit_project_item` writes.
"""
import os
import re
import stat

from lvagent import rsrcread, xmltext

ADD, REMOVE, URL = "add-project-item", "remove-project-item", "set-project-item-url"
COMMANDS = (ADD, REMOVE, URL)

NAME_CHARS = re.compile(r"[A-Za-z0-9 _.()&-]+")
HEAD = b"\xef\xbb\xbf<?xml version='1.0' encoding='UTF-8'?>\n"

_ORIGINAL_SHA = "8fdfee3088bd1b4b6566f9cef667fe6f1d724b4835ef070eebd3404a386c233a"
_FILE_NAME = "CI CD.lvproj"
_FOLDER = "My Computer/G-CLI"
# command: (task, whole request, output sha256). Used only to label a result.
_ACCEPTED = {
    ADD: ("WP3-project-item-add",
          {"folder": _FOLDER, "item": None, "item_path": "deployment/BuildVIPackage.vi",
           "after": "ApplyVIPC.vi"},
          "d5bc7206c92ca752a525b94d8a0b827a276e11acc3712f33c28ea2c9dda63cb5"),
    REMOVE: ("WP4-project-item-remove",
             {"folder": _FOLDER, "item": "Destroy_LV_INI_Token.vi", "item_path": None,
              "after": None},
             "5301a7b17f5d3666281b626571d6ff268bdc52455de053463b54ad97eb4418eb"),
    URL: ("WP5-project-item-url",
          {"folder": _FOLDER, "item": "PrepareIESource.vi",
           "item_path": "support/PrepareIESource.vi", "after": None},
          "fd11c971f03411362dd4eaeac52eb38fb7cea658e48de2173df6547c1f0f88ed"),
}


def accepted_task(command, path, request, before_sha256, after_sha256):
    task, want, output = _ACCEPTED[command]
    same = (os.path.basename(path) == _FILE_NAME and request == want
            and before_sha256 == _ORIGINAL_SHA and after_sha256 == output)
    return task if same else None


class Plan:
    """Replace data[start:end] with `new`; `rows` are the folder's Items expected afterwards."""

    def __init__(self, start, end, new, rows, parts, lvversion, url_before, url_after):
        self.start, self.end, self.new, self.rows, self.parts = start, end, new, rows, parts
        self.lvversion, self.url_before, self.url_after = lvversion, url_before, url_after


def _refuse(reason, message):
    raise xmltext.Refusal(reason, message)


def _escape(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _check_name(name):
    if not NAME_CHARS.fullmatch(name):
        _refuse("name-form", f"item name {name!r} is empty or holds a character whose stored "
                             "form is not shown (allowed: ASCII letters, digits, space _.()&-)")


def _is_segments(path):
    return all(NAME_CHARS.fullmatch(s) and s not in (".", "..") for s in path.split("/"))


def _relative_url(url):
    """Whether `url` has the shown form: `../` (the project file) and a path at or below it."""
    return url is not None and url.startswith("../") and _is_segments(url[3:])


def _new_url(item_path):
    if not (_is_segments(item_path) and item_path.endswith(".vi")):
        _refuse("path-form", f"{item_path!r} is not a '/'-separated path of a .vi at or below "
                             "the project's folder, without '.', '..' or other characters "
                             "than a name may have")
    return "../" + item_path


def _folder(root, parts):
    node = root
    for i, name in enumerate(parts):
        found = [c for c in node if c.tag == "Item" and c.get("Name") == name]
        if len(found) != 1:
            _refuse("folder-count", f"Item {name!r} on the folder path matched {len(found)} "
                                    "times, expected 1")
        node = found[0]
        want = "Folder" if i else "My Computer"
        if node.attrib != {"Name": name, "Type": want}:
            _refuse("folder-form", f"Item {name!r} on the folder path does not have exactly the "
                                   f"attributes Name and Type {want!r}")
    return node


def _rows(folder):
    return [(c.get("Name"), c.get("Type"), c.get("URL")) for c in folder if c.tag == "Item"]


def _line(doc, elem, depth):
    """Byte span of the whole line of a childless VI Item written in the shown form."""
    if len(elem):
        _refuse("item-has-children", f"Item {elem.get('Name')!r} has child elements")
    data = doc.data
    start = doc.element_start(elem)
    end = xmltext._start_tag_end(data, start) + 1
    line_start = data.rfind(b"\n", 0, start) + 1
    name, url = elem.get("Name"), elem.get("URL")
    if not _relative_url(url):
        _refuse("item-form", f"URL {url!r} of Item {name!r} is not '../' and a path at or below "
                             "the project's folder")
    want = ("\t" * depth + f'<Item Name="{_escape(name)}" Type="VI" URL="{_escape(url)}"/>\n'
            ).encode("utf-8")
    if elem.get("Type") != "VI" or data[line_start:end] != want:
        _refuse("item-form", f"the line of Item {name!r} is not a self-closing VI Item with "
                             "Name, Type, URL on its own tab-indented line")
    return line_start, end


def _one(items, name, reason):
    found = [c for c in items if c.get("Name") == name]
    if len(found) != 1:
        _refuse(reason, f"Item {name!r} matched {len(found)} times in the folder, expected 1")
    return found[0]


def _regular_file(base, relative):
    """Whether `relative` is a regular file below `base`, reached through no symlink."""
    path, parts = base, relative.split("/")
    for i, part in enumerate(parts):
        path = os.path.join(path, part)
        try:
            mode = os.lstat(path).st_mode
        except OSError:
            return False
        if not (stat.S_ISDIR if i < len(parts) - 1 else stat.S_ISREG)(mode):
            return False
    return True


def _check_no_owner(path):
    try:
        with open(path, "rb") as f:
            raw = f.read()
        _, blocks = rsrcread.parse(raw)
    except (OSError, rsrcread.Refusal) as exc:
        _refuse("owner-unreadable", f"cannot tell whether the VI has a library owner: {exc}")
    if raw[8:12] != b"LVIN":
        _refuse("owner-unreadable", "the file to add is not a VI (RSRC type is not LVIN)")
    if any(b["type"] == "LIBN" for b in blocks):
        _refuse("library-owner", "the VI stores a library owner (LIBN resource); adding a "
                                 "library member is not covered")


def plan(command, path, data, folder, item=None, item_path=None, after=None):
    """Check every precondition on `data`, the bytes of the project at `path`. Raises Refusal."""
    name = item
    if command == ADD:
        _check_name(after)
        url = _new_url(item_path)
        name = item_path.rsplit("/", 1)[-1]
    else:
        _check_name(item)
        if command == URL:
            url = _new_url(item_path)

    doc = xmltext.Document(data)
    lvversion = xmltext.check_root(doc)
    if not (data.startswith(HEAD) and b"\r" not in data and data.endswith(b"\n</Project>\n")):
        _refuse("file-form", "not the shown file form: BOM, the single-quoted UTF-8 "
                             "declaration, LF only and '</Project>' with a final newline")
    parts = folder.split("/")
    parent = _folder(doc.root, parts)
    if parent.get("Type") != "Folder":
        _refuse("folder-form", f"{folder!r} is an Item of Type {parent.get('Type')!r}, "
                               "not 'Folder'")
    items = [c for c in parent if c.tag == "Item"]
    rows = _rows(parent)
    depth = len(parts) + 1
    base = os.path.realpath(os.path.dirname(path))  # abspath would take `link/..` as text

    if command == ADD:
        anchor = _one(items, after, "anchor-count")
        if any((c.get("Name") or "").casefold() == name.casefold()
               or (c.get("URL") or "").casefold() == url.casefold() for c in items):
            _refuse("item-exists", f"the folder already holds an Item named {name!r} or with "
                                   f"URL {url!r} (case ignored)")
        _, end = _line(doc, anchor, depth)
        if not _regular_file(base, item_path):
            _refuse("target-missing", f"{item_path!r} is not a regular file in the project's "
                                      "folder")
        _check_no_owner(os.path.join(base, item_path))
        new = ("\t" * depth + f'<Item Name="{_escape(name)}" Type="VI" URL="{_escape(url)}"/>\n'
               ).encode("utf-8")
        rows.insert(items.index(anchor) + 1, (name, "VI", url))
        return Plan(end, end, new, rows, parts, lvversion, None, url)

    target = _one(items, item, "item-count")
    start, end = _line(doc, target, depth)
    old = target.get("URL")
    at = items.index(target)

    if command == REMOVE:
        reference = "/".join(["", *parts, item]).casefold()
        if any(p.get("Type") == "Ref" and (p.text or "").casefold() == reference
               for p in doc.root.iter("Property")):
            _refuse("item-referenced", f"a Ref property names the Item {item!r}")
        if len(items) == 1:
            _refuse("folder-would-be-empty", "removing the only Item leaves an empty folder, a "
                                             "form that is not shown")
        del rows[at]
        return Plan(start, end, b"", rows, parts, lvversion, old, None)

    if item_path.rsplit("/", 1)[-1] != item or old[3:].rsplit("/", 1)[-1] != item:
        _refuse("name-mismatch", "the old and the new URL must both end in the Item's Name")
    if url == old:
        _refuse("no-op", "the Item already has this URL")
    if any((c.get("URL") or "").casefold() == url.casefold() for c in items if c is not target):
        _refuse("item-exists", f"another Item of the folder has URL {url!r} (case ignored)")
    if not _regular_file(base, item_path):
        _refuse("target-missing", f"{item_path!r} is not a regular file in the project's folder")
    if os.path.lexists(os.path.join(base, old[3:])):
        _refuse("old-file-present", f"the old file {old[3:]!r} still exists")
    before = _escape(old).encode("utf-8")
    value_end = end - len(b'"/>\n')
    rows[at] = (item, "VI", url)
    return Plan(value_end - len(before), value_end, _escape(url).encode("utf-8"), rows, parts,
                lvversion, old, url)


def verify(original, output, planned):
    """Check `output` against `original` and the plan. Returns named checks; all must be True."""
    start, end, new = planned.start, planned.end, planned.new
    checks = {
        "size": len(output) == len(original) - (end - start) + len(new),
        "bytes_before_span": output[:start] == original[:start],
        "spliced_span": output[start:start + len(new)] == new,
        "bytes_after_span": output[start + len(new):] == original[end:],
        "folder_items_as_planned": False,
        "lvversion_unchanged": False,
    }
    try:
        doc = xmltext.Document(output)
        checks["lvversion_unchanged"] = xmltext.check_root(doc) == planned.lvversion
        checks["folder_items_as_planned"] = _rows(_folder(doc.root, planned.parts)) == planned.rows
    except xmltext.Refusal:
        pass
    return checks
