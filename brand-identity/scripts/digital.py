"""Design tokens for a brand, in the Design Tokens Community Group format (2025.10).

Pure functions: brand.json in, a dict out. Only what the format fixes for sure is written: colours
(an object with colorSpace and components, with the hex beside it) and typefaces. Aliases use the
format's own "{group.token}" reference syntax."""
import re

from common import norm, rgb


def slug(text):
    return re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-') or 'colour'


def colour_token(hex_value, description=''):
    c = norm(hex_value)
    token = {'$type': 'color', '$value': {'colorSpace': 'srgb', 'components': [round(v / 255, 4) for v in rgb(c)], 'hex': c}}
    if description:
        token['$description'] = description
    return token


def build(cfg):
    palette = cfg.get('palette') or [{'name': 'Primary', 'hex': cfg['colours']['primary']}, {'name': 'Dark', 'hex': cfg['colours']['dark']}]
    colours, by_hex = {}, {}
    for p in palette:
        key = slug(p['name'])
        n = 2
        while key in colours:
            key, n = f'{slug(p["name"])}-{n}', n + 1
        colours[key] = colour_token(p['hex'], p.get('role', ''))
        by_hex.setdefault(norm(p['hex']), key)
    out = {'color': colours}
    roles = (cfg.get('digital') or {}).get('roles', [])
    if roles:
        group = {}
        for r in roles:
            h = norm(r['hex'])
            token = colour_token(h)
            if h in by_hex:
                token = {'$type': 'color', '$value': '{color.' + by_hex[h] + '}'}
            group[slug(r['role'])] = token
        out['role'] = group
    fonts = {}
    for role in ('heading', 'body'):
        f = cfg.get('fonts', {}).get(role)
        if f:
            fonts[role] = {'$type': 'fontFamily', '$value': f['family']}
    if fonts:
        out['font'] = fonts
    return out
