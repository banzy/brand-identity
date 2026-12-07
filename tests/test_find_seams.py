"""find_seams.py must see a hairline gap between shapes, ignore holes and the artwork's own edge."""
from pathlib import Path
import sys, tempfile, unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from render_svg import render
from find_seams import find


def has_renderer():
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder) / 't.svg'
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"/>')
        try:
            render(svg, Path(folder) / 't.png', 2, 2)
            return True
        except RuntimeError:
            return False


def seams(body, **kw):
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder) / 'in.svg'
        svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100" viewBox="0 0 200 100">{body}</svg>')
        return find(svg, Path(folder) / 'out', 200, 100, **kw)


@unittest.skipUnless(has_renderer(), 'needs an SVG renderer')
class FindSeamsTests(unittest.TestCase):
    def test_a_gap_between_two_shapes_is_found(self):
        report = seams('<path fill="#123" d="M0 0H99.4V100H0Z"/><path fill="#123" d="M100.6 0H200V100H100.6Z"/>')
        self.assertGreater(report['seam_pixels'], 50)

    def test_touching_shapes_have_no_seam_once_united(self):
        report = seams('<path fill="#123" d="M0 0H200V100H0Z"/>')
        self.assertEqual(report['seam_pixels'], 0)

    def test_open_edge_and_wide_holes_are_not_seams(self):
        report = seams('<path fill="#123" fill-rule="evenodd" d="M10 10H190V90H10Z M60 30H140V70H60Z"/>')
        self.assertEqual(report['seam_pixels'], 0)

    def test_a_background_rectangle_does_not_hide_a_seam(self):
        report = seams('<rect width="200" height="100" fill="#fff"/>'
                       '<path fill="#123" d="M0 0H99.4V100H0Z"/><path fill="#123" d="M100.6 0H200V100H100.6Z"/>')
        self.assertGreater(report['seam_pixels'], 50)
        self.assertEqual(len(report['background_ignored']), 1)


if __name__ == '__main__':
    unittest.main()
