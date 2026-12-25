import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import sales
import sectors

T = json.loads((ROOT / 'assets/strings.en.json').read_text())
INFO = {'web': 'a.example', 'phone': '1', 'email': 'a@a.example', 'address': 'Street', 'legal': 'Legal'}
BAND = {'graphic': ('band', 0, .5)}


def everything(words):
    """[(page width, page height, elements)] for every piece of the kit."""
    out = [(210, 297, sales.one_pager(words, INFO, T, 'white')), (148, 210, sales.flyer_front(words, INFO, T, BAND)),
           (148, 210, sales.flyer_back(words, INFO, T))]
    out += [(210, 297, parts) for parts in sales.brochure(words, INFO, T, BAND)]
    return out + [(sales.SLIDE_W, sales.SLIDE_H, slide['elements']) for slide in sales.deck(words, INFO, T, 16)]


def texts(parts):
    return [str(el[5]) for el in parts if el[0] in ('text', 'title', 'subtitle')]


def said(words):
    return ' '.join(t for _, _, parts in everything(words) for t in texts(parts))


class Sales(unittest.TestCase):
    def test_part_of_every_identity(self):
        self.assertIn('sales', sectors.applications({}))

    def test_a_bare_brand_gets_marked_placeholders_and_no_invented_facts(self):
        words, missing = sales.content({'name': 'Acme'}, T)
        self.assertEqual(len(missing), 7)
        self.assertEqual({p['figure'] for p in words['proof']}, {'00'})
        self.assertIn(T['sales_quote_ph'], said(words))

    def test_the_brand_own_words_are_used(self):
        cfg = {'name': 'Acme', 'tagline': 'Done right', 'voice': {'elevator': 'We fix roofs.'},
               'strategy': {'values': ['We turn up']}, 'website': {'services': [{'title': 'Repairs', 'text': 'Same week.'}]}}
        words, missing = sales.content(cfg, T)
        for text in ('Done right', 'We fix roofs.', 'We turn up', 'Repairs'):
            self.assertIn(text, said(words))
        self.assertNotIn(T['sales_f_offer'], missing)

    def test_six_offers_are_all_shown_and_any_more_are_counted(self):
        offer = [{'title': f'Offer number {n}', 'text': 'x'} for n in range(8)]
        words, _ = sales.content({'name': 'Acme', 'sales': {'offer': offer}}, T)
        self.assertEqual(words['left_out'], {'offer': 2})
        for parts in (sales.one_pager(words, INFO, T, None), sales.flyer_back(words, INFO, T)):
            self.assertEqual(sum(t.startswith('Offer number') for t in texts(parts)), 6)

    def test_boxes_stay_on_the_page(self):
        words, _ = sales.content({'name': 'Acme'}, T)
        for width, height, parts in everything(words):
            for el in parts:
                if el[0] in ('text', 'title', 'subtitle', 'rect'):
                    x, y, w, h = el[1:5]
                    self.assertTrue(x >= 0 and y >= 0 and x + w <= width + .01 and y + h <= height + .01, el)

    def test_texts_in_a_set_share_one_size(self):
        fit = lambda words, w, h, pt, role, leading, where: pt - len(words)
        parts = [('text', 0, 0, 10, 5, 'a', 20, 'body', 'dark', 'left'), ('text', 20, 0, 10, 5, 'abcd', 20, 'body', 'dark', 'left')]
        self.assertEqual([el[6] for el in sales.level(parts, fit, 'x')], [16, 16])


class MultiPagePdf(unittest.TestCase):
    def test_book_has_one_page_per_piece(self):
        try:
            import editable as E
        except ImportError:
            self.skipTest('fontTools is not installed')
        pieces = [E.Piece(f'p{n}', 210, 297, 'mm', 3) for n in range(3)]
        for p in pieces:
            p.rect(0, 0, 210, 297, '#112233')
        data = E.book(pieces, 'Book')
        self.assertEqual(len(re.findall(rb'/Type /Page\b(?!s)', data)), 3)
        self.assertIn(b'/Count 3', data)


if __name__ == '__main__':
    unittest.main()
