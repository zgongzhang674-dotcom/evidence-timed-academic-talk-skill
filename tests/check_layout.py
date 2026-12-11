#!/usr/bin/env python3
"""Observable regressions for geometry and covering objects; no quality-score claim."""
import argparse
import base64
import copy
from pathlib import Path
import sys
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'examples')]
from demo import template, make_plan
from deck import Package, build, inventory, xml, enc, NS, q, sub, text_shape, dump, sha, image_size
from layout_check import review_layout
from audit import audit


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    work = Path(ap.parse_args().out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    results = []
    def check(name, condition, detail=None):
        results.append({'name': name, 'passed': bool(condition), 'detail': detail})
    source = work / 'source.md'
    source.write_bytes((ROOT / 'examples/source.md').read_bytes())
    base = work / 'template.pptx'
    template(base)
    plan = make_plan(source, 'lab')
    pf = work / 'plan.json'
    dump(pf, plan)
    original = work / 'original.pptx'
    build(base, pf, original)
    inv = inventory(original)
    table = next(s for s in inv['slides'][2]['shapes'] if s['type'] == 'graphicFrame')
    check('native_table_frame_geometry', table['box_inches'] == [0.9, 2.1, 11.5, 2.3], table['box_inches'])
    pkg = Package(original)
    part = pkg.slides()[0]
    root = xml(pkg.parts[part])
    title = next(s for s in root.findall('p:cSld/p:spTree/p:sp', NS) if s.find('.//p:cNvPr', NS).get('id') == '2')
    title.find('p:spPr', NS).remove(title.find('p:spPr/a:xfrm', NS))
    pkg.parts[part] = enc(root)
    inherited = work / 'inherited.pptx'
    pkg.save(inherited)
    shape = next(s for s in inventory(inherited)['slides'][0]['shapes'] if s['id'] == 2)
    check('slide_inherits_geometry_by_layout_idx', shape['box_inches'] == [0.6, 0.45, 12, 0.95]
          and shape['geometry_source'] == 'placeholder_inheritance', shape)
    xf = sub(title.find('p:spPr', NS), 'a:xfrm')
    sub(xf, 'a:off', x=1097280, y=502920)
    pkg.parts[part] = enc(root)
    partial = work / 'partial-transform.pptx'
    pkg.save(partial)
    shape = next(s for s in inventory(partial)['slides'][0]['shapes'] if s['id'] == 2)
    check('direct_position_preserves_inherited_size', shape['box_inches'] == [1.2, 0.55, 12, 0.95], shape)
    pkg = Package(base)
    layout_part = 'ppt/slideLayouts/slideLayout2.xml'
    layout = xml(pkg.parts[layout_part])
    body = next(s for s in layout.findall('p:cSld/p:spTree/p:sp', NS) if s.find('.//p:ph', NS).get('type') == 'body')
    body.find('p:spPr', NS).remove(body.find('p:spPr/a:xfrm', NS))
    pkg.parts[layout_part] = enc(layout)
    master_part = 'ppt/slideMasters/slideMaster1.xml'
    master = xml(pkg.parts[master_part])
    body = text_shape(master.find('p:cSld/p:spTree', NS), 9,
                      {'text': 'Master placeholder', 'box': [0.8, 1.6, 11.5, 4.9], 'font_size': 24})
    sub(body.find('p:nvSpPr/p:nvPr', NS), 'p:ph', type='body', idx='99')
    pkg.parts[master_part] = enc(master)
    masterbase = work / 'master-inherited-template.pptx'
    pkg.save(masterbase)
    info = inventory(masterbase)
    lay = next(s for s in info['layouts'] if s['part'] == layout_part)
    shape = next(s for s in lay['shapes'] if s['id'] == 3)
    check('layout_inherits_master_by_type_not_idx', shape['box_inches'] == [0.8, 1.6, 11.5, 4.9], shape)

    # A tiny opaque PNG is a test fixture, not scientific artwork.
    png = work / 'opaque.png'
    invalid = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADUlEQVQIHWP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC')
    try:
        image_size(invalid)
        rejected = False
    except ValueError:
        rejected = True
    check('broken_png_checksum_rejected_before_insertion', rejected)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    png.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
                    + chunk(b'IDAT', zlib.compress(b'\x00\xff\xff\xff')) + chunk(b'IEND', b''))
    overlap = copy.deepcopy(plan)
    overlap['slides'][0]['replace'] = overlap['slides'][0]['replace'][:1]
    overlap['slides'][0]['remove_ids'] = [3]
    overlap['slides'][0]['texts'] = [{'text': 'Caption to inspect', 'box': [1.2, 4.0, 2.5, 0.3]}]
    overlap['slides'][0]['images'] = [{'path': str(png), 'box': [1, 2, 3, 3]}]
    op = work / 'overlap.json'
    dump(op, overlap)
    od = work / 'overlap.pptx'
    build(base, op, od)
    findings = review_layout(inventory(od))['candidates']
    pair = next((x for x in findings if x['slide'] == 1 and x['kind'] == 'image_over_text'), None)
    check('later_image_covering_caption_is_reported', pair is not None, pair)
    check('audit_propagates_overlap_warning', any('Layout overlap' in s for s in audit(op, od, base)['warnings']))
    overlap['slides'][0]['layout_review'] = [{'shape_ids': pair['shape_ids'], 'disposition': 'intentional', 'reason': ''}]
    dump(op, overlap)
    check('empty_reason_does_not_clear_review', any('Layout overlap' in s for s in audit(op, od, base)['warnings']))
    fixed = copy.deepcopy(overlap)
    fixed['slides'][0]['texts'][0]['box'][1] = 5.3
    fixed['slides'][0].pop('layout_review')
    fp = work / 'fixed.json'
    dump(fp, fixed)
    fd = work / 'fixed.pptx'
    build(base, fp, fd)
    check('separated_caption_clears_candidate', not review_layout(inventory(fd))['candidates'])
    dump(str(png) + '.source.json', {'output_sha256': '0' * 64})
    try:
        build(base, fp, work / 'stale-crop.pptx')
        rejected = False
    except ValueError as exc:
        rejected = 'Crop provenance' in str(exc)
    check('stale_crop_provenance_rejected', rejected and not (work / 'stale-crop.pptx').exists())
    report = {'passed': sum(x['passed'] for x in results), 'total': len(results), 'results': results,
              'kind': 'Local mechanical regressions; not an Agent or presentation-quality benchmark'}
    dump(work / 'checks.json', report)
    print({'passed': report['passed'], 'total': report['total']})
    if report['passed'] != report['total']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
