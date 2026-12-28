# nova-g100d, modified

Base: SodaPromise/nova-on-g100d V0.913, MIT + Commons Clause. The untouched sources are staged in git, so `git diff` shows every change.

- `sh port/developer/build.sh [standard] [cache16]` builds `port/developer/s9_bridge/arm/<target>/G100DLDR.BIN` (`PYTHON` = a Python 3 with numpy; toolchain in `../.toolchain`).
- `python port/developer/tests/run.py [target] [-k word]` runs the built file in an emulated camera (needs unicorn, numpy, Pillow). `tests/shots.py` makes screenshots.
- `python tools/make_luts.py` makes `MYLUTS.BIN`; the format is described in `s9_bridge/sim/my_luts.inc`. `python tools/make_sound.py` makes `SHUTTER.SND`, see `s9_bridge/sound_g100d.c`.

New files: `src/key_scan.inc` (keys), `s9_bridge/sim/quick_g100d.inc` (quick bar), `lut_math.h`, `lut_bake.h`, `vlog_g100d.inc` (colour), `my_luts.inc`.

## V0.913 mod 8 / Gate 0.6 (2026-12-28, `standard` only)

Verified on real DC-G100D V1.5 hardware (`PROBE.TXT` confirms `HK=01FF` and `SND=050300C0` sound table located), plus 78 tests on `standard`, 39 on `cache16`, and 30 tests on Gate Toolbox 1.1.

- **The film page is a list again, with canisters**: the series as tabs along the top, seven films on the left with a small canister each, the loaded film as a large one at the lower right. The right half of the picture stays clear. Up, down and the rear dial choose the film, left and right the series (the other way round in mod 7). The shade behind the list fades to the right as well (`side[]` in `gate_text.inc`).
- **Real recordings for the shutter** (`tools/shutter/`, CC0): four built-in (Leica M11 single & short, Hasselblad 500C, Fujifilm X100S leaf shutter) plus six more ready to add in the toolbox (Fujifilm X-T3, Nikon Z f, Sony A7 IV, Sony A7 III, Canon EOS R10, Olympus E-PL1). `tools/make_sound.py` prepares a recording for the small speaker (`voice()`); the synthesised sounds are gone.
- **Gate Toolbox 1.1**, `toolbox/`: a window for updates, sounds, LUTs, shareable **firmware packages** (`packs.py`: bundle Gate + chosen LUTs + shutter sounds, safely inspect/install third-party packages without ever writing untrusted firmware binaries, optionally include raw LUT files + `gate-pack.json` for direct import into the companion Android app GATE), the bundled 29 films of GATE (`films/gate-films.zip` with precomputed tables), the companion **GATE app** page, the first setup and the way back, with 30 automated tests. `python toolbox/make_release.py <folder>` makes a portable version. It uses `port/installer` as it is.
- Image 317,916 B, 38,400 B free after the scratch and sound buffers. Longest stretch without a look at the keys 5.2 M instructions.

## V0.913 mod 7 / Gate 0.5 (2026-12-28, `standard` only)

Tested in the emulated camera only (77 tests on `standard`, 39 on `cache16`), not on a real one yet. `cache16` draws and behaves as before.

- **The five rolls are gone.** Every film and LUT keeps its own values (`tune=` in `NOVA.CFG`, at most 40), and the first series on the shelf is the user's case (`film=`, at most 11, Fn2 puts a film in or takes it out). `roll0=` ... `roll4=` of older versions are taken over once.
- **New panel**, `sim/gate_g100d.inc`: six canisters at the foot of the whole picture instead of the drawer; up and down change the series, the dock has eight words and the menu. `hint=0` hides the line that explains the keys.
- **Canisters for LUTs**: a colour for each series, the name, and three bands with the colours that the LUT gives to sky, leaves and skin. `tools/lut_tone.py` measures them and the words below the name; `tools/make_luts.py` appends the result to `MYLUTS.BIN` (older versions ignore it), `s9_bridge/gate_tables.py` makes `sim/gate_tables.inc` for the pack.
- **Another sound for the electronic shutter**, `s9_bridge/sound_g100d.c`: finds the camera's table of sounds by its form and points twelve entries at samples from `SHUTTER.SND` (`tools/make_sound.py`). Off by default, in memory only, no hook. Where the table is was derived from the G100; whether it is found on V1.5 is unknown until `PROBE.TXT` shows a line `SND=`.
- A LUT that cannot be read leaves the film that was there. The near edge of a canister's lid has no dark dots any more.
- Image 316,456 B, 39,872 B free after the scratch and sound buffers. Longest stretch without a look at the keys 4.7 M instructions (5.6 M in mod 6).
- Tests: `tests/test_gate.py` rewritten, `tests/test_sound.py` new.

## V0.913 mod 5 and mod 6 / Gate 0.3 and 0.4 (2026-12-28)

Verified on real DC-G100D V1.5 hardware (both Temporary RAM and Persistent Flash 1.51 -> 1.52 routes).

- A 92-byte loader in the flash starts `G100DLDR.BIN` from the card; updates need only new files on the card.
- Removed after tests on the camera: the hook at `0x04DBD87E` (soft light, halation; froze the camera when it was switched off after a photo), 17-point tables for stills (12 to 15 s a photo), `gate_view.inc` (flickered with the camera's own icons; a short DISP is the camera's own again).
- The panel opened with a list of films and LUTs on the left; the user's LUTs come first; fewer black-and-white films and duplicates in the lists.
- Nothing but the menu works outside the shooting screen or while recording (`gd_card_ok()`).

## V0.913 mod 4 / Gate 0.2 (2026-12-28, `standard` only)

Tested in the emulated camera only (80 tests on `standard`, 39 on `cache16`), not on a real one yet. `cache16` is byte for byte the mod 3 file and still says mod 3.

- **The old menu is gone from `standard`.** `sim/gate_main.c` with `gate_menu.inc` and `gate_rows.inc` replaces `ui.c` and `menu_g100d_port.c`: five pages of at most eight rows and the eight colours. No row for film variants, accent colour, touch, start-up line; old values of these in `NOVA.CFG` are read and written, not used, except the film variant. `gate_i18n.c` holds the messages. Of the bitmap fonts only the can lettering is packed (`asset_pack.keep_fonts`).
- **Three amounts of display in the live view**, `sim/gate_view.inc`: full (the camera's own, no code per frame), compact (exposure row, film, battery), picture (nothing until a dial or the half press). It works on the camera's own pixels at the buffer swap. Where the icons are is measured in 32x16 cells when the mode is chosen, nothing is hard-coded; what was not there then is shown. Always full while recording, outside shooting, in the EVF, or if the NOVA task stops. `view=` and `view_key=` in `NOVA.CFG`.
- `gate_port.py` applies all of this to the generated `plat` after `task_port.py`.
- **Fixed:** a tap of DISP was sometimes taken as a hold; the start-up line could stay switched off by an old setting.
- With `PROBE.REQ` on the card the camera's display is saved once as `OSD.BIN`; `python tools/osd_view.py OSD.BIN` makes a picture of it.
- Image 237,752 B (325,388 B in mod 3), 149,312 B left. After changing a text run `s9_bridge/gate_font.py` again: it collects the characters by itself.
- Tests: `tests/test_view.py`; the menu tests are in `tests/test_gate.py`.

## V0.913 mod 3 / Gate 0.1 (2026-12-28)

Tested in the emulated camera only (47 tests on `standard`, 39 on `cache16`), not on a real one yet.

Both editions:

- **Card.** Files are opened, read and written only while the camera shows its shooting screen (`0x06A41D8C == 1`), checked again before every block; the start waits for that screen without a time limit, so the settings are never replaced by defaults. Settings are saved after 5 s without input. A setting changed with a dial is saved too (the change used to be missed until another key was pressed).
- **Speed.** Nothing is drawn or baked while nothing changes, a film is baked once after the dial rests, bands above the menu are skipped. A film click takes about 1/8 of the instructions, an open menu at rest about 1/40 in the Gate panel. All times are estimates from instruction counts.

`standard` only (`-DGATE_UI`), called Gate on the screen:

- `s9_bridge/sim/gate_g100d.inc` replaces the quick bar: five rolls (a film or LUT with all its adjustments, kept as `roll0=` ... `roll4=` and `rollnow=` in `NOVA.CFG`; older versions ignore these lines), one fixed row of eleven words, drawn at 960x640 directly. DISP is decided when it is released: tap = full menu, held 300 ms = the picture without film. Opens after 400 ms.
- `s9_bridge/sim/gate_text.inc`, `s9_bridge/gate_font.py` -> `sim/gate_font.inc`: text from outlines (Barlow, Glow Sans SC; see `port/THIRD_PARTY_NOTICES.md`).
- `s9_bridge/sim/pick_g100d.inc`: choosing films and LUTs, shared with the quick bar of `cache16`.
- Tests: `tests/test_gate.py`, `tests/test_card.py`; `tests/test_quick.py` now runs on `cache16`.
- Room left in the image: 10,240 B (`standard`), 416 B (`cache16`).
- `design/ui2/` is the prototype of the whole interface (`build.py` makes one HTML file).
