"""The shutter sounds on the PC: a small library that becomes SHUTTER.SND."""
import io
import json
import re
import secrets
import struct
import wave

import numpy as np

import make_sound as ms
from card import Stop

PARTS = ('whole', 'open', 'close', 'burst')


def wav(a):
    """Samples -1..1 or 16 bit -> a WAV file."""
    if a.dtype != np.int16:
        a = np.clip(np.round(a * 32767), -32768, 32767).astype('<i2')
    f = io.BytesIO()
    with wave.open(f, 'wb') as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(ms.RATE)
        w.writeframes(a.astype('<i2').tobytes())
    return f.getvalue()


def check(d):
    """SHUTTER.SND -> [(name, the four pieces)]. ValueError unless every piece lies inside the file: this is what the camera reads."""
    if len(d) < 16 or d[:6] != b'GSND\1\0':
        raise ValueError('head')
    n = struct.unpack_from('<H', d, 6)[0]
    if not 1 <= n <= ms.SOUNDS or len(d) < 16 + 64 * n:
        raise ValueError('head')
    for i in range(n):
        name, at, size, *p = struct.unpack_from('<20s2I8I', d, 16 + 64 * i)
        text = name.split(b'\0')[0].decode('utf8')
        if b'\0' not in name or not text or text != Library.name(text):
            raise ValueError('name')
        if at < 16 + 64 * n or not 0 < size <= ms.ROOM or at + size > len(d) or any(v & 1 for v in (size, *p)) or any(p[k + 1] < 2 or p[k] + p[k + 1] > size for k in range(0, 8, 2)):
            raise ValueError('sound')
    return ms.unpack(d)


def peaks(whole, n=160):
    """A wave of n steps, 0..100, always on the scale of the longest sound."""
    a, step = np.abs(whole.astype(np.int32)), ms.WHOLE / n
    return [int(a[int(k * step):int((k + 1) * step)].max(initial=0) * 100 // 32768) for k in range(n)]


class Library:
    """data/sounds: library.json and, for sounds of the user, the piece of the recording as it was."""

    def __init__(self, folder, word=str):
        self.dir, self.word = folder, word           # word: what a sound that came with Gate is called in the language of the camera
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = folder / 'library.json'
        self.made = {}
        try:
            self.items = [i for i in json.loads(self.file.read_text('utf8')) if self._ok(i)]
        except (OSError, ValueError):
            self.items = [{'id': f'own-{n}', 'name': name, 'own': n, 'speaker': True} for n, (name, *_) in enumerate(ms.OWN)]

    def _ok(self, i):
        return isinstance(i, dict) and isinstance(i.get('name'), str) and re.fullmatch(r'[\w-]{1,40}', str(i.get('id', ''))) \
            and (i.get('own') in range(len(ms.OWN)) if 'own' in i else i.get('more') in range(len(ms.MORE)) if 'more' in i else (self.dir / f'{i["id"]}.wav').is_file())

    def save(self):
        tmp = self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), 'utf8')
        tmp.replace(self.file)

    def item(self, id_):
        for i in self.items:
            if i['id'] == id_:
                return i
        raise Stop('没有这个声音。', 'There is no such sound.')

    def ready(self, i):
        """(whole, burst, where the closing sound begins), prepared for the camera."""
        key = (i['id'], i['speaker'])
        if key not in self.made:
            if 'own' in i:
                self.made[key] = ms.own(i['speaker'])[i['own']][1:]
            else:
                src = ms.HERE / 'shutter' / f'{ms.MORE[i["more"]][1]}.wav' if 'more' in i else self.dir / f'{i["id"]}.wav'
                self.made[key] = (ms.prepared(ms.read(src), i['speaker']), None, None)
        return self.made[key]

    def pack(self, ids=None):
        items = [i for i in self.items if ids is None or i['id'] in ids]
        if not items:
            raise Stop('一个声音也没有。', 'There is no sound to write.')
        return ms.pack([(self.called(i), *self.ready(i)) for i in items])

    def called(self, i):
        return self.word(i['name']) if 'own' in i or 'more' in i else i['name']

    def parts(self, i):
        return dict(zip(PARTS, ms.unpack(ms.pack([(i['name'], *self.ready(i))]))[0][1]))

    def describe(self):
        out = []
        for i in self.items:
            p = self.parts(i)
            out.append({'id': i['id'], 'name': self.called(i), 'own': 'own' in i, 'mine': 'own' not in i and 'more' not in i, 'speaker': i['speaker'], 'peaks': peaks(p['whole']),
                        'ms': {k: round(len(v) / 48) for k, v in p.items()}})
        return out

    @staticmethod
    def name(text):
        text = ' '.join(''.join(c for c in str(text) if c.isprintable() and ord(c) < 0x10000).split())
        while len(text.encode('utf8')) > ms.NAME:
            text = text[:-1]
        return text.strip()

    def add(self, name, a, speaker):
        self.room()
        name = self.name(name)
        if not name:
            raise Stop('给它起个名字。', 'It needs a name.')
        if not len(a) or not np.isfinite(a).all():
            raise Stop('读不出这段声音。', 'This sound cannot be read.')
        a = np.clip(a[:ms.RATE], -1, 1)
        try:
            ms.prepared(a, speaker)
        except ValueError:
            raise Stop('选中的这一段没有声音。', 'The part you have chosen is silent.') from None
        i = {'id': 'my-' + secrets.token_hex(6), 'name': name, 'speaker': bool(speaker)}
        (self.dir / f'{i["id"]}.wav').write_bytes(wav(a))
        self.items.append(i)
        self.save()
        return i['id']

    def change(self, id_, name=None, speaker=None, move=0, remove=False):
        i = self.item(id_)
        at = self.items.index(i)
        if name is not None and self.name(name):
            i['name'] = self.name(name)
        if speaker is not None:
            i['speaker'] = bool(speaker)
        if move:
            self.items.insert(max(0, min(len(self.items) - 1, at + (1 if move > 0 else -1))), self.items.pop(at))
        if remove:
            self.items.remove(i)
            if 'own' not in i and 'more' not in i:
                (self.dir / f'{i["id"]}.wav').unlink(missing_ok=True)
        self.save()

    def more(self):
        """Recordings of other cameras that are here, but not in the list."""
        have = {i.get('more') for i in self.items}
        return [{'n': n, 'name': self.word(name)} for n, (name, _) in enumerate(ms.MORE) if n not in have]

    def add_more(self, n):
        if n not in {m['n'] for m in self.more()}:
            raise Stop('没有这个声音。', 'There is no such sound.')
        self.room()
        self.items.append({'id': f'more-{n}', 'name': ms.MORE[n][0], 'more': n, 'speaker': True})
        self.save()

    def room(self):
        if len(self.items) >= ms.SOUNDS:
            raise Stop(f'最多 {ms.SOUNDS} 个声音，先删掉一个。', f'There is room for {ms.SOUNDS} sounds. Remove one first.')

    def bring_back(self):
        """The built-in ones that were removed."""
        have = {i.get('own') for i in self.items}
        for n, (name, *_) in enumerate(ms.OWN):
            if n not in have and len(self.items) < ms.SOUNDS:
                self.items.append({'id': f'own-{n}', 'name': name, 'own': n, 'speaker': True})
        self.save()
