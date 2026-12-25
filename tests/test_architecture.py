import json
import pathlib
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent / 'brand-identity'
sys.path.insert(0, str(ROOT / 'scripts'))
import architecture as arch
import sectors


def measure(words, size):
    return .6 * len(words) * size


def boxes(lockup):
    """(kind, x, y, w, h) of everything in a lockup; words run from their capitals to the baseline."""
    out = []
    for kind, x, *rest in lockup[2]:
        if kind in ('words', 'by'):
            base, words, size = rest
            out.append((kind, x, base - .7 * size, measure(words, size), .7 * size))
        else:
            out.append((kind, x, *rest))
    return out


def inside_and_apart(case, lockup, label):
    w, h, parts = lockup
    for kind, x, *rest in parts:
        if kind in ('words', 'by'):     # room for the tails of g, p and y
            case.assertGreaterEqual(h + .01, rest[0] + rest[2] * arch.DESCENT, (label, kind))
    found = boxes(lockup)
    for i, (kind, x, y, bw, bh) in enumerate(found):
        case.assertTrue(x >= -.01 and y >= -.01 and x + bw <= w + .01 and y + bh <= h + .01, (label, kind, x, y, bw, bh, w, h))
        for other, ox, oy, ow, oh in found[i + 1:]:
            case.assertTrue(x + bw <= ox + .01 or ox + ow <= x + .01 or y + bh <= oy + .01 or oy + oh <= y + .01, (label, kind, other))


class Architecture(unittest.TestCase):
    def test_part_of_every_identity(self):
        self.assertIn('architecture', sectors.applications({}))

    def test_nothing_is_invented(self):
        plan = arch.settings({'name': 'Marea'})
        self.assertEqual((plan['model'], plan['brands'], plan['partners']), ('monolithic', [], []))

    def test_a_part_drops_the_master_name_beside_the_master_logo(self):
        plan = arch.settings({'name': 'Marea', 'architecture': {'brands': ['Marea Market', 'Tide Bar', {'name': 'Marea Deli', 'short': 'The Deli'}]}})
        self.assertEqual([b['short'] for b in plan['brands']], ['Market', 'Tide Bar', 'The Deli'])

    def test_mistakes_are_reported(self):
        for plan in ({'model': 'house'}, {'brands': [{}]}, {'brands': ['A', 'a']}):
            with self.assertRaises(SystemExit):
                arch.settings({'name': 'X', 'architecture': plan})

    def test_every_lockup_holds_its_parts_without_overlap(self):
        brand = {'name': 'Marea Cooking School', 'short': 'Cooking School'}
        for aspect, symbol in ((3.8, True), (1.2, True), (9, False)):
            for model in arch.MODELS:
                for own in (None, 1.0, 4.0):
                    for base in (None, .72, 1.0):
                        made = arch.lockups(brand, model, aspect, symbol, 30, measure, .7, own=own, base=base)
                        for kind, lockup in made.items():
                            inside_and_apart(self, lockup, (aspect, model, own, base, kind))
            for theirs in (None, .5, 1, 8):
                inside_and_apart(self, arch.partner(aspect, 30, theirs, symbol), (aspect, theirs))

    def test_the_name_shares_the_logo_lettering_line(self):
        words = [el for el in arch.horizontal('Market', 3.8, True, 30, measure, .7, base=.72)[2] if el[0] == 'words']
        self.assertAlmostEqual(words[0][2], 72)

    def test_a_very_wide_partner_gets_no_more_room_than_the_master(self):
        logo, _, theirs = arch.partner(3, 30, 20)[2]
        self.assertLessEqual(theirs[3], logo[3])

    def test_the_smallest_width_keeps_the_master_logo_at_its_minimum(self):
        lockup = arch.horizontal('Market', 4, True, 30, measure, .7)
        narrowest = arch.min_width(lockup, 25)
        self.assertAlmostEqual(narrowest * 400 / lockup[0], 25)

    def test_a_second_logo_placed_inside_keeps_its_own_ids_and_classes(self):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><style>.st0{fill:#f00}</style>'
               '<clipPath id="c"><rect width="1" height="1"/></clipPath><rect class="st0" clip-path="url(#c)" width="10" height="10"/></svg>')
        out = arch.nest(svg, [0, 0, 5, 5], 1, 2, 3, 4, 'theirs-')
        for part in ('id="theirs-c"', 'url(#theirs-c)', 'class="theirs-st0"', '.theirs-st0{fill:#f00}', 'viewBox="0.000 0.000 5.000 5.000"'):
            self.assertIn(part, out)
        ET.fromstring(out)


if __name__ == '__main__':
    unittest.main()
