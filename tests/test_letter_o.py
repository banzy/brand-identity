"""An O that is fuller than an ellipse keeps its shape; a real ellipse is still an ellipse."""
from pathlib import Path
import json, math, subprocess, sys, tempfile, unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    HAVE = True
except ImportError:
    HAVE = False

S = 4  # supersampling, so edges are anti-aliased like a real export


@unittest.skipUnless(HAVE, 'needs Pillow and numpy')
class LetterO(unittest.TestCase):
    def fit(self, power):
        """An oval bowl; power 2 is a true ellipse, more is fuller."""
        image = Image.new('RGB', (300 * S, 340 * S), 'white')
        points = []
        for k in range(720):
            c, s = math.cos(2 * math.pi * k / 720), math.sin(2 * math.pi * k / 720)
            points.append((S * (150 + 100 * math.copysign(abs(c) ** (2 / power), c)),
                           S * (170 + 130 * math.copysign(abs(s) ** (2 / power), s))))
        ImageDraw.Draw(image).polygon(points, fill='#111111')
        with tempfile.TemporaryDirectory() as folder:
            image.resize((300, 340), Image.LANCZOS).save(Path(folder) / 'in.png')
            done = subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(Path(folder) / 'in.png'),
                                   '--out', str(Path(folder) / 'out.svg')], check=True, capture_output=True, timeout=300)
        shape, = json.loads(done.stdout)['per_contour']
        return shape

    def test_a_true_ellipse_is_an_ellipse(self):
        self.assertEqual(self.fit(2.0)['primitive'], 'ellipse')

    def test_a_fuller_bowl_keeps_its_shape_on_four_points(self):
        shape = self.fit(2.15)
        self.assertIsNone(shape['primitive'])
        self.assertEqual(shape['nodes'], 4)
        self.assertLess(shape['max_deviation_px'], 0.8)


if __name__ == '__main__':
    unittest.main()
