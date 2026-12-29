<h1 align="center">Gate on G100D</h1>

<p align="center">
  <strong>Gate 1.0 · Fullscreen EVF &amp; LCD Real-Time LUT Firmware, 73 G100D-Calibrated Master LUTs, Global Burst-Safe Grain Switch, Unified Fn2 Back + Touch Favorite Pill, 6 Pixel-Art Camera-Bag Themes, 65:24 XPan Guide, Real Shutter Sounds &amp; Toolbox 1.5 for Panasonic LUMIX DC-G100D (V1.5)</strong><br />
  专为松下 LUMIX DC-G100D（机身固件 V1.5）打造的 1.0 正式版社区固件：EVF 1024×768 全屏居中适配、全局颗粒一键开关（连拍不卡）、Fn2 统一返回 + 触屏片匣收藏、73 款大师精选防断层 LUT、片门六大相机包像素材质主题、哈苏 65:24 XPan 构图框、真机快门声与工具箱 1.5（SD 卡实时增删 LUT + 傻瓜式引导）
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#简体中文"><b>简体中文</b></a> ·
  <a href="#gate-10-highlights--gate-10-核心升级"><b>Gate 1.0 Highlights / 核心升级</b></a> ·
  <a href="#for-ai-agents--给-ai-agent-的操作指南"><b>AI Agent Playbook (AGENTS.md)</b></a> ·
  <a href="https://github.com/hhhjames/gate-on-g100d/releases"><b>Downloads / 下载</b></a>
</p>

<p align="center">
  <img alt="Camera" src="https://img.shields.io/badge/Camera-LUMIX%20DC--G100D%20(V1.5)-14160c?style=flat-square" />
  <img alt="Release" src="https://img.shields.io/badge/Gate-1.0%20(V0.913%20mod%2012)-d7ff3e?style=flat-square&labelColor=1b1d1a" />
  <img alt="Toolbox" src="https://img.shields.io/badge/Toolbox-1.5%20Portable-232521?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/Tests-136%2F136%20PASS-2ea043?style=flat-square" />
  <img alt="Hardware Verified" src="https://img.shields.io/badge/Real%20Hardware-RAM%20%26%20Flash%20Verified-2ea043?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center">
  <img src="docs/media/gate10-evf-and-ux.jpg" alt="Gate 1.0 LCD (960x640) & EVF (1024x768) Fullscreen, Touch Favorite Pill & Global Grain Master Switch" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-bag-themes-menu.jpg" alt="Gate 1.0 Full-Screen Studio Menu with 6 Tactile GATE Camera-Bag Themes & 3:2 Live View Cutout" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-hasselblad-xpan.jpg" alt="Gate 1.0 Hasselblad Series & 65:24 XPan Frame Guide" width="49%" />
  &nbsp;
  <img src="docs/media/gate09-lut-calibration.jpg" alt="Gate 1.0 G100D 9x9x9 Hardware Anti-Banding & Anti-Cast Proof Sheet" width="49%" />
</p>

---

<a id="english"></a>

## English

### What Is Gate on G100D?

**Gate on G100D** (`Gate 1.0` / internal `V0.913 mod 12`, paired with **Gate Toolbox 1.5**) is the 1.0 release of a deeply refined community film-emulation firmware & desktop toolkit for the **Panasonic LUMIX DC-G100D (MC3231, stock firmware V1.5)**, built on top of [`frxncyyy/nova`](https://github.com/frxncyyy/nova) and [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d).

> **Hardware & Emulation Verified:** Both installation routes — **Temporary RAM mode** and **Persistent Flash mode (`1.51 → 1.52`, reversible via `1.53`)** — have been personally verified on a real retail DC-G100D V1.5 body (`HK=01FF`, electronic shutter sound table `SND=050300C0`, zero shutdown freeze, zero SD deadlock). **Gate 1.0** passes **136 / 136 automated tests** (87 ARM Cortex-A7 Unicorn emulation + 32 Gate Toolbox 1.5 + 17 Installer), keeps peak frame latency at **5.8 M instructions** (< 6.0 M budget), and has **0 missing CJK glyphs** across the entire UI + all 73 bundled master LUTs + 29 GATE films.

---

<a id="gate-10-highlights--gate-10-核心升级"></a>

### What's New in Gate 1.0 (`v1.0.0`) + Gate Toolbox 1.5

| Dimension | Before (`v0.6.0` / `v0.9.0`) | Gate 1.0 (`v1.0.0`) + Toolbox 1.5 |
|---|---|---|
| **EVF `1024×768` Fullscreen Support** | Menu sat top-left (`960×640`) inside the `1024×768` OLED EVF, leaving bottom/right strips uncovered | **Auto-detects EVF `1024×768` vs LCD `960×640`** from the shared OSD buffer, centers Gate cleanly at `(32, 64)`, seamlessly extends all 7 themes edge-to-edge across `1024×768`, adapts live-view frame guides & toast chip, and restores all `768` rows cleanly on close. |
| **Global Grain Master Switch (Burst-Safe)** | Only per-film grain; built-in films with default grain slowed continuous burst writing (`39 MiB` OEM JPEG pass) | Restored **Global Grain (`DISP → Picture → Global grain`)**: `Per-film / All Off / All Low / All Med / All High` (persisted in `NOVA.CFG`). Set **`All Off`** once to guarantee zero grain slowdown across every film during burst shooting! |
| **Unified `Fn2` Back + Touch Favorite Pill** | `Fn2` had dual meaning (add/remove My Case on Film page, reset all on Adjust, Back in Menu) | **`Fn2` is now strictly unified Back everywhere** (`Mixer → Studio Menu → Film Page → Close`, and `Adjust → Film Page → Close`). Favoriting into **My Case (片匣)** moves to a dedicated bottom-right **touch pill (`+ 放进片匣` / `已在片匣`)** right beside the 35mm canister! |
| **Tasteful Naming & 73 Master LUTs** | 65 LUTs with a few casual/colloquial category names (`富士神配方`, `徕卡德味`, etc.) | Renamed every category cleanly (**哈苏影调 / 徕卡色彩 / 富士胶片 / 理光 GR / 森山大道 / 机型色彩 / 电影色调 / 摄影大师 / 日系清透 / 经典胶卷**) and expanded to **73 zero-duplicate G100D-calibrated master LUTs** (mean `0.95 ΔE`, 0 highlight reversals), adding **Fujifilm Eterna**, **Acros + Red**, **Reggie's Portra**, **GR Cross Process**, **Sony Creative Look IN**, **Paris, Texas**, **Alex Webb**, and **Kodak Gold 200 Master**! |
| **Gate Toolbox 1.5 Live SD LUT Manager & Beginner Guides** | Adding/removing one LUT required repacking everything from PC | **Live SD Card LUT & Film Manager** directly on the LUT tab: auto-reads `SD:\MYLUTS.BIN`, standalone `.CUB`/`.VLT` files, and `NOVALUTS.BIN` built-in films — **1-click remove** any single LUT or series (lossless repack w/ automatic `BACKUP_LDR` backup!) or **append new LUTs without wiping existing card LUTs**. Added collapsible **foolproof step-by-step tutorials** & Gate 1.0 camera key cheat sheet. |
| **Phone 「片门 GATE」 → G100D Direct LUT Transfer** | Required PC Toolbox or manual file copy | Companion Android app **「片门 GATE」** now supports **USB-C OTG / SD Card Reader direct transfer** (`Send LUT to G100D` inside Film Library): converts any `.cube`/`.vlt` to a fast `17³` FAT 8.3 `.CUB` with UTF-8 `TITLE` straight into `SD:\LUTS\` for instant camera auto-read (G100D stock V1.5 Wi-Fi is hardware read-only). |

<p align="center">
  <img src="docs/media/gate09-real-boxes-20.jpg" alt="Gate 1.0 Authentic 35mm Retail Film Box Fronts" width="46%" />
  &nbsp;
  <img src="docs/media/toolbox-sounds.jpg" alt="Gate Toolbox Shutter Sound Waveform Trimmer" width="49%" />
</p>

---

### Complete 73-LUT Master Library (10 Clean Series, Built Into Gate 1.0)

All 73 LUTs live inside `dist/gate-1.0/MYLUTS.BIN`, `toolbox/films/world-luts.zip`, and the pre-built **`Gate1.0-World-Master-73-LUT-Pack.zip`** (~4.8 MB — ready to write straight to your G100D SD card *or* import directly into mobile **「片门 GATE」**):

1. **哈苏影调 · Hasselblad Medium Format (6):** `哈苏 自然色` (HNCS), `哈苏 人像` (HNCS Portrait), `哈苏 XPan 彩` (Nordic 65:24 Color), `哈苏 XPan 黑白` (Orange-Filter Architectural B&W), `哈苏 鲜艳` (HNCS Vivid), `飞思 商业色` (Phase One IQ4 Editorial)
2. **徕卡色彩 · Leica Color & Monochrom (6):** `徕卡 M9 CCD`, `徕卡 经典` (Classic), `徕卡 永恒` (Eternal), `徕卡 当代` (Contemporary), `徕卡 黄铜` (Brass), `徕卡 硒调黑白` (M11 Monochrom Selenium)
3. **富士胶片 · Fujifilm Simulations & Recipes (10):** `经典负片 NC`, `怀旧负片 NN`, `经典正片 CC`, `富士 Reala Ace`, `富士 Eterna` (Cinema), `富士 Acros 红` (Acros + Red Filter), `富士 雷吉人像` (Reggie's Portra), `富士 古巴负片` (Classic Cuban Neg), `富士 太平洋蓝` (Pacific Blues), `富士 盛夏暖阳` (Bright Summer)
4. **理光 GR · Ricoh GR Street (6):** `GR 正片` (Positive), `GR 负片` (Negative), `GR 高对比黑白` (Hi-Contrast B&W), `GR 复古` (Retro), `GR 漂白` (Bleach Bypass), `GR 跨冲` (Cross Process)
5. **森山大道 · Daido Moriyama (4):** `森山 挑衅黑白` (Provoke B&W), `森山 新宿彩色` (Shinjuku Color), `森山 暗夜霓虹` (Shinjuku Night Neon), `森山 闪光街拍` (Flash Snap 28mm)
6. **机型色彩 · Camera Brand Signatures (7):** `索尼 电影感` (Sony S-Cinetone), `索尼 FL 胶片` (Creative Look FL), `索尼 IN 日系` (Creative Look IN), `尼康 RED 影调` (Nikon × RED CineBias), `佳能 人像` (Canon EOS Portrait), `松下 S9 日常` (Lumix S9 Street), `适马 粉蓝` (Sigma fp Powder Blue)
7. **电影色调 · Cinema Print & Auteur (9):** `柯达 2383 暖` (D55), `柯达 2383 冷` (D65), `柯达 2393 复古`, `ARRI 自然影调` (Alexa Reveal), `16mm 胶片感` (CinePrint16), `德州 巴黎` (Paris, Texas / Robby Müller), `花样年华` (WKW 2000), `堕落天使` (Fallen Angels 1995), `韦斯安德森` (Storybook Pastel)
8. **摄影大师 · Master Photographers (8):** `莱特 纽约` (Saul Leiter), `艾格尔斯顿` (William Eggleston), `斯蒂芬 肖尔` (Stephen Shore), `恩斯特 哈斯` (Ernst Haas), `托德 希多` (Todd Hido), `格雷格 霓虹` (Greg Girard), `何藩 夕照` (Fan Ho Chiaroscuro), `亚历克斯 韦伯` (Alex Webb Tropical Light)
9. **日系清透 · Japanese Airy & Coastal (7):** `滨田英明 蓝` (Hideaki Hamada), `川内伦子 微光` (Rinko Kawauchi), `樱花 柔粉` (Sakura Soft Pastel), `镰仓 夏日` (Kamakura Summer), `东京 胶片夜` (Tokyo Film Night), `奥山由之` (Yoshiyuki Okuyama), `京都 抹茶雾` (Kyoto Matcha Mist)
10. **经典胶卷 · Classic & Cult Film Stocks (10):** `柯达 金 200` (Kodak Gold 200 Master), `富士 400H` (Pro 400H), `富士 Natura` (Natura 1600), `宝丽来 SX-70`, `Lomo 紫调` (LomoChrome Purple), `圣诞彩负 100` (SantaColor / Aerocolor IV), `哈曼 凤凰 200` (Harman Phoenix), `Lomo 都市灰绿` (Metropolis), `东德 NC500` (ORWO Wolfen), `意大利 P30` (Ferrania P30)

---

### Camera × PC × Mobile: The "片门 GATE" Three-Screen Ecosystem

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="DC-G100D Poster rendered by GATE app" width="270" align="right" />
</p>

**Gate on G100D** is built by the same author behind the companion Android photography app **「片门 GATE」** (RAW darkroom, film library, 3D camera showcase & camera diary). In Gate 0.9, the camera–PC–phone bridge goes even deeper:

1. **Same 6 Tactile Camera-Bag Themes on Phone & Camera:** All 6 tactile camera-bag themes from 「片门 GATE」 (`Leather`, `Camera Bag`, `Dot Matrix`, `Jewelry Box`, `Straw Bag`, `Cake Box`) now live right on your G100D's 960×640 screen as handcrafted 16-colour pixel art!
2. **Same Film Library Across Camera & Phone:** Both the **65 G100D-calibrated master LUTs** and the **29 original films of 片门 GATE** are bundled in Gate Toolbox 1.4 with precomputed anti-banding 9×9×9 tables. Shoot with a look live on your G100D, then develop the `.RW2` RAW on your phone with the exact same recipe.
3. **One Firmware Package ZIP, Both Devices:** `Gate0.9-世界大师精选65款完整包.zip` (and any custom package exported from Gate Toolbox with *"Put the LUT files in as well"*) installs onto your G100D SD card *and* imports directly into 「片门 GATE」's mobile film library.
4. **Same 10 Real-Camera CC0 Shutter Recordings:** Shared curated audio set across camera and phone (`Leica M11`, `Hasselblad 500C`, `X100S`, `X-T3`, `Nikon Z f`, `Sony A7 IV / III`, `Canon R10`, `Olympus E-PL1`).

<br clear="all" />

---

### Quick Start & Installation (Both Routes Real-Hardware Verified)

> **Target Requirement:** **Panasonic LUMIX DC-G100D (`MC3231`) with stock firmware `V1.5` ONLY.** Do **not** run on any other camera model or firmware version.

Download from **[GitHub Releases (`v1.0.0`)](https://github.com/hhhjames/gate-on-g100d/releases)**:
- **`Gate-Toolbox-1.0-win64.zip`** — Recommended for Windows 10/11 x64 users (portable Toolbox 1.5, zero Python needed; contains Gate 1.0, `NOVALUTS.BIN`, 73 master LUTs, 29 GATE films, live SD LUT manager, beginner step-by-step guides & 10 shutter recordings).
- **`Gate1.0-World-Master-73-LUT-Pack.zip`** — All-in-one shareable package (Gate 1.0 + all 73 calibrated master LUTs w/ retro box art + 4 real shutter sounds; drop into Toolbox → Packages or import into mobile 「片门 GATE」).
- **`G100DLDR.BIN` / `MYLUTS.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — Standalone SD card files for direct copy (upgrading from Gate 0.6/0.9 with Flash loader installed takes 5 seconds: just replace these files on your SD card, zero Flash writes!).
- **`flash-assets-v1.5-{key,loader,restore}.zip`** (on **[v0.6.0 Release](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0)**) — Only needed once for **Route B (Persistent Flash `1.51 → 1.52`)** and `1.53` factory restoration.

#### Camera Pre-Flight Setup
1. Confirm camera menu **Version Disp.** shows **Body V1.5** (`DC-G100D`).
2. Set **`Fn4` → `AF/AE LOCK`**, **Photo Style → `Standard`**, and **Economy / Sleep Mode → `OFF`**.
3. On Windows, the first time you connect the camera in service mode (`Fn4 + WB + DISP + ON`), use [Zadig](https://zadig.akeo.ie/) (`Options → List All Devices`) to install **`WinUSB`** on **`04DA:2370`** ONLY (**never** touch `04DA:2372`, which is USB Storage).

---

#### Route A · Temporary RAM Mode (Zero Flash Writes — Start Here!)

Never writes camera Flash; removing the battery for 5 seconds restores 100% stock state immediately.

- **Via Gate Toolbox (GUI):** Open `Gate Toolbox.exe` → **First setup** → choose **Try it first** and follow the 5 guided steps.
- **Via CLI (from repo root):**
  ```powershell
  python -m pip install -r port/installer/requirements.txt

  # 1. Copy Gate 1.0 + 73-LUT MYLUTS.BIN + NOVALUTS.BIN + SHUTTER.SND to SD root (replace E:\ with your SD drive)
  Copy-Item dist\gate-1.0\G100DLDR.BIN, dist\gate-1.0\MYLUTS.BIN, dist\gate-1.0\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\

  # 2. Insert SD card -> OFF -> plug USB -> hold Fn4 + WB + DISP + ON -> wait 90 seconds -> run (4 resumable rounds):
  python -B port/installer/g100d_installer.py ram
  #    Between rounds: unplug USB -> OFF (DO NOT pull battery!) -> Fn4+WB+DISP+ON -> plug USB -> wait 90s -> re-run.

  # 3. After round 4 reports "installed": unplug USB -> OFF -> ON (keep battery in!).
  #    LCD shows "Gate ready" ("Gate 已就绪"). Long-press DISP (0.4 s) to open Gate!
  ```
- **Revert:** Pull the battery for 5 seconds (or run `python -B port/installer/g100d_installer.py ram --undo`).

---

#### Route B · Persistent Flash Mode (`1.51 → 1.52`, Reversible via `1.53`)

Installs a 92-byte Stage-1 SD loader and the project public key (~192 bytes diff) in Flash via Panasonic's own updater. **Survives battery changes**; all future firmware/LUT/sound updates are a **5-second SD file swap** with zero Flash writes.

> **⚠️ Flash Risk Warning:** Power loss or card removal during the `1.51 / 1.52 / 1.53` update bar can permanently brick the camera with no independent unbrick tool. Always use a **fully charged (4-bar) battery** and never touch switches, battery, or SD card while updating.

- **Via Gate Toolbox (GUI):** Place extracted `key/`, `loader/`, `restore/` folders (from `flash-assets-v1.5-{key,loader,restore}.zip` in `v0.6.0` Release) into `data/flash_assets/`, then open **First setup → Install** and follow the 9 guided steps.
- **Via CLI (from repo root):**
  ```powershell
  # Step 1 (1.51 Key): Format SD card IN THE CAMERA first, then stage ONLY 1.51 G100DV15.bin
  python -B port/installer/g100d_installer.py flash-card --step key --sd E:\

  # Step 2: Service mode (Fn4+WB+DISP+ON), wait 90s, run 2 rounds (32 halfwords):
  python -B port/installer/g100d_installer.py flash-key
  #   After round 2 reports "installed": unplug USB WITHOUT turning off -> press PLAYBACK -> confirm Ver 1.51 -> wait for reboot (~2.5 min).

  # Step 3 (1.52 Loader): Format SD card IN THE CAMERA again, stage ONLY 1.52 G100DV15.bin
  python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
  #   Normal power ON -> press PLAYBACK -> confirm Ver 1.52 -> wait for reboot (~3 min).

  # Step 4: Delete G100DV15.bin and copy Gate 1.0 files (including the 73-LUT MYLUTS.BIN) to SD root:
  Remove-Item E:\G100DV15.bin
  Copy-Item dist\gate-1.0\G100DLDR.BIN, dist\gate-1.0\MYLUTS.BIN, dist\gate-1.0\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
  ```
- **Temporary Stock Boot (No Flash Write):** Rename `G100DLDR.BIN` → `G100DLDR.OFF` (or click **Switch off** in Toolbox).
- **Full Factory Restore (`1.53`):** Format SD in-camera → `flash-card --step restore --sd E:\` → full battery → normal power ON → press PLAYBACK → confirm `1.53` → wait for reboot → delete `G100DV15.bin`.

---

### Real-Hardware Pitfalls & Practical Notes

1. **Pressing `PLAYBACK` enters photo viewer instead of prompting `Ver 1.51 / 1.52 / 1.53`:** Format the SD card **inside the camera** and place **ONLY ONE `.bin` file (`G100DV15.bin`)** in root (any extra `.bin` causes Panasonic's updater to silently skip it).
2. **`USBTimeoutError: [Errno 10060]` during RAM or `flash-key` rounds:** Always wait **90 seconds** after entering service mode. On timeout, **DO NOT pull the battery** — unplug USB → switch `OFF` → `Fn4 + WB + DISP + ON` → plug USB → wait 90 s → re-run (resumes automatically).
3. **Zadig driver:** Install `WinUSB` on **`04DA:2370`** ONLY; never touch `04DA:2372` (USB storage).
4. **Custom shutter sounds:** Replace **Electronic Shutter (`ESHTR`)** only; turn Electronic Shutter & Electronic Shutter Volume ON in camera menu, then select a sound in `DISP → Shoot → Shutter sound`.
5. **Strict 8.3 filenames:** Keep exact uppercase names in SD root (`G100DLDR.BIN`, `NOVALUTS.BIN`, `MYLUTS.BIN`, `SHUTTER.SND`, `NOVA.CFG`, `PROBE.REQ`, plus any direct-drop `MYLOOK.CUB` / `CINEMA.VLT`).
6. **SD-side hang recovery (with Flash loader):** Never rush to flash `1.53`! Pull the battery, remove the SD card or rename `G100DLDR.BIN` → `G100DLDR.OFF` to boot 100% stock.
7. **Delete `G100DV15.bin`** from SD root immediately after `1.52` or `1.53` finishes.

---

### Camera Controls Quick Reference

Long-press **`DISP` (~0.4 s)** to open Gate. Short-press **`DISP`** stays 100% stock.

| Control | Film Page | Tuning Parameter | Full Studio Menu |
|---|---|---|---|
| **Rear Dial / ▲ ▼** | Select film (applies on pause) | Rear dial adjusts value; ▲ ▼ switches parameter | Move row |
| **◀ ▶** | Switch series tab | Adjust value | Change setting |
| **Front Dial** | Jump to tuning (Strength / Warmth / Contrast…) | Switch parameter | Switch menu tab |
| **`Fn1`** | Toggle Off / restore film | Reset current parameter | Reset Picture tab |
| **`Fn2`** | **Unified Back → Close Gate** | **Unified Back → Film Page** (values kept) | **Unified Back** (`Mixer → Menu → Film`) |
| **`DISP`** | Open Studio Menu; hold to peek original | Same | Back to film; hold for clean full-screen live view |
| **`SET` / `PLAY` / Tap image** | Confirm & close | Confirm & close | `SET` toggle/dial, `PLAY` / tap live cutout exits |
| **Touch shortcuts** | **Bottom-right `+ 放进片匣` pill = favorite**; **tap canister = instant A/B original** | Swipe dial tape | Tap tabs/rows; tap 3:2 live cutout to shoot |

---

### Build & Tests (For Developers)

```bash
# 1. Build Gate 1.0 ARM firmware (requires arm-none-eabi-gcc in ../.toolchain and Python + numpy)
python -B port/developer/s9_bridge/gate_font.py
python -B port/developer/s9_bridge/arm.py standard

# 2. Run Unicorn ARM Cortex-A7 emulated camera tests (87 tests, peak < 6.0 M instructions)
python -B port/developer/tests/run.py standard

# 3. Run Gate Toolbox 1.5 tests (32 tests) & Installer offline tests (17 tests)
python -B toolbox/tests/test_toolbox.py
python -B port/installer/tests/test_installer.py

# 4. Regenerate 73 calibrated world LUTs + precomputed anti-banding tables
python -B tools/gen_world_luts.py
python -B toolbox/films/make_tables.py

# 5. Build standalone Windows portable Toolbox 1.5 (.exe, zero downloads)
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

### Repository Layout

| Path | Description |
|---|---|
| `core/` | Upstream NOVA core sources (`frxncyyy/nova`) + anti-cast `cube.c` direct `.CUB`/`.VLT` converter |
| `port/` | G100D port (`developer/` ARM firmware, EVF `1024×768` + global grain + `Fn2` back + touch favorite pill, `gate_box.inc`, `gate_bag.inc`, 87 Unicorn tests; `installer/` RAM/Flash host engine & manifest) |
| `dist/gate-1.0/` | Prebuilt verified Gate 1.0 `G100DLDR.BIN`, 73-LUT `MYLUTS.BIN`, default CC0 `SHUTTER.SND`, `SHA256SUMS.txt` |
| `toolbox/` | **Gate Toolbox 1.5** desktop app (live SD card LUT manager, foolproof guides, `packs.py`, `luts.py`, `sounds.py`, `card.py`, `films/world-luts.zip`, `films/gate-films.zip`, `web/`, `make_release.py`, `tests/`) |
| `tools/` | Anti-banding LUT fitter (`lut_fit.py`), 73-LUT OKLab generator (`gen_world_luts.py`), tactile bag pixel-art extractor (`gen_bag_themes.py`), `GBOX` box encoder (`lut_box.py`), `make_luts.py`, `make_sound.py`, 10 CC0 shutter recordings (`shutter/`) |
| `AGENTS.md` | Structured execution playbook & safety guardrails for AI coding/deployment agents |
| `CHANGES.md` | Full version changelog from `mod 1` through `Gate 1.0 / Toolbox 1.5` |

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 1.0` / 内部版本 `V0.913 mod 12`，配套 **Gate 工具箱 1.5**）是面向 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 打造的 1.0 正式版社区胶片固件与桌面工具箱，基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 与 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) 演化而来。

> **真机与仿真双重验证：** **RAM 临时启动** 与 **Flash 固化（`1.51 → 1.52`，可 `1.53` 恢复原厂）** 两条路线均已在真实 DC-G100D V1.5 机身上实拍跑通（`HK=01FF`、`SND=050300C0` 声音表定位成功，零关机卡死、零 SD 卡冲突）；**Gate 1.0** 全量通过 **136 / 136 项自动化测试**（87 项 ARM Unicorn 仿真 + 32 项工具箱 1.5 + 17 项安装器），峰值单步指令稳在 **5.8 M**（< 6.0 M 响应红线），全部 UI + 73 款大师 LUT + 29 款片门胶片中文字形 **0 缺失**。

---

### Gate 1.0（`v1.0.0`）+ 工具箱 1.5 核心升级

| 维度 | 之前版本（`v0.6.0` / `v0.9.0`） | Gate 1.0（`v1.0.0`）+ 工具箱 1.5 正式版 |
|---|---|---|
| **EVF 1024×768 全屏居中适配** | 在 4:3 的 EVF 取景器中菜单偏左上角（仅占 `960×640`），底部与右侧留空 | **自动识别 EVF `1024×768` 与 LCD `960×640`**：取景器中自动居中于 `(32, 64)` 并将全部 7 套材质皮肤无缝铺满整个 `1024×768` 视野，构图框与顶部提示条同步居中适配，关闭菜单完整恢复 768 行原厂画面。 |
| **全局颗粒统一开关（连拍救星）** | 仅支持单卷调节颗粒，切回内置带颗粒胶片时连拍写卡变慢 | 回归并升级 **`DISP → 画面 → 全局颗粒`**（`按胶片 / 全部关闭 / 全部弱 / 全部中 / 全部强`，自动存进 `NOVA.CFG`）。选 **「全部关闭」** 一键关闭全部胶片颗粒，连拍写卡丝滑不卡顿！ |
| **Fn2 统一返回 + 触屏片匣收藏** | Fn2 同时承担「收藏进片匣」「复位参数」「返回」多重功能，切换卡手 | **`Fn2` 全场景彻底统一为返回键**（分色 → 设置 → 选片页 → 关闭；微调页 → 选片页，不误删参数）。收藏进/移出「片匣」独立为右下角 **触屏药丸按钮（`+ 放进片匣` / `已在片匣`）**，手点即存，符合机身直觉！ |
| **克制优雅的命名 + 73 款大师精选 LUT 库** | 65 款 LUT，部分分类名较口语化（如「富士神配方」「徕卡德味」） | 全线梳理为 **10 大克制直观的系列名**（哈苏影调 / 徕卡色彩 / 富士胶片 / 理光 GR / 森山大道 / 机型色彩 / 电影色调 / 摄影大师 / 日系清透 / 经典胶卷），再度遴选扩展至 **73 款防断层大师 LUT**（均值仅 `0.95 ΔE`、0 高光翻转），新增 **富士 Eterna、Acros 红滤镜、雷吉人像 (Reggie Portra)、GR 跨冲、索尼 IN 日系、德州巴黎、亚历克斯·韦伯、柯达金 200 校对版**，全面覆盖日常各种直出氛围！ |
| **Gate 工具箱 1.5：SD 卡实时增删 LUT + 傻瓜式教程** | 每次增删 LUT 必须把本地库整个重新打包 | 插入 SD 卡后，LUT 页顶部**自动识别并展示 SD 卡内已有的全部 LUT（`MYLUTS.BIN`）、直读 `.CUB/.VLT` 与内置 43 款经典胶片**：支持单款/整组一键移出（无损重打并自动备份至 `BACKUP_LDR`）以及**无损追加新 LUT（保留原卡原有胶片与盒面）**；更新页、LUT 页与首次安装全线加入**小白 3 步傻瓜式引导与 Gate 1.0 按键速查表**！ |
| **手机「片门 GATE」直传 LUT 到 G100D** | 必须用电脑工具箱 | 实测确认 G100D V1.5 原厂 Wi-Fi 协议为只读，无法无线写 LUT；已在安卓端 **「片门 GATE」** 胶片库实现 **USB-C 线直连（相机 PC 存储模式） / 手机读卡器一键传 LUT**：自动重采样为极速 `17³` 8.3 短名 `.CUB`（保留中文 `TITLE` 与 V-Log 标记）直接写进 `SD:\LUTS\`，开机进「卡上直读」即用！ |

---

### 内置 10 大系列 · 73 款大师精选 LUT 完整清单（已直接写入 Gate 1.0）

1. **哈苏影调（6）**：哈苏自然色 / 哈苏人像 / 哈苏 XPan 彩 / 哈苏 XPan 黑白 / 哈苏鲜艳 / 飞思商业色
2. **徕卡色彩（6）**：徕卡 M9 CCD / 徕卡经典 / 徕卡永恒 / 徕卡当代 / 徕卡黄铜 / 徕卡硒调黑白
3. **富士胶片（10）**：经典负片 NC / 怀旧负片 NN / 经典正片 CC / 富士 Reala Ace / 富士 Eterna / 富士 Acros 红 / 富士雷吉人像 / 富士古巴负片 / 富士太平洋蓝 / 富士盛夏暖阳
4. **理光 GR（6）**：GR 正片 / GR 负片 / GR 高对比黑白 / GR 复古 / GR 漂白 / GR 跨冲
5. **森山大道（4）**：挑衅黑白 / 新宿彩色 / 暗夜霓虹 / 闪光街拍
6. **机型色彩（7）**：索尼电影感 / 索尼 FL 胶片 / 索尼 IN 日系 / 尼康 RED 影调 / 佳能人像 / 松下 S9 日常 / 适马粉蓝
7. **电影色调（9）**：柯达 2383 暖 / 柯达 2383 冷 / 柯达 2393 复古 / ARRI 自然影调 / 16mm 胶片感 / 德州巴黎 / 花样年华 / 堕落天使 / 韦斯安德森
8. **摄影大师（8）**：莱特纽约 / 艾格尔斯顿 / 斯蒂芬·肖尔 / 恩斯特·哈斯 / 托德·希多 / 格雷格霓虹 / 何藩夕照 / 亚历克斯·韦伯
9. **日系清透（7）**：滨田英明蓝 / 川内伦子微光 / 樱花柔粉 / 镰仓夏日 / 东京胶片夜 / 奥山由之 / 京都抹茶雾
10. **经典胶卷（10）**：柯达金 200 / 富士 400H / 富士 Natura / 宝丽来 SX-70 / Lomo 紫调 / 圣诞彩负 100 / 哈曼凤凰 200 / Lomo 都市灰绿 / 东德 NC500 / 意大利 P30

---

### 相机 × 电脑 × 手机：「片门 GATE」三端联动生态

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="片门 GATE 渲染的 DC-G100D 海报" width="270" align="right" />
</p>

本固件与工具箱和作者的安卓摄影应用 **「片门 GATE」**（RAW 暗房、胶片库、三维机身与相机手帐）师出同门。在 Gate 1.0 中，三端体验全面贯通：

- **手机 USB-C / 读卡器直传 LUT 到 G100D**：出门没带电脑？在「片门 GATE」胶片库点「传 LUT 给 G100D」，用 USB-C 线直连相机（PC 存储）或插读卡器，一键写出免打包 `17³ .CUB` 到 SD 卡，开机即拍。
- **同一套六大相机包皮肤**：手机端「片门 GATE」最受欢迎的 6 套材质相机包（皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕），全屏适配 G100D LCD 与 EVF。
- **同一套胶片与大师 LUT 库**：工具箱 1.5 同时内置 **73 款防断层大师 LUT** + **29 款片门原版胶片**；出门 G100D 实时直出，回家连手机用同一款配方冲 `.RW2` RAW。
- **一个固件包，相机与手机两头通吃**：`Gate1.0-World-Master-73-LUT-Pack.zip`（以及工具箱自制的任意固件包）既能写入 SD 卡，也能直接导入手机端「片门 GATE」。

<br clear="all" />

---

### 下载与安装指南（RAM 临时启动 & Flash 固化双路线）

> **硬性前提：仅适用于 Panasonic LUMIX DC-G100D（`MC3231`），机身固件版本 `V1.5`。** 其他型号或固件版本切勿尝试。

前往 **[GitHub Releases (`v1.0.0`)](https://github.com/hhhjames/gate-on-g100d/releases)** 下载：
- **`Gate-Toolbox-1.0-win64.zip`** — Windows 10/11 64 位首选（便携工具箱 1.5，解压双击 `Gate Toolbox.exe`，免装 Python，支持 SD 卡实时管理 LUT 与傻瓜式图文步骤，内置 Gate 1.0、73 款大师 LUT、29 款片门胶片、10 款真机快门声）。
- **`Gate1.0-World-Master-73-LUT-Pack.zip`** — 一键完整固件包（Gate 1.0 + 73 款防断层 LUT 及复古盒面 + 4 台真机快门声，工具箱拖入即写卡，也可导入手机「片门 GATE」）。
- **`G100DLDR.BIN` / `MYLUTS.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — SD 卡单文件（**已装过 Flash 加载器的老用户，直接覆盖 SD 卡这几个文件即可 5 秒无损升级到 1.0，完全不用再碰 Flash！**）。
- **`flash-assets-v1.5-{key,loader,restore}.zip`**（位于 **[v0.6.0 Release](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0)**）— 仅首次刷入 **Flash 固化路线（`1.51 → 1.52`）** 或 **`1.53` 恢复原厂** 时需要。

#### 开始前的机身准备（必做）
1. 相机菜单「版本显示」确认机身固件为 **V1.5**。
2. 将 **`Fn4` 设为 `AF/AE LOCK`**、照片格调设为 **「标准」**、**关闭经济/休眠模式**。
3. Windows 首次进入工程模式时，用 [Zadig](https://zadig.akeo.ie/)（勾选 `Options → List All Devices`）**仅给 `04DA:2370` 安装 `WinUSB`**（切勿动 `04DA:2372` USB 存储设备）。

#### 路线 A · RAM 临时启动（零风险，不写 Flash，建议新手先试）
- **图形引导**：打开 `Gate Toolbox.exe` → **首次安装** → **先试一次**，按 5 步走完。
- **命令行**：
  ```powershell
  python -m pip install -r port/installer/requirements.txt
  Copy-Item dist\gate-1.0\G100DLDR.BIN, dist\gate-1.0\MYLUTS.BIN, dist\gate-1.0\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
  # 卡插回相机 -> OFF -> 插线 -> 按住 Fn4+WB+DISP 拨 ON -> 等 90 秒 -> 运行（共 4 轮，中途超时不拔电池热重启续写）：
  python -B port/installer/g100d_installer.py ram
  ```
- **撤回**：拔下电池 5 秒即 100% 恢复原厂。

#### 路线 B · Flash 固化加载器（`1.51 → 1.52`，拔电池不掉，可 `1.53` 恢复）
> **⚠️ 刷写 Flash 风险提示：** 升级进度条期间断电或拔卡可能导致相机变砖。请务必使用 **满电四格电池**，并在写入 `1.51 / 1.52 / 1.53` 升级包前**先在相机内格式化 SD 卡**，确保卡根目录**只存在唯一一个 `G100DV15.bin`**（无其他 `.bin` 文件）。

- **图形引导**：下载 `v0.6.0` Release 中的三个 `flash-assets-v1.5-{key,loader,restore}.zip` 解压至工具箱 `data/flash_assets/`，打开 **首次安装 → 装进相机** 按 9 步傻瓜式引导完成即可。
- **日常升级 / 停用**：固化完成后，每次升级 Gate 只换 SD 卡文件；改名 `G100DLDR.BIN → G100DLDR.OFF` 即可临时回到 100% 原厂系统。

---

### 操作实施过程中的注意事项与真机踩坑清单

1. **按回放键直接看照片、不弹 `Ver 1.51 / 1.52 / 1.53`**：松下升级器见到根目录有**任意其他 `.bin`** 就会静默跳过！务必**先在相机内格式化 SD 卡**，根目录**只放唯一一个 `G100DV15.bin`**。
2. **USB 报 `USBTimeoutError [Errno 10060]`**：进工程模式后必须**安静等满 90 秒**再写入；超时**千万别拔电池**，拔线 → `OFF` → `Fn4+WB+DISP+ON` → 插线 → 等 90 秒重跑，自动续写。
3. **Zadig 切勿装错**：只给 `04DA:2370` 装 `WinUSB`，千万别碰 `04DA:2372`。
4. **自定义快门声没响**：仅替换**电子快门（ESHTR）**；请开启电子快门及原厂菜单里的电子快门音量，再到 `DISP → 拍摄 → 快门声` 选录音。
5. **根目录严格 8.3 短文件名**：`G100DLDR.BIN`、`NOVALUTS.BIN`、`MYLUTS.BIN`、`SHUTTER.SND`、`NOVA.CFG`、`PROBE.REQ`，以及直接放入根目录的 `.CUB` / `.VLT` 文件也请使用 8.3 短文件名（如 `MYLOOK.CUB`、`CINEMA.VLT`）。
6. **SD 卡故障千万别急着刷 `1.53`**：扣电池取出 SD 卡或把 `G100DLDR.BIN` 改名为 `.OFF` 即可正常原厂开机。
7. **`1.52 / 1.53` 升级重启后立刻删除 `G100DV15.bin`**。

---

<a id="for-ai-agents--给-ai-agent-的操作指南"></a>

## For AI Agents · 给 AI Agent 的操作指南

如果你是用户发来本仓库链接的 AI Agent，请先完整阅读根目录的 [`AGENTS.md`](AGENTS.md)（包含机型/电量/Flash 红线、RAM 与 Flash 完整命令、真机避坑与开发约束）。

## 开源许可与致谢

- **许可证**：基于 `frxncyyy/nova` 与 `SodaPromise/nova-on-g100d`，采用 **MIT + Commons Clause**（[`LICENSE`](LICENSE)）：源码公开、免费使用、允许修改与分享，**严禁商业出售**。
- **第三方声明**：详见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)、[`tools/shutter/CREDITS.md`](tools/shutter/CREDITS.md)（10 段 CC0 快门录音）与 [`toolbox/films/README.md`](toolbox/films/README.md)（29 款片门胶片）。
- **免责声明**：独立社区开源项目，与松下、哈苏、徕卡、富士、理光、索尼、尼康、佳能、适马、柯达等任何厂商无关。所有品牌名称仅作风格说明或客观硬件描述，刷机风险自负。
