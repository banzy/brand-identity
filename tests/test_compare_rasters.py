"""Regression: an internal color patch must be visible to region validation."""
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from compare_rasters import compare


class RegionComparisonTests(unittest.TestCase):
    def test_same_silhouette_internal_patch(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = Image.new('RGB', (96, 96), 'white')
            ImageDraw.Draw(source).rectangle((10, 10, 85, 85), fill='#eeaa66')
            changed = source.copy()
            ImageDraw.Draw(changed).rectangle((40, 40, 49, 49), fill='#997744')
            source.save(folder / 'source.png'); changed.save(folder / 'changed.png')
            result = compare(folder / 'source.png', folder / 'changed.png', folder / 'comparison')
            self.assertEqual(result['silhouette_iou'], 1)
            self.assertEqual(result['color_mismatched_pixels'], 100)
            self.assertTrue(result['worst_color_regions'])
            result = compare(folder / 'source.png', folder / 'changed.png', folder / 'crop', crop=(30, 30, 32, 32))
            self.assertEqual(result['worst_color_regions'][0]['crop_xywh'][:2], [30, 30])

    def test_transparency_compared_on_both_backgrounds(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = Image.new('RGBA', (32, 32), (255, 255, 255, 0))
            changed = source.copy()
            ImageDraw.Draw(changed).rectangle((10, 10, 19, 19), fill=(255, 255, 255, 255))
            source.save(folder / 'source.png'); changed.save(folder / 'changed.png')
            result = compare(folder / 'source.png', folder / 'changed.png', folder / 'out')
            self.assertEqual(result['color_mismatched_pixels'], 100)
            self.assertTrue(result['worst_color_regions'])

if __name__ == '__main__':
    unittest.main()
