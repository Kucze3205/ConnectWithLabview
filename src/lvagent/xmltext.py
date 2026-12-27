"""Locate one XML element's text by its byte span, splice it, verify the result.

The document is never re-serialized: offsets come from `xml.parsers.expat`
byte indices of the input itself, and only the target text bytes are replaced.
"""
import xml.etree.ElementTree as ET
from xml.parsers import expat

from lvagent import family


class Refusal(Exception):
    """A failed precondition; `reason` is the documented reason code."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason
        self.message = message


class Document:
    """An ElementTree view of `data` with the byte span of every element."""

    def __init__(self, data):
        self.data = data
        self.encoding = None
        self._spans = {}
        parser = expat.ParserCreate()
        builder = ET.TreeBuilder()
        stack = []

        def start(tag, attrs):
            stack.append((builder.start(tag, attrs), parser.CurrentByteIndex))

        def end(tag):
            elem, start_index = stack.pop()
            builder.end(tag)
            self._spans[id(elem)] = (start_index, parser.CurrentByteIndex)

        def xml_decl(version, encoding, standalone):
            self.encoding = encoding

        parser.StartElementHandler = start
        parser.EndElementHandler = end
        parser.CharacterDataHandler = builder.data
        parser.XmlDeclHandler = xml_decl
        try:
            parser.Parse(data, True)
        except expat.ExpatError as exc:
            raise Refusal("not-well-formed", f"XML is not well-formed: {exc}") from None
        self.root = builder.close()

    def element_start(self, elem):
        """Byte offset of the `<` that opens `elem`."""
        return self._spans[id(elem)][0]

    def text_span(self, elem):
        """Byte span [start, end) between the start tag and the end tag, or None
        for an empty-element tag."""
        start, end = self._spans[id(elem)]
        close = _start_tag_end(self.data, start)
        if self.data[close - 2:close] == b"/>":
            return None
        return close, end

    def find(self, locator):
        try:
            return self.root.findall(locator)
        except (SyntaxError, KeyError, ValueError, TypeError) as exc:
            raise Refusal("locator-invalid",
                          f"locator is not a valid ElementTree path relative to the root: {exc}"
                          ) from None


def _start_tag_end(data, start):
    """Offset just past the `>` closing the start tag at `start`, skipping quoted values."""
    quote = None
    for i in range(start + 1, len(data)):
        c = data[i]
        if quote:
            if c == quote:
                quote = None
        elif c in b"\"'":
            quote = c
        elif c == ord(">"):
            return i + 1
    raise Refusal("not-well-formed", "unterminated start tag")


class Target:
    """The checked target: its text span, the root version declaration and the family's
    write contract (`spec`), which `verify` re-applies to the output."""

    def __init__(self, start, end, text, lvversion, spec=None):
        self.start, self.end, self.text, self.lvversion = start, end, text, lvversion
        self.spec = spec or family.WRITE_SPECS["lvproj"]


def check_root(doc, spec=None):
    """Root precondition of the family contract `spec` (default `.lvproj`): the root tag, its
    `Type` when the contract names one, and an `LVVersion` attribute."""
    spec = spec or family.WRITE_SPECS["lvproj"]
    if doc.encoding is not None and doc.encoding.lower() not in ("utf-8", "utf8"):
        raise Refusal("text-encoding-unsupported",
                      f"declared encoding {doc.encoding!r} is not UTF-8; byte splice refused")
    root = doc.root
    want_type = spec["root_type"]
    if root.tag != spec["root_tag"] or (want_type is not None and root.get("Type") != want_type):
        if want_type is None:
            raise Refusal("root-precondition",
                          f"root is <{root.tag}>, expected <{spec['root_tag']}>")
        raise Refusal("root-precondition",
                      f"root is <{root.tag} Type={root.get('Type')!r}>, "
                      f"expected <{spec['root_tag']} Type=\"{want_type}\">")
    lvversion = root.get("LVVersion")
    if lvversion is None:
        raise Refusal("unknown-save-version",
                      "root has no LVVersion declaration: limitation-unknown-save-version "
                      "(benchmark/writing/method.json matrix row limitation-unknown-save-version reason)")
    return lvversion


def find_property(data, locator, expect_text, spec=None):
    """Check every precondition of the family contract `spec` (default `.lvproj`) and return
    the Target. Raises Refusal."""
    spec = spec or family.WRITE_SPECS["lvproj"]
    doc = Document(data)
    lvversion = check_root(doc, spec)
    matches = doc.find(locator)
    if len(matches) != 1:
        raise Refusal("locator-count", f"locator matched {len(matches)} elements, expected 1")
    if spec["tree_locator"]:
        anywhere = len(doc.find(spec["tree_locator"]))
        if anywhere != 1:
            raise Refusal("locator-count",
                          f"{spec['tree_locator']} matched {anywhere} elements anywhere in "
                          "the tree, expected 1")
    elem = matches[0]
    if elem.tag != "Property" or elem.get("Type") != spec["property_type"]:
        raise Refusal("property-precondition",
                      f"target is <{elem.tag} Type={elem.get('Type')!r}>, "
                      f"expected <Property Type=\"{spec['property_type']}\">")
    if len(elem):
        raise Refusal("property-precondition", f"target has {len(elem)} child elements")
    text = elem.text or ""
    if text != expect_text:
        raise Refusal("property-precondition",
                      f"target text is {text!r}, expected {expect_text!r}")
    span = doc.text_span(elem)
    raw = b"" if span is None else data[span[0]:span[1]]
    if span is None or raw != expect_text.encode("utf-8"):
        raise Refusal("text-encoding-unsupported",
                      f"raw bytes {raw!r} differ from the text {text!r} "
                      "(entity, CDATA, comment or empty-element tag)")
    return Target(span[0], span[1], text, lvversion, spec)


def check_texts(expect_text, new_text, spec=None):
    """Text shape of the family contract: NEW always, OLD only where the contract says so
    (`.lvlib`, D3; `.lvproj` OLD is only compared with the file text, as in slice 1)."""
    spec = spec or family.WRITE_SPECS["lvproj"]
    for name, text in (("expected", expect_text), ("new", new_text)):
        if (name == "new" or spec["check_old_text"]) and not spec["text_pattern"].fullmatch(text):
            raise Refusal("new-text-invalid",
                          f"{name} text {text!r} is not {spec['text_desc']} "
                          f"for Type=\"{spec['property_type']}\"")


def splice(data, start, end, new):
    """Replace data[start:end] with `new`; every other byte is kept."""
    return data[:start] + new + data[end:]


def verify(original, result, target, new, locator, new_text):
    """Check `result` against `original` independently of how it was produced.

    Returns a dict of named checks; all must be True.
    """
    start, end = target.start, target.end
    checks = {
        "size": len(result) == len(original) - (end - start) + len(new),
        "bytes_before_span": result[:start] == original[:start],
        "spliced_span": result[start:start + len(new)] == new,
        "bytes_after_span": result[start + len(new):] == original[end:],
        "locator_unique_with_new_text": False,
        "lvversion_unchanged": False,
    }
    try:
        doc = Document(result)
        checks["lvversion_unchanged"] = check_root(doc, target.spec) == target.lvversion
        matches = doc.find(locator)
        if len(matches) == 1 and (matches[0].text or "") == new_text:
            span = doc.text_span(matches[0])
            checks["locator_unique_with_new_text"] = span == (start, start + len(new))
    except Refusal:
        pass
    return checks
