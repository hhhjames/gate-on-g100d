<h1 align="center">Gate on G100D</h1>

<p align="center">
  <strong>Gate 1.0 · Fullscreen EVF &amp; LCD Real-Time LUT Firmware, 96 G100D-Calibrated Global Top LUTs (incl. Velvia 50, Provia 100F &amp; LUMIX Lab), Toggleable Built-In Films, Silent LUT Shot Logger (GATE_LOG.TXT → Mobile GATE Auto-Recognition), Global Burst-Safe Grain Switch, Unified Fn2 Back + Touch Favorite Pill, 6 Pixel-Art Camera-Bag Themes, 65:24 XPan Guide, Real Shutter Sounds &amp; Toolbox 1.5 for Panasonic LUMIX DC-G100D (V1.5)</strong><br />
  专为松下 LUMIX DC-G100D（机身固件 V1.5）打造的 1.0 正式版社区固件：EVF 1024×768 全屏与 LCD 底栏防丢失修复、96 款满载全球好评防断层 LUT（含富士 Velvia 50 / Provia 100F / LUMIX 精选）、内置胶卷按组显示开关、拍摄自动静默记录 LUT（GATE_LOG.TXT）一键无损导出带 LUT 名照片供片门 App 自动识别、全局颗粒一键开关、Fn2 统一返回 + 触屏片匣收藏、片门六大相机包像素材质主题、哈苏 65:24 XPan 构图框、真机快门声与工具箱 1.5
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
  <img alt="Tests" src="https://img.shields.io/badge/Tests-141%2F141%20PASS-2ea043?style=flat-square" />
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

> **Hardware & Emulation Verified:** Both installation routes — **Temporary RAM mode** and **Persistent Flash mode (`1.51 → 1.52`, reversible via `1.53`)** — have been personally verified on a real retail DC-G100D V1.5 body (`HK=01FF`, electronic shutter sound table `SND=050300C0`, zero shutdown freeze, zero SD deadlock). **Gate 1.0** passes **141 / 141 automated tests** (90 ARM Cortex-A7 Unicorn emulation + 34 Gate Toolbox 1.5 + 17 Installer), keeps peak frame latency at **5.8 M instructions** (< 6.0 M budget), and has **0 missing CJK glyphs** across the entire UI + all 96 bundled global master LUTs + 29 GATE films.

---

<a id="gate-10-highlights--gate-10-核心升级"></a>

### What's New in Gate 1.0 (`v1.0.0`) + Gate Toolbox 1.5

| Dimension | Before (`v0.6.0` / `v0.9.0`) | Gate 1.0 (`v1.0.0`) + Toolbox 1.5 |
|---|---|---|
| **EVF `1024×768` Fullscreen + LCD Dock Anti-Loss Fix** | Menu sat top-left (`960×640`) inside the `1024×768` OLED EVF; stale EVF pixels could occasionally lock LCD into EVF offset and hide the bottom dock until reboot | **Auto-detects EVF `1024×768` vs LCD `960×640`** with **LCD bottom exposure-bar priority** & atomic single-pass dock rendering so the bottom dock NEVER disappears on LCD, plus manual override (`DISP → Display → EVF layout`: `Auto / Off (LCD) / On (EVF)`). Centers Gate cleanly at `(32, 64)` in EVF, extends all 7 themes edge-to-edge, and restores all `768` rows cleanly on close. |
| **Global Grain Master Switch (Burst-Safe)** | Only per-film grain; built-in films with default grain slowed continuous burst writing (`39 MiB` OEM JPEG pass) | Restored **Global Grain (`DISP → Picture → Global grain`)**: `Per-film / All Off / All Low / All Med / All High` (persisted in `NOVA.CFG`). Set **`All Off`** once to guarantee zero grain slowdown across every film during burst shooting! |
| **Unified `Fn2` Back + Touch Favorite Pill** | `Fn2` had dual meaning (add/remove My Case on Film page, reset all on Adjust, Back in Menu) | **`Fn2` is now strictly unified Back everywhere** (`Mixer → Studio Menu → Film Page → Close`, and `Adjust → Film Page → Close`). Favoriting into **My Case (片匣)** moves to a dedicated bottom-right **touch pill (`+ 放进片匣` / `已在片匣`)** right beside the 35mm canister! |
| **96/96 Global Master LUT Pack (incl. Velvia 50, Provia 100F & LUMIX Lab)** | 65 LUTs with colloquial category names; did not fill all 96 camera LUT slots | Reorganized into **12 clean series filling all 96 / 96 camera slots** with bespoke `48×64` retro covers (`0.94 ΔE` mean fit, 0 highlight reversals): **LUMIX Lab Top Picks (10)**, **Fujifilm (15, incl. Velvia 50 & Provia 100F)**, **Kodak Film (7)**, **Hasselblad (6)**, **Leica (6)**, **Ricoh GR (6)**, **Moriyama (4)**, **Camera Makers (7)**, **Cinema (11)**, **Masters (8)**, **Japanese Airy (7)** & **Classic Film (9)** — bundled as default `MYLUTS.BIN` inside Toolbox 1.5! |
| **Toggleable Built-In Film Shelves + Live SD LUT Manager** | Removing `MYLUTS.BIN` left built-in `NOVALUTS.BIN` shelves (`Colour / Slide / Cine / B&W`) permanently visible | Toggle all **7 built-in film groups** individually in **Gate Toolbox 1.5** (`NOVA.CFG` `builtin=0..127` with verified FNV-1a checksum) or in-camera (`DISP → Display → Built-in films`: `Show all / LUMIX only / Hide all`). Also supports 1-click single/series removal, lossless appending to `MYLUTS.BIN`, and collapsible **foolproof step-by-step tutorials**. |
| **Silent LUT Shot Logger (`GATE_LOG.TXT`) → Lossless Export & Mobile 「片门 GATE」 Auto-Recognition** | Camera-baked JPGs had no record of which LUT was used (renaming `SD:\DCIM\` breaks DCF 2.0 playback) | **Zero-impact Scheme A:** camera buffers active LUT shots in RAM during bursts (`< 0.5 µs`, zero SD I/O while shooting, Original skipped) and silently flushes `SD:\GATE_LOG.TXT` once idle for 3 s (`DCIM` untouched!). **Gate Toolbox 1.5** matches `DCIM` photos by EXIF `DateTimeOriginal` (`±4 s`) and exports copies named `P1000123 [富士 Velvia 50].JPG` (+ paired `.RW2`) with a lossless JPEG `COM` (`0xFFFE`) marker `GATE_LUT=<name>|<strength>|<series>` — **「片门 GATE」 Android app** auto-recognizes it (from JPEG `COM`, filename `[LUT]`, or `SD:\GATE_LOG.TXT`) for print frames/watermarks without double-applying LUTs! |
| **Phone 「片门 GATE」 → G100D Direct LUT Transfer** | Required PC Toolbox or manual file copy | Companion Android app **「片门 GATE」** also supports **USB-C OTG / SD Card Reader direct transfer** (`Send LUT to G100D` inside Film Library): converts any `.cube`/`.vlt` to a fast `17³` FAT 8.3 `.CUB` with UTF-8 `TITLE` straight into `SD:\LUTS\` for instant camera auto-read (G100D stock V1.5 Wi-Fi is hardware read-only). |

<p align="center">
  <img src="docs/media/gate09-real-boxes-20.jpg" alt="Gate 1.0 Authentic 35mm Retail Film Box Fronts" width="46%" />
  &nbsp;
  <img src="docs/media/toolbox-sounds.jpg" alt="Gate Toolbox Shutter Sound Waveform Trimmer" width="49%" />
</p>

---

### Complete 96-LUT Global Master Library (12 Clean Series, Filling All 96/96 Slots in Gate 1.0)

All **96 LUTs** (with 96 bespoke retro covers) live inside `dist/gate-1.0/MYLUTS.BIN`, `toolbox/films/world-luts.zip`, the bundled default Toolbox `MYLUTS.BIN`, and the pre-built **`Gate1.0-World-Master-96-LUT-Pack.zip`** (~5.6 MB — ready to write straight to your G100D SD card *or* import directly into mobile **「片门 GATE」**):

1. **LUMIX 精选 · LUMIX Lab Global Top Picks (10):** `LUMIX 安大略` (Ontario), `LUMIX 大地暖棕` (Earth), `LUMIX 落日时分` (Sunset Hour), `LUMIX 扶桑绯红` (Hibiscus), `LUMIX 灰调影迹` (Ash), `LUMIX 雨伞街景` (Umbrella), `LUMIX 街头集市` (Street Fair), `LUMIX 青绿苔痕` (Teal Moss), `LUMIX 晴天薄荷` (Sunny Mint), `LUMIX 夏日糖果` (Summer Candy)
2. **哈苏影调 · Hasselblad Medium Format (6):** `哈苏 自然色` (HNCS), `哈苏 人像` (HNCS Portrait), `哈苏 XPan 彩` (Nordic 65:24 Color), `哈苏 XPan 黑白` (Orange-Filter Architectural B&W), `哈苏 鲜艳` (HNCS Vivid), `飞思 商业色` (Phase One IQ4 Editorial)
3. **徕卡色彩 · Leica Color & Monochrom (6):** `徕卡 M9 CCD`, `徕卡 经典` (Classic), `徕卡 永恒` (Eternal), `徕卡 当代` (Contemporary), `徕卡 黄铜` (Brass), `徕卡 硒调黑白` (M11 Monochrom Selenium)
4. **富士胶片 · Fujifilm Simulations, Slides & Recipes (15):** `富士 Velvia 50` (Fujichrome RVP50), `富士 Provia 100F` (Fujichrome RDPIII), `经典负片 NC`, `怀旧负片 NN`, `经典正片 CC`, `富士 Reala Ace`, `富士 苏格兰负片` (Reala Ace Scotland), `富士 Eterna` (Cinema), `富士 漂白电影` (Eterna Bleach Bypass), `富士 Acros 红` (Acros + Red), `富士 银盐黄滤` (Acros + Yellow), `富士 雷吉人像` (Reggie's Portra), `富士 古巴负片` (Classic Cuban Neg), `富士 太平洋蓝` (Pacific Blues), `富士 盛夏暖阳` (Bright Summer)
5. **柯达胶卷 · Kodak & CineStill Classic Stocks (7):** `柯达 Portra 400`, `柯达 Portra 800`, `柯达 金 200` (Gold 200 Master), `柯达 超极 400` (Ultramax 400), `柯达 克罗姆 64` (Kodachrome 64), `电影卷 400D` (CineStill 400D), `电影卷 800T` (CineStill 800T)
6. **理光 GR · Ricoh GR Street (6):** `GR 正片` (Positive), `GR 负片` (Negative), `GR 高对比黑白` (Hi-Contrast B&W), `GR 复古` (Retro), `GR 漂白` (Bleach Bypass), `GR 跨冲` (Cross Process)
7. **森山大道 · Daido Moriyama (4):** `森山 挑衅黑白` (Provoke B&W), `森山 新宿彩色` (Shinjuku Color), `森山 暗夜霓虹` (Shinjuku Night Neon), `森山 闪光街拍` (Flash Snap 28mm)
8. **机型色彩 · Camera Brand Signatures (7):** `索尼 电影感` (Sony S-Cinetone), `索尼 FL 胶片` (Creative Look FL), `索尼 IN 日系` (Creative Look IN), `尼康 RED 影调` (Nikon × RED CineBias), `佳能 人像` (Canon EOS Portrait), `松下 S9 日常` (Lumix S9 Street), `适马 粉蓝` (Sigma fp Powder Blue)
9. **电影色调 · Cinema Print & Auteur (11):** `柯达 2383 暖` (D55), `柯达 2383 冷` (D65), `柯达 5219 钨丝` (Vision3 500T), `富士 3513 电影` (Eterna-CP 3513), `幻影 幽灵白` (Phantom Neutral), `柯达 2393 复古`, `ARRI 自然影调` (Alexa Reveal), `16mm 胶片感` (CinePrint16), `德州 巴黎` (Paris, Texas), `花样年华` (WKW 2000), `韦斯安德森` (Storybook Pastel)
10. **摄影大师 · Master Photographers (8):** `莱特 纽约` (Saul Leiter), `艾格尔斯顿` (William Eggleston), `斯蒂芬 肖尔` (Stephen Shore), `恩斯特 哈斯` (Ernst Haas), `托德 希多` (Todd Hido), `格雷格 霓虹` (Greg Girard), `何藩 夕照` (Fan Ho Chiaroscuro), `亚历克斯 韦伯` (Alex Webb Tropical Light)
11. **日系清透 · Japanese Airy & Coastal (7):** `滨田英明 蓝` (Hideaki Hamada), `川内伦子 微光` (Rinko Kawauchi), `樱花 柔粉` (Sakura Soft Pastel), `镰仓 夏日` (Kamakura Summer), `东京 胶片夜` (Tokyo Film Night), `奥山由之` (Yoshiyuki Okuyama), `京都 抹茶雾` (Kyoto Matcha Mist)
12. **经典胶卷 · Classic & Cult Film Stocks (9):** `富士 400H` (Pro 400H), `富士 Natura` (Natura 1600), `爱克发 一次性` (Agfa LeBox 400), `伊尔福 HP5 400` (Ilford HP5 Plus), `宝丽来 SX-70`, `Lomo 紫调` (LomoChrome Purple), `圣诞彩负 100` (SantaColor / Aerocolor IV), `哈曼 凤凰 200` (Harman Phoenix), `Lomo 都市灰绿` (Metropolis)

---

### Camera × PC × Mobile: The "片门 GATE" Three-Screen Ecosystem

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="DC-G100D Poster rendered by GATE app" width="270" align="right" />
</p>

**Gate on G100D** is built by the same author behind the companion Android photography app **「片门 GATE」** (RAW darkroom, film library, 3D camera showcase & camera diary). In Gate 1.0, the camera–PC–phone bridge is seamless end-to-end:

1. **Silent Camera LUT Logging → Automatic Recognition in 「片门 GATE」:** Every photo shot with a Gate film/LUT is silently logged to `SD:\GATE_LOG.TXT` once idle (zero burst impact, `DCIM` untouched). Export tagged copies (`P1000123 [富士 Velvia 50].JPG` + lossless JPEG `COM` `GATE_LUT=...`) in 1 click via Gate Toolbox 1.5 — or plug the SD card straight into your phone — and **「片门 GATE」** automatically recognizes the camera-baked LUT name on watermarks and print frames without double-applying color grades!
2. **Same 6 Tactile Camera-Bag Themes on Phone & Camera:** All 6 tactile camera-bag themes from 「片门 GATE」 (`Leather`, `Camera Bag`, `Dot Matrix`, `Jewelry Box`, `Straw Bag`, `Cake Box`) live right on your G100D's LCD (`960×640`) and EVF (`1024×768`) as handcrafted 16-colour pixel art!
3. **Same Film Library Across Camera & Phone:** Both the **96 G100D-calibrated global master LUTs** (incl. Velvia 50, Provia 100F & LUMIX Lab picks) and the **29 original films of 片门 GATE** are bundled in Gate Toolbox 1.5 with precomputed anti-banding tables. Shoot live on G100D, then develop the `.RW2` RAW on your phone with the exact same recipe.
4. **One Firmware Package ZIP, Both Devices:** `Gate1.0-World-Master-96-LUT-Pack.zip` (and any custom package exported from Gate Toolbox with *"Put the LUT files in as well"*) installs onto your G100D SD card *and* imports directly into 「片门 GATE」's mobile film library.

<br clear="all" />

---

### Quick Start & Installation (Both Routes Real-Hardware Verified)

> **Target Requirement:** **Panasonic LUMIX DC-G100D (`MC3231`) with stock firmware `V1.5` ONLY.** Do **not** run on any other camera model or firmware version.

Download from **[GitHub Releases (`v1.0.0`)](https://github.com/hhhjames/gate-on-g100d/releases)**:
- **`Gate-Toolbox-1.0-win64.zip`** — Recommended for Windows 10/11 x64 users (portable Toolbox 1.5, zero Python needed; contains Gate 1.0, `NOVALUTS.BIN`, bundled 96-LUT default `MYLUTS.BIN`, 96 global master LUTs, 29 GATE films, live SD LUT & built-in film shelf manager, LUT shot-log photo exporter, beginner step-by-step guides & 10 shutter recordings).
- **`Gate1.0-World-Master-96-LUT-Pack.zip`** — All-in-one shareable package (Gate 1.0 + all 96 calibrated global master LUTs w/ retro box art + 4 real shutter sounds; drop into Toolbox → Packages or import into mobile 「片门 GATE」).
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

# 2. Run Unicorn ARM Cortex-A7 emulated camera tests (90 tests, peak < 6.0 M instructions)
python -B port/developer/tests/run.py standard

# 3. Run Gate Toolbox 1.5 tests (34 tests) & Installer offline tests (17 tests)
python -B toolbox/tests/test_toolbox.py
python -B port/installer/tests/test_installer.py

# 4. Regenerate 96 calibrated world LUTs + precomputed anti-banding tables
python -B tools/gen_world_luts.py
python -B toolbox/films/make_tables.py

# 5. Build standalone Windows portable Toolbox 1.5 (.exe, zero downloads)
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

### Repository Layout

| Path | Description |
|---|---|
| `core/` | Upstream NOVA core sources (`frxncyyy/nova`) + anti-cast `cube.c` direct `.CUB`/`.VLT` converter |
| `port/` | G100D port (`developer/` ARM firmware, EVF `1024×768` + LCD dock fix + built-in shelf toggle + silent `GATE_LOG.TXT` shot logger + global grain + `Fn2` back + touch favorite pill, `gate_box.inc`, `gate_bag.inc`, 90 Unicorn tests; `installer/` RAM/Flash host engine & manifest) |
| `dist/gate-1.0/` | Prebuilt verified Gate 1.0 `G100DLDR.BIN`, 96-LUT `MYLUTS.BIN`, default CC0 `SHUTTER.SND`, `SHA256SUMS.txt` |
| `toolbox/` | **Gate Toolbox 1.5** desktop app (live SD card LUT & built-in film shelf manager, `GATE_LOG.TXT` lossless photo exporter, foolproof guides, `packs.py`, `luts.py`, `sounds.py`, `card.py`, `films/world-luts.zip`, `films/gate-films.zip`, `web/`, `make_release.py`, `tests/`) |
| `tools/` | Anti-banding LUT fitter (`lut_fit.py`), 96-LUT OKLab generator (`gen_world_luts.py`), tactile bag pixel-art extractor (`gen_bag_themes.py`), `GBOX` box encoder (`lut_box.py`), `make_luts.py`, `make_sound.py`, 10 CC0 shutter recordings (`shutter/`) |
| `AGENTS.md` | Structured execution playbook & safety guardrails for AI coding/deployment agents |
| `CHANGES.md` | Full version changelog from `mod 1` through `Gate 1.0 / Toolbox 1.5` |

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 1.0` / 内部版本 `V0.913 mod 12`，配套 **Gate 工具箱 1.5**）是面向 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 打造的 1.0 正式版社区胶片固件与桌面工具箱，基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 与 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) 演化而来。

> **真机与仿真双重验证：** **RAM 临时启动** 与 **Flash 固化（`1.51 → 1.52`，可 `1.53` 恢复原厂）** 两条路线均已在真实 DC-G100D V1.5 机身上实拍跑通（`HK=01FF`、`SND=050300C0` 声音表定位成功，零关机卡死、零 SD 卡冲突）；**Gate 1.0** 全量通过 **141 / 141 项自动化测试**（90 项 ARM Unicorn 仿真 + 34 项工具箱 1.5 + 17 项安装器），峰值单步指令稳在 **5.8 M**（< 6.0 M 响应红线），全部 UI + 96 款全球好评 LUT + 29 款片门胶片中文字形 **0 缺失**。

---

### Gate 1.0（`v1.0.0`）+ 工具箱 1.5 核心升级

| 维度 | 之前版本（`v0.6.0` / `v0.9.0`） | Gate 1.0（`v1.0.0`）+ 工具箱 1.5 正式版 |
|---|---|---|
| **EVF 1024×768 全屏居中 + LCD 底栏防丢失修复** | 在 EVF 中菜单偏左上角；EVF 切回 LCD 时残留像素偶发导致底部「胶片/浓度/冷暖…」一排掉出屏幕 | **自动识别 EVF `1024×768` 与 LCD `960×640`** 并以 LCD 底栏高优先级判定 + 原子单趟绘制根治底栏偶发消失，同时在 **`DISP → 显示 → EVF 居中`** 提供手动三档覆盖（自动 / 关 / 开）。EVF 下居中于 `(32, 64)` 铺满 7 套皮肤，关闭完整恢复 768 行原厂画面。 |
| **全局颗粒统一开关（连拍救星）** | 仅支持单卷调节颗粒，切回内置带颗粒胶片时连拍写卡变慢 | 回归并升级 **`DISP → 画面 → 全局颗粒`**（`按胶片 / 全部关闭 / 全部弱 / 全部中 / 全部强`，自动存进 `NOVA.CFG`）。选 **「全部关闭」** 一键关闭全部胶片颗粒，连拍写卡丝滑不卡顿！ |
| **Fn2 统一返回 + 触屏片匣收藏** | Fn2 同时承担「收藏进片匣」「复位参数」「返回」多重功能，切换卡手 | **`Fn2` 全场景彻底统一为返回键**（分色 → 设置 → 选片页 → 关闭；微调页 → 选片页，不误删参数）。收藏进/移出「片匣」独立为右下角 **触屏药丸按钮（`+ 放进片匣` / `已在片匣`）**，手点即存，符合机身直觉！ |
| **96/96 满载全球好评 LUT 库（含富士 Velvia 50 / Provia 100F / LUMIX 精选）** | 65 款 LUT，未填满机身 96 槽位，缺少 Velvia 50 / Provia 100F 与 LUMIX Lab 热榜 | 精选扩展至 **12 大系列 · 96 款满载防断层 LUT**（均配专属 48×64 复古胶片盒面，平均硬件拟合误差仅 `0.94 ΔE`、0 高光翻转），收录 **LUMIX 精选 10 款、富士 Velvia 50 / Provia 100F / NC / NN / CC / Reala Ace / 苏格兰负片 / Eterna / 漂白 / Acros 红黄、柯达 Portra 400/800 / 金 200 / Ultramax / Kodachrome 64 / CineStill 400D & 800T、哈苏、徕卡、理光 GR、森山大道、电影色调（2383/5219/3513/Phantom）、摄影大师与经典胶卷**，并已作为默认内置 LUT 打包进工具箱！ |
| **内置胶卷按组显示开关 + SD 卡实时增删 LUT** | 移出 `MYLUTS.BIN` 后，内置 `NOVALUTS.BIN` 的彩色负片/反转片/电影卷/黑白等仍常驻相机无法隐藏 | 支持在 **工具箱 1.5 LUT 页** 按组一键勾选开关（彩色负片 / 反转片 / 电影卷 / 黑白 / LUMIX 格调 / 创意 / 内置经典 LUT，带 FNV-1a 校验实时写入 `NOVA.CFG`），也可在相机 **`DISP → 显示 → 内置胶卷`** 随时切换「全部显示 / 仅留 LUMIX / 全部隐藏」。支持单款/整组移出、无损追加新 LUT 及傻瓜式 3 步引导！ |
| **拍摄自动静默记录 LUT（`GATE_LOG.TXT`）→ 导出带 LUT 名照片供片门 App 自动识别** | 相机直出 JPG 看不出拍摄时套了哪款 LUT（直接改 `SD:\DCIM\` 文件名又会破坏相机回放） | **零负担方案 A：** 套 LUT 拍照时固件仅在内存环形缓冲记录（`< 0.5 µs`，连拍零写卡、原图不记录），静止 3 秒后静默写入 `SD:\GATE_LOG.TXT`，**绝不修改 `DCIM` 原片**。插卡打开工具箱一键导出为 `P1000123 [富士 Velvia 50].JPG`（含配对 `.RW2`）并无损写入 JPEG `COM` 标签 `GATE_LUT=...`；手机端 **「片门 GATE」** 打开即自动识别（兼容无损标记、文件名 `[LUT名]` 与 SD 卡 `GATE_LOG.TXT` 直读），相框水印自动带出且不对像素二次套 LUT！ |
| **手机「片门 GATE」直传 LUT 到 G100D** | 必须用电脑工具箱 | 实测确认 G100D V1.5 原厂 Wi-Fi 协议为只读，无法无线写 LUT；已在安卓端 **「片门 GATE」** 胶片库实现 **USB-C 线直连（相机 PC 存储模式） / 手机读卡器一键传 LUT**：自动重采样为极速 `17³` 8.3 短名 `.CUB`（保留中文 `TITLE` 与 V-Log 标记）直接写进 `SD:\LUTS\`，开机进「卡上直读」即用！ |

---

### 内置 12 大系列 · 96 款全球好评满载 LUT 清单（已作为默认内置打包进 Gate 1.0）

1. **LUMIX 精选（10）**：安大略 / 大地暖棕 / 落日时分 / 扶桑绯红 / 灰调影迹 / 雨伞街景 / 街头集市 / 青绿苔痕 / 晴天薄荷 / 夏日糖果
2. **哈苏影调（6）**：哈苏自然色 / 哈苏人像 / 哈苏 XPan 彩 / 哈苏 XPan 黑白 / 哈苏鲜艳 / 飞思商业色
3. **徕卡色彩（6）**：徕卡 M9 CCD / 徕卡经典 / 徕卡永恒 / 徕卡当代 / 徕卡黄铜 / 徕卡硒调黑白
4. **富士胶片（15）**：**富士 Velvia 50** / **富士 Provia 100F** / 经典负片 NC / 怀旧负片 NN / 经典正片 CC / 富士 Reala Ace / 富士苏格兰负片 / 富士 Eterna / 富士漂白电影 / 富士 Acros 红 / 富士银盐黄滤 / 富士雷吉人像 / 富士古巴负片 / 富士太平洋蓝 / 富士盛夏暖阳
5. **柯达胶卷（7）**：柯达 Portra 400 / 柯达 Portra 800 / 柯达金 200 / 柯达超极 400 / 柯达克罗姆 64 / 电影卷 400D / 电影卷 800T
6. **理光 GR（6）**：GR 正片 / GR 负片 / GR 高对比黑白 / GR 复古 / GR 漂白 / GR 跨冲
7. **森山大道（4）**：挑衅黑白 / 新宿彩色 / 暗夜霓虹 / 闪光街拍
8. **机型色彩（7）**：索尼电影感 / 索尼 FL 胶片 / 索尼 IN 日系 / 尼康 RED 影调 / 佳能人像 / 松下 S9 日常 / 适马粉蓝
9. **电影色调（11）**：柯达 2383 暖 / 柯达 2383 冷 / 柯达 5219 钨丝 / 富士 3513 电影 / 幻影幽灵白 / 柯达 2393 复古 / ARRI 自然影调 / 16mm 胶片感 / 德州巴黎 / 花样年华 / 韦斯安德森
10. **摄影大师（8）**：莱特纽约 / 艾格尔斯顿 / 斯蒂芬·肖尔 / 恩斯特·哈斯 / 托德·希多 / 格雷格霓虹 / 何藩夕照 / 亚历克斯·韦伯
11. **日系清透（7）**：滨田英明蓝 / 川内伦子微光 / 樱花柔粉 / 镰仓夏日 / 东京胶片夜 / 奥山由之 / 京都抹茶雾
12. **经典胶卷（9）**：富士 400H / 富士 Natura / 爱克发一次性 / 伊尔福 HP5 400 / 宝丽来 SX-70 / Lomo 紫调 / 圣诞彩负 100 / 哈曼凤凰 200 / Lomo 都市灰绿

---

### 相机 × 电脑 × 手机：「片门 GATE」三端联动生态

<p align="center">
  <img src="docs/media/gate-app-poster.jpg" alt="片门 GATE 渲染的 DC-G100D 海报" width="270" align="right" />
</p>

本固件与工具箱和作者的安卓摄影应用 **「片门 GATE」**（RAW 暗房、胶片库、三维机身与相机手帐）师出同门。在 Gate 1.0 中，三端体验全面贯通：

- **机内套 LUT 拍摄自动记录 → 片门 App 自动识别胶片名**：G100D 拍完静默写入 `SD:\GATE_LOG.TXT`（连拍零写卡、绝不改 `DCIM`）；通过工具箱一键无损导出 `P1000123 [富士 Velvia 50].JPG`（含无损 `GATE_LUT=` 标记），或直接用手机读卡器打开照片，片门 App 立刻识别机内所用 LUT 并自动印到胶片相框与水印上（绝不对原图二次套 LUT）。
- **手机 USB-C / 读卡器直传 LUT 到 G100D**：出门没带电脑？在「片门 GATE」胶片库点「传 LUT 给 G100D」，用 USB-C 线直连相机（PC 存储）或插读卡器，一键写出免打包 `17³ .CUB` 到 SD 卡，开机即拍。
- **同一套六大相机包皮肤**：手机端「片门 GATE」最受欢迎的 6 套材质相机包（皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕），全屏适配 G100D LCD 与 EVF。
- **同一套胶片与大师 LUT 库**：工具箱 1.5 同时内置 **96 款全球好评防断层 LUT** + **29 款片门原版胶片**；出门 G100D 实时直出，回家连手机用同一款配方冲 `.RW2` RAW。
- **一个固件包，相机与手机两头通吃**：`Gate1.0-World-Master-96-LUT-Pack.zip`（以及工具箱自制的任意固件包）既能写入 SD 卡，也能直接导入手机端「片门 GATE」。

<br clear="all" />

---

### 下载与安装指南（RAM 临时启动 & Flash 固化双路线）

> **硬性前提：仅适用于 Panasonic LUMIX DC-G100D（`MC3231`），机身固件版本 `V1.5`。** 其他型号或固件版本切勿尝试。

前往 **[GitHub Releases (`v1.0.0`)](https://github.com/hhhjames/gate-on-g100d/releases)** 下载：
- **`Gate-Toolbox-1.0-win64.zip`** — Windows 10/11 64 位首选（便携工具箱 1.5，解压双击 `Gate Toolbox.exe`，免装 Python，支持 SD 卡实时管理 LUT、按组开关内置胶卷、一键导出带 LUT 名照片与傻瓜式图文步骤，默认内置 Gate 1.0、96 款全球好评 LUT、29 款片门胶片、10 款真机快门声）。
- **`Gate1.0-World-Master-96-LUT-Pack.zip`** — 一键完整固件包（Gate 1.0 + 96 款全球好评防断层 LUT 及复古盒面 + 4 台真机快门声，工具箱拖入即写卡，也可导入手机「片门 GATE」）。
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
