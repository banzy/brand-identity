#!/usr/bin/env python3
"""Build every logo file from brand.json. The source geometry is never redrawn, only grouped,
placed and recoloured. Usage: logo_package.py brand.json"""
import json, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from common import NS, Logo, load_config, rel, norm, rgb, ink_box, raster, die

cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else die(__doc__))
logo = Logo(rel(cfg, cfg['source']))
OUT = cfg['_out'] / 'logo'
if OUT.exists():
    shutil.rmtree(OUT)
for d in ('svg', 'pdf', 'png', 'icons'):
    (OUT / d).mkdir(parents=True, exist_ok=True)

parts = cfg.get('parts', {})
knockout = set(cfg.get('knockout', []))
colours = cfg['colours']
dark = norm(colours['dark'])


def typeset():
    """Only for logos whose file has no name in it, and only once the user has chosen the font."""
    t = cfg['typeset_wordmark']
    try:
        from fontTools.ttLib import TTFont
        from fontTools.pens.svgPathPen import SVGPathPen
        from fontTools.pens.transformPen import TransformPen
        from fontTools.varLib.instancer import instantiateVariableFont
    except ImportError:
        die('typeset_wordmark needs fontTools: run this script with a Python that has it')
    font = TTFont(rel(cfg, t['font']))
    if 'fvar' in font:
        font = instantiateVariableFont(font, {'wght': t.get('weight', 600)})
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font['hmtx']
    cap = getattr(font['OS/2'], 'sCapHeight', 0) or font['head'].unitsPerEm * .7
    box = ink_box(logo, parts.get('symbol'))
    scale = box[3] * t.get('cap_ratio', .42) / cap
    x = box[0] + box[2] + box[3] * t.get('gap_ratio', .16)
    base = box[1] + box[3] / 2 + cap * scale / 2
    nodes = []
    for text, colour in t['spans']:
        pen = SVGPathPen(glyphs)
        for ch in text:
            if ord(ch) not in cmap:
                die(f'font has no glyph for {ch!r}')
            g = cmap[ord(ch)]
            glyphs[g].draw(TransformPen(pen, (scale, 0, 0, -scale, x, base)))
            x += hmtx[g][0] * scale + t.get('tracking', -.02) * font['head'].unitsPerEm * scale
        nodes.append((ET.Element(f'{{{NS}}}path', {'d': pen.getCommands()}), norm(colour)))
    return nodes


typed = typeset() if cfg.get('typeset_wordmark') else []
first_typed = len(logo.leaves)
for node, colour in typed:
    node.set('fill', colour)
    logo.root.append(node)
    logo.leaves.append((node, 'path', colour, 'none'))
if typed:
    parts.setdefault('symbol', list(range(first_typed)))
    parts['wordmark'] = list(range(first_typed, len(logo.leaves)))


# ---- gradients: a fade is part of the mark, so re-ink it instead of flattening it ------------------
GRADIENTS = ('linearGradient', 'radialGradient')
XHREF = '{http://www.w3.org/1999/xlink}href'


def gradient_table(source):
    return {g.get('id'): g for g in source.root.iter() if g.tag.split('}')[-1] in GRADIENTS}


def stops_of(table, gid):
    g = table[gid]
    own = [c for c in g if c.tag.split('}')[-1] == 'stop']
    ref = (g.get(XHREF) or g.get('href') or '')[1:]
    if not own and ref:
        return stops_of(table, ref)
    out = []
    for stop in own:
        props = dict(d.split(':', 1) for d in stop.get('style', '').split(';') if ':' in d)
        css = {}
        for cls in stop.get('class', '').split():
            css.update(logo.css.get('.' + cls, {}))
        colour = norm(props.get('stop-color') or css.get('stop-color') or stop.get('stop-color') or '#000000')
        alpha = float(props.get('stop-opacity') or css.get('stop-opacity') or stop.get('stop-opacity') or 1)
        out.append((stop.get('offset', '0'), colour, alpha))
    return out


def weight(colour, alpha):
    """How much ink a stop shows on white paper."""
    return alpha * sum(255 - v for v in rgb(colour))


def reink(source, gid, ink, name):
    """Copy of a gradient in one ink whose opacity follows the strength of the original. Returns its id."""
    table = gradient_table(source)
    new_id = f'{gid}-{name}'
    if new_id in table:
        return new_id
    original, stops = table[gid], stops_of(table, gid)
    peak = max(weight(c, a) for _, c, a in stops) or 1
    geometry, node = {}, original
    while node is not None:  # geometry may be inherited through href too
        for k, v in node.attrib.items():
            if k not in ('id', 'href', XHREF):
                geometry.setdefault(k, v)
        node = table.get((node.get(XHREF) or node.get('href') or '')[1:])
    new = ET.SubElement(ET.SubElement(source.root, f'{{{NS}}}defs'), original.tag, {**geometry, 'id': new_id})
    for offset, colour, alpha in stops:
        ET.SubElement(new, f'{{{NS}}}stop', {'offset': offset, 'stop-color': ink, 'stop-opacity': f'{weight(colour, alpha) / peak:.3f}'})
    return new_id


def prune(text):
    """Drop gradients a file does not use."""
    root = ET.fromstring(text)
    used = set(re.findall(r'url\(#([^)]+)\)', text))
    grads = {g.get('id'): g for g in root.iter() if g.tag.split('}')[-1] in GRADIENTS}
    queue = list(used)
    while queue:
        g = grads.get(queue.pop())
        ref = (g.get(XHREF) or g.get('href') or '')[1:] if g is not None else ''
        if ref and ref not in used:
            used.add(ref)
            queue.append(ref)
    for parent in list(root.iter()):
        for child in list(parent):
            if child.tag.split('}')[-1] in GRADIENTS and child.get('id') not in used:
                parent.remove(child)
    return ET.tostring(root, encoding='unicode')


keep_in_reversed = set(cfg.get('reversed_keep', []))  # elements that keep their own colour on dark (a dark cow on a light disc)


def mapper(variant):
    """colour keeps the original; reversed uses the configured map; the rest are one ink."""
    if variant == 'colour':
        return None
    table = {norm(k): norm(v) for k, v in cfg.get('reversed_map', {}).items()}
    ink = {'mono': dark, 'black': '#000000', 'white': '#ffffff', 'reversed': '#ffffff'}[variant]

    def paint(i, c):
        found = re.match(r'url\(["\']?#([^)"\']+)', c)
        if found:
            gid = found.group(1)
            grads = gradient_table(active)
            if gid not in grads:
                return ink
            colour = ink
            if variant == 'reversed':  # keep the fade's own colour (or its mapped partner) on dark
                base = max(stops_of(grads, gid), key=lambda s: weight(s[1], s[2]))[1]
                colour = table.get(base, base)
            return f'url(#{reink(active, gid, colour, variant)})'
        if variant == 'reversed':
            return c if i in keep_in_reversed else table.get(c, '#ffffff')
        return ink

    if variant == 'reversed':
        return paint

    paint.cut = True
    return paint


VARIANTS = ['colour', 'reversed', 'mono', 'black', 'white']
everything = list(range(len(logo.leaves)))
layouts = {'primary': (everything, None)}
for name in ('symbol', 'wordmark'):
    if parts.get(name):
        layouts[name] = (parts[name], None)


def composed(kind):
    """Rearrange symbol and wordmark. This is a design change: enable only with the user's agreement."""
    spec = cfg['compose'][kind]
    s, w = ink_box(logo, parts['symbol']), ink_box(logo, parts['wordmark'])
    k = s[3] * spec.get('word_height', .42 if kind == 'horizontal' else .3) / w[3]
    if kind == 'stacked' and spec.get('max_width'):
        k = min(k, s[2] * spec['max_width'] / w[2])
    gap = s[3] * spec.get('gap', .16)
    if kind == 'horizontal':
        tx, ty = s[0] + s[2] + gap, s[1] + s[3] / 2 - w[3] * k / 2
    else:
        tx, ty = s[0] + s[2] / 2 - w[2] * k / 2, s[1] + s[3] + gap
    return f'translate({tx:.3f} {ty:.3f}) scale({k:.5f}) translate({-w[0]:.3f} {-w[1]:.3f})'


# optional hand-prepared artwork (same element numbering) for processes that cannot print tints
solid = Logo(rel(cfg, cfg['one_ink_source'])) if cfg.get('one_ink_source') else None
if solid and typed and len(solid.leaves) == first_typed:   # a typeset name is not in the artwork file: it follows the logo's
    import copy
    for node, colour in typed:
        extra = copy.deepcopy(node)
        solid.root.append(extra)
        solid.leaves.append((extra, 'path', colour, 'none'))
if solid and len(solid.leaves) != len(logo.leaves):
    die('one_ink_source must have the same elements, in the same order, as the source')
active = logo


def draw(keep, paint, viewbox=None):
    """One part. In one-ink versions (paint.cut) knock-out shapes become real holes, so any background shows through."""
    logo = active
    keep = list(range(len(logo.leaves))) if keep is None else list(keep)
    holes = [i for i in keep if i in knockout]
    if not (holes and getattr(paint, 'cut', False)):
        return logo.svg(keep=keep, paint=paint, viewbox=viewbox)
    under = [i for i in keep if i not in knockout and i < max(holes)]
    over = [i for i in keep if i not in knockout and i > max(holes)]
    vb = viewbox or logo.vb
    root = ET.fromstring(logo.svg(keep=under, paint=paint, viewbox=vb))
    cut = ET.fromstring(logo.svg(keep=holes, paint=lambda i, c: '#000000', viewbox=vb))
    top = ET.fromstring(logo.svg(keep=over, paint=paint, viewbox=vb))
    skip = ('defs', 'style', 'title', 'desc', 'metadata')
    body = [c for c in root if c.tag.split('}')[-1] not in skip]
    uid = 'ko' + '-'.join(map(str, holes[:3]))
    x, y, w, h = logo.vb
    area = {'x': str(x - 2 * w), 'y': str(y - 2 * h), 'width': str(5 * w), 'height': str(5 * h)}
    mask = ET.SubElement(root, f'{{{NS}}}mask', {'id': uid, 'maskUnits': 'userSpaceOnUse', **area})
    ET.SubElement(mask, f'{{{NS}}}rect', {**area, 'style': 'fill:#ffffff'})
    mask.extend([c for c in cut if c.tag.split('}')[-1] not in skip])
    group = ET.SubElement(root, f'{{{NS}}}g', {'mask': f'url(#{uid})'})
    for child in body:
        root.remove(child)
        group.append(child)
    root.extend([c for c in top if c.tag.split('}')[-1] not in skip])
    return ET.tostring(root, encoding='unicode')


def render(keep, transform, paint, viewbox=None):
    if not transform:
        return draw(keep, paint, viewbox)
    root = ET.fromstring(draw(parts['symbol'], paint, viewbox or logo.vb))
    word = ET.fromstring(draw(parts['wordmark'], paint))
    group = ET.SubElement(root, f'{{{NS}}}g', {'transform': transform})
    for child in word:
        if child.tag.split('}')[-1] not in ('defs', 'style', 'title'):
            group.append(child)
    return ET.tostring(root, encoding='unicode')


for kind in cfg.get('compose', {}):
    if not (parts.get('symbol') and parts.get('wordmark')):
        die('compose needs both parts.symbol and parts.wordmark')
    layouts[kind] = (None, composed(kind))


def bounds(keep, transform):
    if not transform:
        return ink_box(logo, keep)
    x, y, w, h = logo.vb
    side = max(w, h)
    big = [x - 10 * side, y - 10 * side, w + 20 * side, h + 20 * side]
    img = raster(render(keep, transform, None, big), width=9000)
    b = img.getchannel('A').point(lambda a: 255 if a > 20 else 0).getbbox()
    k = big[2] / img.width
    return [big[0] + b[0] * k, big[1] + b[1] * k, (b[2] - b[0]) * k, (b[3] - b[1]) * k]


manifest = {'layouts': {}, 'variants': VARIANTS, 'colours_in_source': logo.colours()}
for layout, (keep, transform) in layouts.items():
    box = bounds(keep, transform)
    manifest['layouts'][layout] = {'box': box, 'aspect': box[2] / box[3]}
    for variant in VARIANTS:
        active = solid if solid and variant in ('black', 'white', 'mono') else logo
        text = prune(render(keep, transform, mapper(variant), box))
        active = logo
        stem = f"{cfg['slug']}-{layout}-{variant}"
        path = OUT / 'svg' / f'{stem}.svg'
        path.write_text(text)
        # PDF turns a mask into a bitmap at page resolution, so give masked files a large page to keep it sharp
        masked = ['-w', '4000', '-a'] if '<mask' in text or ':mask' in text else []
        if masked:
            manifest.setdefault('raster_masks', []).append(f'pdf/{stem}.pdf')
        subprocess.run(['rsvg-convert', '-f', 'pdf', *masked, path, '-o', OUT / 'pdf' / f'{stem}.pdf'], check=True)
        for width in (512, 2048):
            raster(text, width=width).save(OUT / 'png' / f'{stem}-{width}w.png')

# icons: the symbol (or a simplified cut of it) centred on a tile
base = parts.get('symbol') or everything
small = cfg.get('favicon_parts') or base
bg = norm(colours.get('icon_bg', dark))
_b = ink_box(logo, small)
if _b[2] / _b[3] > 3:
    print(f'WARNING: the art for icon, favicon, profile picture and stickers is {_b[2] / _b[3]:.0f} times wider than tall: it cannot be '
          'read small. Propose a short form made from the logo\'s own parts (parts.symbol or favicon_parts) for approval.')


def icon(keep, radius, fill):
    box = ink_box(logo, keep)
    s = 1024 * fill / max(box[2], box[3])
    inner = prune(render(keep, None, mapper(cfg.get('icon_variant', 'reversed')), box))
    root = ET.fromstring(inner)
    w, h = box[2] * s, box[3] * s
    root.set('x', f'{(1024 - w) / 2:.1f}')
    root.set('y', f'{(1024 - h) / 2:.1f}')
    root.set('width', f'{w:.1f}')
    root.set('height', f'{h:.1f}')
    return (f'<svg xmlns="{NS}" width="1024" height="1024" viewBox="0 0 1024 1024">'
            f'<rect width="1024" height="1024" rx="{1024 * radius:.0f}" fill="{bg}"/>{ET.tostring(root, encoding="unicode")}</svg>')


ic = OUT / 'icons'
for name, keep, radius, fill in [('app-icon', base, .22, .64), ('app-icon-square', base, 0, .64), ('favicon', small, .18, .76)]:
    (ic / f'{name}.svg').write_text(icon(keep, radius, fill))
for name, src, size in [('icon-1024', 'app-icon-square', 1024), ('icon-512', 'app-icon', 512), ('icon-192', 'app-icon', 192),
                        ('apple-touch-icon', 'app-icon-square', 180), ('favicon-32', 'favicon', 32), ('favicon-16', 'favicon', 16)]:
    raster((ic / f'{src}.svg').read_text(), width=size, height=size).save(ic / f'{name}.png')
raster((ic / 'favicon.svg').read_text(), width=48, height=48).save(ic / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
(OUT / 'manifest.json').write_text(json.dumps(manifest, indent=1))
if manifest.get('raster_masks'):
    print(f"NOTE: {len(manifest['raster_masks'])} one-ink PDFs hold their knock-outs as a bitmap mask. Tell the user; for print, "
          'subtract the shapes in a vector editor. The SVG files stay vector.')
print('layouts:', {k: round(v['aspect'], 2) for k, v in manifest['layouts'].items()}, '->', OUT)
