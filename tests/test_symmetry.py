"""A shape that mirrors itself is drawn with matching sides; a lopsided one is left lopsided."""
from pathlib import Path
import re, subprocess, sys, tempfile, unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    HAVE = True
except ImportError:
    HAVE = False

S = 4  # supersampling, so edges are anti-aliased like a real export


def bezier(a, b, c, d, n=80):
    return [tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t ** 3 * d[k]
                  for k in (0, 1)) for t in (i / n for i in range(n + 1))]


def drop(lean=0):
    half = (bezier((300, 60), (330, 160), (470, 260), (470, 380))
            + bezier((470, 380), (470, 480), (390, 540), (300, 540)))
    left = [(600 - x, y) for x, y in reversed(half)]
    return [(x + (lean if y < 400 and x > 300 else 0), y) for x, y in half] + left


@unittest.skipUnless(HAVE, 'needs Pillow and numpy')
class Symmetry(unittest.TestCase):
    def anchors(self, outline):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            image = Image.new('RGB', (600 * S, 600 * S), 'white')
            ImageDraw.Draw(image).polygon([(S * x, S * y) for x, y in outline], fill='#222222')
            image.resize((600, 600), Image.LANCZOS).save(folder / 'in.png')
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(folder / 'in.png'),
                            '--out', str(folder / 'out.svg')], check=True, capture_output=True, timeout=300)
            data = re.search(r' d="([^"]*)"', (folder / 'out.svg').read_text()).group(1)
        ends = [[float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', args)][-2:]
                for args in re.findall(r'[LCA]([^MLCAZ"]*)', data)]
        return sorted({(round(x, 1), round(y, 1)) for x, y in ends})

    def unmatched(self, points):
        """Anchors with no partner on the other side of the middle."""
        axis = (min(x for x, _ in points) + max(x for x, _ in points)) / 2
        return [(x, y) for x, y in points
                if not any(abs(2 * axis - x - u) < 0.3 and abs(y - v) < 0.3 for u, v in points)]

    def test_a_symmetric_shape_has_matching_sides(self):
        points = self.anchors(drop())
        self.assertEqual(self.unmatched(points), [], points)

    def test_a_lopsided_shape_is_not_mirrored(self):
        points = self.anchors(drop(lean=8))
        self.assertNotEqual(self.unmatched(points), [], points)


if __name__ == '__main__':
    unittest.main()
