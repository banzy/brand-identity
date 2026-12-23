#!/usr/bin/env python3
"""One sheet with the same key pieces in every art direction, to choose from before building the identity.

Usage: compare_styles.py brand.json          -> checks/styles.png (needs logo fonts, pdftoppm)

Builds each style into work/styles/<style>/, leaving the deliverables alone."""
import json, pathlib, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from PIL import Image, ImageDraw
from common import die
import styles

PIECES = [('print', 'business-card-front'), ('print', 'letterhead-a4'), ('print', 'folder-cover'), ('screen', 'social-post'),
          ('screen', 'cover-banner'), ('screen', 'link-preview')]
CELL = 420

if len(sys.argv) < 2:
    die(__doc__)
if not shutil.which('pdftoppm'):
    die('compare_styles.py needs pdftoppm (poppler-utils)')
brand = pathlib.Path(sys.argv[1]).resolve()
cfg = json.loads(brand.read_text())
if not cfg.get('graphic'):
    die('the art directions differ in how they use the graphic element: add graphic.file first')
here = pathlib.Path(__file__).resolve().parent
rows = []
for style in styles.STYLES:
    out = brand.parent / 'work' / 'styles' / style
    tmp = brand.with_name(f'.{brand.stem}.{style}.json')
    tmp.write_text(json.dumps({**cfg, 'art_direction': style, 'out': str(out)}))
    try:
        for script in ('logo_package.py', 'build_templates.py'):
            run = subprocess.run([sys.executable, here / script, tmp], capture_output=True, text=True)
            if run.returncode:
                die(f'{script} failed for {style}: {(run.stderr or run.stdout)[-600:]}')
    finally:
        tmp.unlink(missing_ok=True)
    tiles = []
    for folder, name in PIECES:
        pdf = out / 'templates' / folder / f'{name}.pdf'
        if not pdf.exists():
            continue
        png = out / f'{name}-preview'
        subprocess.run(['pdftoppm', '-png', '-singlefile', '-scale-to', str(CELL), str(pdf), str(png)], check=True)
        tiles.append(Image.open(f'{png}.png').convert('RGB'))
    if not tiles:
        die('no print PDFs were made: add the font files (fonts.<role>.files)')
    rows.append((style, tiles))

sheet = Image.new('RGB', (len(rows[0][1]) * (CELL + 20) + 20, len(rows) * (CELL + 50) + 20), '#8a8a8a')
draw = ImageDraw.Draw(sheet)
for r, (style, tiles) in enumerate(rows):
    y = 20 + r * (CELL + 50)
    draw.text((20, y), style, fill='#ffffff')
    for i, im in enumerate(tiles):
        sheet.paste(im, (20 + i * (CELL + 20), y + 20))
target = brand.parent / 'checks' / 'styles.png'
target.parent.mkdir(exist_ok=True)
sheet.save(target)
print('look at', target, '- then set "art_direction" in brand.json and build the identity')
