"""Gate in the standard edition: the films on the picture, the one box that stays, and the menu with its camera."""
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE

from camera import (BATTERY, CFG, CLICK, DIAL_L, DIAL_R, DISP, DOWN, FB, FN1, FN2, HALF, LEFT, MGR, PACK, PLAY, PRESS, RECORDING, RELEASE,
                    RIGHT, SET, SHOOTING, SKIN, UP, Camera)
from test_luts import flat, my_pack, pack

FIGURES = Path(__file__).resolve().parents[1] / 's9_bridge/sim/gate_batt_figures.h'

TARGETS = ('standard',)
FILM, AMOUNT, WARM, CONTRAST, HIGH, SHADOW, SAT, GRAIN = range(8)
DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes(), 'A:\\MYLUTS.BIN': my_pack()}
STUFF = {'A:\\GATESKIN.BIN': SKIN.read_bytes()}      # the materials of the menu; without it the ground is plain
PORTRA, KODACHROME, CINESTILL, TRI_X, CLASSIC_NEG = FIRST = (4, 36, 67, 45, 26)
LUT = 0x4000
LIVE_MODE, LENS = 0x084753F4, 0x06A47798
SHOTS = Path(__file__).resolve().parents[3] / 'design/shots'
HOME, ALT = (892, 556), (856, 504)                   # where the one box stands, 48 x 64


def opened(target, **files):
    cam = Camera(target, {**DISK, **files}).boot(1500)
    return reopen(cam)


def reopen(cam):
    cam.hold(DISP, 500)
    assert in_panel(cam) and cam.call('menu_compact') and cam.num('word') == FILM
    cam.run(500)
    return cam


def is_open(cam):
    return bool(cam.call('menu_is_open'))


def in_panel(cam):
    return is_open(cam) and not cam.num('in_menu')


def in_menu(cam):
    return is_open(cam) and bool(cam.num('in_menu'))


def whole(cam, h=640, w=1024):
    return np.frombuffer(cam.raw(FB, h * 4096), np.uint32).reshape(h, 1024)[:, :w]


def layer(cam):
    """Alpha of the LCD layer."""
    return whole(cam, 640, 960) & 255


def done(cam):
    """SET: the film stays, the rest leaves, its box flies to the corner."""
    cam.tap(SET)
    cam.run(600)
    assert not is_open(cam)


def fresh(cam, what, ms=900):
    """What was drawn piece by piece equals the page drawn at once: nothing old is left behind."""
    steps = cam.raw(FB, 768 * 4096)
    cam.set('g_hash_valid', 0)
    cam.set('g_ui_dirty', 1)
    cam.run(ms)
    assert steps == cam.raw(FB, 768 * 4096), what


def short(cam, name, i=0):
    return struct.unpack('<h', cam.raw(name, 2, 2 * i))[0]


def to(cam, word):
    for _ in range(8):
        if cam.num('word') == word:
            return
        cam.dial(1, 1, front=True)
    raise AssertionError('word not reached')


def loaded(cam):
    """The film in the camera: 1.. a film, LUT.. a LUT, 0 the camera's own picture."""
    return cam.cfg('look') or (LUT + cam.cfg('lut') - 1 if cam.cfg('lut') else 0)


def step(cam, key, n=1):
    for _ in range(n):
        cam.tap(key)
    cam.run(350)
    return loaded(cam)


def series(cam, i=None):
    """(kind, id, start, count) of a series; kind 0 films of the firmware alone, 1 a series of the card (the films of the firmware that belong to it, too), 2 the case, 3 files of the card."""
    raw = cam.raw('gal_grp', 6, 6 * (cam.num('gal_g') if i is None else i))
    return raw[0], raw[1], int.from_bytes(raw[2:4], 'little'), int.from_bytes(raw[4:6], 'little')


def to_films(cam):
    """The first series of films."""
    for _ in range(cam.num('gal_ng')):
        if series(cam)[0] == 0:
            return
        step(cam, RIGHT)
    raise AssertionError('no films')


def case(cam):
    """The user's case: [(film, LUT name)]."""
    raw = cam.raw('mine', 11 * 22)
    return [(int.from_bytes(raw[i:i + 2], 'little'), raw[i + 2:i + 22].split(b'\0')[0].decode()) for i in range(0, 22 * cam.num('mine_n'), 22)]


def films(cam):
    return [f for f, _ in case(cam)]


def saved(cam, key):
    cam.run(6000)
    return re.findall(rf'^{key}=(.*)$', cam.files['A:\\NOVA.CFG'].decode(), re.M)


def signed(body):
    """A settings file with its check sum."""
    h = 0x811C9DC5
    for b in body.encode():
        h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
    return f'{body}#fnv={h:08X}\nend\n'.encode()


def rewritten(cam, change):
    cam.run(6000)
    lines = [l for l in cam.files['A:\\NOVA.CFG'].decode().split('\n') if l and not l.startswith('#fnv') and l != 'end']
    return signed('\n'.join(change(lines)) + '\n')


# ---- the picture ----

def test_the_picture_stays_whole(target):
    cam = opened(target)

    def clear(why, films=False):
        cam.run(500)
        a = layer(cam)
        if films:
            assert not a[66:570, 500:].any() and not a[:, :30].any(), why
            assert (a > 0).mean() < .2 and (a > 127).mean() < .13, (why, (a > 0).mean(), (a > 127).mean())
        else:
            a = a.copy()
            a[HOME[1] - 2:, HOME[0] - 4:] = 0        # the box of the film
            assert not a[:540].any() and (a > 0).mean() < .05, (why, (a > 0).mean())

    clear('films', True)
    step(cam, RIGHT)
    clear('a series of LUTs', True)
    to(cam, WARM)
    clear('a value')
    cam.dial(1, 3)
    clear('its scale')
    cam.tap(DISP)
    assert in_menu(cam)
    cam.run(900)
    cam.tap(DISP)
    assert in_panel(cam) and cam.num('word') == FILM, 'back to the films'
    clear('after the menu', True)
    cam.dial(1)
    cam.tap(DISP)
    cam.run(900)
    cam.tap(PLAY)
    cam.run(300)
    assert not is_open(cam)
    reopen(cam)
    clear('after the menu and closing', True)


def fav_tap(cam):
    """SET held: the film goes into the case, or out of it."""
    cam.hold(SET, 600)
    cam.run(300)


def test_a_redraw_from_nothing_shows_the_same(target):
    cam = opened(target)
    for word, key, n in ((FILM, DOWN, 2), (FILM, DOWN, 1), (FILM, UP, 2), (FILM, RIGHT, 3), (FILM, DOWN, 5), (FILM, DOWN, 1), (FILM, UP, 4), (WARM, RIGHT, 2),
                         (CONTRAST, LEFT, 3), (GRAIN, RIGHT, 2), (FILM, LEFT, 1), (FILM, LEFT, 2), (FILM, FN1, 1), (FILM, FN1, 1), (AMOUNT, FN2, 1), (FILM, RIGHT, 1)):
        to(cam, word)
        for _ in range(n):
            cam.tap(key, 20, 15)
        cam.run(2700)                                # also longer than a message stays, and until a value explains itself
        fresh(cam, (word, key, n))
    fav_tap(cam)
    cam.run(2500)
    fresh(cam, 'into the case')


def test_every_line_has_its_box(target):
    """The first film stands right under the series; the chosen one has a large box, every other a small one."""
    cam = opened(target)
    to_films(cam)
    for i in range(3):
        cam.run(900)
        a, n = layer(cam), series(cam)[3]
        for k in range(min(n, 7)):
            h, w = (112, 84) if k == i else (44, 33)
            y = 76 + 56 * k + (0 if k < i else 5 * (i > 0) + 68 * (k > i) + 5 * (k > i))
            assert (a[y + 2:y + h - 2, 42:40 + w - 2] == 255).all(), (i, k)
            assert not (a[y:y + h, 40 + w + 7:40 + w + 9] == 255).all(), (i, k, 'nothing beside it')
        assert y < 520 and not a[y + h + 12:585, :480].any()
        cam.dial(1)


def test_the_box_of_a_chosen_film_flies_to_the_corner(target):
    """SET: the list leaves, the box goes its way without a jump, and the one that stays is the one that arrived."""
    cam = opened(target)
    step(cam, DOWN, 2)
    cam.run(500)
    cam.packet(SET, PRESS)
    cam.run(60)
    cam.packet(SET, RELEASE)
    way = []
    while is_open(cam):
        way.append([v / 16 for v in struct.unpack('<4i', cam.raw('fly_now', 16))])
        cam.run(16)
        assert len(way) < 60, 'it never closes'
    assert way[0][0] < 60 and abs(way[-1][0] - HOME[0]) < 60 and len(way) > 12, way
    assert all(b[0] - a[0] < 180 for a, b in zip(way, way[1:])), 'it moves, it does not jump'
    cam.run(100)
    a = layer(cam)
    assert (a[HOME[1]:HOME[1] + 64, HOME[0]:HOME[0] + 48] == 255).all() and (a > 0).sum() == 48 * 64, 'only this box is left'


def test_custom_box_cover_art(target):
    """A MYLUTS.BIN with covers paints them on the boxes: the small one, and where there is one the large one."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools'))
    import lut_box
    base = my_pack()
    n = struct.unpack_from('<H', base, 6)[0]
    tail = len(base) - 8 * n - 8
    assert base[-8:-4] == b'GTON'

    def paint(w, h, top, low):
        img = np.zeros((h, w, 3), np.uint8)
        img[:h // 2], img[h // 2:] = top, low
        return lut_box.encode_rgb(img, vintage=False)

    small = lut_box.pack_block([paint(48, 64, (230, 40, 180), (240, 210, 40))] + [None] * (n - 1))
    big = lut_box.pack_block([paint(96, 128, (30, 60, 220), (240, 240, 240))] + [None] * (n - 1), lut_box.BIG)

    def capture(block):
        cam = opened(target, **{'A:\\MYLUTS.BIN': base[:tail] + block + base[tail:]})
        assert cam.num('n_my') == n
        step(cam, RIGHT)
        cam.run(900)
        fresh(cam, 'a cover')
        px = whole(cam)[80:184, 44:120].copy()
        half = lambda p: [float(((p >> s) & 255).mean()) for s in (24, 16, 8)]
        step(cam, DOWN)
        cam.run(900)
        line = whole(cam)[78:118, 42:71].copy()
        return half(px[:45]), half(line[:18])

    plain, old, new = capture(b''), capture(small), capture(big + small)
    (r, g, b), (r1, g1, b1) = old
    assert r > 170 and b > 120 and g < 90 and r1 > 170 and b1 > 120 and g1 < 90, old
    assert plain[0] != old[0], 'without a cover the box is printed by Gate itself'
    (r, g, b), line = new
    assert b > 170 and r < 80 and line == old[1], ('the large cover for the large box, the small one for the line', new)


def test_only_the_words_are_drawn(target):
    """Nothing lies behind the words: no shade, no frame, no bar; on every theme, and with a long series of LUTs."""
    cam = opened(target)
    while series(cam)[3] <= 7:
        step(cam, RIGHT)
    for theme in range(8):
        cam.cfg('theme', theme)
        cam.call('gate_theme_changed')
        cam.run(900)
        a = layer(cam)
        assert not a[:, :20].any() and not a[:8].any() and not a[636:].any() and not a[66:570, 500:].any(), theme
        lines = (a > 0).mean(1)
        assert lines.max() < .93 and not (a[:, 200:460] > 0).all(1).any(), (theme, 'a line right across')
        to(cam, WARM)
        cam.dial(1)
        cam.run(600)
        a = layer(cam)
        assert not a[:540].any() and (a > 0).mean() < .05, theme
        to(cam, FILM)


# ---- choosing a film ----

def test_a_film_is_loaded_when_the_dial_rests(target):
    cam = opened(target)
    assert loaded(cam) == 0 and cam.num('gal_g') == 0, 'it opens with the case, at what is in the camera'
    n = cam.num('lut_serial')
    for _ in range(3):
        cam.packet(DIAL_R, CLICK)
        cam.run(30)
    assert loaded(cam) == 0, 'still turning'
    cam.run(300)
    assert loaded(cam) == CINESTILL and cam.num('lut_serial') - n == 1, 'one bake'


def test_shutter_right_after_the_dial_keeps_the_choice(target):
    cam = opened(target)
    cam.packet(DIAL_R, CLICK)
    cam.run(30)
    assert cam.packet(HALF, PRESS)[:2] == (HALF, HALF), 'the camera focuses at once'
    cam.run(200)
    assert not is_open(cam) and loaded(cam) == PORTRA


def test_all_films_and_luts_stand_on_one_shelf(target):
    cam = opened(target)
    my, ng, seen = cam.num('first_my'), cam.num('gal_ng'), []
    assert ng == 1 + 2 + 8, ng
    assert step(cam, RIGHT) == LUT + my and step(cam, RIGHT) == LUT + my + 2, 'the LUTs of the user come after the case'
    for _ in range(ng - 2):
        seen.append(step(cam, RIGHT))
    assert seen[-1] == 0 or cam.num('gal_g') == 0, 'and round to the case'
    assert all(0 < s < LUT for s in seen[:-1]), 'the series of the firmware'
    assert step(cam, LEFT) > 0 and cam.num('gal_g') == ng - 1, 'upwards too'


def test_the_ends_of_a_series(target):
    cam = opened(target)
    cam.tap(UP)
    cam.run(300)
    assert cam.num('gal_g') == cam.num('gal_ng') - 1, 'above the first: the last of the series before'
    assert step(cam, DOWN) == 0 and cam.num('gal_g') == 0
    assert step(cam, DOWN, 6) == LUT + cam.num('first_my') and cam.num('gal_g') == 1


def test_fn1_is_the_original_and_back(target):
    cam = opened(target)
    step(cam, RIGHT)
    film = step(cam, DOWN)
    assert film == LUT + cam.num('first_my') + 1
    to(cam, WARM)
    cam.dial(1, 3)
    to(cam, FILM)
    cam.run(200)
    cam.tap(FN1)
    cam.run(300)
    assert (loaded(cam), cam.num('gal_g'), cam.num('gal_sel'), cam.num('wb_shift_ab')) == (0, 1, 1, 0), 'the list stays where it is'
    cam.tap(FN1)
    cam.run(300)
    assert (loaded(cam), cam.num('gal_g'), cam.num('gal_sel'), cam.num('wb_shift_ab')) == (film, 1, 1, 3)
    cam.tap(FN1)
    assert step(cam, DOWN) == film + 1 and not cam.num('raw'), 'from the original on to the next film'


def test_a_lut_that_cannot_be_read(target):
    cam = opened(target)
    step(cam, DOWN)
    cam.files.pop('A:\\MYLUTS.BIN')
    cam.tap(RIGHT)
    cam.run(400)
    assert loaded(cam) == PORTRA and cam.num('gal_g') == 0 and cam.num('gal_sel') == 1 and cam.num('say_until'), 'it says so and stays'


# ---- the user's case, one step back ----

def test_holding_set_puts_a_film_into_the_case_and_out_of_it(target):
    cam = opened(target)
    assert films(cam) == [*FIRST]
    lut = step(cam, RIGHT)
    fav_tap(cam)
    assert is_open(cam) and case(cam)[5] == (0, '自然') and cam.num('say_until') and cam.num('gal_g') == 1, 'it stays where it is'
    fav_tap(cam)
    assert len(case(cam)) == 5
    fav_tap(cam)
    step(cam, LEFT)
    assert cam.num('gal_g') == 0 and loaded(cam) == lut and cam.num('gal_sel') == 6
    step(cam, UP)
    fav_tap(cam)
    assert films(cam) == [PORTRA, KODACHROME, CINESTILL, TRI_X, 0] and loaded(cam) == CLASSIC_NEG
    assert cam.num('gal_g') > 0, 'out of the case: the shelf goes where the film stands'
    step(cam, FN1)
    fav_tap(cam)
    assert len(case(cam)) == 5, 'the original has no place of its own'


def test_fn2_is_one_step_back_everywhere(target):
    """Eight colours -> pocket -> stand -> films -> closed, with the film from before; a value -> films. No value is lost."""
    cam = opened(target)
    step(cam, DOWN)
    done(cam)
    reopen(cam)
    assert step(cam, DOWN) == KODACHROME
    to(cam, WARM)
    cam.dial(1, 3)
    cam.tap(FN2)
    cam.run(200)
    assert in_panel(cam) and cam.num('word') == FILM and cam.num('wb_shift_ab') == 3
    menu(cam, 0, 5)
    cam.tap(SET)
    assert in_menu(cam) and cam.num('mix') == 1
    cam.tap(FN2)
    assert in_menu(cam) and cam.num('mix') == 0 and not cam.num('hub')
    cam.tap(FN2)
    assert in_menu(cam) and cam.num('hub') == 1
    cam.tap(FN2)
    assert in_panel(cam) and cam.num('word') == FILM and loaded(cam) == KODACHROME
    cam.tap(FN2)
    cam.run(600)
    assert not is_open(cam) and loaded(cam) == PORTRA, 'the film from before'
    assert films(cam) == [*FIRST]
    reopen(cam)
    assert step(cam, DOWN) == KODACHROME and cam.num('wb_shift_ab') == 3


def test_the_case_holds_eleven(target):
    cam = opened(target)
    to_films(cam)
    for _ in range(12):
        if cam.num('mine_n') < 11 or _ == 11:
            if loaded(cam) not in films(cam):
                fav_tap(cam)
        step(cam, DOWN)
    assert cam.num('mine_n') == 11
    done(cam)
    assert len(saved(cam, 'film')) == 11
    reopen(cam)
    step(cam, LEFT, cam.num('gal_g'))
    assert cam.num('gal_g') == 0 and series(cam)[3] == 12, 'the original and eleven'
    step(cam, UP, cam.num('gal_sel'))
    step(cam, DOWN, 11)
    assert cam.num('gal_g') == 0 and cam.num('gal_sel') == 11


# ---- values ----

def test_every_film_keeps_its_own_values(target):
    cam = opened(target)
    step(cam, DOWN)
    to(cam, WARM)
    cam.dial(1, 3)
    to(cam, GRAIN)
    cam.dial(1, 4)
    to(cam, FILM)
    now = lambda: (loaded(cam), cam.num('wb_shift_ab'), cam.cfg('grain'))
    step(cam, DOWN)
    assert now() == (KODACHROME, 0, 0)
    step(cam, UP)
    assert now() == (PORTRA, 3, 4)
    step(cam, RIGHT)
    lut = loaded(cam)
    to(cam, AMOUNT)
    cam.dial(-1, 3)
    assert cam.num('ui_lut_strength') == 70 and cam.cfg('look_strength') == 100
    to(cam, FILM)
    step(cam, DOWN)
    assert cam.num('ui_lut_strength') == 100
    step(cam, UP)
    assert loaded(cam) == lut and cam.num('ui_lut_strength') == 70
    to(cam, AMOUNT)
    cam.dial(1, 9)
    assert cam.num('ui_lut_strength') == 100, 'a value stops at its end'
    to(cam, FILM)
    step(cam, LEFT)
    assert now() == (PORTRA, 3, 4)
    to(cam, WARM)
    cam.tap(FN1)
    assert now() == (PORTRA, 0, 4), 'Fn1: resets this value'
    to(cam, GRAIN)
    cam.tap(FN1)
    assert now() == (PORTRA, 0, 0), 'Fn1 on Grain resets grain too'
    cam.tap(FN2)
    assert cam.num('word') == FILM, 'Fn2 returns to film list'
    done(cam)
    assert not saved(cam, 'tune'), 'nothing is written for films as they are'


def test_the_words_of_the_lower_edge(target):
    cam = opened(target)
    cam.dial(1, 1, front=True)
    assert cam.num('word') == WARM, 'nothing loaded: amount is skipped'
    cam.tap(UP)
    assert cam.num('word') == FILM, 'up and down go by words where a value is turned'
    step(cam, DOWN)
    cam.dial(-1, 1, front=True)
    assert cam.num('word') == GRAIN
    cam.tap(DOWN)
    assert cam.num('word') == FILM
    cam.dial(1, 1, front=True)
    assert cam.num('word') == AMOUNT
    cam.dial(1, 1, front=True)
    cam.dial(1, 2)
    cam.tap(RIGHT)
    assert cam.num('wb_shift_ab') == 3, 'the rear dial and right turn it'
    cam.dial(-1, 1)
    cam.tap(LEFT)
    assert cam.num('wb_shift_ab') == 1 and cam.num('word') == WARM


def test_gate_leaves_by_itself(target):
    """Hands off: after a while only the box is left; what was chosen stays. In the menu nothing runs away."""
    cam = opened(target)
    step(cam, DOWN)
    cam.run(4000)
    assert in_panel(cam)
    cam.run(3500)
    assert not is_open(cam) and loaded(cam) == PORTRA
    reopen(cam)
    to(cam, WARM)
    cam.dial(1, 2)
    cam.run(7500)
    assert not is_open(cam) and cam.num('wb_shift_ab') == 2
    reopen(cam)
    cam.tap(DISP)
    cam.run(20000)
    assert in_menu(cam)


def test_the_oldest_values_make_room(target):
    cam = opened(target)
    to_films(cam)
    for i in range(45):
        cam.set('wb_shift_ab', 1 + i % 9)
        cam.tap(DOWN, 20, 160)
    assert cam.num('tune_n') == 40
    done(cam)
    assert len(saved(cam, 'tune')) == 40
    assert len(cam.files['A:\\NOVA.CFG']) < 6000 and cam.files['A:\\NOVA.CFG'].rstrip().endswith(b'end')


# ---- the settings file ----

def test_case_and_values_survive_a_restart(target):
    cam = opened(target)
    step(cam, RIGHT)
    lut = loaded(cam)
    fav_tap(cam)
    to(cam, CONTRAST)
    cam.dial(-1, 2)
    to(cam, FILM)
    step(cam, LEFT)
    step(cam, UP)
    to(cam, SAT)
    cam.dial(1, 2)
    done(cam)
    assert saved(cam, 'case') == ['1'] and saved(cam, 'film')[5] == '0,自然'
    assert sorted(saved(cam, 'tune')) == ['0,0,100,0,-10,0,0,0,0,自然', '26,0,100,0,0,0,0,20,0,'], saved(cam, 'tune')
    again = Camera(target, {**DISK, **{k: v for k, v in cam.files.items() if k.endswith('.CFG')}}).boot(1500)
    assert again.num('cfg_load_result') == 1 and case(again) == case(cam)
    assert (loaded(again), again.cfg('look_sat')) == (CLASSIC_NEG, 20)
    reopen(again)
    assert (again.num('gal_g'), again.num('gal_sel')) == (0, 5)
    assert step(again, DOWN) == lut and again.cfg('t_contrast') == -10 and again.cfg('look_sat') == 0


def test_an_empty_case_stays_empty(target):
    cam = opened(target)
    for _ in range(5):
        while cam.num('gal_g') or cam.num('gal_sel'):
            step(cam, LEFT if cam.num('gal_g') else UP)
        step(cam, DOWN)
        fav_tap(cam)
    assert cam.num('mine_n') == 0
    done(cam)
    assert saved(cam, 'case') == ['1'] and not saved(cam, 'film')
    again = reopen(Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500))
    assert again.num('mine_n') == 0
    step(again, LEFT, again.num('gal_g'))
    step(again, RIGHT)
    assert loaded(again) == LUT + again.num('first_my')


def test_the_five_rolls_of_gate_04_move_into_the_case(target):
    cam = opened(target)
    step(cam, DOWN)
    for word, way, n in ((AMOUNT, -1, 2), (WARM, 1, 3), (GRAIN, 1, 2)):
        to(cam, word)
        cam.dial(way, n)
    done(cam)
    old = ['roll0=0,0,0,100,100,0,0,0,0,0,0,0,0,', 'roll1=4,0,0,80,100,3,0,0,0,0,2,0,0,', 'roll2=0,0,331,100,60,0,-10,0,0,0,0,0,0,傍晚海边',
           'roll3=67,0,0,100,100,0,0,0,0,0,0,0,0,', 'roll4=0,0,99,100,100,0,0,0,0,0,0,0,0,不在卡里', 'rollnow=1']
    text = rewritten(cam, lambda lines: [l for l in lines if not l.startswith(('case=', 'film=', 'tune='))] + old)
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': text}).boot(1500)
    assert again.num('cfg_load_result') == 1 and case(again) == [(4, ''), (0, '傍晚海边'), (67, ''), (0, '不在卡里')]
    reopen(again)
    assert series(again, 0)[3] == 4, 'a LUT that is not on this card is kept, not shown'
    assert loaded(again) == PORTRA and again.num('gal_sel') == 1
    step(again, DOWN)
    assert loaded(again) >= LUT and (again.num('ui_lut_strength'), again.cfg('t_contrast')) == (60, -10)
    done(again)
    assert not saved(again, 'roll1') and '4,0,80,3,0,0,0,0,2,' in saved(again, 'tune'), saved(again, 'tune')


def test_damaged_lines_are_only_those_lines(target):
    cam = opened(target)
    step(cam, DOWN)
    to(cam, WARM)
    cam.dial(1, 2)
    done(cam)
    bad = ['film=', 'film=9999,x', 'film=4', 'film=-3,', 'film=0,', 'film=12,both', 'tune=1,2', 'tune=99999999,', 'tune=36,9,500,-99,3,0,0,0,0,', 'tune=4,x', 'roll9=1', 'roll2=1,', 'film=36,', 'case', 'tune=']
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': rewritten(cam, lambda lines: lines + bad)}).boot(1500)
    assert again.num('cfg_load_result') == 1 and films(again) == [*FIRST] and again.num('wb_shift_ab') == 2
    reopen(again)
    step(again, DOWN)
    assert loaded(again) == KODACHROME and (again.cfg('look_strength'), again.num('wb_shift_ab'), again.cfg('t_contrast')) == (100, 0, 3), 'a value out of its range is the default'


def test_a_film_changed_elsewhere_is_shown(target):
    cam = opened(target)
    done(cam)
    cam.cfg('look', PORTRA)
    cam.set('wb_shift_ab', 4)
    cam.call('feat_apply_look')
    reopen(cam)
    assert (cam.num('gal_g'), cam.num('gal_sel'), cam.num('wb_shift_ab')) == (0, 1, 4)


def test_reset_all_brings_the_first_case_back(target):
    cam = opened(target)
    step(cam, DOWN)
    fav_tap(cam)
    step(cam, DOWN)
    to(cam, WARM)
    cam.dial(1, 2)
    done(cam)
    cam.call('feat_reset_all')
    cam.run(200)
    reopen(cam)
    assert films(cam) == [*FIRST] and cam.num('tune_n') == 0 and loaded(cam) == 0 and cam.num('wb_shift_ab') == 0


# ---- keys and fingers ----

def test_disp_tap_is_the_menu_and_hold_shows_the_original(target):
    cam = opened(target)
    step(cam, DOWN)
    on = cam.sym['g_state']
    lit = [i for i in range(0, 256, 4) if cam.num(on + i) == 1]
    cam.packet(DISP, PRESS)
    cam.run(500)
    assert in_panel(cam) and cam.num('peek') == 1
    off = [i for i in lit if cam.num(on + i) == 0]
    assert len(off) == 1, 'the table is out while the key is down'
    assert not layer(cam)[:575].any(), 'and nothing stands on the picture but the word'
    cam.packet(DISP, RELEASE)
    cam.run(100)
    assert in_panel(cam) and cam.num('peek') == 0 and cam.num(on + off[0]) == 1
    for i in range(6):                               # at any millisecond
        cam.run(17 + i)
        cam.tap(DISP, 40 + i)
        assert in_menu(cam) == (i % 2 == 0), i


def tap(cam, x, y):
    cam.press(x * 3 // 4, y * 3 // 4)
    cam.run(500)


def stroke(cam, x0, y0, x1, y1):
    cam.swipe(x0 * 3 // 4, y0 * 3 // 4, x1 * 3 // 4, y1 * 3 // 4, steps=8)
    cam.run(400)


def test_touch(target):
    cam = opened(target)
    line = lambda i: 76 + 56 * i + (73 if i > cam.num('gal_sel') else 56 if i == cam.num('gal_sel') else 22)
    name = lambda g: short(cam, 'ser_x', g)
    word = lambda i: short(cam, 'low_x', i) + 20
    tap(cam, 200, line(2))
    assert loaded(cam) == KODACHROME, 'a line'
    tap(cam, name(1), 36)
    assert cam.num('gal_g') == 1 and loaded(cam) >= LUT, 'the name of a series'
    tap(cam, name(0), 36)
    assert cam.num('gal_g') == 0 and loaded(cam) == PORTRA, 'the first film of the case, not the original'
    stroke(cam, 200, 400, 200, 400 - 100)
    assert cam.num('gal_g') == 0 and cam.num('gal_sel') == 3, 'the list goes with the finger, two lines for a hundred pixels'
    stroke(cam, 300, 300, 180, 306)
    assert cam.num('gal_g') == 1, 'one series to the left'
    stroke(cam, 100, 300, 420, 306)
    assert cam.num('gal_g') == 0, 'and one back, however long the stroke is'
    tap(cam, word(WARM), 605)
    assert cam.num('word') == WARM and cam.num('turning'), 'a word: its scale is there at once'
    cam.touch(448 * 3 // 4, 600 * 3 // 4, 1)
    cam.run(60)
    cam.touch((448 + 800 * 3 // 24 + 4) * 3 // 4, 600 * 3 // 4, 3)
    cam.run(60)
    cam.touch((448 + 800 * 3 // 24 + 4) * 3 // 4, 600 * 3 // 4, 2)
    cam.run(60)
    assert cam.num('wb_shift_ab') == 3, 'the scale follows the finger'
    tap(cam, HOME[0] + 20, HOME[1] + 30)
    assert cam.num('word') == FILM and in_panel(cam), 'the box: back to the films'
    tap(cam, short(cam, 'low_x', 8) + 20, 605)
    assert in_menu(cam), 'the word menu'
    cam.tap(DISP)
    cam.run(500)
    tap(cam, 200, line(cam.num('gal_sel')))
    assert not is_open(cam), 'the line that is loaded: done'
    reopen(cam)
    tap(cam, 700, 200)
    assert not is_open(cam), 'the picture: done'
    reopen(cam)
    n = len(case(cam))
    cam.touch(150, line(cam.num('gal_sel')) * 3 // 4, 1)
    for _ in range(8):
        cam.run(90)
        cam.touch(150, line(cam.num('gal_sel')) * 3 // 4, 3)
    cam.touch(150, line(cam.num('gal_sel')) * 3 // 4, 2)
    cam.run(200)
    assert is_open(cam) and len(case(cam)) == n - 1, 'a finger that rests: into the case, or out of it'


def test_the_names_of_the_series(target):
    """The series in use stands in the middle and is larger; its neighbours never touch it or the edge; each can be tapped."""
    cam = opened(target)
    ng, name = cam.num('gal_ng'), lambda g: short(cam, 'ser_x', g)
    for g in range(ng):
        cam.run(300)
        assert cam.num('gal_g') == g and name(g) == 480
        seen = sorted((name(i), i) for i in range(ng) if cam.raw('ser_in', 1, i)[0])
        assert len(seen) >= 4 and seen[0][0] > 14 and seen[-1][0] < 946 and all(b[0] - a[0] > 70 for a, b in zip(seen, seen[1:])), seen
        a = layer(cam)[:66]
        assert not a[:, :8].any() and not a[:, 952:].any(), 'no name is cut off'
        step(cam, RIGHT)
    assert cam.num('gal_g') == 0
    for d in (-1, 1):
        cam.run(300)
        g = (cam.num('gal_g') + d) % ng
        tap(cam, name(g), 36)
        assert cam.num('gal_g') == g


def test_sixteen_series_of_ones_own(target):
    """As many series as a pack can hold: all are reached, in both directions, and nothing is drawn wrong."""
    pack = bytearray(my_pack())
    cam = opened(target, **{'A:\\MYLUTS.BIN': many_series(pack, 16)})
    assert cam.num('n_my_groups') == 16 and cam.num('gal_ng') >= 17
    seen = []
    for _ in range(cam.num('gal_ng')):
        step(cam, RIGHT)
        seen.append(cam.num('gal_g'))
    assert sorted(seen) == list(range(cam.num('gal_ng')))
    step(cam, LEFT, 3)
    cam.run(900)
    fresh(cam, 'sixteen series')


def many_series(pack, n):
    """The same few LUTs under n names."""
    ver, count, groups, _, at = struct.unpack_from('<4HI', pack, 4)
    recs = [bytes(pack[16 + 20 * groups + 32 * i:][:32]) for i in range(count)]
    head = 16 + 20 * n + 32 * n
    out = bytearray(b'NMLT' + struct.pack('<4HI', ver & 0xff, n, n, 0, head))
    for g in range(n):
        out += f'系列 {g + 1}'.encode().ljust(20, b'\0')
    for g in range(n):
        r = bytearray(recs[g % count])
        r[20] = g
        r[21] &= 3
        r[24:32] = bytes(8)
        r[:20] = f'第 {g + 1} 支'.encode().ljust(20, b'\0')
        out += r
    return bytes(out + pack[at:])


def test_beside_the_films_the_picture_is_touched(target):
    cam = opened(target)
    step(cam, RIGHT)
    was = loaded(cam)
    tap(cam, 200, 76 + 112 + 56 * 3 + 20)
    assert not is_open(cam) and loaded(cam) == was, 'below the last film: done, nothing is loaded'


# ---- what is said ----

def texts(cam):
    """Every text that is set from now on, and the signs that have to come from the camera's own font."""
    cam.said, cam.asked = set(), set()
    font = cam._font

    def asked(style, text, out, w):
        cam.asked.add(chr(int.from_bytes(cam.u.mem_read(text, 2), 'little')))
        return font(style, text, out, w)

    def add(u, addr, size, _):
        from unicorn.arm_const import UC_ARM_REG_R0
        cam.said.add(cam.string(u.reg_read(UC_ARM_REG_R0)))

    cam._font = asked
    at = cam.sym['text_add'] & ~1
    cam.u.hook_add(UC_HOOK_CODE, add, None, at, at)
    cam.u.ctl_flush_tb()


def test_what_the_list_says(target):
    cam = opened(target)
    texts(cam)
    step(cam, DOWN)
    cam.run(500)
    assert {'Portra 400', '温润柔和肤色，细腻高光过渡', '原图', '2 / 6'} <= cam.said, cam.said
    to(cam, WARM)
    cam.dial(1, 3)
    cam.run(300)
    assert {'冷暖', '+3'} <= cam.said
    to(cam, GRAIN)
    cam.run(2200)
    assert any('取景' in s for s in cam.said), 'left alone a value says what it does'
    to(cam, FILM)
    cam.said.clear()
    step(cam, RIGHT)
    cam.run(500)
    assert {'徕卡', '自然', '鲜艳'} <= cam.said and any(re.search('黑白|淡彩|自然色|浓彩', s) for s in cam.said), cam.said
    assert not any('调校' in s or ' · ' in s for s in cam.said), cam.said


def test_a_lut_without_a_measured_tone(target):
    cam = opened(target, **{'A:\\MYLUTS.BIN': my_pack()[:-32]})
    texts(cam)
    step(cam, RIGHT)
    assert '你放在卡里的 LUT' in cam.said, cam.said


def test_the_corner_of_the_live_view(target):
    """Nothing, the box of the film, or its name; without a film nothing at all."""
    cam = opened(target)
    step(cam, DOWN)
    done(cam)
    a = layer(cam)
    assert (a[HOME[1]:HOME[1] + 64, HOME[0]:HOME[0] + 48] == 255).all() and (a > 0).sum() == 48 * 64
    for want in (2, 0, 1):
        reopen(cam)
        menu(cam, 3, 0)
        while cam.num('gate_corner') != want:
            cam.tap(LEFT if cam.num('gate_corner') > want else RIGHT)
        cam.tap(PLAY)
        cam.run(2500)
        cam.stock_frame(0)
        cam.run(300)
        cam.stock_frame(0)
        a = layer(cam)
        if want == 1:
            assert (a > 0).sum() == 48 * 64
        else:
            assert not a[HOME[1]:, HOME[0]:].any() and a[60:110].any() == (want == 2) and not a[110:].any(), want
    assert saved(cam, 'corner') == ['1']
    reopen(cam)
    step(cam, UP)
    assert loaded(cam) == 0
    done(cam)
    cam.stock_frame(0)
    assert not layer(cam).any(), 'the original picture leaves nothing behind'


def test_the_box_makes_room_for_the_camera(target):
    """Where the camera writes into the corner the box stands higher, and goes back when the place is free again."""
    cam = opened(target)
    step(cam, DOWN)
    done(cam)
    stock = np.zeros((640, 960), np.uint32)
    stock[590:626, 808:888] = 0xFFFFFFFF
    for picture, at, other in ((stock, ALT, HOME), (0, HOME, ALT), (stock, ALT, HOME)):
        for _ in range(4):
            cam.stock_frame(picture)
            cam.run(260)
        cam.stock_frame(picture)
        a = layer(cam)
        assert (a[at[1]:at[1] + 64, at[0]:at[0] + 48] == 255).all(), at
        hole = a[other[1] + 1:other[1] + 64, other[0] + 13:other[0] + 48] if other == HOME else a[other[1]:other[1] + 50, other[0]:other[0] + 34]
        assert not hole.any(), 'only one box'
    reopen(cam)
    cam.run(300)
    done(cam)
    a = layer(cam)
    assert (a[ALT[1]:ALT[1] + 64, ALT[0]:ALT[0] + 48] == 255).all(), 'the flight ends where the box will stand'
    cam.put(SHOOTING, 2)                             # the camera plays pictures
    for _ in range(3):
        cam.stock_frame(0)
        cam.run(100)
    assert not layer(cam).any(), 'no box over a picture that is played'


def test_english(target):
    cam = opened(target)
    cam.cfg('lang', 1)
    cam.call('i18n_tick')
    texts(cam)
    cam.set('g_hash_valid', 0)
    cam.set('g_ui_dirty', 1)
    step(cam, DOWN)
    step(cam, RIGHT)
    to(cam, WARM)
    cam.run(2400)
    ours = [s for s in cam.said if re.search('[一-鿿]', s) and s not in ('徕卡', '自然', '鲜艳', '旅行')]
    assert 'My case' in cam.said and any(re.search('cool', s, re.I) for s in cam.said) and not ours, (ours, cam.said)


# ---- the menu ----

def pages(cam):
    """The rows of the menu as the ARM image has them: page -> [(Chinese label, value address, lo, hi, step, act, place)]."""
    out = []
    for t in range(5):
        base = cam.sym['gate_tabs'] + 16 * t
        rows, n = cam.num(base + 8), cam.num(base + 12)
        size = 16 * 4
        out.append([(cam.string(cam.num(rows + size * r)), *(cam.num(rows + size * r + 24 + 4 * k) for k in range(4)), cam.num(rows + size * r + 52), cam.raw(rows + size * r + 61, 1)[0])
                    for r in range(n)])
    return out


def menu(cam, page=None, row=0):
    """To the stand, or on to a row in one of the pockets."""
    if not in_menu(cam):
        if cam.num('word') != FILM:
            to(cam, FILM)
        cam.tap(DISP)
        cam.run(600)
    if page is None:
        return
    if cam.num('mix'):
        cam.tap(FN2)
    while cam.num('tab') != page:
        cam.dial(1, 1, front=not cam.num('hub'))
    if cam.num('hub'):
        cam.tap(SET)
    assert not cam.num('hub') and cam.num('tab') == page
    while cam.num('row_at', 4 * page) != row:
        cam.tap(DOWN)


def test_every_row_of_the_menu_can_be_read_and_changed(target):
    cam = opened(target)
    all_rows = pages(cam)
    assert [len(p) for p in all_rows] == [8, 7, 4, 8, 8] and [r[0] for r in all_rows[3]] == ['角标', '电量数字', '打开 Gate', '触发方式', '语言', '主题皮肤', '内置胶片', 'EVF 居中'] and all_rows[0][6][0] == '全局颗粒'
    for t, rows in enumerate(all_rows):
        for r, (label, addr, lo, hi, step, act, _) in enumerate(rows):
            if not addr or label in ('语言', '框外压暗', '快门声'):
                continue
            menu(cam, t, r)
            before = cam.num(addr)
            cam.tap(RIGHT)
            up = cam.num(addr)
            if label == '4:3 全高':                   # the test camera has no sensor modes: refused, with a reason
                assert up == before and cam.num('say_until')
                continue
            cam.tap(LEFT)
            cam.tap(LEFT)
            down = cam.num(addr)
            assert lo <= down <= up <= hi and up != down, (label, before, up, down)
            while cam.num(addr) != before and is_open(cam):
                cam.tap(RIGHT if cam.num(addr) < before else LEFT)
            assert is_open(cam), label
    menu(cam, 1, 5)
    was = cam.cfg('guide_dim')
    cam.tap(RIGHT)
    assert cam.cfg('guide_dim') == was, 'without a frame there is nothing to darken'
    cam.cfg('guides', 1)
    cam.tap(RIGHT)
    assert cam.cfg('guide_dim') == was + 1


def test_every_setting_points_at_its_place(target):
    """The line from a row ends at the part of the camera it works on, and the camera shows the side where that is."""
    WHOLE, SENSOR, GLASS, MOUNT, SHUTTER, REC, MODE, FINDER, CARD, SCREEN, EYE, DISP_, MENU_, DEL_, POWER, FN3_, FN1_, SEND, BEHIND, KEY = range(20)
    want = {'绿品偏色': SENSOR, '中间调': SENSOR, '黑位': SENSOR, '白位': SENSOR, '胶片自带白平衡': SENSOR, '分色': SENSOR, '全局颗粒': SENSOR, '柔光': GLASS,
            '创意拍法': MODE, '实时减光': GLASS, '副厂镜头电子前帘': MOUNT, '快门声': SHUTTER, '构图框': SCREEN, '框外压暗': SCREEN, '安全区': SCREEN,
            '录制时长': REC, '4:3 全高': SENSOR, '同步扫描': SHUTTER, '扫描频率': SHUTTER,
            '角标': SCREEN, '电量数字': SCREEN, '打开 Gate': KEY, '触发方式': KEY, '语言': SCREEN, '主题皮肤': WHOLE, '内置胶片': SCREEN, 'EVF 居中': EYE,
            '版本': WHOLE, '快门次数': SHUTTER, '开机次数': POWER, '设置文件': CARD, '恢复默认': WHOLE, '基于 NOVA': WHOLE, 'G100D 移植': WHOLE, '手机 App': WHOLE}
    cam = opened(target)
    rows = pages(cam)
    assert {r[0]: r[6] for p in rows for r in p} == want
    menu(cam, 0, 0)
    for t, page in enumerate(rows):
        for r, (label, *_) in enumerate(page):
            menu(cam, t, r)
            cam.run(700)
            part = cam.call('row_part')
            if want[label] == KEY:
                assert part == DISP_, 'the key that opens Gate'
            else:
                assert part == want[label], label
            turned = struct.unpack('<h', cam.raw(cam.sym['PARTS'] + part * 12 + 8, 2))[0]
            assert cam.num('cam_turn') == 1024 * turned, label
            if part in (SCREEN, EYE, DISP_):
                assert turned == 1, label
            if part in (SENSOR, GLASS, MOUNT, REC):
                assert turned == 0, label
    for combo, part in enumerate((MENU_, DISP_, FN1_, DEL_, FN3_, SEND)):
        cam.cfg('open_combo', combo)
        menu(cam, 3, 2)
        assert cam.call('row_part') == part, combo
    cam.tap(FN2)
    cam.dial(1, 1, front=True)
    cam.run(500)
    for (t, r), part in {(0, 1): SCREEN, (4, 0): BEHIND, (3, 0): SCREEN, (1, 1): GLASS, (2, 0): REC}.items():
        menu(cam, t, r)
        cam.run(700)
        assert cam.call('row_part') == part and cam.num('cam_turn') == (1024 if part in (SCREEN, BEHIND) else 0), ('chosen from behind', t, r)


WINDOW = slice(264, 400), slice(114, 320)             # the screen of the camera that is drawn, inside its frame


def test_the_camera_turns_when_it_is_asked_to(target):
    """Front or back is chosen on the stand and kept, also over a restart. From behind the picture shows through its screen, and only there."""
    cam = opened(target, **STUFF)
    texts(cam)
    menu(cam)
    cam.run(900)
    assert '前拨轮看背面' in cam.said and '快门次数' in cam.said
    solid(cam, 'the front')
    cam.said.clear()
    cam.dial(1, 1, front=True)
    assert cam.num('tab') == 0 and cam.num('gate_side') == 1 and 0 < cam.num('cam_turn') < 1024, 'it turns, and it takes a moment'
    cam.dial(1, 1, front=True)
    assert cam.num('gate_side') == 1, 'a dial turned on does not send it back at once'
    cam.run(900)
    a = whole(cam)[:, :960]
    assert not a[WINDOW].any(), 'nothing lies over the picture'
    rest = (a & 255) < 255
    rest[258:406, 108:328] = False
    assert not rest.any(), 'and it shows nowhere else'
    assert '前拨轮看正面' in cam.said and '胶片' in cam.said
    cam.cfg('guides', 9)
    cam.cfg('guide_dim', 3)
    cam.run(400)
    b = whole(cam)[:, :960] & 255
    assert not b[310:350, 130:300].any() and b[264:276, 130:300].min() > 100, 'the frame lines stand on it, and it is dark outside them'
    cam.cfg('guides', 0)
    menu(cam, 0, 1)
    cam.run(900)
    assert not whole(cam)[WINDOW].any(), 'what is set is seen at once'
    was = cam.cfg('t_mid')
    cam.tap(RIGHT)
    assert cam.cfg('t_mid') > was and not whole(cam)[WINDOW].any()
    menu(cam, 1, 1)
    cam.run(900)
    solid(cam, 'the lens is in front')
    tap(cam, 240, 300)
    cam.run(900)
    assert cam.num('cam_turn') == 1024 and cam.num('gate_side') == 1 and not cam.num('hub') and not whole(cam)[WINDOW].any(), 'a look at the other side'
    cam.tap(DOWN)
    cam.run(900)
    assert cam.num('cam_turn') == 0, 'the next row: where its place is'
    cam.tap(FN2)
    cam.run(900)
    assert cam.num('cam_turn') == 1024, 'on the stand as it was chosen'
    fresh(cam, 'from behind', 400)
    tap(cam, 80, 100)
    assert in_panel(cam), 'the name of the film: to the films'
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['side'] == '1'
    again = Camera(target, {**DISK, **STUFF, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500)
    again.hold(DISP, 700)
    menu(again)
    again.run(900)
    assert again.num('cam_turn') == 1024
    tap(again, 240, 300)
    again.run(900)
    assert again.num('cam_turn') == 0 and again.num('hub') and again.num('gate_side') == 0, 'a tap turns it as well'


def test_what_the_camera_says_about_itself(target):
    """The stand: battery in five steps or the mains, a lens or none, the two counts, the clock."""
    cam = opened(target)
    texts(cam)
    menu(cam)

    def said():
        cam.said.clear()
        cam.set('g_hash_valid', 0)
        cam.run(1300)
        return cam.said

    shown = {}
    for code, text in ((1, '100%'), (2, '75%'), (3, '50%'), (4, '20%'), (5, '5%'), (0, '外接电源')):
        cam.u.mem_write(BATTERY, struct.pack('<H', code))
        assert text in said(), (code, cam.said)
        shown[code] = cam.raw(FB + 4096 * 300, 4096 * 90)
    assert len(set(shown.values())) == 5 and shown[0] == shown[1], 'five pictures; on the mains all cells are full'
    assert '未识别' in cam.said and '14:05' in cam.said and 'DC-G100D' in cam.said
    bare = cam.raw(FB + 4096 * 200, 4096 * 200)
    cam.u.mem_write(LENS, b'\1')
    assert '已装' in said() and bare != cam.raw(FB + 4096 * 200, 4096 * 200), 'and the lens is drawn'
    cam.u.mem_write(LENS, b'\2')
    assert '未识别' in said(), 'a lens without contacts says nothing'


def solid(cam, what, h=640, w=960):
    a = whole(cam, h, w) & 255
    if cam.num('cam_turn') == 1024:                  # from behind: the screen is a window
        assert not a[WINDOW].any(), what
        a[258:406, 108:328] = 255
    assert a.min() == 255, (what, 'the picture shows through', int((a < 255).sum()), [int(v[0]) for v in np.nonzero(a < 255)])


def test_the_menu_redrawn_from_nothing_is_the_same(target):
    cam = opened(target, **STUFF)
    menu(cam)

    def check(what):
        cam.run(600)
        fresh(cam, what, 400)
        solid(cam, what)

    check('the stand')
    for page in range(5):
        menu(cam, page, 0)
        check(page)
        cam.tap(DOWN)
        cam.tap(DOWN)
        cam.tap(RIGHT)
        check((page, 'moved'))
    cam.cfg('lang', 1)
    cam.run(100)
    check('English')
    cam.tap(FN2)
    check('the stand in English')
    cam.cfg('lang', 0)
    menu(cam, 0, 5)
    cam.tap(SET)
    check('eight colours')
    cam.dial(1, 3)
    cam.tap(RIGHT)
    cam.tap(SET)
    cam.tap(RIGHT)
    check('a colour')
    cam.tap(FN2)
    check('back')


def test_a_number_is_turned_with_the_dial(target):
    cam = opened(target)
    menu(cam, 0, 1)
    cam.tap(SET)
    cam.dial(1, 3)
    assert cam.cfg('t_mid') == 15 and cam.num('row_at') == 1, 'the dial changes the number now'
    cam.tap(SET)
    cam.dial(1)
    assert cam.cfg('t_mid') == 15 and cam.num('row_at') == 2
    cam.dial(-1)
    cam.tap(FN1)
    assert cam.cfg('t_mid') == 0, 'Fn1: back to the default'
    menu(cam, 2, 3)
    hz = cam.num('edit_hz')
    cam.tap(RIGHT)
    assert cam.num('edit_hz') == hz + 10
    cam.hold(RIGHT, 6000, every=30)
    assert cam.num('edit_hz') > hz + 1500, 'faster while it is held'


def test_eight_colours(target):
    cam = opened(target)
    menu(cam, 0, 5)
    cam.tap(SET)
    cam.dial(1)
    table = cam.raw('g_packed_lut', 5832)
    cam.tap(RIGHT)
    cam.tap(RIGHT)
    assert cam.num('cfg', CFG['cm_s0'] + 4) == 10
    assert cam.raw('g_packed_lut', 5832) != table, 'seen at once'
    cam.dial(1, 1, front=True)
    cam.tap(LEFT)
    assert cam.num('cfg', CFG['cm_h0'] + 4) == -1, 'the front dial goes to the other column'
    cam.tap(FN1)
    assert cam.num('cfg', CFG['cm_h0'] + 4) == 0
    cam.tap(SET)
    cam.dial(1, 2)
    assert cam.num('cfg', CFG['cm_h0'] + 4) == 2 and cam.num('mix_at') == 1, 'held with SET, turned with the dial'
    cam.tap(FN2)
    cam.tap(FN2)
    assert in_menu(cam) and not cam.num('mix') and cam.num('row_at') == 5


# ---- the recipes ----

class Recipe:
    """One of 创意拍法, as the ARM image has it."""
    N = 8

    def __init__(self, cam, i):
        at = cam.sym['RECIPES'] + 80 * i
        text = [cam.string(cam.num(at + 4 * k)) for k in range(10)]
        self.name, self.mode, self.time, self.stop, self.iso = text[0], text[4], text[5], text[7], text[9]
        self.film, self.contrast, self.high, self.shadow, self.sat, self.nd = struct.unpack('<B4bB', cam.raw(at + 40, 6))
        self.steps = [cam.string(cam.num(at + 48 + 4 * k)) for k in range(8)]


def recipes(cam, i=None):
    """To the list, or on to one of them."""
    menu(cam, 1, 0)
    if not cam.num('les'):
        cam.tap(SET)
        cam.run(700)
    assert cam.num('les') == 1
    if i is not None:
        while cam.num('les_at') != i:
            cam.tap(DOWN)
        cam.tap(SET)
        assert cam.num('les') == 2


def shown(cam, i, full):
    """How far the picture on the display is from the one in design/shots: the mean difference, 0..255."""
    name = 'road fall crowd square pan stars torch zoom'.split()[i]
    want = np.asarray(Image.open(SHOTS / f'{name}-{full}.jpg').convert('RGB')).astype(int)
    got = whole(cam)[144:432, 24:456]
    return np.abs(np.stack([got >> 24, got >> 16 & 255, got >> 8 & 255], -1).astype(int) - want).mean()


def test_the_recipes_and_their_pictures(target):
    """The list shows what comes out of each; a recipe begins with the moment, the finished photograph comes down over it, and
    left or right compares the two."""
    cam = opened(target, **STUFF)
    for lang in (0, 1):
        cam.cfg('lang', lang)
        cam.call('i18n_init')
        recipes(cam)
        for i in range(Recipe.N):
            assert cam.num('les_at') == i
            cam.run(900)
            assert shown(cam, i, 1) < 6, (i, shown(cam, i, 1))
            if lang:
                solid(cam, (i, 'list'))
            cam.tap(DOWN)
        cam.tap(FN2)
        assert cam.num('les') == 0 and not cam.num('hub')
    fresh_at = {2, 5}
    for i in range(Recipe.N):
        recipes(cam, i)
        cam.run(800)
        assert cam.num('les_full') == 0 and shown(cam, i, 0) < 9, (i, shown(cam, i, 0))
        cam.run(1700)
        assert cam.num('les_full') == 1 and shown(cam, i, 1) < 6, (i, shown(cam, i, 1))
        if i in fresh_at:
            fresh(cam, i, 700)
            solid(cam, i)
            cam.tap(LEFT)
            cam.run(900)
            assert shown(cam, i, 0) < 9
            cam.run(2000)
            assert cam.num('les_full') == 0, 'it stays as it was chosen'
        cam.tap(FN2)
    recipes(cam, 7)
    cam.tap(DOWN)
    assert (cam.num('les'), cam.num('les_at')) == (2, 0), 'from one to the next'
    cam.packet(DISP, PRESS)
    cam.run(700)
    assert not cam.num('peek')
    cam.packet(DISP, RELEASE)
    cam.run(900)
    assert in_panel(cam)


def test_the_recipes_say_what_to_dial(target):
    """What stands in them is possible on this camera, and every film is one that is on the shelf."""
    cam = opened(target, **STUFF)
    for i in range(Recipe.N):
        r = Recipe(cam, i)
        assert r.mode in 'MS' and (r.stop == '自动') == (r.mode == 'S') and r.iso in ('200', '400', '800', '1600'), r.name
        assert all(r.steps) and r.time.endswith(' 秒'), r.name
        assert all(v % 5 == 0 for v in (r.contrast, r.high, r.shadow)) and r.sat % 10 == 0, 'the steps of the scale'
        cam.call('choose', r.film)
        cam.call('gal_locate', r.film)
        assert series(cam)[0] == 0 or r.film in films(cam), r.name
        seconds = eval(r.time[:-2])
        assert r.nd == 0 or (r.mode == 'M' and seconds >= 1), 'LiveND needs Live View Composite, and that M and a slow shutter'


def test_one_key_sets_a_recipe_and_takes_it_back(target):
    cam = opened(target, **STUFF)
    for f, warm in ((CINESTILL, 3), (KODACHROME, -2)):  # both have values of their own
        cam.call('load_id', f)
        cam.set('wb_shift_ab', warm)
        cam.cfg('t_contrast', 20)
        cam.call('tune_keep')
    for i in (0, 3):
        r = Recipe(cam, i)
        recipes(cam, i)
        cam.tap(SET)
        assert not is_open(cam), 'the live view is free'
        assert loaded(cam) == r.film and cam.num('livend_mode') == r.nd
        assert (cam.num('wb_shift_ab'), cam.cfg('t_contrast')) == (0, r.contrast)
        assert cam.cfg('t_highlights') == r.high
        cam.call('feat_chip_text', cam.sym['say'])
        assert cam.string(cam.sym['say']).split() == [r.mode, *r.time.split(), r.stop, 'ISO', r.iso], 'what has to be dialled, in the live view'
        reopen(cam)
        menu(cam, 1, 0)
        assert cam.string(cam.call('gate_recipe_text', 0)) == r.name
    recipes(cam, 3)
    cam.tap(SET)
    assert is_open(cam) and loaded(cam) == KODACHROME and cam.num('livend_mode') == 0, 'the second took back the first'
    assert cam.cfg('t_contrast') == 20 and cam.num('wb_shift_ab') == -2
    cam.call('choose', CINESTILL)
    assert cam.cfg('t_contrast') == 20 and cam.num('wb_shift_ab') == 3, 'its own values came back'
    cam.call('choose', KODACHROME)
    cam.tap(SET)
    reopen(cam)
    step(cam, DOWN)                                  # another film by hand: the recipe is over
    menu(cam, 1, 0)
    assert cam.string(cam.call('gate_recipe_text', 0)) == '8 种'


def test_the_recipes_by_touch(target):
    cam = opened(target, **STUFF)
    menu(cam, 1, 1)
    tap(cam, 700, 174 - 8)
    cam.run(900)
    assert cam.num('les') == 1, 'the row'
    tap(cam, 700, 174 + 47 * 4 - 8)
    cam.run(2600)
    assert (cam.num('les'), cam.num('les_at'), cam.num('les_full')) == (2, 4, 1)
    tap(cam, 240, 300)
    assert cam.num('les_full') == 0, 'the picture: compare'
    stroke(cam, 800, 400, 600, 405)
    assert cam.num('les_at') == 5, 'a stroke: the next one'
    tap(cam, 100, 110)
    assert cam.num('les') == 1, 'its name: one step back'
    tap(cam, 700, 174 + 47 * 1 - 8)
    tap(cam, 400, 590)
    assert not is_open(cam) and loaded(cam) == Recipe(cam, 1).film, 'the key'


def test_the_recipes_without_their_pictures(target):
    """An older file, a damaged picture, no file, a card that is pulled: the camera stands there instead, and the key still works."""
    good = STUFF['A:\\GATESKIN.BIN']
    at, n = struct.unpack_from('<2I', good, 16 + 64 + 8)
    hurt = bytearray(good)
    hurt[at + 9000] ^= 4
    older = bytearray(good)
    older[72:76] = b'SKIN'
    for name, files in (('none', {}), ('older', {'A:\\GATESKIN.BIN': bytes(older)}), ('hurt', {'A:\\GATESKIN.BIN': bytes(hurt)})):
        cam = opened(target, **files)
        recipes(cam)
        cam.run(900)
        assert cam.num('shot_none') == 1, name
        solid(cam, name)
        cam.tap(DOWN)
        cam.tap(SET)
        cam.run(600)
        solid(cam, name)
        cam.tap(SET)
        assert not is_open(cam) and loaded(cam) == Recipe(cam, 1).film, name
    cam = opened(target, **STUFF)
    recipes(cam)
    cam.run(900)
    cam.files.pop('A:\\GATESKIN.BIN')
    cam.tap(DOWN)
    cam.run(900)
    assert cam.num('shot_none') == 1 and cam.num('les') == 1
    solid(cam, 'pulled')


def test_a_click_in_the_recipes_never_waits_long(target):
    cam = opened(target, **STUFF)
    cam.cfg('theme', 1)
    recipes(cam)
    worst = busy(cam)
    for k in (DOWN, DOWN, SET, LEFT):
        cam.tap(k)
        cam.run(450)
    assert 0 < worst[0] / 2.6 < 6e6, f'{worst[0] / 2.6e6:.1f} M instructions in one go'
    print(f'    longest stretch {worst[0] / 2.6e6:.1f} M instructions')


def test_reset_asks_twice(target):
    cam = opened(target)
    menu(cam, 0, 2)
    cam.tap(RIGHT)
    menu(cam, 4, 4)
    cam.tap(SET)
    assert cam.cfg('t_black') == 1 and in_menu(cam)
    cam.run(4500)
    cam.tap(SET)
    assert cam.cfg('t_black') == 1, 'too late: it asks again'
    cam.tap(SET)
    cam.run(200)
    assert cam.cfg('t_black') == 0 and in_menu(cam)
    cam.tap(SET)
    cam.tap(DOWN)
    cam.tap(UP)
    cam.cfg('t_black', 3)
    cam.tap(SET)
    assert cam.cfg('t_black') == 3, 'another row in between: from the beginning'


def test_leaving_the_menu(target):
    for how in (PLAY, HALF):
        cam = opened(target)
        menu(cam, 0, 2)
        cam.tap(RIGHT)
        cam.packet(how, PRESS)
        cam.run(100)
        assert not is_open(cam) and cam.cfg('t_black') == 1
        cam.packet(how, RELEASE)
        cam.run(6000)
        assert cam.config()['t_black'] == '1'
        cam.hold(DISP, 500)
        assert in_panel(cam), 'Gate always opens with the films'


def test_the_menu_by_touch(target):
    cam = opened(target)
    menu(cam)
    tap(cam, 830, 340)                               # the third pocket
    assert cam.num('tab') == 2 and not cam.num('hub')
    tap(cam, 540 + 88 * 3, 110)
    assert cam.num('tab') == 3, 'the things look out of the pocket: each is its page'
    tap(cam, 700, 174 + 50 * 3 - 8)
    assert cam.num('row_at', 12) == 3 and cam.num('nova_trig_mode') == 0
    tap(cam, 700, 174 + 50 * 3 - 8)
    assert cam.num('nova_trig_mode') == 1, 'a second tap changes it'
    tap(cam, 540, 100)
    assert cam.num('tab') == 0
    tap(cam, 700, 174 + 50 - 8)
    assert cam.num('row_at') == 1
    cam.swipe((88 + 295) * 3 // 4, 600 * 3 // 4, (88 + 400) * 3 // 4, 600 * 3 // 4, steps=8)
    assert cam.cfg('t_mid') > 0, 'the key follows the finger'
    stroke(cam, 800, 400, 600, 405)
    assert cam.num('tab') == 1, 'a stroke: the next pocket'
    tap(cam, 700, 174 + 50 * 4 - 8)
    at = struct.unpack('<12h', cam.raw('opt_x', 24))
    tap(cam, at[4] + 20, 590)
    assert cam.cfg('guides') == 4, 'a word on the key'
    tap(cam, 240, 300)
    assert not cam.num('hub') and cam.num('flip') == 1, 'the camera: it turns'
    tap(cam, 80, 110)
    assert cam.num('hub') == 1, 'the name of the page: back to the stand'
    tap(cam, 80, 100)
    assert not cam.num('hub') and cam.num('tab') == 4 and cam.num('row_at', 16) == 1, 'the count: to its row'
    tap(cam, HOME[0] + 20, HOME[1] + 30)
    assert in_panel(cam), 'the box: the films'


def test_holding_disp_in_the_menu_shows_the_picture(target):
    """The picture alone, with the value on its lower edge; left, right and the dial still turn it."""
    cam = opened(target)
    menu(cam, 0, 1)
    cam.packet(DISP, PRESS)
    cam.run(700)
    a = layer(cam)
    assert not a[:545].any() and a[545:].any() and (a > 0).mean() < .05
    cam.tap(RIGHT)
    cam.dial(1, 2)
    assert cam.cfg('t_mid') == 15
    cam.packet(DISP, RELEASE)
    cam.run(600)
    assert in_menu(cam) and not cam.num('hub')
    solid(cam, 'after it')


def test_everything_that_is_said_has_letters(target):
    """Chinese texts are drawn with outlines of their own: none may be missing."""
    cam = opened(target)
    texts(cam)
    for _ in range(cam.num('gal_ng')):
        step(cam, RIGHT)
        step(cam, DOWN)
    for word in range(8):
        to(cam, word)
        cam.dial(1)
        cam.run(200)
    menu(cam)
    for _ in range(2):
        cam.dial(1, 1, front=True)
        cam.run(500)
    for page in range(5):
        menu(cam, page, 0)
        for _ in range(8):
            cam.tap(DOWN)
            cam.run(60)
    recipes(cam, 0)
    for _ in range(8):
        cam.tap(DOWN)
        cam.run(60)
    assert cam.asked <= set('旅行'), cam.asked         # a series of the test pack


def busy(cam):
    """Counts the longest stretch of work between two looks at the keys: bytes of code run, about 2.6 for each instruction.
    The clock of the emulated camera goes on only while the task of Gate sleeps."""
    done, clock, worst = [0], [cam.clock], [0]

    def block(u, addr, size, _):
        if cam.clock != clock[0]:
            worst[0], done[0], clock[0] = max(worst[0], done[0]), 0, cam.clock
        done[0] += size

    cam.u.hook_add(UC_HOOK_BLOCK, block)
    cam.u.ctl_flush_tb()                             # blocks translated before have no hooks
    return worst


def test_a_click_never_waits_long(target):
    """On the films: one click after the other, and through the series; the boxes are painted in between."""
    cam = opened(target, **STUFF)
    worst = busy(cam)
    for keys in ((DOWN,) * 3, (RIGHT,), (RIGHT,), (DOWN,) * 4, (RIGHT,) * 4):
        for k in keys:
            cam.tap(k, 30, 30)
        cam.run(150)
    assert 0 < worst[0] / 2.6 < 6e6, f'films: {worst[0] / 2.6e6:.1f} M instructions in one go'
    print(f'    longest stretch {worst[0] / 2.6e6:.1f} M instructions')


def test_a_click_on_a_value_never_waits_long(target):
    cam = opened(target, **STUFF)
    step(cam, DOWN)
    worst = busy(cam)
    for word, bits in ((AMOUNT, DIAL_L), (GRAIN, DIAL_R), (FILM, DIAL_L)):
        to(cam, word)
        for _ in range(3):
            cam.packet(bits, CLICK)
            cam.run(30)
        cam.run(150)
    assert 0 < worst[0] / 2.6 < 6e6, f'values: {worst[0] / 2.6e6:.1f} M instructions in one go'


def click_through_the_menu(target, theme):
    cam = opened(target, **STUFF)
    cam.cfg('theme', theme)
    worst = busy(cam)
    cam.tap(DISP)
    cam.run(450)
    for _ in range(2):                               # the camera round, and round again
        cam.dial(1, 1, front=True)
        cam.run(450)
    cam.tap(SET)
    cam.run(350)
    for _ in range(2):
        cam.dial(1, 1, front=True)
        cam.tap(DOWN)
        cam.run(60)
    cam.tap(DISP)
    cam.run(300)
    assert 0 < worst[0] / 2.6 < 6e6, f'theme {theme}: {worst[0] / 2.6e6:.1f} M instructions in one go'
    print(f'    theme {theme}: longest stretch {worst[0] / 2.6e6:.1f} M instructions')


def test_a_click_in_the_menu_never_waits_long(target):
    """The same with the heaviest materials: from page to page, and while the camera turns."""
    click_through_the_menu(target, 1)


def test_a_click_in_the_menu_never_waits_long_straw(target):
    click_through_the_menu(target, 4)


def test_a_click_in_the_menu_never_waits_long_dots(target):
    click_through_the_menu(target, 6)


# ---- films, themes, finder ----

def test_without_luts_on_the_card(target):
    """The 47 films of the firmware alone: eight series, no film twice, no series without a name."""
    cam = opened(target, **{'A:\\MYLUTS.BIN': b''})
    films = {title: names for title, names in shelf(cam).items() if title != '片匣'}
    assert {t: len(x) for t, x in films.items()} == {'LUMIX': 6, '柯达': 8, '富士胶卷': 8, '富士直出': 4, '小众胶卷': 5, '拍立得': 3, '黑白': 5, '电影': 8}, {t: len(x) for t, x in films.items()}
    every = [f for x in films.values() for f, _ in x]
    assert len(every) == len(set(every)) == 47


def test_eight_themes(target):
    """Every theme, with its materials from the card: no hole in the menu, the same when it is drawn again, the picture free on
    the films; no two are alike; the choice survives the power switch."""
    cam = opened(target, **STUFF)
    to_films(cam)
    step(cam, RIGHT)                                 # Kodak: some of these are in the case, the handle of the theme hangs on them
    menu(cam, 3, 5)
    stands, panels = [], []
    for t in range(8):
        assert cam.cfg('theme') == t
        cam.run(1200)
        assert cam.num('sk_state') == 2, t
        solid(cam, t)
        fresh(cam, (t, 'pocket'), 600)
        cam.tap(FN2)
        cam.run(900)
        solid(cam, (t, 'stand'))
        fresh(cam, (t, 'stand'), 600)
        stands.append(cam.raw(FB, 640 * 4096))
        cam.tap(FN2)
        cam.run(900)
        fresh(cam, (t, 'films'), 600)
        assert not layer(cam)[66:570, 500:].any(), t
        panels.append(cam.raw(FB, 640 * 4096))
        menu(cam, 3, 5)
        if t < 7:
            cam.tap(RIGHT)
    assert [stands.index(x) for x in stands] == [panels.index(x) for x in panels] == list(range(8)), ([stands.index(x) for x in stands], [panels.index(x) for x in panels])
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['theme'] == '7'
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500)
    assert again.cfg('theme') == 7, 'Leica Red'


def test_the_menu_without_its_materials(target):
    """No file, a damaged file, a card that is pulled while it is read: the same menu on a plain ground, and the keys work."""
    good = STUFF['A:\\GATESKIN.BIN']
    flip = bytearray(good)
    at = struct.unpack_from('<2I', good, 8)
    flip[at[0] + 5000] ^= 0x10
    for name, files in (('none', {}), ('a bit', {'A:\\GATESKIN.BIN': bytes(flip)}), ('cut', {'A:\\GATESKIN.BIN': good[:60000]}), ('empty', {'A:\\GATESKIN.BIN': b''}),
                        ('another file', {'A:\\GATESKIN.BIN': bytes(range(256)) * 600})):
        cam = opened(target, **files)
        if name != 'a bit':
            cam.cfg('theme', 4)
        menu(cam, 0, 1)
        cam.run(900)
        assert cam.num('sk_state') == 3, name
        solid(cam, name)
        cam.tap(RIGHT)
        assert cam.cfg('t_mid') == 5, name
        cam.tap(PLAY)
        cam.run(300)
        assert not is_open(cam), name
    cam = opened(target, **STUFF)
    cam.tap(DISP, 20, 0)
    while cam.num('sk_state') != 1:
        cam.run(4)
    cam.files.pop('A:\\GATESKIN.BIN')
    cam.handles.clear()
    cam.run(900)
    assert in_menu(cam) and cam.num('sk_state') == 3
    solid(cam, 'pulled')


def test_direct_sd_root_cub_and_vlt_auto_read(target):
    """Dropping 8.3 .CUB and Panasonic 12-bit integer .VLT files directly in SD card root auto-loads without repacking."""
    # Build a minimal 2x2x2 float .CUB (warm tint) and a 2x2x2 12-bit integer Panasonic .VLT (cool tint)
    cub = ['TITLE "Root Warm Cube"', 'LUT_3D_SIZE 2']
    vlt = ['# Panasonic VLT test', 'VLT_3D_SIZE 2']
    for b in (0, 1):
        for g in (0, 1):
            for r in (0, 1):
                cub.append(f'{min(1.0, r * 0.9 + 0.1):.4f} {g * 0.85:.4f} {b * 0.75:.4f}')
                vlt.append(f'{int(r * 3200)} {int(g * 3600)} {min(4095, int(b * 3600 + 495))}')
    extra = {
        'A:\\ROOTWARM.CUB': ('\n'.join(cub) + '\n').encode('ascii'),
        'A:\\PANACOOL.VLT': ('\n'.join(vlt) + '\n').encode('ascii'),
    }
    cam = Camera(target, {**DISK, **extra}).boot(2500)
    assert cam.num('n_cubes') == 2, f'expected 2 direct root LUTs, got {cam.num("n_cubes")}'
    first_c = cam.num('first_cube')
    # Wait for background cube_cache_step() to convert both files (2 steps)
    cam.run(3000)
    rcs = [int.from_bytes(cam.raw('cube_rc', 4, 4 * i), 'little', signed=True) for i in range(2)]
    assert rcs == [0, 0], f'cube_convert failed: {rcs}'
    names = {cam.string(cam.sym['lut_name'] + 20 * (first_c + i)) for i in range(2)}
    assert 'Root Warm Cube' in names and 'PANACOOL' in names, names
    # Load both LUTs live and verify distinct non-identity colour tables are applied
    cam.choose_lut(first_c + 1)
    t1 = cam.raw('phase_b', 64)
    cam.choose_lut(first_c + 2)
    t2 = cam.raw('phase_b', 64)
    assert t1 != t2, 'direct root .CUB and .VLT must produce distinct live tables'


def test_the_frame_of_65_24(target):
    """The frame guide of the XPan: the picture outside it is darkened at once."""
    cam = opened(target)
    menu(cam, 1, 4)
    cam.cfg('guide_dim', 0)
    for _ in range(9):
        cam.tap(RIGHT)
    assert cam.cfg('guides') == 9 and cam.cfg('guide_dim') == 4, (cam.cfg('guides'), cam.cfg('guide_dim'))


def shelf(cam):
    """{title of a series: [(id, name)]}, as the camera shows it."""
    text = lambda p: bytes(cam.u.mem_read(p, 64)).split(b'\0')[0].decode()
    return {text(cam.call('gal_title', g)): [(f, text(cam.call('name_of', f))) for f in (cam.call('gal_item', g, i) for i in range(series(cam, g)[3]))] for g in range(cam.num('gal_ng'))}


GIVEN = PACK.parent / 'MYLUTS.BIN'


def test_the_pack_that_comes_with_gate(target):
    """102 LUTs in 14 series: every sign of their names is there, and the film with the longest way loads its table."""
    cam = opened(target, **{'A:\\MYLUTS.BIN': GIVEN.read_bytes()})
    assert (cam.num('n_my'), cam.num('n_my_groups'), cam.num('gal_ng')) == (102, 14, 15)
    texts(cam)
    for _ in range(15):
        step(cam, LEFT)                              # backwards from the case, and round to it
        step(cam, DOWN)
        cam.run(150)
    assert cam.num('gal_g') == 0
    for name in ('柯达', '富士胶卷', '富士直出', '小众胶卷', '拍立得', '黑白', '电影', '徕卡', '哈苏', '理光 GR', '相机直出', '摄影师', '日系'):
        assert name in cam.said, (name, cam.said)
    for films_ in shelf(cam).values():
        for f, _ in films_:
            cam.call('say_w', cam.call('name_of', f), 24)
    assert not cam.asked, f'signs Gate has not: {cam.asked}'


def test_every_film_stands_in_one_series(target):
    """The films of the firmware and the LUTs of the card that belong together are one series; no film is there twice, not even under another
    name: where the card has one of the built-in films, it stands in the place of that film."""
    cam = opened(target, **{'A:\\MYLUTS.BIN': GIVEN.read_bytes()})
    s = shelf(cam)
    assert list(s) == ['片匣', 'LUMIX', '柯达', '富士胶卷', '富士直出', '小众胶卷', '拍立得', '黑白', '电影', '徕卡', '哈苏', '理光 GR', '相机直出', '摄影师', '日系']
    del s['片匣']
    ids = [f for films_ in s.values() for f, _ in films_]
    names = [n for films_ in s.values() for _, n in films_]
    assert len(ids) == len(set(ids)) == len(set(names)) == 102 + 39 + 4, (len(ids), len(set(ids)))
    both = {k: sum(f < LUT + cam.num('first_my') for f, _ in v) for k, v in s.items()}
    assert both == {'LUMIX': 6, '柯达': 7, '富士胶卷': 6, '富士直出': 4, '小众胶卷': 5, '拍立得': 3, '黑白': 5, '电影': 7, **{k: 0 for k in list(s)[8:]}}
    assert s['柯达'][0] == (PORTRA, 'Portra 400') and s['LUMIX'][0][1] == '安大略湖', 'the best known film first; for LUMIX the looks of the card'
    assert [n for _, n in s['柯达']][:9] == ['Portra 400', 'Portra 160', 'Portra 800', 'Ektar 100', 'Gold 200', 'UltraMax 400', '柯达克罗姆 64', 'Ektachrome E100GX', '柯达 CP200']
    assert s['电影'][0][1] == 'CineStill 800T' and {KODACHROME, CINESTILL, 27, 29}.isdisjoint(ids)
    for f in (PORTRA, TRI_X, ids[0], ids[-1]):
        cam.call('choose', f)
        cam.call('gal_locate', f)
        g = cam.num('gal_g')
        assert cam.call('gal_item', g, cam.num('gal_sel')) == f
    cam.call('gal_locate', 27)
    assert cam.call('gal_item', cam.num('gal_g'), cam.num('gal_sel')) == dict((n, f) for f, n in s['富士胶卷'])['富士 Velvia 50'], 'who had chosen the built-in one finds the list where that film stands'
    recipes(cam, 0)                                  # light trails, on 800T
    cam.tap(SET)
    assert loaded(cam) == s['电影'][0][0] and cam.cfg('t_contrast') == Recipe(cam, 0).contrast, 'a recipe takes the one of the card, too'
    alone = opened(target, **{'A:\\MYLUTS.BIN': b''})
    assert list(shelf(alone)) == ['片匣', *list(s)[:8]], 'without the card the films of the firmware stand in the same series'


def test_the_looks_that_were_there_twice(target):
    """Up to Gate 1.2 the pack had ten more looks that are also built in. Who chose one of them, or has it in the case, gets the built-in film, and
    its values. A film that the card has under its name in the other language is found there."""
    case_ = 'case=1\nfilm=0,柯达 金 200\nfilm=0,柯达 CP200\nfilm=0,Kodachrome 64\nfilm=0,CineStill 800T\nfilm=0,没有的\n'
    text = signed('# NOVA settings v2:\nlang=0\nlut=105\nlook=0\nlutname=柯达 金 200\n' + case_ + 'tune=0,0,100,3,10,0,0,0,0,伊尔福 HP5\n')
    cam = opened(target, **{'A:\\MYLUTS.BIN': GIVEN.read_bytes(), 'A:\\NOVA.CFG': text})
    assert (cam.cfg('look'), cam.cfg('lut')) == (10, 0)
    assert case(cam) == [(10, ''), (0, '柯达 CP200'), (0, '柯达克罗姆 64'), (0, 'CineStill 800T'), (0, '没有的')], case(cam)
    cam.call('load_id', 46)
    assert (cam.num('wb_shift_ab'), cam.cfg('t_contrast')) == (3, 10), 'HP5 Plus, with what was set for it'
    other = opened(target, **{'A:\\MYLUTS.BIN': GIVEN.read_bytes(), 'A:\\NOVA.CFG': signed('# NOVA settings v2:\nlang=0\nlut=105\nlook=0\nlutname=Velvia 50\n')})
    i = other.cfg('lut')
    assert i and not other.cfg('look') and other.string(other.sym['lut_name'] + 20 * (i - 1)) == '富士 Velvia 50'
    old = opened(target, **{'A:\\MYLUTS.BIN': pack([dict(group='旧', name='柯达 金 200', flags=0, tables=[flat(9)])]), 'A:\\NOVA.CFG': text})
    assert old.cfg('lut') and not old.cfg('look') and case(old)[0] == (0, '柯达 金 200'), 'a card that still has it keeps it'


def test_a_full_card(target):
    """128 LUTs in 16 series with both covers, the most the card may hold; one more and the file is left alone."""
    import sys
    sys.path.insert(0, str(PACK.parents[2] / 'toolbox'))
    import luts
    some = luts.parse_raw((PACK.parent / 'MYLUTS.BIN').read_bytes())
    for k in range(26):
        some.append({**some[k], 'group': '旅行' if k < 18 else '人像', 'name': f'L{k}'})
    full = luts.build_raw(some)
    cam = opened(target, **{'A:\\MYLUTS.BIN': full})
    n = cam.num('n_luts')
    assert (cam.num('n_my'), cam.num('n_my_groups')) == (128, 16) and n < 480 and cam.num('gal_ng') < 32
    assert all(0 < cam.num('my_big_off', 4 * i) < cam.num('my_box_off', 4 * i) < len(full) for i in (0, 95, 96, 127))
    while series(cam)[:2] != (1, 15):
        step(cam, LEFT)
    assert step(cam, DOWN, 7) == LUT + n - 1, 'the last one of all'
    cam.run(600)
    fresh(cam, 'the last one of all', 600)
    more = bytearray(full)
    more[6:8] = struct.pack('<H', 129)
    cam = Camera(target, {**DISK, 'A:\\MYLUTS.BIN': bytes(more)}).boot(1500)
    assert cam.num('n_my') == 0


def test_global_grain_master_switch(target):
    """Gate 1.0: Global grain master switch overrides per-film grain unconditionally for fast burst shooting and persists in NOVA.CFG."""
    cam = opened(target)
    # Load Tri-X 400 (index 4 in My Case) which has built-in film grain > 0 by default
    step(cam, DOWN, 4)
    assert loaded(cam) == TRI_X and cam.num('gate_grain_all') == 0
    assert cam.call('g100d_active_grain') > 0, 'Tri-X 400 has default film grain when Global grain is Per-film'
    # Also set explicit per-film grain = High (4) to verify global Off overrides it too
    to(cam, GRAIN)
    cam.dial(1, 4)
    assert cam.cfg('grain') == 4 and cam.call('g100d_active_grain') == 3
    # Switch Global grain -> All Off (1) in Picture -> Row 6
    menu(cam, 0, 6)
    cam.tap(RIGHT)
    assert cam.num('gate_grain_all') == 1 and cam.call('g100d_active_grain') == 0, 'All Off kills grain across all films'
    # Switch Global grain -> All High (4), then go to Original (0) -> still forces High (3)
    cam.tap(RIGHT)
    cam.tap(RIGHT)
    cam.tap(RIGHT)
    assert cam.num('gate_grain_all') == 4 and cam.call('g100d_active_grain') == 3
    # Back to All Off (1), close & persist in NOVA.CFG
    cam.tap(LEFT)
    cam.tap(LEFT)
    cam.tap(LEFT)
    assert cam.num('gate_grain_all') == 1
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['grain_all'] == '1'
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500)
    assert again.num('gate_grain_all') == 1 and again.call('g100d_active_grain') == 0


def filters(cam, before=()):
    """The camera builds a JPEG: what its filter record holds after Gate has looked at it."""
    at, out = 0x30000000, 0x30000100
    try:
        cam.u.mem_map(at, 0x1000)
    except Exception:
        pass
    words = [0] * 31
    for i, v in dict(before).items():
        words[i] = v
    cam.u.mem_write(at, struct.pack('<31I', *words))
    cam.call('jpeg_select', at, out)
    after = struct.unpack('<31I', cam.u.mem_read(at, 124))
    return {i: v for i, v in enumerate(after) if v}


def test_soft_light_is_the_filter_of_the_camera_and_takes_the_place_of_grain(target):
    cam = opened(target)
    step(cam, DOWN, 4)
    assert loaded(cam) == TRI_X
    cam.tap(PLAY)
    cam.run(400)
    grain = cam.call('g100d_active_grain')
    assert grain and filters(cam) == {22: 1, 23: grain}
    reopen(cam)
    menu(cam, 0, 7)
    cam.tap(RIGHT)
    assert cam.num('gate_soft') == 1 and cam.call('g100d_active_grain') == 0
    cam.run(300)
    assert filters(cam) == {}, 'nothing is touched while Gate is open'
    cam.tap(PLAY)
    cam.run(6000)
    assert not is_open(cam) and cam.config()['soft'] == '1'
    assert filters(cam) == {6: 1}, 'level 0 of the soft filter, no grain'
    for n, level in ((2, 1), (5, 4)):
        cam.set('gate_soft', n)
        cam.run(300)
        assert filters(cam) == {6: 1, 7: level}
    for own in (3, 6, 8, 13, 18, 20, 22, 26):
        assert filters(cam, {own: 1, own + 1: 3}) == {own: 1, own + 1: 3}, 'a filter of the camera menu comes first'
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500)
    assert again.num('gate_soft') == 1
    again.choose_lut(1)
    again.run(300)
    assert filters(again) == {6: 1}, 'it stays with every film'


def evf(cam, mode):
    cam.u.mem_write(MGR + 8, struct.pack('<3H', 1024, 768, 4096))
    cam.put(LIVE_MODE, mode)
    return (384, 32) if mode == 12 else (768, 64)


def test_evf_full_screen_and_what_was_there_comes_back(target):
    """In the finder (1024 x 768, or 384 lines of half height) the films stand at the edges of its picture; the menu fills all of it; when Gate
    closes the camera's own display is back to the last pixel, with the one box on it."""
    for mode in (1, 12):
        cam = Camera(target, DISK).boot(1500)
        h, oy = evf(cam, mode)
        stock = np.zeros((h, 1024), np.uint32)
        stock[h - 40:h - 20:2, 200:232] = 0xFFFFFFE0
        stock[100:160:2, 980:992] = 0xFFFFFFE0
        for buf in (FB, FB + 0x400000):
            cam.u.mem_write(buf, stock.tobytes())
        cam.run(400)
        assert cam.num('g_evf_mode') == 1
        reopen(cam)
        step(cam, DOWN)
        cam.run(600)
        a = whole(cam, h) & 255
        half = 2 if mode == 12 else 1
        assert not a[:42 // half].any() and not a[726 // half:].any() and not a[100 // half:655 // half, :38].any() and not a[100 // half:655 // half, 480:].any(), 'the picture is free'
        assert a[oy + 80 // half:oy + 180 // half, 40:110].all(1).any() and a[46 // half:76 // half].any(), 'the films'
        cam.tap(DISP)
        cam.run(900)
        solid(cam, ('stand', mode), h, 1024)
        cam.tap(SET)
        cam.run(900)
        solid(cam, ('pocket', mode), h, 1024)
        cam.tap(PLAY)
        cam.run(400)
        assert not is_open(cam)
        back = whole(cam, h).copy()
        y, x = 640 // half, 954
        box = back[y:y + 64 // half, x:x + 48]
        assert (box & 255 == 255).all(), mode
        back[y:y + 64 // half, x:x + 48] = 0
        assert np.array_equal(back, stock), ('everything else as it was', mode)


def test_evf_and_screen_change_while_gate_is_open(target):
    """Eye to the finder and away again, on both levels: the layer is laid out anew at once and nothing old is left."""
    cam = opened(target, **STUFF)
    step(cam, DOWN)
    for level in ('films', 'menu'):
        for mode in (1, 12, 0, 12, 1, 0):
            cam.tap(UP if mode == 12 else DOWN)      # a key now and then: the films close after six quiet seconds
            h, _ = evf(cam, mode)
            cam.run(700)
            assert cam.num('evf_dm') == mode and cam.num('g_half_y') == (mode == 12), (level, mode)
            fresh(cam, (level, mode), 700)
            if level == 'menu':
                solid(cam, mode, h if mode else 640, 1024 if mode else 960)
            else:
                half = 2 if mode == 12 else 1
                a = whole(cam, h) & 255
                assert not (a[100 // half:655 // half, 480:] if mode else a[66:570, 500:]).any(), mode
                y = 685 // half if mode else 600
                assert (a[y:y + 20 // half, 40:890] > 190).sum() > 700 // half, 'the lower words are there'
        if level == 'films':
            cam.tap(DISP)
    menu(cam, 3, 7)
    cam.tap(RIGHT)
    assert cam.num('gate_evf_ui') == 1
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['evf_ui'] == '1'


def test_a_value_in_the_finder(target):
    """The scale runs along the whole picture, the box stands beside it, and there it stays when Gate closes. What touches the
    display while the eye is at the finder is the nose."""
    for mode, half in ((1, 1), (12, 2)):
        cam = opened(target, **STUFF)
        step(cam, DOWN)
        h, _ = evf(cam, mode)
        cam.run(700)
        film = cam.num('gal_sel')
        tap(cam, 300, 420)
        assert is_open(cam) and cam.num('gal_sel') == film and not cam.num('t_down')
        cam.call('go', 1)
        cam.run(300)
        cam.tap(LEFT, 2)
        cam.run(800)
        a = whole(cam, h).copy()
        y, seen = 640 // half, np.nonzero((a[680 // half:705 // half, :920] & 255).any(0))[0]
        assert seen[0] < 52 and seen[-1] > 905, (mode, seen[0], seen[-1])
        assert not (a[:620 // half] & 255).any(), 'the picture is free'
        box = a[y:y + 64 // half, 954:1002]
        assert (box & 255 == 255).all()
        cam.tap(SET)
        cam.run(1200)
        assert not is_open(cam)
        b = whole(cam, h)
        b = b[y:y + 64 // half, 954:1002]
        assert np.array_equal(b, box) if half == 1 else (b != box).mean() < .25 and (b & 255 == 255).all(), 'it has not moved'


def test_the_box_makes_room_in_the_finder(target):
    """The camera counts its pictures there too, its signs a little larger: the box goes higher and further in."""
    for mode, half in ((1, 1), (12, 2)):
        cam = opened(target)
        step(cam, DOWN)
        done(cam)
        h, _ = evf(cam, mode)
        for busy, (x, y) in ((1, (916, 584)), (0, (954, 640))):
            stock = np.zeros((h, 1024), np.uint32)
            if busy:
                stock[680 // half:704 // half, 870:940:3] = 0xFFFFFFFF
            for _ in range(5):
                cam.u.mem_write(cam.buffer(False), stock.tobytes())
                cam.call('disp_swap_should_freeze', 0, 0)
                cam.flip()
                cam.run(260)
            a = whole(cam, h) & 255
            assert (a[y // half:(y + 64) // half, x:x + 48] & 255 == 255).all(), (mode, busy)


def figures(pct):
    """The charge as tools/battery_figures.py draws it, 20 x 56 words of the layer, set to the right."""
    data = [int(v) for v in re.search(r'\{(.*?)\}', FIGURES.read_text(), re.S).group(1).split(',')]
    def cell(n, w):
        rows = np.array(data[n * 60:n * 60 + 5 * w]).reshape(20, w // 4)
        return np.stack([rows >> 2 * k & 3 for k in range(4)], -1).reshape(20, w)
    a = np.hstack([cell('01257'.index(c), 12) for c in str(pct)] + [cell(5, 20)])
    a = np.pad(a, ((0, 0), (56 - a.shape[1], 0)))
    return np.array([0, 0x030201FF, 0x918F90FF, 0xFF6451FF if pct == 5 else 0xFDFEFBFF], np.uint32)[a]


def test_the_charge_in_figures(target):
    """Under the battery of the camera's own display, and only there: not over a picture that is played, not over its panel of
    settings, not where it writes itself; and nothing of the old figures is left."""
    cam = Camera(target, DISK).boot(5000)          # the greeting is gone
    stock = np.zeros((640, 960), np.uint32)
    stock[9:47, 877:944] = 0xE0FFFFFF                # the battery of the camera
    def look(picture=stock, at=(slice(52, 72), slice(888, 944))):
        cam.stock_frame(picture)
        cam.stock_frame(picture)
        a = cam.pixels()
        return a[at].copy(), a
    for code, pct in ((2, 75), (1, 100), (3, 50), (4, 20), (5, 5)):
        cam.u.mem_write(BATTERY, struct.pack('<H', code))
        got, a = look()
        assert np.array_equal(got, figures(pct)), pct
        rest = a.copy()
        rest[52:72, 888:944] = 0
        assert np.array_equal(rest, stock), pct
    for _ in range(3):                                 # the camera draws nothing anew: the figures change all the same
        cam.u.mem_write(BATTERY, struct.pack('<H', 3))
        cam.call('disp_swap_should_freeze', 0, 0)
        cam.flip()
    assert np.array_equal(cam.pixels()[52:72, 888:944], figures(50))
    cam.u.mem_write(BATTERY, struct.pack('<H', 0))
    assert not look()[0].any(), 'on the mains'
    cam.u.mem_write(BATTERY, struct.pack('<H', 2))
    assert look()[0].any() and not look(0)[1].any(), 'the camera shows no battery'
    taken = stock.copy()
    taken[56:70, 900:930] = 0xFFFFFFFF
    assert np.array_equal(look(taken)[1], taken), 'the camera writes there itself'
    panel = stock.copy()
    panel[100:600] = 0x101010FF
    assert np.array_equal(look(panel)[1], panel), 'its panel of settings'
    cam.cfg('guides', 5)
    assert np.array_equal(look(panel)[1], panel), 'no frame lines on it either'
    cam.put(SHOOTING, 2)
    assert np.array_equal(look()[1], stock), 'a picture that is played'
    cam.put(SHOOTING, 1)
    assert not np.array_equal(look()[1], stock)
    cam.cfg('guides', 0)
    reopen(cam)
    menu(cam, 3, 1)
    cam.tap(LEFT)
    assert cam.num('gate_batt') == 0
    cam.tap(PLAY)
    cam.run(400)
    assert not look()[0].any()
    assert saved(cam, 'batt') == ['0']


def test_the_charge_in_the_finder(target):
    for mode, half in ((1, 1), (12, 2)):
        cam = Camera(target, DISK).boot(5000)          # the greeting is gone
        h, _ = evf(cam, mode)
        stock = np.zeros((h, 1024), np.uint32)
        stock[52 // half:94 // half, 935:1007] = 0xE0FFFFFF
        cam.u.mem_write(cam.buffer(False), stock.tobytes())
        cam.run(200)
        cam.call('disp_swap_should_freeze', 0, 0)
        a = np.frombuffer(cam.raw(cam.buffer(False), h * 4096), np.uint32).reshape(h, 1024)
        want = figures(75)[::half]
        y = 98 // half
        assert np.array_equal(a[y:y + 20 // half, 951:1007], want), mode
        a = a.copy()
        a[y:y + 20 // half, 951:1007] = 0
        assert np.array_equal(a, stock), mode


def test_expanded_shortcuts_and_short_press_trigger(target):
    """Gate 1.1 (V0.914): Fn2/Fn3/Fn4 entry keys, Short-press mode handoff (>=380ms & combo), and shutdown guard."""
    from camera import REPEAT
    FN3, FN4 = 0x00004000, 0x00400000
    cam = Camera(target, DISK).boot(1500)
    # 1. Switch entry to Fn4 (5) + Short press (1)
    cam.cfg('open_combo', 5)
    cam.set('nova_trig_mode', 1)
    # Quick tap Fn4 (<380 ms) opens Gate and swallows Fn4 from camera
    a, b = cam.tap(FN4, ms=120, gap=120)
    assert is_open(cam) and not (b[1] & FN4) and not (b[3] & FN4), 'short-press Fn4 opens Gate cleanly'
    # Shutdown transition guard (0x06A41D94 == 6) exits Gate immediately
    cam.put(0x06A41D94, 6)
    cam.run(150)
    assert not is_open(cam), 'shutdown transition closes open Gate menu'
    cam.put(0x06A41D94, 0)
    # Holding Fn4 >= 380 ms hands off to stock (e.g. AF/AE LOCK) without opening Gate
    cam.packet(FN4, PRESS)
    cam.run(450)
    held_pkt = cam.packet(FN4, REPEAT)
    assert (held_pkt[0] & FN4) and (held_pkt[1] & FN4), 'hold >=380ms hands Fn4 to stock'
    cam.packet(FN4, RELEASE)
    cam.run(100)
    assert not is_open(cam)
    # Combo Fn4 + S1 (half shutter) hands off immediately without opening Gate
    cam.packet(FN4, PRESS)
    cam.run(60)
    combo_pkt = cam.packet(HALF, PRESS)
    assert (combo_pkt[0] & FN4) and (combo_pkt[1] & FN4)
    cam.packet(HALF, RELEASE)
    cam.packet(FN4, RELEASE)
    cam.run(100)
    assert not is_open(cam)
    # Fn3 (LVF) works as hold trigger too
    cam.cfg('open_combo', 4)
    cam.set('nova_trig_mode', 0)
    for key in (FN3, 0x00200000):                    # it has two codes
        cam.hold(key, 550)
        assert is_open(cam), hex(key)
        cam.tap(PLAY)
        cam.run(400)
        assert not is_open(cam)
        _, b = cam.tap(key, ms=120, gap=120)
        assert b[1] & key and b[3] & key and not is_open(cam), 'a tap is the camera\'s'


def test_the_older_loader_is_given_nothing_to_keep(target):
    """It takes any answer for "busy" and starts nothing after the next turn of the power switch."""
    code = bytes.fromhex('70b5d6f5edf2134c206801302060e168f1b9114d4ff4e02628463146aef48eeba4f1180029463246aff765f660600828'
                         '0edb28463146aef482eb2868a0600749884205d1aef48eec2068691d8847e06070bd00bf9059270500003805' '47313030')
    cam = Camera(target, DISK)
    cam.u.mem_write(0x05275914, code[:95] + b'\0')
    cam.boot(1500)
    mine = cam.num('g_task_id')
    assert mine and cam.call('g100d_main', 2) == mine, 'the loader of Gate is told the task'
    cam.u.mem_write(0x05275914, code)
    assert cam.call('g100d_main', 3) == 0 and cam.num('g_task_id') == mine, 'the task goes on, the loader hears nothing'
    again = Camera(target, DISK)
    again.u.mem_write(0x05275914, code)
    assert again.call('g100d_main', 1) == 0 and again.num('g_task_id') in (7, 236)


def test_gate_opens_in_4k_photo(target):
    """There the recorder is never quite still: it looks ahead. Only when it really records the camera keeps its keys."""
    cam = Camera(target, DISK).boot(1500)
    for photo, state, opens in ((1, 5, True), (1, 1, False), (1, 2, False), (0, 5, False), (0, 0, True)):
        cam.u.mem_write(0x0865FA10, bytes([photo]))
        cam.put(RECORDING, state)
        cam.hold(DISP, 700)
        cam.run(300)
        assert is_open(cam) == opens, (photo, state)
        if opens:
            cam.tap(PLAY)
            cam.run(400)
    cam.put(RECORDING, 0)


def test_builtin_film_shelves_toggle_and_toolbox_cfg_roundtrip(target):
    """The films of the firmware can be left out, series by series: `films=<mask>` in NOVA.CFG, from the menu or the toolbox."""
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / 'toolbox'))
    import luts as tb_luts
    import tempfile

    def written(mask):
        with tempfile.TemporaryDirectory() as td:
            tb_luts.write_card_builtin_mask(Path(td), mask)
            return (Path(td) / 'NOVA.CFG').read_bytes()
    cam = opened(target, **{'A:\\NOVA.CFG': written(0)})
    assert cam.num('gate_films') == 0, 'the file of the toolbox has the right check sum'
    my_g = cam.num('n_my_groups')
    assert cam.num('gal_ng') == 1 + my_g, 'the case and the LUTs of the card, nothing else'
    menu(cam, 3, 6)                                  # Display -> Built-in films
    cam.tap(LEFT)
    assert cam.num('gate_films') == 1 and cam.num('gal_ng') == 2 + my_g, 'LUMIX alone'
    cam.tap(LEFT)
    assert cam.num('gate_films') == 255 and cam.num('gal_ng') == 1 + my_g + 8, 'all'
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['films'] == '255'
    some = opened(target, **{'A:\\NOVA.CFG': written(0x82), 'A:\\MYLUTS.BIN': GIVEN.read_bytes()})
    s = shelf(some)
    assert [k for k in s if any(0 < f < LUT + some.num('first_my') for f, _ in s[k])] == ['片匣', '柯达', '电影'] and len(s) == 15, 'the series of the toolbox are those of the camera'
    assert [(z['zh'], z['count']) for z in tb_luts.BUILTIN_SHELVES if z['mask'] in (2, 128)] == [('柯达', len(s['柯达']) - 3), ('电影', len(s['电影']) - 8)]
    for was, now in ((0, 0), (16, 1), (127, 255), (9, 255)):
        assert opened(target, **{'A:\\NOVA.CFG': signed(f'# NOVA settings v2:\nlang=0\nbuiltin={was}\n')}).num('gate_films') == now, 'the kinds of film of Gate 1.2'


def test_gate_shot_log_records_lut_without_touching_dcim(target):
    """Scheme A: shooting with an active LUT/film buffers shots in RAM (zero I/O during burst), flushes A:\\GATE_LOG.TXT once idle, deduplicates shutter+jpeg, skips Original, and never touches DCIM."""
    FULL_SHUTTER = 0x200
    cam = Camera(target, DISK).boot(1500)
    # 1. Original (no film/LUT): shooting produces ZERO GATE_LOG.TXT writes
    cam.set('g_jpeg_select_calls', cam.num('g_jpeg_select_calls') + 1)
    cam.run(4000)
    assert 'A:\\GATE_LOG.TXT' not in cam.files, 'Original shots must not create GATE_LOG.TXT'

    # 2. Select first user LUT at 80% strength & simulate 3-frame rapid burst
    cam.choose_lut(1)
    cam.set('ui_lut_strength', 80)
    cam.put(0x04ABF004, 1024)
    for sec in (12, 13, 14):
        cam.u.mem_write(0x6A537E7, bytes([26, 12, 29, 21, 45, sec]))
        cam.set('g_jpeg_select_calls', cam.num('g_jpeg_select_calls') + 1)
        cam.run(150)
    # Still within 3s burst quiet window -> MUST stay buffered in RAM, ZERO SD writes yet!
    cam.run(400)
    assert 'A:\\GATE_LOG.TXT' not in cam.files, 'burst shooting must never perform SD writes before 3s idle'
    assert cam.num('g_shot_head') != cam.num('g_shot_tail')

    # Wait past 3s idle -> flushes all 3 burst shots in one write
    cam.run(3500)
    assert 'A:\\GATE_LOG.TXT' in cam.files
    lines = cam.files['A:\\GATE_LOG.TXT'].decode('utf8').splitlines()
    assert lines[0] == '# GATE_LOG v1' and len(lines) == 4, lines
    assert lines[1].startswith('2026-12-29 21:45:12,1024,') and lines[1].endswith(',80'), lines[1]
    assert lines[2].startswith('2026-12-29 21:45:13,1024,') and lines[2].endswith(',80'), lines[2]
    assert lines[3].startswith('2026-12-29 21:45:14,1024,') and lines[3].endswith(',80'), lines[3]
    assert cam.num('g_shot_head') == cam.num('g_shot_tail')

    # 3. Built-in film (Portra 400): shutter full press + jpeg_select 100ms later deduplicates to 1 appended line!
    cam.choose_lut(0)
    cam.cfg('look', PORTRA)
    cam.cfg('look_strength', 100)
    cam.put(0x04ABF004, 1025)
    cam.u.mem_write(0x6A537E7, bytes([26, 12, 29, 21, 46, 5]))
    cam.tap(FULL_SHUTTER)
    cam.run(100)
    cam.set('g_jpeg_select_calls', cam.num('g_jpeg_select_calls') + 1)
    cam.run(4000)
    lines2 = cam.files['A:\\GATE_LOG.TXT'].decode('utf8').splitlines()
    assert len(lines2) == 5, lines2
    assert lines2[4] == '2026-12-29 21:46:05,1025,柯达,Portra 400,100', lines2[4]
    assert not any('DCIM' in p.upper() for p in cam.writes), 'firmware must never touch DCIM'
