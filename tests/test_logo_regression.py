"""Regression guard for the main job: a simple flat logo must still come out faithful, lean and intact.

A 2-3 px rule used to be flattened to nothing by the "long edges may bow" allowance; the probes below
keep that fixed.

Draws three synthetic logos (rings and bars with thin rules, a rounded badge with a cut-out line, a
triangle with a dot and a hairline), runs the raster pipeline (fit_curves.py), renders the SVG and
compares it with the source. Thresholds sit just outside what the pipeline measured when this guard
was written, so a change that makes logos worse (rounder, heavier, missing thin features) fails here.
"""
from pathlib import Path
import json, subprocess, sys, tempfile, unittest

ROOT = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize'
SCRIPTS = ROOT / 'scripts'

try:
    import numpy  # noqa: F401
    from PIL import Image, ImageDraw
    sys.path.insert(0, str(SCRIPTS))
    from render_svg import render
    HAVE = True
except ImportError:
    HAVE = False


def have_renderer():
    if not HAVE:
        return False
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder) / 't.svg'
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"/>')
        try:
            render(svg, Path(folder) / 't.png', 2, 2)
            return True
        except RuntimeError:
            return False


S = 4  # supersampling, so the source edges are anti-aliased like a real export


def draw_ring():
    im, d = Image.new('RGB', (600 * S, 400 * S), 'white'), None
    d = ImageDraw.Draw(im)
    d.ellipse((60 * S, 60 * S, 340 * S, 340 * S), fill='#1b3a5c'); d.ellipse((110 * S, 110 * S, 290 * S, 290 * S), fill='white')
    d.rectangle((30 * S, 190 * S, 370 * S, 212 * S), fill='#e8702a'); d.rectangle((400 * S, 120 * S, 560 * S, 150 * S), fill='#1b3a5c')
    d.rectangle((400 * S, 175 * S, 540 * S, 185 * S), fill='#1b3a5c'); d.rectangle((400 * S, 215 * S, 560 * S, 217 * S), fill='#e8702a')
    return im.resize((600, 400), Image.LANCZOS)


def draw_badge():
    im = Image.new('RGB', (500 * S, 500 * S), 'white'); d = ImageDraw.Draw(im)
    d.rounded_rectangle((50 * S, 50 * S, 450 * S, 450 * S), radius=70 * S, fill='#2b2b2b')
    d.ellipse((150 * S, 150 * S, 350 * S, 350 * S), fill='#f2c230'); d.rectangle((50 * S, 248 * S, 450 * S, 252 * S), fill='white')
    return im.resize((500, 500), Image.LANCZOS)


def draw_triangle():
    im = Image.new('RGB', (500 * S, 400 * S), 'white'); d = ImageDraw.Draw(im)
    d.polygon([(250 * S, 40 * S), (450 * S, 360 * S), (50 * S, 360 * S)], fill='#c0392b')
    d.ellipse((225 * S, 200 * S, 275 * S, 250 * S), fill='white'); d.rectangle((50 * S, 372 * S, 450 * S, 375 * S), fill='#222222')
    return im.resize((500, 400), Image.LANCZOS)


# name: (drawing, min silhouette IoU, max anchors, min shapes, [(x, y, expected rgb) a thin feature must show])
LOGOS = {
    'ring': (draw_ring, 0.99, 30, 5, [(480, 216, (232, 112, 42)), (470, 180, (27, 58, 92))]),
    'badge': (draw_badge, 0.99, 30, 2, [(250, 250, (255, 255, 255))]),
    'triangle': (draw_triangle, 0.99, 14, 2, [(250, 373, (34, 34, 34))]),
}


@unittest.skipUnless(have_renderer(), 'needs Pillow, numpy and an SVG renderer')
class LogoRegression(unittest.TestCase):
    def run_pipeline(self, name, draw):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = draw(); source.save(folder / 'src.png')
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'fit_curves.py'), str(folder / 'src.png'),
                            '--out', str(folder / 'out.svg')], check=True, capture_output=True, timeout=300)
            render(folder / 'out.svg', folder / 'out.png', *source.size)
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'compare_rasters.py'), str(folder / 'src.png'),
                            str(folder / 'out.png'), '--out', str(folder / 'cmp')], check=True, capture_output=True)
            subprocess.run([sys.executable, '-I', str(SCRIPTS / 'inspect_svg.py'), str(folder / 'out.svg'),
                            '--out', str(folder / 'ins')], capture_output=True)
            metrics = json.loads((folder / 'cmp' / 'metrics.json').read_text())
            summary = json.loads((folder / 'ins' / 'report.json').read_text())['summary']
            raster = Image.open(folder / 'out.png').convert('RGBA')   # cut-outs are transparent: show them on white
            ground = Image.new('RGBA', raster.size, (255, 255, 255, 255)); ground.alpha_composite(raster)
            return metrics, summary, ground.convert('RGB')

    def test_logos_stay_faithful_lean_and_intact(self):
        for name, (draw, iou, anchors, shapes, probes) in LOGOS.items():
            with self.subTest(logo=name):
                metrics, summary, rendered = self.run_pipeline(name, draw)
                self.assertGreaterEqual(metrics['silhouette_iou'], iou)
                self.assertLessEqual(summary['path_anchors'], anchors)
                self.assertGreaterEqual(summary['shapes'], shapes)
                for x, y, expected in probes:               # thin features must not be lost or smeared
                    got = rendered.getpixel((x, y))
                    self.assertLess(max(abs(a - b) for a, b in zip(got, expected)), 40, (name, x, y, got))


class SkillWordingGuard(unittest.TestCase):
    """The logo instructions in WORKFLOW.md must stay conservative; dense-art simplification stays scoped."""

    def setUp(self):
        self.text = (ROOT / 'WORKFLOW.md').read_text(encoding='utf-8')

    def test_step_six_keeps_the_careful_logo_paragraph_before_any_dense_art_rules(self):
        start = self.text.index('## 6. Simplify carefully')
        dense = self.text.index('### Dense traced art', start)
        logo_part = self.text[start:dense]
        for phrase in ('Work one logical shape at a time', 'stop before the character changes',
                       'an ink trap or an uneven terminal can be identity'):
            self.assertIn(phrase, logo_part)
        self.assertNotIn('Absorb', logo_part)
        self.assertLess(dense, self.text.index('## 7. Normalize color and structure'))

    def test_level_of_detail_is_scoped_and_protects_thin_features(self):
        bullet = self.text[self.text.index('- **Level of detail**'):self.text.index('- **Output target**')]
        self.assertIn('for a logo or mark there is nothing to decide', bullet)
        self.assertIn('dense art', bullet)
        self.assertIn('long, thin feature', bullet)


if __name__ == '__main__':
    unittest.main()
