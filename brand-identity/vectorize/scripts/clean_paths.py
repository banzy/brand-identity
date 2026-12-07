#!/usr/bin/env python3
"""Bulk cleanup of a traced SVG: path hygiene, palette consolidation, debris removal, optional merging.

    python scripts/clean_paths.py in.svg --out out.svg [--report report.json] [--merge]

What a designer does first with a poor trace, done to every shape within stated tolerances:

  Paths      bakes pure translate/scale(1) transforms into the coordinates; refits runs of smooth-joined
             segments (a curve drawn as a polyline, or over-segmented Beziers) as fewer cubics within
             --fit of the original edge, never across a sharp corner (needs numpy and Pillow, otherwise
             skipped); merges anchors closer than --tiny; turns cubics that are
             straight lines into lines; removes anchors in the middle of a straight run; snaps lines
             within --axis-deg of horizontal/vertical to exact; aligns the handles of almost-smooth
             joins (up to --smooth-deg); rounds to --precision decimals. Sharp corners are never touched.
  Boundaries A traced file stores every edge shared by two shapes twice; cleaning shapes one at a
             time moves the copies differently and opens hairline seams. Edges are therefore cleaned
             once, on a shared graph: each outline is cut at junctions (where the set of neighbours
             changes), the runs between junctions are cleaned once with fixed ends, and both
             neighbours receive the same result. Junction anchors never move, which is why dense
             cut-out art keeps most of its anchors.
  Colors     flattens gradients whose stops differ by less than --flat-de (CIE76 delta E) into one
             color; snaps all colors to a palette in which no two swatches are closer than --de; drops
             unused definitions and merges identical gradients.
  Debris     tiny closed subpaths (--speck-area square pixels at natural size; 0 disables) are given to
             the neighbour they share the most edge with, or deleted if they touch nothing.
  --merge    joins touching shapes of identical paint into one path (curves kept, holes kept, stacking
             order respected), so they scan-convert together and cannot show a seam.

Tolerances default to fractions of the artwork size, and every move is also capped at 12% of the
shape's own thickness (2 x area / perimeter), so a hairline gets a hairline tolerance. Accumulated
drift of merged anchors is capped too, and smoothing that would swing a long handle is left for review.
Shapes whose paths use arcs, or that carry other transforms, keep their geometry (colors are still
cleaned). Nothing is re-traced. Compare renders afterwards (compare_rasters.py, worst regions) and
run find_seams.py; lower a tolerance or use --no-paths / --no-colors if a region changed.
Needs nothing beyond Python 3.
"""
import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

try:                                   # optional: curve fitting needs numpy and Pillow (see fit_curves.py)
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent))
    import numpy as np
    import fit_curves as fc
except ImportError:
    np = fc = None

SVG = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
TOKEN = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])|([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)")
ARITY = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "blue": "#0000ff", "green": "#008000",
         "yellow": "#ffff00", "gray": "#808080", "grey": "#808080", "orange": "#ffa500"}


def local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


# ----------------------------------------------------------------------------- path model
class Subpath:
    """Anchors plus, per segment k (anchor k to k+1, wrapping when closed), None for a line or (c1, c2)."""

    def __init__(self, points, controls, closed):
        self.points, self.controls, self.closed = points, controls, closed
        self.drift = []                     # how far each anchor has moved from the source (set by clean_subpath)

    def count(self):
        return len(self.points) if self.closed else len(self.points) - 1

    def end(self, k):
        return self.points[(k + 1) % len(self.points)]


def parse(d):
    """Return a list of Subpath, or None when the data uses arcs or is malformed."""
    tokens = [(m.group(1), m.group(2)) for m in TOKEN.finditer(d)]
    out, current, command, args, last_ctrl, last_cmd = [], None, None, [], None, None
    x = y = sx = sy = 0.0

    def start(px, py):
        nonlocal current
        current = Subpath([(px, py)], [], False)
        out.append(current)

    def line(px, py):
        current.points.append((px, py)); current.controls.append(None)

    def cubic(c1, c2, p):
        current.points.append(p); current.controls.append((c1, c2))

    i, ready = 0, False
    while i < len(tokens):
        letter, number = tokens[i]
        if letter:
            command, i = letter, i + 1
            if command in "Aa":
                return None
            if command in "Zz":
                if current is None:
                    return None
                current.closed = True
                if len(current.points) > 1 and current.points[-1] == current.points[0]:
                    current.points.pop()            # the last segment already ends at the start
                else:
                    current.controls.append(None)   # Z adds the closing line
                x, y = sx, sy
                current = None
                last_ctrl, last_cmd = None, "Z"
                continue
        if command is None:
            return None
        n = ARITY[command.upper()]
        values = []
        while len(values) < n and i < len(tokens) and tokens[i][1] is not None:
            values.append(float(tokens[i][1])); i += 1
        if len(values) < n:
            return None
        rel = command.islower()
        up = command.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if up == "M":
            x, y = values[0] + ox, values[1] + oy
            sx, sy = x, y
            start(x, y)
            command = "l" if rel else "L"   # further pairs are implicit linetos
            last_ctrl = None
        else:
            if current is None:             # drawing after Z continues from the subpath start
                start(x, y)
            if up == "L":
                x, y = values[0] + ox, values[1] + oy; line(x, y); last_ctrl = None
            elif up == "H":
                x = values[0] + (x if rel else 0.0); line(x, y); last_ctrl = None
            elif up == "V":
                y = values[0] + (y if rel else 0.0); line(x, y); last_ctrl = None
            elif up == "C":
                c1 = (values[0] + ox, values[1] + oy); c2 = (values[2] + ox, values[3] + oy)
                p = (values[4] + ox, values[5] + oy)
                cubic(c1, c2, p); x, y = p; last_ctrl = c2
            elif up == "S":
                c1 = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if last_ctrl and last_cmd in "CS" else (x, y)
                c2 = (values[0] + ox, values[1] + oy); p = (values[2] + ox, values[3] + oy)
                cubic(c1, c2, p); x, y = p; last_ctrl = c2
            elif up in "QT":
                if up == "Q":
                    q = (values[0] + ox, values[1] + oy); p = (values[2] + ox, values[3] + oy)
                else:
                    q = (2 * x - last_ctrl[0], 2 * y - last_ctrl[1]) if last_ctrl and last_cmd in "QT" else (x, y)
                    p = (values[0] + ox, values[1] + oy)
                c1 = (x + 2 / 3 * (q[0] - x), y + 2 / 3 * (q[1] - y))
                c2 = (p[0] + 2 / 3 * (q[0] - p[0]), p[1] + 2 / 3 * (q[1] - p[1]))
                cubic(c1, c2, p); x, y = p; last_ctrl = q
        last_cmd = up
    return [s for s in out if len(s.points) > 1 or s.closed]


def number_text(value, precision):
    text = f"{value:.{precision}f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def serialize(subpaths, precision):
    parts = []
    for s in subpaths:
        f = lambda p: f"{number_text(p[0], precision)} {number_text(p[1], precision)}"
        parts.append("M" + f(s.points[0]))
        previous = s.points[0]
        for k in range(s.count()):
            end, ctrl = s.end(k), s.controls[k]
            if s.closed and k == s.count() - 1 and ctrl is None:
                break                                   # Z draws the closing line
            if ctrl is None:
                same_x = number_text(end[0], precision) == number_text(previous[0], precision)
                same_y = number_text(end[1], precision) == number_text(previous[1], precision)
                if same_x and not same_y:
                    parts.append("V" + number_text(end[1], precision))
                elif same_y and not same_x:
                    parts.append("H" + number_text(end[0], precision))
                else:
                    parts.append("L" + f(end))
            else:
                parts.append("C" + f(ctrl[0]) + " " + f(ctrl[1]) + " " + f(end))
            previous = end
        if s.closed:
            parts.append("Z")
    return "".join(parts)


# ----------------------------------------------------------------------------- geometry passes
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def line_distance(p, a, b):
    length = dist(a, b)
    if length == 0:
        return dist(p, a)
    return abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / length


def merge_tiny(s, tiny, counts):
    """Join anchors closer than `tiny` into their midpoint, carrying the neighbouring handles along."""
    changed = True
    while changed and len(s.points) > 3:
        changed = False
        for k in range(s.count()):
            n = len(s.points)
            if n <= 3:
                break
            a, b = k, (k + 1) % n
            if k == s.count() - 1 and not s.closed:
                continue
            chord = dist(s.points[a], s.points[b])
            if chord >= tiny:
                continue
            spent = max(s.drift[a], s.drift[b]) + chord / 2
            if spent > tiny:                            # a run of tiny steps must not creep away
                continue
            mid = ((s.points[a][0] + s.points[b][0]) / 2, (s.points[a][1] + s.points[b][1]) / 2)
            prev_k, next_k = (a - 1) % n, b
            if not s.closed and (a == 0 or b == n - 1):
                continue                                # never move an open path's end
            shift_a = (mid[0] - s.points[a][0], mid[1] - s.points[a][1])
            shift_b = (mid[0] - s.points[b][0], mid[1] - s.points[b][1])
            move = lambda p, d: (p[0] + d[0], p[1] + d[1])
            if s.controls[prev_k] is not None:
                c1, c2 = s.controls[prev_k]; s.controls[prev_k] = (c1, move(c2, shift_a))
            if s.controls[next_k % len(s.controls)] is not None and next_k < len(s.controls):
                c1, c2 = s.controls[next_k]; s.controls[next_k] = (move(c1, shift_b), c2)
            if b == 0:                                  # wrapped: keep index 0, drop the last anchor
                s.points[0] = mid
                s.drift[0] = spent
                del s.points[a]
                del s.drift[a]
            else:
                s.points[a] = mid
                s.drift[a] = spent
                del s.points[b]
                del s.drift[b]
            del s.controls[a]                           # the removed segment a->b
            counts["tiny_merged"] += 1
            changed = True
            break


def straighten(s, tol, counts):
    for k in range(s.count()):
        ctrl = s.controls[k]
        if ctrl is None:
            continue
        a, b = s.points[k], s.end(k)
        chord = dist(a, b)
        if chord == 0:
            continue
        ok = all(line_distance(c, a, b) <= tol for c in ctrl)
        if ok:
            t = [((c[0] - a[0]) * (b[0] - a[0]) + (c[1] - a[1]) * (b[1] - a[1])) / chord ** 2 for c in ctrl]
            ok = all(-0.05 <= v <= 1.05 for v in t)    # handles stay within the chord's span
        if ok:
            s.controls[k] = None
            counts["straightened"] += 1


def drop_collinear(s, tol, counts):
    changed = True
    while changed and len(s.points) > 3:
        changed = False
        n = len(s.points)
        for k in range(n):
            if not s.closed and (k == 0 or k == n - 1):
                continue
            prev_k = (k - 1) % n
            if s.controls[prev_k] is not None or s.controls[k] is not None:
                continue
            a, p, b = s.points[prev_k], s.points[k], s.points[(k + 1) % n]
            if line_distance(p, a, b) <= tol and (p[0] - a[0]) * (b[0] - p[0]) + (p[1] - a[1]) * (b[1] - p[1]) > 0:
                del s.points[k]
                del s.drift[k]
                del s.controls[k]
                counts["collinear_removed"] += 1
                changed = True
                break


def snap_axis(s, axis_deg, max_shift, counts):
    def shift(k, dx, dy):
        n = len(s.points)
        p = s.points[k]
        s.points[k] = (p[0] + dx, p[1] + dy)
        out_k, in_k = k % len(s.controls) if s.controls else 0, (k - 1) % n
        if k < len(s.controls) and s.controls[k] is not None:
            c1, c2 = s.controls[k]; s.controls[k] = ((c1[0] + dx, c1[1] + dy), c2)
        if (s.closed or k > 0) and 0 <= in_k < len(s.controls) and s.controls[in_k] is not None:
            c1, c2 = s.controls[in_k]; s.controls[in_k] = (c1, (c2[0] + dx, c2[1] + dy))

    for k in range(s.count()):
        if s.controls[k] is not None:
            continue
        a, b = s.points[k], s.end(k)
        dx, dy = b[0] - a[0], b[1] - a[1]
        if math.hypot(dx, dy) == 0:
            continue
        tilt = math.degrees(math.atan2(abs(dy), abs(dx)))
        j = (k + 1) % len(s.points)
        if not s.closed and (k == 0 or j == len(s.points) - 1):
            continue                                    # an open chain's ends are fixed junctions
        if 0 < tilt <= axis_deg and abs(dy) / 2 <= max_shift:
            target = (a[1] + b[1]) / 2
            if abs(a[1] - target) > 1e-12:
                shift(k, 0, target - a[1]); shift(j, 0, target - b[1]); counts["axis_snapped"] += 1
        elif 0 < 90 - tilt <= axis_deg and abs(dx) / 2 <= max_shift:
            target = (a[0] + b[0]) / 2
            if abs(a[0] - target) > 1e-12:
                shift(k, target - a[0], 0); shift(j, target - b[0], 0); counts["axis_snapped"] += 1


def smooth_joins(s, smooth_deg, max_shift, counts):
    n = len(s.points)
    for k in range(n):
        if not s.closed and (k == 0 or k == n - 1):
            continue
        in_k, out_k = (k - 1) % n, k
        p = s.points[k]
        cin, cout = s.controls[in_k], s.controls[out_k]
        if cin is None and cout is None:
            continue
        d_in = (p[0] - (cin[1][0] if cin else s.points[in_k][0]), p[1] - (cin[1][1] if cin else s.points[in_k][1]))
        d_out = ((cout[0][0] if cout else s.end(out_k)[0]) - p[0], (cout[0][1] if cout else s.end(out_k)[1]) - p[1])
        l_in, l_out = math.hypot(*d_in), math.hypot(*d_out)
        if l_in < 1e-9 or l_out < 1e-9:
            continue
        a_in, a_out = math.atan2(d_in[1], d_in[0]), math.atan2(d_out[1], d_out[0])
        turn = (a_out - a_in + math.pi) % (2 * math.pi) - math.pi
        if not (1e-6 < abs(turn) <= math.radians(smooth_deg)):
            continue
        if cin is None:
            target = a_in                                   # a straight side keeps its direction
        elif cout is None:
            target = a_out
        else:                                               # both curved: split the difference
            target = a_in + turn * l_out / (l_in + l_out)
        new_in = new_out = None
        if cin is not None:
            h = math.hypot(cin[1][0] - p[0], cin[1][1] - p[1])
            new_in = (p[0] - h * math.cos(target), p[1] - h * math.sin(target))
        if cout is not None:
            h = math.hypot(cout[0][0] - p[0], cout[0][1] - p[1])
            new_out = (p[0] + h * math.cos(target), p[1] + h * math.sin(target))
        # A long handle swings its tip a long way for a small angle: that changes the curve, so skip.
        if (new_in and dist(new_in, cin[1]) > max_shift) or (new_out and dist(new_out, cout[0]) > max_shift):
            counts["joins_left_for_review"] += 1
            continue
        if new_in:
            s.controls[in_k] = (cin[0], new_in)
        if new_out:
            s.controls[out_k] = (new_out, cout[1])
        counts["joins_smoothed"] += 1


def outline(s):
    """The subpath as a polygon, sampling each cubic at a few points."""
    poly = []
    for k in range(s.count()):
        a, b, ctrl = s.points[k], s.end(k), s.controls[k]
        poly.append(a)
        if ctrl:
            for t in (0.25, 0.5, 0.75):
                u = 1 - t
                poly.append(tuple(u**3 * a[i] + 3 * u * u * t * ctrl[0][i] + 3 * u * t * t * ctrl[1][i] + t**3 * b[i]
                                  for i in (0, 1)))
    if not s.closed:
        poly.append(s.points[-1])
    return poly


def tangent_turn(s, k):
    """Turning angle in degrees at anchor k between the outgoing and incoming tangents (lines or cubics),
    or None at an open path's end."""
    n = len(s.points)
    if not s.closed and (k == 0 or k == n - 1):
        return None
    prev_k, p = (k - 1) % n, s.points[k]
    cin, cout = s.controls[prev_k], s.controls[k]
    a = cin[1] if cin and dist(cin[1], p) > 1e-9 else (cin[0] if cin and dist(cin[0], p) > 1e-9 else s.points[prev_k])
    b = cout[0] if cout and dist(cout[0], p) > 1e-9 else (cout[1] if cout and dist(cout[1], p) > 1e-9 else s.end(k))
    u, v = (p[0] - a[0], p[1] - a[1]), (b[0] - p[0], b[1] - p[1])
    if not (math.hypot(*u) and math.hypot(*v)):
        return 0.0
    return abs(math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])))


def segment_samples(s, k, spacing):
    """Points along segment k (excluding its start), as dense as `spacing`."""
    a, b, c = s.points[k], s.end(k), s.controls[k]
    if c is None:
        steps = max(1, int(math.ceil(dist(a, b) / spacing)))
        return [(a[0] + (b[0] - a[0]) * t / steps, a[1] + (b[1] - a[1]) * t / steps) for t in range(1, steps + 1)]
    reach = dist(a, c[0]) + dist(c[0], c[1]) + dist(c[1], b)
    steps = max(4, min(400, int(math.ceil(reach / spacing))))
    out = []
    for i in range(1, steps + 1):
        t = i / steps; u = 1 - t
        out.append((u**3 * a[0] + 3 * u * u * t * c[0][0] + 3 * u * t * t * c[1][0] + t**3 * b[0],
                    u**3 * a[1] + 3 * u * u * t * c[0][1] + 3 * u * t * t * c[1][1] + t**3 * b[1]))
    return out


def start_tangent(s, k):
    a, c = s.points[k], s.controls[k]
    for q in ((c[0], c[1], s.end(k)) if c else (s.end(k),)):
        if dist(a, q) > 1e-9:
            return fc.unit(np.array([q[0] - a[0], q[1] - a[1]]))
    return fc.unit(np.array([1.0, 0.0]))


def end_tangent(s, k):
    """Direction pointing back from the end of segment k along the segment."""
    b, c = s.end(k), s.controls[k]
    for q in ((c[1], c[0], s.points[k]) if c else (s.points[k],)):
        if dist(b, q) > 1e-9:
            return fc.unit(np.array([q[0] - b[0], q[1] - b[1]]))
    return fc.unit(np.array([-1.0, 0.0]))


def fit_polylines(s, error, max_turn, min_run, counts):
    """Refit runs of two or more smooth-joined segments (lines, cubics or both) with fewer cubics.

    Staircases and polylines standing in for curves, and over-segmented Beziers, are replaced by the
    simplest cubics that stay within `error` of the original edge (checked densely). Runs end at sharp
    corners, which are never smoothed, so a corner stays a corner.
    """
    if fc is None or error <= 0 or s.count() < min_run:
        return
    n = len(s.points)
    sharp = lambda k: tangent_turn(s, k) is None or tangent_turn(s, k) > max_turn
    if s.closed:
        start = next((k for k in range(n) if sharp(k)), None)
        if start is None:
            return
        if start:
            s.points = s.points[start:] + s.points[:start]
            s.controls = s.controls[start:] + s.controls[:start]
    count = s.count()
    spacing = max(error / 2, 0.02)
    out_points, out_controls, k = [], [], 0
    while k < count:
        j = k + 1
        while j < count and not sharp(j):
            j += 1
        parts = None
        if j - k >= min_run:
            samples = [s.points[k]]
            for i in range(k, j):
                samples.extend(segment_samples(s, i % count if s.closed else i, spacing))
            parts = fit_run(np.array(samples, dtype=float), start_tangent(s, k), end_tangent(s, (j - 1) % count),
                            error)
        if parts and len(parts) < j - k:
            for c in parts:
                out_points.append((float(c[0][0]), float(c[0][1])))
                out_controls.append(((float(c[1][0]), float(c[1][1])), (float(c[2][0]), float(c[2][1]))))
            counts["runs_refitted"] += 1
            counts["refit_anchors_saved"] += (j - k) - len(parts)
        else:
            for i in range(k, j):
                out_points.append(s.points[i]); out_controls.append(s.controls[i])
        k = j
    if not s.closed:
        out_points.append(s.points[-1])
    s.points, s.controls = out_points, out_controls
    s.drift = [0.0] * len(out_points)


def fit_run(samples, t_left, t_right, error):
    """Fit cubics through densely sampled points; None when the fit drifts from them by more than `error`."""
    if len(samples) < 4:
        return None
    parts = fc.merge_segments(samples, fc.fit_cubic(samples, t_left, t_right, error), error)
    for ctrl, lo, hi in parts:
        target = samples[lo:hi + 1]
        curve = fc.bezier(ctrl, np.linspace(0, 1, max(48, 3 * len(target))))   # as dense as the edge
        nearest = np.sqrt(((target[:, None, :] - curve[None, :, :]) ** 2).sum(-1)).min(axis=1)
        if nearest.max() > error * 1.25:
            return None
    return [ctrl for ctrl, _, _ in parts]


def area(s):
    poly = outline(s)
    return abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def thickness(s):
    """Typical width of the shape: 2 x area / perimeter (a bar of width w gives w; a disc of radius r gives r)."""
    poly = outline(s)
    perimeter = sum(dist(p, q) for p, q in zip(poly, poly[1:] + poly[:1]))
    if perimeter == 0:
        return 0.0
    return 2 * area(s) / perimeter


def clean_subpath(s, tolerances, counts, feature_fraction=0.12):
    """Every move is capped at a fraction of the shape's own thickness, so a hairline gets a hairline tolerance."""
    cap = feature_fraction * thickness(s) if s.closed and feature_fraction != float("inf") else float("inf")
    if cap < max(tolerances["tiny"], tolerances["straight"], tolerances["axis_shift"], tolerances["smooth_shift"]):
        tolerances = {k: (min(v, cap) if k in ("tiny", "straight", "axis_shift", "smooth_shift") else v)
                      for k, v in tolerances.items()}
    def tidy():
        s.drift = [0.0] * len(s.points)
        for _ in range(3):
            before = (len(s.points), sum(c is not None for c in s.controls))
            merge_tiny(s, tolerances["tiny"], counts)
            straighten(s, tolerances["straight"], counts)
            drop_collinear(s, tolerances["straight"], counts)
            snap_axis(s, tolerances["axis_deg"], tolerances["axis_shift"], counts)
            if (len(s.points), sum(c is not None for c in s.controls)) == before:
                break

    tidy()                                   # cheap exact cleanups first, so the fitter sees clean runs
    if tolerances.get("fit", 0) > 0:
        fit_polylines(s, min(tolerances["fit"], cap), tolerances["fit_turn"], 2, counts)
        tidy()                               # a refitted run that is really straight becomes a line
    smooth_joins(s, tolerances["smooth_deg"], tolerances["smooth_shift"], counts)


# ----------------------------------------------------------------------------- shared-boundary graph
def point_key(p):
    return (round(p[0], 4), round(p[1], 4))


def segment_key(s, k):
    a, b, c = point_key(s.points[k]), point_key(s.end(k)), s.controls[k]
    if c is None:
        return ("L",) + min((a, b), (b, a))
    c1, c2 = point_key(c[0]), point_key(c[1])
    return ("C",) + min((a, c1, c2, b), (b, c2, c1, a))


def reverse_open(points, controls):
    swap = lambda c: None if c is None else (c[1], c[0])
    return points[::-1], [swap(c) for c in controls[::-1]]


def paint_colors(root):
    """Mean color of every gradient by id, for judging how close a region's paint is to its neighbours'."""
    out = {}
    for g in root.iter():
        if local(g.tag) in ("linearGradient", "radialGradient") and g.get("id"):
            cols = [parse_color(style_get(st, "stop-color")) for st in g if local(st.tag) == "stop"]
            if cols and all(cols):
                out[g.get("id")] = tuple(sum(c[i] for c in cols) / len(cols) for i in range(3))
    return out


def entry_color(element, gradients):
    fill = style_get(element, "fill")
    ref = re.fullmatch(r"url\(\s*#([^)]+?)\s*\)", fill or "")
    return gradients.get(ref.group(1)) if ref else parse_color(fill)


def splice(target, region):
    """Union of two same-orientation closed loops that share exactly one run of identical edges.

    The shared run disappears; the rest of `target` and the rest of `region` are joined at its two ends.
    Returns the new Subpath, or None when the loops share no edges, more than one run, or everything.
    """
    def flags(s, other_keys):
        return [segment_key(s, k) in other_keys for k in range(s.count())]
    t_keys = {segment_key(target, k) for k in range(target.count())}
    r_keys = {segment_key(region, k) for k in range(region.count())}
    tf, rf = flags(target, r_keys), flags(region, t_keys)
    def run_bounds(f):
        n = len(f)
        if all(f) or not any(f):
            return None
        starts = [k for k in range(n) if f[k] and not f[k - 1]]
        return (starts[0], sum(f)) if len(starts) == 1 else None
    tb, rb = run_bounds(tf), run_bounds(rf)
    if tb is None or rb is None or tb[1] != rb[1]:
        return None
    n, m = target.count(), region.count()
    t_rest = [(tb[0] + tb[1] + i) % n for i in range(n - tb[1])]      # from the run's end around to its start
    r_rest = [(rb[0] + rb[1] + i) % m for i in range(m - rb[1])]
    a_point = target.points[tb[0]]                                    # where the target's run begins
    if point_key(region.points[r_rest[0]]) != point_key(a_point):
        return None
    points = [target.points[k] for k in t_rest] + [region.points[k] for k in r_rest]
    controls = [target.controls[k] for k in t_rest] + [region.controls[k] for k in r_rest]
    if point_key(region.end(r_rest[-1])) != point_key(points[0]):
        return None
    return Subpath(points, controls, True)


def absorb_regions(entries, limit, counts, colors=None, de=None, label="specks", keep_thin=0.0):
    """Hand small closed outer contours to the neighbour they share the most boundary with.

    This is simplification of the design, not of the nodes: a region below `limit` square units is
    detail the drawing does not need, and its neighbours simply grow into it. Boundaries stay shared,
    so no seam appears. With `colors` and `de`, only a neighbour whose paint is within `de` (CIE76)
    may take it, so a small region that really differs (an eye, a highlight) survives. A region that
    touches nothing is deleted. With `keep_thin`, a region whose P^2 / (4 pi A) exceeds it (a long thin
    bar: a window frame, a rule, a grille bar) is kept however small its area, since area is not importance, provided it is also long (half its perimeter
    above 4 x sqrt(limit)), so traced slivers are still absorbed. A region that exactly fills a hole in its neighbour just closes the hole.
    """
    if limit <= 0:
        return
    owners = {}
    for e, entry in enumerate(entries):
        for s in entry["subpaths"]:
            for k in range(s.count()):
                owners.setdefault(segment_key(s, k), set()).add(e)
    keys_of = lambda s: frozenset(segment_key(s, k) for k in range(s.count()))
    candidates = []
    for e, entry in enumerate(entries):
        polys = [outline(s) for s in entry["subpaths"]]
        for i, s in enumerate(entry["subpaths"]):
            if (s.closed and not getattr(s, "absorbed", False) and area(s) < limit
                    and not any(j != i and inside(polys[i][0], q) for j, q in enumerate(polys))):
                if keep_thin:
                    perimeter = sum(dist(p, q) for p, q in zip(polys[i], polys[i][1:] + polys[i][:1]))
                    long_enough = perimeter / 2 > 4 * math.sqrt(limit)      # a sliver is thin; a frame is thin and long
                    if area(s) > 0 and long_enough and perimeter ** 2 / (4 * math.pi * area(s)) > keep_thin:
                        counts["regions_kept_thin"] += 1
                        continue
                candidates.append((area(s), e, s))
    for _, e, s in sorted(candidates, key=lambda c: c[0]):
        if s not in entries[e]["subpaths"]:
            continue
        shared = {}
        for k in range(s.count()):
            for other in owners.get(segment_key(s, k), ()):
                if other != e:
                    shared[other] = shared.get(other, 0) + dist(s.points[k], s.end(k))
        if colors is not None and de is not None:
            mine = colors[e]
            shared = {o: v for o, v in shared.items()
                      if mine is not None and colors[o] is not None and delta_e(mine, colors[o]) <= de}
            if not shared:
                counts["regions_kept_distinct"] += 1
                continue
        entries[e]["subpaths"].remove(s)
        if not shared:
            counts[f"{label}_removed"] += 1
            continue
        target = max(shared, key=shared.get)
        theirs = entries[target]["subpaths"]
        mine_keys = keys_of(s)
        hole = next((t for t in theirs if t.closed and keys_of(t) == mine_keys), None)
        gone = set()                                     # edges that stop existing
        joined = None
        if hole is not None:
            theirs.remove(hole)                          # closes the hole; the boundary disappears
            gone = set(mine_keys)
        else:
            big = max((t for t in theirs if t.closed), key=area, default=None)
            if big is not None and (signed_area(outline(s)) > 0) != (signed_area(outline(big)) > 0):
                s = reverse(s)
            neighbour = max((t for t in theirs if t.closed and mine_keys & keys_of(t)),
                            key=lambda t: len(mine_keys & keys_of(t)), default=None)
            union = splice(neighbour, s) if neighbour is not None else None
            if union is not None:
                theirs[theirs.index(neighbour)] = union
                gone = mine_keys & keys_of(neighbour)
                counts["regions_spliced"] += 1
            else:                                        # several touching runs: keep the outline as its own subpath
                s.absorbed = True
                theirs.append(s)
        for key in mine_keys:
            if key in gone:
                owners.pop(key, None)
            else:
                owners[key] = (owners.get(key, set()) - {e}) | {target}
        counts[f"{label}_absorbed"] += 1


def clean_graph(entries, tolerances, counts, feature_fraction=0.12):
    """Clean every boundary once and give both neighbours the same result.

    Each edge shared by two shapes is stored twice in a traced file; cleaning shapes one at a time
    moves it two different ways and opens a seam. Here every closed subpath is cut at junctions
    (anchors where the set of shapes along the boundary changes, or that another shape touches), the
    runs between junctions are cleaned once as open chains with fixed ends, and each subpath is
    rebuilt from the cleaned chains. Junctions never move, so neighbours stay watertight.
    """
    subs = [(e, s) for e, entry in enumerate(entries) for s in entry["subpaths"]]
    owners, usage = {}, {}
    for i, (_, s) in enumerate(subs):
        for k in range(s.count()):
            owners.setdefault(segment_key(s, k), set()).add(i)
        for p in s.points:
            usage.setdefault(point_key(p), set()).add(i)
    thick = [thickness(s) if s.closed else float("inf") for _, s in subs]
    cleaned = {}
    for i, (_, s) in enumerate(subs):
        if not s.closed or s.count() < 2:
            if not s.closed:
                clean_subpath(s, tolerances, counts, feature_fraction)
            continue
        n = s.count()
        seg_owner = [frozenset(owners[segment_key(s, k)]) for k in range(n)]
        junctions = [k for k in range(n)
                     if seg_owner[k - 1] != seg_owner[k] or usage[point_key(s.points[k])] != seg_owner[k]]
        if not junctions and len(seg_owner[0]) == 1:   # a loop nobody else touches: clean it whole
            clean_subpath(s, tolerances, counts, feature_fraction)
            continue
        if not junctions:                               # a loop shared throughout with the same shapes
            junctions = [min(range(n), key=lambda k: point_key(s.points[k]))]
        new_points, new_controls = [], []
        for a, start in enumerate(junctions):
            end = junctions[(a + 1) % len(junctions)]
            length = (end - start) % n or n
            idx = [(start + t) % n for t in range(length + 1)]
            points = [s.points[t] for t in idx]
            controls = [s.controls[t] for t in idx[:-1]]
            keys = tuple(segment_key(s, t) for t in idx[:-1])
            canon = min(keys, keys[::-1])
            if canon not in cleaned:
                chain = Subpath(list(points), list(controls), False)
                cap = min(thick[o] for o in seg_owner[start]) * feature_fraction
                local = {k: (min(v, cap) if k in ("tiny", "straight", "axis_shift", "smooth_shift", "fit") else v)
                         for k, v in tolerances.items()}
                if len(chain.points) > 2:
                    clean_subpath(chain, local, counts, feature_fraction=float("inf"))
                counts["chains"] += 1
                cleaned[canon] = (chain.points, chain.controls)
            pts, ctl = cleaned[canon]
            # The cached copy may run the other way round (a neighbour traverses a shared edge backwards,
            # and a one-segment chain reads the same in both directions), so orient it by its end points.
            wrong = point_key(pts[0]) != point_key(points[0]) or (
                point_key(points[0]) == point_key(points[-1]) and len(points) > 2
                and point_key(pts[1]) != point_key(points[1]))
            if wrong:
                pts, ctl = reverse_open(pts, ctl)
            new_points.extend(pts[:-1])
            new_controls.extend(ctl)
        s.points, s.controls = new_points, new_controls
        s.drift = [0.0] * len(new_points)


# ----------------------------------------------------------------------------- merging same-paint shapes
def signed_area(poly):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(poly, poly[1:] + poly[:1])) / 2


def inside(point, poly):
    x, y = point
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    t = 0.0 if length == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def reverse(s):
    n = len(s.points)
    swap = lambda c: None if c is None else (c[1], c[0])
    if s.closed:
        points = [s.points[0]] + s.points[:0:-1]
        controls = [swap(s.controls[n - 1 - j]) for j in range(n)]
    else:
        points = s.points[::-1]
        controls = [swap(s.controls[n - 2 - j]) for j in range(n - 1)]
    return Subpath(points, controls, s.closed)


def normalized(subpaths, rule):
    """Subpaths oriented so outer contours are positive and holes negative, or None if the fill
    depends on anything else (open or self-overlapping winding the reorientation would change)."""
    if any(not s.closed for s in subpaths):
        return None
    polys = [outline(s) for s in subpaths]
    depths = [sum(1 for j, q in enumerate(polys) if j != i and inside(polys[i][0], q)) for i in range(len(polys))]
    signs = [1 if signed_area(p) > 0 else -1 for p in polys]
    if rule != "evenodd" and len({sign * (-1) ** d for sign, d in zip(signs, depths)}) > 1:
        return None                          # nonzero fill that relies on same-direction nesting
    return [s if sign * (-1) ** d > 0 else reverse(s) for s, sign, d in zip(subpaths, signs, depths)]


def bbox_of(subpaths):
    xs, ys = [], []
    for s in subpaths:
        for p in s.points:
            xs.append(p[0]); ys.append(p[1])
        for c in s.controls:
            if c:
                for q in c:
                    xs.append(q[0]); ys.append(q[1])
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def boxes_meet(a, b, eps=0.0):
    return a and b and not (a[2] + eps < b[0] or b[2] + eps < a[0] or a[3] + eps < b[1] or b[3] + eps < a[1])


def touching(polys_a, polys_b, eps):
    for pa in polys_a:
        for pb in polys_b:
            if inside(pa[0], pb) or inside(pb[0], pa):
                return True
            for p in pa:
                if any(segment_distance(p, a, b) <= eps for a, b in zip(pb, pb[1:] + pb[:1])):
                    return True
            for p in pb:
                if any(segment_distance(p, a, b) <= eps for a, b in zip(pa, pa[1:] + pa[:1])):
                    return True
    return False


MERGE_BLOCKERS = ("transform", "clip-path", "mask", "filter", "stroke", "marker-start", "marker-mid", "marker-end")


def merge_same_paint(root, eps, precision, counts):
    """Join touching shapes that share every presentation attribute into one path, keeping curves.

    Under nonzero, concatenated subpaths draw the union of the shapes when each is oriented outer-positive,
    and one scan-converted path has no seams. A shape is moved in the stacking order only past shapes
    whose bounding boxes do not overlap it, so the picture does not change.
    """
    referenced = set(re.findall(r"#([^\s\"')]+)", ET.tostring(root, encoding="unicode")))
    leaves, parents = [], {c: p for p in root.iter() for c in p}
    skip = {"defs", "clipPath", "mask", "pattern", "marker", "symbol", "title", "desc", "metadata", "style"}

    def walk(element):
        for child in element:
            tag = local(child.tag)
            if tag in skip:
                continue
            if tag in ("g", "a", "switch"):
                walk(child)
            else:
                leaves.append(child)
    walk(root)
    boxes, info = [], {}
    for index, element in enumerate(leaves):
        box = None
        if local(element.tag) == "path" and element.get("d"):
            subpaths = parse(element.get("d"))
            box = bbox_of(subpaths) if subpaths else None
            if subpaths and box and not element.get("transform"):
                info[index] = subpaths
        elif local(element.tag) == "rect" and not element.get("transform"):
            x, y = float(element.get("x", 0) or 0), float(element.get("y", 0) or 0)
            box = (x, y, x + float(element.get("width", 0) or 0), y + float(element.get("height", 0) or 0))
        elif local(element.tag) in ("circle", "ellipse") and not element.get("transform"):
            cx, cy = float(element.get("cx", 0) or 0), float(element.get("cy", 0) or 0)
            rx = float(element.get("r", element.get("rx", 0)) or 0); ry = float(element.get("r", element.get("ry", 0)) or 0)
            box = (cx - rx, cy - ry, cx + rx, cy + ry)
        boxes.append(box if box else (-math.inf, -math.inf, math.inf, math.inf))

    def key(element):
        style = element.get("style") or ""
        if any(element.get(a) or re.search(rf"(^|;)\s*{a}\s*:", style) for a in MERGE_BLOCKERS):
            return None
        if element.get("id") in referenced:
            return None
        fill = style_get(element, "fill")
        if fill in ("none", "transparent") or (fill or "").startswith("url("):
            return None                      # a gradient or pattern is laid out on its own shape's box
        for name in ("opacity", "fill-opacity"):
            value = style_get(element, name)
            if value and float(value) < 0.999:
                return None
        attrs = tuple(sorted((k, v) for k, v in element.attrib.items()
                             if k not in ("d", "id", "fill-rule") and not k.startswith("data-")))
        return id(parents[element]), attrs

    alive = [True] * len(leaves)

    def clear(lo, hi, box, members):
        return not any(alive[j] and j not in members and boxes_meet(boxes[j], box) for j in range(lo + 1, hi))

    clusters = {}
    for index, element in enumerate(leaves):
        if index not in info:
            continue
        k = key(element)
        rule = (style_get(element, "fill-rule") or "nonzero").strip()
        subpaths = normalized(info[index], rule) if k else None
        if subpaths is None:
            continue
        polys = [outline(s) for s in subpaths]
        mine = {"host": index, "members": {index}, "subpaths": subpaths, "polys": polys, "box": boxes[index]}
        for other in list(clusters.get(k, [])):
            if not boxes_meet(other["box"], mine["box"], eps) or not touching(other["polys"], mine["polys"], eps):
                continue
            first, second = sorted((other, mine), key=lambda c: c["host"])
            if clear(first["host"], second["host"], first["box"], first["members"] | second["members"]):
                host = second                                   # lift the earlier cluster up
            elif clear(first["host"], second["host"], second["box"], first["members"] | second["members"]):
                host = first                                    # sink the later shape down
            else:
                counts["merges_blocked_by_order"] += 1
                continue
            gone = first if host is second else second
            host_element = leaves[host["host"]]
            gone_element = leaves[gone["host"]]
            parents[gone_element].remove(gone_element)
            alive[gone["host"]] = False
            host["subpaths"] = (first["subpaths"] + second["subpaths"])
            host["polys"] = first["polys"] + second["polys"]
            host["members"] = first["members"] | second["members"]
            host["box"] = (min(first["box"][0], second["box"][0]), min(first["box"][1], second["box"][1]),
                           max(first["box"][2], second["box"][2]), max(first["box"][3], second["box"][3]))
            boxes[host["host"]] = host["box"]
            host_element.set("d", serialize(host["subpaths"], precision))
            if host_element.get("fill-rule"):
                host_element.set("fill-rule", "nonzero")
            if "fill-rule" in (host_element.get("style") or ""):
                style_set(host_element, "fill-rule", "nonzero")
            clusters[k].remove(other)
            mine = host
            counts["shapes_merged"] += 1
        clusters.setdefault(k, []).append(mine)


# ----------------------------------------------------------------------------- transforms
def bake_offset(transform):
    """(dx, dy) when the transform is only translations and unit scales, else None."""
    if not transform or not transform.strip():
        return 0.0, 0.0
    dx = dy = 0.0
    rest = transform.strip()
    while rest:
        m = re.match(r"\s*(translate|scale)\s*\(([^)]*)\)\s*,?", rest)
        if not m:
            return None
        values = [float(v) for v in NUMBER.findall(m.group(2))]
        if m.group(1) == "translate":
            if not values:
                return None
            dx += values[0]; dy += values[1] if len(values) > 1 else 0.0
        else:
            if not values or any(abs(v - 1) > 1e-9 for v in (values + values[:1])[:2]):
                return None
        rest = rest[m.end():]
    return dx, dy


# ----------------------------------------------------------------------------- colors
def parse_color(text):
    if not text:
        return None
    text = text.strip().lower()
    text = NAMED.get(text, text)
    m = re.fullmatch(r"#([0-9a-f]{6})", text)
    if m:
        v = m.group(1); return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"#([0-9a-f]{3})", text)
    if m:
        return tuple(int(c * 2, 16) for c in m.group(1))
    m = re.fullmatch(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", text)
    return tuple(int(v) for v in m.groups()) if m else None


def hex_color(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def lab(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116
    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(a, b):
    return math.dist(lab(a), lab(b))


def style_get(element, name):
    for part in (element.get("style") or "").split(";"):
        if ":" in part:
            key, value = part.split(":", 1)
            if key.strip() == name:
                return value.strip()
    return element.get(name)


def style_set(element, name, value):
    if element.get(name) is not None:
        element.set(name, value)
    style = element.get("style")
    if style and re.search(rf"(^|;)\s*{re.escape(name)}\s*:", style):
        element.set("style", re.sub(rf"((?:^|;)\s*{re.escape(name)}\s*:)[^;]*", rf"\g<1>{value}", style))
    elif element.get(name) is None:
        element.set(name, value)


def consolidate_colors(root, de, flat_de, counts):
    gradients = {g.get("id"): g for g in root.iter() if local(g.tag) in ("linearGradient", "radialGradient")}

    def stops(g):
        # Stops can be inherited through href; only self-contained gradients are analysed.
        return [s for s in g if local(s.tag) == "stop"]

    flat = {}
    for gid, g in gradients.items():
        items = stops(g)
        if not items:
            continue
        colors, ok = [], True
        for st in items:
            c = parse_color(style_get(st, "stop-color"))
            op = style_get(st, "stop-opacity")
            if c is None or (op is not None and float(op) < 0.999):
                ok = False
                break
            colors.append(c)
        if ok and max(delta_e(a, b) for a in colors for b in colors) <= flat_de:
            flat[gid] = tuple(sum(c[i] for c in colors) / len(colors) for i in range(3))

    # Gather every paint in use.
    usage = {}
    paints = []
    for element in root.iter():
        for name in ("fill", "stroke"):
            value = style_get(element, name)
            if not value or value in ("none", "currentColor", "inherit"):
                continue
            ref = re.fullmatch(r"url\(\s*#([^)]+?)\s*\)", value)
            if ref and ref.group(1) in flat:
                paints.append((element, name, flat[ref.group(1)], True))
                counts["gradients_flattened_refs"] += 1
                continue
            c = parse_color(value)
            if c is not None:
                paints.append((element, name, c, False))
    for _, _, c, _ in paints:
        usage[tuple(round(v) for v in c)] = usage.get(tuple(round(v) for v in c), 0) + 1
    for g in gradients.values():
        for st in stops(g):
            c = parse_color(style_get(st, "stop-color"))
            if c is not None:
                usage[c] = usage.get(c, 0)

    swatches = []                                   # most used first; each colour joins the first close swatch
    mapping = {}
    for color in sorted(usage, key=lambda c: (-usage[c], c)):
        if usage[color] == 0 and not swatches:
            pass
        home = next((s for s in swatches if delta_e(s, color) <= de), None)
        if home is None:
            swatches.append(color)
            home = color
        mapping[color] = home
    counts["colors_before"] = len({tuple(round(v) for v in c) for _, _, c, _ in paints})

    for element, name, c, was_gradient in paints:
        key = tuple(round(v) for v in c)
        style_set(element, name, hex_color(mapping.get(key, key)))
    for g in gradients.values():
        for st in stops(g):
            c = parse_color(style_get(st, "stop-color"))
            if c is not None:
                style_set(st, "stop-color", hex_color(mapping.get(c, c)))
    counts["colors_after"] = len({hex_color(mapping.get(tuple(round(v) for v in c), tuple(round(v) for v in c)))
                                  for _, _, c, _ in paints})

    # Merge identical gradients, drop unused ones.
    def signature(g):
        attrs = tuple(sorted((k, re.sub(r"(\d+\.\d{2})\d+", r"\1", v)) for k, v in g.attrib.items() if k != "id"))
        return local(g.tag), attrs, tuple((st.get("offset"), style_get(st, "stop-color"),
                                           style_get(st, "stop-opacity")) for st in stops(g))
    canonical, rename = {}, {}
    for gid, g in gradients.items():
        sig = signature(g)
        if sig in canonical:
            rename[gid] = canonical[sig]
        else:
            canonical[sig] = gid
    text_attrs = ("fill", "stroke", "style", "{%s}href" % XLINK, "href", "clip-path", "mask", "filter")
    used = set()
    for element in root.iter():
        for name in text_attrs:
            value = element.get(name)
            if not value:
                continue
            for gid in re.findall(r"url\(\s*#([^)\s]+)\s*\)", value) + (
                    [value[1:]] if name in ("href", "{%s}href" % XLINK) and value.startswith("#") else []):
                final = rename.get(gid, gid)
                used.add(final)
                if final != gid:
                    element.set(name, value.replace(f"#{gid}", f"#{final}"))
    for parent in root.iter():
        for child in list(parent):
            if local(child.tag) in ("linearGradient", "radialGradient") and child.get("id") not in used:
                parent.remove(child)
                counts["gradient_defs_removed"] += 1
    counts["gradients_after"] = len(used & set(gradients))
    counts["gradients_before"] = len(gradients)
    for g in gradients.values():
        for attr in ("x1", "x2", "y1", "y2", "cx", "cy", "r", "fx", "fy"):
            v = g.get(attr)
            if v:
                g.set(attr, re.sub(r"(\d+\.\d{2})\d+", r"\1", v).rstrip("0").rstrip(".") if "." in v and
                      not v.endswith("%") else re.sub(r"(\d+\.\d{2})\d+", r"\1", v))


# ----------------------------------------------------------------------------- driver
def artwork_size(root):
    view = [float(v) for v in NUMBER.findall(root.get("viewBox", ""))]
    if len(view) == 4 and view[2] > 0 and view[3] > 0:
        return max(view[2], view[3]), view[2]
    w = NUMBER.findall(root.get("width", "") or "")
    h = NUMBER.findall(root.get("height", "") or "")
    return max(float(w[0]) if w else 0, float(h[0]) if h else 0) or 1.0, float(w[0]) if w else 1.0


def natural_scale(root):
    view = [float(v) for v in NUMBER.findall(root.get("viewBox", ""))]
    width = NUMBER.findall(root.get("width", "") or "")
    if len(view) == 4 and width and float(width[0]) > 0:
        return view[2] / float(width[0])
    return 1.0


def clean(root, args):
    size, _ = artwork_size(root)
    scale = natural_scale(root)
    tolerances = {"tiny": args.tiny if args.tiny is not None else size * 0.0004,
                  "straight": args.straight if args.straight is not None else size * 0.0001,
                  "axis_deg": args.axis_deg, "smooth_deg": args.smooth_deg,
                  "axis_shift": size * 0.0003, "smooth_shift": size * 0.0004,
                  "fit": (args.fit if args.fit is not None else size * 0.0002) if fc is not None and not args.no_fit else 0,
                  "fit_turn": args.fit_turn}
    counts = {k: 0 for k in ("shapes", "paths_cleaned", "paths_skipped", "transforms_baked", "tiny_merged",
                             "straightened", "collinear_removed", "axis_snapped", "joins_smoothed",
                             "specks_removed", "shapes_removed", "joins_left_for_review", "runs_refitted", "refit_anchors_saved", "shapes_merged", "merges_blocked_by_order", "specks_absorbed", "chains", "regions_kept_thin", "regions_absorbed", "regions_spliced", "regions_removed", "regions_kept_distinct", "opacity_attrs_removed",
                             "gradients_flattened_refs", "gradient_defs_removed")}
    anchors_before = anchors_after = 0
    parents = {c: p for p in root.iter() for c in p}
    skip = {"defs", "clipPath", "mask", "pattern", "marker", "symbol"}

    def inside_skip(element):
        node = element
        while node in parents:
            node = parents[node]
            if local(node.tag) in skip:
                return True
        return False

    entries = []
    for element in list(root.iter()):
        if local(element.tag) != "path" or inside_skip(element) or not element.get("d"):
            continue
        counts["shapes"] += 1
        subpaths = parse(element.get("d"))
        offset = bake_offset(element.get("transform"))
        if subpaths is None or offset is None:
            counts["paths_skipped"] += 1
            continue
        anchors_before += sum(len(s.points) for s in subpaths)
        if offset != (0.0, 0.0) or element.get("transform"):
            dx, dy = offset
            for s in subpaths:
                s.points = [(x + dx, y + dy) for x, y in s.points]
                s.controls = [None if c is None else ((c[0][0] + dx, c[0][1] + dy), (c[1][0] + dx, c[1][1] + dy))
                              for c in s.controls]
            if element.get("transform"):
                del element.attrib["transform"]
                counts["transforms_baked"] += 1
        entries.append({"element": element, "subpaths": subpaths})
    absorb_regions(entries, args.speck_area * scale * scale, counts, label="specks")
    if args.min_region > 0:
        gradients = paint_colors(root)
        absorb_regions(entries, args.min_region * scale * scale, counts, [entry_color(en["element"], gradients) for en in entries],
                       args.region_de, label="regions",
                       keep_thin=0.0 if args.allow_thin else 3.0)
    if not args.no_paths:
        clean_graph(entries, tolerances, counts)
    for entry in entries:
        element, subpaths = entry["element"], entry["subpaths"]
        if not subpaths:
            parents[element].remove(element)
            counts["shapes_removed"] += 1
            continue
        element.set("d", serialize(subpaths, args.precision))
        anchors_after += sum(len(s.points) for s in subpaths)
        counts["paths_cleaned"] += 1
        opacity = element.get("opacity")
        if opacity and float(opacity) >= 0.9999:
            del element.attrib["opacity"]
            counts["opacity_attrs_removed"] += 1
    if not args.no_colors:
        consolidate_colors(root, args.de, args.flat_de, counts)
    if args.merge:
        merge_same_paint(root, args.merge_gap if args.merge_gap is not None else size * 0.0005,
                         args.precision, counts)
    counts.update(anchors_before=anchors_before, anchors_after=anchors_after)
    counts["tolerances"] = {k: round(v, 4) for k, v in tolerances.items()}
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--tiny", type=float, help="merge anchors closer than this (default 0.04%% of the size)")
    parser.add_argument("--straight", type=float, help="straight-line tolerance (default 0.01%% of the size)")
    parser.add_argument("--axis-deg", type=float, default=0.8, help="snap lines this close to H/V (default 0.8)")
    parser.add_argument("--smooth-deg", type=float, default=8.0, help="align joins turning at most this (default 8)")
    parser.add_argument("--precision", type=int, default=3, help="decimals in path data (default 3)")
    parser.add_argument("--de", type=float, default=4.0, help="palette merge distance, CIE76 delta E (default 4)")
    parser.add_argument("--flat-de", type=float, default=5.0, help="flatten gradients below this delta E (default 5)")
    parser.add_argument("--speck-area", type=float, default=2.0,
                        help="remove closed subpaths below this many square pixels, 0 disables (default 2)")
    parser.add_argument("--fit", type=float, help="curve-fit polyline runs within this distance "
                        "(default 0.02%% of the size; needs numpy and Pillow)")
    parser.add_argument("--fit-turn", type=float, default=35.0, help="a run ends at any anchor turning more than this (default 35)")
    parser.add_argument("--no-fit", action="store_true", help="do not curve-fit polyline runs")
    parser.add_argument("--min-region", type=float, default=0.0,
                        help="simplify the design: absorb closed regions below this many square pixels "
                             "(natural size) into the neighbour they share most boundary with, if its "
                             "paint is within --region-de (default 0 = off)")
    parser.add_argument("--region-de", type=float, default=12.0,
                        help="largest paint difference (CIE76) at which a small region may be absorbed (default 12)")
    parser.add_argument("--allow-thin", action="store_true",
                        help="let --min-region absorb long thin regions too (default: keep them)")
    parser.add_argument("--merge", action="store_true",
                        help="join touching shapes of identical paint into one path (curves kept, no seams)")
    parser.add_argument("--merge-gap", type=float, help="shapes this close count as touching (default 0.05%% of the size)")
    parser.add_argument("--no-paths", action="store_true", help="leave path geometry alone (colors and debris only)")
    parser.add_argument("--no-colors", action="store_true", help="leave colors and gradients alone")
    args = parser.parse_args()
    text = args.svg.read_text(encoding="utf-8")
    for prefix, uri in re.findall(r'xmlns:([\w-]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)
    ET.register_namespace("", SVG)
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError as error:
        parser.exit(1, f"Cannot parse SVG: {error}\n")
    counts = clean(root, args)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(args.out, encoding="utf-8", xml_declaration=True)
    counts.update(svg=str(args.out), bytes_before=len(text.encode()), bytes_after=args.out.stat().st_size)
    if args.report:
        args.report.write_text(json.dumps(counts, indent=2), encoding="utf-8")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
