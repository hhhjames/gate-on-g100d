"""Gate Toolbox: one window for everything the PC does for Gate on a LUMIX G100D.

    python gate_toolbox.py             opens the window (Edge or Chrome without its bars, else the default browser)
    python gate_toolbox.py --serve     only prints the address

The window is a page served by this program to this computer alone: 127.0.0.1, a random port, and a key that only the
window knows. Nothing is sent anywhere else. What it keeps is in the folder "data" next to it.
"""
import argparse
import base64
import io
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
INSTALLER = TOP / 'port' / 'installer'
sys.path[:0] = [str(HERE), str(TOP / 'tools'), str(INSTALLER)]

import card  # noqa: E402
import english  # noqa: E402
import luts  # noqa: E402
from card import Stop  # noqa: E402

VERSION = '1.8'
APP_LINK = ''                                        # where the app GATE can be had; without an address the window shows no button for it
WEB = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/app.css': ('app.css', 'text/css; charset=utf-8'),
       '/gate_ui.otf': ('gate_ui.otf', 'font/otf'), '/gate_ui_medium.otf': ('gate_ui_medium.otf', 'font/otf'), '/screen.jpg': ('screen.jpg', 'image/jpeg'), '/screen_en.jpg': ('screen_en.jpg', 'image/jpeg'),
       '/icon.png': ('icon.png', 'image/png'), '/poster.jpg': ('poster.jpg', 'image/jpeg')}
FILMS = HERE / 'films' / 'gate-films.zip'            # the 29 films of the app
WORLD = HERE / 'films' / 'world-luts.zip'            # the 102 LUTs that come with Gate, with their boxes


def data_folder():
    for d in (Path(os.environ['GATE_DATA']) if os.environ.get('GATE_DATA') else HERE / 'data', Path.home() / 'GateToolbox'):
        try:
            d.mkdir(parents=True, exist_ok=True)
            (d / '.try').write_text('')
            (d / '.try').unlink()
            return d
        except OSError:
            continue
    raise SystemExit('no folder to write to')


DATA = data_folder()


def config():
    try:
        c = json.loads((DATA / 'config.json').read_text('utf8'))
        return c if isinstance(c, dict) else {}
    except (OSError, ValueError):
        return {}


def remember(**new):
    (DATA / 'config.json').write_text(json.dumps({**config(), **new}, ensure_ascii=False, indent=1), 'utf8')


RELEASE = TOP / 'dist' / 'gate-1.3'                   # in the source tree; a release of the toolbox has the same files in firmware/


def words():
    """The language of the camera, 'zh' or 'en': there is an edition for each. Until the user chooses, it is the one of the window."""
    c = config()
    return 'en' if (c.get('words') or c.get('lang')) == 'en' else 'zh'


def word(text):
    """One of our own names in the language of the camera."""
    return english.name(text) if words() == 'en' else text


def editions(*built):
    """Where the files of the chosen edition are: in a release, in the source tree, and what was built last."""
    en = words() == 'en'
    return [HERE / 'firmware' / 'en' if en else HERE / 'firmware', *built, RELEASE.with_name(RELEASE.name + '-en') if en else RELEASE]


def firmware():
    """The folder with G100DLDR.BIN: in a release firmware/, in the source tree what was built last, or the one in dist."""
    for d in editions(TOP / 'port' / 'developer' / 's9_bridge' / 'arm' / ('english' if words() == 'en' else 'standard')):
        if card.version_of(d / card.LOADER):
            return d
    raise Stop('工具箱里没有固件。请重新下载完整的发布包。', 'The toolbox has no firmware in it. Please download the whole release again.')


def bundled(name):
    """A file that goes with the firmware, or None. What is the same in both editions is there once in a release."""
    return next((d / name for d in (*editions(), HERE / 'firmware') if (d / name).is_file()), None)


def novaluts():
    return bundled('NOVALUTS.BIN')


def default_myluts():
    """The MYLUTS.BIN with the 102 LUTs, used as long as the user has not packed one."""
    return bundled('MYLUTS.BIN')


OLD_DEFAULTS = {                                     # what came with earlier versions, packed in the toolbox: size and luts.fingerprint
    365460: {'6a5d5771e6c95f8ffc26726d48614f65bb97872c41e12519a4e028a07fc8f26b'},           # Gate 1.0 and 1.1: 96 LUTs
    1118984: {'45382d6fa2ca72208a970ad10aad8f9cee747b455a39c5b36268f7f85cbf0e8d',           # Gate 1.2: 112 LUTs, Chinese
              '605359d52ff638a227f4cec1caed292bc761217ed073de421f66bcbc41f9f36f'},          # ... and English names
}


def old_default(p):
    """Is this nothing but the LUTs that came with an earlier version?"""
    try:
        return p.stat().st_size in OLD_DEFAULTS and luts.fingerprint(p.read_bytes()) in OLD_DEFAULTS[p.stat().st_size]
    except (OSError, ValueError):
        return False


def own_myluts():
    """What the user packed, or None. Somebody who only packed the LUTs that came with the toolbox gets today's."""
    p = DATA / 'MYLUTS.BIN'
    return p if p.is_file() and not (default_myluts() and old_default(p)) else None


def lut_folder():
    d = Path(config().get('luts') or DATA / 'LUT')
    d.mkdir(parents=True, exist_ok=True)
    return d


def assets():
    """The three signed containers: folder that has them, or None."""
    for d in (INSTALLER, DATA, DATA / 'flash_assets', Path(config().get('assets') or DATA)):
        if all((d / 'flash_assets' / k / 'G100DV15.bin').is_file() and (d / 'flash_assets' / k / 'G100DV15.bin').stat().st_size > 1 << 20 for k in ('key', 'loader', 'restore')):
            return d
    return None


# ---- one longer piece of work at a time ----

class Job:
    now = None
    lock = threading.Lock()

    def __init__(self, kind, work, args):
        self.id, self.kind, self.lines, self.state, self.part, self.result, self.cancel = secrets.token_hex(4), kind, [], 'running', None, None, False
        self.thread = threading.Thread(target=self.run, args=(work, args), daemon=True)

    def run(self, work, args):
        try:
            self.result = work(self, *args)
            self.state = 'done'
        except Stop as e:
            self.say(e.zh, e.en, 'warn' if self.cancel else 'error')
            self.state = 'cancelled' if self.cancel else 'failed'
        except Exception as e:                       # noqa: BLE001  shown to the user, with the whole trace in the data folder
            (DATA / 'error.txt').write_text(traceback.format_exc(), 'utf8')
            text = str(e) or type(e).__name__
            self.say(text, text, 'error')
            self.state = 'failed'
        self.part = None

    def say(self, zh, en, kind='ok'):
        self.lines.append({'zh': zh, 'en': en, 'kind': kind})

    @classmethod
    def start(cls, kind, work, *args):
        with cls.lock:
            if cls.now and cls.now.state == 'running':
                raise Stop('上一件事还没做完。', 'Something is still running.')
            cls.now = cls(kind, work, args)
            cls.now.thread.start()
        return {}

    @classmethod
    def view(cls):
        j = cls.now
        return j and {'id': j.id, 'kind': j.kind, 'state': j.state, 'lines': j.lines, 'part': j.part, 'result': j.result}


def write_card(job, root, files, probe=False, pack=None):
    """pack: a package; then the LUTs and sounds are the ones in it. The firmware is always the one of this toolbox."""
    src = firmware() / card.LOADER
    new = card.version_of(src)
    if 'gate' in files:
        old = card.keep(root, src)
        if old:
            job.say(f'原来的 {old["name"]} 和设置已备份', f'{old["name"]} and its settings are backed up')
        left = root / 'G100DV15.bin'
        if left.is_file() and card.sha(left) in containers():
            left.unlink()
            job.say('删掉了用过的升级文件', 'The updater file that was used is removed')
    todo = []
    if 'gate' in files:
        todo += [(src, card.LOADER, new['name'])] + [(bundled(n), n, '') for n in card.ALONG if bundled(n)]
    if pack:
        (DATA / 'packing').mkdir(exist_ok=True)
        for name in ('MYLUTS.BIN', 'SHUTTER.SND'):
            if name in pack.data:
                (DATA / 'packing' / name).write_bytes(pack.data[name])
                todo.append((DATA / 'packing' / name, name, ''))
    if 'luts' in files:
        src_luts = own_myluts() or default_myluts()
        if src_luts:
            note = '' if src_luts == DATA / 'MYLUTS.BIN' else '自带的 102 款 LUT'
            if words() == 'en':                      # packed earlier, for the other edition perhaps
                (DATA / 'packing').mkdir(exist_ok=True)
                (DATA / 'packing' / 'MYLUTS.BIN').write_bytes(english.luts(src_luts.read_bytes()))
                src_luts = DATA / 'packing' / 'MYLUTS.BIN'
            todo.append((src_luts, 'MYLUTS.BIN', note))
    if 'sounds' in files:
        make_sounds()
        todo.append((DATA / 'SHUTTER.SND', 'SHUTTER.SND', ''))
    if 'gate' not in files:
        for a, name, _ in todo:
            if name == 'MYLUTS.BIN':
                card.fits(root, a)
    for i, (a, name, note) in enumerate(todo):
        job.part = {'at': i, 'of': len(todo)}
        if name in dict(card.LOOKS):
            card.keep_look(root, name, a)
        card.copy(a, root / name)
        job.say(f'{name} 已写入并校验' + (f'（{note}）' if note else ''), f'{name} written and checked' + (f' ({"the 102 LUTs of Gate" if "自带" in note else note})' if note else ''))
    if 'gate' in files and (root / card.OFF).is_file():
        (root / card.BACKUP).mkdir(exist_ok=True)
        os.replace(root / card.OFF, root / card.BACKUP / card.OFF)
    if probe:
        (root / 'PROBE.REQ').write_bytes(b'')
        job.say('下次开机会在卡里写一份 PROBE.TXT', 'The camera will write PROBE.TXT at the next start')
    else:
        (root / 'PROBE.REQ').unlink(missing_ok=True)
    if pack or 'luts' in files:
        remember(pack=pack.name if pack else '')
    return new


# ---- sounds ----

_sounds = None


def sounds():
    global _sounds
    if _sounds is None:
        import sounds as module
        _sounds = module.Library(DATA / 'sounds', word)
    return _sounds


def make_sounds():
    (DATA / 'SHUTTER.SND').write_bytes(sounds().pack())


# ---- LUTs ----

_shelf = None


def shelf():
    global _shelf
    if _shelf is None:
        _shelf = luts.Shelf(lut_folder, DATA)
    return _shelf


_films = None
_world = None


def _zip_shas(path):
    import hashlib
    if not path.is_file():
        return set()
    with luts.Archive(path) as z:
        return {hashlib.sha256(z.read(n, luts.ONE)).hexdigest() for n in z.luts()}


def films_left():
    """Is there a film of the app that is not among the LUTs yet?"""
    global _films
    if _films is None:
        _films = _zip_shas(FILMS)
    return bool(_films - {shelf().sha(p) for p in shelf().paths()})


def world_left():
    """Is there a LUT of those that come with Gate that is not among the LUTs yet?"""
    global _world
    if _world is None:
        _world = _zip_shas(WORLD)
    return bool(_world - {shelf().sha(p) for p in shelf().paths()})


def lut_list():
    made = DATA / 'MYLUTS.BIN'
    newest = max(max((p.stat().st_mtime for p in shelf().paths()), default=0), shelf().newest_box())
    r = shelf().list()
    return {**r, 'packed': luts.packed(made), 'stale': r['count'] > 0 and (not made.is_file() or made.stat().st_mtime < newest),
            'most': luts.MOST, 'mostGroups': luts.GROUPS, 'films': films_left(), 'world': world_left()}


def make_luts(job, out, only=None):
    """The files of the LUT folder (or only those) -> a MYLUTS.BIN. What was worked out before is not worked out again."""
    root = lut_folder()
    todo = [(x, shelf().kind(root / x)) for x in (only if only is not None else [p.relative_to(root).as_posix() for p in shelf().paths()])]
    for x, kind in todo:
        if kind == luts.UNFIT:
            job.say(f'跳过 {Path(x).stem}：相机用不了这种 Log', f'{Path(x).stem} is left out: the camera has no use for this log curve', 'warn')
    todo = [x for x in todo if x[1] != luts.UNFIT]
    if not todo:
        raise Stop('还没有 LUT。先把 .cube 文件拖进来。', 'There are no LUTs yet. Drop .cube files here first.')
    out.parent.mkdir(exist_ok=True)
    out.unlink(missing_ok=True)
    (out.parent / 'only.txt').write_text(''.join(f'{x}\t{kind}\n' for x, kind in todo), 'utf8')
    env = {**os.environ, 'PYTHONIOENCODING': 'utf8', 'PYTHONUTF8': '1'}
    p = subprocess.Popen([console_python(), '-B', '-X', 'utf8', str(TOP / 'tools' / 'make_luts.py'), str(root), '-o', str(out), '--no-hi17', '--cache', str(DATA / 'cache'), '--boxes', str(DATA / 'boxes'), '--only', str(out.parent / 'only.txt')],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf8', errors='replace', env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    done, last = 0, ''
    for line in p.stdout:
        line = line.rstrip()
        last = line or last
        if line.startswith('  ['):
            done += 1
            job.part = {'at': done, 'of': len(todo)}
        elif line.startswith('  跳过'):
            name = line.strip().removeprefix('跳过').split('：')[0].strip()
            why = line.split('：', 1)[-1].split(name + ': ')[-1]
            job.say(f'跳过 {name}：{why}', f'{name} is left out: it cannot be read', 'warn')
    p.stdout.close()
    if p.wait() or not out.is_file():
        raise Stop(f'没有做成：{last}', f'It did not work: {last}')
    if words() == 'en':
        out.write_bytes(english.luts(out.read_bytes()))
    return done


def pack_luts(job, root):
    out = DATA / 'packing' / 'MYLUTS.BIN'
    done = make_luts(job, out)
    os.replace(out, DATA / 'MYLUTS.BIN')
    job.say(f'{done} 个 LUT 已打包', f'{done} LUTs packed')
    if root:
        card.fits(root, DATA / 'MYLUTS.BIN')
        card.keep_look(root, 'MYLUTS.BIN', DATA / 'MYLUTS.BIN')
        card.copy(DATA / 'MYLUTS.BIN', root / 'MYLUTS.BIN')
        remember(pack='')
        job.say('MYLUTS.BIN 已写入并校验', 'MYLUTS.BIN written and checked')


def card_luts_get(q, _):
    return luts.card_inventory(ROOT(q))


def card_shots_export(q, _):
    res = luts.export_tagged_photos(ROOT(q), DATA / 'exports')
    if not os.environ.get('GATE_CARDS'):
        d = Path(res['dest'])
        os.startfile(d) if sys.platform == 'win32' else subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(d)])
    return res


def card_builtin_set(q, body):
    root = ROOT(q)
    d = json.loads(body) if body else {}
    raw_mask = d.get('mask', q.get('mask'))
    if raw_mask is None:
        raise Stop('请指定要显示的内置胶卷掩码。', 'Missing built-in film mask.')
    mask = int(raw_mask)
    if not 0 <= mask <= luts.ALL_SERIES:
        raise Stop('内置胶卷选项超出范围。', 'Built-in film mask out of range.')
    luts.write_card_builtin_mask(root, mask)
    return luts.card_inventory(root)


def card_luts_remove(q, body):
    root = ROOT(q)
    d = json.loads(body) if body else {}
    direct = d.get('direct') or q.get('direct')
    if direct:
        target = (root / str(direct)).resolve()
        allowed_parents = {root.resolve(), (root / 'LUTS').resolve()}
        if target.parent not in allowed_parents or target.suffix.lower() not in luts.DIRECT_EXT or not target.is_file():
            raise Stop('找不到要移出的直读 LUT 文件。', 'That direct-read LUT file could not be found.')
        target.unlink()
        return luts.card_inventory(root)
    pack_path = root / 'MYLUTS.BIN'
    if not pack_path.is_file():
        raise Stop('SD 卡里没有 MYLUTS.BIN。', 'There is no MYLUTS.BIN on this card.')
    try:
        entries = luts.parse_raw(pack_path.read_bytes())
    except ValueError:
        raise Stop('卡里的 MYLUTS.BIN 损坏，无法读取。', 'MYLUTS.BIN on this card is damaged and cannot be read.') from None
    group = d.get('group') if 'group' in d else q.get('group')
    index = d.get('index') if 'index' in d else (int(q['index']) if 'index' in q and q['index'] != '' else None)
    if group is not None and group != '':
        kept = [e for e in entries if e['group'] != group]
    elif index is not None:
        idx = int(index)
        if not 0 <= idx < len(entries):
            raise Stop('这个 LUT 已经不在卡里了。', 'That LUT is no longer on the card.')
        kept = [e for i, e in enumerate(entries) if i != idx]
    else:
        raise Stop('请指定要移出的 LUT 或系列。', 'Specify which LUT or series to remove.')
    if len(kept) == len(entries):
        raise Stop('卡里没有找到这一项。', 'Nothing matching was found on the card.')
    (DATA / 'packing').mkdir(exist_ok=True)
    if not kept:
        (root / card.BACKUP).mkdir(exist_ok=True)
        card.copy(pack_path, root / card.BACKUP / 'MYLUTS_prev.BIN')
        pack_path.unlink()
    else:
        repacked = luts.build_raw(kept)
        tmp_bin = DATA / 'packing' / 'MYLUTS_card.BIN'
        tmp_bin.write_bytes(repacked)
        card.keep_look(root, 'MYLUTS.BIN', tmp_bin)
        card.copy(tmp_bin, pack_path)
    return luts.card_inventory(root)


def card_luts_add(job, root, only_files):
    """Append selected PC shelf LUT(s) into SD:\\MYLUTS.BIN while preserving all existing LUTs on the card."""
    only = only_files if only_files else None
    tmp_new = DATA / 'packing' / 'MYLUTS.BIN'
    done = make_luts(job, tmp_new, only=only)
    new_entries = luts.parse_raw(tmp_new.read_bytes())
    existing = []
    pack_path = root / 'MYLUTS.BIN'
    if pack_path.is_file():
        try:
            existing = luts.parse_raw(pack_path.read_bytes())
        except ValueError:
            job.say('原卡 MYLUTS.BIN 格式异常，将用新打包的 LUT 重新写入', 'Existing MYLUTS.BIN was unreadable; writing the new pack fresh', 'warn')
    # Preserve existing order; replace exact (group, name) matches in place, append genuinely new ones
    merged = list(existing)
    by_key = {(e['group'], e['name']): i for i, e in enumerate(merged)}
    added, updated = 0, 0
    for e in new_entries:
        k = (e['group'], e['name'])
        if k in by_key:
            merged[by_key[k]] = e
            updated += 1
        else:
            by_key[k] = len(merged)
            merged.append(e)
            added += 1
    out_bytes = luts.build_raw(merged)
    tmp_merged = DATA / 'packing' / 'MYLUTS_merged.BIN'
    tmp_merged.write_bytes(out_bytes)
    card.fits(root, tmp_merged)
    card.keep_look(root, 'MYLUTS.BIN', tmp_merged)
    card.copy(tmp_merged, pack_path)
    remember(pack='')
    job.say(
        f'已追加 {added} 个新 LUT' + (f'、更新 {updated} 个' if updated else '') + f'，SD 卡现有 {len(merged)} 个 LUT（保留了原卡其余胶片）',
        f'Added {added} new LUTs' + (f', updated {updated}' if updated else '') + f'; card now holds {len(merged)} LUTs (existing ones kept)',
    )
    return {'added': added, 'updated': updated, 'total': len(merged), 'done': done}


# ---- packages ----

_packs = None


def packs():
    global _packs
    if _packs is None:
        import packs as module
        _packs = module.Folder(DATA / 'packages')
    return _packs


def make_pack(job, d):
    import packs as module
    fw, chosen, ids = firmware() / card.LOADER, [str(x) for x in d.get('luts') or []], [str(x) for x in d.get('sounds') or []]
    m = {'name': luts.line(d.get('name'), 30), 'author': luts.line(d.get('author'), 30), 'note': luts.line(d.get('note'), 80), 'gate': card.version_of(fw)['name'], 'shareable': d.get('share') is True}
    if not luts.file_name(m['name']):
        raise Stop('给这个包起个名字。', 'The package needs a name.')
    if not chosen and not ids:
        raise Stop('至少选一个 LUT 或一个快门声。', 'Choose at least one LUT or one sound.')
    files, root = [], lut_folder()
    for x in chosen:
        p = shelf().path(x)
        if p.suffix.lower() not in luts.EXT or not p.is_file():
            raise Stop(f'找不到 {x}。', f'{x} is not there any more.')
        files.append((p, p.relative_to(root.resolve()).parts[0] if p.parent != root.resolve() else ''))
    private = [p.stem for p, _ in files if (shelf().about(p) or {}).get('shareable') is False]
    if m['shareable'] and private:
        raise Stop(f'有 {len(private)} 个 LUT 的原包写着“自用”，不能转给别人。取消它们，或者把这个包改成自己用。', f'{len(private)} of the LUTs come from a pack marked “private”. Leave them out, or keep this package to yourself.')
    remember(author=m['author'])
    table = snd = None
    if files:
        out = DATA / 'packing' / 'MYLUTS.BIN'
        n = make_luts(job, out, [p.relative_to(root.resolve()).as_posix() for p, _ in files])
        table = out.read_bytes()
        job.say(f'{n} 个 LUT 已打包', f'{n} LUTs packed')
    if ids:
        snd = sounds().pack(ids)
        job.say(f'{len(ids)} 个快门声已打包', f'{len(ids)} sounds packed')
    to = packs().free(module.file_stem(m['name'], m['gate']))
    module.make(to, m, TOP, fw, [p for p in map(bundled, card.ALONG) if p], table, snd, files, shelf(), d.get('files') is True, lambda at, of: setattr(job, 'part', {'at': at, 'of': of}))
    job.say(f'{to.name} 做好了', f'{to.name} is ready')
    return {'file': to.name}


def install_pack(job, root, name):
    pack = packs().get(name)
    write_card(job, root, ['gate'], pack=pack)
    return {'file': name}


def pack_view(name):
    return packs().get(name).view(firmware() / card.LOADER)


def pack_sound(q, _):
    import sounds as module
    all_, n = packs().get(q.get('file')).sounds, int(q.get('n', 0))
    if not 0 <= n < len(all_) or q.get('part', 'whole') not in module.PARTS:
        raise Stop('没有这个声音。', 'There is no such sound.')
    return module.wav(all_[n][1][module.PARTS.index(q.get('part', 'whole'))])


def pack_take(q, _):
    import packs as module
    added, more, left = module.take(packs().get(q.get('file')), shelf(), sounds())
    return {'luts': added, 'sounds': more, 'left': left}


def pack_remove(q, _):
    packs().remove(q.get('file', ''), DATA / 'removed')
    return {}


def console_python():
    exe = Path(sys.executable)
    return str(exe.with_name('python.exe')) if exe.name.lower() == 'pythonw.exe' and exe.with_name('python.exe').is_file() else sys.executable


# ---- the first installation: the engine is port/installer, unchanged ----

def containers():
    return {p['sha256'] for p in json.loads((INSTALLER / 'flash_manifest.json').read_text('utf8'))['packages']}


def flash_card(job, root, step):
    """One signed container, alone in the root: only then the camera offers the update."""
    import g100d_installer as inst
    base = assets()
    if not base:
        raise Stop('缺少升级容器（flash_assets）。按页面上的说明放好再试。', 'The update containers (flash_assets) are missing. Put them in place as the page says.')
    item = next(p for p in inst._manifest()['packages'] if p['id'] == step)
    job.part = {'at': 0, 'of': 3}
    inst._verify_asset(base, item, 'Flash 包')
    job.say('升级文件核对无误', 'The updater file is genuine')
    job.part = {'at': 1, 'of': 3}
    moved = card.clear_root(root, 'BACKUP_GATE', containers())
    if moved:
        job.say('根目录的其他文件已移到 BACKUP_GATE：' + '、'.join(moved), 'Other files of the root are now in BACKUP_GATE: ' + ', '.join(moved))
    inst._copy_verified(base / item['relative_path'], root / 'G100DV15.bin', item['size'], item['sha256'], 'Flash 包')
    job.say('G100DV15.bin 已写入并校验', 'G100DV15.bin written and checked')


def service():
    if os.environ.get('GATE_FAKE_USB'):
        sys.path.append(str(HERE / 'tests'))
        import fake_camera
        return fake_camera.Service()
    from service import Service
    return Service()


def usb_step(job, what, settle):
    """Single-session verified RAM or public-key write (with automatic resume if interrupted)."""
    import g100d_installer as inst
    for left in range(settle, 0, -1):
        if job.cancel:
            raise Stop('已取消，什么也没写。', 'Cancelled. Nothing was written.')
        job.part = {'wait': left, 'of': settle}
        time.sleep(1)
    job.part = {'busy': 1}
    try:
        s = service()
    except ImportError:
        raise Stop('缺少 USB 组件（pyusb、libusb-package）。', 'The USB parts (pyusb, libusb-package) are missing.') from None
    except Exception as e:                           # noqa: BLE001
        raise Stop(f'连不上相机：{e}', f'No connection to the camera: {e}') from None
    try:
        if what == 'undo':
            changed = inst.restore_ram_hook(s)
            job.say('内存里的改动已撤销' if changed else '内存本来就是原厂的', 'The change in memory is undone' if changed else 'The memory was as from the factory')
            return {'state': 'undone'}
        r = inst.advance_project_key(s) if what == 'key' else inst.advance_ram(s)
    finally:
        s.close()
    total = 32 if what == 'key' else 62
    if r.state == 'installed':
        job.say('全部写完，回读一致', 'Everything is written and reads back the same')
    else:
        job.say(f'这一轮写好了，已完成 {total - r.remaining}/{total}', f'This round is done: {total - r.remaining} of {total}')
    return {'state': r.state, 'done': total - r.remaining, 'total': total}


def usb_present():
    if os.environ.get('GATE_FAKE_USB'):
        return True
    try:
        import libusb_package
        import usb.core
        return usb.core.find(idVendor=0x04DA, idProduct=0x2370, backend=libusb_package.get_libusb1_backend()) is not None
    except Exception:                                # noqa: BLE001
        return False


def probe(root):
    text = (root / 'PROBE.TXT').read_text('utf8', 'replace')[:20000]
    ask = root / 'PROBE.REQ'                         # one report is enough: otherwise the camera writes it at every start
    if ask.is_file() and ask.stat().st_size == 0:
        try:
            ask.unlink()
        except OSError:
            pass
    # the number after the address is 0 while one of our sounds is in the table: the address alone says that it was found
    m = re.search(r'^SND=([0-9A-Fa-f]+),', text, re.M)
    return {'text': text, 'sound': None if not m else int(m[1], 16) != 0}


# ---- what the window may ask for ----

def state(_, __):
    fw = firmware() / card.LOADER
    own_luts, def_luts = bool(own_myluts()), bool(default_myluts())
    return {'version': VERSION, 'firmware': card.version_of(fw), 'cards': card.cards(), 'job': Job.view(), 'assets': bool(assets()), 'assetsFolder': str(DATA / 'flash_assets'),
            'luts': own_luts or def_luts, 'ownLuts': own_luts, 'defaultLuts': def_luts, 'lang': config().get('lang'), 'words': words(), 'pack': config().get('pack') or '', 'author': config().get('author') or '', 'appLink': bool(APP_LINK)}


def sound_list(_=None, __=None):
    return {'items': sounds().describe(), 'more': sounds().more(), 'most': 8, 'rate': 48000, 'longest': 10112}


def sound_add(q, body):
    import numpy as np
    if len(body) > 48000 * 4 or len(body) % 4:
        raise Stop('这一段太长了。', 'This part is too long.')
    return {'id': sounds().add(q.get('name', ''), np.frombuffer(body, '<f4').astype(float), q.get('speaker') == '1'), **sound_list()}


def sound_try(q, body):
    """How a piece will sound in the camera, before it is taken."""
    import numpy as np
    import sounds as module
    a = np.frombuffer(body[:48000 * 4 // 4 * 4], '<f4').astype(float)
    try:
        return module.wav(module.ms.prepared(np.clip(a, -1, 1), q.get('speaker') == '1'))
    except ValueError:
        raise Stop('选中的这一段没有声音。', 'The part you have chosen is silent.') from None


def sound_wav(q, _):
    import sounds as module
    part = q.get('part', 'whole')
    if part not in module.PARTS:
        raise Stop('没有这一段。', 'There is no such part.')
    return module.wav(sounds().parts(sounds().item(q.get('id')))[part])


def sound_change(q, _):
    sounds().change(q.get('id'), q.get('name'), None if 'speaker' not in q else q['speaker'] == '1', int(q.get('move', 0)), q.get('remove') == '1')
    return sound_list()


def sound_more(q, _):
    sounds().add_more(int(q.get('n', -1)))
    return sound_list()


def sound_back(_, __):
    sounds().bring_back()
    return sound_list()


def lut_add(q, body):
    if q.get('name', '').lower().endswith('.zip'):
        added, there = shelf().add_zip(io.BytesIO(body), q['name'])
        return {**lut_list(), 'added': added, 'there': there}
    shelf().add(q.get('name', ''), q.get('group', ''), body)
    return {**lut_list(), 'added': 1, 'there': 0}


def _install_bundled_pack(pack_zip, zh_missing, en_missing):
    if not pack_zip.is_file():
        raise Stop(zh_missing, en_missing)
    (DATA / 'cache').mkdir(parents=True, exist_ok=True)
    for p in (pack_zip.parent / 'tables').glob('*.tab'):    # worked out beforehand: nobody has to wait for them
        if not (DATA / 'cache' / p.name).is_file():
            shutil.copyfile(p, DATA / 'cache' / p.name)
    added, there = shelf().add_zip(pack_zip, word=word)
    return {**lut_list(), 'added': added, 'there': there}


def lut_films(_, __):
    return _install_bundled_pack(FILMS, '工具箱里没有片门胶片包。', 'The film pack of GATE is not in this toolbox.')


def lut_world(_, __):
    return _install_bundled_pack(WORLD, '工具箱里没有自带的 LUT 包。', 'The LUTs of Gate are not in this toolbox.')


def lut_box_set(q, body):
    has = shelf().set_box(q.get('file', ''), body)
    return {**lut_list(), 'hasBox': has}


def lut_remove(q, _):
    shelf().remove(q.get('file', ''))
    return lut_list()


def app_page(_, __):
    if APP_LINK:
        webbrowser.open(APP_LINK)
    return {}


def show_folder(q, _):
    d = {'luts': lut_folder(), 'data': DATA, 'assets': DATA / 'flash_assets', 'packs': DATA / 'packages', 'exports': DATA / 'exports'}.get(q.get('which'))
    if d is None:
        raise Stop('没有这个文件夹。', 'There is no such folder.')
    d.mkdir(parents=True, exist_ok=True)
    if not os.environ.get('GATE_CARDS'):
        os.startfile(d) if sys.platform == 'win32' else subprocess.Popen(['open' if sys.platform == 'darwin' else 'xdg-open', str(d)])
    return {}


def language(q, _):
    remember(lang='en' if q.get('lang') == 'en' else 'zh')
    return {}


def camera_words(q, _):
    remember(words='en' if q.get('words') == 'en' else 'zh')
    return {}


def cancel(_, __):
    if Job.now:
        Job.now.cancel = True
    return {}


ROOT = lambda q: card.root_of(q.get('root', ''))
API = {
    ('GET', 'state'): state,
    ('POST', 'update'): lambda q, b: Job.start('update', write_card, ROOT(q), [f for f in ('gate', 'luts', 'sounds') if f in q.get('files', 'gate').split(',')], q.get('probe') == '1'),
    ('POST', 'swap'): lambda q, b: card.swap(ROOT(q), q.get('looks') == '1'),
    ('POST', 'pause'): lambda q, b: card.pause(ROOT(q), q.get('on') == '1') or {},
    ('POST', 'eject'): lambda q, b: {'out': card.eject(ROOT(q))},
    ('GET', 'probe'): lambda q, b: probe(ROOT(q)),
    ('GET', 'sounds'): sound_list, ('POST', 'sounds/add'): sound_add, ('POST', 'sounds/try'): sound_try, ('GET', 'sounds/wav'): sound_wav,
    ('POST', 'sounds/change'): sound_change, ('POST', 'sounds/back'): sound_back, ('POST', 'sounds/more'): sound_more,
    ('GET', 'luts'): lambda q, b: lut_list(), ('POST', 'luts/add'): lut_add, ('POST', 'luts/remove'): lut_remove, ('POST', 'luts/films'): lut_films,
    ('POST', 'luts/world'): lut_world, ('POST', 'luts/box'): lut_box_set,
    ('POST', 'luts/pack'): lambda q, b: Job.start('luts', pack_luts, ROOT(q) if q.get('root') else None),
    ('GET', 'card/luts'): card_luts_get,
    ('POST', 'card/builtin'): card_builtin_set,
    ('POST', 'card/shots/export'): card_shots_export,
    ('POST', 'card/luts/remove'): card_luts_remove,
    ('POST', 'card/luts/add'): lambda q, b: Job.start('cardluts', card_luts_add, ROOT(q), (json.loads(b).get('files') if b else None)),
    ('GET', 'packs'): lambda q, b: {'items': packs().list(firmware() / card.LOADER)}, ('GET', 'packs/view'): lambda q, b: pack_view(q.get('file')),
    ('POST', 'packs/open'): lambda q, b: pack_view(packs().open(b)), ('GET', 'packs/sound'): pack_sound, ('POST', 'packs/take'): pack_take, ('POST', 'packs/remove'): pack_remove,
    ('POST', 'packs/make'): lambda q, b: Job.start('pack', make_pack, json.loads(b)), ('POST', 'packs/install'): lambda q, b: Job.start('packcard', install_pack, ROOT(q), q.get('file')),
    ('POST', 'app'): app_page,
    ('POST', 'flash'): lambda q, b: Job.start('flash', flash_card, ROOT(q), {'key': 'key', 'loader': 'loader', 'restore': 'restore'}[q['step']]),
    ('POST', 'usb'): lambda q, b: Job.start('usb', usb_step, {'key': 'key', 'ram': 'ram', 'undo': 'undo'}[q['what']], max(0, min(120, int(q.get('settle', 90))))),
    ('GET', 'usb'): lambda q, b: {'there': usb_present()},
    ('POST', 'cancel'): cancel, ('POST', 'lang'): language, ('POST', 'words'): camera_words, ('POST', 'folder'): show_folder,
}


class Handler(BaseHTTPRequestHandler):
    protocol_version, key, seen = 'HTTP/1.1', '', time.time()

    def log_message(self, *_):
        pass

    def send(self, code, body, kind='application/json; charset=utf-8'):
        self.send_response(code)
        for k, v in (('Content-Type', kind), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'),
                     ('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; media-src blob:; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def handle_one(self, method):
        size = int(self.headers.get('Content-Length') or 0)
        if size > 130 << 20:
            self.close_connection = True
            return self.send(413, b'{}')
        body = self.rfile.read(size) if size else b''
        host = self.headers.get('Host', '')
        if host != f'127.0.0.1:{self.server.server_port}':      # another site that points its name at this computer
            return self.send(403, b'{}')
        url = urlparse(self.path)
        if method == 'GET' and url.path in WEB:
            name, kind = WEB[url.path]
            try:
                return self.send(200, (HERE / 'web' / name).read_bytes(), kind)
            except OSError:
                return self.send(404, b'{}')
        if not secrets.compare_digest(self.headers.get('X-Gate', ''), Handler.key):
            return self.send(403, b'{}')
        Handler.seen = time.time()
        f = API.get((method, url.path.removeprefix('/api/')))
        if not f:
            return self.send(404, b'{}')
        q = {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
        try:
            r = f(q, body)
            if isinstance(r, bytes):
                return self.send(200, r, 'audio/wav')
            return self.send(200, json.dumps({'ok': True, **(r or {})}, ensure_ascii=False).encode('utf8'))
        except Stop as e:
            zh, en = e.zh, e.en
        except (OSError, KeyError, ValueError) as e:
            (DATA / 'error.txt').write_text(traceback.format_exc(), 'utf8')
            zh, en = f'没有做成：{e}', f'It did not work: {e}'
        self.send(200, json.dumps({'ok': False, 'zh': zh, 'en': en}, ensure_ascii=False).encode('utf8'))

    def do_GET(self):
        self.handle_one('GET')

    def do_POST(self):
        self.handle_one('POST')


def browser():
    if sys.platform == 'win32':
        for base in ('ProgramFiles(x86)', 'ProgramFiles', 'LocalAppData'):
            for exe in (r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe'):
                p = Path(os.environ.get(base, 'C:\\')) / exe
                if p.is_file():
                    return str(p)
    for name in ('microsoft-edge', 'google-chrome', 'chromium', 'chromium-browser'):
        if shutil.which(name):
            return shutil.which(name)
    mac = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    return str(mac) if mac.is_file() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--serve', action='store_true', help='do not open a window')
    ap.add_argument('--port', type=int, default=0)
    a = ap.parse_args()
    Handler.key = os.environ.get('GATE_KEY') or base64.urlsafe_b64encode(secrets.token_bytes(18)).decode()
    server = ThreadingHTTPServer(('127.0.0.1', a.port), Handler)
    server.daemon_threads = True
    url = f'http://127.0.0.1:{server.server_port}/#{Handler.key}'      # behind the #: it is never sent in an address
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if a.serve:
        print(url, flush=True)
        while True:
            time.sleep(3600)
    exe = browser()
    if not exe:
        webbrowser.open(url)
        watch(None)
        return
    with tempfile.TemporaryDirectory(prefix='gate-toolbox-', ignore_cleanup_errors=True) as profile:
        watch(subprocess.Popen([exe, f'--app={url}', f'--user-data-dir={profile}', '--window-size=1180,800', '--no-first-run', '--no-default-browser-check', '--disable-extensions', '--disable-sync',
                                '--disable-background-mode', '--disable-features=msEdgeSidebarV2,Translate']))


def watch(window):
    """Until the window is closed. The page asks for news all the time, once a minute when it is hidden: that counts as
    open too, whatever the process of the browser does. Seconds are counted here, so that a computer which slept is no reason."""
    last, quiet = Handler.seen, -15
    while quiet < (6 if window is None or window.poll() is not None else 150):
        time.sleep(1)
        quiet += 1
        if Handler.seen != last:
            last, quiet = Handler.seen, 0
    wait_for_job()
    if window and window.poll() is None:
        window.terminate()


def wait_for_job():
    """A card or the camera is never left in the middle of being written to."""
    while Job.now and Job.now.state == 'running':
        if Job.now.kind == 'usb' and (Job.now.part or {}).get('wait'):
            Job.now.cancel = True
        time.sleep(.2)


if __name__ == '__main__':
    try:
        main()
    except Exception:                                # noqa: BLE001  there is no console to see it in
        (DATA / 'error.txt').write_text(traceback.format_exc(), 'utf8')
        if sys.platform == 'win32' and not sys.stdout:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, traceback.format_exc()[-900:], 'Gate Toolbox', 0x10)
        raise
