"""Large rounded corners: straight edges joined by true circular arcs (or meeting in sharp corners).

The straight-stretch search in fit_curves.py only accepts an edge when the outline bends sharply right
next to it, measured over a few pixels. A corner with a large radius bends too gently to pass, so the
whole outline was fitted as free curves with uneven corners. This rebuilds such an outline the way it was
drawn: find the straight edges with a window that grows with the shape, then give each pair of neighbouring
edges the one tangent arc that best matches the trace.

It is a hypothesis, never a preference: the result is returned only when it follows the whole traced
outline within `ACCEPT` pixels. Squircles, ellipses, letter bowls and other free shapes fail that test
and keep their curves.
"""
import math

import numpy as np

ACCEPT = 1.0        # pixels the rebuilt outline may stray from the trace, anywhere
FLAT_TURN = 1.5     # degrees of turn over the window still counted as straight
FLAT_OFFSET = 0.6   # pixels a straight edge may stray from its fitted line
ACCEPT_MEAN = 0.15  # with sharp corners, the average stray allowed: real arcs sit at pixel noise (about 0.12),
                    # while the bowls of D, B or P are within ACCEPT but not circles and sit above this
SHARP = 3.0         # a corner whose best radius is below this many pixels is a sharp corner


def left(u):
    return np.array([-u[1], u[0]])


def angle_between(u, v):
    """Signed degrees from direction u to direction v."""
    return math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], float(u @ v)))


def fit_line(points, along):
    """Least-squares line (point, unit direction pointing the way of travel)."""
    middle = points.mean(axis=0)
    direction = np.linalg.svd(points - middle)[2][0]
    return middle, direction if direction @ along >= 0 else -direction


def offsets(points, middle, direction):
    return np.abs((points - middle) @ left(direction))


def straight_edges(points, step):
    """Straight edges of a closed outline, in travel order: (middle index, sample indices, point, direction)."""
    count = len(points)
    diagonal = float(np.linalg.norm(points.max(axis=0) - points.min(axis=0)))
    reach = max(2, int(round(max(4.0, 0.012 * diagonal) / step)))
    before = points - np.roll(points, reach, axis=0)
    after = np.roll(points, -reach, axis=0) - points
    cross = before[:, 0] * after[:, 1] - before[:, 1] * after[:, 0]
    flat = np.degrees(np.abs(np.arctan2(cross, (before * after).sum(axis=1)))) < FLAT_TURN
    if flat.all() or not flat.any():
        return []
    start = int(np.argmin(flat))                     # begin the scan on a curved sample
    shortest = max(12.0, 0.04 * diagonal) / step
    edges, run = [], []
    for k in range(start, start + count + 1):
        if k < start + count and flat[k % count]:
            run.append(k % count)
            continue
        if len(run) >= shortest:
            trim = int(0.15 * len(run))              # the ends already lean into the corners
            core = run[trim:len(run) - trim]
            middle, direction = fit_line(points[core], points[core[-1]] - points[core[0]])
            if offsets(points[core], middle, direction).max() <= FLAT_OFFSET:
                edges.append((core[len(core) // 2], core, middle, direction))
        run = []
    merged = []
    for edge in edges:                               # two stretches of one edge, split by edge noise
        if merged:
            _, core, middle, direction = merged[-1]
            if abs(angle_between(direction, edge[3])) < 3 and offsets(points[edge[1]], middle, direction).max() < 1.0:
                both = core + edge[1]
                middle, direction = fit_line(points[both], direction)
                merged[-1] = (both[len(both) // 2], both, middle, direction)
                continue
        merged.append(edge)
    return merged


def minimise(function, low, high):
    """Golden-section search for the minimum of a one-humped function."""
    ratio = (math.sqrt(5) - 1) / 2
    for _ in range(40):
        a, b = high - ratio * (high - low), low + ratio * (high - low)
        low, high = (low, b) if function(a) < function(b) else (a, high)
    return (low + high) / 2


def arc_samples(center, radius, start, turn, count=90):
    first = math.atan2(start[1] - center[1], start[0] - center[0])
    angles = first + math.radians(turn) * np.linspace(0, 1, count)
    return center + radius * np.column_stack([np.cos(angles), np.sin(angles)])


def segment_distance(points, a, b):
    ab = b - a
    t = np.clip((points - a) @ ab / max(float(ab @ ab), 1e-12), 0.0, 1.0)
    return np.linalg.norm(points - (a + t[:, None] * ab), axis=1)


def arc_distance(points, center, radius, start, turn):
    arc = arc_samples(center, radius, start, turn)
    return np.min([segment_distance(points, a, b) for a, b in zip(arc, arc[1:])], axis=0)


def corner(points, first, second, orientation):
    """The tangent arc from edge `first` to edge `second`: {center, radius, turn, p0, p1} or None."""
    a, b = first[0], second[0]
    trace = points[a:b + 1] if b > a else np.vstack([points[a:], points[:b + 1]])
    (p, u), (q, v) = first[2:], second[2:]
    turn = angle_between(u, v)
    parallel = abs(turn) > 175                       # a half turn: the round end of a pill
    if parallel:
        turn = 180.0 * orientation
    if abs(turn) < 10:
        return None
    side = 1.0 if turn > 0 else -1.0
    head, tail = trace[0], trace[-1]
    head = p + u * float((head - p) @ u)             # trace ends projected onto their edges
    tail = q + v * float((tail - q) @ v)

    def build(value):
        if parallel:                                 # radius fixed by the gap; `value` slides the centre
            gap = float((q - p) @ left(u)) * side
            if gap <= 0:
                return None
            radius = gap / 2
            center = p + u * value + left(u) * side * radius
        else:                                        # `value` is the radius; both edges fix the centre
            radius = value
            a0, b0 = p + left(u) * side * radius, q + left(v) * side * radius
            det = u[0] * v[1] - u[1] * v[0]
            center = a0 + u * (((b0 - a0)[0] * v[1] - (b0 - a0)[1] * v[0]) / det)
        p0 = center - left(u) * side * radius
        p1 = center - left(v) * side * radius
        return {"center": center, "radius": radius, "turn": turn, "p0": p0, "p1": p1}

    def error(value):
        arc = build(value)
        if arc is None:
            return float("inf")
        distance = np.minimum(arc_distance(trace, arc["center"], arc["radius"], arc["p0"], turn),
                              np.minimum(segment_distance(trace, head, arc["p0"]),
                                         segment_distance(trace, arc["p1"], tail)))
        return float(np.mean(distance ** 2))

    if parallel:
        reach = (trace - p) @ u
        value = minimise(error, float(reach.min()) - 1, float(reach.max()) + 1)
    else:
        span = float(np.linalg.norm(trace.max(axis=0) - trace.min(axis=0)))
        value = minimise(error, 0.5, 2 * span / max(math.tan(math.radians(abs(turn)) / 2), 0.1))
    return build(value)


def rebuild(points, step, traced=None):
    """Lines and tangent arcs for a closed outline, or None when that does not describe it.

    `points` is the lightly smoothed outline sampled every `step` pixels. For an outline that also has
    sharp corners, pass the unsmoothed samples as `traced`: corners are then measured on them, and each
    may be sharp or rounded; at least one must be rounded. Pieces use fit_curves.py's format.
    """
    edges = straight_edges(points, step)
    if len(edges) < 2:
        return None
    x, y = points[:, 0], points[:, 1]
    orientation = 1.0 if float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) > 0 else -1.0
    measured = points if traced is None else traced
    arcs = [corner(measured, edge, edges[(i + 1) % len(edges)], orientation) for i, edge in enumerate(edges)]
    if any(arc is None for arc in arcs):
        return None
    if traced is None:
        if any(arc["radius"] < 2 for arc in arcs):
            return None
    else:
        for i, arc in enumerate(arcs):
            if arc["radius"] < SHARP:                # the two edges simply meet
                (p, u), (q, v) = edges[i][2:], edges[(i + 1) % len(edges)][2:]
                det = u[0] * v[1] - u[1] * v[0]
                if abs(det) < 1e-6:
                    return None
                meet = p + u * (((q - p)[0] * v[1] - (q - p)[1] * v[0]) / det)
                arc.update(radius=0.0, p0=meet, p1=meet.copy())
    rounded_ones = [(i, arc) for i, arc in enumerate(arcs) if arc["radius"] > 0]
    if not rounded_ones:
        return None
    radius = float(np.mean([arc["radius"] for _, arc in rounded_ones]))
    if all(abs(arc["radius"] - radius) <= max(1.0, 0.03 * radius) for _, arc in rounded_ones):
        for i, arc in rounded_ones:                  # one corner radius, as drawn
            u, v = edges[i][3], edges[(i + 1) % len(edges)][3]
            side = 1.0 if arc["turn"] > 0 else -1.0
            if abs(arc["turn"]) < 175:
                (p, q) = edges[i][2] + left(u) * side * radius, edges[(i + 1) % len(edges)][2] + left(v) * side * radius
                det = u[0] * v[1] - u[1] * v[0]
                arc["center"] = p + u * (((q - p)[0] * v[1] - (q - p)[1] * v[0]) / det)
                arc["radius"] = radius
                arc["p0"], arc["p1"] = arc["center"] - left(u) * side * radius, arc["center"] - left(v) * side * radius
    pieces = []
    for i, arc in enumerate(arcs):
        previous, (_, _, middle, direction) = arcs[i - 1], edges[i]
        if float((arc["p0"] - previous["p1"]) @ direction) < -1.0:
            return None                              # neighbouring arcs overlap: not this construction
        pieces.append({"kind": "line", "p0": previous["p1"].copy(), "p1": arc["p0"].copy(),
                       "join": "tangent" if arc["radius"] > 0 else "corner", "carrier": (middle, direction)})
        if arc["radius"] == 0:
            continue
        pieces.append({"kind": "arc", "p0": arc["p0"].copy(), "p1": arc["p1"].copy(), "center": arc["center"],
                       "radius": arc["radius"], "sweep": 1.0 if arc["turn"] > 0 else -1.0, "join": "tangent"})
    return pieces
