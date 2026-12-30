<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="片门 GATE — DC-G100D" src="docs/images/logo-dark.svg" width="520" />
  </picture>
</p>

<p align="center">
  <strong>Gate 1.1 (V0.914 mod 13) · Real-Time Film &amp; 96-LUT Firmware, Single-Session RAM Boot, 3-Mode EVF (960×640 / 1024×768 / 1024×384) Live Hot-Switch, Unobstructed Center Scrim, Fn1–Fn4 + Short-Press Trigger, 6 Tactile Camera-Bag Themes, 65:24 XPan Guide, Silent LUT Logger &amp; Toolbox 1.6 for Panasonic LUMIX DC-G100D (V1.5)</strong><br />
  专为松下 LUMIX DC-G100D（机身固件 V1.5）打造的 1.1 社区胶片固件：跟进上游 V0.914 底层架构、单轮一次写入 RAM 引导、全三档 EVF/LCD（960×640 / 1024×768 / 1024×384）一级与二级菜单实时对齐热切换、轻透不遮中心对焦主体渐变、Fn1–Fn4 与短按触发、96 款全球好评防断层 LUT、片门六大相机包像素材质主题、65:24 XPan 构图框、真机快门声与工具箱 1.6
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#简体中文"><b>简体中文</b></a> ·
  <a href="#gate-11-highlights--gate-11-核心升级"><b>Highlights / 核心升级</b></a> ·
  <a href="#downloads--下载"><b>Downloads / 下载</b></a> ·
  <a href="#for-ai-agents--给-ai-agent-的操作指南"><b>AGENTS.md</b></a>
</p>

<p align="center">
  <img alt="Camera" src="https://img.shields.io/badge/Camera-LUMIX%20DC--G100D%20(V1.5)-14160c?style=flat-square" />
  <img alt="Release" src="https://img.shields.io/badge/Gate-1.1%20(V0.914%20mod%2013)-c8ff2e?style=flat-square&labelColor=141612" />
  <img alt="Toolbox" src="https://img.shields.io/badge/Toolbox-1.6%20Portable-232521?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/Tests-147%2F147%20PASS-2ea043?style=flat-square" />
  <img alt="RAM Boot" src="https://img.shields.io/badge/RAM%20Boot-1--Session%20Write-2ea043?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

> **Using the original DC-G100 (non-D, firmware 1.31 / 1.30)?** Do **NOT** use files from this repository! Go to the dedicated RAM-only sister repository: **[`hhhjames/gate-on-g100`](https://github.com/hhhjames/gate-on-g100)**.<br />
> **原版松下 DC-G100（非 D 版，固件 1.31 / 1.30）用户请勿混刷本仓库文件！** 请前往纯 RAM 临时启动姐妹仓库：[`hhhjames/gate-on-g100`](https://github.com/hhhjames/gate-on-g100)。

<p align="center">
  <img src="docs/media/gate11-evf-scrim.jpg" alt="Gate 1.1 Clear Center Film Picker, EVF 1024x768 Fullscreen & 1024x384 Half-Height Live Alignment" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-bag-themes-menu.jpg" alt="Gate 1.1 Full-Screen Studio Menu with 6 Tactile GATE Camera-Bag Themes & 3:2 Live View Cutout" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate09-hasselblad-xpan.jpg" alt="Gate 1.1 Hasselblad Series & 65:24 XPan Frame Guide" width="49%" />
  &nbsp;
  <img src="docs/media/gate09-lut-calibration.jpg" alt="Gate 1.1 G100D 9x9x9 Hardware Anti-Banding & Anti-Cast Proof Sheet" width="49%" />
</p>

---

<a id="english"></a>

## English

### What Is Gate on G100D?

**Gate on G100D** (`Gate 1.1` / internal `V0.914 mod 13`, paired with **Gate Toolbox 1.6**) is a refined community film-emulation firmware & desktop toolkit for the **Panasonic LUMIX DC-G100D (MC3231, stock firmware V1.5)**, built on [`frxncyyy/nova`](https://github.com/frxncyyy/nova) and [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) (**V0.914**).

> **Verification Status:** Base hardware routes (**Temporary RAM** & **Persistent Flash `1.51 → 1.52`, reversible via `1.53`**) are verified on a real DC-G100D V1.5 body (`HK=01FF`, `SND=050300C0`). **Gate 1.1** passes **147 / 147 automated tests** (94 ARM Cortex-A7 Unicorn emulation + 34 Gate Toolbox 1.6 + 19 Installer), frees **11,008 B** of LDR headroom after scratch/sound buffers (`51,064 B` raw image slack), cuts worst-case frame latency from `5.8 M` to **`5.0 M` instructions**, and has **0 missing CJK glyphs** across the entire UI, all 96 global master LUTs, and 29 GATE films.

---

<a id="gate-11-highlights--gate-11-核心升级"></a>

### What's New in Gate 1.1 (`V0.914 mod 13`) + Toolbox 1.6

| Area | Improvement in Gate 1.1 |
|---|---|
| **3-Mode Authoritative EVF/LCD Alignment + Live Hot-Switch** | Replaced pixel heuristics with the camera's authoritative hardware display register **`0x084753F4`**: **`0` = LCD `960×640`**, **`1` = EVF `1024×768`**, **`12` = EVF half-height `1024×384`** (hardware 2× vertical stretch). Polls live **inside both 1st-level Film Picker and 2nd-level Studio Menu**, re-aligns immediately on LCD↔EVF switches, renders crisp 2:1 aspect-accurate UI in mode `12`, extends all 7 themes edge-to-edge, and restores all `768` rows cleanly on close. |
| **Single-Session RAM & `flash-key` Injection** | Mirrors upstream V0.914 (`setup_delay=0.03` pre-`_setup(1)`): all **62 halfwords (`ram`)** and **32 halfwords (`flash-key`)** complete in **1 USB session** instead of 4 / 2 reboots! Partial-write resume stays built in if a session ever times out. |
| **Lighter Scrim · Clear Center Focus Subject** | Reduced both horizontal (`SIDE_FLAT=300`, fading to `0` by `x=396`, max alpha `118`) and vertical gradients (`y=74..542` completely `alpha=0` on Film Picker; `y=0..376` completely `alpha=0` on Adjust; max alpha `168–174`). Your central focus subject stays 100% sharp and unobstructed! |
| **Upstream V0.914 Core Parity** | Descending `cre_tsk` (`0x04BA50B4`, ceiling `0x06A4C51C`) with `acre_tsk` fallback; shutdown transition guard (`0x06A41D94 == 6`); expanded shortcuts **`Fn1 / Fn2 / Fn3 (LVF) / Fn4 (AF/AE)`** + **Hold / Short-press trigger mode** (`< 380 ms` opens Gate, `≥ 380 ms` or combo hands off to stock); `1024`-wide `lut_bake.h` row buffer; `grain` re-arm guard when `cfg_load_result > 0`. |
| **Performance & Memory Headroom** | Moved `can` column scratch into `.bss`, tuned `bitmap.inc` RLE cache (`48` slots / `8 KiB`) and picker render budget: **`11,008 B` free** after scratch/sound buffers (`128 B` in Gate 1.0) and peak frame latency dropped to **`5.0 M` instructions**. |
| **Studio Menu Live Preview Window (Honest Technical Note)** | On DC-G100D (`MC3231`), **Video Plane Layer 0** and **OSD Layer 1** are independent hardware planes. Neither upstream repo maps an AVIO PiP scaler or live YUV DMA address, and unverified MMIO writes are unsafe — so the right-side box remains a **100% transparent 3:2 live cutout** (never a fake cropped copy), now labeled **`取景窗口 · 长按 DISP 全屏` / `LIVE · Hold DISP full`**. Holding **`DISP`** instantly gives a full-screen unobstructed preview; **`PROBE.TXT`** now logs read-only **`DM=`** and **`AVIO=`** fields for future research. |
| **All Gate 1.0 Pillars Preserved** | 96/96 G100D-calibrated global master LUTs (incl. Velvia 50, Provia 100F, LUMIX Lab), 7 tactile 「片门 GATE」 camera-bag themes, 65:24 XPan guide, Global Grain burst-safe master switch, unified `Fn2` Back + Touch Favorite Pill, toggleable built-in film shelves, silent `GATE_LOG.TXT` shot logger → lossless tagged export for mobile 「片门 GATE」, real CC0 shutter sounds & direct SD `.CUB`/`.VLT` auto-read. |

<p align="center">
  <img src="docs/media/gate09-real-boxes-20.jpg" alt="Authentic 35mm Retail Film Box Fronts" width="46%" />
  &nbsp;
  <img src="docs/media/toolbox-sounds.jpg" alt="Gate Toolbox Shutter Sound Waveform Trimmer" width="49%" />
</p>

---

### Complete 96-LUT Global Master Library (12 Clean Series, 96/96 Slots)

All **96 LUTs** (with bespoke `48×64` retro covers, `0.94 ΔE` mean hardware fit, 0 highlight reversals) ship in `dist/gate-1.1/MYLUTS.BIN` and Toolbox 1.6:

1. **LUMIX 精选 (10):** Ontario, Earth, Sunset Hour, Hibiscus, Ash, Umbrella, Street Fair, Teal Moss, Sunny Mint, Summer Candy
2. **哈苏影调 (6):** HNCS, HNCS Portrait, XPan Color, XPan Orange-Filter B&W, HNCS Vivid, Phase One IQ4
3. **徕卡色彩 (6):** M9 CCD, Classic, Eternal, Contemporary, Brass, M11 Monochrom Selenium
4. **富士胶片 (15):** **Velvia 50**, **Provia 100F**, Classic Neg NC, Nostalgic Neg NN, Classic Chrome CC, Reala Ace, Reala Ace Scotland, Eterna, Bleach Bypass, Acros + Red, Acros + Yellow, Reggie's Portra, Classic Cuban Neg, Pacific Blues, Bright Summer
5. **柯达胶卷 (7):** Portra 400, Portra 800, Gold 200, Ultramax 400, Kodachrome 64, CineStill 400D, CineStill 800T
6. **理光 GR (6):** Positive, Negative, Hi-Contrast B&W, Retro, Bleach Bypass, Cross Process
7. **森山大道 (4):** Provoke B&W, Shinjuku Color, Shinjuku Night Neon, Flash Snap 28mm
8. **机型色彩 (7):** Sony S-Cinetone, Sony FL, Sony IN, Nikon × RED CineBias, Canon EOS Portrait, Lumix S9 Street, Sigma fp Powder Blue
9. **电影色调 (11):** Kodak 2383 D55/D65, Vision3 500T (5219), Eterna-CP 3513, Phantom Neutral, Kodak 2393, ARRI Reveal, CinePrint16, Paris Texas, WKW 2000, Wes Anderson
10. **摄影大师 (8):** Saul Leiter, Eggleston, Stephen Shore, Ernst Haas, Todd Hido, Greg Girard, Fan Ho, Alex Webb
11. **日系清透 (7):** Hideaki Hamada, Rinko Kawauchi, Sakura Soft Pastel, Kamakura Summer, Tokyo Film Night, Yoshiyuki Okuyama, Kyoto Matcha Mist
12. **经典胶卷 (9):** Pro 400H, Natura 1600, Agfa LeBox 400, Ilford HP5 Plus, Polaroid SX-70, LomoChrome Purple, SantaColor 100, Harman Phoenix 200, Lomo Metropolis

---

<a id="downloads--下载"></a>

### Quick Start & Installation

> **Target Requirement:** **Panasonic LUMIX DC-G100D (`MC3231`), stock firmware `V1.5` ONLY.**

Files in `dist/gate-1.1/`: `G100DLDR.BIN`, `MYLUTS.BIN`, `NOVALUTS.BIN`, `SHUTTER.SND`, `SHA256SUMS.txt`.

#### Pre-Flight Checklist
1. Verify **Version Disp.** shows **Body V1.5** (`DC-G100D`).
2. Set **`Fn4` → `AF/AE LOCK`**, **Photo Style → `Standard`**, **Economy / Sleep → `OFF`**.
3. Windows: use [Zadig](https://zadig.akeo.ie/) (`Options → List All Devices`) to install **`WinUSB`** on **`04DA:2370`** ONLY (never touch `04DA:2372`).

#### Route A · Temporary RAM Mode (Zero Flash Writes — Single Session!)
```powershell
python -m pip install -r port/installer/requirements.txt

# 1. Copy Gate 1.1 files to SD root (replace E:\ with your SD drive)
Copy-Item dist\gate-1.1\G100DLDR.BIN, dist\gate-1.1\MYLUTS.BIN, dist\gate-1.1\NOVALUTS.BIN, dist\gate-1.1\SHUTTER.SND E:\

# 2. Insert SD card -> OFF -> plug USB -> hold Fn4 + WB + DISP + ON -> wait 90 s -> run (single session!):
python -B port/installer/g100d_installer.py ram
#    (If interrupted by USB timeout: keep battery IN, switch OFF -> Fn4+WB+DISP+ON -> wait 90 s -> re-run; resumes automatically.)

# 3. Unplug USB -> OFF -> ON (keep battery IN). LCD shows "Gate ready" ("Gate 已就绪"). Long-press DISP to open!
```
Pulling the battery for 5 s removes RAM mode completely.

#### Route B · Persistent Flash Mode (`1.51 → 1.52`, Reversible via `1.53`)
> **⚠️ Risk Warning:** Power loss during `1.51 / 1.52 / 1.53` can brick the camera. Always use a **full 4-bar battery** and a freshly **in-camera formatted SD card** containing **ONLY `G100DV15.bin`**.

```powershell
# 1. Clean card -> stage 1.51 key updater
python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
# 2. Service mode (wait 90 s) -> single-session flash-key (32 halfwords)
python -B port/installer/g100d_installer.py flash-key
#    Unplug USB WITHOUT turning off -> press PLAYBACK -> confirm Ver 1.51 -> wait for reboot.
# 3. Clean card -> stage 1.52 loader updater -> normal power ON -> PLAYBACK -> confirm Ver 1.52.
python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
# 4. Delete G100DV15.bin and copy Gate 1.1 files:
Remove-Item E:\G100DV15.bin
Copy-Item dist\gate-1.1\G100DLDR.BIN, dist\gate-1.1\MYLUTS.BIN, dist\gate-1.1\NOVALUTS.BIN, dist\gate-1.1\SHUTTER.SND E:\
```
Already on the Flash loader? Just swap the four files from `dist/gate-1.1/` on SD root — **zero Flash writes**! Full stock restore: `flash-card --step restore --sd E:\` (`Ver 1.53`).

---

### Camera Controls Quick Reference

Default trigger: **Long-press `DISP` (~0.4 s)**. Configurable in **`DISP → Display → Open Gate`** (`MENU / DISP / Fn1 / Fn2 / Fn3 / Fn4`) and **`Trigger mode`** (`Hold / Short press`).

| Control | Film Picker | Tuning Parameter | Studio Menu |
|---|---|---|---|
| **Rear Dial / ▲ ▼** | Select film | Adjust / switch parameter | Move row |
| **◀ ▶** | Switch series tab | Adjust value | Change setting |
| **Front Dial** | Jump to tuning | Switch parameter | Switch tab |
| **`Fn1`** | Toggle Off / restore | Reset parameter | Reset Picture row |
| **`Fn2`** | **Unified Back → Close** | **Unified Back → Film Picker** | **Unified Back** (`Mixer → Menu → Film`) |
| **`DISP`** | Open Studio Menu; hold peeks original | Same | Back to films; **hold = full-screen live view** |
| **`SET` / `PLAY` / Tap image** | Confirm & close | Confirm & close | Toggle / exit |
| **Touch shortcuts** | **Bottom-right `+ 放进片匣` pill = favorite**; **tap canister = A/B original** | Swipe dial tape | Tap tabs/rows; tap 3:2 cutout to shoot |

---

### Build & Tests

```powershell
python -B port/developer/s9_bridge/gate_font.py
python -B port/developer/s9_bridge/arm.py standard
python -B port/developer/tests/run.py standard        # 94/94 PASS (peak 5.0 M)
python -B toolbox/tests/test_toolbox.py               # 34/34 PASS
python -B port/installer/tests/test_installer.py      # 19/19 PASS
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 1.1` / 内部版本 `V0.914 mod 13`，配套 **Gate 工具箱 1.6**）是面向 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 的社区胶片实时 LUT 固件与桌面工具箱，基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 与 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d)（**V0.914**）持续演进。

> **验证状态：** **RAM 临时启动** 与 **Flash 固化（`1.51 → 1.52`，可 `1.53` 恢复原厂）** 基础路线已在真实 DC-G100D V1.5 机身上验证跑通（`HK=01FF`、`SND=050300C0`）。**Gate 1.1** 全量通过 **147 / 147 项自动化测试**（94 项 ARM Unicorn 仿真 + 34 项工具箱 1.6 + 19 项安装器），LDR 缓冲后余量提升至 **11,008 B**，峰值单步指令从 `5.8 M` 降至 **`5.0 M`**，全部 UI + 96 款全球好评 LUT + 29 款片门胶片中文字形 **0 缺失**。

---

### Gate 1.1（`V0.914 mod 13`）+ 工具箱 1.6 核心升级

| 项目 | Gate 1.1 改进内容 |
|---|---|
| **EVF / LCD 全三档硬件寄存器对齐 + 实时热切换** | 弃用易误判的像素特征检测，改读机身权威硬件寄存器 **`0x084753F4`**：**`0` = LCD `960×640`**、**`1` = EVF `1024×768`**、**`12` = EVF 半高 `1024×384`（硬件纵向 2× 拉伸）**。在一级选片页与二级暗房菜单内**实时轮询热切换**，切屏立刻重新对齐，半高模式按 2:1 精确绘制不裁切不拉伸，关闭时完整恢复 768 行原厂画面。 |
| **单轮一次写入 RAM 注入（跟进 V0.914）** | 新增 `_setup(1)` 前 `setup_delay=0.03` 延迟：**`ram`（62 半字）与 `flash-key`（32 半字）均可一次 USB 会话直接写完**，告别 4 轮 / 2 轮反复开关机！若偶发超时仍自动保留断点支持续写。 |
| **选片渐变轻透化 · 屏幕中心对焦主体零遮挡** | 同步收窄并减淡上下及左右渐变遮罩（左侧 `SIDE_FLAT=300`、`x=396` 处归零，最大 alpha `118`；选片页 `y=74..542` 中心区与调校页 `y=0..376` 全程 `alpha=0`；底部暗场降至 `168–174`）。选 LUT 时屏幕中心主体清晰通透、毫不遮挡！ |
| **上游 V0.914 架构全面跟进** | 倒序安全 `cre_tsk`（`0x04BA50B4`，上限 `0x06A4C51C`）失败回退 `acre_tsk`；关机过渡保护（`0x06A41D94 == 6`）；快捷键扩展至 **`Fn1 / Fn2 / Fn3 (LVF) / Fn4 (AF/AE)`** + **长按 / 短按触发模式**（短按仅实时取景 `<380ms` 生效，长按 `≥380ms` 或组合键交回原厂）；`lut_bake.h` 1024 宽行缓冲；颗粒仅在成功读取配置后自动重武装。 |
| **体积与性能大幅优化** | 调整 `.bss.cols` 与备份位图 RLE 缓存（`48` 槽 / `8 KiB`），释放 **`11,008 B` LDR 余量**（1.0 仅 `128 B`），峰值指令耗时降至 **`5.0 M`**（远低于 `6.0 M` 响应红线）。 |
| **二级菜单右侧取景窗说明（如实披露）** | DC-G100D（`MC3231`）的**视频层（Layer 0）**与**OSD 图形层（Layer 1）**是两套独立硬件平面；目前任何上游仓库都未映射 AVIO 缩放器或实时 YUV DMA 地址，严禁写入未验证的 MMIO 寄存器。因此右侧保留 **100% 透明的 3:2 实时取景窗口**（不做伪造裁切），并更新标题为 **`取景窗口 · 长按 DISP 全屏`**；**长按 `DISP`** 即可瞬间全屏无遮挡预览。`PROBE.TXT` 新增只读 **`DM=`** 与 **`AVIO=`** 字段便于后续研究。 |
| **完整保留 Gate 1.0 特色优势** | 12 系列 96/96 满载防断层全球好评 LUT（含富士 Velvia 50 / Provia 100F / LUMIX 精选）、片门六大相机包像素材质主题、哈苏 65:24 XPan 构图框、全局颗粒连拍救星、Fn2 统一返回 + 触屏片匣收藏、内置胶卷按组开关、`GATE_LOG.TXT` 静默记录 + 工具箱无损导出供手机「片门 GATE」自动识别、真机 CC0 快门声与根目录 `.CUB`/`.VLT` 直读。 |

---

### 安装与升级

- **已刷过 Flash 加载器的老用户（5 秒无损升级）**：直接将 `dist/gate-1.1/` 中的 `G100DLDR.BIN`、`MYLUTS.BIN`、`NOVALUTS.BIN`、`SHUTTER.SND` 覆盖到 SD 卡根目录（或用 **Gate 工具箱 1.6** 一键写入，先自动备份至 `BACKUP_LDR`），**完全不用再碰 Flash**。
- **RAM 临时启动（零刷 Flash，单轮一次写入）**：
  1. 将 `dist/gate-1.1/` 四个文件复制到 SD 卡根目录。
  2. 相机菜单设 **`Fn4 = AF/AE LOCK`**、照片格调「标准」、关闭省电睡眠。
  3. 关机按住 **`Fn4 + WB + DISP`** 拨 ON，直连 USB 等满 90 秒后运行 `python -B port/installer/g100d_installer.py ram`（Windows 首次需 Zadig 给 `04DA:2370` 装 `WinUSB`，切勿动 `04DA:2372`）。
  4. 提示 `installed` 后拔线 → 电源开关 `OFF → ON`（**不拔电池**），顶部出现 **`Gate 已就绪`** 即可长按 `DISP` 开启！拔电池 5 秒即 100% 恢复原厂。
- **Flash 固化（`1.51 → 1.52`，可 `1.53` 恢复）**：务必满电四格电池 + **先在相机内格式化 SD 卡**确保根目录**唯一只有 `G100DV15.bin`**；`flash-key` 现同样为**单轮一次写入**。详见 [`AGENTS.md`](AGENTS.md)。

---

<a id="for-ai-agents--给-ai-agent-的操作指南"></a>

## For AI Agents · 给 AI Agent 的操作指南

请先完整阅读根目录的 [`AGENTS.md`](AGENTS.md)。完整的版本变更记录见 [`CHANGES.md`](CHANGES.md)。

## 开源许可与致谢

- 基于 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 与 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d)（V0.914），采用 **MIT + Commons Clause**（[`LICENSE`](LICENSE)）：源码公开、免费使用、允许修改与分享，**严禁商业出售**。
- 第三方声明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与 [`tools/shutter/CREDITS.md`](tools/shutter/CREDITS.md)。
- 独立社区开源项目，与松下等任何厂商无关，刷机风险自负。
