"""Another sound for the electronic shutter: a table like the camera's is laid out in the memory of the virtual camera."""
import io
import struct
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

from camera import DISP, HERE, LEFT, PLAY, RIGHT, SHOOTING, Camera
from test_gate import DISK, in_menu, is_open, menu, opened

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
import make_sound as snd

TARGETS = ('standard',)
LIKELY, ELSEWHERE, SAMPLES = 0x0502B964, 0x0511C3A8, 0x04F87300
SIZES = [0x4780, 0x4780, 0x4780, 0x4780, 0x1C80, 0xA100, 0x17380, 0x25480, 0x31000, 0x4780, 0x5100, 0x2580, 0x2580, 0x2580, 0xF00, 0x1200, 0x2200, 0x1C00, 0x1B80,
         0x2E00, 0x2D00, 0x2D00, 0x4F00, 0xC00, 0x4780, 0x4680, 0x19000]
FILE = snd.pack(snd.own())
BURST, OPENING, CLOSING, WHOLE = (range(k, k + 3) for k in (0x0B, 0x0E, 0x11, 0x14))


def table(at):
    return b''.join(struct.pack('<6I', i, SAMPLES + 0x1000 * i, 0, n, 0x4B1ACB0 + 2 * i, i >= 11) for i, n in enumerate(SIZES))


def camera(target, at=LIKELY, file=FILE, boot=True, **files):
    cam = Camera(target, {**DISK, **({'A:\\SHUTTER.SND': file} if file else {}), **files})
    if at:
        cam.u.mem_write(at, table(at))
    return cam.boot(1500) if boot else cam


def rows(cam, at=LIKELY):
    return [struct.unpack_from('<6I', cam.raw(at, 27 * 24), 24 * i) for i in range(27)]


def playing(cam, i, at=LIKELY):
    _, pcm, _, n, _, _ = rows(cam, at)[i]
    return np.frombuffer(cam.raw(pcm, n), '<i2')


def row(cam):
    if not is_open(cam):
        cam.hold(DISP, 500)
    menu(cam, 1, 2)


def test_the_sounds_change_and_come_back(target):
    cam = camera(target)
    cam.run(8000)
    before = cam.raw(LIKELY, 27 * 24)
    assert before == table(LIKELY), 'nothing is changed unasked'
    row(cam)
    for k, (name, parts) in enumerate(snd.unpack(FILE)):
        cam.tap(RIGHT)
        assert cam.num('gate_shutter') == k + 1 and not cam.num('say_until')
        for ids, part in zip((WHOLE, OPENING, CLOSING, BURST), parts):
            for i in ids:
                got = playing(cam, i)
                assert 2 * len(got) <= max(SIZES[j] for j in ids) and (got == part[:len(got)]).all() and len(got) >= min(len(part), max(SIZES[j] for j in ids) // 2), (name, hex(i))
        for i, (new, old) in enumerate(zip(rows(cam), struct.iter_unpack('<6I', before))):
            assert new == old if not 0x0B <= i <= 0x16 else (new[0], new[2], *new[4:]) == (old[0], old[2], *old[4:]), hex(i)
    cam.tap(RIGHT)
    assert cam.num('gate_shutter') == 0 and cam.raw(LIKELY, 27 * 24) == before, 'after the last one: as built, to the last byte'
    cam.tap(RIGHT)
    cam.tap(LEFT)
    assert cam.raw(LIKELY, 27 * 24) == before


def test_the_choice_is_there_after_a_restart(target):
    cam = camera(target)
    row(cam)
    cam.tap(RIGHT)
    cam.tap(RIGHT)
    cam.tap(PLAY)
    cam.run(6000)
    cfg = cam.files['A:\\NOVA.CFG']
    again = camera(target, ELSEWHERE, **{'A:\\NOVA.CFG': cfg})
    again.run(9000)
    assert again.num('playing') & 255 == 2 and (playing(again, 0x14, ELSEWHERE) == snd.unpack(FILE)[1][1][0]).all(), 'found where nobody expected it'
    again.call('feat_reset_all')
    again.run(500)
    assert again.raw(ELSEWHERE, 27 * 24) == table(ELSEWHERE), 'reset: as built'
    gone = camera(target, file=None, **{'A:\\NOVA.CFG': cfg})
    gone.run(9000)
    assert gone.raw(LIKELY, 27 * 24) == table(LIKELY) and gone.num('gate_shutter') == 2, 'another card without the file: as built, the choice is kept'


def test_what_is_missing_is_said(target):
    for at, file in ((LIKELY, None), (0, FILE), (LIKELY, FILE[:9]), (LIKELY, b'XXXX' + FILE[4:]), (LIKELY, FILE[:4] + b'\2' + FILE[5:])):
        cam = camera(target, at, file)
        row(cam)
        cam.tap(RIGHT)
        assert cam.num('gate_shutter') == 0 and cam.num('say_until') and in_menu(cam), (at, file and len(file))
        assert not at or cam.raw(at, 27 * 24) == table(at)


def test_damaged_sounds_are_left_out(target):
    head = 16 + 64                                   # the second sound
    for off, value in ((20, len(FILE)), (20, 0xFFFFFFF0), (24, 0x7802), (24, 0), (28, 0x7000), (32, 0x7000), (32, 0), (36, 1), (44, 0xFFFFFFFE)):
        bad = bytearray(FILE)
        struct.pack_into('<I', bad, head + off, value)
        cam = camera(target, file=bytes(bad))
        row(cam)
        cam.tap(RIGHT)
        assert cam.num('gate_shutter') == 1, off
        cam.tap(RIGHT)
        assert cam.num('gate_shutter') == 0 and cam.raw(LIKELY, 27 * 24) == table(LIKELY), (off, value)
    cam = camera(target)
    cam.run(500)
    cam.files['A:\\SHUTTER.SND'] = FILE[:2000]           # shorter than it was
    row(cam)
    cam.tap(RIGHT)
    assert cam.num('gate_shutter') == 0 and cam.num('say_until') and cam.raw(LIKELY, 27 * 24) == table(LIKELY)


def test_something_similar_is_not_the_table(target):
    good = table(LIKELY)

    def broken(i, field, value):
        t = bytearray(good)
        struct.pack_into('<I', t, 24 * i + 4 * field, value)
        return bytes(t)

    for t in (broken(5, 0, 9), broken(20, 1, 0x1234), broken(20, 1, 0x5000001), broken(3, 2, 1), broken(12, 3, 0), broken(21, 3, 0x20000), broken(21, 3, 0x2D01), good[:22 * 24]):
        cam = camera(target, 0)
        cam.u.mem_write(LIKELY, t)
        assert not cam.call('ids_of', LIKELY), t[:8]
    cam.u.mem_write(LIKELY, good)
    assert cam.call('ids_of', LIKELY) == 27


def test_the_card_is_left_alone_in_playback(target):
    cam = camera(target, boot=False)
    cam.boot(200)
    cam.put(SHOOTING, 2)
    cam.opened.clear()
    cam.run(5000)
    assert not [f for f in cam.opened if 'SHUTTER' in str(f).upper()]
    cam.put(SHOOTING, 1)
    cam.run(6000)
    assert [f for f in cam.opened if 'SHUTTER' in str(f).upper()], cam.opened[-5:]


def test_the_probe_tells_where_the_table_is(target):
    for at in (ELSEWHERE, 0):
        cam = camera(target, at, None, False, **{'A:\\PROBE.REQ': b''})
        cam.put(0x4B00010, at)
        cam.boot(2500)
        cam.run(500)
        line = next(l for l in cam.files['A:\\PROBE.TXT'].decode().split('\n') if l.startswith('SND='))
        assert line == (f'SND={at:08X},27,2580,2580,2580,0F00,1200,2200,1C00,1B80,2E00,2D00,2D00,4F00 REF=04B00010,00000000,00000000,00000000' if at else
                        'SND=00000000,0' + ',0000' * 12 + ' REF=00000000,00000000,00000000,00000000'), line


def test_the_packer(target):
    rng = np.random.default_rng(1)
    t = np.arange(48000) / 48000
    click = lambda at, g: g * np.exp(-np.maximum(t - at, 0) * 200) * (t >= at) * rng.standard_normal(len(t)) * .3
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)

        def save(name, a, width=2, rate=48000, channels=1):
            a = np.repeat(np.clip(a, -1, 1)[:, None], channels, 1)
            if width == 1:
                raw = (a * 127 + 128).round().astype(np.uint8).tobytes()
            else:
                v = (a * (2 ** (8 * width - 1) - 1)).round().astype('<i4')
                raw = v.astype('<i2').tobytes() if width == 2 else v.tobytes() if width == 4 else b''.join(x.tobytes()[:3] for x in v.reshape(-1))
            with wave.open(str(d / name), 'wb') as w:
                w.setnchannels(channels), w.setsampwidth(width), w.setframerate(rate)
                w.writeframes(raw)

        two = click(.3, 1) + click(.36, .8)
        save('02-两声.wav', two)
        save('01-一声.wav', click(.1, .5))
        save('03 立体声.wav', two[::2], 3, 24000, 2)
        save('很长很长很长很长的名字.wav', two, 4)
        save('八位.wav', two, 1)
        save('没有声音.wav', 0 * two)
        (d / '坏的.wav').write_bytes(b'RIFF')
        (d / '说明.txt').write_text('x')
        items = snd.collect(d)
    assert [n for n, _ in items] == ['一声', '两声', '立体声', '八位', '很长很长很长'], [n for n, _ in items]
    for name, a in items:
        assert .96 < np.abs(a).max() < .98 and np.argmax(np.abs(a) > .3) < 6 * 48 and len(a) <= snd.WHOLE, name
        cut = snd.parting(a) / 48
        assert cut == 0 if name == '一声' else 50 < cut < 66, (name, cut)
    file = snd.pack(items)
    for (name, parts), (_, a) in zip(snd.unpack(file), items):
        assert all(0 < len(p) <= most for p, most in zip(parts, (snd.WHOLE, snd.OPENING, snd.CLOSING, snd.BURST))), name
        assert all(abs(int(p[-1])) < 700 for p in parts), 'ends in silence'
    cam = camera(target, file=file)
    row(cam)
    cam.tap(RIGHT, 60, 200)
    assert cam.num('playing') & 255 == 1
