"""Assemble the single-file prototype.  python build.py <out.html>   (Barlow and the photos come from ../ui/assets.json, the other fonts from export_fonts.py, the bags from export_bag.py)"""
import base64, json, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
read = lambda n: (here / n).read_text(encoding='utf-8')
a = json.loads((here.parent / 'ui/assets.json').read_text())
face = [('Barlow', 500, 'Barlow-Medium'), ('Barlow', 600, 'Barlow-SemiBold'),
        ('Barlow Condensed', 600, 'BarlowCondensed-SemiBold')]
part = {'FONTS': '\n'.join(f'@font-face{{font-family:"{f}";font-weight:{w};src:url(data:font/woff;base64,{a[n]}) format("woff")}}' for f, w, n in face)
                 + ''.join('\n@font-face{font-family:"%s";font-weight:%s;src:url(data:font/woff2;base64,%s) format("woff2")}' % (*k.split('|'), v) for k, v in json.loads(read('fonts.json')).items()),
        'LCD': read('lcd.css'),
        'DATA': json.dumps({'looks': json.loads(read('films.json')), 'bag': json.loads(read('bag.json')), 'cans': 'data:image/webp;base64,' + base64.b64encode((here / 'cans.webp').read_bytes()).decode(), **{n: 'data:image/jpeg;base64,' + a['img_' + n] for n in ('street', 'landscape', 'portrait')}}, ensure_ascii=False),
        'CORE': read('core.js'), 'THEMES': read('themes.js'), 'QR': read('qr.js'), 'FRAMES': read('frames.js'), 'SCREENS': read('screens.js')}
page = read('page.html')
for k, v in part.items():
    assert page.count(f'%%{k}%%') == 1, k
    page = page.replace(f'%%{k}%%', v)
out = pathlib.Path(sys.argv[1]); out.write_text(page, encoding='utf-8'); print(out, len(page.encode()) // 1024, 'KB')
