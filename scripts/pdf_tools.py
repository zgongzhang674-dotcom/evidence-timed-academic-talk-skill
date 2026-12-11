#!/usr/bin/env python3
"""Extract page-indexed text or a source crop. PyMuPDF optional; Poppler fallback."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from deck import sha, dump

def raster_sampling(page, clip, requested_dpi):
    """Report embedded sampling, without claiming to recover missing source detail."""
    blocks = []
    try:
        for info in page.get_image_info():
            x0, y0, x1, y1 = info['bbox']
            if min(x1, clip.x1) <= max(x0, clip.x0) or min(y1, clip.y1) <= max(y0, clip.y0):
                continue
            transform = info.get('transform', (x1 - x0, 0, 0, y1 - y0, x0, y0))
            width = math.hypot(transform[0], transform[1])
            height = math.hypot(transform[2], transform[3])
            if width <= 0 or height <= 0:
                continue
            blocks.append({'bbox_points': [round(v, 3) for v in info['bbox']],
                           'pixels': [info['width'], info['height']],
                           'source_dpi': [round(72 * info['width'] / width, 2),
                                          round(72 * info['height'] / height, 2)]})
    except (AttributeError, RuntimeError, KeyError, ValueError) as exc:
        return {'status': 'unavailable', 'reason': str(exc), 'quality_certified': False}
    lowest = min((min(b['source_dpi']) for b in blocks), default=None)
    return {'status': 'measured_embedded_rasters' if blocks else 'no_embedded_raster_detected',
            'blocks': blocks, 'minimum_embedded_dpi': lowest,
            'render_dpi': requested_dpi,
            'upsampling_present': lowest is not None and requested_dpi > lowest * 1.1,
            'quality_certified': False,
            'note': 'Sampling describes embedded raster regions only. Vector content, text size, compression and visibility still need review; upsampling adds no original detail.'}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf')
    ap.add_argument('--out', required=True)
    ap.add_argument('--page', type=int, help='1-based physical PDF page; absent = extract all text')
    ap.add_argument('--crop', nargs=4, type=float, metavar=('X0', 'Y0', 'X1', 'Y1'),
                    help='PDF points, top-left origin, only with --page; preserve labels/legend')
    ap.add_argument('--dpi', type=int, default=180)
    a = ap.parse_args()
    src, out = Path(a.pdf), Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        import pymupdf as fitz
    except ImportError:
        try:
            import fitz
        except ImportError:
            fitz = None
    record = {'source': str(src.resolve()), 'source_sha256': sha(src), 'page': a.page,
              'crop_points': a.crop, 'ocr_performed': False}
    if a.page is None:
        if a.crop:
            ap.error('--crop requires --page')
        if fitz:
            with fitz.open(src) as doc:
                pages = [{'pdf_page': i + 1, 'printed_label': p.get_label(), 'text': p.get_text()}
                         for i, p in enumerate(doc)]
            record['extractor'] = 'PyMuPDF ' + fitz.VersionBind
        else:
            exe = shutil.which('pdftotext')
            if not exe:
                raise RuntimeError('Install/use PyMuPDF or pdftotext')
            r = subprocess.run([exe, '-layout', str(src), '-'], capture_output=True, check=True, timeout=60)
            chunks = r.stdout.decode('utf-8').split('\f')
            if chunks and not chunks[-1].strip():
                chunks.pop()  # Only the trailing separator is not a physical page.
            pages = [{'pdf_page': i + 1, 'text': t} for i, t in enumerate(chunks)]
            record['extractor'] = 'pdftotext'
        record['pages'] = pages
        record['needs_ocr_review'] = [p['pdf_page'] for p in pages if len(p['text'].strip()) < 40]
        dump(out, record)
    else:
        if a.page < 1:
            ap.error('--page is 1-based')
        if fitz:
            with fitz.open(src) as doc:
                page = doc[a.page - 1]
                clip = fitz.Rect(a.crop) if a.crop else page.rect
                if clip.is_empty or not page.rect.contains(clip):
                    raise ValueError('Crop outside PDF page')
                page.get_pixmap(clip=clip, dpi=a.dpi, alpha=False).save(out)
                record['printed_label'] = page.get_label()
                record['extractor'] = 'PyMuPDF ' + fitz.VersionBind
                record['source_sampling'] = raster_sampling(page, clip, a.dpi)
        else:
            exe = shutil.which('pdftoppm')
            if not exe:
                raise RuntimeError('Install/use PyMuPDF or pdftoppm')
            cmd = [exe, '-f', str(a.page), '-l', str(a.page), '-singlefile', '-png', '-r', str(a.dpi)]
            if a.crop:
                x0, y0, x1, y1 = a.crop
                if x1 <= x0 or y1 <= y0 or min(x0, y0) < 0:
                    raise ValueError('Invalid crop rectangle')
                scale = a.dpi / 72
                for key, value in [('-x', x0), ('-y', y0), ('-W', x1 - x0), ('-H', y1 - y0)]:
                    cmd += [key, str(round(value * scale))]
            if out.suffix.lower() != '.png':
                raise ValueError('Poppler crop output must end .png')
            cmd += [str(src), str(out.with_suffix(''))]
            subprocess.run(cmd, check=True, capture_output=True, timeout=60)
            record['extractor'] = 'pdftoppm'
            record['source_sampling'] = {'status': 'unavailable', 'quality_certified': False,
                                         'reason': 'Poppler crop fallback does not inspect embedded raster sampling'}
        record.update({'output': str(out.resolve()), 'output_sha256': sha(out), 'dpi': a.dpi,
                       'warning': 'Inspect source and crop; source resolution and scientific support are not certified.'})
        dump(str(out) + '.source.json', record)
    print(json.dumps({k: v for k, v in record.items() if k != 'pages'}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'status': 'failed', 'error': str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
