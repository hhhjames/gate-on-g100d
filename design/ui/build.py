"""Assemble the single-file prototype.  python build.py <assets.json> <films.json> <out.html>"""
import json, pathlib, sys
here = pathlib.Path(__file__).parent
assets, films, out = (pathlib.Path(p) for p in sys.argv[1:4])
a = json.loads(assets.read_text())
face = [('Barlow', 500, 'Barlow-Medium'), ('Barlow', 600, 'Barlow-SemiBold'), ('Barlow Condensed', 500, 'BarlowCondensed-Medium'),
        ('Barlow Condensed', 600, 'BarlowCondensed-SemiBold'), ('Barlow Condensed XB', 800, 'BarlowCondensed-ExtraBold')]
fonts = '\n'.join(f'@font-face{{font-family:"{f}";font-weight:{w};src:url(data:font/woff;base64,{a[n]}) format("woff")}}' for f, w, n in face)
data = {'films': json.loads(films.read_text()), **{n: 'data:image/jpeg;base64,' + a['img_' + n] for n in ('street', 'landscape')}}
page = (here / 'page.html').read_text(encoding='utf-8')
for k, v in (('FONTS', fonts), ('LCD', (here / 'lcd.css').read_text(encoding='utf-8')), ('DATA', json.dumps(data)),
             ('ENGINE', (here / 'engine.js').read_text(encoding='utf-8')), ('STYLES', (here / 'styles.js').read_text(encoding='utf-8'))):
    assert page.count(f'%%{k}%%') == 1, k
    page = page.replace(f'%%{k}%%', v)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(page, encoding='utf-8')
print(out, len(page) // 1024, 'KB')
