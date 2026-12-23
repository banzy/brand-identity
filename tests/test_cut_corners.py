"""A sharp corner gets one anchor, not two almost on top of each other; a real chamfer keeps both.

The straight-edge search stops a few pixels short of a corner. The scrap left over used to become a tiny
segment of its own.
"""
from pathlib import Path
import math, re, subprocess, sys, tempfile, unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    HAVE = True
except ImportError:
    HAVE = False

S = 4  # supersampling, so edges are anti-aliased like a real export


@unittest.skipUnless(HAVE, 'needs Pillow and numpy')
class CutCorners(unittest.TestCase):
    def anchors(self, width, height, draw):
        """End points of every path command in the fitted SVG."""
        with tempfile.TemporaryDirectory() as folder:
            image = Image.new('RGB', (width * S, height * S), 'white')
            draw(ImageDraw.Draw(image))
            image.resize((width, height), Image.LANCZOS).save(Path(folder) / 'in.png')
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(Path(folder) / 'in.png'),
                            '--out', str(Path(folder) / 'out.svg')], check=True, capture_output=True, timeout=300)
            svg = (Path(folder) / 'out.svg').read_text()
        numbers = [[float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', args)]
                   for _, args in re.findall(r'([MLCA])([^MLCAZ"]*)', svg)]
        return [tuple(n[-2:]) for n in numbers]

    def test_the_feet_of_arched_stems_are_single_points(self):
        def arch(d):                                        # two stems under a half ring, like an "n"
            def box(*p):
                return [v * S for v in p]
            d.pieslice(box(60, 50, 120, 110), 180, 360, fill='#111111')
            d.rectangle(box(60, 80, 120, 170), fill='#111111')
            d.pieslice(box(84, 74, 96, 86), 180, 360, fill='white')
            d.rectangle(box(84, 80, 96, 174), fill='white')
        points = self.anchors(180, 200, arch)
        feet = sorted(x for x, y in points if y > 160)
        distinct = [x for i, x in enumerate(feet) if i == 0 or x - feet[i - 1] > 0.05]
        self.assertEqual(len(distinct), 4, feet)            # two corners for each stem, no doubles

    def test_a_small_chamfer_keeps_both_its_points(self):
        c = 10
        outline = [(50 + c, 50), (550 - c, 50), (550, 50 + c), (550, 550 - c), (550 - c, 550), (50 + c, 550),
                   (50, 550 - c), (50, 50 + c)]
        points = self.anchors(600, 600, lambda d: d.polygon([(S * x, S * y) for x, y in outline], fill='#222222'))
        for corner in outline:
            self.assertLess(min(math.dist(corner, p) for p in points), 3, (corner, points))


if __name__ == '__main__':
    unittest.main()
