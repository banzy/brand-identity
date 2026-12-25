"""Sector kits: the pieces a kind of business obviously needs, with words that fit it.

"sector" in brand.json adds the kit's pages to the default applications (an explicit "applications" list is left
as it is: name the kit's pages there) and gives the wayfinding sign that sector's words. Both builders read this."""
DEFAULT = ['architecture', 'stationery', 'envelopes', 'documents', 'email', 'social', 'signage', 'vehicles', 'merch', 'sales', 'events', 'ads']
SECTORS = {'restaurant': ['menu', 'table', 'uniforms'],     # cafés and bars too
           'shop': ['packaging', 'shop'],                    # bakeries and food producers too
           'trades': ['trades'],                             # construction and logistics
           'practice': ['practice']}                         # clinics and professional services

# the menu, on A4: where its text starts and must end, in mm
MENU_TOP, MENU_BOTTOM, MENU_PER_LINE = 70, 272, 68


def name_of(cfg):
    sector = cfg.get('sector')
    if sector and sector not in SECTORS:
        raise SystemExit(f'ERROR: unknown sector {sector!r}; choose from {", ".join(SECTORS)}, or leave it out')
    return sector


def applications(cfg):
    return cfg.get('applications', DEFAULT + SECTORS.get(name_of(cfg), []))


def wayfinding(cfg, strings):
    """The client's own words, else the sector's, else the general ones. At most five fit the panel."""
    words = cfg.get('wayfinding') or strings.get(f'wayfinding_{name_of(cfg)}') or strings['wayfinding']
    return words[:5]


def menu_sections(cfg, strings):
    """The client's menu, or clearly marked placeholders: dishes and prices are never invented."""
    given = (cfg.get('menu') or {}).get('sections')
    if given:
        return given
    item = {'name': strings['menu_dish'], 'desc': strings['menu_desc'], 'price': '00'}
    return [{'title': f'{strings["menu_section"]} {i}', 'items': [item] * 3} for i in (1, 2, 3)]


def menu_pages(sections):
    """Flow the menu over as many A4 pages as it needs: [[(kind, y_mm, value), ...], ...].
    A section that fits on a page stays together. A longer one breaks between dishes, repeating its title."""
    pages, y = [[]], MENU_TOP

    def height(item):
        lines = -(-len(item.get('desc', '')) // MENU_PER_LINE)
        return 7 + 4.6 * lines + 5

    for section in sections:
        items = section.get('items', [])
        whole = 13 + sum(map(height, items))
        need = whole if whole <= MENU_BOTTOM - MENU_TOP else 13 + (height(items[0]) if items else 0)
        if pages[-1] and y + need > MENU_BOTTOM:
            pages.append([])
            y = MENU_TOP
        pages[-1].append(('section', y, section.get('title', '')))
        y += 13
        for item in items:
            if y + height(item) > MENU_BOTTOM:
                pages.append([('section', MENU_TOP, section.get('title', ''))])
                y = MENU_TOP + 13
            pages[-1].append(('item', y, item))
            y += height(item)
        y += 6
    return pages
