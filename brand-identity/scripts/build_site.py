#!/usr/bin/env python3
"""Build a one-page static website proposal from brand.json: plain HTML and CSS, no scripts, no build step.
Writes <out>/website/ (index.html, styles.css, assets/), the screenshots the guide shows, and checks the page
at phone, tablet and desktop widths. Run after logo_package.py and before build_guide.py.
Usage: build_site.py brand.json"""
import base64, html, io, json, os, re, shutil, subprocess, sys
from PIL import Image
from common import load_config, rel, norm, die, contrast, text_on, brand_text_on

cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else die(__doc__))
OUT, SLUG = cfg['_out'], cfg['slug']
man = json.loads((OUT / 'logo/manifest.json').read_text())
if cfg.get('website') is False:                  # the page is part of every identity; only an explicit "website": false skips it
    print('website: switched off in brand.json')
    sys.exit(0)
W = cfg.get('website') or {}
SITE = OUT / 'website'
if SITE.exists():
    shutil.rmtree(SITE)
(SITE / 'assets').mkdir(parents=True)

C = cfg['colours']
DARK, PRIMARY = norm(C['dark']), norm(C['primary'])
ACCENT, TINT = norm(C.get('accent', PRIMARY)), norm(C.get('tint', '#f3f3f1'))
INK = DARK if min(contrast(DARK, '#ffffff'), contrast(DARK, TINT)) >= 7 else '#111111'   # the brand's own dark when it reads well
NAME, WEB = html.escape(cfg['name']), cfg.get('web', 'example.com')
CONTACT = cfg.get('contact', {})
strategy, voice = cfg.get('strategy', {}), cfg.get('voice', {})
LANG = cfg.get('language', 'en')
notes = []  # what the proposal had to make up; reported at the end


def esc(s):
    return html.escape(s or '')


def copy(path, name=None):
    src = rel(cfg, path) if not os.path.isabs(str(path)) else __import__('pathlib').Path(path)
    if not src.exists():
        die(f'missing file {src}')
    shutil.copy(src, SITE / 'assets' / (name or src.name))
    return f'assets/{name or src.name}'


def logo(layout, variant):
    return copy(OUT / f'logo/svg/{SLUG}-{layout}-{variant}.svg')


# ---- which logo goes where ---------------------------------------------------
primary = man['layouts']['primary']['aspect']
compact = primary < 1.6                        # a badge or stacked mark: too tall for a slim header
has_symbol = 'symbol' in man['layouts']
head_layout = 'symbol' if compact and has_symbol else 'primary'
head_aspect = man['layouts'][head_layout]['aspect']
min_px = cfg.get('min_size', {}).get(head_layout, {}).get('px', 40)
head_h = max(44, min_px) if compact else max(36, min(56, round(190 / head_aspect)))
head_w = round(head_h * head_aspect)
head_src = logo(head_layout, 'colour')
foot_src = logo('primary', 'reversed')
foot_h = round(max(cfg.get('min_size', {}).get('primary', {}).get('px', 80), 56)) if compact else 56
foot_w = round(foot_h * primary)
hero_logo = logo('primary', 'reversed') if compact else None
hero_h = 148
hero_w = round(hero_h * primary)

# ---- copy: what the client gave, else what the brand pages already say, else marked placeholders ------
headline = W.get('headline') or cfg.get('tagline') or cfg['name']
lead = W.get('lead') or voice.get('elevator') or strategy.get('what') or ''
if not lead:
    lead = 'One or two sentences on what you do and for whom.'
    notes.append('hero text is a placeholder')
phone, email = CONTACT.get('phone', ''), CONTACT.get('email', '')
digits = re.sub(r'[^\d+]', '', phone)
cta = W.get('cta') or ({'label': 'Call us', 'href': f'tel:{digits}'} if digits else
                       {'label': 'Get in touch', 'href': f'mailto:{email}'} if email else {'label': 'Get in touch', 'href': '#contact'})
cta2 = W.get('cta2')
services = W.get('services') or []
if not services:
    services = [{'title': f'Service {n}', 'text': 'One plain sentence about what it is and who it is for.'} for n in (1, 2, 3)]
    notes.append('services are placeholders')
values = W.get('values') or strategy.get('values') or []
about = W.get('about') or voice.get('boilerplate') or ''
photo = copy(W['photo'], 'hero-photo' + os.path.splitext(W['photo'])[1]) if W.get('photo') else None
title = W.get('title') or (f'{cfg["name"]} — {cfg["tagline"]}' if cfg.get('tagline') else cfg['name'])
description = W.get('description') or (lead if len(lead) <= 160 else lead[:157].rsplit(' ', 1)[0] + '…')
T = {'services': W.get('services_title', 'What we do'), 'values': W.get('values_title', 'How we work'),
     'about': W.get('about_title', 'About us'), 'contact': W.get('contact_title', 'Get in touch'),
     'skip': W.get('skip_label', 'Skip to content'), 'menu': W.get('menu_label', 'Main')}
sections = [('services', T['services'])] + ([('values', T['values'])] if values else []) + \
           ([('about', T['about'])] if about else []) + [('contact', T['contact'])]

# ---- colour safety: links, buttons and small text must pass 4.5:1 -----------------------------------------
link = PRIMARY if contrast(PRIMARY, '#ffffff') >= 4.5 else INK
on_dark = text_on(DARK)
swatches = [norm(p['hex']) for p in cfg.get('palette', [])]
lively = [c for c in swatches if contrast(c, DARK) >= 4.5 and c != on_dark and max(__import__('common').rgb(c)) - min(__import__('common').rgb(c)) > 30]
accent_dark = max(lively, key=lambda c: max(__import__('common').rgb(c)) - min(__import__('common').rgb(c))) if lively else on_dark   # a colour from the palette that holds on dark
accent_light = ACCENT if contrast(ACCENT, '#ffffff') >= 4.5 and contrast(ACCENT, TINT) >= 4.5 else INK
pairs = [('body text on white', INK, '#ffffff'), ('body text on tint', INK, TINT), ('link on white', link, '#ffffff'),
         ('text on dark', on_dark, DARK), ('button text on primary', brand_text_on(PRIMARY, DARK), PRIMARY),
         ('eyebrow on tint', accent_light, TINT),
         ('accent on dark', accent_dark, DARK)]
bad = [(n, round(contrast(a, b), 2)) for n, a, b in pairs if contrast(a, b) < 4.5]

# ---- fonts --------------------------------------------------------------------------------------------------
font_css, font_links, fam = '', '', {}
for role in ('heading', 'body'):
    f = cfg['fonts'][role]
    fam[role] = f['family']
    if f.get('files'):
        for weight, path in f['files'].items():
            name = copy(path, os.path.basename(path))
            font_css += f'@font-face{{font-family:"{f["family"]}";src:url("{name}");font-weight:{weight};font-display:swap}}\n'
    elif f.get('google', False):
        q = f['family'].replace(' ', '+')
        font_links += f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family={q}:wght@{f.get("weights", "400;700")}&display=swap">\n'
if font_links:
    font_links = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n' + font_links
    notes.append('fonts load from Google Fonts: self-host them (fonts.<role>.files) before launch')
serif = {'Fraunces', 'Georgia', 'Playfair Display', 'Lora', 'Merriweather', 'Source Serif 4', 'Bitter', 'DM Serif Display'}
HF = f'"{fam["heading"]}", {"Georgia, serif" if fam["heading"] in serif else "system-ui, sans-serif"}'
BF = f'"{fam["body"]}", {"Georgia, serif" if fam["body"] in serif else "system-ui, sans-serif"}'

# ---- graphic and icons --------------------------------------------------------------------------------------
graphic = cfg.get('graphic')
graphic_dark = copy(graphic.get('file_on_dark', graphic['file'])) if graphic else None
icons = {k: copy(OUT / 'logo/icons' / k) for k in ('favicon.svg', 'favicon.ico', 'apple-touch-icon.png')}


# ---- sections -------------------------------------------------------------------------------------------------
def btn(item, cls=''):
    return f'<a class="btn {cls}" href="{esc(item["href"])}">{esc(item["label"])}</a>'


nav = ''.join(f'<li><a href="#{k}">{esc(label)}</a></li>' for k, label in sections)
hero_art = (f'<div class="hero-art" aria-hidden="true"><img src="{graphic_dark}" alt="" width="800" height="600"></div>'
            if graphic and not photo else '')
hero_mark = (f'<img class="hero-logo" src="{hero_logo}" alt="{NAME}" width="{hero_w}" height="{hero_h}">' if hero_logo else '')
body = f"""<a class="skip" href="#main">{esc(T['skip'])}</a>
<header class="site-header"><div class="wrap bar">
<a class="brand" href="#top"{'' if not compact else f' aria-label="{NAME}"'}><img src="{head_src}" alt="{NAME}" width="{head_w}" height="{head_h}"></a>
<nav aria-label="{esc(T['menu'])}"><ul>{nav}</ul></nav>
{btn(cta, 'btn-sm')}
</div></header>
<main id="main">
<section class="hero" id="top"><div class="wrap hero-grid"><div class="hero-copy">
{hero_mark}{f'<p class="eyebrow">{esc(W["eyebrow"])}</p>' if W.get('eyebrow') else ''}
<h1>{re.sub(r'(\S+-\S+)', r'<span class="nb">\1</span>', esc(headline))}</h1>
<p class="lead">{esc(lead)}</p>
<p class="actions">{btn(cta)}{btn(cta2, 'btn-ghost') if cta2 else ''}</p>
</div>{hero_art}</div></section>
<section class="band" id="services"><div class="wrap"><h2>{esc(T['services'])}</h2>
<ul class="cards">{''.join(f'<li><h3>{esc(s["title"])}</h3><p>{esc(s["text"])}</p></li>' for s in services[:6])}</ul></div></section>
"""
if values:
    body += (f'<section class="band tint" id="values"><div class="wrap"><h2>{esc(T["values"])}</h2>'
             f'<ol class="steps">{"".join(f"<li>{esc(v)}</li>" for v in values[:5])}</ol></div></section>\n')
if about:
    body += (f'<section class="band" id="about"><div class="wrap"><div class="narrow"><h2>{esc(T["about"])}</h2>'
             f'<p class="prose">{esc(about)}</p></div></div></section>\n')
lines = []
if phone:
    lines.append(f'<li><span>Phone</span><a href="tel:{digits}">{esc(phone)}</a></li>')
if CONTACT.get('fax'):
    lines.append(f'<li><span>Fax</span>{esc(CONTACT["fax"])}</li>')
if email:
    lines.append(f'<li><span>Email</span><a href="mailto:{esc(email)}">{esc(email)}</a></li>')
if CONTACT.get('address'):
    lines.append(f'<li><span>Address</span>{esc(CONTACT["address"])}</li>')
if W.get('hours'):
    lines.append(f'<li><span>Hours</span>{esc(W["hours"])}</li>')
if not lines:
    lines.append('<li><span>Phone</span>000 000 000</li><li><span>Email</span>name@example.com</li>')
    notes.append('contact details are placeholders')
body += (f'<section class="contact" id="contact"><div class="wrap"><div class="narrow"><h2>{esc(T["contact"])}</h2>'
         f'{f"<p>{esc(W["contact_text"])}</p>" if W.get("contact_text") else ""}'
         f'<ul class="details">{"".join(lines)}</ul>{btn(cta, "btn-light")}</div></div></section>\n</main>\n')
social = ''.join(f'<li><a href="{esc(s["href"])}">{esc(s["label"])}</a></li>' for s in W.get('social', []) if s.get('href'))
body += (f'<footer class="site-footer"><div class="wrap foot"><img src="{foot_src}" alt="{NAME}" width="{foot_w}" height="{foot_h}">'
         f'<ul class="foot-links">{nav}{social}</ul>'
         f'<p>{esc(W.get("footer") or ("© " + __import__("datetime").date.today().strftime("%Y") + " " + cfg["name"]))}</p></div></footer>\n')

import styles
direction = styles.name_of(cfg) if graphic and not photo else 'classic'
# the same art direction on screen: the graphic element leaves its column and runs off the edges of the hero
art_css = {
    'classic': '',
    'bold': '''
@media (min-width:56rem){.hero{position:relative} .hero-art{position:absolute;inset:0 0 0 56%;margin:0}
.hero-art img{width:100%;height:100%;min-height:0;object-fit:cover;object-position:left top}}''',
    'corner': '''
@media (min-width:56rem){.hero{position:relative} .hero-art{position:absolute;inset:30% 0 0 62%;margin:0;overflow:visible}
.hero-art img{width:120%;max-width:none;height:auto;min-height:0;object-fit:fill}}''',
}[direction]
photo_css = (f'.hero{{background:linear-gradient(rgba(0,0,0,.62),rgba(0,0,0,.62)),url("{photo}") center/cover}}' if photo else '')
CSS = f"""{font_css}:root{{--dark:{DARK};--primary:{PRIMARY};--tint:{TINT};--ink:{INK};--link:{link};--accent:{accent_light};--accent-dark:{accent_dark};
--on-dark:{text_on(DARK)};--on-primary:{brand_text_on(PRIMARY, DARK)};--hf:{HF};--bf:{BF};--wrap:72rem;--gap:clamp(1rem,3vw,2rem)}}
*,*::before,*::after{{box-sizing:border-box}}
html{{scroll-behavior:smooth;-webkit-text-size-adjust:100%}}
@media (prefers-reduced-motion:reduce){{html{{scroll-behavior:auto}}}}
body{{margin:0;font:400 1.0625rem/1.6 var(--bf);color:var(--ink);background:#fff}}
img{{max-width:100%;height:auto;display:block}}
a{{color:var(--link)}} a:hover{{text-decoration-thickness:2px}}
:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}
.hero :focus-visible,.contact :focus-visible,.site-footer :focus-visible{{outline-color:var(--accent-dark)}}
.skip{{position:absolute;left:-999px;top:0;background:#fff;color:var(--ink);padding:.75rem 1rem;z-index:10}}
.skip:focus{{left:0}}
.wrap{{width:min(100% - 2*var(--gap),var(--wrap));margin-inline:auto}}
.narrow{{max-width:46rem}}
h1,h2,h3{{font-family:var(--hf);line-height:1.1;margin:0 0 .6em;text-wrap:balance}}
h1{{font-size:clamp(2.25rem,5.4vw,3.9rem);font-weight:700}} h2{{font-size:clamp(1.75rem,3.4vw,2.5rem)}} h3{{font-size:1.25rem;margin-bottom:.4em}}
p{{margin:0 0 1em}} .nb{{white-space:nowrap}}
.site-header{{background:#fff;border-bottom:1px solid rgba(0,0,0,.12)}}
.bar{{display:flex;flex-wrap:wrap;align-items:center;gap:.75rem var(--gap);padding:.75rem 0}}
.brand{{display:block;flex:none;max-width:100%}} .brand img{{max-width:100%;height:auto}}
nav{{flex:1 1 auto}} nav ul{{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;list-style:none;margin:0;padding:0}}
nav a{{color:var(--ink);text-decoration:none;font-weight:500;padding:.5rem 0;display:inline-block}} nav a:hover{{text-decoration:underline}}
.btn{{display:inline-block;background:var(--primary);color:var(--on-primary);font:600 1rem/1 var(--bf);padding:1rem 1.5rem;border-radius:.4rem;text-decoration:none;border:2px solid var(--primary)}}
.btn:hover{{filter:brightness(1.12)}} .btn-sm{{padding:.7rem 1.1rem;font-size:.95rem}}
.btn-ghost{{background:transparent;color:var(--on-dark);border-color:currentColor}}
.bar>.btn{{margin-left:auto}} @media (max-width:39.99rem){{.bar>.btn{{display:none}}}}   /* the hero already holds the action; a phone header keeps logo and links on one line */
.btn-light{{background:var(--on-primary);color:var(--primary);border-color:var(--on-primary)}}
.hero{{background:var(--dark);color:var(--on-dark);overflow:hidden}}
{photo_css}
.hero-grid{{display:grid;gap:var(--gap);align-items:center;padding:clamp(2.5rem,7vw,5.5rem) 0}}
.hero-logo{{margin:0 0 1.75rem}}
.eyebrow{{font:600 .8125rem/1.3 var(--bf);letter-spacing:.12em;text-transform:uppercase;color:var(--accent-dark);margin:0 0 .75rem}}
.lead{{font-size:clamp(1.125rem,2vw,1.375rem);max-width:36rem;opacity:.95}}
.actions{{display:flex;flex-wrap:wrap;gap:.75rem;margin:1.75rem 0 0}}
.hero-art{{margin-inline:calc(-1*var(--gap));max-height:18rem;overflow:hidden}} .hero-art img{{width:100%;height:100%;object-fit:cover;object-position:top}}
@media (min-width:56rem){{.hero-grid{{grid-template-columns:1.1fr .9fr}} .hero-art{{margin:0 calc(-1*var(--gap)) 0 0;max-height:none;align-self:stretch}} .hero-art img{{height:100%;min-height:22rem}}}}
.band{{padding:clamp(2.5rem,6vw,4.5rem) 0}} .tint{{background:var(--tint)}}
.cards{{display:grid;gap:var(--gap);list-style:none;margin:2rem 0 0;padding:0;grid-template-columns:repeat(auto-fit,minmax(15rem,1fr))}}
.cards li{{border-top:4px solid var(--primary);padding-top:1rem}} .cards p{{margin:0}}
.steps{{counter-reset:s;list-style:none;margin:2rem 0 0;padding:0;display:grid;gap:1.25rem;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr))}}
.steps li{{counter-increment:s;font:600 1.25rem/1.3 var(--hf)}}
.steps li::before{{content:counter(s);display:block;font:700 .9rem/1 var(--bf);color:var(--accent);margin-bottom:.5rem}}
.prose{{font-size:1.1875rem;max-width:40rem}}
.contact{{background:var(--primary);color:var(--on-primary);padding:clamp(2.5rem,6vw,4.5rem) 0}}
.contact a:not(.btn){{color:inherit}}
.details{{list-style:none;margin:1.5rem 0 2rem;padding:0;display:grid;gap:.75rem}}
.details li{{display:grid;gap:.1rem}} .details span{{font:600 .8125rem/1.3 var(--bf);letter-spacing:.1em;text-transform:uppercase;opacity:.85}}
@media (min-width:40rem){{.details li{{grid-template-columns:7rem 1fr;gap:1rem;align-items:baseline}}}}
.site-footer{{background:var(--dark);color:var(--on-dark);padding:2.5rem 0}}
.site-footer a{{color:inherit}}
.foot{{display:grid;gap:1.25rem}} .foot-links{{display:flex;flex-wrap:wrap;gap:.25rem 1.5rem;list-style:none;margin:0;padding:0}} .foot p{{margin:0;font-size:.875rem;opacity:.85}}{art_css}
"""
(SITE / 'styles.css').write_text(CSS)

og = f'https://{WEB}/assets/og.png'
index = f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="theme-color" content="{DARK}">
<link rel="canonical" href="https://{esc(WEB)}/">
<meta property="og:type" content="website"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="https://{esc(WEB)}/"><meta property="og:image" content="{og}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{icons['favicon.svg']}" type="image/svg+xml"><link rel="icon" href="{icons['favicon.ico']}" sizes="48x48"><link rel="apple-touch-icon" href="{icons['apple-touch-icon.png']}">
{font_links}<link rel="stylesheet" href="styles.css">
</head>
<body>
{body}</body>
</html>
"""
(SITE / 'index.html').write_text(index)

# ---- checks and screenshots ------------------------------------------------------------------------------------
chrome = next((p for p in [os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                           shutil.which('google-chrome'), shutil.which('chromium')] if p and os.path.exists(p)), None)
if not chrome:
    die('Chrome or Chromium not found; set CHROME=/path')
base = [chrome, '--headless=new', '--disable-gpu', '--allow-file-access-from-files', '--virtual-time-budget=15000', '--hide-scrollbars']
CHECK = cfg['_dir'] / 'checks'
CHECK.mkdir(exist_ok=True)
WIDTHS = (390, 768, 1440)
frames = ''.join(f'<iframe id="f{w}" src="website/index.html" width="{w}" height="900" style="border:0;display:block"></iframe>' for w in WIDTHS)
PROBE = """<script>const W=%s;let n=0;const out={};
W.forEach(w=>{const f=document.getElementById('f'+w);f.addEventListener('load',()=>{const go=()=>{const d=f.contentDocument,e=d.documentElement;
const wide=[...d.querySelectorAll('body *')].filter(x=>x.getBoundingClientRect().right>w+1&&getComputedStyle(x).position!=='absolute'&&!x.closest('.hero-art')).slice(0,3).map(x=>x.tagName+'.'+x.className);
const small=[...d.querySelectorAll('a,button')].filter(x=>{const r=x.getBoundingClientRect();return r.height<24&&r.height>0&&!x.closest('.foot-links')&&!x.classList.contains('skip')}).length;
const img=[...d.images].filter(i=>!i.naturalWidth).map(i=>i.getAttribute('src'));
const tops=[...d.querySelectorAll('main > section, footer')].map(s=>Math.round(s.getBoundingClientRect().top));
out[w]={tops,height:e.scrollHeight,overflow:e.scrollWidth>w+1,wide,small,img,fontsFailed:[...d.fonts].filter(x=>x.status==='error').map(x=>x.family)};
if(++n===W.length){const p=document.createElement('pre');p.id='probe';p.textContent='PROBE'+btoa(JSON.stringify(out))+'END';document.body.appendChild(p)}};
(f.contentDocument.fonts?f.contentDocument.fonts.ready:Promise.resolve()).then(()=>setTimeout(go,300))})});</script>""" % list(WIDTHS)
probe = OUT / '_site_probe.html'
probe.write_text(f'<!doctype html><body style="margin:0">{frames}{PROBE}</body>')
dom = subprocess.run(base + ['--dump-dom', probe.as_uri()], capture_output=True, text=True, timeout=180).stdout
probe.unlink()
m = re.search(r'<pre id="probe">PROBE([A-Za-z0-9+/=]*)END', dom)
res = json.loads(base64.b64decode(m.group(1))) if m else None
issues = []
if not res:
    issues.append('page probe did not run')
else:
    for w, r in res.items():
        if r['overflow'] or r['wide']:
            issues.append(f'{w}px: horizontal overflow {r["wide"]}')
        if r['img']:
            issues.append(f'{w}px: images missing {r["img"]}')
        if r['fontsFailed']:
            issues.append(f'{w}px: fonts failed {r["fontsFailed"]}')
        if r['small']:
            issues.append(f'{w}px: {r["small"]} links or buttons shorter than 24 px')
issues += [f'contrast {n}: {r}:1 (needs 4.5)' for n, r in bad]


def shot(width, height, name):
    page = OUT / f'_site_{name}.html'
    page.write_text(f'<!doctype html><body style="margin:0"><iframe src="website/index.html" width="{width}" height="{height}" style="border:0;display:block"></iframe></body>')
    path = CHECK / f'site-{name}.png'
    subprocess.run(base + [f'--screenshot={path}', f'--window-size={width},{height}', page.as_uri()], capture_output=True, timeout=120)
    page.unlink()
    return path


if res:
    paths = {w: shot(w, res[str(w)]['height'], f'{w}') for w in WIDTHS}
    ASSETS = OUT / 'assets'
    ASSETS.mkdir(exist_ok=True)
    full = Image.open(paths[1440]).convert('RGB')
    full.crop((0, 0, 1440, min(900, full.height))).save(ASSETS / 'site-desktop.png')
    mob = Image.open(paths[390]).convert('RGB')
    mob.crop((0, 0, 390, min(844, mob.height))).save(ASSETS / 'site-mobile.png')
    cuts = [y for y in res['1440']['tops'] if 200 < y < full.height - 200]   # split between two sections, nearest the middle
    half = min(cuts, key=lambda y: abs(y - full.height / 2)) if cuts else -(-full.height // 2)
    full.crop((0, 0, 1440, half)).save(ASSETS / 'site-full-a.png')
    full.crop((0, half, 1440, full.height)).save(ASSETS / 'site-full-b.png')

# the picture shown when the link is shared: the logo, the headline and the graphic element
ogp = OUT / '_site_og.html'
ogp.write_text(f'<!doctype html><body style="margin:0;width:1200px;height:630px;background:{DARK};position:relative;overflow:hidden;font-family:{HF}">'
               f'{f"<img src=website/{graphic_dark} style=position:absolute;right:0;top:0;width:800px;height:630px;object-fit:cover>" if graphic_dark else ""}'
               f'<img src=website/{foot_src} style="position:absolute;left:70px;top:60px;height:150px">'
               f'<div style="position:absolute;left:70px;top:300px;width:560px;font:700 56px/1.08 {HF};color:{text_on(DARK)}">{esc(headline)}</div></body>')
subprocess.run(base + [f'--screenshot={SITE / "assets/og.png"}', '--window-size=1200,630', ogp.as_uri()], capture_output=True, timeout=120)
ogp.unlink()

print(f'website -> {SITE / "index.html"}')
for k, label in (('390', 'phone'), ('768', 'tablet'), ('1440', 'desktop')):
    if res:
        print(f'  {label} {k}px: page height {res[k]["height"]}px, screenshot checks/site-{k}.png')
print('issues:', issues or 'none')
if notes:
    print('placeholders and proposals:', '; '.join(notes))
(CHECK / 'site-notes.json').write_text(json.dumps({'notes': notes, 'issues': issues}))
