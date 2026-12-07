"""strip_raster.py must locate content an embedded raster supplies, and leave the rest untouched."""
from pathlib import Path
import base64, io, sys, tempfile, unittest
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from strip_raster import strip


def png_uri(color):
    buffer = io.BytesIO()
    Image.new('RGB', (10, 10), color).save(buffer, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()


def has_renderer():
    from render_svg import render
    with tempfile.TemporaryDirectory() as folder:
        svg = Path(folder) / 't.svg'
        svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2 2"/>')
        try:
            render(svg, Path(folder) / 't.png', 2, 2)
            return True
        except RuntimeError:
            return False


@unittest.skipUnless(has_renderer(), 'needs an SVG renderer')
class StripRasterTests(unittest.TestCase):
    def test_hole_filled_by_raster_is_content(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            svg = folder / 'in.svg'
            # The vector square has a hole at 40..60; only the raster behind it fills that hole.
            svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                'width="100" height="100" viewBox="0 0 100 100">'
                f'<image width="100" height="100" preserveAspectRatio="none" xlink:href="{png_uri("red")}"/>'
                '<path fill="#224488" fill-rule="evenodd" d="M0 0H100V100H0Z M40 40V60H60V40Z"/></svg>')
            report = strip(svg, folder / 'out', 200, 200)
            self.assertEqual(len(report['images']), 1)
            self.assertTrue((folder / 'out' / 'image-01.png').exists())
            self.assertNotIn('<image', (folder / 'out' / 'without-raster.svg').read_text())
            self.assertGreater(report['content_pixels'], 1200)
            x, y, w, h = report['regions'][0]['svg_xywh']
            self.assertTrue(x <= 40 and y <= 40 and x + w >= 60 and y + h >= 60, report['regions'][0])
            self.assertLess(w * h, 40 * 40)

    def test_covered_raster_changes_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            svg = folder / 'in.svg'
            svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
                f'<image width="100" height="100" href="{png_uri("red")}"/>'
                '<rect width="100" height="100" fill="#224488"/></svg>')
            report = strip(svg, folder / 'out', 100, 100)
            self.assertEqual(report['raster_dependent_pixels'], 0)
            self.assertIn('delete it', report['result'])

    def test_no_raster(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            svg = folder / 'in.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle r="3"/></svg>')
            report = strip(svg, folder / 'out')
            self.assertEqual(report['images'], [])
            self.assertEqual(report['regions'], [])


if __name__ == '__main__':
    unittest.main()
