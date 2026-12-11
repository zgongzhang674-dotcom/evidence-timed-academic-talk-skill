#!/usr/bin/env python3
"""Narrow-edit and PDF-locator regressions on original fictional fixtures."""
import argparse
import copy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'examples')]
from deck import (Package, NS, E, q, xml, enc, dump, read_json, build, render,
                  patch_text, replace_text, texts, resolve, REL)
from demo import template, make_plan
from audit import audit
from source_check import check_pdf_evidence


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--render', action='store_true')
    args = ap.parse_args()
    w = Path(args.out).resolve()
    w.mkdir(parents=True, exist_ok=True)
    results = []
    def record(name, ok, detail=None):
        results.append({'name':name, 'passed':bool(ok), 'detail':detail})
    def raises(action):
        try:
            action()
        except ValueError:
            return True
        return False
    source = w/'source.md'
    source.write_bytes((ROOT/'examples/source.md').read_bytes())
    template(w/'template.pptx')
    p = make_plan(source, 'lab')
    dump(w/'original-plan.json', p)
    build(w/'template.pptx', w/'original-plan.json', w/'plain/talk.pptx')
    pkg = Package(w/'plain/talk.pptx')
    part = pkg.slides()[0]
    root = xml(pkg.parts[part])
    shape = next(s for s in root.findall('p:cSld/p:spTree/p:sp',NS) if s.find('p:nvSpPr/p:cNvPr',NS).get('id')=='2')
    paragraph = shape.find('p:txBody/a:p', NS)
    for r in list(paragraph.findall('a:r',NS)):
        paragraph.remove(r)
    for text, style in [('An illus',{}),('trative comparison',{'i':'1'}),
                        (' asks what the evidence supports',{}),(' CO',{}),('2',{'baseline':'-25000'})]:
        r=E.SubElement(paragraph,q('a:r'))
        E.SubElement(r,q('a:rPr'),sz='2800',**style)
        E.SubElement(r,q('a:t')).text=text
    pkg.parts[part]=enc(root)
    rich=w/'rich.pptx'
    pkg.save(rich)
    untouched=E.tostring(shape,method='c14n')
    full=copy.deepcopy(shape)
    replace_text(full,texts(full).replace('illustrative comparison','evidence comparison'))
    record('whole_replacement_loses_existing_subscript', not full.xpath('.//a:rPr[@baseline="-25000"]',namespaces=NS))
    patched=copy.deepcopy(shape)
    patch_text(patched,'illustrative comparison','evidence comparison')
    record('cross_run_patch_retains_subscript_and_italic',
           bool(patched.xpath('.//a:rPr[@baseline="-25000"]',namespaces=NS)) and
           bool(patched.xpath('.//a:rPr[@i="1"]',namespaces=NS)) and
           'An evidence comparison asks' in ''.join(patched.itertext()))
    ambiguous=copy.deepcopy(shape)
    replace_text(ambiguous,'same same')
    record('ambiguous_match_rejected',raises(lambda:patch_text(ambiguous,'same','new')))
    patch_text(ambiguous,'same','new',2)
    record('explicit_occurrence_only_changes_second_match',texts(ambiguous)=='same new')
    broken=copy.deepcopy(shape)
    pp=broken.find('p:txBody/a:p',NS)
    pp.insert(list(pp).index(pp.findall('a:r',NS)[1]),E.Element(q('a:br')))
    record('patch_does_not_cross_linebreak',raises(lambda:patch_text(broken,'illustrative','example')))
    record('nonmatching_text_rejected',raises(lambda:patch_text(shape,'ABSENT','new')))
    record('failed_patch_left_source_unchanged',E.tostring(shape,method='c14n')==untouched)
    for i,s in enumerate(p['slides'],1):
        s.pop('layout',None)
        s.update(source_slide=i,replace=[],texts=[],images=[],tables=[],notes_mode='preserve')
        s.pop('notes',None)
    p['slides'][0]['replace']=[{'id':2,'old_text':'illustrative comparison','new_text':'evidence comparison'}]
    p['slides'][0]['title']='An evidence comparison asks what the evidence supports'
    dump(w/'patch-plan.json',p)
    build(rich,w/'patch-plan.json',w/'patched/talk.pptx')
    r=audit(w/'patch-plan.json',w/'patched/talk.pptx',rich)
    record('patched_deck_preserves_shapes_notes_and_template',not r['errors'],r['errors'])
    changed=Package(w/'patched/talk.pptx')
    newpart=changed.slides()[0]
    def note(package,slide):
        return next(resolve(slide,r.get('Target')) for r in package.getrels(slide) if r.get('Type')==REL+'notesSlide')
    oldnote,newnote=note(pkg,part),note(changed,newpart)
    backlink=next(resolve(newnote,r.get('Target')) for r in changed.getrels(newnote) if r.get('Type')==REL+'slide')
    record('notes_xml_exact_and_backlink_retargeted',pkg.parts[oldnote]==changed.parts[newnote] and backlink==newpart)
    conflict=copy.deepcopy(p)
    conflict['slides'][0]['notes']='A conflicting replacement must not be silently ignored.'
    dump(w/'conflicting-notes.json',conflict)
    record('conflicting_preserved_notes_rejected',raises(lambda:build(rich,w/'conflicting-notes.json',w/'conflict/talk.pptx')))
    tampered=Package(w/'patched/talk.pptx')
    node=xml(tampered.parts[newpart]); node.find('.//a:rPr',NS).set('sz','9999')
    tampered.parts[newpart]=enc(node); tampered.save(w/'tampered-format.pptx')
    r=audit(w/'patch-plan.json',w/'tampered-format.pptx',rich)
    record('audit_catches_style_change_in_patched_shape',any('Text patch changed' in x for x in r['errors']))
    tampered=Package(w/'patched/talk.pptx')
    node=xml(tampered.parts[newnote]); node.find('.//a:t',NS).text='Changed note'
    tampered.parts[newnote]=enc(node); tampered.save(w/'tampered-notes.pptx')
    r=audit(w/'patch-plan.json',w/'tampered-notes.pptx',rich)
    record('audit_catches_unrequested_notes_change',any('Native notes XML changed' in x for x in r['errors']))
    # A real source template exposed a group containing multiple text children.
    grouped=Package(rich)
    gr=xml(grouped.parts[part])
    tree=gr.find('p:cSld/p:spTree',NS)
    title=next(x for x in tree.findall('p:sp',NS) if x.find('p:nvSpPr/p:cNvPr',NS).get('id')=='2')
    tree.remove(title)
    group=E.SubElement(tree,q('p:grpSp'))
    nv=E.SubElement(group,q('p:nvGrpSpPr'))
    E.SubElement(nv,q('p:cNvPr'),id='90',name='Nested test group')
    E.SubElement(nv,q('p:cNvGrpSpPr')); E.SubElement(nv,q('p:nvPr'))
    props=E.SubElement(group,q('p:grpSpPr')); xf=E.SubElement(props,q('a:xfrm'))
    for tag,attributes in [('off',{'x':'0','y':'0'}),('ext',{'cx':'12192000','cy':'6858000'}),
                           ('chOff',{'x':'0','y':'0'}),('chExt',{'cx':'12192000','cy':'6858000'})]:
        E.SubElement(xf,q('a:'+tag),**attributes)
    group.append(title)
    other=copy.deepcopy(title); other.find('p:nvSpPr/p:cNvPr',NS).set('id','91')
    replace_text(other,'Unchanged neighboring label'); group.append(other)
    grouped.parts[part]=enc(gr); grouped.save(w/'grouped.pptx')
    gp=copy.deepcopy(p)
    gp['slides'][0]['replace']=[{'id':90,'child_path':[2],'old_text':'illustrative comparison','new_text':'evidence comparison'}]
    dump(w/'group-plan.json',gp)
    build(w/'grouped.pptx',w/'group-plan.json',w/'grouped-output/talk.pptx')
    ar=audit(w/'group-plan.json',w/'grouped-output/talk.pptx',w/'grouped.pptx')
    record('explicit_group_child_patch_preserves_other_content',not ar['errors'],ar['errors'])
    badgroup=Package(w/'grouped-output/talk.pptx'); np=badgroup.slides()[0]
    node=xml(badgroup.parts[np])
    neighbor=next(x for x in node.findall('.//p:sp',NS) if x.find('p:nvSpPr/p:cNvPr',NS).get('id')=='91')
    neighbor.find('.//a:t',NS).text='Unrequested alteration'
    badgroup.parts[np]=enc(node); badgroup.save(w/'tampered-group.pptx')
    ar=audit(w/'group-plan.json',w/'tampered-group.pptx',w/'grouped.pptx')
    record('audit_catches_changed_neighbor_in_edited_group',any('Text patch changed' in x for x in ar['errors']))
    record('inspection_keeps_adjacent_run_text_together','An illustrative comparison asks' in texts(shape) and 'CO2' in texts(shape))
    if args.render:
        rr=render(w/'plain/talk.pptx',w/'plain/previews')
        pdf=w/'plain/previews/talk.pdf'
        ev={'E':{'source':'pdf','physical_page':1,'excerpt':'An illustrative comparison asks what the evidence supports'}}
        good=check_pdf_evidence(ev,{'pdf':pdf})
        record('literal_excerpt_matches_actual_pdf_page',not good['errors'] and good['records'][0]['status']=='excerpt_found_on_declared_page',good)
        ev['E']['physical_page']=3
        bad=check_pdf_evidence(ev,{'pdf':pdf})
        record('wrong_pdf_page_is_rejected',bool(bad['errors']),bad['errors'])
        ev['E']['physical_page']=999
        bad=check_pdf_evidence(ev,{'pdf':pdf})
        record('out_of_range_pdf_page_is_rejected',bool(bad['errors']))
        ev['E'].update(physical_page=1,excerpt='Invented 900 participants')
        bad=check_pdf_evidence(ev,{'pdf':pdf})
        record('invented_pdf_excerpt_is_rejected',bool(bad['errors']))
        fp=make_plan(source,'lab'); fp['constraints']['required_fonts']=['Definitely Missing Font']
        dump(w/'font-plan.json',fp)
        rr['font_matches']['Definitely Missing Font']='DejaVu Sans\n'
        dump(w/'font-render.json',rr)
        ar=audit(w/'font-plan.json',w/'plain/talk.pptx',w/'template.pptx',w/'font-render.json')
        record('declared_required_font_substitution_not_silent',any('Required font substituted' in x for x in ar['errors']))
    report={'kind':'fictional helper regressions, not an official or Agent quality benchmark',
            'passed':sum(r['passed'] for r in results),'total':len(results),'results':results}
    dump(w/'checks.json',report)
    print({'passed':report['passed'],'total':report['total'],'report':str(w/'checks.json')})
    return 0 if report['passed']==report['total'] else 2


if __name__=='__main__':
    raise SystemExit(main())
