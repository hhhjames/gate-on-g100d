"""The LUTs on the PC: files in one folder, a subfolder for each series, and what a film pack said about them.

A film pack is a ZIP with LUT files and, at its top, gate-pack.json: the form of the app GATE (names, drawers, authors, licences).
Any other ZIP goes by its folders. Everything that comes from a ZIP is treated as if a stranger had sent it.
"""
import base64
import hashlib
import json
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
MOST, GROUPS = 96, 16                                # what the camera has room for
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
            place = self.places.get((sha, kind)) or self.places.setdefault((sha, kind), self.kept.place(p, bases))
            t = self.kept.get(p, bases) if place.is_file() else None
            if not t:
                return {}
            self.looks[sha] = colours(struct.unpack('<4H', lut_tone.record(t[0])))
        return self.looks[sha]

    def box_file(self, p):
        return self.boxes / f'{self.sha(p)}.box'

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
        """Encode 48x64 raw RGB bytes as a 16-color vintage GBOX cover, or clear when empty."""
        p = self.path(text)
        bp = self.box_file(p)
        if not rgb_bytes:
            bp.unlink(missing_ok=True)
            return False
        want = lut_box.W * lut_box.H * 3
        if len(rgb_bytes) != want:
            raise Stop('盒面图尺寸不对，请重新选一张图片。', 'The cover image size is invalid. Please choose another image.')
        arr = np.frombuffer(rgb_bytes, np.uint8).reshape(lut_box.H, lut_box.W, 3)
        rec = lut_box.encode_rgb(arr, vintage=True)
        bp.parent.mkdir(parents=True, exist_ok=True)
        bp.write_bytes(rec)
        return True

    def newest_box(self):
        return max((p.stat().st_mtime for p in self.boxes.glob('*.box') if p.is_file()), default=0)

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

    def add_zip(self, source, name=''):
        """(added, there already). A film that is on the shelf is not put there twice."""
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
                side = str(at.with_suffix('.box'))
                if side in z.files and z.files[side].file_size == lut_box.REC:
                    bp = self.boxes / f'{sha}.box'
                    if not bp.is_file():
                        raw_box = z.read(side, lut_box.REC)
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
                stem, k = title or file_name(at.stem) or 'LUT', 2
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


def parse(d):
    """MYLUTS.BIN -> [{name, group, bands, code, box?}], with measured colours and optional GBOX covers. ValueError unless
    every part of it is inside the file and every number in its range: this is what the camera is going to read."""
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
        if flags & 4 and (version != 2 or hi < b or hi + need * 14740 > end):
            raise ValueError('fine table')
        x = struct.unpack_from('<4H', d, tail + 8 * i) if toned else None
        out.append({'name': label(d[at:at + 20]), 'group': groups[group], **(colours(x) if x else {'bands': [], 'code': None}),
                    **({'box': box_data_uri(box_recs[i])} if box_recs[i] else {})})
    return out


def packed(path):
    try:
        return parse(path.read_bytes())
    except (OSError, ValueError):
        return []
