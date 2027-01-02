<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="GATE for the DC-G100D" src="docs/images/logo-light.svg" width="460" />
  </picture>
</p>

<h3 align="center">Film looks for the Panasonic LUMIX DC-G100D</h3>

<p align="center">Choose a film on the live picture. The JPEG has the colour you saw.</p>

<p align="center">
  <img alt="Camera: DC-G100D, firmware 1.5" src="https://img.shields.io/badge/camera-DC--G100D%20%C2%B7%20firmware%201.5-14160c?style=flat-square" />
  <img alt="Gate 1.3" src="https://img.shields.io/badge/Gate-1.3-c8ff2e?style=flat-square" />
  <img alt="Tests: 184 passed in the emulated camera" src="https://img.shields.io/badge/tests-184%20passed%20(emulated)-2ea043?style=flat-square" />
  <img alt="Licence: MIT + Commons Clause" src="https://img.shields.io/badge/licence-MIT%20+%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center"><a href="docs/install.md">Installation</a> · <a href="docs/guide.md">User guide</a> · <a href="docs/luts.md">Film library</a> · <a href="docs/development.md">Development</a> · <b>English</b> · <a href="README.zh-CN.md">简体中文</a></p>

<p align="center"><img src="docs/media/films-en.jpg" alt="Choosing a film on the live picture: series on top, films on the left, values along the lower edge" width="880" /></p>

Gate is a community firmware. It lives on the SD card, is loaded into the memory of the camera at start, and runs beside the system of the maker. It puts **145 film and camera looks** into the live view, to be chosen and adjusted on the picture itself, and adds a redesigned menu, eight guided recipes for creative shots, and functions for video and display that the camera does not offer. Start without the card and the camera is as built.

> [!IMPORTANT]
> **Only for the DC-G100D (MC3231) with firmware 1.5.** For the original DC-G100 (firmware 1.3) use [gate-on-g100](https://github.com/hhhjames/gate-on-g100). Never mix files of the two cameras.

## Features

### Choosing without covering the picture

The series stand along the top, the films on the left, the values along the lower edge; the middle belongs to the picture. Rest on a film and the picture takes its colours. Press `SET` and one box stays in the corner.

<table>
  <tr>
    <td width="50%"><img src="docs/media/values-en.jpg" alt="Turning a value: the scale stands on the picture" width="100%" /><br /><sub>Turning the warmth</sub></td>
    <td width="50%"><img src="docs/media/box-en.jpg" alt="Shooting: one film box in the lower right corner" width="100%" /><br /><sub>While shooting</sub></td>
  </tr>
</table>

### 145 looks in 14 series

Kodak, Fujifilm, Leica, Hasselblad, Ricoh GR, cinema, black and white, instant film and photographers. Every film is there once. Amount, warmth, contrast, lights, darks, colour and grain can be changed, and each film remembers its own values. Your own `.cube`, `.cub` and `.vlt` files work too. The [film library](docs/luts.md) lists and describes them all.

<p align="center"><img src="docs/media/looks-en.jpg" alt="One photograph as it is and in eleven looks" width="100%" /></p>

<p align="center"><sub>Photograph by the author; the colours are calculated with the very tables of the firmware. Examples of every series are in the <a href="docs/luts.md">film library</a>.</sub></p>

### A menu that draws your camera

The drawing shows battery, shutter count, power-ons, lens and film, and a thin line joins every setting to the part of the camera it concerns. Turn the camera round with the front dial, and the drawn screen shows the live picture with the film in it.

<table>
  <tr>
    <td width="50%"><img src="docs/media/menu-en.jpg" alt="The menu: the front of the camera and its state" width="100%" /></td>
    <td width="50%"><img src="docs/media/menu-back-en.jpg" alt="The menu from behind, with the live picture in the drawn screen" width="100%" /></td>
  </tr>
</table>

### Eight recipes for creative shots

Light trails, silky water, one person still in a moving crowd, an empty square, panning, star trails, painting with light, zoom burst. Each has a before and an after, four steps and the settings. `SET` sets the film, its values and LiveND; the four numbers to dial in stay in the live view for a few seconds.

<table>
  <tr>
    <td width="50%"><img src="docs/media/shots-trails-en.jpg" alt="Recipe: the four steps and settings for light trails" width="100%" /></td>
    <td width="50%"><img src="docs/media/shots-still-en.jpg" alt="Recipe: one person stands still" width="100%" /></td>
  </tr>
</table>

### Eight themes

Ground, strap, letters, scale and even the drawing of the camera change together. The default, Gate Lime, is the plainest.

<p align="center"><img src="docs/media/themes-en.jpg" alt="The menu in its eight themes: Gate Lime, Leather, Camera Bag, Dot Matrix, Jewelry, Straw Bag, Cake Box, Leica Red" width="100%" /></p>

### And also

| Function | What it does |
|---|---|
| **V-Log L** | Films and LUTs keep their colours when the camera is set to the Photo Style V-Log L |
| **Soft light** | Like a mist filter in front of the lens, five strengths, in the JPEG |
| **Film grain** | With each film, or one setting for all, in the JPEG |
| **LiveND** | Averages frames like an ND4 to ND64 filter, saved as RAW and JPEG (beta) |
| **4:3 open gate** | 4K 24p/25p/30p from the full height of the sensor: 3968×2976 read, 3328×2496 recorded |
| **Video** | No recording limit, synchro scan against bands from screens and lamps |
| **Shutter sounds** | Recordings of real cameras for the electronic shutter: Leica M11, Hasselblad 500C and more |
| **Frame guides** | 2.39:1 to 9:16 and 65:24 XPan, with the outside dimmed as much as you like |
| **Battery in figures** | 100%, 75%, 50%, 20% or 5% below the battery sign of the camera |
| **Screen and viewfinder** | Full size on both, each with a layout of its own |
| **English and Chinese** | Two editions with the same functions; the names of the LUTs and the first language differ |

<sub>The screens are drawn by the firmware itself in an emulated camera, over photographs by the author; their colours are calculated with the tables of the firmware and did not come out of a camera. The pictures of the recipes are simulations, not photographs.</sub>

## Compatibility and status

| Item | Status |
|---|---|
| Camera | DC-G100D (MC3231), firmware 1.5. No other model or version |
| Both ways to install | **Real camera.** Done on a DC-G100D with earlier versions of Gate, flash and back to stock included |
| Gate 1.3 | **Emulated.** So far it has run in the emulated camera only; all 184 automated tests pass (127 firmware, 38 toolbox, 19 installer) |
| Settings of the recipes | **Not verified.** Calculated starting points, not tried in the field yet |

If you try it on your camera, please [tell us how it went](https://github.com/hhhjames/gate-on-g100d/issues/new/choose), good or bad.

## Quick start

1. **Download:** Code → Download ZIP, and unpack. The English edition is in [`dist/gate-1.3-en`](dist/gate-1.3-en), the Chinese one in [`dist/gate-1.3`](dist/gate-1.3).
2. **Copy** the five files of that folder (`G100DLDR.BIN` `GATESKIN.BIN` `MYLUTS.BIN` `NOVALUTS.BIN` `SHUTTER.SND`) to the root of the SD card.
3. **Switch on:** the screen says “Gate ready”. Hold `DISP` to open it.

**A camera that never had Gate** needs its loader once. There are two ways:

|  | Memory only (start here) | Flash |
|---|---|---|
| Permanent change | None | A loader of 92 bytes |
| How long it lasts | Until the battery is taken out; the power switch does not matter | Until you restore the stock firmware |
| Risk | None known | **If power fails while writing, the camera may never start again** |

All steps, the graphical **Gate Toolbox** and help with problems are in the [installation guide](docs/install.md).

| Key | While choosing | Key | While choosing |
|---|---|---|---|
| Rear dial, ▲ ▼ | Next film | SET | Take this film; hold for the case |
| ◀ ▶ | Next series | DISP | Open the menu |
| Front dial | To the values | Half press | Take it and focus |

All keys and every setting are in the [user guide](docs/guide.md).

## How it works

```mermaid
flowchart LR
    SD["SD card<br/>G100DLDR.BIN<br/>MYLUTS.BIN"] --> L["Loader"]
    L --> G["Gate<br/>in camera memory"]
    G -- "9×9×9 colour table" --> P["Image processor<br/>of the camera"]
    S["Sensor"] --> P
    P --> V["Live view"]
    P --> J["JPEG and video"]
    S --> R["RAW, untouched"]
```

Gate does not render photographs itself. It turns each film into a colour table of the kind the hardware of the camera understands and leaves the work to the image processor, so the live view shows it in real time, and the preview and the file use the same table. The interface is drawn on the display layer of the camera; shutter, focus and exposure stay with the original system.

## Safety

- **Everyday updates only change files on the SD card.** The camera itself is written to only when you install the flash loader or restore the stock firmware, and then by its own updater.
- **Check first, then write.** The installer compares version and memory of the camera before it writes, stops if anything differs, and reads everything back.
- **It steps aside after a failure.** If a start did not finish, the next one skips Gate and goes straight to the original system.
- **This is unofficial firmware, used at your own risk.** It may affect your warranty.

## Questions

<details>
<summary><b>Does it change RAW files?</b></summary>

No. Films, grain and soft light concern the JPEG and the live view. The exception is LiveND, whose merged result is saved as a new RAW.

</details>

<details>
<summary><b>Do videos get the film colours?</b></summary>

Yes, video uses the same colour table. Grain and soft light go into the JPEG only.

</details>

<details>
<summary><b>Which Photo Style should I use?</b></summary>

Standard or V-Log L. Films and LUTs are calibrated for these two; others shift the colours.

</details>

<details>
<summary><b>Is it still there after switching off?</b></summary>

Yes. With the memory-only way it is gone when the battery is taken out; with the flash loader it stays.

</details>

<details>
<summary><b>May I install a newer firmware from Panasonic?</b></summary>

Not for now. Gate knows firmware 1.5 only.

</details>

<details>
<summary><b>Why do I have to set mode, shutter, aperture and ISO myself?</b></summary>

Where this camera keeps them has not been found yet, so Gate shows them and leaves the dials to you.

</details>

<details>
<summary><b>Will there be film halation?</b></summary>

Not at the moment. It has to step into the moment when the JPEG is saved, and that made a real DC-G100D freeze at switch-off. Soft light uses a filter of the camera itself and does not touch that moment.

</details>

## Documentation

| Document | Contents |
|---|---|
| [Installation](docs/install.md) | Both ways to install, the toolbox, updating, back to stock, problems |
| [User guide](docs/guide.md) | Keys, every setting, all steps of the eight recipes |
| [Film library](docs/luts.md) | Boxes, names and character of the 145 looks, and how to add your own LUTs |
| [Development](docs/development.md) | Structure of the code, build, tests, what must not be touched |
| [CHANGES.md](CHANGES.md) | History of the versions |
| [AGENTS.md](AGENTS.md) | Runbook for AI coding agents |

## Contributing

What helps most are results from real cameras: which camera, which version, what you tried and what happened. Please use the templates under [Issues](https://github.com/hhhjames/gate-on-g100d/issues/new/choose). Before changing code, read [CONTRIBUTING.md](CONTRIBUTING.md).

## Credits and licence

Gate stands on the work of [frxncyyy/nova](https://github.com/frxncyyy/nova) and [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d). Without them there would be no Gate.

**MIT + Commons Clause** ([LICENSE](LICENSE)): free to use, change and share, not to be sold. Licences of others are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), the sources of the shutter sounds in [CREDITS.md](tools/shutter/CREDITS.md). The photographs (`design/photos`, `docs/media`) remain the property of the author and are not covered by this licence; please do not use them elsewhere.

An independent community project, not connected with Panasonic or any other maker. LUMIX, Kodak, Fujifilm, Leica, Hasselblad and the other names belong to their owners and only describe the style here.
