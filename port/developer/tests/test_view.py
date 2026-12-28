"""Full, compact, picture: how much of the camera's display stays in the live view."""
import numpy as np
from unicorn import UC_HOOK_CODE

from camera import BATTERY, DISP, HALF, LEFT, PACK, PRESS, RECORDING, RELEASE, RIGHT, SET, SHOOTING, Camera

# Disabled in Gate 0.3: real-hardware OIS icon & bottom-bar flicker proved cell-hiding unreliable;
# short DISP now passes 100% natively to Panasonic stock display modes.
TARGETS = ()
FULL, COMPACT, PICTURE = range(3)
WHITE, DIM = 0xF0F0F0FF, 0x00000060
Q = 0x400000                                         # Q.MENU, a key NOVA does not know


def stock(clock=0, top=True, af=False, menu=False, meter=False):
    """Something like the display of this class of camera: icons along the top and both sides, values at the foot."""
    p = np.zeros((640, 960), np.uint32)
    def icon(x, y, w, h):
        p[y:y + h, x:x + w] = DIM
        p[y + 4:y + h - 4, x + 4:x + w - 4] = WHITE
    if menu:
        p[40:600, 60:900] = 0x202020FF
        p[60:90, 80:300] = WHITE
        return p
    if top:
        for x in (20, 90, 180, 300, 420, 540, 660, 780, 880):
            icon(x, 14, 56, 34)
        for y in (100, 170, 240, 420):
            icon(14, y, 50, 40), icon(896, y, 50, 40)
    for i, x in enumerate((40, 200, 340, 520, 700, 850)):
        icon(x, 590, 60 + (clock * 8 if i == 1 else 0), 32)
    p[::213, :], p[:, ::320] = 0xFFFFFF80, 0xFFFFFF80       # a grid of thin lines
    if af:
        for y in (300, 380):
            p[y:y + 3, 430:530] = 0x00FF00FF
        for x in (430, 527):
            p[300:380, x:x + 3] = 0x00FF00FF
    if meter:
        p[480:560, 200:760] = 0x101010C0
    return p


def shooting(target, view=0, ms=1500, **files):
    cam = Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes(), **files}).boot(ms)
    cam.cfg('hud', 0)                                # the film name has its own test
    cam.run(6000)
    cam.stock_frame(stock())
    cam.stock_frame(stock())                         # both buffers
    cam.set('gate_view', view)
    cam.run(400)
    return cam


def lit(cam, x0, y0, x1, y1):
    return int((cam.pixels()[y0:y1, x0:x1] & 255 > 0).sum())


def tops(cam):                                       # the top row without the two corners Gate writes into
    return lit(cam, 330, 10, 850, 50)


def sides(cam):
    return lit(cam, 10, 90, 70, 300) + lit(cam, 890, 90, 950, 300)


def foot(cam):
    return lit(cam, 40, 590, 910, 622)


def same(cam, picture):
    return np.array_equal(cam.pixels(), picture)


def same_middle(cam):
    return np.array_equal(cam.pixels()[150:210, 330:640], stock()[150:210, 330:640])


def test_full_is_the_cameras_own_display(target):
    cam = shooting(target)
    for i in range(4):
        cam.stock_frame(stock(i))
        cam.run(50)
        assert same(cam, stock(i)), i
    assert cam.num('v_held') == 0 and cam.num('v_on') == 0


def test_compact_keeps_the_values_and_picture_nothing(target):
    cam = shooting(target, COMPACT)
    assert tops(cam) == 0 and sides(cam) == 0 and foot(cam) > 3000
    before = foot(cam)
    cam.stock_frame(stock(3))
    assert foot(cam) == before + 32 * 24, 'the values are the pixels of the camera'
    assert tops(cam) == 0 and sides(cam) == 0
    cam.set('gate_view', PICTURE)
    cam.run(60)
    assert foot(cam) == 0 and tops(cam) == 0 and sides(cam) == 0
    cam.stock_frame(stock(4))
    assert foot(cam) == 0
    cam.set('gate_view', FULL)
    cam.run(60)
    assert same(cam, stock(4)), 'and all of it comes back'
    cam.stock_frame(stock(5))
    assert same(cam, stock(5))


def test_thin_icons_go_and_the_grid_stays(target):
    """Outlines of two pixels in every position to the cells the display is measured in."""
    cam = shooting(target)
    p = stock(top=False)
    clean = p.copy()
    for i, x in enumerate(range(4, 940, 71)):
        y = 6 + i
        p[y:y + 30, x:x + 50] = WHITE
        p[y + 2:y + 28, x + 2:x + 48] = 0
    for i, y in enumerate(range(70, 540, 53)):
        for x in (3 + i, 890 + i):
            p[y:y + 30, x:x + 50] = WHITE
            p[y + 2:y + 28, x + 2:x + 48] = 0
    cam.stock_frame(p)
    cam.stock_frame(p)
    cam.tap(DISP)
    shown = cam.pixels() & 255 > 0
    wanted = clean & 255 > 0
    assert cam.num('gate_view') == COMPACT and not (shown & ~wanted)[48:].any(), 'all the icons'
    assert not (shown & ~wanted)[:48, 320:864].any()
    assert shown[130:540, 320].all() and shown[213, 130:830].all(), 'the grid is there'
    assert np.array_equal(cam.pixels()[590:622], p[590:622])


def test_what_was_not_there_before_is_always_seen(target):
    cam = shooting(target, PICTURE)
    cam.stock_frame(stock(af=True))
    p = cam.pixels()
    assert (p[300:303, 430:530] == 0x00FF00FF).all() and tops(cam) == 0, 'the AF frame'
    cam.stock_frame(stock(menu=True))
    assert same(cam, stock(menu=True)), 'a menu of the camera is whole'
    cam.stock_frame(stock(menu=True))
    assert same(cam, stock(menu=True))
    cam.stock_frame(stock())
    cam.run(60)
    assert tops(cam) == 0 and foot(cam) == 0, 'and the picture is clear again afterwards'


def test_values_come_with_the_dial_and_the_half_press(target):
    cam = shooting(target, PICTURE)
    cam.dial(1)
    cam.stock_frame(stock(1))
    assert foot(cam) > 3000 and tops(cam) == 0
    cam.run(1500)
    assert foot(cam) > 3000
    cam.run(800)
    assert foot(cam) == 0
    cam.packet(HALF, PRESS)
    cam.run(4000)
    assert foot(cam) > 3000, 'as long as the shutter is held'
    cam.packet(HALF, RELEASE)
    cam.run(2200)
    assert foot(cam) == 0


def test_another_key_shows_everything_for_a_moment(target):
    cam = shooting(target, COMPACT)
    kept = cam.packet(Q, PRESS)
    assert kept[0] == Q, 'the camera gets its key'
    cam.run(60)
    assert same(cam, stock())
    cam.packet(Q, RELEASE)
    cam.run(2000)
    assert same(cam, stock())
    cam.run(1200)
    assert tops(cam) == 0 and foot(cam) > 3000


def test_disp_goes_round(target):
    cam = shooting(target)
    for want in (COMPACT, PICTURE, FULL, COMPACT):
        down, up = cam.tap(DISP)
        assert not any(down) and not any(up), 'the camera does not see it'
        assert cam.num('gate_view') == want
        assert (tops(cam) == 0) == (want != FULL) and (foot(cam) == 0) == (want == PICTURE), want
    cam.run(6000)
    assert cam.config()['view'] == '1' and cam.config()['view_key'] == '1'


def test_disp_stays_the_cameras_where_there_is_nothing_to_hide(target):
    cam = shooting(target)
    cam.stock_frame(stock(menu=True))
    down, up = cam.tap(DISP)
    assert up[1] == DISP and up[3] == DISP and cam.num('gate_view') == FULL, 'a menu of the camera'
    empty = np.zeros((640, 960), np.uint32)
    cam.stock_frame(empty)
    down, up = cam.tap(DISP)
    assert up[1] == DISP and cam.num('gate_view') == FULL, 'its own display without icons'
    cam.stock_frame(stock())
    cam.put(SHOOTING, 5)
    down, up = cam.tap(DISP)
    assert up[1] == DISP and cam.num('gate_view') == FULL, 'playback'
    cam.put(SHOOTING, 1)
    cam.set('gate_view_key', 0)
    down, up = cam.tap(DISP)
    assert up[1] == DISP and cam.num('gate_view') == FULL, 'switched off in the menu'


def test_disp_also_works_when_another_key_opens_gate(target):
    cam = shooting(target)
    cam.cfg('open_combo', 0)
    down, up = cam.tap(DISP)
    assert not any(down) and not any(up) and cam.num('gate_view') == COMPACT
    cam.hold(DISP, 700)
    assert not cam.call('menu_is_open')
    cam.set('gate_view_key', 0)
    down, up = cam.tap(DISP)
    assert down[1] == DISP and up[3] == DISP, 'untouched'


def test_everything_is_shown_outside_shooting(target):
    cam = shooting(target, PICTURE)
    cam.put(SHOOTING, 5)
    cam.run(60)
    assert same(cam, stock()) and not cam.num('v_held')
    cam.stock_frame(stock(2))
    assert same(cam, stock(2))
    cam.put(SHOOTING, 1)
    cam.run(300)
    assert foot(cam) == 0
    cam.put(RECORDING, 1)
    cam.run(60)
    assert same(cam, stock(2)), 'a running recording'


def test_the_panel_leaves_the_cut_display_behind(target):
    cam = shooting(target, COMPACT)
    cam.hold(DISP, 700)
    assert cam.call('menu_is_open') and not cam.num('v_held')
    cam.stock_frame(stock(6))                        # the camera goes on drawing behind the panel
    cam.run(200)
    cam.tap(SET)
    cam.run(60)
    assert not cam.call('menu_is_open') and cam.num('v_held')
    assert tops(cam) == 0 and sides(cam) == 0 and foot(cam) > 3000
    p = cam.pixels()
    assert np.array_equal(p[560:], stock(6)[560:]) and not (p[60:550, 330:600] & 255 > 200).any(), 'nothing of the panel is left'
    cam.stock_frame(stock(7))
    assert np.array_equal(cam.pixels()[560:], stock(7)[560:])
    cam.set('gate_view', FULL)
    cam.run(60)
    cam.stock_frame(stock(8))
    assert same(cam, stock(8))


def test_the_menu_switches_it_too(target):
    cam = shooting(target)
    cam.hold(DISP, 700)
    cam.tap(DISP)
    cam.dial(1, 3, front=True)
    cam.tap(RIGHT)
    assert cam.num('gate_view') == COMPACT
    cam.tap(HALF)
    cam.run(200)
    assert not cam.call('menu_is_open') and tops(cam) == 0 and foot(cam) > 3000
    cam.hold(DISP, 700)
    cam.tap(DISP)
    cam.tap(LEFT)
    assert cam.num('gate_view') == FULL
    cam.tap(HALF)
    cam.run(100)
    cam.stock_frame(stock(3))
    assert same(cam, stock(3))


def test_the_choice_survives_a_restart(target):
    cam = shooting(target, COMPACT)
    cam.run(6000)
    again = Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes(), 'A:\\NOVA.CFG': cam.files['A:\\NOVA.CFG']})
    again.boot(1500)
    assert again.num('gate_view') == COMPACT
    again.stock_frame(stock(top=False))              # icons come one by one after power-on
    again.run(1500)
    again.stock_frame(stock(1))
    again.run(1500)
    again.stock_frame(stock(2))
    assert tops(again) == 0 and sides(again) == 0 and foot(again) > 3000


def test_the_film_and_an_empty_battery(target):
    cam = shooting(target, COMPACT)
    cam.cfg('look', 4)
    cam.cfg('hud', 1)
    cam.run(200)
    name, battery = lit(cam, 0, 0, 320, 48), lit(cam, 880, 0, 960, 48)
    assert name > 500 and battery > 300
    cam.stock_frame(stock(1))
    cam.run(60)
    assert lit(cam, 0, 0, 320, 48) == name and lit(cam, 880, 0, 960, 48) == battery
    assert tops(cam) == 0 and same_middle(cam), 'the name has left the middle'
    cam.set('gate_view', PICTURE)
    cam.run(100)
    assert lit(cam, 0, 0, 960, 48) == 0, 'nothing but the picture'
    cam.u.mem_write(BATTERY, b'\x03\x00')
    cam.run(100)
    assert lit(cam, 880, 0, 960, 48) > 300, 'one bar left: seen anyway'


def test_a_frame_guide_does_not_get_in_the_way(target):
    cam = shooting(target)
    cam.cfg('guides', 1)                             # 2.39:1, dark above and below
    cam.cfg('guide_dim', 2)
    cam.cfg('safe', 1)
    cam.stock_frame(stock(1))
    cam.stock_frame(stock(1))
    whole = cam.pixels().copy()
    assert whole[60, 700] == 102 and tops(cam) == 520 * 40
    cam.tap(DISP)
    cam.stock_frame(stock(2))
    p = cam.pixels()
    assert cam.num('gate_view') == COMPACT and set(np.unique(p[5:28, 330:630])) == {102}, 'dark, without icons'
    assert foot(cam) > 3000 and np.array_equal(p[600:620, 40:100], stock(2)[600:620, 40:100])
    cam.stock_frame(stock(menu=True))
    assert (cam.pixels()[60:90, 80:300] == WHITE).all() and not cam.num('v_held')
    cam.stock_frame(stock(1))
    cam.set('gate_view', FULL)
    cam.run(60)
    assert np.array_equal(cam.pixels(), whole)


def test_a_frame_during_the_change_is_not_lost(target):
    """The camera swaps while NOVA's task has the display locked."""
    cam = shooting(target, COMPACT)
    cam.set('g_disp_st', 1)
    cam.stock_frame(stock(5))
    cam.set('g_disp_st', 0)
    assert cam.num('v_missed') and not same(cam, stock(5))
    cam.set('v_missed', cam.num('v_missed') - 1)
    lock = cam.sym['view_set']
    state = [0]

    def meanwhile(u, addr, size, _):                 # once, right after the lock
        if not state[0] and cam.num('g_disp_st') == 1:
            state[0] = 1
            cam.set('v_missed', cam.num('v_missed') + 1)

    cam.u.hook_add(UC_HOOK_CODE, meanwhile, None, lock, lock + 0x400)
    cam.u.ctl_flush_tb()
    cam.set('gate_view', FULL)
    cam.run(60)
    assert state[0] and same(cam, stock(5)), 'shown as soon as it is unlocked'


def test_the_camera_changes_its_layout_with_its_own_disp(target):
    cam = shooting(target, COMPACT)
    cam.set('gate_view_key', 0)
    cam.stock_frame(stock(top=False))
    down, up = cam.tap(DISP)
    assert up[1] == DISP and cam.num('gate_view') == COMPACT
    cam.stock_frame(stock(top=False))
    cam.run(1500)
    assert cam.num('v_held') and foot(cam) > 3000
    cam.tap(DISP)
    cam.stock_frame(stock(1))                        # and back to all icons
    cam.run(1500)
    assert cam.num('v_held') and tops(cam) == 0 and sides(cam) == 0 and foot(cam) > 3000


def test_icons_that_come_later_go_too(target):
    cam = shooting(target)
    cam.run(9000)
    cam.stock_frame(stock(top=False))
    cam.stock_frame(stock(top=False))
    cam.set('gate_view', COMPACT)
    cam.run(300)
    cam.stock_frame(stock(1))
    assert tops(cam) > 0, 'something new is shown'
    cam.run(9000)
    assert tops(cam) == 0 and sides(cam) == 0 and foot(cam) > 3000 and cam.num('v_held'), 'but not for ever'


def test_the_line_written_at_the_start_finds_its_place(target):
    cam = Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes()}).boot(1500)
    cam.cfg('look', 4)
    cam.stock_frame(stock(top=False))
    cam.run(4000)
    cam.stock_frame(stock(1))
    cam.stock_frame(stock(1))
    p = np.flatnonzero((cam.pixels() != stock(1)).any(1))
    assert p[0] >= 160, 'the old place'
    cam.run(6000)
    p = np.flatnonzero((cam.pixels() != stock(1)).any(1))
    assert 56 <= p[0] and p[-1] < 192 and not lit(cam, 400, 170, 600, 190), (p[0], p[-1])
    cam.stock_frame(stock(2))
    p = np.flatnonzero((cam.pixels() != stock(2)).any(1))
    assert 56 <= p[0] and p[-1] < 104


def test_the_film_stands_under_the_icons(target):
    cam = shooting(target)
    cam.run(3000)
    cam.cfg('hud', 1)
    cam.cfg('look', 4)
    cam.run(100)
    cam.stock_frame(stock(1))
    p = cam.pixels() != stock(1)
    rows = np.flatnonzero(p.any(1))
    assert 56 <= rows[0] and rows[-1] < 104, (rows[0], rows[-1])
    assert same_middle(cam)
    cam.tap(DISP)
    assert cam.num('gate_view') == COMPACT
    cam.stock_frame(stock(2))
    assert not lit(cam, 330, 0, 630, 100), "it has moved to the corner"
    tall = stock(1)
    tall[8:120, 400:500] = WHITE                     # another layout, something larger in the middle
    cam.set('gate_view', FULL)
    cam.run(100)
    cam.cfg('look', 0)
    cam.stock_frame(tall)
    cam.stock_frame(tall)
    cam.run(100)
    cam.cfg('look', 36)
    cam.run(100)
    cam.stock_frame(tall)
    p = cam.pixels() != tall
    assert np.flatnonzero(p.any(1))[0] >= 120


def test_a_swap_that_gets_away_does_no_harm(target):
    cam = shooting(target, COMPACT)
    for i in range(6):                               # the camera swaps without asking
        cam.flip()
        cam.run(80)
        cam.stock_frame(stock(i))
        cam.run(80)
    assert not cam.num('v_held'), 'given up'
    cam.stock_frame(stock(1))
    cam.stock_frame(stock(2))
    assert same(cam, stock(2))


def test_a_dead_task_shows_everything(target):
    cam = shooting(target, PICTURE)
    cam.set('g_heartbeat', 200)
    cam.stock_frame(stock(1))
    assert same(cam, stock(1))


def test_the_layout_can_be_written_down(target):
    cam = shooting(target, **{'A:\\PROBE.REQ': b''})
    cam.run(2000)
    d = cam.files.get('A:\\OSD.BIN')
    assert d and len(d) == 320 * 213
    a = np.frombuffer(d, np.uint8).reshape(213, 320)
    assert a[10, 145] == 128 and a[60, 160] == 0 and a[200, 20] == 128, "1 + RGB 3-2-2"


def test_ready_is_said_even_with_old_settings(target):
    """An older version could switch the start-up line off; there is no row for that any more."""
    cam = shooting(target)
    cam.cfg('look', 4)
    cam.call('feat_apply_look')
    cam.hold(DISP, 500)
    cam.dial(1)
    cam.tap(SET)
    cam.run(6000)
    body = cam.files['A:\\NOVA.CFG'].decode()
    text = body[:body.index('#fnv=')]
    assert 'splash=1\n' in text and 'hud=0\n' in text
    text = text.replace('splash=1\n', 'splash=0\n')
    h = 0x811C9DC5
    for b in text.encode():
        h = (h ^ b) * 0x01000193 & 0xFFFFFFFF
    again = Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes(), 'A:\\NOVA.CFG': f'{text}#fnv={h:08X}\nend\n'.encode()}).boot(300)
    assert again.num('cfg_load_result') == 1 and not again.cfg('splash')
    seen = []
    for _ in range(24):
        again.stock_frame(stock(1))
        again.run(250)
        again.stock_frame(stock(1))
        seen.append(not same(again, stock(1)))
    assert any(seen) and not seen[-1], seen
