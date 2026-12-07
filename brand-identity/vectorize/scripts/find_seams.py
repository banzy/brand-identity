#!/usr/bin/env python3
"""Find hairline seams: places where touching shapes leave the background showing between them.

    python scripts/find_seams.py candidate.svg --out evidence/seams [--width W --height H]

Neighbouring shapes whose shared edge was built twice (fitted separately, rounded separately, or
anti-aliased separately) leave a faint line of background between them. A viewer sees it; geometry
checks often do not. This renders the file and reports every pixel that is not fully covered while
pixels on opposite sides of it are (so the artwork's outer edge never counts).

A full-canvas background shape would hide the seams, so shapes covering nearly the whole viewBox
are left out of the detection render (listed as `background_ignored`).

Writes report.json (seam pixels, regions in px and SVG units), seams.png (render, faded, seams in
magenta) and region crops. Fix seams by deriving both sides of a boundary from the same geometry,
extending the lower shape under its neighbour, merging same-paint shapes (clean_paths.py --merge),
or for dense traced art, gap_filler.py. Re-run until the count is zero or the rest is intentional.
Needs Pillow, numpy and an SVG renderer (see render_svg.py).
"""
import argparse
import json
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_paths import bbox_of, local, parse  # noqa: E402
from render_svg import aspect_ratio, render  # noqa: E402
from strip_raster import regions, view_box  # noqa: E402


def drop_background(root, view):
    """Remove leading shapes that cover (nearly) the whole viewBox; return their descriptions."""
    removed = []
    parents = {c: p for p in root.iter() for c in p}
    area = view[2] * view[3]
    for element in list(root.iter()):
        tag = local(element.tag)
        if tag in ("defs", "clipPath", "mask", "pattern", "symbol", "marker"):
            continue
        box = None
        if tag == "path" and element.get("d") and not element.get("transform"):
            subpaths = parse(element.get("d"))
            box = bbox_of(subpaths) if subpaths else None
        elif tag == "rect" and not element.get("transform"):
            def number(name, default="0"):
                value = element.get(name, default) or default
                if value.endswith("%"):
                    return float(value[:-1]) / 100 * (view[2] if name in ("x", "width") else view[3])
                return float(re.sub(r"[a-z]+$", "", value))
            x, y = number("x"), number("y")
            box = (x, y, x + number("width"), y + number("height"))
        if box is None:
            if tag in ("path", "rect", "circle", "ellipse", "polygon", "image", "use", "text"):
                break                                  # first real artwork: stop looking
            continue
        covered = max(0, min(box[2], view[0] + view[2]) - max(box[0], view[0])) * \
            max(0, min(box[3], view[1] + view[3]) - max(box[1], view[1]))
        if area and covered / area >= 0.98:
            parents[element].remove(element)
            removed.append(element.get("id") or f"<{tag}>")
            continue
        break
    return removed


def seam_mask(alpha, reach=2, solid=250):
    """Pixels below `solid` alpha with fully solid pixels on two opposite sides within `reach` px."""
    opaque = alpha >= solid
    gap = ~opaque
    found = np.zeros_like(gap)
    height, width = alpha.shape

    def shifted(dy, dx):
        out = np.zeros_like(opaque)
        ys = slice(max(0, dy), height + min(0, dy)); yd = slice(max(0, -dy), height + min(0, -dy))
        xs = slice(max(0, dx), width + min(0, dx)); xd = slice(max(0, -dx), width + min(0, -dx))
        out[yd, xd] = opaque[ys, xs]
        return out

    # Horizontal and vertical only: a seam of any angle is crossed by one of them, while the diagonal
    # test also fires at the concave corners of ordinary holes.
    for dy, dx in ((0, 1), (1, 0)):
        before = np.zeros_like(opaque); after = np.zeros_like(opaque)
        for step in range(1, reach + 1):
            before |= shifted(-dy * step, -dx * step)
            after |= shifted(dy * step, dx * step)
        found |= gap & before & after
    # Opaque pixels within `reach` on both sides cap a seam at 2*reach-1 px wide, so a real hole or
    # letter counter never counts.
    return found


def find(svg, out, width=None, height=None):
    out.mkdir(parents=True, exist_ok=True)
    text = svg.read_text(encoding="utf-8")
    for prefix, uri in re.findall(r'xmlns:([\w-]+)="([^"]+)"', text):
        ET.register_namespace(prefix, uri)
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    root = ET.fromstring(text.encode("utf-8"))
    view = view_box(root)
    if not (width and height):
        ratio = aspect_ratio(svg)
        width, height = (1024, max(1, round(1024 / ratio))) if ratio >= 1 else (max(1, round(1024 * ratio)), 1024)
    if not (view[2] and view[3]):
        view = [0, 0, width, height]
    ignored = drop_background(root, view)
    with tempfile.TemporaryDirectory() as folder:
        probe = Path(folder) / "probe.svg"
        ET.ElementTree(root).write(probe, encoding="utf-8", xml_declaration=True)
        render(probe, out / "render.png", width, height)
    image = Image.open(out / "render.png").convert("RGBA").resize((width, height))
    alpha = np.array(image.getchannel("A"))
    mask = seam_mask(alpha)
    count = int(mask.sum())
    mask_image = Image.fromarray((mask * 255).astype(np.uint8))
    found, total = regions(mask_image, view, (width, height))
    white = Image.new("RGBA", image.size, (255, 255, 255, 255)); white.alpha_composite(image)
    faded = Image.blend(white.convert("RGB"), Image.new("RGB", image.size, "white"), 0.6)
    faded.paste(Image.new("RGB", image.size, (255, 0, 255)), mask=mask_image)
    faded.save(out / "seams.png")
    for number, region in enumerate(found[:8], 1):
        x, y, w, h = region["px_xywh"]
        box = (max(0, x - 8), max(0, y - 8), min(width, x + w + 8), min(height, y + h + 8))
        crop = faded.crop(box)
        scale = max(1, min(4, 256 // max(1, max(crop.size))))
        crop.resize((crop.width * scale, crop.height * scale), Image.NEAREST).save(out / f"seam-{number:02d}.png")
        region["crop"] = f"seam-{number:02d}.png"
    return {"svg": str(svg), "render_px": [width, height], "background_ignored": ignored,
            "seam_pixels": count, "seam_fraction": round(count / (width * height), 6),
            "regions_total": total, "regions": found}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    args = parser.parse_args()
    try:
        report = find(args.svg, args.out, args.width, args.height)
    except (OSError, ValueError, RuntimeError, ET.ParseError) as error:
        parser.exit(1, f"Cannot check seams: {error}\n")
    (args.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"{report['seam_pixels']} seam px in {report['regions_total']} region(s)"
          + (f"; ignored background {', '.join(report['background_ignored'])}" if report["background_ignored"] else "")
          + ".")
    for region in report["regions"][:8]:
        print(f"  {region.get('crop', '-')}: svg x,y,w,h={region['svg_xywh']} ({region['pixels']} px)")
    print(f"Wrote {args.out}/report.json and seams.png")


if __name__ == "__main__":
    main()
