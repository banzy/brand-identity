"""Flat vehicle drawings for the brand guide: side van, rear van, car, box lorry.

Each function returns (svg_inner, zones): the drawing in its own viewBox, and named rectangles
(x, y, w, h) in that space where livery goes or must stay clear. The caller adds the logo, text
and graphic into those zones, so one drawing serves every brand. Generic outlines, not a
manufacturer's template. Vehicles face right."""


def mix(a, b, t):
    """Blend hex colour a towards b by t (0..1)."""
    a, b = (c.lstrip('#') for c in (a, b))
    a, b = (c if len(c) == 6 else ''.join(ch * 2 for ch in c) for c in (a, b))
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(ca, cb))


DARK_PART, TYRE, RIM, HUB = '#2a2d37', '#15161b', '#d0d4dd', '#555a68'


def _grad(uid, body):
    low = mix(body, '#000000', .14)
    return (f'<defs><linearGradient id="{uid}b" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{body}"/>'
            f'<stop offset=".62" stop-color="{body}"/><stop offset="1" stop-color="{low}"/></linearGradient>'
            f'<linearGradient id="{uid}g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#56658a"/>'
            f'<stop offset="1" stop-color="#2b3552"/></linearGradient></defs>')


def _wheel(cx, cy, r, arch=None, arch_y=None):
    spokes = ''.join(f'<circle cx="{cx + .62 * r * __import__("math").cos(k * 1.2566):.1f}" '
                     f'cy="{cy + .62 * r * __import__("math").sin(k * 1.2566):.1f}" r="{r * .09:.1f}" fill="#8b909e"/>' for k in range(5))
    out = ''
    if arch:
        ay = cy if arch_y is None else arch_y
        out += f'<path d="M{cx - arch} {ay}A{arch} {arch} 0 0 1 {cx + arch} {ay}Z" fill="#1d1f26"/>'
    return (out + f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{TYRE}"/><circle cx="{cx}" cy="{cy}" r="{r * .62:.1f}" fill="{RIM}"/>'
            f'{spokes}<circle cx="{cx}" cy="{cy}" r="{r * .17:.1f}" fill="{HUB}"/>')


def van_side(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    sill = mix(body, '#000000', .22)
    s = _grad(uid, body)
    s += '<ellipse cx="306" cy="227" rx="298" ry="6" fill="#000" opacity=".14"/>'
    # bumpers first, so the body sits over them
    s += (f'<rect x="5" y="170" width="28" height="28" rx="5" fill="{DARK_PART}"/>'
          f'<path d="M576 166H598Q606 166 606 176V190Q606 198 598 198H580Z" fill="{DARK_PART}"/>')
    s += (f'<path d="M14 190V42Q14 16 40 16H392Q408 16 420 28L470 84Q476 92 486 95L578 110Q596 114 598 132L600 176Q600 190 588 190Z" '
          f'fill="url(#{uid}b)" stroke="{edge}" stroke-width="1.6"/>')
    s += f'<path d="M15 180H597" stroke="{sill}" stroke-width="9" opacity=".55"/>' + livery
    # door seams: rear edge of the sliding door, cab door rear and front edges
    for x, y0 in ((198, 24), (350, 22), (478, 98)):
        s += f'<path d="M{x} {y0}V186" stroke="{edge}" stroke-width="1.3"/>'
    s += f'<rect x="14" y="40" width="6" height="52" rx="2" fill="#c8323c"/>'
    # cab glass, with a soft highlight
    s += (f'<path d="M362 28H400Q406 28 410 33L458 80Q461 85 455 85H362Z" fill="url(#{uid}g)" stroke="{edge}" stroke-width="1"/>'
          '<path d="M380 28H396L376 85H362V44Z" fill="#fff" opacity=".13"/>')
    s += ('<path d="M470 52Q485 50 487 57V77Q487 84 480 84H472Z" fill="#2d303a"/><path d="M464 66H471" stroke="#2d303a" stroke-width="3"/>'
          f'<rect x="218" y="92" width="24" height="6" rx="3" fill="#3a3d48"/><rect x="448" y="106" width="22" height="6" rx="3" fill="#3a3d48"/>'
          '<path d="M584 113L597 117Q599 119 599 126L586 124Z" fill="#fff3c8" stroke="#8b8f9a" stroke-width=".8"/>'
          '<rect x="590" y="146" width="8" height="6" rx="1.5" fill="#e0902a"/>')
    s += _wheel(128, 190, 35, 43) + _wheel(498, 190, 35, 43)
    zones = {'rear_panel': (24, 28, 168, 112), 'sliding': (206, 28, 138, 112), 'sill': (178, 142, 272, 42),
             'handle': (218, 92, 24, 6), 'glass': (362, 28, 96, 57), 'seams': (198, 350, 478),
             'arches': ((128, 190, 43), (498, 190, 43)), 'mirror': (466, 50, 22, 34), 'lights': ((14, 40, 6, 52), (584, 112, 15, 14)),
             'body': (14, 16, 586, 174)}
    return s, zones


def van_rear(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    s = _grad(uid, body)
    s += '<ellipse cx="115" cy="227" rx="108" ry="6" fill="#000" opacity=".14"/>'
    s += f'<rect x="34" y="168" width="40" height="56" rx="7" fill="{TYRE}"/><rect x="156" y="168" width="40" height="56" rx="7" fill="{TYRE}"/>'
    s += f'<path d="M8 52H22V80H8Z M208 52H222V80H208Z" fill="#2d303a"/>'
    s += (f'<path d="M22 190V40Q22 16 46 16H184Q208 16 208 40V190Z" fill="url(#{uid}b)" stroke="{edge}" stroke-width="1.6"/>'
          f'<path d="M115 20V186" stroke="{edge}" stroke-width="1.6"/>') + livery
    for x in (32, 122):
        s += f'<rect x="{x}" y="28" width="76" height="62" rx="7" fill="url(#{uid}g)" stroke="{edge}" stroke-width="1"/>'
    s += '<path d="M44 28H58L46 90H32V40Z" fill="#fff" opacity=".12"/><path d="M134 28H148L136 90H122V40Z" fill="#fff" opacity=".12"/>'
    s += ('<rect x="22" y="44" width="8" height="76" rx="3" fill="#c8323c"/><rect x="200" y="44" width="8" height="76" rx="3" fill="#c8323c"/>'
          f'<rect x="104" y="134" width="6" height="16" rx="3" fill="#3a3d48"/><rect x="120" y="134" width="6" height="16" rx="3" fill="#3a3d48"/>'
          f'<path d="M14 168H216Q224 168 224 176V196Q224 204 216 204H14Q6 204 6 196V176Q6 168 14 168Z" fill="{DARK_PART}"/>'
          '<rect x="88" y="176" width="54" height="18" rx="2" fill="#f1f1ec" stroke="#8b8f9a" stroke-width="1"/>')
    zones = {'under_glass': (30, 94, 170, 40), 'handles': (104, 134, 22, 16), 'glass': (32, 28, 166, 62), 'plate': (88, 176, 54, 18), 'body': (22, 16, 186, 174)}
    return s, zones


def car_side(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    s = _grad(uid, body)
    s += '<ellipse cx="190" cy="144" rx="178" ry="5" fill="#000" opacity=".14"/>'
    s += (f'<path d="M16 118V98Q16 86 32 82L84 74Q118 36 164 34H232Q268 36 296 72L338 80Q364 86 366 102V118Z" '
          f'fill="url(#{uid}b)" stroke="{edge}" stroke-width="1.5"/>')
    s += f'<path d="M17 112H365" stroke="{mix(body, "#000000", .22)}" stroke-width="6" opacity=".5"/>' + livery
    s += (f'<path d="M112 70Q132 42 166 40H190V70Z" fill="url(#{uid}g)"/><path d="M200 40H230Q256 42 280 70H200Z" fill="url(#{uid}g)"/>'
          '<path d="M140 70L152 40H162L150 70Z" fill="#fff" opacity=".12"/>')
    for x, y0 in ((124, 72), (195, 40), (274, 72)):
        s += f'<path d="M{x} {y0}V114" stroke="{edge}" stroke-width="1.2"/>'
    s += (f'<rect x="168" y="82" width="15" height="4" rx="2" fill="#3a3d48"/><rect x="240" y="82" width="15" height="4" rx="2" fill="#3a3d48"/>'
          '<path d="M274 66L288 64Q292 66 290 73L276 76Z" fill="#2d303a"/><rect x="16" y="80" width="5" height="16" rx="2" fill="#c8323c"/>'
          '<path d="M350 86L364 92Q366 94 366 100L348 96Z" fill="#fff3c8" stroke="#8b8f9a" stroke-width=".7"/>')
    s += _wheel(88, 118, 24, 30) + _wheel(292, 118, 24, 30)
    zones = {'doors': (130, 80, 128, 32), 'glass': (112, 40, 168, 30), 'handles': ((168, 82, 15, 4), (240, 82, 15, 4)), 'body': (16, 34, 350, 84)}
    return s, zones


def truck_side(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    cab = mix(body, '#000000', .06)
    s = _grad(uid, body)
    s += '<ellipse cx="324" cy="260" rx="310" ry="6" fill="#000" opacity=".14"/>'
    s += f'<rect x="14" y="186" width="620" height="12" fill="{DARK_PART}"/>'
    s += f'<rect x="196" y="204" width="250" height="8" rx="2" fill="#4a4d58"/><rect x="96" y="198" width="10" height="38" fill="{DARK_PART}"/>'
    s += f'<rect x="14" y="22" width="448" height="164" rx="6" fill="url(#{uid}b)" stroke="{edge}" stroke-width="1.6"/>'
    for k in range(1, 8):
        s += f'<path d="M{14 + k * 56} 30V180" stroke="{edge}" stroke-width="1" opacity=".22"/>'
    s += f'<path d="M14 172H462" stroke="{edge}" stroke-width="1.2" opacity=".5"/>' + livery
    s += (f'<path d="M470 198V54Q470 38 486 36H566Q580 36 589 49L627 118Q633 128 633 140V198Z" fill="{cab}" stroke="{edge}" stroke-width="1.6"/>'
          f'<path d="M490 48H562Q570 48 575 56L605 110H490Z" fill="url(#{uid}g)" stroke="{edge}" stroke-width="1"/>'
          '<path d="M510 48H526L508 110H490V64Z" fill="#fff" opacity=".13"/>'
          f'<path d="M486 114V194" stroke="{edge}" stroke-width="1.3"/><rect x="498" y="142" width="20" height="5" rx="2.5" fill="#3a3d48"/>'
          '<path d="M598 70Q612 68 614 75V101Q614 108 608 108H600Z" fill="#2d303a"/>'
          '<rect x="621" y="150" width="11" height="20" rx="3" fill="#fff3c8" stroke="#8b8f9a" stroke-width=".8"/>'
          f'<rect x="596" y="190" width="40" height="16" rx="4" fill="{DARK_PART}"/>'
          f'<rect x="6" y="186" width="22" height="14" rx="3" fill="{DARK_PART}"/><rect x="14" y="140" width="6" height="36" rx="2" fill="#c8323c"/>')
    s += _wheel(150, 222, 36) + _wheel(530, 222, 36, 46, 198)
    zones = {'box': (24, 30, 430, 138), 'sill': (24, 140, 430, 32), 'body': (14, 22, 448, 164)}
    return s, zones
