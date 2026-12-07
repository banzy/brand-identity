"""gap_filler.py strokes opaque shapes in their own paint beneath the fill, and nothing else."""
from pathlib import Path
import sys, unittest
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from gap_filler import fill_gaps

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 200 200">'
       '<style>.c{fill:#00ff00}</style>'
       '<defs><path id="d" d="M0 0H1V1Z"/></defs>'
       '<rect id="a" width="100" height="100" fill="#ff0000"/>'
       '<g fill="#0000ff"><rect id="b" x="100" width="100" height="100"/></g>'
       '<rect id="css" y="100" width="50" height="50" class="c"/>'
       '<rect id="seen-through" y="150" width="50" height="50" fill="#000" opacity="0.5"/>'
       '<rect id="stroked" x="100" y="100" width="50" height="50" fill="#000" stroke="#fff"/>'
       '<g id="title"><rect id="glyph" x="150" y="150" width="50" height="50" fill="#000"/></g>'
       '</svg>')


class GapFillerTests(unittest.TestCase):
    def test_strokes_only_opaque_unstroked_shapes(self):
        root = ET.fromstring(SVG)
        counts = fill_gaps(root, 0.5, exclude=['title'])
        by_id = {e.get('id'): e for e in root.iter() if e.get('id')}
        for name, paint in (('a', '#ff0000'), ('b', '#0000ff'), ('css', '#00ff00')):
            style = by_id[name].get('style')
            self.assertIn(f'stroke:{paint}', style)
            self.assertIn('paint-order:stroke', style)
            self.assertIn('stroke-width:1;', style)  # 0.5 px at a 2x viewBox is 1 user unit
        for name in ('seen-through', 'stroked', 'glyph', 'd'):
            self.assertIsNone(by_id[name].get('data-gap-filler'), name)
        self.assertEqual(counts['stroked'], 3)
        self.assertEqual(counts['skipped_excluded'], 1)


if __name__ == '__main__':
    unittest.main()
