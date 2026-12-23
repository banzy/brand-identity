#!/usr/bin/env python3
"""Check layout, print the PDF and render its real pages to contact sheets.
Usage: render_check.py brand.json"""
import io, json, os, pathlib, re, shutil, subprocess, sys
from PIL import Image, ImageCms
from common import load_config, die

cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else die(__doc__))
OUT = cfg['_out']
CHECK = cfg['_dir'] / 'checks'
CHECK.mkdir(exist_ok=True)
chrome = next((p for p in [os.environ.get('CHROME'), '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                           shutil.which('google-chrome'), shutil.which('chromium')] if p and os.path.exists(p)), None)
if not chrome:
    die('Chrome or Chromium not found; set CHROME=/path')
base = [chrome, '--headless=new', '--disable-gpu', '--virtual-time-budget=15000']

names = [pathlib.Path(p).name for p in (cfg.get('graphic', {}).get('file'), cfg.get('graphic', {}).get('file_on_dark')) if p]
PROBE = f'<script>const GRAPHICS={json.dumps(["/" + n for n in names])}</script>' + """<script>window.addEventListener('load',()=>document.fonts.ready.then(()=>{const out=[];
const mm=96/25.4,skip=['misuse','space','construction','inuse'];   // inuse: sheets overlap on purpose

const drawn=i=>{const r=i.getBoundingClientRect();if(!i.naturalWidth)return {l:r.left,t:r.top,r:r.right,b:r.bottom};
 const k=Math.min(r.width/i.naturalWidth,r.height/i.naturalHeight),w=i.naturalWidth*k,h=i.naturalHeight*k,p=getComputedStyle(i).objectPosition.split(' ').map(v=>parseFloat(v)/100);
 const l=r.left+(r.width-w)*p[0],t=r.top+(r.height-h)*p[1];return {l,t,r:l+w,b:t+h}};
const cut=(el,a,pg)=>{for(let e=el.parentElement;e&&e!==pg;e=e.parentElement){if(getComputedStyle(e).overflow==='visible')continue;
 const r=e.getBoundingClientRect();a={l:Math.max(a.l,r.left),t:Math.max(a.t,r.top),r:Math.min(a.r,r.right),b:Math.min(a.b,r.bottom)}}return a};
const hit=(a,b)=>Math.min(Math.min(a.r,b.r)-Math.max(a.l,b.l),Math.min(a.b,b.b)-Math.max(a.t,b.t));
document.querySelectorAll('.page').forEach((pg,n)=>{const P=pg.getBoundingClientRect();
 if(!skip.includes(pg.dataset.key)){const logos=[],arts=[],words=[];
  pg.querySelectorAll('img,image').forEach(i=>{const s=i.getAttribute('src')||i.getAttribute('href')||'';
   if(s.includes('logo/svg/'))logos.push(drawn(i));else if(GRAPHICS.some(g=>s.endsWith(g)))arts.push(cut(i,drawn(i),pg))});
  const walk=document.createTreeWalker(pg,NodeFilter.SHOW_TEXT);while(walk.nextNode()){const t=walk.currentNode;if(!t.textContent.trim())continue;
   const g=document.createRange();g.selectNodeContents(t);for(const r of g.getClientRects())words.push({l:r.left,r:r.right,t:r.top+r.height*.25,b:r.bottom-r.height*.22,s:t.textContent.trim().slice(0,40)})}
  for(const L of logos){for(const a of arts)if(hit(L,a)>.4*mm)out.push({page:n+1,issue:'graphic element runs into the logo',txt:pg.dataset.key});
   for(const w of words)if(hit(L,w)>.2*mm)out.push({page:n+1,issue:'text runs into the logo',txt:w.s})}}
 pg.querySelectorAll('div,p,h2,table,span').forEach(el=>{const t=[...el.childNodes].some(c=>c.nodeType===3&&c.textContent.trim());if(!t)return;
  const r=el.getBoundingClientRect(),txt=el.textContent.trim().slice(0,50);
  if(r.right>P.right+1||r.bottom>P.bottom+1||r.left<P.left-1)out.push({page:n+1,issue:'text leaves the page',txt});
  if(el.scrollWidth>el.clientWidth+2&&el.clientWidth>0)out.push({page:n+1,issue:'text too wide for its box',txt});});
 pg.querySelectorAll('img').forEach(i=>{if(!i.naturalWidth)out.push({page:n+1,issue:'image missing',txt:i.getAttribute('src')})});});
const f=[...document.fonts].filter(f=>f.status==='error').map(f=>f.family);if(f.length)out.push({page:0,issue:'font failed',txt:f.join()});
const pre=document.createElement('pre');pre.id='probe';pre.textContent='PROBE'+btoa(unescape(encodeURIComponent(JSON.stringify(out))))+'END';document.body.appendChild(pre)}))</script>"""
probe = OUT / '_probe.html'
probe.write_text((OUT / 'guide.html').read_text().replace('</body>', PROBE + '</body>'))
dom = subprocess.run(base + ['--dump-dom', probe.as_uri()], capture_output=True, text=True, timeout=180).stdout
probe.unlink()
m = re.search(r'<pre id="probe">PROBE([A-Za-z0-9+/=]*)END', dom)
issues = json.loads(__import__('base64').b64decode(m.group(1))) if m else [{'page': 0, 'issue': 'layout probe did not run', 'txt': ''}]

pdf = OUT / f"{cfg['slug']}-brand-guidelines.pdf"
subprocess.run(base + ['--no-pdf-header-footer', f'--print-to-pdf={pdf}', (OUT / 'guide.html').as_uri()], capture_output=True, timeout=240)
if not pdf.exists():
    die('PDF was not produced')

for old in [*CHECK.glob('page-*.png'), *CHECK.glob('sheet-*.png')]:   # keep the site-*.png that build_site.py wrote
    old.unlink()
def srgb(path):
    """PDFKit renders in the display's colour space; convert so the sheets show the real colours."""
    im = Image.open(path)
    icc = im.info.get('icc_profile')
    if not icc:
        return im.convert('RGB')
    out = ImageCms.profileToProfile(im.convert('RGB'), ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                    ImageCms.createProfile('sRGB'), outputMode='RGB')
    out.info.pop('icc_profile', None)
    out.save(path)
    return out


def render_pages():
    """One PNG per PDF page, 900 px wide: PDFKit through swift on macOS, else poppler's pdftoppm (Linux)."""
    # the platform is checked too: swift also exists on Linux, where it has no PDFKit
    if sys.platform == 'darwin' and shutil.which('swift'):
        code = CHECK / 'pages.swift'
        code.write_text('''import PDFKit
import AppKit
let a = CommandLine.arguments
let d = PDFDocument(url: URL(fileURLWithPath: a[1]))!
for i in 0..<d.pageCount {
  let img = d.page(at: i)!.thumbnail(of: NSSize(width: 900, height: 637), for: .mediaBox)
  let rep = NSBitmapImageRep(data: img.tiffRepresentation!)!
  try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[2] + String(format: "/page-%02d.png", i + 1)))
}
''')
        subprocess.run(['swift', code, pdf, CHECK], check=True, timeout=240)
    elif shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-png', '-scale-to', '900', pdf, CHECK / 'page'], check=True, timeout=240)
        for f in CHECK.glob('page-*.png'):   # pdftoppm pads to the page count; keep the same names as above
            f.rename(CHECK / f"page-{int(f.stem.split('-')[1]):02d}.png")
    else:
        return []
    return sorted(CHECK.glob('page-*.png'))


files = render_pages()
if files:
    for s in range(0, len(files), 6):
        tiles = [srgb(f) for f in files[s:s + 6]]
        w, h = tiles[0].size
        sheet = Image.new('RGB', (2 * w + 30, -(-len(tiles) // 2) * (h + 10) + 10), '#666666')
        for n, t in enumerate(tiles):
            sheet.paste(t, (10 + n % 2 * (w + 10), 10 + n // 2 * (h + 10)))
        sheet.save(CHECK / f'sheet-{s // 6 + 1}.png')
    print('pages rendered:', len(files), '-> look at every', CHECK / 'sheet-*.png')
else:
    print('no page renderer (swift on macOS, or pdftoppm from poppler-utils): open the PDF and inspect every page yourself')
print('PDF:', pdf)
print('layout issues:', len(issues))
for i in issues:
    print(f"  p{i['page']}: {i['issue']}: {i['txt']}")
