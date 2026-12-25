#!/usr/bin/env python3
"""Editable production templates from brand.json and the logo package: the files a client, designer or printer opens
and changes, as opposed to the guide, which only shows them.

Usage: build_templates.py brand.json          -> deliverables/templates/ (run after logo_package.py)

Writes, for each application in brand.json:
  print/   <piece>.svg  layered, live text, plain vector paths: the file to edit (Illustrator, Affinity, Inkscape, Figma)
           <piece>.pdf  real size, 3 mm bleed, crop marks, fonts embedded, live text: the file for the printer
  screen/  social and web images as .svg (to edit) and .png (to upload)
  office/  letterhead and invoice (.docx), presentation (.pptx), when python-docx / python-pptx are installed
  swatches/<slug>.ase   the palette for Adobe apps and Affinity; fonts/  the brand fonts when their licence allows it
  README.txt            which file to use for what, and how to edit it
Then checks every file (text is live, no bitmaps, renders) and writes checks/templates-*.png contact sheets."""
import html, json, math, pathlib, re, shutil, struct, subprocess, sys, tempfile, textwrap, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import Logo, ink_box, raster, load_config, rel, norm, cmyk, contrast, text_on, brand_text_on, card_logo_width, die, back_up_edits, record_generated, fitted, keep_clear, overlap, clear_ratio
try:
    import editable as E
except ImportError as e:   # fontTools missing
    die(f'build_templates.py needs fontTools: python3 -m pip install fonttools ({e})')

cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else die(__doc__))
if cfg.get('templates') is False:
    print('templates: false in brand.json, nothing built')
    sys.exit(0)
import icons
import illustration
import kits
import ads
import architecture
import events
import motion
import sales
import sectors
import social as SOC
import styles
SKILL = pathlib.Path(__file__).resolve().parent.parent
OUT = cfg['_out']
if not (OUT / 'logo/manifest.json').exists():
    die('run logo_package.py first')
man = json.loads((OUT / 'logo/manifest.json').read_text())
T = json.loads((SKILL / 'assets/strings.en.json').read_text())
if cfg.get('strings'):
    T = {**T, **json.loads(rel(cfg, cfg['strings']).read_text())}
CONTACT = cfg.get('contact', {})
for key in ('address', 'legal'):
    if CONTACT.get(key):
        T[key] = CONTACT[key]
C = cfg['colours']
DARK, PRIMARY = norm(C['dark']), norm(C['primary'])
ACCENT, TINT = norm(C.get('accent', PRIMARY)), norm(C.get('tint', '#f3f3f1'))
WHITE, LINE = '#ffffff', '#dddee3'
ROLES = {r['role']: norm(r['hex']) for r in cfg.get('digital', {}).get('roles', [])}
GREY = ROLES.get('secondary text', '#5f6270')
NAME, TAG = cfg['name'], cfg.get('tagline', '')
WEB = cfg.get('web', 'example.com')
PHONE = CONTACT.get('phone', '+00 000 000 000')
EMAIL = CONTACT.get('email', f'name@{WEB}')
APPS = sectors.applications(cfg)
LOGO_USE = cfg.get('logo_use', 'lockup')      # 'symbol': the symbol alone wherever the full logo is not required
SYM = 'symbol' if 'symbol' in man['layouts'] else 'primary'
DST = OUT / 'templates'
FOLDERS = ('print', 'screen', 'office', 'swatches', 'fonts', 'icons', 'motion', 'illustrations', 'graphic', 'ads', 'brands')
BACKUP, EDITED = back_up_edits(DST, FOLDERS, cfg['_dir'] / 'templates-backup')
if BACKUP:
    print(f'NOTE: {len(EDITED)} file(s) in templates/ were changed or added since the last build. Copies are in {BACKUP}')
for sub in FOLDERS:
    shutil.rmtree(DST / sub, ignore_errors=True)
    (DST / sub).mkdir(parents=True, exist_ok=True)


# ---- fonts -------------------------------------------------------------------------------------------
def font_files(role):
    f = cfg['fonts'][role]
    return {str(w): rel(cfg, p) for w, p in (f.get('files') or {}).items()}


FONTS, FONT_CACHE = {}, {}
for role in ('heading', 'body'):
    files = font_files(role) or font_files('body' if role == 'heading' else 'heading')
    FONTS[role] = files
HAS_FONTS = bool(FONTS['heading'] or FONTS['body'])
if not HAS_FONTS:
    print('WARNING: brand.json lists no font files (fonts.<role>.files). The SVG and Office files still name the fonts, '
          'but no PDF can be written without them. Download the fonts (ask first) and add their files.')


def font(role, weight=400):
    files = FONTS[role] or FONTS['body'] or FONTS['heading']
    if not files:
        return None
    w = min(files, key=lambda k: abs(int(k) - weight))
    path = files[w]
    if path not in FONT_CACHE:
        FONT_CACHE[path] = E.Font(str(path), cfg['fonts'][role]['family'], w)
    return FONT_CACHE[path]


_src = {}
for _r in ('heading', 'body'):
    _f = cfg['fonts'][_r]
    _src.setdefault(_f['family'], f"{_f.get('source') or 'ask the designer for the official source'} ({_f.get('licence') or 'licence not stated'})")
FONT_SOURCE = '; '.join(f'{k}: {v}' for k, v in _src.items())
HEAD = lambda: font('heading', 700)
BODY = lambda: font('body', 400)


def text(p, x, top, lines, size, role='body', colour=None, align='left', leading=1.35, tracking=0, weight=None, layer='Text'):
    """Text placed by the top of its first line, like a text box."""
    w = weight or (700 if role == 'heading' else 400)
    f = font(role, w)
    if f is None:   # no font file: the SVG still names the font, so it sets correctly once the font is installed
        from types import SimpleNamespace
        f = SimpleNamespace(family=cfg['fonts'][role]['family'], weight=str(w), asc=.8)
    mm = size / E.PT if p.unit == 'mm' else size
    asc = f.asc
    p.text(x, top + mm * asc, lines, size, f, colour or DARK, layer=layer, align=align, leading=leading, tracking=tracking)
    if hasattr(f, 'width'):
        ls = lines.split('\n') if isinstance(lines, str) else lines
        w = max((f.width(l, mm, tracking) for l in ls), default=0)
        left = x - (w / 2 if align == 'center' else w if align == 'right' else 0)
        base = top + mm * asc      # from the top of the capitals to just under the last baseline
        box = (left, base - mm * f.cap, w, mm * (f.cap + .2 + leading * (len(ls) - 1)))
        PLACED.setdefault(p.name, []).append(('text', ls[0] if ls else '', box))


def fit_size(s, width, role, size, unit='mm'):
    """The largest size up to `size` at which s fits in width."""
    f = font(role, 700 if role == 'heading' else 400)
    if not f:
        return size
    k = 1 / E.PT if unit == 'mm' else 1
    return min(size, width / (f.adv(s) * k * 1.02))


def wrap(s, width, role, size, unit='mm'):
    f = font(role, 700 if role == 'heading' else 400)
    k = (1 / E.PT if unit == 'mm' else 1) * size
    out, cur = [], ''
    for word in s.split():
        trial = (cur + ' ' + word).strip()
        if f and f.adv(trial) * k > width and cur:
            out.append(cur)
            cur = word
        else:
            cur = trial
    out += [cur] if cur else []
    # no widow: a last line of one word takes the word before it, when both fit and two words stay above
    if len(out) > 1 and len(out[-1].split()) == 1 and len(out[-2].split()) > 2:
        head, last = out[-2].rsplit(' ', 1)
        if not f or f.adv(f'{last} {out[-1]}') * k <= width:
            out[-2:] = [head, f'{last} {out[-1]}']
    return out


PLACED = {}   # piece name -> [(kind, layout or words, box)], for the checks at the end


# ---- logo and graphic -----------------------------------------------------------------------------------
ART = {}


def art(path):
    path = str(path)
    if path not in ART:
        ART[path] = E.Art(path)
    return ART[path]


def best(aspect):
    full = [k for k in man['layouts'] if k not in ('symbol', 'wordmark')] or list(man['layouts'])
    return min(full, key=lambda k: abs(math.log(man['layouts'][k]['aspect'] / aspect)))


def layout_for(mode, w, h):
    if mode == 'symbol' or (mode == 'brand' and LOGO_USE == 'symbol'):
        return SYM
    return best(w / h)


def logo(p, x, y, w, h, variant='colour', mode='brand', align='center', words_at=None):
    """words_at: the top of the text under the logo; a tall logo is reduced until that text is out of its clear space."""
    L = layout_for(mode, w, h)
    if words_at is not None:
        k, a = clear_ratio(cfg, man, L), man['layouts'][L]['aspect']
        r = fitted((x, y, w, h), a)
        if r[1] + r[3] * (1 + k) > words_at:
            h = (words_at - y) / (1 + k)
    parts = None
    if L not in ('symbol', 'wordmark') and cfg.get('parts', {}).get('symbol') and cfg['parts'].get('wordmark'):
        parts = {'symbol': cfg['parts']['symbol'], 'text': cfg['parts']['wordmark']}
    box = p.art(art(OUT / 'logo/svg' / f"{cfg['slug']}-{L}-{variant}.svg"), x, y, w, h, 'Logo', align, label='Logo', parts=parts)
    PLACED.setdefault(p.name, []).append(('logo', L, box))
    return box


GRAPHIC = rel(cfg, cfg['graphic']['file']) if cfg.get('graphic') else None
GRAPHIC_DARK = rel(cfg, cfg['graphic'].get('file_on_dark', cfg['graphic']['file'])) if GRAPHIC else None


def graphic(p, x, y, w, h, dark=False, align='center'):
    """The graphic element, moved or reduced when it would enter the clear space of a logo already on the piece."""
    if not GRAPHIC:
        return
    a = art(GRAPHIC_DARK if dark else GRAPHIC)
    zone = (x, y, w, h)
    for kind, L, box in PLACED.get(p.name, []):
        if kind == 'logo' and zone:
            zone = keep_clear(zone, a.vb[2] / a.vb[3], box, clear_ratio(cfg, man, L) * box[3])
    if zone:
        PLACED.setdefault(p.name, []).append(('graphic', '', p.art(a, *zone, 'Graphic', align, label='Graphic')))


def composed(p, comp, dark=False):
    """The graphic element as the art direction composes it: large, running off the edges, clear of logo and words."""
    a = art(GRAPHIC_DARK if dark else GRAPHIC)
    avoid = []
    for kind, L, (x, y, w, h) in PLACED.get(p.name, []):
        g = clear_ratio(cfg, man, L) * h if kind == 'logo' else .03 * min(p.w, p.h)
        avoid.append((x - g, y - g, w + 2 * g, h + 2 * g))
    r = styles.place_graphic(comp, p.w, p.h, a.vb[2] / a.vb[3], avoid, p.bleed)
    if not r:
        return
    PLACED.setdefault(p.name, []).append(('graphic', '', p.art(a, *r, 'Graphic', label='Graphic')))
    group = p.items['Graphic'][-1][1]
    b = p.bleed
    x, y, w, h = p.clips.get(id(group), (-b, -b, p.w + 2 * b, p.h + 2 * b))
    cx, cy = max(x, -b), max(y, -b)      # nothing of it shows past the bleed, in the SVG either
    p.clips[id(group)] = (cx, cy, min(x + w, p.w + b) - cx, min(y + h, p.h + b) - cy)


def styled_logo(p, comp, classic, variant, mode='brand', align='center'):
    if comp and 'logo' in comp:
        x, y, w, h = comp['logo']
        return logo(p, x * p.w, y * p.h, w * p.w, h * p.h, variant, mode, 'left top')
    return logo(p, *classic, variant, mode, align)


# ---- the pieces ------------------------------------------------------------------------------------------
PIECES = []   # (folder, Piece, what it is for)


def piece(folder, name, w, h, use, unit='mm', bleed=3):
    p = E.Piece(name, w, h, unit, bleed if unit == 'mm' else 0, f'{NAME} · {use}')
    PIECES.append((folder, p, use))
    return p


def stationery():
    p = piece('print', 'business-card-front', 85, 55, 'Business card, front · 85 × 55 mm')
    p.rect(0, 0, 85, 55, DARK, bleed=True)
    comp = styles.composition(cfg, 'card')
    styled_logo(p, comp, (14, 12, 57, 28), 'reversed')
    composed(p, comp, True) if comp else graphic(p, 55, 36, 28, 18, True)
    p = piece('print', 'business-card-back', 85, 55, 'Business card, back · 85 × 55 mm')
    p.rect(0, 0, 85, 55, WHITE, bleed=True)
    lw = card_logo_width(cfg, SYM)
    logo(p, 79 - lw, 6, lw, 15, 'colour', 'symbol', 'right top')
    text(p, 7, 7, T['person'], 11, 'heading')
    text(p, 7, 13.5, T['role'], 7.5, colour=GREY)
    text(p, 7, 33, [PHONE, EMAIL, WEB, T['address']], 7, colour=GREY)
    p = piece('print', 'letterhead-a4', 210, 297, 'Letterhead A4 (pre-printed paper; write letters in office/letterhead.docx)')
    p.rect(0, 0, 210, 297, WHITE, bleed=True)
    logo(p, 24, 20, 72, 30, 'colour', 'lockup', 'left top')
    text(p, 186, 22, [WEB, T['address']], 8, colour=GREY, align='right')
    comp = styles.composition(cfg, 'letterhead')
    text(p, 24, 262 if comp and comp['graphic'][0] == 'band' else 274, T['legal'], 7, colour=GREY)
    composed(p, comp) if comp else graphic(p, 150, 244, 40, 38, False, 'right bottom')


def envelopes():
    p = piece('print', 'envelope-dl', 220, 110, 'DL envelope · 220 × 110 mm (check the window position with the envelope supplier)', bleed=0)
    logo(p, 15, 13, 62, 26, 'colour', 'brand', 'left top')
    text(p, 15, 45, T['address'], 7, colour=GREY)
    comp = styles.composition(cfg, 'envelope')
    composed(p, comp) if comp else graphic(p, 7, 70, 54, 34, False, 'left bottom')
    p = piece('print', 'envelope-c5', 229, 162, 'C5 envelope · 229 × 162 mm')
    p.rect(0, 0, 229, 162, PRIMARY, bleed=True)
    logo(p, 85, 27, 59, 59, 'white', 'symbol')
    p = piece('print', 'folder-cover', 220, 310, 'Presentation folder, front cover · 220 × 310 mm (ask the printer for the full die line)')
    p.rect(0, 0, 220, 310, DARK, bleed=True)
    logo(p, 27, 31, 139, 67, 'reversed', 'brand', 'left top')
    comp = styles.composition(cfg, 'folder')
    if not comp:
        graphic(p, 67, 123, 140, 112, True)
    tag_y = 118 if comp else 246
    if TAG:
        lines = wrap(TAG, 166, 'heading', 30)
        text(p, 27, tag_y, lines, 30, 'heading', text_on(DARK), leading=1.15)
    text(p, 27, tag_y + (34 if comp else 40), WEB, 14, colour=text_on(DARK))
    if comp:
        composed(p, comp, True)


def documents():
    p = piece('print', 'invoice-a4', 210, 297, 'Invoice A4 (for daily use edit office/invoice.docx)')
    p.rect(0, 0, 210, 297, WHITE, bleed=True)
    logo(p, 20, 18, 72, 30, 'colour', 'lockup', 'left top')
    text(p, 190, 18, T['invoice'], 30, 'heading', align='right')
    text(p, 20, 64, [T['client'], T['address']], 9, colour=GREY)
    y = 104
    for i, row in enumerate([(T['description'], T['qty'], T['amount'])] + [(f'{T["item"]} {n}', '1', '00.00') for n in (1, 2, 3)]):
        role = 'heading' if i == 0 else 'body'
        text(p, 20, y, row[0], 9, role)
        text(p, 150, y, row[1], 9, role, align='right')
        text(p, 190, y, row[2], 9, role, align='right')
        p.line(20, y + 7, 190, y + 7, LINE, .3)
        y += 13
    p.rect(104, 172, 86, 18, TINT)
    text(p, 184, 177.5, f'{T["total"]}   00.00', 11, 'heading', align='right')
    text(p, 20, 274, T['legal'], 7, colour=GREY)


def fit_lines(words, width, size, unit='px', most=3, role='heading'):
    """(lines, size): the largest size up to `size` at which words set in `most` lines with no word too wide."""
    weight = 700 if role == 'heading' else 400
    while True:
        lines = wrap(words, width, role, size, unit)
        f = font(role, weight)
        k = size if unit == 'px' else size / E.PT
        if size <= 12 or (len(lines) <= most and all(not f or f.adv(line) * k <= width for line in lines)):
            return lines, size
        size *= .95


def post_kit():
    """Seven posts on one margin and one type scale, so a feed made from them looks like one brand."""
    W, H, m = SOC.W, SOC.H, 96
    width = W - 2 * m
    light = TINT if TINT != DARK else WHITE
    ink_dark, ink_primary = text_on(DARK), brand_text_on(PRIMARY, DARK)
    mark_primary = 'white' if contrast(WHITE, PRIMARY) >= 3 else 'colour'

    def new(name, use, ground):
        p = piece('screen', name, W, H, f'{use} · {W} × {H} px', 'px')
        p.rect(0, 0, W, H, ground)
        return p

    # a compact symbol stands 150 px tall; a wide wordmark is sized by its width instead, or it would be tiny
    aspect = man['layouts']['symbol' if 'symbol' in man['layouts'] else 'primary']['aspect']
    mh = min(150, 420 / aspect)
    mw = mh * aspect

    def mark(p, variant, x=m, y=m):
        logo(p, x, y, mw, mh, variant, 'symbol', 'left top')

    def block(p, words, y, size, colour, most=3, role='heading'):
        """Words from y down; returns where they end."""
        lines, size = fit_lines(words, width, size, 'px', most, role)
        text(p, m, y, lines, size, role, colour, leading=1.15)
        return y + size * 1.15 * len(lines)

    def fill(p, spot, dark):
        if GRAPHIC:
            composed(p, {'graphic': spot}, dark)

    p = new('post-announcement', 'Announcement', DARK)
    mark(p, 'reversed')
    text(p, m, 370, T['post_new'], 40, 'heading', PRIMARY if contrast(PRIMARY, DARK) >= 3 else ink_dark)
    end = block(p, T['post_headline'], 440, 104, ink_dark)
    text(p, m, end + 40, WEB, 32, colour=ink_dark)
    fill(p, ('corner', .4, .7), True)

    p = new('post-quote', 'Quote: use real words, with permission', light)
    text(p, m, 150, '“', 300, 'heading', PRIMARY if contrast(PRIMARY, light) >= 2 else DARK)
    end = block(p, T['post_quote'], 420, 76, DARK, most=5)
    text(p, m, end + 50, T['post_author'], 34, colour=DARK)
    mark(p, 'colour', m, H - m - mh)

    p = new('post-event', 'Event or date', PRIMARY)
    mark(p, mark_primary)
    block(p, T['post_date'], 440, 300, brand_text_on(PRIMARY, DARK, 3), most=1)
    end = block(p, T['post_event'], 830, 96, brand_text_on(PRIMARY, DARK, 3), most=2)
    text(p, m, end + 36, T['post_when'], 36, 'heading', ink_primary)

    p = new('post-photo', 'Photo post: put your photo over the grey field', light)
    p.rect(0, 0, W, 930, '#c9c7c2', 'Graphic')
    text(p, W / 2, 450, T['post_photo'], 36, colour='#222222', align='center')
    block(p, T['post_caption'], 1000, 62, DARK, most=2)
    text(p, m, H - m - 30, WEB, 28, colour=DARK)
    logo(p, W - m - mw * .85, H - m - mh * .85, mw * .85, mh * .85, 'colour', 'symbol', 'right bottom')

    p = new('carousel-1', 'Carousel, first slide', DARK)
    mark(p, 'reversed')
    block(p, T['post_story'], 400, 118, ink_dark)
    text(p, W - m - 56, m + 10, T['post_swipe'], 34, 'heading', ink_dark, align='right')   # the foot is the graphic's
    y = m + 29                       # the arrow is drawn: many brand fonts have no arrow character
    for x1, y1 in ((W - m - 36, y), (W - m - 16, y - 12), (W - m - 16, y + 12)):
        p.line(x1, y1, W - m, y, ink_dark, 4, 'Text')
    fill(p, ('band', 0, .66), True)

    p = new('carousel-2', 'Carousel, a middle slide (duplicate it for each point)', light)
    text(p, m, m, '01', 170, 'heading', PRIMARY if contrast(PRIMARY, light) >= 3 else DARK)
    end = block(p, T['post_point'], 520, 84, DARK)
    block(p, T['post_body'], end + 60, 42, DARK, most=5, role='body')
    mark(p, 'colour', m, H - m - mh)

    p = new('carousel-3', 'Carousel, last slide', DARK)
    logo(p, 240, 300, 600, 380, 'reversed', 'brand')
    lines, size = fit_lines(T['post_close'], width, 72)
    text(p, W / 2, 800, lines, size, 'heading', ink_dark, align='center', leading=1.15)
    text(p, W / 2, 800 + size * 1.15 * len(lines) + 40, WEB, 36, colour=ink_dark, align='center')


def campaign(p, kind, m, top):
    """Logo, one headline and the graphic element, sized from the piece."""
    unit = 'px' if p.unit == 'px' else 'mm'
    p.rect(0, 0, p.w, p.h, DARK, bleed=bool(p.bleed))
    logo(p, m, top, p.w * .5, p.h * .12, 'reversed', 'brand', 'left top')
    words, width = TAG or NAME, p.w - 2 * m
    lines, size = fit_lines(words, width, p.w * (.11 if unit == 'px' else .3), unit)
    y = top + p.h * .2
    leading = size * 1.1 / (1 if unit == 'px' else E.PT)
    text(p, m, y, lines, size, 'heading', text_on(DARK), leading=1.1)
    text(p, m, y + leading * len(lines) + m * .4, WEB, size * .28, colour=text_on(DARK))
    if GRAPHIC:
        composed(p, styles.campaign(cfg, kind), True)


def poster():
    campaign(piece('print', 'poster-a3', 297, 420, 'Poster A3 · 297 × 420 mm (also scales to A2 and A1)'), 'poster', 24, 24)


def billboard():
    p = piece('print', 'billboard', 600, 300, 'Billboard 6 × 3 m, drawn at 1:10 (print at 1000%)', bleed=0)
    p.rect(0, 0, 600, 300, DARK)
    logo(p, 27, 27, 204, 60, 'reversed', 'brand', 'left top')
    lines, size = fit_lines(TAG or NAME, 330, 190, 'mm', most=2)
    text(p, 27, 126, lines, size, 'heading', text_on(DARK), leading=1.08)
    if GRAPHIC:
        composed(p, styles.campaign(cfg, 'billboard'), True)


def email():
    p = piece('screen', 'newsletter-header', 1200, 330, 'Newsletter header · 1200 × 330 px (shown 600 px wide)', 'px')
    p.rect(0, 0, 1200, 330, DARK)
    logo(p, 80, 80, 520, 170, 'reversed', 'brand', 'left center')
    graphic(p, 760, 30, 400, 270, True, 'right center')


def app():
    light = TINT if TINT != DARK else WHITE
    p = piece('screen', 'app-splash', 1170, 2532, 'App opening screen · 1170 × 2532 px', 'px')
    p.rect(0, 0, 1170, 2532, DARK)
    logo(p, 335, 880, 500, 500, 'reversed', 'symbol')
    if 'symbol' in man['layouts']:          # without a symbol the logo is already the name
        text(p, 585, 1480, NAME, fit_size(NAME, 900, 'heading', 96, 'px'), 'heading', text_on(DARK), align='center')
    p = piece('screen', 'app-home', 1170, 2532, 'App screen layout · 1170 × 2532 px (empty boxes stand for your content)', 'px')
    p.rect(0, 0, 1170, 2532, WHITE)
    logo(p, 90, 130, 520, 140, 'colour', 'brand', 'left center')
    p.rect(90, 360, 990, 620, DARK, r=48)
    graphic(p, 520, 520, 510, 420, True, 'right bottom')
    for i in range(4):
        y = 1050 + i * 300
        p.rect(90, y, 990, 250, light, r=36)
        p.rect(150, y + 75, 640, 30, '#c9c9cf', r=15)
        p.rect(150, y + 145, 420, 30, '#c9c9cf', r=15)


def social():
    px = lambda name, w, h, use: piece('screen', name, w, h, use, 'px')
    p = px('social-post', 1080, 1080, 'Social post · 1080 × 1080 px')
    comp = styles.composition(cfg, 'social')
    p.rect(0, 0, 1080, 1080, DARK if comp else PRIMARY)      # composed: a dark ground, so the graphic element shows
    logo(p, 98, 98, 262, 262, 'reversed' if comp else 'white', 'symbol', 'left top')
    words = TAG or NAME
    size = 92
    lines = wrap(words, 884, 'heading', size, 'px')
    text(p, 98, 400 if comp else 1080 - 98 - size * 1.15 * len(lines), lines, size, 'heading',
         text_on(DARK) if comp else brand_text_on(PRIMARY, DARK, 3), leading=1.15)
    if comp:
        composed(p, comp, True)
    post_kit()
    campaign(px('story', 1080, 1920, 'Story · 1080 × 1920 px (keep the top and bottom 250 px free of words)'), 'story', 90, 260)
    p = px('profile-picture', 400, 400, 'Profile picture · 400 × 400 px (platforms crop it to a circle)')
    p.rect(0, 0, 400, 400, norm(C.get('icon_bg', DARK)))        # the app icon's colours, as the guide shows it
    logo(p, 90, 90, 220, 220, cfg.get('icon_variant', 'reversed'), 'symbol')
    p = px('cover-banner', 1584, 396, 'Cover banner · 1584 × 396 px (LinkedIn; keep text away from the left third on mobile)')
    p.rect(0, 0, 1584, 396, DARK)
    logo(p, 84, 72, 560, 170, 'reversed', 'brand', 'left center')
    if TAG:
        text(p, 84, 270, TAG, fit_size(TAG, 820, 'heading', 34, 'px'), 'heading', text_on(DARK))
    comp = styles.composition(cfg, 'banner')
    composed(p, comp, True) if comp else graphic(p, 1060, 30, 470, 336, True, 'right center')
    p = px('link-preview', 1200, 630, 'Link preview (Open Graph) · 1200 × 630 px')
    p.rect(0, 0, 1200, 630, DARK)
    logo(p, 80, 80, 520, 160, 'reversed', 'brand', 'left top')
    words = TAG or NAME
    lines = wrap(words, 560, 'heading', 52, 'px')
    text(p, 80, 330, lines, 52, 'heading', text_on(DARK), leading=1.15)
    text(p, 80, 540, WEB, 26, colour=text_on(DARK))
    comp = styles.composition(cfg, 'link')
    composed(p, comp, True) if comp else graphic(p, 700, 120, 420, 420, True)


def signage():
    p = piece('print', 'sign-fascia', 3000, 600, 'Shop or office fascia · 3000 × 600 mm (scale to the real sign; the sign maker confirms materials)', bleed=0)
    p.rect(0, 0, 3000, 600, DARK)
    logo(p, 640, 90, 1720, 420, 'reversed', 'lockup')
    p = piece('print', 'sign-plaque', 300, 200, 'Door plaque · 300 × 200 mm', bleed=0)
    p.rect(0, 0, 300, 200, TINT)
    logo(p, 40, 36, 220, 104, 'mono', 'brand')
    text(p, 150, 160, WEB, fit_size(WEB, 220, 'body', 22), align='center')
    p = piece('print', 'sign-projecting', 600, 500, 'Projecting sign · 600 × 500 mm', bleed=0)
    p.rect(0, 0, 600, 500, PRIMARY)
    logo(p, 100, 90, 400, 320, 'white', 'symbol')
    p = piece('print', 'sign-wayfinding', 400, 1000, 'Wayfinding panel · 400 × 1000 mm', bleed=0)
    p.rect(0, 0, 400, 1000, DARK)
    logo(p, 60, 60, 133, 133, 'reversed', 'symbol', 'left top')
    for i, w in enumerate(sectors.wayfinding(cfg, T)):
        y = 266 + i * 111
        p.line(60, y, 340, y, text_on(DARK), 1.2)
        text(p, 60, y + 26, w, 72, 'heading', text_on(DARK))


def vehicles():
    for body, variant, ink, label in (('light', 'colour', DARK, 'for light bodies'), ('dark', 'reversed', WHITE, 'for dark bodies')):
        p = piece('print', f'van-door-decal-{body}', 1000, 900, f'Van sliding-door decal, {label} · 1000 × 900 mm, transparent: '
                  'cut vinyl or printed film; scale to the vehicle template', bleed=0)
        p.preview_bg = DARK if body == 'dark' else None
        logo(p, 100, 60, 800, 560, variant, 'brand', words_at=690)
        size = fit_size(WEB, 880, 'body', 240)
        text(p, 500, 690, WEB, size, colour=ink, align='center')
        p = piece('print', f'van-rear-decal-{body}', 1200, 400, f'Van rear decal, {label} · 1200 × 400 mm, transparent', bleed=0)
        p.preview_bg = DARK if body == 'dark' else None
        logo(p, 400, 30, 400, 230, variant, 'brand', words_at=290)
        text(p, 600, 290, WEB, fit_size(WEB, 1000, 'body', 180), colour=ink, align='center')
    p = piece('print', 'magnetic-sign', 600, 400, 'Magnetic door sign · 600 × 400 mm')
    p.rect(0, 0, 600, 400, WHITE, bleed=True)
    logo(p, 60, 50, 480, 220, 'colour', 'brand', words_at=300)
    text(p, 300, 300, WEB, fit_size(WEB, 500, 'body', 90), align='center')
    kinds = cfg.get('vehicles', ['car', 'truck'])
    if 'car' in kinds:
        p = piece('print', 'car-door-decal', 600, 250, 'Car door decal · 600 × 250 mm, transparent', bleed=0)
        logo(p, 30, 25, 540, 200, 'colour', 'brand')
    on_primary = 'white' if contrast(WHITE, PRIMARY) >= 3 else 'colour'
    if 'truck' in kinds:
        p = piece('print', 'lorry-side', 4200, 2100, 'Lorry side panel · 4200 × 2100 mm (scale to the body template)', bleed=0)
        p.rect(0, 0, 4200, 2100, PRIMARY)
        p.rect(0, 1850, 4200, 250, DARK)
        logo(p, 900, 280, 2400, 950, on_primary, 'brand', words_at=1420)
        text(p, 2100, 1450, WEB, fit_size(WEB, 3200, 'heading', 620), 'heading', brand_text_on(PRIMARY, DARK, 3), align='center')
    p = piece('print', 'rear-window-film', 1000, 400, 'Rear window film · 1000 × 400 mm, transparent, for tinted glass', bleed=0)
    p.preview_bg = DARK
    logo(p, 100, 60, 800, 280, 'white', 'brand')
    p = piece('print', 'vehicle-pass', 85, 55, 'Vehicle pass · 85 × 55 mm')
    p.rect(0, 0, 85, 55, WHITE, bleed=True)
    logo(p, 7, 6, 36, 13, 'colour', 'brand', 'left top')
    text(p, 7, 24, T['pass_title'], 9, 'heading')
    text(p, 7, 32, T['pass_no'], 7.5, colour=GREY)
    text(p, 7, 38, T['pass_valid'], 7.5, colour=GREY)
    p.rect(7, 46, 71, 1.6, ACCENT)
    p = piece('print', 'fleet-number', 150, 150, 'Fleet number · 150 mm circle; the magenta line is the cut path', bleed=0)
    p.circle(75, 75, 75, DARK)
    logo(p, 47, 18, 56, 40, 'reversed', 'symbol')
    text(p, 75, 72, '00', 130, 'heading', text_on(DARK), align='center')
    p.circle(75, 75, 73, None, 'Cut line', '#ff00ff', .5)


def merch():
    asp = man['layouts'][SYM]['aspect']
    lw = 90 if asp >= 1.2 else 80 * asp
    p = piece('print', 'tshirt-chest-print', lw, lw / asp, f'T-shirt left-chest print, {lw:g} mm wide, for dark shirts; transparent', bleed=0)
    p.preview_bg = DARK
    logo(p, 0, 0, lw, lw / asp, 'reversed', 'symbol')
    p = piece('print', 'tote-bag-print', 280, 280, 'Tote bag print area · 280 × 280 mm, transparent', bleed=0)
    logo(p, 20, 20, 240, 240, 'colour', 'brand')
    p = piece('print', 'mug-wrap', 200, 85, 'Mug wrap · 200 × 85 mm print area', bleed=2)
    p.rect(0, 0, 200, 85, PRIMARY, bleed=True)
    logo(p, 62, 17, 76, 51, 'white', 'symbol')
    p = piece('print', 'stickers', 210, 80, 'Stickers · three 60 mm circles; magenta lines are the cut (kiss-cut) path', bleed=0)
    for i, (bg, v) in enumerate([(DARK, 'reversed'), (WHITE, 'colour'), (PRIMARY, 'white')]):
        cx = 37 + i * 68
        p.circle(cx, 40, 31.5, bg)           # 1.5 mm bleed past the cut
        logo(p, cx - 18, 22, 36, 36, v, 'symbol')
        p.circle(cx, 40, 30, None, 'Cut line', '#ff00ff', .25)
    p = piece('print', 'id-badge', 54, 86, 'ID badge · 54 × 86 mm', bleed=2)
    p.rect(0, 0, 54, 86, WHITE, bleed=True)
    logo(p, 6, 7, 42, 16, 'colour', 'brand', 'left top')
    p.rect(10, 28, 34, 38, TINT)
    text(p, 6, 70, T['person'], 8, 'heading')
    text(p, 6, 75, T['role'], 7, colour=GREY)
    p = piece('print', 'notebook-cover', 148, 210, 'Notebook cover A5 · 148 × 210 mm')
    p.rect(0, 0, 148, 210, DARK, bleed=True)
    p.rect(0, 0, 10, 210, PRIMARY, bleed=True)
    logo(p, 44, 80, 70, 50, 'reversed', 'symbol')


def packaging():
    p = piece('print', 'product-label', 70, 80, 'Product label · 70 × 80 mm (box and bag artwork need the converter\'s die line)')
    p.rect(0, 0, 70, 80, WHITE, bleed=True)
    logo(p, 12, 12, 46, 30, 'colour', 'brand')
    if TAG:
        text(p, 35, 50, wrap(TAG, 60, 'body', 9), 9, align='center')
    text(p, 35, 66, WEB, 6, colour=GREY, align='center')
    p = piece('print', 'box-front', 240, 208, 'Box front panel · 240 × 208 mm (fit to the converter\'s die line)')
    p.rect(0, 0, 240, 208, DARK, bleed=True)
    logo(p, 40, 49, 160, 110, 'reversed', 'brand')
    p = piece('print', 'bag-print', 250, 250, 'Paper bag print area · 250 × 250 mm, transparent, one colour', bleed=0)
    logo(p, 20, 20, 210, 210, 'mono', 'brand')


def menu():
    sheets = sectors.menu_pages(sectors.menu_sections(cfg, T))
    accent = PRIMARY if contrast(WHITE, PRIMARY) >= 3 else DARK
    for n, content in enumerate(sheets):
        p = piece('print', 'menu-a4' + (f'-{n + 1}' if n else ''), 210, 297,
                  f'Menu, page {n + 1} of {len(sheets)} · A4 (change dishes and prices in the Text layer)')
        p.rect(0, 0, 210, 297, WHITE, bleed=True)
        logo(p, 24, 20, 80, 30, 'colour', 'lockup', 'left top')
        p.line(24, 58, 186, 58, DARK, .3)
        for kind, y, v in content:
            if kind == 'section':
                text(p, 24, y, v, 15, 'heading', accent)
                continue
            text(p, 24, y, v.get('name', ''), 11, 'heading')
            text(p, 186, y, str(v.get('price', '')), 11, align='right')
            if v.get('desc'):
                text(p, 24, y + 6.5, wrap(v['desc'], 130, 'body', 9), 9, colour=GREY, leading=1.4)
        text(p, 24, 281, (cfg.get('menu') or {}).get('note', T['menu_note']), 8, colour=GREY)
    p = piece('print', 'menu-cover', 210, 297, 'Menu cover · A4')
    p.rect(0, 0, 210, 297, DARK, bleed=True)
    logo(p, 24, 28, 140, 68, 'reversed', 'brand', 'left top')
    composed(p, {'graphic': ('band', 0, .58)}, True) if GRAPHIC else None


def table():
    p = piece('print', 'coaster', 93, 93, 'Coaster · 93 mm, cut round (ask the printer for the die line)')
    p.rect(0, 0, 93, 93, DARK, bleed=True)
    logo(p, 23, 23, 47, 47, 'reversed', 'symbol')
    p = piece('print', 'napkin-band', 240, 45, 'Napkin band · 240 × 45 mm')
    p.rect(0, 0, 240, 45, PRIMARY, bleed=True)
    logo(p, 90, 7, 60, 31, 'white', 'brand')
    p = piece('print', 'table-number', 105, 148, 'Table number · A6 (change the number in the Text layer)')
    p.rect(0, 0, 105, 148, WHITE, bleed=True)
    logo(p, 25, 16, 55, 30, 'colour', 'brand')
    text(p, 52.5, 68, '12', 150, 'heading', align='center')
    p = piece('print', 'reserved-card', 148, 105, 'Reserved card · A6 landscape')
    p.rect(0, 0, 148, 105, DARK, bleed=True)
    logo(p, 14, 13, 60, 26, 'reversed', 'brand', 'left top')
    text(p, 14, 54, T['reserved'], fit_size(T['reserved'], 120, 'heading', 36), 'heading', text_on(DARK))
    p.line(14, 85, 114, 85, text_on(DARK), .3)
    text(p, 14, 88, T['reserved_for'], 9, colour=text_on(DARK))


def uniforms():
    for tone, variant in (('dark', 'reversed'), ('light', 'colour')):
        p = piece('print', f'apron-print-{tone}', 260, 180, f'Apron bib print for {tone} cloth · 260 × 180 mm, transparent (printer confirms the method)', bleed=0)
        logo(p, 10, 10, 240, 160, variant, 'brand')


def sector_kit(name):
    for spec in kits.KITS[name]:
        cut = ' · cut round' if spec['round'] else ''
        p = piece('print', spec['name'], spec['w'], spec['h'], f'{T[spec["cap"]]} · {spec["w"]} × {spec["h"]} mm{cut}', bleed=spec['bleed'])
        ground = spec['ground']
        fill = {'dark': DARK, 'light': TINT, 'white': WHITE, 'primary': PRIMARY, 'hivis': kits.HIVIS}[ground]
        ink = text_on(DARK) if ground == 'dark' else brand_text_on(PRIMARY, DARK) if ground == 'primary' else DARK
        variant = {'dark': 'reversed', 'hivis': 'black', 'primary': 'white' if contrast(WHITE, PRIMARY) >= 3 else 'colour'}.get(ground, 'colour')
        p.rect(0, 0, spec['w'], spec['h'], fill, bleed=bool(spec['bleed']))
        for el in spec['elements']:
            if el[0] == 'logo':
                logo(p, *el[1:5], variant, el[5], el[6])
            elif el[0] == 'line':
                p.line(el[1], el[2], el[3], el[2], ink, spec['h'] * .004)
            elif el[0] == 'text':
                _, x, y, width, pt, key, role, align = el
                words = {'@web': WEB, '@phone': PHONE, '@tag': TAG or NAME}.get(key) or T[key]
                if key == '@tag':
                    lines, size = fit_lines(words, width, pt, 'mm', role=role)
                else:
                    lines, size = words, fit_size(words, width, role, pt)
                text(p, x, y, lines, size, role, ink, align=align, leading=1.15)
            elif GRAPHIC:
                composed(p, {'graphic': el[1:]}, ground == 'dark')


TOO_LONG = []                   # words that do not fit their box even at the smallest size
DECK = []                       # the sales deck slides as pieces: previews for the guide, not files to hand over


def fit_box(words, width, height, pt, role, leading, where, unit='mm'):
    """(lines, size): the words wrapped to the box, the size brought down until they fit. On a px piece the
    box and the size are in px, and nothing goes under 11 px."""
    f = font(role, 700 if role == 'heading' else 400)
    floor, size = max(7 if unit == 'mm' else 11, pt * .55), pt
    while True:
        mm = size / E.PT if unit == 'mm' else size          # the size in the piece's own unit
        parts = [wrap(part, width, role, size, unit) or [''] for part in str(words).split('\n')]
        if not f:       # no font file to measure with: assume an average letter width
            parts = [textwrap.wrap(part, max(1, int(width / (mm * .55)))) or [''] for part in str(words).split('\n')]
        lines = [line for part in parts for line in part]
        wide = f and any(f.adv(line) * mm > width * 1.01 for line in lines)
        stranded = role == 'heading' and len(lines) > 1 and len(lines[-1]) <= 3 and size > max(floor, pt * .75)
        if not wide and not stranded and mm * (1 + leading * (len(lines) - 1)) <= height + .5:
            return lines, size
        if size <= floor:
            TOO_LONG.append(f'{where}: text too long for its box: "{lines[0]}…"')
            return lines, size
        size = max(floor, size * .95)


INK_ON_WHITE = PRIMARY if contrast(WHITE, PRIMARY) >= 3 else DARK
PAINT = {'dark': DARK, 'white': WHITE, 'primary': PRIMARY, 'accent': ACCENT, 'tint': TINT if TINT != DARK else WHITE,
         'grey': GREY, 'line': LINE, 'on-dark': text_on(DARK), 'on-primary': brand_text_on(PRIMARY, DARK), 'ink': INK_ON_WHITE}


def fit_size_of(*args):
    return fit_box(*args)[1]


def draw(p, elements, where=None):
    """Put a sales or ad layout on a piece."""
    for el in sales.level(elements, lambda *a: fit_box(*a, unit=p.unit)[1], where or p.name):
        if el[0] == 'master':
            el = el[1]
        kind = el[0]
        if kind == 'rect':
            x, y, w, h, colour, radius = el[1:]
            p.rect(x, y, w, h, PAINT[colour], r=radius, bleed=bool(p.bleed) and not radius)
        elif kind == 'circle':
            p.circle(el[1], el[2], el[3], PAINT[el[4]])
        elif kind == 'logo':
            x, y, w, h, variant, mode, align = el[1:]
            logo(p, x, y, w, h, variant, mode, align)
        elif kind == 'zone':
            x, y, w, h, dark, align = el[1:]
            graphic(p, x, y, w, h, dark, align)
        elif kind == 'art':
            if GRAPHIC:
                composed(p, el[1], el[2])
        elif kind == 'button':
            x, y, w, h, words, px, fill, ink = el[1:]
            p.rect(x, y, w, h, PAINT[fill], r=round(h * .18))
            f = font('heading', 700)
            size = fit_size(words, w - px, 'heading', px, p.unit)
            # centred on the height of the capitals
            top = y + h / 2 - size * (f.asc - f.cap / 2 if f else .45)
            text(p, x + w / 2, top, words, size, 'heading', PAINT[ink], 'center')
        else:
            x, y, w, h, words, pt, role, colour, align = el[1:]
            lines, size = fit_box(words, w, h, pt, role, sales.LEADING[role], p.name, p.unit)
            if ' ' in align:            # 'left bottom' or 'left middle'
                align, foot = align.split()
                spare = h - (size / E.PT if p.unit == 'mm' else size) * (1 + sales.LEADING[role] * (len(lines) - 1))
                y += spare if foot == 'bottom' else spare / 2
            text(p, x if align == 'left' else x + w / 2 if align == 'center' else x + w, y, lines, size, role,
                 PAINT[colour], align, sales.LEADING[role])


def sales_words():
    return sales.content(cfg, T)


def sales_info():
    return {'web': WEB, 'phone': PHONE, 'email': EMAIL, 'address': T['address'], 'legal': T['legal']}


def corner_width():                  # the small logo in the corner of a slide: a name needs more width than a symbol
    return 16 if SYM == 'symbol' else 38


def sales_kit():
    words, missing = sales_words()
    info = sales_info()
    on_primary = ('white' if contrast(WHITE, PRIMARY) >= 3 else 'colour') if SYM == 'symbol' else None
    comp = styles.campaign(cfg, 'poster')
    for name, w, h, use, parts in (
            ('one-pager', 210, 297, 'Sales one-pager · A4', sales.one_pager(words, info, T, on_primary)),
            ('flyer-front', 148, 210, 'Flyer, front · A5', sales.flyer_front(words, info, T, comp)),
            ('flyer-back', 148, 210, 'Flyer, back · A5', sales.flyer_back(words, info, T))):
        draw(piece('print', name, w, h, use), parts)
    book = []
    for n, parts in enumerate(sales.brochure(words, info, T, comp), 1):
        p = piece('print', f'brochure-{n}', 210, 297, f'Sales brochure, page {n} of {sales.PAGES} · A4'
                  + ('; print brochure.pdf, which holds all pages' if n == 1 else ''))
        draw(p, parts)
        book.append(p)
    if HAS_FONTS:
        (DST / 'print' / 'brochure.pdf').write_bytes(E.book(book, f'{NAME} · Sales brochure'))
    previews = OUT / 'assets' / 'deck'
    shutil.rmtree(previews, ignore_errors=True)
    previews.mkdir(parents=True)
    for n, data in enumerate(sales.deck(words, info, T, corner_width()), 1):
        p = E.Piece(f'sales-deck-{n}', sales.SLIDE_W, sales.SLIDE_H, 'mm', 0, f'{NAME} · Sales deck, slide {n}')
        draw(p, [('text',) + el[1:] if el[0] in ('title', 'subtitle') else el for el in data['elements']], f'sales-deck slide {n}')
        (previews / f'{p.name}.svg').write_text(p.svg())
        DECK.append(p)
    if words['left_out']:
        notes_later.append('sales kit: not shown, because the layouts hold at most '
                           + ', '.join(f'{sales.MOST[k]} {k} ({n} more given)' for k, n in words['left_out'].items()))
    if missing:
        notes_later.append('sales kit: placeholders for ' + ', '.join(missing) + ' (add them under "sales" in brand.json)')


def ad_set():
    words = ads.content(cfg, T)
    button = ('primary', 'on-primary') if contrast(PRIMARY, DARK) >= 3 else ('white', 'dark')   # it must show on the dark ground
    f = font('heading', 700)

    def measure(s, px):
        return f.adv(s) * px if f else .58 * len(s) * px

    least = 0 if SYM == 'symbol' else cfg.get('min_size', {}).get(best(4), {}).get('px', 0)
    shape = 0
    if GRAPHIC:
        vb = art(GRAPHIC_DARK).vb
        shape = vb[2] / vb[3]
    if len(words['short']) > 40:
        notes_later.append('ads: the headline is long for the small banners; give a shorter one as "short" under "ads"')
    for w, h in ads.DISPLAY + ads.SOCIAL:
        kind = 'Display ad' if (w, h) in ads.DISPLAY else 'Social ad'
        p = piece('ads', f'ad-{w}x{h}', w, h, f'{kind} · {w} × {h} px', 'px')
        draw(p, ads.layout(w, h, words, measure, button, SYM == 'symbol', shape, least))


def event_kit():
    words, missing = sales_words()
    own = cfg.get('events') or {}
    offers = [] if T['sales_f_offer'] in missing else words['offer']          # no placeholder offers on a banner
    base = own.get('rollup_base', events.ROLLUP_BASE)
    L = best(4)
    aspect, least = man['layouts'][L]['aspect'], cfg.get('min_size', {}).get(L, {}).get('mm', 0)
    if LOGO_USE == 'symbol':
        aspect, least = man['layouts'][SYM]['aspect'], 0
    strap, mode = events.LANYARD[1] - 8, 'brand'
    if strap * aspect < least and SYM == 'symbol':                            # too small to read on a strap
        aspect, mode = man['layouts'][SYM]['aspect'], 'symbol'
    wall = min(440, 150 * aspect, max(360, 45 * aspect))     # a long name needs more width to be read
    shape = art(GRAPHIC).vb[2] / art(GRAPHIC).vb[3] if GRAPHIC else 0
    for name, size, use, parts, bleed in (
            ('rollup-850x2000', (events.ROLLUP[0], events.ROLLUP[1] + base),
             f'Roll-up banner · 850 × 2000 mm, plus {base:g} mm that goes into the base',
             events.rollup(own.get('headline') or words['headline'], offers, WEB, base), 3),
            ('backdrop', events.BACKDROP, 'Backdrop for photographs · 2250 × 2250 mm', events.backdrop(wall, wall / aspect), 3),
            ('table-cover', events.TABLE, 'Table cover, front · 1800 × 750 mm', events.table_cover(WEB), 3),
            ('lanyard', events.LANYARD, 'Lanyard · 900 × 20 mm print strip', events.lanyard(strap * aspect, mode), 2),
            ('event-badge', events.BADGE, 'Event badge · A6', events.badge(T['person'], T['role'], shape), 3),
            ('certificate', events.CERTIFICATE, 'Certificate · A4, fill in the Text layer', events.certificate(T, T['person'], shape), 3)):
        draw(piece('print', name, *size, use, bleed=bleed), parts)


def brand_architecture():
    """Lockups for the sub-brands and partners in "architecture": editable ones in templates/brands/, finished logo
    files with outlined lettering in logo/brands/."""
    plan = architecture.settings(cfg)
    folder = OUT / 'logo/brands'
    shutil.rmtree(folder, ignore_errors=True)
    f, small = HEAD(), font('body', 400)
    if not f:
        notes_later.append('brand architecture: not made, it needs the font files (fonts.<role>.files)')
        return
    folder.mkdir(parents=True)
    L = best(4)
    aspect, symbol = man['layouts'][L]['aspect'], 'symbol' in man['layouts']
    gap = clear_ratio(cfg, man, L) * architecture.H
    least = cfg.get('min_size', {}).get(L, {})
    inks = {'colour': DARK, 'reversed': WHITE, 'black': '#000000', 'white': WHITE}
    k = 120 / architecture.H                      # px of a template for each unit of a lockup
    by = T['arch_by']

    def master(variant):
        return OUT / 'logo/svg' / f"{cfg['slug']}-{L}-{variant}.svg"

    def lettering_line():
        """Where the logo's lettering sits, as a share of its height: the lowest ink that most columns agree on.
        None for a logo too compact to have one line beside it."""
        if symbol and aspect < 2.2:
            return None
        ink = raster(master('colour').read_text(), width=1200).getchannel('A').point(lambda a: 255 if a > 128 else 0)
        bottoms = {}
        for x in range(int(ink.width * (.4 if symbol else 0)), ink.width):      # the symbol sits left of the name
            column = ink.crop((x, 0, x + 1, ink.height)).getbbox()
            if column:
                share = round(column[3] / ink.height * 50) / 50
                bottoms[share] = bottoms.get(share, 0) + 1
        return max(bottoms, key=bottoms.get) if bottoms else None

    line = lettering_line()

    def supplied(entry, key='logo'):
        """(path, ink box) of a logo the client supplied, or None."""
        if not entry.get(key):
            return None
        path = rel(cfg, entry[key])
        if path.suffix.lower() != '.svg' or not path.exists():
            die(f'architecture: {entry["name"]}: "{key}" must be an SVG file that exists ({path}): ask for the vector logo')
        return path, ink_box(Logo(path))

    def editable_file(name, lock, variant, logo_of_theirs, use):
        w, h, parts = lock
        p = piece('brands', name, round((w + 2 * gap) * k), round((h + 2 * gap) * k), use, 'px')     # with its clear space
        if variant == 'reversed':
            p.rect(0, 0, p.w, p.h, DARK)
        at = lambda v: (v + gap) * k
        for kind, x, *rest in parts:
            if kind in ('words', 'by'):
                base, words, size = rest
                p.text(at(x), at(base), words, size * k, f if kind == 'words' else small, inks[variant])
                continue
            y, bw, bh = rest
            box = (at(x), at(y), bw * k, bh * k)
            if kind == 'rule':
                p.rect(*box, inks[variant], layer='Logo')
            elif kind == 'logo':
                p.art(art(master(variant)), *box, 'Logo', label='Logo')
            elif logo_of_theirs:
                theirs = E.Art(str(logo_of_theirs[0]))
                theirs.vb = logo_of_theirs[1]
                p.art(theirs, *box, 'Logo', 'left', label='Partner' if kind == 'partner' else 'Brand')
                p.notes += [n for n in [f'{name}: {", ".join(sorted(theirs.unsupported))} in the supplied logo is not carried into '
                                        'the editable file; the files in logo/brands/ keep it'] if theirs.unsupported]
            else:
                p.rect(*box, None, layer='Logo', stroke=GREY, sw=1.5)
                p.text(box[0] + box[2] / 2, box[1] + box[3] / 2 + 8, T['arch_partner'], 22, small, GREY, align='center')

    def finished_file(stem, lock, variant, logo_of_theirs):
        w, h, parts = lock
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.2f} {h:.2f}" width="{w * 4:.0f}" height="{h * 4:.0f}">']
        for kind, x, *rest in parts:
            if kind in ('words', 'by'):
                base, words, size = rest
                out.append(f'<path d="{(f if kind == "words" else small).outline(words, size, x, base)}" fill="{inks[variant]}"/>')
                continue
            y, bw, bh = rest
            if kind == 'rule':
                out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="{inks[variant]}"/>')
            elif kind == 'logo':
                out.append(architecture.nest(master(variant).read_text(), None, x, y, bw, bh))
            else:
                out.append(architecture.nest(logo_of_theirs[0].read_text(), logo_of_theirs[1], x, y, bw, bh, 'theirs-'))
        svg = ''.join(out) + '</svg>\n'
        path = folder / f'{stem}.svg'
        path.write_text(svg)
        sharp = ['-w', '4000', '-a'] if '<mask' in svg or ':mask' in svg else []       # as in logo_package.py
        subprocess.run(['rsvg-convert', '-f', 'pdf', *sharp, path, '-o', folder / f'{stem}.pdf'], check=True)
        raster(svg, width=2048).save(folder / f'{stem}-2048w.png')

    made = {'model': plan['model'], 'brands': [], 'partners': []}
    for brand in plan['brands']:
        own = supplied(brand)
        stem = brand['slug'] if brand['slug'].startswith(cfg['slug'] + '-') else f"{cfg['slug']}-{brand['slug']}"
        set_ = architecture.lockups(brand, plan['model'], aspect, symbol, gap, f.set_width, f.cap, by,
                                    own and own[1][2] / own[1][3], small.set_width, line)
        kinds = {}
        for kind, lock in set_.items():
            for variant in ('colour', 'reversed'):
                editable_file(f"{brand['slug']}-{kind}" + ('' if variant == 'colour' else '-reversed'), lock, variant, own,
                              f"{brand['name']}, {kind} lockup, {variant}")
            for variant in inks:
                if own and variant != 'colour':          # their own logo is never recoloured
                    continue
                finished_file(f"{stem}-{kind}-{variant}", lock, variant, own)
            kinds[kind] = {u: math.ceil(architecture.min_width(lock, least.get(u, 0))) for u in ('mm', 'px')}
        made['brands'].append({'name': brand['name'], 'slug': brand['slug'], 'kinds': kinds})

    editable_file('partner-lockup', architecture.partner(aspect, gap, symbol=symbol), 'colour', None, 'Partner lockup, to fill in')
    for other in plan['partners']:
        theirs = supplied(other)
        lock = architecture.partner(aspect, gap, theirs and theirs[1][2] / theirs[1][3], symbol)
        editable_file(f"partner-{other['slug']}", lock, 'colour', theirs, f"With {other['name']}")
        made['partners'].append({'name': other['name'], 'slug': other['slug']})
        if not theirs:
            notes_later.append(f"brand architecture: {other['name']} has no logo file; its lockup holds an empty box")
            continue
        finished_file(f"{cfg['slug']}-with-{other['slug']}-colour", lock, 'colour', theirs)
        reversed_ = supplied(other, 'logo_reversed')
        if reversed_:
            dark_lock = architecture.partner(aspect, gap, reversed_[1][2] / reversed_[1][3], symbol)
            finished_file(f"{cfg['slug']}-with-{other['slug']}-reversed", dark_lock, 'reversed', reversed_)
    (folder / 'manifest.json').write_text(json.dumps(made, indent=1))


notes_later = []
BUILDERS = {'events': event_kit, 'architecture': brand_architecture, 'ads': ad_set, 'sales': sales_kit, **{k: (lambda k=k: sector_kit(k)) for k in kits.KITS}, 'menu': menu, 'table': table, 'uniforms': uniforms, 'stationery': stationery, 'envelopes': envelopes, 'documents': documents, 'social': social,
            'signage': signage, 'vehicles': vehicles, 'merch': merch, 'packaging': packaging, 'email': email, 'app': app}
for a in APPS:
    if a in BUILDERS:
        BUILDERS[a]()

poster()
billboard()

notes = notes_later
for folder, p, use in PIECES:
    (DST / folder / f'{p.name}.svg').write_text(p.svg())
    if HAS_FONTS:
        (DST / folder / f'{p.name}.pdf').write_bytes(p.pdf())
    notes += p.notes
for f in FONT_CACHE.values():
    if f.missing:
        notes.append(f'{pathlib.Path(f.path).name} has no glyph for: {"".join(sorted(f.missing))}')


# ---- swatches (Adobe Swatch Exchange: Illustrator, InDesign, Photoshop, Affinity) --------------------------
def ase(groups):
    def name(s):
        s = s + '\0'
        return struct.pack('>H', len(s)) + s.encode('utf-16-be')

    blocks = []
    for gname, swatches in groups:
        blocks.append(struct.pack('>HI', 0xC001, len(name(gname))) + name(gname))
        for sname, model, vals in swatches:
            body = name(sname) + model.encode() + b''.join(struct.pack('>f', v) for v in vals) + struct.pack('>H', 0)
            blocks.append(struct.pack('>HI', 1, len(body)) + body)
        blocks.append(struct.pack('>HI', 0xC002, 0))
    return b'ASEF' + struct.pack('>HHI', 1, 0, len(blocks)) + b''.join(blocks)


pal = cfg.get('palette') or [{'name': k, 'hex': v} for k, v in C.items()]
rgbs = [(s['name'], 'RGB ', [int(norm(s['hex'])[i:i + 2], 16) / 255 for i in (1, 3, 5)]) for s in pal]
cmyks = [(s['name'] + ' (CMYK estimate)', 'CMYK', [v / 100 for v in cmyk(s['hex'])]) for s in pal]
(DST / 'swatches' / f"{cfg['slug']}.ase").write_bytes(ase([(f'{NAME} RGB', rgbs), (f'{NAME} CMYK (estimate, proof before print)', cmyks)]))
(DST / 'swatches' / f"{cfg['slug']}-colours.txt").write_text(''.join(
    f"{s['name']}: HEX {norm(s['hex'])} · RGB {', '.join(str(int(norm(s['hex'])[i:i + 2], 16)) for i in (1, 3, 5))} · "
    f"CMYK {' '.join(map(str, cmyk(s['hex'])))} (estimate)" + (f" · {s['pantone']} (visual match)" if s.get('pantone') else '') + '\n' for s in pal))

# ---- fonts: shipped only when the licence allows it -----------------------------------------------------------
shipped, unshipped = [], []
for role in ('heading', 'body'):
    f = cfg['fonts'][role]
    lic = (f.get('licence') or '').lower()
    for path in FONTS[role].values():
        if any(k in lic for k in ('ofl', 'open font', 'apache', 'ubuntu font')):
            shutil.copy(path, DST / 'fonts' / path.name)
            shipped.append(path.name)
        else:
            unshipped.append(f"{f['family']} ({f.get('licence') or 'licence not stated'})")
if shipped and any('ofl' in (cfg['fonts'][r].get('licence') or '').lower() for r in ('heading', 'body')):
    (DST / 'fonts' / 'LICENCE.txt').write_text('These fonts are licensed under the SIL Open Font License 1.1 '
                                               '(https://openfontlicense.org). They may be installed, used and shared freely; they may not be sold on their own.\n')


# ---- Office: Word letterhead and invoice, PowerPoint deck ---------------------------------------------------------
def png(layout, variant):
    return OUT / 'logo/png' / f"{cfg['slug']}-{layout}-{variant}-2048w.png"


def graphic_png(dark=False):
    if not GRAPHIC:
        return None
    dst = DST / 'office' / ('graphic-dark.png' if dark else 'graphic.png')
    subprocess.run(['rsvg-convert', '-w', '1200', str(GRAPHIC_DARK if dark else GRAPHIC), '-o', str(dst)], check=True)
    return dst


def vector_pictures(name):
    """Put the SVG behind every logo and graphic bitmap in an Office file."""
    import office_vector
    pairs = [(png(L, v), OUT / 'logo/svg' / f"{cfg['slug']}-{L}-{v}.svg") for L in man['layouts'] for v in man['variants']]
    if GRAPHIC:
        pairs += [(DST / 'office' / 'graphic.png', GRAPHIC), (DST / 'office' / 'graphic-dark.png', GRAPHIC_DARK)]
    left = office_vector.embed(DST / 'office' / name, pairs)[1]
    if left:
        notes.append(f'office/{name}: {", ".join(left)} stays a bitmap there, because Office cannot draw it faithfully')


def office():
    made = []
    try:
        import docx
        from docx.shared import Mm, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
    except ImportError:
        notes.append('office/*.docx not made: python-docx is not installed (python3 -m pip install python-docx)')
        docx = None
    hf, bf = cfg['fonts']['heading']['family'], cfg['fonts']['body']['family']
    col = lambda h: RGBColor.from_string(norm(h)[1:].upper())
    lock = best(2.5)

    def setfont(style, family, size, colour, bold=False):
        style.font.name, style.font.size, style.font.color.rgb, style.font.bold = family, Pt(size), col(colour), bold
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn('w:rFonts'))
        if fonts is None:
            fonts = OxmlElement('w:rFonts')
            rpr.append(fonts)
        for k in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
            fonts.set(qn(k), family)

    def shade(cell, colour):
        tc = cell._tc.get_or_add_tcPr()
        sh = OxmlElement('w:shd')
        sh.set(qn('w:val'), 'clear')
        sh.set(qn('w:color'), 'auto')
        sh.set(qn('w:fill'), norm(colour)[1:])
        tc.append(sh)

    def no_borders(table):
        tbl = table._tbl.tblPr
        b = OxmlElement('w:tblBorders')
        for e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            el = OxmlElement(f'w:{e}')
            el.set(qn('w:val'), 'nil')
            b.append(el)
        tbl.append(b)

    def base():
        d = docx.Document()
        s = d.sections[0]
        s.page_width, s.page_height = Mm(210), Mm(297)
        s.left_margin = s.right_margin = Mm(24)
        s.top_margin, s.bottom_margin, s.header_distance, s.footer_distance = Mm(58), Mm(30), Mm(16), Mm(12)
        setfont(d.styles['Normal'], bf, 10, DARK)
        d.styles['Normal'].paragraph_format.space_after = Pt(6)
        d.styles['Normal'].paragraph_format.line_spacing = 1.3
        for n, size in (('Title', 24), ('Heading 1', 15), ('Heading 2', 11.5)):
            setfont(d.styles[n], hf, size, DARK if n == 'Title' else PRIMARY)
            d.styles[n].paragraph_format.space_before = Pt(0 if n == 'Title' else 12)
            d.styles[n].paragraph_format.space_after = Pt(6)
        small = d.styles.add_style('Brand small', 1)
        small.base_style = d.styles['Normal']
        setfont(small, bf, 7.5, GREY)
        small.paragraph_format.space_after = Pt(0)
        # header: logo left, web and address right; footer: legal line and the graphic element
        t = s.header.add_table(1, 2, Mm(162))
        no_borders(t)
        t.cell(0, 0).paragraphs[0].add_run().add_picture(str(png(lock, 'colour')),
                                                           width=Mm(min(62, 28 * man['layouts'][lock]['aspect'])))   # a tall logo must not reach the letter
        r = t.cell(0, 1).paragraphs[0]
        r.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r.style = small
        r.add_run(f'{WEB}\n{T["address"]}\n{PHONE} · {EMAIL}')
        f = s.footer.paragraphs[0]
        f.style = small
        f.add_run(T['legal'])
        return d

    if docx:
        d = base()
        d.add_paragraph(T['client'] + '\n' + T['address'])
        d.add_paragraph('00/00/0000')
        d.add_heading(T['subject'], 2)
        d.add_paragraph(T['dear'])
        d.add_paragraph('Write the letter here. Body text uses the Normal style; headings use Heading 1 and Heading 2.')
        d.add_paragraph(T['regards'])
        p = d.add_paragraph()
        p.add_run(T['person']).bold = True
        p.add_run('\n' + T['role'])
        d.save(DST / 'office' / 'letterhead.docx')
        vector_pictures('letterhead.docx')
        made.append('letterhead.docx')

        d = base()
        d.add_paragraph(T['invoice'], 'Title')
        info = d.add_table(3, 2)
        no_borders(info)
        for i, (k, v) in enumerate((('No.', '0000-000'), ('Date', '00/00/0000'), ('Due', '00/00/0000'))):
            info.cell(i, 0).text, info.cell(i, 1).text = k, v
        d.add_paragraph()
        d.add_paragraph(T['client'] + '\n' + T['address'])
        rows = [(T['description'], T['qty'], T['amount'])] + [(f'{T["item"]} {n}', '1', '00.00') for n in (1, 2, 3)] + [(T['total'], '', '00.00')]
        tab = d.add_table(len(rows), 3)
        tab.alignment = WD_TABLE_ALIGNMENT.CENTER
        no_borders(tab)
        for i, row in enumerate(rows):
            for j, v in enumerate(row):
                c = tab.cell(i, j)
                c.text = v
                para = c.paragraphs[0]
                para.paragraph_format.space_after = Pt(3)
                para.paragraph_format.space_before = Pt(3)
                if j:
                    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                run = para.runs[0] if para.runs else para.add_run('')
                if i == 0:
                    shade(c, PRIMARY)
                    run.font.color.rgb = col(text_on(PRIMARY))
                    run.font.name = hf
                elif i == len(rows) - 1:
                    shade(c, TINT)
                    run.font.name = hf
                    run.bold = True
        for row in tab.rows:
            row.cells[0].width, row.cells[1].width, row.cells[2].width = Mm(102), Mm(25), Mm(35)
        d.add_paragraph()
        d.add_paragraph('Payment details and the legally required fields for your country go here.', 'Brand small')
        d.save(DST / 'office' / 'invoice.docx')
        vector_pictures('invoice.docx')
        made.append('invoice.docx')

    try:
        from pptx import Presentation
        from pptx.util import Mm as PMm, Pt as PPt
        from pptx.dml.color import RGBColor as PRGB
        from pptx.oxml.ns import qn as pqn
        from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    except ImportError:
        notes.append('office/presentation.pptx not made: python-pptx is not installed (python3 -m pip install python-pptx)')
        return made
    def add_pic(part_owner, img, x, y, w):
        from PIL import Image
        iw, ih = Image.open(img).size
        h = int(w * ih / iw)
        _, rid = part_owner.part.get_or_add_image_part(str(img))
        from pptx.oxml.shapes.picture import CT_Picture
        tree = part_owner.shapes._spTree
        sid = max([int(e.get('id')) for e in tree.iter() if e.tag.endswith('}cNvPr')] + [1]) + 1
        tree.append(CT_Picture.new_pic(sid, f'Logo {sid}', '', rid, x, y, w, h))

    def colour_text(ph, colour, family, size=None):
        """Set the text style a placeholder hands down to slides (its list style), not just its prompt text."""
        from lxml import etree
        A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
        body = ph._element.find(pqn('p:txBody'))
        lst = body.find(pqn('a:lstStyle'))
        if lst is None:
            lst = etree.SubElement(body, pqn('a:lstStyle'))
            body.insert(1, lst)
        lvl = lst.find(pqn('a:lvl1pPr'))
        if lvl is None:
            lvl = etree.SubElement(lst, pqn('a:lvl1pPr'))
        lvl.set('algn', 'l')
        for old in lvl.findall(pqn('a:defRPr')):
            lvl.remove(old)
        d = etree.SubElement(lvl, pqn('a:defRPr'))
        if size:
            d.set('sz', str(int(size * 100)))
        fill = etree.SubElement(d, pqn('a:solidFill'))
        etree.SubElement(fill, pqn('a:srgbClr')).set('val', norm(colour)[1:].upper())
        etree.SubElement(d, pqn('a:latin')).set('typeface', family)

    def new_deck():
        """An empty presentation with the brand's theme, master and layouts."""
        prs = Presentation()
        prs.slide_width, prs.slide_height = PMm(338.67), PMm(190.5)       # 16:9
        W, H = prs.slide_width, prs.slide_height
        master = prs.slide_master
        # theme: brand colours and fonts, so new slides, charts and tables follow the brand
        theme_part = master.part.part_related_by(RT.THEME)
        xml = theme_part.blob.decode('utf-8')
        pal_hex = [norm(s['hex'])[1:].upper() for s in pal] + [ACCENT[1:].upper()] * 6
        slots = {'dk1': DARK[1:].upper(), 'lt1': 'FFFFFF', 'dk2': PRIMARY[1:].upper(), 'lt2': TINT[1:].upper(),
                 'accent1': PRIMARY[1:].upper(), 'accent2': ACCENT[1:].upper()}
        others = [h for h in pal_hex if h not in slots.values()]
        for i, k in enumerate(('accent3', 'accent4', 'accent5', 'accent6')):
            slots[k] = (others + [GREY[1:].upper()] * 4)[i]
        for k, v in slots.items():
            xml = re.sub(rf'(<a:{k}>)(.*?)(</a:{k}>)', rf'\1<a:srgbClr val="{v}"/>\3', xml, flags=re.S)
        xml = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*', rf'\g<1>{hf}', xml)
        xml = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', rf'\g<1>{bf}', xml)
        theme_part._blob = xml.encode('utf-8')

        # the default layouts are drawn for 4:3: stretch every position and width to 16:9
        fx = W / 9144000
        for part_owner in [master] + list(prs.slide_layouts):
            for xf in part_owner._element.iter(pqn('a:xfrm')):
                off, ext = xf.find(pqn('a:off')), xf.find(pqn('a:ext'))
                if off is not None:
                    off.set('x', str(int(int(off.get('x')) * fx)))
                if ext is not None:
                    ext.set('cx', str(int(int(ext.get('cx')) * fx)))

        # master: the symbol small, bottom right, on every light slide
        add_pic(master, png(SYM, 'colour'), W - PMm(14 + corner_width()), H - PMm(20), PMm(corner_width()))
        layouts = prs.slide_layouts
        for idx in (0, 2):     # title and section layouts: dark, no master logo, reversed logo of their own
            lay = layouts[idx]
            lay._element.set('showMasterSp', '0')
            lay.background.fill.solid()
            lay.background.fill.fore_color.rgb = PRGB.from_string(DARK[1:].upper())
            for ph in lay.placeholders:
                colour_text(ph, text_on(DARK), hf if ph.placeholder_format.idx == 0 else bf)
                if ph.placeholder_format.idx in (0, 1):   # title and subtitle at the left, clear of the graphic
                    ph.left, ph.width = PMm(20), PMm(180)
                    if idx == 0:
                        ph.top, ph.height = (PMm(72), PMm(36)) if ph.placeholder_format.idx == 0 else (PMm(110), PMm(20))
            L = best(2.5) if idx == 0 and LOGO_USE != 'symbol' else SYM
            add_pic(lay, png(L, 'reversed'), PMm(20), PMm(16), PMm(min(70, 40 * man['layouts'][L]['aspect']) if L != 'symbol' else 24))
            if GRAPHIC and idx == 0:
                from PIL import Image
                gw, gh = Image.open(graphic_png(True)).size      # inside 110 x 100 mm, standing 12 mm above the foot
                wide = min(110, 100 * gw / gh)
                add_pic(lay, graphic_png(True), W - PMm(20 + wide), H - PMm(12 + wide * gh / gw), PMm(wide))
        for lay in list(layouts)[1:2] + list(layouts)[3:]:
            for ph in lay.placeholders:
                if ph.placeholder_format.idx == 0:
                    colour_text(ph, DARK, hf)
        return prs

    prs = new_deck()
    layouts = prs.slide_layouts
    s = prs.slides.add_slide(layouts[0])
    s.shapes.title.text = T['slide_title']
    s.placeholders[1].text = TAG or NAME
    s = prs.slides.add_slide(layouts[2])
    s.shapes.title.text = 'Section title'
    s.placeholders[1].text = 'Optional line under the section title'
    s = prs.slides.add_slide(layouts[1])
    s.shapes.title.text = T['slide_two']
    s.placeholders[1].text = 'One idea per slide\nShort lines, not paragraphs\nCharts and tables take the brand colours from the theme'
    s = prs.slides.add_slide(layouts[5])
    s.shapes.title.text = f'{EMAIL}\n{WEB}'
    for para in s.shapes.title.text_frame.paragraphs:
        para.font.size = PPt(28)
    prs.save(DST / 'office' / 'presentation.pptx')
    vector_pictures('presentation.pptx')
    made.append('presentation.pptx')
    if 'sales' in APPS:
        sales_deck(new_deck(), PRGB)
        made.append('sales-deck.pptx')
    for f in (DST / 'office').glob('graphic*.png'):
        f.unlink()
    return made


def sales_deck(prs, rgb):
    from pptx.enum.dml import MSO_THEME_COLOR as TC
    words = sales_words()[0]
    themed = {norm(DARK): TC.DARK_1, WHITE: TC.LIGHT_1, PRIMARY: TC.ACCENT_1, ACCENT: TC.ACCENT_2}
    themed.setdefault(TINT, TC.LIGHT_2)

    def colour(name):
        value = PAINT[name]
        value = {'#fff': WHITE, 'white': WHITE, 'black': '#000000'}.get(value, value)
        return themed.get(value), value

    def logo_file(mode, variant, w, h):
        L = layout_for(mode, w, h)
        return png(L, variant), man['layouts'][L]['aspect']

    slides = sales.deck(words, sales_info(), T, corner_width())
    for n, data in enumerate(slides, 1):
        data['elements'] = sales.level(data['elements'], fit_size_of, f'sales-deck slide {n}')
    sales.write_deck(prs, slides, colour, logo_file, graphic_png, fit_size_of)
    prs.save(DST / 'office' / 'sales-deck.pptx')
    vector_pictures('sales-deck.pptx')


office_made = office()

# ---- README ----------------------------------------------------------------------------------------------------
fams = sorted({cfg['fonts'][r]['family'] for r in ('heading', 'body')})
lines = [f'{NAME} · editable templates', '=' * 40, '',
         f'1. Install the brand font{"s" if len(fams) > 1 else ""} first: {", ".join(fams)}.'
         + (' The files are in fonts/.' if shipped else ' (Not included: get them from the foundry or Google Fonts.)'),
         '   Without the font, programs replace it and the layout shifts.', '',
         '2. Which file to open', '',
         '   print/*.svg   EDIT THESE. Layered (Background, Graphic, Logo, Text, Cut line), live text, plain vector paths.',
         '                 Illustrator: File > Open (layers come in as named groups). Affinity, Inkscape, Figma: open or drag in.',
         '                 The artboard is the trimmed size; backgrounds run past the edge for the bleed.',
         '   print/*.pdf   SEND THESE TO THE PRINTER. Real size, bleed and crop marks, fonts embedded, text still live.',
         '                 After editing an SVG, export a new PDF (PDF/X-4, 3 mm bleed, crop marks) from your program.',
         '   screen/       social and web images: edit the .svg, upload the .png.',
         '   brands/       sub-brand and partner lockups to edit; the finished logo files (outlined) are in logo/brands/.',
         '   ads/          banner and social ads: edit the .svg, upload the .png (banners stay under 150 KB).',
         '   office/       Word letterhead and invoice, PowerPoint decks: for everyday use by the team.\n'
         '                 Logos are vector in Microsoft 365 and Office 2019 or later (right-click > Convert to Shape to edit).'
         if office_made else '   office/       (not made: install python-docx and python-pptx and run build_templates.py again)',
         '   swatches/     the palette as an Adobe Swatch Exchange file (.ase) for Illustrator, InDesign, Photoshop, Affinity,',
         '                 and as a text list. CMYK values are mathematical estimates: proof them before printing.', '',
         '3. Placeholders', '',
         '   Names, phone numbers, addresses and legal lines are placeholders. Replace them in the Text layer.',
         '   Never retype or redraw the logo: copy it from logo/svg or from another template.',
         '   Each logo is one group named Logo (Logo-2, Logo-3 when a piece has more than one); a logo with a name holds Logo-symbol and Logo-text, which Ungroup separates. The graphic element is Graphic.', '',
         '   Getting the fonts legally: ' + FONT_SOURCE, '',
         '4. The files', '']
for folder, p, use in PIECES:
    lines.append(f'   {folder}/{p.name}   {use}')
if 'sales' in APPS and HAS_FONTS:
    lines.append('   print/brochure.pdf   the whole brochure for the printer: A4, saddle stitched')
for f in office_made:
    lines.append(f'   office/{f}' + ('   filled-in sales presentation, with notes on each slide' if f == 'sales-deck.pptx' else ''))
if unshipped:
    lines += ['', 'Fonts not included because of their licence: ' + ', '.join(sorted(set(unshipped)))]
(DST / 'README.txt').write_text('\n'.join(lines) + '\n')

# ---- previews for screen pieces (Chrome renders the SVG with the brand font) and checks ------------------------------
CHROME = os.environ.get('CHROME') or next((c for c in ('google-chrome', 'chromium', 'chromium-browser', 'chrome',
                                                          '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome') if shutil.which(c) or os.path.exists(c)), None)


def font_css():
    css = ''
    for role in ('heading', 'body'):
        for w, path in FONTS[role].items():
            f = font(role, int(w))
            css += f'@font-face{{font-family:"{cfg["fonts"][role]["family"]}";src:url("{path.as_uri()}");font-weight:{f.weight if f else w}}}'
    return css


def shot(svg_path, png_path, w, h):
    page = pathlib.Path(tempfile.mkdtemp()) / 'p.html'
    page.write_text(f'<!doctype html><style>{font_css()}html,body{{margin:0}}svg{{display:block;width:{w}px;height:{h}px}}</style>'
                    # inline, not <object>: an embedded SVG document does not see the page's @font-face
                    + re.sub(r'^<\?xml[^>]*>\s*', '', svg_path.read_text()))
    subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                    '--virtual-time-budget=3000', f'--screenshot={png_path}', f'--window-size={w},{h}', page.as_uri()],
                   capture_output=True, timeout=120)


if CHROME:
    for folder, p, use in PIECES:
        if p.unit == 'px':
            shot(DST / folder / f'{p.name}.svg', DST / folder / f'{p.name}.png', int(p.w), int(p.h))
else:
    notes.append('screen/*.png not made: Chrome was not found (set CHROME=/path)')

# checks: every PDF has live text in the brand font and no images; every SVG has no <image>, <text> stays live
problems = []
for folder, p, use in PIECES:
    s = (DST / folder / f'{p.name}.svg').read_text()
    if '<image' in s or 'xlink:href' in s:
        problems.append(f'{p.name}.svg holds an image')
    if HAS_FONTS:
        b = (DST / folder / f'{p.name}.pdf').read_bytes()
        if b'/Subtype /Image' in b:
            problems.append(f'{p.name}.pdf holds an image')
        wants_text = any(kind == 'text' for items in p.items.values() for kind, _, _ in items)
        if wants_text and shutil.which('pdftotext'):
            got = subprocess.run(['pdftotext', str(DST / folder / f'{p.name}.pdf'), '-'], capture_output=True, text=True).stdout
            if not got.strip():
                problems.append(f'{p.name}.pdf: text not readable as text')
for folder, p, use in PIECES:        # ad networks check the pixel size and the weight of every file
    shot_file = DST / folder / f'{p.name}.png'
    if folder != 'ads' or not shot_file.exists():
        continue
    from PIL import Image
    with Image.open(shot_file) as im:
        size, picture = im.size, im.convert('RGB')
    if size != (p.w, p.h):
        problems.append(f'{p.name}.png is {size[0]} x {size[1]} px, not {p.w} x {p.h}')
    if (p.w, p.h) in ads.DISPLAY and shot_file.stat().st_size > ads.MOST_BYTES:
        picture.quantize(256, dither=Image.Dither.NONE).save(shot_file, optimize=True)
        if shot_file.stat().st_size > ads.MOST_BYTES:
            problems.append(f'{p.name}.png is over {ads.MOST_BYTES // 1000} KB')
# what a printer or an art director would send back: things on top of the logo, or in its clear space, or too small
tight = []
for folder, p, use in PIECES + [(None, p, None) for p in DECK]:
    placed = PLACED.get(p.name, [])
    for _, L, box in [q for q in placed if q[0] == 'logo']:
        for kind, words, other in [q for q in placed if q[0] != 'logo']:
            what = 'the graphic element' if kind == 'graphic' else f'"{words}"'
            if overlap(box, other) > .01 * box[3]:
                problems.append(f'{p.name}: {what} runs into the logo')
            elif overlap(box, other, clear_ratio(cfg, man, L) * box[3]) > .02 * box[3]:
                tight.append(f'{p.name}: {what}')
        least = cfg.get('min_size', {}).get(L, {}).get('mm')
        if least and folder and p.unit == 'mm' and box[2] < least - .05:   # a slide is a screen: no print minimum
            problems.append(f'{p.name}: {L} logo is {box[2]:.0f} mm wide, under its {least:g} mm minimum')
        least = cfg.get('min_size', {}).get(L, {}).get('px')
        if least and folder == 'ads' and box[2] < least - .5:
            problems.append(f'{p.name}: {L} logo is {box[2]:.0f} px wide, under its {least:g} px minimum')
CHECK = pathlib.Path(cfg['checks']) if cfg.get('checks') else cfg['_dir'] / 'checks'   # variations keep their own
CHECK.mkdir(parents=True, exist_ok=True)
if shutil.which('pdftoppm') and HAS_FONTS:
    from PIL import Image, ImageDraw
    tiles = []
    tmp = pathlib.Path(tempfile.mkdtemp())
    for folder, p, use in PIECES:
        src = DST / folder / f'{p.name}.pdf'
        if getattr(p, 'preview_bg', None):     # white art on a transparent piece: show it on the ground it is made for
            import copy
            q = copy.copy(p)
            q.items = {k: list(v) for k, v in p.items.items()}
            q.items['Background'] = []
            q.rect(0, 0, p.w, p.h, p.preview_bg)
            src = tmp / f'{p.name}.pdf'
            src.write_bytes(q.pdf())
        subprocess.run(['pdftoppm', '-png', '-singlefile', '-scale-to', '420', str(src), str(tmp / p.name)], check=True)
        tiles.append((p.name, Image.open(tmp / f'{p.name}.png').convert('RGB')))
    for n in range(0, len(tiles), 12):
        group = tiles[n:n + 12]
        sheet = Image.new('RGB', (4 * 460, 3 * 470), '#8a8a8a')
        d = ImageDraw.Draw(sheet)
        for i, (name, im) in enumerate(group):
            x, y = (i % 4) * 460 + 20, (i // 4) * 470 + 20
            im.thumbnail((420, 420))
            sheet.paste(im, (x, y))
            d.text((x, y + 428), name, fill='#ffffff')
        sheet.save(CHECK / f'templates-{n // 12 + 1}.png')
ICONS = icons.settings(cfg)
if ICONS:
    for name in ICONS[0]:
        (DST / 'icons' / f'{name}.svg').write_text(icons.svg(name, DARK, *ICONS[1:], attrs='width="24" height="24"') + '\n')
MOTION = motion.settings(cfg)
if MOTION:
    mark = (OUT / 'logo/svg' / f"{cfg['slug']}-{layout_for('brand', 1, 1)}-reversed.svg")
    notes += motion.build(DST / 'motion', mark, GRAPHIC_DARK, DARK, *MOTION, f'{NAME} logo intro')
DRAWN = illustration.settings(cfg)
if DRAWN:
    colours = {'brand': PRIMARY, 'ink': DARK, 'soft': TINT, 'paper': WHITE}
    for name in DRAWN[0]:
        drawing = illustration.svg(name, colours, DRAWN[1], (ICONS or (0, 'round'))[1], attrs='width="240" height="180"')
        (DST / 'illustrations' / f'{name}.svg').write_text(drawing + '\n')
if GRAPHIC:                                 # the graphic element on its own, to place in new work
    for name, source in (('graphic', GRAPHIC), ('graphic-on-dark', GRAPHIC_DARK)):
        shutil.copy(source, DST / 'graphic' / f'{name}{pathlib.Path(source).suffix}')
record_generated(DST, FOLDERS)
print(f'{len(PIECES)} pieces -> {DST} ({"svg + pdf" if HAS_FONTS else "svg only"}); office: {", ".join(office_made) or "none"}')
for n in notes:
    print('NOTE:', n)
problems += list(dict.fromkeys(TOO_LONG))
print('template problems:', '; '.join(problems) if problems else 'none')
if tight:
    print('inside the logo clear space:', '; '.join(tight))
if shutil.which('pdftoppm'):
    print('look at', CHECK / 'templates-*.png')
