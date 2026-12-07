"""clean_paths.py: bulk hygiene must fix the flagged problems and leave real geometry alone."""
from pathlib import Path
import argparse, sys, unittest
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'brand-identity/vectorize/scripts'))
from clean_paths import clean, parse, serialize, delta_e, parse_color

NS = 'xmlns="http://www.w3.org/2000/svg"'


def run(body, **over):
    options = dict(tiny=None, straight=None, axis_deg=0.8, smooth_deg=8.0, precision=3, de=4.0,
                   flat_de=5.0, speck_area=2.0, no_paths=False, no_colors=False,
                   fit=None, fit_turn=35.0, no_fit=False, merge=False, merge_gap=None, min_region=0.0, region_de=12.0, allow_thin=False)
    options.update(over)
    root = ET.fromstring(f'<svg {NS} width="500" height="500" viewBox="0 0 500 500">{body}</svg>')
    counts = clean(root, argparse.Namespace(**options))
    return root, counts


def paths(root):
    return [e for e in root.iter() if e.tag.endswith('}path')]


class PathTests(unittest.TestCase):
    def test_round_trip_keeps_geometry(self):
        d = 'M10 10L90 10C100 10 100 20 100 30L100 90H10Z'
        self.assertEqual(serialize(parse(d), 3), 'M10 10H90C100 10 100 20 100 30V90H10Z')

    def test_relative_commands_and_quadratics(self):
        subpaths = parse('m10 10 l20 0 q10 0 10 10 z')
        self.assertEqual(subpaths[0].points[0], (10, 10))
        self.assertIsNotNone(subpaths[0].controls[1])

    def test_arcs_are_left_alone(self):
        root, counts = run('<path d="M0 0A10 10 0 0 1 20 0Z" fill="#000"/>')
        self.assertEqual(counts['paths_skipped'], 1)
        self.assertEqual(paths(root)[0].get('d'), 'M0 0A10 10 0 0 1 20 0Z')

    def test_transform_baked_and_unit_opacity_dropped(self):
        root, counts = run('<path d="M0 0H10V10H0Z" transform="scale(1,1) translate(100,50)" opacity="1.000000" fill="#000"/>')
        p = paths(root)[0]
        self.assertIsNone(p.get('transform')); self.assertIsNone(p.get('opacity'))
        self.assertTrue(p.get('d').startswith('M100 50'))

    def test_rotation_transform_is_kept(self):
        root, counts = run('<path d="M0 0H10V10H0Z" transform="rotate(10)" fill="#000"/>')
        self.assertEqual(counts['paths_skipped'], 1)
        self.assertEqual(paths(root)[0].get('transform'), 'rotate(10)')

    def test_tiny_straight_collinear_axis(self):
        # Near-duplicate anchor, a cubic that is a line, a mid-run anchor and a 0.3 degree tilt.
        root, counts = run('<path fill="#000" d="M0 0L100 0.3L100.05 0.3L100 100C100 33 100 66 100 100L50 100L0 100Z"/>')
        d = paths(root)[0].get('d')
        # Four exact-axis edges; the merged corner may move by less than the tiny-anchor tolerance.
        import re
        m = re.fullmatch(r'M0 0\.15H([\d.]+)V100H0Z', d)
        self.assertTrue(m, d)
        self.assertAlmostEqual(float(m.group(1)), 100, delta=0.05)
        self.assertGreaterEqual(counts['tiny_merged'] + counts['collinear_removed'], 2)
        self.assertGreaterEqual(counts['axis_snapped'], 1)

    def test_real_corners_survive(self):
        root, _ = run('<path fill="#000" d="M0 0L100 0L100 100L0 100Z"/>')
        self.assertEqual(paths(root)[0].get('d'), 'M0 0H100V100H0Z')

    def test_almost_smooth_join_is_aligned_but_a_corner_is_not(self):
        smooth, a = run('<path fill="#000" d="M0 0C30 0 60 5 100 10C130 14 160 40 200 100L0 100Z"/>')
        self.assertEqual(a['joins_smoothed'], 1)
        corner, b = run('<path fill="#000" d="M0 0C30 0 60 5 100 10C100 60 100 90 100 100L0 100Z"/>')
        self.assertEqual(b['joins_smoothed'], 0)

    def test_specks_are_removed_but_real_shapes_stay(self):
        root, counts = run('<path fill="#000" d="M0 0H100V100H0Z M200 200h1v1h-1Z"/><path fill="#f00" d="M300 300h1v1h-1Z"/>')
        self.assertEqual(counts['specks_removed'], 2)
        self.assertEqual(counts['shapes_removed'], 1)
        self.assertEqual(len(paths(root)), 1)
        self.assertEqual(paths(root)[0].get('d'), 'M0 0H100V100H0Z')


    def test_merge_across_the_start_of_a_closed_path_keeps_segments_aligned(self):
        # The near-duplicate pair straddles the subpath start; the cubic must stay attached to its anchors.
        root, counts = run('<path fill="#000" d="M0 0.1L100 0C150 50 150 150 100 200L0 200L0 0Z"/>', no_fit=True)
        d = paths(root)[0].get('d')
        import re
        m = re.search(r'C150 ([\d.]+) 150 150 100 200', d)
        self.assertTrue(m, d)                       # the cubic still runs between its own anchors
        self.assertAlmostEqual(float(m.group(1)), 50, delta=0.1)
        self.assertEqual(d.count('C'), 1)

    def test_thin_shape_gets_a_thin_tolerance(self):
        # A 0.6-unit sliver with anchors 0.15 apart: the size-based tolerance (0.2) would merge them,
        # the thickness cap (12% of 0.6) must not.
        d = 'M0 0H100V0.6H50.15L50 0.6H0Z'
        root, counts = run(f'<path fill="#000" d="{d}"/>', speck_area=0, no_fit=True)
        self.assertEqual(counts['tiny_merged'], 0)

    def test_long_handle_join_is_left_for_review(self):
        root, counts = run('<path fill="#000" d="M0 0C100 0 200 5 300 10C400 20 450 100 450 200L0 200Z"/>')
        self.assertEqual(counts['joins_smoothed'], 0)
        self.assertEqual(counts['joins_left_for_review'], 1)

    def test_polyline_arc_becomes_curves(self):
        import math
        pts = [(250 + 100 * math.cos(math.radians(a)), 250 + 100 * math.sin(math.radians(a))) for a in range(180, 361, 6)]
        d = 'M' + 'L'.join(f'{x:.3f} {y:.3f}' for x, y in pts) + 'Z'
        root, counts = run(f'<path fill="#000" d="{d}"/>', fit=0.2)
        if counts['runs_refitted'] == 0:
            self.skipTest('curve fitting needs numpy and Pillow')
        out = paths(root)[0].get('d')
        self.assertLess(out.count('C') + out.count('L'), 8)
        self.assertGreater(counts['refit_anchors_saved'], 20)


class ColorTests(unittest.TestCase):
    def test_near_colors_share_a_swatch_distinct_ones_do_not(self):
        root, counts = run('<path d="M0 0H9V9H0Z" fill="#202020"/><path d="M20 0H29V9H20Z" fill="#222222"/>'
                           '<path d="M40 0H49V9H40Z" fill="#ff0000"/>', no_paths=True)
        fills = [e.get('fill') for e in paths(root)]
        self.assertEqual(fills[0], fills[1])
        self.assertNotEqual(fills[0], fills[2])
        self.assertEqual((counts['colors_before'], counts['colors_after']), (3, 2))

    def test_flat_gradient_becomes_a_color_and_real_one_stays(self):
        defs = ('<defs><linearGradient id="flat"><stop offset="0" style="stop-color:#404040"/>'
                '<stop offset="1" style="stop-color:#424242"/></linearGradient>'
                '<linearGradient id="real"><stop offset="0" stop-color="#000000"/>'
                '<stop offset="1" stop-color="#ffffff"/></linearGradient></defs>')
        root, counts = run(defs + '<path d="M0 0H9V9H0Z" fill="url(#flat)"/><path d="M20 0H29V9H20Z" fill="url(#real)"/>',
                           no_paths=True)
        a, b = paths(root)
        self.assertTrue(a.get('fill').startswith('#'))
        self.assertEqual(b.get('fill'), 'url(#real)')
        ids = [g.get('id') for g in root.iter() if g.tag.endswith('Gradient')]
        self.assertEqual(ids, ['real'])

    def test_translucent_gradient_is_not_flattened(self):
        defs = ('<defs><linearGradient id="g"><stop offset="0" stop-color="#404040" stop-opacity="0.2"/>'
                '<stop offset="1" stop-color="#404040" stop-opacity="1"/></linearGradient></defs>')
        root, _ = run(defs + '<path d="M0 0H9V9H0Z" fill="url(#g)"/>', no_paths=True)
        self.assertEqual(paths(root)[0].get('fill'), 'url(#g)')

    def test_identical_gradients_merge(self):
        stops = '<stop offset="0" stop-color="#000000"/><stop offset="1" stop-color="#ffffff"/>'
        defs = f'<defs><linearGradient id="a">{stops}</linearGradient><linearGradient id="b">{stops}</linearGradient></defs>'
        root, _ = run(defs + '<path d="M0 0H9V9H0Z" fill="url(#b)"/><path d="M20 0H29V9H20Z" fill="url(#a)"/>',
                      no_paths=True)
        self.assertEqual(len({e.get('fill') for e in paths(root)}), 1)
        self.assertEqual(len([g for g in root.iter() if g.tag.endswith('Gradient')]), 1)

    def test_delta_e_orders_sensibly(self):
        self.assertLess(delta_e(parse_color('#202020'), parse_color('#222222')), 4)
        self.assertGreater(delta_e(parse_color('#202020'), parse_color('#ff0000')), 40)



class SharedBoundaryTests(unittest.TestCase):
    def edges(self, root):
        from clean_paths import parse
        out = []
        for p in paths(root):
            sub = parse(p.get('d'))[0]
            out.append({tuple(round(v, 4) for v in sub.points[k]) for k in range(len(sub.points))})
        return out

    def test_both_neighbours_get_the_same_cleaned_edge(self):
        # Two shapes share a noisy vertical edge (collinear extra anchors); both must end up identical on it.
        left = '<path fill="#111" d="M0 0H100L100 40L100.02 50L100 100H0Z"/>'
        right = '<path fill="#222" d="M100 0H200V100H100L100.02 50L100 40Z"/>'
        root, _ = run(left + right, no_fit=True, speck_area=0, no_colors=True)
        a, b = self.edges(root)
        self.assertEqual({p for p in a if p[0] >= 99.9}, {p for p in b if p[0] <= 100.1})

    def test_single_segment_shared_edge_keeps_its_own_endpoints(self):
        # Regression: a one-segment chain read the same in both directions, so the second shape
        # received its neighbour's copy reversed and lost an anchor.
        left = '<path fill="#111" d="M0 0H100C110 30 110 70 100 100H0Z"/>'
        right = '<path fill="#222" d="M200 0H100C110 30 110 70 100 100H200Z"/>'
        root, _ = run(left + right, no_fit=True, speck_area=0, no_colors=True)
        for p, expected in zip(paths(root), ({(0, 0), (100, 0), (100, 100), (0, 100)},
                                             {(200, 0), (100, 0), (100, 100), (200, 100)})):
            from clean_paths import parse
            got = {tuple(round(v) for v in q) for q in parse(p.get('d'))[0].points}
            self.assertEqual(got, expected)

    def test_speck_filling_a_hole_is_absorbed_not_left_as_a_hole(self):
        # In cut-out art a speck is a shape that exactly fills a hole in its neighbour.
        a = '<path fill="#111" d="M0 0H50V50H0Z M10 10V11H11V10Z"/>'
        speck = '<path fill="#333" d="M10 10H11V11H10Z"/>'
        root, counts = run(a + speck, no_fit=True, no_colors=True)
        self.assertEqual(counts['specks_absorbed'], 1)
        self.assertEqual(counts['specks_removed'], 0)
        self.assertEqual(len(paths(root)), 1)

    def test_speck_touching_nothing_is_removed(self):
        root, counts = run('<path fill="#111" d="M0 0H50V50H0Z"/><path fill="#333" d="M200 200H201V201H200Z"/>',
                           no_fit=True, no_colors=True)
        self.assertEqual(counts['specks_removed'], 1)


class SimplificationTests(unittest.TestCase):
    BIG = '<path fill="#111111" d="M0 0H100V5V100H0Z"/>'

    def test_small_region_of_similar_paint_is_spliced_into_its_neighbour(self):
        small = '<path fill="#131313" d="M100 0H105V5H100Z"/>'     # shares the edge (100,0)-(100,5)
        root, counts = run(self.BIG + small, min_region=40, no_fit=True, no_colors=True, speck_area=0)
        self.assertEqual((counts['regions_absorbed'], counts['regions_spliced']), (1, 1))
        (p,) = paths(root)
        from clean_paths import parse
        self.assertEqual(len(parse(p.get('d'))), 1)
        points = {(round(x), round(y)) for x, y in parse(p.get('d'))[0].points}
        self.assertEqual(points, {(0, 0), (100, 0), (105, 0), (105, 5), (100, 5), (100, 100), (0, 100)} - {(100, 0)})

    def test_small_region_of_different_paint_survives(self):
        small = '<path fill="#ff0000" d="M100 0H105V5H100Z"/>'
        root, counts = run(self.BIG + small, min_region=40, no_fit=True, no_colors=True, speck_area=0)
        self.assertEqual(counts['regions_kept_distinct'], 1)
        self.assertEqual(len(paths(root)), 2)

    def test_long_thin_region_survives_however_small_its_area(self):
        # A 40 x 0.5 bar of near-identical paint: 20 square units is under the limit, but it is a frame, not residue.
        big = '<path fill="#111111" d="M0 0H100V100H0Z"/>'
        bar = '<path fill="#121212" d="M0 100H40V100.5H0Z"/>'          # long: half-perimeter 40 > 4*sqrt(40)
        root, counts = run(big + bar, min_region=40, no_fit=True, no_colors=True, speck_area=0)
        self.assertEqual(counts['regions_kept_thin'], 1)
        self.assertEqual(counts['regions_absorbed'], 0)
        root, counts = run(big + bar, min_region=40, no_fit=True, no_colors=True, speck_area=0, allow_thin=True)
        self.assertEqual(counts['regions_kept_thin'], 0)

    def test_short_thin_sliver_is_still_absorbed(self):
        big = '<path fill="#111111" d="M0 100H8H100V200H0Z"/>'
        sliver = '<path fill="#121212" d="M0 100V99.5H8V100Z"/>'
        root, counts = run(big + sliver, min_region=40, no_fit=True, no_colors=True, speck_area=0)
        self.assertEqual(counts['regions_kept_thin'], 0)
        self.assertEqual(counts['regions_absorbed'], 1)

    def test_regions_above_the_limit_are_kept(self):
        small = '<path fill="#131313" d="M100 0H105V5H100Z"/>'
        root, counts = run(self.BIG + small, min_region=10, no_fit=True, no_colors=True, speck_area=0)
        self.assertEqual(counts['regions_absorbed'], 0)
        self.assertEqual(len(paths(root)), 2)

    def test_absorbing_a_region_removes_its_outline_not_just_its_fill(self):
        small = '<path fill="#131313" d="M100 0H105V5H100Z"/>'
        before, _ = run(self.BIG + small, no_fit=True, no_colors=True, speck_area=0)
        after, _ = run(self.BIG + small, min_region=40, no_fit=True, no_colors=True, speck_area=0)
        count = lambda r: sum(p.get('d').count('H') + p.get('d').count('V') + p.get('d').count('L') for p in paths(r))
        self.assertLess(count(after), count(before))


class MergeTests(unittest.TestCase):
    def merged(self, body):
        return run(body, merge=True, no_paths=True, no_colors=True, speck_area=0)

    def test_touching_same_paint_becomes_one_path_with_holes_kept(self):
        # A ring (evenodd, both contours clockwise) touching a square: union, ring hole stays open.
        root, counts = self.merged(
            '<path fill="#123456" fill-rule="evenodd" d="M0 0H100V100H0Z M25 25H75V75H25Z"/>'
            '<path fill="#123456" d="M100 0H200V100H100Z"/>')
        self.assertEqual(counts['shapes_merged'], 1)
        (p,) = paths(root)
        from clean_paths import parse, signed_area, outline
        signs = sorted(1 if signed_area(outline(s)) > 0 else -1 for s in parse(p.get('d')))
        self.assertEqual(signs, [-1, 1, 1])        # hole reversed so nonzero keeps it open

    def test_far_apart_or_different_paint_stay_separate(self):
        root, counts = self.merged('<path fill="#123456" d="M0 0H10V10H0Z"/><path fill="#123456" d="M50 0H60V10H50Z"/>'
                                   '<path fill="#654321" d="M10 0H20V10H10Z"/>')
        self.assertEqual(counts['shapes_merged'], 0)
        self.assertEqual(len(paths(root)), 3)

    def test_stacking_is_respected(self):
        # A red shape lies over the first blue square and under the second: neither can move past it.
        root, counts = self.merged('<path fill="#0000ff" d="M0 0H10V10H0Z"/>'
                                   '<path fill="#ff0000" d="M5 0H15V10H5Z"/>'
                                   '<path fill="#0000ff" d="M10 0H20V10H10Z"/>')
        self.assertEqual(counts['shapes_merged'], 0)
        self.assertEqual(counts['merges_blocked_by_order'], 1)

    def test_unrelated_shape_in_between_does_not_block(self):
        root, counts = self.merged('<path fill="#0000ff" d="M0 0H10V10H0Z"/>'
                                   '<path fill="#ff0000" d="M200 200H210V210H200Z"/>'
                                   '<path fill="#0000ff" d="M10 0H20V10H10Z"/>')
        self.assertEqual(counts['shapes_merged'], 1)
        self.assertEqual(len(paths(root)), 2)

    def test_gradients_referenced_ids_and_translucency_are_not_merged(self):
        defs = '<defs><linearGradient id="g"><stop offset="0" stop-color="#000"/><stop offset="1" stop-color="#fff"/></linearGradient></defs>'
        root, counts = self.merged(defs + '<path fill="url(#g)" d="M0 0H10V10H0Z"/><path fill="url(#g)" d="M10 0H20V10H10Z"/>'
                                   '<path id="keep" fill="#111111" d="M0 20H10V30H0Z"/><path fill="#111111" d="M10 20H20V30H10Z"/>'
                                   '<use href="#keep"/>'
                                   '<path fill="#222222" opacity="0.5" d="M0 40H10V50H0Z"/><path fill="#222222" opacity="0.5" d="M10 40H20V50H10Z"/>')
        self.assertEqual(counts['shapes_merged'], 0)


if __name__ == '__main__':
    unittest.main()
