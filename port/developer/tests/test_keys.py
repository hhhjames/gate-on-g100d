"""What the camera itself receives from the keys, and what NOVA does with them."""
import struct

from camera import (CLICK, DIAL_L, DIAL_R, DISP, DOWN, FULL, HALF, PACK, PRESS, RELEASE, REPEAT, RIGHT, SET, UP, Camera)

DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes()}


def is_open(cam):
    return bool(cam.call('menu_is_open'))


def test_short_press_reaches_the_camera_once(target):
    cam = Camera(target).boot(1500)
    down, up = cam.tap(DISP, 80)
    assert down[:4] == (0, 0, 0, 0), down
    assert up[:4] == (0, DISP, 0, DISP), up
    for bits in (UP, DOWN, FULL):
        for kind, want in ((PRESS, (bits, bits, 0, 0)), (RELEASE, (0, 0, 0, bits))):
            got = cam.packet(bits, kind)[:4]
            assert got == want, f'the tap leaked into the next key: {got}'
            cam.run(40)
    assert not is_open(cam)


def test_long_press_opens_and_is_hidden(target):
    cam = Camera(target).boot(1500)
    assert all(p[:4] == (0, 0, 0, 0) for p in cam.hold(DISP, 700))
    assert is_open(cam)


def test_other_key_cancels_the_hold(target):
    cam = Camera(target).boot(1500)
    cam.packet(DISP, PRESS)
    cam.run(100)
    assert cam.packet(DIAL_R, CLICK)[:2] == (DIAL_R, DIAL_R)
    cam.run(700)
    assert not is_open(cam)
    assert cam.packet(DISP, RELEASE)[1] == 0
    cam.run(50)
    assert cam.tap(DISP)[1][:4] == (0, DISP, 0, DISP)


def test_every_dial_click_counts(target):
    cam = Camera(target).boot(1500)
    cam.hold(DISP, 700)
    if target == 'standard':
        place = lambda: cam.num('gal_sel')           # down the films of a long series
        while struct.unpack('<h', cam.raw('gal_grp', 2, 6 * cam.num('gal_g') + 4))[0] < 6:
            cam.tap(RIGHT)
    else:
        cam.tap(DISP)
        cam.tap(SET)                                 # film shelf
        place = lambda: cam.num('sh_target')
    cam.run(400)
    first = place()
    for _ in range(5):
        cam.packet(DIAL_R, CLICK)
    cam.run(400)
    assert place() - first == 5, place() - first


def test_front_dial_stays_in_the_menu(target):
    cam = Camera(target).boot(1500)
    assert cam.packet(2, CLICK, front=True)[4:6] == (2, 2)
    cam.hold(DISP, 700)
    assert cam.packet(2, CLICK, front=True)[4:8] == (0, 0, 0, 0)


def test_shutter_closes_the_menu_and_fires(target):
    cam = Camera(target).boot(1500)
    cam.hold(DISP, 700)
    assert is_open(cam)
    assert cam.packet(HALF, PRESS)[:4] == (HALF, HALF, 0, 0)
    cam.run(100)
    assert not is_open(cam)
    assert cam.packet(HALF, RELEASE)[3] == HALF


def test_grain_survives_a_restart(target):
    cam = Camera(target, DISK).boot(1500)
    cam.cfg('grain', 3)
    cam.call('feat_grain_changed')
    cam.run(4000)
    assert cam.config()['grain'] == '3', cam.config()
    again = Camera(target, {**DISK, **{k: v for k, v in cam.files.items() if k.endswith('.CFG')}}).boot(1500)
    assert again.num('cfg_load_result') == 1
    assert again.call('g100d_active_grain') == 2, again.call('g100d_active_grain')

