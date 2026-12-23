"""Spot illustrations in one style: simple objects built from the brand's colours, for empty screens, confirmations
and editorial. No people and no faces, and never pieces of the logo. A starter set, not commissioned art.

brand.json: "illustration": true, or {"style": "flat" | "line", "scenes": [...]}. Off unless asked for.
build_templates.py writes the SVG files, build_guide.py shows the same drawings."""

# (element, paint). Paint: brand, ink, paper, soft = filled shapes; line = a stroke of ink. 240 x 180 units.
SCENES = {
    'welcome': [('<ellipse cx="120" cy="156" rx="96" ry="10"', 'soft'), ('<rect x="78" y="34" width="84" height="122"', 'ink'),
                ('<rect x="88" y="44" width="64" height="112"', 'paper'), ('<path d="M88 44L134 58V170L88 156Z"', 'brand'),
                ('<circle cx="124" cy="112" r="5"', 'paper'), ('<path d="M172 70L190 60M176 92H198M172 114L190 124" fill="none"', 'line')],
    'empty': [('<ellipse cx="120" cy="158" rx="92" ry="10"', 'soft'), ('<path d="M62 84H178V154H62Z"', 'brand'),
              ('<path d="M62 84L42 62L100 56L120 84Z"', 'paper'), ('<path d="M178 84L198 62L140 56L120 84Z"', 'paper'),
              ('<path d="M108 40V24M88 46L78 34M132 46L142 34" fill="none"', 'line')],
    'sent': [('<circle cx="152" cy="80" r="62"', 'soft'), ('<path d="M62 90L204 34L160 148L128 112Z"', 'paper'),
             ('<path d="M128 112L204 34L100 100Z"', 'brand'), ('<path d="M128 112L124 146L144 126Z"', 'ink'),
             ('<path d="M24 160C52 164 74 148 88 126" fill="none" stroke-dasharray="2 12"', 'line')],
    'search': [('<rect x="46" y="34" width="112" height="112"', 'soft'), ('<path d="M64 62H128M64 82H104" fill="none"', 'line'),
               ('<circle cx="134" cy="102" r="40"', 'paper'), ('<circle cx="134" cy="102" r="26"', 'brand'),
               ('<path d="M162 132L196 166" fill="none" stroke-width="14"', 'line')],
    'visit': [('<circle cx="182" cy="46" r="20"', 'brand'), ('<path d="M18 154C60 108 96 108 134 154Z"', 'soft'),
              ('<path d="M92 154C136 96 180 96 222 154Z"', 'ink'), ('<path d="M76 40C92 40 104 52 104 68C104 86 76 112 76 112S48 86 48 68C48 52 60 40 76 40Z"', 'brand'),
              ('<circle cx="76" cy="68" r="10"', 'paper'), ('<path d="M18 154H222" fill="none"', 'line')],
    'wait': [('<ellipse cx="112" cy="156" rx="86" ry="10"', 'soft'), ('<path d="M66 76H154V118C154 140 136 154 110 154S66 140 66 118Z"', 'brand'),
             ('<path d="M154 88H164C190 88 190 128 164 128H152" fill="none" stroke-width="9"', 'line'),
             ('<rect x="62" y="70" width="96" height="12"', 'ink'), ('<path d="M92 56C80 44 104 36 92 22M122 56C110 44 134 36 122 22" fill="none"', 'line')],
}


def settings(cfg):
    """(scenes, style), or None when the brand has not asked for illustration."""
    own = cfg.get('illustration', False)
    if not own:
        return None
    own = {} if own is True else own
    style = own.get('style', 'flat')
    scenes = own.get('scenes') or list(SCENES)
    if style not in ('flat', 'line'):
        raise SystemExit(f'ERROR: illustration.style must be flat or line, not {style!r}')
    unknown = [s for s in scenes if s not in SCENES]
    if unknown:
        raise SystemExit(f'ERROR: no illustration called {", ".join(unknown)}; there are {", ".join(SCENES)}')
    return scenes, style


def lighter(colour, white=.6):
    """A #rrggbb colour mixed towards white."""
    return '#' + ''.join(f'{round(int(colour[i:i + 2], 16) * (1 - white) + 255 * white):02x}' for i in (1, 3, 5))


def svg(name, colours, style='flat', corners='round', attrs=''):
    """colours: brand, ink, soft, paper. corners follows the icon set."""
    cap, join = ('round', 'round') if corners == 'round' else ('square', 'miter')
    out = []
    for element, paint in SCENES[name]:
        width = '' if 'stroke-width' in element else f' stroke-width="{4 if style == "flat" else 3}"'
        if paint == 'line':
            out.append(f'{element} stroke="{colours["ink"]}"{width}/>')
        elif style == 'flat':
            fill = lighter(colours['brand']) if paint == 'paper' else colours[paint]   # white would vanish on a page
            out.append(f'{element} fill="{fill}"/>')
        else:                                   # outlines; only the brand and soft shapes keep a fill
            fill = colours[paint] if paint in ('brand', 'soft') else colours['paper']
            edge = 'none' if paint == 'soft' else colours['ink']
            out.append(f'{element} fill="{fill}" stroke="{edge}"{width}/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 180" {attrs} stroke-linecap="{cap}" '
            f'stroke-linejoin="{join}">' + ''.join(out) + '</svg>')
