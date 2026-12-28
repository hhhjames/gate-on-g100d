"""LUT packs, films and what finally reaches the camera's colour table."""
import sys

from camera import CFG, HERE, PACK, STYLE, Camera

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
from make_luts import SOLO, VLOG, pack

DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes()}


def flat(y, cb=32, cr=32):
    return bytes((y, cb, cr)) * 729


def my_pack():
    return pack([
        dict(group='徕卡', name='自然', flags=VLOG | SOLO, tables=[flat(10), flat(20)]),
        dict(group='徕卡', name='鲜艳', flags=VLOG | SOLO, tables=[flat(30), flat(40)]),
        dict(group='旅行', name='傍晚海边', flags=0, tables=[flat(50)]),
    ])



def first(cam):
    return cam.num('first_my')


def boot(target, files=None, **kw):
    return Camera(target, {**DISK, 'A:\\MYLUTS.BIN': my_pack(), **(files or {})}).boot(1500)


def table(cam):
    """First entry of the finished colour table."""
    return cam.raw('phase_b', 3)


def test_my_luts_are_listed_with_chinese_names(target):
    cam = boot(target)
    i = first(cam)
    assert cam.num('n_luts') == 326 + 2 + 3 and cam.call('g100d_my_groups') == 2
    names = [cam.string(cam.sym['lut_name'] + 20 * (i + k)) for k in range(3)]
    assert names == ['自然', '鲜艳', '傍晚海边']
    groups = [cam.string(cam.call('g100d_lut_group_name', cam.raw('lut_group', 1, i + k)[0])) for k in range(3)]
    assert groups == ['徕卡', '徕卡', '旅行'], groups


def test_photo_style_picks_the_matching_table(target):
    cam = boot(target)
    cam.choose_lut(first(cam) + 1)
    assert table(cam) == flat(10)[:3], table(cam)
    cam.u.mem_write(STYLE, b'\x0e')
    cam.run(2500)
    assert table(cam) == flat(20)[:3], table(cam)
    cam.u.mem_write(STYLE, b'\0')
    cam.run(2500)
    assert table(cam) == flat(10)[:3]


def test_complete_look_replaces_the_film_and_gives_it_back(target):
    if target == 'standard':
        return                                       # a roll holds a film or a LUT: test_films_and_luts_are_one_row
    cam = boot(target)
    cam.cfg('look', 5)
    cam.call('feat_apply_look')
    cam.choose_lut(first(cam) + 1)
    assert cam.cfg('look') == 0
    cam.choose_lut(first(cam) + 3)
    assert cam.cfg('look') == 5, 'an ordinary LUT goes on top of the film'
    cam.choose_lut(first(cam) + 1)
    cam.choose_lut(0)
    assert cam.cfg('look') == 5 and cam.cfg('lut') == 0


def test_choice_survives_a_restart_and_a_new_pack(target):
    cam = boot(target)
    cam.choose_lut(first(cam) + 2)
    cam.run(4000)
    cfg = {'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}
    assert cam.config()['lutname'] == '鲜艳'
    again = boot(target, cfg)
    assert again.cfg('lut') == first(again) + 2 and table(again) == flat(30)[:3]
    more = pack([dict(group='新', name=n, flags=0, tables=[flat(7)]) for n in ('甲', '乙', '丙')] +
                [dict(group='徕卡', name='鲜艳', flags=0, tables=[flat(33)])])
    moved = boot(target, {**cfg, 'A:\\MYLUTS.BIN': more})
    assert moved.cfg('lut') == first(moved) + 4 and table(moved) == flat(33)[:3]
    gone = boot(target, {**cfg, 'A:\\MYLUTS.BIN': b''})
    assert gone.cfg('lut') == 0


def test_damaged_packs_are_harmless(target):
    good = my_pack()
    cut = boot(target, {'A:\\MYLUTS.BIN': good[:-32 - 2188 - 5]})
    assert cut.num('n_my') == 1, cut.num('n_my')
    for bad in (good[:12], b'XXXX' + good[4:], good[:6] + b'\xff\xff' + good[8:], good[:8] + b'\x20\0' + good[10:]):
        assert boot(target, {'A:\\MYLUTS.BIN': bad}).num('n_my') == 0
    broken = bytearray(good)
    broken[16 + 40 + 96] = 200
    cam = boot(target, {'A:\\MYLUTS.BIN': bytes(broken)})
    cam.choose_lut(first(cam) + 1)
    assert cam.cfg('lut') == 0
