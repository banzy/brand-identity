"""Exact construction geometry for redrawing a logo, as SVG path data. Pure Python, no dependencies.

Use it from a short script that builds the logo the way a designer would: measured centres and radii, equal
angles, shared widths. Every function returns path data in absolute coordinates (y down, angles in degrees,
0 = right, 90 = down, -90 = up). Use evenodd for nested holes. Overlapping parts require a
geometric union or compatible nonzero winding; concatenating them with evenodd cancels overlaps.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from construct import *
    rays = sunburst(500, 500, 0, 420, 16, offset=-90)            # 16 wedges, every other one
    beams = join(beam(500, 500, 250, 420, a, 14) for a in spokes(32, -90 + 360 / 64))
    write_svg("logo.svg", 1000, 1000, [("burst", [("#c94f2b", rays), ("#f3e3b5", beams)])])

Everything is exact by construction: rays share one centre, their ends sit on the circle, stars have equal
points. Measure the inputs (centres, radii, angles, counts) from the restored reference, not by eye alone.
"""
import math


def f(value):
    """A coordinate with at most 2 decimals and no trailing zeros."""
    text = f"{round(value, 2):.2f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def polar(cx, cy, r, angle):
    a = math.radians(angle)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def pt(p):
    return f"{f(p[0])} {f(p[1])}"


def join(parts):
    return " ".join(p for p in parts if p)


def spokes(count, start=-90.0):
    """`count` equally spaced angles starting at `start`."""
    return [start + 360.0 * i / count for i in range(count)]


def circle(cx, cy, r):
    """A full circle as two half arcs (use inside compound paths; standalone, prefer <circle>)."""
    return f"M{f(cx + r)} {f(cy)}A{f(r)} {f(r)} 0 1 1 {f(cx - r)} {f(cy)}A{f(r)} {f(r)} 0 1 1 {f(cx + r)} {f(cy)}Z"


def ring(cx, cy, r_outer, r_inner):
    """An annulus: outer circle plus inner hole (fill-rule evenodd)."""
    return circle(cx, cy, r_outer) + " " + circle(cx, cy, r_inner)


def arc_to(cx, cy, r, a0, a1):
    """An arc command from angle a0 to a1 (the shorter or longer way, following a0 -> a1 direction)."""
    sweep = 1 if a1 >= a0 else 0
    large = 1 if abs(a1 - a0) > 180 else 0
    return f"A{f(r)} {f(r)} 0 {large} {sweep} {pt(polar(cx, cy, r, a1))}"


def wedge(cx, cy, r_inner, r_outer, a0, a1):
    """An annular sector between two radii and two angles (a pie slice when r_inner is 0)."""
    if r_inner <= 0:
        return f"M{pt((cx, cy))}L{pt(polar(cx, cy, r_outer, a0))}{arc_to(cx, cy, r_outer, a0, a1)}Z"
    return (f"M{pt(polar(cx, cy, r_inner, a0))}L{pt(polar(cx, cy, r_outer, a0))}{arc_to(cx, cy, r_outer, a0, a1)}"
            f"L{pt(polar(cx, cy, r_inner, a1))}{arc_to(cx, cy, r_inner, a1, a0)}Z")


def sunburst(cx, cy, r_inner, r_outer, count, offset=-90.0, duty=0.5):
    """`count` wedges evenly around a centre, each `duty` of its slot wide, the first centred on `offset`."""
    slot = 360.0 / count
    half = slot * duty / 2
    return join(wedge(cx, cy, r_inner, r_outer, a - half, a + half) for a in spokes(count, offset))


def beam(cx, cy, r_inner, r_outer, angle, width, width_outer=None):
    """A straight band along a radius, `width` wide (tapering to `width_outer`), its ends on the two circles."""
    w0, w1 = width / 2, (width if width_outer is None else width_outer) / 2

    def end(r, w):
        # Angle offset that puts a point `w` off the spoke on the circle of radius r.
        return math.degrees(math.asin(min(1.0, w / r))) if r > 0 else 0.0
    if r_inner <= 0:
        return (f"M{pt((cx, cy))}L{pt(polar(cx, cy, r_outer, angle - end(r_outer, w1)))}"
                f"{arc_to(cx, cy, r_outer, angle - end(r_outer, w1), angle + end(r_outer, w1))}Z")
    a, b = end(r_inner, w0), end(r_outer, w1)
    return (f"M{pt(polar(cx, cy, r_inner, angle - a))}L{pt(polar(cx, cy, r_outer, angle - b))}"
            f"{arc_to(cx, cy, r_outer, angle - b, angle + b)}L{pt(polar(cx, cy, r_inner, angle + a))}"
            f"{arc_to(cx, cy, r_inner, angle + a, angle - a)}Z")


def star(cx, cy, r_outer, r_inner=None, points=5, rotation=-90.0):
    """A regular star; by default the classic five-point proportions with a point straight up."""
    if r_inner is None:
        r_inner = r_outer * math.cos(math.radians(72)) / math.cos(math.radians(36)) if points == 5 else r_outer / 2
    corners = []
    for i in range(points * 2):
        corners.append(polar(cx, cy, r_outer if i % 2 == 0 else r_inner, rotation + 180.0 * i / points))
    return "M" + "L".join(pt(p) for p in corners) + "Z"


def polygon(cx, cy, r, sides, rotation=-90.0):
    """A regular polygon with a vertex at `rotation`."""
    return "M" + "L".join(pt(polar(cx, cy, r, rotation + 360.0 * i / sides)) for i in range(sides)) + "Z"


def points_path(points, closed=True):
    """A polygon or polyline through given points."""
    return "M" + "L".join(pt(p) for p in points) + ("Z" if closed else "")


def rounded_rect(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    return (f"M{f(x + r)} {f(y)}H{f(x + w - r)}A{f(r)} {f(r)} 0 0 1 {f(x + w)} {f(y + r)}V{f(y + h - r)}"
            f"A{f(r)} {f(r)} 0 0 1 {f(x + w - r)} {f(y + h)}H{f(x + r)}A{f(r)} {f(r)} 0 0 1 {f(x)} {f(y + h - r)}"
            f"V{f(y + r)}A{f(r)} {f(r)} 0 0 1 {f(x + r)} {f(y)}Z")


def band(p0, p1, width, width_end=None):
    """A straight band from p0 to p1 (a quad), `width` wide at p0 and `width_end` at p1."""
    w0, w1 = width / 2, (width if width_end is None else width_end) / 2
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    return [(p0[0] + nx * w0, p0[1] + ny * w0), (p1[0] + nx * w1, p1[1] + ny * w1),
            (p1[0] - nx * w1, p1[1] - ny * w1), (p0[0] - nx * w0, p0[1] - ny * w0)]


def clip_to_circle(points, cx, cy, r):
    """A convex polygon cut by a circle: the part inside, its cut edges exactly on the circle (arcs).

    For rays, beams and stripes that must end on a badge's rim, without clipPath."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
    sweep = 1 if area > 0 else 0               # follow the polygon's own turning direction along the rim
    inside = lambda p: math.hypot(p[0] - cx, p[1] - cy) < r  # noqa: E731
    steps = []                                 # (command, point): how each point is reached
    pending_arc = False                        # we left the circle and must come back along the rim
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        fx, fy = a[0] - cx, a[1] - cy
        qa, qb, qc = dx * dx + dy * dy, 2 * (fx * dx + fy * dy), fx * fx + fy * fy - r * r
        disc = qb * qb - 4 * qa * qc
        hits = []
        if qa > 0 and disc > 0:
            root = math.sqrt(disc)
            hits = [t for t in ((-qb - root) / (2 * qa), (-qb + root) / (2 * qa)) if 0 < t < 1]
        if inside(a):
            steps.append(("A" if pending_arc else "L", a))
            pending_arc = False
        for t in hits:
            hit = (a[0] + t * dx, a[1] + t * dy)
            entering = (qb + 2 * qa * t) < 0    # distance to the centre is falling: coming inside
            if entering:
                steps.append(("A" if pending_arc else "L", hit))
                pending_arc = False
            else:
                steps.append(("L", hit))
                pending_arc = True
    if not steps:
        return ""
    if pending_arc:                            # the walk ended outside: the first point is reached by arc
        steps[0] = ("A", steps[0][1])
    path = [f"M{pt(steps[0][1])}"]
    for command, point in steps[1:] + [steps[0]]:
        if command == "A":
            path.append(f"A{f(r)} {f(r)} 0 0 {sweep} {pt(point)}")
        elif point is not steps[0][1]:
            path.append(f"L{pt(point)}")
    return "".join(path) + "Z"


def on_arc(cx, cy, r, angles, make):
    """Repeat `make(x, y, angle)` at each angle on a circle (stars around a badge, dots along a ring)."""
    return join(make(*polar(cx, cy, r, a), a) for a in angles)


def write_svg(path, width, height, groups):
    """Write a standalone SVG: groups is [(id, [(fill, path data[, fill rule]), ...]), ...], drawn in order."""
    body = []
    for name, layers in groups:
        # A layer is (fill, d) or (fill, d, rule): "nonzero" lets overlapping subpaths of one color merge.
        paths = "".join(f'<path fill="{layer[0]}" fill-rule="{layer[2] if len(layer) > 2 else "evenodd"}" '
                        f'd="{layer[1]}"/>' for layer in layers if layer[1])
        body.append(f'<g id="{name}">{paths}</g>')
    with open(path, "w", encoding="utf-8") as out:
        out.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(width)}" height="{f(height)}" '
                  f'viewBox="0 0 {f(width)} {f(height)}">' + "".join(body) + "</svg>\n")
