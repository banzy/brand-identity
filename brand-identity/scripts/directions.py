#!/usr/bin/env python3
"""The creative stage: two or three directions for the client to choose from, one page each, before production.

Usage: directions.py brand.json             -> work/directions.pdf (and checks/directions-*.png)
       directions.py brand.json --apply B   writes direction B into brand.json (the old file is kept)

brand.json holds "directions" and, optionally, "audit" (see references/creative-process.md). A direction changes
what surrounds the logo: supporting colours, type, graphic element, art direction. Never the logo itself."""
import base64, html, json, os, pathlib, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import styles
import variants

LETTERS = 'ABC'
ABOUT = ('name', 'idea', 'why', 'risk')                 # words about the direction
MAY_CHANGE = ('colours', 'palette', 'fonts', 'graphic', 'art_direction', 'photos', 'tagline')
# (folder, piece, bleed mm) shown on each direction's page
SHOWN = [('print', 'folder-cover', 3), ('screen', 'social-post', None), ('print', 'business-card-front', 3),
         ('screen', 'cover-banner', None)]
DPI = 150


def problems(cfg):
    """What is wrong with the directions and the audit, as sentences. Empty when they can be built."""
    out = []
    found = cfg.get('directions') or []
    if not 2 <= len(found) <= 3:
        out.append('give two or three directions: one is not a choice, four are not a recommendation')
    for letter, d in zip(LETTERS, found):
        for key in ('name', 'idea', 'why'):
            if not str(d.get(key, '')).strip():
                out.append(f'direction {letter} has no "{key}"')
        unknown = sorted(set(d) - set(ABOUT) - set(MAY_CHANGE))
        if unknown:
            out.append(f'direction {letter} cannot change {", ".join(unknown)}')
        if d.get('art_direction', 'classic') not in styles.STYLES:
            out.append(f'direction {letter}: unknown art_direction {d["art_direction"]!r}')
    looks = [json.dumps({k: d.get(k) for k in MAY_CHANGE if k != 'tagline'}, sort_keys=True) for d in found]
    if len(set(looks)) < len(looks):
        out.append('two directions look the same: change type, colour, graphic element or art direction')
    for i, other in enumerate((cfg.get('audit') or {}).get('alternatives', []), 1):
        if not str(other.get('source', '')).strip():
            out.append(f'audit alternative {i} has no "source": say where you saw it, or leave it out')
    return out


def apply(path, letter):
    cfg = json.loads(path.read_text())
    found = cfg.get('directions') or []
    if letter not in LETTERS[:len(found)]:
        raise SystemExit(f'ERROR: no direction {letter!r}')
    d = found[LETTERS.index(letter)]
    new = variants.merge(cfg, {k: v for k, v in d.items() if k in MAY_CHANGE})
    new['chosen_direction'] = d['name']
    shutil.copy(path, path.with_name(f'{path.stem}.before-direction.json'))
    path.write_text(json.dumps(new, indent=2, ensure_ascii=False) + '\n')
    return d['name']


# ---- pages -------------------------------------------------------------------------------------------
def data_uri(path, mime):
    return f'data:{mime};base64,' + base64.b64encode(pathlib.Path(path).read_bytes()).decode()


def preview(out, folder, name, bleed):
    """The piece as it will look trimmed: the print PDF without its bleed and crop marks."""
    from PIL import Image
    pdf = out / 'templates' / folder / f'{name}.pdf'
    if not pdf.exists():
        return None
    png = out / f'{name}-preview.png'
    subprocess.run(['pdftoppm', '-png', '-singlefile', '-r', str(DPI), str(pdf), str(png.with_suffix(''))], check=True)
    if bleed is not None:                                  # the PDF page is the trim plus bleed plus 8 mm of marks
        cut = round((bleed + 8) / 25.4 * DPI)
        im = Image.open(png)
        im.crop((cut, cut, im.width - cut, im.height - cut)).save(png)
    return data_uri(png, 'image/png')


def box(x, y, w, h, inner='', style=''):
    return f'<div style="position:absolute;left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm;overflow:hidden;{style}">{inner}</div>'


def words(x, y, w, text, size, family='sans-serif', weight=400, colour='#222', extra=''):
    return (f'<div style="position:absolute;left:{x}mm;top:{y}mm;width:{w}mm;font:{weight} {size}pt/1.35 {family};'
            f'color:{colour};{extra}">{text}</div>')


def direction_page(brand, cfg, letter, d, out, faces):
    e = html.escape
    here = variants.merge(cfg, {k: v for k, v in d.items() if k in MAY_CHANGE})
    fams = {}
    for role in ('heading', 'body'):
        f = here['fonts'][role]
        fams[role] = f"'{letter}-{role}', sans-serif"
        for weight, path in (f.get('files') or {}).items():
            faces.append(f"@font-face{{font-family:'{letter}-{role}';font-weight:{weight};"
                         f"src:url('{data_uri(brand.parent / path, 'font/ttf')}')}}")
    hf, bf = fams['heading'], fams['body']
    dark, primary = here['colours']['dark'], here['colours']['primary']
    body = words(18, 16, 80, f'Direction {letter}', 9, bf, 700, '#777')
    body += words(18, 23, 80, e(d['name']), 24, hf, 700, dark, 'line-height:1.1')
    flow = f'<p style="margin:0 0 3mm;font-size:11pt">{e(d["idea"])}</p>'
    flow += f'<p style="margin:0 0 3mm;font-size:8.5pt;color:#555"><b>Why</b> {e(d["why"])}</p>'
    if d.get('risk'):
        flow += f'<p style="margin:0;font-size:8.5pt;color:#555"><b>Risk</b> {e(d["risk"])}</p>'
    body += box(18, 46, 80, 74, flow, f'font-family:{bf};line-height:1.45')
    swatches = here.get('palette') or [{'name': k, 'hex': v} for k, v in here['colours'].items()]
    n = len(swatches[:6])
    for i, s in enumerate(swatches[:6]):
        body += box(18 + i * 80 / n, 124, 80 / n - 1.2, 18, '', f'background:{s["hex"]};border:.2mm solid #ddd')
        body += words(18 + i * 80 / n, 143.5, 80 / n - 1, e(s.get('name', '')), 5.5, bf, 400, '#555')
    body += words(18, 154, 80, 'Aa', 34, hf, 700, dark, 'line-height:1')
    body += words(40, 156, 58, f'{e(here["fonts"]["heading"]["family"])}<br>{e(here["fonts"]["body"]["family"])}', 9, bf)
    body += words(18, 172, 80, 'The quick brown fox jumps over the lazy dog. 0123456789', 8.5, bf)
    body += words(18, 188, 80, f'Art direction: {here.get("art_direction", "classic")}. The logo is the same in every direction.',
                  7, bf, 400, '#888')
    slots = {'folder-cover': (108, 16, 66, 93), 'social-post': (180, 16, 93, 93), 'business-card-front': (108, 115, 72, 46.6),
             'cover-banner': (108, 167, 171, 29)}
    for folder, name, bleed in SHOWN:
        uri = preview(out, folder, name, bleed)
        x, y, w, h = slots[name]
        if uri:
            body += box(x, y, w, h, f'<img src="{uri}" style="width:100%;height:100%;object-fit:cover;object-position:left">')
    if here.get('graphic'):
        g = brand.parent / here['graphic']['file']
        body += box(186, 115, 87, 46.6, f'<img src="{data_uri(g, "image/svg+xml")}" style="width:100%;height:100%;object-fit:contain">',
                    'border:.2mm solid #e3e3e3')
    return f'<section>{body}</section>'


def audit_page(brand, cfg, faces):
    a, e = cfg['audit'], html.escape
    for weight, path in (cfg['fonts']['body'].get('files') or {}).items():
        faces.append(f"@font-face{{font-family:'audit';font-weight:{weight};src:url('{data_uri(brand.parent / path, 'font/ttf')}')}}")
    family = 'audit, sans-serif'
    body = words(18, 16, 200, 'Where the brand stands', 24, family, 700, cfg['colours']['dark'])
    seen = ''.join(f'<li style="margin-bottom:2mm">{e(x)}</li>' for x in a.get('as_is', []))
    body += box(18, 40, 115, 140, f'<b>Today</b><ul style="padding-left:5mm">{seen}</ul>', f'font:10pt/1.45 {family}')
    rows = ''.join(f'<p style="margin:0 0 4mm"><b>{e(o.get("name", ""))}</b><br>{e(o.get("observed", ""))}<br>'
                   f'<span style="font-size:7pt;color:#888">Source: {e(o["source"])}</span></p>' for o in a.get('alternatives', []))
    if rows:
        body += box(145, 40, 134, 140, f'<b>Around it</b><div style="margin-top:4mm">{rows}</div>', f'font:10pt/1.45 {family}')
    if a.get('opportunity'):
        body += words(18, 184, 261, f'<b>The opening</b> {e(a["opportunity"])}', 11, family)
    return f'<section>{body}</section>'


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    brand = pathlib.Path(argv[1]).resolve()
    if len(argv) > 2:
        if argv[2] != '--apply' or len(argv) < 4:
            raise SystemExit(__doc__)
        print('brand.json now carries', apply(brand, argv[3].upper()), '- run the build scripts')
        return
    cfg = json.loads(brand.read_text())
    wrong = problems(cfg)
    if wrong:
        raise SystemExit('ERROR: ' + '\nERROR: '.join(wrong))
    if not shutil.which('pdftoppm'):
        raise SystemExit('ERROR: directions.py needs pdftoppm (poppler-utils)')
    chrome = os.environ.get('CHROME') or next((c for c in map(shutil.which, ('google-chrome', 'chromium', 'chromium-browser')) if c), None) \
        or '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
    if not shutil.which(chrome) and not os.path.exists(chrome):
        raise SystemExit('ERROR: Chrome or Chromium not found; set CHROME=/path')

    faces = []
    pages = [audit_page(brand, cfg, faces)] if cfg.get('audit') else []
    for letter, d in zip(LETTERS, cfg['directions']):
        here = variants.merge(cfg, {k: v for k, v in d.items() if k in MAY_CHANGE})
        here['applications'] = ['stationery', 'envelopes', 'social']          # only what the page shows
        out = variants.build(brand, here, f'directions/{letter}')
        if not list((out / 'templates/print').glob('*.pdf')):
            raise SystemExit(f'ERROR: direction {letter} has no print PDFs: add its font files (fonts.<role>.files)')
        pages.append(direction_page(brand, cfg, letter, d, out, faces))

    work = brand.parent / 'work'
    page = work / 'directions.html'
    page.write_text('<!doctype html><meta charset="utf-8"><style>' + ''.join(faces)
                    + '@page{size:297mm 210mm;margin:0}body{margin:0;-webkit-print-color-adjust:exact;print-color-adjust:exact}'
                    'section{position:relative;width:297mm;height:210mm;overflow:hidden;break-after:page;color:#222}</style>'
                    + ''.join(pages))
    pdf = work / 'directions.pdf'
    pdf.unlink(missing_ok=True)
    subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--virtual-time-budget=15000',
                    '--no-pdf-header-footer', f'--print-to-pdf={pdf}', page.as_uri()], capture_output=True, timeout=240)
    if not pdf.exists():
        raise SystemExit('ERROR: PDF was not produced')
    checks = brand.parent / 'checks'
    checks.mkdir(exist_ok=True)
    for old in checks.glob('directions-*.png'):
        old.unlink()
    subprocess.run(['pdftoppm', '-png', '-scale-to', '1400', str(pdf), str(checks / 'directions')], check=True)
    print(f'{len(pages)} pages -> {pdf}; look at {checks}/directions-*.png')


if __name__ == '__main__':
    main(sys.argv)
