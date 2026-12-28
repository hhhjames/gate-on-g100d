"""The box labels of the 29 films in the colours of their cans in the 片门 app.  python gate_colours.py <films.json> <folder of the app project>
Label on the main screen: the name in the colour of the can, the speed on its paper."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import can_labels as can
p = pathlib.Path(sys.argv[1]); data = json.loads(p.read_text(encoding='utf-8')); ours = can.shelf(sys.argv[2]); hexa = lambda c: '#%02X%02X%02X' % tuple(map(round, c)); n = 0
for f in data['films']:
    if f['g'] == '片门':
        k = can.colours(ours[f['n']]); iso = re.search(r'\d+$', f['n']); f['c'] = [hexa(k['main']), hexa(k['over']), hexa(k['paper']), hexa(k['dark'])]; f['w'] = re.sub(r' \d+$', '', f['n']).upper(); f['m'] = iso[0] if iso else ''; f.pop('spec', None); n += 1
p.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8'); print(n, 'labels')
