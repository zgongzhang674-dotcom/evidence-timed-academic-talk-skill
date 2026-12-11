#!/usr/bin/env python3
"""Mechanical checks, never a scientific/visual quality score. Version 1.1.0."""
import argparse
import json
from pathlib import Path
import re
import sys
import unicodedata
from deck import Package, NS, REL, E, xml, sha, dump, read_json, resolve, inventory, select_child
from layout_check import review_layout
from source_check import check_pdf_evidence

def normalized(s):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(s))).casefold()

def audit(planfile, deck, base=None, render=None, case=None, result=None):
    plan = read_json(planfile)
    errors, warnings = [], []
    checks = {}
    def fail(message):
        errors.append(message)
    slides = plan.get('slides', [])
    ids = [s.get('id') for s in slides]
    if len(ids) != len(set(ids)) or None in ids:
        fail('Slide IDs must be present and unique')
    evidence = {x['id']: x for x in plan.get('evidence', [])}
    if len(evidence) != len(plan.get('evidence', [])):
        fail('Duplicate evidence IDs')
    sources = {s['id']: s for s in plan.get('sources', [])}
    if len(sources) != len(plan.get('sources', [])):
        fail('Duplicate source IDs')
    source_hashes, source_text, source_paths = {}, {}, {}
    for sid, s in sources.items():
        p = Path(s['path'])
        if not p.is_absolute():
            p = Path(planfile).resolve().parent / p
        if not p.is_file():
            fail('Missing source: ' + str(p))
            continue
        source_hashes[sid] = sha(p)
        source_paths[sid] = p
        if not s.get('sha256') or s['sha256'] != source_hashes[sid]:
            fail('Source SHA256 absent/stale: ' + sid)
        if p.suffix.lower() in ('.txt', '.md', '.csv', '.tsv'):
            source_text[sid] = p.read_text(encoding='utf-8-sig')
    for eid, ev in evidence.items():
        if ev.get('source') not in sources:
            fail('Unknown source for evidence: ' + eid)
        if not ev.get('locator') or not (ev.get('excerpt') or ev.get('data')):
            fail('Evidence needs a precise locator and excerpt/data: ' + eid)
        text = source_text.get(ev.get('source'))
        if text is not None and ev.get('excerpt') and normalized(ev['excerpt']) not in normalized(text):
            fail('Evidence excerpt not found in text source: ' + eid)
    pdf_review = check_pdf_evidence(evidence, source_paths)
    errors.extend(pdf_review['errors'])
    warnings.extend(pdf_review['warnings'])
    checks['pdf_evidence_locators'] = pdf_review
    if not plan.get('audience') or not plan.get('goal'):
        fail('Audience and observable report goal required')
    if not plan.get('selection'):
        warnings.append('No explicit content-selection/omission record')
    c = plan.get('constraints', {})
    main = [s for s in slides if s.get('role', 'main') != 'backup']
    if any(not isinstance(s.get('seconds'), (int, float)) or s['seconds'] < 0 for s in slides):
        fail('Each slide needs nonnegative numeric seconds')
    seconds = sum(s.get('seconds', 0) for s in main if isinstance(s.get('seconds', 0), (int, float)))
    if c.get('talk_seconds') is None:
        fail('Missing usable talk_seconds')
    elif seconds > c['talk_seconds']:
        fail('Allocated main-slide time exceeds talk_seconds')
    elif c['talk_seconds'] > 0 and seconds < 0.6 * c['talk_seconds']:
        warnings.append('Allocated talk uses less than 60% of available time; explain pacing')
    if c.get('total_slides') is not None and len(slides) != c['total_slides']:
        fail('Fixed total slide count violated')
    if c.get('main_slides') is not None and len(main) != c['main_slides']:
        fail('Fixed main slide count violated')
    checks['timing'] = {'allocated_seconds': seconds, 'budget_seconds': c.get('talk_seconds'),
                        'qa_seconds': c.get('qa_seconds'), 'type': 'allocation_not_measured_rehearsal'}
    inv = inventory(deck)
    layout = review_layout(inv)
    for candidate in layout['candidates']:
        idx = candidate['slide'] - 1
        dispositions = slides[idx].get('layout_review', []) if idx < len(slides) else []
        approved = next((d for d in dispositions if set(d.get('shape_ids', [])) == set(candidate['shape_ids'])
                         and d.get('disposition') == 'intentional' and d.get('reason', '').strip()), None)
        if approved:
            candidate['disposition'] = 'declared_intentional'
            candidate['reason'] = approved['reason']
        else:
            warnings.append('Layout overlap needs visual review: slide ' + str(candidate['slide']) +
                            ' shapes ' + str(candidate['shape_ids']) + ' / ' + candidate['kind'])
    if layout['unresolved_shapes']:
        warnings.append('Some grouped/rotated/inherited geometry requires native or visual inspection')
    checks['layout_review_candidates'] = layout
    pkg = Package(deck)
    active_parts = pkg.slides()
    if len(inv['slides']) != len(slides):
        fail('Actual deck/plan slide count mismatch')
    claim_count = 0
    for i, sp in enumerate(slides):
        tag = sp.get('id', str(i + 1))
        refs = set(sp.get('evidence_ids', []))
        if not refs.issubset(evidence):
            fail('Slide references unknown evidence: ' + tag)
        claims = sp.get('claims', [])
        if not claims:
            fail('Missing claims or explicit framing record: ' + tag)
        for claim in claims:
            claim_count += 1
            if claim.get('kind', 'factual') == 'framing':
                continue
            bound = claim.get('evidence_ids', [])
            if not bound or not set(bound).issubset(evidence):
                fail('Unbound factual claim: ' + tag + ' / ' + claim.get('text', ''))
            if not set(bound).issubset(refs):
                fail('Claim evidence absent from slide notes references: ' + tag)
            if claim.get('strength') not in ('direct', 'inference', 'hypothesis', 'missing'):
                fail('Missing/invalid claim strength: ' + tag)
        if i >= len(inv['slides']):
            continue
        actual = inv['slides'][i]
        visible = normalized(' '.join(s['text'] for s in actual['shapes']))
        if sp.get('title') and normalized(sp['title']) not in visible:
            fail('Planned title missing from saved slide: ' + tag)
        if sp.get('notes_mode') == 'preserve':
            if not base:
                fail('Preserved native notes require --base for verification: ' + tag)
            if not actual['notes'].strip():
                fail('Preserved native notes are empty: ' + tag)
        elif not sp.get('notes') or normalized(sp.get('notes', '')) not in normalized(actual['notes']):
            fail('Native notes absent or inconsistent with plan: ' + tag)
        elif normalized(sp['notes']) in visible:
            warnings.append('Notes appear to repeat visible content: ' + tag)
        for check in sp.get('numeric_checks', []):
            ev = evidence.get(check.get('evidence_id'), {})
            value = ev.get('data', {}).get(check.get('key'))
            if value is None or value != check.get('value'):
                fail('Numeric check disagrees with ledger data: ' + tag + ' / ' + str(check))
            if check.get('display') and normalized(check['display']) not in visible:
                fail('Expected numeric display absent: ' + tag + ' / ' + check['display'])
        w, h = inv['size_inches']
        for shape in actual['shapes']:
            b = shape['box_inches']
            if b and (b[0] < -0.05 or b[1] < -0.05 or b[0] + b[2] > w + 0.05 or b[1] + b[3] > h + 0.05):
                warnings.append('Shape extends beyond slide: ' + tag + ' / ' + str(shape['id']))
        note = sp.get('notes', actual['notes'] if sp.get('notes_mode') == 'preserve' else '')
        chinese = len(re.findall(r'[\u3400-\u9fff]', note))
        words = len(re.findall(r'[A-Za-z0-9]+(?:[-\'][A-Za-z0-9]+)*', note))
        estimated = chinese / 240 * 60 + words / 130 * 60 + sp.get('pause_seconds', 0)
        if sp.get('role', 'main') != 'backup' and estimated > sp.get('seconds', 0) * 1.25:
            warnings.append('Spoken-note estimate exceeds allocation; rehearse/simplify: ' + tag)
    # Check all package relationships, including notes, charts and media.
    broken = []
    for name, data in pkg.parts.items():
        if name.endswith('.rels'):
            part = '' if name == '_rels/.rels' else name.replace('/_rels/', '/')[:-5]
            for r in xml(data):
                if r.get('TargetMode') == 'External':
                    continue
                target = resolve(part, r.get('Target', ''))
                if target not in pkg.parts:
                    broken.append(name + ' -> ' + target)
    if broken:
        fail('Broken package relationships: ' + '; '.join(broken[:15]))
    for part in active_parts:
        root = xml(pkg.parts[part])
        shapeids = [x.get('id') for x in root.findall('.//p:cNvPr', NS)]
        if len(shapeids) != len(set(shapeids)):
            fail('Duplicate shape IDs in ' + part)
        if not any(r.get('Type') == REL + 'slideLayout' for r in pkg.getrels(part)):
            fail('Missing real layout relationship: ' + part)
    if base:
        original = inventory(base)
        changed = [n for n, v in original['protected_parts'].items() if inv['protected_parts'].get(n) != v]
        checks['protected_parts_compared'] = len(original['protected_parts'])
        checks['protected_parts_changed'] = changed
        if changed:
            fail('Template master/layout/theme changed: ' + ', '.join(changed))
        if original['size_inches'] != inv['size_inches']:
            fail('Template slide dimensions changed')
        # For cloned slides, unrequested shape changes must not disappear behind a passed hash check.
        bp = Package(base)
        bparts = bp.slides()
        for i, sp in enumerate(slides[:len(active_parts)]):
            if 'source_slide' not in sp:
                continue
            index = int(sp['source_slide']) - 1
            if not 0 <= index < len(bparts):
                fail('Invalid source slide index')
                continue
            oldroot = xml(bp.parts[bparts[index]])
            newroot = xml(pkg.parts[active_parts[i]])
            def shapes(root):
                return {x.find('.//p:cNvPr', NS).get('id'): x for x in root.findall('p:cSld/p:spTree/*', NS)
                        if x.find('.//p:cNvPr', NS) is not None}
            old, new = shapes(oldroot), shapes(newroot)
            touched = {str(x['id']) for x in sp.get('replace', [])} | {str(x) for x in sp.get('remove_ids', [])}
            for sid, shape in old.items():
                if sid not in touched and (sid not in new or E.tostring(shape, method='c14n') != E.tostring(new[sid], method='c14n')):
                    fail('Unrequested shape changed: slide ' + str(i + 1) + ' id ' + sid)
            patched = {str(x['id']) for x in sp.get('replace', []) if 'old_text' in x}
            full_replaced = {str(x['id']) for x in sp.get('replace', []) if 'text' in x}
            for sid in patched - full_replaced:
                if sid not in old or sid not in new:
                    fail('Patched shape missing: ' + sid)
                    continue
                # Independent invariant: only text-node values may change in a narrow patch.
                a, b = xml(E.tostring(old[sid])), xml(E.tostring(new[sid]))
                for root in (a, b):
                    for change in sp.get('replace', []):
                        if str(change['id']) == sid and 'old_text' in change:
                            target = select_child(root, change.get('child_path', []))
                            for t in target.findall('.//a:t', NS):
                                t.text = ''
                if E.tostring(a, method='c14n') != E.tostring(b, method='c14n'):
                    fail('Text patch changed run/paragraph formatting or other XML: slide ' + str(i + 1) + ' id ' + sid)
            if sp.get('notes_mode') == 'preserve':
                def note_part(package, slide):
                    return next((resolve(slide, r.get('Target')) for r in package.getrels(slide)
                                 if r.get('Type') == REL + 'notesSlide'), None)
                old_note, new_note = note_part(bp, bparts[index]), note_part(pkg, active_parts[i])
                if not old_note or not new_note or bp.parts[old_note] != pkg.parts[new_note]:
                    fail('Native notes XML changed despite notes_mode=preserve: slide ' + str(i + 1))
    for qa in plan.get('qa', []):
        if not qa.get('answer') or not qa.get('question'):
            fail('Incomplete Q&A entry')
        if not set(qa.get('slides', [])).issubset(ids):
            fail('Q&A refers to absent slide')
        if not set(qa.get('evidence_ids', [])).issubset(evidence):
            fail('Q&A refers to absent evidence')
        if not qa.get('evidence_ids') and not qa.get('cannot_answer_from_source'):
            warnings.append('Q&A answer has no supporting evidence')
    if not plan.get('qa'):
        warnings.append('No Q&A preparation')
    if render:
        rr = read_json(render)
        if rr.get('deck_sha256') != sha(deck):
            fail('Render record is for a different/stale deck version')
        if rr.get('status') not in ('rendered_not_visually_reviewed', 'rendered'):
            fail('Actual rendering failed or incomplete')
        if rr.get('page_count') != len(slides):
            fail('Rendered page count differs from planned total; check hidden pages/export settings')
        for f in rr.get('files', []):
            p = Path(f['path'])
            if not p.is_file() or sha(p) != f['sha256']:
                fail('Missing/stale rendered artifact: ' + str(p))
        checks['render'] = {'status': rr.get('status'), 'page_count': rr.get('page_count')}
        required_fonts = c.get('required_fonts', [])
        font_matches = rr.get('font_matches', {})
        checks['required_font_matches'] = {f: font_matches.get(f) for f in required_fonts}
        for font in required_fonts:
            matched = font_matches.get(font)
            if not matched:
                warnings.append('Required font matching unverified; inspect renderer/native font resolution: ' + font)
            elif normalized(font) not in {normalized(x) for x in matched.strip().split(',')}:
                fail('Required font substituted: ' + font + ' -> ' + matched.strip())
        text_record = rr.get('text_file')
        rendered_text = Path(text_record['path']) if text_record else None
        if text_record and (not rendered_text.is_file() or sha(rendered_text) != text_record['sha256']):
            fail('PDF text extraction file missing/stale')
        elif rendered_text is not None and rendered_text.is_file():
            pages = rendered_text.read_text(encoding='utf-8').split('\f')
            for i, part in enumerate(active_parts):
                if i >= len(pages):
                    fail('Rendered text has too few pages')
                    break
                page_text = normalized(pages[i])
                # Check each run rather than assuming PDF text extraction preserves reading order.
                expected = [x.text or '' for x in xml(pkg.parts[part]).findall('.//a:t', NS)]
                for text in expected:
                    if len(normalized(text)) >= 2 and normalized(text) not in page_text:
                        fail('Visible text missing from actual PDF page ' + str(i + 1) + ': ' + text[:100])
        else:
            warnings.append('No PDF text extraction; visually verify all native text/table values')
    else:
        warnings.append('Render record not supplied; rendering is not verified')
    if case and result:
        raw, output = read_json(case), read_json(result)
        if output.get('case_id') != raw.get('case_id'):
            fail('Original case_id not retained')
        contract = raw.get('output_contract')
        if isinstance(contract, dict) and ('properties' in contract or '$schema' in contract):
            try:
                import jsonschema
                jsonschema.validate(output, contract)
                checks['output_schema'] = 'validated_using_jsonschema'
            except ImportError:
                warnings.append('jsonschema unavailable; original result contract needs manual validation')
            except Exception as exc:
                fail('Original output schema: ' + str(exc)[:1500])
        else:
            warnings.append('Non-JSON-Schema output_contract: manually map EVERY original field, including nested fields')
    checks.update({'slides': len(inv['slides']), 'claim_records': claim_count, 'evidence_records': len(evidence),
                   'source_hashes': source_hashes, 'deck_sha256': sha(deck)})
    return {'status': 'mechanical_checks_passed' if not errors else 'failed', 'checks': checks,
            'errors': errors, 'warnings': warnings,
            'limits': ['No scientific entailment proof', 'No automated visual approval',
                       'No measured rehearsal', 'Contract completeness is not implied unless explicitly validated']}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ('plan', 'deck', 'out'):
        ap.add_argument('--' + arg, required=True)
    for arg in ('base', 'render', 'case', 'result'):
        ap.add_argument('--' + arg)
    a = ap.parse_args()
    report = audit(a.plan, a.deck, a.base, a.render, a.case, a.result)
    dump(a.out, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report['errors'] else 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError, KeyError) as e:
        print(json.dumps({'status': 'audit_failed', 'error': str(e)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
