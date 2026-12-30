"""A camera for the tests: the memory that the installer reads and writes, kept while the program runs.

As in the real one a session ends after a number of commands, and the next one needs the camera switched off and on.
"""
import struct

import g100d_installer as inst
import ram_image as ri

MEMORY = {ri.CAVE_BLK: bytearray(b'\xff' * 1024), ri.HOOK_BLK: bytearray(b'\xff' * 1024), inst.KEY_BLK: bytearray(1024)}
for base, addr, data in ((ri.HOOK_BLK, ri.HOOK_RAM, ri.EXPECT_HOOK_ORIG), (inst.KEY_BLK, inst.KEY_RAM, inst.PANASONIC_PUBLIC_KEY)):
    MEMORY[base][addr - base:addr - base + len(data)] = data
WRITES = []


class Service:
    def __init__(self):
        self.left = 128

    def spend(self):
        self.left -= 1
        if self.left < 0:
            raise RuntimeError('the session has ended')

    def read_block(self, addr):
        self.spend()
        return bytes(MEMORY[addr])

    def read16(self, addr):
        self.spend()
        return dict(ri.VERSION_WORDS)[addr]

    def write16(self, addr, value):
        self.spend()
        base = next(b for b in MEMORY if b <= addr < b + 1024)
        struct.pack_into('<H', MEMORY[base], addr - base, value)
        WRITES.append((addr, value))

    def close(self):
        pass
