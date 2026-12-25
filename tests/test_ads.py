import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import ads
import sectors

T = json.loads((ROOT / 'assets/strings.en.json').read_text())
BRAND = {'name': 'Acme', 'tagline': 'Done right', 'website': {'cta': {'label': 'Book a visit'}}}


def measure(words, px):
    return .58 * len(words) * px


def every(words, symbol=True, graphic=1.8, least=0):
    """[((w, h), elements)] for every size."""
    return [((w, h), ads.layout(w, h, words, measure, ('primary', 'on-primary'), symbol, graphic, least))
            for w, h in ads.DISPLAY + ads.SOCIAL]


def boxes(parts):
    """The boxes a reader needs: (kind, x, y, w, h)."""
    return [(el[0], *el[1:5]) for el in parts if el[0] in ('logo', 'text', 'button')]


class Ads(unittest.TestCase):
    def test_part_of_every_identity(self):
        self.assertIn('ads', sectors.applications({}))

    def test_the_words_are_the_brand_own(self):
        words = ads.content(BRAND, T)
        self.assertEqual((words['headline'], words['cta'], words['line']), ('Done right', 'Book a visit', ''))
        own = ads.content({**BRAND, 'ads': {'headline': 'Roofs, fixed', 'short': 'Fixed', 'cta': 'Call us'}}, T)
        self.assertEqual((own['headline'], own['short'], own['cta']), ('Roofs, fixed', 'Fixed', 'Call us'))

    def test_a_bare_brand_gets_its_name_and_no_invented_line(self):
        words = ads.content({'name': 'Acme'}, T)
        self.assertEqual((words['headline'], words['line'], words['cta']), ('Acme', '', T['sales_cta']))

    def test_every_size_has_a_logo_and_a_button_on_the_page(self):
        words = ads.content({**BRAND, 'voice': {'elevator': 'We fix roofs.'}}, T)
        for symbol in (True, False):
            for graphic in (0, .8, 1.8):
                for (w, h), parts in every(words, symbol, graphic, 0 if symbol else 100):
                    kinds = [el[0] for el in parts]
                    self.assertEqual((kinds.count('logo'), kinds.count('button')), (1, 1), (w, h))
                    for kind, x, y, bw, bh in boxes(parts):
                        self.assertTrue(bw > 0 and bh > 0, (w, h, kind))
                        self.assertTrue(x >= 0 and y >= 0 and x + bw <= w + 1 and y + bh <= h + 1, (w, h, kind, x, y, bw, bh))

    def test_nothing_overlaps(self):
        words = ads.content({**BRAND, 'voice': {'elevator': 'We fix roofs.'}}, T)
        for symbol in (True, False):
            for (w, h), parts in every(words, symbol, .8, 0 if symbol else 100):
                found = boxes(parts)
                for i, (a, ax, ay, aw, ah) in enumerate(found):
                    for b, bx, by, bw, bh in found[i + 1:]:
                        apart = ax + aw <= bx + 1 or bx + bw <= ax + 1 or ay + ah <= by + 1 or by + bh <= ay + 1
                        self.assertTrue(apart, (w, h, symbol, a, b))

    def test_the_story_keeps_clear_of_the_app_buttons(self):
        for (w, h), parts in every(ads.content(BRAND, T)):
            if (w, h) != (1080, 1920):
                continue
            for kind, x, y, bw, bh in boxes(parts):
                self.assertGreaterEqual(y, h * ads.STORY_TOP - 1, kind)
                self.assertLessEqual(y + bh, h * (1 - ads.STORY_FOOT) + 1, kind)


if __name__ == '__main__':
    unittest.main()
