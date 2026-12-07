#!/usr/bin/env python3
"""Set text as native font outlines with shaping, kerning and individually editable glyphs.

Requires fonttools and uharfbuzz; never rasterizes or retraces the font.
Use --list-fonts, then select a font file (and --font-index for a collection).
--width or --height fits the straight line's ink bounds with uniform scaling.
--arc bends the shaped line around a circular baseline; 0 keeps it straight.
One horizontal, single-direction text run per call; split mixed-direction text first.
"""
import argparse
import json
import math
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

FONT_DIRS = ["/System/Library/Fonts", "/Library/Fonts", "~/Library/Fonts",
             "/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts",
             "C:/Windows/Fonts"]
FONT_TYPES = {".ttf", ".otf", ".ttc"}
SVG = "http://www.w3.org/2000/svg"


def installed_fonts():
    return sorted({p for folder in FONT_DIRS for p in Path(folder).expanduser().rglob('*')
                   if p.is_file() and p.suffix.lower() in FONT_TYPES}, key=lambda p: str(p).lower())


def find_font(name):
    path = Path(name).expanduser()
    if path.is_file():
        return path
    normalize = lambda s: re.sub(r'[\s_-]+', '', s.lower())
    wanted = normalize(name)
    fonts = installed_fonts()
    matches = [p for p in fonts if normalize(p.stem) == wanted] or [
        p for p in fonts if wanted in normalize(p.stem)]
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError('Ambiguous font name; choose an exact file: ' + ', '.join(map(str, matches[:12])))
    raise ValueError(f'No font matches {name!r}. Use --list-fonts or a font file path.')


def f(value):
    result = f'{value:.8f}'.rstrip('0').rstrip('.')
    return result if result and result != '-0' else '0'


def union_bounds(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def native_text(text, font_path, *, font_index=0, center=(0, 0), width=None, height=None,
                tracking=0, arc=0, fill='#000000', canvas=None):
    """Return (SVG root, summary); retain font curves and cluster-to-glyph mapping."""
    try:
        import uharfbuzz as hb
        from fontTools.ttLib import TTFont
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.boundsPen import BoundsPen
        from fontTools.pens.transformPen import TransformPen
    except ImportError as error:
        raise RuntimeError('Install native outline dependencies: python -m pip install fonttools uharfbuzz') from error
    values = [*center, tracking, arc, *([] if canvas is None else canvas)]
    size = width if width is not None else height
    if size is None or not math.isfinite(size) or size <= 0 or (width is not None and height is not None):
        raise ValueError('Choose one positive finite --width or --height.')
    if not all(math.isfinite(v) for v in values) or (canvas and min(canvas) <= 0):
        raise ValueError('Coordinates must be finite and canvas dimensions positive.')
    if not text.strip() or any(c in text for c in '\n\r\t'):
        raise ValueError('Supply one nonempty line, without tabs or line breaks.')
    directions = {unicodedata.bidirectional(c) for c in text}
    if 'L' in directions and directions & {'R', 'AL'}:
        raise ValueError('Mixed-direction text requires separate directional runs.')
    if tracking and directions & {'R', 'AL'}:
        raise ValueError('Tracking joined or RTL text is unsupported; keep --tracking 0.')
    if font_index < 0:
        raise ValueError('--font-index must be nonnegative.')
    with TTFont(font_path, fontNumber=font_index) as font:
        if any(t in font for t in ('COLR', 'SVG ', 'CBDT', 'sbix')):
            raise ValueError('Color/bitmap fonts are unsupported; select a monochrome outline font.')
        glyph_set = font.getGlyphSet()
        order = font.getGlyphOrder()
        face = hb.Face(Path(font_path).read_bytes(), font_index)
        hbfont = hb.Font(face)
        hbfont.scale = (face.upem, face.upem)
        hb.ot_font_set_funcs(hbfont)
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hbfont, buf, {'kern': True, 'liga': not bool(tracking), 'clig': not bool(tracking)})
        if buf.direction not in ('ltr', 'rtl'):
            raise ValueError('Only horizontal text is supported.')
        glyphs, boxes, cluster_spans = [], [], {}
        cursor_x = cursor_y = 0
        infos, positions = buf.glyph_infos, buf.glyph_positions
        for i, (info, pos) in enumerate(zip(infos, positions)):
            if info.codepoint == 0:
                raise ValueError(f'Font is missing a glyph at text cluster {info.cluster}; select another font.')
            name = order[info.codepoint]
            pen = BoundsPen(glyph_set)
            glyph_set[name].draw(pen)
            x, y = cursor_x + pos.x_offset, cursor_y + pos.y_offset
            span = cluster_spans.setdefault(info.cluster, [cursor_x, cursor_x])
            span[0] = min(span[0], cursor_x, cursor_x + pos.x_advance)
            span[1] = max(span[1], cursor_x, cursor_x + pos.x_advance)
            if pen.bounds:
                a, b, c, d = pen.bounds
                boxes.append((x + a, -(y + d), x + c, -(y + b)))
                glyphs.append((i, info.cluster, name, x, y))
            cursor_x += pos.x_advance
            cursor_y += pos.y_advance
            # Tracking belongs between shaping clusters, never between a mark and its base.
            if i + 1 < len(infos) and infos[i + 1].cluster != info.cluster:
                cursor_x += tracking * face.upem
        if not boxes:
            raise ValueError('Text has no visible outline glyphs.')
        box = union_bounds(boxes)
        extent = box[2] - box[0] if width is not None else box[3] - box[1]
        if extent <= 0:
            raise ValueError('Text has zero ink extent.')
        scale = size / extent
        mid_x, mid_y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        root = ET.Element('svg', {'xmlns': SVG, 'role': 'img', 'aria-label': text})
        ET.SubElement(root, 'title').text = text
        group = ET.SubElement(root, 'g', {'id': 'lettering', 'fill': fill, 'fill-rule': 'nonzero'})
        output_boxes = []
        for i, cluster, name, x, y in glyphs:
            pivot = sum(cluster_spans[cluster]) / 2
            along = (pivot - mid_x) * scale
            angle = along / arc if arc else 0
            cos, sin = math.cos(angle), math.sin(angle)
            ox = center[0] + (arc * sin if arc else along)
            oy = center[1] + (arc * (1 - cos) if arc else 0)
            dx, dy = (x - pivot) * scale, (-y - mid_y) * scale
            matrix = (scale * cos, scale * sin, scale * sin, -scale * cos,
                      ox + dx * cos - dy * sin, oy + dx * sin + dy * cos)
            pen = SVGPathPen(glyph_set)
            glyph_set[name].draw(pen)
            ET.SubElement(group, 'path', {'id': f'glyph-{i:04d}', 'data-cluster': str(cluster),
                'data-glyph': name, 'transform': 'matrix(' + ' '.join(map(f, matrix)) + ')',
                'd': pen.getCommands()})
            bound_pen = BoundsPen(glyph_set)
            glyph_set[name].draw(TransformPen(bound_pen, matrix))
            output_boxes.append(bound_pen.bounds)
        bounds = union_bounds(output_boxes)
        view = (0, 0, *canvas) if canvas else (
            bounds[0] - 4, bounds[1] - 4, bounds[2] - bounds[0] + 8, bounds[3] - bounds[1] + 8)
        root.set('viewBox', ' '.join(map(f, view)))
        summary = {'method': 'native-font-outlines', 'font': str(font_path), 'font_index': font_index,
                   'font_name': font['name'].getDebugName(4), 'text': text,
                   'glyphs': len(glyphs), 'bounds_xyxy': list(bounds), 'scale': scale,
                   'direction': buf.direction, 'tracking_em': tracking}
    return root, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('text', nargs='?')
    parser.add_argument('--font')
    parser.add_argument('--font-index', type=int, default=0, help='face index in a font collection')
    parser.add_argument('--center', type=float, nargs=2, default=(0, 0), metavar=('X', 'Y'))
    size = parser.add_mutually_exclusive_group()
    size.add_argument('--width', type=float)
    size.add_argument('--height', type=float)
    parser.add_argument('--tracking', type=float, default=0)
    parser.add_argument('--arc', type=float, default=0)
    parser.add_argument('--fill', default='#000000')
    parser.add_argument('--canvas', type=float, nargs=2, metavar=('W', 'H'))
    parser.add_argument('--out', type=Path)
    parser.add_argument('--list-fonts', action='store_true')
    args = parser.parse_args()
    if args.list_fonts:
        print('\n'.join(map(str, installed_fonts())))
        return
    if not (args.text and args.font and args.out):
        parser.error('give text, --font, --out and --width or --height')
    try:
        root, summary = native_text(args.text, find_font(args.font), font_index=args.font_index,
            center=args.center, width=args.width, height=args.height, tracking=args.tracking,
            arc=args.arc, fill=args.fill, canvas=args.canvas)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        ET.ElementTree(root).write(args.out, encoding='utf-8', xml_declaration=True)
        print(json.dumps({'svg': str(args.out), **summary}, ensure_ascii=False, indent=2))
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f'Cannot set text: {error}\n')


if __name__ == '__main__':
    main()
