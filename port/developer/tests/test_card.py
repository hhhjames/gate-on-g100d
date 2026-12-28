"""The card is NOVA's only while the camera shows its shooting screen (0x06A41D8C == 1)."""
import struct

from camera import DIAL_R, DISP, PACK, SHOOTING, SITES, Camera

DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes()}
PLAYBACK, USB = 2, 9


def saved(target, **cfg):
    """The files of a card on which NOVA has saved these settings."""
    cam = Camera(target, DISK).boot(2500)
    for k, v in cfg.items():
        cam.cfg(k, v)
    cam.run(4000)
    assert 'A:\\NOVA.CFG' in cam.writes
    return dict(cam.files)


def test_no_card_access_outside_the_shooting_screen(target):
    cam = Camera(target, DISK).boot(2500)
    cam.run(1500)
    for state in (PLAYBACK, USB, 0):
        cam.put(SHOOTING, state)
        cam.opened.clear()
        reads = cam.reads
        cam.cfg('look_strength', 60 + state)
        cam.run(12000)
        assert not cam.opened and cam.reads == reads, (state, cam.opened)
    cam.put(SHOOTING, 1)
    cam.run(4000)
    assert 'A:\\NOVA.CFG' in cam.writes and b'look_strength=60\n' in cam.files['A:\\NOVA.CFG'], 'saved afterwards'


def test_started_in_playback_waits_and_keeps_the_settings(target):
    files = saved(target, look=5, look_strength=70)
    before = files['A:\\NOVA.CFG']
    cam = Camera(target, files)
    cam.put(SHOOTING, PLAYBACK)
    cam.boot(60000)
    assert not cam.opened and cam.num('g_state', 0)
    site = 0x4D22D1A
    assert cam.raw(site, 4) == struct.pack('<2H', *SITES[site]), 'nothing of the camera is touched while waiting'
    cam.put(SHOOTING, 1)
    cam.run(4000)
    assert cam.cfg('look') == 5 and cam.cfg('look_strength') == 70 and cam.num('film_ok') == 1
    assert cam.files['A:\\NOVA.CFG'] == before
    assert cam.files['A:\\NOVA.RUN'] == b'ready\n'


def test_card_taken_away_in_the_middle_of_the_start(target):
    files = saved(target, look=5, look_strength=70, lut=0)
    before = files['A:\\NOVA.CFG']
    for stop_after in (1, 3, 40, 200, 330, 345):
        cam = Camera(target, files)
        real, n = cam._fs_read, [0]

        def read(*a):
            n[0] += 1
            if n[0] == stop_after:
                cam.put(SHOOTING, USB)
            return real(*a)
        cam._fs_read = read
        cam.boot(3000)
        seen = cam.reads
        cam.run(5000)
        assert cam.reads == seen, 'nothing more is read'
        cam.put(SHOOTING, 1)
        cam.run(5000)
        assert cam.cfg('look') == 5 and cam.cfg('look_strength') == 70, stop_after
        assert cam.num('film_ok') == 1 and cam.num('n_luts') > 300, stop_after
        assert cam.files['A:\\NOVA.CFG'] == before, stop_after


def test_a_lut_that_could_not_be_read_is_not_forgotten(target):
    cam = Camera(target, saved(target, lut=12)).boot(3000)
    cam.put(SHOOTING, PLAYBACK)
    cam.set('lut_loaded', -1)
    cam.call('feat_apply_look')
    assert cam.cfg('lut') == 12
    cam.put(SHOOTING, 1)
    cam.run(6000)
    assert cam.cfg('lut') == 12 and cam.num('lut_loaded') == 11
    assert b'\nlut=12\n' in cam.files['A:\\NOVA.CFG']


def test_playback_closes_the_bar_without_saving(target):
    cam = Camera(target, DISK).boot(2500)
    cam.hold(DISP, 700)
    assert cam.call('menu_is_open')
    cam.dial(1, 1)
    cam.run(400)
    look = cam.cfg('look')
    cam.writes.clear()
    cam.put(SHOOTING, PLAYBACK)
    cam.run(8000)
    assert not cam.call('menu_is_open') and not cam.writes
    cam.put(SHOOTING, 1)
    cam.run(5000)
    assert 'A:\\NOVA.CFG' in cam.writes and cam.cfg('look') == look


def test_settings_changed_with_the_dial_are_saved(target):
    cam = Camera(target, DISK).boot(2500)
    cam.dial(1, 1)
    cam.cfg('look_strength', 55)
    cam.run(4000)
    assert b'look_strength=55\n' in cam.files.get('A:\\NOVA.CFG', b''), 'a dial click is over at once'
