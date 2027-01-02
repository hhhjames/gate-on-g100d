# Installation · DC-G100D

[Home](../README.md) · **Installation** · [User guide](guide.md) · [Film library](luts.md) · [Development](development.md) · [简体中文](install.zh-CN.md)

> [!IMPORTANT]
> Only for the **DC-G100D with firmware 1.5**. Check it under Version Disp. in the menu of the camera. Do not try any other model or version.

[Choose your way](#choose-your-way) · [Files and editions](#files-and-editions) · [Gate Toolbox](#gate-toolbox) · [Preparation](#preparation) · [Way 1: memory only](#way-1-memory-only) · [Way 2: flash loader](#way-2-flash-loader) · [Updating](#updating) · [Switching off and undoing](#switching-off-and-undoing) · [Problems](#problems)

## Choose your way

| Your situation | Go to |
|---|---|
| Gate is in the camera already | [Updating](#updating): copy the five files to the card |
| First time | [Way 1: memory only](#way-1-memory-only). Taking the battery out undoes it, so it is the one to try first |
| Tried it, want to keep it | [Way 2: flash loader](#way-2-flash-loader). Once and for all, with a risk: read it first |
| No command line, please | [Gate Toolbox](#gate-toolbox): a window that leads through every step |

## Files and editions

Download this repository (**Code → Download ZIP**) and unpack it. The two editions have the same functions and the same colours; take one of the folders.

| Edition | Folder | Starts in | Names of the LUTs and sounds |
|---|---|---|---|
| English | [`dist/gate-1.3-en`](../dist/gate-1.3-en) | English | English |
| Chinese | [`dist/gate-1.3`](../dist/gate-1.3) | Chinese | Chinese |

| File | Contents | Needed |
|---|---|---|
| `G100DLDR.BIN` | Gate | yes |
| `MYLUTS.BIN` | The 102 LUTs and their boxes | without it only the built-in films |
| `NOVALUTS.BIN` | Colour tables of the built-in films | without it some built-in films are missing |
| `GATESKIN.BIN` | Materials of the menu and pictures of the recipes | without it the menu has a plain ground |
| `SHUTTER.SND` | Shutter sounds | without it the sound of the camera |

`SHA256SUMS.txt` holds their checksums and does not belong on the card. In both editions the language of the menu can be changed under **Display → Language**.

## Gate Toolbox

It writes the card, keeps a backup of what was there, checks every file, manages LUTs and shutter sounds and leads through both ways to install. It needs Python 3.11 or newer:

```powershell
python -m pip install -r toolbox/requirements.txt
python -B toolbox/gate_toolbox.py
```

<p align="center"><img src="media/toolbox-en.jpg" alt="The window of Gate Toolbox" width="100%" /></p>

On the first page, **Words on the camera** chooses the edition. The ready-made Windows package under [Releases](https://github.com/hhhjames/gate-on-g100d/releases) still belongs to Gate 1.0; for 1.3 use the toolbox of this repository.

## Preparation

1. **Camera:** `Fn4` to **AF/AE LOCK**, Photo Style to **Standard**, power saving off.
2. **Computer:** Windows, Python 3.11 or newer, a USB cable that carries data. Open PowerShell in the root of the repository:
   ```powershell
   python -m pip install -r port/installer/requirements.txt
   ```
3. **Driver, once:** start the camera in service mode (off, then hold `Fn4 + WB + DISP` and switch on), plug in USB, open [Zadig](https://zadig.akeo.ie/), Options → List All Devices, choose **`04DA:2370`** and install **WinUSB**. Leave `04DA:2372` alone, that is the normal USB drive mode.
4. **SD card:** copy the five files to its root; `E:\` stands for your card:
   ```powershell
   Copy-Item dist\gate-1.3-en\*.BIN, dist\gate-1.3-en\SHUTTER.SND E:\
   ```

## Way 1: memory only

Not a byte of flash is changed. Take the battery out and the camera is as built.

1. Card into the camera, camera off, USB plugged in. Hold `Fn4 + WB + DISP`, switch on, let go, and **wait 90 seconds**.
2. Write the memory:
   ```powershell
   python -B port/installer/g100d_installer.py ram
   ```
   If USB stops in between, **leave the battery in**. Switch off, enter service mode again and repeat this step: it goes on where it stopped.
3. When it is done, unplug USB, switch off and on as usual, **with the battery left in**. The screen says “Gate ready”. Hold `DISP` to open it.

## Way 2: flash loader

> [!CAUTION]
> **Use a full battery and do not touch the camera while it writes.** If power fails during `1.51`, `1.52` or `1.53`, the camera may never start again, and no other repair is known. Try way 1 first and then decide. At your own risk.

The updater of the camera writes two signed packages and leaves a loader of 92 bytes. From then on Gate is loaded from the card at every start, battery out or not.

1. Get `flash-assets-v1.5-key.zip`, `-loader.zip` and `-restore.zip` from [v0.6.0](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0) and unpack them to `port/installer/flash_assets/key/G100DV15.bin`, and the same for `loader` and `restore`.
2. **Format the card in the camera** and write the first package to it. It must be the only `.bin` file on the card:
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
   ```
3. Card into the camera, service mode, wait 90 seconds, then:
   ```powershell
   python -B port/installer/g100d_installer.py flash-key
   ```
   When it is done, unplug USB **without switching off**, press playback, confirm `Ver 1.51` and wait two or three minutes until the camera has restarted by itself.
4. **Format the card again** and write the second package:
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
   ```
   Switch on as usual (no service mode), press playback, confirm `Ver 1.52` and wait for the restart.
5. Remove the package and put Gate on the card:
   ```powershell
   Remove-Item E:\G100DV15.bin
   Copy-Item dist\gate-1.3-en\*.BIN, dist\gate-1.3-en\SHUTTER.SND E:\
   ```

## Updating

Copy the five new files over the old ones and switch the camera off and on. The loader stays as it is. Your settings, your case and the values of every film are in `NOVA.CFG` on the card and stay.

**From 1.2 or older:** the LUTs have been sorted anew, and ten that were also built in are gone. Where you had chosen one of them or kept it in the case, the built-in film of that name takes its place.

**From one edition to the other:** your settings stay, but the LUTs have other names, so favourites and values of these start again.

## Switching off and undoing

| What you want | How |
|---|---|
| For a while | Rename `G100DLDR.BIN` to `G100DLDR.OFF`, or use a card without Gate |
| Undo memory only | Take the battery out for 5 seconds. Or, with the battery in, service mode and `python -B port/installer/g100d_installer.py ram --restore-hook` |
| Back to the stock firmware | Writes to flash, so use a full battery. Format the card in the camera, `python -B port/installer/g100d_installer.py flash-card --step restore --sd E:\`, switch on, press playback, confirm `Ver 1.53`, wait for the restart |

## Problems

| What you see | What to do |
|---|---|
| No “Gate ready” at start | Switch off and on once more: after a start that did not finish, Gate steps aside once. Still nothing: are the five files in the root of the card, with names in capitals? With memory only, write the memory again if the battery was out |
| The computer does not find the camera | The camera has to be in service mode and the driver has to sit on `04DA:2370`. Use a cable that carries data, plug it straight into the computer, close other camera software |
| `USBTimeoutError` | Leave the battery in. Switch off, service mode again, wait the full 90 seconds, run the same command |
| Playback shows photos instead of the update | There is another `.bin` file on the card. Leave the battery in and use a card that was formatted in the camera and holds only `G100DV15.bin` |
| The colours are off | Set the Photo Style to Standard or V-Log L. |
| The menu is plain, without materials | `GATESKIN.BIN` is missing or damaged. Copy it again |
| Your own LUT is not there | The name must be plain, at most 8 characters plus `.CUB` or `.VLT`, in the root or the folder `LUTS`. Pack other formats with the toolbox first |

If that does not help, open an [issue](https://github.com/hhhjames/gate-on-g100d/issues/new/choose) with the camera, its firmware, the version of Gate, the way of installing and what you see. With an empty file `PROBE.REQ` in the root of the card, the camera writes a report `PROBE.TXT` at the next start; please attach it.
