#!/usr/bin/env python3
"""Template-preserving academic deck utilities. No model/API calls. Version 1.2.0."""
import argparse
import copy
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import posixpath
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib

try:
    from lxml import etree as E
except ImportError:
    raise SystemExit('Missing lxml: use the provided environment, or python -m pip install "lxml>=4.9,<7"')

NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
      'ct': 'http://schemas.openxmlformats.org/package/2006/content-types'}
REL = NS['r'] + '/'
EMU = 914400

def q(s):
    a, b = s.split(':', 1)
    return '{' + NS[a] + '}' + b

def xml(data):
    return E.fromstring(data, E.XMLParser(resolve_entities=False, no_network=True))

def enc(el):
    return E.tostring(el, encoding='UTF-8', xml_declaration=True, standalone=True)

def sub(el, tag, **attrs):
    return E.SubElement(el, q(tag), {k: str(v) for k, v in attrs.items()})

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def dump(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def relpath(part):
    return posixpath.join(posixpath.dirname(part), '_rels', posixpath.basename(part) + '.rels')

def resolve(part, target):
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), target)).lstrip('/')

def relroot():
    return E.Element(q('rel:Relationships'), nsmap={None: NS['rel']})

def relationship(root, kind, target):
    ids = {r.get('Id') for r in root}
    i = 1
    while 'rId' + str(i) in ids:
        i += 1
    rid = 'rId' + str(i)
    sub(root, 'rel:Relationship', Id=rid, Type=REL + kind, Target=target)
    return rid

class Package:
    def __init__(self, path):
        self.path = Path(path)
        with zipfile.ZipFile(path) as z:
            if z.testzip():
                raise ValueError('Invalid ZIP CRC')
            if len(z.namelist()) != len(set(z.namelist())):
                raise ValueError('Duplicate package entries')
            self.parts = {n: z.read(n) for n in z.namelist()}
        self.pres = xml(self.parts['ppt/presentation.xml'])
        self.rels = self.getrels('ppt/presentation.xml')
        self.ct = xml(self.parts['[Content_Types].xml'])

    def getrels(self, part):
        data = self.parts.get(relpath(part))
        return xml(data) if data else relroot()

    def slides(self):
        rels = {r.get('Id'): r for r in self.rels}
        out = []
        for el in self.pres.findall('p:sldIdLst/p:sldId', NS):
            rel = rels[el.get(q('r:id'))]
            out.append(resolve('ppt/presentation.xml', rel.get('Target')))
        return out

    def override(self, name, ctype):
        old = next((x for x in self.ct if x.get('PartName') == '/' + name), None)
        if old is not None:
            old.set('ContentType', ctype)
        else:
            sub(self.ct, 'ct:Override', PartName='/' + name, ContentType=ctype)

    def save(self, path):
        self.parts['ppt/presentation.xml'] = enc(self.pres)
        self.parts['ppt/_rels/presentation.xml.rels'] = enc(self.rels)
        self.parts['[Content_Types].xml'] = enc(self.ct)
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.resolve() == self.path.resolve():
            raise ValueError('Output must not overwrite the source')
        with zipfile.ZipFile(dest, 'w', zipfile.ZIP_DEFLATED) as z:
            for name, data in self.parts.items():
                z.writestr(name, data)

def texts(el):
    # Adjacent styled runs are not separate lines. Preserve actual paragraphs
    # and explicit breaks while collecting ordinary DrawingML text.
    return '\n'.join(''.join('\n' if n.tag == q('a:br') else n.text or ''
                             for n in p.iter() if n.tag in (q('a:t'), q('a:br')))
                     for p in el.findall('.//a:p', NS))

def shape_id(el):
    node = el.find('.//p:cNvPr', NS)
    return node.get('id') if node is not None else None


def select_child(shape, child_path):
    if not isinstance(child_path, list):
        raise ValueError('child_path must be an inspected list of child shape IDs')
    for sid in child_path:
        if shape.tag != q('p:grpSp'):
            raise ValueError('child_path may traverse only actual groups')
        matches = [child for child in shape if shape_id(child) == str(sid)]
        if len(matches) != 1:
            raise ValueError('Unknown or ambiguous child shape ID: ' + str(sid))
        shape = matches[0]
    return shape


def grouped_text_targets(shape, path=None):
    targets = []
    for child in shape:
        sid = shape_id(child)
        if sid is None:
            continue
        child_path = (path or []) + [int(sid)]
        if child.tag == q('p:grpSp'):
            targets.extend(grouped_text_targets(child, child_path))
        elif child.find('p:txBody', NS) is not None:
            targets.append({'child_path': child_path, 'text': texts(child)})
    return targets

def shape_geometry(part, el, pkg, trail=()):
    """Resolve ordinary placeholder dimensions without modifying the package."""
    xf = next((node for path in ('p:spPr/a:xfrm', 'p:xfrm', 'p:grpSpPr/a:xfrm')
               if (node := el.find(path, NS)) is not None), None)
    vals = [None] * 4
    if xf is not None:
        for index, tag, attr in ((0, 'a:off', 'x'), (1, 'a:off', 'y'),
                                 (2, 'a:ext', 'cx'), (3, 'a:ext', 'cy')):
            node = xf.find(tag, NS)
            if node is not None and node.get(attr) is not None:
                vals[index] = int(node.get(attr)) / EMU
    own = all(v is not None for v in vals)
    chain = [part]
    rotation = int(xf.get('rot', '0')) / 60000 if xf is not None else 0
    ph = el.find('.//p:ph', NS)
    if not own and ph is not None and part not in trail and len(trail) < 3:
        kind = 'slideLayout' if part.startswith('ppt/slides/') else 'slideMaster' if part.startswith('ppt/slideLayouts/') else None
        link = next((r for r in pkg.getrels(part) if r.get('Type') == REL + str(kind)
                     and r.get('TargetMode') != 'External'), None)
        if link is not None:
            parent = resolve(part, link.get('Target'))
            if parent in pkg.parts:
                candidates = []
                for shape in xml(pkg.parts[parent]).findall('p:cSld/p:spTree/*', NS):
                    other = shape.find('.//p:ph', NS)
                    if other is None:
                        continue
                    if kind == 'slideLayout':
                        match = other.get('idx', '0') == ph.get('idx', '0')
                    else:
                        typ = ph.get('type', 'obj')
                        typ = 'title' if typ == 'ctrTitle' else 'body' if typ in (
                            'obj', 'subTitle', 'chart', 'tbl', 'dgm', 'media', 'clipArt', 'pic') else typ
                        match = other.get('type', 'obj') == typ
                    if match:
                        candidates.append(shape)
                # Ambiguous/custom inheritance stays unresolved rather than selecting an arbitrary shape.
                if len(candidates) == 1:
                    inherited = shape_geometry(parent, candidates[0], pkg, trail + (part,))
                    if inherited['box_inches'] is not None:
                        vals = [a if a is not None else b for a, b in zip(vals, inherited['box_inches'])]
                        chain.extend(inherited['geometry_parts'])
                        if xf is None:
                            rotation = inherited['rotation_degrees']
    resolved = all(v is not None for v in vals)
    return {'box_inches': vals if resolved else None,
            'geometry_source': 'own' if own else 'placeholder_inheritance' if resolved else 'unresolved',
            'geometry_parts': chain, 'rotation_degrees': rotation,
            'axis_aligned': abs(rotation % 180) < 0.001 and E.QName(el).localname != 'grpSp'}

def describe(part, root, pkg):
    shapes = []
    for order, el in enumerate(root.findall('p:cSld/p:spTree/*', NS)):
        sid = shape_id(el)
        if sid is None:
            continue
        cn = el.find('.//p:cNvPr', NS)
        ph = el.find('.//p:ph', NS)
        shapes.append({'id': int(sid), 'name': cn.get('name'), 'type': E.QName(el).localname,
                       'placeholder': dict(ph.attrib) if ph is not None else None,
                       'text': texts(el), 'z_order': order, **shape_geometry(part, el, pkg)})
        if el.tag == q('p:grpSp'):
            shapes[-1]['text_targets'] = grouped_text_targets(el)
    rels = [{'id': r.get('Id'), 'type': r.get('Type').split('/')[-1],
             'target': r.get('Target') if r.get('TargetMode') == 'External' else resolve(part, r.get('Target'))}
            for r in pkg.getrels(part)]
    return {'part': part, 'name': root.get('name'), 'shapes': shapes, 'relationships': rels}

def inventory(path):
    pkg = Package(path)
    sz = pkg.pres.find('p:sldSz', NS)
    out = {'file': str(Path(path).resolve()), 'sha256': sha(path),
           'size_inches': [int(sz.get('cx')) / EMU, int(sz.get('cy')) / EMU],
           'slides': [], 'layouts': [], 'masters': [], 'protected_parts': {}, 'fonts': []}
    for i, n in enumerate(pkg.slides(), 1):
        s = describe(n, xml(pkg.parts[n]), pkg)
        s['number'] = i
        notes = next((r['target'] for r in s['relationships'] if r['type'] == 'notesSlide'), None)
        s['notes'] = texts(xml(pkg.parts[notes])) if notes else ''
        out['slides'].append(s)
    fonts = set()
    for n, data in pkg.parts.items():
        if n.startswith(('ppt/slideMasters/', 'ppt/slideLayouts/', 'ppt/theme/')):
            out['protected_parts'][n] = hashlib.sha256(data).hexdigest()
        if n.startswith('ppt/slideLayouts/') and n.endswith('.xml'):
            out['layouts'].append(describe(n, xml(data), pkg))
        if n.startswith('ppt/slideMasters/') and n.endswith('.xml'):
            out['masters'].append(describe(n, xml(data), pkg))
        if n.endswith('.xml') and n.startswith('ppt/'):
            root = xml(data)
            fonts.update(el.get('typeface') for el in root.iter() if el.get('typeface'))
    out['fonts'] = sorted(fonts)
    return out

def replace_text(shape, text):
    body = shape.find('p:txBody', NS)
    if body is None:
        raise ValueError('Selected shape has no text body: ' + str(shape_id(shape)))
    first = body.find('a:p', NS)
    ppr = first.find('a:pPr', NS) if first is not None else None
    rpr = first.find('a:r/a:rPr', NS) if first is not None else None
    end = first.find('a:endParaRPr', NS) if first is not None else None
    if rpr is None and end is not None:
        rpr = copy.deepcopy(end)
        rpr.tag = q('a:rPr')
    for p in list(body.findall('a:p', NS)):
        body.remove(p)
    lines = text if isinstance(text, list) else str(text).split('\n')
    for line in lines or ['']:
        p = sub(body, 'a:p')
        if ppr is not None:
            p.append(copy.deepcopy(ppr))
        r = sub(p, 'a:r')
        if rpr is not None:
            style = copy.deepcopy(rpr)
            for h in list(style):
                if E.QName(h).localname.startswith('hlink'):
                    style.remove(h)
            r.append(style)
        sub(r, 'a:t').text = str(line)
        if end is not None:
            p.append(copy.deepcopy(end))

def patch_text(shape, old_text, new_text, occurrence=None):
    """Replace one exact literal inside ordinary runs; retain all run/paragraph XML.

    Matches never cross a paragraph, field, line break or equation. Only a:t text
    is changed. The inserted text takes the first matched run's existing style.
    """
    body = shape.find('p:txBody', NS)
    if body is None or not isinstance(old_text, str) or not old_text:
        raise ValueError('Text patch requires a text shape and nonempty old_text')
    if not isinstance(new_text, str) or any(c in old_text + new_text for c in '\r\n'):
        raise ValueError('Text patch must stay within ordinary text on one line')
    if occurrence is not None and (type(occurrence) is not int or occurrence < 1):
        raise ValueError('occurrence must be a positive 1-based integer')
    matches = []
    for paragraph in body.findall('a:p', NS):
        groups, group = [], []
        for child in paragraph:
            t = child.find('a:t', NS) if child.tag == q('a:r') else None
            if t is not None:
                group.append(t)
            elif group:
                groups.append(group)
                group = []
        if group:
            groups.append(group)
        for group in groups:
            value = ''.join(t.text or '' for t in group)
            start = 0
            while True:
                pos = value.find(old_text, start)
                if pos < 0:
                    break
                matches.append((group, pos, pos + len(old_text)))
                start = pos + len(old_text)
    if not matches:
        raise ValueError('old_text not found in ordinary contiguous runs')
    if occurrence is None and len(matches) != 1:
        raise ValueError('Ambiguous text patch; supply occurrence after inspecting the shape')
    selected = occurrence or 1
    if selected > len(matches):
        raise ValueError('Requested text patch occurrence does not exist')
    group, start, end = matches[selected - 1]
    cursor, inserted = 0, False
    for t in group:
        value = t.text or ''
        stop = cursor + len(value)
        if cursor < end and stop > start:
            left = value[:max(0, start - cursor)]
            right = value[max(0, end - cursor):]
            t.text = left + (new_text if not inserted else '') + right
            inserted = True
        cursor = stop
    return {'old_text': old_text, 'new_text': new_text, 'occurrence': selected,
            'match_count': len(matches), 'mode': 'literal_run_preserving'}


def box(parent, value, tag='a:xfrm'):
    if len(value) != 4 or value[2] <= 0 or value[3] <= 0:
        raise ValueError('box must be [x,y,width,height] in inches, with positive size')
    xf = sub(parent, tag)
    sub(xf, 'a:off', x=round(value[0] * EMU), y=round(value[1] * EMU))
    sub(xf, 'a:ext', cx=round(value[2] * EMU), cy=round(value[3] * EMU))
    return xf

def paragraphs(body, value, style):
    for line in str(value).split('\n'):
        p = sub(body, 'a:p')
        pp = sub(p, 'a:pPr', algn=style.get('align', 'l'))
        sub(pp, 'a:buNone')
        r = sub(p, 'a:r')
        rp = sub(r, 'a:rPr', lang=style.get('lang', 'en-US'),
                 sz=round(style.get('font_size', 22) * 100), b='1' if style.get('bold') else '0')
        if style.get('color'):
            sub(sub(rp, 'a:solidFill'), 'a:srgbClr', val=style['color'].lstrip('#'))
        if style.get('font'):
            for tag in ['a:latin', 'a:ea', 'a:cs']:
                sub(rp, tag, typeface=style['font'])
        sub(r, 'a:t').text = line

def text_shape(tree, sid, item):
    sp = sub(tree, 'p:sp')
    nv = sub(sp, 'p:nvSpPr')
    sub(nv, 'p:cNvPr', id=sid, name=item.get('name', 'Evidence text ' + str(sid)))
    sub(nv, 'p:cNvSpPr', txBox='1')
    sub(nv, 'p:nvPr')
    props = sub(sp, 'p:spPr')
    box(props, item['box'])
    sub(sub(props, 'a:prstGeom', prst='rect'), 'a:avLst')
    sub(props, 'a:noFill')
    sub(sub(props, 'a:ln'), 'a:noFill')
    body = sub(sp, 'p:txBody')
    sub(body, 'a:bodyPr', wrap='square', lIns='0', rIns='0', tIns='0', bIns='0', anchor='t')
    sub(body, 'a:lstStyle')
    paragraphs(body, item['text'], item)
    return sp

def image_size(data):
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        offset, dimensions, has_image = 8, None, False
        while offset + 12 <= len(data):
            size = int.from_bytes(data[offset:offset + 4], 'big')
            end = offset + 12 + size
            if end > len(data):
                raise ValueError('Truncated PNG chunk')
            kind = data[offset + 4:offset + 8]
            payload = data[offset + 8:offset + 8 + size]
            stored = int.from_bytes(data[offset + 8 + size:end], 'big')
            if zlib.crc32(kind + payload) & 0xffffffff != stored:
                raise ValueError('PNG chunk checksum mismatch: ' + kind.decode('ascii', errors='replace'))
            if kind == b'IHDR' and size == 13:
                dimensions = struct.unpack('>II', payload[:8])
            if kind == b'IDAT':
                has_image = True
            if kind == b'IEND' and dimensions and min(dimensions) > 0 and has_image:
                return dimensions, 'png'
            offset = end
        raise ValueError('Incomplete PNG image')
    if data[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(data):
            if data[i] != 255:
                i += 1
                continue
            marker = data[i + 1]
            i += 2
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                continue
            size = int.from_bytes(data[i:i + 2], 'big')
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack('>HH', data[i + 3:i + 7])
                return (w, h), 'jpg'
            if size < 2:
                break
            i += size
    raise ValueError('Use an actual PNG/JPEG source figure; unsupported image format')

def image_shape(pkg, tree, rels, sid, item, asset_root):
    path = Path(item['path'])
    if not path.is_absolute():
        path = asset_root / path
    data = path.read_bytes()
    (px, py), ext = image_size(data)
    name = 'ppt/media/et_' + hashlib.sha256(data).hexdigest()[:20] + '.' + ext
    pkg.parts[name] = data
    pkg.override(name, 'image/png' if ext == 'png' else 'image/jpeg')
    rid = relationship(rels, 'image', '../media/' + posixpath.basename(name))
    x, y, w, h = item['box']
    scale = min(w / px, h / py)
    fitted = [x + (w - px * scale) / 2, y + (h - py * scale) / 2, px * scale, py * scale]
    pic = sub(tree, 'p:pic')
    nv = sub(pic, 'p:nvPicPr')
    sub(nv, 'p:cNvPr', id=sid, name=item.get('name', path.name), descr=item.get('alt', 'Source figure'))
    sub(sub(nv, 'p:cNvPicPr'), 'a:picLocks', noChangeAspect='1')
    sub(nv, 'p:nvPr')
    fill = sub(pic, 'p:blipFill')
    blip = sub(fill, 'a:blip')
    blip.set(q('r:embed'), rid)
    sub(sub(fill, 'a:stretch'), 'a:fillRect')
    props = sub(pic, 'p:spPr')
    box(props, fitted)
    sub(sub(props, 'a:prstGeom', prst='rect'), 'a:avLst')
    record = {'path': str(path.resolve()), 'sha256': sha(path), 'pixels': [px, py],
              'display_inches': fitted[2:], 'display_box_inches': fitted,
              'shape_id': sid, 'effective_dpi': px / fitted[2]}
    provenance = Path(str(path) + '.source.json')
    if provenance.is_file():
        metadata = read_json(provenance)
        if metadata.get('output_sha256') != record['sha256']:
            raise ValueError('Crop provenance is for a different image: ' + str(provenance))
        record['source_provenance'] = metadata
        sampling = metadata.get('source_sampling', {})
        native_dpi, raster_dpi = sampling.get('minimum_embedded_dpi'), metadata.get('dpi')
        if native_dpi and raster_dpi:
            record['minimum_raster_effective_dpi_advisory'] = record['effective_dpi'] * min(1, native_dpi / raster_dpi)
            record['sampling_note'] = 'Lowest embedded-raster sampling estimate, not a quality score or a limit on vector detail.'
    return record

def table_shape(tree, sid, item):
    rows = item['rows']
    if not rows or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('Table requires a nonempty rectangular rows array')
    cell_styles = {}
    for entry in item.get('cell_styles', []):
        row, col = entry.get('row'), entry.get('col')
        if type(row) is not int or type(col) is not int or not (0 <= row < len(rows) and 0 <= col < len(rows[0])):
            raise ValueError('Cell style row/col must identify an actual 0-based cell')
        if (row, col) in cell_styles:
            raise ValueError('Duplicate cell style target')
        cell_styles[row, col] = {k: entry[k] for k in ('bold', 'color', 'font_size', 'font') if k in entry}
    frame = sub(tree, 'p:graphicFrame')
    nv = sub(frame, 'p:nvGraphicFramePr')
    sub(nv, 'p:cNvPr', id=sid, name=item.get('name', 'Evidence table ' + str(sid)))
    sub(nv, 'p:cNvGraphicFramePr')
    sub(nv, 'p:nvPr')
    box(frame, item['box'], 'p:xfrm')
    gd = sub(sub(frame, 'a:graphic'), 'a:graphicData', uri='http://schemas.openxmlformats.org/drawingml/2006/table')
    tbl = sub(gd, 'a:tbl')
    pr = sub(tbl, 'a:tblPr', firstRow='1', bandRow='1')
    sub(pr, 'a:tableStyleId').text = '{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}'
    grid = sub(tbl, 'a:tblGrid')
    widths = item.get('column_widths', [item['box'][2] / len(rows[0])] * len(rows[0]))
    if len(widths) != len(rows[0]) or abs(sum(widths) - item['box'][2]) > 0.02:
        raise ValueError('Table column widths must sum to box width')
    for w in widths:
        sub(grid, 'a:gridCol', w=round(w * EMU))
    for i, row in enumerate(rows):
        tr = sub(tbl, 'a:tr', h=round(item['box'][3] * EMU / len(rows)))
        for j, value in enumerate(row):
            tc = sub(tr, 'a:tc')
            body = sub(tc, 'a:txBody')
            sub(body, 'a:bodyPr')
            sub(body, 'a:lstStyle')
            style = dict(item, bold=i == 0)
            style.update(cell_styles.get((i, j), {}))
            paragraphs(body, value, style)
            sub(tc, 'a:tcPr')

def notes_xml(note):
    root = E.Element(q('p:notes'), nsmap={'p': NS['p'], 'a': NS['a'], 'r': NS['r']})
    tree = sub(sub(root, 'p:cSld'), 'p:spTree')
    nv = sub(tree, 'p:nvGrpSpPr')
    sub(nv, 'p:cNvPr', id='1', name='')
    sub(nv, 'p:cNvGrpSpPr')
    sub(nv, 'p:nvPr')
    sub(tree, 'p:grpSpPr')
    sp = sub(tree, 'p:sp')
    nv = sub(sp, 'p:nvSpPr')
    sub(nv, 'p:cNvPr', id='2', name='Notes body')
    sub(nv, 'p:cNvSpPr')
    sub(sub(nv, 'p:nvPr'), 'p:ph', type='body', idx='1')
    sub(sp, 'p:spPr')
    body = sub(sp, 'p:txBody')
    sub(body, 'a:bodyPr')
    sub(body, 'a:lstStyle')
    paragraphs(body, note, {'font_size': 12})
    sub(root, 'p:clrMapOvr').append(E.Element(q('a:masterClrMapping')))
    return root

def slide_from_layout(pkg, name):
    if name not in pkg.parts or not name.startswith('ppt/slideLayouts/'):
        raise ValueError('Unknown actual layout: ' + name)
    layout = xml(pkg.parts[name])
    root = E.Element(q('p:sld'), nsmap=layout.nsmap)
    cs = sub(root, 'p:cSld')
    tree = sub(cs, 'p:spTree')
    lt = layout.find('p:cSld/p:spTree', NS)
    for el in lt:
        if E.QName(el).localname in ('nvGrpSpPr', 'grpSpPr') or el.find('.//p:ph', NS) is not None:
            item = copy.deepcopy(el)
            ph = item.find('.//p:ph', NS)
            if ph is not None and ph.get('type') not in ('dt', 'ftr', 'sldNum') and item.find('p:txBody', NS) is not None:
                replace_text(item, '')
            tree.append(item)
    sub(root, 'p:clrMapOvr').append(E.Element(q('a:masterClrMapping')))
    rels = relroot()
    relationship(rels, 'slideLayout', '../slideLayouts/' + posixpath.basename(name))
    return root, rels

def build(base, planfile, out):
    plan = read_json(planfile)
    pkg = Package(base)
    original = pkg.slides()
    slides = plan.get('slides', [])
    if not slides:
        raise ValueError('Plan has no slides')
    count = plan.get('constraints', {}).get('total_slides')
    if count is not None and len(slides) != count:
        raise ValueError('Plan violates fixed total_slides')
    prefix = 'et' + hashlib.sha256(Path(planfile).read_bytes()).hexdigest()[:10]
    names = ['ppt/slides/' + prefix + 'Slide' + str(i) + '.xml' for i in range(1, len(slides) + 1)]
    if any(n in pkg.parts for n in names):
        raise ValueError('Build from original base, not a previously generated output')
    redirect = {}
    for sp, n in zip(slides, names):
        if 'source_slide' in sp:
            index = int(sp['source_slide'])
            if not 1 <= index <= len(original):
                raise ValueError('source_slide out of range')
            redirect.setdefault(original[index - 1], n)
    sidlist = pkg.pres.find('p:sldIdLst', NS)
    if sidlist is None:
        sidlist = E.Element(q('p:sldIdLst'))
        at = next((i for i, x in enumerate(pkg.pres) if E.QName(x).localname in ('sldSz', 'notesSz')), len(pkg.pres))
        pkg.pres.insert(at, sidlist)
    sidlist.clear()
    for r in list(pkg.rels):
        if r.get('Type') == REL + 'slide':
            pkg.rels.remove(r)
    # Custom shows and sections reference the original order/IDs and need explicit Office editing.
    if pkg.pres.find('p:custShowLst', NS) is not None or pkg.pres.xpath('//*[local-name()="sectionLst"]'):
        raise ValueError('Custom shows/sections require an Office editor; helper will not invalidate them')
    changes, figures, delivered_notes = [], [], []
    evidence = {e['id']: e for e in plan.get('evidence', [])}
    for i, (sp, name) in enumerate(zip(slides, names), 1):
        if ('source_slide' in sp) == ('layout' in sp):
            raise ValueError('Each slide needs exactly one source_slide or layout')
        source = None
        if 'source_slide' in sp:
            source = original[int(sp['source_slide']) - 1]
            root, rels = xml(pkg.parts[source]), pkg.getrels(source)
        else:
            root, rels = slide_from_layout(pkg, sp['layout'])
        notes_mode = sp.get('notes_mode', 'replace')
        if notes_mode not in ('replace', 'preserve'):
            raise ValueError('notes_mode must be replace or preserve')
        source_notes = next((resolve(source, r.get('Target')) for r in rels
                             if source and r.get('Type') == REL + 'notesSlide'), None)
        if notes_mode == 'preserve' and (not source_notes or source_notes not in pkg.parts):
            raise ValueError('Preserving notes requires an existing source_slide with native notes')
        for r in list(rels):
            if r.get('Type') == REL + 'notesSlide':
                rels.remove(r)
            elif r.get('Type') == REL + 'slide':
                old = resolve(source or name, r.get('Target'))
                if old not in redirect:
                    raise ValueError('Internal link targets a slide omitted from the plan: ' + old)
                r.set('Target', posixpath.basename(redirect[old]))
        root.set('show', '0' if sp.get('hidden', False) else '1')
        tree = root.find('p:cSld/p:spTree', NS)
        byid = {shape_id(el): el for el in tree if shape_id(el) is not None}
        touched = []
        for rid in sp.get('remove_ids', []):
            sid = str(rid)
            if sid not in byid:
                raise ValueError('Unknown remove shape id: ' + sid)
            tree.remove(byid[sid])
            touched.append({'id': sid, 'action': 'remove'})
        for change in sp.get('replace', []):
            sid = str(change['id'])
            if sid not in byid or byid[sid].getparent() is None:
                raise ValueError('Unknown replace shape id: ' + sid)
            target = select_child(byid[sid], change.get('child_path', []))
            if change.get('child_path') and 'text' in change:
                raise ValueError('Grouped child editing supports narrow old_text/new_text patches only')
            old = texts(target)
            if 'old_text' in change or 'new_text' in change:
                if 'text' in change:
                    raise ValueError('Choose full text replacement OR a literal text patch')
                patch = patch_text(target, change.get('old_text'), change.get('new_text'), change.get('occurrence'))
                touched.append({'id': sid, 'child_path': change.get('child_path', []), 'action': 'patch_text', **patch})
            else:
                replace_text(target, change['text'])
                touched.append({'id': sid, 'action': 'replace_text', 'before': old, 'after': change['text']})
        ids = [int(x.get('id')) for x in root.findall('.//p:cNvPr', NS)]
        sid = max(ids + [1]) + 1
        for item in sp.get('texts', []):
            text_shape(tree, sid, item)
            sid += 1
        for item in sp.get('images', []):
            figures.append(dict(image_shape(pkg, tree, rels, sid, item, Path(planfile).resolve().parent), slide=i))
            sid += 1
        for item in sp.get('tables', []):
            table_shape(tree, sid, item)
            sid += 1
        notes = texts(xml(pkg.parts[source_notes])) if notes_mode == 'preserve' else sp.get('notes', '').strip()
        if not notes:
            raise ValueError('Every slide requires presenter notes: ' + str(i))
        if notes_mode == 'preserve' and sp.get('notes') is not None and sp['notes'] != notes:
            raise ValueError('Planned notes differ from preserved native notes; choose replace explicitly')
        delivered_notes.append(notes)
        refs = []
        for eid in sp.get('evidence_ids', []):
            if eid not in evidence:
                raise ValueError('Unknown evidence id: ' + eid)
            ev = evidence[eid]
            source_info = next((s for s in plan.get('sources', []) if s['id'] == ev['source']), {})
            refs.append(eid + ': ' + source_info.get('path', ev['source']) + ' | ' + ev['locator'])
        note_text = 'Notes\n' + notes + '\n\nSources\n' + ('\n'.join(refs) or 'Framing/administrative page; see claim ledger.')
        note_name = 'ppt/notesSlides/' + prefix + 'Notes' + str(i) + '.xml'
        if notes_mode == 'preserve':
            nr = pkg.getrels(source_notes)
            slide_links = [r for r in nr if r.get('Type') == REL + 'slide']
            if len(slide_links) != 1:
                raise ValueError('Native notes need one unambiguous backlink to their slide')
            slide_links[0].set('Target', '../slides/' + posixpath.basename(name))
            pkg.parts[note_name] = pkg.parts[source_notes]
        else:
            nr = relroot()
            relationship(nr, 'slide', '../slides/' + posixpath.basename(name))
            masters = sorted(n for n in pkg.parts if n.startswith('ppt/notesMasters/') and n.endswith('.xml'))
            if masters:
                relationship(nr, 'notesMaster', '../notesMasters/' + posixpath.basename(masters[0]))
            pkg.parts[note_name] = enc(notes_xml(note_text))
        pkg.parts[relpath(note_name)] = enc(nr)
        pkg.override(note_name, 'application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml')
        relationship(rels, 'notesSlide', '../notesSlides/' + posixpath.basename(note_name))
        pkg.parts[name] = enc(root)
        pkg.parts[relpath(name)] = enc(rels)
        pkg.override(name, 'application/vnd.openxmlformats-officedocument.presentationml.slide+xml')
        rid = relationship(pkg.rels, 'slide', 'slides/' + posixpath.basename(name))
        el = sub(sidlist, 'p:sldId', id=255 + i)
        el.set(q('r:id'), rid)
        changes.append({'slide': i, 'id': sp.get('id', str(i)), 'source_part': source,
                        'layout': sp.get('layout'), 'reason': sp.get('selection_reason'),
                        'edits': touched, 'added_texts': len(sp.get('texts', [])),
                        'added_images': len(sp.get('images', [])), 'added_tables': len(sp.get('tables', [])),
                        'notes_mode': notes_mode, 'source_notes_part': source_notes,
                        'notes_xml_preserved': notes_mode == 'preserve'})
    pkg.override('ppt/presentation.xml', 'application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml')
    pkg.save(out)
    od = Path(out).parent
    dump(od / 'evidence_map.json', {'case_id': plan.get('case_id'), 'sources': plan.get('sources', []),
          'evidence': plan.get('evidence', []), 'slides': [{k: sp.get(k) for k in
          ('id', 'title', 'claims', 'evidence_ids', 'seconds', 'role', 'selection_reason', 'visual_reading', 'layout_review')} for sp in slides]})
    dump(od / 'build_record.json', {'tool': 'evidence-timed-talk 1.2.0', 'base': str(Path(base).resolve()),
          'base_sha256': sha(base), 'plan_sha256': sha(planfile), 'output': str(Path(out).resolve()),
          'output_sha256': sha(out), 'changes': changes, 'figures': figures,
          'audience_brief': {k: plan.get(k) for k in ('audience', 'goal', 'takeaway', 'constraints')},
          'selection': plan.get('selection', []), 'assumptions': plan.get('assumptions', [])})
    (od / 'speaker_notes.md').write_text('\n\n'.join('## ' + str(i) + '. ' + sp.get('title', '') +
         '\nAllocated seconds: ' + str(sp.get('seconds')) + '\n\n' + delivered_notes[i-1] for i, sp in enumerate(slides, 1)), encoding='utf-8')
    dump(od / 'qa.json', plan.get('qa', []))
    (od / 'qa.md').write_text('\n\n'.join('## ' + x['question'] + '\n' + x['answer'] +
         '\nSlides: ' + str(x.get('slides', [])) + '\nEvidence: ' + ', '.join(x.get('evidence_ids', [])) +
         '\nUncertainty: ' + str(x.get('uncertainty', '')) for x in plan.get('qa', [])), encoding='utf-8')
    return {'status': 'built_not_visually_verified', 'file': str(Path(out).resolve()), 'slides': len(slides)}

def run_command(cmd, timeout):
    start = time.monotonic()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
        return {'command': cmd, 'returncode': r.returncode, 'stdout': r.stdout[-8000:],
                'stderr': r.stderr[-8000:], 'elapsed_seconds': round(time.monotonic() - start, 2)}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {'command': cmd, 'returncode': None, 'error': str(e),
                'elapsed_seconds': round(time.monotonic() - start, 2)}

def render(deck, out, timeout=120):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    deck = Path(deck).resolve()
    record = {'deck': str(deck), 'deck_sha256': sha(deck), 'status': 'failed',
              'visual_review': 'not_performed_by_script', 'commands': [], 'files': []}
    office = shutil.which('soffice') or shutil.which('libreoffice')
    raster = shutil.which('pdftoppm')
    if not office or not raster:
        record['error'] = 'Missing renderer: ' + ', '.join(x for x, v in [('LibreOffice', office), ('pdftoppm', raster)] if not v)
        dump(out / 'render.json', record)
        return record
    record['office_version'] = run_command([office, '--version'], 15)
    with tempfile.TemporaryDirectory(prefix='evidence-talk-') as tmp:
        work = Path(tmp)
        profile = (work / 'profile').as_uri()
        export = work / 'export'
        export.mkdir()
        result = run_command([office, '-env:UserInstallation=' + profile, '--headless', '--convert-to',
                              'pdf:impress_pdf_Export:{"ExportHiddenSlides":{"type":"boolean","value":"true"}}',
                              '--outdir', str(export), str(deck)], timeout)
        record['commands'].append(result)
        pdf = export / (deck.stem + '.pdf')
        if result['returncode'] != 0 or not pdf.is_file() or not pdf.read_bytes().startswith(b'%PDF'):
            record['error'] = 'Office did not produce a valid PDF; see commands'
            dump(out / 'render.json', record)
            return record
        final_pdf = out / pdf.name
        shutil.copy2(pdf, final_pdf)
        result = run_command([raster, '-png', '-r', '110', str(pdf), str(export / 'slide')], timeout)
        record['commands'].append(result)
        pages = sorted(export.glob('slide-*.png'), key=lambda p: int(p.stem.split('-')[-1]))
        if result['returncode'] != 0 or not pages:
            record['error'] = 'PDF rasterization failed'
        else:
            record['status'] = 'rendered_not_visually_reviewed'
        for src in [pdf] + pages:
            dest = out / src.name
            if src != pdf:
                shutil.copy2(src, dest)
            record['files'].append({'path': str(dest), 'sha256': sha(dest)})
        record['page_count'] = len(pages)
        pdftotext = shutil.which('pdftotext')
        if pdftotext:
            fresh_text = export / 'rendered_text.txt'
            r = run_command([pdftotext, '-layout', str(final_pdf), str(fresh_text)], 30)
            record['commands'].append(r)
            if r['returncode'] == 0 and fresh_text.is_file():
                shutil.copy2(fresh_text, out / 'rendered_text.txt')
                record['text_file'] = {'path': str(out / 'rendered_text.txt'), 'sha256': sha(fresh_text)}
        fc = shutil.which('fc-match')
        if fc:
            record['font_matches'] = {f: run_command([fc, '-f', '%{family}\n', f], 10).get('stdout', '')
                                      for f in inventory(deck)['fonts'] if not f.startswith('+')}
    dump(out / 'render.json', record)
    return record

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    subs = ap.add_subparsers(dest='cmd', required=True)
    p = subs.add_parser('inspect')
    p.add_argument('file')
    p.add_argument('--out')
    p = subs.add_parser('build')
    p.add_argument('--base', required=True)
    p.add_argument('--plan', required=True)
    p.add_argument('--out', required=True)
    p = subs.add_parser('render')
    p.add_argument('file')
    p.add_argument('--out', required=True)
    p.add_argument('--timeout', type=int, default=120)
    args = ap.parse_args()
    if args.cmd == 'inspect':
        result = inventory(args.file)
        if args.out:
            dump(args.out, result)
    elif args.cmd == 'build':
        result = build(args.base, args.plan, args.out)
    else:
        result = render(args.file, args.out, args.timeout)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result.get('status') == 'failed':
        raise SystemExit(2)

if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, zipfile.BadZipFile, E.XMLSyntaxError) as e:
        print(json.dumps({'status': 'failed', 'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
