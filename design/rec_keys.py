"""Print which recording key each movie quality id selects.

Reads a plain G100 V1.3 program image (pass its path as argv[1]) and changes nothing.
Addresses are G100D V1.5: the two code sites used by Open Gate (0x04E3344A, 0x04E334A8) fix the
offset, everything else in the code window is inferred from it. Needs capstone.
"""
import struct, sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB

d = open(sys.argv[1] if len(sys.argv) > 1 else 'program.bin', 'rb').read()
hits = [o for o in range(0, len(d) - 0x60, 2) if d[o:o+2] == b'\x79\x20' and d[o+0x5E:o+0x60] == b'\x78\x20']
assert len(hits) == 1, hits
CODE = 0x04E3344A - hits[0]                       # file offset -> G100D code address
KEYS = 0x050357BC - 0x04A80000 + 0x1A89C          # key table, 0x3C per record
FPS = {(0, 7): '23.98p', (5, 7): '24.00p', (1, 3): '30/25p', (2, 4): '60/50p'}
RES = {4: '4096x2160', 5: '2880x2880', 6: '3328x2496', 7: '3504x2336', 8: '3840x2160', 9: '1920x1080', 10: '1280x720', 11: '640x480'}

key = {}
for i in range(6, 140):
    w = struct.unpack_from('<15I', d, KEYS + i * 0x3C)
    key[w[5]] = (f"{RES.get(w[13], w[13])} {FPS.get((w[7], w[8]), (w[7], w[8]))} {w[11] // 1000000}M"
                 f"{' all-intra' if w[12] else ''}, sound class {w[6]} at 0x{0x050357BC + i * 0x3C + 0x18:08X}")
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
print('quality id -> key')
for q in range(0xC7):
    a = 0x04E330D0 + struct.unpack_from('<I', d, 0x04E330D0 - CODE + 4 * q)[0]
    x = next(md.disasm(d[a - CODE:a - CODE + 4], a), None)
    if x and x.mnemonic in ('movs', 'movw') and x.op_str.startswith('r0, #'):
        k = int(x.op_str.split('#')[1], 0)
        if k in key: print(f'0x{q:02X}  0x{a:08X}  key {k} (0x{k:X}): {key[k]}')
print('\nhelpers for full HD (quality ids 0x20-0x23)')
for a in (0x04E34118, 0x04E34120, 0x04E3412E):
    x = next(md.disasm(d[a - CODE:a - CODE + 4], a)); k = int(x.op_str.split('#')[1], 0)
    print(f'0x{a:08X}  {x.mnemonic} {x.op_str}  key {k}: {key[k]}')
print('\nall keys')
for k in sorted(key): print(k, hex(k), key[k])
