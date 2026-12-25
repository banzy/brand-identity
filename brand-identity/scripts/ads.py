"""Digital ads: one message, set for each standard size.

An ad says one thing: the logo, a headline and a button, with the graphic element where there is room. The words are
the brand's own ("ads" in brand.json, else the tagline and the website's button); an ad never carries a placeholder,
a price or a claim nobody gave.

Each size is one list of elements, as in sales.py, plus:
  ('button', x, y, w, h, words, px, fill, ink)     a button with its words centred
Sizes are in px."""

# display: the sizes ad networks take as uploaded banners (each file at most 150 KB); social: feed, story and link ads
DISPLAY = [(300, 250), (336, 280), (728, 90), (970, 90), (970, 250), (160, 600), (300, 600), (320, 50), (320, 100)]
SOCIAL = [(1080, 1080), (1080, 1350), (1080, 1920), (1200, 628)]
MOST_BYTES = 150_000
STORY_TOP, STORY_FOOT, STORY_SIDE = .14, .35, .06      # covered by the app's own buttons and captions


def content(cfg, T):
    own, site, voice = cfg.get('ads') or {}, cfg.get('website') or {}, cfg.get('voice') or {}
    headline = own.get('headline') or cfg.get('tagline') or cfg['name']
    return {'headline': headline,
            'short': own.get('short') or headline,                        # for the smallest banners
            'line': own.get('line') or voice.get('elevator') or '',       # large sizes only, when there is one
            'cta': own.get('cta') or (site.get('cta') or {}).get('label') or T['sales_cta']}


def button_width(words, px, measure):
    return round(measure(words, px) + 2.0 * px)


def layout(w, h, c, measure, button, symbol, graphic, least=0):
    """The elements of one size. measure(words, px) -> width; button = (fill, ink); symbol: the logo has one;
    least: the logo's minimum width in px when it has no symbol to stand for it; graphic: the graphic element's width
    divided by its height, or 0 without one."""
    fill, ink = button
    out = [('rect', 0, 0, w, h, 'dark', 0)]
    if h <= 100:
        return out + strip(w, h, c, measure, fill, ink, symbol, least)

    if w / h >= 1.4:                                                      # wide: words left, graphic right
        m = round(h * .1)
        lh = round(h * .17)
        px = max(12, round(h * .065))
        bw, bh = button_width(c['cta'], px, measure), round(px * 2.5)
        col = round(w * .56) - m
        gap = round(h * .04)
        out += [('logo', m, m, max(round(col * (.6 if symbol else .52)), least), lh, 'reversed', 'brand', 'left top'),
                ('text', m, m + lh + gap, col, h - 2 * m - lh - bh - 2 * gap,         # all the room between logo and button
                 c['headline'], round(h * .15), 'heading', 'on-dark', 'left middle'),
                ('button', m, h - m - bh, bw, bh, c['cta'], px, fill, ink)]
        if graphic:
            out += [('art', {'graphic': ('side', .6, 0)}, True)]
        return out

    story = h / w >= 1.7 and w >= 1000
    narrow = w < 200
    side = round(w * STORY_SIDE) if story else 8 if narrow else round(min(w, h) * .075)
    top = round(h * STORY_TOP) if story else max(side, 12)
    bottom = h - (round(h * STORY_FOOT) if story else side)               # nothing to read below this
    width = w - 2 * side
    tall = h / w >= 1.7
    lh = round(min(h * .12, w * .18))
    lw = width if narrow else max(round(width * .72), least)
    px = max(12, round(min(w, h) * (.07 if w < 400 else .045)))
    bw, bh = min(button_width(c['cta'], px, measure), width), round(px * 2.5)
    head_px = round(min(w * (.12 if narrow else .13 if tall else .095), h * .1))
    gap = max(10, round(side * .5), round(head_px * .6))         # room for the descenders over the button
    y = top + lh + max(side, round(h * .04))
    line_px = round(min(w, h) * .038)
    line_h = round(line_px * 1.4 * 3) if c['line'] and line_px >= 12 else 0
    most = round(h * (.26 if tall else .3))
    room = bottom - y - bh - gap - (line_h + gap if line_h else 0)
    if line_h and room < head_px * 2.4:                                   # no room for both: the headline stays
        line_h, room = 0, bottom - y - bh - gap
    head_h = min(most, room)
    out += [('logo', side, top, lw, lh, 'reversed', 'brand', 'left top'),
            ('text', side, y, width, head_h, c['headline'], head_px, 'heading', 'on-dark', 'left bottom')]
    y += head_h + gap
    if line_h:
        out += [('text', side, y, width, line_h, c['line'], line_px, 'body', 'on-dark', 'left')]
        y += line_h + gap
    out += [('button', side, y, bw, bh, c['cta'], px, fill, ink)]
    below = y + bh + max(side, round(h * .04))
    if graphic:
        beside = side + bw + gap
        if graphic < 1.5 and below > h * .75:          # one shape in a shallow foot would be a sliver: show it whole
            if w - side - beside > bh:
                out += [('zone', beside, y, w - side - beside, h - side - y, True, 'right bottom')]
        elif below < h * .9:
            out += [('art', {'graphic': ('band', 0, round(max(below / h, .62), 3))}, True)]
    return out


def strip(w, h, c, measure, fill, ink, symbol, least):
    """The low banners: 728 x 90, 320 x 100 and 320 x 50."""
    m = max(8, round(h * .14))
    px = max(11, round(h * (.2 if h < 60 else .16)))
    bw, bh = min(button_width(c['cta'], px, measure), round(w * .4)), max(24, round(px * 2.3))
    if w >= 600:                                                          # one row: logo, headline, button
        lw = max(round(w * .27), least)
        x = m + lw + 2 * m
        return [('logo', m, m, lw, h - 2 * m, 'reversed', 'brand', 'left'),
                ('text', x, m, w - x - bw - 3 * m, h - 2 * m, c['headline'], round(h * .28), 'heading', 'on-dark', 'left middle'),
                ('button', w - m - bw, round((h - bh) / 2), bw, bh, c['cta'], px, fill, ink)]
    if not symbol:                                                        # the name needs its width
        lw = max(round(w * .44), least)
        if h < 80:                                                        # 320 x 50: the name and the button
            return [('logo', m, m, lw, h - 2 * m, 'reversed', 'brand', 'left'),
                    ('button', w - m - bw, round((h - bh) / 2), bw, bh, c['cta'], px, fill, ink)]
        return [('logo', m, m, lw, round(h * .3), 'reversed', 'brand', 'left top'),
                ('text', m, round(h * .5), w - bw - 3 * m, h - round(h * .5) - 4, c['short'], 15, 'heading', 'on-dark', 'left middle'),
                ('button', w - m - bw, h - m - bh, bw, bh, c['cta'], px, fill, ink)]
    if h >= 80:                                                           # 320 x 100: symbol, words over button
        lw = round(h * .5)
        x = m + lw + m
        return [('logo', m, m, lw, h - 2 * m, 'reversed', 'symbol', 'center'),
                ('text', x, m - 4, w - x - m, h - 2 * m - bh, c['headline'], 17, 'heading', 'on-dark', 'left middle'),
                ('button', x, h - m - bh, bw, bh, c['cta'], px, fill, ink)]
    lw = h - 2 * m
    x = m + lw + m
    return [('logo', m, m, lw, h - 2 * m, 'reversed', 'symbol', 'left'),
            ('text', x, 4, w - x - bw - 2 * m, h - 8, c['short'], 14, 'heading', 'on-dark', 'left middle'),
            ('button', w - m - bw, round((h - bh) / 2), bw, bh, c['cta'], px, fill, ink)]
