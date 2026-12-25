import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import events
import sectors

T = json.loads((ROOT / 'assets/strings.en.json').read_text())
OFFERS = [{'title': f'Offer {n}', 'text': 'x'} for n in range(5)]


def everything(offers=(), shape=2):
    return [(events.ROLLUP[0], events.ROLLUP[1] + events.ROLLUP_BASE, events.rollup('Done right', list(offers), 'a.example')),
            (*events.BACKDROP, events.backdrop(360, 100)), (*events.TABLE, events.table_cover('a.example')),
            (*events.LANYARD, events.lanyard(46)), (*events.BADGE, events.badge('Name', 'Role', shape)),
            (*events.CERTIFICATE, events.certificate(T, 'Name', shape))]


class Events(unittest.TestCase):
    def test_part_of_every_identity(self):
        self.assertIn('events', sectors.applications({}))

    def test_boxes_stay_on_the_piece(self):
        for shape in (.8, 2):
            for w, h, parts in everything(OFFERS, shape):
                for el in parts:
                    if el[0] in ('text', 'logo', 'zone', 'rect'):
                        x, y, bw, bh = el[1:5]
                        self.assertTrue(x >= 0 and y >= 0 and x + bw <= w + .1 and y + bh <= h + .1, (w, h, el))

    def test_nothing_to_read_goes_into_the_base_of_the_roll_up(self):
        for offers in ((), OFFERS):
            for el in events.rollup('Done right', list(offers), 'a.example'):
                if el[0] in ('text', 'logo'):
                    self.assertLess(el[2] + el[4], events.ROLLUP[1], el)

    def test_the_roll_up_lists_only_offers_it_was_given(self):
        said = [el[5] for el in events.rollup('Done right', [], 'a.example') if el[0] == 'text']
        self.assertEqual(said, ['Done right', 'a.example'])
        said = [el[5] for el in events.rollup('Done right', OFFERS, 'a.example') if el[0] == 'text']
        self.assertEqual(sum(t.startswith('Offer ') for t in said), 3)

    def test_backdrop_logos_do_not_touch_or_get_cut(self):
        for width in (150, 360, 440):
            logos = [el[1:5] for el in events.backdrop(width, 100) if el[0] == 'logo']
            for i, (x, y, w, h) in enumerate(logos):
                self.assertTrue(x > 0 and x + w < events.BACKDROP[0])
                for ox, oy, ow, oh in logos[i + 1:]:
                    self.assertTrue(x + w < ox or ox + ow < x or y + h < oy or oy + oh < y)

    def test_one_compact_shape_is_never_cropped_on_small_pieces(self):
        for parts in (events.badge('n', 'r', .8), events.certificate(T, 'n', .8)):
            self.assertIn('zone', [el[0] for el in parts])
            self.assertNotIn('art', [el[0] for el in parts])


if __name__ == '__main__':
    unittest.main()
