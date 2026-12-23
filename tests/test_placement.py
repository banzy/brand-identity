import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
from common import brand_text_on, card_logo_width, contrast, fitted, keep_clear, overlap

try:
    import editable as E
except ImportError:
    E = None


class Placement(unittest.TestCase):
    zone = (55, 36, 28, 18)          # the graphic's corner on the business card

    def test_a_clear_layout_is_left_alone(self):
        self.assertEqual(keep_clear(self.zone, 1.5, (14, 23, 57, 6), 1), self.zone)

    def test_art_moves_out_of_the_logo_clear_space(self):
        logo = (26, 12, 33, 28)
        self.assertGreater(overlap(logo, fitted(self.zone, 2.4), 5), 0)
        moved = keep_clear(self.zone, 2.4, logo, 5)
        self.assertLessEqual(overlap(logo, fitted(moved, 2.4), 5), 1e-9)

    def test_art_is_left_out_when_there_is_no_room(self):
        self.assertIsNone(keep_clear(self.zone, 2.4, (0, 0, 85, 55), 2))

    def test_brand_dark_is_used_only_when_it_reads(self):
        self.assertEqual(brand_text_on('#f2644b', '#12304a', 3), '#12304a')
        self.assertGreaterEqual(contrast('#f2644b', brand_text_on('#f2644b', '#12304a')), 4.5)

    def test_a_name_without_symbol_keeps_its_minimum_on_a_card(self):
        self.assertEqual(card_logo_width({'min_size': {'primary': {'mm': 35}}}, 'primary'), 35)
        self.assertEqual(card_logo_width({}, 'symbol'), 15)


@unittest.skipUnless(E, 'needs fontTools')
class Cropping(unittest.TestCase):
    def piece(self, x):
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d) / 'g.svg'
            f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><rect x="{x}" y="10" width="40" height="20" fill="#123456"/></svg>')
            p = E.Piece('t', 85, 55, 'mm', 3)
            p.art(E.Art(str(f)), 0, 0, 85, 55, 'Graphic', label='Graphic')
            return p

    def test_art_past_its_canvas_is_cropped(self):
        self.assertIn('clip-path="url(#Graphic-crop)"', self.piece(80).svg())

    def test_art_inside_its_canvas_stays_plain(self):
        self.assertNotIn('clipPath', self.piece(20).svg())


if __name__ == '__main__':
    unittest.main()
