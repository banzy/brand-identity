import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
from common import back_up_edits, record_generated


class KeepEdits(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name) / 'templates'
        self.backups = pathlib.Path(tmp.name) / 'templates-backup'
        (self.root / 'print').mkdir(parents=True)
        (self.root / 'print/card.svg').write_text('generated')

    def back_up(self):
        return back_up_edits(self.root, ('print',), self.backups)

    def test_untouched_output_is_not_copied(self):
        record_generated(self.root, ('print',))
        self.assertEqual(self.back_up(), (None, []))
        self.assertFalse(self.backups.exists())

    def test_changed_and_added_files_are_copied(self):
        record_generated(self.root, ('print',))
        (self.root / 'print/card.svg').write_text('edited')
        (self.root / 'print/mine.svg').write_text('added')
        dest, files = self.back_up()
        self.assertEqual(files, ['print/card.svg', 'print/mine.svg'])
        self.assertEqual((dest / 'print/card.svg').read_text(), 'edited')

    def test_without_a_record_everything_is_copied(self):
        self.assertEqual(self.back_up()[1], ['print/card.svg'])

    def test_an_earlier_backup_is_never_overwritten(self):
        first, _ = self.back_up()
        (self.root / 'print/card.svg').write_text('second')
        second, _ = self.back_up()
        self.assertNotEqual(first, second)
        self.assertEqual((first / 'print/card.svg').read_text(), 'generated')


if __name__ == '__main__':
    unittest.main()
