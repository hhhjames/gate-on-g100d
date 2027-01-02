"""The finished colour table, computed by the real ARM code, against the same settings in floating point."""
import sys

import numpy as np

from camera import HERE, PACK, STYLE, Camera

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
import lut_fit as fit

GREY = fit.GREY


def cube(name, title, size=17, f=lambda rgb: rgb):
    v = np.linspace(0, 1, size)
    rgb = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3)[:, ::-1]
    rows = '\n'.join('%.6f %.6f %.6f' % tuple(r) for r in f(rgb))
    return {f'A:\\LUTS\\{name}.CUB': f'TITLE "{title}"\nLUT_3D_SIZE {size}\n{rows}\n'.encode()}


def contrast(rgb):
    warm = rgb * [1.0, 0.95, 0.85]
    return np.clip(warm * warm * (3 - 2 * warm), 0, 1)


def boot(target, files=None):
    return Camera(target, {'A:\\NOVALUTS.BIN': PACK.read_bytes(), **(files or {})}).boot(1500)


def table(cam):
    return np.frombuffer(cam.raw('phase_b', 2187), np.uint8).reshape(729, 3).astype(int)


def apply(cam, **cfg):
    for k, v in cfg.items():
        cam.cfg(k, v)
    cam.call('feat_apply_look')
    return table(cam)


def lut_film(cam):
    return next(f for f in range(1, 82) if cam.call('feat_film_is_lut', f))


def check(got, ideal, mean, worst, what):
    d = np.abs(got - np.clip(ideal, 0, 63))
    assert d.mean() <= mean and d.max() <= worst, f'{what}: mean {d.mean():.3f}, worst {d.max():.2f} steps'


def six(code):
    return np.where(code <= 224, code / 4, 56 + (code - 224) * 7 / 31)


def test_film_at_full_strength_is_the_films_own_table(target):
    cam = boot(target)
    got = apply(cam, look=lut_film(cam), look_strength=100)
    film = np.frombuffer(cam.raw('film_tab', 2187), np.uint8).reshape(729, 3)
    if cam.num('film_wb_on'):
        cam.set('film_wb_on', 0)
        got = apply(cam)
    assert (got == film).all()


def test_nothing_on_leaves_the_picture_alone(target):
    cam = boot(target)
    apply(cam, look=0, lut=0)
    assert cam.call('p_ip_hook', 1) == 0


def test_film_and_lut_mix_is_rounded_once(target):
    cam = boot(target)
    cam.set('film_wb_on', 0)
    cam.set('ui_lut_strength', 50)
    got = apply(cam, look=lut_film(cam), look_strength=60, lut=40)
    film = np.frombuffer(cam.raw('film_tab', 2187), np.uint8).reshape(729, 3)
    live = np.frombuffer(cam.raw('lut_tab', 2187), np.uint8).reshape(729, 3)
    p = fit.GRID + (fit.code(film.astype(float)) - fit.GRID) * 0.6
    q = np.clip(p, 0, 255)
    p = p + (fit.hardware(live.astype(float), q) - p) * 0.5
    check(got, six(p), 0.27, 0.6, 'film 60% + LUT 50%')


def test_vlog_lut_on_standard_and_on_native_vlog(target):
    cam = boot(target, cube('MYVLOG', 'V-Log test', f=contrast))
    i = cam.num('first_cube') + 1
    cam.choose_lut(i)
    c = (np.moveaxis(contrast(np.stack(np.meshgrid(*[np.linspace(0, 1, 17)] * 3, indexing='ij'), -1).reshape(-1, 3)[:, ::-1])
                     .reshape(17, 17, 17, 3), 0, 0), np.zeros(3), np.ones(3))
    check(table(cam), six(fit.target(c, 'std')(fit.GRID)), 0.30, 1.0, 'V-Log LUT on Standard')
    cam.u.mem_write(STYLE, b'\x0e')
    cam.run(2500)
    check(table(cam), six(fit.target(c, 'raw')(fit.GRID)), 0.30, 0.8, 'V-Log LUT on native V-Log L')


def plain_first():
    """The built-in table that turns the camera's V-Log L picture into an ordinary one."""
    import vlog_tables
    return vlog_tables.plain_picture().astype(int)


def test_films_and_ordinary_luts_on_native_vlog(target):
    """The camera on its own V-Log L style: a film, a LUT of the pack and both still look as on Standard. Nothing but
    the tone tuner leaves the flat picture alone."""
    cam, plain = boot(target), plain_first()
    cam.set('film_wb_on', 0)
    seen = [v[:-fit.UNIFORM] for v in fit.photo_points(True)]
    ordinary = fit.make_pre_transform('709_vlog')
    given = fit.rgb2ycc(ordinary(np.clip(fit.ycc2rgb(seen[0]), 0, 1)))
    for what, cfg in (('a film', dict(look=lut_film(cam), lut=0)), ('a LUT', dict(look=0, lut=40)), ('both', dict(look=lut_film(cam), lut=40, look_strength=70))):
        cam.u.mem_write(STYLE, b'\0')
        cam.run(2500)
        std = apply(cam, look_strength=cfg.pop('look_strength', 100), **cfg)
        cam.u.mem_write(STYLE, b'\x0e')
        cam.run(2500)
        got = table(cam)
        check(got, fit.to6(fit.hardware(std.astype(float), fit.code(plain.astype(float)))), 0.6, 6, what)
        assert abs(got[GREY[1], 0] - std[GREY[0], 0]) <= 1, 'black is black'
        f = lambda p: fit.hardware(std.astype(float), given) if len(p) == len(given) else None
        off = fit.error(got.astype(np.uint8), f, *seen)
        raw = fit.error(std.astype(np.uint8), f, *seen)
        assert off < 9 and off < raw / 2.2, f'{what}: {off:.1f} from the picture on Standard, {raw:.1f} without the step'
        print(f'    {what}: dE {off:.1f}, was {raw:.1f}')
    flat = apply(cam, look=0, lut=0, t_contrast=20)
    cam.u.mem_write(STYLE, b'\0')
    cam.run(2500)
    assert (table(cam) == flat).all(), 'the tone tuner alone does not touch the style'


def test_a_lut_with_a_table_of_its_own_for_vlog(target):
    """Alone it uses that table; with a film, a white balance or less strength the picture is made an ordinary one first."""
    from make_luts import VLOG, pack
    wash = lambda y: bytes(v for p in fit.GRID for v in (y, 30, 34))
    cam = boot(target, {'A:\\MYLUTS.BIN': pack([dict(group='G', name='N', flags=VLOG, tables=[wash(20), wash(44)])])})
    cam.choose_lut(cam.num('first_my') + 1)
    assert (table(cam)[:, 0] == 20).all()
    cam.u.mem_write(STYLE, b'\x0e')
    cam.run(2500)
    assert (table(cam)[:, 0] == 44).all(), 'its own'
    for name, val, back in (('wb_shift_ab', 4, 0), ('ui_lut_strength', 99, 100)):
        cam.set(name, val)
        cam.call('feat_apply_engine')
        cam.run(300)
        assert abs(table(cam)[GREY, 0] - 20).max() <= 1, name
        cam.set(name, back)
        cam.call('feat_apply_engine')
        cam.run(300)
        assert (table(cam)[:, 0] == 44).all(), name
    cam.u.mem_write(STYLE, b'\0')
    cam.run(2500)
    assert (table(cam)[:, 0] == 20).all()


def test_grey_stays_grey_and_gets_brighter(target):
    cam = boot(target)
    for cfg in (dict(t_contrast=30), dict(t_contrast=-30), dict(t_shadows=40, t_highlights=-40), dict(look_sat=40),
                dict(cm_s0=60, cm_h0=20)):
        off = dict(t_contrast=0, t_shadows=0, t_highlights=0, look_sat=0, cm_s0=0, cm_h0=0)
        got = apply(cam, **{**off, **cfg})[GREY]
        assert (got[:, 1:] == 32).all() and (np.diff(got[:, 0]) > 0).all(), (cfg, got.tolist())


def test_white_balance_keeps_white_white(target):
    cam = boot(target)
    cam.set('wb_shift_ab', 8)
    got = apply(cam)[GREY]
    assert got[4, 2] > 32 > got[4, 1] and got[8, 0] >= 61, got.tolist()


def test_curve_films_keep_neutral_and_mono_has_no_colour(target):
    cam = boot(target)
    for look in range(1, cam.call('look_count') + 1):
        if cam.call('feat_film_is_lut', look):
            continue
        got = apply(cam, look=look, look_strength=100)
        assert (got[GREY][:, 1:] == 32).all() and (np.diff(got[GREY][:, 0]) >= 0).all(), (look, got[GREY].tolist())
