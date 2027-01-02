"""A virtual DC-G100D: runs the real G100DLDR.BIN in Unicorn.

Everything NOVA itself does (task loop, key hook, menu, settings file, LUT bake, drawing) is the ARM binary.
Only the camera firmware is replaced: file system, task delay, stock font, cache and display calls.
"""
import os
import re
import struct
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_UNMAPPED, UC_MODE_THUMB, Uc, UcError
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_A7)

HERE = Path(__file__).resolve().parent
ARM = Path(os.environ.get('NOVA_BUILD', HERE.parent / 's9_bridge/arm'))
DIST = HERE.parents[2] / 'dist/gate-1.3'
PACK, SKIN = DIST / 'NOVALUTS.BIN', DIST / 'GATESKIN.BIN'
GCC = next((HERE.parents[3] / '.toolchain').glob('gcc-arm-*/*/bin'), None)
FONT = 'C:/Windows/Fonts/msyh.ttc'
REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
APP, FB, MGR, STOP, THUNK, HOST = 0x5380000, 0xA000000, 0xA800000, 0xB000000, 0xB000100, 0xB001000
SURFACE = 0xB002000
IRQ_STACK, TASK_STACK = 0xB03FFF0, 0xB07FFF0
SHOOTING, RECORDING, BATTERY = 0x6A41D8C, 0x6AF63F0, 0x4AA9216
STYLE, STYLE_BASE = 0x865F434, 0x865F43E

UP, DOWN, LEFT, RIGHT, SET, PLAY, DISP, FN2, FN1 = 4, 8, 1, 2, 0x10, 0x20, 0x40, 0x80, 0x80000
HALF, FULL, DIAL_L, DIAL_R = 0x100, 0x200, 0x4000000, 0x8000000
PRESS, REPEAT, RELEASE, CLICK = range(4)

FIRMWARE = {0x4E64968: 'fs_open', 0x4E64B26: 'fs_read', 0x4E64B64: 'fs_write', 0x4E64B18: 'fs_close',
            0x4E64BA0: 'fs_seek', 0x4D4DCE4: 'fs_get_volume', 0x4D4D88C: 'fs_find', 0x4D4DA06: 'fs_find_close',
            0x4F24050: 'cache', 0x4F24164: 'cache', 0x4F24278: 'cache', 0x4D7A588: 'memcpy', 0x4D7A680: 'irq_lock',
            0x4D7A68C: 'irq_restore', 0x4D7A7E4: 'dly_tsk', 0x4BA4DC8: 'acre_tsk', 0x4BA50B4: 'cre_tsk', 0x4C023DC: 'vis', 0x4C02980: 'vis',
            0x4C02416: 'vis', 0x4E1DCC0: 'ui_send', 0x5417E36: 'font', 0x54F3252: 'swap', 0x4C37A8A: 'vis'}
SITES = {0x4C7239A: (0xF7FF, 0xFAD7), 0x4D22D1A: (0xF7FD, 0xFEE5), 0x4C02520: (0xF196, 0xFEFB),
         0x4E8C636: (0xF7FF, 0xFD65), 0x4E8CCD0: (0xF7FF, 0xFA18), 0x4E8C5F4: (0xF7E4, 0xFD92),
         0x54BEB94: (0xF034, 0xFB5D), 0x4C37C28: (0xF7FF, 0xFF2F),
         0x4D80224: (0xF7FF, 0xFED7), 0x4D8091C: (0xF7FF, 0xFB5B), 0x4DBD87E: (0xF092, 0xFDAF),
         0x4C10B76: (0xF150, 0xFA02), 0x4C58776: (0xF7FF, 0xF935), 0x4C59702: (0xF7FE, 0xF96F),
         0x4C59A8C: (0xF7FD, 0xFFAA), 0x4DE5090: (0xF7FF, 0xFECD), 0x4DE5222: (0xF7FF, 0xFE04),
         0x4DE53CA: (0xF7FF, 0xFD30),
         0x54C50DC: (0xB570, 0x4602), 0x4D16768: (0xB570, 0x0004), 0x4D16736: (0xB570, 0x0004),
         0x4D1B50A: (0xB570, 0xF7F2), 0x4D708F0: (0x2200, 0xEA40), 0x4D70910: (0x460A, 0x4601),
         0x583CBE2: (0xF600, 0xDE02), 0x5835EC6: (0xF449, 0xDA0C), 0x5834C3A: (0xF44A, 0xDB52), 0x5835434: (0xF449, 0xDF55),
         0x4C63B02: (0xB570, 0x460C),
         0x5417E36: (0xE92D, 0x4FFF), 0x4E1DCC0: (0xE92D, 0x4FFF), 0x4C37A8A: (0xB5F0, 0x2500)}




def config_layout():
    """Offsets of the fields of `config` in feat.h: plain ints only."""
    text = (HERE.parents[2] / 'core/developer/src/feat.h').read_text(encoding='utf8')
    body = re.search(r'typedef struct \{([^}]*)\} config;', re.sub(r'/\*.*?\*/', '', text, flags=re.S)).group(1)
    names = [n.strip() for decl in body.split(';') if decl.strip() for n in decl.strip().removeprefix('int ').split(',')]
    assert all(re.fullmatch(r'\w+', n) for n in names), names
    return {n: 4 * i for i, n in enumerate(names)}


CFG = config_layout()


class Camera:
    def __init__(self, target='standard', files=None, binary=None):
        out = ARM / target
        nm = subprocess.check_output([str(GCC / 'arm-none-eabi-nm'), '-n', str(out / 'layout.elf')], text=True)
        self.sym = {r[2]: int(r[0], 16) for line in nm.splitlines() if len(r := line.split()) == 3}
        self.files = {k.upper(): v for k, v in (files or {}).items()}
        self.opened, self.writes, self.clock, self.until = [], [], 0, 0
        self.handles, self.fonts, self.glyphs, self.unknown = {}, {}, {}, {}
        self.reads = self.down = 0
        u = self.u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
        u.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A7)
        u.mem_map(0x4000000, 0x6000000)
        u.mem_map(FB, 0x1000000)
        u.mem_map(STOP, 0x100000)
        for addr, hw in SITES.items():
            u.mem_write(addr, struct.pack('<2H', *hw))
        u.mem_write(APP, (out / 'G100DLDR.BIN').read_bytes())
        self.put(0x84752D4, 1), self.put(0x519FCB0, 1)
        self.put(0x84753F4, 0)
        self.put(0x6A4C51C, 236)
        self.put(0x6A41D94, 0)
        self.put(0x8623328 + 0x2C, MGR)
        u.mem_write(MGR + 0xE, struct.pack('<H', 1))
        self.put(MGR + 0x10, FB), self.put(MGR + 0x14, FB + 0x400000)
        self.put(SHOOTING, 1)
        u.mem_write(0x4AA9216, struct.pack('<H', 2))
        u.mem_write(0x6A537E7, bytes([26, 12, 27, 14, 5, 0]))
        # push {r4,lr}; mov r0,r1; blx r2; movs r0,#0; pop {r4,pc}
        u.mem_write(THUNK, struct.pack('<5H', 0xB510, 0x4608, 0x4790, 0x2000, 0xBD10))
        u.hook_add(UC_HOOK_CODE, self._firmware, None, 0x4A80000, 0x533FFFF)
        u.hook_add(UC_HOOK_CODE, self._firmware, None, 0x53F0000, 0x5FFFFFF)
        u.hook_add(UC_HOOK_MEM_UNMAPPED, self._fault)
        self.task = None

    # ---- memory ----
    def put(self, addr, *vals):
        self.u.mem_write(addr, struct.pack(f'<{len(vals)}I', *(v & 0xFFFFFFFF for v in vals)))

    def num(self, name, off=0):
        addr = name if isinstance(name, int) else self.sym[name]
        return struct.unpack('<i', self.u.mem_read(addr + off, 4))[0]

    def set(self, name, val, off=0):
        self.put(self.sym[name] + off, val)

    def cfg(self, name, val=None):
        if val is None:
            return self.num('cfg', CFG[name])
        self.set('cfg', val, CFG[name])

    def choose_lut(self, number):
        """As the menu of the S9 edition or the panel of the Gate edition does it; 0 = none."""
        if 'feat_lut_select' in self.sym:
            return self.call('feat_lut_select', number)
        return self.call('feat_state_set', self.cfg('look'), 0, number)

    def raw(self, name, n, off=0):
        addr = name if isinstance(name, int) else self.sym[name]
        return bytes(self.u.mem_read(addr + off, n))

    def string(self, addr, n=128):
        return bytes(self.u.mem_read(addr, n)).split(b'\0')[0].decode('utf8', 'replace')

    # ---- firmware side ----
    def _fault(self, u, access, addr, size, value, _):
        print(f'unmapped {addr:#x} from {u.reg_read(UC_ARM_REG_PC):#x} lr {u.reg_read(UC_ARM_REG_LR):#x}')
        return False

    def _return(self, val=0):
        self.u.reg_write(UC_ARM_REG_R0, val & 0xFFFFFFFF)
        self.u.reg_write(UC_ARM_REG_PC, self.u.reg_read(UC_ARM_REG_LR))

    def _stack(self, i):
        return self.num(self.u.reg_read(UC_ARM_REG_SP) + 4 * i)

    def _firmware(self, u, addr, size, _):
        name = FIRMWARE.get(addr)
        if name is None:
            self.unknown[addr] = self.unknown.get(addr, 0) + 1
            return self._return()
        a, b, c, d = (u.reg_read(r) for r in REGS)
        if name == 'dly_tsk':
            self.clock += a
            self._return()
            if self.clock >= self.until:
                u.emu_stop()
            return
        jump = None
        if name == 'ui_send':
            jump = self._ui_send(a, b, c, d)
        else:
            self._return(getattr(self, '_' + name, lambda *x: 0)(a, b, c, d) or 0)
        if jump:
            u.reg_write(UC_ARM_REG_PC, jump)

    def _acre_tsk(self, a, *_):
        self.entry = self.num(a + 8) & 0xFFFFFFFF
        return 7

    def _cre_tsk(self, tid, desc, *_):
        self.entry = self.num(desc + 8) & 0xFFFFFFFF
        self.tid = tid
        return 0

    def _memcpy(self, a, b, c, _):
        self.u.mem_write(a, bytes(self.u.mem_read(b, c)))
        return a

    def _fs_open(self, f, path, mode, access):
        name = self.string(path).upper()
        self.opened.append((name, mode))
        if mode == 1:
            self.files[name] = b''
            self.writes.append(name)
        elif name not in self.files:
            return -2
        self.handles[f] = [name, 0]
        return 0

    def _fs_read(self, f, buf, n, _):
        h = self.handles[f]
        part = self.files[h[0]][h[1]:h[1] + n]
        self.reads += len(part)
        if part:
            self.u.mem_write(buf, part)
        h[1] += len(part)
        return len(part)

    def _fs_write(self, f, buf, n, _):
        h = self.handles[f]
        self.files[h[0]] += bytes(self.u.mem_read(buf, n))
        return n

    def _fs_close(self, f, *_):
        self.handles.pop(f, None)

    def _fs_seek(self, f, pad, lo, hi):
        h, whence = self.handles[f], self._stack(0)
        h[1] = (0, h[1], len(self.files[h[0]]))[whence] + lo
        self.u.reg_write(UC_ARM_REG_R1, 0)
        return h[1]

    def _fs_get_volume(self, a, b, *_):
        self.put(b, 1)

    def _fs_find(self, vol, spec, h, buf):
        found = self._stack(0)
        pat = self.string(self.num(spec))
        limit = struct.unpack('<H', self.u.mem_read(spec + 6, 2))[0]
        if not buf:
            names = []
        elif pat.upper().startswith('\\LUTS\\'):
            names = [k.rsplit('\\', 1)[1] for k in self.files if k.upper().startswith('A:\\LUTS\\')]
        else:
            names = [k.rsplit('\\', 1)[1] for k in self.files if k.upper().startswith('A:\\') and '\\' not in k[3:]]
        for i, n in enumerate(names[:limit]):
            self.u.mem_write(buf + 128 * i, n.encode().ljust(128, b'\0'))
        self.put(found, len(names[:limit]))

    def _swap(self, surf, idxp, *_):
        self.put(idxp, 1 - self.front)

    def _ui_send(self, *_):
        """Deliver the message to NOVA's hook, as the camera's UI task does."""
        u = self.u
        a = [u.reg_read(r) for r in REGS] + [self._stack(i) & 0xFFFFFFFF for i in range(4)]
        self.put(HOST, a[1], a[2], a[4], 0, a[3], a[5], a[6], 0)
        u.reg_write(UC_ARM_REG_R1, HOST)
        u.reg_write(UC_ARM_REG_R2, self.sym['gd_ui_msg_hook'] | 1)
        return THUNK | 1

    def _font(self, style, text, out, w):
        px, size = self.u.mem_read(style, 2)
        cp = struct.unpack('<H', self.u.mem_read(text, 2))[0]
        key = (px, size, cp)
        if key not in self.glyphs:
            font = self.fonts.setdefault(px, ImageFont.truetype(FONT, px))
            im = Image.new('L', (40, 40))
            ImageDraw.Draw(im).text((0, size * 0.86), chr(cp), font=font, fill=255, anchor='ls')
            self.glyphs[key] = (np.asarray(im) >> 4).astype(np.uint8).tobytes()
        self.u.mem_write(out, self.glyphs[key])

    # ---- running ----
    def call(self, name, *args, count=0):
        """Run one function to its end on its own stack (as another camera task would)."""
        u, saved = self.u, self.u.context_save()
        for reg, val in zip(REGS, args):
            u.reg_write(reg, val & 0xFFFFFFFF)
        u.reg_write(UC_ARM_REG_SP, IRQ_STACK)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        until, self.until = self.until, 1 << 60
        self._emulate(self.sym[name] | 1, STOP)
        ret = u.reg_read(UC_ARM_REG_R0)
        self.until = until
        u.context_restore(saved)
        return ret

    def _emulate(self, pc, end):
        u = self.u
        try:
            u.emu_start(pc, end)
        except UcError as err:
            pc, lr = u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_LR)
            raise RuntimeError(f'{err} at {self.where(pc)} from {self.where(lr)}') from err

    def where(self, pc):
        near = max((a, n) for n, a in self.sym.items() if a <= pc)
        return f'{pc:#x} ({near[1]}+{pc - near[0]:#x})'

    def boot(self, ms=3000):
        tid = self.call('g100d_main', 1)
        assert tid in (7, 236), tid
        u = self.u
        u.reg_write(UC_ARM_REG_R0, 0)
        u.reg_write(UC_ARM_REG_SP, TASK_STACK)
        u.reg_write(UC_ARM_REG_LR, STOP | 1)
        self.pc = self.entry | 1
        self.task = True
        self.run(ms)
        return self

    def run(self, ms):
        self.until = self.clock + ms
        while self.clock < self.until:
            self._emulate(self.pc, STOP)
            self.pc = self.u.reg_read(UC_ARM_REG_PC) | 1
            assert self.pc != STOP | 1, 'the NOVA task ended'
        return self

    # ---- user input: one packet per change, {held, pressed, repeating, released}, as the camera builds them ----
    def packet(self, bits, kind, front=False):
        w = [0] * 12
        g = 4 if front else 0
        if not front:
            self.down = self.down & ~bits if kind == RELEASE else self.down | bits
        w[0] = self.down
        w[g] = 0 if kind == RELEASE else w[g] | bits
        if kind == RELEASE and not front:
            w[0] = self.down
        w[g + {PRESS: 1, REPEAT: 2, RELEASE: 3, CLICK: 1}[kind]] = bits
        if kind == CLICK and not front:
            self.down &= ~bits
        self.put(HOST + 0x100, *w)
        self.call('key_scan_pre', HOST + 0x100)
        return struct.unpack('<12I', self.u.mem_read(HOST + 0x100, 48))

    def tap(self, bits, ms=60, gap=60):
        a = self.packet(bits, PRESS)
        self.run(ms)
        b = self.packet(bits, RELEASE)
        self.run(gap)
        return a, b

    def hold(self, bits, ms=700, every=0):
        got = [self.packet(bits, PRESS)]
        if not every:
            self.run(ms)
        for _ in range(ms // every if every else 0):
            self.run(every)
            got.append(self.packet(bits, REPEAT))
        got.append(self.packet(bits, RELEASE))
        self.run(80)
        return got

    def dial(self, step, n=1, front=False, gap=40):
        bits = ((1 if step < 0 else 2) if front else (DIAL_L if step < 0 else DIAL_R))
        for _ in range(n):
            self.packet(bits, CLICK, front)
            self.run(gap)

    def touch(self, x, y, state):
        self.u.mem_write(HOST + 0x200, struct.pack('<5H', x * 8 // 9, y, 0, 0, state))
        self.call('touch_dispatch_pre', HOST + 0x200)

    def press(self, x, y, ms=60, gap=60):
        self.touch(x, y, 1)
        self.run(ms)
        self.touch(x, y, 2)
        self.run(gap)

    def swipe(self, x0, y0, x1, y1, steps=6, ms=25):
        self.touch(x0, y0, 1)
        for i in range(1, steps + 1):
            self.run(ms)
            self.touch(x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps, 3)
        self.run(ms)
        self.touch(x1, y1, 2)
        self.run(60)

    # ---- the camera's own display ----
    @property
    def front(self):
        """Index of the buffer on the LCD: 1 = the first one."""
        return struct.unpack('<H', self.u.mem_read(MGR + 0xE, 2))[0]

    def buffer(self, on_lcd=True):
        return FB if self.front == on_lcd else FB + 0x400000

    def flip(self):
        self.u.mem_write(MGR + 0xE, struct.pack('<H', 1 - self.front))

    def pixels(self, on_lcd=True):
        return np.frombuffer(self.raw(self.buffer(on_lcd), 640 * 4096), np.uint32).reshape(640, 1024)[:, :960]

    def stock_frame(self, picture):
        """The camera draws its whole display (640 x 960 layer words) into the back buffer and swaps."""
        layer = np.zeros((640, 1024), np.uint32)
        layer[:, :960] = picture
        self.u.mem_write(self.buffer(False), layer.tobytes())
        self.put(MGR + 4, SURFACE)
        idx = HOST + 0x300
        self.put(idx, 1 - self.front)
        if not self.call('disp_swap_should_freeze', SURFACE, idx):
            self.flip()

    # ---- results ----
    def screen(self, scene=None):
        """The LCD: the UI layer over a picture."""
        px = self.pixels()
        rgba = np.stack([px >> 24, px >> 16 & 255, px >> 8 & 255, px & 255], -1).astype(np.uint8)
        back = (scene or Image.new('RGB', (960, 640), (96, 104, 112))).convert('RGB').resize((960, 640))
        a = rgba[..., 3:].astype(float) / 255
        return Image.fromarray((rgba[..., :3] * a + np.asarray(back) * (1 - a)).round().astype(np.uint8))

    def config(self):
        text = self.files.get('A:\\NOVA.CFG', b'').decode('utf8')
        return dict(re.findall(r'^([\w.]+)=(.*)$', text, re.M))
