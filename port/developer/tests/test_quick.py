"""The quick bar at the bottom of the live view (S9 edition; the standard edition has the Gate panel, test_gate.py)."""
from camera import DIAL_R, CLICK, DISP, DOWN, FN1, FN2, HALF, LEFT, PACK, PRESS, RELEASE, RIGHT, SET, UP, Camera
from test_luts import flat, my_pack

TARGETS = ('cache16',)
FILM, LUT, FILM_S, LUT_S, WARM = range(5)


def opened(target, **files):
    cam = Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes(), 'A:\\MYLUTS.BIN': my_pack(), **files}).boot(1500)
    cam.hold(DISP, 700)
    assert cam.call('menu_is_open') and cam.call('g100d_quick_open') and cam.call('menu_compact')
    return cam


def is_open(cam):
    return bool(cam.call('menu_is_open'))


def test_picture_above_the_bar_is_untouched(target):
    cam = opened(target)
    cam.run(200)
    px = cam.raw('fb', 0) if 'fb' in cam.sym else None
    im = cam.screen().load()
    assert all(im[x, y] == (96, 104, 112) for x in range(0, 960, 40) for y in range(0, 480, 20)), px
    assert im[480, 520] != (96, 104, 112)


def test_only_the_film_you_stop_at_is_read(target):
    cam = opened(target)
    cam.dial(1, 1, front=True)
    cam.run(300)
    first = cam.cfg('look')
    assert first > 0
    n = cam.num('g_state', 0) and cam.num('lut_serial')
    for _ in range(6):
        cam.packet(DIAL_R, CLICK)
        cam.run(30)
    assert cam.cfg('look') == first, 'still turning'
    cam.run(300)
    assert cam.cfg('look') not in (0, first) and cam.num('lut_serial') - n == 1


def test_groups_and_off(target):
    cam = opened(target)
    cam.tap(DOWN)
    assert cam.num('q_tab') == LUT
    my = cam.num('first_my')
    cam.dial(1, 1, front=True)
    cam.run(250)
    assert cam.cfg('lut') == my + 1, 'your own LUTs come first'
    cam.dial(1, 1, front=True)
    cam.run(250)
    assert cam.cfg('lut') == my + 3
    cam.dial(-1, 1)
    cam.run(250)
    assert cam.cfg('lut') == my + 2
    cam.dial(-1, 1, front=True)
    cam.run(250)
    assert cam.cfg('lut') == 0, 'before the first group: off'
    cam.dial(-1, 1, front=True)
    cam.run(250)
    assert 0 < cam.cfg('lut') <= my, 'and round to the last built-in group'
    cam.tap(FN1)
    cam.run(100)
    assert cam.cfg('lut') == 0


def test_strength_tabs_follow_what_is_on(target):
    cam = opened(target)
    cam.tap(DOWN)
    cam.tap(DOWN)
    assert cam.num('q_tab') == WARM
    cam.tap(UP)
    cam.dial(1, 1)
    cam.run(250)
    cam.tap(DOWN)
    assert cam.num('q_tab') == LUT_S
    cam.dial(-1, 3)
    assert cam.num('ui_lut_strength') == 70
    cam.tap(FN1)
    assert cam.num('ui_lut_strength') == 100


def test_shutter_right_after_the_dial_keeps_the_choice(target):
    cam = opened(target)
    cam.tap(DOWN)
    cam.packet(DIAL_R, CLICK)
    cam.run(30)
    assert cam.packet(HALF, PRESS)[:2] == (HALF, HALF)
    cam.run(200)
    assert not is_open(cam) and cam.cfg('lut') == cam.num('first_my') + 1


def test_fn2_puts_everything_back(target):
    cam = opened(target)
    cam.dial(1, 1, front=True)
    cam.dial(1, 2)
    cam.run(250)
    cam.tap(SET)
    film = cam.cfg('look')
    assert film and not is_open(cam)
    cam.hold(DISP, 700)
    cam.dial(1, 3)
    cam.run(250)
    cam.tap(DOWN)
    cam.dial(1, 1)
    cam.run(250)
    cam.tap(DOWN)
    cam.dial(-1, 2)
    cam.tap(DOWN)
    cam.dial(1, 2)
    assert cam.cfg('look') == 0 and cam.cfg('lut') and cam.num('wb_shift_ab') == 2
    cam.tap(FN2)
    assert not is_open(cam)
    assert (cam.cfg('look'), cam.cfg('lut'), cam.num('ui_lut_strength'), cam.num('wb_shift_ab')) == (film, 0, 100, 0)


def test_full_menu_and_the_switch(target):
    cam = opened(target)
    cam.tap(DISP)
    assert is_open(cam) and not cam.call('g100d_quick_open') and not cam.call('menu_compact')
    cam.call('menu_close')
    cam.set('quick_first', 0)
    cam.run(300)
    cam.hold(DISP, 700)
    assert is_open(cam) and not cam.call('g100d_quick_open')


def test_touch(target):
    cam = opened(target)
    my = cam.num('first_my')
    x = lambda t: cam.num('q_x', 2 * (t & ~1)) >> 16 * (t & 1) & 0xFFFF
    cam.run(100)
    cam.press(x(LUT) + 20, 385)
    assert cam.num('q_tab') == LUT
    cam.press(690, 440)
    cam.run(250)
    assert cam.cfg('lut') == my + 1
    cam.swipe(500, 440, 330, 440)
    cam.run(250)
    assert cam.cfg('lut') == my + 3, cam.cfg('lut')
    cam.press(30, 440)
    cam.press(300, 200)
    assert not is_open(cam)
    cam.run(200)
    cam.hold(DISP, 700)
    cam.run(100)
    cam.press(665, 385)
    assert is_open(cam) and not cam.call('g100d_quick_open')
