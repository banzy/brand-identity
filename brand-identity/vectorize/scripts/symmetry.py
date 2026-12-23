"""Left-right symmetry: a shape that mirrors itself in the source is drawn from one half.

Fitting each side on its own gives two sides with different anchors. When the traced outline is its own
mirror image about a vertical axis, within the noise of an edge, the better fitted half is mirrored.

Deliberately narrow: the vertical axis only (top and bottom of letters such as B, 8 or S differ on
purpose), shapes large enough for a difference to be measured, exactly two crossings of the axis, and
never more anchors than before. The caller checks the result against the trace.
"""
import math

import numpy as np

import geometry as geo

MIN_DIAGONAL = 90.0      # pixels: below this a deliberate difference cannot be told from noise
MAX_STRAY = 1.2          # pixels the mirrored trace may stray from the trace, anywhere
MEAN_STRAY = 0.25        # and on average
SNAP = 4.0               # pixels: an anchor this close to the axis is on it
FLAT = 15.0              # degrees from horizontal at which a smooth crossing is made exactly horizontal


def mirror_point(p, axis):
    return np.array([2 * axis - p[0], p[1]], dtype=float)


def find_axis(loop, deviation):
    """The x of the vertical axis the traced outline mirrors itself about, or None."""
    low, high = loop.min(axis=0), loop.max(axis=0)
    if float(np.linalg.norm(high - low)) < MIN_DIAGONAL:
        return None
    middle = (low[0] + high[0]) / 2
    sample = loop[::4]                                   # coarse search, then check every point
    axis = min(middle + np.arange(-1.0, 1.01, 0.1),
               key=lambda x: deviation(np.column_stack([2 * x - sample[:, 0], sample[:, 1]]), loop)[1])
    worst, mean = deviation(np.column_stack([2 * axis - loop[:, 0], loop[:, 1]]), loop)
    return float(axis) if worst <= MAX_STRAY and mean <= MEAN_STRAY else None


def bezier_points(piece, t):
    t = np.asarray(t, dtype=float)[:, None]
    return ((1 - t) ** 3 * piece["p0"] + 3 * t * (1 - t) ** 2 * piece["h0"]
            + 3 * t ** 2 * (1 - t) * piece["h1"] + t ** 3 * piece["p1"])


def samples(piece):
    if piece["kind"] == "line":
        return piece["p0"] + np.linspace(0, 1, 400)[:, None] * (piece["p1"] - piece["p0"])
    if piece["kind"] == "arc":
        return geo.arc_points(piece, 0.1)
    return bezier_points(piece, np.linspace(0, 1, 800))


def split(piece, point_index, points):
    """The two parts of a piece cut at one of its sample points."""
    at = points[point_index].copy()
    first, second = dict(piece, p1=at, join="tangent"), dict(piece, p0=at.copy())
    if piece["kind"] == "curve":
        t = point_index / (len(points) - 1)
        p0, h0, h1, p1 = (np.asarray(piece[k], dtype=float) for k in ("p0", "h0", "h1", "p1"))
        a, b, c = p0 + t * (h0 - p0), h0 + t * (h1 - h0), h1 + t * (p1 - h1)
        d, e = a + t * (b - a), b + t * (c - b)
        first.update(h0=a, h1=d)
        second.update(h0=e, h1=c)
        first.pop("source", None)
        second.pop("source", None)
    return first, second


def cut_at_axis(pieces, axis):
    """(pieces, indices of the two junctions on the axis, whether each was cut inside a piece) or None."""
    ring = [dict(p) for p in pieces]
    for i, piece in enumerate(ring):                     # anchors already near the axis move onto it
        end = piece["p1"]
        if abs(end[0] - axis) <= SNAP:
            after = ring[(i + 1) % len(ring)]
            delta = np.array([axis - end[0], 0.0])
            piece["p1"], after["p0"] = end + delta, after["p0"] + delta
            if piece["kind"] == "curve":
                piece["h1"] = piece["h1"] + delta
            if after["kind"] == "curve":
                after["h0"] = after["h0"] + delta
    result, cuts = [], []
    for piece in ring:
        on_start, on_end = abs(piece["p0"][0] - axis) < 1e-6, abs(piece["p1"][0] - axis) < 1e-6
        points = samples(piece)
        side = np.sign(points[:, 0] - axis)
        inner = np.flatnonzero(side[:-1] * side[1:] < 0)
        inner = [i for i in inner if np.linalg.norm(points[i] - piece["p0"]) > SNAP
                 and np.linalg.norm(points[i] - piece["p1"]) > SNAP]
        if len(inner) > 1 or (on_start and on_end):
            return None
        if inner:
            i = int(inner[0])
            i = i if abs(points[i][0] - axis) <= abs(points[i + 1][0] - axis) else i + 1
            first, second = split(piece, i, points)
            first["p1"][0] = second["p0"][0] = axis
            result.append(first)
            cuts.append((len(result) - 1, True))
            result.append(second)
        else:
            result.append(piece)
            if on_end:
                cuts.append((len(result) - 1, False))
    return (result, cuts) if len(cuts) == 2 else None


def reflected(piece, axis):
    """The piece mirrored and run the other way, so that it continues the outline."""
    out = dict(piece, p0=mirror_point(piece["p1"], axis), p1=mirror_point(piece["p0"], axis))
    if piece["kind"] == "curve":
        out.update(h0=mirror_point(piece["h1"], axis), h1=mirror_point(piece["h0"], axis))
        out.pop("source", None)
    elif piece["kind"] == "arc":
        out["center"] = mirror_point(piece["center"], axis)    # mirroring and reversing keep the sweep
        out.pop("arc", None)
    else:
        point, direction = piece["carrier"]
        out["carrier"] = (mirror_point(point, axis), np.array([direction[0], -direction[1]]))
    return out


def level(piece, end, axis):
    """Make the curve handle at this end horizontal when it is already nearly so."""
    handle, anchor = ("h0", "p0") if end == 0 else ("h1", "p1")
    if piece["kind"] != "curve":
        return False
    d = piece[handle] - piece[anchor]
    if math.degrees(math.atan2(abs(d[1]), abs(d[0]))) > FLAT:
        return False
    piece[handle] = np.array([piece[handle][0], piece[anchor][1]])
    return True


def from_half(half, whole, axis):
    """A closed outline from one half; `whole` says whether each end cut through a single piece."""
    half = [dict(p) for p in half]
    other = [reflected(p, axis) for p in reversed(half)]
    for i in range(len(other) - 1):                      # a junction keeps its kind on both sides
        other[i]["join"] = half[len(half) - 2 - i]["join"]
    for end, (piece, twin) in enumerate(((half[-1], other[0]), (half[0], other[-1]))):
        at_start = 0 if end else 1
        smooth = level(piece, at_start, axis)
        level(twin, 1 - at_start, axis)
        junction = piece if end == 0 else twin
        junction["join"] = "tangent" if smooth or whole[end] else "corner"
    ring = half + other
    # A line or arc that was cut in two by the axis is one again.
    for end in (1, 0):
        i = len(half) - 1 if end == 0 else len(ring) - 1
        j = (i + 1) % len(ring)
        a, b = ring[i], ring[j]
        if not whole[end] or a["kind"] != b["kind"] or a["kind"] == "curve":
            continue
        joined = dict(a, p1=b["p1"], join=b["join"])
        if a["kind"] == "line":
            if abs(a["p0"][1] - a["p1"][1]) > 1.5:       # not level: it is two lines meeting at the axis
                continue
            y = (a["p0"][1] + b["p1"][1]) / 2
            joined.update(p0=np.array([a["p0"][0], y]), p1=np.array([b["p1"][0], y]),
                          carrier=(np.array([axis, y]), np.array([math.copysign(1.0, b["p1"][0] - a["p0"][0]), 0.0])))
            previous, following = ring[i - 1], ring[(j + 1) % len(ring)]
            previous["p1"], following["p0"] = joined["p0"].copy(), joined["p1"].copy()
        else:
            joined["center"] = np.array([axis, a["center"][1]])
        ring[i] = joined
        del ring[j]
    return ring


def mirrored(pieces, loop, deviation):
    """Candidate symmetric outlines for one contour, each built from one half of `pieces`."""
    axis = find_axis(loop, deviation)
    if axis is None:
        return []
    cut = cut_at_axis(pieces, axis)
    if cut is None:
        return []
    ring, ((a, a_whole), (b, b_whole)) = cut
    first, second = ring[a + 1:b + 1], ring[b + 1:] + ring[:a + 1]
    if not first or not second:
        return []
    return [from_half(first, (b_whole, a_whole), axis), from_half(second, (a_whole, b_whole), axis)]
