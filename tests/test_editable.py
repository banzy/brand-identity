"""Editable templates: SVG keeps layers and live text, PDF keeps live text, vector paths, bleed and no images.
Run with: python -m unittest discover -s tests -v"""
import shutil, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/scripts'))
import editable as E
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen


def fixture_font(path):
    order = ['.notdef', 'space', 'A', 'B']
    glyphs = {}
    for name in order:
        pen = TTGlyphPen(glyphs)
        if name != 'space':
            pen.moveTo((0, 0)); pen.lineTo((0, 700)); pen.lineTo((500, 700)); pen.lineTo((500, 0)); pen.closePath()
        glyphs[name] = pen.glyph()
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({32: 'space', 65: 'A', 66: 'B'})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (600, 0) for n in order})
    fb.setupHorizontalHeader(ascent=800, descent=-200)
    fb.setupNameTable({'familyName': 'Fixture', 'styleName': 'Regular', 'psName': 'Fixture-Regular'})
    fb.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200, sCapHeight=700, usWeightClass=400)
    fb.setupPost()
    fb.save(str(path))


ART = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"><g transform="translate(10 0)" fill="#123456">'
       '<path d="M0 0H40V50H0Z"/><circle cx="70" cy="25" r="20"/></g></svg>')


class Editable(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        fixture_font(self.dir / 'f.ttf')
        (self.dir / 'a.svg').write_text(ART)
        self.font = E.Font(str(self.dir / 'f.ttf'), 'Fixture', 400)
        p = E.Piece('card', 85, 55, bleed=3, title='Card')
        p.rect(0, 0, 85, 55, '#000000', bleed=True)
        p.art(E.Art(self.dir / 'a.svg'), 10, 10, 40, 20, 'Logo', 'left top', label='logo')
        p.text(10, 40, ['AB', 'BA'], 9, self.font, '#ffffff')
        self.p = p

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_art_keeps_transforms_as_plain_paths(self):
        art = E.Art(self.dir / 'a.svg')
        xs = [x for prim in art.prims for _, pts in prim['segs'] for x, _ in pts]
        self.assertAlmostEqual(min(xs), 10)
        self.assertAlmostEqual(max(xs), 100, places=3)
        self.assertEqual(art.unsupported, set())

    def test_svg_has_layers_live_text_and_no_images(self):
        s = self.p.svg()
        root = ET.fromstring(s.split('?>', 1)[1])
        labels = [g.get('{http://www.inkscape.org/namespaces/inkscape}label') for g in root if g.tag.endswith('g')]
        self.assertEqual(labels, ['Background', 'Logo', 'Text'])
        self.assertIn('>AB</tspan>', s)
        self.assertNotIn('<image', s)
        self.assertNotIn('transform=', s)
        self.assertEqual(root.get('width'), '85mm')
        ids = [el.get('id') for el in root.iter() if el.get('id')]
        self.assertEqual(len(ids), len(set(ids)), 'ids must be unique')
        self.assertTrue(all(' ' not in i for i in ids), 'ids must have no spaces')
        self.assertIn('Logo', ids)

    def test_logo_with_text_holds_breakable_subgroups(self):
        p = E.Piece('x', 50, 20)
        p.art(E.Art(self.dir / 'a.svg'), 0, 0, 50, 20, 'Logo', label='Logo', parts={'symbol': [0], 'text': [1]})
        s = p.svg()
        self.assertIn('id="Logo-symbol"', s)
        self.assertIn('id="Logo-text"', s)
        self.assertEqual(s.count('<path'), 2)

    def test_pdf_has_live_text_bleed_and_no_images(self):
        b = self.p.pdf()
        self.assertTrue(b.startswith(b'%PDF-1.6'))
        self.assertNotIn(b'/Subtype /Image', b)
        self.assertIn(b'/TrimBox', b)
        self.assertIn(b'/FontFile2', b)
        path = self.dir / 'card.pdf'
        path.write_bytes(b)
        if shutil.which('pdftotext'):
            text = subprocess.run(['pdftotext', str(path), '-'], capture_output=True, text=True).stdout
            self.assertIn('AB', text)
            self.assertIn('BA', text)
        if shutil.which('qpdf'):
            self.assertEqual(subprocess.run(['qpdf', '--check', str(path)], capture_output=True).returncode, 0)


if __name__ == '__main__':
    unittest.main()
