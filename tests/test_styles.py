import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import styles

SIZES = [(85, 55), (210, 297), (220, 110), (220, 310), (1080, 1080), (1584, 396)]
ASPECTS = [.4, 1, 2.4, 6]


class Styles(unittest.TestCase):
    def test_classic_is_the_default_and_changes_nothing(self):
        for piece in styles.COMPOSE['bold']:
            self.assertIsNone(styles.composition({'graphic': {}}, piece))
            self.assertIsNone(styles.composition({'graphic': {'file': 'g.svg'}}, piece))

    def test_no_graphic_means_no_composition(self):
        self.assertIsNone(styles.composition({'art_direction': 'bold'}, 'card'))

    def test_unknown_name_stops(self):
        with self.assertRaises(SystemExit):
            styles.name_of({'art_direction': 'loud'})

    def test_art_never_crosses_the_inner_edge_and_runs_off_the_outer_one(self):
        for style, pieces in styles.COMPOSE.items():
            for piece, comp in pieces.items():
                mode, fx, fy = comp['graphic']
                for W, H in SIZES:
                    for a in ASPECTS:
                        r = styles.place_graphic(comp, W, H, a)
                        self.assertIsNotNone(r, (style, piece, W, H, a))
                        x, y, w, h = r
                        self.assertAlmostEqual(w / h, a)
                        if mode != 'band':
                            self.assertGreaterEqual(x, fx * W - 1e-6, (style, piece, W, H, a))
                        if mode != 'side':
                            self.assertGreaterEqual(y, fy * H - 1e-6, (style, piece, W, H, a))

    def test_it_gives_way_to_what_is_already_there(self):
        comp = styles.COMPOSE['bold']['card']
        x, y, w, h = styles.place_graphic(comp, 85, 55, 2.4, avoid=[(0, 0, 60, 40)])
        self.assertGreaterEqual(y, 40)
        self.assertIsNone(styles.place_graphic(comp, 85, 55, 2.4, avoid=[(0, 0, 85, 55)]))

    def test_campaign_formats_are_composed_in_every_style(self):
        for style in styles.STYLES:
            for piece in styles.KEY:
                comp = styles.campaign({'graphic': {'file': 'g.svg'}, 'art_direction': style}, piece)
                self.assertIn(comp['graphic'][0], ('band', 'side', 'corner'), (style, piece))


if __name__ == '__main__':
    unittest.main()
