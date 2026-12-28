"""`find-needed-files`: the files that a project, library, class or VI needs, directly and through
other files, from the paths they store.

Contracts: docs/research/0337-reading-slice37-measurements.md; embedded VIs
0340-reading-slice41-measurements.md; VITS and HLPP paths 0342-vits-hlpp-measurements.md (it
applies where it differs from 0340). The decoders are those of the other readers; this module walks
and resolves. Files are opened for reading only.
"""
import functools
import hashlib
import os
import re
import stat
import struct

from lvagent import classdata, linkinfo, refindex, rsrcread, typedefusers, xmlread

SUFFIXES = typedefusers.RSRC_SUFFIXES + typedefusers.XML_SUFFIXES
# a stored path may continue into such a file: the file itself is what is needed
CONTAINERS = typedefusers.RSRC_SUFFIXES + (".lvclass", ".lvlib")
TYPES_NOT_READ = (".xctl", ".xnode", ".lvlibp", ".llb")
CONDITIONAL_IDENTS = ("H2CC", "V2CC")
STATES = ("missing", "undecided", "in tree", "LabVIEW")
MAX_FILES, MAX_TOTAL = refindex.MAX_FILES, refindex.MAX_TOTAL
MAX_ENTRIES = typedefusers.MAX_ENTRIES
MAX_ROWS = 10000
DEFAULT_LIMIT, MAX_LIMIT = typedefusers.DEFAULT_LIMIT, typedefusers.MAX_LIMIT
MAX_SHOWN = typedefusers.MAX_UNDECIDED
_DRIVE = re.compile(r"[A-Za-z]:\Z")
# VINS section 0: u32 1, then the instance name in a 256-byte Pascal string
_VINS_HEAD, _VINS_ONE = 260, b"\x00\x00\x00\x01"
_PATH_CODE, _TYPEDEF_CODE = 0x32, 0xF1
MAX_TAG_NAME = 200
LIMITS = (
    "No LabVIEW was run. Only stored references are followed: item URLs, the parent class and "
    "containing library of .lvproj, .lvlib and .lvclass files and the link records of .vi, .vim, "
    ".vit, .ctl and .ctt files. Of these five kinds, and of a VI embedded in one (block VINS), the "
    "paths that are the whole value of a VITS tag and the help path (HLPP) are listed too, never "
    "followed; that LabVIEW needs such a file is not verified. The LabVIEW installation behind "
    "`LabVIEW` rows is not checked. Not read: a VINS block inside an embedded VI, paths in class "
    "private data, paths inside other VITS values (such as icon editor data), links with a name "
    "and no path, output paths of build specifications, friends. Each file is read once with no "
    "snapshot across files: a later change shows as a hash mismatch in the next command. For what "
    "names a file, use find-declared-references.")

_Refused = typedefusers._Refused


def _is_token(part):
    return len(part) > 2 and part.startswith("<") and part.endswith(">")


def _at_locator(chain, leaf):
    """The `read-xml-values` command of the element `chain` = `(parent chain, step)`."""
    steps = []
    while chain:
        chain, step = chain
        steps.append(step)
    return {"command": "read-xml-values", "locator": "/" + "/".join(reversed(steps)) + leaf}


# A reference is `(kind, value, stored, how)`: kind "LabVIEW" (value: the path), "undecided"
# (value: the reason) or "path" (value: the parts, None for one step up); `how()` gives the command
# that shows it, built only for a row so that a deeply nested file stays cheap.

def _url(url, how):
    parts = url.split("/")
    if _is_token(parts[0]):
        return "LabVIEW", url, url, how
    if parts[0] == "" and len(parts) > 1 and _is_token(parts[1]):
        return "LabVIEW", url[1:], url, how
    if parts[0] == "" or _DRIVE.match(parts[0]):
        return "undecided", "absolute path of the saving computer", url, how
    if parts[0] != "..":
        return "undecided", "no leading parent step", url, how
    return "path", [None if p == ".." else p for p in parts if p not in ("", ".")], url, how


def _link(ptype, parts, how):
    stored = "/".join(parts)
    if ptype == 2:
        return "undecided", "not a path", stored, how
    if _is_token(parts[0]):
        return "LabVIEW", stored, stored, how
    if ptype != 1:
        return "undecided", "absolute path of the saving computer", stored, how
    if parts[0] != "":
        return "undecided", "no leading parent step", stored, how
    return "path", [p or None for p in parts], stored, how


class _Facts:
    def __init__(self):
        self.refs, self.kinds = [], set()
        self.friends = self.builds = self.no_path = 0


def _entries(raw, blocks, facts):
    """The linker entries of the RSRC bytes `raw`, in the order of `read-link-entries`."""
    major = linkinfo._save_major(raw, blocks)
    for block in blocks:
        if block["type"] not in linkinfo.BLOCKS:
            continue
        payload = raw[block["offset"]:block["offset"] + block["length"]]
        _ident, _count, entries, unparsed, other = linkinfo.decode_block(payload, major)
        if unparsed or other:  # `other`: PTH1 and PTH2 paths, counted and not decoded
            facts.kinds.add("link-path-unparsed")
        yield from entries


def _payload(data, block):
    return data[block["offset"]:block["offset"] + block["length"]]


def _links(data, blocks, facts, where=None, instance=None):
    """The link records; `where` describes the embedded VI that `data` is, None for a file."""
    for at, (_start, _length, ident, _n, paths) in enumerate(_entries(data, blocks, facts)):
        if where and ident == "IVOV" and [(p, parts) for _, p, parts in paths] == [(1, [""])]:
            continue  # the link of an instance to its host
        used = [(ptype, parts) for _, ptype, parts in paths if ptype == 2 or any(parts)]
        if not used:
            if ident in CONDITIONAL_IDENTS:
                facts.no_path += 1
            else:
                facts.kinds.add("link-without-path")
        if where:
            how = functools.partial(dict, embedded_vi=where, entry=at)
        else:
            how = functools.partial(dict, command="read-link-entries", offset=at)
        for ptype, parts in used:
            if ptype == 1 and parts == [instance]:  # the embedded VI that was read
                continue
            if where and ptype == 1 and not _is_token(parts[0]):
                facts.refs.append(("undecided", "relative path in an embedded VI",
                                   "/".join(parts), how))
            else:
                facts.refs.append(_link(ptype, parts, how))


def _has_path(value):
    """Whether the type list of the flattened variant `value` names a path or a typedef; None when
    the list cannot be walked."""
    if len(value) < 8:
        return None
    pos, found = 8, False
    for _ in range(struct.unpack_from(">I", value, 4)[0]):
        if pos + 4 > len(value):
            return None
        length = struct.unpack_from(">H", value, pos)[0]
        if length < 4 or pos + length > len(value):
            return None
        found = found or value[pos + 3] in (_PATH_CODE, _TYPEDEF_CODE)
        pos += length
    return found


def _whole_path(span):
    """`(type, components)` when `span` is exactly one flattened path, else None."""
    got = linkinfo._path_at(span, 0) if span[:4] == b"PTH0" else None
    return got[:2] if got and got[2] == len(span) else None


def _tag_path(value):
    """`((type, components), offset of PTH0)` of a path tag, None for any other form."""
    if struct.unpack_from(">I", value, 4)[0] != 1 or value[11] != _PATH_CODE:
        return None
    at = 8 + struct.unpack_from(">H", value, 8)[0] + 4  # after value count 1 and type index 0
    if value[at - 4:at] != b"\x00\x01\x00\x00" or value[-4:] != bytes(4) or len(value) < at + 4:
        return None
    path = _whole_path(value[at:-4])
    return None if path is None else (path, at)


def _tags(payload):
    """`[(name, offset, value)]` of a VITS payload, None when it does not fit the framing."""
    def block():
        nonlocal pos
        if pos + 4 > len(payload):
            return None
        start, pos = pos + 4, pos + 4 + struct.unpack_from(">I", payload, pos)[0]
        return None if pos > len(payload) else (start, payload[start:pos])

    if len(payload) < 4:
        return None
    pos, found = 4, []
    for _ in range(struct.unpack_from(">I", payload)[0]):
        name, value = block(), None
        if name is not None:
            value = block()
        if value is None:
            return None
        found.append((name[1], *value))
    return found if pos == len(payload) else None


def _stored_path(path, how, facts):
    """List the path of a tag or of the help block; it is never resolved."""
    ptype, parts = path
    if not any(parts):
        return
    stored = "/".join(parts)
    if _is_token(parts[0]):
        facts.refs.append(("LabVIEW", stored, stored, how))
    else:
        reason = ("relative path in a tag or help path" if ptype == 1
                  else "absolute path of the saving computer")
        facts.refs.append(("undecided", reason, stored, how))


def _tag_and_help_paths(data, blocks, facts, where=None):
    inside = {"embedded_vi": where} if where else {}
    for block in blocks:
        if block["type"] != "VITS":
            continue
        found = _tags(_payload(data, block))
        if found is None:
            facts.kinds.add("vits-unread")
            continue
        for name, start, value in found:
            has_path = _has_path(value)
            if has_path is False:
                continue
            tag = _tag_path(value) if has_path else None
            if tag is None:
                facts.kinds.add("vits-unread")
                continue
            path, at = tag
            how = functools.partial(
                dict, **inside, block="VITS",
                tag=name.decode("utf-8", "replace")[:MAX_TAG_NAME],
                byte_offset=block["offset"] + start + at)
            _stored_path(path, how, facts)
    for block in blocks:
        if block["type"] != "HLPP":
            continue
        path = _whole_path(_payload(data, block))
        if path is None:
            facts.kinds.add("help-path-unread")
            continue
        how = functools.partial(dict, **inside, block="HLPP", byte_offset=block["offset"])
        _stored_path(path, how, facts)


def _embedded(data, blocks):
    """`(instance name, facts)` of the VI in the VINS blocks, None when they are not read."""
    vins = sorted((b for b in blocks if b["type"] == "VINS"), key=lambda b: b["id"])
    if [b["id"] for b in vins] != [0, 1]:
        return None
    head, inner = (_payload(data, b) for b in vins)
    size = head[4] if len(head) == _VINS_HEAD else 0
    if not size or head[:4] != _VINS_ONE or any(head[5 + size:]):
        return None
    name = head[5:5 + size].decode("utf-8", "replace")
    where = {"name": name, "offset": vins[1]["offset"], "length": len(inner),
             "sha256": hashlib.sha256(inner).hexdigest()}
    facts = _Facts()  # apart, so that a failure leaves the host's references as they are
    try:
        _, inner_blocks = rsrcread.parse(inner)
        _links(inner, inner_blocks, facts, where=where)
        _tag_and_help_paths(inner, inner_blocks, facts, where=where)
    except Exception:
        return None
    if any(b["type"] == "VINS" for b in inner_blocks):  # depth 1
        facts.kinds.add("embedded-vi")
    return name, facts


def _binary(data, facts):
    _, blocks = rsrcread.parse(data)
    instance, inside = None, None
    if any(block["type"] == "VINS" for block in blocks):
        got = _embedded(data, blocks)
        if got is None:
            facts.kinds.add("embedded-vi")
        else:
            instance, inside = got
    _links(data, blocks, facts, instance=instance)
    _tag_and_help_paths(data, blocks, facts)
    if inside:
        facts.refs += inside.refs
        facts.kinds |= inside.kinds
        facts.no_path += inside.no_path


def _private_data(root, facts):
    """Name a class whose private data control stores paths of its own."""
    try:
        stored = classdata.stored_control(root)
        if stored is None:
            return
        inner = stored[3]
        _, blocks = rsrcread.parse(inner)
        if any(block["type"] == "VINS" for block in blocks):
            facts.kinds.add("embedded-vi")
        for *_, paths in _entries(inner, blocks, facts):
            if any(any(parts) for _, _, parts in paths):
                facts.kinds.add("private-data-paths")
            elif all(parts != [""] for _, _, parts in paths):  # [""] is the class file itself
                facts.kinds.add("link-without-path")
    except rsrcread.Refusal:
        facts.kinds.add("private-data-unread")


def _xml(data, filename, facts):
    result = xmlread.new_result("find-needed-files", filename)
    root, refused = xmlread.parse_xml_bytes(result, data)
    if refused:
        raise rsrcread.Refusal(refused[0]["reason"], refused[0]["message"])
    stack = [(root, (None, root.tag), 0)]
    while stack:  # document order
        node, chain, depth = stack.pop()
        url = node.get("URL")
        if node.tag == "Item":
            kind = node.get("Type", "")
            if kind == "Build":
                facts.builds += 1
                continue
            if kind.startswith("Friended"):
                facts.friends += 1
                continue
            if kind == "Folder":
                if url is not None:
                    facts.kinds.add("folder-url")
            elif url and not (kind == "Class Private Data" and "/" not in url):
                facts.refs.append(_url(url, functools.partial(_at_locator, chain, "/@URL")))
        elif (depth == 1 and node.tag == "Property" and node.text
              and node.get("Name") == "NI.Lib.ContainingLibPath"):
            facts.refs.append(_url(node.text, functools.partial(_at_locator, chain, "/text()")))
        elif (depth == 1 and node.tag == "Property" and node.text
              and node.get("Name") == "NI.LVClass.ParentClassLinkInfo"):
            facts.kinds.add("parent-class-link")
        counts, children = {}, []
        for child in node:
            counts[child.tag] = counts.get(child.tag, 0) + 1
            children.append((child, (chain, f"{child.tag}[{counts[child.tag]}]"), depth + 1))
        stack.extend(reversed(children))
    if refindex.fold(filename).endswith(".lvclass"):
        _private_data(root, facts)


def _facts(data, path):
    facts = _Facts()
    filename = path.rsplit("/", 1)[-1]
    if refindex.fold(filename).endswith(typedefusers.XML_SUFFIXES):
        _xml(data, filename, facts)
    else:
        _binary(data, facts)
    return facts


class _Tree:
    """Stored paths against the folders under ROOT; only folders on a path are listed, once."""

    def __init__(self, root):
        self.root, self.listed, self.entries = root, {}, 0

    def listing(self, parts):
        """`({name: kind}, {folded name: names})` of a folder, None when it cannot be listed."""
        key = "/".join(parts)
        if key in self.listed:
            return self.listed[key]
        names, folded = {}, {}
        try:
            with os.scandir(os.path.join(self.root, key) if key else self.root) as listing:
                for entry in listing:
                    self.entries += 1
                    if self.entries > MAX_ENTRIES:
                        raise _Refused("too-many-entries", f"over {MAX_ENTRIES} directory entries")
                    names[entry.name] = ("link" if entry.is_symlink() else
                                         "dir" if entry.is_dir(follow_symlinks=False) else
                                         "file" if entry.is_file(follow_symlinks=False) else
                                         "other")
                    folded.setdefault(refindex.fold(entry.name), []).append(entry.name)
            self.listed[key] = names, folded
        except OSError:
            self.listed[key] = None
        return self.listed[key]

    def resolve(self, source, steps, stored):
        """`(state, reason, path, case differs)` of the `steps` stored in the file `source`."""
        def undecided(reason):
            return "undecided", reason, stored, False

        wanted = source.split("/")  # the first step up removes the file name
        for step in steps:
            if step is not None:
                wanted.append(step)
            elif wanted:
                wanted.pop()
            else:
                return undecided("outside the root")
        disk, differs = [], False
        for i, name in enumerate(wanted):
            listing = self.listing(disk)
            if listing is None:
                return undecided("unreadable folder")
            names, folded = listing
            if name not in names:
                same = folded.get(refindex.fold(name), [])
                if not same:
                    return "missing", None, "/".join(disk + wanted[i:]), False
                if len(same) > 1:
                    return undecided("several names differ only in case")
                name, differs = same[0], True
            disk.append(name)
            kind = names[name]
            if kind == "dir":
                continue
            if kind == "link":
                return undecided("symbolic link")
            if kind != "file":
                return undecided("not a regular file")
            if i + 1 < len(wanted) and not refindex.fold(name).endswith(CONTAINERS):
                return undecided("inside an archive")
            return "in tree", None, "/".join(disk), differs
        return undecided("a folder, not a file")


def _capped(rows):
    shown = rows[:MAX_SHOWN]
    return {"total": len(rows), "returned": len(shown), "rows": shown}


def _walk(root, subject, offset, limit):
    tree = _Tree(root)
    rows, not_decoded, not_read = {}, {}, {}
    files_read = bytes_read = friends = builds = no_path = 0
    subject_sha = None
    level, distance = [(subject, None)], 0
    while level:
        found = []
        for path, row in sorted(level, key=lambda item: os.fsencode(item[0])):
            if files_read >= MAX_FILES:
                raise _Refused("too-many-files", f"over {MAX_FILES} files")
            try:
                data = typedefusers._read(os.path.join(root, path))
                files_read += 1
                bytes_read += len(data)
                if bytes_read > MAX_TOTAL:
                    raise _Refused("total-too-large", f"the files are over {MAX_TOTAL} bytes")
                sha256 = hashlib.sha256(data).hexdigest()
                if row is None:
                    subject_sha = sha256
                else:
                    row["sha256"] = sha256
                facts = _facts(data, path)
            except rsrcread.Refusal as refusal:
                if row is None:
                    raise _Refused(refusal.reason, refusal.message)
                not_read[path] = refusal.reason
                continue
            except _Refused:
                raise
            except Exception:  # the file is named as unread, the search goes on
                if row is None:
                    raise _Refused("internal", "the subject could not be decoded")
                not_read[path] = "internal"
                continue
            friends, builds = friends + facts.friends, builds + facts.builds
            no_path += facts.no_path
            if facts.kinds:
                not_decoded.setdefault(path, set()).update(facts.kinds)
            for kind, value, stored, how in facts.refs:
                reason, differs = None, False
                if kind == "path":
                    state, reason, target, differs = tree.resolve(path, value, stored)
                elif kind == "LabVIEW":
                    state, target = kind, value
                else:
                    state, reason, target = kind, value, stored
                if state in ("in tree", "missing") and target in (path, subject):
                    continue
                key = state, refindex.fold(target) if state == "LabVIEW" else target
                need = rows.get(key)
                if need is None:
                    need = rows[key] = {
                        "path": target, "state": state, "reason": reason,
                        "distance": distance + 1, "sha256": None,
                        "needed_by": {"path": path, "sha256": sha256, **how()},
                        "needed_by_total": set(), "stored": stored, "case_differs": False}
                    if len(rows) > MAX_ROWS:
                        raise _Refused("too-many-rows", f"over {MAX_ROWS} needed files")
                    if state == "in tree":
                        folded = refindex.fold(target)
                        if folded.endswith(SUFFIXES):
                            found.append((target, need))
                        elif folded.endswith(TYPES_NOT_READ):
                            not_decoded.setdefault(target, set()).add("type-not-read")
                elif state == "LabVIEW":
                    need["path"] = min(need["path"], target, key=os.fsencode)
                need["case_differs"] = need["case_differs"] or differs
                need["needed_by_total"].add(path)
        level, distance = found, distance + 1

    ordered = sorted(rows.values(), key=lambda r: (
        STATES.index(r["state"]), r["distance"], os.fsencode(r["path"])))
    counts = {state: {"total": 0, "direct": 0} for state in STATES}
    for need in ordered:
        need["needed_by_total"] = len(need["needed_by_total"])
        counts[need["state"]]["total"] += 1
        counts[need["state"]]["direct"] += need["distance"] == 1
    shown = ordered[offset:offset + limit]
    end = offset + len(shown)
    return {
        "subject": {"path": subject, "sha256": subject_sha},
        "complete": not not_decoded and not not_read,
        "files_read": files_read, "bytes_read": bytes_read, "counts": counts,
        "total_rows": len(ordered), "offset": offset, "limit": limit, "returned": len(shown),
        "next_offset": end if end < len(ordered) else None, "rows": shown,
        "not_decoded": _capped([{"path": path, "kinds": sorted(not_decoded[path])}
                                for path in sorted(not_decoded, key=os.fsencode)]),
        "not_read": _capped([{"path": path, "reason": not_read[path]}
                             for path in sorted(not_read, key=os.fsencode)]),
        "not_followed": {"friends": friends, "build_specifications": builds,
                         "links_without_path": no_path},
    }


def new_needed_result(command, path=None):
    """The `find-typedef-users` envelope with `needed_files` in place of `typedef_users`."""
    result = {("needed_files" if key == "typedef_users" else key): value
              for key, value in typedefusers.new_users_result(command, path).items()}
    result["limits"] = LIMITS
    return result


def _is_regular(root, parts):
    """Whether `parts` under `root` lead to a regular file through real folders only."""
    path = root
    for i, part in enumerate(parts):
        path = os.path.join(path, part)
        try:
            mode = os.lstat(path).st_mode
        except (OSError, ValueError):
            return False
        is_kind = stat.S_ISREG if i + 1 == len(parts) else stat.S_ISDIR
        if not part or not is_kind(mode):
            return False
    return bool(parts)


def find_needed_files(command, folder, subject, offset=0, limit=DEFAULT_LIMIT):
    """Run `find-needed-files` for `subject`, a path relative to `folder`."""
    result = new_needed_result(command, folder)

    def refuse(reason, message, code):
        return typedefusers._finish(result, reason, message, code)

    parts = [part for part in subject.split("/") if part != "."]
    if subject.startswith("/") or ".." in parts:
        return refuse("usage", "SUBJECT is a path relative to ROOT, without `..`",
                      refindex.EXIT_ERROR)
    plain = folder.rstrip("/") or folder[:1]  # a trailing slash would follow a symlink
    try:
        is_folder = stat.S_ISDIR(os.lstat(plain).st_mode)
    except OSError:
        is_folder = False
    if not is_folder:
        return refuse("path-not-directory", "ROOT is not a directory (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if not _is_regular(plain, parts):
        return refuse("path-not-regular-file",
                      "SUBJECT is not a regular file under ROOT (a symlink is refused)",
                      refindex.EXIT_ERROR)
    if not refindex.fold(parts[-1]).endswith(SUFFIXES):
        return refuse("unsupported-family", "SUBJECT must end " + " ".join(SUFFIXES),
                      refindex.EXIT_UNSUPPORTED)
    try:
        result["needed_files"] = _walk(plain, "/".join(parts), offset, limit)
    except _Refused as refused:
        return refuse(refused.reason, refused.message, refindex.EXIT_REFUSED)
    result["status"] = "read"
    result["message"] = "needed files listed as stored; see complete, not_read and limits"
    return result, refindex.EXIT_OK
