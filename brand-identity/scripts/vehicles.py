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
    out = ''
    if arch:
        ay = cy if arch_y is None else arch_y
        out += f'<path d="M{cx - arch} {ay}A{arch} {arch} 0 0 1 {cx + arch} {ay}Z" fill="#252d35"/>'
    return out + _fleet_wheel(cx, cy, r, commercial=True)


def van_side(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    sill = mix(body, '#000000', .22)
    s = _grad(uid, body)
    s += '<ellipse cx="306" cy="227" rx="294" ry="4" fill="#17232d" opacity=".10"/>'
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
    # Fine trim, neutral headlight glass and highlights retain the original silhouette.
    s += ('<path d="M40 22H389" stroke="#fff" stroke-opacity=".35" stroke-width="1.2"/>'
          '<path d="M205 86H341" stroke="#fff" stroke-opacity=".18" stroke-width="1"/>'
          '<path d="M362 87H454" stroke="#b7c1ca" stroke-width="1"/>'
          '<path d="M476 56H482V77" fill="none" stroke="#667581" stroke-width="1"/>'
          '<path d="M584 113L597 117Q599 119 599 126L586 124Z" fill="#dee7ed" stroke="#8b9aa5" stroke-width=".8"/>'
          '<path d="M587 116L596 119" stroke="#fff" stroke-width="1.5"/>'
          '<path d="M581 174H598M582 179H598" stroke="#87939d" stroke-width="1.2"/>'
          '<path d="M179 187H449" stroke="#7c8791" stroke-opacity=".5" stroke-width="2"/>')
    s += _wheel(128, 190, 35, 43) + _wheel(498, 190, 35, 43)
    zones = {'rear_panel': (24, 28, 168, 112), 'sliding': (206, 28, 138, 112), 'sill': (178, 142, 272, 42),
             'handle': (218, 92, 24, 6), 'glass': (362, 28, 96, 57), 'seams': (198, 350, 478),
             'arches': ((128, 190, 43), (498, 190, 43)), 'mirror': (466, 50, 22, 34), 'lights': ((14, 40, 6, 52), (584, 112, 15, 14)),
             'body': (14, 16, 586, 174)}
    return s, zones


def van_rear(uid, body, livery=''):
    edge = mix(body, '#000000', .30)
    s = _grad(uid, body)
    s += '<ellipse cx="115" cy="227" rx="106" ry="4" fill="#17232d" opacity=".10"/>'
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
    # Rear hardware sits outside the logo and website zones.
    s += ('<path d="M47 22H183" stroke="#fff" stroke-opacity=".35" stroke-width="1.2"/>'
          '<rect x="99" y="19" width="32" height="3" rx="1" fill="#bf3545"/>'
          '<path d="M25 51V91M203 51V91" stroke="#f27c86" stroke-width="2"/>'
          '<path d="M24 99H28V111H24Z M202 99H206V111H202Z" fill="#e2e8eb"/>'
          '<path d="M35 173H76M154 173H195" stroke="#687580" stroke-width="2"/>'
          '<path d="M35 178H76M154 178H195" stroke="#687580" stroke-width="1"/>'
          '<rect x="23" y="189" width="18" height="4" rx="1" fill="#b83243"/>'
          '<rect x="189" y="189" width="18" height="4" rx="1" fill="#b83243"/>'
          '<path d="M41 207V219M66 207V219M163 207V219M188 207V219" stroke="#343b43" stroke-width="1.5"/>')
    zones = {'under_glass': (30, 94, 170, 40), 'handles': (104, 134, 22, 16), 'glass': (32, 28, 166, 62), 'plate': (88, 176, 54, 18), 'body': (22, 16, 186, 174)}
    return s, zones


def _fleet_wheel(cx, cy, r, commercial=False):
    """Layered tyres and machined rims, sized for the small fleet illustrations."""
    from math import cos, sin, pi
    s = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#171b20"/>'
         f'<circle cx="{cx}" cy="{cy}" r="{r * .88}" fill="none" stroke="#343a40" stroke-width="{r * .055}"/>'
         f'<circle cx="{cx}" cy="{cy}" r="{r * .66}" fill="#b7bec4"/>'
         f'<circle cx="{cx}" cy="{cy}" r="{r * .56}" fill="#414a53"/>')
    if commercial:
        s += f'<circle cx="{cx}" cy="{cy}" r="{r * .46}" fill="#c6ccd1"/>'
        for k in range(8):
            a = k * pi / 4
            s += f'<circle cx="{cx + cos(a) * r * .35}" cy="{cy + sin(a) * r * .35}" r="{r * .065}" fill="#525d67"/>'
    else:
        for k in range(5):
            s += (f'<path d="M-2 -3L-4 {-r * .53}L0 {-r * .58}L3 -5L7 {r * .13}L3 {r * .22}Z" '
                  f'transform="translate({cx} {cy}) rotate({k * 72})" fill="#dce1e5"/>')
    s += (f'<circle cx="{cx}" cy="{cy}" r="{r * .21}" fill="#909ba5"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{r * .12}" fill="#dce1e5"/>')
    return s


def car_side(uid, body, livery=''):
    edge = mix(body, '#17232d', .38)
    # A contemporary estate: low roof, long wheelbase and short overhangs.
    outline = ('M17 112L18 89Q18 81 29 77L61 70L96 42Q106 34 125 33'
               'H213Q231 33 246 43L284 68L335 75Q353 78 360 89L365 104'
               'V116L329 119C328 80 275 80 273 120H112C111 80 58 80 57 118'
               'H27Q17 118 17 112Z')
    s = _grad(uid, body)
    s += (f'<defs><clipPath id="{uid}paint"><path d="{outline}"/></clipPath></defs>'
          '<ellipse cx="191" cy="143" rx="173" ry="3" fill="#17232d" opacity=".10"/>'
          '<path d="M40 107H340V121H40Z" fill="#20262c"/>')
    s += _fleet_wheel(85, 118, 24) + _fleet_wheel(301, 118, 24)
    s += f'<path d="{outline}" fill="url(#{uid}b)" stroke="{edge}" stroke-width=".9"/>'
    s += (f'<g clip-path="url(#{uid}paint)">{livery}</g>'
          f'<path d="M114 116H271" stroke="{edge}" stroke-width="2"/>'
          '<path d="M117 113H268" stroke="#fff" stroke-opacity=".6" stroke-width="1"/>')
    # Glazing follows the roof; slim pillars and bright trim give it scale.
    s += (f'<path d="M72 69L102 45Q111 39 126 39H211Q226 39 241 49L269 68Z" fill="url(#{uid}g)" stroke="{edge}" stroke-width="1.3"/>'
          '<path d="M79 67L106 46Q113 42 125 42H159L142 67Z" fill="#fff" opacity=".10"/>'
          '<path d="M193 41H211Q225 41 238 50L261 66H183Z" fill="#fff" opacity=".06"/>'
          '<path d="M119 40L109 69M183 39V69" stroke="#26313d" stroke-width="4"/>'
          '<path d="M72 70H271" stroke="#c2c9ce" stroke-width="1.3"/>')
    s += (f'<path d="M110 72L106 85L115 109Q116 111 121 111H180V72M185 72V111H264Q270 110 272 103L277 78L269 70" fill="none" stroke="{edge}" stroke-width=".65"/>'
          f'<path d="M27 81Q161 77 275 77L343 83" fill="none" stroke="{edge}" stroke-opacity=".5" stroke-width=".7"/>'
          '<path d="M32 79L62 75M289 72L334 79" stroke="#fff" stroke-opacity=".7" stroke-width="1"/>')
    for x in (161, 248):
        s += f'<rect x="{x}" y="78" width="13" height="2.5" rx="1.25" fill="{edge}"/>'
    s += ('<path d="M264 67L270 65L281 67Q284 69 281 73H269Z" fill="#29333c"/>'
          '<path d="M270 65L279 66" stroke="#909ba5" stroke-width="1"/>'
          '<path d="M19 82L42 79L39 84L19 87Z" fill="#b82438"/>'
          '<path d="M20 83L37 81" stroke="#ff7181" stroke-width="1"/>'
          '<path d="M337 81L355 86L359 92L339 89L331 85Z" fill="#dce7eb" stroke="#8c9ba6" stroke-width=".6"/>'
          '<path d="M336 84L354 88" stroke="#fff" stroke-width="1.5"/>'
          '<path d="M349 103L363 102V111H347Z" fill="#303b44"/>'
          '<path d="M22 106H39M330 115H358" stroke="#53606a" stroke-width="2"/>')
    zones = {'doors': (121, 86, 139, 23), 'logo': (193, 86, 68, 23),
             'glass': (72, 39, 197, 31), 'handles': ((161, 78, 13, 3), (248, 78, 13, 3)),
             'body': (17, 33, 348, 87)}
    return s, zones


def truck_side(uid, body, livery=''):
    edge = mix(body, '#17232d', .36)
    cab = mix(body, '#ffffff', .06)
    # Cab-over rigid delivery truck. The box is a clean, uninterrupted print area.
    s = _grad(uid, body)
    s += '<ellipse cx="324" cy="260" rx="306" ry="4" fill="#17232d" opacity=".10"/>'
    s += ('<path d="M22 191H617V204H22Z" fill="#303841"/>'
          '<path d="M63 202V236H73V203M182 201V235H189V201" fill="#222a32"/>'
          '<rect x="211" y="203" width="98" height="32" rx="4" fill="#525e68"/>'
          '<path d="M224 205V231M295 205V231" stroke="#a8b1b8" stroke-width="3"/>'
          '<rect x="325" y="207" width="103" height="27" rx="3" fill="#303a44"/>'
          '<path d="M199 239H454M199 226H454" stroke="#a1aab2" stroke-width="4"/>'
          '<path d="M210 213V242M442 213V242" stroke="#737f89" stroke-width="3"/>')
    s += '<path d="M506 224V205C509 166 585 166 590 205V224Z" fill="#202830"/>'
    s += _fleet_wheel(132, 224, 33, True) + _fleet_wheel(548, 224, 33, True)
    s += (f'<rect x="16" y="22" width="446" height="169" rx="2" fill="url(#{uid}b)" stroke="{edge}" stroke-width="1.2"/>'
          f'<defs><clipPath id="{uid}box"><rect x="21" y="27" width="436" height="157"/></clipPath></defs>'
          f'<g clip-path="url(#{uid}box)">{livery}</g>'
          '<path d="M18 24H460M18 188H460" stroke="#bfc8cf" stroke-width="4"/>'
          '<path d="M19 28V185M458 28V185" stroke="#d5dce1" stroke-width="3"/>'
          '<path d="M22 29H454" stroke="#fff" stroke-opacity=".45" stroke-width="1"/>')
    for x in (25, 454):
        for y in (35, 76, 117, 177):
            s += f'<circle cx="{x}" cy="{y}" r=".9" fill="#73818d"/>'
    # Tall, near-vertical cab with a separate windscreen and side window.
    s += (f'<path d="M475 196V57Q475 43 489 41H565Q578 42 585 54L610 108Q618 121 619 138V192L611 205H588'
          f'C585 166 510 166 507 205H475Z" fill="{cab}" stroke="{edge}" stroke-width="1.2"/>'
          f'<path d="M487 65Q487 56 494 55H545L563 104H487Z" fill="url(#{uid}g)" stroke="{edge}" stroke-width="1"/>'
          '<path d="M550 55H563Q569 55 574 64L594 105H569Z" fill="#25323e"/>'
          '<path d="M494 58H518L499 101H490V65Z" fill="#fff" opacity=".12"/>'
          f'<path d="M484 110H565L580 132V162M484 110V186H503" fill="none" stroke="{edge}" stroke-width=".9"/>'
          '<rect x="490" y="119" width="17" height="4" rx="2" fill="#283640"/>'
          f'<path d="M480 48H564M479 151H510" stroke="#fff" stroke-opacity=".25" stroke-width="1.2"/>'
          '<path d="M574 91L601 88V118" fill="none" stroke="#28333d" stroke-width="3"/>'
          '<rect x="595" y="82" width="11" height="29" rx="3" fill="#26333e"/>'
          '<path d="M598 86V105" stroke="#667884" stroke-width="1.3"/>'
          '<path d="M607 135H618V163H608Z" fill="#35434e"/>'
          '<path d="M609 140H617M609 146H617M609 152H617" stroke="#7c8a95" stroke-width="1.5"/>'
          '<path d="M598 170H619V180H597Z" fill="#e2eaf0" stroke="#7f8e98" stroke-width=".8"/>'
          '<path d="M601 173H616" stroke="#fff" stroke-width="2"/>'
          '<path d="M590 190H623V203Q623 207 618 207H590Z" fill="#303c47"/>'
          '<path d="M477 198H505M477 189H505" stroke="#8996a0" stroke-width="3"/>'
          '<path d="M510 202C515 170 582 170 587 202" fill="none" stroke="#303c47" stroke-width="5"/>'
          '<rect x="10" y="190" width="22" height="10" rx="2" fill="#333e48"/>'
          '<rect x="16" y="173" width="5" height="12" rx="1" fill="#c52f42"/>')
    for x in (40, 236, 436):
        s += f'<rect x="{x}" y="182" width="9" height="3" rx="1" fill="#edac4c"/>'
    zones = {'box': (30, 34, 414, 137), 'logo': (52, 43, 360, 85),
             'web': (232, 143, 310, 24), 'sill': (21, 153, 436, 18), 'body': (16, 22, 446, 169)}
    return s, zones
