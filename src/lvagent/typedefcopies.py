"""`find-typedef-copies`: places that hold a typedef's items or fields without a link (slice 38).

Contract: docs/product/cli.md, reading slice 38; rule:
docs/research/0337-reading-slice38-measurements.md. Every file is opened for reading only. One bad
file never stops the search: it is listed in `undecided`.
"""
import hashlib
import os
import stat

from lvagent import (classdata, family, heapnames, heappane, heapread, heapvalues, refindex,
                     rsrcread, typedefusers, typelist, xmlread)

ENUMS, CLUSTER = (0x15, 0x16, 0x17), 0x50
MATCHES = ("same", "reordered", "holds", "part", "shares")
HEAPS = ("FPHb", "BDHb")
PLACE_CLASSES, LINK_CLASS = ("SL__fPDCO", "SL__bDConstDCO"), "SL__typeDef"
DEFAULT_LIMIT, MAX_LIMIT = typedefusers.DEFAULT_LIMIT, typedefusers.MAX_LIMIT
MAX_NAMES = MAX_COMPARED = 32
MAX_SHOWN = typedefusers.MAX_UNDECIDED
PAGE_NAME_BYTES = heapvalues.NAMED_PAGE_BYTES
LIMITS = (
    "No LabVIEW was run. A row is a candidate with equal names, not proof that the place belongs "
    "to the typedef. A place is a stored enum or cluster type, not a typedef, of a panel control, "
    "a diagram constant or class private data. A row is one stored type and shows its first "
    "object: other controls and constants of the same file that share the type are not named. "
    "unplaced counts matching types that are no place, not listed: wire types (subVI terminals), "
    "so a VI reached only so is missing; types inside an instance of FILE or of another typedef; "
    "types of class data that no object uses; types of an object whose TypeID does not resolve. "
    "Not found: a numeric constant that counts the items; VIs embedded in a file (VINS blocks), "
    "which are not read and not counted; ring items (only in OF__buf), which are not compared; a "
    "place with one shared name; a .ctl private to a .lvclass cannot be FILE; names in strings, "
    "archives (.llb, .lvlibp, .zip), other file types (such as .xctl) and files outside FOLDER. "
    "A common inner cluster (an error cluster, say) would "
    "match every like one. What LabVIEW does, also after a change of the typedef, is unverified.")

_Refused = typedefusers._Refused


def new_copies_result(command, path=None):
    """The `find-typedef-users` envelope with `typedef_copies` in place of `typedef_users`."""
    result = {("typedef_copies" if key == "typedef_users" else key): value
              for key, value in typedefusers.new_users_result(command, path).items()}
    result["limits"] = LIMITS
    return result


def _shape(parsed, index, code, labels):
    """`(kind, names, codes)` of the enum or cluster descriptor `index` of type `code` (the nested
    one of a typedef), None for another type. A name is bytes, or None for an unnamed element.
    `labels` keeps what was read of an element."""
    if code in ENUMS:
        kind, _flags, payload = heapvalues._descriptor(parsed, index)
        if kind == typelist.TYPEDEF:
            payload = heapvalues._nested_payload(payload)
        names = heapvalues._enum_names(payload)
        if names is None:
            raise typelist.Malformed(f"descriptor {index}: the enum items do not fit")
        return "enum", names, [None] * len(names)
    if code != CLUSTER:
        return None
    children = classdata._describe(parsed, index)["children"]
    for child in children:
        if child >= index:
            raise typelist.Malformed(f"descriptor {index}: element {child} is not lower")
        if child not in labels:
            label = parsed.label(child)
            kind, _flags, payload = heapvalues._descriptor(parsed, child)
            if kind == typelist.TYPEDEF:
                inner = heapvalues._typedef(payload)[1]
                kind = kind if inner is None else inner
            labels[child] = (None if label is typelist.UNREAD else label), kind
    return ("cluster", [labels[child][0] for child in children],
            [labels[child][1] for child in children])


class _Level:
    def __init__(self, kind, depth, names, codes):
        self.kind, self.depth, self.names = kind, depth, names
        self.stored = [name for name in names if name is not None]
        self.wanted = set(self.stored)
        self.codes = {}
        for name, code in zip(names, codes):
            self.codes.setdefault(name, code)


def _levels(parsed, roots):
    """The compared levels of the typedefs `roots`, depth first, equal (kind, names) once."""
    levels, keys, seen, labels = [], set(), set(), {}
    stack = [(root, 0) for root in reversed(roots)]
    while stack:
        index, depth = stack.pop()
        if index in seen:
            continue
        seen.add(index)
        described = classdata._describe(parsed, index)
        shape = _shape(parsed, index, described["code"], labels)
        if shape is not None:
            level = _Level(shape[0], depth, shape[1], shape[2])
            key = level.kind, tuple(level.names)
            if len(level.wanted) >= 2 and key not in keys:
                keys.add(key)
                levels.append(level)
        children = described["children"] or ()
        stack.extend((child, depth + 1) for child in reversed(children))
    return levels


def _best(shape, levels):
    """`(match, level, shared, types_differ)` of the best level for a place, or None."""
    kind, names, codes = shape
    stored = [name for name in names if name is not None]
    present = set(stored)
    best = None
    for order, level in enumerate(levels):
        if level.kind != kind:
            continue
        common = present & level.wanted
        if len(common) < 2:
            continue
        extra = bool(present - level.wanted)
        if len(common) < len(level.wanted):
            match = "shares" if extra else "part"
        elif extra or len(names) > len(level.names):
            match = "holds"
        else:
            match = "same" if stored == level.stored else "reordered"
        key = -len(common), MATCHES.index(match), level.depth, order
        if best is None or key < best[0]:
            own = {}
            for name, code in zip(names, codes):
                own.setdefault(name, code)
            differ = sum(own[name] != level.codes[name] for name in common)
            best = key, (match, level, len(common), differ)
    return None if best is None else best[1]


def _heap_places(h, count, shift, top, heap):
    """`{flat index: (heap, entry of the object)}` of the places of one decompressed heap."""
    places, stack = {}, []  # stack: (entry, at or under a DCO, at or under a typedef object)
    for index, _start, _end, _depth, scope, tag, _form, name, _size, pairs, body in heapread.walk(h):
        if scope == "close":
            stack.pop()
            continue
        if name == "OF__typeDesc" and stack:
            at, placed, linked = stack[-1]
            typeid = heappane._int(body, 8)
            if placed and not linked and typeid is not None:
                flat = typelist.resolve_typeid(typeid, count, shift, top)["flat_index"]
                if flat is not None:
                    places.setdefault(flat, (heap, at))
        if scope == "open":
            value = heappane._last(pairs, heappane.CLASS)
            cls = None if value is None else heapnames.class_name(tag, value)
            _at, placed, linked = stack[-1] if stack else (None, False, False)
            stack.append((index, placed or cls in PLACE_CLASSES, linked or cls == LINK_CLASS))
    return places


def _places(raw, blocks, parsed, found):
    """`(places, every heap was read)`; `FPHb` first, a heap that fails is a reason of the file."""
    _, payload = heapread.select_block(raw, blocks, "DTHP")
    count, shift, _trailing = typelist.parse_dthp(payload)
    present = [heap for heap in HEAPS if any(block["type"] == heap for block in blocks)]
    if not present:
        raise rsrcread.Refusal("heap-block-missing", "no FPHb or BDHb block in the file")
    places, whole = {}, True
    for heap in present:
        try:
            _, payload = heapread.select_block(raw, blocks, heap)
            h, _declared = heapread.decompress(payload, heap)
            for flat, at in _heap_places(h, count, shift, parsed.top, heap).items():
                places.setdefault(flat, at)
        except (heapread.Stop, rsrcread.Refusal) as failed:
            found.reasons.add(failed.reason)
            whole = False
    return places, whole


class _Search:
    def __init__(self, levels):
        self.levels, self.rows, self.uncompared, self.unplaced = levels, [], [], 0

    def resource(self, raw, place, found):
        """Compare the type list of one resource: a file, or the inner one of class data."""
        _, blocks = rsrcread.parse(raw)
        parsed = typedefusers._typedefs(raw, blocks, found)[0]
        labels, candidates, unnamed = {}, {}, {}
        for index in range(parsed.flat_count):
            code = heapvalues._descriptor(parsed, index)[0]
            shape = _shape(parsed, index, code, labels)
            if shape is None:
                continue
            if shape[0] == "cluster" and None in shape[1]:
                unnamed[index] = len(shape[1])
            best = _best(shape, self.levels)
            if best is not None:
                candidates[index] = shape, best
        if not candidates and not unnamed:
            return
        places, whole = _places(raw, blocks, parsed, found)
        if whole:
            self.unplaced += sum(index not in places for index in candidates)
        for flat, (heap, entry) in places.items():
            if flat in unnamed:
                self.uncompared.append({"path": found.path, "place": place, "flat_index": flat,
                                        "fields": unnamed[flat]})
            if flat not in candidates:
                continue
            (_kind, names, _codes), (match, level, shared, differ) = candidates[flat]
            label = parsed.label(flat)
            self.rows.append({
                "path": found.path, "sha256": found.sha256, "place": place, "match": match,
                "level": level.depth, "shared": shared, "of": len(level.wanted),
                "count": len(names), "types_differ": differ, "names": _items(names),
                "label": None if label is None or label is typelist.UNREAD
                else heapvalues._text_item(label),
                "flat_index": flat, "heap": heap if place == "type-list" else None,
                "heap_entry": entry if place == "type-list" else None})


def _items(names):
    return [None if name is None else heapvalues._text_item(name) for name in names[:MAX_NAMES]]


def _class_data(data, filename, search, found):
    result = xmlread.new_result("find-typedef-copies", filename)
    root, refused = xmlread.parse_xml_bytes(result, data)
    if refused:
        found.reasons.add(refused[0]["reason"])
        return
    stored = classdata.stored_control(root)
    if stored is not None:
        search.resource(stored[3], "class-data", found)


def _search(folder, definition_id, search):
    """`(files read, bytes read, skipped, undecided)` of `folder`."""
    listed, unread, skipped = typedefusers._walk(folder)
    total = 0
    for relative, path in listed:
        found = typedefusers._File(relative)
        folded = refindex.fold(relative)
        try:
            data = typedefusers._read(path)
            total += len(data)
            if total > typedefusers.MAX_TOTAL:
                raise _Refused("total-too-large",
                               f"the LabVIEW files are over {typedefusers.MAX_TOTAL} bytes")
            found.sha256 = hashlib.sha256(data).hexdigest()
            st = os.lstat(path)
            if (st.st_dev, st.st_ino) != definition_id:
                if folded.endswith(typedefusers.RSRC_SUFFIXES):
                    search.resource(data, "type-list", found)
                elif folded.endswith(".lvclass"):
                    _class_data(data, relative.rsplit("/", 1)[-1], search, found)
        except rsrcread.Refusal as refusal:
            found.reasons.add(refusal.reason)
        except typelist.Malformed:
            found.reasons.add("type-list-malformed")
        except _Refused:
            raise
        except Exception:  # the file is named as unread, the search goes on
            found.reasons.add("internal")
        unread.extend((relative, reason) for reason in found.reasons)
    unread.sort(key=lambda row: (os.fsencode(row[0]), row[1]))
    return len(listed), total, skipped, unread


def _definition(path, data):
    """The levels of the typedefs of the file's name in the definition bytes `data`."""
    name = os.path.basename(path)
    found = typedefusers._File(name)
    try:
        _, blocks = rsrcread.parse(data)
        parsed, typedefs = typedefusers._typedefs(data, blocks, found)
        roots = [index for index, parts in typedefs
                 if parts and refindex.fold(parts[-1]) == refindex.fold(name)]
        if found.reasons:
            raise _Refused(min(found.reasons), "a TypeDef of FILE cannot be read")
        if not roots:
            raise _Refused("definition-not-typedef",
                           f"the type list of FILE has no TypeDef named {name!r}")
        levels = _levels(parsed, roots)
    except rsrcread.Refusal as refusal:
        raise _Refused(refusal.reason, refusal.message)
    except typelist.Malformed as exc:
        raise _Refused("type-list-malformed", str(exc))
    if not levels:
        raise _Refused("definition-nothing-to-compare",
                       "FILE has no enum or cluster with 2 or more different stored names")
    return levels


def _page(rows, offset, limit):
    page, size = [], 0
    for row in rows[offset:offset + limit]:
        items = [*row["names"], row["label"]]
        size += sum(item["length"] for item in items if item is not None)
        if page and size > PAGE_NAME_BYTES:
            break
        page.append(row)
    return page


def _capped(rows):
    shown = rows[:MAX_SHOWN]
    return {"total": len(rows), "returned": len(shown), "rows": shown}


def _copies(folder, path, digest, levels, definition_id, offset, limit):
    search = _Search(levels)
    files_read, bytes_read, skipped, unread = _search(folder, definition_id, search)
    rows = sorted(search.rows, key=lambda row: (MATCHES.index(row["match"]), row["level"],
                                                os.fsencode(row["path"]), row["flat_index"]))
    page = _page(rows, offset, limit)
    end = offset + len(page)
    search.uncompared.sort(key=lambda row: (os.fsencode(row["path"]), row["flat_index"]))
    return {
        "definition": {"path": path, "sha256": digest, "name": os.path.basename(path)},
        "compared_total": len(levels),
        "compared": [{"kind": level.kind, "level": level.depth, "count": len(level.names),
                      "names": _items(level.names)} for level in levels[:MAX_COMPARED]],
        "files_read": files_read, "bytes_read": bytes_read, "skipped": skipped,
        "matches": {match: sum(row["match"] == match for row in rows) for match in MATCHES},
        "unplaced": search.unplaced, "total_rows": len(rows), "offset": offset, "limit": limit,
        "returned": len(page), "next_offset": end if end < len(rows) else None, "rows": page,
        "uncompared": _capped(search.uncompared),
        "undecided": _capped([{"path": name, "reason": reason} for name, reason in unread]),
    }


def find_typedef_copies(command, folder, definition, expect_sha256, offset=0,
                        limit=DEFAULT_LIMIT):
    """Run `find-typedef-copies` over `folder` for the typedef file `definition`."""
    result = new_copies_result(command, folder)
    plain = folder.rstrip("/") or folder[:1]  # a trailing slash would follow a symlink

    def stopped(reason, message, code=refindex.EXIT_REFUSED):
        return typedefusers._finish(result, reason, message, code)

    try:
        is_folder = stat.S_ISDIR(os.lstat(plain).st_mode)
    except OSError:
        is_folder = False
    if not is_folder:
        return stopped("path-not-directory", "FOLDER is not a directory (a symlink is refused)",
                       refindex.EXIT_ERROR)
    try:
        st = os.lstat(definition)
    except OSError:
        st = None
    if st is None or not stat.S_ISREG(st.st_mode):
        return stopped("path-not-regular-file",
                       "FILE is not a regular file (symlinks and directories are refused)",
                       refindex.EXIT_ERROR)
    try:
        data = typedefusers._read(definition)
    except rsrcread.Refusal as refusal:
        return stopped(refusal.reason, refusal.message)
    if not data.startswith(family.RSRC_MAGIC):
        return stopped("unsupported-family", "FILE is not an RSRC file",
                       xmlread.EXIT_UNSUPPORTED)
    digest = hashlib.sha256(data).hexdigest()
    if digest != expect_sha256.lower():
        return stopped("original-hash", f"file sha256 {digest} != expected {expect_sha256}")
    try:
        levels = _definition(definition, data)
        result["typedef_copies"] = _copies(plain, definition, digest, levels,
                                           (st.st_dev, st.st_ino), offset, limit)
    except _Refused as refused:
        return stopped(refused.reason, refused.message)
    result["status"] = "read"
    result["message"] = ("rows are candidates with equal names, not proof; see unplaced, "
                         "undecided and limits")
    return result, refindex.EXIT_OK
