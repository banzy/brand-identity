#!/usr/bin/env python3
"""Report a logo's parts and colours and draw a numbered contact sheet.
Usage: inspect_logo.py logo.svg out_dir"""
import json, pathlib, sys
from PIL import Image, ImageDraw
from common import Logo, ink_box, raster, contrast, die

if len(sys.argv) != 3:
    die(__doc__)
logo, out = Logo(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
full = ink_box(logo)
report = {'viewBox': logo.vb, 'ink_box': [round(v, 2) for v in full], 'aspect': round(full[2] / full[3], 3),
          'colours': {c: {'on_white': round(contrast(c, '#fff'), 2), 'on_black': round(contrast(c, '#000'), 2)}
                      for c in logo.colours() if c.startswith('#')},
          'other_paints': [c for c in logo.colours() if not c.startswith('#')], 'elements': [], 'warnings': []}
tiles = []
for i, (el, tag, fill, stroke) in enumerate(logo.leaves):
    if tag in ('text', 'image', 'use'):
        report['warnings'].append(f'element {i} is <{tag}>: outline text, and replace bitmaps with vectors, first')
    try:
        box = [round(v, 1) for v in ink_box(logo, keep=[i])]
    except SystemExit:
        box = None
    report['elements'].append({'i': i, 'tag': tag, 'fill': fill, 'stroke': stroke, 'box': box})
    tile = Image.new('RGB', (260, 260), '#dddddd')
    ghost = raster(logo.svg(viewbox=full, paint=lambda _, c: '#bbbbbb'), width=240 if full[2] >= full[3] else None,
                   height=None if full[2] >= full[3] else 240)
    hot = raster(logo.svg(keep=[i], viewbox=full, paint=lambda _, c: '#e0007a'), width=ghost.width, height=ghost.height)
    pos = ((260 - ghost.width) // 2, (260 - ghost.height) // 2)
    tile.paste(ghost, pos, ghost)
    tile.paste(hot, pos, hot)
    ImageDraw.Draw(tile).text((6, 4), f'#{i}', fill='black')
    tiles.append(tile)
cols = 5
sheet = Image.new('RGB', (cols * 266, -(-len(tiles) // cols) * 266), 'white')
for n, t in enumerate(tiles):
    sheet.paste(t, (n % cols * 266, n // cols * 266))
sheet.save(out / 'elements.png')
raster(logo.svg(viewbox=full), width=1200).save(out / 'logo.png')
for px in (64, 32, 16):
    raster(logo.svg(viewbox=full), height=px).resize((int(px * report['aspect'] * 8), px * 8), Image.NEAREST).save(out / f'at-{px}px.png')
if not report['elements']:
    report['warnings'].append('no drawable elements found')
(out / 'report.json').write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
