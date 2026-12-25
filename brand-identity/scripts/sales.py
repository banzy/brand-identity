"""The sales kit: a one-pager, a flyer, an eight-page brochure and a filled-in sales deck.

The words come from brand.json (the "sales" key, else the website, voice and strategy texts). Where the brand has not
said something, the piece carries a marked placeholder and the build lists it: offers, figures and customer quotes are
never invented.

Every piece is one list of elements, so the editable files, the PowerPoint deck and the guide show the same layout:
  ('rect', x, y, w, h, colour, radius)          ('circle', cx, cy, r, colour)
  ('logo', x, y, w, h, variant, mode, align)    ('zone', x, y, w, h, dark, align)   the graphic element inside a box
  ('art', composition, dark)                    the graphic element as the art direction composes it
  ('text', x, y, w, h, words, pt, role, colour, align)   words fit the box: the size comes down if they must;
                                                        align 'left bottom' sits them on the foot of the box
  ('master', element)                           drawn by the PowerPoint slide master or layout, so it is not added again
  ('title' | 'subtitle', ... as text)           typed into the slide's placeholder of that name
Sizes are in mm and type in pt. Colours are names: dark, white, primary, accent, tint, grey, line, on-dark,
on-primary, ink (the brand colour where it reads on white, else dark)."""

PAGES = 8                                   # the brochure: a multiple of four, so it can be saddle stitched
SLIDE_W, SLIDE_H = 338.67, 190.5            # 16:9


MOST = {'offer': 6, 'steps': 4, 'reasons': 4, 'proof': 3}


def content(cfg, T):
    """(words, missing): every text the kit needs, and the names of those still on placeholders.
    words['left_out'] counts the entries given beyond what the layouts hold."""
    own = cfg.get('sales') or {}
    site = cfg.get('website') or {}
    voice, strategy = cfg.get('voice') or {}, cfg.get('strategy') or {}
    missing = []

    def pick(field, *others, placeholder):
        for value in (own.get(field), *others):
            if value:
                return value
        missing.append(T['sales_f_' + field])
        return placeholder

    words = {
        'headline': own.get('headline') or site.get('headline') or cfg.get('tagline') or cfg['name'],
        'lead': pick('lead', site.get('lead'), voice.get('elevator'), strategy.get('what'), placeholder=T['sales_lead_ph']),
        'problem': pick('problem', placeholder=T['sales_problem_ph']),
        'offer': pick('offer', site.get('services'),
                      placeholder=[{'title': T['sales_offer_ph'].format(n=i), 'text': T['sales_offer_text_ph']} for i in (1, 2, 3)]),
        'steps': pick('steps', placeholder=[{'title': T['sales_step_ph'].format(n=i), 'text': T['sales_step_text_ph']} for i in (1, 2, 3)]),
        'reasons': pick('reasons', strategy.get('values'), placeholder=[T['sales_reason_ph'].format(n=i) for i in (1, 2, 3)]),
        'proof': pick('proof', placeholder=[{'figure': '00', 'text': T['sales_proof_ph']}] * 3),
        'quote': pick('quotes', placeholder=[{'text': T['sales_quote_ph'], 'who': T['sales_who_ph']}])[0],
    }
    words['about'] = own.get('about') or site.get('about') or voice.get('boilerplate') or words['lead']
    words['cta'] = own.get('cta') or (site.get('cta') or {}).get('label') or T['sales_cta']
    words['left_out'] = {k: len(words[k]) - n for k, n in MOST.items() if len(words[k]) > n}
    for k, n in MOST.items():
        words[k] = words[k][:n]
    return words, missing


LEADING = {'heading': 1.15, 'body': 1.4}


def level(elements, fit, where):
    """Texts in boxes of one size are a set (cards, steps, reasons): give them all the size the longest one needs.
    fit(words, w, h, pt, role, leading, where) -> the size in pt that fits."""
    def key(el):
        return el[0], round(el[3], 2), round(el[4], 2), el[6], el[7]

    sizes = {}
    for el in elements:
        if el[0] == 'text':
            size = fit(el[5], el[3], el[4], el[6], el[7], LEADING[el[7]], where)
            sizes[key(el)] = min(size, sizes.get(key(el), size))
    return [el[:6] + (sizes[key(el)],) + el[7:] if el[0] == 'text' else el for el in elements]


def grid(n, x, y, w, h, most=3, gap=6):
    """n boxes in rows of at most `most`, filling the area."""
    cols = min(n, 2 if n == 4 and most == 3 else most)
    rows = -(-n // cols)
    bw, bh = (w - gap * (cols - 1)) / cols, (h - gap * (rows - 1)) / rows
    return [(x + (i % cols) * (bw + gap), y + (i // cols) * (bh + gap), bw, bh) for i in range(n)]


def offer_cards(items, x, y, w, h, title=14, body=11, most=3):
    out = []
    boxes = grid(len(items), x, y, w, h, most)
    if boxes and boxes[-1][1] > y:          # two rows
        title, body = title - 2, body - 1.5
        head, top, gap = title * .45, 3.5, 1
    else:
        head, top, gap = min(h * .42, title * 1.05), 5, 2
    for item, (bx, by, bw, bh) in zip(items, boxes):
        out += [('rect', bx, by, bw, 1.2, 'accent', 0),
                ('text', bx, by + top, bw, head, item.get('title', ''), title, 'heading', 'dark', 'left'),
                ('text', bx, by + top + gap + head, bw, bh - top - gap - head, item.get('text', ''), body, 'body', 'grey', 'left')]
    return out


def reason_rows(items, x, y, w, h, size=10.5, colour='dark'):
    step = h / len(items)
    out = []
    for i, reason in enumerate(items):
        r = size * .09
        out += [('circle', x + r, y + i * step + size * .22, r, 'accent'),
                ('text', x + r * 2 + 3, y + i * step, w - r * 2 - 3, step * .76, reason, size, 'body', colour, 'left')]
    return out


def figures(items, x, y, w, h, size):
    out = []
    for item, (bx, by, bw, bh) in zip(items, grid(len(items), x, y, w, h, len(items))):
        big = size * .42
        out += [('text', bx, by, bw, big, str(item.get('figure', '')), size, 'heading', 'ink', 'left'),
                ('text', bx, by + big + 4, bw, bh - big - 4, item.get('text', ''), size * .23, 'body', 'grey', 'left')]
    return out


def contact_lines(info):
    return '\n'.join(v for v in (info['web'], info['phone'], info['email']) if v)


# ---- print ------------------------------------------------------------------------------------------------------
def one_pager(c, info, T, on_primary):
    W = 210
    out = [('rect', 0, 0, W, 102, 'dark', 0),
           ('logo', 16, 14, 76, 22, 'reversed', 'brand', 'left top'),
           ('zone', 148, 12, 50, 78, True, 'right bottom'),
           ('text', 16, 42, 126, 36, c['headline'], 32, 'heading', 'on-dark', 'left bottom'),
           ('text', 16, 84, 126, 16, c['lead'], 13, 'body', 'on-dark', 'left'),
           ('text', 16, 111, 178, 7, T['h_offer'], 14, 'heading', 'ink', 'left')]
    out += offer_cards(c['offer'], 16, 121, 178, 54)
    out += [('text', 16, 183, 82, 7, T['h_why'], 14, 'heading', 'ink', 'left'),
            ('text', 110, 183, 84, 7, T['h_proof'], 14, 'heading', 'ink', 'left')]
    out += reason_rows(c['reasons'], 16, 194, 84, 48, 11)
    for i, item in enumerate(c['proof']):
        y = 193 + i * 16
        out += [('text', 110, y, 28, 12, str(item.get('figure', '')), 25, 'heading', 'ink', 'left'),
                ('text', 141, y + 1, 53, 14, item.get('text', ''), 10, 'body', 'grey', 'left')]
    out += [('rect', 0, 248, W, 49, 'primary', 0),
            ('text', 16, 256, 140, 11, c['cta'], 22, 'heading', 'on-primary', 'left'),
            ('text', 16, 271, 140, 20, contact_lines(info), 11, 'body', 'on-primary', 'left')]
    if on_primary:                          # the symbol again, when the logo has one
        out += [('logo', 168, 259, 26, 26, on_primary, 'symbol', 'right')]
    return out


def flyer_front(c, info, T, comp):
    return [('rect', 0, 0, 148, 210, 'dark', 0),
            ('logo', 12, 12, 80, 22, 'reversed', 'brand', 'left top'),
            ('text', 12, 48, 122, 52, c['headline'], 34, 'heading', 'on-dark', 'left'),
            ('text', 12, 105, 122, 8, f'{c["cta"]} · {info["web"]}', 13, 'body', 'on-dark', 'left'),
            ('art', comp, True)]


def flyer_back(c, info, T):
    out = [('rect', 0, 0, 148, 210, 'white', 0),
           ('text', 12, 14, 124, 28, c['lead'], 16, 'heading', 'dark', 'left')]
    items = c['offer']
    cols = 2 if len(items) > 4 else 1
    rows = -(-len(items) // cols)
    step, width = 110 / rows, (124 - 6 * (cols - 1)) / cols
    title, body = (15, 11.5) if cols == 1 else (12, 9.5)
    for i, item in enumerate(items):
        x, y = 12 + (i % cols) * (width + 6), 47 + (i // cols) * step
        out += [('rect', x, y, 16, 1.2, 'accent', 0),
                ('text', x, y + 3.5, width, 7, item.get('title', ''), title, 'heading', 'dark', 'left'),
                ('text', x, y + 11, width, step - 13, item.get('text', ''), body, 'body', 'grey', 'left')]
    out += [('rect', 0, 162, 148, 48, 'primary', 0),
            ('text', 12, 170, 124, 11, c['cta'], 21, 'heading', 'on-primary', 'left'),
            ('text', 12, 184, 124, 21, contact_lines(info), 11, 'body', 'on-primary', 'left')]
    return out


def brochure(c, info, T, comp):
    """Eight A4 pages in reading order."""
    def inner(n, title, ground='white'):
        return [('rect', 0, 0, 210, 297, ground, 0),
                ('text', 20, 24, 170, 8, title, 15, 'heading', 'ink' if ground == 'white' else 'dark', 'left'),
                ('text', 150, 283, 40, 5, str(n), 8, 'body', 'grey' if ground == 'white' else 'dark', 'right')]

    cover = [('rect', 0, 0, 210, 297, 'dark', 0),
             ('logo', 20, 20, 104, 40, 'reversed', 'brand', 'left top'),
             ('text', 20, 88, 170, 76, c['headline'], 44, 'heading', 'on-dark', 'left'),
             ('art', comp, True)]
    about = inner(2, T['h_about'], 'tint') + [
        ('text', 20, 46, 170, 120, c['about'], 28, 'heading', 'dark', 'left'),
        ('zone', 100, 210, 90, 64, False, 'right bottom')]
    if c['lead'] != c['about']:
        about += [('text', 20, 176, 130, 46, c['lead'], 15, 'body', 'dark', 'left')]
    problem = inner(3, T['h_problem']) + [
        ('text', 20, 46, 170, 196, c['problem'], 40, 'heading', 'dark', 'left'),
        ('rect', 20, 260, 30, 2, 'accent', 0)]
    offer = inner(4, T['h_offer'])
    items = c['offer']
    step = 228 / max(3, len(items))
    for i, item in enumerate(items):
        y = 44 + i * step
        offer += [('rect', 20, y, 170, .4, 'line', 0),
                  ('rect', 20, y, 24, 1.4, 'accent', 0),
                  ('text', 20, y + 8, 68, step - 14, item.get('title', ''), 23, 'heading', 'dark', 'left'),
                  ('text', 94, y + 9, 96, step - 14, item.get('text', ''), 15, 'body', 'grey', 'left')]
    steps = inner(5, T['h_steps'])
    step = 220 / max(3, len(c['steps']))
    for i, item in enumerate(c['steps']):
        y = 48 + i * step
        steps += [('circle', 29, y + 9, 9, 'primary'),
                  ('text', 20, y + 5.6, 18, 8, str(i + 1), 17, 'heading', 'on-primary', 'center'),
                  ('text', 48, y + 3, 140, 12, item.get('title', ''), 23, 'heading', 'dark', 'left'),
                  ('text', 48, y + 19, 132, step - 25, item.get('text', ''), 15, 'body', 'grey', 'left')]
    why = inner(6, T['h_why'], 'tint')
    step = 222 / max(3, len(c['reasons']))
    for i, reason in enumerate(c['reasons']):
        y = 48 + i * step
        why += [('rect', 20, y + 1, 2, step - 18, 'accent', 0),
                ('text', 30, y, 156, step - 14, reason, 30, 'heading', 'dark', 'left')]
    proof = inner(7, T['h_proof'])
    for i, item in enumerate(c['proof']):
        y = 46 + i * 46
        proof += [('text', 20, y, 74, 32, str(item.get('figure', '')), 64, 'heading', 'ink', 'left'),
                  ('text', 100, y + 6, 90, 34, item.get('text', ''), 16, 'body', 'grey', 'left')]
    proof += [('rect', 20, 192, 170, 78, 'tint', 3),
              ('text', 32, 204, 146, 44, f'“{c["quote"].get("text", "")}”', 22, 'heading', 'dark', 'left'),
              ('text', 32, 254, 146, 8, c['quote'].get('who', ''), 12, 'body', 'dark', 'left')]
    back = [('rect', 0, 0, 210, 297, 'dark', 0),
            ('text', 20, 50, 170, 68, c['cta'], 46, 'heading', 'on-dark', 'left bottom'),
            ('rect', 20, 128, 30, 2, 'accent', 0),
            ('text', 20, 140, 170, 34, contact_lines(info), 17, 'body', 'on-dark', 'left'),
            ('text', 20, 178, 170, 12, info['address'], 12, 'body', 'on-dark', 'left'),
            ('logo', 20, 232, 90, 36, 'reversed', 'brand', 'left bottom'),
            ('text', 20, 278, 170, 10, info['legal'], 7.5, 'body', 'on-dark', 'left')]
    return [cover, about, problem, offer, steps, why, proof, back]


# ---- the deck ---------------------------------------------------------------------------------------------------
def deck(c, info, T, corner_width):
    """[{key, layout, elements, note}]. layout is the PowerPoint layout the slide is built on; titles go in that
    layout's placeholders, so outline view and accessibility keep working."""
    W, H = SLIDE_W, SLIDE_H
    master = ('master', ('logo', W - 14 - corner_width, H - 20, corner_width, 16, 'colour', 'symbol', 'left top'))
    notes = T['sales_notes']

    def slide(key, title, elements, note):
        parts = [('rect', 0, 0, W, H, 'white', 0), master, ('rect', 20, 40, 24, 1.4, 'accent', 0),
                 ('title', 20, 15, 290, 20, title, 36, 'heading', 'dark', 'left')]
        return {'key': key, 'layout': 'title_only', 'elements': parts + elements, 'note': note}

    cover = {'key': 'cover', 'layout': 'cover', 'note': notes[0], 'elements': [
        ('rect', 0, 0, W, H, 'dark', 0),
        ('master', ('logo', 20, 16, 70, 28, 'reversed', 'brand', 'left top')),
        ('master', ('zone', W - 130, H - 112, 110, 100, True, 'right bottom')),
        ('title', 20, 56, 190, 60, c['headline'], 52, 'heading', 'on-dark', 'left bottom'),
        ('subtitle', 20, 124, 180, 44, c['lead'], 22, 'body', 'on-dark', 'left')]}
    offer = []
    one_row = len(c['offer']) <= 3
    title, body, pad, head = (25, 19, 8, 22) if one_row else (18, 13.5, 5, 8)
    for item, (bx, by, bw, bh) in zip(c['offer'], grid(len(c['offer']), 20, 56 if not one_row else 58, 298,
                                                       76 if one_row else 110, gap=8 if one_row else 5)):
        offer += [('rect', bx, by, bw, bh, 'tint', 3),
                  ('text', bx + pad, by + pad, bw - 2 * pad, head, item.get('title', ''), title, 'heading', 'dark', 'left'),
                  ('text', bx + pad, by + pad + head + 2, bw - 2 * pad, bh - head - 2 * pad - 2, item.get('text', ''), body, 'body', 'dark', 'left')]
    steps = []
    for i, (item, (bx, by, bw, bh)) in enumerate(zip(c['steps'], grid(len(c['steps']), 20, 58, 298, 104, 4, 10))):
        steps += [('circle', bx + 11, by + 11, 11, 'primary'),
                  ('text', bx, by + 6.8, 22, 9, str(i + 1), 22, 'heading', 'on-primary', 'center'),
                  ('text', bx, by + 32, bw, 24, item.get('title', ''), 25, 'heading', 'dark', 'left'),
                  ('text', bx, by + 60, bw, bh - 60, item.get('text', ''), 18, 'body', 'grey', 'left')]
    contact = {'key': 'contact', 'layout': 'blank', 'note': notes[9], 'elements': [
        ('rect', 0, 0, W, H, 'dark', 0),
        ('logo', 20, 30, 110, 46, 'reversed', 'brand', 'left top'),
        ('rect', 20, 104, 30, 2, 'accent', 0),
        ('text', 20, 116, 220, 42, contact_lines(info), 24, 'body', 'on-dark', 'left'),
        ('text', 20, 164, 240, 10, info['address'], 15, 'body', 'on-dark', 'left')]}
    return [
        cover,
        slide('problem', T['h_problem'], [('text', 20, 60, 270, 100, c['problem'], 46, 'heading', 'ink', 'left')], notes[1]),
        slide('what', T['h_what'], [('text', 20, 60, 200, 102, c['about'], 32, 'body', 'dark', 'left'),
                                    ('zone', 234, 58, 84, 90, False, 'right')], notes[2]),
        slide('offer', T['h_offer'], offer, notes[3]),
        slide('steps', T['h_steps'], steps, notes[4]),
        slide('why', T['h_why'], reason_rows(c['reasons'], 20, 60, 290, 104, 28), notes[5]),
        slide('proof', T['h_proof'], figures(c['proof'], 20, 62, 298, 100, 88), notes[6]),
        slide('quote', T['h_quote'], [('rect', 20, 56, 298, 104, 'tint', 3),
                                      ('text', 34, 70, 270, 64, f'“{c["quote"].get("text", "")}”', 36, 'heading', 'dark', 'left'),
                                      ('text', 34, 141, 270, 12, c['quote'].get('who', ''), 19, 'body', 'dark', 'left')], notes[7]),
        slide('next', T['h_next'], [('text', 20, 56, 260, 52, c['cta'], 54, 'heading', 'ink', 'left bottom'),
                                    ('text', 20, 118, 240, 44, contact_lines(info), 24, 'body', 'dark', 'left')], notes[8]),
        contact]


def write_deck(prs, slides, colour, logo_file, graphic_file, fit):
    """Add the slides to a branded presentation as native, editable text boxes, shapes and pictures.
    colour(name) -> (theme colour or None, hex); logo_file(mode, variant, w, h) -> (png, width / height);
    graphic_file(dark) -> png or None; fit(words, w, h, pt, role, leading, where) -> the size in pt that fits."""
    from pptx.util import Mm, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from PIL import Image

    def paint(target, name):
        theme, value = colour(name)
        if theme is None:
            target.rgb = RGBColor.from_string(value[1:].upper())
        else:
            target.theme_color = theme

    def shape(s, kind, x, y, w, h, name, radius=0):
        item = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else kind, Mm(x), Mm(y), Mm(w), Mm(h))
        if radius:
            item.adjustments[0] = radius / min(w, h)
        item.fill.solid()
        paint(item.fill.fore_color, name)
        item.line.fill.background()
        style = item._element.find('{http://schemas.openxmlformats.org/presentationml/2006/main}style')
        if style is not None:               # the theme's shape style brings a shadow with it
            item._element.remove(style)

    def words_into(frame, x_words, pt, role, name, align):
        frame.word_wrap = True
        frame.auto_size = None
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        frame.vertical_anchor = MSO_ANCHOR.BOTTOM if 'bottom' in align else MSO_ANCHOR.TOP
        align = align.split()[0]
        frame.text = str(x_words)
        for para in frame.paragraphs:
            para.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[align]
            para.line_spacing = Pt(round(pt * LEADING[role], 1))
            para.space_before = para.space_after = Pt(0)
            para.level = 0
            for run in para.runs:
                run.font.size = Pt(round(pt, 1))
                run.font.name = '+mj-lt' if role == 'heading' else '+mn-lt'    # follows the theme fonts
                run.font.bold = role == 'heading'
                paint(run.font.color, name)

    def bulletless(para):
        from pptx.oxml.ns import qn
        props = para._p.get_or_add_pPr()
        props.set('marL', '0')
        props.set('indent', '0')
        if props.find(qn('a:buNone')) is None:
            props.insert(sum(c.tag in (qn('a:lnSpc'), qn('a:spcBef'), qn('a:spcAft')) for c in props), props.makeelement(qn('a:buNone'), {}))

    layouts = {'cover': 0, 'title_only': 5, 'blank': 6}
    for number, data in enumerate(slides, 1):
        s = prs.slides.add_slide(prs.slide_layouts[layouts[data['layout']]])
        if data['layout'] == 'blank':
            s._element.set('showMasterSp', '0')
            s.background.fill.solid()
            paint(s.background.fill.fore_color, 'dark')
        for el in data['elements']:
            kind = el[0]
            if kind == 'rect':
                _, x, y, w, h, name, radius = el
                if (w, h) != (SLIDE_W, SLIDE_H):       # the ground belongs to the layout or the slide background
                    shape(s, MSO_SHAPE.RECTANGLE, x, y, w, h, name, radius)
            elif kind == 'circle':
                _, cx, cy, r, name = el
                shape(s, MSO_SHAPE.OVAL, cx - r, cy - r, 2 * r, 2 * r, name)
            elif kind in ('logo', 'zone'):
                if kind == 'logo':
                    _, x, y, w, h, variant, mode, align = el
                    picture, ratio = logo_file(mode, variant, w, h)
                else:
                    _, x, y, w, h, dark, align = el
                    picture = graphic_file(dark)
                    if not picture:
                        continue
                    size = Image.open(picture).size
                    ratio = size[0] / size[1]
                pw, ph = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
                ax, ay = align.split() if ' ' in align else (align, 'center')
                px = x if ax == 'left' else x + w - pw if ax == 'right' else x + (w - pw) / 2
                py = y if ay == 'top' else y + h - ph if ay == 'bottom' else y + (h - ph) / 2
                s.shapes.add_picture(str(picture), Mm(px), Mm(py), Mm(pw), Mm(ph))
            elif kind in ('text', 'title', 'subtitle'):
                _, x, y, w, h, words, pt, role, name, align = el
                size = fit(words, w, h, pt, role, LEADING[role], f'sales-deck slide {number}')
                if kind == 'text':
                    box = s.shapes.add_textbox(Mm(x), Mm(y), Mm(w + 2), Mm(h))
                else:
                    box = s.shapes.title if kind == 'title' else s.placeholders[1]
                    box.left, box.top, box.width, box.height = Mm(x), Mm(y), Mm(w + 2), Mm(h)
                words_into(box.text_frame, words, size, role, name, align)
                if kind != 'text':
                    for para in box.text_frame.paragraphs:
                        bulletless(para)
        s.notes_slide.notes_text_frame.text = data['note']
