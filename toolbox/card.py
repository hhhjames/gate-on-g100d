"""The SD card: finding it, copying to it, taking it out. Nothing here talks to the camera."""
import ctypes
import hashlib
import os
import re
import shutil
import string
import sys
from pathlib import Path

LOADER, OFF = 'G100DLDR.BIN', 'G100DLDR.OFF'
BACKUP = 'BACKUP_LDR'
ALONG = ('NOVALUTS.BIN', 'GATESKIN.BIN')             # written with the firmware: the films it has with it, the materials of its menu
LOOKS = (('MYLUTS.BIN', 'MYLUTS_prev.BIN'), ('SHUTTER.SND', 'SHUTTER_prev.SND'))


class Stop(Exception):
    """Something the user has to know: in Chinese and in English."""

    def __init__(self, zh, en):
        super().__init__(zh)
        self.zh, self.en = zh, en


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for part in iter(lambda: f.read(1 << 20), b''):
            h.update(part)
    return h.hexdigest()


def version_of(path):
    """What a G100DLDR.BIN says about itself: ('Gate 0.6', 'V0.913 mod 8')."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    if data[:4] != b'G100':
        return None
    gate = re.search(rb'Gate \d+\.\d+(?:\.\d+)?', data)
    inner = re.search(rb'V0\.\d+(?: mod \d+)?', data)
    text = lambda m: m.group().decode() if m else ''
    return {'name': text(gate) or 'NOVA', 'inner': text(inner), 'size': len(data), 'words': 'en' if b'\0language\0' in data else 'zh'}         # the English edition keeps its language under a key of its own


def drives():
    """Roots that may be a camera card. GATE_CARDS (folders, for tests) is used instead when it is set."""
    if os.environ.get('GATE_CARDS'):
        return [(Path(p), 'TEST', True) for p in os.environ['GATE_CARDS'].split(os.pathsep) if Path(p).is_dir()]
    if sys.platform != 'win32':
        places = [Path('/Volumes'), Path('/media') / os.environ.get('USER', ''), Path('/run/media') / os.environ.get('USER', '')]
        return [(p, p.name, True) for base in places if base.is_dir() for p in base.iterdir() if p.is_dir()]
    k, out = ctypes.windll.kernel32, []
    old = k.SetErrorMode(1)                          # no "insert a disk" window for an empty reader
    try:
        mask, system = k.GetLogicalDrives(), os.environ.get('SystemDrive', 'C:')[0].upper()
        for i, c in enumerate(string.ascii_uppercase):
            kind = k.GetDriveTypeW(f'{c}:\\') if mask >> i & 1 else 0
            if kind not in (2, 3) or c == system:
                continue
            name = ctypes.create_unicode_buffer(261)
            if k.GetVolumeInformationW(f'{c}:\\', name, 261, None, None, None, None, 0):
                out.append((Path(f'{c}:\\'), name.value, kind == 2))
    finally:
        k.SetErrorMode(old)
    return out


def cards():
    """Every card with what is on it. A fixed disk counts only when it looks like a camera card."""
    out = []
    for root, label, removable in drives():
        try:
            camera = (root / 'DCIM').is_dir()
            if not camera and not removable:
                continue
            if not removable and not (root / 'PRIVATE').is_dir() and not (root / LOADER).exists():
                continue
            use = shutil.disk_usage(root)
            names = {p.name.upper() for p in root.iterdir() if p.is_file()}
        except OSError:
            continue
        prev = root / BACKUP / 'G100DLDR_prev.BIN'
        out.append({
            'root': str(root), 'label': label, 'camera': camera, 'free': use.free, 'total': use.total,
            'gate': version_of(root / LOADER), 'paused': version_of(root / OFF) if LOADER not in names and OFF in names else None,
            'previous': version_of(prev) if prev.is_file() else None, 'before': [a for a, b in LOOKS if (root / BACKUP / b).is_file()],
            'updater': 'G100DV15.BIN' in names, 'probe': 'PROBE.TXT' in names, 'sounds': 'SHUTTER.SND' in names, 'luts': 'MYLUTS.BIN' in names,
        })
    return out


def root_of(text):
    """The card the page has named, checked again."""
    for c in cards():
        if c['root'] == text:
            if not c['camera']:
                raise Stop('这张卡里没有 DCIM 文件夹。请先在相机里格式化，拍一张照片，再插回电脑。', 'There is no DCIM folder on this card. Format it in the camera, take a photo, then put it back.')
            return Path(text)
    raise Stop('找不到这张卡，请重新插一下。', 'The card is gone. Please insert it again.')


def copy(src, dst):
    """Written beside the target, read back, then swapped in: a card that is pulled out keeps the old file."""
    want, size, tmp = sha(src), Path(src).stat().st_size, Path(dst).with_name(Path(dst).name + '.gatetmp')
    try:
        if shutil.disk_usage(Path(dst).parent).free < size + (1 << 20):
            raise Stop('卡里空间不够。', 'The card is full.')
        with open(src, 'rb') as r, open(tmp, 'wb') as w:
            shutil.copyfileobj(r, w, 1 << 20)
            w.flush()
            os.fsync(w.fileno())
        if sha(tmp) != want:
            raise Stop(f'{Path(dst).name} 写进去再读出来不一样，这张卡可能坏了。原来的文件没有动。', f'{Path(dst).name} does not read back the same; the card may be damaged. The old file is untouched.')
        os.replace(tmp, dst)
    except PermissionError:
        raise Stop('写不进去。检查 SD 卡侧面的写保护开关。', 'The card cannot be written. Check its write-protect switch.') from None
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return want


def keep(root, src):
    """The loader and the settings that are replaced go into BACKUP_LDR, unless they are the same as the new ones."""
    old, cfg = root / LOADER, root / 'NOVA.CFG'
    if not old.is_file() or sha(old) == sha(src):
        return None
    (root / BACKUP).mkdir(exist_ok=True)
    copy(old, root / BACKUP / 'G100DLDR_prev.BIN')
    if cfg.is_file():
        copy(cfg, root / BACKUP / 'NOVA_prev.CFG')
    return version_of(old)


def keep_look(root, name, src):
    """The LUTs or the sounds that are replaced go into BACKUP_LDR too."""
    if (root / name).is_file() and sha(root / name) != sha(src):
        (root / BACKUP).mkdir(exist_ok=True)
        copy(root / name, root / BACKUP / dict(LOOKS)[name])


def count(path):
    """How many LUTs a MYLUTS.BIN says it has."""
    try:
        with open(path, 'rb') as f:
            head = f.read(8)
    except OSError:
        return 0
    return int.from_bytes(head[6:8], 'little') if head[:4] == b'NMLT' else 0


def room(root):
    """How many the Gate on this card reads: a pack with more is not read at all."""
    v = version_of(root / LOADER) or version_of(root / OFF)
    m = re.fullmatch(r'Gate (\d+)\.(\d+).*', v['name']) if v else None
    return 128 if not v or m and (int(m[1]), int(m[2])) >= (1, 2) else 96


def fits(root, path):
    n, most = count(path), room(root)
    if n > most:
        raise Stop(f'卡里的 Gate 版本较旧，最多读 {most} 个 LUT，这个包有 {n} 个，写进去会一个都不显示。请先在“更新”页写入新固件。',
                   f'The Gate on this card is an older one that reads {most} LUTs at most; this pack has {n} and none would show. Write the new firmware on the update page first.')


def swap(root, looks=False):
    """This version and the one before change places, settings too: doing it again undoes it. looks: only LUTs and sounds."""
    pairs = [(root / a, root / BACKUP / b) for a, b in (LOOKS if looks else ((LOADER, 'G100DLDR_prev.BIN'), ('NOVA.CFG', 'NOVA_prev.CFG')))]
    if not any(b.is_file() for _, b in (pairs if looks else pairs[:1])):
        raise Stop('卡里没有上一版的备份。', 'There is no earlier version on the card.')
    for now, before in pairs:
        if not before.is_file():
            continue
        spare = before.with_name(before.name + '.tmp')
        if now.is_file():
            copy(now, spare)
        copy(before, now)
        if spare.is_file():
            os.replace(spare, before)
    if not looks and count(root / 'MYLUTS.BIN') > room(root) and 0 < count(root / BACKUP / 'MYLUTS_prev.BIN') <= room(root):
        swap(root, True)                             # the older version cannot read the larger pack: its own comes back with it
    return version_of(root / LOADER)


def pause(root, on):
    """Without G100DLDR.BIN the camera starts as it left the factory."""
    a, b = (root / LOADER, root / OFF) if on else (root / OFF, root / LOADER)
    if not a.is_file():
        raise Stop('卡里没有 Gate。', 'Gate is not on this card.')
    if b.exists():
        raise Stop(f'卡里已经有 {b.name}，请先删掉其中一个。', f'{b.name} is on the card already; remove one of the two.')
    os.rename(a, b)


def clear_root(root, folder, ours=()):
    """The updater of the camera only starts when its file is the one .bin in the root: everything else moves into a folder.
    ours: hashes of our own containers; one that was left behind is deleted (100 MB, and it can be copied again)."""
    moved = []
    for p in sorted(root.iterdir()):
        if p.is_file() and (p.suffix.lower() in ('.bin', '.upd') or p.name.upper() == 'NOVA.RUN'):
            to = root / folder / p.name
            to.parent.mkdir(exist_ok=True)
            if p.name.upper() == 'G100DV15.BIN' and sha(p) in ours:
                p.unlink()
                continue
            n = 1
            while to.exists():
                to = root / folder / f'{p.stem}_{n}{p.suffix}'
                n += 1
            shutil.move(str(p), str(to))
            moved.append(p.name)
    return moved


def eject(root):
    """Writes everything out and takes the volume off, as "Eject" in the Explorer does."""
    if sys.platform != 'win32' or os.environ.get('GATE_CARDS'):
        return False
    k = ctypes.windll.kernel32
    k.CreateFileW.restype = ctypes.c_void_p
    h = k.CreateFileW(f'\\\\.\\{str(root)[0]}:', 0xC0000000, 3, None, 3, 0, None)
    if h in (None, ctypes.c_void_p(-1).value):
        return False
    got, h = ctypes.c_ulong(), ctypes.c_void_p(h)
    call = lambda code: bool(k.DeviceIoControl(h, code, None, 0, None, 0, ctypes.byref(got), None))
    try:
        for _ in range(10):
            if call(0x90018):                        # lock
                break
            k.Sleep(200)
        else:
            return False
        return call(0x90020) and (call(0x2D4808) or True)      # dismount, eject
    finally:
        k.CloseHandle(h)
