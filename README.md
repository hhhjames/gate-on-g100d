<h1 align="center">Gate on G100D</h1>

<p align="center">
  <strong>Tactile Film-Box &amp; Canister Real-Time LUT Firmware, 65 G100D-Calibrated Master LUTs, 6 Pixel-Art Camera-Bag Themes, 65:24 XPan Guide, Real Electronic Shutter Sounds &amp; Desktop Toolbox for Panasonic LUMIX DC-G100D (V1.5)</strong><br />
  专为松下 LUMIX DC-G100D（机身固件 V1.5）深度打磨的复古胶片盒实时 LUT 固件：内置 65 款防断层防偏色大师 LUT、片门六大相机包像素材质主题、哈苏 65:24 XPan 构图框、真机电子快门声与桌面工具箱
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#简体中文"><b>简体中文</b></a> ·
  <a href="#gate-09-vs-gate-06--09-对比-06-核心升级"><b>0.9 vs 0.6 Upgrades / 升级对比</b></a> ·
  <a href="#for-ai-agents--给-ai-agent-的操作指南"><b>AI Agent Playbook (AGENTS.md)</b></a> ·
  <a href="https://github.com/hhhjames/gate-on-g100d/releases"><b>Downloads / 下载</b></a>
</p>

<p align="center">
  <img alt="Camera" src="https://img.shields.io/badge/Camera-LUMIX%20DC--G100D%20(V1.5)-14160c?style=flat-square" />
  <img alt="Release" src="https://img.shields.io/badge/Gate-0.9%20(V0.913%20mod%2011)-d7ff3e?style=flat-square&labelColor=1b1d1a" />
  <img alt="Toolbox" src="https://img.shields.io/badge/Toolbox-1.4%20Portable-232521?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/Tests-132%2F132%20PASS-2ea043?style=flat-square" />
  <img alt="Hardware Verified" src="https://img.shields.io/badge/Real%20Hardware-RAM%20%26%20Flash%20Verified-2ea043?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center">
  <img src="docs/media/gate09-bag-themes-menu.jpg" alt="Gate 0.9 Full-Screen Studio Menu with 6 Tactile GATE Camera-Bag Themes & 3:2 Live View Cutout" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-hasselblad-xpan.jpg" alt="Gate 0.9 Hasselblad Medium-Format Series & 65:24 XPan Frame Guide" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-bag-themes-panel.jpg" alt="Gate 0.9 Film Picker with Retail 35mm Boxes, Solo Canister & 6 Tactile Bag Themes" width="49%" />
  &nbsp;
  <img src="docs/media/gate09-lut-calibration.jpg" alt="Gate 0.9 G100D 9x9x9 Hardware Anti-Banding & Anti-Cast Proof Sheet" width="49%" />
</p>

---

<a id="english"></a>

## English

### What Is Gate on G100D?

**Gate on G100D** (`Gate 0.9` / internal `V0.913 mod 11`, paired with **Gate Toolbox 1.4**) is a deeply refined community firmware & desktop toolkit for the **Panasonic LUMIX DC-G100D (MC3231, stock firmware V1.5)**, built on top of [`frxncyyy/nova`](https://github.com/frxncyyy/nova) and [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d).

> **Hardware & Emulation Verified:** Both installation routes — **Temporary RAM mode** and **Persistent Flash mode (`1.51 → 1.52`, reversible via `1.53`)** — have been personally verified on a real retail DC-G100D V1.5 body (`HK=01FF`, electronic shutter sound table `SND=050300C0`, zero shutdown freeze, zero SD deadlock). **Gate 0.9** passes **132 / 132 automated tests** (84 ARM Cortex-A7 Unicorn emulation + 31 Gate Toolbox 1.4 + 17 Installer), keeps peak frame latency at **5.8 M instructions** (< 6.0 M budget), and has **0 missing CJK glyphs** across the entire UI + all 65 bundled LUTs + 29 GATE films.

---

<a id="gate-09-vs-gate-06--09-对比-06-核心升级"></a>

### What's New in Gate 0.9 vs Gate 0.6 (`v0.6.0`)

| Dimension | Gate 0.6 (`v0.6.0`) | Gate 0.9 (`v0.9.0`) + Toolbox 1.4 |
|---|---|---|
| **Built-in Master LUT Library** | No bundled global LUT library (`MYLUTS.BIN` empty by default); 96 built-in films + 65 pack LUTs with many filler duplicates | **10 Curated Categories · 65 Masterpiece LUTs built right into `Gate 0.9` (`SD卡/MYLUTS.BIN`):** **Hasselblad Medium Format (6)**, **Leica Looks & M9 CCD (6)**, **Fujifilm Recipes (8)**, **Ricoh GR (5)**, **Daido Moriyama Color & B&W (4)**, **Camera Direct (Sony/Nikon×RED/Canon/Lumix S9/Sigma, 6)**, **Cinema Industry (8)**, **Master Photographers (7)**, **Japanese Airy (6)**, **Cult Film Stocks (9)** — zero duplicates, every LUT ships with a custom `48×64` retro film-box cover. Built-in shelves also pruned to pure classics (96 → **43** films, 65 → **7** non-duplicate pack gems). |
| **G100D Anti-Banding & Anti-Cast Calibration** | Standard per-node least squares (`lut_fit.py`), piecewise HSV recipe shaping, occasional sky banding & highlight hue reversal on 6-bit 9×9×9 LUTs | **New G100D 9×9×9 Anti-Banding & Anti-Cast Color Engine:** in-gamut 3D curvature regularization + monotonic neutral-deadband grey-axis solver + **C²-smooth linear-light OKLab** recipes + bell-tapered paper-white highlight roll-off + G100D `Standard` skin-tone guard. **0 / 65** highlight `Y=224→255` reversals, **~70% less blue-sky banding**, **0.95 ΔE** mean hardware precision, plus in-camera neutral grey deadband in `cube.c`. |
| **Visual Themes** | Single dark transparent theme | **7 Live-Switchable Themes (`DISP → Display → Theme skin`):** `Gate Lime` + **6 authentic tactile 「片门 GATE」 pixel-art camera-bag themes** (`4,944 B` ROM, zero static RAM) extracted directly from the companion app's real bag textures — **Leather** (pebbled leather + saddle stitching + brass stud), **Camera Bag** (ballistic Cordura + tactical webbing + orange pull), **Dot Matrix** (midnight OLED + Bayer warm-gold pixel light field + 3×3 lit cells), **Jewelry Box** (diamond-quilted pink velvet + pearl strand + gold pearl), **Straw Bag** (woven wicker + blue gingham lace + embroidered daisy), **Cake Box** (fluted pistachio icing + whipped-cream rosettes + dual-color sugar dragees + red cherry). |
| **Full-Screen `DISP` Studio Menu** | Narrow side menu | **Full `960×640` Studio Console** with toggle pills, numeric progress bars, contextual help card, and a **100% unobstructed exact 3:2 real-time LUT live-view cutout** (`320×213`, alpha=0) right beside your controls. Tap the cutout to close & shoot; hold `DISP` for full-screen clean preview. |
| **Cinema & Panoramic Frame Guides** | Standard aspect lines up to `2.39:1`, manual outer dimming | Added **Hasselblad `65:24 XPan`** panoramic frame guide (`cfg.guides = 9`) + smart auto-dim (automatically sets 80% outer mask when choosing a cinema/XPan guide — pairs seamlessly with `Hasselblad XPan Color / B&W` LUTs). |
| **Film Picker Visuals & Custom Box Art** | Tiny 3D canister icons on the left | **15 brand-authentic flat retail 35mm film-box fronts** on the left (Velvia 50/100, Portra, Gold, CineStill 800T, Tri-X, HP5+, Polaroid 600, etc.) + **solo 35mm canister with protruding sprocket leader** at bottom-right. Upload any image in Gate Toolbox to mint custom `48×64` 16-colour Bayer retro box covers (`GBOX`). |
| **Direct SD LUT Auto-Read & Touch UX** | Every new LUT required PC repacking into `MYLUTS.BIN` | **Drop 8.3 `.CUB` or Panasonic 12-bit `.VLT` LUTs straight into SD root** (or `\LUTS\`) for automatic in-camera conversion & `TITLE` reading! Plus **tap bottom-right canister = instant A/B original toggle**, **tap selected-row pin badge = quick favorite into Film Case (片匣)**, `sel/cnt` counter & machined lens-ring dial tape. |

<p align="center">
  <img src="docs/media/gate09-real-boxes-20.jpg" alt="Gate 0.9 Authentic 35mm Retail Film Box Fronts" width="46%" />
  &nbsp;
  <img src="docs/media/toolbox-sounds.jpg" alt="Gate Toolbox Shutter Sound Waveform Trimmer" width="49%" />
</p>

---

### Complete 65-LUT Master Library (10 Categories, Built Into Gate 0.9)

All 65 LUTs live inside `dist/gate-0.9/MYLUTS.BIN`, `toolbox/films/world-luts.zip`, and the pre-built **`Gate0.9-世界大师精选65款完整包.zip`** (4.41 MB — ready to write straight to your G100D SD card *or* import directly into mobile **「片门 GATE」**):

1. **哈苏中画幅 · Hasselblad Medium Format (6):** `哈苏 自然色` (HNCS), `哈苏 人像` (HNCS Portrait), `哈苏 XPan 彩` (Nordic 65:24 Color), `哈苏 XPan 黑白` (Orange-Filter Architectural B&W), `哈苏 鲜艳` (HNCS Vivid Landscape), `飞思 商业色` (Phase One IQ4 Editorial)
2. **徕卡德味 · Leica Looks & CCD (6):** `徕卡 M9 CCD`, `徕卡 经典` (Classic), `徕卡 永恒` (Eternal), `徕卡 当代` (Contemporary), `徕卡 黄铜` (Brass), `徕卡 硒调黑白` (M11 Monochrom / Selenium)
3. **富士神配方 · Fujifilm Simulations & Recipes (8):** `经典负片 NC`, `怀旧负片 NN`, `经典正片 CC`, `富士 Reala Ace`, `古巴负片` (Classic Cuban Neg), `太平洋蓝` (Pacific Blues), `盛夏微光` (Bright Summer), `富士 乙女粉` (Pastel Blossom Portrait)
4. **理光 GR · Ricoh GR Street (5):** `GR 正片` (Positive), `GR 负片` (Negative), `GR 高对比黑白` (Hi-Contrast B&W), `GR 复古` (Retro), `GR 漂白` (Bleach Bypass)
5. **森山大道 · Daido Moriyama (4):** `森山 挑衅黑白` (Provoke B&W), `森山 新宿彩色` (Shinjuku Color), `森山 暗夜霓虹` (Shinjuku Night Neon), `森山 闪光街拍` (Flash Snap 28mm)
6. **相机直出色 · Flagship Camera Color Science (6):** `索尼 电影感` (Sony S-Cinetone), `索尼 FL 胶片` (Creative Look FL), `尼康 RED 影调` (Nikon × RED CineBias), `佳能 温柔人像` (Canon EOS Portrait), `松下 S9 胶片` (Lumix S9 Street Film), `适马 青蓝` (Sigma fp Powder Blue)
7. **电影工业 · Cinema Print & Auteur (8):** `柯达 2383 暖` (D55), `柯达 2383 冷` (D65), `柯达 2393 复古`, `ARRI 自然影调` (Alexa Reveal), `16mm 胶片感` (CinePrint16), `花样年华` (WKW 2000), `堕落天使` (Fallen Angels 1995), `韦斯安德森` (Storybook Pastel)
8. **大师摄影 · Master Photographers (7):** `莱特 纽约` (Saul Leiter), `艾格尔斯顿` (William Eggleston), `斯蒂芬 肖尔` (Stephen Shore), `恩斯特 哈斯` (Ernst Haas), `托德 希多` (Todd Hido), `格雷格 霓虹` (Greg Girard), `何藩 光影` (Fan Ho Chiaroscuro)
9. **日系空气 · Japanese Airy & Coastal (6):** `滨田英明 蓝` (Hideaki Hamada), `川内伦子 微光` (Rinko Kawauchi), `镰仓夏日` (Kamakura Summer), `东京胶片夜` (Tokyo Film Night), `奥山由之 柔` (Yoshiyuki Okuyama), `京都 抹茶雾` (Kyoto Matcha Mist)
10. **传奇胶卷 · Discontinued & Independent Cult Stocks (9):** `富士 400H` (Pro 400H), `富士 Natura` (Natura 1600), `宝丽来 SX-70`, `Lomo 梦幻紫` (LomoChrome Purple), `圣诞彩负 100` (SantaColor / Aerocolor IV), `哈曼 凤凰 200` (Harman Phoenix), `Lomo 都市灰绿` (Metropolis), `东德 NC500` (ORWO Wolfen), `意大利 P30` (Ferrania P30)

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

Download from **[GitHub Releases (`v0.9.0`)](https://github.com/hhhjames/gate-on-g100d/releases)**:
- **`Gate-Toolbox-0.9-win64.zip`** — Recommended for Windows 10/11 x64 users (portable, zero Python needed; contains Gate 0.9, `NOVALUTS.BIN`, 65 master LUTs, 29 GATE films, and 10 shutter recordings).
- **`Gate0.9-世界大师精选65款完整包.zip`** — All-in-one shareable package (Gate 0.9 + all 65 calibrated master LUTs w/ retro box art + 4 real shutter sounds; drop into Toolbox → Packages or import into mobile 「片门 GATE」).
- **`G100DLDR.BIN` / `MYLUTS.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — Standalone SD card files for direct copy (upgrading from Gate 0.6 with Flash loader installed takes 5 seconds: just replace these files on your SD card, zero Flash writes!).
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

  # 1. Copy Gate 0.9 + 65-LUT MYLUTS.BIN + NOVALUTS.BIN + SHUTTER.SND to SD root (replace E:\ with your SD drive)
  Copy-Item dist\gate-0.9\G100DLDR.BIN, dist\gate-0.9\MYLUTS.BIN, dist\gate-0.9\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\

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

  # Step 4: Delete G100DV15.bin and copy Gate 0.9 files (including the 65-LUT MYLUTS.BIN) to SD root:
  Remove-Item E:\G100DV15.bin
  Copy-Item dist\gate-0.9\G100DLDR.BIN, dist\gate-0.9\MYLUTS.BIN, dist\gate-0.9\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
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
| **`Fn2`** | Pin/unpin to Film Case (片匣) | Reset all tuning for this film | Back |
| **`DISP`** | Open Studio Menu; hold to peek original | Same | Back to film; hold for clean full-screen live view |
| **`SET` / `PLAY` / Tap image** | Confirm & close | Confirm & close | `SET` toggle/dial, `PLAY` / tap live cutout exits |
| **Touch shortcuts** | **Tap bottom-right canister = instant A/B original**; **tap pin badge = favorite** | Swipe dial tape | Tap tabs/rows; tap 3:2 live cutout to shoot |

---

### Build & Tests (For Developers)

```bash
# 1. Build Gate 0.9 ARM firmware (requires arm-none-eabi-gcc in ../.toolchain and Python + numpy)
python -B port/developer/s9_bridge/gate_font.py
python -B port/developer/s9_bridge/arm.py standard

# 2. Run Unicorn ARM Cortex-A7 emulated camera tests (84 tests, peak < 6.0 M instructions)
python -B port/developer/tests/run.py standard

# 3. Run Gate Toolbox 1.4 tests (31 tests) & Installer offline tests (17 tests)
python -B toolbox/tests/test_toolbox.py
python -B port/installer/tests/test_installer.py

# 4. Regenerate 65 calibrated world LUTs + precomputed anti-banding tables
python -B tools/gen_world_luts.py
python -B toolbox/films/make_tables.py

# 5. Build standalone Windows portable Toolbox 1.4 (.exe, zero downloads)
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

### Repository Layout

| Path | Description |
|---|---|
| `core/` | Upstream NOVA core sources (`frxncyyy/nova`) + anti-cast `cube.c` direct `.CUB`/`.VLT` converter |
| `port/` | G100D port (`developer/` ARM firmware, `gate_box.inc`, `gate_bag.inc`, 84 Unicorn tests; `installer/` RAM/Flash host engine & manifest) |
| `dist/gate-0.9/` | Prebuilt verified Gate 0.9 `G100DLDR.BIN`, 65-LUT `MYLUTS.BIN`, default CC0 `SHUTTER.SND`, `SHA256SUMS.txt` |
| `toolbox/` | **Gate Toolbox 1.4** desktop app (`gate_toolbox.py`, `packs.py`, `luts.py`, `sounds.py`, `card.py`, `films/world-luts.zip`, `films/gate-films.zip`, `web/`, `make_release.py`, `tests/`) |
| `tools/` | Anti-banding LUT fitter (`lut_fit.py`), 65-LUT OKLab generator (`gen_world_luts.py`), tactile bag pixel-art extractor (`gen_bag_themes.py`), `GBOX` box encoder (`lut_box.py`), `make_luts.py`, `make_sound.py`, 10 CC0 shutter recordings (`shutter/`) |
| `AGENTS.md` | Structured execution playbook & safety guardrails for AI coding/deployment agents |
| `CHANGES.md` | Full version changelog from `mod 1` through `Gate 0.9 / Toolbox 1.4` |

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 0.9` / 内部版本 `V0.913 mod 11`，配套 **Gate 工具箱 1.4**）是面向 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 深度打磨的社区胶片固件与桌面工具箱，基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 与 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) 演化而来。

> **真机与仿真双重验证：** **RAM 临时启动** 与 **Flash 固化（`1.51 → 1.52`，可 `1.53` 恢复原厂）** 两条路线均已在真实 DC-G100D V1.5 机身上实拍跑通（`HK=01FF`、`SND=050300C0` 声音表定位成功，零关机卡死、零 SD 卡冲突）；**Gate 0.9** 全量通过 **132 / 132 项自动化测试**（84 项 ARM Unicorn 仿真 + 31 项工具箱 1.4 + 17 项安装器），峰值单步指令稳在 **5.8 M**（< 6.0 M 响应红线），全部 UI + 65 款大师 LUT + 29 款片门胶片中文字形 **0 缺失**。

---

### Gate 0.9 对比 Gate 0.6（`v0.6.0`）到底升级了什么？

| 维度 | Gate 0.6 (`v0.6.0`) | Gate 0.9 (`v0.9.0`) + 工具箱 1.4 全面跃升 |
|---|---|---|
| **大师级精选 LUT 库（内置进固件包）** | 默认不带精选 LUT 库；内置 96 卷胶片与 65 款包内 LUT 存在较多重复凑数 | **10 大分类 · 65 款全球大师与名厂 LUT 直接内置于 Gate 0.9（`SD卡/MYLUTS.BIN`）**：**哈苏中画幅（6）**、**徕卡德味（6）**、**富士神配方（8）**、**理光 GR（5）**、**森山大道黑白+彩色（4）**、**相机直出色（索尼/尼康RED/佳能/松下S9/适马，6）**、**电影工业（8）**、**大师摄影（7）**、**日系空气（6）**、**传奇胶卷（9）**，全部去重精选并配专属复古盒面。同时对内置老胶片彻底瘦身遴选（96→**43 卷真经典**，包内 LUT 65→**7 款独门精品**）。 |
| **G100D 防断层 & 防偏色色彩校对** | 逐点最小二乘拟合 + 分段 HSV 调色，9×9×9 6-bit 硬件表在蓝天与高光偶有断层或色度翻转 | **G100D 专项抗断层/抗偏色色彩引擎**：有效 sRGB 色域三维二阶曲率拟合器（`lut_fit.py`）+ 单调/中性死区灰轴求解 + **C² 平滑线性光 OKLab 配方引擎** + 高光钟形自然回白 + 维纳斯引擎人像肤色去黄绿校正。实测 **0 / 65 高光色度翻转**、**蓝天渐变断层降幅约 70%**、**平均硬件色差仅 0.95 ΔE**；SD 根目录直读 `.CUB`/`.VLT` 转换器（`cube.c`）亦同步防偏色。 |
| **片门六大相机包像素材质主题** | 单一深色半透明皮肤 | **7 套实时切换主题（`DISP → 显示 → 主题皮肤`）**：保留默认纯净 **经典青柠**，新增 **6 套还原自「片门 GATE」原版素材的 16 色像素材质主题**（仅 4,944 B ROM、零静态 RAM，告别单纯换色）：**皮口袋**（荔枝纹鞍革+马鞍缝线+黄铜暗扣）、**摄影包**（弹道尼龙+战术织带+焦橙拉片）、**点阵**（午夜 OLED+Bayer 暖金像素光场+3×3 发光格+像素 LED 开关）、**首饰盒**（菱格樱花粉绒+珍珠串+鎏金珠角+金托珍珠）、**草编篮**（手工藤编+蓝白格纹蕾丝+绣边小雏菊）、**小蛋糕**（开心果奶油+裱花花边+双色糖珠框+红樱桃）。 |
| **全屏暗房 `DISP` 菜单 + 3:2 实时取景窗** | 窄侧栏文字菜单 | 全新 **`960×640` 全屏暗房控制台**：左侧带开关胶囊按钮与数值进度条，右侧开出 **100% 无遮挡的精确 3:2 实时取景窗**，调影调/分色/构图框时右侧画面实时套 LUT 联动；点取景窗直接退回开拍，按住 `DISP` 全屏净图预览。 |
| **哈苏 `65:24 XPan` 电影宽幅构图框** | 仅常规比例，框外压暗需手动调 | `拍摄 → 构图框` 新增 **哈苏 `65:24 XPan`** 宽幅构图线，选电影/宽幅构图框时自动联动 **80% 框外压暗**（可调全黑），搭配「哈苏 XPan 彩/黑白」一键沉浸宽幅取景（原片与视频不裁切）。 |
| **真实胶片盒正面 + 带齿孔胶卷实罐 + 自定义盒面** | 左侧为纯色小罐 | 左侧升级为 **15 套原厂 1:1 复刻平面零售胶片盒正面**（Velvia 50/100、Portra、Gold、CineStill 800T、Tri-X、HP5+、宝丽来 600 等），右下角独立陈列**拉出带齿孔 35mm 片头的写实胶卷罐**；工具箱支持为任意 LUT 上传图片生成 **`48×64` 16 色复古胶印盒面（`GBOX`）**。 |
| **SD 根目录直读 LUT & 触屏手感升级** | 每次加新 LUT 必须电脑重打包 `MYLUTS.BIN` | **直接把 8.3 短名 `.CUB` 或松下 12-bit `.VLT` 扔进 SD 卡根目录**（或 `\LUTS\`）开机即自动转换直读；新增**点右下角胶卷罐 = 瞬间 A/B 原图对比**、**点选中行小方框 = 一键收藏进片匣**、`当前/总数` 页码与精密镜头环刻度尺。 |

---

### 内置 10 大分类 · 65 款大师 LUT 完整清单（已直接写入 Gate 0.9）

1. **哈苏中画幅（6）**：哈苏自然色 HNCS / 哈苏人像 / 哈苏 XPan 彩 / 哈苏 XPan 黑白（橙滤镜建筑风）/ 哈苏鲜艳 / 飞思商业色 IQ4
2. **徕卡德味（6）**：徕卡 M9 CCD / 徕卡经典 / 徕卡永恒 (Eternal) / 徕卡当代 (Contemporary) / 徕卡黄铜 (Brass) / 徕卡硒调黑白 (M11 Monochrom)
3. **富士神配方（8）**：经典负片 NC / 怀旧负片 NN / 经典正片 CC / 富士 Reala Ace / 古巴负片 / 太平洋蓝 / 盛夏微光 / 富士乙女粉
4. **理光 GR（5）**：GR 正片 / GR 负片 / GR 高对比黑白 / GR 复古 / GR 漂白
5. **森山大道（4）**：挑衅黑白 / 新宿彩色 / 暗夜霓虹 / 闪光街拍
6. **相机直出色（6）**：索尼电影感 (S-Cinetone) / 索尼 FL 胶片 / 尼康 RED 影调 (CineBias) / 佳能温柔人像 / 松下 S9 胶片 / 适马青蓝 (Powder Blue)
7. **电影工业（8）**：柯达 2383 暖·冷 / 柯达 2393 复古 / ARRI 自然影调 / 16mm 胶片感 (CinePrint16) / 花样年华 / 堕落天使 / 韦斯安德森
8. **大师摄影（7）**：莱特纽约 / 艾格尔斯顿 / 斯蒂芬·肖尔 / 恩斯特·哈斯 / 托德·希多 / 格雷格霓虹 / 何藩光影
9. **日系空气（6）**：滨田英明蓝 / 川内伦子微光 / 镰仓夏日 / 东京胶片夜 / 奥山由之柔 / 京都抹茶雾
10. **传奇胶卷（9）**：富士 400H / 富士 Natura / 宝丽来 SX-70 / Lomo 梦幻紫 / 圣诞彩负 100 / 哈曼凤凰 200 / Lomo 都市灰绿 / 东德 NC500 / 意大利 P30

---

### 相机 × 电脑 × 手机：「片门 GATE」三端联动生态

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="片门 GATE 渲染的 DC-G100D 海报" width="270" align="right" />
</p>

本固件与工具箱和作者的安卓摄影应用 **「片门 GATE」**（RAW 暗房、胶片库、三维机身与相机手帐）师出同门。在 Gate 0.9 中，三端体验进一步融为一体：

- **同一套六大相机包皮肤**：手机端「片门 GATE」最受欢迎的 6 套材质相机包（皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕），现在直接以像素风手绘材质与徽标搬进了 G100D 的取景与菜单屏幕。
- **同一套胶片与大师 LUT 库**：工具箱 1.4 同时内置 **65 款防断层大师 LUT** + **29 款片门原版胶片**（全部预计算好 9×9×9 相机表）；出门用 G100D 看着拍直出，回家连手机用同一款配方冲 `.RW2` RAW。
- **一个固件包，相机与手机两头通吃**：官方发布的 `Gate0.9-世界大师精选65款完整包.zip`（以及工具箱自制的任意固件包），既能直接写入 G100D 的 SD 卡，也能直接放进手机端「片门 GATE」胶片库一键导入。
- **同一批 10 台真机 CC0 快门录音**：徕卡 M11、哈苏 500C、富士 X100S / X-T3、尼康 Z f、索尼 A7 IV / III、佳能 R10、奥林巴斯 E-PL1。

<br clear="all" />

---

### 下载与安装指南（RAM 临时启动 & Flash 固化双路线）

> **硬性前提：仅适用于 Panasonic LUMIX DC-G100D（`MC3231`），机身固件版本 `V1.5`。** 其他型号或固件版本切勿尝试。

前往 **[GitHub Releases (`v0.9.0`)](https://github.com/hhhjames/gate-on-g100d/releases)** 下载：
- **`Gate-Toolbox-0.9-win64.zip`** — Windows 10/11 64 位首选（解压双击 `Gate 工具箱.exe`，免装 Python，内置 Gate 0.9、65 款大师 LUT、29 款片门胶片、10 款真机快门声）。
- **`Gate0.9-世界大师精选65款完整包.zip`** — 一键完整固件包（Gate 0.9 + 65 款防断层 LUT 及复古盒面 + 4 台真机快门声，工具箱拖入即写卡，也可导入手机「片门 GATE」）。
- **`G100DLDR.BIN` / `MYLUTS.BIN` / `NOVALUTS.BIN` / `SHUTTER.SND`** — SD 卡单文件（**已装过 Flash 加载器的 0.6 老用户，直接覆盖 SD 卡这几个文件即可 5 秒升级到 0.9，完全不用再碰 Flash！**）。
- **`flash-assets-v1.5-{key,loader,restore}.zip`**（位于 **[v0.6.0 Release](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0)**）— 仅首次刷入 **Flash 固化路线（`1.51 → 1.52`）** 或 **`1.53` 恢复原厂** 时需要。

#### 开始前的机身准备（必做）
1. 相机菜单「版本显示」确认机身固件为 **V1.5**。
2. 将 **`Fn4` 设为 `AF/AE LOCK`**、照片格调设为 **「标准」**、**关闭经济/休眠模式**。
3. Windows 首次进入工程模式时，用 [Zadig](https://zadig.akeo.ie/)（勾选 `Options → List All Devices`）**仅给 `04DA:2370` 安装 `WinUSB`**（切勿动 `04DA:2372` USB 存储设备）。

#### 路线 A · RAM 临时启动（零风险，不写 Flash，建议新手先试）
- **图形引导**：打开 `Gate 工具箱.exe` → **首次安装** → **先试一次**，按 5 步走完。
- **命令行**：
  ```powershell
  python -m pip install -r port/installer/requirements.txt
  Copy-Item dist\gate-0.9\G100DLDR.BIN, dist\gate-0.9\MYLUTS.BIN, dist\gate-0.9\SHUTTER.SND, port\dist\firmware-v0.913\NOVALUTS.BIN E:\
  # 卡插回相机 -> OFF -> 插线 -> 按住 Fn4+WB+DISP 拨 ON -> 等 90 秒 -> 运行（共 4 轮，中途超时不拔电池热重启续写）：
  python -B port/installer/g100d_installer.py ram
  ```
- **撤回**：拔下电池 5 秒即 100% 恢复原厂。

#### 路线 B · Flash 固化加载器（`1.51 → 1.52`，拔电池不掉，可 `1.53` 恢复）
> **⚠️ 刷写 Flash 风险提示：** 升级进度条期间断电或拔卡可能导致相机变砖。请务必使用 **满电四格电池**，并在写入 `1.51 / 1.52 / 1.53` 升级包前**先在相机内格式化 SD 卡**，确保卡根目录**只存在唯一一个 `G100DV15.bin`**（无其他 `.bin` 文件）。

- **图形引导**：下载 `v0.6.0` Release 中的三个 `flash-assets-v1.5-{key,loader,restore}.zip` 解压至工具箱 `data/flash_assets/`，打开 **首次安装 → 装进相机** 按 9 步引导完成即可。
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
