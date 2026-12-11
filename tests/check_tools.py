#!/usr/bin/env python3
"""Deterministic helper regressions on fictional inputs; NOT an Agent benchmark."""
import argparse
import copy
from pathlib import Path
import sys
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'examples')]
from demo import template, make_plan
from deck import build, render, read_json, dump, sha, inventory, Package, xml, enc, NS, q, run_command
from audit import audit

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--render', action='store_true', help='Run real LibreOffice/Poppler checks')
    a = ap.parse_args()
    work = Path(a.out).resolve()
    work.mkdir(parents=True, exist_ok=True)
    results = []
    def record(name, passed, detail=None):
        results.append({'name': name, 'passed': bool(passed), 'detail': detail})
    source = work / 'source.md'
    source.write_bytes((ROOT / 'examples/source.md').read_bytes())
    base = work / 'template.pptx'
    template(base)
    plan = make_plan(source, 'lab')
    pf = work / 'plan.json'
    dump(pf, plan)
    deck = work / 'original/talk.pptx'
    build(base, pf, deck)
    r = audit(pf, deck, base)
    record('valid_source_bound_native_deck', not r['errors'], r)
    original_parts = Package(deck).parts
    repeat = work / 'repeat/talk.pptx'
    build(base, pf, repeat)
    record('repeat_has_identical_package_parts', original_parts == Package(repeat).parts)
    iv = inventory(deck)
    record('all_slides_have_native_notes', len(iv['slides']) == 4 and all(s['notes'] for s in iv['slides']))
    record('actual_native_table_present', any(x['type'] == 'graphicFrame' for x in iv['slides'][2]['shapes']))
    for name, mutate, expected in [
        ('unbound_claim', lambda p: p['slides'][1]['claims'][0].update(evidence_ids=[]), 'Unbound factual'),
        ('unknown_evidence', lambda p: p['slides'][1]['evidence_ids'].append('ABSENT'), 'unknown evidence'),
        ('stale_source_version', lambda p: p['sources'][0].update(sha256='0' * 64), 'Source SHA256'),
        ('missing_source_file', lambda p: p['sources'][0].update(path=str(work / 'missing.md')), 'Missing source'),
        ('fabricated_excerpt', lambda p: p['evidence'][0].update(excerpt='There were 900 participants.'), 'excerpt not found'),
        ('over_time', lambda p: p['constraints'].update(talk_seconds=100), 'exceeds talk_seconds'),
        ('wrong_page_count', lambda p: p['constraints'].update(total_slides=5), 'total slide count'),
        ('numeric_mismatch', lambda p: p['slides'][2]['numeric_checks'][0].update(value=9), 'Numeric check disagrees'),
        ('invalid_qa_target', lambda p: p['qa'][0].update(slides=['ABSENT']), 'absent slide')]:
        changed = copy.deepcopy(plan)
        mutate(changed)
        target = work / (name + '.json')
        dump(target, changed)
        r = audit(target, deck, base)
        record(name, any(expected in e for e in r['errors']), r['errors'])
    altered = copy.deepcopy(plan)
    for i, s in enumerate(altered['slides'], 1):
        s.pop('layout', None)
        s['source_slide'] = i
        s['replace'] = []
        s['texts'] = []
        s['images'] = []
        s['tables'] = []
        s['remove_ids'] = []
    altered['slides'][0]['title'] = 'A focused revision keeps the existing evidence and template'
    altered['slides'][0]['replace'] = [{'id': 2, 'text': altered['slides'][0]['title']}]
    altered['slides'][0]['claims'] = [{'text': altered['slides'][0]['title'], 'kind': 'framing'}]
    af = work / 'adapt-plan.json'
    dump(af, altered)
    adapted = work / 'adapted/talk.pptx'
    build(deck, af, adapted)
    r = audit(af, adapted, deck)
    record('targeted_edit_preserves_unrequested_shapes_and_template', not r['errors'], r)
    broken = work / 'broken-table.pptx'
    pkg = Package(deck)
    for n in pkg.slides():
        root = xml(pkg.parts[n])
        for node in root.findall('.//a:graphicData', NS):
            node.set('uri', 'http://schemas.openxmlformats.org/drawingml/2006/main/table')
        pkg.parts[n] = enc(root)
    pkg.save(broken)
    mismatch_render = work / 'stale-render.json'
    dump(mismatch_render, {'deck_sha256': '0' * 64, 'status': 'rendered', 'page_count': 4, 'files': []})
    r = audit(pf, deck, base, mismatch_render)
    record('stale_render_rejected', any('different/stale deck' in e for e in r['errors']))
    with patch('deck.shutil.which', return_value=None):
        r = render(deck, work / 'no-renderer')
    record('missing_renderer_reports_failure', r['status'] == 'failed' and 'Missing renderer' in r['error'], r)
    r = run_command([sys.executable, '-c', 'import time; time.sleep(2)'], 0.05)
    record('actual_subprocess_timeout_captured', r['returncode'] is None and 'timed out' in r.get('error', ''), r)
    missing_image = copy.deepcopy(plan)
    missing_image['slides'][1]['images'] = [{'path': 'missing.png', 'box': [1, 1, 4, 3]}]
    mif = work / 'missing-image.json'
    dump(mif, missing_image)
    try:
        build(base, mif, work / 'missing-image-output/talk.pptx')
        caught = False
    except FileNotFoundError:
        caught = True
    record('missing_figure_is_not_silently_dropped', caught and not (work / 'missing-image-output/talk.pptx').exists())
    if a.render:
        for label, target, pl, bs in [('original', deck, pf, base), ('adapted', adapted, af, deck), ('broken', broken, pf, base)]:
            rr = work / (label + '-previews')
            rendered = render(target, rr)
            r = audit(pl, target, bs, rr / 'render.json')
            dump(rr / 'audit.json', r)
            record(label + '_actual_render', (not r['errors']) if label != 'broken' else
                   any('missing from actual PDF' in e for e in r['errors']), r)
    report = {'kind': 'fictional deterministic helper regression, not official cases or Agent gain',
              'passed': sum(x['passed'] for x in results), 'total': len(results), 'results': results}
    dump(work / 'checks.json', report)
    print({'passed': report['passed'], 'total': report['total'], 'report': str(work / 'checks.json')})
    if report['passed'] != report['total']:
        print([x for x in results if not x['passed']])
        sys.exit(2)

if __name__ == '__main__':
    main()
