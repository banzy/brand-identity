"""Regression: an embedded raster in an uploaded SVG is an error, not a warning."""
from pathlib import Path
import json, subprocess, sys, tempfile, unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts/inspect_svg.py'
PNG = ('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==')


class EmbeddedRasterTests(unittest.TestCase):
    def test_image_element_is_error(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            svg = folder / 'in.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                           'viewBox="0 0 10 10"><image width="10" height="10" '
                           f'xlink:href="data:image/png;base64,{PNG}"/><circle cx="5" cy="5" r="3"/></svg>')
            subprocess.run([sys.executable, '-I', str(SCRIPT), str(svg), '--out', str(folder / 'out')],
                           capture_output=True, text=True)
            report = json.loads((folder / 'out' / 'report.json').read_text())
            found = [i for i in report['findings'] if i['check'] == 'raster']
            self.assertTrue(found, 'raster finding missing')
            self.assertTrue(all(i.get('severity') == 'error' for i in found))

    def test_raster_in_pattern_is_error(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            svg = folder / 'in.svg'
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><defs>'
                           '<pattern id="p" width="10" height="10" patternUnits="userSpaceOnUse">'
                           f'<image width="10" height="10" href="data:image/png;base64,{PNG}"/></pattern>'
                           '</defs><rect width="10" height="10" fill="url(#p)"/></svg>')
            subprocess.run([sys.executable, '-I', str(SCRIPT), str(svg), '--out', str(folder / 'out')],
                           capture_output=True, text=True)
            report = json.loads((folder / 'out' / 'report.json').read_text())
            found = [i for i in report['findings'] if i['check'] == 'raster']
            self.assertTrue(found and all(i['severity'] == 'error' for i in found))


if __name__ == '__main__':
    unittest.main()
