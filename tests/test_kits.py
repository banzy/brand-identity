import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import kits
import sectors


class Kits(unittest.TestCase):
    def test_pieces_stay_inside_themselves_and_the_page(self):
        for sector, pieces in kits.KITS.items():
            self.assertIn(sector, sectors.SECTORS)
            for p in pieces:
                x, y, w = p['at']
                self.assertTrue(x + w <= 279 and y + w * p['h'] / p['w'] <= 192, (p['name'], 'leaves the page'))
                for el in p['elements']:
                    if el[0] == 'logo':
                        self.assertTrue(el[1] + el[3] <= p['w'] and el[2] + el[4] <= p['h'], (p['name'], el))

    def test_pieces_do_not_overlap_on_the_page(self):
        for sector, pieces in kits.KITS.items():
            boxes = [(p['name'], p['at'][0], p['at'][1], p['at'][2], p['at'][2] * p['h'] / p['w'] + 6) for p in pieces]
            for i, a in enumerate(boxes):
                for b in boxes[i + 1:]:
                    apart = a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1] or a[2] + a[4] <= b[2] or b[2] + b[4] <= a[2]
                    self.assertTrue(apart, (sector, a[0], b[0]))

    def test_every_word_exists(self):
        strings = json.loads((ROOT / 'assets/strings.en.json').read_text())
        for sector, pieces in kits.KITS.items():
            self.assertIn(f't_{sector}', strings)
            self.assertIn(f'wayfinding_{sector}', strings)
            for p in pieces:
                self.assertIn(p['cap'], strings)
                for el in p['elements']:
                    if el[0] == 'text' and not el[5].startswith('@'):
                        self.assertIn(el[5], strings)


if __name__ == '__main__':
    unittest.main()
