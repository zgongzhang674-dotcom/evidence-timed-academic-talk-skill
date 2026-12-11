"""Read physical PDF pages locally; locator/excerpt checks do not prove a claim."""
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata


def compact(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', str(value))).casefold()


def pdf_pages(path):
    try:
        import pymupdf as fitz
    except ImportError:
        try:
            import fitz
        except ImportError:
            fitz = None
    if fitz is not None:
        with fitz.open(path) as doc:
            return [p.get_text() for p in doc], 'PyMuPDF'
    exe = shutil.which('pdftotext')
    if not exe:
        raise RuntimeError('PDF excerpt check needs existing PyMuPDF or pdftotext')
    result = subprocess.run([exe, '-layout', str(path), '-'], capture_output=True, check=True, timeout=45)
    pages = result.stdout.decode('utf-8').split('\f')
    if pages and not pages[-1].strip():
        pages.pop()
    return pages, 'pdftotext'


def check_pdf_evidence(evidence, paths):
    errors, warnings, records, cache = [], [], [], {}
    for eid, ev in evidence.items():
        path = paths.get(ev.get('source'))
        if path is None or path.suffix.lower() != '.pdf':
            continue
        if path not in cache:
            try:
                cache[path] = pdf_pages(path)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
                cache[path] = (None, str(exc))
        pages, reader = cache[path]
        record = {'evidence_id': eid, 'physical_page': ev.get('physical_page'), 'reader': reader,
                  'scientific_entailment_verified': False}
        records.append(record)
        if pages is None:
            record['status'] = 'unverified_no_text_reader'
            warnings.append('PDF evidence needs page-image review; extraction unavailable: ' + eid)
            continue
        page = ev.get('physical_page')
        if page is None:
            record['status'] = 'unverified_no_physical_page'
            warnings.append('Add 1-based physical_page to PDF evidence: ' + eid)
            continue
        if type(page) is not int or not 1 <= page <= len(pages):
            record['status'] = 'invalid_page'
            errors.append('PDF physical_page outside source: ' + eid)
            continue
        page_text = pages[page - 1]
        quote, extracted = compact(ev.get('excerpt', '')), compact(page_text)
        # An ordinary word may be hyphenated at a PDF line break. Do not remove
        # minus signs next to digits, or all internal hyphens indiscriminately.
        joined = compact(re.sub(r'(?<=[^\W\d_])-\s*\n\s*(?=[^\W\d_])', '', page_text))
        if not quote:
            record['status'] = 'page_exists_data_or_figure_needs_visual_check'
        elif quote in extracted or quote in joined:
            record['status'] = 'excerpt_found_on_declared_page'
            record['line_break_dehyphenation_used'] = quote not in extracted
        elif ev.get('excerpt_verification') == 'visual' and str(ev.get('verification_note', '')).strip():
            record['status'] = 'declared_visual_verification'
            record['reason'] = ev['verification_note']
            warnings.append('PDF excerpt not text-matched; inspect recorded visual verification: ' + eid)
        elif not extracted:
            record['status'] = 'unverified_empty_page_text'
            warnings.append('PDF page has no extracted text; inspect/OCR actual page: ' + eid)
        else:
            record['status'] = 'excerpt_not_on_declared_page'
            errors.append('PDF excerpt not found on declared physical page: ' + eid)
    return {'records': records, 'errors': errors, 'warnings': warnings,
            'limits': 'Literal excerpt and page checks only; not a proof that the source supports the claim or figure interpretation.'}
