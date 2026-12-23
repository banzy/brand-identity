import pathlib
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import motion


class Motion(unittest.TestCase):
    def test_logo_is_never_stretched_and_the_graphic_stays_clear(self):
        for size in motion.SIZES.values():
            for logo_aspect in (.6, 1, 4, 10):
                for graphic_aspect in (.5, 1, 3):
                    logo, graphic = motion.layout(size, logo_aspect, graphic_aspect)
                    self.assertAlmostEqual(logo[2] / logo[3], logo_aspect)
                    self.assertGreaterEqual(graphic[1], logo[1] + logo[3] * 1.25 - 1e-6)

    def test_easing_starts_and_ends_still(self):
        self.assertEqual((motion.ease(0), motion.ease(1)), (0, 1))
        self.assertTrue(all(motion.ease(i / 20) <= motion.ease((i + 1) / 20) for i in range(20)))
        for style in ('rise', 'fade', 'grow'):
            self.assertEqual(motion.state(5, 0, style, 100), (1, 1, 0))

    def test_web_file_is_valid_and_respects_reduced_motion(self):
        with tempfile.TemporaryDirectory() as d:
            logo = pathlib.Path(d) / 'logo.svg'
            logo.write_text('<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg" width="4mm" height="1mm" viewBox="0 0 4 1"><path d="M0 0H4V1Z"/></svg>')
            out = pathlib.Path(d) / 'out.svg'
            motion.animated_svg(out, (1080, 1080), logo, None, '#000000', 'rise', 'A & B')
            ET.fromstring(out.read_text())
            self.assertIn('prefers-reduced-motion', out.read_text())

    def test_off_and_bad_settings(self):
        self.assertIsNone(motion.settings({'motion': False}))
        self.assertEqual(motion.settings({'style': 'bold'}), ('grow', 3))
        for bad in ({'style': 'spin'}, {'seconds': 30}):
            with self.assertRaises(SystemExit):
                motion.settings({'motion': bad})


if __name__ == '__main__':
    unittest.main()
