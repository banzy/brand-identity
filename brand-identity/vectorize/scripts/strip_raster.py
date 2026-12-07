#!/usr/bin/env python3
"""Find what embedded rasters contribute to an SVG, so it can be rebuilt as vectors and removed.

    python scripts/strip_raster.py input.svg --out evidence/raster [--width W --height H]

Writes, in --out:
  image-01.png ...      each embedded raster, decoded (its own format), as raster evidence
  without-raster.svg    the input with every <image> element removed, nothing else changed
  with.png, without.png renders of the input and of without-raster.svg (transparent)
  coverage.png          the input render, faded: content the raster supplies in magenta,
                        hairline seams it fills in cyan
  region-01.png ...     crops of the input render around each content region
  report.json           images (placement, transforms, clips) and regions in px and SVG units

A pixel is raster-dependent when removing the rasters changes it on a white or a black
background. Where the raster-free render is transparent (or the raster was painted on top), the
raster supplies content (lettering, rules, fills the paths lack): redraw each listed
region. Partly covered changes are seams between neighbouring paths: close them with
shared boundaries, slight overlaps or a vector backing shape. Rebuild with the image still in
place and re-run on the candidate until it reports no content and no seams; then delete the
<image> elements (without-raster.svg shows exactly that edit).
Needs Pillow and one SVG renderer (see render_svg.py). Never fetches external images.
"""
import argparse
import base64
import binascii
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_svg import aspect_ratio, render  # noqa: E402

XLINK = "{http://www.w3.org/1999/xlink}href"
IMAGE_TAG = re.compile(r"<(?:[\w-]+:)?image\b[^>]*?/>|<((?:[\w-]+:)?image)\b[^>]*>.*?</\1\s*>", re.S)
DATA_URI = re.compile(r"data:image/([\w.+-]+)?(;[^,]*)?,", re.I)
EXTENSIONS = {"jpeg": "jpg", "svg+xml": "svg", "x-icon": "ico"}


def local(tag):
    return tag.rsplit("}", 1)[-1]


def numbers(text):
    return [float(v) for v in re.findall(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", text or "")]


def view_box(root):
    view = numbers(root.get("viewBox"))
    if len(view) == 4 and view[2] > 0 and view[3] > 0:
        return view
    width, height = (numbers(root.get(k)) for k in ("width", "height"))
    return [0, 0, width[0] if width else 0, height[0] if height else 0]


def decode(href):
    """Bytes and extension of a data URI, or None for anything else."""
    match = DATA_URI.match(href or "")
    if not match:
        return None
    subtype = (match.group(1) or "png").lower()
    payload = href[match.end():]
    try:
        if ";base64" in (match.group(2) or "").lower():
            data = base64.b64decode(re.sub(r"\s+", "", payload), validate=False)
        else:
            from urllib.parse import unquote_to_bytes
            data = unquote_to_bytes(payload)
    except (binascii.Error, ValueError):
        return None
    return data, EXTENSIONS.get(subtype, subtype)


def describe_images(root, out):
    parents = {child: parent for parent in root.iter() for child in parent}
    images, other = [], []
    for element in root.iter():
        tag = local(element.tag)
        href = element.get("href") or element.get(XLINK) or ""
        style = element.get("style") or ""
        if tag == "image":
            chain, node = [], element
            while node in parents:
                node = parents[node]
                if node.get("transform") or node.get("clip-path") or node.get("mask"):
                    chain.append({k: node.get(k) for k in ("id", "transform", "clip-path", "mask") if node.get(k)}
                                 | {"tag": local(node.tag)})
            entry = {"index": len(images) + 1, "id": element.get("id"),
                     **{k: element.get(k) for k in ("x", "y", "width", "height", "transform",
                                                     "preserveAspectRatio", "clip-path", "mask", "opacity")
                        if element.get(k) is not None},
                     "ancestors_with_effects": chain[::-1]}
            decoded = decode(href)
            if decoded:
                data, extension = decoded
                path = out / f"image-{entry['index']:02d}.{extension}"
                path.write_bytes(data)
                entry["file"] = path.name
                entry["bytes"] = len(data)
                try:
                    with Image.open(path) as picture:
                        entry["pixels"] = list(picture.size)
                except Exception:  # unreadable or vector payload: still reported
                    pass
            else:
                entry["href"] = "external, not fetched" if href else "missing"
            images.append(entry)
        elif tag == "feImage" or "url(data:image" in style.replace(" ", "") or (
                href.startswith("data:image") and tag != "image"):
            other.append({"tag": tag, "id": element.get("id"),
                          "note": "raster outside an <image> element; rebuild and remove it by hand"})
    return images, other


def regions(mask, view, size, tile=16, minimum=8, limit=20):
    """Group tiles holding raster-dependent pixels into rectangles, largest first."""
    width, height = size
    columns, rows = -(-width // tile), -(-height // tile)
    counts = {}
    for row in range(rows):
        for column in range(columns):
            box = (column * tile, row * tile, min(width, (column + 1) * tile), min(height, (row + 1) * tile))
            count = mask.crop(box).histogram()[255]
            if count >= minimum:
                counts[(column, row)] = count
    seen, found = set(), []
    for start in counts:
        if start in seen:
            continue
        seen.add(start)
        queue, members = deque([start]), []
        while queue:
            cell = queue.popleft()
            members.append(cell)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    near = (cell[0] + dx, cell[1] + dy)
                    if near in counts and near not in seen:
                        seen.add(near)
                        queue.append(near)
        left = min(c for c, _ in members) * tile
        top = min(r for _, r in members) * tile
        right = min(width, (max(c for c, _ in members) + 1) * tile)
        bottom = min(height, (max(r for _, r in members) + 1) * tile)
        found.append((sum(counts[m] for m in members), (left, top, right, bottom)))
    sx, sy = view[2] / width, view[3] / height
    result = []
    for count, (left, top, right, bottom) in sorted(found, reverse=True):
        result.append({"pixels": count, "px_xywh": [left, top, right - left, bottom - top],
                       "svg_xywh": [round(view[0] + left * sx, 3), round(view[1] + top * sy, 3),
                                    round((right - left) * sx, 3), round((bottom - top) * sy, 3)]})
    return result[:limit], len(result)


def on(color, image):
    ground = Image.new("RGBA", image.size, (*color, 255))
    ground.alpha_composite(image)
    return ground.convert("RGB")


def changed(a, b, threshold):
    r, g, blue = ImageChops.difference(a, b).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), blue).point(lambda v: 255 if v > threshold else 0)


def strip(svg, out, width=None, height=None, threshold=24):
    out.mkdir(parents=True, exist_ok=True)
    text = svg.read_text(encoding="utf-8")
    root = ET.fromstring(text.encode("utf-8"))
    images, other = describe_images(root, out)
    stripped = IMAGE_TAG.sub("", text)
    (out / "without-raster.svg").write_text(stripped, encoding="utf-8")
    report = {"svg": str(svg), "images": images, "other_raster": other}
    if not images:
        report["result"] = "no <image> elements" + ("; see other_raster" if other else "")
        report["raster_dependent_pixels"] = 0
        report["regions"] = []
        return report
    if not (width and height):
        ratio = aspect_ratio(svg)
        width, height = (1024, max(1, round(1024 / ratio))) if ratio >= 1 else (max(1, round(1024 * ratio)), 1024)
    render(svg, out / "with.png", width, height)
    render(out / "without-raster.svg", out / "without.png", width, height)
    with_raster = Image.open(out / "with.png").convert("RGBA").resize((width, height))
    without = Image.open(out / "without.png").convert("RGBA").resize((width, height))
    mask = ImageChops.lighter(*(changed(on(c, with_raster), on(c, without), threshold)
                                for c in ((255, 255, 255), (0, 0, 0))))
    dependent = mask.histogram()[255]
    # Without the raster, content it supplied is a hole (nearly transparent) or a changed opaque
    # colour where it was painted on top; a seam is a partly covered, anti-aliased gap.
    alpha = without.getchannel("A")
    hole_or_opaque = alpha.point(lambda v: 255 if v <= 64 or v == 255 else 0)
    content = ImageChops.multiply(mask, hole_or_opaque)
    seams = ImageChops.subtract(mask, content)
    content_pixels, seam_pixels = content.histogram()[255], seams.histogram()[255]
    view = view_box(root)
    if not (view[2] and view[3]):
        view = [0, 0, width, height]
    found, total = regions(content, view, (width, height))
    faded = Image.blend(on((255, 255, 255), with_raster), Image.new("RGB", (width, height), "white"), 0.6)
    faded.paste(Image.new("RGB", (width, height), (0, 200, 255)), mask=seams)
    faded.paste(Image.new("RGB", (width, height), (255, 0, 255)), mask=content)
    faded.save(out / "coverage.png")
    base = on((255, 255, 255), with_raster)
    for number, region in enumerate(found[:12], 1):
        x, y, w, h = region["px_xywh"]
        pad = 8
        box = (max(0, x - pad), max(0, y - pad), min(width, x + w + pad), min(height, y + h + pad))
        crop = base.crop(box)
        scale = max(1, min(4, 256 // max(1, max(crop.size))))
        crop.resize((crop.width * scale, crop.height * scale), Image.LANCZOS).save(out / f"region-{number:02d}.png")
        region["crop"] = f"region-{number:02d}.png"
    report.update(render_px=[width, height], change_threshold=threshold,
                  raster_dependent_pixels=dependent,
                  raster_dependent_fraction=round(dependent / (width * height), 5),
                  content_pixels=content_pixels, seam_pixels=seam_pixels,
                  regions_total=total, regions=found,
                  result=("the raster supplies content: redraw every region" if content_pixels else
                          "the raster supplies no content") +
                         ("; it also fills seams between paths: close them" if seam_pixels else "") +
                         "; then remove it" if dependent else
                         "removing the raster changes nothing visible: delete it")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--threshold", type=int, default=24, help="per-channel change counted, 0-255")
    args = parser.parse_args()
    try:
        report = strip(args.svg, args.out, args.width, args.height, args.threshold)
    except (OSError, ValueError, RuntimeError, ET.ParseError) as error:
        parser.exit(1, f"Cannot inspect rasters: {error}\n")
    (args.out / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    images = len(report["images"])
    print(f"{images} embedded image(s), {len(report['other_raster'])} other raster reference(s); "
          f"{report.get('content_pixels', 0)} content px in {report.get('regions_total', 0)} region(s), "
          f"{report.get('seam_pixels', 0)} seam px. {report['result']}.")
    for region in report["regions"][:8]:
        print(f"  {region.get('crop', '-')}: svg x,y,w,h={region['svg_xywh']} ({region['pixels']} px)")
    print(f"Wrote {args.out}/report.json, coverage.png and without-raster.svg")


if __name__ == "__main__":
    main()
