"""The Gate panel (a shelf of films, one value at a time) and its menu in the standard edition."""
import re

import numpy as np
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE

from camera import (CFG, CLICK, DIAL_L, DIAL_R, DISP, DOWN, FIRMWARE, FN1, FN2, HALF, LEFT, PACK, PLAY, PRESS, RELEASE, RIGHT, SET, UP,
                    Camera)
from test_luts import my_pack

TARGETS = ('standard',)
FILM, AMOUNT, WARM, CONTRAST, HIGH, SHADOW, SAT, GRAIN = range(8)
DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes(), 'A:\\MYLUTS.BIN': my_pack()}
PORTRA, KODACHROME, CINESTILL, TRI_X, CLASSIC_NEG = FIRST = (4, 36, 67, 45, 26)
LUT = 0x4000
DELAY = next(a for a, n in FIRMWARE.items() if n == 'dly_tsk')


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


def layer(cam):
    """Alpha of the LCD layer."""
    return np.frombuffer(cam.raw(0xA000000, 640 * 4096), np.uint32).reshape(640, 1024)[:, :960] & 255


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
    """(kind, id, start, count) of a series; kind 0 films, 1 LUTs, 2 the case."""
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
        assert not (a[104:380, 500:] if films else a[:300]).any(), why

    clear('films: the right half', True)
    to(cam, WARM)
    clear('a value')
    cam.tap(DISP)
    assert in_menu(cam)
    cam.run(300)
    cam.tap(DISP)
    assert in_panel(cam) and cam.num('word') == WARM, 'back to where it was'
    clear('after the menu')
    to(cam, FILM)
    cam.dial(1)
    cam.tap(DISP)
    cam.run(300)
    cam.tap(PLAY)
    cam.run(300)
    reopen(cam)
    clear('after the menu and a note over the picture', True)


def fav_tap(cam):
    """Tap the dedicated bottom-right touch Favorite pill (FAV_X=616..780, FAV_Y=510..552)."""
    cam.press(698 * 3 // 4, 531 * 3 // 4)
    cam.run(400)


def test_a_redraw_from_nothing_shows_the_same(target):
    """What is drawn piece by piece equals the page drawn at once: nothing old is left behind."""
    cam = opened(target)
    for word, key, n in ((FILM, DOWN, 2), (FILM, DOWN, 1), (FILM, UP, 2), (FILM, RIGHT, 3), (FILM, DOWN, 5), (FILM, DOWN, 1), (FILM, UP, 4), (WARM, RIGHT, 2),
                         (CONTRAST, LEFT, 3), (GRAIN, RIGHT, 2), (FILM, LEFT, 1), (FILM, LEFT, 2), (FILM, FN1, 1), (FILM, FN1, 1), (AMOUNT, FN2, 1), (FILM, RIGHT, 1)):
        to(cam, word)
        for _ in range(n):
            cam.tap(key, 20, 15)
        cam.run(2500)                                # also longer than a message stays
        steps = cam.raw(0xA000000, 640 * 4096)
        cam.set('g_hash_valid', 0)
        cam.set('g_ui_dirty', 1)
        cam.run(900)
        assert steps == cam.raw(0xA000000, 640 * 4096), (word, key, n)
    # Also verify tapping the bottom-right touch Favorite pill redraws bit-identically
    fav_tap(cam)
    cam.run(2500)
    steps = cam.raw(0xA000000, 640 * 4096)
    cam.set('g_hash_valid', 0)
    cam.set('g_ui_dirty', 1)
    cam.run(900)
    assert steps == cam.raw(0xA000000, 640 * 4096), 'touch favorite pill redraw'


def test_every_line_has_its_can(target):
    """Seven lines: a flat film-box front emblem per row, the mark only where the choice is; the solo hero canister with 35mm leader stands free at bottom-right."""
    cam = opened(target)
    to_films(cam)
    cam.run(700)
    for i in range(3):
        a = layer(cam).astype(int)
        for k in range(7):
            box = a[84 + 62 * k:138 + 62 * k, 28:72] == 255
            rows, columns = np.flatnonzero(box.any(1)), np.flatnonzero(box.any(0))
            assert len(rows) == 54 and len(columns) == 44, (i, k, len(rows), len(columns))
            assert (a[80 + 62 * k + 31, 22:26] == 255).all() == (k == i), (i, k)
        # Solo hero canister cylinder centered at x=842 (796+46), plus protruding film leader extending rightwards to ~930
        cyl = a[410:530, 800:884] == 255
        left, right = cyl[20:100].argmax(1), cyl[20:100, ::-1].argmax(1)
        assert np.ptp(left) <= 1 and (a[450:500, 888:922] == 255).any(), 'hero canister and protruding 35mm film leader stand free'
        # Area above the compact bottom-right Favorite pill (y=510..552) stays clear of any 3D box beside hero canister
        assert not (a[410:506, 700:785] == 255).any(), 'no 3D box beside hero canister'
        cam.dial(1)
        cam.run(700)


def test_custom_box_cover_art(target):
    """A MYLUTS.BIN with an optional GBOX cover paints the custom retro box print in the LEFT LUT list and redraws bit-identically."""
    import struct
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools'))
    import lut_box
    base = my_pack()
    n = struct.unpack_from('<H', base, 6)[0]
    tail = len(base) - 8 * n - 8
    assert base[-8:-4] == b'GTON'
    img = np.zeros((64, 48, 3), np.uint8)
    img[:32, :, :] = (230, 40, 180)
    img[32:, :, :] = (240, 210, 40)
    rec = lut_box.encode_rgb(img, vintage=False)
    with_box = base[:tail] + lut_box.pack_block([rec] + [None] * (n - 1)) + base[tail:]

    def capture(pack_bytes):
        cam = opened(target, **{'A:\\MYLUTS.BIN': pack_bytes})
        step(cam, RIGHT)
        cam.run(900)
        raw = cam.raw(0xA000000, 640 * 4096)
        cam.set('g_hash_valid', 0)
        cam.set('g_ui_dirty', 1)
        cam.run(900)
        assert raw == cam.raw(0xA000000, 640 * 4096), 'custom GBOX cover redraws bit-identically'
        px = np.frombuffer(raw, np.uint32).reshape(640, 1024)
        # First row in left list: flat 40x52 film-box front at y=85..137, x=30..70
        return px[86:136, 31:69].copy()

    plain, custom = capture(base), capture(with_box)
    assert not np.array_equal(plain, custom), 'custom GBOX cover must replace procedural box front in left list'
    # Top half of custom left-list box must have strong red/blue (magenta) compared to green
    r = ((custom[:20, :] >> 24) & 255).mean()
    g = ((custom[:20, :] >> 16) & 255).mean()
    b = ((custom[:20, :] >> 8) & 255).mean()
    assert r > 170 and b > 120 and g < 90, (r, g, b)


def test_the_shade_has_no_seams(target):
    """Under and between the things that are drawn the background is the same everywhere, and screen center is clear."""
    cam = opened(target)
    to(cam, WARM)
    cam.run(500)
    a = layer(cam)
    edge = a[:, 2]
    assert (np.diff(edge.astype(int)) >= 0).all() and edge[375] == 0 and edge[639] >= 120
    for x in (6, 429, 956):                          # left of all, between the text and the scale, right of all
        seam = np.flatnonzero(a[:568, x] != edge[:568])
        assert not len(seam), (x, seam[:5])
    assert (a.min(1) >= edge).all(), 'nothing is lighter than the shade'
    to(cam, FILM)
    cam.run(700)
    a = layer(cam).astype(int)
    empty = a[110:500, 332:388]                      # silky fade edge between list and clear center
    assert (empty == empty[0]).all() and (np.diff(empty[0]) <= 0).all() and empty[0, 0] >= 10 and empty[0, -1] <= 1
    assert np.abs(np.diff(a[141, 80:388])).max() <= 1 and (a[141, 80:388] == a[142, 80:388]).all()
    for x in (6, 700):
        jump = np.abs(np.diff(a[60:568, x]))
        assert jump.max() <= 6, (x, jump.argmax(), jump.max())
    assert a[100:540, 6].min() >= 75 and not a[74:542, 388:610].any() and not a[74:390, 388:960].any()


def test_no_scrollbar_and_no_row_hairlines(target):
    """Gate 1.1 polish: zero green scrollbar on >7 LUT series, zero row hairline borders, and zero daylight box seams."""
    cam = opened(target)
    found = False
    for _ in range(cam.num('gal_ng')):
        if series(cam)[3] > 7:
            found = True
            break
        step(cam, RIGHT)
    assert found, 'test pack must contain a series with >7 LUTs'
    cam.run(700)
    px = np.frombuffer(cam.raw(0xA000000, 640 * 4096), np.uint32).reshape(640, 1024)[:, :960]
    a = (px & 255).astype(int)
    # 1. Zero green/border scrollbar at x=340..343 across entire list height y=80..514
    bar_px = px[80:514, 340:344]
    assert int((bar_px >> 8).max()) == 0, 'scrollbar RGB must be zero on >7 LUT series'
    assert (a[80:514, 340:344] == a[110, 340:344]).all(), 'scrollbar zone must match smooth scrim'
    # 2. Zero horizontal hairline border lines above/below EVERY row (selected and unselected)
    ref_row = a[76, 80:328]  # pure vertical scrim row right above row 0 (shade[74..541] == 0)
    for k in range(7):
        for ry in (80 + 62 * k, 80 + 62 * k + 1, 80 + 62 * k + 60, 80 + 62 * k + 61):
            strip = px[ry, 30:332]
            assert int((strip >> 8).max()) == 0, (k, ry)
            if 0 < ry < 514:
                assert (a[ry, 80:328] == ref_row).all(), (k, ry)
    # 3. Daylight pastel theme (Straw Bag = 5, g_light=1, halo=0): zero box-edge seam across sloping side[]
    cam.cfg('theme', 5)
    cam.set('stale', 1)
    cam.run(900)
    al = layer(cam).astype(int)
    assert (al[141, 80:388] == al[142, 80:388]).all(), 'daylight put_box row seam detected'
    assert (np.diff(al[141, 80:388]) <= 0).all() and np.abs(np.diff(al[141, 80:388])).max() <= 2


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
    assert ng >= 12, ng
    assert step(cam, RIGHT) == LUT + my and step(cam, RIGHT) == LUT + my + 2, 'the LUTs of the user come after the case'
    for _ in range(ng - 2):
        seen.append(step(cam, RIGHT))
    assert seen[-1] == 0 or cam.num('gal_g') == 0, 'and round to the case'
    assert any(0 < s < LUT for s in seen) and any(s >= LUT for s in seen), seen
    assert step(cam, LEFT) >= LUT and cam.num('gal_g') == ng - 1, 'upwards too'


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
    assert (loaded(cam), cam.num('gal_g'), cam.num('wb_shift_ab')) == (0, 0, 0)
    cam.tap(FN1)
    cam.run(300)
    assert (loaded(cam), cam.num('gal_g'), cam.num('gal_sel'), cam.num('wb_shift_ab')) == (film, 1, 1, 3)


def test_a_lut_that_cannot_be_read(target):
    cam = opened(target)
    step(cam, DOWN)
    cam.files.pop('A:\\MYLUTS.BIN')
    cam.tap(RIGHT)
    cam.run(400)
    assert loaded(cam) == PORTRA and cam.num('gal_g') == 0 and cam.num('gal_sel') == 1 and cam.num('say_until'), 'it says so and stays'


# ---- the user's case (touch Favorite pill) & unified Fn2 Back ----

def test_touch_fav_pill_puts_a_film_into_the_case_and_out_of_it(target):
    cam = opened(target)
    assert films(cam) == [*FIRST]
    lut = step(cam, RIGHT)
    fav_tap(cam)
    assert case(cam)[5] == (0, '自然') and cam.num('say_until') and cam.num('gal_g') == 1, 'it stays where it is'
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


def test_fn2_is_unified_back_everywhere(target):
    """Fn2 strictly steps back one level everywhere: 8-color mixer -> studio menu -> film panel -> closed; adjust -> film picker -> closed."""
    cam = opened(target)
    step(cam, DOWN)                                  # load Portra
    to(cam, WARM)
    cam.dial(1, 3)
    assert cam.num('word') == WARM and cam.num('wb_shift_ab') == 3
    # From adjust strip: Fn2 goes back to film list WITHOUT resetting values!
    cam.tap(FN2)
    cam.run(200)
    assert in_panel(cam) and cam.num('word') == FILM and cam.num('wb_shift_ab') == 3
    # Enter studio menu -> 8-color mixer, then unwind strictly one level per Fn2 press
    menu(cam, 0, 5)                                  # 8-color mixer row
    cam.tap(SET)
    assert in_menu(cam) and cam.num('mix') == 1
    cam.tap(FN2)
    assert in_menu(cam) and cam.num('mix') == 0, 'mixer -> studio menu'
    cam.tap(FN2)
    assert in_panel(cam) and cam.num('word') == FILM, 'studio menu -> film panel'
    cam.tap(FN2)
    cam.run(200)
    assert not is_open(cam), 'film panel -> closed'
    assert films(cam) == [*FIRST], 'Fn2 never mutates My Case'


def test_the_case_holds_eleven(target):
    cam = opened(target)
    to_films(cam)
    for _ in range(20):
        if loaded(cam) not in films(cam):
            fav_tap(cam)
        step(cam, DOWN)
    assert cam.num('mine_n') == 11
    cam.tap(SET)
    assert len(saved(cam, 'film')) == 11
    reopen(cam)
    step(cam, LEFT, cam.num('gal_g'))
    assert cam.num('gal_g') == 0 and series(cam)[3] == 12, 'the original and eleven: two pages'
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
    cam.tap(SET)
    assert not saved(cam, 'tune'), 'nothing is written for films as they are'


def test_the_words_of_the_dock(target):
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


def test_the_oldest_values_make_room(target):
    cam = opened(target)
    to_films(cam)
    for i in range(45):
        cam.set('wb_shift_ab', 1 + i % 9)
        cam.tap(DOWN, 20, 160)
    assert cam.num('tune_n') == 40
    cam.tap(SET)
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
    cam.tap(SET)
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
        cam.set('gal_g', 0)
        cam.set('gal_sel', 0)
        step(cam, DOWN)
        fav_tap(cam)
        step(cam, FN1)
        if loaded(cam):
            step(cam, FN1)
    assert cam.num('mine_n') == 0
    cam.tap(SET)
    assert saved(cam, 'case') == ['1'] and not saved(cam, 'film')
    again = reopen(Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500))
    assert again.num('mine_n') == 0
    step(again, RIGHT)
    assert loaded(again) == LUT + again.num('first_my')


def test_the_five_rolls_of_gate_04_move_into_the_case(target):
    cam = opened(target)
    step(cam, DOWN)
    for word, way, n in ((AMOUNT, -1, 2), (WARM, 1, 3), (GRAIN, 1, 2)):
        to(cam, word)
        cam.dial(way, n)
    cam.tap(SET)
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
    again.tap(SET)
    assert not saved(again, 'roll1') and '4,0,80,3,0,0,0,0,2,' in saved(again, 'tune'), saved(again, 'tune')


def test_damaged_lines_are_only_those_lines(target):
    cam = opened(target)
    step(cam, DOWN)
    to(cam, WARM)
    cam.dial(1, 2)
    cam.tap(SET)
    bad = ['film=', 'film=9999,x', 'film=4', 'film=-3,', 'film=0,', 'film=12,both', 'tune=1,2', 'tune=99999999,', 'tune=36,9,500,-99,3,0,0,0,0,', 'tune=4,x', 'roll9=1', 'roll2=1,', 'film=36,', 'case', 'tune=']
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': rewritten(cam, lambda lines: lines + bad)}).boot(1500)
    assert again.num('cfg_load_result') == 1 and films(again) == [*FIRST] and again.num('wb_shift_ab') == 2
    reopen(again)
    step(again, DOWN)
    assert loaded(again) == KODACHROME and (again.cfg('look_strength'), again.num('wb_shift_ab'), again.cfg('t_contrast')) == (100, 0, 3), 'a value out of its range is the default'


def test_a_film_changed_elsewhere_is_shown(target):
    cam = opened(target)
    cam.tap(SET)
    cam.run(200)
    cam.cfg('look', PORTRA)
    cam.set('wb_shift_ab', 4)
    cam.call('feat_apply_look')
    reopen(cam)
    assert (cam.num('gal_g'), cam.num('gal_sel'), cam.num('wb_shift_ab')) == (0, 1, 4)


def test_reset_all_brings_the_first_case_back(target):
    cam = opened(target)
    step(cam, DOWN)
    fav_tap(cam)
    to(cam, WARM)
    cam.dial(1, 2)
    cam.tap(SET)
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
    cam.packet(DISP, RELEASE)
    cam.run(100)
    assert in_panel(cam) and cam.num('peek') == 0 and cam.num(on + off[0]) == 1
    for i in range(6):                               # at any millisecond
        cam.run(17 + i)
        cam.tap(DISP, 40 + i)
        assert in_menu(cam) == (i % 2 == 0), i


def test_touch(target):
    cam = opened(target)
    tap = lambda x, y: (cam.press(x * 3 // 4, y * 3 // 4), cam.run(400))
    row = lambda i: 80 + 62 * i + 31
    swipe = lambda x0, y0, x1, y1: (cam.swipe(x0 * 3 // 4, y0 * 3 // 4, x1 * 3 // 4, y1 * 3 // 4, steps=8), cam.run(400))
    tap(200, row(2))
    assert loaded(cam) == KODACHROME, 'a line'
    tap(150, 30)
    assert cam.num('gal_g') == 1 and loaded(cam) >= LUT, 'the name of a series'
    tap(50, 30)
    assert cam.num('gal_g') == 0 and loaded(cam) == PORTRA, 'the first film of the case, not the original'
    swipe(200, row(1), 200, row(2) + 5)
    assert cam.num('gal_g') == 0 and cam.num('gal_sel') == 3, 'the mark follows the finger, two lines for one'
    swipe(300, 300, 180, 306)
    assert cam.num('gal_g') == 1, 'one series to the left'
    swipe(100, 300, 320, 306)
    assert cam.num('gal_g') == 0, 'and one back, however long the stroke is'
    swipe(700, 300, 500, 300)
    assert is_open(cam) and cam.num('gal_g') == 0, 'a stroke over the picture does nothing'
    tap(78 + 94 * WARM, 595)
    assert cam.num('word') == WARM, 'a word'
    cam.swipe(560, 350, 560 - 55, 350, steps=8)
    assert cam.num('wb_shift_ab') == 3, 'the scale follows the finger'
    tap(800, 460)
    assert cam.num('wb_shift_ab') == 4
    tap(500, 460)
    assert cam.num('wb_shift_ab') == 3
    tap(200, 450)
    assert cam.num('wb_shift_ab') == 3 and cam.num('word') == WARM
    tap(880, 595)
    assert in_menu(cam), 'the word menu'
    cam.tap(DISP)
    tap(78, 595)
    assert cam.num('word') == FILM
    tap(200, row(cam.num('gal_sel')))
    assert not is_open(cam), 'the line that is loaded: done'
    reopen(cam)
    tap(700, 200)
    assert not is_open(cam), 'the picture: done'


def test_the_names_of_the_series(target):
    """Every series can be reached by its name; the page of names turns by itself."""
    cam = opened(target)
    ng, pages = cam.num('gal_ng'), set()
    for g in range(ng):
        assert cam.num('gal_g') == g
        a, b = cam.num('tab_from'), cam.num('tab_to')
        assert a <= g < b
        pages.add((a, b))
        at = [int.from_bytes(cam.raw('tab_x', 2, 2 * i), 'little') for i in range(b - a + 1)]
        assert at[0] == 32 and at[-1] - 30 <= 928 and all(y - x > 60 for x, y in zip(at, at[1:])), at
        step(cam, RIGHT)
    assert cam.num('gal_g') == 0 and len(pages) > 1 and sum(b - a for a, b in pages) == ng, pages
    step(cam, LEFT)
    cam.press(20 * 3 // 4, 30 * 3 // 4)
    cam.run(400)
    assert cam.num('gal_g') == cam.num('tab_from'), 'the first name of this page'


def test_an_empty_line_does_nothing(target):
    cam = opened(target)
    step(cam, RIGHT)
    was = loaded(cam)
    cam.press(200, (80 + 62 * 6 + 20) * 3 // 4)
    cam.run(300)
    assert is_open(cam) and loaded(cam) == was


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
    assert {'Portra 400', '温润柔和肤色，细腻高光过渡', '原图'} <= cam.said, cam.said
    to(cam, WARM)
    cam.dial(1, 3)
    to(cam, GRAIN)
    cam.dial(1, 2)
    cam.run(300)
    assert '只写进照片，取景里看不到' in cam.said
    to(cam, FILM)
    cam.run(700)
    assert '冷暖 +3　颗粒 弱' in cam.said, cam.said
    cam.said.clear()
    step(cam, RIGHT)
    assert {'徕卡', '自然', '鲜艳'} <= cam.said and any(re.search('黑白|淡彩|自然色|浓彩', s) for s in cam.said), cam.said
    step(cam, LEFT)
    cam.said.clear()
    step(cam, LEFT)
    assert any(s.startswith('LUT · ') for s in cam.said), 'the pack has series with the names of the films'


def test_a_lut_without_a_measured_tone(target):
    cam = opened(target, **{'A:\\MYLUTS.BIN': my_pack()[:-32]})
    texts(cam)
    step(cam, RIGHT)
    assert '你放在卡里的 LUT' in cam.said, cam.said


def test_the_line_of_keys_can_be_switched_off(target):
    cam = opened(target)
    foot = lambda: (layer(cam)[614:638, 520:920] != layer(cam)[614:638, 955:956]).any()
    assert foot()
    menu(cam, 3, 1)
    cam.tap(LEFT)
    cam.tap(DISP)
    cam.run(500)
    assert cam.num('gate_hint') == 0 and not foot()
    cam.tap(SET)
    cam.run(6000)
    assert cam.config()['hint'] == '0'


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
    cam.run(300)
    ours = [s for s in cam.said if re.search('[一-鿿]', s) and s not in ('徕卡', '自然', '鲜艳', '旅行')]
    assert 'My case' in cam.said and 'Cool' in cam.said and not ours, ours


# ---- the menu ----

def pages(cam):
    """The rows of the menu as the ARM image has them: page -> [(Chinese label, value address, lo, hi, step, act)]."""
    out = []
    for t in range(5):
        base = cam.sym['gate_tabs'] + 16 * t
        rows, n = cam.num(base + 8), cam.num(base + 12)
        size = 16 * 4
        out.append([(cam.string(cam.num(rows + size * r)), *(cam.num(rows + size * r + 24 + 4 * k) for k in range(4)), cam.num(rows + size * r + 52))
                    for r in range(n)])
    return out


def menu(cam, page=0, row=0):
    if not in_menu(cam):
        cam.tap(DISP)
    while cam.num('tab') != page:
        cam.dial(1, 1, front=True)
    while cam.num('row_at', 4 * page) != row:
        cam.tap(DOWN)


def test_every_row_of_the_menu_can_be_read_and_changed(target):
    cam = opened(target)
    all_rows = pages(cam)
    assert [len(p) for p in all_rows] == [7, 6, 4, 8, 8] and all_rows[0][6][0] == '全局颗粒' and all_rows[3][0][0] == '胶片名' and all_rows[3][3][0] == '触发方式' and all_rows[3][5][0] == '主题皮肤' and all_rows[3][6][0] == '内置胶卷' and all_rows[3][7][0] == 'EVF 居中'
    for t, rows in enumerate(all_rows):
        for r, (label, addr, lo, hi, step, act) in enumerate(rows):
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
    menu(cam, 1, 4)
    was = cam.cfg('guide_dim')
    cam.tap(RIGHT)
    assert cam.cfg('guide_dim') == was, 'without a frame there is nothing to darken'
    cam.cfg('guides', 1)
    cam.tap(RIGHT)
    assert cam.cfg('guide_dim') == was + 1


def test_the_menu_redrawn_from_nothing_is_the_same(target):
    cam = opened(target)
    cam.tap(DISP)

    def check(what):
        cam.run(400)
        steps = cam.raw(0xA000000, 640 * 4096)
        cam.set('g_hash_valid', 0)
        cam.set('g_ui_dirty', 1)
        cam.run(400)
        assert steps == cam.raw(0xA000000, 640 * 4096), what
        a = layer(cam)
        assert not a[106:315, 610:926].any(), '3:2 live-view cutout must stay 100% unobstructed'
        assert a[:, :580].min() >= 230, 'full-screen studio left panel stays solid'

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
    cam.tap(SET)
    cam.tap(LEFT)
    assert cam.num('cfg', CFG['cm_h0'] + 4) == -1
    cam.tap(FN1)
    assert cam.num('cfg', CFG['cm_h0'] + 4) == 0
    cam.tap(FN2)
    assert in_menu(cam) and not cam.num('mix')
    cam.tap(FN2)
    assert in_panel(cam), 'one level at a time'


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
    cam.tap(DISP)
    tap = lambda x, y: (cam.press(x * 3 // 4, y * 3 // 4), cam.run(100))
    tap(420, 44)
    assert cam.num('tab') == 3
    tap(200, 84 + 28)
    assert cam.num('row_at', 12) == 0 and cam.cfg('hud') == 1, 'row 0 is already selected; tapping toggles hud'
    tap(500, 84 + 28)
    assert cam.cfg('hud') == 0
    tap(70, 44)
    tap(200, 84 + 56 + 28)
    cam.swipe(300, 125, 380, 125, steps=8)
    assert cam.cfg('t_mid') > 0
    tap(850, 300)
    assert not is_open(cam), 'the picture: done'


def test_holding_disp_in_the_menu_shows_the_picture(target):
    cam = opened(target)
    cam.tap(DISP)
    cam.packet(DISP, PRESS)
    cam.run(500)
    assert not layer(cam).any()
    cam.packet(DISP, RELEASE)
    cam.run(300)
    assert in_menu(cam) and layer(cam)[:, :580].min() >= 230 and not layer(cam)[106:315, 610:926].any()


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
    for page in range(5):
        menu(cam, page, 0)
        for _ in range(8):
            cam.tap(DOWN)
            cam.run(60)
    assert not cam.asked, cam.asked


def test_a_click_never_waits_long(target):
    """The longest stretch of work between two looks at the keys: bytes of code run, about 2.6 for each instruction."""
    cam = opened(target)
    done, last, worst = [0], [0], [0]
    cam.u.hook_add(UC_HOOK_BLOCK, lambda u, addr, size, _: done.__setitem__(0, done[0] + size))

    def pause(u, addr, size, _):
        if FIRMWARE.get(addr) == 'dly_tsk':
            worst[0], last[0] = max(worst[0], done[0] - last[0]), done[0]

    cam.u.hook_add(UC_HOOK_CODE, pause, None, DELAY, DELAY)
    cam.u.ctl_flush_tb()                             # blocks translated before have no hooks
    for word, bits in ((FILM, DIAL_R), (AMOUNT, DIAL_L), (GRAIN, DIAL_R), (FILM, DIAL_L)):
        to(cam, word)
        cam.run(300)
        for _ in range(4):
            cam.packet(bits, CLICK)
            cam.run(30)
        cam.run(300)
    for keys in ((RIGHT,), (RIGHT,), (DOWN,) * 7, (RIGHT,) * 9, (DISP,), (DOWN, RIGHT, RIGHT), (DISP,)):
        for k in keys:
            cam.tap(k)
        cam.run(200)
    cam.tap(DISP)
    cam.dial(1, 5, front=True)
    cam.run(200)
    assert 0 < worst[0] / 2.6 < 6e6, f'{worst[0] / 2.6e6:.1f} M instructions in one go'
    print(f'    longest stretch {worst[0] / 2.6e6:.1f} M instructions')


# ---- Gate 0.8 upgrades: 5 theme skins, curated zero-filler shelves, direct SD root .CUB/.VLT, touch ergonomics ----

def test_curated_shelves_zero_filler(target):
    """Curated built-in films (43 icons) + non-duplicate pack LUT gems (7) eliminate all filler clones."""
    cam = opened(target)
    counts = {}
    for g in range(cam.num('gal_ng')):
        kind, gid, _, cnt = series(cam, g)
        if kind == 0:
            counts[('film', gid)] = cnt
        elif kind == 1 and gid < 12:
            counts[('pack', gid)] = cnt
    # SH_COLOUR=1(12), SH_SLIDE=2(8), SH_BW=3(5), SH_CINE=4(8), SH_LUMIX=5(6), SH_CREATIVE=6(4)
    assert counts[('film', 1)] == 12 and counts[('film', 2)] == 8 and counts[('film', 3)] == 5, counts
    assert counts[('film', 4)] == 8 and counts[('film', 5)] == 6 and counts[('film', 6)] == 4, counts
    # Curated pack LUT gems: Peel-apart(5)=2, Fuji X-Trans(8)=2, Boost recipes(10)=3; Group 2 duplicate negatives gone!
    assert ('pack', 2) not in counts and counts[('pack', 5)] == 2 and counts[('pack', 8)] == 2 and counts[('pack', 10)] == 3, counts


def test_seven_tactile_bag_themes_and_studio_menu(target):
    """All 7 themes (Gate Lime + 6 tactile 片门 camera-bag themes) update live, keep 3:2 cutout clear, redraw bit-identically, and survive NOVA.CFG."""
    cam = opened(target)
    menu(cam, 3, 5)                                  # Display -> Theme skin (0..6)
    menu_snaps, panel_snaps = [], []
    for t in range(7):
        assert cam.cfg('theme') == t
        cam.run(600)
        raw = cam.raw(0xA000000, 640 * 4096)
        cam.set('g_hash_valid', 0)
        cam.set('g_ui_dirty', 1)
        cam.run(600)
        assert raw == cam.raw(0xA000000, 640 * 4096), f'theme {t} studio menu redraw mismatch'
        a = layer(cam)
        assert not a[106:315, 610:926].any(), f'theme {t} obstructed 3:2 live-view cutout'
        assert a[:, :580].min() >= 230, f'theme {t} left studio panel alpha dropped'
        menu_snaps.append(raw)
        # Also verify Film Picker redraws bit-identically & keeps live right half clear on every theme!
        cam.tap(DISP)
        cam.run(600)
        praw = cam.raw(0xA000000, 640 * 4096)
        cam.set('g_hash_valid', 0)
        cam.set('g_ui_dirty', 1)
        cam.run(600)
        assert praw == cam.raw(0xA000000, 640 * 4096), f'theme {t} film picker redraw mismatch'
        assert not layer(cam)[104:380, 500:].any(), f'theme {t} film picker obstructed live right half'
        panel_snaps.append(praw)
        cam.tap(DISP)
        cam.run(200)
        if t < 6:
            cam.tap(RIGHT)
    # Every theme produces a distinct visual Studio Menu & Film Picker
    assert len({bytes(s[:8192]) for s in menu_snaps}) == 7
    assert len({bytes(s[560 * 4096:572 * 4096]) for s in panel_snaps}) == 7
    # Verify persistence through NOVA.CFG (theme=4 首饰盒 Jewelry Box)
    cam.tap(LEFT)
    cam.tap(LEFT)
    assert cam.cfg('theme') == 4
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['theme'] == '4'
    again = Camera(target, {**DISK, 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']}).boot(1500)
    assert again.cfg('theme') == 4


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


def test_hero_tap_ab_and_pin_badge_touch(target):
    """Tapping bottom-right hero canister toggles A/B original; tapping pin badge on selected row pins to My Case."""
    cam = opened(target)
    tap = lambda x, y: (cam.press(x * 3 // 4, y * 3 // 4), cam.run(400))
    step(cam, RIGHT)                                 # first user LUT series
    lut = loaded(cam)
    assert lut >= LUT
    # Tap pin badge zone (x=318) on selected row 0 -> adds LUT into My Case without closing panel!
    tap(318, 80 + 31)
    assert is_open(cam) and len(case(cam)) == 6
    # Tap bottom-right Hero Canister -> toggles instant A/B original, tap again returns to LUT!
    tap(840, 480)
    assert is_open(cam) and loaded(cam) == 0
    tap(840, 480)
    assert is_open(cam) and loaded(cam) == lut


def test_gate10_xpan_guide_and_96_world_luts(target):
    """Gate 1.0: 65:24 Hasselblad XPan frame guide + full 96-LUT global master pack loads with zero missing CJK glyphs."""
    import subprocess
    import sys
    import tempfile
    import zipfile
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    world_zip = root / 'toolbox' / 'films' / 'world-luts.zip'
    with tempfile.TemporaryDirectory() as td:
        zdir = Path(td) / 'luts'
        zipfile.ZipFile(world_zip).extractall(zdir)
        out_bin = Path(td) / 'MYLUTS.BIN'
        subprocess.run([sys.executable, '-B', str(root / 'tools' / 'make_luts.py'), str(zdir), '-o', str(out_bin),
                        '--no-hi17', '--cache', str(root / 'toolbox' / 'films' / 'tables')], check=True, stdout=subprocess.DEVNULL)
        pack96 = out_bin.read_bytes()
    cam = opened(target, **{'A:\\MYLUTS.BIN': pack96})
    assert cam.num('n_my') == 96 and cam.num('n_my_groups') == 12, (cam.num('n_my'), cam.num('n_my_groups'))
    # Walk all 12 world series tabs & check every series title and selected LUT uses Gate's vector font (zero missing CJK!)
    texts(cam)
    for _ in range(12):
        step(cam, RIGHT)
        cam.run(250)
    assert not cam.asked, f'missing CJK glyphs in 96-LUT world pack: {cam.asked}'
    # Select 65:24 XPan frame guide (index 9) -> auto-enables 80% outer dim and computes exact letterbox lines!
    menu(cam, 1, 3)                                  # Shoot -> Frame guide
    cam.cfg('guide_dim', 0)
    for _ in range(9):
        cam.tap(RIGHT)
    assert cam.cfg('guides') == 9 and cam.cfg('guide_dim') == 4, (cam.cfg('guides'), cam.cfg('guide_dim'))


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


def test_evf_1024x768_fullscreen_and_restore(target):
    """Gate 1.1: Authoritative hardware display-mode register 0x084753F4 drives EVF 1024x768 centering at (32,64) and full 768-row restore on close."""
    import struct
    from camera import FB, MGR
    cam = Camera(target, DISK).boot(1500)
    cam.u.mem_write(MGR + 8, struct.pack('<3H', 1024, 768, 4096))
    cam.put(0x084753F4, 1)                           # hardware live mode = EVF 1024x768
    stock_px = struct.pack('<I', 0xFFFFFFE0)
    for buf in (FB, FB + 0x400000):
        for y in range(680, 720, 4):
            cam.u.mem_write(buf + y * 4096 + 200 * 4, stock_px * 32)
        for y in range(200, 320, 4):
            cam.u.mem_write(buf + y * 4096 + 980 * 4, stock_px * 12)
    cam.run(400)
    assert cam.num('g_fb_w') == 1024 and cam.num('g_fb_h') == 768 and cam.num('g_evf_mode') == 1
    reopen(cam)
    fb768 = np.frombuffer(cam.raw(FB, 768 * 4096), np.uint32).reshape(768, 1024)
    a768 = fb768 & 255
    assert a768[:60, :].min() >= 80 and a768[708:, :].min() >= 110, 'EVF top/bottom outer bands must be filled'
    assert a768[64:704, :30].min() >= 80, 'EVF left outer band must be filled'
    assert not a768[64 + 74:64 + 542, 32 + 388:32 + 610].any() and not a768[64 + 74:64 + 390, 32 + 388:32 + 960].any(), 'EVF Film Picker center & right stay unobstructed'
    cam.tap(DISP)
    cam.run(500)
    a_menu = np.frombuffer(cam.raw(FB, 768 * 4096), np.uint32).reshape(768, 1024) & 255
    assert a_menu[:60, :].min() >= 230 and a_menu[708:, :].min() >= 230, 'EVF Studio Menu outer bands solid'
    assert a_menu[:, :30].min() >= 230 and a_menu[:, 994:].min() >= 230, 'EVF Studio Menu left/right borders solid'
    assert not a_menu[64 + 106:64 + 315, 32 + 610:32 + 926].any(), 'EVF Studio Menu 3:2 live cutout clear'
    cam.tap(FN2)
    cam.run(200)
    cam.tap(FN2)
    cam.run(300)
    assert not is_open(cam)
    restored = np.frombuffer(cam.raw(FB, 768 * 4096), np.uint32).reshape(768, 1024)
    assert restored[680, 200] == 0xFFFFFFE0 and restored[200, 980] == 0xFFFFFFE0, 'stock EVF outer pixels restored'
    assert restored[10, 10] == 0, 'Gate EVF outer chrome cleaned completely on close'


def test_evf_to_lcd_switch_never_loses_bottom_dock(target):
    """Regression: switching EVF -> LCD via hardware register 0x084753F4 snaps immediately to LCD (0,0) even with stale EVF pixels."""
    import struct
    from camera import FB, MGR
    cam = Camera(target, DISK).boot(1500)
    cam.u.mem_write(MGR + 8, struct.pack('<3H', 1024, 768, 4096))
    cam.put(0x084753F4, 1)
    stock_evf = struct.pack('<I', 0xFFFFFFE0)
    for buf in (FB, FB + 0x400000):
        for y in range(680, 720, 4):
            cam.u.mem_write(buf + y * 4096 + 200 * 4, stock_evf * 32)
    cam.run(400)
    assert cam.num('g_evf_mode') == 1
    # Switch back to LCD (dm=0) leaving stale pixels in y=680..720!
    cam.put(0x084753F4, 0)
    cam.run(400)
    assert cam.num('g_evf_mode') == 0, 'hardware LCD mode must immediately clear EVF mode'
    reopen(cam)
    assert cam.num('evf_ox') == 0 and cam.num('evf_oy') == 0
    fb = np.frombuffer(cam.raw(FB, 640 * 4096), np.uint32).reshape(640, 1024)
    dock_band = fb[574:612, 36:800] & 255
    assert int((dock_band > 190).sum()) > 1500, 'all 8 bottom dock words must be rendered inside LCD y=574..612'
    menu(cam, 3, 7)                                  # Display -> Row 7 (EVF layout)
    cam.tap(RIGHT)                                   # 0 (Auto) -> 1 (Off / LCD-only)
    assert cam.num('gate_evf_ui') == 1 and cam.num('g_evf_mode') == 0
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['evf_ui'] == '1'


def test_evf_live_hotswitch_both_menus_full_and_half(target):
    """Gate 1.1: Switching LCD (0) <-> EVF full (1) <-> EVF half-height (12) while 1st or 2nd menu is open re-aligns immediately."""
    import struct
    from camera import FB, MGR
    cam = opened(target)
    cam.u.mem_write(MGR + 8, struct.pack('<3H', 1024, 768, 4096))
    assert cam.num('evf_dm') == 0 and cam.num('g_half_y') == 0
    # 1st-level Film Picker: hot-switch LCD -> EVF 1024x768 -> EVF 1024x384 -> LCD
    cam.put(0x084753F4, 1)
    cam.run(350)
    assert cam.num('evf_dm') == 1 and cam.num('evf_ox') == 32 and cam.num('evf_oy') == 64 and cam.num('g_half_y') == 0
    a1 = np.frombuffer(cam.raw(FB, 768 * 4096), np.uint32).reshape(768, 1024) & 255
    assert a1[:60, :].min() >= 80 and not a1[64 + 74:64 + 542, 32 + 388:32 + 610].any() and not a1[64 + 74:64 + 390, 32 + 388:32 + 960].any()
    cam.put(0x084753F4, 12)
    cam.run(350)
    assert cam.num('evf_dm') == 12 and cam.num('evf_ox') == 32 and cam.num('evf_oy') == 32 and cam.num('g_half_y') == 1
    a12 = np.frombuffer(cam.raw(FB, 384 * 4096), np.uint32).reshape(384, 1024) & 255
    assert a12[:30, :].min() >= 80 and a12[354:, :].min() >= 110
    assert not a12[32 + 37:32 + 271, 32 + 388:32 + 610].any() and not a12[32 + 37:32 + 195, 32 + 388:32 + 960].any()
    # 2nd-level Studio Menu in half-height EVF 1024x384 -> switch live to 1024x768 -> switch back to LCD
    cam.tap(DISP)
    cam.run(450)
    am12 = np.frombuffer(cam.raw(FB, 384 * 4096), np.uint32).reshape(384, 1024) & 255
    assert am12[:30, :].min() >= 230 and am12[354:, :].min() >= 230
    assert not am12[32 + 54:32 + 157, 32 + 610:32 + 926].any(), 'half-height EVF Studio Menu 3:2 cutout clear'
    cam.put(0x084753F4, 1)
    cam.run(450)
    assert cam.num('evf_dm') == 1 and cam.num('g_half_y') == 0
    am1 = np.frombuffer(cam.raw(FB, 768 * 4096), np.uint32).reshape(768, 1024) & 255
    assert not am1[64 + 106:64 + 315, 32 + 610:32 + 926].any(), 'full EVF Studio Menu 3:2 cutout clear'
    cam.put(0x084753F4, 0)
    cam.run(450)
    assert cam.num('evf_dm') == 0 and cam.num('evf_ox') == 0 and cam.num('evf_oy') == 0


def test_lut_picker_center_subject_unobstructed(target):
    """Gate 1.1: Screen center focus subject (x=400..600, y=80..536) is 100% alpha=0 on Film Picker and y=0..374 on Adjust."""
    cam = opened(target)
    a = layer(cam)
    assert not a[80:536, 400:600].any(), 'Film Picker must leave center focus subject completely clear'
    assert not a[74:542, 396:610].any() and not a[74:390, 396:960].any(), 'Film Picker center-to-right picture stays 100% clear'
    to(cam, WARM)
    cam.run(300)
    a2 = layer(cam)
    assert not a2[:374, :].any(), 'Adjust page must leave upper/center focus area 100% clear'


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
    cam.hold(FN3, 550)
    assert is_open(cam)


def test_builtin_film_shelves_toggle_and_toolbox_cfg_roundtrip(target):
    """Built-in NOVA shelves (Colour/Slide/Cine/BW/LUMIX/Creative/Pack LUTs) obey `builtin=<mask>` in NOVA.CFG and in-camera Display menu."""
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / 'toolbox'))
    import luts as tb_luts
    import tempfile
    # 1. Verify Toolbox-written NOVA.CFG (builtin=0 = hide all built-in shelves) passes firmware strict FNV-1a check!
    with tempfile.TemporaryDirectory() as td:
        tb_luts.write_card_builtin_mask(Path(td), 0)
        cfg_bytes = (Path(td) / 'NOVA.CFG').read_bytes()
    cam = opened(target, **{'A:\\NOVA.CFG': cfg_bytes})
    assert cam.num('gate_builtin_mask') == 0, 'Toolbox NOVA.CFG builtin=0 must load via FNV-1a check'
    # With builtin=0, only My Case (1) + user MYLUTS groups exist — ZERO built-in NOVA film shelves!
    my_g = cam.num('n_my_groups')
    assert cam.num('gal_ng') == 1 + my_g, f'expected only My Case + {my_g} user LUT groups when builtin=0, got gal_ng={cam.num("gal_ng")}'
    # 2. Switch Display -> Built-in films via camera menu -> built-in shelves appear immediately!
    menu(cam, 3, 6)                                  # Display -> Row 6 (Built-in films)
    cam.tap(LEFT)                                    # 2 (Hide all) -> 1 (LUMIX only = 16)
    assert cam.num('gate_builtin_mask') == 16 and cam.num('gal_ng') == 2 + my_g, (cam.num('gate_builtin_mask'), cam.num('gal_ng'))
    cam.tap(LEFT)                                    # 1 (LUMIX only) -> 0 (Show all = 127)
    assert cam.num('gate_builtin_mask') == 127 and cam.num('gal_ng') >= 8 + my_g, (cam.num('gate_builtin_mask'), cam.num('gal_ng'))
    cam.tap(PLAY)
    cam.run(6000)
    assert cam.config()['builtin'] == '127'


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
    assert lines2[4] == '2026-12-29 21:46:05,1025,彩色负片,Portra 400,100', lines2[4]
    assert not any('DCIM' in p.upper() for p in cam.writes), 'firmware must never touch DCIM'
