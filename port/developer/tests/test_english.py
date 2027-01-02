"""The English edition (dist/gate-1.3-en): the same Gate that starts in English, and a pack with English names."""
import re
import struct
import sys
from pathlib import Path

from camera import DISP, DOWN, FN2, HERE, LEFT, PACK, RIGHT, SET, SKIN, UP, Camera
from test_gate import LUT, case, menu, pages, recipes, reopen, series, step, texts, to

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
import english  # noqa: E402

TARGETS = ['standard']
EDITION = HERE.parents[2] / 'dist/gate-1.3-en'
CARD = {f'A:\\{n}': (EDITION / n).read_bytes() for n in ('MYLUTS.BIN', 'NOVALUTS.BIN', 'SHUTTER.SND')}
CJK = re.compile('[\u3000-\u9fff\uff00-\uffef]')


def start(target='english', **files):
    return Camera(target, {**CARD, **files}).boot(1500)


def last_settings(cam):
    cam.run(6000)
    return cam.files['A:\\NOVA.CFG']


def test_it_starts_in_english_whatever_the_other_edition_left(_):
    assert start().cfg('lang') == 1
    zh = start('standard')
    assert zh.cfg('lang') == 0
    reopen(zh)
    step(zh, DOWN)
    step(zh, DOWN)
    film = zh.cfg('look'), zh.cfg('lut')
    zh.tap(SET)
    left = last_settings(zh)
    assert b'\nlang=0\n' in left
    cam = start(**{'A:\\NOVA.CFG': left})
    assert cam.cfg('lang') == 1 and (cam.cfg('look'), cam.cfg('lut')) == film, 'its own language, and everything else as it was'
    reopen(cam)
    menu(cam, 3, 4)
    cam.tap(LEFT)
    assert cam.cfg('lang') == 0, 'Chinese can be chosen'
    cam.hold(DISP, 700)
    cam.tap(FN2)
    left = last_settings(cam)
    assert b'\nlanguage=0\n' in left and start(**{'A:\\NOVA.CFG': left}).cfg('lang') == 0, 'and it stays'
    assert start('standard', **{'A:\\NOVA.CFG': left.replace(b'language=0', b'language=1')}).cfg('lang') == 0, 'the Chinese edition starts in Chinese'


def only_english(cam, *expected):
    said = {s for s in cam.said if CJK.search(s)}
    assert said <= {'中文'}, said                     # the other language, by its own name
    assert set(expected) <= cam.said, set(expected) - cam.said


def spoken(**files):
    cam = reopen(start(**files))
    texts(cam)
    return cam


def test_no_film_has_a_chinese_name(_):
    cam = spoken()
    for _ in range(cam.num('gal_ng')):
        for _ in range(3):
            step(cam, DOWN)
        step(cam, RIGHT)
    for word in range(1, 8):
        to(cam, word)
        cam.dial(1)
        cam.run(200)
    only_english(cam, 'Fuji Film', 'Rare Film', 'Black & White', 'Ontario')


def test_no_page_of_the_menu_is_in_chinese(_):
    cam = spoken()
    for t, rows in enumerate(pages(cam)):
        for r in range(len(rows)):
            menu(cam, t, r)
            cam.run(80)
    menu(cam)
    for _ in range(2):
        cam.dial(1, 1, front=True)
        cam.run(500)
    only_english(cam, 'Creative shots', 'Shutter count')


def test_no_recipe_is_in_chinese(_):
    cam = spoken()
    for i in range(8):
        recipes(cam, i)
        cam.run(100)
        cam.tap(FN2)
    only_english(cam, 'Light trails')


def test_the_english_pack_has_the_same_colours(_):
    zh, en = (HERE.parents[2] / 'dist/gate-1.3/MYLUTS.BIN').read_bytes(), (EDITION / 'MYLUTS.BIN').read_bytes()
    n, g = struct.unpack_from('<2H', en, 6)
    first = 16 + 20 * g + 32 * n
    assert en == english.luts(zh) and en[first:] == zh[first:] and len(en) == len(zh)
    names = [en[16 + 20 * g + 32 * i:][:20].split(b'\0')[0].decode('ascii') for i in range(n)]
    assert len(set(names)) == n == 102 and all(0 < len(x) < 20 for x in names)
    assert (EDITION / 'GATESKIN.BIN').read_bytes() == SKIN.read_bytes() and (EDITION / 'NOVALUTS.BIN').read_bytes() == PACK.read_bytes()


def test_a_lut_that_is_called_like_a_built_in_one(_):
    """A LUT of one's own may be called like one in NOVALUTS.BIN. The one in the case, and the one after the next start, is the one that was chosen."""
    d = bytearray(CARD['A:\\MYLUTS.BIN'])
    n, g = struct.unpack_from('<2H', d, 6)
    at = d.index(b'CineStill 400D\0', 16 + 20 * g, 16 + 20 * g + 32 * n)
    d[at:at + 20] = b'CineStill 50D'.ljust(20, b'\0')
    own = {'A:\\MYLUTS.BIN': bytes(d)}
    cam = reopen(start(**own))
    names = [cam.raw('lut_name', 20, 20 * i).split(b'\0')[0].decode() for i in range(cam.num('n_luts'))]
    mine = cam.num('n_luts') - cam.num('n_my')
    i = names.index('CineStill 50D', mine)
    assert set(names[:mine]) & set(names[mine:]) == {'CineStill 50D', 'CineStill 800T'}, 'the only names that are there twice'
    cam.call('choose', LUT + i)
    cam.call('gal_locate', LUT + i)
    cam.hold(SET, 700)
    assert case(cam)[-1] == (0, 'CineStill 50D')
    cam.cfg('t_contrast', 20)
    cam.hold(DISP, 700)
    left = last_settings(cam)
    assert b'lutname=CineStill 50D\n' in left
    again = reopen(start(**own, **{'A:\\NOVA.CFG': left}))
    assert (again.cfg('lut'), again.cfg('t_contrast')) == (i + 1, 20)
    assert series(again)[0] == 2, 'the case is open'
    assert step(again, UP) != LUT + i and step(again, DOWN) == LUT + i, 'and it has the one that was put into it'
