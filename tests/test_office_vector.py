import pathlib
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
try:
    import docx
    from pptx import Presentation
    import office_vector
except ImportError:
    docx = None


def tiny_png():
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\0\0\0\0')) + chunk(b'IEND', b''))


@unittest.skipIf(docx is None, 'python-docx and python-pptx are not installed')
class OfficeVector(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        d = pathlib.Path(self.dir.name)
        self.png, self.svg = d / 'logo.png', d / 'logo.svg'
        self.png.write_bytes(tiny_png())
        self.svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><path d="M0 0H1V1Z"/></svg>')

    def check(self, path, reopen):
        self.assertEqual(office_vector.embed(path, [(self.png, self.svg)]), (1, []))
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            self.assertEqual(len([n for n in names if n.endswith('.svg')]), 1)
            self.assertIn('image/svg+xml', z.read('[Content_Types].xml').decode())
            self.assertTrue(any(b'svgBlip' in z.read(n) for n in names if n.endswith('.xml')))
        reopen(str(path))

    def test_word_header_picture(self):
        d = docx.Document()
        d.sections[0].header.paragraphs[0].add_run().add_picture(str(self.png))
        path = pathlib.Path(self.dir.name) / 'a.docx'
        d.save(path)
        self.check(path, docx.Document)

    def test_powerpoint_picture(self):
        prs = Presentation()
        prs.slides.add_slide(prs.slide_layouts[6]).shapes.add_picture(str(self.png), 0, 0)
        path = pathlib.Path(self.dir.name) / 'a.pptx'
        prs.save(path)
        self.check(path, Presentation)

    def test_artwork_office_cannot_draw_stays_a_bitmap(self):
        self.svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><mask id="m"/></svg>')
        d = docx.Document()
        d.add_picture(str(self.png))
        path = pathlib.Path(self.dir.name) / 'a.docx'
        d.save(path)
        self.assertEqual(office_vector.embed(path, [(self.png, self.svg)]), (0, ['logo.svg']))


if __name__ == '__main__':
    unittest.main()
