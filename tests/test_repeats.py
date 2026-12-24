"""The same shape in two places is drawn the same way in both."""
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


def arch(d, left):
    """Two stems under a half ring, like an "n"; `left` is in pixels and may be fractional."""
    def box(x0, y0, x1, y1):
        return [(left + x0) * S, y0 * S, (left + x1) * S, y1 * S]
    d.pieslice(box(0, 50, 90, 140), 180, 360, fill='#111111')
    d.rectangle(box(0, 95, 90, 200), fill='#111111')
    d.pieslice(box(26, 76, 64, 114), 180, 360, fill='white')
    d.rectangle(box(26, 95, 64, 204), fill='white')


@unittest.skipUnless(HAVE, 'needs Pillow and numpy')
class Repeats(unittest.TestCase):
    def test_repeated_letters_are_drawn_alike(self):
        image = Image.new('RGB', (600 * S, 250 * S), 'white')
        draw = ImageDraw.Draw(image)
        for left in (40, 180.25, 320.5, 460.75):        # off the pixel grid by different amounts
            arch(draw, left)
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            image.resize((600, 250), Image.LANCZOS).save(folder / 'in.png')
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(folder / 'in.png'),
                            '--out', str(folder / 'out.svg')], check=True, capture_output=True, timeout=300)
            data = re.search(r' d="([^"]*)"', (folder / 'out.svg').read_text()).group(1)
        drawings = []
        for outline in re.findall(r'M[^Z]*Z', data):
            ends = [[float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', args)][-2:]
                    for args in re.findall(r'[MLCA]([^MLCAZ"]*)', outline)]
            x0, y0 = min(x for x, _ in ends), min(y for _, y in ends)
            drawings.append(sorted((x - x0, y - y0) for x, y in ends))
        self.assertEqual(len(drawings), 4)
        for other in drawings[1:]:
            self.assertEqual(len(other), len(drawings[0]))
            for (x, y), (u, v) in zip(drawings[0], other):
                self.assertLess(max(abs(x - u), abs(y - v)), 0.05)


if __name__ == '__main__':
    unittest.main()
