"""Repeated shapes: the same outline in two places is drawn once and copied.

Letters and ornaments that recur are fitted separately, so each copy gets slightly different numbers,
sometimes different anchors. When two traced outlines lie on each other, within the noise of an edge,
once one is slid onto the other, the leaner fit is copied to both.

Only plain translations (no mirrored or turned copies), only shapes big enough for a difference to be
measured, and a copy never has more anchors, or follows its own trace noticeably worse, than before.
"""
import numpy as np

MIN_DIAGONAL = 30.0      # pixels
MAX_STRAY = 1.0          # pixels one trace may stray from the other once slid onto it, anywhere
MEAN_STRAY = 0.25        # and on average
SIZE_SLACK = 1.5         # pixels the two bounding boxes may differ


def offset(source, target, deviation):
    """The slide that lays `source` on `target`, or None when they are not the same shape."""
    low_a, high_a = source.min(axis=0), source.max(axis=0)
    low_b, high_b = target.min(axis=0), target.max(axis=0)
    if np.abs((high_a - low_a) - (high_b - low_b)).max() > SIZE_SLACK:
        return None
    start = (low_b + high_b - low_a - high_a) / 2
    steps = np.arange(-0.4, 0.41, 0.2)
    sample = source[::4]
    slide = min((start + np.array([x, y]) for x in steps for y in steps),
                key=lambda d: deviation(sample + d, target)[1])
    worst, mean = deviation(source + slide, target)
    return slide if worst <= MAX_STRAY and mean <= MEAN_STRAY else None


def moved(piece, slide):
    out = dict(piece)
    for key in ("p0", "p1", "h0", "h1", "center"):
        if key in out:
            out[key] = out[key] + slide
    if "carrier" in out:
        point, direction = out["carrier"]
        out["carrier"] = (point + slide, direction)
    out.pop("source", None)
    out.pop("arc", None)
    return out


def unify(loops, areas, fitted, deviation, sample_path):
    """`fitted` (one list of pieces per contour, None to leave it alone) with repeats drawn alike."""
    result = list(fitted)
    usable = [i for i, pieces in enumerate(fitted)
              if pieces is not None and np.linalg.norm(np.ptp(loops[i], axis=0)) >= MIN_DIAGONAL]
    scores = {i: (len(fitted[i]), deviation(sample_path(fitted[i]), loops[i])) for i in usable}
    taken = set()
    for i in sorted(usable, key=lambda i: (scores[i][0], scores[i][1][1])):     # leanest, closest first
        if i in taken:
            continue
        taken.add(i)
        for j in usable:
            if j in taken or (areas[i] > 0) != (areas[j] > 0):
                continue
            slide = offset(loops[i], loops[j], deviation)
            if slide is None:
                continue
            copy = [moved(p, slide) for p in fitted[i]]
            count, (worst, mean) = scores[j]
            new_worst, new_mean = deviation(sample_path(copy), loops[j])
            if len(copy) <= count and new_worst <= max(1.0, worst + 0.1) and new_mean <= mean + 0.1:
                result[j] = copy
                taken.add(j)
    return result
