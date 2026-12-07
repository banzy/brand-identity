#!/usr/bin/env python3
"""Turn a blurry, enlarged or compressed logo into a crisp flat-color reference. Requires Pillow and numpy.

Enlarging the pixels of a 60 px thumbnail enlarges its blur and blocks. This enlarges the color regions
instead: it goes back to the image's real pixel grid (source_quality.py), finds the few flat colors the logo
is drawn in, gives every color a soft membership map, enlarges each map smoothly and assigns every output
pixel to the color whose map is highest there. Edges come out sharp and smooth, in exact palette colors.

What it cannot do is invent detail the image never held: a small star or a letter a few pixels tall comes
out as a smooth blob. Use the result as (a) the input for tracing when source_quality.py says `restore`,
and (b) the underlay, palette and measurement base when it says `redraw`.

Writes <out>/restored.png (the reference), <out>/native.png (the real pixel grid, for looking at) and prints
the palette, the sizes and the scale between the restored image and the original file.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import source_quality


def kmeans(pixels, centres, weights=None, rounds=12):
    centres = np.array(centres, dtype=float)
    for _ in range(rounds):
        labels = ((pixels[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        for k in range(len(centres)):
            mine = labels == k
            if mine.any():
                w = weights[mine] if weights is not None else None
                centres[k] = np.average(pixels[mine], axis=0, weights=w)
    return centres, labels


def find_palette(native, count, merge):
    """The logo's flat colors: k-means seeded from the most common colors, merging near-duplicates."""
    pixels = np.asarray(native, dtype=float).reshape(-1, 3)
    # Seed from a coarse histogram so that small but distinct colors (an outline, a highlight) get a centre.
    keys = (pixels // 24).astype(int)
    _, first, counts = np.unique(keys[:, 0] * 10000 + keys[:, 1] * 100 + keys[:, 2], return_index=True,
                                 return_counts=True)
    seeds = []
    for index in first[np.argsort(-counts)]:
        colour = pixels[index]
        if all(math.dist(colour, s) > merge for s in seeds):
            seeds.append(colour)
        if len(seeds) >= max(count, 16):
            break
    centres, labels = kmeans(pixels, seeds)
    # Merge until no two colors are closer than `merge` and at most `count` remain, smallest first.
    while True:
        shares = np.bincount(labels, minlength=len(centres)) / len(labels)
        pairs = [(math.dist(centres[a], centres[b]), a, b) for a in range(len(centres))
                 for b in range(a + 1, len(centres))]
        if not pairs:
            break
        gap, a, b = min(pairs)
        weakest = int(np.argmin(shares))
        if gap > merge and len(centres) <= count and shares[weakest] >= 0.004:
            break
        drop = weakest if (len(centres) > count or shares[weakest] < 0.004) and gap > merge else \
            (a if shares[a] < shares[b] else b)
        centres = np.delete(centres, drop, axis=0)
        centres, labels = kmeans(pixels, centres)
    centres, labels = drop_blends(native, centres, labels)
    shares = np.bincount(labels, minlength=len(centres)) / len(labels)
    order = np.argsort(-shares)
    return centres[order], shares[order]


def blend(p, a, b):
    """(weight, distance) of p from the closest mix of colors a and b."""
    span = a - b
    weight = float(np.clip((p - b) @ span / (span @ span or 1), 0, 1))
    return weight, float(np.linalg.norm(p - (b + weight * span)))


def drop_blends(native, centres, labels):
    """Remove colors that are only the soft edge between two others: a mix of two larger colors that never
    fills a solid 3x3 block. Kept: any color with a body of its own, however small (a dot, an outline)."""
    width, height = native.size
    while len(centres) > 2:
        counts = np.bincount(labels, minlength=len(centres))
        grid = labels.reshape(height, width)
        dropped = None
        for k in np.argsort(counts):
            mask = Image.fromarray(np.uint8(grid == k) * 255, "L")
            body = np.asarray(mask.filter(ImageFilter.MinFilter(3))).astype(bool).sum()
            if body > max(2, 0.03 * counts[k]):
                continue
            mixes = [blend(centres[k], centres[a], centres[b]) for a in range(len(centres))
                     for b in range(a + 1, len(centres)) if k not in (a, b) and counts[a] > counts[k]
                     and counts[b] > counts[k]]
            if any(0.12 < w < 0.88 and d <= 22 for w, d in mixes):
                dropped = k
                break
        if dropped is None:
            break
        centres = np.delete(centres, dropped, axis=0)
        pixels = np.asarray(native, dtype=float).reshape(-1, 3)
        # Reassign only: re-centring would pull a real ink towards the blend pixels it just absorbed.
        labels = ((pixels[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    return centres, labels


def restore(path, out_dir, scale, colors, merge, softness):
    quality = source_quality.assess(path)
    original = source_quality.load(path)
    width, height = original.size
    nw, nh = quality["grid_size"]       # the real pixel grid; blur is handled by the smooth enlargement
    native = original.resize((nw, nh), Image.Resampling.BOX)
    # A little edge-preserving cleanup of JPEG noise before the colors are measured.
    native = native.filter(ImageFilter.MedianFilter(3)) if min(nw, nh) >= 300 else native
    palette, shares = find_palette(native, colors, merge)
    factor = scale or max(2, math.ceil(1200 / max(nw, nh)))
    big = (nw * factor, nh * factor)
    pixels = np.asarray(native, dtype=float)
    # Soft membership: how well each native pixel matches each palette color.
    distance = np.sqrt(((pixels[:, :, None, :] - palette[None, None, :, :]) ** 2).sum(axis=3))
    sigma = max(12.0, merge / 2)
    weight = np.exp(-(distance / sigma) ** 2)
    weight /= weight.sum(axis=2, keepdims=True) + 1e-12
    planes = []
    for k in range(len(palette)):
        plane = Image.fromarray(np.uint8(np.clip(weight[:, :, k] * 255, 0, 255)), "L")
        plane = plane.resize(big, Image.Resampling.BICUBIC)
        if softness > 0:
            plane = plane.filter(ImageFilter.GaussianBlur(softness * factor))
        planes.append(np.asarray(plane, dtype=np.float32))
    labels = np.stack(planes, axis=2).argmax(axis=2)
    restored = palette.round().astype(np.uint8)[labels]
    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(restored, "RGB").save(out_dir / "restored.png")
    native.resize((nw * min(factor, 8), nh * min(factor, 8)), Image.Resampling.NEAREST).save(out_dir / "native.png")
    hexes = ["#%02x%02x%02x" % tuple(int(v) for v in c.round()) for c in palette]
    summary = {"source_quality": quality, "restored": str(out_dir / "restored.png"),
               "restored_size": list(big), "native_png": str(out_dir / "native.png"),
               "restored_px_per_file_px": round(big[0] / width, 4),
               "palette": [f"{h} {s:.1%}" for h, s in zip(hexes, shares)]}
    (out_dir / "palette.json").write_text(json.dumps({"palette": hexes, "shares": [round(float(s), 4)
                                                                                    for s in shares]}) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("image", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--colors", type=int, default=10, help="most palette colors to keep (default 10)")
    parser.add_argument("--merge", type=float, default=48.0,
                        help="RGB distance under which two colors are one (default 48; lower keeps close shades apart)")
    parser.add_argument("--scale", type=int, help="enlargement of the real pixel grid (default: about 1200 px wide)")
    parser.add_argument("--softness", type=float, default=0.35,
                        help="smoothing in real pixels before edges are placed (default 0.35; raise for rounder, "
                             "calmer shapes, lower to keep corners)")
    args = parser.parse_args()
    try:
        print(json.dumps(restore(args.image, args.out, args.scale, args.colors, args.merge, args.softness), indent=1))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Cannot restore image: {error}\n")
