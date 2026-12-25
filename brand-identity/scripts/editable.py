"""Editable artwork: one description of a piece, written as a layered SVG and as a print PDF.

Both files are built for people who will open and change them (Illustrator, Affinity, Inkscape, Figma,
InDesign, Acrobat), so they hold only what those programs edit well:
- live text, one text object per line, in the brand's fonts (installed by the user from the package);
- logos and the graphic element as plain filled paths in page coordinates: no nested <svg>, no <image>,
  no clipping masks, no transforms left on the paths;
- named layers in the SVG (Background, Graphic, Logo, Text); Illustrator shows them as named groups.
The PDF adds what a printer needs: real page size, 3 mm bleed, TrimBox/BleedBox and crop marks, fonts embedded.

Only fontTools is needed (pip install fonttools)."""
import io, math, pathlib, re, zlib
import xml.etree.ElementTree as ET
from fontTools.ttLib import TTFont
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

PT = 72 / 25.4                      # points per mm
SVGNS = 'http://www.w3.org/2000/svg'
INK = 'http://www.inkscape.org/namespaces/inkscape'
LAYERS = ('Background', 'Graphic', 'Logo', 'Text', 'Cut line')


def esc(s):
    return (str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;'))


def hexrgb(c):
    c = c.strip().lower()
    if re.fullmatch(r'#[0-9a-f]{3}', c):
        c = '#' + ''.join(x * 2 for x in c[1:])
    named = {'white': '#ffffff', 'black': '#000000'}
    c = named.get(c, c)
    if not re.fullmatch(r'#[0-9a-f]{6}', c):
        return None
    return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))


# ---- reading simple SVG art (logo files, graphic element) into paths ------------------------------
def _matrix(t):
    m = [1, 0, 0, 1, 0, 0]
    for name, args in re.findall(r'(\w+)\s*\(([^)]*)\)', t or ''):
        a = [float(v) for v in re.split(r'[\s,]+', args.strip()) if v]
        if name == 'matrix':
            n = a
        elif name == 'translate':
            n = [1, 0, 0, 1, a[0], a[1] if len(a) > 1 else 0]
        elif name == 'scale':
            n = [a[0], 0, 0, a[1] if len(a) > 1 else a[0], 0, 0]
        elif name == 'rotate':
            r = math.radians(a[0])
            n = [math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0]
            if len(a) == 3:
                m = _mul(m, [1, 0, 0, 1, a[1], a[2]])
                m = _mul(m, n)
                n = [1, 0, 0, 1, -a[1], -a[2]]
        elif name == 'skewX':
            n = [1, 0, math.tan(math.radians(a[0])), 1, 0, 0]
        elif name == 'skewY':
            n = [1, math.tan(math.radians(a[0])), 0, 1, 0, 0]
        else:
            continue
        m = _mul(m, n)
    return m


def _mul(a, b):
    return [a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1], a[0] * b[2] + a[2] * b[3],
            a[1] * b[2] + a[3] * b[3], a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5]]


def _ap(m, x, y):
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


STYLE_KEYS = ('fill', 'stroke', 'stroke-width', 'fill-rule', 'opacity', 'fill-opacity', 'stroke-opacity',
              'stroke-linejoin', 'stroke-linecap', 'display', 'visibility')


class Art:
    """Paths of an SVG file in its own user units, with the style each one is painted with."""

    def __init__(self, path):
        root = ET.parse(path).getroot()
        vb = root.get('viewBox')
        self.vb = [float(v) for v in re.split(r'[\s,]+', vb.strip())] if vb else [0, 0, float(root.get('width')), float(root.get('height'))]
        self.css = {}
        for st in root.iter(f'{{{SVGNS}}}style'):
            for sel, body in re.findall(r'([^{}]+)\{([^}]*)\}', st.text or ''):
                props = dict((k.strip(), v.strip()) for k, v in (d.split(':', 1) for d in body.split(';') if ':' in d))
                for s in sel.split(','):
                    self.css.setdefault(s.strip(), {}).update(props)
        self.prims, self.unsupported = [], set()
        self._walk(root, [1, 0, 0, 1, 0, 0], {'fill': '#000000', 'stroke': 'none', 'opacity': '1'})

    def _style(self, el, tag, inh):
        st = dict(inh)
        st['opacity'] = '1'          # opacity does not inherit; it multiplies
        for k in STYLE_KEYS:
            if el.get(k) is not None:
                st[k] = el.get(k)
        for sel in [tag] + ['.' + c for c in (el.get('class') or '').split()] + (['#' + el.get('id')] if el.get('id') else []):
            st.update({k: v for k, v in self.css.get(sel, {}).items() if k in STYLE_KEYS})
        for d in (el.get('style') or '').split(';'):
            if ':' in d:
                k, v = (x.strip() for x in d.split(':', 1))
                if k in STYLE_KEYS:
                    st[k] = v
        st['_alpha'] = float(inh.get('_alpha', 1)) * float(st.get('opacity', 1))
        return st

    def _walk(self, el, m, inh):
        for ch in el:
            tag = ch.tag.split('}')[-1]
            if tag in ('defs', 'title', 'desc', 'metadata', 'style', 'clipPath', 'mask', 'symbol', 'pattern', 'linearGradient', 'radialGradient'):
                continue
            st = self._style(ch, tag, inh)
            if st.get('display') == 'none' or st.get('visibility') == 'hidden':
                continue
            for attr in ('mask', 'clip-path', 'filter'):
                if ch.get(attr) or attr in (ch.get('style') or ''):
                    self.unsupported.add(attr)
            mm = _mul(m, _matrix(ch.get('transform')))
            if tag in ('g', 'a', 'switch'):
                self._walk(ch, mm, st)
                continue
            segs = self._segs(ch, tag)
            if segs is None:
                if tag not in ('svg',):
                    self.unsupported.add(tag)
                continue
            segs = [(op, [_ap(mm, x, y) for x, y in pts]) for op, pts in segs]
            scale = math.sqrt(abs(mm[0] * mm[3] - mm[1] * mm[2]))
            if any(str(st.get(k, '')).startswith('url(') for k in ('fill', 'stroke')):
                self.unsupported.add('gradient')
            self.prims.append({'segs': segs, 'fill': st.get('fill', '#000000'), 'stroke': st.get('stroke', 'none'),
                               'sw': float(re.sub(r'[a-z]+$', '', str(st.get('stroke-width', 1)))) * scale,
                               'evenodd': st.get('fill-rule') == 'evenodd', 'alpha': st['_alpha'],
                               'fo': float(st.get('fill-opacity', 1)), 'so': float(st.get('stroke-opacity', 1)),
                               'join': st.get('stroke-linejoin', 'miter'), 'cap': st.get('stroke-linecap', 'butt'),
                               'open': tag in ('polyline', 'line')})

    @staticmethod
    def _segs(el, tag):
        f = lambda k, d=0: float(re.sub(r'[a-z%]+$', '', el.get(k, str(d))) or d)
        if tag == 'path':
            pen = RecordingPen()
            parse_path(el.get('d', ''), pen)
            out, cur = [], (0, 0)
            for op, pts in pen.value:
                if op == 'moveTo':
                    out.append(('M', [pts[0]]))
                    cur = pts[0]
                elif op == 'lineTo':
                    out.append(('L', [pts[0]]))
                    cur = pts[0]
                elif op == 'curveTo':
                    out.append(('C', list(pts)))
                    cur = pts[-1]
                elif op == 'qCurveTo':
                    q, e = pts[0], pts[-1]
                    out.append(('C', [(cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1])),
                                      (e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1])), e]))
                    cur = e
                elif op == 'closePath':
                    out.append(('Z', []))
            return out
        if tag == 'rect':
            x, y, w, h = f('x'), f('y'), f('width'), f('height')
            rx = f('rx', f('ry', 0)) if (el.get('rx') or el.get('ry')) else 0
            ry = f('ry', rx) if el.get('ry') else rx
            if not rx:
                return [('M', [(x, y)]), ('L', [(x + w, y)]), ('L', [(x + w, y + h)]), ('L', [(x, y + h)]), ('Z', [])]
            return _round_rect(x, y, w, h, min(rx, w / 2), min(ry, h / 2))
        if tag in ('circle', 'ellipse'):
            cx, cy = f('cx'), f('cy')
            rx = f('r') if tag == 'circle' else f('rx')
            ry = f('r') if tag == 'circle' else f('ry')
            return _ellipse(cx, cy, rx, ry)
        if tag in ('polygon', 'polyline'):
            v = [float(n) for n in re.split(r'[\s,]+', el.get('points', '').strip()) if n]
            pts = list(zip(v[::2], v[1::2]))
            return [('M', [pts[0]])] + [('L', [p]) for p in pts[1:]] + ([('Z', [])] if tag == 'polygon' else [])
        if tag == 'line':
            return [('M', [(f('x1'), f('y1'))]), ('L', [(f('x2'), f('y2'))])]
        return None


K = 0.5523


def _ellipse(cx, cy, rx, ry):
    return [('M', [(cx + rx, cy)]),
            ('C', [(cx + rx, cy + K * ry), (cx + K * rx, cy + ry), (cx, cy + ry)]),
            ('C', [(cx - K * rx, cy + ry), (cx - rx, cy + K * ry), (cx - rx, cy)]),
            ('C', [(cx - rx, cy - K * ry), (cx - K * rx, cy - ry), (cx, cy - ry)]),
            ('C', [(cx + K * rx, cy - ry), (cx + rx, cy - K * ry), (cx + rx, cy)]), ('Z', [])]


def _round_rect(x, y, w, h, rx, ry):
    a, b = K * rx, K * ry
    return [('M', [(x + rx, y)]), ('L', [(x + w - rx, y)]), ('C', [(x + w - rx + a, y), (x + w, y + ry - b), (x + w, y + ry)]),
            ('L', [(x + w, y + h - ry)]), ('C', [(x + w, y + h - ry + b), (x + w - rx + a, y + h), (x + w - rx, y + h)]),
            ('L', [(x + rx, y + h)]), ('C', [(x + rx - a, y + h), (x, y + h - ry + b), (x, y + h - ry)]),
            ('L', [(x, y + ry)]), ('C', [(x, y + ry - b), (x + rx - a, y), (x + rx, y)]), ('Z', [])]


# ---- fonts -----------------------------------------------------------------------------------------
class Font:
    def __init__(self, path, family, weight):
        self.path, self.family, self.weight = path, family, str(weight)
        self.tt = TTFont(path)
        self.data = pathlib.Path(path).read_bytes()
        self.cmap = self.tt.getBestCmap()
        self.upem = self.tt['head'].unitsPerEm
        self.hmtx = self.tt['hmtx']
        self.order = self.tt.getGlyphOrder()
        self._idx = {g: i for i, g in enumerate(self.order)}
        os2 = self.tt['OS/2'] if 'OS/2' in self.tt else None
        self.asc = (os2.sTypoAscender if os2 else self.tt['hhea'].ascent) / self.upem
        self.cap = (getattr(os2, 'sCapHeight', 0) or 0) / self.upem or self.asc * .9
        if os2:
            self.weight = str(os2.usWeightClass)
        self.cff = 'CFF ' in self.tt
        name = self.tt['name']
        self.ps = (name.getDebugName(6) or re.sub(r'\W', '', family)).replace(' ', '')
        self.missing = set()

    def gids(self, text):
        out = []
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                self.missing.add(ch)
                out.append(0)
            else:
                out.append(self._idx[g])
        return out

    def adv(self, text):
        return sum(self.hmtx[self.cmap.get(ord(c), '.notdef')][0] for c in text) / self.upem

    def width(self, text, size, tracking=0):
        return self.adv(text) * size + max(0, len(text) - 1) * tracking * size / 1000

    # ---- words as paths, for logo files: those must not depend on the font -----------------------------
    def _names(self, text):
        return [self.cmap.get(ord(c), '.notdef') for c in text]

    def kern(self, left, right):
        """Kerning between two glyphs, in font units: the pair lookups of the font's "kern" feature."""
        if not hasattr(self, '_kerning'):
            self._kerning = []
            table = self.tt['GPOS'].table if 'GPOS' in self.tt else None
            if table and table.FeatureList and table.LookupList:
                wanted = sorted({i for r in table.FeatureList.FeatureRecord if r.FeatureTag == 'kern' for i in r.Feature.LookupListIndex})
                for i in wanted:
                    subs = [getattr(s, 'ExtSubTable', s) for s in table.LookupList.Lookup[i].SubTable]
                    self._kerning.append([s for s in subs if type(s).__name__ == 'PairPos'])
        total = 0
        for lookup in self._kerning:
            for sub in lookup:                      # the first subtable that knows the pair decides
                glyphs = sub.Coverage.glyphs
                if left not in glyphs:
                    continue
                if sub.Format == 1:
                    record = next((r for r in sub.PairSet[glyphs.index(left)].PairValueRecord if r.SecondGlyph == right), None)
                    if record is None:
                        continue
                    value = record.Value1
                else:
                    value = sub.Class1Record[sub.ClassDef1.classDefs.get(left, 0)].Class2Record[sub.ClassDef2.classDefs.get(right, 0)].Value1
                total += getattr(value, 'XAdvance', 0) or 0
                break
        return total

    def set_width(self, text, size):
        """The width of the words as outline() sets them."""
        names = self._names(text)
        return (sum(self.hmtx[n][0] for n in names) + sum(self.kern(a, b) for a, b in zip(names, names[1:]))) * size / self.upem

    def outline(self, text, size, x, baseline):
        """Path data for the words, kerned, from x on the baseline."""
        if not hasattr(self, '_glyphs'):
            tt = self.tt
            if 'fvar' in tt:
                from fontTools.varLib.instancer import instantiateVariableFont
                tt = instantiateVariableFont(TTFont(self.path), {'wght': int(self.weight)})
            self._glyphs = tt.getGlyphSet()
        pen, k, names = SVGPathPen(self._glyphs, lambda v: _fmt(v)), size / self.upem, self._names(text)
        for i, name in enumerate(names):
            self._glyphs[name].draw(TransformPen(pen, (k, 0, 0, -k, x, baseline)))
            x += (self.hmtx[name][0] + (self.kern(name, names[i + 1]) if i + 1 < len(names) else 0)) * k
        return pen.getCommands()


# ---- the piece -------------------------------------------------------------------------------------
class Piece:
    """A page in mm (print) or px (screen). y grows downwards; (0, 0) is the top-left of the trimmed piece."""

    def __init__(self, name, w, h, unit='mm', bleed=0, title=''):
        self.name, self.w, self.h, self.unit, self.bleed, self.title = name, w, h, unit, bleed, title
        self.items = {k: [] for k in LAYERS}
        self.notes = []
        self.fonts = {}
        self.clips = {}     # id(group) -> rectangle, for art that runs past its own canvas

    # sizes: text is given in pt for mm pieces and in px for px pieces
    def _tsize(self, size):
        return size / PT if self.unit == 'mm' else size

    def rect(self, x, y, w, h, fill, layer='Background', r=0, stroke=None, sw=0, alpha=1, bleed=False):
        if bleed:   # full-bleed: extend every edge that touches the trim by the bleed
            b = self.bleed
            if x <= 0:
                w, x = w + b + x, -b
            if y <= 0:
                h, y = h + b + y, -b
            if x + w >= self.w:
                w = self.w + b - x
            if y + h >= self.h:
                h = self.h + b - y
        segs = _round_rect(x, y, w, h, r, r) if r else [('M', [(x, y)]), ('L', [(x + w, y)]), ('L', [(x + w, y + h)]), ('L', [(x, y + h)]), ('Z', [])]
        self.items[layer].append(('path', {'segs': segs, 'fill': fill or 'none', 'stroke': stroke or 'none', 'sw': sw, 'evenodd': False,
                                           'alpha': alpha, 'fo': 1, 'so': 1, 'join': 'miter', 'cap': 'butt', 'open': False}, None))

    def circle(self, cx, cy, r, fill, layer='Background', stroke=None, sw=0):
        self.items[layer].append(('path', {'segs': _ellipse(cx, cy, r, r), 'fill': fill or 'none', 'stroke': stroke or 'none', 'sw': sw,
                                           'evenodd': False, 'alpha': 1, 'fo': 1, 'so': 1, 'join': 'miter', 'cap': 'butt', 'open': False}, None))

    def line(self, x1, y1, x2, y2, stroke, sw, layer='Background', dash=None):
        self.items[layer].append(('path', {'segs': [('M', [(x1, y1)]), ('L', [(x2, y2)])], 'fill': 'none', 'stroke': stroke, 'sw': sw,
                                           'evenodd': False, 'alpha': 1, 'fo': 1, 'so': 1, 'join': 'miter', 'cap': 'butt', 'open': True, 'dash': dash}, None))

    def art(self, art, x, y, w, h, layer='Logo', align='center', label=None, parts=None):
        """Place an Art (SVG file) inside the box, as large as fits, keeping its shape. Returns the box used."""
        vx, vy, vw, vh = art.vb
        s = min(w / vw, h / vh)
        ax, ay = (align.split() + ['center'])[:2] if ' ' in align else (align, align)
        ox = x if ax == 'left' else x + w - vw * s if ax == 'right' else x + (w - vw * s) / 2
        oy = y if ay == 'top' else y + h - vh * s if ay == 'bottom' else y + (h - vh * s) / 2
        m = [s, 0, 0, s, ox - vx * s, oy - vy * s]
        group = []
        for p in art.prims:
            q = dict(p)
            q['segs'] = [(op, [_ap(m, a, b) for a, b in pts]) for op, pts in p['segs']]
            q['sw'] = p['sw'] * s
            group.append(q)
        if art.unsupported:
            self.notes.append(f'{label or "art"}: {", ".join(sorted(art.unsupported))} not carried into the editable files')
        if parts and sum(len(v) for v in parts.values()) == len(group) and len(parts) > 1:
            # a logo with text: one group Logo that holds a sub-group per part (symbol, text), so it can be ungrouped
            group = [(name, [group[i] for i in idx]) for name, idx in parts.items()]
        if layer == 'Graphic':   # an SVG viewer cuts art at its viewBox: do the same here, only when something sticks out
            tol = max(vw, vh) * .002
            pts = [pt for p in art.prims for _, seg in p['segs'] for pt in seg]
            if any(a < vx - tol or a > vx + vw + tol or b < vy - tol or b > vy + vh + tol for a, b in pts):
                self.clips[id(group)] = (ox, oy, vw * s, vh * s)
        self.items[layer].append(('group', group, label))
        return ox, oy, vw * s, vh * s

    def text(self, x, y, lines, size, font, colour, layer='Text', align='left', leading=1.35, tracking=0, label=None):
        """Live text. y is the baseline of the first line. lines: a string (\\n separates lines) or a list."""
        if isinstance(lines, str):
            lines = lines.split('\n')
        self.items[layer].append(('text', {'x': x, 'y': y, 'lines': [l for l in lines], 'size': self._tsize(size), 'font': font,
                                           'colour': colour, 'align': align, 'leading': leading, 'tracking': tracking}, label))

    # ---- SVG --------------------------------------------------------------------------------------
    def svg(self):
        u = self.unit
        out = [f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="{SVGNS}" xmlns:inkscape="{INK}" '
               f'width="{self.w:g}{u}" height="{self.h:g}{u}" viewBox="0 0 {self.w:g} {self.h:g}">',
               f'<title>{esc(self.title or self.name)}</title>']
        if self.bleed:
            out.append(f'<desc>Artboard = trimmed size. Backgrounds run {self.bleed:g} mm past the edge for bleed.</desc>')
        seen = {}   # ids are unique across the whole file: layers are "layer-…", logo groups "Logo", "Logo-2", …
        for layer in LAYERS:
            items = self.items[layer]
            if not items:
                continue
            lid_layer = 'layer-' + re.sub(r'[^a-z0-9]+', '-', layer.lower()).strip('-')
            out.append(f'<g id="{lid_layer}" inkscape:groupmode="layer" inkscape:label="{layer}">')
            for kind, data, label in items:
                if kind == 'path':
                    out.append(_svg_path(data))
                elif kind == 'group':
                    # one named group per use: "Logo", "Logo 2", "Graphic"; plain ids, no spaces, unique in the file
                    base = re.sub(r'[^A-Za-z0-9]+', '-', (label or 'Group').split(' ')[0]).strip('-').capitalize() or 'Group'
                    seen[base] = seen.get(base, 0) + 1
                    lid = base if seen[base] == 1 else f'{base}-{seen[base]}'
                    if data and isinstance(data[0], tuple):
                        inner = ''.join(f'<g id="{lid}-{n}" inkscape:label="{lid}-{n}">' + ''.join(_svg_path(q) for q in ps) + '</g>' for n, ps in data)
                    else:
                        inner = ''.join(_svg_path(q) for q in data)
                    clip = self.clips.get(id(data))
                    if clip:
                        x, y, w, h = map(_fmt, clip)
                        out.append(f'<clipPath id="{lid}-crop"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
                    crop = f' clip-path="url(#{lid}-crop)"' if clip else ''
                    out.append(f'<g id="{lid}" inkscape:label="{lid}"{crop}>' + inner + '</g>')
                else:
                    out.append(self._svg_text(data))
            out.append('</g>')
        out.append('</svg>\n')
        return '\n'.join(out)

    def _svg_text(self, t):
        f = t['font']
        anchor = {'left': 'start', 'center': 'middle', 'right': 'end'}[t['align']]
        ls = f' letter-spacing="{t["tracking"] * t["size"] / 1000:.3f}"' if t['tracking'] else ''
        head = (f'<text x="{t["x"]:.3f}" y="{t["y"]:.3f}" font-family="{esc(f.family)}" font-weight="{f.weight}" '
                f'font-size="{t["size"]:.3f}" fill="{t["colour"]}" text-anchor="{anchor}"{ls} xml:space="preserve">')
        spans = ''.join(f'<tspan x="{t["x"]:.3f}" y="{t["y"] + i * t["size"] * t["leading"]:.3f}">{esc(l)}</tspan>'
                        for i, l in enumerate(t['lines']))
        return head + spans + '</text>'

    # ---- PDF --------------------------------------------------------------------------------------
    def pdf(self):
        return book([self], self.title or self.name)

    def _pdf_page(self, w, fonts, gstates, pages):
        """This piece as one page object of the writer; returns its number."""
        k = PT if self.unit == 'mm' else 0.75          # px pieces: 1 px = 0.75 pt (96 dpi)
        b = self.bleed
        off = b + (8 if b else 0)                       # room for crop marks outside the bleed
        W, H = (self.w + 2 * off) * k, (self.h + 2 * off) * k
        def gs(alpha_f, alpha_s):
            key = (round(alpha_f, 3), round(alpha_s, 3))
            if key == (1, 1):
                return ''
            if key not in gstates:
                gstates[key] = f'GS{len(gstates)}'
            return f'/{gstates[key]} gs '

        X = lambda x: x + off
        ops = [f'q {k:.6f} 0 0 {-k:.6f} 0 {H:.4f} cm']   # work in mm (or px), y downwards
        # nothing prints past the bleed: art that runs off the edge stops there, clear of the crop marks
        ops.append(f'{off - b:.4f} {off - b:.4f} {self.w + 2 * b:.4f} {self.h + 2 * b:.4f} re W n')
        for layer in LAYERS:
            for kind, data, label in self.items[layer]:
                paths = [data] if kind == 'path' else (
                    [q for g in data for q in (g[1] if isinstance(g, tuple) else [g])] if kind == 'group' else None)
                if paths is not None:
                    clip = self.clips.get(id(data))
                    if clip:
                        ops.append(f'q {X(clip[0]):.4f} {X(clip[1]):.4f} {clip[2]:.4f} {clip[3]:.4f} re W n')
                    for p in paths:
                        ops.append(_pdf_path(p, X, gs))
                    if clip:
                        ops.append('Q')
                    continue
                t = data
                f = t['font']
                if f is None:
                    continue
                fid = fonts.setdefault(f.path, f'F{len(fonts) + 1}')
                fonts[f.path + '#obj'] = f
                c = hexrgb(t['colour']) or (0, 0, 0)
                for i, line in enumerate(t['lines']):
                    if not line:
                        continue
                    lw = f.width(line, t['size'], t['tracking'])
                    x = t['x'] - (lw / 2 if t['align'] == 'center' else lw if t['align'] == 'right' else 0)
                    y = t['y'] + i * t['size'] * t['leading']
                    tc = f' {t["tracking"] * t["size"] / 1000:.4f} Tc' if t['tracking'] else ''
                    hexs = ''.join(f'{g:04x}' for g in f.gids(line))
                    ops.append(f'BT /{fid} {t["size"]:.4f} Tf{tc} {c[0]:.4f} {c[1]:.4f} {c[2]:.4f} rg '
                               f'1 0 0 -1 {X(x):.4f} {X(y):.4f} Tm <{hexs}> Tj ET')
        ops.append('Q')
        if b:   # crop marks in registration colour, outside the bleed
            ops.append('q 0.25 w 1 1 1 1 K')
            L, gap = 5 * k, (b + 2) * k
            for cx, sx in ((off * k, -1), ((off + self.w) * k, 1)):
                for cy, sy in ((H - off * k, 1), (H - (off + self.h) * k, -1)):
                    ops.append(f'{cx + sx * gap:.3f} {cy:.3f} m {cx + sx * (gap + L):.3f} {cy:.3f} l S')
                    ops.append(f'{cx:.3f} {cy + sy * gap:.3f} m {cx:.3f} {cy + sy * (gap + L):.3f} l S')
            ops.append('Q')
        content = '\n'.join(ops).encode('latin-1')

        cid = w.stream(content)
        trim = f'[{off * k:.3f} {off * k:.3f} {(off + self.w) * k:.3f} {(off + self.h) * k:.3f}]'
        bleed = f'[{(off - b) * k:.3f} {(off - b) * k:.3f} {(off + self.w + b) * k:.3f} {(off + self.h + b) * k:.3f}]'
        return (f'<< /Type /Page /Parent {pages} 0 R /MediaBox [0 0 {W:.3f} {H:.3f}] /TrimBox {trim} /BleedBox {bleed} '
                f'/Contents {cid} 0 R /Resources ')


def book(pieces, title):
    """A PDF with one page per piece; fonts are embedded once."""
    w = PDFWriter()
    fonts, gstates = {}, {}
    pages = w.reserve()
    heads = [p._pdf_page(w, fonts, gstates, pages) for p in pieces]
    # one resource dictionary serves every page
    used = {fid: w.font(fonts[key + '#obj']) for key, fid in list(fonts.items()) if not key.endswith('#obj')}
    alphas = {name: w.add(f'<< /Type /ExtGState /ca {a} /CA {s} >>') for (a, s), name in gstates.items()}
    res = ('<< /Font << ' + ' '.join(f'/{n} {r} 0 R' for n, r in used.items()) + ' >> /ExtGState << '
           + ' '.join(f'/{n} {r} 0 R' for n, r in alphas.items()) + ' >> >>')
    kids = [w.add(f'{head}{res} >>') for head in heads]
    w.set(pages, f'<< /Type /Pages /Kids [{" ".join(f"{n} 0 R" for n in kids)}] /Count {len(kids)} >>')
    catalog = w.add(f'<< /Type /Catalog /Pages {pages} 0 R >>')
    info = w.add(f'<< /Title {_pdfstr(title)} /Creator (brand-identity skill) >>')
    return w.finish(catalog, info)


def _fmt(v):
    return f'{v:.3f}'.rstrip('0').rstrip('.')


def _svg_path(p):
    d = ''
    for op, pts in p['segs']:
        d += op + ' '.join(f'{_fmt(x)} {_fmt(y)}' for x, y in pts) + ' '
    a = [f'd="{d.strip()}"', f'fill="{p["fill"]}"']
    if p['stroke'] and p['stroke'] != 'none':
        a += [f'stroke="{p["stroke"]}"', f'stroke-width="{_fmt(p["sw"])}"']
        if p['join'] != 'miter':
            a.append(f'stroke-linejoin="{p["join"]}"')
        if p['cap'] != 'butt':
            a.append(f'stroke-linecap="{p["cap"]}"')
        if p['so'] != 1:
            a.append(f'stroke-opacity="{_fmt(p["so"])}"')
        if p.get('dash'):
            a.append(f'stroke-dasharray="{" ".join(map(_fmt, p["dash"]))}"')
    if p['evenodd']:
        a.append('fill-rule="evenodd"')
    if p['fo'] != 1:
        a.append(f'fill-opacity="{_fmt(p["fo"])}"')
    if p['alpha'] != 1:
        a.append(f'opacity="{_fmt(p["alpha"])}"')
    return '<path ' + ' '.join(a) + '/>'


def _pdf_path(p, X, gs):
    fill = hexrgb(p['fill']) if p['fill'] not in (None, 'none') else None
    stroke = hexrgb(p['stroke']) if p['stroke'] not in (None, 'none') else None
    if not fill and not stroke:
        return ''
    d = []
    for op, pts in p['segs']:
        c = ' '.join(f'{X(x):.4f} {X(y):.4f}' for x, y in pts)
        d.append({'M': f'{c} m', 'L': f'{c} l', 'C': f'{c} c', 'Z': 'h'}[op])
    s = 'q ' + gs(p['alpha'] * p['fo'], p['alpha'] * p['so'])
    if fill:
        s += f'{fill[0]:.4f} {fill[1]:.4f} {fill[2]:.4f} rg '
    if stroke:
        s += (f'{stroke[0]:.4f} {stroke[1]:.4f} {stroke[2]:.4f} RG {p["sw"]:.4f} w '
              f'{ {"miter": 0, "round": 1, "bevel": 2}.get(p["join"], 0)} j { {"butt": 0, "round": 1, "square": 2}.get(p["cap"], 0)} J ')
        if p.get('dash'):
            s += '[' + ' '.join(f'{v:.3f}' for v in p['dash']) + '] 0 d '
    s += ' '.join(d)
    paint = ('B*' if p['evenodd'] else 'B') if fill and stroke else ('f*' if p['evenodd'] else 'f') if fill else 'S'
    if p.get('open') and fill and not stroke:
        paint = 'f'
    return s + f' {paint} Q'


def _pdfstr(s):
    try:
        s.encode('latin-1')
        return '(' + s.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)') + ')'
    except UnicodeEncodeError:
        return '<FEFF' + s.encode('utf-16-be').hex() + '>'


class PDFWriter:
    def __init__(self):
        self.objs = []

    def reserve(self):
        self.objs.append(None)
        return len(self.objs)

    def set(self, n, body):
        self.objs[n - 1] = body if isinstance(body, bytes) else body.encode('latin-1')

    def add(self, body):
        n = self.reserve()
        self.set(n, body)
        return n

    def stream(self, data, extra=''):
        z = zlib.compress(data, 9)
        return self.add(f'<< /Length {len(z)} /Filter /FlateDecode {extra}>>\nstream\n'.encode('latin-1') + z + b'\nendstream')

    def font(self, f):
        """The whole font file embedded (not a subset), so a designer can keep typing in it."""
        tt = f.tt
        head, hhea, os2 = tt['head'], tt['hhea'], tt['OS/2'] if 'OS/2' in tt else None
        sc = 1000 / f.upem
        bbox = [round(v * sc) for v in (head.xMin, head.yMin, head.xMax, head.yMax)]
        asc = round((os2.sTypoAscender if os2 else hhea.ascent) * sc)
        desc = round((os2.sTypoDescender if os2 else hhea.descent) * sc)
        cap = round(getattr(os2, 'sCapHeight', 0) * sc) if os2 and getattr(os2, 'sCapHeight', 0) else asc
        italic = tt['post'].italicAngle
        flags = 32 + (1 if tt['post'].isFixedPitch else 0) + (64 if italic else 0)
        if f.cff:
            ff = self.stream(f.data, '/Subtype /OpenType ')
            ffkey, sub, c2g = 'FontFile3', 'CIDFontType0', ''
        else:
            ff = self.stream(f.data, f'/Length1 {len(f.data)} ')
            ffkey, sub, c2g = 'FontFile2', 'CIDFontType2', '/CIDToGIDMap /Identity '
        fd = self.add(f'<< /Type /FontDescriptor /FontName /{f.ps} /Flags {flags} /FontBBox [{' '.join(map(str, bbox))}] /ItalicAngle {italic} '
                      f'/Ascent {asc} /Descent {desc} /CapHeight {cap} /StemV 80 /{ffkey} {ff} 0 R >>')
        order = f.order
        widths = ' '.join(f'{round(f.hmtx[g][0] * sc)}' for g in order)
        cidf = self.add(f'<< /Type /Font /Subtype /{sub} /BaseFont /{f.ps} /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> '
                        f'/FontDescriptor {fd} 0 R /W [0 [{widths}]] {c2g}>>')
        rev = {}
        for code, g in f.cmap.items():
            gid = f._idx.get(g)
            if gid is not None and (gid not in rev or code < rev[gid]):
                rev[gid] = code
        lines = []
        items = sorted(rev.items())
        for i in range(0, len(items), 100):
            chunk = items[i:i + 100]
            body = '\n'.join(f'<{g:04x}> <{_utf16(c)}>' for g, c in chunk)
            lines.append(f'{len(chunk)} beginbfchar\n{body}\nendbfchar')
        cmap = ('/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def '
                '/CMapName /Adobe-Identity-UCS def /CMapType 2 def 1 begincodespacerange <0000> <FFFF> endcodespacerange\n'
                + '\n'.join(lines) + '\nendcmap CMapName currentdict /CMap defineresource pop end end')
        tu = self.stream(cmap.encode('latin-1'))
        return self.add(f'<< /Type /Font /Subtype /Type0 /BaseFont /{f.ps} /Encoding /Identity-H /DescendantFonts [{cidf} 0 R] /ToUnicode {tu} 0 R >>')

    def finish(self, root, info):
        out = io.BytesIO()
        out.write(b'%PDF-1.6\n%\xe2\xe3\xcf\xd3\n')
        offs = []
        for i, body in enumerate(self.objs, 1):
            offs.append(out.tell())
            out.write(f'{i} 0 obj\n'.encode() + body + b'\nendobj\n')
        x = out.tell()
        out.write(f'xref\n0 {len(self.objs) + 1}\n0000000000 65535 f \n'.encode())
        for o in offs:
            out.write(f'{o:010d} 00000 n \n'.encode())
        out.write(f'trailer\n<< /Size {len(self.objs) + 1} /Root {root} 0 R /Info {info} 0 R >>\nstartxref\n{x}\n%%EOF\n'.encode())
        return out.getvalue()


def _utf16(code):
    if code < 0x10000:
        return f'{code:04X}'
    code -= 0x10000
    return f'{0xD800 + (code >> 10):04X}{0xDC00 + (code & 0x3FF):04X}'
