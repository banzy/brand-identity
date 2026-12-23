"""Large rounded corners must come out as straight edges and true arcs, and free shapes must stay free.

A corner radius above roughly 40 px used to defeat the straight-edge search, so a rounded square was
fitted as uneven free curves.
"""
from pathlib import Path
import json, subprocess, sys, tempfile, unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    HAVE = True
except ImportError:
    HAVE = False

S = 4  # supersampling, so edges are anti-aliased like a real export


@unittest.skipUnless(HAVE, 'needs Pillow and numpy')
class RoundedCorners(unittest.TestCase):
    def fit(self, width, height, draw):
        with tempfile.TemporaryDirectory() as folder:
            image = Image.new('RGB', (width * S, height * S), 'white')
            draw(ImageDraw.Draw(image))
            image.resize((width, height), Image.LANCZOS).save(Path(folder) / 'in.png')
            done = subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(Path(folder) / 'in.png'),
                                   '--out', str(Path(folder) / 'out.svg')], check=True, capture_output=True, timeout=300)
            return json.loads(done.stdout)['per_contour']

    def test_large_radius_rounded_rectangles_are_exact(self):
        for side, radius in ((500, 45), (500, 90), (500, 150), (1700, 300)):
            with self.subTest(side=side, radius=radius):
                box = [50 * S, 50 * S, (side - 50) * S, (side - 50) * S]
                shape, = self.fit(side, side, lambda d: d.rounded_rectangle(box, radius * S, fill='#222222'))
                self.assertEqual(shape['primitive'], 'rounded-rectangle')
                self.assertLess(shape['max_deviation_px'], 0.6)

    def test_large_rounded_corners_on_a_triangle_become_arcs(self):
        def triangle(d):                                  # a rounded triangle: the hull of three equal circles
            import math
            centres, r = [(300, 160), (140, 440), (460, 440)], 70
            points = []
            for i, (x, y) in enumerate(centres):
                for k in range(720):
                    a = 2 * math.pi * k / 720
                    points.append((x + r * math.cos(a), y + r * math.sin(a)))
            points.sort()
            def half(seq):
                out = []
                for p in seq:
                    while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                            - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                        out.pop()
                    out.append(p)
                return out[:-1]
            d.polygon([(S * x, S * y) for x, y in half(points) + half(points[::-1])], fill='#222222')
        shape, = self.fit(600, 600, triangle)
        self.assertEqual((shape['curves'], shape['lines'], shape['arcs']), (0, 3, 3))
        self.assertLess(shape['max_deviation_px'], 0.8)

    def test_one_sharp_corner_among_rounded_ones(self):
        def shape(d):
            d.rounded_rectangle([50 * S, 50 * S, 550 * S, 550 * S], 100 * S, fill='#222222')
            d.rectangle([50 * S, 50 * S, 300 * S, 300 * S], fill='#222222')
        found, = self.fit(600, 600, shape)
        self.assertEqual((found['curves'], found['lines'], found['arcs']), (0, 4, 3))
        self.assertLess(found['max_deviation_px'], 0.8)

    def test_a_bowl_that_is_not_a_circle_keeps_its_curves(self):
        import math
        def letter_d(d):                      # a D whose bowl is slightly squarer than a circular arc
            points = [(100, 100), (300, 100)]
            for k in range(1, 400):
                a = -math.pi / 2 + math.pi * k / 400
                c, s = math.cos(a), math.sin(a)
                points.append((300 + 200 * abs(c) ** 0.9, 300 + 200 * math.copysign(abs(s) ** 0.9, s)))
            points += [(300, 500), (100, 500)]
            d.polygon([(S * x, S * y) for x, y in points], fill='#222222')
        found, = self.fit(600, 600, letter_d)
        self.assertGreater(found['curves'], 0)

    def test_a_squircle_keeps_its_curves(self):
        import math
        def squircle(d):
            points = []
            for k in range(900):
                c, s = math.cos(2 * math.pi * k / 900), math.sin(2 * math.pi * k / 900)
                points.append((S * (250 + 200 * math.copysign(abs(c) ** 0.4, c)),
                               S * (250 + 200 * math.copysign(abs(s) ** 0.4, s))))
            d.polygon(points, fill='#222222')
        shape, = self.fit(500, 500, squircle)
        self.assertIsNone(shape['primitive'])
        self.assertGreater(shape['curves'], 0)


if __name__ == '__main__':
    unittest.main()
