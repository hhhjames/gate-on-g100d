<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="片门 GATE — DC-G100D" src="docs/images/logo-dark.svg" width="520" />
  </picture>
</p>

<p align="center">
  <strong>Gate 1.2 · Real-time film looks for the Panasonic LUMIX DC-G100D (stock firmware V1.5)</strong><br />
  松下 LUMIX DC-G100D（机身固件 V1.5）的社区胶片固件：直接在画面上选片，选好只留一盒在右下角；菜单是一座相机展示台；112 款 LUT、八套主题、真机快门声，配 Gate 工具箱 1.7
</p>

<p align="center">
  <a href="#english"><b>English</b></a> ·
  <a href="#简体中文"><b>简体中文</b></a> ·
  <a href="#highlights"><b>Highlights / 核心升级</b></a> ·
  <a href="#downloads--下载"><b>Downloads / 下载</b></a> ·
  <a href="#for-ai-agents--给-ai-agent-的操作指南"><b>AGENTS.md</b></a>
</p>

<p align="center">
  <img alt="Camera" src="https://img.shields.io/badge/Camera-LUMIX%20DC--G100D%20(V1.5)-14160c?style=flat-square" />
  <img alt="Release" src="https://img.shields.io/badge/Gate-1.2%20(V0.914%20mod%2014)-c8ff2e?style=flat-square&labelColor=141612" />
  <img alt="Toolbox" src="https://img.shields.io/badge/Toolbox-1.7%20Portable-232521?style=flat-square" />
  <img alt="Tests" src="https://img.shields.io/badge/Tests-164%2F164%20Emulated-2ea043?style=flat-square" />
  <img alt="RAM Boot" src="https://img.shields.io/badge/RAM%20Boot-1--Session%20Write-2ea043?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

> **Using the original DC-G100 (non-D, firmware 1.31 / 1.30)?** Do **NOT** use files from this repository! Go to the dedicated RAM-only sister repository: **[`hhhjames/gate-on-g100`](https://github.com/hhhjames/gate-on-g100)**.<br />
> **原版松下 DC-G100（非 D 版，固件 1.31 / 1.30）用户请勿混刷本仓库文件！** 请前往纯 RAM 临时启动姐妹仓库：[`hhhjames/gate-on-g100`](https://github.com/hhhjames/gate-on-g100)。

<p align="center">
  <img src="docs/media/gate12-overview.jpg" alt="Gate 1.2: choosing a film on the picture, turning a value, only the box stays, the menu with the drawing of the camera" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate12-themes.jpg" alt="The menu of Gate 1.2 in its eight themes" width="99%" />
</p>
<p align="center">
  <sub>Screens of the firmware itself, run in an emulated camera over a drawn landscape. 画面由固件在模拟相机里画出，背景是画的风景。</sub>
</p>

---

<a id="english"></a>

## English

### What Is Gate on G100D?

**Gate on G100D** (`Gate 1.2`, internally `V0.914 mod 14`, with **Gate Toolbox 1.7**) puts film looks into the live view and the JPEGs of the **Panasonic LUMIX DC-G100D (MC3231, stock firmware V1.5)**. It is a community firmware built on [`frxncyyy/nova`](https://github.com/frxncyyy/nova) and [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d) (**V0.914**).

> **What has been checked, and where.** The two ways onto the camera (**temporary RAM** and **flash `1.51 → 1.52`, undone by `1.53`**) were verified on a real DC-G100D V1.5 with earlier versions of Gate. **Gate 1.2 itself has only run in the emulated camera so far:** 164 / 164 automated tests (110 firmware, 35 toolbox, 19 installer). How fast the menu materials load from a card, and how the moves feel, can only be seen on a camera. If you try it, please open an issue and tell us.

---

<a id="highlights"></a>

### What's New in Gate 1.2

| | |
|---|---|
| **The picture stays free while you choose** | The gradient, the panel and the frame round the name are gone. One narrow line of series names on top, the films on the left, the parameters along the lower edge. About 13 % of the picture is covered (56 % in 1.1). |
| **Only one box stays** | Press SET: the box of the film flies to the lower right corner and everything else leaves. If the camera writes something there, the box moves aside. |
| **Values are bare ticks** | The scale stands on the lower edge of the picture, without a box. |
| **The menu is a stand for your camera** | Full screen. A line drawing of the DC-G100D on the left shows what the camera knows of itself: battery (five steps), shutter count, lens on or off, power-ons, clock. Five pockets on the right hold the settings, and a thin line joins each setting to the part of the camera it concerns. |
| **Turn the camera round** | The front dial, or a tap on the drawing, shows the other side, and Gate remembers it. On the back, the drawn screen is a window: the live picture with the film in it. It shows the part of the picture that lies behind it, in its real size; the camera gives no way to shrink the whole picture into it. |
| **Creative shots** | Eight recipes in the pocket Shoot: light trails, silky water, one person still in a moving crowd, an empty square, panning, star trails, painting with light, zoom burst. Each shows the scene as the moment looks and as the long exposure looks, four steps, and the numbers. **SET sets the film, its values and LiveND and goes back to the live view.** |
| **Eight themes, each with its own hand** | Lime (default, the plainest), leather, camera bag, dots, jewel box, straw bag, cake, and new **Leica red**. Ground, strap, handle, drawing, objects and letters all change. |
| **112 LUTs** | 16 famous stocks more, among them **Kodak ColorPlus 200 (CP200)**, Fuji C200, Pro Image 100, Fortia SP, E100VS and Instax. Packs take up to 128. |

Kept from before: bursts and stills with the film in the JPEG, viewfinder and display followed live (`1024×768`, `1024×384`, `960×640`), global grain, 65:24 XPan guide, the case for your favourites, real shutter sounds, `.CUB` / `.VLT` straight from the card, `GATE_LOG.TXT` for the phone app 片门 GATE.

**What a recipe cannot do:** mode dial, shutter, aperture and ISO stay in your hands, because nobody knows yet where this camera keeps them. Gate shows the four values and repeats them for 9 seconds in the live view. They are starting points worked out at the desk, not tried on a camera. The pictures are simulations drawn for this project, not photographs.

**Not in this version:** sending photos with one key (the functions of the hotspot are known for the DC-G100 V1.3 only), focal length, mode dial and shutter type on the stand.

<p align="center">
  <img src="docs/media/gate12-creative.jpg" alt="The camera from behind with the live picture in its screen; the list of creative shots; light trails; one person still in a moving crowd" width="99%" />
</p>
<p align="center">
  <img src="docs/media/gate12-leica-red.jpg" alt="The theme Leica red: the stand, and the pocket Picture open" width="99%" />
</p>

---

### The 112 LUTs (14 series)

They ship in `dist/gate-1.2/MYLUTS.BIN` and in Toolbox 1.7, each with its box. They are styles made for this camera after the looks these films and cameras are known for, not measurements. Names only describe the style.

1. **LUMIX 精选 (10):** Ontario, Earth, Sunset Hour, Hibiscus, Ash, Umbrella, Street Fair, Teal Moss, Sunny Mint, Summer Candy
2. **哈苏影调 (6):** HNCS, HNCS Portrait, XPan Color, XPan B&W, HNCS Vivid, Phase One
3. **富士胶片 (15):** Velvia 50, Provia 100F, Classic Neg, Nostalgic Neg, Classic Chrome, Reala Ace, Scotland, Eterna, Bleach Bypass, Acros + Red, Acros + Yellow, Reggie's Portra, Classic Cuban Neg, Pacific Blues, Bright Summer
4. **徕卡色彩 (6):** M9 CCD, Classic, Eternal, Contemporary, Brass, Monochrom Selenium
5. **摄影大师 (8):** Saul Leiter, Eggleston, Stephen Shore, Ernst Haas, Todd Hido, Greg Girard, Fan Ho, Alex Webb
6. **日系清透 (7):** Hideaki Hamada, Rinko Kawauchi, Sakura Pastel, Kamakura Summer, Tokyo Film Night, Yoshiyuki Okuyama, Kyoto Matcha
7. **机型色彩 (7):** Sony S-Cinetone, Sony FL, Sony IN, Nikon × RED, Canon Portrait, Lumix S9 Street, Sigma Powder Blue
8. **柯达胶卷 (7):** Portra 400, Gold 200, Ultramax 400, Kodachrome 64, CineStill 400D, CineStill 800T, SantaColor 100
9. **森山大道 (4):** Provoke B&W, Shinjuku Color, Night Neon, Flash Snap
10. **理光 GR (6):** Positive, Negative, Hi-Contrast B&W, Retro, Bleach Bypass, Cross Process
11. **电影色调 (11):** Kodak 2383 warm / cool, Vision3 5219, Fuji 3513, ARRI, Phantom Neutral, 16 mm, Paris Texas, In the Mood for Love, Fallen Angels, Wes Anderson
12. **经典胶卷 (9):** Pro 400H, Natura 1600, Polaroid SX-70, Agfa LeBox, Ilford HP5, LomoChrome Purple, Harman Phoenix 200, Lomo Metropolis, Ferrania P30
13. **国民胶卷 (8, new):** **Kodak ColorPlus 200 (CP200)**, Fuji C200, Kodak Pro Image 100, Fuji Premium 400, Lucky C200, Konica Centuria 100, Agfa Ultra 100, Lomo 800
14. **传奇胶卷 (8, new):** Fuji Fortia SP, Kodak E100VS, Fuji Pro 160NS, Fuji Instax, Kodak Plus-X 125, Lucky SHD 100, Ilford Delta 3200, Rollei Infrared 400

---

<a id="downloads--下载"></a>

### Quick Start & Installation

> **Target Requirement:** **Panasonic LUMIX DC-G100D (`MC3231`), stock firmware `V1.5` ONLY.**

Files in `dist/gate-1.2/`: `G100DLDR.BIN` (Gate), `GATESKIN.BIN` (materials of the menu), `MYLUTS.BIN` (112 LUTs), `NOVALUTS.BIN` (built-in films), `SHUTTER.SND` (shutter sounds), `SHA256SUMS.txt`. Coming from 1.1: `GATESKIN.BIN` is new, copy it too.

#### Pre-Flight Checklist
1. Verify **Version Disp.** shows **Body V1.5** (`DC-G100D`).
2. Set **`Fn4` → `AF/AE LOCK`**, **Photo Style → `Standard`**, **Economy / Sleep → `OFF`**.
3. Windows: use [Zadig](https://zadig.akeo.ie/) (`Options → List All Devices`) to install **`WinUSB`** on **`04DA:2370`** ONLY (never touch `04DA:2372`).

#### Route A · Temporary RAM Mode (Zero Flash Writes — Single Session!)
```powershell
python -m pip install -r port/installer/requirements.txt

# 1. Copy the files of Gate 1.2 to SD root (replace E:\ with your SD drive)
Copy-Item dist\gate-1.2\*.BIN, dist\gate-1.2\SHUTTER.SND E:\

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
# 4. Delete G100DV15.bin and copy the files of Gate 1.2:
Remove-Item E:\G100DV15.bin
Copy-Item dist\gate-1.2\*.BIN, dist\gate-1.2\SHUTTER.SND E:\
```
Already on the Flash loader? Just replace the files on the card with the five from `dist/gate-1.2/` — **zero Flash writes**! Full stock restore: `flash-card --step restore --sd E:\` (`Ver 1.53`).

---

### Camera Controls Quick Reference

Default trigger: **Long-press `DISP` (~0.4 s)**. Configurable in **`DISP → Display → Open Gate`** (`MENU / DISP / Fn1 / Fn2 / Fn3 / Fn4`) and **`Trigger mode`** (`Hold / Short press`).

| Control | Choosing a film | Turning a value | Menu |
|---|---|---|---|
| **Rear dial, ▲ ▼** | Next film | Rear dial turns the value; ▲ ▼ next value | Next pocket / next row |
| **◀ ▶** | Next series | Turn the value | Next pocket / change the setting |
| **Front dial** | To the values | Next value; past the first, back to the films | **Turn the camera**; inside a pocket, the next pocket; in a recipe, compare |
| **SET** | Take this film; **hold: into or out of the case** | Done | Open the pocket / change the setting |
| **DISP** | The menu | The menu | Back to the films; **hold: look at the picture** |
| **Fn1** | Compare with the original | Default | Default |
| **Fn2** | **Back to the film from before, and close** | Back to the films | One step back |
| **Half press** | Takes the film and focuses | same | same |
| **Touch** | Tap a series, a film or a word; rest a finger on a film for the case; tap the picture to finish | Drag the scale | Tap pockets, rows and the handle |

Left alone for 6 seconds, Gate closes by itself and keeps the film. The menu waits for you.

---

### Build & Tests

```powershell
python -B port/developer/s9_bridge/gate_font.py        # after a change of any Chinese text
python -B port/developer/s9_bridge/arm.py standard
python -B tools/gate_skin.py dist/gate-1.2/GATESKIN.BIN   # materials and the pictures of design/shots
python -B port/developer/tests/run.py standard        # 110
python -B toolbox/tests/test_toolbox.py               # 35
python -B port/installer/tests/test_installer.py      # 19
python -B toolbox/make_release.py dist_toolbox --name "Gate Toolbox"
```

---
---

<a id="简体中文"></a>

## 简体中文

### 这是什么项目？

**Gate on G100D**（`Gate 1.2`，内部版本 `V0.914 mod 14`，配 **Gate 工具箱 1.7**）把胶片风格放进 **松下 LUMIX DC-G100D（内部型号 MC3231，机身固件 V1.5）** 的实时取景和 JPEG。它是社区固件，在 [`frxncyyy/nova`](https://github.com/frxncyyy/nova) 和 [`SodaPromise/nova-on-g100d`](https://github.com/SodaPromise/nova-on-g100d)（**V0.914**）的基础上做成。

> **验证到哪一步：** 两种装法（**RAM 临时启动**，**闪存 `1.51 → 1.52`、可用 `1.53` 恢复**）用较早的 Gate 版本在真实的 DC-G100D V1.5 上跑通过。**Gate 1.2 本身目前只在模拟相机里运行过**：164 项自动测试全部通过（固件 110、工具箱 35、安装器 19）。菜单材质从卡里读得快不快、动画顺不顺，只有真机能证明。试过的朋友请到 Issues 说一声。

### Gate 1.2 有什么新的

| | |
|---|---|
| **选片时，画面是干净的** | 渐变、底板、名字外面的框都没有了。上沿一行系列名，左边是胶片，下沿是参数。压到画面的约 13%（1.1 是 56%） |
| **选好，只留一盒** | 按 SET，胶片盒飞到右下角，其余都收起来。相机自己要在那儿写字时，盒子会让开 |
| **刻度直接立在画面上** | 在下沿，不加框 |
| **菜单是一座相机展示台** | 全屏。左边是重画过的 DC-G100D 线稿，说它自己的状态：电量（五档）、快门次数、有没有装镜头、开机次数、时间。右边五个口袋放设置，一根细线把选中的设置连到它管的部位 |
| **相机可以转过来** | 拨前拨轮，或点一下线稿，就看另一面，下次打开还是这一面。背面的屏幕是一扇窗，能看到带着胶片的实时画面。看到的是窗后面那一块，原尺寸；这台相机没有已知的办法把整幅画面缩小放进去 |
| **创意拍法** | 在“拍摄”口袋里，八种：夜晚车流、流水成丝、只有一个人不动、把人清空、追着拍、星轨、用灯画画、变焦拉线。每种都有“那一瞬间”和“长曝光之后”两张对照图、四步做法和一组参数。**按 SET，胶片、参数和实时减光一次设好，直接回到取景** |
| **八套主题，各有手艺** | 经典青柠（默认，最素）、皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕，新增 **徕卡红**。底子、扣带、扣子、线稿、小物件、字体都跟着换 |
| **112 款 LUT** | 新增 16 款名卷：**柯达 CP200（易拍 200）**、富士 C200、柯达 Pro 100、富士 Premium 400、乐凯 C200、柯尼卡 Centuria、爱克发 Ultra 100、Lomo 800；富士 Fortia SP、柯达 E100VS、富士 160NS、Instax、Plus-X 125、乐凯 SHD 100、Delta 3200、罗莱红外 400。一个包最多 128 款 |

**创意拍法做不到的：** 模式拨盘、快门、光圈和 ISO 要自己拨，因为还不知道相机把它们存在哪儿。Gate 会写出这四个数，套用之后再在取景画面上提醒 9 秒。这些数是在桌上算出来的起点，没有在真机上试拍过。效果图是为这个项目画的模拟图，不是照片。

这些 LUT 是照着各款胶片公认的味道为这台相机调的风格，不是对胶片的测量。

之前的都还在：连拍和单张都带胶片、屏幕和取景器实时切换、全局颗粒、65:24 XPan 构图框、片匣收藏、真机快门声、卡里直接放 `.CUB` / `.VLT`、给手机「片门 GATE」用的 `GATE_LOG.TXT`。

**这一版没有：** 一键传图（热点的函数目前只在 DC-G100 V1.3 上找到，DC-G100D V1.5 上还没有）；展示台上也没有焦段、拨盘和快门方式。

**按键有三处和 1.1 不同：** 选片时 `Fn2` 是退回打开前那一款；长按 `SET` 是放进或拿出片匣；调数值时后拨轮改数值，前拨轮换一项。在展示台上，前拨轮是把相机转过来。

---

### 安装与升级

- **已刷过 Flash 加载器的老用户（5 秒无损升级）**：直接将 `dist/gate-1.2/` 中的五个文件 `G100DLDR.BIN`、`GATESKIN.BIN`（新增，菜单材质）、`MYLUTS.BIN`、`NOVALUTS.BIN`、`SHUTTER.SND` 覆盖到 SD 卡根目录（或用 **Gate 工具箱 1.7** 一键写入，先自动备份至 `BACKUP_LDR`），**完全不用再碰 Flash**。
- **RAM 临时启动（零刷 Flash，单轮一次写入）**：
  1. 将 `dist/gate-1.2/` 五个文件复制到 SD 卡根目录。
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
