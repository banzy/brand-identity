"""A short logo intro made from the brand's own files: the graphic element comes in, then the logo, then both hold.
The logo only moves, fades and scales evenly; it is never redrawn, stretched or taken apart.

brand.json: "motion": {"style": "rise" | "fade" | "grow", "seconds": 3}, or false for none.
Writes an animated SVG always; frames and a GIF when rsvg-convert and Pillow are there, and MP4 with ffmpeg."""
import pathlib
import re
import shutil
import subprocess
import tempfile

SIZES = {'square': (1080, 1080), 'story': (1080, 1920)}
EASE = (.2, .7, .2, 1)                     # fast start, soft landing
GRAPHIC_AT, LOGO_AT, MOVE = 0.0, .25, .9   # seconds: when each starts, and how long it takes
STORYBOARD = (.3, .55, .8, 1.6)
FPS = 30


def settings(cfg):
    """(style, seconds), or None when the brand asked for no motion."""
    own = cfg.get('motion', {})
    if own is False:
        return None
    style = own.get('style') or {'bold': 'grow', 'corner': 'fade'}.get(cfg.get('style'), 'rise')
    seconds = own.get('seconds', 3)
    if style not in ('rise', 'fade', 'grow'):
        raise SystemExit(f'ERROR: motion.style must be rise, fade or grow, not {style!r}')
    if not 1.5 <= seconds <= 6:
        raise SystemExit('ERROR: motion.seconds must be between 1.5 and 6: an intro people wait through is too long')
    return style, seconds


def ease(t):
    """CSS cubic-bezier(EASE) at time t in 0..1, so the video moves the way the web file does."""
    if t <= 0 or t >= 1:
        return min(1, max(0, t))
    x1, y1, x2, y2 = EASE
    curve = lambda u, a, b: 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u ** 2 * b + u ** 3
    low, high = 0.0, 1.0
    for _ in range(30):
        mid = (low + high) / 2
        low, high = (mid, high) if curve(mid, x1, x2) < t else (low, mid)
    return curve(low, y1, y2)


def view_box(svg_text):
    values = re.search(r'viewBox="([^"]+)"', svg_text).group(1).replace(',', ' ').split()
    return float(values[2]), float(values[3])


def layout(size, logo_aspect, graphic_aspect=None, clear=.25):
    """(logo box, graphic box) in px. The graphic sits below the logo's clear space, so the two never touch."""
    W, H = size
    h = min(H * .34, W * .62 / logo_aspect)
    w = h * logo_aspect
    logo = ((W - w) / 2, H * .43 - h / 2, w, h)
    if not graphic_aspect:
        return logo, None
    top = logo[1] + h * (1 + clear)
    gh = min((H - top) * 1.1, W * .66 / graphic_aspect)      # may bleed a little off the bottom
    gw = gh * graphic_aspect
    return logo, (W - gw, max(top, H - gh * .9), gw, gh)


def state(t, start, style, height):
    """(opacity, scale, shift down in px) of an element at time t."""
    k = ease((t - start) / MOVE)
    scale = .92 + .08 * k if style == 'grow' else 1
    shift = (1 - k) * height * .12 if style == 'rise' else 0
    return k, scale, shift


def animated_svg(path, size, logo_svg, graphic_svg, ground, style, title):
    W, H = size
    logo_text = logo_svg.read_text()
    graphic_text = graphic_svg.read_text() if graphic_svg else None
    aspect = lambda s: view_box(s)[0] / view_box(s)[1]
    logo, graphic = layout(size, aspect(logo_text), graphic_text and aspect(graphic_text))

    def nested(text, box, name):
        body = text[text.index('<svg'):]
        head, rest = body[:body.index('>')], body[body.index('>'):]
        head = re.sub(r'\s(width|height|x|y)="[^"]*"', '', head)
        x, y, w, h = (round(v, 2) for v in box)
        return f'<g class="{name}">{head} x="{x}" y="{y}" width="{w}" height="{h}"{rest}</g>'

    def keyframes(name, box):
        scale = 'scale(.92)' if style == 'grow' else 'none'
        move = f'translateY({round(box[3] * .12, 1)}px)' if style == 'rise' else scale
        return f'@keyframes {name}{{from{{opacity:0;transform:{move}}}to{{opacity:1;transform:none}}}}'

    bezier = ','.join(str(v) for v in EASE)
    rules = ''
    for name, box, start in (('logo', logo, LOGO_AT), ('graphic', graphic, GRAPHIC_AT)):
        if box:
            rules += (keyframes(f'in-{name}', box) + f'.{name}{{transform-box:fill-box;transform-origin:center;'
                      f'animation:in-{name} {MOVE}s cubic-bezier({bezier}) {start}s both}}')
    rules += '@media (prefers-reduced-motion:reduce){.logo,.graphic{animation:none}}'
    safe = title.replace('&', '&amp;').replace('<', '&lt;')
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
                    f'<title>{safe}</title><style>{rules}</style><rect width="{W}" height="{H}" fill="{ground}"/>'
                    + (nested(graphic_text, graphic, 'graphic') if graphic else '')
                    + nested(logo_text, logo, 'logo') + '</svg>\n')


def raster(svg, width, height, work):
    from PIL import Image
    out = pathlib.Path(work) / f'{svg.stem}-{width}x{height}.png'
    subprocess.run(['rsvg-convert', '-w', str(width), '-h', str(height), str(svg), '-o', str(out)], check=True)
    return Image.open(out).convert('RGBA')


class Film:
    """One size of the intro: draws the frame at any time."""

    def __init__(self, size, logo_svg, graphic_svg, ground, style, work):
        self.size, self.ground, self.style = size, ground, style
        aspect = lambda p: view_box(p.read_text())[0] / view_box(p.read_text())[1]
        logo, graphic = layout(size, aspect(logo_svg), graphic_svg and aspect(graphic_svg))
        self.parts = [(raster(s, round(b[2]), round(b[3]), work), b, start)
                      for s, b, start in ((graphic_svg, graphic, GRAPHIC_AT), (logo_svg, logo, LOGO_AT)) if b]

    def frame(self, t):
        from PIL import Image
        image = Image.new('RGBA', self.size, self.ground)
        for art, (x, y, w, h), start in self.parts:
            opacity, scale, shift = state(t, start, self.style, h)
            if opacity <= 0:
                continue
            piece = art if scale == 1 else art.resize((round(art.width * scale), round(art.height * scale)), Image.LANCZOS)
            if opacity < 1:
                piece = piece.copy()
                piece.putalpha(piece.getchannel('A').point(lambda a: round(a * opacity)))
            layer = Image.new('RGBA', self.size)
            layer.paste(piece, (round(x + (w - piece.width) / 2), round(y + (h - piece.height) / 2 + shift)))
            image = Image.alpha_composite(image, layer)
        return image.convert('RGB')


def build(dst, logo_svg, graphic_svg, ground, style, seconds, title):
    """Write the intro into dst. Returns notes about anything that could not be made."""
    dst, logo_svg = pathlib.Path(dst), pathlib.Path(logo_svg)
    graphic_svg = pathlib.Path(graphic_svg) if graphic_svg and str(graphic_svg).lower().endswith('.svg') else None
    for name, size in SIZES.items():
        animated_svg(dst / f'logo-intro-{name}.svg', size, logo_svg, graphic_svg, ground, style, title)
    try:
        import PIL  # noqa: F401
    except ImportError:
        return ['motion: animated SVG only; install Pillow for frames, GIF and MP4']
    if not shutil.which('rsvg-convert'):
        return ['motion: animated SVG only; install librsvg (rsvg-convert) for frames, GIF and MP4']
    notes = []
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        notes.append('motion: no MP4; install ffmpeg to make one (most social platforms want MP4)')
    with tempfile.TemporaryDirectory() as work:
        for name, size in SIZES.items():
            film = Film(size, logo_svg, graphic_svg, ground, style, work)
            if name == 'square':
                for i, t in enumerate(STORYBOARD, 1):
                    film.frame(t).resize((540, 540)).save(dst / f'frame-{i}.png')
                film.frame(seconds).save(dst / 'end-frame.png')
                # a GIF that plays once and rests on the last frame
                times = [i / 15 for i in range(int((LOGO_AT + MOVE) * 15) + 2)]
                shots = [film.frame(t).resize((540, 540)) for t in times]
                shots[0].save(dst / 'logo-intro-square.gif', save_all=True, append_images=shots[1:],
                              duration=[67] * (len(shots) - 1) + [round((seconds - times[-1]) * 1000)])
            if ffmpeg:
                run = subprocess.Popen([ffmpeg, '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                        '-s', f'{size[0]}x{size[1]}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                                        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dst / f'logo-intro-{name}.mp4')],
                                       stdin=subprocess.PIPE)
                still = None
                for i in range(round(seconds * FPS)):
                    t = i / FPS
                    if t < LOGO_AT + MOVE or still is None:
                        still = film.frame(t).tobytes()
                    run.stdin.write(still)
                run.stdin.close()
                if run.wait():
                    notes.append(f'motion: ffmpeg could not write logo-intro-{name}.mp4')
    return notes
