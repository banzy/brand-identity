#!/usr/bin/env python3
"""Measure how much real detail an image holds, and say which route suits it. Requires Pillow and numpy.

A 1000 px file is not a 1000 px logo when it is a 60 px thumbnail blown up, a blurry photo of a sign, or a
heavily compressed JPEG. Tracing such a file traces the blur, the JPEG blocks and the enlargement grid,
never the shapes the designer drew. This script estimates:

- `upscale_factor`: the period of a block grid left by nearest-neighbour or blocky enlargement (1 when none);
- `edge_width_px`: how many native pixels an edge transition takes (about 1.3 for a crisp image);
- `grid_size`: the file size divided by the block grid only (the pixel grid the image was enlarged from);
- `native_size`: the width and height that hold the real information: the file size divided by both;
- `file_px_per_real_px`: how many file pixels stand for one real pixel (1 for a crisp, unenlarged image);
- `route`: `trace` (enough detail: extract_contours.py and fit_curves.py work on it), `restore` (soft but
  readable: run restore_raster.py first, then trace the restored image) or `redraw` (too little detail to
  trace: rebuild it by construction over the restored reference, see the redraw route in SKILL.md).
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

CRISP_SCALE = 1.6   # up to this many file pixels per real pixel, the file is as sharp as it looks: trace it
RESTORE_MIN = 20000  # native pixel count below which restoring cannot recover small parts either: redraw


def load(path):
    image = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    flat = Image.new("RGB", image.size, "white")
    flat.paste(image.convert("RGB"), mask=image.getchannel("A"))
    return flat


def block_period(rgb):
    """The spacing of a regular grid of pixel blocks, from the autocorrelation of column and row steps.

    Measured on brightness: JPEG keeps color at half resolution, so color steps repeat at twice the real
    grid. The result may be fractional (a 133 px image enlarged to 1000 px repeats every 7.5 px)."""
    a = np.asarray(rgb.convert("L"), dtype=float)
    periods = []
    for axis in (1, 0):
        steps = np.abs(np.diff(a, axis=axis)).sum(axis=1 - axis)
        steps = steps - steps.mean()
        if not steps.any() or len(steps) < 16:
            return 1.0
        ac = np.correlate(steps, steps, "full")[len(steps) - 1:]
        ac = ac / ac[0]
        top = min(len(ac) // 3, 64)
        if top <= 3:
            return 1.0
        lag = max(range(2, top), key=lambda k: ac[k])
        # A real grid repeats: strong at its period and at its multiples.
        if ac[lag] < 0.3 or (2 * lag < len(ac) and ac[2 * lag] < 0.2):
            return 1.0
        # The best lag of a fractional grid alternates (7 and 8 for 7.5): refine with its multiples.
        multiple = max(m for m in range(1, 9) if m * (lag + 1) < len(ac))
        best = max((ac[round(m * lag)] for m in [multiple]), default=0)
        refined = max((multiple * lag + d for d in (-1, 0, 1) if 0 < multiple * lag + d < len(ac)),
                      key=lambda k: ac[k]) / multiple
        period = refined if best > 0 else float(lag)
        # Coarser color blocks leak into brightness; the finer grid still repeats clearly at half the period.
        while period >= 4 and max(ac[k] for k in (math.floor(period / 2), math.ceil(period / 2))) >= 0.35:
            period /= 2
        periods.append(period)
    if len(periods) == 2 and abs(periods[0] - periods[1]) <= 1:
        return round((periods[0] + periods[1]) / 2, 2)
    return 1.0


def edge_width(rgb):
    """Native pixels an edge takes to go from one color to the next (step height over peak gradient)."""
    gray = rgb.convert("L")
    a = np.asarray(gray, dtype=float)
    if min(a.shape) < 8:
        return 1.0
    gradient = np.hypot(np.diff(a, axis=1)[:-1, :], np.diff(a, axis=0)[:, :-1])
    radius = max(3, min(15, min(a.shape) // 20)) | 1
    high = np.asarray(gray.filter(ImageFilter.MaxFilter(radius)), dtype=float)[:-1, :-1]
    low = np.asarray(gray.filter(ImageFilter.MinFilter(radius)), dtype=float)[:-1, :-1]
    span = high - low
    strong = (gradient >= np.percentile(gradient, 99)) & (span > 40)
    if strong.sum() < 10:
        return 1.0
    return float(np.median(span[strong] / gradient[strong]))


def assess(path):
    rgb = load(path)
    width, height = rgb.size
    period = block_period(rgb)
    native = rgb.resize((max(1, round(width / period)), max(1, round(height / period))), Image.Resampling.BOX) \
        if period > 1.5 else rgb
    period = period if period > 1.5 else 1.0
    blur = edge_width(native)
    softness = max(1.0, blur / 1.4)               # a crisp edge takes about 1.3 px
    scale = period * softness
    native_size = [max(1, round(width / scale)), max(1, round(height / scale))]
    route = "trace" if scale <= CRISP_SCALE else "restore" if native_size[0] * native_size[1] >= RESTORE_MIN else "redraw"
    advice = {
        "trace": "Enough real detail: trace it (extract_contours.py, fit_curves.py).",
        "restore": "Soft or enlarged: run restore_raster.py, then trace the restored image instead of this one.",
        "redraw": "Too little real detail to trace: every curve would follow blur and blocks. Follow the redraw "
                  "route: restore_raster.py for a clean reference and palette, then build the logo by "
                  "construction over it.",
    }[route]
    grid_size = [max(1, round(width / period)), max(1, round(height / period))]
    return {"file_size": [width, height], "upscale_factor": round(period, 2), "grid_size": grid_size, "file_px_per_real_px": round(scale, 2), "edge_width_px": round(blur, 2),
            "native_size": native_size, "route": route, "advice": advice}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(assess(args.image), indent=1))
    except OSError as error:
        parser.exit(1, f"Cannot assess image: {error}\n")
