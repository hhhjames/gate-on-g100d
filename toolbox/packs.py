"""Packages: Gate, chosen LUTs and shutter sounds in one ZIP that other people can put on the card of their camera.

    SD/                  what goes on the card, also by hand: G100DLDR.BIN, NOVALUTS.BIN, GATESKIN.BIN, MYLUTS.BIN, SHUTTER.SND
    gate-firmware.json   what the package is, with the size and the SHA-256 of every file in SD/; GATESKIN.BIN stands apart,
                         under "more": the toolboxes up to 1.6 do not open a package with a name they do not know
    LUT/<series>/        the LUT files themselves, if the maker wants them in it
    gate-pack.json       the same films in the form of the app GATE: its film library opens this ZIP as it is
    说明.txt, 许可/       how to install it, licences

A package may come from anybody. Its firmware is never put on a card: that is always the one of this toolbox. Its LUTs and
sounds are only data, and every length and place in them is checked before the camera may read them.
"""
import hashlib
import json
import re
import secrets
import shutil
import time
import zipfile
from pathlib import Path, PurePosixPath

import card
import luts
import sounds
from card import Stop
from luts import Archive, line

SHEET = 'gate-firmware.json'
CAMERA = 'DC-G100D V1.5'
LIMIT = {'G100DLDR.BIN': 448 << 10, 'NOVALUTS.BIN': 4 << 20, 'GATESKIN.BIN': 1 << 20, 'MYLUTS.BIN': 4 << 20, 'SHUTTER.SND': 8 * 0x7800 + 1024}
MOST = 128 << 20                                     # a package; the app takes no larger one either


class Pack:
    """A package that has been read and found in order."""

    def __init__(self, path):
        self.path = Path(path)
        with Archive(path) as z:
            if SHEET not in z.files and z.luts():
                raise Stop('这是胶片包，不是固件包。请到“LUT”页里添加。', 'This is a film pack, not a package. Please add it on the LUT page.')
            if SHEET not in z.files:
                raise Stop('这不是 Gate 固件包。', 'This is not a Gate package.')
            try:
                d = json.loads(z.read(SHEET, 64 << 10).decode('utf-8-sig'))
                form, camera, files = d['form'], d['camera'], {**dict(d['files']), **dict(d.get('more') or {})}
            except (ValueError, KeyError, TypeError):
                raise Stop('固件包的清单读不出来。', 'The list of this package cannot be read.') from None
            if form != 1:
                raise Stop('这个包要用更新版本的工具箱打开。', 'This package needs a newer toolbox.')
            if camera != CAMERA:
                raise Stop(f'这个包是给 {line(camera, 30)} 做的，不能用在 DC-G100D V1.5 上。', f'This package was made for {line(camera, 30)}, not for the DC-G100D V1.5.')
            self.data = {}
            for name, want in files.items():
                if name not in LIMIT or f'SD/{name}' not in z.files or not isinstance(want, dict):
                    raise Stop('固件包里的文件和清单对不上，没有打开。', 'The files of this package do not match its list. It was not opened.')
                b = z.read(f'SD/{name}', LIMIT[name])
                if hashlib.sha256(b).hexdigest() != want.get('sha256'):
                    raise Stop(f'{name} 和清单对不上，包可能坏了或被改过，没有打开。', f'{name} does not match the list: the package is damaged or was changed. It was not opened.')
                self.data[name] = b
            try:
                self.luts = luts.parse(self.data['MYLUTS.BIN']) if 'MYLUTS.BIN' in self.data else []
                self.sounds = sounds.check(self.data['SHUTTER.SND']) if 'SHUTTER.SND' in self.data else []
            except ValueError:
                raise Stop('包里的 LUT 或快门声格式不对，相机读了可能出错，没有打开。', 'The LUTs or sounds in this package are malformed. It was not opened.') from None
            if not self.luts and not self.sounds:
                raise Stop('这个包里没有 LUT，也没有快门声。', 'There are no LUTs and no sounds in this package.')
            self.files = len(z.luts())
        text = lambda k, n: line(d.get(k), n)
        self.name, self.author, self.note, self.made = text('name', 30) or 'Gate', text('author', 30), text('note', 80), text('made', 10)
        self.gate, self.shareable = text('gate', 20), d.get('shareable') is True

    def view(self, firmware, full=True):
        """For the window. firmware: the G100DLDR.BIN of this toolbox."""
        own = self.data.get(card.LOADER)
        r = {'file': self.path.name, 'name': self.name, 'author': self.author, 'note': self.note, 'made': self.made, 'gate': self.gate, 'shareable': self.shareable,
             'same': own is not None and hashlib.sha256(own).hexdigest() == card.sha(firmware), 'size': self.path.stat().st_size, 'files': self.files, 'nLuts': len(self.luts), 'nSounds': len(self.sounds)}
        if full:
            r |= {'luts': self.luts, 'sounds': [{'name': n, 'peaks': sounds.peaks(p[0]), 'ms': round(len(p[0]) / 48)} for n, p in self.sounds]}
        else:
            r['bands'] = [i['bands'] for i in self.luts[:12]]
        return r


class Folder:
    """data/packages: the packages that were made here or opened here."""

    def __init__(self, folder):
        self.dir, self.seen = folder, {}
        folder.mkdir(parents=True, exist_ok=True)

    def path(self, name):
        p = self.dir / str(name)
        if p.parent != self.dir or p.suffix.lower() != '.zip' or not p.is_file():
            raise Stop('找不到这个固件包。', 'This package is not there any more.')
        return p

    def get(self, name):
        p = self.path(name)
        key = (p.name, p.stat().st_mtime_ns, p.stat().st_size)
        if key not in self.seen:
            self.seen[key] = Pack(p)
        return self.seen[key]

    def list(self, firmware):
        out = []
        for p in sorted(self.dir.glob('*.zip'), key=lambda p: -p.stat().st_mtime):
            try:
                out.append(self.get(p.name).view(firmware, False))
            except Stop:
                continue
        return out

    def free(self, stem):
        p, k = self.dir / f'{stem}.zip', 2
        while p.exists():
            p, k = self.dir / f'{stem} {k}.zip', k + 1
        return p

    def open(self, body):
        """A file that was dropped on the window. It is only kept when it is in order."""
        tmp = self.dir / f'opening-{secrets.token_hex(4)}.tmp'
        tmp.write_bytes(body)
        try:
            pack = Pack(tmp)
            sha = card.sha(tmp)
            for p in self.dir.glob('*.zip'):
                if p.stat().st_size == len(body) and card.sha(p) == sha:
                    return p.name
            to = self.free(file_stem(pack.name, pack.gate))
            shutil.move(str(tmp), str(to))
            return to.name
        finally:
            tmp.unlink(missing_ok=True)

    def remove(self, name, aside):
        aside.mkdir(exist_ok=True)
        shutil.move(str(self.path(name)), str(aside / f'{int(time.time())}-{name}'))


def file_stem(name, gate):
    return ' '.join(x for x in (luts.file_name(name) or 'Gate', luts.file_name(gate) or '') if x)


def licences(top):
    """(name in the package, text). In a release they are in licenses/, in the source tree where they belong."""
    out = []
    for name, places in (('Gate-LICENSE.txt', ('port/LICENSE', 'LICENSE', '../licenses/Gate-LICENSE.txt')), ('NOVA-LICENSE.txt', ('core/LICENSE', '../licenses/NOVA-LICENSE.txt')),
                         ('THIRD_PARTY_NOTICES.md', ('port/THIRD_PARTY_NOTICES.md', '../licenses/THIRD_PARTY_NOTICES.md')), ('shutter-sounds.md', ('tools/shutter/CREDITS.md',)),
                         ('GateSkin-Fonts-OFL.txt', ('port/developer/licenses/GateSkin-Fonts-OFL.txt', '../licenses/GateSkin-Fonts-OFL.txt'))):
        p = next((top / x for x in places if (top / x).is_file()), None)
        if not p:
            raise Stop(f'缺少许可文件 {name}，不能制作固件包。', f'The licence {name} is missing; a package cannot be made without it.')
        out.append((name, p.read_bytes()))
    return out


def readme(m, n_luts, n_sounds, with_files, credits):
    share = '里面有不能转给别人的 LUT 或录音，请只自己用。' if not m['shareable'] else '可以原样转给别人，不能出售。'
    text = f'''{m['name']}
{'作者：' + m['author'] if m['author'] else ''}
{m['note']}

给 LUMIX DC-G100D（机身固件 V1.5）用的 Gate 固件包。{m['gate']}，{n_luts} 个 LUT，{n_sounds} 个快门声。{share}

装进相机
1. 相机里已经有 Gate：打开 Gate 工具箱的“固件包”，把这个 ZIP 拖进去，写入 SD 卡。换下来的文件会备份在卡里。
2. 不用工具箱：把 SD 文件夹里的文件拷到 SD 卡根目录。
3. 相机第一次用 Gate：只写卡还不够，先在工具箱里做一次“首次安装”。

{'手机上用' if with_files else ''}
{'把这个 ZIP 存到安卓手机，在“片门 GATE”的胶片库点“导入”，选它，里面的 LUT 就收进胶片库。也可以解压 LUT 文件夹，给别的软件用。' if with_files else ''}

Gate 源码公开、免费使用，不能出售。它是在 NOVA（frxncyyy、SodaPromise）的基础上做的，许可在“许可”文件夹里。
这不是松下的产品。使用风险自负。

A Gate package for the LUMIX DC-G100D with firmware V1.5. Drop this ZIP on the packages page of Gate Toolbox, or copy the files in SD to the root of the card.
A camera that has never run Gate needs the first setup of the toolbox. Free to use, not for sale. Not a Panasonic product. At your own risk.
'''
    if credits:
        text += '\n胶片的作者和许可 / Authors and licences of the films\n' + ''.join(f'- {c["who"]}，{c["licence"]}，{c["link"]}\n' for c in credits)
        text += 'MYLUTS.BIN 里的这些胶片按相机的格式转换过，按同样的许可分享。These films were converted for the camera and are shared under the same licences.\n'
    return re.sub(r'\n{3,}', '\n\n', text)


def film_sheet(m, chosen, shelf):
    """gate-pack.json for the app, and the credits in it. chosen: [(path of the file, its path in the ZIP, series)]"""
    films, credits = [], []
    for p, inside, series in chosen:
        a = shelf.about(p) or {}
        c = a.get('credit')
        if c and c not in credits:
            credits.append(c)
        stem = re.sub(r'^\d+\s*[-_. ]\s*', '', p.stem)
        films.append({k: v for k, v in {
            'file': inside, 'title': line(a.get('title') or stem, 40), 'drawer': line(a.get('drawer') or series or m['name'], 12), 'about': a.get('about'), 'after': a.get('after'),
            'credit': f'c{credits.index(c)}' if c else None, 'input': a.get('input') or luts.SPACE.get(shelf.kind(p), 'AUTO'), 'output': a.get('output') or 'AUTO',
            'strength': a.get('strength', 1.0), 'ev': a.get('ev'), 'protect': a.get('protect') or None}.items() if v not in (None, '')})
    sheet = {'form': 1, 'id': 'gate.g100d.' + hashlib.sha256(f'{m["name"]}\n{m["author"]}'.encode()).hexdigest()[:16], 'name': m['name'], 'note': m['note'] or f'{m["gate"]} 固件包里的 LUT',
             'shareable': m['shareable'], 'credits': [{'key': f'c{i}', **c} for i, c in enumerate(credits)], 'films': films}
    return sheet, credits


def make(to, m, top, firmware, along, my_luts, snd, chosen, shelf, with_files, tick=lambda at, of: None):
    """Writes the package to the path `to`. m: name, author, note, gate, shareable. my_luts, snd: bytes or None."""
    files = {card.LOADER: firmware.read_bytes(), **{p.name: p.read_bytes() for p in along}, **({'MYLUTS.BIN': my_luts} if my_luts else {}), **({'SHUTTER.SND': snd} if snd else {})}
    inside = []
    if my_luts:
        used = set()
        for p, series in chosen:
            stem, k = f'LUT/{luts.file_name(series) or "我的 LUT"}/{luts.file_name(p.stem) or "LUT"}', 2
            name = f'{stem}{p.suffix.lower()}'
            while name.lower() in used:
                name, k = f'{stem} {k}{p.suffix.lower()}', k + 1
            used.add(name.lower())
            inside.append((p, name, series))
    sheet, credits = film_sheet(m, inside, shelf)
    told = {n: {'size': len(d), 'sha256': hashlib.sha256(d).hexdigest()} for n, d in files.items()}
    listed = {'files': {n: x for n, x in told.items() if n != 'GATESKIN.BIN'}, **({'more': {'GATESKIN.BIN': told['GATESKIN.BIN']}} if 'GATESKIN.BIN' in told else {})}
    main = {'form': 1, 'camera': CAMERA, 'made': time.strftime('%Y-%m-%d'), **m, **listed}
    dump = lambda d: json.dumps(d, ensure_ascii=False, indent=1).encode()
    tmp = to.with_suffix('.tmp')
    try:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr(SHEET, dump(main))
            z.writestr('说明.txt', readme(m, len(luts.parse(my_luts)) if my_luts else 0, len(sounds.check(snd)) if snd else 0, with_files and inside, credits).encode('utf-8-sig'))
            for n, d in files.items():
                z.writestr(f'SD/{n}', d)
            for n, d in licences(top):
                z.writestr(f'许可/{n}', d)
            if with_files and inside:
                z.writestr(luts.SHEET, dump(sheet))
                for i, (p, name, _) in enumerate(inside):
                    tick(i, len(inside))
                    z.write(p, name)
                    for big, size in ((False, luts.lut_box.REC), (True, luts.lut_box.REC_BIG)):
                        bp = shelf.box_file(p, big)
                        if bp.is_file() and bp.stat().st_size == size:
                            z.write(bp, str(PurePosixPath(name).with_suffix(bp.suffix)))
        if tmp.stat().st_size > MOST:
            raise Stop('这个包超过 128 MB 了。少选几个 LUT，或者不附上 LUT 原文件。', 'This package is larger than 128 MB. Choose fewer LUTs or leave the LUT files out.')
        Pack(tmp)                                    # what is given away has to pass the same check as what comes in
        tmp.replace(to)
    finally:
        tmp.unlink(missing_ok=True)


def take(pack, shelf, library):
    """The films and sounds of a package go to the user's own. (LUTs added, sounds added, sounds there was no room for)"""
    added = shelf.add_zip(pack.path, pack.name)[0] if pack.files else 0
    have, more, left = {i['name'] for i in library.items}, 0, 0
    for name, (whole, *_) in pack.sounds:
        if name in have:
            continue
        try:
            library.add(name, whole / 32768, False)
            more += 1
        except Stop:
            left += 1
    return added, more, left
