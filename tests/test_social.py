import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import social


class SocialKit(unittest.TestCase):
    def test_every_post_has_a_caption_and_a_builder(self):
        strings = json.loads((ROOT / 'assets/strings.en.json').read_text())
        builder = (ROOT / 'scripts/build_templates.py').read_text()
        for name, key in social.POSTS + social.CAROUSEL:
            self.assertIn(key, strings)
            self.assertIn(f"new('{name}'", builder)


if __name__ == '__main__':
    unittest.main()
