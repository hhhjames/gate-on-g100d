<h1 align="center">Gate on G100D</h1>

<p align="center">
  <strong>Film-Canister Real-Time LUT Firmware, Custom Electronic Shutter Sounds &amp; Desktop Toolbox for Panasonic LUMIX DC-G100D (V1.5)</strong><br />
  专为松下 LUMIX DC-G100D（机身固件 V1.5）深度打磨的胶片罐实时 LUT 固件、真机电子快门声与桌面工具箱
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#简体中文"><b>简体中文</b></a> ·
  <a href="#for-ai-agents--给-ai-agent-的操作指南"><b>AI Agent Playbook (AGENTS.md)</b></a> ·
  <a href="https://github.com/hhhjames/gate-on-g100d/releases"><b>Downloads / 下载</b></a>
</p>

<p align="center">
  <img alt="Camera" src="https://img.shields.io/badge/Camera-LUMIX%20DC--G100D%20(V1.5)-14160c?style=flat-square" />
  <img alt="Release" src="https://img.shields.io/badge/Gate-0.6%20(V0.913%20mod%208)-d7ff3e?style=flat-square&labelColor=1b1d1a" />
  <img alt="Toolbox" src="https://img.shields.io/badge/Toolbox-1.1%20Portable-232521?style=flat-square" />
  <img alt="Hardware Verified" src="https://img.shields.io/badge/Real%20Hardware-RAM%20%26%20Flash%20Verified-2ea043?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center">
  <img src="docs/media/camera-film-zh.jpg" alt="Gate 0.6 Film Canister Drawer UI (ZH)" width="49%" />
  &nbsp;
  <img src="docs/media/camera-film-en.jpg" alt="Gate 0.6 Film Canister Drawer UI (EN)" width="49%" />
</p>
<p align="center">
  <img src="docs/media/camera-tune-zh.jpg" alt="Gate 0.6 Live Warmth & Tone Dial" width="49%" />
  &nbsp;
  <img src="docs/media/camera-shutter-zh.jpg" alt="Gate 0.6 Real-Camera Electronic Shutter Sounds" width="49%" />
</p>

---

<a id="english"></a>

## English

### What Is Gate on G100D?

**Gate on G100D** (`Gate 0.6` / internal `V0.913 mod 8`, paired with **Gate Toolbox 1.1**) is a deeply refined community firmware & desktop toolkit for the **Panasonic LUMIX DC-G100D (MC3231, stock firmware V1.5)**, built on top of [`frxncyyy/nova`](https://github.com/frxncyyy/nova) and [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d).

> **Real-Hardware Verified:** Both installation routes — **Temporary RAM mode** and **Persistent Flash mode (`1.51 → 1.52`)** — as well as the latest **Gate 0.6** firmware (`HK=01FF`, electronic shutter sound table `SND=050300C0` located on V1.5, zero shutdown freeze, zero SD deadlock) have been personally verified by the maintainer on a real retail DC-G100D V1.5 body.

---

### Why Gate? What Was Redesigned & Optimized

Every major choice in Gate 0.6 came directly from real-world street-shooting feedback on the G100D:

| Area | Stock G100D / Earlier Builds | Gate 0.6 + Toolbox 1.1 Optimization |
|---|---|---|
| **Film & LUT Picker** | Deep text menus or cramped strips covering your composition | **Find by list, recognize by canister:** top series tabs + 7-row left translucent drawer (fading smoothly to the right) + mini canister per row + hero canister at bottom-right. **The right half of your live view stays 100% clear.** |
| **Per-Film Memory & Case** | Fixed 5-roll slots that felt redundant alongside the full film list | **Every film and LUT remembers its own tuning** (`tune=` in `NOVA.CFG`, up to 40). Press `Fn2` to pin favorites into your personal **Film Case (片匣)** tab. |
| **Zero-Lag Color Pipeline** | 17³ software still LUTs caused 12–15 s shot freezes; halation hook `0x04DBD87E` froze camera shutdown on the `LUMIX` logo | **Pure 9×9×9 hardware ISP LUTs only** (zero shutter lag for both live view & stills), with perceptual least-squares fitting (`tools/lut_fit.py`) across Panasonic V-Log, Fujifilm F-Log/F-Log2, Sony S-Log3, Canon C-Log3, ARRI LogC3, and Rec.709. Problematic `0x04DBD87E` hook removed — **rock-solid shutdown & playback**. |
| **Display & Stability** | Custom live-view icon masking flickered with O.I.S. lenses; background SD I/O collided with USB storage / power-off | **Short-press `DISP` stays 100% stock** (zero flicker); long-press `DISP` (0.4 s) opens Gate. All SD card I/O & background tasks are strictly gated on shooting screen active (`0x06A41D8C == 1`). |
| **Custom Electronic Shutter Sounds** | Stock beeps only | **10 real-camera CC0 recordings** (Leica M11 single & short, Hasselblad 500C, Fujifilm X100S leaf shutter, Fujifilm X-T3, Nikon Z f, Sony A7 IV, Sony A7 III, Canon EOS R10, Olympus E-PL1) tuned for the G100D's tiny speaker via harmonic bass restoration (`voice()`), plus drag-and-drop **waveform trimming** for your own `mp3/wav/m4a/flac/ogg` recordings (`SHUTTER.SND`, up to 8 slots, pure RAM table pointer swap — no hooks). |
| **Desktop Toolbox & Firmware Packages** | Manual CLI scripts & manual SD file copying | **Gate Toolbox 1.1** (portable Windows `.exe`, zero Python needed, offline `127.0.0.1` UI, EN/ZH): SD auto-detection with write-verify & automatic backup/rollback, LUT folder/ZIP batch packing, **29 bundled films from the GATE app** (precomputed tables — pack in seconds), and **Custom Firmware Packages (`.zip`)** to share or install curated LUT + sound sets safely. |

<p align="center">
  <img src="docs/media/toolbox-sounds.jpg" alt="Gate Toolbox Shutter Sound Waveform Trimmer" width="49%" />
  &nbsp;
  <img src="docs/media/toolbox-install.jpg" alt="Gate Toolbox Guided RAM and Flash Setup" width="49%" />
</p>

---

### Custom Firmware Packages (`固件包`) — Safe Sharing by Design

In **Gate Toolbox → Packages**, you can bundle Gate, your selected LUTs, and your selected shutter sounds into a single `.zip` to keep as presets or share with friends:
- **Zero untrusted code execution:** When you open someone else's package, the toolbox validates every SHA-256 hash and every table/audio byte boundary before previewing its color bands and waveforms. When writing to your SD card, **it always writes the toolbox's own verified `G100DLDR.BIN`**, never an untrusted firmware binary from a third-party ZIP.
- **Privacy & license guardrails:** Packages carry a clear `Private / May be shared` flag; LUTs imported from a private pack cannot accidentally be re-exported as shareable.
- **Cross-device ready:** Checking *"Put the LUT files in as well"* embeds a standard `gate-pack.json` so the exact same ZIP can be imported directly into the companion mobile app **片门 GATE**.

---

### Camera × PC × Mobile: The "片门 GATE" Three-Screen Ecosystem Vision

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="DC-G100D Poster rendered by GATE app" width="270" align="right" />
</p>

This project is built by the same author behind the companion Android photography app **「片门 GATE」** (RAW darkroom, film library, 3D camera showcase & camera diary). Together, **Gate on G100D** + **Gate Toolbox** + **片门 GATE** explore a **Camera × PC × Mobile** creative ecosystem:

1. **Same Film Library Across Camera & Phone:** All **29 curated films** from 片门 GATE are bundled directly inside Gate Toolbox (with precomputed 9×9×9 hardware tables). Frame and shoot with a film look live on your G100D, then develop the `.RW2` RAW file on your phone with the exact same film recipe.
2. **One ZIP, Both Devices:** A firmware package exported from Gate Toolbox (`gate-firmware.json` + `gate-pack.json`) works on your G100D SD card *and* imports directly into 片门 GATE's mobile film library.
3. **Same Real-Camera Recordings:** The 10 CC0 shutter recordings in Gate Toolbox come from the exact same curated audio set prepared for 片门 GATE.
4. **Future Ecosystem Vision:** Looking ahead, we envision a seamless three-screen workflow for compact LUMIX shooters — unified look recipes & tone curves syncing cleanly between camera (`NOVA.CFG` / `MYLUTS.BIN`), desktop toolbox, and mobile RAW darkroom, plus community-shared film + shutter-sound packages so anyone can trade complete "camera personalities" in one file. *(片门 GATE is currently introduced here as part of this ecosystem vision; public mobile release links will be announced separately.)*

<br clear="all" />

---

### Quick Start & Installation (Both Routes Real-Hardware Verified)

> **Target Requirement:** **Panasonic LUMIX DC-G100D (`MC3231`) with stock firmware `V1.5` ONLY.** Do **not** run on any other camera model or firmware version.

Download from **[GitHub Releases (`v0.6.0`)](https://github.com/hhhjames/gate-on-g100d/releases)**:
- **`Gate-Toolbox-0.6-win64.zip`** — Recommended for Windows 10/11 x64 users (portable, no Python needed; contains Gate 0.6, `NOVALUTS.BIN`, 29 GATE films, and 10 shutter recordings).
- **`G100DLDR.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — Standalone SD card files for manual copy or Linux/macOS CLI users.
- **`flash-assets-v1.5-{key,loader,restore}.zip`** — Only needed for **Route B (Persistent Flash)** and `1.53` restoration (3 split 105 MB standard ZIPs containing upstream project-signed containers from `SodaPromise/nova-on-g100d`; SHA-256 verified against `port/installer/flash_manifest.json`).

#### Camera Pre-Flight Setup (Do This First)
1. Confirm camera menu **Version Disp.** shows **Body V1.5** (`DC-G100D`).
2. Set **`Fn4` → `AF/AE LOCK`**, **Photo Style → `Standard`**, and **Economy / Sleep Mode → `OFF`**.
3. On Windows, the first time you connect the camera in service mode (`Fn4 + WB + DISP + ON`), use [Zadig](https://zadig.akeo.ie/) (`Options → List All Devices`) to install **`WinUSB`** on **`04DA:2370`** ONLY (**never** touch `04DA:2372`, which is USB Storage).

---

#### Route A · Temporary RAM Mode (Zero Flash Writes — Start Here!)

Best for your first test. Never writes camera Flash; removing the battery restores 100% stock state immediately.

- **Via Gate Toolbox (GUI):** Open `Gate Toolbox.exe` → **First setup** → choose **Try it first** and follow the 5 guided steps.
- **Via CLI (from repo root):**
  ```powershell
  python -m pip install -r port/installer/requirements.txt

  # 1. Put Gate 0.6 + NOVALUTS.BIN + SHUTTER.SND on the SD card root (replace E:\ with your SD drive)
  Copy-Item dist\gate-0.6\G100DLDR.BIN, dist\gate-0.6\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\

  # 2. Put the SD card back in the camera. Switch OFF, plug USB, hold Fn4 + WB + DISP and switch ON.
  #    Wait 90 seconds, then run (4 resumable rounds, 62 halfwords total):
  python -B port/installer/g100d_installer.py ram
  #    Between rounds: unplug USB -> switch OFF (DO NOT pull battery!) -> hold Fn4+WB+DISP + ON -> plug USB -> wait 90s -> re-run.

  # 3. After round 4 reports "installed": unplug USB -> switch OFF -> switch ON (keep battery in!).
  #    Top of LCD shows "Gate ready" ("Gate 已就绪"). Long-press DISP (0.4 s) to open Gate!
  ```
- **Revert:** Pull the battery for 5 seconds (or run `python -B port/installer/g100d_installer.py ram --undo`).

---

#### Route B · Persistent Flash Mode (`1.51 → 1.52`, Reversible via `1.53`)

Installs a 92-byte Stage-1 SD loader and the project public key (~192 bytes diff) in Flash using Panasonic's own updater. **Survives battery changes**; all future firmware/LUT/sound updates are a **5-second SD card file swap** with zero Flash writes.

> **⚠️ Flash Risk Warning:** The camera writes Flash twice during installation (`1.51` and `1.52`) and once during `1.53` restoration. Power loss or card removal during the update progress bar can permanently brick the camera with no independent unbrick tool. Use a **fully charged (4-bar) battery** and never touch switches, battery, or SD card while updating.

- **Via Gate Toolbox (GUI):**
  1. Download all three `flash-assets-v1.5-{key,loader,restore}.zip` files from Releases and extract their `key/`, `loader/`, `restore/` folders into `data/flash_assets/` (or click **Open the folder** in **First setup → Install**).
  2. Open **First setup** → choose **Install** and follow the 9 guided steps.
- **Via CLI (from repo root, after extracting `flash-assets-v1.5-{key,loader,restore}.zip` into `port/installer/`):**
  ```powershell
  # Step 1 (1.51 Key): Format SD card IN THE CAMERA first, then stage ONLY 1.51 G100DV15.bin in SD root
  python -B port/installer/g100d_installer.py flash-card --step key --sd E:\

  # Step 2: Insert SD card into camera. Enter service mode (Fn4+WB+DISP+ON), wait 90s, run (2 rounds, 32 halfwords):
  python -B port/installer/g100d_installer.py flash-key
  #   Between round 1 & 2: unplug USB -> OFF (keep battery!) -> Fn4+WB+DISP+ON -> plug USB -> wait 90s -> re-run.
  #   After round 2 reports "installed": unplug USB WITHOUT turning off or pulling battery -> press PLAYBACK -> confirm Ver 1.51 -> wait for auto-reboot (~2.5 min).

  # Step 3 (1.52 Loader): Format SD card IN THE CAMERA again, then stage ONLY 1.52 G100DV15.bin in SD root
  python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
  #   Insert SD card -> normal power ON (no service mode) -> press PLAYBACK -> confirm Ver 1.52 -> wait for auto-reboot (~3 min).

  # Step 4: Delete G100DV15.bin from SD card, then copy Gate 0.6 files to SD root:
  Remove-Item E:\G100DV15.bin
  Copy-Item dist\gate-0.6\G100DLDR.BIN, dist\gate-0.6\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
  ```
- **Temporary Disable (No Flash Write):** Rename `G100DLDR.BIN` → `G100DLDR.OFF` (or click **Switch off** in Toolbox → Restore and check). The camera boots 100% stock.
- **Full Factory Restore (`1.53`):** Format SD in-camera, stage `flash-card --step restore --sd E:\` (sole `G100DV15.bin`), normal power ON with full battery, press PLAYBACK, confirm `1.53`, wait for reboot, then delete `G100DV15.bin`.

---

### Real-Hardware Pitfalls & Practical Notes (Read Before Flashing!)

Every item below was hit and solved on a real DC-G100D V1.5 body:

1. **Pressing `PLAYBACK` enters photo viewer instead of prompting `Ver 1.51 / 1.52 / 1.53`:**
   - **Why:** Panasonic's updater silently skips `G100DV15.bin` if **any other `.bin` file** (`G100DLDR.BIN`, `MYLUTS.BIN`, `NOVALUTS.BIN`, `OSD.BIN`) exists in the SD root, or if the SD filesystem has dirty/non-camera entries.
   - **Fix:** Format the SD card **inside the camera**, then place **ONLY ONE `.bin` file (`G100DV15.bin`)** in the root directory.
2. **`USBTimeoutError: [Errno 10060]` during RAM or `flash-key` USB rounds:**
   - **Why:** Service mode (`04DA:2370`) has a limited write budget per boot and needs settling time.
   - **Fix:** Always wait **90 seconds** after entering service mode before writing. If a timeout occurs, **DO NOT pull the battery**: unplug USB → switch `OFF` → hold `Fn4 + WB + DISP` + switch `ON` → plug USB → wait 90 s → re-run. Already-written halfwords remain in standby RAM and are automatically resumed.
3. **Accidentally installing WinUSB on `04DA:2372` instead of `04DA:2370`:**
   - `04DA:2370` = Service mode (needs WinUSB). `04DA:2372` = Normal USB mass storage (keep Windows default driver!).
4. **Pulling the battery during RAM mode or between `flash-key` rounds:**
   - Warm `OFF → ON` (battery stays inside) preserves standby RAM; opening the battery door wipes temporary patches immediately.
5. **Custom shutter sound doesn't play:**
   - Custom sounds replace the **Electronic Shutter (`ESHTR`)** only (mechanical shutter clicks physically). Enable Electronic Shutter and turn **Electronic Shutter Volume** ON in the camera's stock menu, then pick a sound in Gate Settings → Shooting → Shutter sound.
6. **Strict 8.3 filenames in SD root:**
   - G100D RTOS ignores long (>8.3) filenames. Always use exact names: `G100DLDR.BIN`, `NOVALUTS.BIN`, `MYLUTS.BIN`, `SHUTTER.SND`, `NOVA.CFG`, `PROBE.REQ`.
7. **Camera hangs after adding a bad LUT/file (when Flash loader is installed):**
   - Pull the battery, remove the SD card (or rename `G100DLDR.BIN` to `G100DLDR.OFF`), and boot stock. **Never** rush to flash `1.53` just to fix an SD-side hang.
8. **Delete `G100DV15.bin` after `1.52` / `1.53` finishes:**
   - Otherwise pressing PLAYBACK keeps offering the firmware update prompt.

---

### Camera Controls Quick Reference

Long-press **`DISP` (~0.4 s)** to open Gate. Short-press **`DISP`** stays stock.

| Control | Film Page | Tuning Parameter | Full Menu |
|---|---|---|---|
| **Rear Dial / ▲ ▼** | Select film (applies on pause) | Rear dial adjusts value; ▲ ▼ switches parameter | Move row |
| **◀ ▶** | Switch series tab | Adjust value | Change setting |
| **Front Dial** | Jump to tuning (Strength / Warmth / Contrast…) | Switch parameter | Switch menu page |
| **`Fn1`** | Toggle Off / restore film | Reset current parameter | Reset Picture page |
| **`Fn2`** | Pin/unpin to Film Case (片匣) | Reset all tuning for this film | Back |
| **`DISP`** | Open menu; hold to peek clean image | Same | Back to film; hold to peek |
| **`SET` / `PLAY` / Tap image** | Confirm & close | Confirm & close | `SET` select, `PLAY` exit |
| **Half-shutter** | Keep choice, focus & shoot immediately | Same | Same |

Touchscreen: tap a row to load, tap again or tap live view to close; tap top series tabs; vertical swipe scrolls list, horizontal swipe switches series.

---

### Build & Tests (For Developers)

```bash
# 1. Run Gate Toolbox tests (30 tests — card, LUTs, shutter sounds, packages, mock USB)
python -B toolbox/tests/test_toolbox.py

# 2. Run RAM/Flash installer offline tests (17 tests)
python -B port/installer/tests/test_installer.py

# 3. Build Gate 0.6 ARM firmware (requires arm-none-eabi-gcc in ../.toolchain and Python + numpy)
sh port/developer/build.sh standard

# 4. Run Unicorn ARM Cortex-A7 emulated camera tests (78 standard + 39 cache16 = 117 tests)
python -B port/developer/tests/run.py

# 5. Build standalone Windows portable Toolbox (.exe, zero downloads)
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

### Repository Layout

| Path | Description |
|---|---|
| `core/` | Upstream NOVA core sources (`frxncyyy/nova`) |
| `port/` | G100D port (`developer/` ARM firmware & Unicorn tests, `installer/` RAM/Flash host engine & manifest, `docs/` upstream guides, `dist/` upstream baseline) |
| `dist/gate-0.6/` | Prebuilt verified Gate 0.6 `G100DLDR.BIN`, default CC0 `SHUTTER.SND`, and `SHA256SUMS.txt` |
| `toolbox/` | **Gate Toolbox 1.1** desktop webview app (`gate_toolbox.py`, `packs.py`, `luts.py`, `sounds.py`, `card.py`, `films/gate-films.zip`, `web/`, `make_release.py`, `tests/`) |
| `tools/` | Standalone LUT compiler (`make_luts.py`, `lut_fit.py`, `lut_tone.py`), shutter audio processor (`make_sound.py`), 10 CC0 shutter recordings (`shutter/`), OSD viewer (`osd_view.py`) |
| `design/` | Gate UI typography/palette/film-description build sources (`gate_font.py` / `gate_tables.py` inputs) |
| `AGENTS.md` | Structured execution playbook & safety guardrails for AI coding/deployment agents |
| `CHANGES.md` | Full version changelog from `mod 1` through `Gate 0.6 / Toolbox 1.1` |

---

### License & Credits

- **License:** Built on NOVA (`frxncyyy`, `SodaPromise`), licensed under **MIT + Commons Clause** ([`LICENSE`](LICENSE)): source-available, free to use, modify, and share — **commercial sale is strictly prohibited**.
- **Third-Party Notices:** See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`tools/shutter/CREDITS.md`](tools/shutter/CREDITS.md) (10 CC0 shutter recordings), and [`toolbox/films/README.md`](toolbox/films/README.md) (29 CC BY-SA 4.0 / CC BY 4.0 films).
- **Disclaimer:** Independent community project, not affiliated with or endorsed by Panasonic, Leica, Hasselblad, Fujifilm, Nikon, Sony, Canon, Olympus, or Kodak. Brand names describe hardware or recorded cameras only. Use at your own risk.

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 0.6` / 内部版本 `V0.913 mod 8`，配套 **Gate 工具箱 1.1**）是面向 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 深度打磨的社区固件与桌面工具箱，基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 和 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) 演化而来。

> **真机实测确认：** **RAM 临时启动** 与 **Flash 固化（`1.51 → 1.52`）** 两条路线，以及最新的 **Gate 0.6** 固件（实机 `PROBE.TXT` 确认 `HK=01FF`、`SND=050300C0` 声音表定位成功，无任何关机卡死与 SD 卡冲突），均已由作者在真实 DC-G100D V1.5 机身上亲自跑通并日常实拍验证。

---

### Gate 0.6 到底优化了什么？（相比原厂与早期版本的真实体验升级）

Gate 0.6 的每一项改动，都来自作者在真实 DC-G100D 上一轮轮外拍、踩坑、推倒重来后的取舍：

1. **找片靠文字列表，认片靠胶片罐 —— 兼顾效率与仪式感**
   - 系列名排在屏幕顶部像标签页一样一目了然；左侧一次展开 7 卷，每行配有专属色带小胶片罐，当前装上的那一卷大胶片罐立在右下角。
   - 左侧半透明底色向右自然渐淡，**画面右半边始终 100% 干净无遮挡**，换胶片时能直接看清实景色彩变化。
   - 操作方向完全符合直觉：列表是竖的，**上下 / 后拨轮选片**；标签是横的，**左右换系列**；**前拨轮直接调浓度、冷暖、对比、高光、阴影、饱和、颗粒**。
2. **去掉冗余的“五卷”，每卷自带独立调校记忆 + 自定义片匣**
   - 每一卷内置胶片和自定义 LUT 都会自动记住自己的调校参数（最多 40 组，存入 `NOVA.CFG`）。
   - 按 `Fn2` 一键放进/移出顶部第一个标签 **「片匣」**，常拍的几卷抬手就能切到。
3. **坚持“零快门延迟”与“零关机卡死”的底线**
   - 实机测试发现：17³ 软件静态直出会让单张拍照卡住 12–15 秒，而 `0x04DBD87E` 红晕钩子会在拍完照关机时卡死在 `LUMIX` 界面必须扣电池。
   - Gate 0.6 **果断砍掉这两个拖累可用性的坑**，全链路只走 **9×9×9 硬件 ISP LUT**（配合 `tools/lut_fit.py` 感知色差拟合，支持松下 V-Log、富士 F-Log/F-Log2、索尼 S-Log3、佳能 C-Log3、ARRI LogC3 与 Rec.709），拍照、连拍、录像、回放、关机全程零卡顿；短按 `DISP` 保持 100% 原厂切屏（彻底消除防抖图标闪烁）；所有 SD 卡读写严格限定在取景界面（`0x06A41D8C == 1`），绝不与 USB 存取或关机冲突。
4. **真机电子快门声替换（已在 V1.5 真机定位成功）**
   - 彻底弃用生硬的程序合成音，内置 **4 款默认 + 6 款一键可选 = 共 10 台真机 CC0 录音**（徕卡 M11 单张/短版、哈苏 500C、富士 X100S 镜间快门、富士 X-T3、尼康 Z f、索尼 A7 IV、索尼 A7 III、佳能 R10、奥林巴斯 E-PL1）。
   - `tools/make_sound.py` 的 `voice()` 专为相机微型喇叭做过低频泛音重建与响度匹配；同时支持在工具箱里拖入自己的 `mp3 / wav / m4a / flac / ogg` 录音，自动识别每一声快门、拖动波形裁剪起点并试听后写入 `SHUTTER.SND`（最多 8 个）。
5. **Gate 工具箱 1.1 + 自制固件包（安全分享一整套“相机人格”）**
   - Windows 便携单目录双击即用（免装 Python、不联网、中英文随时切换），涵盖更新、快门声、LUT、**固件包**、首次安装（RAM & Flash 全程引导）、恢复与诊断。
   - **自制固件包**：把 Gate、精选 LUT 和快门声打成一个 `.zip`，方便自己存几套方案或分享给同好。打开别人发的固件包时，工具箱会校验全部哈希与数据边界，先预览色带、试听快门声，再决定写入 SD 卡或收进自己的库；**写入卡里的固件程序永远来自工具箱自身，绝不执行外来二进制**。

---

### 相机 × 电脑 × 手机：「片门 GATE」三端联动生态与未来畅想

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="片门 GATE 渲染的 DC-G100D 海报" width="270" align="right" />
</p>

本固件与工具箱和作者的另一款安卓摄影应用 **「片门 GATE」**（RAW 暗房、胶片库、三维机身与相机手帐）师出同门。我们希望围绕 G100D 探索一套 **相机 × 电脑 × 手机三端联动** 的轻量化创作生态：

- **同一套胶片，拍与修无缝衔接**：工具箱直接内置了「片门 GATE」自带的 **29 款胶片**（并预计算好了 9×9×9 相机表，一键加入秒打包）。出门在 G100D 屏幕上看着这套胶片色直接取景直出，回家连手机用同一款胶片冲 `.RW2` RAW，所见即所得。
- **一个固件包，两头都能用**：在工具箱制作「自制固件包」时勾上「附上 LUT 原文件」，导出的同一个 `.zip` 既能给 G100D 装机，也能直接放进手机端「片门 GATE」的胶片库里一键导入，还能解压出标准 `.cube` 给其他软件用。
- **同一批真机快门录音**：工具箱里的 10 台真机快门声，与片门 GATE 共用同一套精剪降噪的 CC0 录音素材。
- **未来畅想**：我们希望把“折腾一台老微单”变成一种更完整的乐趣——未来在相机端（`NOVA.CFG` / `MYLUTS.BIN` / `SHUTTER.SND`）、桌面工具箱与手机暗房之间打通统一的配方规范与分享体验，让摄影同好之间只需互发一个小小的固件包，就能交换一整套胶片配方、影调微调和快门手感。*（此处仅作生态介绍与未来畅想，「片门 GATE」移动端的公开节奏将另行发布。）*

<br clear="all" />

---

### 下载与安装指南（RAM 临时体验 & Flash 固化双路线）

> **硬性前提：仅适用于 Panasonic LUMIX DC-G100D（`MC3231`），机身固件版本 `V1.5`。** 其他型号或固件版本切勿尝试。

前往 **[GitHub Releases (`v0.6.0`)](https://github.com/hhhjames/gate-on-g100d/releases)** 下载：
- **`Gate-Toolbox-0.6-win64.zip`** — Windows 10/11 64 位首选（解压双击 `Gate Toolbox.exe`，免装 Python，内置 Gate 0.6、326 卷 `NOVALUTS.BIN`、29 款片门胶片与 10 款真机快门声）。
- **`G100DLDR.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — 单独的 SD 卡文件（给手动拷卡或 macOS/Linux 用户）。
- **`flash-assets-v1.5-{key,loader,restore}.zip`** — 仅 **路线 B（Flash 固化）** 与 **1.53 恢复原厂** 需要（为方便稳定下载已拆分为 3 个约 105 MB 的标准 ZIP，内含上游 `SodaPromise/nova-on-g100d` 签名的 `key / loader / restore` 三个容器及完整声明，工具会自动核对 SHA-256）。

#### 开始前的机身准备（必做）
1. 在相机菜单「版本显示」确认机身固件为 **V1.5**。
2. 菜单中将 **`Fn4` 设为 `AF/AE LOCK`**、照片格调设为 **「标准」**、**关闭经济/休眠模式**。
3. Windows 首次在工程模式连接相机时，使用 [Zadig](https://zadig.akeo.ie/)（勾选 `Options → List All Devices`），**只给 `04DA:2370` 安装 `WinUSB` 驱动**（千万别选 `04DA:2372`，那是普通读卡器模式）。

---

#### 路线 A · RAM 临时启动（零风险，不写 Flash，强烈建议先跑这一路）

只在相机运行内存中生效，**绝不改写机身闪存**；拔掉电池 5 秒即 100% 恢复原厂。

- **推荐方式（Gate 工具箱图形引导）**：打开 `Gate Toolbox.exe` → **首次安装** → 选 **「先试一次」**，按界面 5 步走完即可。
- **命令行方式**：
  ```powershell
  python -m pip install -r port/installer/requirements.txt

  # 1. 把固件与资源放到 SD 卡根目录（假设 SD 卡盘符为 E:\）
  Copy-Item dist\gate-0.6\G100DLDR.BIN, dist\gate-0.6\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\

  # 2. SD 卡插回相机。关机插 USB 线，按住 Fn4 + WB + DISP 不放并拨到 ON 进入工程模式，
  #    安静等待 90 秒后执行（共 4 轮、62 个半字，可断点续写）：
  python -B port/installer/g100d_installer.py ram
  #    每轮之间：拔线 -> 拨到 OFF（千万别拔电池！）-> 按住 Fn4+WB+DISP 拨 ON -> 插线 -> 等 90 秒 -> 重新执行。

  # 3. 第 4 轮提示 installed 后：拔掉 USB 线 -> 开关拨 OFF 再拨 ON（保持电池在机内）。
  #    屏幕顶部出现「Gate 已就绪」即成功，长按 DISP（0.4 秒）打开 Gate！
  ```
- **撤回**：拔下电池 5 秒，或运行 `python -B port/installer/g100d_installer.py ram --undo`。

---

#### 路线 B · Flash 固化加载器（`1.51 → 1.52`，拔电池不掉，可用 `1.53` 恢复原厂）

通过松下官方升级器分两步向机身 Flash 写入公钥与 **92 字节 Stage-1 SD 加载器**（整包程序差异约 192 字节）。完成后**随便换电池都不会掉固件**，以后升级固件、换 LUT、换快门声只需 **5 秒替换 SD 卡文件**，再也不必碰 Flash。

> **⚠️ 刷写 Flash 风险提示：** 安装会改写两次机身 Flash（`1.51` 与 `1.52`），恢复原厂会改写一次（`1.53`）。**升级进度条期间断电或拔卡可能导致相机永久变砖且目前没有独立救砖手段。** 务必使用 **满电四格电池**，进度条走完自动重启前绝不碰任何开关、电池和 SD 卡。

- **推荐方式（Gate 工具箱图形引导）**：
  1. 从 Release 下载全部三个 `flash-assets-v1.5-{key,loader,restore}.zip`，将其中的 `key`、`loader`、`restore` 三个文件夹解压放进工具箱的 `data/flash_assets/`（可在 **首次安装 → 装进相机** 里点「打开文件夹」）。
  2. 按页面 9 步引导逐步完成，工具箱会自动校验 SHA-256、清理根目录多余 `.bin` 并倒计时等待。
- **命令行方式（将三个 `flash-assets-v1.5-{key,loader,restore}.zip` 解压至 `port/installer/` 后）**：
  ```powershell
  # 第 1 步（1.51 写入项目公钥）：先在相机内格式化 SD 卡！再仅写入 1.51 升级包：
  python -B port/installer/g100d_installer.py flash-card --step key --sd E:\

  # 第 2 步：卡插回相机，进工程模式（Fn4+WB+DISP+ON），等 90 秒，分 2 轮写入临时公钥（32 个半字）：
  python -B port/installer/g100d_installer.py flash-key
  #   第 1 轮后：拔线 -> OFF（不拔电池！）-> Fn4+WB+DISP+ON -> 插线 -> 等 90 秒 -> 再跑一次。
  #   第 2 轮显示 installed 后：拔掉 USB 线（不关机、不拔电池！）-> 直接按【▶ 回放键】-> 确认升级到 Ver 1.51 -> 等自动重启（约 2.5 分钟）。

  # 第 3 步（1.52 写入 92 B SD 加载器）：再次在相机内格式化 SD 卡！再仅写入 1.52 升级包：
  python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
  #   卡插回相机 -> 正常开机（无需工程模式）-> 按【▶ 回放键】-> 确认升级到 Ver 1.52 -> 等自动重启（约 3 分钟）。

  # 第 4 步：删掉卡根目录的 G100DV15.bin，拷入 Gate 0.6 文件即可：
  Remove-Item E:\G100DV15.bin
  Copy-Item dist\gate-0.6\G100DLDR.BIN, dist\gate-0.6\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
  ```
- **临时回到原厂（不动 Flash）**：把 SD 卡根目录的 `G100DLDR.BIN` 改名为 `G100DLDR.OFF`（或在工具箱「恢复与诊断」点「停用」），开机即 100% 原厂系统。
- **彻底恢复原厂 Flash（`1.53`）**：相机内格式化 SD 卡 → 工具箱点「准备恢复卡」或运行 `flash-card --step restore --sd E:\` → 满电正常开机按回放键确认 `1.53` → 重启后删掉 `G100DV15.bin`。

---

### 操作实施过程中的注意事项与真机踩坑清单（强烈建议通读）

下面每一条都是我们在真机 DC-G100D V1.5 上真实踩过、定位并彻底解决的坑：

1. **【最高频坑】按回放键直接进了看照片界面，死活不弹 `Ver 1.51 / 1.52 / 1.53` 升级提示？**
   - **根因**：松下官方升级器对 SD 卡根目录非常挑剔——只要根目录里同时存在**任何其他 `.bin` 文件**（如 `G100DLDR.BIN`、`MYLUTS.BIN`、`NOVALUTS.BIN`、`OSD.BIN`），或文件系统存在脏目录项，升级器就会静默忽略 `G100DV15.bin`。
   - **解法**：**先在相机里格式化 SD 卡**，再往根目录**只放唯一一个 `G100DV15.bin`**（不要留任何其他 `.bin`）。如果 `1.51` 时卡没清干净，千万别拔电池，用另一张干净卡或拨开关 `OFF → ON`（不断电热待机能保住内存里的临时公钥）再试。
2. **【高频坑】USB 写入 RAM / `flash-key` 报 `USBTimeoutError: [Errno 10060]` 超时？**
   - **根因**：工程模式每次启动都有有限的写入预算，且刚进工程模式时 USB 服务尚未完全稳定。
   - **解法**：进入工程模式后务必**安静等待 90 秒**再写入。中途超时**绝不要拔电池**：拔掉 USB 线 → 电源拨 `OFF` → 按住 `Fn4 + WB + DISP` 拨 `ON` → 插 USB 线 → 等 90 秒 → 重新执行同一命令。之前写好的半字都安全留在待机内存里，会自动跳过续写。
3. **Zadig 装错设备导致读卡器失效**：
   - `04DA:2370` 是工程模式（装 `WinUSB`）；`04DA:2372` 是正常 USB 存储（**绝对不要动**）。
4. **RAM 模式下“关机”与“拔电池”的区别**：
   - 保持电池在机身内拨动电源开关 `OFF → ON` 可以正常重启并保留内存补丁；一旦打开电池仓或长时间深度休眠，RAM 补丁就会清零。验证无误后建议走路线 B 固化到 Flash。
5. **自定义快门声没响？**
   - 仅支持替换 **电子快门（ESHTR）** 声音（机械快门是物理帘幕发声，软件无法屏蔽）。请确认相机已切到电子快门，且原厂菜单里的**电子快门音量**已打开，再到 Gate 菜单「拍摄 → 快门声」选择即可。
6. **SD 卡根目录文件必须严格遵循 8.3 短文件名**：
   - G100D 的 RTOS 文件系统会静默拒绝长文件名。务必保持标准大写短名：`G100DLDR.BIN`、`NOVALUTS.BIN`、`MYLUTS.BIN`、`SHUTTER.SND`、`NOVA.CFG`、`PROBE.REQ`（不要改成长名字）。
7. **装了 Flash 加载器后如果某次卡死，千万别急着刷 `1.53`**：
   - 99% 是 SD 卡里的 LUT/声音/配置异常导致。直接扣电池、取出 SD 卡（或删掉/改名 `G100DLDR.BIN`）再开机，只要原厂系统能正常启动，Flash 里的 92 字节加载器就是完全健康的。
8. **`1.52` / `1.53` 升级完成后记得删掉 `G100DV15.bin`**：
   - 不删掉的话，每次按回放键都可能再次弹出固件更新确认。

---

### 相机按键速查

长按 **`DISP`（约 0.4 秒）** 打开 Gate；短按 **`DISP`** 保持相机原厂切屏。

| 按键 | 胶片页 | 调一项数值 | 菜单 |
|---|---|---|---|
| **后拨轮、▲ ▼** | 上下选片，停手生效 | 后拨轮改数值，▲ ▼ 换一项 | 上下选行 |
| **◀ ▶** | 换顶部系列标签 | 改数值 | 改这一行 |
| **前拨轮** | 去调浓度、冷暖、对比… | 换一项 | 换页 |
| **`Fn1`** | 原图 / 回到刚才那卷 | 这一项归零 | “画面”页归零 |
| **`Fn2`** | 放进片匣 / 从片匣取出 | 这一卷全部归零 | 返回 |
| **`DISP`** | 进菜单；按住看原图 | 同左 | 回胶片；按住看画面 |
| **`SET`、`PLAY`、点画面** | 完成 | 完成 | `SET` 选定，`PLAY` 退出 |
| **半按快门** | 保留选择，直接对焦拍照 | 同左 | 同左 |

---

<a id="for-ai-agents--给-ai-agent-的操作指南"></a>

## For AI Agents · 给 AI Agent 的操作指南

如果你是用户直接发来本仓库链接的 AI Agent（如 Claude、Antigravity、Cursor、Codex 等），请**先完整阅读根目录的 [`AGENTS.md`](AGENTS.md)**，里面整理好了：
- 执行前必须核对的硬件/安全红线（机型、V1.5 确认、满电确认、禁止擅自刷 Flash）；
- RAM 临时路线与 Flash 固化路线（`1.51 → 1.52` 及 `1.53` 恢复）的标准状态机命令与卡点排查；
- `PROBE.TXT` 诊断字段判读规则（`FW=0150,0150`、`HK=01FF`、`SND!=00000000`）；
- LUT / 快门声打包、工具箱构建与固件二次开发的硬约束（禁止回加 `0x04DBD87E`、禁止 17³ 软件直出、改中文后必跑 `gate_font.py` 等）。

---

## 开源许可与致谢

- **许可证**：基于 `frxncyyy` 的 **NOVA** 与 `SodaPromise` 的 **nova-on-g100d**，采用 **MIT + Commons Clause**（见 [`LICENSE`](LICENSE)）：**源码公开、免费使用、允许修改与分享，严禁商业出售**。
- **第三方声明**：详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)、[`tools/shutter/CREDITS.md`](tools/shutter/CREDITS.md)（10 段 CC0 真机快门录音来源）及 [`toolbox/films/README.md`](toolbox/films/README.md)（29 款 CC BY-SA 4.0 / CC BY 4.0 片门胶片来源）。
- **免责声明**：本项目为独立社区开源作品，与松下（Panasonic / LUMIX）、徕卡、哈苏、富士、尼康、索尼、佳能、奥林巴斯、柯达等任何厂商无关。所有品牌名称仅作客观说明。使用与刷机风险自负。
