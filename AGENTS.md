# AGENTS.md — AI Agent Execution & Development Playbook for Gate on G100D

> **Purpose:** When a user hands you this repository URL (`https://github.com/hhhjames/gate-on-g100d`) and asks you to install Gate on their Panasonic DC-G100D, pack LUTs/shutter sounds, build a custom firmware package, or modify the firmware/toolbox, follow this runbook step by step. It encodes every real-hardware safety rule and pitfall verified on a real **DC-G100D (`MC3231`, stock V1.5)**.

---

## 1. Hard Safety Guardrails (NEVER Violate)

1. **Exact Hardware Match Only:** Confirm with the user that the camera is **Panasonic LUMIX DC-G100D (`MC3231`)** on **stock firmware `V1.5` (`0x0150`)**. Stop immediately for any other model (including original G100, GX85, G9, S9) or any other firmware version.
2. **Never Write Flash Without Explicit User Consent:**
   - Default to **Route A (Temporary RAM mode)** first unless the user explicitly asks for **Route B (Persistent Flash `1.51 → 1.52`)** or already has the Flash loader installed.
   - Before any Flash write (`1.51`, `1.52`, or `1.53`), confirm: (a) **full 4-bar battery**, (b) **user acknowledges brick risk on power loss**, (c) **SHA-256 of `G100DV15.bin` verified against `port/installer/flash_manifest.json`**.
3. **Never Run `flash-card` Leaving Extra `.bin` Files in SD Root:** Panasonic's official updater silently ignores `G100DV15.bin` if any other `.bin` file (`G100DLDR.BIN`, `MYLUTS.BIN`, `NOVALUTS.BIN`, `OSD.BIN`) exists in the SD root. Always ensure the SD card is freshly formatted **in-camera** and contains **ONLY `G100DV15.bin`** for steps `1.51`, `1.52`, and `1.53`.
4. **Never Install WinUSB on `04DA:2372`:**
   - `04DA:2370` = Camera Service Mode (`Fn4 + WB + DISP + ON`) → **Install WinUSB via Zadig**.
   - `04DA:2372` = Normal USB Storage → **Leave stock Windows driver untouched**.
5. **Never Tell the User to Pull the Battery Mid-RAM / Mid-`flash-key`:**
   - Warm power-switch `OFF → ON` (battery kept inside) **preserves** standby RAM (`0x05232C32` and RAM hook cave).
   - Pulling the battery wipes all temporary RAM patches immediately.
6. **Never Commit/Upload Private Assets or Proprietary Keys:** Never commit `port/installer/flash_assets/`, `toolbox/data/`, personal `MYLUTS.BIN`, or any decrypted firmware image.

---

## 2. User Deployment Workflows

### Option 0 — Easiest for Windows Users (Recommended)
Look at GitHub Releases first: if there is a **`Gate-Toolbox-1.8-win64.zip`** or newer, direct the user to it (unpack completely, launch `Gate Toolbox.exe`). On 2027-01-02 the newest release was still `v1.0.0` with Gate 1.0; then run the toolbox from the source tree, as shown below. It provides a full offline GUI (`127.0.0.1`) for:
- Daily SD updates & rollback (`BACKUP_LDR`) + foolproof beginner walkthroughs & Gate 1.3 key guide
- Guided RAM & Flash first-time setup
- Live SD card LUT manager (inspect existing `MYLUTS.BIN` + root/`\LUTS\` `.CUB`/`.VLT` files, 1-click remove or lossless append preserving card-only LUTs & GBOX covers!)
- Shutter sound management & waveform trimming (`SHUTTER.SND`)
- LUT packing, custom `48×64` retro film-box cover upload (`GBOX`), bundled **102 G100D-calibrated LUTs** + **29 GATE films** (`MYLUTS.BIN`, at most 128 LUTs / 16 series)
- Shareable Custom Firmware Packages (`.zip`, dual-compatible with mobile **「片门 GATE」**)
- Diagnostics viewer (`PROBE.TXT`)

**Ask which language the user wants on the camera.** There are two editions with the same features: `dist/gate-1.3-en/` (starts in English, English LUT and sound names) and `dist/gate-1.3/` (Chinese). In the toolbox it is "Words on the camera" on the first page. In the commands below replace `gate-1.3` by `gate-1.3-en` for the English one.

Running the toolbox from a cloned source tree (no ARM GCC required — it takes the firmware from `dist/`):
```powershell
python -m pip install -r toolbox/requirements.txt
python -B toolbox/gate_toolbox.py
```

---

### Route A — CLI Temporary RAM Mode (Zero Flash Writes)

**Prerequisites on camera:** `Fn4 = AF/AE LOCK`, Photo Style = `Standard`, Economy/Sleep = `OFF`, `04DA:2370` has WinUSB driver (Windows).

1. **Install Python USB dependencies:**
   ```powershell
   python -m pip install -r port/installer/requirements.txt
   ```
2. **Stage SD card root** (replace `E:\` with verified camera SD drive containing `DCIM\`):
   ```powershell
   Copy-Item dist\gate-1.3\*.BIN, dist\gate-1.3\SHUTTER.SND E:\
   ```
   *(Verify filenames are strict 8.3 uppercase; there are five: `G100DLDR.BIN`, `GATESKIN.BIN` (materials of the menu; without it the ground is plain), `MYLUTS.BIN` (102 LUTs with their boxes), `NOVALUTS.BIN`, `SHUTTER.SND`. Users can also drop 8.3 `.CUB` or Panasonic `.VLT` LUTs straight into SD root or `\LUTS\` for automatic in-camera loading.)*
3. **Run single-session USB injection (62 halfwords total; automatic resume if interrupted):**
   - Instruct user: Insert SD card → Switch `OFF` → Plug USB → Hold `Fn4 + WB + DISP` + Switch `ON` → Wait **90 seconds**.
   - Execute:
     ```powershell
     python -B port/installer/g100d_installer.py ram
     ```
   - Gate follows upstream V0.914 (`setup_delay=0.03` pre-`_setup(1)`) and completes all 62 halfwords in **1 session**. If `USBTimeoutError: [Errno 10060]` happens: do **NOT** pull the battery! Warm-reboot (`unplug USB → OFF → Fn4+WB+DISP+ON → plug USB → wait 90–100 s`) and re-run to resume automatically.
4. **Boot Gate:** After `ram` reports `installed`: **Unplug USB → Switch `OFF` → Switch `ON` (keep battery inside!)**. Top of LCD shows `Gate 已就绪` / `Gate ready`. Long-press `DISP` (0.4 s) to open Gate (configurable `Fn1–Fn4` + Hold/Short-press in `DISP → Display`).
5. **Revert:** Pull battery for 5 seconds, or run `python -B port/installer/g100d_installer.py ram --restore-hook`.

---

### Route B — CLI Persistent Flash Mode (`1.51 → 1.52`, Reversible via `1.53`)

**Prerequisites:** Confirm Route A worked first (recommended), **full 4-bar battery**, explicit user risk consent, and all three `flash-assets-v1.5-{key,loader,restore}.zip` files downloaded from GitHub Releases (or upstream `flash-assets-v1.5.zip`) and extracted so `port/installer/flash_assets/{key,loader,restore}/G100DV15.bin` exist.

1. **Stage `1.51` Key SD Card (CRITICAL: Clean Card!):**
   - Ask user to **format the SD card in the camera** first (or ensure zero other `.bin` files exist in root).
   - Run:
     ```powershell
     python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
     ```
   - Verify `E:\` root contains **ONLY ONE** `.bin` file: `G100DV15.bin` (`105,410,048` bytes, SHA-256 `362b4721...`).
2. **Stage Temporary Public Key in RAM (`flash-key`, single session / 32 halfwords):**
   - User inserts the `1.51` SD card into camera, enters service mode (`Fn4 + WB + DISP + ON`), waits **90 seconds**.
   - Run:
     ```powershell
     python -B port/installer/g100d_installer.py flash-key
     ```
   - Completes all 32 halfwords in 1 session; on `USBTimeoutError [Errno 10060]`, warm-reboot without pulling the battery and re-run (resumable).
3. **Trigger Official `Ver 1.51` Update:**
   - Once `flash-key` reports `installed`: instruct user to **unplug USB WITHOUT turning off or pulling the battery**, wait 1 s, press **`▶ PLAYBACK`**, confirm **`Ver 1.51`**, and **DO NOT touch the camera** until it finishes and reboots (~2–3 min).
   - *Pitfall check:* If `PLAYBACK` enters normal photo viewer, an extra `.bin` or dirty FAT entry is on the card — do **not** pull battery; format a clean SD card in-camera / verify sole `G100DV15.bin` and retry.
4. **Stage & Trigger Official `Ver 1.52` Loader Update:**
   - Ask user to **format the SD card in the camera** again!
   - Run:
     ```powershell
     python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
     ```
   - Verify `E:\` root contains **ONLY** `G100DV15.bin` (`8d80a2ac...`).
   - User inserts SD card → **normal power ON** (NO service mode needed!) → press **`▶ PLAYBACK`** → confirm **`Ver 1.52`** → wait for automatic reboot (~3 min, do not touch camera).
5. **Deploy Gate 1.3 & Clean Up Updater:**
   ```powershell
   Remove-Item E:\G100DV15.bin
   Copy-Item dist\gate-1.3\*.BIN, dist\gate-1.3\SHUTTER.SND E:\
   ```
   - Verify persistence: user pulls battery for 5 seconds, reinserts battery, powers ON → LCD shows `Gate 已就绪` / `Gate ready`.
6. **Temporary Stock Boot / Full `1.53` Restore:**
   - **Temporary stock (0 Flash writes):** Rename `E:\G100DLDR.BIN` → `E:\G100DLDR.OFF`.
   - **Full factory restore (`1.53`):** Format SD in-camera → `python -B port/installer/g100d_installer.py flash-card --step restore --sd E:\` (SHA-256 `f28827b3...`) → full battery → normal power ON → press `▶ PLAYBACK` → confirm `Ver 1.53` → wait for reboot → delete `G100DV15.bin`.

---

## 3. Diagnostic Telemetry Verification (`PROBE.TXT`)

Create an empty 0-byte file `PROBE.REQ` in SD root (strict 8.3; **never** `NOVA_PROBE.REQ`), boot camera to shooting screen, wait ~5 s, power off, and read `PROBE.TXT`:

- `FW=0150,0150` → Confirmed stock V1.5 target.
- `HK=01FF` → All 9 runtime hooks active.
- `DM=<0|1|12> EVFM=<0|1>` → Live display-mode register `0x084753F4` and effective EVF flag.
- `AVIO=...` → Read-only display-controller diagnostic snapshot for future preview research.
- `SND=<hex_addr>,...` where `<hex_addr> != 00000000` (e.g., `SND=050300C0,...`) → Electronic shutter sound table located; custom `SHUTTER.SND` works in `ESHTR` mode with camera electronic shutter volume ON.
- Delete `PROBE.REQ` after collecting `PROBE.TXT` so future boots stay fast.

---

## 4. LUTs, Shutter Sounds & Packaging CLI

- **Compile custom LUTs to `MYLUTS.BIN`** (always pass `--no-hi17` — 17³ software LUTs are intentionally disabled in Gate due to 15 s shot latency; `tools/lut_fit.py` uses the G100D anti-banding 3D curvature solver automatically):
  ```powershell
  python -B tools/make_luts.py <lut_folder> -o MYLUTS.BIN --no-hi17
  ```
- **Regenerate the bundled 102-LUT pack, `dist/gate-1.3/MYLUTS.BIN` & precomputed tables (if `lut_fit.py` or recipes change).** LUTs are found by name, so their order may change, but their names may not without a good reason: favourites and values of users hang on them. **No film twice:** a LUT whose film is also built in belongs into `film_for()` in `sim/gate_g100d.inc`, where the one on the card takes the place of the built-in one; the series of the pack and of the built-in films are joined by name (`SERIES`):
  ```powershell
  python -B tools/gen_world_luts.py
  python -B toolbox/films/make_tables.py
  ```
- **Direct SD-Root LUTs (No PC Repack Needed):** Users can copy 8.3 `.CUB` or Panasonic 12-bit `.VLT` files directly into SD root (or `\LUTS\`); the camera auto-converts them in the background with grey-axis neutral deadband anti-cast protection.
- **Compile custom shutter recordings to `SHUTTER.SND`** (max 8 sounds, 48 kHz mono, ≤ 211 ms, small-speaker EQ enabled by default):
  ```powershell
  python -B tools/make_sound.py <wav_folder> -o SHUTTER.SND
  ```
- **Build portable Windows Gate Toolbox:**
  ```powershell
  python -B toolbox/make_release.py <empty_output_dir> --name "Gate Toolbox"
  ```

---

## 5. Firmware & Toolbox Development Guardrails

If asked to modify code in this repo:

1. **Never re-hook `0x04DBD87E` (`orig_submit` / halation)** and **never re-enable 17³ software still LUTs** on G100D (real-hardware verified to cause shutdown `LUMIX` freeze and ≥ 15 s shot stall).
2. **Keep short-press `DISP` 100% stock** (`gate_view.inc` stays disabled; live-view masking flickers with O.I.S. lenses).
3. **Gate all non-menu background work & SD I/O on `gd_card_ok()`** (`*(volatile u32 *)0x06A41D8C == 1`).
4. **Chinese UI font regeneration:** Any edit to Chinese strings in `port/developer/s9_bridge/sim/gate_*.c/.inc` or `gate_words.txt` MUST be followed by:
   ```powershell
   python -B port/developer/s9_bridge/gate_font.py
   ```
   (`gate_font.py` pulls full Glow Sans SC Medium outlines from `toolbox/web/gate_ui_medium.otf`, falling back to `design/ui2/fonts.json`.) Non-displayed UTF-8 matching literals in scanned C files must use `\x..` escapes so `gate_font.py` does not attempt to look up undisplayed glyphs.
5. **Keep `port/installer/flash_manifest.json` `packages` hashes (`key`/`loader`/`restore`) untouched**; `app_assets` point to `dist/gate-1.3/`; update their size and SHA-256 (and the one in `test_installer.py`) with every new build, so that it stays 19/19 PASS. Older folders in `dist/` stay for going back.
6. **The materials of the menu:** after a change of a row, page or theme name, or of the words on the strap (`PLATE` in the script), the author runs `python -B tools/gate_skin.py dist/gate-1.3/GATESKIN.BIN`. The sixteen pictures of 创意拍法 come from `design/shots/*.jpg` (`tools/gate_shots.py` packs them, `design/shots/scenes.py` draws them). The script reads pictures and fonts of the app 片门 GATE, which are **not** in this repository, so only the author can run it; anybody else leaves `GATESKIN.BIN` as it is (a missing letter falls back to the built-in font). It also writes `sim/gate_charms.inc`: if that changes, build the firmware again. **`GATESKIN.BIN` is the same file in `gate-on-g100`; copy it there.**
7. **No motion** when Gate opens, the menu is entered, a theme or a series is changed: the author does not want it. Only the chosen box goes to its corner.
8. **The UI files are shared with `gate-on-g100`** (`sim/gate_*`, `pick_g100d.inc`, `my_luts.inc`, `feat_g100d.c`): bring a change over and run the tests of both. Model differences stand behind `G100_MODEL`.
9. **Two editions, one source.** Ship both with every build: copy `arm/standard/G100DLDR.BIN` to `dist/gate-1.3/`, then `python -B tools/english.py` makes `dist/gate-1.3-en/` from it and from `arm/english/`. A new LUT, series or shutter sound needs an English name in `tools/english.py`: ASCII, 19 bytes at most, and not the name of a film in `NOVALUTS.BIN`.
10. **Every page is there twice,** English (`README.md`, `docs/*.md`) and Chinese (`README.zh-CN.md`, `docs/*.zh-CN.md`): change both. The pictures in `docs/media/` are drawn by the finished firmware: `python -B toolbox/make_screen.py --docs` after a change that can be seen, over photographs of the author (`design/photos`, all rights reserved; no people, number plates or metadata in them) (`toolbox*.jpg` are screenshots of the toolbox).
11. **Mandatory verification before shipping any change:**
   - Firmware changes: `python -B port/developer/s9_bridge/arm.py standard english` + `python -B port/developer/tests/run.py standard` (127/127 PASS, longest tick stretch < 6.0 M instructions).
   - Toolbox changes: `python -B toolbox/tests/test_toolbox.py` (38/38 PASS) + `node --check toolbox/web/app.js`.
   - Installer changes: `python -B port/installer/tests/test_installer.py` (19/19 PASS).
