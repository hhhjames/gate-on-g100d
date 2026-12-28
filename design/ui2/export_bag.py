"""The bag of the 片门 app, made again for the camera's screen.
python export_bag.py <folder of the app project> <picture folder> [name ...]     a minute for all
python export_bag.py --pack <picture folder> <bag.json>
The solids, stuffs and lamps are the app's own (tools/bag/*.js, read only; colours from tools/build_bag.py). Only the proportions are new: five pockets of
184 px across 960, the names 81 px below the edge, 36 px to one unit of the model instead of stretching a picture made for a phone.
Each picture is 960 x 150: 28 rows above the edge (only the cake needs them), 122 below. The camera gets it with 16 colours, see pack().
"""
import base64, importlib.util, io, pathlib, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
def pack(folder, target):
    """As the camera holds them: 4 bits a pixel. Ink 0 is clear, two inks are half clear for the outline, thirteen are the stuff itself.
    Colours are counted by the root of their number, so that a few yellow daisies keep a yellow."""
    import json, numpy as np
    from collections import OrderedDict
    size = {'leather': (26, 26), 'nylon': (17, 38), 'satin': (32, 32), 'straw': (34, 34), 'cake': (34, 34)}; res = {'f': OrderedDict(), 'm': OrderedDict()}; worst = 0
    for p in sorted(folder.glob('*.png')):
        im = Image.open(p).convert('RGBA'); b = io.BytesIO()
        if p.stem.startswith('mark_'): im.resize(size[p.stem.split('_')[1]], Image.Resampling.LANCZOS).save(b, 'PNG', optimize=True); res['m'][p.stem[5:]] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode(); continue
        a = np.asarray(im).astype(float); al, px = a[..., 3], a[..., :3]; full = px[al > 200]; keys, count = np.unique((full / 6).astype(int), axis=0, return_counts=True); pts = keys * 6 + 3.; w = np.sqrt(count)
        rng = np.random.default_rng(1); c = pts[[np.argmax(w)]]
        while len(c) < 13: d = ((pts[:, None] - c) ** 2).sum(-1).min(1) * w; c = np.vstack([c, pts[rng.choice(len(pts), p=d / d.sum())]])
        for _ in range(40):
            near = ((pts[:, None] - c) ** 2).sum(-1).argmin(1); c = np.array([np.average(pts[near == k], axis=0, weights=w[near == k]) if (near == k).any() else c[k] for k in range(13)])
        edge = px[(al > 40) & (al <= 200)]; edge = edge.mean(0) if len(edge) else c[0]; ink = np.vstack([[0, 0, 0, 0], [*edge, 85], [*edge, 170], np.hstack([c, np.full((13, 1), 255.)])]).round().astype(np.uint8)
        idx = np.concatenate([3 + ((px[r:r + 10, :, None] - c) ** 2).sum(-1).argmin(-1) for r in range(0, H, 10)]); idx = np.where(al < 43, 0, np.where(al < 128, 1, np.where(al <= 200, 2, idx))); q = ink[idx]
        worst = max(worst, float(np.sqrt(((q[..., :3].astype(float) - px)[al > 200] ** 2).mean()))); Image.fromarray(q, 'RGBA').save(b, 'WEBP', lossless=True, method=6, quality=100); res['f'][p.stem] = 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
    target.write_text(json.dumps(res), encoding='utf-8'); print(len(res['f']), 'fronts,', len(res['m']), 'signs,', target.stat().st_size // 1024, 'KB, worst rms', round(worst, 1), '| on the card', W * H // 2 // 1024, 'KB each')
W, UP, DOWN, U, PITCH = 960, 28, 122, 36, 184 / 36
H = UP + DOWN
if sys.argv[1] == '--pack': pack(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])); raise SystemExit
app, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); want = sys.argv[3:]
spec = importlib.util.spec_from_file_location('build_bag', app / 'tools/build_bag.py'); kit = importlib.util.module_from_spec(spec); spec.loader.exec_module(kit)
# what is moved in each solid: [from, to] in its text. y = 4 is the edge, 1.75 the line of the names, .61 the last row of the screen
MOVE = {
 'pocket': [('2.86-p.y', '3.06-p.y'), ('3.04', '3.22'), ('3.80', '3.84'), ('p.y<2.72&&p.y>-.15', 'p.y<2.94&&p.y>-.15')],
 'nylon': [('slab(p.y-1.25,.62', 'slab(p.y-1.75,.50'), ('tack(p,vec2(x,1.25),face(vec2(x,1.25))+.115)', 'tack(p,vec2(x,1.75),face(vec2(x,1.75))+.115)'), ('clamp(r.y,-.42,.42)', 'clamp(r.y,-.36,.36)'), ('9.12', '99.')],
 'satin': [('noi(vec3(p.x*.8,p.y*.5,3.))', 'noi(vec3(p.x*.8,p.y*.5,8.))'), ('slab(p.y-1.25,.80', 'slab(p.y-1.75,.60'), ('slab(abs(p.y-1.25)-.80', 'slab(abs(p.y-1.75)-.60')],
 'basket': [('float hem(float x){return .44', 'float hem(float x){return 1.12'), ('max(p.y-.60,lace-p.y)', 'max(p.y-1.30,lace-p.y)'), ('float lace=-.34', 'float lace=.30'), ('smoothstep(.62,-.40,p.y)', 'smoothstep(1.30,.30,p.y)'),
            ('vec2(x,2.92)+(k==0?vec2(0.,.02):k==1?vec2(.62*s,-.42):vec2(-.52*s,-.52))', 'vec2(x,2.92)+(k==0?vec2(0.,.30):vec2(.15*s,-.30))'), ('k==0?.42:k==1?.29:.24', 'k==0?.36:.20'), ('p.y>1.8&&p.y<3.6', 'p.y>1.8&&p.y<3.7'), ('for(int k=0;k<3;k++){vec2 c=', 'for(int k=0;k<2;k++){vec2 c=')],
 'cake': [('const float K=PITCH/4.;', 'const float K=PITCH/6.;'), ('p.y-3.52', 'p.y-3.50'), ('mod(k+2.,4.);bool top=s<.5||s>3.5;float h=top?.90:1.42', 'mod(k+3.,6.);bool top=s<.5||s>5.5;float h=top?.60:.92'), ('vec3(x,2.84,.50),top?.60:.60', 'vec3(x,3.26,.42),.50'),
          ('vec3(x,3.67,.62),.37', 'vec3(x,3.90,.50),.30'), ('if(p.y<.95&&p.y>-1.35){', '{vec3 p1=p;vec3 p=p1-vec3(0.,1.08,0.);if(p.y<.95&&p.y>-1.35){'), ('vec3(0.,0.,.34),.135),5.));}', 'vec3(0.,0.,.34),.135),5.));}}')]}
# sunk to its hem the bag carries a sign that says "here", and the sign is a cherry or a daisy: those that are only there to look nice stay away (name_low_day, name_low_night)
BARE = {'cake': ('bool top=s<.5||s>5.5', 'bool top=false'), 'basket': ('for(int k=0;k<2;k++){vec2 c=', 'for(int k=0;k<0;k++){vec2 c=')}
# the pull of the zip, by itself: it is the sign that says "here" on the camera bag
PULL = """OBJ.g_pull={...OBJ.nylon,at:[0,-.26,.2],span:.84,aspect:.84/1.9,body:(b=>{const i=b.indexOf('vec3 q=p-vec3(99.'),j=b.indexOf('return r;}',i);const k=b.indexOf('vec2 map(vec3 p){');return b.slice(0,k)+'vec2 map(vec3 p){vec2 r=vec2(9.,0.);float z=0.;'+b.slice(i,j).replaceAll('99.','0.').replace(',2.72,',',.40,').replace(',2.02,',',-.30,')+'return r;}'+b.slice(b.indexOf('M mat(',j))})(OBJ.nylon.body)};"""
def page(solid, low=False):
    js = [(app / 'tools/bag' / n).as_uri() for n in ('trace.js', 'things.js', 'soft.js', 'sweet.js')]; fix = ''
    for name, pairs in MOVE.items():
        if low and name in BARE: pairs = pairs + [BARE[name]]
        fix += f"OBJ.{name}={{...OBJ.{name},at:[0,{4 + (UP - H / 2) / U:.5f},0],span:{W / U:.5f},aspect:{W / H},step:Math.min(OBJ.{name}.step,.55),body:swap(OBJ.{name}.body.replace('#define PITCH 3.95','#define PITCH {PITCH:.6f}'),...{[t for p in pairs for t in p]!r})}};"
    core = (app / 'tools/bag/page.html').read_text(encoding='utf-8'); run = re.search(r'<script>\s*(const q=.*)</script>', core, re.S)[1]
    # Every pair must be found and every one replaced: a silent miss would draw the phone's proportions
    return ('<!doctype html><meta charset=utf-8><style>*{margin:0}body{background:transparent}canvas{display:block}</style><body>' + ''.join(f'<script src="{u}"></script>' for u in js)
            + "<script>const swap=(s,...p)=>{for(let i=0;i<p.length;i+=2){if(!s.includes(p[i]))throw new Error('not there: '+p[i]);s=s.replaceAll(p[i],p[i+1])}return s};" + fix + PULL + '</script><script>' + run + '</script>')
def draw(solid, wide, frames, night, tint, light, low=False):
    q = f'o={solid}&w={wide}&f={frames}&n={int(night)}&x={light}' + (f'&t={tint}' if tint else '')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as own:
        p = pathlib.Path(own) / 'page.html'; p.write_text(page(solid, low), encoding='utf-8')
        r = subprocess.run([kit.CHROME, '--headless=new', '--use-angle=vulkan', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-watchdog', '--allow-file-access-from-files', '--virtual-time-budget=60000', f'--user-data-dir={own}/prof', '--dump-dom', p.as_uri() + '?' + q], capture_output=True, timeout=560)
    t = r.stdout.decode('utf-8', 'replace'); m = re.search(r'data:image/png;base64,([A-Za-z0-9+/=]+)', t)
    if not m: raise SystemExit(f'{solid}: ' + (re.search(r'err.*?>([^<]*)', t) or [0, t[-900:]])[1][:900])
    return Image.open(io.BytesIO(base64.b64decode(m[1]))).convert('RGBA')
def stud(night):
    """The press stud of the leather key, cut round out of the app's own picture"""
    im = Image.open(app / f"app/src/main/assets/bag/plain_key_{'night' if night else 'day'}.webp").convert('RGBA').crop((86, 86, 178, 178)); m = Image.new('L', (368, 368)); ImageDraw.Draw(m).ellipse((8, 8, 359, 359), 255); im.putalpha(m.resize(im.size, Image.Resampling.LANCZOS)); return im
def jobs():
    for paper, (front, day, dark, key, stuff) in kit.BAGS.items():
        for n in (0, 1):
            for low in (0, 1) if front in BARE else (0,): yield f"{paper}{'_low' * low}_{'night' if n else 'day'}", lambda f=front, t=dark if n else day, d=n, b=low: draw(f, W, 320, d, t, 1.15 if d else kit.BRIGHT.get(f, .62), b)
    for n in (0, 1):
        t = 'night' if n else 'day'; yield f'mark_leather_{t}', lambda d=n: stud(d); yield f'mark_nylon_{t}', lambda d=n: draw('g_pull', 84, 700, d, None, 2.3 if d else .70)
        for th in ('satin', 'straw', 'cake'): yield f'mark_{th}_{t}', lambda th=th, t=t: Image.open(app / f'app/src/main/assets/bag/{th}_mark_{t}.webp').convert('RGBA')
def one(job): n, f = job; im = f(); im.save(out / f'{n}.png'); return n, im.size
with ThreadPoolExecutor(3) as pool:
    for n, s in pool.map(one, [j for j in jobs() if not want or any(j[0].startswith(w) for w in want)]): print(n, s, flush=True)
