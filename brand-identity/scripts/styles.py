"""Art direction: how the graphic element is composed with the logo.

"classic" is the layout written in build_guide.py and build_templates.py and is the default. The other
styles move and enlarge the graphic element (and, on a few pieces, the logo or a line of text) so that it
runs off the edges. The guide and the templates both read this file, so they stay the same.

A composition is (mode, x, y): the part of the piece the graphic element may use, as fractions of its size.
  band    everything below y          side    everything right of x          corner  right of x and below y
"""

STYLES = ('classic', 'bold', 'corner')

# Only the pieces listed here differ from classic. 'logo' is a box (x, y, w, h) in fractions of the piece.
COMPOSE = {
    'bold': {
        'card':      {'graphic': ('band', 0, .6), 'logo': (.08, .12, .52, .44)},
        'letterhead': {'graphic': ('band', 0, .912)},
        'envelope':  {'graphic': ('band', 0, .8)},
        'folder':    {'graphic': ('band', 0, .56)},
        'social':    {'graphic': ('band', 0, .6)},
        'banner':    {'graphic': ('side', .6, 0)},
        'link':      {'graphic': ('side', .62, 0)},
        'slide':     {'graphic': ('side', .68, 0)},
        'cover':     {'graphic': ('side', .53, 0)},
    },
    'corner': {
        'card':      {'graphic': ('corner', .58, .5), 'logo': (.08, .12, .5, .46)},
        'letterhead': {'graphic': ('corner', .74, .84)},
        'envelope':  {'graphic': ('corner', .8, .6)},
        'folder':    {'graphic': ('corner', .38, .56)},
        'social':    {'graphic': ('corner', .46, .6)},
        'banner':    {'graphic': ('corner', .68, .2)},
        'link':      {'graphic': ('corner', .62, .4)},
        'slide':     {'graphic': ('corner', .68, .4)},
        'cover':     {'graphic': ('corner', .55, .4)},
    },
}

# Campaign formats (poster, story, billboard) are new, so classic composes them too.
KEY = {'poster': {'graphic': ('band', 0, .58)}, 'story': {'graphic': ('band', 0, .6)}, 'billboard': {'graphic': ('side', .6, 0)}}
COMPOSE['bold'].update(KEY)
COMPOSE['corner'].update({'poster': {'graphic': ('corner', .3, .56)}, 'story': {'graphic': ('corner', .3, .6)},
                          'billboard': {'graphic': ('corner', .62, .25)}})


def campaign(cfg, piece):
    return composition(cfg, piece) or KEY[piece]


def name_of(cfg):
    style = cfg.get('art_direction', 'classic')
    if style not in STYLES:
        raise SystemExit(f'ERROR: unknown art_direction {style!r}; choose from {", ".join(STYLES)}')
    return style


def composition(cfg, piece):
    """The composition of one piece, or None when the classic layout applies (also when there is no graphic)."""
    if not cfg.get('graphic'):
        return None
    return COMPOSE.get(name_of(cfg), {}).get(piece)


def place_graphic(comp, W, H, aspect, avoid=(), bleed=0):
    """The graphic element's rectangle (x, y, w, h) in the piece's units. It starts at the composition's inner
    edge, moves further out past anything in `avoid` (rectangles already grown by their clear space), and runs off
    the outer edges. None when less than a sliver of room is left."""
    mode, fx, fy = comp['graphic']
    x0, y0 = fx * W, fy * H
    for ax, ay, aw, ah in avoid:
        if ax + aw <= x0 or ay + ah <= y0:
            continue
        if mode == 'band':
            y0 = ay + ah
        elif mode == 'side':
            x0 = ax + aw
        elif ay + ah - y0 < ax + aw - x0:     # corner: give way on the side that costs less
            y0 = ay + ah
        else:
            x0 = ax + aw
    rw, rh = W - x0 + bleed, H - y0 + bleed            # the room, out to the bleed
    if mode != 'corner':
        if mode == 'band':
            rw += bleed
        else:
            rh += bleed
    if rw < .08 * W or rh < .05 * H:
        return None
    rx = x0 if mode != 'band' else -bleed
    ry = y0 if mode != 'side' else -bleed
    # large enough to cover the room, but never so large that less than 40% of its width or height shows. In a thin
    # band (a letterhead foot) a single motif must show most of itself to be read, while a wide pattern may show less
    visible = .4
    if mode == 'band' and rh < .15 * H:
        visible = .7 if aspect < 1.5 else .25
    h = max(rh, rw / aspect) * (1.15 if mode == 'corner' else 1)
    h = min(h, rh / visible, rw / (.4 * aspect))
    w = h * aspect

    def start(origin, room, size, pinned):
        if pinned:       # this side starts at the inner edge and leaves the piece
            return origin if size >= room else origin + room - size * .9
        return origin + (room - size) / 2 if size >= room else origin + room - size * .92

    return (start(rx, rw, w, mode != 'band'), start(ry, rh, h, mode != 'side'), w, h)
