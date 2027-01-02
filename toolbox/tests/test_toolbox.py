"""Tests of the toolbox: a folder is the card, fake_camera.py is the camera. No real card and no USB is touched.

    python -B tests/test_toolbox.py
"""
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import threading
import time
import unittest
import wave
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix='gate-test-'))
CARD, SECOND = TMP / 'card', TMP / 'second'
os.environ.update(GATE_DATA=str(TMP / 'data'), GATE_CARDS=os.pathsep.join([str(CARD), str(SECOND)]), GATE_FAKE_USB='1')
sys.path[:0] = [str(HERE.parent), str(HERE)]

import numpy as np  # noqa: E402

import card  # noqa: E402
import gate_toolbox as tb  # noqa: E402
import luts  # noqa: E402
import make_sound  # noqa: E402
import packs  # noqa: E402

KEY = 'k'
tb.Handler.key = KEY
SERVER = tb.ThreadingHTTPServer(('127.0.0.1', 0), tb.Handler)
SERVER.daemon_threads = True
threading.Thread(target=SERVER.serve_forever, daemon=True).start()
PORT = SERVER.server_port
OLD = b'G100' + b'\0' * 60 + b'V0.913 mod 6\0Gate 0.4\0' + b'x' * 5000


def http_(method, path, body=None, key=KEY, host=None):
    c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=60)
    c.request(method, path, body, {'Host': host or f'127.0.0.1:{PORT}', **({'X-Gate': key} if key else {})})
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, data, r


def call(path, method='POST', body=None, **q):
    from urllib.parse import urlencode
    status, data, r = http_(method, f'/api/{path}?{urlencode(q)}', body)
    assert status == 200, (status, data)
    return data if r.headers['Content-Type'].startswith('audio') else json.loads(data)


def job(path, body=None, **q):
    r = call(path, body=body, **q)
    assert r['ok'], r
    while tb.Job.now.state == 'running':
        time.sleep(.02)
    return tb.Job.view()


def files(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*') if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        for d in (CARD, SECOND):
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
        (CARD / 'DCIM' / '100_PANA').mkdir(parents=True)
        (CARD / 'DCIM' / '100_PANA' / 'P1.JPG').write_bytes(b'photo')
        (CARD / 'NOVA.CFG').write_bytes(b'settings')
        (CARD / card.LOADER).write_bytes(OLD)


class Card(Base):
    def test_update_keeps_what_was_there(self):
        j = job('update', root=CARD, files='gate,sounds')
        self.assertEqual(j['state'], 'done', j)
        f, new = files(CARD), (tb.firmware() / card.LOADER).read_bytes()
        self.assertEqual(f[card.LOADER], new)
        self.assertEqual(f['BACKUP_LDR/G100DLDR_prev.BIN'], OLD)
        self.assertEqual(f['BACKUP_LDR/NOVA_prev.CFG'], b'settings')
        self.assertEqual((f['DCIM/100_PANA/P1.JPG'], f['NOVA.CFG']), (b'photo', b'settings'))
        self.assertTrue(f['SHUTTER.SND'].startswith(b'GSND'))
        self.assertEqual((f['NOVALUTS.BIN'], f['GATESKIN.BIN']), ((tb.RELEASE / 'NOVALUTS.BIN').read_bytes(), (tb.RELEASE / 'GATESKIN.BIN').read_bytes()))
        self.assertFalse([n for n in f if n.endswith('.gatetmp') or n == 'PROBE.REQ'])
        # the same version again must not push the older one out of the backup
        self.assertEqual(job('update', root=CARD, files='gate', probe=1)['state'], 'done')
        self.assertEqual(files(CARD)['BACKUP_LDR/G100DLDR_prev.BIN'], OLD)
        self.assertTrue((CARD / 'PROBE.REQ').is_file())

    def test_the_old_pack_makes_room_for_the_new(self):
        """Who never packed anything but the LUTs of an earlier Gate gets the 102 of today; a pack of one's own stays."""
        tb.DATA.mkdir(exist_ok=True)
        mine, new = tb.DATA / 'MYLUTS.BIN', tb.default_myluts().read_bytes()
        try:
            for of in ('gate-1.1', 'gate-1.2', 'gate-1.2-en'):
                old = (tb.TOP / 'dist' / of / 'MYLUTS.BIN').read_bytes()
                entries = luts.parse_raw(old)
                mine.write_bytes(luts.build_raw([{**entries[0], 'name': 'mine'}, *entries[1:]]))          # one name of one's own
                self.assertEqual((tb.own_myluts(), call('state', 'GET')['ownLuts']), (mine, True), of)
                mine.write_bytes(old)
                self.assertEqual((tb.own_myluts(), call('state', 'GET')['ownLuts']), (None, False), of)
            self.assertEqual(job('update', root=CARD, files='gate,luts')['state'], 'done')
            self.assertEqual((CARD / 'MYLUTS.BIN').read_bytes(), new)
            self.assertEqual(mine.read_bytes(), old, 'and nothing is taken away')
        finally:
            mine.unlink()

    def test_back_and_forth(self):
        job('update', root=CARD, files='gate')
        (CARD / 'NOVA.CFG').write_bytes(b'newer')
        new = (CARD / card.LOADER).read_bytes()
        self.assertEqual(call('swap', root=CARD)['name'], 'Gate 0.4')
        self.assertEqual(((CARD / card.LOADER).read_bytes(), (CARD / 'NOVA.CFG').read_bytes()), (OLD, b'settings'))
        call('swap', root=CARD)
        self.assertEqual(((CARD / card.LOADER).read_bytes(), (CARD / 'NOVA.CFG').read_bytes()), (new, b'newer'))

    def test_off_and_on(self):
        self.assertTrue(call('pause', root=CARD, on=1)['ok'])
        self.assertFalse((CARD / card.LOADER).exists())
        self.assertEqual(call('state', 'GET')['cards'][0]['paused']['name'], 'Gate 0.4')
        self.assertTrue(call('pause', root=CARD, on=0)['ok'])
        self.assertEqual((CARD / card.LOADER).read_bytes(), OLD)
        self.assertFalse(call('pause', root=CARD, on=0)['ok'])

    def test_only_a_card_of_the_camera(self):
        for root in (SECOND, TMP, Path.home(), 'C:\\'):
            r = call('update', root=root, files='gate')
            self.assertFalse(r['ok'], root)
        self.assertEqual(files(SECOND), {})

    def test_a_bad_card_keeps_the_old_file(self):
        real, bad = card.sha, []
        def sha(p):
            if str(p).endswith('.gatetmp'):
                bad.append(p)
                return '0'
            return real(p)
        card.sha = sha
        try:
            with self.assertRaises(card.Stop):
                card.copy(tb.firmware() / card.LOADER, CARD / card.LOADER)
        finally:
            card.sha = real
        self.assertTrue(bad)
        self.assertEqual(files(CARD)[card.LOADER], OLD)
        self.assertEqual(sorted(p.name for p in CARD.iterdir()), ['DCIM', card.LOADER, 'NOVA.CFG'])

    def test_a_full_card(self):
        real = shutil.disk_usage
        shutil.disk_usage = lambda p: real(p)._replace(free=1000)
        try:
            j = job('update', root=CARD, files='gate')
        finally:
            shutil.disk_usage = real
        self.assertEqual((j['state'], j['lines'][-1]['kind']), ('failed', 'error'))
        self.assertEqual(files(CARD)[card.LOADER], OLD)

    def test_the_root_is_cleared_for_the_updater(self):
        for n in ('MYLUTS.BIN', 'NOVA.RUN', 'old.upd', 'G100DV15.bin'):
            (CARD / n).write_bytes(n.encode())
        (CARD / 'BACKUP_GATE').mkdir()
        (CARD / 'BACKUP_GATE' / 'MYLUTS.BIN').write_bytes(b'earlier')
        card.clear_root(CARD, 'BACKUP_GATE', {'not this one'})
        f = files(CARD)
        self.assertEqual({n for n in f if '/' not in n}, {'NOVA.CFG'})
        self.assertEqual((f['BACKUP_GATE/MYLUTS.BIN'], f['BACKUP_GATE/MYLUTS_1.BIN']), (b'earlier', b'MYLUTS.BIN'))
        self.assertEqual(f['BACKUP_GATE/G100DV15.bin'], b'G100DV15.bin')      # an updater we do not know is somebody's file
        self.assertEqual(f['DCIM/100_PANA/P1.JPG'], b'photo')


class Setup(Base):
    def test_the_updater_is_alone_and_checked(self):
        if not tb.assets():
            self.skipTest('no flash_assets')
        self.assertEqual(job('flash', root=CARD, step='key')['state'], 'done')
        want = {p['id']: p['sha256'] for p in json.loads((tb.INSTALLER / 'flash_manifest.json').read_text('utf8'))['packages']}
        self.assertEqual(card.sha(CARD / 'G100DV15.bin'), want['key'])
        self.assertEqual([p.name for p in CARD.iterdir() if p.suffix.lower() == '.bin'], ['G100DV15.bin'])
        self.assertEqual(job('flash', root=CARD, step='loader')['state'], 'done')
        self.assertEqual(card.sha(CARD / 'G100DV15.bin'), want['loader'])
        self.assertEqual(sorted(p.name for p in (CARD / 'BACKUP_GATE').iterdir()), [card.LOADER])
        self.assertEqual(job('update', root=CARD, files='gate')['state'], 'done')
        self.assertFalse((CARD / 'G100DV15.bin').exists())

    def test_a_damaged_updater_is_refused(self):
        d = TMP / 'data' / 'flash_assets'
        for k in ('key', 'loader', 'restore'):
            (d / k).mkdir(parents=True, exist_ok=True)
            (d / k / 'G100DV15.bin').write_bytes(b'\0' * (2 << 20))
        real, tb.assets = tb.assets, lambda: TMP / 'data'
        try:
            j = job('flash', root=CARD, step='loader')
        finally:
            tb.assets = real
            shutil.rmtree(d)
        self.assertEqual(j['state'], 'failed')
        self.assertEqual(files(CARD)[card.LOADER], OLD)
        self.assertFalse((CARD / 'G100DV15.bin').exists())

    def test_memory_in_rounds(self):
        import fake_camera
        import g100d_installer as inst
        import ram_image as ri
        for what in ('key', 'ram'):
            j = job('usb', what=what, settle=0)
            self.assertEqual(j['state'], 'done', j)
            self.assertEqual(j['result']['state'], 'installed', what)
        mem = fake_camera.MEMORY
        at = inst.KEY_RAM - inst.KEY_BLK
        self.assertEqual(bytes(mem[inst.KEY_BLK][at:at + 64]), inst.PROJECT_PUBLIC_KEY)
        self.assertEqual(bytes(mem[ri.HOOK_BLK][ri.HOOK_RAM - ri.HOOK_BLK:][:4]), ri.HOOK_PATCH_BYTES)
        self.assertEqual(job('usb', what='undo', settle=0)['result']['state'], 'undone')
        self.assertEqual(bytes(mem[ri.HOOK_BLK][ri.HOOK_RAM - ri.HOOK_BLK:][:4]), ri.EXPECT_HOOK_ORIG)

    def test_waiting_can_be_cancelled(self):
        import fake_camera
        n = len(fake_camera.WRITES)
        self.assertTrue(call('usb', what='key', settle=60)['ok'])
        self.assertFalse(call('usb', what='key', settle=0)['ok'])            # one thing at a time
        call('cancel')
        tb.Job.now.thread.join(5)
        self.assertEqual((tb.Job.now.state, len(fake_camera.WRITES)), ('cancelled', n))


class Sounds(Base):
    def setUp(self):
        super().setUp()
        shutil.rmtree(TMP / 'data' / 'sounds', ignore_errors=True)
        tb._sounds = None

    def click(self, n=20000):
        x = np.random.default_rng(3).normal(0, 1, n) * np.exp(-np.arange(n) / 900)
        x[6000:] += (np.random.default_rng(4).normal(0, 1, n) * np.exp(-np.arange(n) / 700))[:n - 6000] * .7
        return (x / np.abs(x).max() * .8).astype('<f4')

    def test_add_name_sort_remove(self):
        import make_sound as ms
        start = call('sounds', 'GET')['items']
        self.assertEqual([i['name'] for i in start], [o[0] for o in ms.OWN])
        r = call('sounds/add', body=self.click().tobytes(), name='我的很长很长的名字', speaker=1)
        self.assertTrue(r['ok'], r)
        id_ = r['id']
        self.assertEqual(r['items'][-1]['name'], '我的很长很长')                 # 19 bytes are what the camera has room for
        self.assertLessEqual(r['items'][-1]['ms']['whole'], 211)
        r = call('sounds/change', id=id_, move=-1, name='新名')
        self.assertEqual(r['items'][-2]['name'], '新名')
        d = tb.sounds().pack()
        self.assertEqual([n for n, _ in ms.unpack(d)][-2], '新名')
        import sounds
        self.assertEqual([i['id'] for i in sounds.Library(TMP / 'data' / 'sounds').items], [i['id'] for i in r['items']])      # still there next time
        a = call('sounds/wav', 'GET', id=id_, part='burst')
        with wave.open(io.BytesIO(a)) as w:
            self.assertEqual((w.getframerate(), w.getnchannels()), (48000, 1))
            self.assertGreater(w.getnframes(), 1000)
        for i in r['items']:
            r = call('sounds/change', id=i['id'], remove=1)
        self.assertEqual(r['items'], [])
        self.assertFalse(list((TMP / 'data' / 'sounds').glob('*.wav')))
        self.assertEqual(job('update', root=CARD, files='sounds')['state'], 'failed')
        self.assertEqual(len(call('sounds/back')['items']), 4)

    def test_what_cannot_be_a_sound(self):
        for body in (b'', b'123', np.zeros(5000, '<f4').tobytes(), np.full(5000, np.nan, '<f4').tobytes(), b'\0' * 300000):
            self.assertFalse(call('sounds/add', body=body, name='x', speaker=1)['ok'], len(body))
        self.assertFalse(call('sounds/add', body=self.click().tobytes(), name=' ', speaker=1)['ok'])
        n = len(call('sounds', 'GET')['items'])
        for i in range(8 - n):
            self.assertTrue(call('sounds/add', body=self.click().tobytes(), name=f's{i}', speaker=0)['ok'])
        self.assertFalse(call('sounds/add', body=self.click().tobytes(), name='nine', speaker=0)['ok'])
        self.assertLess(len(tb.sounds().pack()), 8 * 0x7800 + 1024)
        for i in call('sounds', 'GET')['items'][n:]:
            call('sounds/change', id=i['id'], remove=1)

    def test_more_recordings(self):
        more = call('sounds', 'GET')['more']
        self.assertEqual(len(more), 6)
        r = call('sounds/more', n=more[1]['n'])
        self.assertEqual((r['items'][-1]['name'], r['items'][-1]['mine'], len(r['more'])), (more[1]['name'], False, 5))
        self.assertFalse(call('sounds/more', n=more[1]['n'])['ok'])
        self.assertFalse(call('sounds/more', n=99)['ok'])
        self.assertTrue(tb.sounds().pack().startswith(b'GSND'))
        r = call('sounds/change', id=r['items'][-1]['id'], remove=1)
        self.assertEqual(len(r['more']), 6)

    def test_listening_first(self):
        a = call('sounds/try', body=self.click().tobytes(), speaker=1)
        self.assertEqual(a[:4], b'RIFF')


def cube(f):
    g = [i / 8 for i in range(9)]
    return ('LUT_3D_SIZE 9\n' + ''.join('%f %f %f\n' % f(r, gr, b) for b in g for gr in g for r in g)).encode()


def zipped(files_):
    f = io.BytesIO()
    with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files_ if isinstance(files_, list) else files_.items():
            z.writestr(n, d if isinstance(d, (bytes, str)) else json.dumps(d, ensure_ascii=False))
    return f.getvalue()


def unzipped(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return {n: z.read(n) for n in z.namelist()}


def empty_shelf():
    shutil.rmtree(TMP / 'data' / 'LUT', ignore_errors=True)
    shutil.rmtree(TMP / 'data' / 'boxes', ignore_errors=True)
    (TMP / 'data' / 'films.json').unlink(missing_ok=True)
    (TMP / 'data' / 'MYLUTS.BIN').unlink(missing_ok=True)
    tb._shelf = None


WARM, GREY, COLD = cube(lambda r, g, b: (r, g * .9, b * .7)), cube(lambda r, g, b: ((r + g + b) / 3,) * 3), cube(lambda r, g, b: (r * .8, g * .9, b))


class Luts(Base):
    def setUp(self):
        super().setUp()
        empty_shelf()

    def test_add_pack_remove(self):
        call('luts/add', body=WARM, name='01-暖.cube', group='旅行')
        call('luts/add', body=GREY, name='灰.cube', group='旅行')
        r = call('luts/add', body=b'LUT_3D_SIZE 9\n1 2 3\n', name='bad.cube', group='坏')
        self.assertEqual((r['count'], r['packed'], r['stale']), (3, [], True))
        j = job('luts/pack', root=CARD)
        self.assertEqual((j['state'], sum(l['kind'] == 'warn' for l in j['lines'])), ('done', 1), j)
        self.assertNotIn(str(TMP), json.dumps(j['lines']))
        r = call('luts', 'GET')
        self.assertEqual([(p['group'], p['name'], len(p['bands'])) for p in r['packed']], [('旅行', '暖', 3), ('旅行', '灰', 3)])
        self.assertEqual((CARD / 'MYLUTS.BIN').read_bytes(), (TMP / 'data' / 'MYLUTS.BIN').read_bytes())
        r = call('luts/remove', file='旅行/灰.cube')
        self.assertEqual(r['count'], 2)
        self.assertEqual(len(list((TMP / 'data' / 'removed').iterdir())), 1)

    def test_names_stay_inside_the_folder(self):
        before = files(TMP)
        for name, group in (('../../x.exe', ''), ('x.bat', 'a')):
            self.assertFalse(call('luts/add', body=b'1', name=name, group=group)['ok'])
        call('luts/add', body=b'1', name='..\\..\\up.cube', group='../..')
        new = set(files(TMP)) - set(before)
        self.assertTrue(all(n.startswith('data/LUT/') for n in new), new)
        self.assertFalse(call('luts/remove', file='../config.json')['ok'])
        for n in new:
            (TMP / n).unlink()


    def test_the_films_of_the_app(self):
        self.assertTrue(call('luts', 'GET')['films'])
        r = call('luts/films')
        self.assertEqual((r['added'], r['there'], r['count'], r['films']), (29, 0, 29, False))
        all_ = [l for g in r['groups'] for l in g['luts']]
        self.assertTrue(all(len(l['bands']) == 3 and not l['private'] for l in all_))        # the tables came with the toolbox, none is stale
        self.assertFalse([l['name'] for l in all_ if re.search('[\u0400-\u04ff]', l['name'])])   # letters the camera has not
        r = call('luts/films')
        self.assertEqual((r['added'], r['there'], r['count']), (0, 29, 29))
        t = time.time()
        self.assertEqual(job('luts/pack')['state'], 'done')
        self.assertLess(time.time() - t, 8)
        self.assertEqual(len(luts.parse((TMP / 'data' / 'MYLUTS.BIN').read_bytes())), 29)
        r = call('luts/remove', file=r['groups'][0]['name'])
        self.assertTrue(r['films'] and r['count'] < 29)

    def test_world_curated_luts_and_custom_box_covers(self):
        self.assertTrue(call('luts', 'GET')['world'])
        r = call('luts/world')
        self.assertEqual((r['added'], r['there'], r['count'], r['world']), (102, 0, 102, False))
        all_ = [l for g in r['groups'] for l in g['luts']]
        self.assertEqual(len(r['groups']), 14)
        names = {l['name'] for l in all_}
        self.assertTrue({'富士 Fortia SP', '安大略湖', '大地青绿', '柯达 CP200', '富士 C200'}.issubset(names))
        self.assertTrue(all(len(l['bands']) == 3 and not l['private'] and l.get('box', '').startswith('data:image/png;base64,') for l in all_))
        t = time.time()
        self.assertEqual(job('luts/pack')['state'], 'done')
        self.assertLess(time.time() - t, 12)
        parsed = luts.parse((TMP / 'data' / 'MYLUTS.BIN').read_bytes())
        self.assertEqual(len(parsed), 102)
        raw = luts.parse_raw((TMP / 'data' / 'MYLUTS.BIN').read_bytes())
        self.assertTrue(all(len(e['box']) == luts.lut_box.REC and len(e['big']) == luts.lut_box.REC_BIG for e in raw))
        self.assertEqual(luts.build_raw(raw), (TMP / 'data' / 'MYLUTS.BIN').read_bytes())
        ours = luts.parse_raw((tb.RELEASE / 'MYLUTS.BIN').read_bytes())       # the one that comes with the firmware: the same LUTs
        key = lambda e: (e['group'], e['name'])
        self.assertEqual({key(e): (e['tables'], e['box'], e['big'], e['tone']) for e in raw}, {key(e): (e['tables'], e['box'], e['big'], e['tone']) for e in ours})
        # a Gate before 1.2 reads 96 at most: nothing is written that it would not show
        j = job('luts/pack', root=CARD)
        self.assertEqual((j['state'], (CARD / 'MYLUTS.BIN').exists()), ('failed', False), j)
        self.assertIn('96', j['lines'][-1]['zh'])
        j = job('update', root=CARD, files='luts')
        self.assertEqual((j['state'], (CARD / 'MYLUTS.BIN').exists()), ('failed', False), j)
        (CARD / 'MYLUTS.BIN').write_bytes(luts.build_raw(raw[:96]))
        self.assertEqual(job('update', root=CARD, files='gate,luts')['state'], 'done')
        self.assertEqual(card.count(CARD / 'MYLUTS.BIN'), 102)
        # back to the old version: its own pack comes back with it, and forth again
        self.assertEqual((call('swap', root=CARD)['name'], card.count(CARD / 'MYLUTS.BIN')), ('Gate 0.4', 96))
        self.assertTrue(all(p.get('box', '').startswith('data:image/png;base64,') for p in parsed))
        # Custom upload & clear on one LUT
        target = all_[0]['file']
        old_uri = all_[0]['box']
        self.assertFalse(call('luts/box', body=b'short', file=target)['ok'])
        self.assertFalse(call('luts/box', body=bytes(48 * 64 * 3), file=target)['ok'])
        rgb = np.full((128, 96, 3), (220, 40, 160), np.uint8).tobytes()
        u = call('luts/box', body=rgb, file=target)
        self.assertEqual(sorted(p.stat().st_size for p in (TMP / 'data' / 'boxes').glob(tb.shelf().sha(tb.shelf().path(target)) + '.*')), [luts.lut_box.REC, luts.lut_box.REC_BIG])
        self.assertTrue(u['ok'] and u['hasBox'] and u['stale'])
        new_uri = next(l['box'] for g in u['groups'] for l in g['luts'] if l['file'] == target)
        self.assertNotEqual(new_uri, old_uri)
        c = call('luts/box', body=b'', file=target)
        self.assertTrue(c['ok'] and not c['hasBox'])
        self.assertNotIn('box', next(l for g in c['groups'] for l in g['luts'] if l['file'] == target))

    def test_a_film_pack(self):
        sheet = {'form': 1, 'id': 'x', 'name': '某包', 'shareable': False, 'credits': [{'key': 'a', 'who': 'Someone', 'licence': 'CC0', 'link': ''}], 'films': [
            {'file': 'a/F1.cube', 'title': '暖', 'drawer': '一', 'input': 'F_LOG2', 'credit': 'a'}, {'file': 'a/FLog_to_X.cube', 'title': '冷', 'drawer': '一', 'input': 'AUTO'},
            {'file': 'a/N.cube', 'title': '灰', 'drawer': '二', 'input': 'N_LOG'}]}
        body = zipped({'top/gate-pack.json': sheet, 'top/a/F1.cube': WARM, 'top/a/FLog_to_X.cube': COLD, 'top/a/N.cube': GREY, '__MACOSX/top/a/._N.cube': b'x', 'top/readme.txt': 'x'})
        r = call('luts/add', body=body, name='p.ZIP')
        self.assertEqual({g['name']: [l['name'] for l in g['luts']] for g in r['groups']}, {'一': ['冷', '暖'], '二': ['灰']})
        self.assertTrue(all(l['private'] for g in r['groups'] for l in g['luts']))
        root = TMP / 'data' / 'LUT'
        self.assertEqual([tb.shelf().kind(root / x) for x in ('一/暖.cube', '一/冷.cube', '二/灰.cube')], ['flog2', 'flog', luts.UNFIT])      # as the pack says, though the new names do not
        j = job('luts/pack')
        self.assertEqual((j['state'], [l['kind'] for l in j['lines']]), ('done', ['warn', 'ok']), j)
        self.assertEqual([l['name'] for l in luts.packed(TMP / 'data' / 'MYLUTS.BIN')], ['冷', '暖'])
        self.assertEqual(luts.Shelf(tb.lut_folder, TMP / 'data').about(root / '一' / '暖.cube')['credit']['who'], 'Someone')      # still known next time

    def test_archives_from_strangers(self):
        before = files(TMP)
        odd = io.BytesIO()
        with zipfile.ZipFile(odd, 'w') as z:
            z.writestr('a.cube', WARM)
        broken = bytearray(odd.getvalue())
        broken[200] ^= 1                                 # one bit of the LUT: its CRC no longer fits
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            twice = zipped([('a.cube', WARM), ('a.cube', COLD)])
        for body in (b'', b'PK', bytes(broken), twice, zipped({'../a.cube': WARM}), zipped({'/a.cube': WARM}), zipped({'C:/a.cube': WARM}), zipped({'x/../../a.cube': WARM}), zipped({'a.txt': 'x'}),
                     zipped({f'{i}.cube': b'x' for i in range(321)}), zipped({f'{i}.txt': b'x' for i in range(1025)}), zipped({'a.cube': b'\0' * (luts.ONE + 1)}), zipped({'a.cube': WARM, 'gate-pack.json': '[1]'}),
                     zipped({'a.cube': WARM, 'gate-pack.json': {'form': 2}})):
            r = call('luts/add', body=body, name='x.zip')
            self.assertFalse(r['ok'], body[:60])
            self.assertTrue(r['zh'] and r['en'])
        self.assertEqual(set(files(TMP)) - set(before), set())


class Packages(Base):
    """What one person makes is what another one opens."""

    def setUp(self):
        super().setUp()
        empty_shelf()
        shutil.rmtree(TMP / 'data' / 'packages', ignore_errors=True)
        tb._packs = None
        call('sounds/back')
        call('luts/films')
        call('luts/add', body=WARM, name='我的暖.cube', group='我自己的一个很长很长的系列名字')

    def make(self, **d):
        items = call('sounds', 'GET')['items']
        d = {'name': '周末散步', 'author': '小林', 'note': '白天用晴天', 'share': True, 'files': True, 'sounds': [items[0]['id'], items[2]['id']],
             'luts': ['晴天/Azure 100.cube', '北方/白夜.cube', '我自己的一个很长很长的系列名字/我的暖.cube'], **d}
        return job('packs/make', body=json.dumps(d))

    def made(self, j):
        self.assertEqual(j['state'], 'done', j)
        return (TMP / 'data' / 'packages' / j['result']['file']).read_bytes()

    def app(self, data):
        """The rules by which the app GATE takes a pack (FilmPack.kt, PersonalLutImport.kt), written down once more."""
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            all_ = z.infolist()
            self.assertLessEqual(len(all_), 1024)
            self.assertLessEqual(len(data), 128 << 20)
            for i in all_:
                n = i.filename
                self.assertFalse(not n or len(n) > 1024 or n.startswith('/') or '\\' in n or ':' in n or re.search('[\0-\x1f\x7f\u202a-\u202e\u2066-\u2069]', n) or any(p in ('', '.', '..') or len(p) > 255 for p in n.removesuffix('/').split('/')), n)
                self.assertTrue(n.isascii() or i.flag_bits & 0x800, n)                        # marked as UTF-8
            tables = {i.filename for i in all_ if i.filename.lower().endswith(('.cube', '.vlt', '.3dl'))}
            self.assertTrue(1 <= len(tables) <= 320)
            sheets = [i.filename for i in all_ if i.filename.split('/')[-1] == 'gate-pack.json' and i.filename.count('/') <= 1]
            self.assertEqual(sheets, ['gate-pack.json'])
            d = json.loads(z.read('gate-pack.json').decode('utf8'))
        self.assertEqual(d['form'], 1)
        for k, n in (('id', 60), ('name', 40), ('note', 120)):
            self.assertTrue(0 < len(d[k]) <= n, k)
        keys = {c['key'] for c in d['credits']}
        self.assertEqual({f['file'] for f in d['films']}, tables)
        for f in d['films']:
            self.assertTrue(0 < len(f['drawer']) <= 12 and 0 < len(f['title']) <= 40 and len(f.get('about', '')) <= 60 and 0 <= f['strength'] <= 1 and f.get('credit', next(iter(keys), '')) in keys | {''}, f)
            self.assertIn(f['input'], {'AUTO', 'SRGB', *luts.KIND, *luts.OTHER})
        return d

    def test_made_and_opened(self):
        gate_ver = card.version_of(tb.firmware() / card.LOADER)['name']
        rgb = np.full((128, 96, 3), (40, 180, 120), np.uint8).tobytes()
        self.assertTrue(call('luts/box', body=rgb, file='晴天/Azure 100.cube')['ok'])
        j = self.make()
        data = self.made(j)
        self.assertEqual(j['result']['file'], f'周末散步 {gate_ver}.zip')
        z = unzipped(data)
        self.assertEqual({n for n in z if n.startswith('SD/')}, {'SD/G100DLDR.BIN', 'SD/NOVALUTS.BIN', 'SD/GATESKIN.BIN', 'SD/MYLUTS.BIN', 'SD/SHUTTER.SND'})
        m = json.loads(z['gate-firmware.json'])
        self.assertEqual((set(m['files']), set(m['more'])), ({'G100DLDR.BIN', 'NOVALUTS.BIN', 'MYLUTS.BIN', 'SHUTTER.SND'}, {'GATESKIN.BIN'}))      # older toolboxes open it too
        self.assertEqual(z['SD/G100DLDR.BIN'], (tb.firmware() / card.LOADER).read_bytes())
        self.assertTrue({'许可/Gate-LICENSE.txt', '许可/NOVA-LICENSE.txt', '许可/THIRD_PARTY_NOTICES.md', '许可/shutter-sounds.md', '许可/GateSkin-Fonts-OFL.txt', '说明.txt'} <= set(z))
        d = self.app(data)
        self.assertEqual((d['name'], d['shareable'], len(d['films'])), ('周末散步', True, 3))
        by = {c['key']: c for c in d['credits']}
        self.assertTrue(all(by[f['credit']]['licence'].startswith('CC BY') for f in d['films'] if 'credit' in f))
        self.assertEqual(sum('credit' in f for f in d['films']), 2)
        north = next(f for f in d['films'] if '白夜' in f['file'])
        self.assertRegex(north['title'], '[\u0400-\u04ff]')                                 # its own name on the phone, a Chinese one in the camera
        text = z['说明.txt'].decode('utf-8-sig')
        for want in ('源码公开、免费使用，不能出售', 'CC BY', '3 个 LUT，2 个快门声', '小林'):
            self.assertIn(want, text)
        self.assertNotIn(str(TMP), text)
        self.assertNotIn(Path.home().name, json.dumps({n: v.decode('utf8', 'replace') for n, v in z.items() if n.endswith(('.json', '.txt'))}))
        # somebody else, with an empty toolbox
        empty_shelf()
        shutil.rmtree(TMP / 'data' / 'packages')
        tb._packs = None
        p = call('packs/open', body=data)
        self.assertEqual((p['ok'], p['name'], p['author'], p['nLuts'], p['nSounds'], p['same'], p['files'], p['shareable']), (True, '周末散步', '小林', 3, 2, True, 3, True))
        self.assertEqual(sorted(l['name'] for l in p['luts']), ['Azure 100', '我的暖', '白夜'])
        self.assertTrue(next(l for l in p['luts'] if l['name'] == 'Azure 100').get('box', '').startswith('data:image/png;base64,'))
        self.assertTrue(all(len(l['bands']) == 3 for l in p['luts']) and all(len(s['peaks']) == 160 for s in p['sounds']))
        self.assertEqual(call('packs/open', body=data)['file'], p['file'])                    # the same file is not kept twice
        self.assertEqual([i['name'] for i in call('packs', 'GET')['items']], ['周末散步'])
        a = call('packs/sound', 'GET', file=p['file'], n=1, part='burst')
        self.assertEqual(a[:4], b'RIFF')
        self.assertFalse(json.loads(http_('GET', '/api/packs/sound?file=x.zip&n=0')[1])['ok'])
        for i in call('sounds', 'GET')['items'][:2]:
            call('sounds/change', id=i['id'], remove=1)
        r = call('packs/take', file=p['file'])
        self.assertEqual((r['luts'], r['sounds'], r['left']), (3, 1, 0))
        taken_luts = call('luts', 'GET')
        self.assertEqual({g['name'] for g in taken_luts['groups']}, {'晴天', '北方', '我自己的一个很长很长的系列名字'})        # the series are as the maker had them
        self.assertTrue(next(l for g in taken_luts['groups'] for l in g['luts'] if l['name'] == 'Azure 100').get('box', '').startswith('data:image/png;base64,'))
        r = call('packs/take', file=p['file'])
        self.assertEqual((r['luts'], r['sounds']), (0, 0))
        call('packs/remove', file=p['file'])
        self.assertEqual(call('packs', 'GET')['items'], [])

    def test_onto_a_card_and_back(self):
        name = self.make()['result']['file']
        (CARD / 'MYLUTS.BIN').write_bytes(b'mine')
        (CARD / 'PROBE.REQ').write_bytes(b'')
        self.assertFalse(call('packs/install', root=SECOND, file=name)['ok'])
        self.assertEqual(job('packs/install', root=CARD, file=name)['state'], 'done')
        z, f = unzipped((TMP / 'data' / 'packages' / name).read_bytes()), files(CARD)
        for n in ('G100DLDR.BIN', 'NOVALUTS.BIN', 'GATESKIN.BIN', 'MYLUTS.BIN', 'SHUTTER.SND'):
            self.assertEqual(f[n], z['SD/' + n], n)
        self.assertEqual((f['BACKUP_LDR/G100DLDR_prev.BIN'], f['BACKUP_LDR/MYLUTS_prev.BIN'], f['NOVA.CFG'], f['DCIM/100_PANA/P1.JPG']), (OLD, b'mine', b'settings', b'photo'))
        self.assertNotIn('PROBE.REQ', f)
        s = call('state', 'GET')
        self.assertEqual((s['pack'], s['cards'][0]['before']), ('周末散步', ['MYLUTS.BIN']))
        call('swap', root=CARD, looks=1)
        self.assertEqual(((CARD / 'MYLUTS.BIN').read_bytes(), files(CARD)['BACKUP_LDR/MYLUTS_prev.BIN']), (b'mine', z['SD/MYLUTS.BIN']))
        self.assertEqual((CARD / card.LOADER).read_bytes(), z['SD/G100DLDR.BIN'])             # the firmware stays
        self.assertEqual(job('luts/pack', root=CARD)['state'], 'done')
        self.assertEqual(call('state', 'GET')['pack'], '')

    def test_the_firmware_of_a_stranger_stays_out(self):
        z = unzipped(self.made(self.make()))
        own = z['SD/G100DLDR.BIN']
        z['SD/G100DLDR.BIN'] = evil = OLD + b'evil'
        m = json.loads(z['gate-firmware.json'])
        m['files']['G100DLDR.BIN'] = {'size': len(evil), 'sha256': hashlib.sha256(evil).hexdigest()}
        m['name'], m['gate'] = '..\\..\\<b>x</b>\u202e', 'Gate 9'
        p = call('packs/open', body=zipped({**z, 'gate-firmware.json': m}))
        self.assertTrue(p['ok'], p)
        self.assertEqual((p['same'], p['gate']), (False, 'Gate 9'))
        self.assertTrue((TMP / 'data' / 'packages' / p['file']).is_file())
        self.assertNotIn('\u202e', p['name'])
        self.assertEqual(job('packs/install', root=CARD, file=p['file'])['state'], 'done')
        self.assertEqual((CARD / card.LOADER).read_bytes(), own)
        self.assertFalse([n for n, d in files(CARD).items() if d == evil])

    def test_what_is_not_opened(self):
        z = unzipped(self.made(self.make()))
        m = json.loads(z['gate-firmware.json'])
        def signed(name, d, **more):
            return zipped({**z, f'SD/{name}': d, 'gate-firmware.json': {**m, 'files': {**m['files'], name: {'size': len(d), 'sha256': hashlib.sha256(d).hexdigest()}}, **more}})
        t, s = z['SD/MYLUTS.BIN'], z['SD/SHUTTER.SND']
        def at(d, pos, fmt, v):
            d = bytearray(d)
            struct.pack_into(fmt, d, pos, v)
            return bytes(d)
        groups = struct.unpack_from('<H', t, 8)[0]
        entry, snd = 16 + 20 * groups, 16
        cases = {
            'not a zip': b'hello', 'no sheet': zipped({k: v for k, v in z.items() if k != 'gate-firmware.json' and not k.startswith('LUT/')}),
            'a film pack': zipped({'a/x.cube': WARM}), 'changed': zipped({**z, 'SD/MYLUTS.BIN': at(t, len(t) // 2, 'B', 1)}), 'missing': zipped({k: v for k, v in z.items() if k != 'SD/SHUTTER.SND'}),
            'other camera': zipped({**z, 'gate-firmware.json': {**m, 'camera': 'DC-G9 V2.5'}}), 'newer form': zipped({**z, 'gate-firmware.json': {**m, 'form': 2}}), 'sheet is a list': zipped({**z, 'gate-firmware.json': [1]}),
            'files is a list': zipped({**z, 'gate-firmware.json': {**m, 'files': [1]}}), 'more on the card': signed('AUTORUN.BIN', b'x'), 'a path': signed('../x', b'x'), 'large': signed('MYLUTS.BIN', b'\0' * (5 << 20)),
            'too many LUTs': signed('MYLUTS.BIN', at(t, 6, '<H', 129)), 'table outside': signed('MYLUTS.BIN', at(t, entry + 22, '<H', 60000)), 'series outside': signed('MYLUTS.BIN', at(t, entry + 20, 'B', 16)),
            'cut off': signed('MYLUTS.BIN', t[:3000]), 'colour outside': signed('MYLUTS.BIN', at(t, struct.unpack_from('<I', t, 12)[0] + 5, 'B', 64)), 'name without end': signed('MYLUTS.BIN', at(t, entry, '20s', b'x' * 20)),
            'too many sounds': signed('SHUTTER.SND', at(s, 6, '<H', 9)), 'sound outside': signed('SHUTTER.SND', at(s, snd + 20, '<I', 1 << 30)), 'sound too long': signed('SHUTTER.SND', at(s, snd + 24, '<I', 0x7802)),
            'part outside': signed('SHUTTER.SND', at(s, snd + 32, '<I', 0x7802)), 'empty': signed('SHUTTER.SND', b''),
            'bad box footer': signed('MYLUTS.BIN', t[:-32] + b'GBOX' + struct.pack('<I2H', 999999, 3, 0) + t[-32:]),
            'bad box offset': signed('MYLUTS.BIN', t[:-32] + struct.pack('<3I', 9999, 0, 0) + b'GBOX' + struct.pack('<I2H', 12, 3, 0) + t[-32:]),
        }
        have = files(TMP)
        for what, body in cases.items():
            r = call('packs/open', body=body)
            self.assertFalse(r['ok'], what)
            self.assertTrue(r['zh'] and r['en'], what)
        self.assertEqual(set(files(TMP)) - set(have) - {'data/error.txt'}, set())
        self.assertFalse((TMP / 'data' / 'error.txt').exists() and 'packs' in (TMP / 'data' / 'error.txt').read_text('utf8'), 'refused by accident, not by a check')
        for name in ('../config.json', 'nothing.zip', '../../x.zip'):
            for path in ('packs/take', 'packs/remove'):
                self.assertFalse(call(path, file=name)['ok'])
            self.assertEqual(job('packs/install', root=CARD, file=name)['state'], 'failed')
        self.assertEqual(files(CARD)[card.LOADER], OLD)

    def test_what_cannot_be_shared(self):
        sheet = {'form': 1, 'id': 'x', 'name': '自用包', 'shareable': False, 'films': [{'file': 'a.cube', 'title': '私', 'drawer': '私'}]}
        call('luts/add', body=zipped({'gate-pack.json': sheet, 'a.cube': COLD}), name='x.zip')
        j = self.make(luts=['私/私.cube'])
        self.assertEqual(j['state'], 'failed', j)
        self.assertEqual(files(TMP / 'data' / 'packages'), {})
        data = self.made(self.make(luts=['私/私.cube'], share=False))
        self.assertFalse(self.app(data)['shareable'])
        self.assertIn('请只自己用', unzipped(data)['说明.txt'].decode('utf-8-sig'))
        empty_shelf()
        p = call('packs/open', body=data)
        call('packs/take', file=p['file'])
        self.assertTrue(call('luts', 'GET')['groups'][0]['luts'][0]['private'])               # it stays private with the next person

    def test_only_a_part(self):
        data = self.made(self.make(luts=[], name='只有声音'))
        z = unzipped(data)
        self.assertEqual((len([n for n in z if n.startswith('LUT/')]), 'gate-pack.json' in z, 'SD/MYLUTS.BIN' in z), (0, False, False))
        (CARD / 'MYLUTS.BIN').write_bytes(b'mine')
        p = call('packs/open', body=data)
        job('packs/install', root=CARD, file=p['file'])
        self.assertEqual((CARD / 'MYLUTS.BIN').read_bytes(), b'mine')
        z = unzipped(self.made(self.make(sounds=[], files=False, name='只有 LUT', author='', note='')))
        self.assertFalse([n for n in z if n.startswith('LUT/') or n in ('gate-pack.json', 'SD/SHUTTER.SND')])
        for bad in ({'name': ' '}, {'luts': [], 'sounds': []}, {'luts': ['../config.json']}, {'luts': ['nothing.cube']}):
            self.assertEqual(self.make(**bad)['state'], 'failed', bad)
        gate_ver = card.version_of(tb.firmware() / card.LOADER)['name']
        self.assertEqual(self.make()['result']['file'], f'周末散步 {gate_ver}.zip')
        self.assertEqual(self.make()['result']['file'], f'周末散步 {gate_ver} 2.zip')

    def test_long_names(self):
        for i, n in enumerate(('Kodak Portra 400 VC warm', 'Kodak Portra 400 VC cold', 'a  b   c', '一二三四五六七八')):
            call('luts/add', body=[WARM, COLD, GREY, cube(lambda r, g, b: (r, g, b))][i], name=n + '.cube', group='Very long name of a series')
        s = 'Very long name of a series/'
        data = self.made(self.make(luts=[s + n + '.cube' for n in ('Kodak Portra 400 VC warm', 'Kodak Portra 400 VC cold', 'a b c', '一二三四五六七八')], name='长' * 50, note='注' * 200))
        self.app(data)
        self.assertEqual(sorted(l['name'] for l in call('packs/open', body=data)['luts']), ['Kodak Portra 400 2', 'Kodak Portra 400 VC', 'a b c', '一二三四五六'])



class English(Base):
    def setUp(self):
        super().setUp()
        empty_shelf()
        self.addCleanup(tb.remember, words='', lang='zh')

    def test_the_edition_follows_the_window_until_it_is_chosen(self):
        tb.remember(words='', lang='zh')
        self.assertEqual((call('state', 'GET')['words'], call('state', 'GET')['firmware']['words']), ('zh', 'zh'))
        call('lang', lang='en')
        self.assertEqual((call('state', 'GET')['words'], call('state', 'GET')['firmware']['words']), ('en', 'en'))
        call('words', words='zh')
        self.assertEqual((call('state', 'GET')['lang'], call('state', 'GET')['firmware']['words']), ('en', 'zh'))

    def test_the_english_edition_onto_a_card_and_back(self):
        zh, en = tb.RELEASE, tb.RELEASE.with_name(tb.RELEASE.name + '-en')
        for words, where in (('en', en), ('zh', zh)):
            call('words', words=words)
            self.assertEqual(job('update', root=CARD, files='gate,luts,sounds')['state'], 'done')
            f = files(CARD)
            for n in (card.LOADER, 'MYLUTS.BIN', 'NOVALUTS.BIN', 'GATESKIN.BIN'):
                self.assertEqual(f[n], (where / n).read_bytes(), (words, n))
            self.assertEqual(call('state', 'GET')['cards'][0]['gate']['words'], words)
            if words == 'en':
                self.assertNotEqual(f['MYLUTS.BIN'], (zh / 'MYLUTS.BIN').read_bytes())
                self.assertEqual([n for n, _ in make_sound.unpack((CARD / 'SHUTTER.SND').read_bytes())], ['Leica M11', 'Leica M11 Short', 'Hasselblad 500C', 'Leaf Shutter'])
                self.assertIn('Nikon Z f', [m['name'] for m in call('sounds', 'GET')['more']])

    def test_our_luts_have_english_names_and_others_keep_theirs(self):
        call('words', words='en')
        r = call('luts/world')
        names = [l['name'] for g in r['groups'] for l in g['luts']]
        self.assertEqual((len(names), len(set(names))), (102, 102))
        self.assertTrue(all(x.isascii() for x in names + [g['name'] for g in r['groups']]), names)
        self.assertTrue({'Fujicolor C200', 'Kodak ColorPlus 200', 'Ontario'} <= set(names))
        empty_shelf()
        call('words', words='zh')                    # put on the shelf and packed in Chinese, written in English
        call('luts/films')
        self.assertTrue(call('luts/add', body=WARM, name='我的黄昏.cube', group='日常')['ok'])
        self.assertEqual(job('luts/pack')['state'], 'done')
        call('words', words='en')
        self.assertEqual(job('update', root=CARD, files='gate,luts')['state'], 'done')
        was, now = luts.parse_raw((TMP / 'data' / 'MYLUTS.BIN').read_bytes()), luts.parse_raw((CARD / 'MYLUTS.BIN').read_bytes())
        self.assertEqual([(e['tables'], e['box'], e['big'], e['tone']) for e in was], [(e['tables'], e['box'], e['big'], e['tone']) for e in now])
        self.assertEqual([e['name'] for e in now if not e['name'].isascii()], ['我的黄昏'])
        self.assertEqual({e['group'] for e in now}, {'Sunny', 'Everyday', 'Photo Paper', 'Night', 'North', 'Black & White'})
        self.assertIn('White Nights', [e['name'] for e in now])


class Window(Base):
    def test_only_the_window_gets_in(self):
        for path in ('/api/state', '/api/sounds'):
            self.assertEqual(http_('GET', path, key=None)[0], 403)
            self.assertEqual(http_('GET', path, key='wrong')[0], 403)
            self.assertEqual(http_('GET', path, host=f'evil.example:{PORT}')[0], 403)
        self.assertEqual(http_('GET', '/', host='evil.example')[0], 403)
        self.assertEqual(http_('POST', f'/api/update?root={CARD}&files=gate', key=None)[0], 403)
        self.assertEqual(files(CARD)[card.LOADER], OLD)
        for path in ('/gate_toolbox.py', '/../card.py', '/data/config.json', '/api/nothing'):
            self.assertEqual(http_('GET', path)[0], 404, path)
        self.assertEqual(SERVER.server_address[0], '127.0.0.1')

    def test_the_pages_are_there(self):
        for path in tb.WEB:
            status, data, _ = http_('GET', path, key=None)
            self.assertEqual((status, bool(data)), (200, True), path)

    def test_language_and_report(self):
        call('lang', lang='en')
        self.assertEqual(call('state', 'GET')['lang'], 'en')
        for line, want in (('SND=8123ABCD,12,0001', True), ('x\nSND=050300C0,0,2580,2580', True), ('SND=00000000,0,0000', False), ('nothing', None)):
            (CARD / 'PROBE.TXT').write_text(line, 'utf8')
            (CARD / 'PROBE.REQ').write_bytes(b'')
            self.assertIs(call('probe', 'GET', root=CARD)['sound'], want)
            self.assertFalse((CARD / 'PROBE.REQ').exists())                                   # or the camera would write it at every start


class CardLutManager(Base):
    def setUp(self):
        super().setUp()
        empty_shelf()
        (CARD / 'MYLUTS.BIN').unlink(missing_ok=True)
        shutil.rmtree(CARD / 'LUTS', ignore_errors=True)
        for f in CARD.glob('*.CUB'):
            f.unlink(missing_ok=True)

    def test_inspect_append_and_remove_preserving_card_only_luts(self):
        # Seed SD card with two LUTs + a custom GBOX cover, then wipe PC shelf so these LUTs exist ONLY on SD card!
        call('luts/add', body=WARM, name='暖阳.cube', group='旧系列')
        call('luts/add', body=GREY, name='银盐.cube', group='旧系列')
        rgb = np.full((128, 96, 3), (220, 60, 40), np.uint8)
        call('luts/box', body=rgb.tobytes(), file='旧系列/暖阳.cube')
        self.assertEqual(job('luts/pack', root=CARD)['state'], 'done')
        # Add standalone direct-read root .CUB and \LUTS\ .VLT
        (CARD / 'FAST01.CUB').write_text('TITLE "Quick Street"\nLUT_3D_SIZE 2\n' + '0 0 0\n' * 8, 'utf8')
        (CARD / 'LUTS').mkdir(exist_ok=True)
        (CARD / 'LUTS' / 'NIGHT01.VLT').write_text('# Panasonic VLT\nVLT_3D_SIZE 2\n' + '0 0 0\n' * 8, 'utf8')
        empty_shelf()

        inv = call('card/luts', 'GET', root=CARD)
        self.assertEqual((inv['count'], inv['groupCount']), (2, 1))
        self.assertTrue(inv['groups'][0]['luts'][0].get('box') or inv['groups'][0]['luts'][1].get('box'))
        self.assertEqual([d['rel'] for d in inv['direct']], ['FAST01.CUB', 'LUTS/NIGHT01.VLT'])
        self.assertEqual(inv['direct'][0]['name'], 'Quick Street')

        # Append a brand-new LUT from PC shelf -> MUST preserve the card-only '旧系列' LUTs AND their GBOX cover!
        call('luts/add', body=COLD, name='新蓝.cube', group='新系列')
        j = job('card/luts/add', root=CARD, body=json.dumps({'files': ['新系列/新蓝.cube']}).encode())
        self.assertEqual(j['state'], 'done', j)
        inv2 = call('card/luts', 'GET', root=CARD)
        self.assertEqual((inv2['count'], inv2['groupCount']), (3, 2))
        self.assertEqual([g['name'] for g in inv2['groups']], ['旧系列', '新系列'])
        warm_item = next(l for l in inv2['groups'][0]['luts'] if l['name'] == '暖阳')
        self.assertTrue(warm_item.get('box'), 'card-only GBOX cover must survive append')

        # Remove single LUT by index -> old pack backed up in BACKUP_LDR, remaining 2 survive cleanly
        inv3 = call('card/luts/remove', root=CARD, body=json.dumps({'index': warm_item['index']}).encode())
        self.assertEqual(inv3['count'], 2)
        self.assertTrue((CARD / card.BACKUP / 'MYLUTS_prev.BIN').is_file())

        # Remove whole series -> only 1 LUT left
        inv4 = call('card/luts/remove', root=CARD, body=json.dumps({'group': '旧系列'}).encode())
        self.assertEqual((inv4['count'], inv4['groupCount']), (1, 1))
        self.assertEqual(inv4['groups'][0]['name'], '新系列')

        # Remove standalone direct-read .CUB
        inv5 = call('card/luts/remove', root=CARD, body=json.dumps({'direct': 'FAST01.CUB'}).encode())
        self.assertEqual([d['rel'] for d in inv5['direct']], ['LUTS/NIGHT01.VLT'])
        self.assertFalse((CARD / 'FAST01.CUB').exists())

        # Path traversal attempt on direct remove must fail cleanly
        self.assertFalse(call('card/luts/remove', root=CARD, body=json.dumps({'direct': '../outside.cub'}).encode())['ok'])

        # Remove final MYLUTS.BIN entry -> removes MYLUTS.BIN cleanly while keeping backup
        inv6 = call('card/luts/remove', root=CARD, body=json.dumps({'index': 0}).encode())
        self.assertEqual((inv6['count'], inv6['hasPack']), (0, False))
        self.assertFalse((CARD / 'MYLUTS.BIN').exists())

    def test_builtin_film_shelf_mask_and_fnv_checksum(self):
        # all eight series are shown as long as NOVA.CFG says nothing
        inv = call('card/luts', 'GET', root=CARD)
        self.assertEqual((inv['builtinMask'], inv['builtInCount']), (255, 47))
        self.assertEqual([s['zh'] for s in inv['builtinShelves']], ['LUMIX', '柯达', '富士胶卷', '富士直出', '小众胶卷', '拍立得', '黑白', '电影'])
        # Hide all built-in films (mask=0) -> writes valid FNV-1a v2 NOVA.CFG + NOVA.NEW
        inv0 = call('card/builtin', root=CARD, body=json.dumps({'mask': 0}).encode())
        self.assertEqual((inv0['builtinMask'], inv0['builtInCount']), (0, 0))
        raw = (CARD / 'NOVA.CFG').read_bytes()
        self.assertTrue(luts._cfg_valid_bytes(raw) and b'\nfilms=0\n' in raw)
        self.assertEqual((CARD / 'NOVA.NEW').read_bytes(), raw)
        # LUMIX only (mask=1), and the other settings of NOVA.CFG stay
        inv1 = call('card/builtin', root=CARD, body=json.dumps({'mask': 1}).encode())
        self.assertEqual((inv1['builtinMask'], inv1['builtInCount']), (1, 6))
        raw2 = (CARD / 'NOVA.CFG').read_bytes()
        self.assertTrue(luts._cfg_valid_bytes(raw2) and b'\nfilms=1\n' in raw2 and b'\nopen_combo=1\n' in raw2)
        # what Gate 1.2 wrote: its groups are not the series of today, only "none" and "LUMIX only" mean the same
        for old, now in ((0, 0), (16, 1), (127, 255), (5, 255)):
            text = raw2[:-18].replace(b'\nfilms=1\n', b'\nbuiltin=%d\n' % old)
            for n in ('NOVA.CFG', 'NOVA.NEW'):
                (CARD / n).write_bytes(text + b'#fnv=%08X\nend\n' % luts._cfg_fnv(text))
            self.assertEqual(call('card/luts', 'GET', root=CARD)['builtinMask'], now, old)
        # Out-of-range mask rejected cleanly
        self.assertFalse(call('card/builtin', root=CARD, body=json.dumps({'mask': 999}).encode())['ok'])

    def test_gate_shot_log_match_and_lossless_export(self):
        """Scheme A: match SD:\\DCIM photos against SD:\\GATE_LOG.TXT by EXIF DateTimeOriginal, export `[LUT]` copies + lossless JPEG COM marker, leave SD:\\DCIM untouched."""
        def make_exif_jpg(dt_str):
            # Minimal valid JPEG with APP1 Exif (DateTimeOriginal 0x9003 in ExifIFD) + SOS + EOI
            dt_b = dt_str.encode('ascii') + b'\x00'
            # TIFF little-endian: header(8) + IFD0(2+12+4=18) -> ExifIFD at 26 (2+12+4=18) -> dt string at 44
            tiff = (b'II' + struct.pack('<HI', 42, 8) +
                    struct.pack('<H', 1) + struct.pack('<HHII', 0x8769, 4, 1, 26) + struct.pack('<I', 0) +
                    struct.pack('<H', 1) + struct.pack('<HHII', 0x9003, 2, len(dt_b), 44) + struct.pack('<I', 0) +
                    dt_b)
            app1 = b'Exif\x00\x00' + tiff
            return b'\xff\xd8\xff\xe1' + struct.pack('>H', len(app1) + 2) + app1 + b'\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00ABCD\xff\xd9'

        dcim = CARD / 'DCIM' / '100_PANA'
        dcim.mkdir(parents=True, exist_ok=True)
        jpg1 = make_exif_jpg('2026:12:29 21:45:13')   # 1s after log entry -> matches within +-4s
        jpg2 = make_exif_jpg('2026:12:29 22:10:00')   # unrelated photo (Original) -> must NOT match
        (dcim / 'P1000123.JPG').write_bytes(jpg1)
        (dcim / 'P1000123.RW2').write_bytes(b'FAKE_RW2_BYTES')
        (dcim / 'P1000124.JPG').write_bytes(jpg2)
        (CARD / 'GATE_LOG.TXT').write_text(
            '# GATE_LOG v1\n2026-12-29 21:45:12,4822,富士胶片,富士 Velvia 50,85\n', 'utf8'
        )
        try:
            inv = call('card/luts', 'GET', root=CARD)
            self.assertEqual((inv['shots']['logCount'], inv['shots']['matchedCount']), (1, 1))
            self.assertEqual(inv['shots']['recent'][0]['exportName'], 'P1000123 [富士 Velvia 50].JPG')
            self.assertTrue(inv['shots']['recent'][0]['hasRaw'])

            exp = call('card/shots/export', root=CARD)
            self.assertTrue(exp['ok'], exp)
            self.assertEqual((exp['photos'], exp['raws'], exp['total']), (1, 1, 2))
            dest = Path(exp['dest'])
            out_jpg = dest / 'P1000123 [富士 Velvia 50].JPG'
            out_rw2 = dest / 'P1000123 [富士 Velvia 50].RW2'
            self.assertTrue(out_jpg.is_file() and out_rw2.is_file() and (dest / 'GATE_LOG.TXT').is_file())
            self.assertEqual(out_rw2.read_bytes(), b'FAKE_RW2_BYTES')
            # Verify lossless JPEG COM (0xFFFE) segment carries GATE_LUT metadata AND EXIF + scan bytes stay 100% intact!
            exported_bytes = out_jpg.read_bytes()
            self.assertIn(b'\xff\xfe', exported_bytes)
            self.assertIn('GATE_LUT=富士 Velvia 50|85|富士胶片'.encode('utf8'), exported_bytes)
            self.assertEqual(luts._read_exif_datetime_from_bytes(exported_bytes), luts._naive_ts_sec('2026-12-29 21:45:13'))
            self.assertTrue(exported_bytes.endswith(b'\xff\xda\x00\x08\x01\x01\x00\x00\x3f\x00ABCD\xff\xd9'))
            # Original SD:\DCIM untouched!
            self.assertEqual((dcim / 'P1000123.JPG').read_bytes(), jpg1)
            self.assertTrue((dcim / 'P1000124.JPG').is_file() and not (dest / 'P1000124.JPG').exists())
        finally:
            shutil.rmtree(CARD / 'DCIM', ignore_errors=True)
            (CARD / 'GATE_LOG.TXT').unlink(missing_ok=True)


if __name__ == '__main__':
    try:
        unittest.main(verbosity=2)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
