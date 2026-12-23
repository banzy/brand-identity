import pathlib
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import illustration

COLOURS = {'brand': '#cc3300', 'ink': '#111111', 'soft': '#f4eee8', 'paper': '#ffffff'}


class Illustration(unittest.TestCase):
    def test_every_scene_is_well_formed_in_both_styles(self):
        for name in illustration.SCENES:
            for style in ('flat', 'line'):
                for corners in ('round', 'square'):
                    ET.fromstring(illustration.svg(name, COLOURS, style, corners))

    def test_only_when_asked_for(self):
        self.assertIsNone(illustration.settings({}))
        self.assertEqual(illustration.settings({'illustration': True}), (list(illustration.SCENES), 'flat'))
        for bad in ({'style': 'oil'}, {'scenes': ['dragon']}):
            with self.assertRaises(SystemExit):
                illustration.settings({'illustration': bad})


if __name__ == '__main__':
    unittest.main()
