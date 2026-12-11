#!/usr/bin/env python3
"""Runnable FICTIONAL interface example. Never load its facts into an official case."""
import argparse
import copy
from pathlib import Path
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from deck import E, NS, REL, q, sub, enc, text_shape, relroot, relationship, dump, sha, build, render

def tree_root(tag):
    root = E.Element(q(tag), nsmap={'p': NS['p'], 'a': NS['a'], 'r': NS['r']})
    tree = sub(sub(root, 'p:cSld'), 'p:spTree')
    nv = sub(tree, 'p:nvGrpSpPr')
    sub(nv, 'p:cNvPr', id='1', name='')
    sub(nv, 'p:cNvGrpSpPr')
    sub(nv, 'p:nvPr')
    sub(tree, 'p:grpSpPr')
    return root, tree

def template(path):
    """Original tiny master/layout template, written as native OOXML, no bundled binary."""
    parts = {}
    master, tree = tree_root('p:sldMaster')
    text_shape(tree, 2, {'text': 'FICTIONAL INTERFACE DEMO  |  Evidence-timed talk', 'box': [0.6, 7.05, 11.8, 0.25],
                         'font': 'Liberation Sans', 'font_size': 11, 'color': '475569'})
    sub(master, 'p:clrMap', bg1='lt1', tx1='dk1', bg2='lt2', tx2='dk2', accent1='accent1', accent2='accent2',
        accent3='accent3', accent4='accent4', accent5='accent5', accent6='accent6', hlink='hlink', folHlink='folHlink')
    ml = sub(master, 'p:sldLayoutIdLst')
    mr = relroot()
    for i in [1, 2]:
        layout, lt = tree_root('p:sldLayout')
        layout.set('type', 'title' if i == 1 else 'obj')
        layout.set('preserve', '1')
        layout.set('name', 'Demo cover' if i == 1 else 'Demo evidence')
        for sid, typ, txt, b, fs in [(2, 'title', 'Sample title', [0.6, 0.45, 12.0, 0.95], 30),
                                    (3, 'body', 'Sample body', [0.7, 1.7, 11.9, 4.8], 24)]:
            sp = text_shape(lt, sid, {'text': txt, 'box': b, 'font': 'Liberation Sans',
                                    'font_size': fs, 'color': '102B46', 'bold': sid == 2})
            sub(sp.find('p:nvSpPr/p:nvPr', NS), 'p:ph', type=typ, idx=sid - 2)
        sub(layout, 'p:clrMapOvr').append(E.Element(q('a:masterClrMapping')))
        name = 'ppt/slideLayouts/slideLayout' + str(i) + '.xml'
        parts[name] = enc(layout)
        lr = relroot()
        relationship(lr, 'slideMaster', '../slideMasters/slideMaster1.xml')
        parts['ppt/slideLayouts/_rels/slideLayout' + str(i) + '.xml.rels'] = enc(lr)
        rid = relationship(mr, 'slideLayout', '../slideLayouts/slideLayout' + str(i) + '.xml')
        el = sub(ml, 'p:sldLayoutId', id=2147483648 + i)
        el.set(q('r:id'), rid)
    styles = sub(master, 'p:txStyles')
    for name in ['titleStyle', 'bodyStyle', 'otherStyle']:
        st = sub(styles, 'p:' + name)
        p = sub(st, 'a:lvl1pPr')
        rp = sub(p, 'a:defRPr', sz='2400')
        sub(rp, 'a:latin', typeface='Liberation Sans')
        sub(rp, 'a:ea', typeface='Noto Sans CJK SC')
    relationship(mr, 'theme', '../theme/theme1.xml')
    parts['ppt/slideMasters/slideMaster1.xml'] = enc(master)
    parts['ppt/slideMasters/_rels/slideMaster1.xml.rels'] = enc(mr)
    theme = E.Element(q('a:theme'), nsmap={'a': NS['a']}, name='Fictional Demo Theme')
    te = sub(theme, 'a:themeElements')
    cs = sub(te, 'a:clrScheme', name='Demo')
    colors = {'dk1': '102B46', 'lt1': 'FFFFFF', 'dk2': '334155', 'lt2': 'F1F5F9', 'accent1': '167D8D',
              'accent2': 'B35C23', 'accent3': '6B7280', 'accent4': '8B5CF6', 'accent5': '14B8A6',
              'accent6': 'EF4444', 'hlink': '2563EB', 'folHlink': '7C3AED'}
    for key, color in colors.items():
        sub(sub(cs, 'a:' + key), 'a:srgbClr', val=color)
    fs = sub(te, 'a:fontScheme', name='Demo')
    for typ in ['majorFont', 'minorFont']:
        f = sub(fs, 'a:' + typ)
        sub(f, 'a:latin', typeface='Liberation Sans')
        sub(f, 'a:ea', typeface='Noto Sans CJK SC')
        sub(f, 'a:cs', typeface='Liberation Sans')
    fmt = sub(te, 'a:fmtScheme', name='Demo')
    for typ in ['fillStyleLst', 'lnStyleLst', 'effectStyleLst', 'bgFillStyleLst']:
        holder = sub(fmt, 'a:' + typ)
        for _ in range(3):
            if typ == 'effectStyleLst':
                sub(sub(holder, 'a:effectStyle'), 'a:effectLst')
            else:
                parent = sub(holder, 'a:ln', w='12700') if typ == 'lnStyleLst' else holder
                sub(sub(parent, 'a:solidFill'), 'a:schemeClr', val='phClr')
    sub(theme, 'a:objectDefaults')
    sub(theme, 'a:extraClrSchemeLst')
    parts['ppt/theme/theme1.xml'] = enc(theme)
    pres = E.Element(q('p:presentation'), nsmap={'p': NS['p'], 'a': NS['a'], 'r': NS['r']})
    pr = relroot()
    rid = relationship(pr, 'slideMaster', 'slideMasters/slideMaster1.xml')
    el = sub(sub(pres, 'p:sldMasterIdLst'), 'p:sldMasterId', id='2147483648')
    el.set(q('r:id'), rid)
    sub(pres, 'p:sldIdLst')
    sub(pres, 'p:sldSz', cx='12192000', cy='6858000', type='screen16x9')
    sub(pres, 'p:notesSz', cx='6858000', cy='9144000')
    parts['ppt/presentation.xml'] = enc(pres)
    parts['ppt/_rels/presentation.xml.rels'] = enc(pr)
    rootrels = relroot()
    relationship(rootrels, 'officeDocument', 'ppt/presentation.xml')
    parts['_rels/.rels'] = enc(rootrels)
    ct = E.Element(q('ct:Types'), nsmap={None: NS['ct']})
    sub(ct, 'ct:Default', Extension='rels', ContentType='application/vnd.openxmlformats-package.relationships+xml')
    sub(ct, 'ct:Default', Extension='xml', ContentType='application/xml')
    for name in parts:
        if name.endswith('.rels'):
            continue
        kind = ('presentation.main' if name == 'ppt/presentation.xml' else
                'slideMaster' if 'slideMasters/' in name else 'slideLayout' if 'slideLayouts/' in name else None)
        content = ('application/vnd.openxmlformats-officedocument.presentationml.' + kind + '+xml'
                   if kind else 'application/vnd.openxmlformats-officedocument.theme+xml')
        sub(ct, 'ct:Override', PartName='/' + name, ContentType=content)
    parts['[Content_Types].xml'] = enc(ct)
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)

def make_plan(source, audience):
    evidence = [
        {'id': 'E1', 'source': 'toy', 'locator': 'Method, paragraph 1',
         'excerpt': 'The baseline setting and revised setting each have 12 illustrative trials on one bench.'},
        {'id': 'E2', 'source': 'toy', 'locator': 'Table 1, Baseline and Revised rows',
         'excerpt': '| Baseline | 6 | 12 |\n| Revised | 8 | 12 |', 'data': {'baseline': 6, 'revised': 8, 'trials': 12}},
        {'id': 'E3', 'source': 'toy', 'locator': 'Limitations, paragraph 1',
         'excerpt': 'No uncertainty interval, significance test, randomization evidence, mechanism experiment or external validation is supplied.'}]
    def slide(sid, title, seconds, notes, ev, body=None, table=False):
        d = {'id': sid, 'title': title, 'role': 'main', 'seconds': seconds,
             'layout': 'ppt/slideLayouts/slideLayout2.xml', 'selection_reason': '',
             'replace': [{'id': 2, 'text': title}], 'evidence_ids': ev,
             'claims': [{'text': title, 'strength': 'direct', 'evidence_ids': ev}], 'notes': notes,
             'texts': [{'text': 'Fictional example source: ' + '; '.join(e['locator'] for e in evidence if e['id'] in ev),
                        'box': [0.7, 6.55, 11.8, 0.35], 'font_size': 11, 'font': 'Liberation Sans', 'color': '475569'}]}
        if body:
            d['replace'].append({'id': 3, 'text': body})
            d['claims'].extend({'text': t, 'strength': 'direct', 'evidence_ids': ev} for t in body.split('\n'))
        if table:
            d['remove_ids'] = [3]
            d['tables'] = [{'rows': [['Setting', 'Successes / trials'], ['Baseline', '6/12'], ['Revised', '8/12']],
                            'box': [0.9, 2.1, 11.5, 2.3], 'font': 'Liberation Sans', 'font_size': 25,
                            'column_widths': [6, 5.5]}]
            d['texts'].append({'text': 'Descriptive counts only; no significance or causal claim.',
                               'box': [0.9, 4.9, 11.5, 0.7], 'font_size': 22, 'color': '102B46', 'font': 'Liberation Sans'})
            d['numeric_checks'] = [{'evidence_id': 'E2', 'key': 'baseline', 'value': 6, 'display': '6/12'},
                                   {'evidence_id': 'E2', 'key': 'revised', 'value': 8, 'display': '8/12'}]
            d['claims'] += [{'text': 'Baseline: 6/12; revised: 8/12', 'strength': 'direct', 'evidence_ids': ['E2']},
                             {'text': 'No significance or causal conclusion is established', 'strength': 'direct', 'evidence_ids': ['E3']}]
        return d
    method = slide('method', 'Each setting has 12 illustrative trials on one bench', 50,
                   'Start with the comparison unit: one bench, two settings. Equal trial counts do not establish randomization or independence. This matters when interpreting the counts on the next page.',
                   ['E1', 'E3'], 'One bench; two settings\nAllocation and independence are not specified')
    counts = slide('counts', 'The revised setting has 8 successes versus 6 in the example', 50,
                   'Read the two rows with the same denominator of twelve. The difference is descriptive. We have no uncertainty interval or significance test, and cannot infer a mechanism or causal benefit.',
                   ['E2', 'E3'], table=True)
    limits = slide('limits', 'The example does not establish a causal or deployment benefit', 45,
                   'The boundary is the decision point. This source gives no randomization evidence, mechanism experiment or external validation. Present that absence as a limit, not as proof of no possible effect.',
                   ['E3'], 'No randomization evidence or mechanism experiment\nNo uncertainty interval or external validation')
    opening = slide('opening', 'An illustrative comparison asks what the evidence supports', 25,
                    'All counts here are invented for an interface demonstration. The aim is to separate a reported comparison from a causal or deployment claim.', ['E1', 'E3'],
                    'Fictional interface demonstration\nNot an experiment, paper, official case or benchmark')
    opening['claims'] = [{'text': opening['title'], 'kind': 'framing'}]
    if audience == 'lab':
        slides = [opening, method, counts, limits]
        goal = 'Help lab colleagues identify which design information is missing before interpreting the comparison.'
        seconds = 180
        order_reason = 'Method precedes result because colleagues need to inspect design validity.'
    else:
        slides = [opening, counts, method, limits]
        goal = 'Help reviewers distinguish the descriptive result from unsupported deployment and causal claims.'
        seconds = 140
        for sp, duration in zip(slides, [20, 45, 30, 40]):
            sp['seconds'] = duration
        order_reason = 'The descriptive result precedes method detail to address the review early; the validity boundary closes the talk.'
        method['notes'] = 'This method check explains why the earlier claim remained descriptive: the example uses one bench and does not specify allocation or independence. Close next with the resulting validity boundary.'
    for sp in slides:
        sp['selection_reason'] = order_reason
    return {'case_id': 'fictional-interface-' + audience, 'audience': audience, 'goal': goal,
            'takeaway': 'A descriptive count difference does not establish causal or deployment benefit.',
            'constraints': {'total_slides': 4, 'talk_seconds': seconds, 'qa_seconds': 60},
            'sources': [{'id': 'toy', 'path': str(source.resolve()), 'sha256': sha(source)}],
            'evidence': evidence, 'slides': slides, 'assumptions': ['Talk time excludes Q&A; fictional example only'],
            'selection': [{'topic': 'Mechanism details', 'decision': 'omit', 'audience_reason': 'Source provides no mechanism experiment'},
                          {'topic': 'Counts and validity boundary', 'decision': 'main', 'audience_reason': order_reason},
                          {'topic': 'External deployment', 'decision': 'qa', 'audience_reason': 'Prepare a clear answer about missing validation'}],
            'qa': [
                {'question': 'Does this establish a mechanism?', 'answer': 'No mechanism experiment is supplied.', 'slides': ['limits'], 'evidence_ids': ['E3'], 'uncertainty': 'Cannot infer a mechanism.'},
                {'question': 'What is the sample size?', 'answer': 'Twelve illustrative trials per setting, on one bench.', 'slides': ['method'], 'evidence_ids': ['E1'], 'uncertainty': 'Independence is unspecified.'},
                {'question': 'Is the comparison randomized?', 'answer': 'The supplied material does not specify allocation.', 'slides': ['method'], 'evidence_ids': ['E3'], 'uncertainty': 'No randomization evidence.'},
                {'question': 'Can the setting be deployed?', 'answer': 'This fictional source contains no external validation or deployment test.', 'slides': ['limits'], 'evidence_ids': ['E3'], 'uncertainty': 'No deployment conclusion is supported.'}]}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True, help='Separate example working directory; not the submission directory')
    ap.add_argument('--audience', choices=['lab', 'review'], default='lab')
    ap.add_argument('--render', action='store_true')
    a = ap.parse_args()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = out / 'source.md'
    source.write_bytes((Path(__file__).parent / 'source.md').read_bytes())
    base = out / 'template.pptx'
    template(base)
    plan = make_plan(source, a.audience)
    dump(out / 'plan.json', plan)
    print(build(base, out / 'plan.json', out / 'output/talk.pptx'))
    if a.render:
        report = render(out / 'output/talk.pptx', out / 'output/previews')
        print(report['status'])
        if report['status'] == 'failed':
            sys.exit(2)

if __name__ == '__main__':
    main()
