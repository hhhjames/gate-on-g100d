# Development · DC-G100D

[Home](../README.md) · [Installation](install.md) · [User guide](guide.md) · [Film library](luts.md) · **Development** · [简体中文](development.zh-CN.md)

For those who want to build, change or port Gate. Before changing code, read [What must not be touched](#what-must-not-be-touched).

## What is where

| Path | Contents |
|---|---|
| `dist/` | Files ready for the card, Chinese and English edition |
| `port/developer/s9_bridge/sim/` | Interface and films: `gate_films.inc` (choosing), `gate_menu.inc` (menu), `gate_rows.inc` (every setting), `gate_recipes.inc` (creative shots), `feat_g100d.c` (colour tables) |
| `port/developer/src/` | Loading, hooks, keys, display layer |
| `port/developer/tests/` | Emulated camera and firmware tests |
| `port/installer/` | USB installer, checksums of the flash packages |
| `toolbox/` | Gate Toolbox, and `make_screen.py`, which draws the pictures of these pages |
| `tools/` | Scripts for LUTs, shutter sounds, materials and the English edition |
| `core/` | Common code of NOVA |

## How it works

1. **Loading.** The loader in flash or memory reads `G100DLDR.BIN` at start, checks it, puts it into a free part of the memory and starts a task of its own for Gate.
2. **Colour.** A film is a colour table of 9×9×9 points and a tone curve. Gate computes them and puts them in place whenever the camera hands its picture settings to the image processor, which then works as always.
3. **Interface.** Gate lays its picture over the display layer of the camera and redraws only what changed. Screen and viewfinder have layouts of their own.
4. **Keys.** While Gate is open it gets the keys first. When it is closed they all belong to the camera.
5. **Out of the way.** All work is cut into pieces of less than six million instructions. While the camera focuses, shoots or writes, Gate leaves the card alone.

## Build

You need Python 3.11 with numpy, Pillow and unicorn, and GCC Arm Embedded 10-2020-q4.

```powershell
$env:ARM_PREFIX = "C:\path\to\gcc-arm-none-eabi-10-2020-q4-major\bin\arm-none-eabi-"
python -B port/developer/s9_bridge/gate_font.py            # after a change of Chinese text
python -B port/developer/s9_bridge/arm.py standard english # both editions
Copy-Item port/developer/s9_bridge/arm/standard/G100DLDR.BIN dist/gate-1.3/
python -B tools/english.py                                 # dist/gate-1.3 -> dist/gate-1.3-en
```

## Tests

The firmware tests run the finished file in an emulated camera (unicorn): keys, screens, colour tables, settings, and how many instructions every piece of work takes.

| Part | Command | Tests |
|---|---|---|
| Firmware | `python -B port/developer/tests/run.py standard` | 127 |
| Toolbox | `python -B toolbox/tests/test_toolbox.py` | 38 |
| Installer | `python -B port/installer/tests/test_installer.py` | 19 |

The emulated camera has no lens, sensor or image processor. It finds errors in the program, not in the quality of a picture.

## Making the material

| What | Command |
|---|---|
| The LUTs of Gate | `python -B tools/gen_world_luts.py` |
| A LUT pack of your own | `python -B tools/make_luts.py <folder> -o MYLUTS.BIN --no-hi17` |
| Shutter sounds | `python -B tools/make_sound.py <folder> -o SHUTTER.SND` |
| The pictures of these pages | `python -B toolbox/make_screen.py --docs` |
| A toolbox for Windows that needs no Python | `python -B toolbox/make_release.py <folder> --name "Gate Toolbox"` |

A new LUT, series or sound needs an English name in `tools/english.py`: plain ASCII, 19 bytes at most.

## What must not be touched

- **Never hook `0x04DBD87E`** (the saving of the JPEG, which halation would need). On a real camera it froze the shutdown.
- **Leave the 17³ software LUTs off.** They took more than 15 seconds for a photo on a real camera.
- **A short press of `DISP` stays as the maker built it.**
- **Ask `gd_card_ok()` before any background access to the card.**
- **Do not change the checksums under `packages` in `flash_manifest.json`.** They protect the writing of the flash.

The interface files are shared with [gate-on-g100](https://github.com/hhhjames/gate-on-g100): change them here, bring them over, and run the tests of both. The full runbook for AI coding agents is [AGENTS.md](../AGENTS.md).

## Relation to upstream

| Project | What came from it |
|---|---|
| [frxncyyy/nova](https://github.com/frxncyyy/nova) | NOVA itself: colour tables, interface engine, functions |
| [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d) | Port to the DC-G100D, video functions, LiveND, soft light |

What upstream has and Gate leaves out:

| Function | Reason |
|---|---|
| Film halation | Needs the hook that froze a real DC-G100D |
| LUTs from LUMIX Lab | Needs another write to flash |
| Live Photo | Reads and writes the card in the background during playback |
| Higher video bitrates | Withdrawn by upstream as well: stopping the recording was not stable |
