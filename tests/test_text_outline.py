"""Native-font regression cases. Run with: python -m unittest discover -s tests -v"""
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from text_outline import native_text
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString


def fixture_font(path):
    glyphs = {}
    order = ['.notdef', 'space', 'A', 'V', 'O', 'f', 'i', 'fi', 'acute', 'Aacute']
    for name in order:
        pen = TTGlyphPen(glyphs)
        if name == 'Aacute':
            pen.addComponent('A', (1, 0, 0, 1, 0, 0))
            pen.addComponent('acute', (1, 0, 0, 1, 120, 700))
        elif name != 'space':
            pen.moveTo((0, 0)); pen.lineTo((0, 700)); pen.lineTo((500, 700)); pen.lineTo((500, 0)); pen.closePath()
            if name == 'O':
                # Counter with opposite winding; quadratic edges exercise native Q support.
                pen.moveTo((100, 100)); pen.lineTo((400, 100)); pen.qCurveTo((450, 350), (400, 600))
                pen.lineTo((100, 600)); pen.qCurveTo((50, 350), (100, 100)); pen.closePath()
        glyphs[name] = pen.glyph()
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({32: 'space', 38: 'A', 65: 'A', 86: 'V', 79: 'O', 102: 'f', 105: 'i', 193: 'Aacute'})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (600 if n != 'fi' else 900, 0) for n in order})
    fb.setupHorizontalHeader(ascent=1500, descent=-200)
    fb.setupNameTable({'familyName': 'Reconstruction Test', 'styleName': 'Regular',
                      'uniqueFontIdentifier': 'ReconstructionTest', 'fullName': 'Reconstruction Test',
                      'psName': 'ReconstructionTest'})
    fb.setupOS2(sTypoAscender=1500, sTypoDescender=-200, usWinAscent=1500, usWinDescent=200)
    fb.setupPost(); fb.setupMaxp()
    addOpenTypeFeaturesFromString(fb.font,
        'feature kern { pos A V -80; } kern; feature liga { sub f i by fi; } liga;')
    fb.save(path)


class NativeTextTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory()
        cls.font = Path(cls.scratch.name) / 'fixture.ttf'
        fixture_font(cls.font)

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def outline(self, text, **kw):
        return native_text(text, self.font, **({'height': 70} | kw))

    def test_native_curves_counters_and_editable_groups(self):
        root, meta = self.outline('OO')
        paths = root.findall('./g/path')
        self.assertEqual(len(paths), 2)
        self.assertEqual(paths[0].get('d'), paths[1].get('d'))
        self.assertIn('Q', paths[0].get('d'))
        self.assertEqual(paths[0].get('d').count('M'), 2)
        self.assertEqual(root.find('g').get('fill-rule'), 'nonzero')
        self.assertEqual(meta['method'], 'native-font-outlines')
        self.assertFalse(root.findall('.//image'))
        self.assertFalse(root.findall('.//text'))

    def test_kerning_is_applied(self):
        root, _ = self.outline('AV')
        transforms = [p.get('transform') for p in root.findall('./g/path')]
        translations = [float(t[7:-1].split()[4]) for t in transforms]
        self.assertAlmostEqual(translations[1] - translations[0], 52)

    def test_ligatures_and_tracking(self):
        root, _ = self.outline('fi')
        self.assertEqual(len(root.findall('./g/path')), 1)
        root, _ = self.outline('fi', tracking=.04)
        self.assertEqual(len(root.findall('./g/path')), 2)

    def test_exact_fit_and_center(self):
        _, meta = native_text('AVO', self.font, width=123, center=(75, 40))
        x0, y0, x1, y1 = meta['bounds_xyxy']
        self.assertAlmostEqual(x1-x0, 123)
        self.assertAlmostEqual((x1+x0)/2, 75)
        self.assertAlmostEqual((y1+y0)/2, 40)

    def test_composite_and_curved_layout(self):
        root, meta = self.outline('ÁO', arc=130)
        self.assertEqual(len(root.findall('./g/path')), 2)
        self.assertTrue(all(math.isfinite(x) for x in meta['bounds_xyxy']))
        self.assertEqual(root.findall('./g/path')[0].get('d').count('M'), 2)

    def test_rejects_missing_glyph_and_invalid_layout(self):
        for word, opts in [('Z', {}), ('  ', {}), ('A\nV', {}), ('A', {'height': -1}),
                           ('A', {'height': float('nan')}), ('Aא', {})]:
            with self.subTest(word=word, opts=opts), self.assertRaises(ValueError):
                self.outline(word, **opts)

    def test_cli_serializes_special_characters(self):
        out = Path(self.scratch.name) / 'text.svg'
        script = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts/text_outline.py'
        result = subprocess.run([sys.executable, str(script), 'A&V', '--font', str(self.font),
            '--width', '100', '--fill', 'url(#paint)', '--out', str(out)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        root = ET.parse(out).getroot()
        self.assertEqual(root.get('aria-label'), 'A&V')
        self.assertEqual(len(root.findall('.//{http://www.w3.org/2000/svg}path')), 3)


if __name__ == '__main__':
    unittest.main()
