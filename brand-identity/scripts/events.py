"""The event kit: what a business takes to a fair, a market or a talk.

A roll-up banner, a backdrop for photographs, a table cover, a lanyard, a visitor badge and a certificate. Layouts are
lists of elements in the forms sales.py describes; sizes in mm, type in pt. The words are the brand's own; names,
dates and reasons are marked placeholders, and no event or offer is invented. Stand and print suppliers differ by a few
centimetres: their template wins."""

ROLLUP = (850, 2000)         # what shows; the base swallows more below
ROLLUP_BASE = 250
BACKDROP = (2250, 2250)
TABLE = (1800, 750)
LANYARD = (900, 20)
BADGE = (105, 148)           # A6, in a holder on the lanyard
CERTIFICATE = (297, 210)


def rollup(headline, offers, web, base=ROLLUP_BASE):
    """offers: up to three the brand really has, or none. Everything to be read sits well above the base."""
    w, h = ROLLUP[0], ROLLUP[1] + base
    out = [('rect', 0, 0, w, h, 'dark', 0),
           ('logo', 75, 120, 700, 260, 'reversed', 'brand', 'left top'),
           ('text', 75, 470, 700, 400, headline, 300, 'heading', 'on-dark', 'left')]
    y = 900
    for offer in offers[:3]:
        out += [('text', 75, y, 700, 70, offer['title'], 130, 'heading', 'on-dark', 'left'),
                ('text', 75, y + 75, 700, 90, offer.get('text', ''), 80, 'body', 'on-dark', 'left')]
        y += 195
    y = 1550 if offers else 960
    out += [('text', 75, y, 700, 60, web, 120, 'heading', 'on-dark', 'left'),
            ('art', {'graphic': ('band', 0, round((y + 130) / h, 3))}, True)]
    return out


def backdrop(logo_width, logo_height):
    """The logo stepped across the wall, every other row moved half a step, none cut by an edge."""
    w, h = BACKDROP
    out = [('rect', 0, 0, w, h, 'white', 0)]
    step_x, step_y = w / 4, h / 7
    for row in range(7):
        count = 4 if row % 2 == 0 else 3
        for i in range(count):
            cx = step_x * (i + .5 + (4 - count) / 2)
            out.append(('logo', round(cx - logo_width / 2, 1), round(step_y * (row + .5) - logo_height / 2, 1),
                        logo_width, logo_height, 'colour', 'brand', 'center'))
    return out


def table_cover(web):
    w, h = TABLE
    return [('rect', 0, 0, w, h, 'dark', 0),
            ('logo', 450, 170, 900, 320, 'reversed', 'brand', 'center'),
            ('text', 300, 580, 1200, 70, web, 130, 'heading', 'on-dark', 'center'),
            ('rect', 0, h - 40, w, 40, 'primary', 0)]


def lanyard(logo_width, mode='brand'):
    """The logo repeated along the strap; its two ends are sewn into the clip."""
    w, h = LANYARD
    out = [('rect', 0, 0, w, h, 'dark', 0)]
    step = logo_width + max(30, min(60, logo_width * .6))
    count = int((w - 40) // step)
    left = (w - count * step + step - logo_width) / 2
    for i in range(count):
        out.append(('logo', round(left + i * step, 1), 4, logo_width, h - 8, 'reversed', mode, 'center'))
    return out


def graphic_on_white(shape, zone, composition):
    """A pattern runs off the edge; one compact shape is shown whole, or a crop can read as another letter.
    shape: the graphic element's width over its height."""
    return ('zone', *zone, False, 'right bottom') if shape and shape < 1.5 else ('art', {'graphic': composition}, False)


def badge(name, role, shape=2):
    w, h = BADGE
    return [('rect', 0, 0, w, h, 'white', 0),
            ('rect', 0, 0, w, 48, 'dark', 0),          # the top 14 mm stay empty for the slot
            ('logo', 14, 18, w - 28, 21, 'reversed', 'brand', 'center'),
            ('text', 8, 60, w - 16, 20, name, 30, 'heading', 'dark', 'center'),
            ('text', 8, 83, w - 16, 10, role, 15, 'body', 'grey', 'center'),
            graphic_on_white(shape, (12, 100, w - 24, 40), ('band', 0, .71))]


def certificate(T, name, shape=2):
    w, h = CERTIFICATE
    return [('rect', 0, 0, w, h, 'white', 0),
            ('rect', 0, 0, 12, h, 'primary', 0),
            ('logo', 32, 22, 80, 28, 'colour', 'brand', 'left top'),
            ('text', 32, 68, 170, 22, T['events_certificate'], 48, 'heading', 'dark', 'left'),
            ('text', 32, 94, 170, 8, T['events_awarded'], 12, 'body', 'grey', 'left'),
            ('text', 32, 106, 190, 18, name, 30, 'heading', 'ink', 'left'),
            ('text', 32, 130, 170, 18, T['events_reason'], 13, 'body', 'dark', 'left'),
            ('rect', 32, 176, 70, .4, 'grey', 0),
            ('text', 32, 179, 70, 7, T['events_date'], 9, 'body', 'grey', 'left'),
            ('rect', 122, 176, 70, .4, 'grey', 0),
            ('text', 122, 179, 70, 7, T['events_signature'], 9, 'body', 'grey', 'left'),
            graphic_on_white(shape, (205, 80, 76, 112), ('side', .72, 0))]
