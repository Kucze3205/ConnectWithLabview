"""`find-typedef-users`: the files of a folder that use one typedef (reader slice 35).

Contract: docs/product/cli.md, reading slice 35; rule:
docs/research/0335-reading-slice35-measurements.md. Every file is opened for reading only, once,
and hashed and decoded from the same bytes. One bad file never stops the search: it is listed in
`undecided`.
"""
import hashlib
import os
import stat
import struct

from lvagent import (classdata, classpanes, heapgraph, heappane, heapread, heapvalues, linkinfo,
                     refindex, rsrcread, typelist, xmlread)

RSRC_SUFFIXES = (".vi", ".vim", ".vit", ".ctl", ".ctt")
XML_SUFFIXES = (".lvclass", ".lvlib", ".lvproj")
DEFINITION_SUFFIXES = (".ctl", ".ctt")
MAX_FILES, MAX_TOTAL, MAX_FILE = refindex.MAX_FILES, refindex.MAX_TOTAL, refindex.MAX_FILE
MAX_ENTRIES = 100000
MAX_DEPTH = 32
MAX_PARTS = 16
DEFAULT_LIMIT, MAX_LIMIT = 100, 200
MAX_NAMES = MAX_DEFINITIONS = MAX_USES = 32
MAX_UNDECIDED = 200
KINDS = ("type-list", "class-data", "member-pane", "member", "pane", "link", "constant",
         "terminal")
LIMITS = (
    "No LabVIEW was run. A use is a stored typedef name in the type list of a .vi, .vim, .vit, "
    ".ctl or .ctt file, a link record, class private data, a member pane copy, or a member entry "
    "of a .lvclass, .lvlib or .lvproj file. Not seen: values that depend on the typedef without a "
    "link (a plain enum or cluster copy, a number such as a queue size), names in string constants "
    "or scripts, members of archives (.llb, .lvlibp, .zip), other file types (such as .xctl) and "
    "files outside the folder. VIs embedded in a file (VINS blocks) are not read. Which file on "
    "disk a name loads is not resolved. A stored copy can be older than its VI.")


class _Refused(Exception):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def new_users_result(command, path=None):
    """The index envelope with `typedef_users` in place of `references`."""
    result = xmlread.new_result(command, path)
    result["version_declaration"]["attribute"] = None
    result["limits"] = LIMITS
    result["typedef_users"] = None
    return result


def _text(raw):
    """A stored name: UTF-8, else Windows-1252 (the stored encoding is not measured)."""
    for encoding in ("utf-8", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1")


def _parts(items):
    return [item["text"] if item["text"] is not None else _text(bytes.fromhex(item["hex"]))
            for item in items]


def _ends(parts, last):
    """Whether the name `parts` ends with the parts `last`."""
    return [refindex.fold(part) for part in parts[-len(last):]] == [
        refindex.fold(part) for part in last]


class _Asked:
    def __init__(self, name):
        self.parts = [refindex.fold(part) for part in name.split(":")]
        self.file = self.parts[-1]

    def is_file(self, parts):
        """Whether the stored name has the asked file name."""
        return bool(parts) and refindex.fold(parts[-1]) == self.file

    def matches(self, parts):
        """Parts equal; a bare file name takes every owner."""
        return self.is_file(parts) and (
            len(self.parts) == 1 or [refindex.fold(part) for part in parts] == self.parts)

    def is_partial(self, parts):
        """Whether one name is the other without its first parts: the owner cannot be told."""
        short, full = sorted((self.parts, [refindex.fold(part) for part in parts]), key=len)
        return 0 < len(short) < len(full) and full[-len(short):] == short

    def shortens(self, parts):
        return len(parts) < len(self.parts) and _ends(self.parts, parts)


class _File:
    """What one listed file gives: uses, names, reasons and, for a definition, its own names."""

    def __init__(self, path):
        self.path, self.sha256 = path, None
        self.uses, self.names, self.reasons, self.own = [], {}, set(), {}

    def name(self, parts, into=None):
        text = ":".join(parts)
        (self.names if into is None else into).setdefault(refindex.fold(text), text)

    def use(self, kind, at, **keys):
        self.uses.append({"kind": kind, "at": at, **keys})


def _walk(folder):
    """`(files as (relative, path), undecided rows, skipped)` of `folder`; refuses over a cap."""
    files, unread = [], []
    skipped = {"symlinks": 0, "hidden_folders": 0}
    entries = total = 0
    stack = [(folder, "", 0)]
    while stack:
        path, prefix, depth = stack.pop()
        try:
            with os.scandir(path) as listing:
                for entry in listing:
                    entries += 1
                    if entries > MAX_ENTRIES:
                        raise _Refused("too-many-entries", f"over {MAX_ENTRIES} directory entries")
                    relative = prefix + entry.name
                    try:
                        if entry.is_symlink():
                            skipped["symlinks"] += 1
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            if entry.name.startswith("."):
                                skipped["hidden_folders"] += 1
                            elif depth >= MAX_DEPTH:
                                raise _Refused("folder-too-deep",
                                               f"folders are nested over {MAX_DEPTH} deep")
                            else:
                                stack.append((entry.path, relative + "/", depth + 1))
                            continue
                        if not entry.name.lower().endswith(RSRC_SUFFIXES + XML_SUFFIXES):
                            continue
                        size = entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        unread.append((relative, "unreadable"))
                        continue
                    files.append((relative, entry.path))
                    if len(files) > MAX_FILES:
                        raise _Refused("too-many-files", f"over {MAX_FILES} LabVIEW files")
                    total += size if size <= MAX_FILE else 0
                    if total > MAX_TOTAL:
                        raise _Refused("total-too-large",
                                       f"the LabVIEW files are over {MAX_TOTAL} bytes")
        except OSError:
            unread.append((prefix.rstrip("/") or ".", "unreadable"))
    files.sort(key=lambda f: os.fsencode(f[0]))
    return files, unread, skipped


def _read(path):
    """The bytes of the regular file `path`; raises `rsrcread.Refusal`."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with open(fd, "rb") as f:
            st = os.fstat(f.fileno())
            if not stat.S_ISREG(st.st_mode):
                raise rsrcread.Refusal("unreadable", "not a regular file")
            data = f.read(MAX_FILE + 1) if st.st_size <= MAX_FILE else None
    except OSError as exc:
        raise rsrcread.Refusal("unreadable", str(exc))
    if data is None or len(data) > MAX_FILE:
        raise rsrcread.Refusal("file-too-large", f"over the {MAX_FILE} byte bound")
    return data


def _typedefs(raw, blocks, found):
    """`(TypeList, [(flat index, parts)])` of the VCTP of `raw`; a TypeDef whose layout does not
    fit is noted in `found`."""
    _, payload = heapread.select_block(raw, blocks, "VCTP")
    try:
        data, _declared = heapread.decompress(payload, "VCTP")
        parsed = typelist.parse_vctp(data)
    except heapread.Stop as stop:
        raise rsrcread.Refusal(stop.reason, stop.text)
    except typelist.Malformed as exc:
        raise rsrcread.Refusal("type-list-malformed", str(exc))
    typedefs = []
    for index in range(parsed.flat_count):
        code, _flags, body = heapvalues._descriptor(parsed, index)
        if code != typelist.TYPEDEF:
            continue
        header, _inner, reason = heapvalues._typedef(body)
        if reason is None:
            typedefs.append((index, _parts(header["name"])))
        else:
            found.reasons.add(reason)
    return parsed, typedefs


def _matches(parsed, direct):
    """`({flat index: "is" or "holds"}, any child list unread)` from the matching TypeDefs."""
    matches = dict.fromkeys(sorted(direct), "is")
    broken = False
    parents = {}
    for index in range(parsed.flat_count):
        try:
            children = classdata._describe(parsed, index)["children"]
        except typelist.Malformed:
            broken = True
            continue
        for child in children or ():
            parents.setdefault(child, []).append(index)
    queue = list(matches)
    while queue:
        for parent in parents.get(queue.pop(), ()):
            if parent not in matches:
                matches[parent] = "holds"
                queue.append(parent)
    return matches, broken


def _stored_name(span):
    """The parts of `[u32 k]` and `k` x `[u8 length][bytes]` before the first PTH0 of a linker
    entry, or None."""
    end = span.find(b"PTH0")
    for start in range(6, end - 3):
        count = struct.unpack_from(">I", span, start)[0]
        if not 1 <= count <= MAX_PARTS:
            continue
        parts, pos = [], start + 4
        while len(parts) < count and pos < end:
            parts.append(span[pos + 1:pos + 1 + span[pos]])
            pos += 1 + span[pos]
        if len(parts) == count and (pos == end or pos == end - 1 and span[pos] == 0):
            return [_text(part) for part in parts]
    return None


def _link(span, paths, at, asked, typedefs, found):
    """The `link` use of one linker entry; `typedefs` are the TypeDef names of the file."""
    components = paths[0][2] if paths else None
    name = _stored_name(span)
    if name is None:
        if components and asked.is_file(components):
            found.reasons.add("link-name")
        return
    if not asked.matches(name):
        if not asked.shortens(name):
            if asked.is_partial(name):
                found.reasons.add("partial-name")
            return
        # a link inside one library stores a short name: the type list says whose it is
        if not any(map(asked.matches, typedefs)):
            if not any(_ends(typedef, name) for typedef in typedefs):
                found.reasons.add("link-name")
            return
    found.use("link", at, name=":".join(name),
              path=None if components is None else "/".join(components))


def _links(raw, blocks, asked, typedefs, found):
    major = linkinfo._save_major(raw, blocks)
    at = 0  # the entry order that `read-link-entries --offset` counts
    for block in blocks:
        if block["type"] not in linkinfo.BLOCKS:
            continue
        payload = raw[block["offset"]:block["offset"] + block["length"]]
        for start, length, _ident, _n, paths in linkinfo.decode_block(payload, major)[2]:
            _link(payload[start:start + length], paths, at, asked, typedefs, found)
            at += 1


def _pane(raw, matches, found):
    offset = 0
    while offset is not None:
        slots = heappane.pane(raw, offset, heappane.MAX_LIMIT)["slots"]
        for position, row in enumerate(slots["rows"], offset):
            if row["flat_index"] in matches:
                found.use("pane", position, match=matches[row["flat_index"]], slot=row["slot"])
        offset = slots["next_offset"]


def _diagram(raw, matches, found):
    offset, seen = 0, set()
    while offset is not None:
        nodes = heapgraph.graph(raw, "BDHb", offset, heapgraph.MAX_LIMIT)["nodes"]
        for position, node in enumerate(nodes["nodes"], offset):
            for terminal in node["terminals"]:
                match = matches.get(terminal["flat_index"])
                if match is None:
                    continue
                kind = "terminal" if terminal["const"] is None else "constant"
                key = node["uid"], kind, match
                if key not in seen:
                    seen.add(key)
                    found.use(kind, position, match=match, uid=node["uid"], slot=terminal["slot"])
        offset = nodes["next_offset"]


def _guarded(found, prefix, step, *args):
    """Run one decoder; its refusal is a reason of the file and the others still run."""
    try:
        step(*args)
    except rsrcread.Refusal as refusal:
        # a file without the heap has no such locator
        if not (prefix and refusal.reason == "heap-block-missing"):
            found.reasons.add(prefix + refusal.reason)


def _binary(raw, asked, definition, found):
    _, blocks = rsrcread.parse(raw)
    parsed, typedefs = None, []
    try:
        parsed, typedefs = _typedefs(raw, blocks, found)
    except rsrcread.Refusal as refusal:
        found.reasons.add(refusal.reason)
    names = [parts for _index, parts in typedefs]
    matched, first = [], {}  # first: folded name -> flat index
    for index, parts in typedefs:
        if definition and asked.is_file(parts):
            found.name(parts, found.own)
        if asked.matches(parts):
            matched.append(index)
            first.setdefault(refindex.fold(":".join(parts)), index)
            found.name(parts)
        elif asked.is_partial(parts):
            found.reasons.add("partial-name")
    for index in first.values():
        found.use("type-list", index)
    _guarded(found, "", _links, raw, blocks, asked, names, found)
    if matched:
        matches, broken = _matches(parsed, matched)
        if broken:
            found.reasons.add("type-list-malformed")
        _guarded(found, "pane:", _pane, raw, matches, found)
        _guarded(found, "diagram:", _diagram, raw, matches, found)


def _class_data(root, asked, found):
    stored = classdata.stored_control(root)
    if stored is None:
        return
    position, _property_text, _blob, inner = stored
    _, blocks = rsrcread.parse(inner)
    matched = []
    for _index, parts in _typedefs(inner, blocks, found)[1]:
        if asked.matches(parts):
            matched.append(parts)
            found.name(parts)
        elif asked.is_partial(parts):
            found.reasons.add("partial-name")
    if matched:
        found.use("class-data", f"/{root.tag}/Property[{position}]/text()")


def _member_panes(root, asked, found):
    for row in classpanes.all_rows(root):
        if row["state"] != "decoded":
            found.reasons.add(row["reason"])
            continue
        matched = []
        for typedef in row["typedefs"]:
            if typedef["parts"] is None:
                found.reasons.add("typedef-layout")
                continue
            parts = _parts(typedef["parts"])
            if asked.matches(parts):
                matched.append(parts)
            elif asked.is_partial(parts):
                found.reasons.add("partial-name")
        for parts in matched:
            found.name(parts)
        if matched:
            found.use("member-pane", row["locator"], member=row["member"])


def _members(root, filename, asked, found):
    owner = refindex.fold(filename)
    library = not owner.endswith(".lvproj")
    qualified = len(asked.parts) > 1
    if qualified and library and owner != asked.parts[-2]:
        return
    container = next((node.text for node in root.findall("Property")
                      if node.get("Name") == "NI.Lib.ContainingLib" and node.text), None)
    owners = ([container] if container else []) + [filename]
    for locator, rules, _type, name, url in refindex.scan_xml(root, asked.file, True):
        if ("name" if url is None else "url-basename") not in rules:
            continue
        leaf = name if url is None else url.rsplit("/", 1)[-1]
        parts = [*owners, leaf] if library else [leaf]
        if not asked.matches(parts):
            if asked.is_partial(parts):
                found.reasons.add("partial-name")
            continue
        found.name(parts)
        found.use("member", locator + ("/@Name" if url is None else "/@URL"))


def _xml(data, filename, asked, found):
    result = xmlread.new_result("find-typedef-users", filename)
    root, refused = xmlread.parse_xml_bytes(result, data)
    if refused:
        found.reasons.add(refused[0]["reason"])
        return
    _members(root, filename, asked, found)
    if refindex.fold(filename).endswith(".lvclass"):
        _guarded(found, "", _class_data, root, asked, found)
        _member_panes(root, asked, found)


def _search(folder, asked):
    """`(files read, bytes read, skipped, users, definitions, undecided)` of `folder`."""
    listed, unread, skipped = _walk(folder)
    users, definitions, total = [], [], 0
    for relative, path in listed:
        found = _File(relative)
        filename = relative.rsplit("/", 1)[-1]
        folded = refindex.fold(filename)
        definition = folded == asked.file and folded.endswith(DEFINITION_SUFFIXES)
        try:
            data = _read(path)
            total += len(data)
            if total > MAX_TOTAL:
                raise _Refused("total-too-large",
                               f"the LabVIEW files are over {MAX_TOTAL} bytes")
            found.sha256 = hashlib.sha256(data).hexdigest()
            if folded.endswith(XML_SUFFIXES):
                _xml(data, filename, asked, found)
            else:
                _binary(data, asked, definition, found)
        except rsrcread.Refusal as refusal:
            found.reasons.add(refusal.reason)
        except _Refused:
            raise
        except Exception:  # the file is named as unread, the search goes on
            found.reasons.add("internal")
        unread.extend((relative, reason) for reason in found.reasons)
        if definition:
            definitions.append(found)
            # its own name is no use; a definition of another owner can still hold the asked one
            if all(asked.matches(name.split(":")) for name in found.own.values()):
                continue
        if found.uses:
            users.append(found)
    unread.sort(key=lambda row: (os.fsencode(row[0]), row[1]))
    return len(listed), total, skipped, users, definitions, unread


def _row(found):
    uses = sorted(found.uses, key=lambda use: KINDS.index(use["kind"]))  # stable: then by `at`
    return {"path": found.path, "sha256": found.sha256, "names": sorted(found.names.values()),
            "uses_total": len(uses), "uses": uses[:MAX_USES]}


def _users(folder, typedef, offset, limit):
    files_read, bytes_read, skipped, users, definitions, unread = _search(folder, _Asked(typedef))
    names = {}  # folded name -> [first spelling, files]
    for found in users:
        for key, text in found.names.items():
            names.setdefault(key, [text, 0])[1] += 1
    listed = sorted(({"name": text, "files": count,
                      "definitions": sum(key in found.own for found in definitions)}
                     for key, (text, count) in names.items()), key=lambda row: row["name"])
    rows = [_row(found) for found in users[offset:offset + limit]]
    end = offset + len(rows)
    shown = [{"path": path, "reason": reason} for path, reason in unread[:MAX_UNDECIDED]]
    return {
        "typedef": typedef, "files_read": files_read, "bytes_read": bytes_read,
        "skipped": skipped, "names_total": len(listed), "names": listed[:MAX_NAMES],
        "definitions_total": len(definitions),
        "definitions": [{"path": found.path, "sha256": found.sha256,
                         "names": sorted(found.own.values())}
                        for found in definitions[:MAX_DEFINITIONS]],
        "total_files": len(users), "offset": offset, "limit": limit, "returned": len(rows),
        "next_offset": end if end < len(users) else None, "rows": rows,
        "undecided": {"total": len(unread), "returned": len(shown), "rows": shown},
    }


def _finish(result, reason, message, code):
    result.update(reason=reason, message=message, values=[],
                  status="error" if code == refindex.EXIT_ERROR else "refused")
    return result, code


def find_typedef_users(command, folder, typedef, offset=0, limit=DEFAULT_LIMIT):
    """Run `find-typedef-users` over `folder`."""
    result = new_users_result(command, folder)
    plain = folder.rstrip("/") or folder[:1]  # a trailing slash would follow a symlink
    try:
        is_folder = stat.S_ISDIR(os.lstat(plain).st_mode)
    except OSError:
        is_folder = False
    if not is_folder:
        return _finish(result, "path-not-directory",
                       "FOLDER is not a directory (a symlink is refused)", refindex.EXIT_ERROR)
    try:
        result["typedef_users"] = _users(plain, typedef, offset, limit)
    except _Refused as refused:
        return _finish(result, refused.reason, refused.message, refindex.EXIT_REFUSED)
    result["status"] = "read"
    result["message"] = "users listed as stored; see undecided and limits"
    return result, refindex.EXIT_OK
