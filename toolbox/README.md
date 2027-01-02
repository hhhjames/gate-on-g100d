# Gate 工具箱

LUMIX DC-G100D 用的 Gate 固件，电脑上要做的事都在这一个窗口里：更新、快门声、LUT、固件包、首次安装、恢复原厂，以及和安卓应用「片门 GATE」的胶片联动。

[English below](#gate-toolbox)

## 打开

- **便携版（Windows 10/11 64 位）**：完整解压，双击 `Gate Toolbox.exe`（或 `Gate 工具箱.exe`）。不用装 Python，不用联网。程序没有数字签名，Windows 可能会拦一下。
- **从源码运行**：装 Python 3.11 或更新版本，`python -m pip install -r requirements.txt`，再运行 `python gate_toolbox.py`。macOS 和 Linux 只能从源码运行，没有测试过。

窗口借用电脑里的 Edge 或 Chrome 显示，用的是临时的空白配置，不碰你的浏览器资料。

## 能做什么

| 页面 | 做的事 |
|---|---|
| 更新 | 自动认出相机的 SD 卡，备份旧版和设置，写入 Gate、菜单材质和 LUT，每个文件读回来核对。“相机上的文字”选写中文版还是英文版 |
| 快门声 | 最多 8 个。自带 4 个真机录音，另附片门里的 6 台真机录音一键加入；也可拖入自己的录音（mp3、wav、m4a、flac、ogg），自动找到每一声快门，拖动波形选起点，试听后加入 |
| LUT | 自带 112 款精选 LUT（含柯达 CP200、富士 C200 等名卷，14 个系列），一个包最多 128 款。拖入 .cube、.vlt、.3dl 文件、整个文件夹或片门 ZIP 胶片包，一键加入工具箱自带的片门 29 款胶片，打包后写进卡里 |
| 固件包 | 把 Gate、自选 LUT 和快门声合成一个 ZIP 分享或备用；拖入别人做的固件包可先看清单、试听快门声再写入 SD 卡（写进卡里的固件始终用本工具箱自带版本，不执行外来程序），也可收进自己的 LUT 和快门声；附上 LUT 原文件时手机上的「片门 GATE」可直接导入 |
| 首次安装 | 先试一次（只写内存），或装进相机（写闪存），一步一步带着做 |
| 恢复与诊断 | 换回上一版、换回原来的 LUT 和快门声、停用 Gate、彻底恢复原厂 V1.5、查看相机写的诊断 |
| 片门 GATE | 同一作者的安卓修图与胶片手帐应用介绍，可一键把自带的 29 款胶片加入 LUT，相机拍完回手机用同一款冲 RAW |

## 首次安装前要知道的

- 只适用于 **DC-G100D，机身固件 V1.5**。别的型号不要试。
- “先试一次”只写内存，拔电池就恢复原样。
- “装进相机”会改写闪存。**写入时断电或拔卡，相机可能再也开不了机，目前没有别的办法救回来。** 风险自负。
- 写内存那一步要用 USB，Windows 需要先用 [Zadig](https://zadig.akeo.ie/) 给 `04DA:2370` 装 WinUSB 驱动。
- 三个升级文件（每个约 100 MB）不在这个压缩包里，到本项目（`gate-on-g100d`）的 GitHub Release 页面或原项目 `nova-on-g100d` 下载 `flash-assets-v1.5.zip`，按窗口里的提示放好。工具会核对 SHA-256，对不上就不写。

## 文件放在哪

自己加的声音、LUT、固件包和设置都在 `data` 文件夹里，更新工具箱时把它拷过去就行。移走的文件在 `data/removed`，出错时的详细信息在 `data/error.txt`。

## 隐私

窗口是一个只对本机开放的网页（127.0.0.1，随机端口，每次一个新口令）。工具箱不联网，也不上传任何东西。

## 自己做便携版

```
python make_release.py 输出文件夹
```

从正在用的 Python 里拷出需要的部分，用 Windows 自带的编译器做启动程序，不下载东西。你的 `data` 和个人 LUT 不会被放进去。

测试：`python -B tests/test_toolbox.py`

## 许可

Gate 是在 NOVA（frxncyyy、SodaPromise）的基础上做的，MIT + Commons Clause：可以用、可以改、可以分享，**不能拿去卖**。第三方许可在 `licenses` 文件夹里；真机快门声的来源见 `licenses/shutter-sounds.md`（CC0）；自带的片门 29 款胶片来源与许可（CC BY-SA 4.0、CC BY 4.0）见 `licenses/gate-films.md` 及胶片包内说明。

这不是松下的产品。徕卡、哈苏、富士、尼康、索尼、佳能、奥林巴斯的名字只用来说明录音里是哪台相机，与各厂商无关。

---

# Gate Toolbox

One window for everything the PC does for the Gate firmware on a LUMIX DC-G100D: updates, shutter sounds, LUTs, shareable packages, the first setup, the way back to the factory firmware, and film sharing with the Android app **GATE**. The language is switched at the lower left.

**Portable version (Windows 10/11, 64 bit):** unpack the whole archive and open `Gate Toolbox.exe`. No Python, no internet. The program is not signed, so Windows may ask first.
**From source:** Python 3.11 or newer, `python -m pip install -r requirements.txt`, then `python gate_toolbox.py`. macOS and Linux only run from source and have not been tested.

- **Update** finds the card of the camera, keeps the old version and its settings, writes Gate and reads every file back. “Words on the camera” chooses the English or the Chinese edition.
- **Shutter sounds:** up to 8. Four built-in recordings plus six more real cameras from the app GATE with one click; or drop your own recording (mp3, wav, m4a, flac, ogg), pick where each shot starts, listen and add it.
- **LUTs:** 112 come with it (Kodak ColorPlus 200 "CP200", Fuji C200 and more, 14 series); a pack takes up to 128. Drop `.cube`, `.vlt` or `.3dl` files, whole folders, or film packs (ZIP), or add the 29 bundled films of the app GATE in one click.
- **Packages:** combine Gate, chosen LUTs and shutter sounds into one ZIP to share or keep as presets. Drop someone else's package to inspect its LUTs and listen to its sounds before writing (the toolbox always writes its own firmware binary, never untrusted code from a package), or import its LUTs and sounds into your own library. When raw LUT files are included, the phone app GATE can import the same ZIP directly.
- **First setup:** try it in memory first, or install the loader step by step.
- **Restore and check:** go back one version, swap back earlier LUTs and sounds, switch Gate off, restore factory V1.5, or read the report of the camera.
- **GATE, the app:** overview of the companion Android app (RAW developing, films, camera diary) with one-click access to its 29 bundled films.

**Before the first setup.** Only for the **DC-G100D with firmware V1.5**. Trying it only changes memory: taking the battery out undoes it. Installing writes to flash. **If the power or the card goes away while the camera writes, it may never start again, and there is no other way to repair it.** You do this at your own risk. Writing to memory needs USB, and on Windows the WinUSB driver for `04DA:2370`, which [Zadig](https://zadig.akeo.ie/) installs. The three updater files (about 100 MB each) are not included in the toolbox archive: get `flash-assets-v1.5.zip` from the GitHub Releases page of this project (`gate-on-g100d`) or upstream `nova-on-g100d`. Their SHA-256 is checked before anything is written.

**Privacy.** The window is a page that only this computer can reach (127.0.0.1, a random port, a new key every time). The toolbox does not go online and sends nothing anywhere. Your sounds, LUTs, packages and settings are in the folder `data`.

**Licence.** Gate is built on NOVA by frxncyyy and SodaPromise, MIT + Commons Clause: use it, change it, share it, but **do not sell it**. Other licences are in `licenses`; the built-in shutter recordings are CC0 (`licenses/shutter-sounds.md`), and the 29 bundled films of GATE are CC BY-SA 4.0 / CC BY 4.0 (`licenses/gate-films.md`). Not a Panasonic product. The camera brand names (Leica, Hasselblad, Fujifilm, Nikon, Sony, Canon, Olympus) only state which camera was recorded and imply no affiliation.
