#!/usr/bin/env python3
"""Bounding-box review candidates, not proof of visibility or scientific quality."""
import argparse


def intersection(a, b):
    x, y = max(a[0], b[0]), max(a[1], b[1])
    w = min(a[0] + a[2], b[0] + b[2]) - x
    h = min(a[1] + a[3], b[1] + b[3]) - y
    return [x, y, w, h] if w > 0 and h > 0 else None


def review_layout(inv):
    candidates, unresolved = [], []
    for slide in inv['slides']:
        content = [s for s in slide['shapes'] if s['text'].strip() or s['type'] in ('pic', 'graphicFrame', 'grpSp')]
        usable = []
        for shape in content:
            if not shape['box_inches'] or not shape.get('axis_aligned', False):
                unresolved.append({'slide': slide['number'], 'shape_id': shape['id'],
                                   'reason': 'Unresolved geometry or rotated/grouped content; inspect with native tools'})
            elif shape['box_inches'][2] > 0 and shape['box_inches'][3] > 0:
                usable.append(shape)
        for i, first in enumerate(usable):
            for second in usable[i + 1:]:
                overlap = intersection(first['box_inches'], second['box_inches'])
                if overlap is None:
                    continue
                area = overlap[2] * overlap[3]
                smaller = min(first['box_inches'][2] * first['box_inches'][3],
                              second['box_inches'][2] * second['box_inches'][3])
                # Ignore only negligible boundary contacts, not substantial caption intersections.
                if area < 0.005 or area / smaller < 0.03:
                    continue
                lower, upper = sorted([first, second], key=lambda s: s.get('z_order', 0))
                kind = ('image_over_text' if upper['type'] == 'pic' and lower['text'].strip()
                        else 'text_over_image' if lower['type'] == 'pic' and upper['text'].strip()
                        else 'content_box_overlap')
                candidates.append({'slide': slide['number'], 'shape_ids': [first['id'], second['id']],
                                   'names': [first['name'], second['name']], 'kind': kind,
                                   'upper_shape_id': upper['id'], 'overlap_inches': overlap,
                                   'fraction_of_smaller_box': round(area / smaller, 4),
                                   'disposition': 'needs_visual_review'})
    return {'candidates': candidates, 'unresolved_shapes': unresolved,
            'limits': ['Boxes are not glyph contours or opacity masks; intentional overlaps are possible.',
                       'Grouped/rotated content, template background graphics and internal text fit need visual/native review.',
                       'A clear result does not certify a slide is readable or correct.']}


def main():
    from deck import inventory, dump
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('deck')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    result = review_layout(inventory(args.deck))
    dump(args.out, result)
    print({'candidates': len(result['candidates']), 'unresolved_shapes': len(result['unresolved_shapes'])})


if __name__ == '__main__':
    main()
