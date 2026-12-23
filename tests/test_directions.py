import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'brand-identity/scripts'))
import directions
import variants


def d(name, **changes):
    return {'name': name, 'idea': 'i', 'why': 'w', **changes}


class Directions(unittest.TestCase):
    def test_two_different_directions_pass(self):
        self.assertEqual(directions.problems({'directions': [d('a'), d('b', art_direction='bold')]}), [])

    def test_one_or_lookalike_directions_are_refused(self):
        self.assertTrue(directions.problems({'directions': [d('a')]}))
        self.assertTrue(any('same' in p for p in directions.problems({'directions': [d('a'), d('b')]})))

    def test_the_logo_cannot_be_changed(self):
        out = directions.problems({'directions': [d('a', source='other.svg'), d('b', art_direction='bold')]})
        self.assertTrue(any('cannot change source' in p for p in out))

    def test_an_audit_claim_needs_a_source(self):
        cfg = {'directions': [d('a'), d('b', art_direction='bold')], 'audit': {'alternatives': [{'name': 'x', 'observed': 'y'}]}}
        self.assertTrue(any('source' in p for p in directions.problems(cfg)))

    def test_merge_keeps_what_a_direction_does_not_touch(self):
        cfg = {'colours': {'primary': '#111111', 'dark': '#000000'}, 'fonts': {'heading': {'family': 'A', 'files': {'400': 'a'}}, 'body': {'family': 'B'}}}
        new = variants.merge(cfg, {'colours': {'dark': '#222222'}, 'fonts': {'heading': {'family': 'C'}}})
        self.assertEqual(new['colours'], {'primary': '#111111', 'dark': '#222222'})
        self.assertEqual(new['fonts'], {'heading': {'family': 'C'}, 'body': {'family': 'B'}})

    def test_applying_keeps_the_old_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / 'brand.json'
            path.write_text(json.dumps({'name': 'x', 'directions': [d('a'), d('b', art_direction='bold')]}))
            self.assertEqual(directions.apply(path, 'B'), 'b')
            self.assertEqual(json.loads(path.read_text())['art_direction'], 'bold')
            self.assertNotIn('art_direction', json.loads(path.with_name('brand.before-direction.json').read_text()))


if __name__ == '__main__':
    unittest.main()
