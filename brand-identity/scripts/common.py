"""Shared helpers: config, colour maths, SVG reading and rendering."""
import copy, hashlib, io, json, pathlib, re, shutil, subprocess, sys, time
import xml.etree.ElementTree as ET
from PIL import Image

NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', NS)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
DRAWABLE = {'path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line', 'text', 'use', 'image'}
SKIP = {'defs', 'clipPath', 'mask', 'pattern', 'symbol', 'style', 'title', 'desc', 'metadata'}
NAMED = {'black': '#000000', 'white': '#ffffff', 'red': '#ff0000', 'none': 'none'}


def die(msg):
    sys.exit(f'ERROR: {msg}')


def load_config(path):
    path = pathlib.Path(path).resolve()
    cfg = json.loads(path.read_text())
    cfg['_dir'] = path.parent
    cfg.setdefault('slug', re.sub(r'[^a-z0-9]+', '-', cfg['name'].lower()).strip('-'))
    cfg['_out'] = (path.parent / cfg.get('out', 'deliverables')).resolve()
    return cfg


def rel(cfg, p):
    return (cfg['_dir'] / p).resolve()


# ---- hand edits -----------------------------------------------------------
# A build records what it wrote, so the next one can tell hand-edited files from its own output.
RECORD = '.generated.json'


def _hashes(root, folders):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in folders for p in sorted((root / folder).rglob('*'))
            if p.is_file() and p.name != '.DS_Store'}


def record_generated(root, folders):
    (root / RECORD).write_text(json.dumps(_hashes(root, folders), indent=1))


def back_up_edits(root, folders, backups):
    """Copy every file the last build did not write, or that changed since, to a new folder under backups.
    Without a record (output of an older version, or an interrupted first build) every file is copied.
    Returns (folder, files), or (None, []) when there is nothing to keep."""
    try:
        written = json.loads((root / RECORD).read_text())
    except (OSError, ValueError):
        written = {}
    edited = [name for name, digest in _hashes(root, folders).items() if written.get(name) != digest]
    if not edited:
        return None, []
    stamp = time.strftime('%Y%m%d-%H%M%S')
    dest, n = backups / stamp, 1
    while dest.exists():
        n += 1
        dest = backups / f'{stamp}-{n}'
    for name in edited:
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, dest / name)
    return dest, edited


# ---- colour ---------------------------------------------------------------
def norm(c):
    if c is None:
        return None
    c = c.strip()
    if c.startswith('url('):
        return c  # ids are case sensitive
    c = c.lower()
    if c in NAMED:
        return NAMED[c]
    m = re.fullmatch(r'#([0-9a-f])([0-9a-f])([0-9a-f])', c)
    if m:
        return '#' + ''.join(x * 2 for x in m.groups())
    m = re.fullmatch(r'rgb\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)\s*\)', c)
    if m:
        return '#%02x%02x%02x' % tuple(map(int, m.groups()))
    return c


def rgb(c):
    c = norm(c)
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def cmyk(c):
    """Profile-free conversion: a starting point for proofing, never a print value."""
    r, g, b = (v / 255 for v in rgb(c))
    k = 1 - max(r, g, b)
    if k >= 1:
        return (0, 0, 0, 100)
    return tuple(round(100 * v) for v in ((1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k))


def lum(c):
    v = [x / 255 for x in rgb(c)]
    v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def contrast(a, b):
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def text_on(bg, dark='#111111'):
    return '#ffffff' if contrast(bg, '#ffffff') >= contrast(bg, dark) else dark


def brand_text_on(bg, dark, need=4.5):
    """Text in white or the brand's own dark when that reaches `need` (3 for large text), else plain near-black."""
    c = text_on(bg, dark)
    return c if contrast(bg, c) >= need else text_on(bg)


# ---- placing things clear of the logo --------------------------------------
def fitted(zone, aspect):
    """The rectangle of that shape, centred and as large as the zone allows."""
    x, y, w, h = zone
    fw = min(w, h * aspect)
    fh = fw / aspect
    return x + (w - fw) / 2, y + (h - fh) / 2, fw, fh


def overlap(a, b, gap=0):
    """How far two rectangles (x, y, w, h) run into each other once a is grown by gap; 0 or less means clear."""
    return min(min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])) + gap


def clear_ratio(cfg, man, layout):
    """The brand's clear space as a share of the logo's height, for one layout."""
    unit = cfg.get('unit') or man['layouts']['primary']['box'][3] / 8
    return cfg.get('clear_space_units', 2) * unit / man['layouts'][layout]['box'][3]


def card_logo_width(cfg, layout):
    """The mark on the back of a card: 15 mm, or its minimum size when that is larger (a name without a symbol)."""
    return min(40, max(15, 0 if layout == 'symbol' else cfg.get('min_size', {}).get(layout, {}).get('mm', 25)))


def keep_clear(zone, aspect, logo, gap):
    """The zone itself when art of that shape stays clear of the logo there; otherwise the part of it below or beside the
    logo that holds the art largest. None when nothing useful is left."""
    if overlap(logo, fitted(zone, aspect), gap) <= 0:
        return zone
    x, y, w, h = zone
    below, right = max(y, logo[1] + logo[3] + gap), max(x, logo[0] + logo[2] + gap)
    options = [z for z in ((x, below, w, y + h - below), (right, y, x + w - right, h)) if z[2] > 0 and z[3] > 0]
    options = [z for z in options if fitted(z, aspect)[2] >= .3 * fitted(zone, aspect)[2]]
    return max(options, key=lambda z: fitted(z, aspect)[2], default=None)


# ---- SVG ------------------------------------------------------------------
class Logo:
    """An SVG whose drawable leaves are numbered in paint order, so they can be grouped and recoloured."""

    def __init__(self, path):
        self.root = ET.parse(path).getroot()
        vb = self.root.get('viewBox')
        if vb:
            self.vb = [float(v) for v in re.split(r'[\s,]+', vb.strip())]
        else:
            w, h = (float(re.sub(r'[a-z%]+$', '', self.root.get(k, '0') or '0')) for k in ('width', 'height'))
            if not w or not h:
                die('SVG has neither viewBox nor width/height')
            self.vb = [0, 0, w, h]
        self.css = {}
        for st in self.root.iter(f'{{{NS}}}style'):
            for sel, body in re.findall(r'([^{}]+)\{([^}]*)\}', st.text or ''):
                props = dict((k.strip(), v.strip()) for k, v in (d.split(':', 1) for d in body.split(';') if ':' in d))
                for s in sel.split(','):
                    self.css.setdefault(s.strip(), {}).update(props)
        self.leaves = []  # (element, tag, fill, stroke)
        self._walk(self.root, {'fill': '#000000', 'stroke': 'none'})

    def _props(self, el, tag):
        out = {k: el.get(k) for k in ('fill', 'stroke') if el.get(k)}
        for sel in [tag] + ['.' + c for c in el.get('class', '').split()] + ['#' + el.get('id', '')]:
            out.update({k: v for k, v in self.css.get(sel, {}).items() if k in ('fill', 'stroke')})
        for d in el.get('style', '').split(';'):
            if ':' in d:
                k, v = d.split(':', 1)
                if k.strip() in ('fill', 'stroke'):
                    out[k.strip()] = v.strip()
        return out

    def _walk(self, el, inherited):
        for child in el:
            tag = child.tag.split('}')[-1]
            if tag in SKIP:
                continue
            state = {**inherited, **self._props(child, tag)}
            if tag in DRAWABLE:
                self.leaves.append((child, tag, norm(state['fill']), norm(state['stroke'])))
            else:
                self._walk(child, state)

    def colours(self):
        seen = []
        for _, _, f, s in self.leaves:
            for c in (f, s):
                if c and c != 'none' and c not in seen:
                    seen.append(c)
        return seen

    def svg(self, keep=None, paint=None, viewbox=None, extra=None):
        """keep: leaf indices (None = all). paint(index, colour) -> colour. extra: {part: [elements]} appended."""
        keep = set(range(len(self.leaves))) if keep is None else set(keep)
        marks = {id(l[0]): i for i, l in enumerate(self.leaves)}

        def build(el):
            new = ET.Element(el.tag, dict(el.attrib))
            new.text, new.tail = el.text, el.tail
            for child in el:
                i = marks.get(id(child))
                if i is None:
                    new.append(copy.deepcopy(child) if child.tag.split('}')[-1] in SKIP else build(child))
                elif i in keep:
                    node = copy.deepcopy(child)
                    if paint:
                        _, _, f, s = self.leaves[i]
                        style = [d for d in node.get('style', '').split(';')
                                 if d.strip() and d.split(':')[0].strip() not in ('fill', 'stroke')]
                        style += [f'{k}:{paint(i, v)}' for k, v in (('fill', f), ('stroke', s)) if v and v != 'none']
                        node.set('style', ';'.join(style))
                    new.append(node)
            return new

        root = build(self.root)
        for node in extra or []:
            root.append(node)
        vb = viewbox or self.vb
        root.set('viewBox', ' '.join(f'{v:.2f}' for v in vb))
        root.set('width', f'{vb[2]:.0f}')
        root.set('height', f'{vb[3]:.0f}')
        return ET.tostring(root, encoding='unicode')


def raster(svg_text, width=None, height=None):
    if not shutil.which('rsvg-convert'):
        die('rsvg-convert is required (brew install librsvg)')
    args = ['rsvg-convert']
    if width:
        args += ['-w', str(width)]
    if height:
        args += ['-h', str(height)]
    data = subprocess.run(args, input=svg_text.encode(), capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(data)).convert('RGBA')


def ink_box(logo, keep=None, extra=None):
    """Tight bounds of what is actually painted, in SVG units. Works with any transforms."""
    x, y, w, h = logo.vb
    side = max(w, h)
    # coarse pass over a very wide window: art can sit far outside the original canvas, and a tighter
    # window can end in a gap between two letters and look complete when it is not
    big = [x - 10 * side, y - 10 * side, w + 20 * side, h + 20 * side]
    img = raster(logo.svg(keep=keep, viewbox=big, extra=extra), width=9000)
    box = img.getchannel('A').point(lambda a: 255 if a > 20 else 0).getbbox()
    if not box:
        die(f'nothing visible for elements {keep}')
    k = big[2] / img.width
    found = [big[0] + box[0] * k, big[1] + box[1] * k, (box[2] - box[0]) * k, (box[3] - box[1]) * k]
    # second pass at full resolution around what was found, for a precise result
    m = max(found[2], found[3]) * .05
    near = [found[0] - m, found[1] - m, found[2] + 2 * m, found[3] + 2 * m]
    img = raster(logo.svg(keep=keep, viewbox=near, extra=extra), width=3600 if near[2] >= near[3] else None,
                 height=None if near[2] >= near[3] else 3600)
    box = img.getchannel('A').point(lambda a: 255 if a > 20 else 0).getbbox()
    k = near[2] / img.width
    return [near[0] + box[0] * k, near[1] + box[1] * k, (box[2] - box[0]) * k, (box[3] - box[1]) * k]
