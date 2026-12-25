"""Brand architecture: how the brand sits next to its sub-brands and its partners.

Two models. "monolithic": each sub-brand is the master logo, a divider and its name. "endorsed": each has its own name
(or its own logo) large, with "by" and the master logo small under it. Partner lockups put the partner beside the
master at equal height. Sub-brands and partners come only from "architecture" in brand.json: none is ever invented.

A lockup is (width, height, elements), measured in hundredths of the master logo's height:
  ('logo', x, y, w, h)            the master logo
  ('rule', x, y, w, h)            the divider
  ('words', x, baseline, words, size)     the sub-brand's name
  ('by', x, baseline, words, size)        the endorsement's "by"
  ('own', x, y, w, h)             the sub-brand's own logo
  ('partner', x, y, w, h)         the partner's logo, or the box it goes in
"""
import re
import xml.etree.ElementTree as ET

MODELS = ('monolithic', 'endorsed')
H = 100                 # the master logo's height
RULE = 1.6
PLACEHOLDER = 2.4       # width over height of the box kept for a partner logo not supplied yet
DESCENT = .28           # room under a baseline for the tails of g, p and y, as a share of the type size


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'brand'


def settings(cfg):
    own = cfg.get('architecture') or {}
    model = own.get('model', 'monolithic')
    if model not in MODELS:
        raise SystemExit(f'ERROR: unknown architecture model {model!r}; choose from {", ".join(MODELS)}')
    master = cfg['name']
    out = {'model': model, 'brands': [], 'partners': []}
    for key in ('brands', 'partners'):
        for entry in own.get(key, []):
            entry = {'name': entry} if isinstance(entry, str) else dict(entry)
            name = str(entry.get('name', '')).strip()
            if not name:
                raise SystemExit(f'ERROR: an entry in architecture.{key} has no name')
            entry.update(name=name, slug=slug(name))
            if key == 'brands':       # beside the master logo "Marea Market" is just "Market"
                rest = name[len(master):].strip(' -·|') if name.lower().startswith(master.lower() + ' ') else ''
                entry['short'] = entry.get('short') or rest or name
            if any(e['slug'] == entry['slug'] for e in out[key]):
                raise SystemExit(f'ERROR: two entries in architecture.{key} are called {name!r}')
            out[key].append(entry)
    return out


def cap_height(aspect, symbol):
    """Capital height of a name set beside or under the logo, as a share of the logo's height: close to the
    lettering the logo already has."""
    if not symbol:                      # the logo is a name: its height is mostly that lettering
        return .62
    return .42 if aspect >= 2.2 else .3


def horizontal(words, aspect, symbol, gap, measure, capk, base=None):
    """Master logo | name. measure(words, size) -> width; capk: the font's capital height per unit of size; base:
    where the logo's own lettering sits, as a share of its height, so the name shares that line."""
    lw = aspect * H
    cap = cap_height(aspect, symbol) * H
    size = cap / capk
    rule = lw + gap
    x = rule + RULE + gap
    line = min(max(base * H, cap), H) if base else (H + cap) / 2
    return (x + measure(words, size), max(H, line + size * DESCENT),
            [('logo', 0, 0, lw, H), ('rule', rule, 0, RULE, H), ('words', x, line, words, size)])


def stacked(words, aspect, symbol, gap, measure, capk):
    """Master logo over the name, centred."""
    lw = aspect * H
    size = cap_height(aspect, symbol) * H / capk * (1 if symbol else .8)     # under a bare name, clearly smaller than it
    widest = max(lw * 1.3, H * 2)
    if measure(words, size) > widest:           # a long name is set a little smaller, never under 70 %
        size *= max(.7, widest / measure(words, size))
    tw = measure(words, size)
    w = max(lw, tw)
    base = H + max(gap * .6, H * .3) + size * capk
    return (w, base + size * DESCENT, [('logo', (w - lw) / 2, 0, lw, H), ('words', (w - tw) / 2, base, words, size)])


def endorsed(words, by, aspect, symbol, measure, capk, own=None, by_measure=None, base=None):
    """The sub-brand large, "by <master>" small under it. own: its own logo's width over height."""
    small = H * .55
    size = H / capk
    if own:
        top, tw = [('own', 0, 0, own * H * 1.3, H * 1.3)], own * H * 1.3
        row = H * 1.3 + H * .3
    else:
        top, tw = [('words', 0, H, words, size)], measure(words, size)
        row = H + size * .25 + H * .2               # clear of the descenders
    by_size = small * cap_height(aspect, symbol) / capk
    x = (by_measure or measure)(by, by_size) + small * .3
    line = row + (base * small if base else (small + by_size * capk) / 2)
    return (max(tw, x + aspect * small), max(row + small, line + by_size * DESCENT),
            top + [('by', 0, line, by, by_size), ('logo', x, row, aspect * small, small)])


def partner(aspect, gap, partner_aspect=None, symbol=True):
    """Master logo | partner, both centred on one line and about the same size."""
    lw = aspect * H
    pa = partner_aspect or PLACEHOLDER
    tall = H if symbol else H * 1.5     # beside a bare name, a partner's mark needs more than the letters' height
    widest = max(lw, H * 1.6)
    pw = min(pa * tall, widest)         # a very wide partner logo gets no more room than the master
    ph = pw / pa
    rule = lw + gap
    x = rule + RULE + gap
    return (x + pw, tall, [('logo', 0, (tall - H) / 2, lw, H), ('rule', rule, 0, RULE, tall), ('partner', x, (tall - ph) / 2, pw, ph)])


def lockups(brand, model, aspect, symbol, gap, measure, capk, by='by', own=None, by_measure=None, base=None):
    """{kind: lockup} for one sub-brand. A sub-brand with its own logo is always endorsed."""
    if own or model == 'endorsed':
        return {'endorsed': endorsed(brand['name'], by, aspect, symbol, measure, capk, own, by_measure, base)}
    return {'horizontal': horizontal(brand['short'], aspect, symbol, gap, measure, capk, base),
            'stacked': stacked(brand['short'], aspect, symbol, gap, measure, capk)}


def nest(svg_text, box, x, y, w, h, prefix=''):
    """An SVG placed inside another as it is, so that its masks and gradients survive. box: the part of it to show.
    prefix: keeps a second logo's ids and classes from colliding with the first one's."""
    root = ET.fromstring(svg_text)
    if box:
        root.set('viewBox', ' '.join(f'{v:.3f}' for v in box))
    for key, value in (('x', x), ('y', y), ('width', w), ('height', h)):
        root.set(key, f'{value:.2f}')
    out = ET.tostring(root, encoding='unicode')
    if not prefix:
        return out
    out = re.sub(r'(\sid="|url\(#|href="#)', lambda m: m.group(1) + prefix, out)
    out = re.sub(r'\sclass="([^"]*)"', lambda m: ' class="' + ' '.join(prefix + c for c in m.group(1).split()) + '"', out)
    return re.sub(r'(<(?:\w+:)?style[^>]*>)(.*?)(</(?:\w+:)?style>)',
                  lambda m: m.group(1) + re.sub(r'([.#])(?=[A-Za-z_])(?=[^{}]*\{)', lambda s: s.group(1) + prefix, m.group(2)) + m.group(3),
                  out, flags=re.S)


def min_width(lockup, least):
    """The narrowest a lockup may be printed or shown, when the master logo may not be narrower than least."""
    w, _, parts = lockup
    logo_w = next(el[3] for el in parts if el[0] == 'logo')
    return least * w / logo_w if least else 0
