"""Sector kits described once, as data: build_guide.py and build_templates.py both draw from this, so the page and
the editable file cannot drift apart.

A piece: name (file), cap (string key), w and h in mm, ground, bleed, round (cut as a circle), at = (x, y, width)
on the guide page, and elements:
  ('logo', x, y, w, h, mode, align)                    mode: brand | symbol | lockup
  ('text', x, y, max_w, pt, words, role, align)        words: a string key, or @web, @phone, @tag
  ('line', x, y, x2)
  ('graphic', mode, fx, fy)                            as in styles.py
Positions are mm on the piece; a text's y is the top of its first line."""


def L(x, y, w, h, mode='brand', align='left top'):
    return ('logo', x, y, w, h, mode, align)


def T(x, y, w, pt, words, role='body', align='left'):
    return ('text', x, y, w, pt, words, role, align)


def P(name, cap, w, h, ground, at, elements, bleed=3, round=False):
    return dict(name=name, cap=cap, w=w, h=h, ground=ground, at=at, elements=elements, bleed=bleed, round=round)


KITS = {
    'shop': [
        P('price-tag', 'kit_price_tag', 55, 90, 'light', (18, 46, 55),
          [L(13, 12, 29, 18, 'brand', 'center'), ('line', 8, 38, 47), T(8, 45, 39, 11, 'kit_product', 'heading'),
           T(8, 54, 39, 8, 'kit_detail'), T(8, 68, 39, 30, 'kit_price', 'heading')]),
        P('shelf-label', 'kit_shelf', 100, 40, 'white', (82, 46, 100),
          [L(7, 10, 20, 20, 'symbol', 'center'), T(34, 9, 40, 12, 'kit_product', 'heading'), T(34, 18, 40, 8, 'kit_detail'),
           T(93, 14, 22, 20, 'kit_price', 'heading', 'right')]),
        P('sticker', 'kit_sticker', 60, 60, 'primary', (192, 46, 64), [L(12, 12, 36, 36, 'symbol', 'center')], round=True),
        P('window-vinyl', 'kit_window', 900, 300, 'dark', (82, 124, 180),
          [L(70, 60, 380, 180, 'brand', 'left center'), T(540, 80, 300, 90, 'kit_hours', 'heading'),
           T(540, 135, 300, 70, 'kit_hours_1'), T(540, 170, 300, 70, 'kit_hours_2'), T(540, 205, 300, 70, '@web')], bleed=0),
    ],
    'trades': [
        P('site-hoarding', 'kit_hoarding', 2440, 1220, 'dark', (18, 46, 200),
          [L(140, 130, 900, 330, 'brand', 'left top'), T(140, 600, 1300, 330, '@tag', 'heading'),
           T(140, 1010, 1200, 220, '@phone', 'heading'), T(140, 1110, 1200, 170, '@web'), ('graphic', 'side', .66, 0)], bleed=0),
        P('hivis-back', 'kit_hivis', 280, 200, 'hivis', (18, 155, 48), [L(20, 25, 240, 150, 'brand', 'center')], bleed=0),
        P('hardhat-decal', 'kit_hardhat', 100, 45, 'white', (76, 155, 72), [L(12, 8, 76, 29, 'brand', 'center')], bleed=0),
        P('equipment-decal', 'kit_equipment', 100, 60, 'dark', (158, 155, 58),
          [L(8, 8, 44, 20, 'brand', 'left top'), T(8, 36, 84, 9, 'kit_found'), T(8, 43, 84, 14, '@phone', 'heading')], bleed=0),
    ],
    'practice': [
        P('report-cover', 'kit_report', 210, 297, 'dark', (18, 46, 99),
          [L(22, 24, 90, 45, 'brand', 'left top'), T(22, 110, 166, 34, 'kit_report_title', 'heading'),
           T(22, 150, 166, 13, 'kit_report_sub'), ('graphic', 'corner', .3, .62)]),
        P('appointment-card', 'kit_appointment', 85, 55, 'white', (126, 46, 85),
          [L(7, 6, 36, 13), T(7, 24, 70, 9, 'kit_your_appointment', 'heading'),
           T(7, 33, 20, 7, 'kit_date'), ('line', 24, 36, 78), T(7, 39.5, 20, 7, 'kit_time'), ('line', 24, 42.5, 78),
           T(7, 46, 20, 7, 'kit_with'), ('line', 24, 49, 78)]),
        P('name-badge', 'kit_badge', 90, 55, 'white', (126, 112, 85),
          [L(8, 7, 44, 14), T(8, 29, 74, 15, 'person', 'heading'), T(8, 39, 74, 9, 'role')]),
        P('door-sign', 'kit_door', 200, 100, 'light', (218, 46, 61),
          [T(16, 24, 130, 40, 'kit_room', 'heading'), T(16, 62, 100, 18, 'kit_room_number'), L(142, 58, 44, 28, 'symbol', 'right bottom')], bleed=0),
    ],
}
# where the page's rule paragraph goes: (x, y, width)
RULE_AT = {'shop': (18, 146, 55), 'trades': (226, 46, 53), 'practice': (218, 94, 61)}
HIVIS = '#d7f205'
