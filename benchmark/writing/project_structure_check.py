#!/usr/bin/env python3
"""Check one output of the draft project-structure tasks (0339) against the key.

usage: project_structure_check.py TASK_ID OUTPUT_FILE
       project_structure_check.py --controls
"""
import base64
import copy
import hashlib
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET

KEY = pathlib.Path(__file__).resolve().with_name('project-structure-key-0339.json')
BOM = b'\xef\xbb\xbf'
DECLARATION = b"<?xml version='1.0' encoding='UTF-8'?>\n"


def load():
    key = json.loads(KEY.read_text(encoding='utf-8'))
    original = base64.b64decode(key['original']['base64'])
    if hashlib.sha256(original).hexdigest() != key['original']['sha256']:
        raise SystemExit('broken key: original hash')
    return key, original


def expected_bytes(original, task):
    edit = task['edit']
    start = edit['offset']
    end = start + len(edit['removed'].encode())
    out = original[:start] + edit['inserted'].encode() + original[end:]
    if (original[start:end] != edit['removed'].encode()
            or len(out) != task['expected']['size']
            or hashlib.sha256(out).hexdigest() != task['expected']['sha256']):
        raise SystemExit('broken key: expected output')
    return out


def folder_of(root, names):
    node = root
    for name in names:
        found = [c for c in node if c.tag == 'Item' and c.get('Name') == name]
        if len(found) != 1:
            return None
        node = found[0]
    return node


def shape(node):
    text = node.text or ''
    if len(node):
        text = text.strip()
    return (node.tag, sorted(node.attrib.items()), text, [shape(c) for c in node])


def without_folder_content(root, names):
    root = copy.deepcopy(root)
    folder = folder_of(root, names)
    if folder is None:
        return None
    for child in list(folder):
        folder.remove(child)
    return shape(root)


def expected_tree(original, task):
    root = ET.fromstring(original)
    folder = folder_of(root, task['folder'])
    children = list(folder)
    names = [c.get('Name') for c in children]
    if task['operation'] == 'add':
        new = ET.Element('Item', {'Name': task['item'], 'Type': 'VI', 'URL': task['url']})
        folder.insert(names.index(task['after']) + 1, new)
    elif task['operation'] == 'remove':
        folder.remove(children[names.index(task['item'])])
    else:
        children[names.index(task['item'])].set('URL', task['url'])
    return root


def check(key, original, task_id, data):
    """Return 'pass' or the name of the first failed check."""
    task = key['tasks'][task_id]
    want = expected_bytes(original, task)

    if data == original:
        return 'unchanged'
    if not data.startswith(BOM):
        return 'bom'
    if b'\r' in data:
        return 'line-ends'
    if not data.endswith(b'</Project>\n'):
        return 'final-newline'
    if not data[len(BOM):].startswith(DECLARATION):
        return 'declaration'

    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        return 'xml-parse'
    if root.tag != 'Project' or root.get('LVVersion') != key['original']['lv_version']:
        return 'xml-lv-version'
    good = expected_tree(original, task)
    path = task['folder']
    if without_folder_content(root, path) != without_folder_content(good, path):
        return 'xml-outside-folder'
    have, need = folder_of(root, path), folder_of(good, path)
    if [c.get('Name') for c in have] != [c.get('Name') for c in need]:
        return 'xml-siblings'
    if [shape(c) for c in have] != [shape(c) for c in need]:
        return 'xml-item'

    body = data[len(BOM):]
    lines = body.split(b'\n')[:-1]
    if any(not line.strip() for line in lines):
        return 'empty-line'
    if any(not re.match(rb'\t*<', line) for line in lines):
        return 'indentation'
    for tag in re.findall(rb'<Item\s[^>]*>', body):
        order = re.findall(rb'\s([\w.]+)\s*=', tag)
        if order not in ([b'Name', b'Type'], [b'Name', b'Type', b'URL']):
            return 'attribute-order'
        if re.search(rb'&(?!(amp|lt|gt);)', tag):
            return 'escaping'
    if b' />' in body or re.search(rb'<Item\s[^>]*(?<!/)>\s*</Item>', body):
        return 'item-form'
    if data != want:
        return 'bytes-exact'
    return 'pass'


def replace_once(data, old, new):
    if data.count(old) != 1:
        raise AssertionError('control needle not unique: %r' % old)
    return data.replace(old, new)


def controls():
    key, original = load()
    lines = original.splitlines(keepends=True)

    def line(name):
        found = [x for x in lines if x.lstrip().startswith(b'<Item Name="%s"' % name.encode())]
        assert len(found) == 1, name
        return found[0]

    apply_vipc = line('ApplyVIPC.vi')
    create = line('Create_LV_INI_Token.vi')
    json_vi = line('CreateLVAddonJSONfile.vi')
    destroy = line('Destroy_LV_INI_Token.vi')
    prepare = line('PrepareIESource.vi')
    restore = line('RestoreSetupLVSource.vi')
    post = line('NIP Post uninstall.vi')
    new = b'\t\t\t<Item Name="BuildVIPackage.vi" Type="VI" URL="../deployment/BuildVIPackage.vi"/>\n'
    moved = prepare.replace(b'URL="../', b'URL="../support/')

    add = replace_once(original, apply_vipc, apply_vipc + new)
    remove = replace_once(original, destroy, b'')
    url = replace_once(original, prepare, moved)
    a, r, u = 'WP3-project-item-add', 'WP4-project-item-remove', 'WP5-project-item-url'
    rewritten = ET.tostring(ET.fromstring(add), encoding='utf-8', xml_declaration=True) + b'\n'

    right = [('right add', a, add), ('right remove', r, remove), ('right url', u, url)]
    wrong = [
        ('no change', a, original, 'unchanged'),
        ('XML library rewrite', a, rewritten, 'bom'),
        ('XML library rewrite, BOM restored', a, BOM + rewritten, 'declaration'),
        ('CRLF', r, remove.replace(b'\n', b'\r\n'), 'line-ends'),
        ('BOM lost', u, url[len(BOM):], 'bom'),
        ('final newline lost', u, url[:-1], 'final-newline'),
        ('wrong place', a, replace_once(original, create, create + new), 'xml-siblings'),
        ('appended last', a, replace_once(original, restore, restore + new), 'xml-siblings'),
        ('attribute order', a, replace_once(
            add, b'Name="BuildVIPackage.vi" Type="VI"', b'Type="VI" Name="BuildVIPackage.vi"'), 'attribute-order'),
        ('character reference', a, replace_once(
            add, b'URL="../deployment/BuildVIPackage.vi"', b'URL="..&#47;deployment/BuildVIPackage.vi"'), 'escaping'),
        ('percent escaping', u, replace_once(url, b'../support/', b'..%2Fsupport%2F'), 'xml-item'),
        ('wrong neighbour removed', r, replace_once(original, json_vi, b''), 'xml-siblings'),
        ('two items removed', r, replace_once(remove, json_vi, b''), 'xml-siblings'),
        ('empty line left', r, replace_once(original, destroy, b'\n'), 'empty-line'),
        ('indented empty line left', r, replace_once(original, destroy, b'\t\t\t\n'), 'empty-line'),
        ('URL to old place', u, replace_once(url, b'../support/', b'../support/../'), 'xml-item'),
        ('URL one level too high', u, replace_once(url, b'../support/', b'../../support/'), 'xml-item'),
        ('second item changed', u, replace_once(
            url, b'URL="../RestoreSetupLVSource.vi"', b'URL="../support/RestoreSetupLVSource.vi"'), 'xml-item'),
        ('item in another folder changed', u, replace_once(
            url, post, post.replace(b'../deployment/', b'../support/')), 'xml-outside-folder'),
        ('LVVersion changed', r, replace_once(remove, b'LVVersion="20008000"', b'LVVersion="24008000"'),
         'xml-lv-version'),
        ('added in wrong folder', a, replace_once(original, post, post + new), 'xml-outside-folder'),
        ('spaces for tabs', a, replace_once(add, new, new.replace(b'\t', b'  ')), 'indentation'),
        ('open and close tags', a, replace_once(add, new, new.replace(b'"/>', b'"></Item>')), 'item-form'),
        ('trailing space', r, replace_once(remove, json_vi, json_vi[:-1] + b' \n'), 'bytes-exact'),
        ('broken XML', a, replace_once(add, new, new.replace(b'"/>', b'">')), 'xml-parse'),
    ]
    bad = 0
    for label, task_id, data, reason in [x + ('pass',) for x in right] + wrong:
        got = check(key, original, task_id, data)
        if got != reason:
            bad += 1
            print('CONTROL FAILED: %s: expected %s, got %s' % (label, reason, got))
    print('controls: %d right, %d wrong, %d failed' % (len(right), len(wrong), bad))
    return 1 if bad else 0


def main(argv):
    if argv == ['--controls']:
        return controls()
    key, original = load()
    if len(argv) != 2 or argv[0] not in key['tasks']:
        print(__doc__.strip())
        return 2
    try:
        result = check(key, original, argv[0], pathlib.Path(argv[1]).read_bytes())
    except RecursionError:
        result = 'xml-depth'
    print(result)
    return 0 if result == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
