import pathlib
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import icons


class Icons(unittest.TestCase):
    def test_every_icon_is_well_formed_in_both_styles(self):
        for name in icons.SHAPES:
            for style in ('round', 'square'):
                root = ET.fromstring(icons.svg(name, '#000000', style))
                self.assertEqual(root.get('viewBox'), '0 0 24 24')

    def test_sector_adds_its_icons(self):
        self.assertIn('fish', icons.settings({'sector': 'restaurant'})[0])
        self.assertNotIn('fish', icons.settings({})[0])

    def test_off_and_bad_settings(self):
        self.assertIsNone(icons.settings({'icons': False}))
        for bad in ({'style': 'wavy'}, {'weight': 9}, {'names': ['unicorn']}):
            with self.assertRaises(SystemExit):
                icons.settings({'icons': bad})


if __name__ == '__main__':
    unittest.main()
