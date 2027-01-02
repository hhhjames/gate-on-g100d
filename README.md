<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="GATE for the DC-G100D" src="docs/images/logo-dark.svg" width="460" />
  </picture>
</p>

<p align="center"><b>English</b> · <a href="README.zh-CN.md">简体中文</a></p>

<h3 align="center">Film looks in the live view and the JPEGs of the Panasonic LUMIX DC-G100D</h3>

<p align="center">
  <img alt="Camera: DC-G100D, firmware 1.5" src="https://img.shields.io/badge/Camera-DC--G100D%20%C2%B7%20firmware%201.5-14160c?style=flat-square" />
  <img alt="Gate 1.2" src="https://img.shields.io/badge/Gate-1.2-c8ff2e?style=flat-square" />
  <img alt="Tests: 173 passed in the emulated camera" src="https://img.shields.io/badge/Tests-173%20passed%20(emulated)-2ea043?style=flat-square" />
  <img alt="License: MIT + Commons Clause" src="https://img.shields.io/badge/License-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center"><img src="docs/media/gate12-overview-en.jpg" alt="Four screens: choosing a film on the live picture, turning a value, only the film box stays in the corner, the menu with a drawing of the camera" width="99%" /></p>

Gate is a community firmware that runs from the SD card. Hold `DISP`, pick a film on the live picture, press `SET`, and shoot: the JPEG has the look you saw.

> [!IMPORTANT]
> **Only for the DC-G100D with Panasonic firmware 1.5.** For the original DC-G100 (firmware 1.3) use **[gate-on-g100](https://github.com/hhhjames/gate-on-g100)**. Never mix files of the two cameras.

**Contents:** [What it does](#what-it-does) · [What has been checked](#what-has-been-checked) · [Files](#files-english-or-chinese) · [Install](#install) · [Keys](#keys) · [The 112 LUTs](#the-112-luts) · [Limits](#limits) · [Build](#build-and-test)

## What it does

- **112 film and camera looks with their boxes:** Kodak ColorPlus 200, Portra 400, Velvia 50, Classic Neg, CineStill 800T, Hasselblad, Leica, Ricoh GR and more, in 14 series. Your own `.cube`, `.cub` and `.vlt` files work too.
- **A clear picture while you choose.** One line of series on top, the films on the left, the values along the lower edge: about 13 % of the picture is covered. Press `SET` and only the box stays, in the corner.
- **Values on the picture:** amount, warmth, contrast, lights, darks, colour, grain.
- **A menu that shows your camera:** battery, shutter count, lens, power-ons and clock on a drawing of the DC-G100D. Turn it round with the front dial, and the drawn screen shows the live picture.
- **Eight recipes for creative shots:** light trails, silky water, one person still in a moving crowd, star trails and more. Each has before-and-after pictures, four steps and the numbers. `SET` sets the film, its values and LiveND.
- **Eight themes, real shutter sounds** (Leica M11, Hasselblad 500C …), a 65:24 guide, and a case for your favourite films.

<p align="center"><img src="docs/media/gate12-creative-en.jpg" alt="The camera from behind with the live picture in its screen, the list of creative shots, light trails, one person still in a moving crowd" width="99%" /></p>
<p align="center"><img src="docs/media/gate12-themes-en.jpg" alt="The menu in its eight themes: Gate Lime, Leather, Camera Bag, Dot Matrix, Jewelry, Straw Bag, Cake Box, Leica Red" width="99%" /></p>

<sub>All screens come from the firmware itself, run in an emulated camera over a drawn landscape. The recipe pictures are simulations drawn for this project, not photographs.</sub>

## What has been checked

| | |
|---|---|
| Ways onto the camera (memory only; flash and back) | On a real DC-G100D, with earlier versions of Gate |
| **Gate 1.2 itself** | **Only in the emulated camera:** 173 automated tests pass (116 firmware, 38 toolbox, 19 installer) |
| Exposure numbers of the recipes | Worked out at the desk, not tried on a camera |

If you try 1.2 on your camera, please open an issue and say how it went.

## Files: English or Chinese

There are two editions with the same features and the same colours. Download this repository (**Code → Download ZIP**) and take the five files of one folder.

| Edition | Folder | Starts in | Names of LUTs and sounds |
|---|---|---|---|
| **English** | [`dist/gate-1.2-en`](dist/gate-1.2-en) | English | English |
| Chinese | [`dist/gate-1.2`](dist/gate-1.2) | Chinese | Chinese |

| File | What it is |
|---|---|
| `G100DLDR.BIN` | Gate |
| `GATESKIN.BIN` | Materials of the menu and the recipe pictures |
| `MYLUTS.BIN` | The 112 LUTs |
| `NOVALUTS.BIN` | The built-in films |
| `SHUTTER.SND` | Shutter sounds |

You can change the language of the menu in both editions (**Display → Language**). If you change from one edition to the other, your settings stay, but favourites and values of the 112 LUTs start again, because they are stored by name.

## Install

**You have Gate in the camera already?** Copy the five files to the root of the SD card. Done.

**First time?** There are two ways. Start with the first one.

| | Memory only | Flash loader |
|---|---|---|
| What changes in the camera | Nothing permanent | A 92-byte loader is written |
| How long it lasts | Until the battery is taken out | Until you restore the stock firmware (`1.53`) |
| Risk | None known: take the battery out for 5 seconds and it is gone | **If power is lost while writing, the camera may never start again** |

<details>
<summary><b>With the toolbox (a window that guides you)</b></summary>

Gate Toolbox 1.7 writes the card, keeps a backup of what was there, manages LUTs and sounds, and leads through both ways of installing. It needs Python 3.11 or newer:

```powershell
python -m pip install -r toolbox/requirements.txt
python -B toolbox/gate_toolbox.py
```

On the first page, **Words on the camera** chooses the edition. The ready-made Windows package on the [Releases](https://github.com/hhhjames/gate-on-g100d/releases) page still belongs to Gate 1.0 (`v1.0.0`), so use the toolbox from this repository for 1.2.

</details>

<details>
<summary><b>By hand: memory only</b></summary>

1. In the camera: check that **Version Disp.** says body **1.5**. Set `Fn4` to **AF/AE LOCK**, Photo Style to **Standard**, and switch the power saving off.
2. Windows, once: with [Zadig](https://zadig.akeo.ie/) (Options → List All Devices) install **WinUSB** for **`04DA:2370`**. Leave `04DA:2372` alone.
3. Copy the files to the card (`E:\` stands for your card):
   ```powershell
   python -m pip install -r port/installer/requirements.txt
   Copy-Item dist\gate-1.2-en\*.BIN, dist\gate-1.2-en\SHUTTER.SND E:\
   ```
4. Card into the camera, switch it off, plug in USB, hold `Fn4 + WB + DISP` and switch it on. Wait 90 seconds, then:
   ```powershell
   python -B port/installer/g100d_installer.py ram
   ```
   If USB stops in between, leave the battery in, switch off, do this step again: it goes on where it stopped.
5. When it says `installed`: unplug USB and switch the camera off and on, **with the battery left in**. The screen says "Gate ready". Hold `DISP`.

</details>

<details>
<summary><b>By hand: flash loader</b></summary>

> ⚠️ **Use a full battery and do not touch the camera while it writes.** Losing power during `1.51`, `1.52` or `1.53` can make the camera unusable, and no other repair is known. At your own risk.

Get `flash-assets-v1.5-key.zip`, `-loader.zip` and `-restore.zip` from [release v0.6.0](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0) and unpack them, so that you have `port/installer/flash_assets/key/G100DV15.bin` and the same in `loader` and `restore`.

**Before steps 1 and 3, format the card in the camera.** `G100DV15.bin` must be the only `.bin` file on it.

1. Write the first updater to the card:
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
   ```
2. Card into the camera, service mode as above (`Fn4 + WB + DISP` and ON, wait 90 seconds), then:
   ```powershell
   python -B port/installer/g100d_installer.py flash-key
   ```
   Unplug USB **without switching the camera off**, press `PLAYBACK`, confirm `Ver 1.51` and wait until the camera has restarted by itself.
3. Write the second updater to the newly formatted card:
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
   ```
   Switch the camera on normally, press `PLAYBACK`, confirm `Ver 1.52` and wait for the restart.
4. Put Gate on the card:
   ```powershell
   Remove-Item E:\G100DV15.bin
   Copy-Item dist\gate-1.2-en\*.BIN, dist\gate-1.2-en\SHUTTER.SND E:\
   ```

Back to the stock firmware: full battery, format the card in the camera, `flash-card --step restore --sd E:\`, switch on, `PLAYBACK`, confirm `Ver 1.53`. To use the camera without Gate for a while, rename `G100DLDR.BIN` to `G100DLDR.OFF`.

</details>

The full instructions, also for AI agents, are in [AGENTS.md](AGENTS.md).

## Keys

Hold `DISP` for 0.4 seconds to open Gate. Another key or a short press can be chosen under **Display**.

| | Choosing a film | Turning a value | Menu |
|---|---|---|---|
| **Rear dial, ▲ ▼** | Next film | Rear dial: turn it. ▲ ▼: next value | Next pocket or row |
| **◀ ▶** | Next series | Turn it | Next pocket, or change the setting |
| **Front dial** | To the values | Next value | Turn the camera round; in a pocket, the next one |
| **SET** | Take this film. Hold: into or out of the case | Done | Open, or change the setting |
| **DISP** | Menu | Menu | Back to the films. Hold: look at the picture |
| **Fn1** | Compare with the original | Default | Default |
| **Fn2** | Back to the film from before, and close | Back to the films | One step back |
| **Half press** | Take the film and focus | same | same |
| **Touch** | Tap a series, film or word; rest on a film for the case | Drag the scale | Tap pockets and rows |

After 6 quiet seconds Gate closes and keeps the film. The menu stays open.

## The 112 LUTs

They are styles made for this camera after the looks these films and cameras are known for, not measurements. Names only describe the style.

<details>
<summary>The whole list (names of the English edition)</summary>

| Series | LUTs |
|---|---|
| **LUMIX Picks** | Summer Candy, Earth, Ontario, Sunny Mint, Ash, Hibiscus, Sunset Hour, Street Fair, Umbrella, Moss Forest |
| **Hasselblad** | XPan Color, XPan B&W, HNCS Portrait, HNCS Natural, HNCS Vivid, Phase One IQ4 |
| **Fujifilm** | Acros + Red, Eterna Cinema, Provia 100F, Reala Ace, Velvia 50, Cuban Neg, Pacific Blues, Eterna Bleach, Bright Summer, Reala Scotland, Acros + Yellow, Reggie's Portra, Nostalgic Neg, Classic Chrome, Fuji Classic Neg |
| **Leica** | Leica M9 CCD, Leica Contemporary, Leica Eternal, Leica Selenium, Leica Classic, Leica Brass |
| **Masters** | Alex Webb, Fan Ho, Ernst Haas, Todd Hido, Stephen Shore, Greg Girard, William Eggleston, Saul Leiter |
| **Airy Japan** | Tokyo Film Night, Kyoto Matcha, Okuyama Soft, Kawauchi Light, Sakura Pastel, Hamada Blue, Kamakura Summer |
| **Camera Looks** | Canon Portrait, Nikon x RED, Lumix S9 Street, Sony FL, Sony IN, Sony S-Cinetone, Sigma Powder Blue |
| **Kodak** | CineStill 400D, CineStill 800T, SantaColor 100, Kodak Ultramax 400, Portra 400, Kodak Gold 200, Kodachrome 64 |
| **Moriyama** | Provoke B&W, Shinjuku Color, Night Neon, Flash Snap |
| **Ricoh GR** | GR Retro, GR Positive, GR Bleach Bypass, GR Negative, GR Cross Process, GR Hi-Contrast B&W |
| **Cinema** | CinePrint 16mm, ARRI Reveal, Fallen Angels, Fuji 3513 Print, Phantom Neutral, Paris Texas, Kodak 2383 Cool, Kodak 2383 Warm, Vision3 5219, Mood for Love, Wes Anderson |
| **Classic Film** | LomoChrome Purple, Lomo Metropolis, Ilford HP5 Plus, Harman Phoenix 200, Polaroid SX-70, Fuji Pro 400H, Natura 1600, Ferrania P30, Agfa LeBox |
| **Everyday Film** | Kodak ColorPlus 200, Fujicolor C200, Kodak Pro Image 100, Fuji Premium 400, Lucky C200, Konica Centuria, Agfacolor Ultra 100, Lomo 800 |
| **Legends** | Fortia SP, Ektachrome E100VS, Fuji Pro 160NS, Fuji Instax, Kodak Plus-X 125, Lucky SHD 100, Delta 3200 Pro, Rollei Infrared 400 |

</details>

## Limits

- **Mode, shutter, aperture and ISO stay in your hands.** It is not known where this camera keeps them, so a recipe shows the four numbers and repeats them for 9 seconds in the live view.
- **The drawn screen on the back shows a part of the live picture** in its real size. No way is known to shrink the whole picture into it.
- **No sending of photos with one key.** The functions of the hotspot are known for the DC-G100 only.
- The stand does not show focal length, mode dial or shutter type.

## Build and test

<details>
<summary>Commands</summary>

Python 3.11 with numpy, Pillow and unicorn, and GCC Arm Embedded 10-2020-q4.

```powershell
python -B port/developer/s9_bridge/gate_font.py                  # after a change of any Chinese text
python -B port/developer/s9_bridge/arm.py standard english       # both editions
python -B tools/english.py                                       # dist/gate-1.2 -> dist/gate-1.2-en
python -B port/developer/tests/run.py standard                   # 116
python -B toolbox/tests/test_toolbox.py                          # 38
python -B port/installer/tests/test_installer.py                 # 19
python -B toolbox/make_release.py <empty folder> --name "Gate Toolbox"
```

</details>

Rules for changes are in [AGENTS.md](AGENTS.md), the history is in [CHANGES.md](CHANGES.md).

## License and thanks

Built on [frxncyyy/nova](https://github.com/frxncyyy/nova) and [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d) (V0.914). **MIT + Commons Clause** ([LICENSE](LICENSE)): free to use, change and share, not to be sold. See also [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and the [sources of the shutter sounds](tools/shutter/CREDITS.md).

An independent community project, not connected with Panasonic or any other maker. LUMIX and the other names belong to their owners.
