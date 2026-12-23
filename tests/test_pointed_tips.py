"""Edges running into a pointed tip stay straight when JPEG noise bends the trace there.

Only between two straight edges: a tip that joins a curve (a serif, a letter's joint) is left alone,
because there the trace cannot say which side bends it.
"""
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
class PointedTips(unittest.TestCase):
    def test_a_jpeg_star_has_straight_sides(self):
        image = Image.new('RGB', (900 * S, 400 * S), 'white')
        points = [(S * (200 + r * math.sin(k * math.pi / 5)), S * (200 - r * math.cos(k * math.pi / 5)))
                  for k, r in ((k, 150 if k % 2 == 0 else 62) for k in range(10))]
        draw = ImageDraw.Draw(image)
        draw.polygon(points, fill='#f2a900')
        # The neighbouring inks matter: they make this a color trace, as in a real logo.
        draw.rectangle([450 * S, 60 * S, 600 * S, 340 * S], fill='#2456c7')
        draw.rectangle([600 * S, 60 * S, 750 * S, 340 * S], fill='#e8702a')
        draw.pieslice([480 * S, 80 * S, 720 * S, 320 * S], 0, 360, fill='#ffffff')
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            image.resize((900, 400), Image.LANCZOS).save(folder / 'in.jpg', quality=80)
            Image.open(folder / 'in.jpg').save(folder / 'in.png')
            done = subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(folder / 'in.png'),
                                   '--out', str(folder / 'out.svg')], check=True, capture_output=True, timeout=300)
        star, = (c for c in json.loads(done.stdout)['per_contour'] if c['color'].startswith('#f2a'))
        self.assertEqual((star['lines'], star['curves']), (10, 0))


if __name__ == '__main__':
    unittest.main()
