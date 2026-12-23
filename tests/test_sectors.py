import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import sectors

WORDS = {'wayfinding': ['Reception'], 'wayfinding_restaurant': ['Bar'], 'menu_dish': 'Dish', 'menu_desc': 'd', 'menu_section': 'Section'}


class Sectors(unittest.TestCase):
    def test_sector_adds_its_pages_to_the_defaults_only(self):
        self.assertIn('menu', sectors.applications({'sector': 'restaurant'}))
        self.assertNotIn('menu', sectors.applications({}))
        self.assertEqual(sectors.applications({'sector': 'restaurant', 'applications': ['social']}), ['social'])

    def test_unknown_sector_is_refused(self):
        with self.assertRaises(SystemExit):
            sectors.applications({'sector': 'spaceport'})

    def test_wayfinding_words(self):
        self.assertEqual(sectors.wayfinding({}, WORDS), ['Reception'])
        self.assertEqual(sectors.wayfinding({'sector': 'restaurant'}, WORDS), ['Bar'])
        self.assertEqual(sectors.wayfinding({'sector': 'restaurant', 'wayfinding': list('abcdefg')}, WORDS), list('abcde'))

    def test_placeholder_menu_has_no_invented_price(self):
        prices = {i['price'] for s in sectors.menu_sections({}, WORDS) for i in s['items']}
        self.assertEqual(prices, {'00'})

    def test_long_menu_flows_over_pages_and_keeps_every_dish(self):
        sections = [{'title': f's{i}', 'items': [{'name': 'n', 'desc': 'x' * 100, 'price': '1'}] * 9} for i in range(4)]
        pages = sectors.menu_pages(sections)
        self.assertGreater(len(pages), 1)
        self.assertEqual(sum(1 for p in pages for kind, y, v in p if kind == 'item'), 36)
        for page in pages:
            self.assertNotEqual(page[-1][0], 'section')
            self.assertTrue(all(y < sectors.MENU_BOTTOM for _, y, _ in page))

    def test_a_section_that_fits_a_page_is_not_split(self):
        sections = [{'title': t, 'items': [{'name': 'n', 'price': '1'}] * 9} for t in 'ab']
        pages = sectors.menu_pages(sections)
        self.assertEqual([[v for kind, _, v in p if kind == 'section'] for p in pages], [['a'], ['b']])


if __name__ == '__main__':
    unittest.main()
