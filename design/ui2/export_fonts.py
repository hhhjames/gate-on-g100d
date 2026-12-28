"""The app's own typefaces, cut down to the signs this prototype uses.  python export_fonts.py <font folder of the 片门 app>
All under the SIL Open Font License 1.1: Gate UI and Gate Bold = Glow Sans SC (Project Welai), Gate Hand = LXGW WenKai Lite, Gate Databack = DSEG7 (keshikan); the title faces of the six
themes: Gate Old = Old Standard TT, Gate Song = Noto Serif SC, Gate Tall = Oswald, Gate Pixel = Fusion Pixel 12px, Gate Garamond = Cormorant Garamond, Gate Round = Resource Han Rounded."""
import base64, io, json, pathlib, re, sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
here = pathlib.Path(__file__).resolve().parent; src = pathlib.Path(sys.argv[1]); read = lambda n: (here / n).read_text(encoding='utf-8')
films = json.loads(read('films.json')); latin = {chr(c) for c in range(32, 127)} | set('\u2212·–')
used = set(''.join(read(n) for n in ('core.js', 'themes.js', 'screens.js', 'frames.js', 'page.html')) + json.dumps(films['films'], ensure_ascii=False) + json.dumps(films['credits'], ensure_ascii=False)) | latin
# the firmware takes its Chinese letters from here too: every sign above U+3000 in its texts, and gate_words.txt
sim = here.parents[1] / 'port/developer/s9_bridge/sim'
used |= {c for n in 'gate_main.c gate_g100d.inc gate_menu.inc gate_rows.inc gate_i18n.c feat_g100d.c gate_tables.inc gate_words.txt'.split() for c in re.sub(r'/\*.*?\*/', '', (sim / n).read_text(encoding='utf-8'), flags=re.S) if ord(c) > 0x3000}
only = sys.argv[2:]                                                     # names of the faces to renew; none = all of them
# what is ever set in a title face: names of films, bags, tabs, pages and values, that is every short quoted word of the program
short = set(''.join(re.findall(r"'([^'\n<>]{1,9})'", read('core.js') + read('themes.js')))) | set(''.join(f['n'] for f in films['films'])) | set('不加胶片菜单换恢复默认设置已今天背哪只包出门？夜日配') | latin
hand = short | set('第张剩')
face = [('Gate UI|500', 'gate_ui_medium.otf', used), ('Gate Hand|400', 'gate_hand.ttf', hand), ('Gate Databack|400', 'gate_databack.ttf', set('0123456789.:-/ ')), ('Gate Old|400', 'gate_old.ttf', short), ('Gate Song|400', 'gate_song.ttf', short),
        ('Gate Tall|400', 'gate_tall.ttf', short), ('Gate Bold|400', 'gate_ui_bold.otf', short), ('Gate Pixel|400', 'gate_pixel.ttf', short), ('Gate Garamond|400', 'gate_garamond.ttf', short), ('Gate Round|400', 'gate_round.ttf', short)]
out = json.loads(read('fonts.json')) if only else {}
for name, file, signs in face:
    if only and name not in only: continue
    f = TTFont(src / file)
    if 'fvar' in f: f = instancer.instantiateVariableFont(f, {'wght': 600})
    o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern', 'tnum', 'lnum']; o.hinting = False; o.notdef_outline = True; s = subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in signs]); s.subset(f)
    b = io.BytesIO(); f.flavor = 'woff2'; f.save(b); out[name] = base64.b64encode(b.getvalue()).decode(); miss = [c for c in signs if ord(c) > 32 and ord(c) not in f.getBestCmap()]
    print(name, len(b.getvalue()) // 1024, 'KB', 'missing:', ''.join(sorted(miss))[:60])
(here / 'fonts.json').write_text(json.dumps(out), encoding='utf-8')
