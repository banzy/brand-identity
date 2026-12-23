"""A small interface icon set on one 24-unit grid. One stroke weight, and ends and corners that are either round
or square, chosen to match the logo. build_templates.py writes the SVG files, build_guide.py shows the same drawings.

brand.json: "icons": {"style": "round" | "square", "weight": 2, "names": [...]}, or false for no icons."""

# @ stands for the corner radius of a box
SHAPES = {
    'phone': '<path d="M5 3H9L11 8L8.5 9.5A12 12 0 0 0 14.5 15.5L16 13L21 15V19A2 2 0 0 1 19 21A16 16 0 0 1 3 5A2 2 0 0 1 5 3Z"/>',
    'mail': '<rect x="3" y="5" width="18" height="14" rx="@"/><path d="M3.5 6.5L12 13L20.5 6.5"/>',
    'pin': '<path d="M12 21C8 16.5 5 13.5 5 10A7 7 0 0 1 19 10C19 13.5 16 16.5 12 21Z"/><circle cx="12" cy="10" r="2.5"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7V12L15.5 14"/>',
    'calendar': '<rect x="3" y="5" width="18" height="16" rx="@"/><path d="M3 10H21M8 3V7M16 3V7"/>',
    'user': '<circle cx="12" cy="8" r="4"/><path d="M4 21C4 16.5 7.5 14.5 12 14.5S20 16.5 20 21"/>',
    'search': '<circle cx="11" cy="11" r="7"/><path d="M16 16L21 21"/>',
    'menu': '<path d="M4 7H20M4 12H20M4 17H20"/>',
    'arrow': '<path d="M4 12H20M14 6L20 12L14 18"/>',
    'check': '<path d="M4 12.5L9.5 18L20 7"/>',
    'close': '<path d="M6 6L18 18M18 6L6 18"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11V17M12 7.4V7.6"/>',
    'cart': '<path d="M3 4H6L8.5 15H18L20.5 7H7"/><circle cx="9.5" cy="19" r="1.3"/><circle cx="17" cy="19" r="1.3"/>',
    'share': '<circle cx="18" cy="5.5" r="2.5"/><circle cx="6" cy="12" r="2.5"/><circle cx="18" cy="18.5" r="2.5"/><path d="M8.3 10.8L15.7 6.7M8.3 13.2L15.7 17.3"/>',
    'download': '<path d="M12 4V15M7 10.5L12 15.5L17 10.5M4 20H20"/>',
    'home': '<path d="M4 11L12 4L20 11M6 10V20H18V10M10 20V15H14V20"/>',
    'globe': '<circle cx="12" cy="12" r="9"/><path d="M3 12H21M12 3C8 8 8 16 12 21M12 3C16 8 16 16 12 21"/>',
    'gift': '<rect x="3" y="8" width="18" height="4" rx="@"/><path d="M5 12V21H19V12M12 8V21M12 8C9 8 7 6.5 8 4.5S11.500 4 12 8C12.500 4 15 2.500 16 4.500S15 8 12 8"/>',
    'bag': '<path d="M5 8H19L20 21H4ZM9 11V6A3 3 0 0 1 15 6V11"/>',
    'tag': '<path d="M3 12V3H12L21 12L12 21Z"/><circle cx="7.5" cy="7.5" r="1.3"/>',
    'wrench': '<path d="M14.500 6A4.500 4.500 0 0 1 20 4.500L17 7.500L17.500 9.500L19.500 10L22 7A4.500 4.500 0 0 1 16 12.500L7.500 21L4 17.500L12.500 9A4.500 4.500 0 0 1 14.500 6Z"/>',
    'helmet': '<path d="M4 17V14A8 8 0 0 1 20 14V17M2 17H22V20H2ZM9.500 7V12M14.500 7V12"/>',
    'document': '<path d="M5 3H14L19 8V21H5ZM14 3V8H19M8 13H16M8 17H14"/>',
    'shield': '<path d="M12 3L20 6V11C20 16 17 19.500 12 21C7 19.500 4 16 4 11V6ZM8.500 12L11 14.500L15.500 9.500"/>',
    'cutlery': '<path d="M7 3V21M4.500 3V8A2.500 2.500 0 0 0 9.500 8V3M17 21V3C14.500 4 14 9 14 14H17"/>',
    'cup': '<path d="M5 9H17V15A5 5 0 0 1 12 20H10A5 5 0 0 1 5 15ZM17 10H18A2.500 2.500 0 0 1 18 15H16.500M9 3V6M13 3V6"/>',
    'glass': '<path d="M6 4H18C18 9 15.500 12 12 12S6 9 6 4ZM12 12V20M8 20H16"/>',
    'fish': '<path d="M7 12C9 8 11.500 6.500 14.500 6.500S20 10 21 12C20 14 17.500 17.500 14.500 17.500S9 16 7 12L3 8V16L7 12"/><path d="M16.500 10.400V10.600"/>',
}
GENERAL = ['home', 'search', 'menu', 'arrow', 'check', 'close', 'info', 'user', 'phone', 'mail', 'pin', 'clock',
           'calendar', 'cart', 'share', 'download', 'globe', 'gift']
BY_SECTOR = {'restaurant': ['cutlery', 'cup', 'glass', 'fish'], 'shop': ['bag', 'tag'],
             'trades': ['wrench', 'helmet'], 'practice': ['document', 'shield']}


def settings(cfg):
    """(names, style, weight), or None when the brand asked for no icons."""
    own = cfg.get('icons', {})
    if own is False:
        return None
    style, weight = own.get('style', 'round'), own.get('weight', 2)
    names = own.get('names') or GENERAL + BY_SECTOR.get(cfg.get('sector'), [])
    if style not in ('round', 'square'):
        raise SystemExit(f'ERROR: icons.style must be round or square, not {style!r}')
    if not 1 <= weight <= 3:
        raise SystemExit('ERROR: icons.weight must be between 1 and 3: lighter breaks up small, heavier fills in')
    unknown = [n for n in names if n not in SHAPES]
    if unknown:
        raise SystemExit(f'ERROR: no icon called {", ".join(unknown)}; there are {", ".join(sorted(SHAPES))}')
    return names, style, weight


def svg(name, colour, style='round', weight=2, attrs=''):
    cap, join, radius = ('round', 'round', 2.5) if style == 'round' else ('square', 'miter', 0)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" {attrs} fill="none" stroke="{colour}" '
            f'stroke-width="{weight}" stroke-linecap="{cap}" stroke-linejoin="{join}">'
            + SHAPES[name].replace('@', str(radius)) + '</svg>')
