#!/usr/bin/env python3
"""Build the brand guidelines (A4 landscape) from brand.json and the logo package.
Usage: build_guide.py brand.json      -> deliverables/guide.html (then run render_check.py)"""
import html, itertools, json, pathlib, re, shutil, sys
import vehicles as V
import digital
import icons
import illustration
import kits
import motion
import sales
import sectors
import social as SOC
from common import load_config, rel, norm, rgb, cmyk, contrast, text_on, brand_text_on, card_logo_width, die, Logo, fitted, keep_clear, clear_ratio

cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else die(__doc__))
SKILL = pathlib.Path(__file__).resolve().parent.parent
OUT = cfg['_out']
man = json.loads((OUT / 'logo/manifest.json').read_text())
T = json.loads((SKILL / 'assets/strings.en.json').read_text())
if cfg.get('strings'):
    own = json.loads(rel(cfg, cfg['strings']).read_text())
    missing = [k for k in T if k not in own]
    if missing:   # a newer skill may add text: show it in English rather than fail, and say so
        print(f'WARNING: strings file lacks {len(missing)} keys, shown in English: {missing}')
        own = {**T, **own}
    T = own
# the client's own contact details, when they gave them, replace the placeholders in the mockups
CONTACT = cfg.get('contact', {})
for key in ('address', 'legal'):
    if CONTACT.get(key):
        T[key] = html.escape(CONTACT[key])
content = cfg.get('content', {})
C = cfg['colours']
DARK, PRIMARY = norm(C['dark']), norm(C['primary'])
ACCENT, TINT = norm(C.get('accent', PRIMARY)), norm(C.get('tint', '#f3f3f1'))
GREY, LINE = '#5f6270', '#dddee3'
APPS = sectors.applications(cfg)
HAS_SITE = cfg.get('website') is not False   # the site is part of every identity unless "website": false
if HAS_SITE and 'website' not in APPS:
    APPS = APPS + ['website']   # the one-page site built by build_site.py
NAME = html.escape(cfg['name'])
TAG = html.escape(cfg.get('tagline', ''))
WEB = html.escape(cfg.get('web', 'example.com'))
PHONE = html.escape(CONTACT.get('phone', '+00 000 000 000'))
EMAIL = html.escape(CONTACT.get('email', f'name@{cfg.get("web", "example.com")}'))

ASSETS = OUT / 'assets'
ASSETS.mkdir(parents=True, exist_ok=True)


def asset(path):
    src = rel(cfg, path)
    if not src.exists():
        die(f'missing file {src}')
    shutil.copy(src, ASSETS / src.name)
    return f'assets/{src.name}'


PHOTOS = [asset(p) for p in cfg.get('photos', [])]
GRAPHIC = asset(cfg['graphic']['file']) if cfg.get('graphic') else None
GRAPHIC_DARK = asset(cfg['graphic'].get('file_on_dark', cfg['graphic']['file'])) if GRAPHIC else None


import styles


# ---- fonts ----------------------------------------------------------------
def fonts():
    css, links, fam = '', '', {}
    for role in ('heading', 'body'):
        f = cfg['fonts'][role]
        fam[role] = f['family']
        if f.get('files'):
            for weight, path in f['files'].items():
                css += f'@font-face{{font-family:"{f["family"]}";src:url("{asset(path)}");font-weight:{weight}}}'
        elif f.get('google', False):
            q = f['family'].replace(' ', '+')
            links += f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={q}:wght@{f.get("weights", "400;700")}&display=swap">'
    return css, links, fam


FONT_CSS, FONT_LINKS, FAM = fonts()
HF, BF = f"'{FAM['heading']}'", f"'{FAM['body']}'"


# ---- building blocks -------------------------------------------------------
def src(layout, variant='colour'):
    return f"logo/svg/{cfg['slug']}-{layout}-{variant}.svg"


def best(aspect):
    """The layout whose shape fits the space best; wordmarks and symbols only if nothing else is close."""
    full = [k for k in man['layouts'] if k not in ('symbol', 'wordmark')]
    return min(full, key=lambda k: abs(__import__('math').log(man['layouts'][k]['aspect'] / aspect)))


SYM = 'symbol' if 'symbol' in man['layouts'] else 'primary'
# "logo_use": "symbol" puts the symbol alone wherever the full logo is not required (doors, cards, merchandise...);
# the pieces that must carry the name (cover, letterhead, invoice, fascia) ask for LOCKUP
SYMBOL_FIRST = cfg.get('logo_use') == 'symbol' and SYM == 'symbol'
LOCKUP = '__lockup__'


def brand_layout(aspect):
    return SYM if SYMBOL_FIRST else best(aspect)


def box(x, y, w, h, inner='', style='', cls=''):
    return f'<div class="abs {cls}" style="left:{x}mm;top:{y}mm;width:{w}mm;height:{h}mm;{style}">{inner}</div>'


def img(path, style=''):
    return f'<img src="{path}" style="{style}">'


def place(x, y, w, h, layout=None, variant='colour', pos='center'):
    layout = best(w / h) if layout == LOCKUP else (layout or brand_layout(w / h))
    return box(x, y, w, h, img(src(layout, variant), f'width:100%;height:100%;object-fit:contain;object-position:{pos}'))


def tile(x, y, w, h, bg, layout=None, variant='colour', pad=.16, border=False, extra=''):
    edge = f'border:.25mm solid {LINE};' if border else ''
    inner = place(w * pad, h * pad, w * (1 - 2 * pad), h * (1 - 2 * pad), layout, variant)
    return box(x, y, w, h, inner + extra, f'background:{bg};{edge}overflow:hidden;border-radius:2mm')


def cap(x, y, text, w=80):
    return f'<div class="abs cap" style="left:{x}mm;top:{y}mm;width:{w}mm">{text}</div>'


def txt(x, y, w, text, size=8, colour=None, weight=400, font=None, extra=''):
    return (f'<div class="abs" style="left:{x}mm;top:{y}mm;width:{w}mm;font:{weight} {size}pt/1.35 {font or BF};'
            f'color:{colour or DARK};{extra}">{text}</div>')


def graphic(x, y, w, h, dark=False, opacity=1):
    if not GRAPHIC:
        return ''
    return box(x, y, w, h, img(GRAPHIC_DARK if dark else GRAPHIC, 'width:100%;height:100%;object-fit:contain'), f'opacity:{opacity}')


def graphic_near(logo_zone, x, y, w, h, dark=False):
    """The graphic element beside a logo placed (centred) in logo_zone: moved or reduced to stay out of its clear space."""
    if not GRAPHIC:
        return ''
    L = brand_layout(logo_zone[2] / logo_zone[3])
    r = fitted(logo_zone, man['layouts'][L]['aspect'])
    vb = Logo(OUT / (GRAPHIC_DARK if dark else GRAPHIC)).vb
    zone = keep_clear((x, y, w, h), vb[2] / vb[3], r, clear_ratio(cfg, man, L) * r[3])
    return graphic(*zone, dark) if zone else ''


def composed(comp, x, y, w, h, dark=False, logos=(), words=()):
    """The art direction's graphic element inside a mockup at (x, y, w, h) on the page, cut at the mockup's edges.
    logos: (layout, box) pairs and words: boxes, both relative to the mockup."""
    avoid = []
    for layout, box_ in logos:
        r = fitted(box_, man['layouts'][layout]['aspect'])
        if comp.get('left_top'):
            r = (box_[0], box_[1], r[2], r[3])
        g = clear_ratio(cfg, man, layout) * r[3]
        avoid.append((r[0] - g, r[1] - g, r[2] + 2 * g, r[3] + 2 * g))
    vb = Logo(OUT / (GRAPHIC_DARK if dark else GRAPHIC)).vb
    r = styles.place_graphic(comp, w, h, vb[2] / vb[3], avoid + list(words))
    if not r:
        return ''
    return box(x, y, w, h, graphic(*r, dark), 'overflow:hidden')


def composed_logo(comp, W, H, classic, variant, pos='center'):
    """(html, (layout, box)) for a mockup's logo, where the art direction moves it."""
    if comp and 'logo' in comp:
        fx, fy, fw, fh = comp['logo']
        classic, pos = (fx * W, fy * H, fw * W, fh * H), 'left top'
        comp['left_top'] = True
    layout = brand_layout(classic[2] / classic[3])
    return place(*classic, layout, variant, pos), (layout, classic)


def photo(x, y, w, h, i, extra=''):
    if PHOTOS:
        return box(x, y, w, h, '', f'background:url({PHOTOS[i % len(PHOTOS)]}) center/cover;{extra}')
    # no photography: a dark or tint field with the graphic element, never an empty grey box (and not the
    # primary colour, which the graphic element often is)
    return box(x, y, w, h, graphic(w * .1, h * .1, w * .8, h * .8, i % 2 == 0), f'background:{DARK if i % 2 == 0 else TINT};overflow:hidden;{extra}')


def lines(x, y, w, n, gap=3):
    return ''.join(box(x, y + i * gap, w * (1, .94, .98, .7)[i % 4], 1.1, '', 'background:#d9dae0;border-radius:1mm') for i in range(n))


def paper(x, y, w, h, inner, bg='#fff'):
    return box(x, y, w, h, inner, f'background:{bg};border:.25mm solid {LINE};overflow:hidden')


pages, toc = [], []


def page(key, body, lead=None, bg='#fff', listed=True, head=True, folio=True):
    if lead is None or lead == '':
        lead = T.get('l_' + key, '')
    n = len(pages) + 1
    top = ''
    if head:
        top = (f'<h2 class="abs" style="left:18mm;top:17mm">{content.get("titles", {}).get(key, T["t_" + key])}</h2>'
               f'<p class="abs" style="left:160mm;top:17mm;width:119mm">{content.get("leads", {}).get(key, lead)}</p>')
    foot = f'<div class="abs folio"><span>{NAME} · {T["guidelines"]}</span><span>{n:02d}</span></div>' if folio else ''
    pages.append(f'<section class="page" data-key="{key}" style="background:{bg}">{top}{body}{foot}</section>')
    if listed:
        toc.append((content.get('titles', {}).get(key, T['t_' + key]), n))


# ---- core pages ------------------------------------------------------------
def p_cover():
    comp = styles.composition(cfg, 'cover')
    art_ = composed(comp, 0, 0, 297, 210, True) if comp else graphic(150, 90, 129, 100, True)
    body = art_ + place(18, 18, 110, 32, LOCKUP, 'reversed', 'left top')
    # keep hyphenated words whole in the big headline
    headline = re.sub(r'(\S+-\S+)', r'<span style="white-space:nowrap">\1</span>', TAG or NAME)
    body += txt(18, 100, 128 if GRAPHIC else 150, headline, 38, text_on(DARK), 700, HF, 'line-height:1.05;text-wrap:balance')
    body += txt(18, 178, 180, f'{T["guidelines"]} · {T["version"]} {cfg.get("version", "0.1")}', 11, text_on(DARK))
    page('cover', body, bg=DARK, listed=False, head=False, folio=False)


def p_idea():
    items = content.get('idea', [])
    if not items:
        die('content.idea is required: 1-3 entries explaining what the mark is made of')
    w = (261 - 6 * (len(items) - 1)) / len(items)
    body = ''
    if len(items) == 1:
        it = items[0]
        art_ = asset(it['image']) if it.get('image') else src(it.get('layout', SYM))
        body = box(18, 44, 170, 146, '', f'background:{TINT};border-radius:2mm')
        body += box(48, 69, 110, 96, img(art_, 'width:100%;height:100%;object-fit:contain'))
        body += txt(198, 44, 81, it['title'], 20, weight=700, font=HF) + txt(198, 62, 81, it['text'], 12, GREY)
        items = []
    for i, it in enumerate(items):
        x = 18 + i * (w + 6)
        body += box(x, 55, w, 80, '', f'background:{TINT};border-radius:2mm')
        body += box(x + 10, 65, w - 20, 60, img(asset(it['image']) if it.get('image') else src(it.get('layout', SYM)), 'width:100%;height:100%;object-fit:contain'))
        body += txt(x, 142, w, it['title'], 12, weight=700, font=HF) + txt(x, 150, w - 4, it['text'], 9, GREY)
    page('idea', body, content.get('leads', {}).get('idea', ''))


def p_primary():
    page('primary', tile(18, 48, 261, 130, TINT, 'primary', pad=.18) + cap(18, 182, content.get('primary_note', ''), 261))


def p_construction():
    layout = cfg.get('construction_layout', 'primary')
    x0, y0, w, h = man['layouts'][layout]['box']
    u = cfg.get('unit') or h / 8
    pad = 2 * u
    vw, vh = w + 2 * pad, h + 2 * pad
    sw = vh / 900
    grid = ''.join(f'<line x1="{x0 + i * u}" x2="{x0 + i * u}" y1="{y0 - pad}" y2="{y0 + h + pad}"/>' for i in range(int(w / u) + 1))
    grid += ''.join(f'<line y1="{y0 + i * u}" y2="{y0 + i * u}" x1="{x0 - pad}" x2="{x0 + w + pad}"/>' for i in range(int(h / u) + 1))
    k = min(261 / vw, 122 / vh)
    art = (f'<svg viewBox="{x0 - pad} {y0 - pad} {vw} {vh}" style="width:{vw * k}mm;height:{vh * k}mm">'
           f'<g stroke="{ACCENT}" stroke-opacity=".35" stroke-width="{sw}">{grid}</g>'
           f'<image href="{src(layout)}" x="{x0}" y="{y0}" width="{w}" height="{h}"/>'
           f'<rect x="{x0 - u}" y="{y0}" width="{u}" height="{u}" fill="{ACCENT}" fill-opacity=".8"/></svg>')
    body = box(18, 46, 261, 122, art, 'display:flex;justify-content:center;align-items:center')
    notes = [f'<b>u</b> = {content.get("unit_note", "")}'] + content.get('construction_notes', [])
    body += ''.join(txt(18 + i * 88, 176, 82, n, 9, GREY) for i, n in enumerate(notes[:3]))
    page('construction', body)


def p_space():
    n = cfg.get('clear_space_units', 2)

    def zone(x, y, w, h, layout):
        bx, by, bw, bh = man['layouts'][layout]['box']
        u = cfg.get('unit') or man['layouts']['primary']['box'][3] / 8
        m = n * u
        k = min(w / (bw + 2 * m), h / (bh + 2 * m))
        W, H = (bw + 2 * m) * k, (bh + 2 * m) * k
        inner = box(m * k, m * k, bw * k, bh * k, img(src(layout), 'width:100%;height:100%'), 'background:#fff')
        inner += txt(0, m * k / 2 - 2, W, f'{n}u', 8, DARK, 700, extra='text-align:center')
        return box(x + (w - W) / 2, y + (h - H) / 2, W, H, inner, f'background:{TINT};outline:.3mm dashed {ACCENT}')

    body = zone(18, 48, 170, 75, 'primary') + (zone(18, 128, 170, 62, SYM) if SYM != 'primary' else '')
    mins = cfg.get('min_size', {})
    y = 55
    for layout in [l for l in ('primary', SYM) if l in man['layouts']][:2 if SYM != 'primary' else 1]:
        m = mins.get(layout, {'mm': 25 if layout == 'primary' else 8, 'px': 120 if layout == 'primary' else 24})
        asp = man['layouts'][layout]['aspect']
        body += place(200, y, m['mm'], m['mm'] / asp, layout, pos='left')
        body += cap(200, y + m['mm'] / asp + 3, f'<b>{T[layout]}</b> · {m["mm"]} mm {T["min_print"]} · {m["px"]} px {T["min_screen"]}', 79)
        y += m['mm'] / asp + 20
    body += box(200, y + 4, 40, 14, img('logo/icons/favicon.svg', 'width:32px') + ' &nbsp; ' + img('logo/icons/favicon.svg', 'width:16px'))
    body += cap(200, y + 20, content.get('favicon_note', T['favicon']), 79)
    page('space', body, T['l_space'].format(n=n))


def p_variants():
    cells = [(T[k], tile, k) for k in man['layouts']]
    cells += [(T['app_icon'], 'icon', 'app-icon'), (T['favicon'], 'icon', 'favicon')]
    cells = cells[:8]
    notes = content.get('variant_notes', [])
    cols = 5 if len(cells) == 5 else 4   # five shapes (symbol, lockup, wordmark, app icon, favicon) still stand in one row
    pitch = 265.2 / cols
    w = pitch - 4.3
    h = 84 if len(cells) <= 4 else (72 if cols == 5 else 56)   # one row of tiles: let them stand taller, with a line on when to use each
    body = ''
    for i, (label, kind, key) in enumerate(cells):
        x, y = 18 + (i % cols) * pitch, 48 + (i // cols) * 70
        if kind == 'icon':
            body += box(x, y, w, h, img(f'logo/icons/{key}.svg', f'width:{min(34, w * .55):.1f}mm;height:{min(34, w * .55):.1f}mm;outline:.25mm solid {LINE};border-radius:20%'), f'background:{TINT};border-radius:2mm;display:flex;align-items:center;justify-content:center')
        else:
            body += tile(x, y, w, h, TINT, key)
        body += cap(x, y + h + 2, label, w)
        if i < len(notes):
            body += txt(x, y + h + 8, w, notes[i], 7.5, GREY)
    page('variants', body)


def p_colourv():
    cells = [(T['v_colour'], '#ffffff', 'colour', True), (T['v_reversed'], DARK, 'reversed', False),
             (T['v_white'], PRIMARY, 'white', False), (T['v_mono'], TINT, 'mono', False),
             (T['v_black'], '#ffffff', 'black', True), (T['v_white'], '#000000', 'white', False)]
    h = 47 if PHOTOS else 62
    body = ''
    for i, (label, bg, variant, edge) in enumerate(cells):
        x, y = 18 + (i % 3) * 88, 46 + (i // 3) * (h + 9)
        body += tile(x, y, 85, h, bg, None, variant, border=edge) + cap(x, y + h + 1.5, label, 85)
    if PHOTOS:
        for i in range(min(2, len(PHOTOS))):
            x = 18 + i * 132
            body += photo(x, 158, 129, 31, i, 'border-radius:2mm')
            body += box(x, 158, 129, 31, '', 'background:rgba(0,0,0,.52);border-radius:2mm') + place(x + 30, 163, 69, 21, None, 'white')
        body += cap(18, 190.5, T['on_photo'], 120)
    page('colourv', body)


def p_misuse():
    L = best(2.2)
    base = 'width:50mm;height:30mm;object-fit:contain;'
    one = lambda style, v='colour': img(src(L, v), base + style)
    # a transform, because an SVG in <img> keeps its own proportions whatever object-fit says
    stretch = 'scaleY(2.3)' if man['layouts'][L]['aspect'] >= 2 else 'scale(1.2,.6)'
    bad = [('bad_stretch', one(f'transform:{stretch}'), TINT), ('bad_rotate', one('transform:rotate(-18deg)'), TINT),
           ('bad_hue', one('filter:hue-rotate(130deg) saturate(2) brightness(1.25)'), TINT), ('bad_shadow', one('filter:drop-shadow(2mm 2mm .8mm rgba(0,0,0,.5))'), TINT),
           ('bad_fade', one('opacity:.25'), TINT), ('bad_contrast', one('', 'mono'), PRIMARY),
           ('bad_crop', one('transform:translate(24mm,9mm) scale(1.5)'), TINT), ('bad_box', one(f'width:44mm;height:22mm;outline:1.2mm solid {ACCENT}'), TINT)]
    body = ''
    for i, (key, art, bg) in enumerate(bad):
        x, y = 18 + (i % 4) * 66.3, 50 + (i // 4) * 68
        body += box(x, y, 62, 55, art, f'background:{bg};border-radius:2mm;display:flex;align-items:center;justify-content:center;overflow:hidden')
        body += cap(x, y + 57, f'<b style="color:#c0262d">✕</b> {T[key]}', 62)
    page('misuse', body)


def p_palette():
    sw = cfg.get('palette') or [{'name': T['primary'], 'hex': PRIMARY}, {'name': 'Dark', 'hex': DARK}]
    main, rest = [s for s in sw if s.get('role', 'main') == 'main'], [s for s in sw if s.get('role') == 'support']

    def swatch(x, y, w, h, s, big):
        c = norm(s['hex'])
        info = f'HEX {c.upper()}<br>RGB {" ".join(map(str, rgb(c)))}<br>CMYK {" ".join(map(str, s.get("cmyk") or cmyk(c)))}'
        if s.get('pantone'):
            info += f'<br>≈ {s["pantone"]}'
        info += f'<br>{contrast(c, "#fff"):.1f}:1 / {contrast(c, "#000"):.1f}:1' if big else ''
        inner = f'<div style="font:700 {13 if big else 10}pt {HF}">{s["name"]}</div><div style="font:500 {7.5 if big else 6.5}pt/1.6 {BF};font-variant-numeric:tabular-nums">{info}</div>'
        return box(x, y, w, h, inner, f'background:{c};color:{text_on(c)};padding:3.5mm;display:flex;flex-direction:column;justify-content:space-between;border:.25mm solid {LINE};border-radius:2mm')

    body = ''
    if main:
        w = (261 - 3 * (len(main) - 1)) / len(main)
        body += ''.join(swatch(18 + i * (w + 3), 48, w, 66 if rest else 98, s, True) for i, s in enumerate(main))
    if rest:
        w = (261 - 3 * (len(rest) - 1)) / len(rest)
        body += ''.join(swatch(18 + i * (w + 3), 117, w, 34, s, False) for i, s in enumerate(rest))
    parts = [(TINT if TINT != DARK else '#ffffff', 60, T['ratio_ground']), (DARK, 30, T['ratio_dark']), (PRIMARY, 10, T['ratio_accent'])]
    body += txt(18, 155, 120, f'<b>{T["ratio"]}</b>', 8)
    x = 18
    for colour, share, label in parts:
        w = 261 * share / 100
        body += box(x, 160, w, 11, f'{share}% {label}', f'background:{colour};color:{text_on(colour)};font:700 7pt/11mm {BF};'
                    f'padding-left:2.5mm;border:.25mm solid {LINE};white-space:nowrap;overflow:hidden')
        x += w
    body += cap(18, 176, content.get('palette_note', ''), 125) + cap(154, 176, T['cmyk_note'] + ' (white / black)', 125)
    page('palette', body, content.get('leads', {}).get('palette', ''))


def p_type():
    body = ''
    for i, (role, label) in enumerate([('heading', T['heading_font']), ('body', T['body_font'])]):
        f = HF if role == 'heading' else BF
        y = 46 + i * 72
        body += txt(18, y, 50, 'Aa', 68, weight=700 if role == 'heading' else 400, font=f, extra='line-height:1')
        body += txt(18, y + 30, 100, f'<b>{FAM[role]}</b><br>{label}. {cfg["fonts"][role].get("licence", "")}', 9, GREY)
        body += txt(18, y + 45, 115, cfg.get('charset', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ<br>abcdefghijklmnopqrstuvwxyz<br>0123456789 &amp; @ € % ? !'), 12, font=f)
    y = 46
    for size, lead, weight, font in [(30, 34, 700, HF), (20, 24, 700, HF), (13, 17, 700, HF), (10, 15, 400, BF), (8, 11, 400, BF)]:
        body += box(150, y, 129, .25, '', f'background:{LINE}')
        body += txt(150, y + 4, 28, f'{size} / {lead} pt<br>{weight}', 7, GREY)
        body += txt(182, y + 3, 97, T['specimen'] if size < 14 else (TAG or NAME), size, weight=weight, font=font, extra='max-height:29mm;overflow:hidden')
        y += {30: 38, 20: 30, 13: 24, 10: 24, 8: 20}[size]
    page('type', body)


def p_graphic():
    if not GRAPHIC:
        die('graphic.file is required: design one supporting element from the shapes in this logo')
    body = box(18, 46, 128, 62, '', f'background:{TINT};border-radius:2mm') + graphic(26, 52, 112, 50)
    body += box(151, 46, 128, 62, '', f'background:{DARK};border-radius:2mm') + graphic(159, 52, 112, 50, True)
    body += txt(18, 112, 261, cfg['graphic'].get('rule', ''), 10, GREY)
    vb = Logo(OUT / GRAPHIC_DARK).vb
    for i, (key, spot) in enumerate((('use_whole', None), ('use_crop', ('corner', .3, .2)), ('use_edge', ('band', 0, .55)))):
        x, w, h = 18 + i * 88.5, 84, 52
        r = styles.place_graphic({'graphic': spot}, w, h, vb[2] / vb[3]) if spot else fitted((12, 12, 60, 28), vb[2] / vb[3])
        body += box(x, 122, w, h, graphic(*r, True) if r else '', f'background:{DARK};overflow:hidden;border-radius:2mm')
        body += txt(x, 177, w, f'<b>{T[key]}</b><br>{T[key + "_rule"]}', 8, GREY)
    page('graphic', body)


def p_photo():
    if not PHOTOS:
        return
    n = min(4, len(PHOTOS))
    w = (261 - 4 * (n - 1)) / n
    body = ''.join(photo(18 + i * (w + 4), 48, w, 105, i, 'border-radius:2mm') for i in range(n))
    for i, it in enumerate(content.get('photo_rules', [])[:3]):
        body += txt(18 + i * 88, 160, 82, f'<b>{it["title"]}</b><br>{it["text"]}', 9, GREY)
    page('photo', body, content.get('leads', {}).get('photo', ''))


def p_icons():
    found = icons.settings(cfg)
    if not found:
        return
    names, style, weight = found
    def icon(name, colour, x, y, size):
        return box(x, y, size, size, icons.svg(name, colour, style, weight, 'style="width:100%;height:100%;display:block"'))
    body = ''
    for i, name in enumerate(names[:24]):
        x, y = 18 + (i % 6) * 27, 46 + (i // 6) * 27
        body += box(x, y, 24, 24, '', f'background:{TINT};border-radius:2mm') + icon(name, DARK, x + 5.5, y + 5.5, 13)
    # one icon large on its grid, then the set at interface sizes
    grid = ''.join(f'<path d="M{i} 0V24M0 {i}H24" stroke="{LINE}" stroke-width=".05" fill="none"/>' for i in range(25))
    keyline = f'<rect x="2" y="2" width="20" height="20" fill="none" stroke="{PRIMARY}" stroke-width=".12"/>'
    body += box(186, 46, 93, 93, f'<svg viewBox="0 0 24 24" style="width:100%;height:100%;display:block">{grid}{keyline}</svg>')
    body += icon('pin' if 'pin' in names else names[0], DARK, 186, 46, 93)
    body += cap(186, 141, T['icon_grid'], 93)
    for row, (bg, colour) in enumerate(((TINT, DARK), (DARK, text_on(DARK)))):
        y = 157 + row * 15
        body += box(18, y, 159, 12, '', f'background:{bg};border-radius:2mm')
        for i, name in enumerate(names[:10]):
            body += icon(name, colour, 24 + i * 15, y + 3, 6)
    body += cap(18, 189, T['icon_small'], 159)
    rules = ''.join(f'<b style="color:{DARK}">{T[k]}</b> {T[k + "_rule"]}<br>' for k in ('icon_one', 'icon_label', 'icon_contrast'))
    body += box(186, 157, 93, 34, f'<p>{rules}</p>')
    page('icons', body)


def shot_diagram(kind):
    """A schematic of a framing, drawn in the brand's tints: a diagram, never a stand-in photograph."""
    ink, soft = DARK, PRIMARY
    words = f'<path d="M6 10H38M6 15H30" stroke="{ink}" stroke-width="2.6" fill="none"/>'
    shapes = {
        'shot_space': words + f'<circle cx="40" cy="54" r="17" fill="{soft}"/>',
        'shot_detail': f'<circle cx="38" cy="46" r="34" fill="{soft}"/><circle cx="38" cy="46" r="13" fill="{ink}"/>',
        'shot_above': (f'<circle cx="30" cy="38" r="21" fill="#fff"/><circle cx="30" cy="38" r="12" fill="{soft}"/>'
                       f'<circle cx="47" cy="62" r="8" fill="{ink}"/><path d="M8 58V76" stroke="{ink}" stroke-width="2"/>'),
        'shot_people': (f'<circle cx="24" cy="28" r="8" fill="{ink}"/><path d="M10 80V52A14 14 0 0 1 38 52V80Z" fill="{ink}"/>'
                        f'<path d="M36 54H56" stroke="{soft}" stroke-width="5" fill="none"/><path d="M0 66H60" stroke="{ink}" stroke-width="1"/>'),
    }[kind]
    return f'<svg viewBox="0 0 60 80" style="width:100%;height:100%;display:block">{shapes}</svg>'


def p_photostyle():
    own = cfg.get('photography', {})
    if own is False:
        return
    body = ''
    for i, key in enumerate(('shot_space', 'shot_detail', 'shot_above', 'shot_people')):
        x = 18 + i * 49
        body += box(x, 46, 45, 60, shot_diagram(key), f'background:{TINT};border-radius:2mm;overflow:hidden')
        body += cap(x, 108, f'<b>{T[key]}</b><br>{T[key + "_rule"]}', 45)
    rules = own.get('rules') or content.get('photo_rules') or [{'title': T[k], 'text': T[k + '_rule']}
                                                            for k in ('photo_light', 'photo_colour', 'photo_truth')]
    for i, it in enumerate(rules[:3]):
        body += txt(18 + i * 66, 138, 61, f'<b>{it["title"]}</b><br>{it["text"]}', 9, GREY)
    shots = own.get('shots') or T.get(f'shots_{sectors.name_of(cfg)}') or T['shots']
    body += box(218, 46, 61, 140, f'<b style="font:700 11pt {HF};color:{DARK}">{T["shot_list"]}</b>'
                f'<ol style="margin:3mm 0 0;padding-left:5mm;font:9pt/1.5 {BF};color:{GREY}">'
                + ''.join(f'<li style="margin-bottom:2mm">{s}</li>' for s in shots[:8]) + '</ol>',
                f'background:{TINT};border-radius:2mm;padding:5mm')
    body += cap(18, 185, T['diagram_note'], 190)
    page('photostyle', body)


def p_motion():
    found = motion.settings(cfg)
    frames = [f'templates/motion/frame-{i}.png' for i in range(1, len(motion.STORYBOARD) + 1)]
    if not found or not all((OUT / f).exists() for f in frames):
        return
    style, seconds = found
    body = ''
    for i, (frame, t) in enumerate(zip(frames, motion.STORYBOARD)):
        x = 18 + i * 66.5
        body += box(x, 46, 61.5, 61.5, img(frame, 'width:100%;height:100%;display:block'), 'border-radius:2mm;overflow:hidden')
        body += cap(x, 109.5, f'{t:g} s · {T[f"motion_frame_{i + 1}"]}', 61.5)
    # the easing curve: progress against time
    x1, y1, x2, y2 = motion.EASE
    curve = (f'<svg viewBox="-4 -4 108 68" style="width:100%;height:100%;display:block">'
             f'<path d="M0 0V60H100" stroke="{LINE}" stroke-width=".6" fill="none"/>'
             f'<path d="M0 60C{x1 * 100} {60 - y1 * 60} {x2 * 100} {60 - y2 * 60} 100 0" stroke="{DARK}" stroke-width="1.4" fill="none"/></svg>')
    body += box(18, 126, 80, 52, curve)
    body += cap(18, 180, f'{T["motion_curve"]} cubic-bezier({", ".join(f"{v:g}" for v in motion.EASE)})', 90)
    facts = [(T['motion_move'], f'{T["motion_style_" + style]} {T["motion_time"].format(move=motion.MOVE, seconds=seconds)}'),
             (T['motion_never'], T['motion_never_rule']), (T['motion_still'], T['motion_still_rule'])]
    for i, (title, text) in enumerate(facts):
        body += txt(112 + i * 57, 128, 53, f'<b>{title}</b><br>{text}', 9, GREY)
    body += cap(112, 180, T['motion_files'], 167)
    page('motion', body)


def p_illustration():
    found = illustration.settings(cfg)
    if not found:
        return
    scenes, style = found
    corners = (icons.settings(cfg) or (0, 'round'))[1]
    colours = {'brand': PRIMARY, 'ink': DARK, 'soft': TINT, 'paper': '#ffffff'}
    body = ''
    for i, name in enumerate(scenes[:6]):
        x, y = 18 + (i % 3) * 63, 46 + (i // 3) * 68
        drawing = illustration.svg(name, colours, style, corners, 'style="width:100%;height:100%;display:block"')
        body += box(x, y, 59, 55, drawing, f'border:.25mm solid {LINE};border-radius:2mm;padding:5mm 4mm')
        body += cap(x, y + 57, T[f'ill_{name}'], 59)
    rules = ''.join(f'<p style="margin:0 0 4mm"><b style="color:{DARK}">{T[k]}</b><br>{T[k + "_rule"]}</p>'
                    for k in ('ill_one', 'ill_where', 'ill_people', 'ill_logo'))
    body += box(211, 46, 68, 130, rules)
    page('illustration', body)


# ---- the brand at work -----------------------------------------------------
def headline_size(width, text, largest, lines=3):
    """A point size at which the headline sets in about that many lines and its longest word fits the width (mm)."""
    em = .353 * .56                                   # mm per point per character, a safe average
    longest = max(len(w) for w in text.split())
    return round(min(largest, width / (longest * em), width * lines / (len(text) * em * 1.1)), 1)


def campaign_face(kind, W, H, ground='dark'):
    """A poster, story or billboard: logo, one headline, the graphic element. Every size follows from W and H."""
    text = TAG or NAME
    dark = ground == 'dark'
    ink = text_on(DARK) if dark else DARK
    m = min(W, H) * .09
    if kind == 'billboard':
        lw, lh, width, top = W * .34, H * .2, W * .55, H * .42
        size = headline_size(width, text, H * .55, 2)
    else:
        lw, lh, width, top = W * .5, H * (.14 if kind == 'poster' else .1), W - 2 * m, H * (.25 if kind == 'poster' else .2)
        size = headline_size(width, text, W * .3)
    mark = (brand_layout(lw / lh), (m, m, lw, lh))
    n = max(1, -(-len(text) * size * .353 * .56 // width))
    words = [(m, top, width, n * size * .353 * 1.15), (m, top + n * size * .353 * 1.15, width, m)]
    body = place(*mark[1], mark[0], 'reversed' if dark else 'colour', 'left top')
    if GRAPHIC:
        body += composed(styles.campaign(cfg, kind), 0, 0, W, H, dark, [mark], words)
    body += txt(m, top, width, text, size, ink, 700, HF, 'line-height:1.08;text-wrap:balance')
    if kind != 'billboard':
        body += txt(m, words[1][1] + m * .25, width, WEB, max(4.5, size * .28), ink)
    return body


def p_keyvisual():
    body = (paper(18, 46, 96, 136, campaign_face('poster', 96, 136), DARK) + cap(18, 185, T['poster'], 96)
            + paper(120, 46, 76.5, 136, campaign_face('story', 76.5, 136, 'tint'), TINT) + cap(120, 185, T['story'], 76.5)
            + paper(203, 46, 76, 38, campaign_face('billboard', 76, 38), DARK) + cap(203, 87, T['billboard'], 76))
    rules = ''.join(f'<p style="margin:0 0 4mm"><b style="color:{DARK}">{T[k]}</b><br>{T[k + "_rule"]}</p>'
                    for k in ('kv_headline', 'kv_logo', 'kv_graphic', 'kv_space'))
    body += box(203, 100, 76, 82, rules)
    page('keyvisual', body)


def laid(x, y, w, h, inner, turn=0, bg='#fff', radius=0):
    """A printed piece lying or hanging: turned a little, with a soft shadow."""
    return box(x, y, w, h, inner, f'background:{bg};overflow:hidden;transform:rotate({turn}deg);border-radius:{radius}mm;'
               'box-shadow:0 1mm 2mm rgba(0,0,0,.14),0 5mm 12mm rgba(0,0,0,.2)')


def p_inuse():
    front, back, sheet = stationery_faces()
    body = ''
    if 'envelopes' in APPS:
        dl, _, folder = envelope_faces()
        body += laid(190, 13, 98, 138, folder, 4, DARK) + laid(12, 114, 121, 60.5, dl, -5)
    # nothing lies over a logo or a headline
    body += laid(90, 34, 105, 148.5, sheet, -2) + laid(11, 26, 85, 55, front, -8, DARK) + laid(204, 150, 85, 55, back, 6)
    page('inuse', body, '', bg=TINT, head=False, folio=False)


def p_street():
    wall = box(0, 0, 297, 168, '', 'background:linear-gradient(160deg,#dcd8d1,#c6c1b8)')
    wall += box(0, 168, 297, 42, '', 'background:linear-gradient(#8d8a85,#a5a19b)')
    wall += laid(24, 22, 88, 124.5, campaign_face('poster', 88, 124.5), 0, DARK)
    wall += laid(122, 22, 88, 124.5, campaign_face('poster', 88, 124.5, 'tint'), 0, TINT)
    screen = box(2, 2, 62, 110, campaign_face('story', 62, 110), f'background:{DARK};overflow:hidden;border-radius:5mm')
    wall += laid(218, 62, 66, 114, screen, 0, '#14161a', 7)
    page('street', wall, '', head=False, folio=False)


# ---- applications ----------------------------------------------------------
def stationery_faces():
    card = dict(styles.composition(cfg, 'card') or {}) or None
    mark, spot = composed_logo(card, 85, 55, (14, 12, 57, 28), 'reversed')
    front = mark + (composed(card, 0, 0, 85, 55, True, [spot]) if card else graphic_near((14, 12, 57, 28), 55, 36, 28, 18, True))
    sheet_comp = styles.composition(cfg, 'letterhead')
    legal_y = 131 if sheet_comp and sheet_comp['graphic'][0] == 'band' else 137
    back = (place(79 - (bw := 14 if SYM == 'symbol' else card_logo_width(cfg, SYM)), 6, bw, 14, SYM, pos='center' if SYM == 'symbol' else 'right top') + txt(7, 7, 55, T['person'], 11, weight=700, font=HF) + txt(7, 13, 55, T['role'], 7.5, GREY)
            + txt(7, 33, 70, f'{PHONE}<br>{EMAIL}<br>{WEB}<br>{T["address"]}', 7, GREY))
    sheet = (place(12, 10, 36, 16, LOCKUP, pos='left top') + txt(62, 11, 32, f'{WEB}<br>{T["address"]}', 5.5, GREY, extra='text-align:right')
             + txt(12, 37, 70, f'{T["client"]}<br>{T["address"]}<br><br><b>{T["subject"]}</b><br><br>{T["dear"]}', 6.5)
             + lines(12, 68, 81, 8) + txt(12, 100, 60, f'{T["regards"]}<br><br><b>{T["person"]}</b><br>{T["role"]}', 6.5)
             + txt(12, legal_y, 70, T['legal'], 5, GREY)
             + (composed(sheet_comp, 0, 0, 105, 148.5, words=[(10, legal_y - 2, 45, 6)]) if sheet_comp else graphic(76, 128, 25, 18)))
    return front, back, sheet


def a_stationery():
    front, back, sheet = stationery_faces()
    body = (paper(18, 50, 85, 55, front, DARK) + paper(32, 115, 85, 55, back) + cap(18, 176, T['business_card'], 110)
            + paper(165, 44, 105, 148.5, sheet) + cap(130, 150, T['letterhead'], 32))
    page('stationery', body, bg=TINT)


def envelope_faces():
    env = styles.composition(cfg, 'envelope')
    dl = (place(8, 7, 34, 15, None, pos='left top') + txt(8, 25, 50, T['address'], 5.5, GREY) + box(68, 28, 44, 18, '', f'border:.3mm dashed {LINE}')
          + (composed(env, 0, 0, 121, 60.5, words=[(6, 5, 60, 25), (66, 26, 48, 22)]) if env else graphic(4, 38, 30, 20)))
    c5 = place(45, 14, 31, 31, SYM, 'white')
    fc = styles.composition(cfg, 'folder')
    tag_y = 53 if fc else 108
    folder = (place(12, 14, 62, 30, None, 'reversed', 'left top')
              + (composed(fc, 0, 0, 98, 138, True, words=[(10, 12, 66, 34), (10, tag_y - 2, 80, 26)]) if fc else graphic(30, 55, 68, 50, True))
              + txt(12, tag_y, 76, TAG, 16, text_on(DARK), 700, HF) + txt(12, tag_y + 18, 70, WEB, 8, text_on(DARK)))
    return dl, c5, folder


def a_envelopes():
    dl, c5, folder = envelope_faces()
    body = (paper(18, 48, 121, 60.5, dl) + cap(18, 111, T['env_dl'], 121) + paper(18, 120, 121, 63, c5, PRIMARY) + cap(18, 186, T['env_c5'], 121)
            + paper(162, 46, 98, 138, folder, DARK) + cap(162, 187, T['folder'], 98))
    page('envelopes', body, bg=TINT)


def a_documents():
    rows = ''.join(f'<tr><td>{T["item"]} {i}</td><td>1</td><td>00.00</td></tr>' for i in (1, 2, 3))
    inv = (place(10, 9, 36, 17, LOCKUP, pos='left top') + txt(62, 9, 33, T['invoice'], 15, weight=700, font=HF, extra='text-align:right')
           + txt(10, 32, 60, f'{T["client"]}<br>{T["address"]}', 6.5, GREY)
           + f'<table class="abs" style="left:10mm;top:52mm;width:85mm"><tr><td><b>{T["description"]}</b></td><td>{T["qty"]}</td><td>{T["amount"]}</td></tr>{rows}</table>'
           + box(52, 92, 43, 11, f'{T["total"]} &nbsp; 00.00', f'background:{TINT};font:700 8pt {HF};padding:3mm;text-align:right')
           + txt(10, 112, 80, T['sample'], 26, '#c9cad1', 700, HF, 'transform:rotate(-16deg)') + txt(10, 137, 85, T['legal'], 5, GREY))
    sc = styles.composition(cfg, 'slide')
    s1 = (place(9, 8, 40, 16, None, 'reversed', 'left top') + (composed(sc, 0, 0, 128, 72, True, words=[(7, 6, 44, 20), (7, 31, 82, 12)]) if sc else '')
          + txt(9, 33, 80, T['slide_title'], 20, text_on(DARK), 700, HF) + ('' if sc else graphic(76, 38, 50, 32, True)))
    bars = ''.join(box(10 + i * 13, 62 - v, 9, v, '', f'background:{PRIMARY if i == 3 else TINT}') for i, v in enumerate([14, 21, 27, 38]))
    s2 = txt(9, 8, 100, T['slide_two'], 12, weight=700, font=HF) + place(114, 6, 9, 9, SYM) + bars + lines(72, 34, 46, 5)
    body = paper(18, 44, 105, 148.5, inv) + paper(140, 44, 128, 72, s1, DARK) + paper(140, 121, 128, 72, s2) + cap(18, 194, T['invoice'], 40) + cap(140, 194.5, T['presentation'], 60)
    page('documents', body, bg=TINT)


BUTTON = ((cfg.get('website') or {}).get('cta') or {}).get('label') or WEB   # real words only: the client's action, else the address


def a_email():
    sig = (txt(8, 10, 120, f'{T["dear"]}', 9) + lines(8, 18, 110, 4, 4) + txt(8, 38, 60, T['regards'], 9) + place(8, 50, 24, 24, SYM)
           + box(37, 50, .4, 24, '', f'background:{LINE}') + txt(41, 51, 90, f'<b>{T["person"]}</b><br>{T["role"]} · {NAME}<br>{PHONE}<br>{EMAIL}<br>{WEB}', 8.5, GREY))
    news = (box(0, 0, 109, 30, '', f'background:{DARK}') + place(8, 6, 46, 18, None, 'reversed', 'left') + photo(0, 30, 109, 45, 0)
            + txt(8, 83, 93, TAG or NAME, 15, weight=700, font=HF) + lines(8, 101, 93, 4, 4) + box(8, 120, 44, 9, BUTTON, f'background:{PRIMARY};color:{brand_text_on(PRIMARY, DARK)};border-radius:1.5mm;font:700 8pt/9mm {BF};text-align:center;white-space:nowrap;overflow:hidden'))
    body = paper(18, 48, 140, 100, sig) + cap(18, 151, T['signature'], 140) + paper(170, 44, 109, 145, news) + cap(170, 191, T['newsletter'], 100)
    page('email', body, bg=TINT)


def a_website():
    names = ('site-desktop.png', 'site-mobile.png', 'site-full-a.png', 'site-full-b.png')
    if not all((ASSETS / n).exists() for n in names):
        die('website: run build_site.py before build_guide.py')
    from PIL import Image
    size = {n: Image.open(ASSETS / n).size for n in names}
    dw, dh = size['site-desktop.png']
    w = 190
    h = w * dh / dw
    dots = ''.join(box(3 + i * 3.2, 2.1, 2, 2, '', f'background:{c};border-radius:50%') for i, c in enumerate(('#ff5f57', '#febc2e', '#28c840')))
    desk = box(18, 48, w, 7, dots, 'background:#e9eaee;border-radius:2mm 2mm 0 0') + box(18, 55, w, h, img('assets/site-desktop.png', 'width:100%;display:block'), f'border:.25mm solid {LINE};overflow:hidden')
    mw = 50
    mh = mw * size['site-mobile.png'][1] / size['site-mobile.png'][0]
    phone = box(224, 48, mw + 2.4, mh + 2.4, box(1.2, 1.2, mw, mh, img('assets/site-mobile.png', 'width:100%;display:block'), 'overflow:hidden;border-radius:3mm'), f'background:{DARK};border-radius:4.5mm')
    body = desk + cap(18, 58 + h, T['site_desktop'], w) + phone + cap(224, 52 + mh, T['site_mobile'], mw + 2.4)
    page('website', body, bg=TINT)
    (fw, fa), (_, fb) = size['site-full-a.png'], size['site-full-b.png']
    sw = min(128.5, 138 * fw / max(fa, fb))
    xs = (18, 18 + 261 - sw)
    body = ''
    for x, n, label in ((xs[0], 'site-full-a.png', T['site_top']), (xs[1], 'site-full-b.png', T['site_bottom'])):
        ih = sw * size[n][1] / size[n][0]
        body += box(x, 46, sw, ih, img('assets/' + n, 'width:100%;display:block'), f'border:.25mm solid {LINE};overflow:hidden') + cap(x, 48 + ih, label, sw)
    page('website_full', body, bg=TINT)


def drawing(path, x, y, w, caption=''):
    """A built SVG shown in the guide: the editable file itself, so the two cannot differ. Set inline, where the
    page's fonts reach it, with its ids made unique."""
    svg = re.sub(r'^<\?xml[^>]*>\s*|<title>.*?</title>\s*|<desc>.*?</desc>\s*', '', path.read_text(), flags=re.S)
    own = path.stem + '-'
    svg = re.sub(r'(\sid="|url\(#)', lambda m: m.group(1) + own, svg)
    vw, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    svg = re.sub(r'(<svg [^>]*?) width="[^"]*" height="[^"]*"', r'\1 style="display:block;width:100%;height:100%"', svg, count=1)
    h = w * vh / vw
    return box(x, y, w, h, svg, f'outline:.25mm solid {LINE};overflow:hidden') + (cap(x, y + h + 2, caption, w) if caption else '')


def a_sales():
    """The sales kit, drawn by build_templates.py."""
    prints, slides = OUT / 'templates/print', sorted((ASSETS / 'deck').glob('*.svg'), key=lambda f: int(f.stem.split('-')[-1]))
    if not (prints / 'one-pager.svg').exists() or not slides:
        print('WARNING: the sales kit has no guide pages: run build_templates.py first (it needs "templates" left on)')
        return
    page('sales', drawing(prints / 'one-pager.svg', 18, 46, 96, T['cap_onepager'])
         + drawing(prints / 'flyer-front.svg', 126, 46, 72, T['cap_flyer_front'])
         + drawing(prints / 'flyer-back.svg', 207, 46, 72, T['cap_flyer_back']), bg=TINT)
    w, body = 49, ''                                  # the brochure as it opens: cover, three spreads, back
    spots = [(18, 46), (75, 46), (124, 46), (181, 46), (230, 46), (18, 122), (67, 122), (124, 122)]
    for n, (x, y) in enumerate(spots, 1):
        body += drawing(prints / f'brochure-{n}.svg', x, y, w)
    page('brochure', body, bg=TINT)
    body = ''.join(drawing(f, 18 + (i % 4) * 66.5, 46 + (i // 4) * 42, 61.5) for i, f in enumerate(slides))
    page('deck', body, bg=TINT)


def lockup_fit(name, x, y, w, h, caption=''):
    """One lockup from templates/brands/, as large as the box holds, centred in it."""
    path = OUT / 'templates/brands' / f'{name}.svg'
    vw, vh = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', path.read_text()).groups())
    width = min(w, h * vw / vh)
    return drawing(path, x + (w - width) / 2, y + (h - width * vh / vw) / 2, width, caption)


def a_architecture():
    """Sub-brand and partner lockups, drawn by build_templates.py."""
    listing = OUT / 'logo/brands/manifest.json'
    if not listing.exists():
        print('WARNING: brand architecture has no guide pages: run build_templates.py first (it needs "templates" left on and the fonts)')
        return
    made = json.loads(listing.read_text())
    rules = lambda key, x, y, w: box(x, y, w, 190 - y, '<ul style="margin:0;padding-left:4mm;font:9pt/1.6 ' + BF + '">'
                                     + ''.join(f'<li style="margin-bottom:2mm">{r}</li>' for r in T[key]) + '</ul>')
    brands = made['brands']
    if brands:
        shown = brands[:8]                                    # the map: the master above, its parts under it
        cols = min(4, len(shown))
        rows = -(-len(shown) // cols)
        w, gap = min(61.5, (189 - 6 * (cols - 1)) / cols), 6
        left = 18 + (189 - cols * w - gap * (cols - 1)) / 2
        high, down = (50, 16) if rows == 1 else (38, 0)
        body = place(82.5, 46 + down, 60, 22, LOCKUP, 'colour') + box(112.4, 72 + down, .3, 8, '', f'background:{LINE}')
        for row in range(rows):
            here = shown[row * cols:(row + 1) * cols]
            y = 86 + down + row * (high + 16)
            if row == 0 and len(here) > 1:
                first, last = left + w / 2, left + (len(here) - 1) * (w + gap) + w / 2
                body += box(first, 80 + down, last - first + .3, .3, '', f'background:{LINE}')
            for i, b in enumerate(here):
                x = left + i * (w + gap)
                if row == 0:
                    body += box(x + w / 2, 80 + down, .3, 6, '', f'background:{LINE}')
                kind = 'endorsed' if 'endorsed' in b['kinds'] else 'stacked'        # the squarer one reads larger here
                body += box(x, y, w, high, '', f'border:.25mm solid {LINE};border-radius:2mm')
                body += lockup_fit(f"{b['slug']}-{kind}", x + 3, y + 3, w - 6, high - 6) + cap(x, y + high + 2, b['name'], w)
        body += rules('arch_rules', 216, 46, 63)
        if len(brands) > 8:
            print(f'WARNING: the architecture page shows 8 of {len(brands)} sub-brands; every one has its files')
        page('architecture', body, lead=T[f"arch_model_{made['model']}"])
        for start in range(0, len(brands), 3):                # every lockup, on light and on dark
            body = ''
            for row, b in enumerate(brands[start:start + 3]):
                y = 44 + row * 50
                kinds = list(b['kinds'])
                cells = [(f"{b['slug']}-{kinds[0]}", kinds[0]), (f"{b['slug']}-{kinds[0]}-reversed", kinds[0])]
                if len(kinds) > 1:
                    cells.append((f"{b['slug']}-{kinds[1]}", kinds[1]))
                for i, (name, kind) in enumerate(cells):
                    least = b['kinds'][kind]
                    note = b['name'] if i == 0 else ''
                    if i != 1 and least.get('mm'):
                        note = (note + ' · ' if note else '') + T['cap_min'].format(**least)
                    body += lockup_fit(name, 18 + i * 88.5, y, 84, 39)
                    body += cap(18 + i * 88.5, y + 41, note, 84) if note else ''
            page('lockups', body, listed=start == 0)

    body = ''
    names = [(f"partner-{p['slug']}", p['name']) for p in made['partners'][:3]] or [('partner-lockup', T['cap_partner_blank'])]
    for row, (name, label) in enumerate(names):
        y = 46 + row * 48
        body += lockup_fit(name, 18, y, 180, 38) + cap(18, y + 40, label, 180)
    page('cobrand', body + rules('cobrand_rules', 210, 46, 69))


def a_events():
    """The event kit, drawn by build_templates.py."""
    prints = OUT / 'templates/print'
    if not (prints / 'certificate.svg').exists():
        print('WARNING: the event kit has no guide pages: run build_templates.py first (it needs "templates" left on)')
        return
    shown = lambda name, x, y, w, key: drawing(prints / f'{name}.svg', x, y, w, T['cap_' + key])
    page('events', shown('rollup-850x2000', 18, 46, 50, 'rollup') + shown('backdrop', 76, 46, 90, 'backdrop')
         + shown('table-cover', 174, 46, 105, 'table') + shown('certificate', 174, 100, 66, 'certificate')
         + shown('event-badge', 248, 100, 31, 'badge') + shown('lanyard', 76, 164, 203, 'lanyard'), bg=TINT)


def a_ads():
    """The ads build_templates.py made, at one scale per page so their sizes compare."""
    folder = OUT / 'templates/ads'
    if not (folder / 'ad-300x250.svg').exists():
        print('WARNING: the ads have no guide pages: run build_templates.py first (it needs "templates" left on)')
        return

    def shown(w, h, x, y, k):
        return drawing(folder / f'ad-{w}x{h}.svg', x, y, w * k, f'{w} × {h}')

    k = .17
    page('ads', shown(160, 600, 18, 46, k) + shown(970, 250, 51, 46, k) + shown(300, 600, 228, 46, k)
         + shown(970, 90, 51, 95, k) + shown(728, 90, 51, 118, k) + shown(300, 250, 51, 141, k)
         + shown(336, 280, 108, 141, k) + shown(320, 100, 171, 141, k) + shown(320, 50, 171, 166, k), bg=TINT)
    k = .055
    page('adsocial', shown(1080, 1920, 18, 46, k) + shown(1080, 1350, 84, 46, k) + shown(1080, 1080, 150, 46, k)
         + shown(1200, 628, 213, 46, k), bg=TINT)


def a_social():
    post = styles.composition(cfg, 'social')
    if post:
        p1 = (place(6, 6, 16, 16, SYM, 'reversed', 'left top') + txt(6, 25, 56, TAG or NAME, 14, text_on(DARK), 700, HF)
              + composed(post, 0, 0, 66, 66, True, words=[(4, 4, 58, 37)]))
    else:
        p1 = place(6, 6, 16, 16, SYM, 'white') + txt(6, 40, 54, TAG or NAME, 16, brand_text_on(PRIMARY, DARK, 3), 700, HF)
    p2 = photo(0, 0, 66, 46, 1) + box(0, 46, 66, 20, '', 'background:#fff') + place(8, 49, 50, 14, None)
    bc = styles.composition(cfg, 'banner')
    banner = (place(10, 9, 60, 26, None, 'reversed', 'left') + txt(10, 38, 100, TAG, 11, text_on(DARK), 700, HF)
              + (composed(bc, 0, 0, 189, 56, True, words=[(8, 7, 100, 40)]) if bc else graphic(118, 3, 66, 48, True)))
    site = (place(4, 3, 30, 11, None, pos='left') + box(50, 6, 13, 5, '', f'background:{PRIMARY};border-radius:1mm') + photo(0, 17, 67, 24, 0)
            + txt(4, 43, 59, TAG or NAME, 8, weight=700, font=HF))
    body = (paper(18, 48, 66, 66, p1, DARK if post else PRIMARY) + paper(89, 48, 66, 66, p2) + cap(18, 116, T['post'], 100)
            + box(165, 48, 60, 60, img('logo/icons/app-icon-square.svg', 'width:100%;height:100%;border-radius:50%')) + cap(165, 110, T['profile'], 60)
            + paper(18, 125, 189, 56, banner, DARK) + cap(18, 183, T['cover'], 60) + paper(212, 125, 67, 56, site) + cap(212, 183, T['website'], 67)
            + paper(232, 48, 47, 66, photo(0, 0, 47, 66, 2)))
    page('social', body, bg=TINT)


def a_app():
    def phone(x, inner, bg):
        return box(x, 46, 64, 135, box(2.5, 2.5, 59, 130, inner, f'background:{bg};border-radius:7mm;overflow:hidden'), 'background:#1b1c21;border-radius:9mm')

    splash = place(14, 50, 31, 31, SYM, 'reversed') + txt(5, 98, 49, NAME, 13, text_on(DARK), 700, HF, 'text-align:center')
    home = place(5, 8, 30, 12, None, pos='left') + box(5, 24, 49, 32, graphic(20, 6, 26, 22, True), f'background:{DARK};border-radius:3mm') + ''.join(box(5, 61 + i * 17, 49, 14, lines(4, 4, 36, 2), f'border:.25mm solid {LINE};border-radius:2.5mm') for i in range(4))
    body = phone(18, splash, DARK) + phone(90, home, '#fff') + cap(18, 184, T['phone'], 100)
    body += box(170, 55, 46, 46, img('logo/icons/app-icon.svg', 'width:100%')) + box(228, 66, 24, 24, img('logo/icons/app-icon.svg', 'width:100%')) + cap(170, 104, T['app_icon'], 80)
    body += box(170, 125, 40, 12, img('logo/icons/favicon.svg', 'width:32px') + ' &nbsp; ' + img('logo/icons/favicon.svg', 'width:16px')) + cap(170, 140, T['favicon'], 60)
    page('app', body, bg=TINT)


def a_social_kit():
    """Shows the editable posts themselves, as build_templates.py wrote them."""
    missing = [n for n, _ in SOC.POSTS + SOC.CAROUSEL if not (OUT / f'templates/screen/{n}.png').exists()]
    if missing:
        die('social: run build_templates.py before build_guide.py (it needs Chrome to make screen/*.png)')
    w = 50
    h = w * SOC.H / SOC.W
    body = ''
    for y, row in ((44, SOC.POSTS), (44 + h + 14, SOC.CAROUSEL)):
        for i, (name, key) in enumerate(row):
            x = 18 + i * (w + 4)
            body += box(x, y, w, h, img(f'templates/screen/{name}.png', 'width:100%;height:100%;display:block'), f'border:.25mm solid {LINE}')
            body += cap(x, y + h + 2, T[key], w)
    rules = ''.join(f'<p style="margin:0 0 4mm"><b style="color:{DARK}">{T[k]}</b><br>{T[k + "_rule"]}</p>'
                    for k in ('feed_one', 'feed_rhythm', 'feed_photo', 'feed_words'))
    body += box(236, 44, 43, 150, rules)
    page('social_kit', body)


def a_signage():
    glass = ''.join(box(x, 36, 36, 62, '', 'background:linear-gradient(135deg,#cdd8ea,#eef2f9 45%,#c3cfe4);border:1.2mm solid #50546a') for x in (10, 52, 94))
    fascia = box(0, 0, 140, 28, place(30, 4, 80, 20, LOCKUP, 'reversed'), f'background:{DARK}') + glass + box(0, 100, 140, 6, '', 'background:#9a9ba4')
    way = place(8, 8, 18, 18, SYM, 'reversed') + ''.join(box(8, 36 + i * 15, 38, .3, '', 'background:rgba(255,255,255,.3)') + txt(8, 40 + i * 15, 42, w, 10, text_on(DARK), 700, HF) for i, w in enumerate(sectors.wayfinding(cfg, T)))
    body = (box(18, 46, 140, 106, fascia, 'background:#e8e5df;overflow:hidden') + cap(18, 154, T['fascia'], 100) + paper(166, 46, 54, 130, way, DARK) + cap(166, 179, T['totem'], 54)
            + paper(228, 46, 51, 40, place(7, 7, 37, 20, None, 'mono') + txt(0, 31, 51, WEB, 6, extra='text-align:center'), '#e6e8ec') + cap(228, 88, T['plaque'], 51)
            + box(230, 104, 1.5, 60, '', 'background:#777c8d') + box(231.5, 106, 46, 40, place(8, 8, 30, 24, SYM, 'white'), f'background:{PRIMARY}') + cap(236, 150, T['projecting'], 43))
    page('signage', body)


# ---- restaurant kit -----------------------------------------------------------
def menu_face(W, page_no=0):
    """One page of the menu, drawn W mm wide from the same layout as the editable A4."""
    k = W / 210                                   # everything is designed on A4 and scaled
    pt = 72 / 25.4
    out = place(24 * k, 20 * k, 80 * k, 30 * k, LOCKUP, 'colour', 'left top')
    out += box(24 * k, 58 * k, 162 * k, .3, '', f'background:{DARK}')
    for kind, y, v in sectors.menu_pages(sectors.menu_sections(cfg, T))[page_no]:
        if kind == 'section':
            out += txt(24 * k, y * k, 162 * k, html.escape(v), 15 * k * 1.1, brand_text_on('#fff', PRIMARY, 3) if contrast('#fff', PRIMARY) >= 3 else DARK, 700, HF)
        else:
            out += txt(24 * k, y * k, 140 * k, html.escape(v.get('name', '')), 11 * k * 1.1, weight=700, font=HF)
            out += txt(166 * k, y * k, 20 * k, html.escape(str(v.get('price', ''))), 11 * k * 1.1, extra='text-align:right')
            if v.get('desc'):
                out += txt(24 * k, (y + 6.5) * k, 130 * k, html.escape(v['desc']), 9 * k * 1.1, GREY)
    note = (cfg.get('menu') or {}).get('note', T['menu_note'])
    return out + txt(24 * k, 281 * k, 162 * k, html.escape(note), 8 * k * 1.1, GREY)


def cover_art(w, h, spot, logo_box):
    """The graphic element on a dark piece, clear of its logo."""
    if not GRAPHIC:
        return ''
    return composed({'graphic': spot}, 0, 0, w, h, True, [(brand_layout(logo_box[2] / logo_box[3]), logo_box)])


def a_menu():
    cover = place(12, 14, 70, 34, None, 'reversed', 'left top') + cover_art(105, 148.5, ('band', 0, .58), (12, 14, 70, 34))
    body = (paper(18, 42, 105, 148.5, cover, DARK) + paper(129, 42, 105, 148.5, menu_face(105)))
    rules = ''.join(f'<p style="margin:0 0 4mm"><b style="color:{DARK}">{T[k]}</b><br>{T[k + "_rule"]}</p>'
                    for k in ('menu_order', 'menu_price', 'menu_print'))
    body += box(241, 42, 40, 148, rules)
    page('menu', body, bg=TINT)


def a_table():
    mark = place(16, 16, 34, 34, SYM, 'reversed')
    coaster = box(18, 46, 66, 66, mark, f'background:{DARK};border-radius:50%;overflow:hidden')
    # each piece keeps the proportions of its editable file
    number = place(13, 9, 29, 17, None) + txt(0, 35, 55, '12', 58, weight=700, font=HF, extra='text-align:center;line-height:1')
    reserved = (place(9, 9, 46, 20, None, 'reversed', 'left top') + txt(9, 39, 96, T['reserved'], 26, text_on(DARK), 700, HF)
                + box(9, 66, 70, .25, '', f'background:{text_on(DARK)}') + txt(9, 69, 70, T['reserved_for'], 7, text_on(DARK)))
    band = place(72, 5.5, 48, 24, None, 'white')
    body = (coaster + cap(18, 126, T['coaster'], 66) + paper(95, 46, 55, 77.5, number) + cap(95, 126, T['table_number'], 55)
            + paper(162, 46, 110, 78, reserved, DARK) + cap(162, 126, T['reserved_card'], 110)
            + paper(18, 143, 192, 36, band, PRIMARY) + cap(18, 182, T['napkin'], 192))
    page('table', body, bg=TINT)


def a_uniforms():
    def apron(x, colour, variant):
        shape = ('<svg viewBox="-8 -10 106 142" style="width:100%;height:100%">'
                 f'<path d="M32 2 C32 -4 58 -4 58 2" fill="none" stroke="{colour}" stroke-width="3"/>'
                 f'<path d="M28 0 H62 L66 34 C70 44 80 46 88 46 L84 130 H6 L2 46 C10 46 20 44 24 34 Z" fill="{colour}"/>'
                 '<path d="M2 47 C-6 50 -6 62 -2 72 M88 47 C96 50 96 62 92 72" stroke="#8d8a85" stroke-width="1.4" fill="none"/>'
                 '<path d="M20 86 H70 V108 H20 Z M45 86 V108" fill="none" stroke="rgba(255,255,255,.22)" stroke-width=".8"/></svg>')
        return box(x, 46, 98, 131, shape) + place(x + 34, 46 + 17, 30, 21, None, variant)
    body = apron(30, DARK, 'reversed') + apron(142, '#d8cbb2', 'colour')
    body += cap(34, 180, T['apron_dark'], 90) + cap(150, 180, T['apron_light'], 90)
    body += box(250, 60, 31, 110, f'<p><b style="color:{DARK}">{T["apron"]}</b><br>{T["apron_rule"]}</p>')
    page('uniforms', body, bg=TINT)


# ---- sector kits described in kits.py ------------------------------------------
def kit_face(spec, W):
    """One piece of a sector kit, W mm wide on the page, from the same description as its editable file."""
    k = W / spec['w']
    H = spec['h'] * k
    ground = spec['ground']
    ink = text_on(DARK) if ground == 'dark' else brand_text_on(PRIMARY, DARK) if ground == 'primary' else DARK
    variant = {'dark': 'reversed', 'hivis': 'black', 'primary': 'white' if contrast('#fff', PRIMARY) >= 3 else 'colour'}.get(ground, 'colour')
    out, marks, words = '', [], []
    for el in spec['elements']:
        if el[0] == 'logo':
            _, x, y, w, h, mode, pos = el
            layout = best(w / h) if mode == 'lockup' else SYM if mode == 'symbol' else brand_layout(w / h)
            marks.append((layout, (x * k, y * k, w * k, h * k)))
            out += place(x * k, y * k, w * k, h * k, layout, variant, pos)
        elif el[0] == 'line':
            out += box(el[1] * k, el[2] * k, (el[3] - el[1]) * k, max(.15, spec['h'] * .004 * k), '', f'background:{ink}')
        elif el[0] == 'text':
            _, x, y, width, pt, key, role, align = el
            said = {'@web': WEB, '@phone': PHONE, '@tag': TAG or html.escape(cfg['name'])}.get(key) or T[key]
            size = pt * k
            if key == '@tag':
                size = headline_size(width * k, html.unescape(said), size)
            else:                                        # one line: shrink to the room it has
                size = min(size, width * k / (max(1, len(html.unescape(said))) * .353 * .6))
            left = x - width if align == 'right' else x
            lines = 3 if key == '@tag' else 1
            words.append((left * k, y * k, width * k, size * .353 * 1.25 * lines))
            out += txt(left * k, y * k - size * .353 * .12, width * k, said, round(size, 2), ink, 700 if role == 'heading' else 400,
                       HF if role == 'heading' else BF, f'line-height:1.15;text-align:{align}' + ('' if key == '@tag' else ';white-space:nowrap'))
        elif GRAPHIC:
            out = composed({'graphic': el[1:]}, 0, 0, W, H, ground == 'dark', marks, words) + out
    return out


def kit_page(name):
    body = ''
    for spec in kits.KITS[name]:
        x, y, W = spec['at']
        H = spec['h'] * W / spec['w']
        fill = {'dark': DARK, 'light': '#fbfaf8' if TINT == DARK else TINT, 'white': '#fff', 'primary': PRIMARY, 'hivis': kits.HIVIS}[spec['ground']]
        round_ = 'border-radius:50%;' if spec['round'] else ''
        edge = f'border:.25mm solid {LINE};' if spec['ground'] in ('white', 'light') else ''
        body += box(x, y, W, H, kit_face(spec, W), f'background:{fill};overflow:hidden;{round_}{edge}')
        body += cap(x, y + H + 1.5, T[spec['cap']], max(W, 40))
    x, y, w = kits.RULE_AT[name]
    body += box(x, y, w, 40, f'<p>{T["kit_" + name + "_rule"]}</p>')
    page(name, body, bg='#efede9')


def a_shop():
    kit_page('shop')


def a_trades():
    kit_page('trades')


def a_practice():
    kit_page('practice')


# ---- vehicles: three pages (the vans, how the livery is built, other vehicles and small items) ------------------
def vsvg(x, y, w, vb, inner):
    return f'<svg class="abs" style="left:{x}mm;top:{y}mm;width:{w}mm;height:{w * vb[1] / vb[0]:.2f}mm" viewBox="0 0 {vb[0]} {vb[1]}">{inner}</svg>'


def fit(layout, zone, scale=1.0, valign='c'):
    """A logo's rectangle inside zone (x, y, w, h), as large as the zone allows, in the logo's own shape."""
    a = man['layouts'][layout]['aspect']
    zx, zy, zw, zh = zone
    w = min(zw, zh * a) * scale
    h = w / a
    return zx + (zw - w) / 2, zy + (zh - h) / 2 if valign == 'c' else zy, w, h


def limg(layout, variant, r):
    x, y, w, h = r
    return f'<image href="{src(layout, variant)}" x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/>'


def vtext(x, y, text, size, fill, anchor='middle', weight=700):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{FAM["heading"]}" font-weight="{weight}" '
            f'font-size="{size:.1f}" fill="{fill}">{text}</text>')


def web_size(width, cap=26):
    return min(cap, width / (.56 * max(len(cfg.get('web', 'example.com')), 1)))


# the three liveries: light, dark, and the brand colour (white logo, unless the colour is too pale for it)
WRAP_OK = contrast(PRIMARY, '#ffffff') >= 3
LIVERY = {'light': ('#ffffff', 'colour', DARK, PRIMARY), 'dark': (DARK, 'reversed', '#ffffff', PRIMARY),
          'colour': ((PRIMARY, 'white', '#ffffff', DARK) if WRAP_OK else (DARK, 'reversed', '#ffffff', PRIMARY))}


def sill_art(zone, body, band, rect, dark):
    """The graphic element low on the body, or a colour band when the brand has none or it would vanish."""
    if GRAPHIC and norm(body) != PRIMARY:
        x, y, w, h = zone
        return f'<image href="{GRAPHIC_DARK if dark else GRAPHIC}" x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMinYMax meet"/>'
    bx, by, bw, bh = rect
    return f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{band}"/>'


def van_art(uid, style, marks=False):
    body, variant, ink, band = LIVERY[style]
    dark = style != 'light'
    z = V.van_side(uid, body)[1]
    sx, sy, sw, sh = z['sliding']
    if SYMBOL_FIRST:   # the symbol alone, large, on the sliding door; the graphic element on the rear panel
        L = SYM
        r = fit(L, (sx + 14, 34, sw - 28, 54), 1)
        live = sill_art((30, 34, 138, 104), body, band, (15, 158, 582, 9), dark)
        live += limg(L, variant, r)
        live += vtext(sx + sw / 2, 124, WEB, web_size(sw - 18, 15), ink)
    else:
        L = best(1.5)
        r = fit(L, (z['rear_panel'][0] + 8, 44, z['rear_panel'][2] - 16, 70), .96)
        live = sill_art((208, 106, 134, 78), body, band, (15, 158, 582, 9), dark)
        live += limg(L, variant, r)
        live += vtext(sx + sw / 2, 76, WEB, web_size(sw - 18), ink)
    art = V.van_side(uid, body, live)[0]
    if marks:
        art += van_marks(uid, z, r, L)
    return art


def van_marks(uid, z, r, L):
    """Keep-clear hatching and numbered call-outs over the van, for the livery page."""
    hid = f'{uid}h'
    s = (f'<defs><pattern id="{hid}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         f'<line x1="0" y1="0" x2="0" y2="6" stroke="{ACCENT}" stroke-width="1.5" opacity=".6"/></pattern></defs>')
    h = f'fill="url(#{hid})" stroke="{ACCENT}" stroke-width=".8" stroke-opacity=".7"'
    for x in z['seams']:
        s += f'<rect x="{x - 5}" y="22" width="10" height="166" {h}/>'
    hx, hy, hw, hh = z['handle']
    s += f'<rect x="{hx - 7}" y="{hy - 8}" width="{hw + 14}" height="{hh + 16}" rx="5" {h}/>'
    gx, gy, gw, gh = z['glass']
    s += f'<rect x="{gx - 3}" y="{gy - 3}" width="{gw + 6}" height="{gh + 6}" {h}/>'
    mx, my, mw, mh = z['mirror']
    s += f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" {h}/>'
    for cx, cy, rad in z['arches']:
        s += f'<path d="M{cx - rad - 6} {cy}A{rad + 6} {rad + 6} 0 0 1 {cx + rad + 6} {cy}Z" {h}/>'
    # clear space round the logo, in the brand's own unit
    bx, by, bw, bh = man['layouts'][L]['box']
    u = (cfg.get('unit') or man['layouts']['primary']['box'][3] / 8) * r[2] / bw
    m = cfg.get('clear_space_units', 2) * u
    s += (f'<rect x="{r[0] - m:.1f}" y="{r[1] - m:.1f}" width="{r[2] + 2 * m:.1f}" height="{r[3] + 2 * m:.1f}" fill="none" '
          f'stroke="{ACCENT}" stroke-width="1.4" stroke-dasharray="5 3"/>')
    for n, (cx, cy) in enumerate(((r[0] - m + 2, r[1] - m - 12), (z['sliding'][0] + 10, 34), (190, 176), (z['glass'][0] + z['glass'][2] - 14, 20), (606, 156)), 1):
        s += (f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="9" fill="{ACCENT}" stroke="#fff" stroke-width="1.5"/>'
              f'<text x="{cx:.0f}" y="{cy + 4:.0f}" text-anchor="middle" font-family="{FAM["heading"]}" font-weight="700" font-size="12" fill="{text_on(ACCENT, DARK)}">{n}</text>')
    return s


def rear_art(uid, style):
    body, variant, ink, band = LIVERY[style]
    z = V.van_rear(uid, body)[1]
    L = brand_layout(2.6)
    ux, uy, uw, uh = z['under_glass']
    r = fit(L, (ux + 8, uy + 2, uw - 16, uh - 4), .95)
    live = limg(L, variant, r) + vtext(115, 164, WEB, web_size(120, 12), ink)
    return V.van_rear(uid, body, live)[0]


def a_vehicles():
    vb, rb = (620, 245), (230, 245)
    body = ''
    for i, (st, c1, c2) in enumerate((('light', 'van_light', 'rear_light'), ('dark', 'van_dark', 'rear_dark'))):
        y = 43 + i * 76
        body += vsvg(18, y, 176, vb, van_art(f'va{i}', st)) + cap(18, y + 71, T[c1], 100)
        body += vsvg(204, y, 66, rb, rear_art(f'vr{i}', st)) + cap(204, y + 71, T[c2], 66)
    page('vehicles', body)
    p_livery()
    p_fleet()


def p_livery():
    body = vsvg(18, 42, 198, (620, 245), van_art('lv', 'light', marks=True))
    own = content.get('vehicle_rules', [])
    rules = own + [r for r in T['veh_rules'] if r not in own][:max(0, 4 - len(own))]
    rsize = 8.5 if sum(len(r) for r in rules) <= 330 else 7.5   # a wide face (a mono, say) or long rules would run out of the box
    body += box(222, 46, 57, 78, '<b style="font:700 10pt ' + HF + f'">{T["veh_rules_h"]}</b><ul style="font:{rsize}pt/1.5 {BF};color:{GREY};margin:2mm 0 0;padding-left:4mm">'
                + ''.join(f'<li>{r}</li>' for r in rules) + '</ul>', f'background:{TINT};border-radius:2mm;padding:4mm 4.5mm;overflow:hidden')
    w = (261 - 4 * 5) / 5
    for i, (t, d) in enumerate(zip(T['legend_t'], T['legend'])):
        x = 18 + i * (w + 5)
        body += box(x, 144, 5.2, 5.2, f'<span style="display:block;width:100%;height:100%;line-height:5.2mm;text-align:center;font:700 7pt {HF};color:{text_on(ACCENT, DARK)}">{i + 1}</span>', f'background:{ACCENT};border-radius:50%')
        body += txt(x + 7, 143.5, w - 7, f'<b>{t}</b>', 9.5, weight=700, font=HF) + txt(x, 152, w, d, 8, GREY)
    dist = [(10, 31), (20, 62), (40, 125)]
    body += box(18, 177, 261, 11, ''.join(box(8 + i * 86, 3, 80, 6, f'<b style="font:700 11pt {HF}">{m} m</b><span style="font:8.5pt {BF};color:{GREY}"> &nbsp;{T["read_h"].format(mm=mm)}</span>') for i, (m, mm) in enumerate(dist)), f'background:{TINT};border-radius:2mm')
    body += txt(18, 171.5, 200, f'<b>{T["read_t"]}</b>', 9.5, weight=700, font=HF)
    page('livery', body)


def p_fleet():
    kinds = cfg.get('vehicles', ['car', 'truck'])
    body, x = '', 18
    slots = {'car': (118, (380, 160), 'car', T['car']), 'truck': (133, (640, 270), 'truck', T['truck'])}
    for kind in kinds:
        w, vbx, _, label = slots[kind]
        if kind == 'car':
            L = brand_layout(2.6)
            z = V.car_side('fc', '#fff')[1]
            r = fit(L, z['logo'], .95)
            live = limg(L, 'colour', r)
            art = V.car_side('fc', '#ffffff', live)[0]
        else:
            body_c, variant, ink, band = LIVERY['colour']
            z = V.truck_side('ft', body_c)[1]
            L = brand_layout(2.2)
            r = fit(L, z['logo'], .9)
            sx, sy, sw, sh = z['sill']
            wx, wy, ww, ws = z['web']
            top, k = wy - .75 * web_size(ww, ws), clear_ratio(cfg, man, L)
            if r[1] + r[3] * (1 + k) > top:      # a tall logo: reduce it until the web address is out of its clear space
                r = fit(L, (z['logo'][0], 39, z['logo'][2], (top - 39) / (1 + k)))
            live = f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{band}"/>' + limg(L, variant, r) + vtext(wx, wy, WEB, web_size(ww, ws), ink)
            art = V.truck_side('ft', body_c, live)[0]
        body += vsvg(x, 52 + (57 - w * vbx[1] / vbx[0]) / 2 if kind == 'car' else 50, w, vbx, art) + cap(x, 110, label, w)
        x += w + 10
    # small items applied to vehicles
    tiles = []
    mg = place(5, 5, 40, 14, None, 'colour') + txt(0, 22, 50, WEB, 7, DARK, 700, HF, 'text-align:center')
    tiles.append((paper(5, 6, 50, 32, mg, '#fff'), T['magnet'], '#e6e8ec'))
    glass = f'<svg class="abs" style="left:4mm;top:4mm;width:52mm;height:36mm" viewBox="0 0 100 60"><path d="M8 4H92L98 56H2Z" fill="#33405f"/></svg>'
    tiles.append((glass + (place(18, 12, 24, 24, SYM, 'white') if SYMBOL_FIRST else place(12, 25, 36, 9, None, 'white')), T['rearwin'], '#e6e8ec'))
    card = (place(5, 4, 22, 9, None, 'colour') + txt(5, 15, 45, f'<b>{T["pass_title"]}</b>', 7, DARK, 700, HF)
            + txt(5, 21, 45, T['pass_no'], 6.5, GREY) + txt(5, 26, 45, T['pass_valid'], 6.5, GREY) + box(5, 31, 46, 1.2, '', f'background:{ACCENT}'))
    tiles.append((paper(3, 5, 54, 34, card, '#fff'), T['pass'], '#e6e8ec'))
    badge = (box(14, 6, 32, 32, '', f'background:{DARK};border-radius:50%') + place(21, 9, 18, 9, SYM, 'reversed')
             + txt(14, 21.5, 32, '00', 13, text_on(DARK, DARK), 700, HF, 'text-align:center'))
    tiles.append((badge, T['fleetno'], '#e6e8ec'))
    for i, (art, label, bg) in enumerate(tiles):
        tx = 18 + i * 66
        body += box(tx, 124, 60, 44, art, f'background:{bg};border-radius:2mm;overflow:hidden') + cap(tx, 170, label, 60)
    body += txt(18, 182, 240, T['veh_legal'], 8.5, GREY)
    page('fleet', body)


def a_merch():
    tee = f'<svg viewBox="0 0 300 320" style="width:100%;height:100%"><path d="M100 14Q150 48 200 14L282 56L258 118L226 104V308H74V104L42 118L18 56Z" fill="{DARK}"/></svg>'
    tote = '<svg viewBox="0 0 240 320" style="width:100%;height:100%"><path d="M72 102V54Q72 14 120 14Q168 14 168 54V102" fill="none" stroke="#c9bfa8" stroke-width="13"/><rect x="18" y="92" width="204" height="220" rx="4" fill="#e9e1cf"/></svg>'
    mug = f'<svg viewBox="0 0 200 200" style="width:100%;height:100%"><path d="M150 55Q192 55 192 95Q192 138 148 138" fill="none" stroke="{PRIMARY}" stroke-width="15"/><path d="M20 22H152V172Q152 188 136 188H36Q20 188 20 172Z" fill="{PRIMARY}"/></svg>'
    # The shirt is drawn at 1 mm = 12.2 mm of cotton (a 520 mm torso). A left-chest print is small, like the Nike or Adidas
    # chest logo: about 9 cm wide for a wide mark, 8 cm tall for a compact one. A close-up (x5) shows it clearly.
    REAL, K = 12.2, 5
    asp = man['layouts'][SYM]['aspect']
    cm = min(9.0, 8.0 * asp) if asp < 1.2 else 9.0
    lw = cm * 10 / REAL if asp >= 1.2 else 80 * asp / REAL
    lh = lw / asp
    cx, cy = 60 + 100 / REAL, 72                 # wearer's left chest: 10 cm off the centre line, 12 cm below the collar
    size_note = T['tee_real_wide'].format(cm=f'{cm:g}') if asp >= 1.2 else T['tee_real_tall'].format(cm='8')
    mw, mh = 14, 8                               # the stretch of shirt the close-up shows
    closeup = (box(209, 150, mw * K, mh * K, place(mw * K / 2 - lw * K / 2, mh * K / 2 - lh * K / 2, lw * K, lh * K, SYM, 'reversed'),
                   f'background:{DARK};overflow:hidden;border-radius:1.5mm;background-image:repeating-linear-gradient(0deg,rgba(255,255,255,.02) 0 .35mm,transparent .35mm 1.1mm)')
               + cap(209, 191, T['tee_close'], mw * K))
    marker = box(cx - mw / 2, cy - mh / 2, mw, mh, '', 'border:.25mm dashed rgba(255,255,255,.75);border-radius:.6mm')
    body = (box(18, 46, 84, 90, tee) + place(cx - lw / 2, cy - lh / 2, lw, lh, SYM, 'reversed') + marker + closeup
            + cap(18, 140, T['tee'] + ' · ' + size_note, 84)
            + box(108, 46, 68, 90, tote) + place(122, 80, 40, 40, None) + cap(108, 140, T['tote'], 68)
            + box(182, 58, 48, 48, mug) + place(190, 71, 25, 24, SYM, 'white') + cap(182, 110, T['mug'], 48)
            + paper(236, 56, 43, 78, place(5, 8, 33, 16, None) + box(8, 28, 27, 30, '', f'background:{TINT}') + txt(5, 62, 35, f'<b>{T["person"]}</b><br>{T["role"]}', 7)) + cap(236, 137, T['badge'], 43)
            + paper(18, 150, 56, 40, box(0, 0, 4, 40, '', f'background:{PRIMARY}') + place(30, 15, 20, 20, SYM, 'reversed'), DARK) + cap(78, 184, T['notebook'], 30))
    for i, (bg, v) in enumerate([(DARK, 'reversed'), ('#ffffff', 'colour'), (PRIMARY, 'white')]):
        body += box(120 + i * 30, 156, 25, 25, place(5, 5, 15, 15, SYM, v), f'background:{bg};border-radius:50%;border:.25mm solid {LINE}')
    body += cap(120, 184, T['stickers'], 80)
    page('merch', body, bg=TINT)


def a_packaging():
    carton = (f'<svg viewBox="0 0 300 260" style="width:100%;height:100%"><path d="M20 80L190 80V240H20Z" fill="{DARK}"/><path d="M20 80L90 35H270L190 80Z" fill="{PRIMARY}"/>'
              f'<path d="M190 80L270 35V195L190 240Z" fill="{DARK}" style="filter:brightness(.72)"/></svg>')
    bag = '<svg viewBox="0 0 200 260" style="width:100%;height:100%"><path d="M65 60V35Q100 5 135 35V60" fill="none" stroke="#a98d63" stroke-width="7"/><path d="M25 55H175L185 250H15Z" fill="#cfb288"/></svg>'
    label = place(12, 12, 46, 30, None) + txt(5, 50, 60, TAG, 9, extra='text-align:center') + txt(5, 62, 60, WEB, 6, GREY, extra='text-align:center')
    body = (box(18, 52, 120, 104, carton) + place(30, 96, 54, 40, None, 'reversed') + cap(18, 162, T['box'], 100)
            + box(142, 52, 66, 104, bag) + place(157, 95, 36, 36, None, 'mono') + cap(142, 162, T['bag'], 60)
            + paper(213, 60, 66, 76, label) + cap(213, 140, T['label'], 60))
    page('packaging', body, bg=TINT)


# ---- strategy, voice and contrast (each opt-in through brand.json) ----------------------------------------------
def proposal(key):
    """A small tag under the title while the user has not approved what the page says."""
    if (cfg.get(key) or {}).get('approved'):
        return ''
    return box(18, 30.5, 60, 6, T['proposal_chip'], f'font:600 7pt {BF};color:{ACCENT};border:.3mm solid {ACCENT};border-radius:3mm;padding:.9mm 3mm;white-space:nowrap;width:auto')


def labelled(label, text, size=10.5, gap=4.5):
    return (f'<div style="margin-bottom:{gap}mm"><div style="font:700 7.5pt {HF};letter-spacing:.06em;text-transform:uppercase;color:{ACCENT};margin-bottom:1mm">{label}</div>'
            f'<div style="font:{size}pt/1.45 {BF};color:{DARK}">{text}</div></div>')


def p_strategy():
    s = cfg['strategy']
    body = proposal('strategy')
    cards = [(T['why'], s.get('purpose')), (T['how'], s.get('how')), (T['what'], s.get('what'))]
    cards = [c for c in cards if c[1]]
    h = min(40, (140 - 4 * (len(cards) - 1)) / max(len(cards), 1))
    for i, (label, text) in enumerate(cards):
        body += box(18, 44 + i * (h + 4), 112, h, labelled(label, text, 11.5, 0), f'background:{TINT};border-radius:2mm;padding:5mm 6mm;overflow:hidden')
    right = ''
    for key, label in (('positioning', T['positioning']), ('onliness', T['onliness']), ('audience', T['audience'])):
        if s.get(key):
            right += labelled(label, s[key], 9.5)
    if s.get('values'):
        chips = ''.join(f'<span style="display:inline-block;margin:0 2mm 2mm 0;padding:1mm 3mm;border:.3mm solid {LINE};border-radius:3mm;font:600 8.5pt {BF}">{v}</span>' for v in s['values'])
        right += labelled(T['values'], chips, 9.5, 3)
    pers = ' · '.join(x for x in (s.get('personality'), s.get('archetype')) if x)
    if pers:
        right += labelled(T['personality'], pers, 9.5)
    body += box(142, 44, 137, 146, right, 'overflow:hidden')
    page('strategy', body)


def p_voice():
    v = cfg['voice']
    body = proposal('voice')
    if v.get('summary'):
        body += txt(18, 40, 126, v['summary'], 11.5, DARK, 600, HF)
    dims = v.get('dimensions', {})
    for i, (key, (left, right)) in enumerate(zip(('formal_casual', 'serious_funny', 'respectful_irreverent', 'matter_of_fact_enthusiastic'), T['dims'])):
        if key not in dims:
            continue
        y = 56 + i * 10
        pos = max(1, min(5, int(dims[key])))
        body += txt(18, y - 1, 26, left, 8, GREY, extra='text-align:right')
        body += box(47, y + 1.6, 58, .4, '', f'background:{LINE}')
        body += ''.join(box(47 + k * 14.5 - .2, y + .6, .4, 2.4, '', f'background:{LINE}') for k in range(5))
        body += box(47 + (pos - 1) * 14.5 - 2.2, y - .6, 4.4, 4.4, '', f'background:{ACCENT};border-radius:50%')
        body += txt(109, y - 1, 30, right, 8, GREY)
    we, no = v.get('we_are', []), v.get('we_are_not', [])
    if we or no:
        rows = ''.join(f'<tr><td style="padding:1.6mm 2mm 1.6mm 0;width:50%;text-align:left;font:600 9pt {BF};color:{DARK}">{a}</td><td style="padding:1.6mm 0;text-align:left;font:9pt {BF};color:{GREY}">{b}</td></tr>'
                       for a, b in itertools.zip_longest(we, no, fillvalue=''))
        body += box(150, 44, 129, 50, f'<table style="border-collapse:collapse;width:100%"><tr><th style="text-align:left;font:700 7.5pt {HF};letter-spacing:.06em;text-transform:uppercase;color:{ACCENT}">{T["we_are"]}</th>'
                    f'<th style="text-align:left;font:700 7.5pt {HF};letter-spacing:.06em;text-transform:uppercase;color:{GREY}">{T["we_are_not"]}</th></tr>{rows}</table>')
    ex = v.get('examples', [])[:3]
    if ex:
        body += txt(48, 100, 105, f'<b>{T["on_brand"]}</b>', 7.5, ACCENT, 700, HF, 'text-transform:uppercase;letter-spacing:.06em')
        body += txt(160, 100, 105, f'<b>{T["off_brand"]}</b>', 7.5, GREY, 700, HF, 'text-transform:uppercase;letter-spacing:.06em')
        for i, e in enumerate(ex):
            y = 106 + i * 14
            body += box(18, y, 261, .3, '', f'background:{LINE}') + txt(18, y + 2, 28, e.get('label', ''), 8.5, DARK, 700, HF)
            body += txt(48, y + 2, 108, e.get('on', ''), 9, DARK) + txt(160, y + 2, 112, e.get('off', ''), 9, GREY)
    msg = [(T['tagline_l'], cfg.get('tagline', '')), (T['elevator'], v.get('elevator', '')), (T['boilerplate'], v.get('boilerplate', ''))]
    msg = [m for m in msg if m[1]]
    if msg:
        w = (261 - 4 * (len(msg) - 1)) / len(msg)
        for i, (label, text) in enumerate(msg):
            body += box(18 + i * (w + 4), 152, w, 38, labelled(label, text, 8.5, 0), f'background:{TINT};border-radius:2mm;padding:3.5mm 4.5mm;overflow:hidden')
    page('voice', body)


def p_contrast():
    sw = cfg.get('palette') or [{'name': T['primary'], 'hex': PRIMARY}, {'name': 'Dark', 'hex': DARK}]
    cols = [(s['name'], norm(s['hex'])) for s in sw][:8]
    if all(c != '#ffffff' for _, c in cols):
        cols.append((T['white'], '#ffffff'))
    n = len(cols)
    left, top = 40, 46
    cw, ch = (261 - left) / n, min(13, 104 / n)
    body = ''
    for j, (name, c) in enumerate(cols):
        body += txt(18 + left + j * cw, top - 6, cw - 1, name, 6.5, GREY, 600, extra='text-align:center')
    for i, (name, fg) in enumerate(cols):
        y = top + i * ch
        body += box(18, y, 4, ch - 1, '', f'background:{fg};border:.25mm solid {LINE};border-radius:1mm') + txt(24, y + ch / 2 - 3, left - 8, name, 7, DARK, 600)
        for j, (_, bg) in enumerate(cols):
            x = 18 + left + j * cw
            if i == j:
                body += box(x, y, cw - 1, ch - 1, '', f'background:{bg};opacity:.35;border-radius:1mm')
                continue
            r = contrast(fg, bg)
            mark = '✓' if r >= 4.5 else ('L' if r >= 3 else '×')
            inner = (f'<div style="font:700 11pt/1 {HF};color:{fg}">Aa</div><div style="font:600 6pt/1.2 {BF};color:{fg};margin-top:.6mm">{r:.1f} {mark}</div>')
            body += box(x, y, cw - 1, ch - 1, inner, f'background:{bg};border:.25mm solid {LINE};border-radius:1mm;display:flex;flex-direction:column;align-items:center;justify-content:center;')
    y = top + n * ch + 3
    body += cap(18, y, f'<b>✓</b> {T["pass_aa"]} &nbsp; <b>L</b> {T["pass_large"]} &nbsp; <b>×</b> {T["pass_none"]}', 261)
    roles = (cfg.get('digital') or {}).get('roles', [])
    if roles:
        chips = ''.join(f'<span style="display:inline-block;margin:0 3mm 1.5mm 0;font:7pt {BF};color:{GREY}"><span style="display:inline-block;width:3.2mm;height:3.2mm;border-radius:50%;background:{norm(r["hex"])};border:.25mm solid {LINE};vertical-align:-.8mm;margin-right:1.2mm"></span>{r["role"]}</span>' for r in roles)
        body += box(18, y + 7, 261, 14, f'<b style="font:700 8pt {HF}">{T["roles"]}</b><br>{chips}')
    page('contrast', body)


def p_handover():
    tree = f"""logo/svg/   {len(man['layouts'])} × 5 · master
logo/pdf/   print
logo/png/   512 / 2048 px
logo/icons/ app icons, favicon
templates/  email-signature.html"""
    if (OUT / 'templates/README.txt').exists():
        tree += """
templates/print/   editable SVG + print PDF
templates/screen/  social and web images
templates/office/  Word, PowerPoint
templates/swatches/ .ase palette"""
        if cfg.get('graphic'):
            tree += "\ntemplates/graphic/ the graphic element on its own"
    if icons.settings(cfg):
        tree += "\ntemplates/icons/   interface icons (SVG)"
    if (OUT / 'templates/ads').is_dir() and 'ads' in APPS:
        tree += "\ntemplates/ads/     display and social ads"
    if (OUT / 'logo/brands/manifest.json').exists() and 'architecture' in APPS:
        tree += "\nlogo/brands/ sub-brand and partner lockups"
    if motion.settings(cfg):
        tree += "\ntemplates/motion/  logo intro (MP4, GIF, SVG)"
    if illustration.settings(cfg):
        tree += "\ntemplates/illustrations/  spot drawings (SVG)"
    if 'digital' in cfg:
        tree += f"\n{cfg['slug']}.tokens.json  design tokens"
    if HAS_SITE:
        tree += "\nwebsite/     static first page"
    n = tree.count('\n') + 1
    high = 62 if HAS_SITE else 55
    lead = 1.9 if n <= 8 else 1.45                 # every extra folder adds a line: size the list to its box
    fs = round(min(10, (high - 12) / (n * lead * .353)), 2)
    body = box(18, 48, 135, high, f'<pre style="font:{fs}pt/{lead} monospace;margin:0">{tree}</pre>', f'background:{TINT};padding:6mm;border-radius:2mm;overflow:hidden')
    body += txt(165, 48, 114, f"{cfg['slug']}-<b>layout</b>-<b>colour</b><br><br>layout: {', '.join(man['layouts'])}<br>colour: {', '.join(man['variants'])}", 10, GREY)
    pts = content.get('open_points', [])
    if any(k in cfg and not cfg[k].get('approved') for k in ('strategy', 'voice')):
        pts = pts + [T['proposal_open']]
    if HAS_SITE:
        pts = pts + [T['website_open']]
    if 'sales' in APPS:
        missing = sales.content(cfg, T)[1]
        if missing:
            pts = pts + [T['sales_open'].format(list=', '.join(missing))]
    pts = pts + [T['cmyk_note']]
    gov = ' · '.join(x for x in (f'{T["version"]} {cfg.get("version", "0.1")}', f'{T["updated"]} {cfg["updated"]}' if cfg.get('updated') else '', f'{T["owner"]} {cfg["owner"]}' if cfg.get('owner') else '') if x)
    body += txt(165, 86, 114, gov, 9, GREY)
    body += box(18, 112, 261, 78, f'<b style="font:700 12pt {HF}">{T["open_h"]}</b><ol style="font:9pt/1.55 {BF};margin:3mm 0 0;padding-left:5mm">' + ''.join(f'<li>{p}</li>' for p in pts) + '</ol>', f'border:.4mm solid {ACCENT};border-radius:2mm;padding:4mm 6mm')
    page('handover', body, '')


p_cover()
CORE = ([p_idea] + ([p_strategy] if cfg.get('strategy') else []) + ([p_voice] if cfg.get('voice') else [])
        + [p_primary, p_construction, p_space, p_variants, p_colourv, p_misuse, p_palette] + ([p_contrast] if 'digital' in cfg else [])
        + [p_type, p_graphic, p_icons, p_photo, p_photostyle, p_illustration, p_motion, p_keyvisual])
for fn in CORE:
    fn()
APP_FNS = {n[2:]: f for n, f in list(globals().items()) if n.startswith('a_')}
for a in APPS:
    if a not in APP_FNS:
        die(f'unknown application {a!r}; choose from {sorted(APP_FNS)} or use custom_pages')
    APP_FNS[a]()
    if a == 'social':
        a_social_kit()
for custom in cfg.get('custom_pages', []):
    title = custom['title']
    T['t_' + custom['key']] = title
    page(custom['key'], rel(cfg, custom['file']).read_text(), custom.get('lead', ''))
if 'stationery' in APPS:
    p_inuse()
p_street()
p_handover()

# contents page goes second, so every later folio shifts by one
# long guides need tighter rows to stay on one page
columns = 2 if len(toc) <= 38 else 3            # past that, two columns run off the page
pad = max(.8, min(3, (142 / -(-len(toc) // columns) - 5.8) / 2))
rows = ''.join(f'<div class="toc" style="padding:{pad:.2f}mm 0"><span>{t}</span><span>{n + 1:02d}</span></div>' for t, n in toc)
body = txt(18, 17, 100, T['contents'], 25, weight=700, font=HF) + box(18, 45, 261, 145, rows, f'columns:{columns};column-gap:{20 if columns == 2 else 12}mm')
pages.insert(1, f'<section class="page" data-key="contents">{body}</section>')
for i, p in enumerate(pages):
    head, sep, tail = p.rpartition('<div class="abs folio">')
    if sep:
        pages[i] = head + sep + tail.rsplit('<span>', 1)[0] + f'<span>{i + 1:02d}</span></div></section>'

CSS = f"""{FONT_CSS}
@page{{size:297mm 210mm;margin:0}}
*{{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{margin:0;font-family:{BF},sans-serif;color:{DARK}}}
.page{{width:297mm;height:210mm;position:relative;overflow:hidden;break-after:page}}
.abs{{position:absolute}} img{{display:inline-block;vertical-align:middle}}
h2{{font:700 25pt/1.1 {HF};margin:0;width:135mm}} p{{margin:0;font-size:9.5pt;line-height:1.55;color:{GREY}}}
.cap{{font-size:8pt;line-height:1.4;color:{GREY}}} .cap b{{color:{DARK}}}
.folio{{left:18mm;right:18mm;bottom:5mm;display:flex;justify-content:space-between;font-size:6.5pt;color:#9a9ca8}}
.toc{{display:flex;justify-content:space-between;border-bottom:.3mm solid {LINE};padding:3mm 0;font-size:12.5pt;line-height:1.2;break-inside:avoid}}
table{{border-collapse:collapse;font-size:6.5pt}} td{{padding:2.2mm 1mm;border-bottom:.2mm solid {LINE}}} td+td{{text-align:right}}
"""
doc = (f'<!doctype html><html lang="{cfg.get("language", "en")}"><head><meta charset="utf-8"><title>{NAME} — {T["guidelines"]}</title>'
       f'{FONT_LINKS}<style>{CSS}</style></head><body>{"".join(pages)}</body></html>')
(OUT / 'guide.html').write_text(doc)

if 'digital' in cfg:
    (OUT / f"{cfg['slug']}.tokens.json").write_text(json.dumps(digital.build(cfg), indent=2) + '\n')

tpl = OUT / 'templates'
tpl.mkdir(exist_ok=True)
shutil.copy(OUT / 'logo/png' / f"{cfg['slug']}-{SYM}-colour-512w.png", tpl / 'signature-logo.png')
w = round(min(72, 64 * man['layouts'][SYM]['aspect']))
(tpl / 'email-signature.html').write_text(
    f'<!-- Replace placeholders. For real use host signature-logo.png and put its https URL in src. -->\n'
    f'<table cellpadding="0" cellspacing="0" border="0" style="font-family:Arial,Helvetica,sans-serif;color:{GREY};font-size:12px;line-height:18px"><tr>\n'
    f'<td style="padding-right:16px;border-right:2px solid {LINE}"><img src="signature-logo.png" width="{w}" alt="{NAME}" style="display:block"></td>\n'
    f'<td style="padding-left:16px"><div style="font-size:15px;font-weight:bold;color:{DARK}">{T["person"]}</div><div>{T["role"]} · {NAME}</div>'
    f'<div>{PHONE} · {EMAIL}</div><div><a href="https://{WEB}" style="color:{PRIMARY}">{WEB}</a></div></td></tr></table>\n')
print(len(pages), 'pages ->', OUT / 'guide.html')
