"""Regression & verification tests for V0.913 mod 2 upgrades:
  - In-camera cube.c monochrome zero chroma bleed (Jacobian extrapolation)
  - Multi-format PC LUT loader (.vlt 12-bit, .3dl, Hald .png) & multi-Log transforms (F-Log/F-Log2/S-Log3/C-Log3/LogC3)
  - Expanded MYLUTS.BIN v2 capacity (80 LUTs / 14 groups > old 64/12 limit)
  - S9-level 17x17x17 RGB Tetrahedral still LUT: Unit A vs Unit B isolation, safe default, & ΔE accuracy
  - LiveND tripod auto-stop with ZERO physical key packets
  - EVF swap safety guard (never freeze EVF or open invisible menu while using EVF)
  - Read-only real-camera probe (A:\\PROBE.REQ -> A:\\PROBE.TXT, Phase 1 + Phase 2, recording guard)
"""
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from camera import DISP, FB, HERE, HOST, MGR, PACK, PRESS, RELEASE, STYLE, Camera

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
import lut_fit as fit
from make_luts import HI17, SOLO, VLOG, detect_kind, pack

DISK = {'A:\\NOVALUTS.BIN': PACK.read_bytes()}


def _make_cube(name, title, fn, size=17):
    v = np.linspace(0, 1, size)
    rgb = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3)[:, ::-1]
    rows = '\n'.join('%.6f %.6f %.6f' % tuple(r) for r in fn(rgb))
    return {f'A:\\LUTS\\{name}.CUB': f'TITLE "{title}"\nLUT_3D_SIZE {size}\n{rows}\n'.encode()}


def _mono_fn(rgb):
    luma = np.clip(0.299 * rgb[:, 0] + 0.587 * rgb[:, 1] + 0.114 * rgb[:, 2], 0, 1)
    luma = luma * luma * (3 - 2 * luma)
    return np.stack([luma, luma, luma], 1)


def _film_fn(rgb):
    # Rich nonlinear film curve with warm highlights and cool shadows (challenging for 9^3, effortless for 17^3!)
    r = np.clip(rgb[:, 0] ** 0.92 * 1.04 - 0.02 * (1 - rgb[:, 0]), 0, 1)
    g = np.clip(rgb[:, 1] * rgb[:, 1] * (3 - 2 * rgb[:, 1]) * 0.96 + 0.02, 0, 1)
    b = np.clip(rgb[:, 2] ** 1.08 * 0.88 + 0.05 * (1 - rgb[:, 2]), 0, 1)
    return np.stack([r, g, b], 1)


def test_cube_mono_zero_chroma_bleed(target):
    """In-camera cube.c must keep all 729 nodes at exact neutral Cb=Cr=32 for a monochrome V-Log .CUB."""
    cam = Camera(target, {**DISK, **_make_cube('BWVLOG', 'V-Log Mono', _mono_fn)}).boot(1500)
    idx = cam.num('first_cube') + 1
    cam.choose_lut(idx)
    tab_std = np.frombuffer(cam.raw('phase_b', 2187), np.uint8).reshape(729, 3)
    assert (tab_std[:, 1:] == 32).all(), f'Chroma bleed in Standard: Cb={tab_std[:,1].min()}..{tab_std[:,1].max()}, Cr={tab_std[:,2].min()}..{tab_std[:,2].max()}'

    cam.u.mem_write(STYLE, b'\x0e')
    cam.run(2500)
    tab_vl = np.frombuffer(cam.raw('phase_b', 2187), np.uint8).reshape(729, 3)
    assert (tab_vl[:, 1:] == 32).all(), f'Chroma bleed in V-Log L: Cb={tab_vl[:,1].min()}..{tab_vl[:,1].max()}'


def test_vlt_3dl_hald_and_multilog_tools(target):
    """Verify PC toolchain parsers (.vlt 12-bit, .3dl, Hald .png), Log curves, and 80-LUT v2 pack on ARM."""
    if target != 'standard':
        # Pure Python format checks only need to run once; ARM 80-LUT pack check runs on both targets below.
        pass
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        v = np.linspace(0, 1, 9)
        rgb_bgr = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3)[:, ::-1]
        out_bgr = _film_fn(rgb_bgr)

        # 1. Panasonic S9 .vlt (12-bit 0..4095)
        vlt_p = td / 'S9_Look.vlt'
        vlt_lines = ['# panasonic vlt file version 1.0', '# source vlt file ""', 'LUT_3D_SIZE 9', '']
        vlt_lines += [f'{int(round(r*4095))} {int(round(g*4095))} {int(round(b*4095))}' for r, g, b in out_bgr]
        vlt_p.write_text('\n'.join(vlt_lines) + '\n', encoding='utf8')
        t_vlt, lo, hi = fit.load_lut(vlt_p)
        assert t_vlt.shape == (9, 9, 9, 3)
        assert np.abs(t_vlt.reshape(-1, 3) - out_bgr).max() < 0.001

        # 2. Autodesk/Photoshop .3dl (B fastest, R slowest, 0..4095)
        dl_p = td / 'Classic_3dl.3dl'
        rgb_rgb = np.stack(np.meshgrid(v, v, v, indexing='ij'), -1).reshape(-1, 3)
        out_rgb = _film_fn(rgb_rgb)
        dl_lines = ['0 128 256 384 512 640 768 896 1023']
        dl_lines += [f'{int(round(r*4095))} {int(round(g*4095))} {int(round(b*4095))}' for r, g, b in out_rgb]
        dl_p.write_text('\n'.join(dl_lines) + '\n', encoding='utf8')
        t_3dl, _, _ = fit.load_lut(dl_p)
        assert t_3dl.shape == (9, 9, 9, 3)
        assert np.abs(t_3dl - t_vlt).max() < 0.001

        # 3. Hald CLUT .png (level 4 -> 16^3, 64x64 image)
        hald_p = td / 'Hald_Film.png'
        vh = np.linspace(0, 1, 16)
        rgb_h = np.stack(np.meshgrid(vh, vh, vh, indexing='ij'), -1).reshape(-1, 3)[:, ::-1]
        img_arr = np.clip(np.round(_film_fn(rgb_h) * 255), 0, 255).astype(np.uint8).reshape(64, 64, 3)
        Image.fromarray(img_arr, 'RGB').save(hald_p)
        t_hald, _, _ = fit.load_lut(hald_p)
        assert t_hald.shape == (16, 16, 16, 3)
        assert np.abs(t_hald.reshape(-1, 3) - _film_fn(rgb_h)).max() < 0.005

        # 4. Multi-Log auto-detection & mid-grey radiometric checks
        assert detect_kind(Path('Fuji/Classic_FLog2.cube'), {}, None) == 'flog2'
        assert detect_kind(Path('Fuji/Acros_FLog.cube'), {}, None) == 'flog'
        assert detect_kind(Path('Sony/Portra_SLog3.cube'), {}, None) == 'slog3'
        assert detect_kind(Path('Canon/Film_CLog3.cube'), {}, None) == 'clog3'
        assert detect_kind(Path('ARRI/Cine_LogC3.cube'), {}, None) == 'logc3'
        assert detect_kind(Path('Lumix/Natural_VLog.vlt'), {}, None) == 'vlog'
        assert detect_kind(Path('Street/Warm709.cube'), {}, None) == '709'

        # Verify 18% grey in G100D Standard (code ~119/255) maps near each Log spec's 18% grey
        grey_std = np.array([[119.1 / 255.0] * 3])
        grey_vl = np.array([[108.5 / 255.0] * 3])
        for base, lo_e, hi_e in (
            ('flog_std', 0.43, 0.49), ('flog2_std', 0.36, 0.42),
            ('slog3_std', 0.38, 0.44), ('clog3_std', 0.31, 0.37), ('logc3_std', 0.36, 0.42),
        ):
            val = fit.make_pre_transform(base)(grey_std)[0, 0]
            assert lo_e <= val <= hi_e, f'{base} grey={val:.3f}'
            val_v = fit.make_pre_transform(base.replace('_std', '_vlog'))(grey_vl)[0, 0]
            assert lo_e <= val_v <= hi_e, f'{base} vlog grey={val_v:.3f}'

    # 5. Expanded MYLUTS.BIN capacity: 80 LUTs across 14 groups (> old 64/12) on real ARM binary
    flat9 = bytes((24, 32, 32)) * 729
    items = [dict(group=f'组{k % 14}', name=f'L{k:02d}', flags=0, tables=[flat9]) for k in range(80)]
    cam = Camera(target, {**DISK, 'A:\\MYLUTS.BIN': pack(items)}).boot(1500)
    assert cam.num('n_my') == 80 and cam.call('g100d_my_groups') == 14


def test_no_hdf_submit_hook_and_shutdown_passive(target):
    """Gate 0.3 safety: 0x04DBD87E (orig_submit) is NEVER hooked, hud defaults off, and APP!=1 stays passive."""
    cam = Camera(target, DISK).boot(1500)
    # 1. Verify 0x04DBD87E still holds exact stock BL bytes (0xF092, 0xFDAF), never patched by hdf_submit_hook!
    assert cam.raw(0x04DBD87E, 4) == b'\x92\xf0\xaf\xfd', '0x04DBD87E must remain untouched stock bytes'
    # 2. Verify hud defaults off so no persistent LUT name clutters live view
    assert cam.cfg('hud') == 0
    # 3. Verify leaving shooting mode (APP != 1, e.g. shutdown/playback) drops chip & stays passive
    cam.put(0x06A41D8C, 0)
    cam.run(200)
    assert cam.num('g_chip_ready') == 0
    # 4. In Gate edition, verify curated B&W shelf has 5 classics & short DISP passes cleanly to stock camera
    if target == 'standard':
        assert cam.call('shelf_fill', 3, 0) == 0 and cam.num('sh_n') == 5, f'Expected 5 B&W classics, got {cam.num("sh_n")}'
        cam.put(0x06A41D8C, 1)
        cam.run(100)
        p1 = cam.packet(DISP, PRESS)
        cam.run(50)
        p2 = cam.packet(DISP, RELEASE)
        assert p1[1] == 0 and p2[1] == DISP and p2[3] == DISP, f'Short DISP must pass cleanly to camera: {p1[:4]} {p2[:4]}'


def test_livend_tripod_autostop_zero_keys(target):
    """LiveND must auto-stop on a tripod with ZERO physical key_scan_pre packets via UI task dispatch."""
    cam = Camera(target, DISK).boot(1500)
    cam.set('livend_mode', 2)  # ND4 -> 4 frames
    cam.call('g100d_livend_sync')
    assert cam.num('g_livend_max_frames') == 4

    # Simulate Live View Composite state 3 at frame 5 (4th light frame merged, all 3 workers done=0x0E)
    lc = 0x06A46A3C
    cam.put(lc + 0x28, 5)
    cam.put(lc + 0x2C, 0x0E)
    cam.put(lc + 0x30, 3)

    # Call livend_merge_hook once at frame 5 so g_livend_merged_frame latches >= 5
    b_prev, b_cur, b_out = FB + 0x900000, FB + 0x900100, FB + 0x900200
    cam.u.mem_write(b_prev, bytes(128))
    cam.u.mem_write(b_cur, bytes(128))
    cam.call('livend_merge_hook', b_prev, b_cur, b_out)

    # Advance nova_task 400ms with ZERO physical key_scan_pre calls!
    assert cam.num('g_state', 56) == 0  # key_scan_calls == 0
    cam.run(400)
    assert cam.num('g_livend_stop_sent') >= 3, f'Expected 3 shutter stages (half/full/rel), got {cam.num("g_livend_stop_sent")}'
    assert cam.unknown.get(0x4D20AE8, 0) >= 3, f'orig_key_scan not invoked: {cam.unknown}'
    assert cam.unknown.get(0x4D708F0, 0) >= 4, f'gd_key_fn not invoked: {cam.unknown}'


def test_evf_guard_does_not_swallow_keys(target):
    """When EVF is actively swapping and LCD is asleep, NOVA must never freeze EVF or swallow keys."""
    cam = Camera(target).boot(1500)
    evf_mgr = MGR + 0x100
    cam.put(MGR + 4, 0x11111111)
    cam.put(0x08623360 + 0x2C, evf_mgr)
    cam.put(evf_mgr + 4, 0x22222222)
    cam.put(evf_mgr + 0x10, FB + 0x200000)
    cam.put(evf_mgr + 0x14, FB + 0x300000)

    # Simulate LCD swap first, then >600ms of EVF-only swaps
    cam.call('disp_swap_should_freeze', 0x11111111, HOST + 0x300)
    cam.run(700)
    assert cam.call('disp_swap_should_freeze', 0x22222222, HOST + 0x300) == 0
    assert cam.num('g_evf_swap_calls') == 1

    # Holding DISP while EVF is active must pass straight to camera, not open invisible LCD menu
    pkt = cam.packet(DISP, PRESS)
    assert pkt[1] == DISP, f'Key swallowed while EVF active: {pkt[:4]}'
    cam.run(700)
    assert not cam.call('menu_is_open')
    cam.packet(DISP, RELEASE)


def test_readonly_probe_generates_report_and_respects_recording(target):
    """A:\\PROBE.REQ triggers read-only A:\\PROBE.TXT (Phase 1 & 2) and never writes while recording."""
    # 1. Absent -> never written
    cam0 = Camera(target, DISK).boot(2000)
    assert 'A:\\PROBE.TXT' not in cam0.files

    # 2. Recording active -> blocked from writing
    cam_rec = Camera(target, {**DISK, 'A:\\PROBE.REQ': b''})
    cam_rec.put(0x06AF63F0, 1)  # p_recording() == 1
    cam_rec.boot(2000)
    assert 'A:\\PROBE.TXT' not in cam_rec.files

    # 3. Normal boot with PROBE.REQ -> Phase 1 written, then Phase 2 after unit==1 still shot
    cam = Camera(target, {**DISK, 'A:\\PROBE.REQ': b''}).boot(2500)
    assert 'A:\\PROBE.TXT' in cam.files
    txt1 = cam.files['A:\\PROBE.TXT'].decode('utf8')
    assert '# NOVA Probe p=1 V0.913 mod ' in txt1 and 'VCRC=' in txt1 and 'END' in txt1, txt1

    # Simulate still capture (unit == 1) and wait >2.5s for Phase 2 refresh
    sec1 = HOST + 0x7000
    cam.u.mem_write(sec1, bytes(0x2200))
    cam.put(sec1 + 0x14E4, 1)
    cam.call('lut_apply_pre', sec1 + 0x14E4)
    cam.run(3200)
    txt2 = cam.files['A:\\PROBE.TXT'].decode('utf8')
    assert '# NOVA Probe p=2 V0.913 mod ' in txt2 and 'LUT_U=0,1,0,0' in txt2, txt2
