"""The LUTs on the PC: files in one folder, a subfolder for each series, and what a film pack said about them.

A film pack is a ZIP with LUT files and, at its top, gate-pack.json: the form of the app GATE (names, drawers, authors, licences).
Any other ZIP goes by its folders. Everything that comes from a ZIP is treated as if a stranger had sent it.
"""
import base64
import calendar
from datetime import datetime
import hashlib
import json
import os
import re
import shutil
import struct
import time
import zipfile
import zlib
from pathlib import Path, PurePosixPath

import numpy as np

import lut_box
import lut_tone
import make_luts
from card import Stop

EXT = {'.cube', '.cub', '.vlt', '.3dl'}
SHEET = 'gate-pack.json'
MOST, GROUPS = 128, 16                               # what the camera has room for; before Gate 1.2 it was 96, see card.room
MOST_FILES, ONE, ALL = 320, 48 << 20, 448 << 20      # in one ZIP, as in the app

# what make_luts.py calls a curve -> what the app calls it
SPACE = {'vlog': 'V_LOG', 'flog': 'F_LOG', 'flog2': 'F_LOG2', 'slog3': 'S_LOG3_CINE', 'clog3': 'C_LOG3', 'logc3': 'LOG_C3_AWG3', '709': 'AUTO'}
KIND = {**{v: k for k, v in SPACE.items() if k != '709'}, 'F_LOG2_C': 'flog2', 'S_LOG3': 'slog3', 'SRGB': '709', 'BT709': '709', 'GAMMA_24': '709'}
OTHER = {'N_LOG', 'L_LOG', 'D_LOG', 'C_LOG2', 'LOG_C4_AWG4', 'LOG3_G10', 'ACES_CCT', 'ACES_CG', 'LINEAR_709', 'DISPLAY_P3'}      # the app knows them, make_luts.py does not
UNFIT = 'other'


def line(text, most):
    """One line as a person may read it: no control or direction signs, not too long."""
    return ' '.join(re.sub(r'[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]', ' ', str(text or '')).split())[:most].strip()


def file_name(text):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', line(text, 60)).strip(' .')


class Archive:
    """A ZIP that nobody has looked at yet: names, sizes and the number of files are checked, nothing is unpacked to disk."""

    def __init__(self, path):
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
            raise Stop('打不开这个文件，它不是完整的 ZIP。', 'This file cannot be opened: it is not a complete ZIP.') from None
        self.files = {}
        members = self.zip.infolist()
        bad = len(members) > 1024
        for i in members:
            parts = i.filename.removesuffix('/').split('/')
            bad |= i.filename.startswith('/') or '\\' in i.filename or ':' in i.filename or any(p in ('', '.', '..') for p in parts) or i.filename in self.files or bool(i.flag_bits & 1)
            if not i.is_dir():
                self.files[i.filename] = i
        if bad:
            self.close()
            raise Stop('这个压缩包里有不对劲的路径、重名或加密的文件，没有打开。', 'This archive has strange paths, doubled names or encrypted files in it. It was not opened.')

    def close(self):
        self.zip.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def read(self, name, most):
        size = self.files[name].file_size
        if size > most:
            raise Stop(f'{PurePosixPath(name).name} 太大了。', f'{PurePosixPath(name).name} is too large.')
        try:
            with self.zip.open(name) as f:
                d = f.read(size + 1)
                if len(d) == size and not f.read(1):     # reading to the end also checks the CRC
                    return d
        except (zipfile.BadZipFile, zlib.error, EOFError, OSError, RuntimeError, NotImplementedError, ValueError):
            pass
        raise Stop('这个压缩包坏了，请重新下载或让对方重新发一次。', 'This archive is damaged. Please get it again.')

    def luts(self):
        return [n for n in self.files if PurePosixPath(n).suffix.lower() in EXT and not n.startswith('__MACOSX/') and not PurePosixPath(n).name.startswith('.')]

    def sheet(self):
        """gate-pack.json, at the top or one folder down: {path of a LUT: what is said about it}, and the pack itself."""
        at = sorted((n for n in self.files if PurePosixPath(n).name == SHEET and n.count('/') <= 1), key=len)
        if not at:
            return None, {}
        try:
            d = json.loads(self.read(at[0], 1 << 20).decode('utf-8-sig'))
            if d.get('form') != 1:
                raise Stop('这个胶片包要用更新版本的工具箱打开。', 'This film pack needs a newer toolbox.')
            folder, credits = at[0].removesuffix(SHEET), {}
            for c in d.get('credits') or []:
                credits[str(c.get('key'))] = {k: line(c.get(k), n) for k, n in (('who', 200), ('licence', 60), ('link', 200))}
            films = {}
            for f in (d.get('films') or [])[:MOST_FILES]:
                films[folder + str(f.get('file'))] = {
                    **{k: line(f.get(k), n) for k, n in (('title', 40), ('drawer', 12), ('about', 60), ('after', 60), ('input', 20), ('output', 20))},
                    **{k: float(f[k]) for k in ('strength', 'ev') if isinstance(f.get(k), (int, float))}, 'protect': f.get('protect') is True, 'credit': credits.get(str(f.get('credit')))}
            return {'id': line(d.get('id'), 60), 'name': line(d.get('name'), 40), 'shareable': d.get('shareable') is True}, films
        except (ValueError, AttributeError, TypeError):
            raise Stop('胶片包的清单读不出来。', 'The list of this film pack cannot be read.') from None


def in_camera(title, about):
    """The name a film gets in the camera. It has no Cyrillic letters for certain: then the word that the description gives in “ ”."""
    if re.search(r'[^\x20-\x7e\u00a0-\u00ff\u2010-\u2030\u3000-\u30ff\u3400-\u9fff\uff00-\uffef]', title):
        m = re.search('“([^”]{1,12})”', about)
        return m[1] if m else title
    return title


class Shelf:
    def __init__(self, folder, data):
        """folder: a function, the user may have chosen another one."""
        self.folder, self.data, self.file, self.boxes = folder, data, data / 'films.json', data / 'boxes'
        self.boxes.mkdir(parents=True, exist_ok=True)
        self.sums, self.looks, self.kinds, self.places, self.box_cache = {}, {}, {}, {}, {}
        self.kept = make_luts.Kept(data / 'cache')
        try:
            self.films = json.loads(self.file.read_text('utf8'))
            assert isinstance(self.films, dict)
        except (OSError, ValueError, AssertionError):
            self.films = {}

    def paths(self):
        root = self.folder()
        return sorted((p for p in root.rglob('*') if p.suffix.lower() in EXT and p.is_file()), key=lambda p: [x.lower() for x in p.relative_to(root).parts])

    def path(self, text):
        root = self.folder().resolve()
        p = (root / str(text)).resolve()
        if root not in p.parents:
            raise Stop('这个文件不在 LUT 文件夹里。', 'This file is not in the LUT folder.')
        return p

    def sha(self, p):
        s = p.stat()
        key = (str(p), s.st_mtime_ns, s.st_size)
        if key not in self.sums:
            self.sums[key] = hashlib.sha256(p.read_bytes()).hexdigest()
        return self.sums[key]

    def about(self, p):
        """What the pack it came from says about a file, or None."""
        return self.films.get(self.sha(p)) if self.films else None

    def kind(self, p):
        """The curve a LUT is made for: what its pack says, else what the file and its name say. UNFIT: none that the camera can use."""
        key = (str(p), self.sha(p))
        if key not in self.kinds:
            self.kinds[key] = (self.about(p) or {}).get('kind') or make_luts.detect_kind(p, make_luts.tags(p), None)
        return self.kinds[key]

    def look(self, p):
        """The colours of its can, once its table has been worked out."""
        sha = self.sha(p)
        if sha not in self.looks:
            kind = self.kind(p)
            bases = make_luts.variants(kind)
            place = self.places.get((sha, kind)) or self.places.setdefault((sha, kind), [self.kept.place(p, b) for b in (bases[:1], bases)])
            t = self.kept.get(p, bases) if any(x.is_file() for x in place) else [None]
            if not t[0]:
                return {}
            self.looks[sha] = colours(struct.unpack('<4H', lut_tone.record(t[0])))
        return self.looks[sha]

    def box_file(self, p, big=False):
        return self.boxes / f"{self.sha(p)}{'.big' if big else '.box'}"

    def box_uri(self, p):
        bp = self.box_file(p)
        if not bp.is_file() or bp.stat().st_size != lut_box.REC:
            return ''
        s = bp.stat()
        key = (str(bp), s.st_mtime_ns)
        if key not in self.box_cache:
            try:
                self.box_cache[key] = box_data_uri(bp.read_bytes())
            except ValueError:
                return ''
        return self.box_cache[key]

    def set_box(self, text, rgb_bytes):
        """96x128 raw RGB bytes -> the two covers of a LUT, 96x128 and 48x64, sixteen colours each; empty: away with them."""
        p = self.path(text)
        small, big = self.box_file(p), self.box_file(p, True)
        if not rgb_bytes:
            small.unlink(missing_ok=True)
            big.unlink(missing_ok=True)
            return False
        w, h, _ = lut_box.BIG
        if len(rgb_bytes) != w * h * 3:
            raise Stop('盒面图尺寸不对，请重新选一张图片。', 'The cover image size is invalid. Please choose another image.')
        arr = np.frombuffer(rgb_bytes, np.uint8).reshape(h, w, 3)
        half = arr.reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3)).round().astype(np.uint8)
        small.parent.mkdir(parents=True, exist_ok=True)
        big.write_bytes(lut_box.encode_rgb(arr, vintage=True))
        small.write_bytes(lut_box.encode_rgb(half, vintage=True))
        return True

    def newest_box(self):
        return max((p.stat().st_mtime for p in self.boxes.glob('*.b[oi][xg]') if p.is_file()), default=0)

    def list(self):
        root, groups = self.folder(), {}
        for p in self.paths():
            r, a, b = p.relative_to(root), self.about(p), self.box_uri(p)
            groups.setdefault(r.parts[0] if len(r.parts) > 1 else '', []).append(
                {'file': r.as_posix(), 'name': re.sub(r'^\d+\s*[-_. ]\s*', '', p.stem), 'private': bool(a) and not a.get('shareable'),
                 **({'box': b} if b else {}), **({'unfit': True} if self.kind(p) == UNFIT else self.look(p))})
        return {'folder': str(root), 'groups': [{'name': k, 'luts': v} for k, v in groups.items()], 'count': sum(map(len, groups.values()))}

    def add(self, name, group, body):
        name, group = file_name(name), file_name(group)
        if Path(name).suffix.lower() not in EXT:
            raise Stop(f'不认识 {name}。支持 .cube、.vlt、.3dl。', f'{name} is not supported. Use .cube, .vlt or .3dl.')
        to = self.path(f'{group}/{name}' if group else name)
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(body)
        return to

    def add_zip(self, source, name='', word=str):
        """(added, there already). A film that is on the shelf is not put there twice. word: what a series or a LUT is called here."""
        with Archive(source) as z:
            pack, films = z.sheet()
            luts = z.luts()
            if not luts:
                raise Stop('这个压缩包里没有 LUT。', 'There is no LUT in this archive.')
            if len(luts) > MOST_FILES or sum(z.files[n].file_size for n in luts) > ALL:
                raise Stop('这个压缩包里的 LUT 太多了。', 'There are too many LUTs in this archive.')
            have, added, there, own = {self.sha(p) for p in self.paths()}, 0, 0, 'gate-firmware.json' in z.files
            for n in luts:
                d, at = z.read(n, ONE), PurePosixPath(n)
                sha = hashlib.sha256(d).hexdigest()
                f = films.get(n)
                if f and pack:
                    kind = UNFIT if f['input'] in OTHER else KIND.get(f['input']) or make_luts.detect_kind(at, make_luts.tags_in(d), None)      # by its first name: it may get another one here
                    self.films[sha] = {**f, 'kind': kind, 'shareable': pack['shareable'], 'pack': pack['name']}
                for ext, kind in (('.box', lut_box.SMALL), ('.big', lut_box.BIG)):
                    side, size, bp = str(at.with_suffix(ext)), lut_box.rec_size(kind), self.boxes / f'{sha}{ext}'
                    if side in z.files and z.files[side].file_size == size and not bp.is_file():
                        raw_box = z.read(side, size)
                        try:
                            lut_box.decode_rgb(raw_box)
                            bp.write_bytes(raw_box)
                        except ValueError:
                            pass
                if sha in have:
                    there += 1
                    continue
                have.add(sha)
                title = file_name(in_camera(f['title'], f['about'])) if f and not own else ''        # one of our packages: named for the camera already
                group = file_name(f['drawer'] if f and not own else at.parent.name if len(at.parts) > 1 else Path(name).stem) or '我的 LUT'
                group, stem, k = word(group), word(title or file_name(at.stem) or 'LUT'), 2
                to = self.path(f'{group}/{stem}{at.suffix.lower()}')
                while to.exists():
                    to, k = self.path(f'{group}/{stem} {k}{at.suffix.lower()}'), k + 1
                to.parent.mkdir(parents=True, exist_ok=True)
                to.write_bytes(d)
                added += 1
        self.kinds.clear()
        self.save()
        return added, there

    def save(self):
        tmp = self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.films, ensure_ascii=False, indent=1), 'utf8')
        tmp.replace(self.file)

    def remove(self, text):
        """A file or a whole series. Nothing is deleted: it goes to data/removed."""
        p, root = self.path(text), self.folder().resolve()
        for f in [p] if p.is_file() else [q for q in self.paths() if q.resolve().parent == p] if p.is_dir() else []:
            if f.suffix.lower() not in EXT:
                continue
            aside = self.data / 'removed'
            aside.mkdir(exist_ok=True)
            to, k = aside / f'{int(time.time())}-{f.name}', 2
            while to.exists():
                to, k = aside / f'{int(time.time())}-{k}-{f.name}', k + 1
            shutil.move(str(f), str(to))
            if f.parent.resolve() != root and not any(f.parent.iterdir()):
                f.parent.rmdir()


def label(raw):
    """A name of 20 bytes, zero-terminated."""
    text = raw.split(b'\0')[0].decode('utf8')        # UnicodeDecodeError is a ValueError
    if b'\0' not in raw or not text or text != line(text, 20):
        raise ValueError('name')
    return text


def colours(x):
    """The eight bytes that lut_tone.py writes for a LUT."""
    return {'bands': ['#%02x%02x%02x' % ((c >> 11) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31) for c in x[:3]], 'code': x[3] & 255 if x[3] & 0x8000 else None}


def box_data_uri(rec):
    return 'data:image/png;base64,' + base64.b64encode(lut_box.to_png(rec, scale=1)).decode('ascii')


def parse_raw(d):
    """Losslessly parse MYLUTS.BIN (v1 or v2) into raw entries so LUTs can be inspected, removed, or merged
    without needing the original .cube files on the PC."""
    try:
        magic, version, n, g, _, start = struct.unpack_from('<4s4HI', d)
    except struct.error:
        raise ValueError('head') from None
    if magic != b'NMLT' or version not in (1, 2) or not 1 <= n <= MOST or not 1 <= g <= GROUPS or start != 16 + 20 * g + 32 * n or len(d) < start:
        raise ValueError('head')
    tail = len(d) - 8 * n - 8
    toned = tail >= start and d[-8:] == b'GTON' + struct.pack('<I', n)
    end = tail if toned else len(d)
    end, box_recs = lut_box.parse_block(d, end, n)
    end, big_recs = lut_box.parse_block(d, end, n, lut_box.BIG)
    if end < start:
        raise ValueError('box')
    groups, out = [label(d[16 + 20 * i:36 + 20 * i]) for i in range(g)], []
    for i in range(n):
        at = 16 + 20 * g + 32 * i
        group, flags, tab, hi = struct.unpack_from('<2BHI', d, at + 20)
        need = 1 + (flags & 1)
        a, b = start + 2188 * tab, start + 2188 * (tab + need)
        if group >= g or flags > 7 or b > end or max(d[a:b]) > 63:
            raise ValueError('table')
        hi_tables = []
        if flags & 4:
            if version != 2 or hi < b or hi + need * 14740 > end:
                raise ValueError('fine table')
            for k in range(need):
                hi_tables.append(d[hi + k * 14740:hi + (k + 1) * 14740])
        tables = [d[start + 2188 * (tab + k):start + 2188 * (tab + k + 1)] for k in range(need)]
        tone_raw = d[tail + 8 * i:tail + 8 * (i + 1)] if toned else None
        x = struct.unpack('<4H', tone_raw) if tone_raw else None
        out.append({
            'name': label(d[at:at + 20]), 'group': groups[group], 'flags': flags,
            'tables': tables, 'hi17': hi_tables, 'tone': tone_raw, 'box': box_recs[i], 'big': big_recs[i],
            **(colours(x) if x else {'bands': [], 'code': None}),
            **({'boxUri': box_data_uri(box_recs[i])} if box_recs[i] else {}),
        })
    return out


def fingerprint(d):
    """What is in a MYLUTS.BIN, whatever the order: names, tables and boxes."""
    one = [hashlib.sha256(repr([x[k] for k in ('group', 'name', 'flags', 'tables', 'tone', 'box', 'big')]).encode('utf8')).digest() for x in parse_raw(d)]
    return hashlib.sha256(b''.join(sorted(one))).hexdigest()


def build_raw(entries):
    """Repack parsed MYLUTS.BIN entries losslessly back into a verified camera-ready MYLUTS.BIN."""
    if not entries:
        return b''
    if len(entries) > MOST:
        raise Stop(f'SD 卡上的 LUT 最多放 {MOST} 个，当前会达到 {len(entries)} 个。请先移出一些。',
                   f'The camera holds at most {MOST} LUTs; this would be {len(entries)}. Remove some first.')
    groups, gmap = [], {}
    for e in entries:
        g = e['group']
        if g not in gmap:
            gmap[g] = len(groups)
            groups.append(g)
    if len(groups) > GROUPS:
        raise Stop(f'SD 卡上的 LUT 最多放 {GROUPS} 个系列，当前会达到 {len(groups)} 个。请先移出一组。',
                   f'The camera holds at most {GROUPS} series; this would be {len(groups)}. Remove one first.')
    has_hi17 = any(e['flags'] & 4 and e['hi17'] for e in entries)
    ver = 2 if has_hi17 else 1
    start = 16 + 20 * len(groups) + 32 * len(entries)
    tab_blobs = []
    tab_offsets = []
    for e in entries:
        tab_offsets.append(len(tab_blobs))
        tab_blobs.extend(e['tables'])
    hi_base = start + 2188 * len(tab_blobs)
    hi_blobs, hi_offsets = [], []
    cur_hi = hi_base
    for e in entries:
        if e['flags'] & 4 and e['hi17']:
            hi_offsets.append(cur_hi)
            for h in e['hi17']:
                hi_blobs.append(h)
                cur_hi += len(h)
        else:
            hi_offsets.append(0)
    out = bytearray(struct.pack('<4s4HI', b'NMLT', ver, len(entries), len(groups), 1 if has_hi17 else 0, start))
    for g in groups:
        raw_g = g.encode('utf8')[:19]
        out += raw_g + b'\0' * (20 - len(raw_g))
    for i, e in enumerate(entries):
        raw_n = e['name'].encode('utf8')[:19]
        fl = e['flags'] if (e['flags'] & 4 and e['hi17']) else (e['flags'] & ~4)
        out += raw_n + b'\0' * (20 - len(raw_n))
        out += struct.pack('<2BHII', gmap[e['group']], fl, tab_offsets[i], hi_offsets[i], 0)
    for tb in tab_blobs:
        out += tb
    for hb in hi_blobs:
        out += hb
    out += lut_box.blocks([e.get('box') for e in entries], [e.get('big') for e in entries])
    tones = [e['tone'] if e.get('tone') else lut_tone.record(e['tables'][0]) for e in entries]
    out += b''.join(tones) + b'GTON' + struct.pack('<I', len(entries))
    raw = bytes(out)
    parse(raw)                                       # self-verify every offset and table bound before touching the SD card
    return raw


def parse(d):
    """MYLUTS.BIN -> [{name, group, bands, code, box?}], with measured colours and optional GBOX covers."""
    return [{k: v for k, v in (('name', e['name']), ('group', e['group']), ('bands', e['bands']), ('code', e['code']),
                               ('box', e.get('boxUri'))) if v is not None} for e in parse_raw(d)]


def packed(path):
    try:
        return parse(path.read_bytes())
    except (OSError, ValueError):
        return []


DIRECT_EXT = {'.cub', '.vlt', '.gx3'}

BUILTIN = [        # the series of Gate that hold films of the firmware (SERIES in gate_g100d.inc), in the order of their bits, and how many
    ('LUMIX', 'LUMIX', 6), ('柯达', 'Kodak', 8), ('富士胶卷', 'Fuji Film', 8), ('富士直出', 'Fuji X', 4),
    ('小众胶卷', 'Rare Film', 5), ('拍立得', 'Instant', 3), ('黑白', 'Black & White', 5), ('电影', 'Cinema', 8),
]
BUILTIN_SHELVES = [{'mask': 1 << i, 'zh': zh, 'en': en, 'count': n} for i, (zh, en, n) in enumerate(BUILTIN)]
ALL_SERIES = (1 << len(BUILTIN)) - 1
CFG_HEAD = '# NOVA settings v2: written by NOVA automatically. One key per line; unknown keys are ignored; reset from the NOVA menu.\n'


def _cfg_fnv(data):
    h = 0x811c9dc5
    for b in data:
        h = ((h ^ b) * 0x01000193) & 0xffffffff
    return h


def _cfg_valid_bytes(raw):
    if not raw.startswith(b'# NOVA settings v2:') or b'\0' in raw or len(raw) < 38:
        return False
    if not raw.endswith(b'\nend\n') or raw[-19:-13] != b'\n#fnv=':
        return False
    try:
        want = int(raw[-13:-5].decode('ascii'), 16)
    except ValueError:
        return False
    return _cfg_fnv(raw[:-18]) == want


def read_card_builtin_mask(root):
    """Read `films=<0..255>` from SD:\\NOVA.CFG: which series show the films of the firmware (all, when nothing is said)."""
    root = Path(root)
    for fn in ('NOVA.CFG', 'NOVA.NEW'):
        p = root / fn
        if not p.is_file():
            continue
        try:
            raw = p.read_bytes()
        except OSError:
            continue
        if not _cfg_valid_bytes(raw):
            continue
        m = re.search(rb'^films=(\d+)\r?$', raw, re.M)
        if m and int(m[1]) <= ALL_SERIES:
            return int(m[1])
        m = re.search(rb'^builtin=(\d+)\r?$', raw, re.M)          # up to Gate 1.2: seven kinds of film, 16 = LUMIX
        return {0: 0, 16: 1}.get(int(m[1]), ALL_SERIES) if m else ALL_SERIES
    return ALL_SERIES


def write_card_builtin_mask(root, mask):
    """Update `films=<mask>` in SD:\\NOVA.CFG & NOVA.NEW with a valid FNV-1a checksum, keeping all other settings."""
    root = Path(root)
    mask = int(mask) & ALL_SERIES
    body = None
    for fn in ('NOVA.CFG', 'NOVA.NEW'):
        p = root / fn
        if p.is_file():
            try:
                raw = p.read_bytes()
                if _cfg_valid_bytes(raw):
                    body = raw[:-18].decode('utf8', 'surrogateescape')
                    break
            except OSError:
                pass
    if body is None:
        body = CFG_HEAD + f'lang=0\nopen_combo=1\nfilms={mask}\n'
    else:
        body = re.sub(r'^(films|builtin)=\d+\r?\n?', '', body, flags=re.M)
        body += ('' if body.endswith('\n') else '\n') + f'films={mask}\n'
    prefix = body.encode('utf8', 'surrogateescape')
    h = _cfg_fnv(prefix)
    full = prefix + f'#fnv={h:08X}\nend\n'.encode('ascii')
    assert _cfg_valid_bytes(full), 'NOVA.CFG checksum self-check failed'
    for fn in ('NOVA.NEW', 'NOVA.CFG'):
        tmp = root / f'{fn}.gatetmp'
        tmp.write_bytes(full)
        tmp.replace(root / fn)
    return mask


def _direct_title(path):
    try:
        head = path.read_bytes()[:512].decode('utf-8-sig', 'ignore')
        m = re.search(r'^\s*TITLE\s+"([^"]{1,32})"', head, re.M)
        if m:
            return line(m[1], 30)
    except OSError:
        pass
    return path.stem


def card_direct_luts(root):
    """Scan standalone direct-read .CUB / .VLT / .GX3 files in SD root and SD:\\LUTS\\."""
    root = Path(root)
    out = []
    for folder, prefix in ((root, ''), (root / 'LUTS', 'LUTS/')):
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir(), key=lambda x: x.name.lower()):
            if p.is_file() and p.suffix.lower() in DIRECT_EXT:
                try:
                    sz = p.stat().st_size
                except OSError:
                    continue
                out.append({'rel': prefix + p.name, 'file': p.name, 'name': _direct_title(p), 'ext': p.suffix.upper(), 'size': sz})
    return out


def card_inventory(root):
    """Everything LUT- and film-related currently on a camera SD card: MYLUTS.BIN + standalone direct-read LUTs + NOVALUTS.BIN + built-in shelf mask."""
    root = Path(root)
    pack_path = root / 'MYLUTS.BIN'
    groups, ordered, count, pack_err = {}, [], 0, False
    if pack_path.is_file():
        try:
            items = parse(pack_path.read_bytes())
            count = len(items)
            for idx, it in enumerate(items):
                g = it['group']
                if g not in groups:
                    groups[g] = []
                    ordered.append(g)
                groups[g].append({**it, 'index': idx})
        except (OSError, ValueError):
            pack_err = True
    bmask = read_card_builtin_mask(root)
    enabled_rolls = sum(s['count'] for s in BUILTIN_SHELVES if bmask & s['mask'])
    return {
        'root': str(root),
        'hasPack': pack_path.is_file(),
        'packSize': pack_path.stat().st_size if pack_path.is_file() else 0,
        'packError': pack_err,
        'hasNovaluts': (root / 'NOVALUTS.BIN').is_file(),
        'builtInCount': enabled_rolls,
        'builtinMask': bmask,
        'builtinShelves': BUILTIN_SHELVES,
        'groups': [{'name': g, 'luts': groups[g]} for g in ordered],
        'count': count,
        'groupCount': len(ordered),
        'direct': card_direct_luts(root),
        'shots': card_shots_summary(root),
        'most': MOST,
        'mostGroups': GROUPS,
    }


# ---- Scheme A: read camera SD:\GATE_LOG.TXT, match DCIM photos by EXIF DateTimeOriginal, export tagged copies ----

def _naive_ts_sec(text):
    """Parse 'YYYY-MM-DD HH:MM:SS' or EXIF 'YYYY:MM:DD HH:MM:SS' into naive wall-clock epoch seconds."""
    m = re.match(r'^(\d{4})[-:](\d{2})[-:](\d{2})[ T](\d{2}):(\d{2}):(\d{2})', str(text or '').strip())
    if not m:
        return None
    y, mo, d, h, mi, s = (int(x) for x in m.groups())
    if not (1970 <= y <= 2099 and 1 <= mo <= 12 and 1 <= d <= 31 and h < 24 and mi < 60 and s < 60):
        return None
    return int(calendar.timegm((y, mo, d, h, mi, s, 0, 0, 0)))


def parse_gate_log(root):
    """Parse SD:\\GATE_LOG.TXT lines: YYYY-MM-DD HH:MM:SS,shutter_count,group,name,strength."""
    p = Path(root) / 'GATE_LOG.TXT'
    if not p.is_file():
        return []
    out = []
    try:
        text = p.read_text('utf8', errors='replace')
    except OSError:
        return []
    for raw_line in text.splitlines():
        s = raw_line.strip()
        if not s or s.startswith('#'):
            continue
        parts = s.split(',')
        if len(parts) < 5:
            continue
        ts_str = parts[0].strip()
        sec = _naive_ts_sec(ts_str)
        if sec is None:
            continue
        try:
            shot = int(parts[1].strip())
        except ValueError:
            shot = 0
        try:
            strength = max(0, min(100, int(parts[-1].strip())))
        except ValueError:
            strength = 100
        grp = line(parts[2], 30)
        name = line(','.join(parts[3:-1]), 40)
        if not name:
            continue
        out.append({'ts': ts_str, 'sec': sec, 'shot': shot, 'group': grp, 'name': name, 'strength': strength})
    return out


def _read_exif_datetime_from_bytes(head):
    """Pure-Python EXIF DateTimeOriginal (0x9003 / 0x9004 / 0x0132) parser from JPEG header bytes."""
    if len(head) < 16 or head[:2] != b'\xff\xd8':
        return None
    pos = 2
    n = len(head)
    while pos + 4 <= n:
        if head[pos] != 0xFF:
            break
        while pos < n and head[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = head[pos]
        pos += 1
        if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xDA or pos + 2 > n:
            break
        seg_len = struct.unpack_from('>H', head, pos)[0]
        if seg_len < 2 or pos + seg_len > n:
            break
        seg = head[pos + 2:pos + seg_len]
        pos += seg_len
        if marker != 0xE1 or not seg.startswith(b'Exif\x00\x00') or len(seg) < 14:
            continue
        tiff = seg[6:]
        endian = '<' if tiff[:2] == b'II' else ('>' if tiff[:2] == b'MM' else '')
        if not endian or struct.unpack_from(endian + 'H', tiff, 2)[0] != 42:
            continue
        ifd0 = struct.unpack_from(endian + 'I', tiff, 4)[0]

        def read_ifd(off):
            tags = {}
            if off + 2 > len(tiff):
                return tags
            cnt = struct.unpack_from(endian + 'H', tiff, off)[0]
            for i in range(cnt):
                e = off + 2 + 12 * i
                if e + 12 > len(tiff):
                    break
                tag, typ, num, val = struct.unpack_from(endian + 'HHII', tiff, e)
                if typ == 2 and 1 <= num <= 64:      # ASCII string
                    raw = tiff[e + 8:e + 8 + num] if num <= 4 else tiff[val:val + num]
                    tags[tag] = raw.split(b'\x00', 1)[0].decode('ascii', 'ignore')
                elif typ == 4 and num == 1:          # LONG pointer
                    tags[tag] = val
            return tags

        t0 = read_ifd(ifd0)
        exif_off = t0.get(0x8769)
        te = read_ifd(exif_off) if isinstance(exif_off, int) else {}
        for cand in (te.get(0x9003), te.get(0x9004), t0.get(0x0132)):
            if isinstance(cand, str):
                sec = _naive_ts_sec(cand)
                if sec is not None:
                    return sec
    return None


def _photo_taken_sec(path):
    """Best camera local timestamp (seconds) for a DCIM photo: EXIF DateTimeOriginal first, then file mtime."""
    if path.suffix.lower() in ('.jpg', '.jpeg'):
        try:
            with path.open('rb') as f:
                sec = _read_exif_datetime_from_bytes(f.read(65536))
            if sec is not None:
                return sec
        except OSError:
            pass
    try:
        dt = datetime.fromtimestamp(path.stat().st_mtime)
        return int(calendar.timegm(dt.timetuple()))
    except OSError:
        return None


def inject_jpeg_gate_comment(data, tag_text):
    """Losslessly insert a standard JPEG COM (0xFFFE) segment after leading APP segments without recompression."""
    if len(data) < 4 or data[:2] != b'\xff\xd8':
        return data
    payload = tag_text.encode('utf8')
    if len(payload) > 65000:
        payload = payload[:65000]
    com_seg = b'\xff\xfe' + struct.pack('>H', len(payload) + 2) + payload
    out = bytearray(b'\xff\xd8')
    pos, n = 2, len(data)
    inserted = False
    while pos < n:
        if data[pos] != 0xFF:
            if not inserted:
                out += com_seg
                inserted = True
            out += data[pos:]
            break
        mpos = pos
        while mpos < n and data[mpos] == 0xFF:
            mpos += 1
        if mpos >= n:
            if not inserted:
                out += com_seg
                inserted = True
            out += data[pos:]
            break
        marker = data[mpos]
        if marker == 0xDA or marker == 0xD9:         # SOS or EOI: insert COM right before image scan data
            if not inserted:
                out += com_seg
                inserted = True
            out += data[pos:]
            break
        if marker in (0xD8, 0x01) or (0xD0 <= marker <= 0xD7):
            out += data[pos:mpos + 1]
            pos = mpos + 1
            continue
        if mpos + 3 > n:
            if not inserted:
                out += com_seg
                inserted = True
            out += data[pos:]
            break
        seg_len = struct.unpack_from('>H', data, mpos + 1)[0]
        seg_end = mpos + 1 + seg_len
        if seg_len < 2 or seg_end > n:
            if not inserted:
                out += com_seg
                inserted = True
            out += data[pos:]
            break
        # Strip any prior GATE_LUT= comment so re-exporting is idempotent
        if marker == 0xFE and data[mpos + 3:seg_end].startswith(b'GATE_LUT='):
            pos = seg_end
            continue
        # Keep leading APP0..APP15 (JFIF/EXIF/ICC) first; insert COM right before the first non-APP segment
        if not inserted and not (0xE0 <= marker <= 0xEF):
            out += com_seg
            inserted = True
        out += data[pos:seg_end]
        pos = seg_end
    if not inserted:
        out += com_seg
    return bytes(out)


def _safe_photo_tag(name):
    s = re.sub(r'[<>:"/\\|?*\[\]\x00-\x1f]', '', line(name, 36)).strip(' .')
    return s or 'LUT'


def _match_card_shot_records(root, tolerance=4):
    """Match SD:\\DCIM photos (.JPG + paired .RW2) against SD:\\GATE_LOG.TXT within +-tolerance seconds."""
    root = Path(root)
    entries = parse_gate_log(root)
    if not entries:
        return entries, []
    dcim = root / 'DCIM'
    if not dcim.is_dir():
        return entries, []
    groups = {}
    for p in dcim.rglob('*'):
        if not p.is_file():
            continue
        ext = p.suffix.lower()
        if ext not in ('.jpg', '.jpeg', '.rw2'):
            continue
        key = (p.parent, p.stem.upper())
        slot = groups.setdefault(key, {'jpg': None, 'rw2': None})
        if ext in ('.jpg', '.jpeg') and slot['jpg'] is None:
            slot['jpg'] = p
        elif ext == '.rw2' and slot['rw2'] is None:
            slot['rw2'] = p
    photos = []
    for slot in groups.values():
        primary = slot['jpg'] or slot['rw2']
        sec = _photo_taken_sec(primary)
        if sec is not None:
            photos.append({'sec': sec, 'jpg': slot['jpg'], 'rw2': slot['rw2'], 'key': primary.name.upper()})
    photos.sort(key=lambda x: (x['sec'], x['key']))
    used = set()
    matched = []
    for ph in photos:
        best_i, best_dt = None, tolerance + 1
        for i, e in enumerate(entries):
            if i in used:
                continue
            dt = abs(ph['sec'] - e['sec'])
            if dt <= tolerance and dt < best_dt:
                best_dt, best_i = dt, i
        if best_i is None:                           # allow burst frames sharing the same second to reuse closest entry
            for i, e in enumerate(entries):
                dt = abs(ph['sec'] - e['sec'])
                if dt <= tolerance and dt < best_dt:
                    best_dt, best_i = dt, i
        if best_i is not None:
            used.add(best_i)
            e = entries[best_i]
            tag = _safe_photo_tag(e['name'])
            exp_jpg = f"{ph['jpg'].stem} [{tag}]{ph['jpg'].suffix}" if ph['jpg'] else ''
            exp_rw2 = f"{ph['rw2'].stem} [{tag}]{ph['rw2'].suffix}" if ph['rw2'] else ''
            matched.append({**ph, 'entry': e, 'export_jpg': exp_jpg, 'export_rw2': exp_rw2})
    return entries, matched


def card_shots_summary(root):
    """Lightweight summary of GATE_LOG.TXT & matched DCIM photos for the Toolbox UI."""
    root = Path(root)
    has_log = (root / 'GATE_LOG.TXT').is_file()
    entries, matched = _match_card_shot_records(root)
    recent = []
    for m in reversed(matched[-5:]):
        e = m['entry']
        recent.append({
            'file': m['jpg'].name if m['jpg'] else m['rw2'].name,
            'exportName': m['export_jpg'] or m['export_rw2'],
            'hasRaw': bool(m['rw2']),
            'ts': e['ts'],
            'group': e['group'],
            'name': e['name'],
            'strength': e['strength'],
        })
    return {'hasLog': has_log, 'logCount': len(entries), 'matchedCount': len(matched), 'recent': recent}


def export_tagged_photos(root, dest_base):
    """Copy matched DCIM photos to PC folder with `[LUT name]` filenames & lossless JPEG COM tag. Never modifies SD:\\DCIM."""
    root, dest_base = Path(root), Path(dest_base)
    _, matched = _match_card_shot_records(root)
    if not matched:
        raise Stop('SD 卡的 DCIM 里没有匹配到带 LUT 记录的照片。用 Gate 胶片拍几张后再试。',
                   'No photos in DCIM matched GATE_LOG.TXT yet. Shoot with a Gate film/LUT first.')
    dest_base.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y-%m-%d_%H%M%S')
    dest, k = dest_base / stamp, 2
    while dest.exists():
        dest, k = dest_base / f'{stamp}_{k}', k + 1
    dest.mkdir(parents=True, exist_ok=True)

    def unique_target(name):
        p, n = dest / name, 2
        while p.exists():
            p, n = dest / f'{Path(name).stem} ({n}){Path(name).suffix}', n + 1
        return p

    n_jpg, n_raw = 0, 0
    for m in matched:
        e = m['entry']
        comment = f"GATE_LUT={e['name']}|{e['strength']}|{e['group']}"
        if m['jpg']:
            out_p = unique_target(m['export_jpg'])
            st = m['jpg'].stat()
            out_p.write_bytes(inject_jpeg_gate_comment(m['jpg'].read_bytes(), comment))
            os.utime(out_p, (st.st_atime, st.st_mtime))
            n_jpg += 1
        if m['rw2']:
            out_r = unique_target(m['export_rw2'])
            shutil.copy2(m['rw2'], out_r)
            n_raw += 1
    log_src = root / 'GATE_LOG.TXT'
    if log_src.is_file():
        shutil.copy2(log_src, dest / 'GATE_LOG.TXT')
    return {'dest': str(dest), 'photos': n_jpg, 'raws': n_raw, 'total': n_jpg + n_raw}
