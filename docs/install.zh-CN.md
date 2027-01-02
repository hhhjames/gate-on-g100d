# 安装 · DC-G100D

[首页](../README.zh-CN.md) · **安装** · [使用手册](guide.zh-CN.md) · [胶片图鉴](luts.zh-CN.md) · [开发](development.zh-CN.md) · [English](install.md)

> [!IMPORTANT]
> 只适用于 **DC-G100D，机身固件 1.5**。在相机菜单的「版本显示」里核对。别的型号、别的版本不要试。

[先选一条路](#先选一条路) · [文件和两个版本](#文件和两个版本) · [Gate 工具箱](#gate-工具箱) · [准备](#准备) · [方式一：只写内存](#方式一只写内存) · [方式二：写入闪存](#方式二写入闪存) · [更新](#更新) · [停用和恢复](#停用和恢复) · [排错](#排错)

## 先选一条路

| 你的情况 | 看这里 |
|---|---|
| 相机里已经有 Gate | [更新](#更新)：把五个文件拷到卡上 |
| 第一次用 | [方式一：只写内存](#方式一只写内存)。取下电池就复原，适合先试 |
| 试过了，想一直用 | [方式二：写入闪存](#方式二写入闪存)。一次装好，有风险，先读说明 |
| 不想用命令行 | [Gate 工具箱](#gate-工具箱)：有窗口，一步一步带着做 |

## 文件和两个版本

下载本仓库（**Code → Download ZIP**）并解压。两个版本功能和颜色完全一样，只选其中一个文件夹。

| 版本 | 文件夹 | 开机语言 | LUT 的名字和快门声的名字 |
|---|---|---|---|
| 中文版 | [`dist/gate-1.3`](../dist/gate-1.3) | 中文 | 中文 |
| 英文版 | [`dist/gate-1.3-en`](../dist/gate-1.3-en) | 英文 | 英文 |

| 文件 | 内容 | 是否必需 |
|---|---|---|
| `G100DLDR.BIN` | Gate 本体 | 必需 |
| `MYLUTS.BIN` | 102 款 LUT 和它们的盒面 | 没有它，只剩内置胶片 |
| `NOVALUTS.BIN` | 内置胶片用到的色彩表 | 没有它，部分内置胶片不可用 |
| `GATESKIN.BIN` | 菜单的材质和创意拍法的图 | 没有它，菜单用纯色底 |
| `SHUTTER.SND` | 快门声 | 没有它，用原厂快门声 |

`SHA256SUMS.txt` 是这些文件的校验值，不用拷到卡上。两个版本都能在 **显示 → 语言** 里换菜单语言。

## Gate 工具箱

写卡、备份旧版、核对每个文件、管理 LUT 和快门声，也带着走完两种安装方式。需要 Python 3.11 或更新版本：

```powershell
python -m pip install -r toolbox/requirements.txt
python -B toolbox/gate_toolbox.py
```

<p align="center"><img src="media/toolbox.jpg" alt="Gate 工具箱的窗口" width="100%" /></p>

第一页的 **相机上的文字** 决定写中文版还是英文版。[Releases](https://github.com/hhhjames/gate-on-g100d/releases) 页面上现成的 Windows 包还是 Gate 1.0 的，1.3 请用本仓库里的工具箱。

## 准备

1. **相机：** `Fn4` 设为 **AF/AE LOCK**，照片格调设为 **标准**，关掉省电。
2. **电脑：** Windows，Python 3.11 或更新版本，一根能传数据的 USB 线。在仓库根目录打开 PowerShell：
   ```powershell
   python -m pip install -r port/installer/requirements.txt
   ```
3. **驱动，只做一次：** 相机进入工程模式（关机，按住 `Fn4 + WB + DISP` 开机），接上 USB，打开 [Zadig](https://zadig.akeo.ie/)，Options → List All Devices，选 **`04DA:2370`**，装 **WinUSB**。不要动 `04DA:2372`，那是相机的普通 U 盘模式。
4. **SD 卡：** 把五个文件拷到根目录，`E:\` 换成你的卡：
   ```powershell
   Copy-Item dist\gate-1.3\*.BIN, dist\gate-1.3\SHUTTER.SND E:\
   ```

## 方式一：只写内存

闪存一个字节也不改。取下电池，相机就是原厂的样子。

1. 卡插回相机，关机，接上 USB。按住 `Fn4 + WB + DISP` 开机，松手，**等 90 秒**。
2. 写入内存：
   ```powershell
   python -B port/installer/g100d_installer.py ram
   ```
   中途 USB 断了，**不要取电池**。关机，重新进工程模式，把这一步再做一遍，它会接着写。
3. 写完之后拔掉 USB，关机，再正常开机，**电池不要取**。屏幕顶部出现「Gate 已就绪」，长按 `DISP` 打开。

## 方式二：写入闪存

> [!CAUTION]
> **用充满的电池，写的时候不要碰相机。** `1.51`、`1.52`、`1.53` 写入途中断电，相机可能再也开不了机，目前没有别的办法救回来。先用方式一试过，再决定要不要做这一步。风险自负。

相机自己的升级程序会写入两个签过名的升级包，留下一段 92 字节的引导程序。以后开机就从卡上载入 Gate，取下电池也不受影响。

1. 从 [v0.6.0](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0) 下载 `flash-assets-v1.5-key.zip`、`-loader.zip`、`-restore.zip`，解压成 `port/installer/flash_assets/key/G100DV15.bin`，`loader` 和 `restore` 也一样。
2. **在相机里格式化 SD 卡**，把第一个升级包写到卡上。卡里只能有这一个 `.bin` 文件：
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
   ```
3. 卡插回相机，进工程模式，等 90 秒，然后：
   ```powershell
   python -B port/installer/g100d_installer.py flash-key
   ```
   显示完成后**不要关机**，拔掉 USB，按回放键，确认 `Ver 1.51`，等相机自己重启，大约两三分钟。
4. **再格式化一次**，写第二个升级包：
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
   ```
   正常开机（不用工程模式），按回放键，确认 `Ver 1.52`，等它重启。
5. 删掉升级包，放上 Gate：
   ```powershell
   Remove-Item E:\G100DV15.bin
   Copy-Item dist\gate-1.3\*.BIN, dist\gate-1.3\SHUTTER.SND E:\
   ```

## 更新

把新版的五个文件拷到卡上，覆盖旧的，关机再开机。引导程序不用重装。设置、片匣和每款胶片的数值都在卡上的 `NOVA.CFG` 里，不受影响。

**从 1.2 或更早的版本更新：** LUT 重新分了类，和内置胶片重复的 10 款去掉了。以前选过、收藏过它们的，会自动换成同名的内置胶片。

**中文版和英文版互换：** 设置都在，但自带 LUT 的名字不同，收藏和调过的数值要重新设。

## 停用和恢复

| 想做什么 | 怎么做 |
|---|---|
| 暂时不用 | 把 `G100DLDR.BIN` 改名为 `G100DLDR.OFF`，或者换一张没有 Gate 的卡 |
| 撤销「只写内存」 | 取下电池 5 秒。不想取电池，就进工程模式运行 `python -B port/installer/g100d_installer.py ram --restore-hook` |
| 恢复原厂固件 | 会改写闪存，用充满的电池。在相机里格式化 SD 卡，`python -B port/installer/g100d_installer.py flash-card --step restore --sd E:\`，开机，按回放键，确认 `Ver 1.53`，等它重启 |

## 排错

| 现象 | 怎么办 |
|---|---|
| 开机没有「Gate 已就绪」 | 先关机再开一次：上一次开机没走完，Gate 会让开一次。还是没有，就核对五个文件是不是在根目录、名字是不是大写。只写内存的方式，取下过电池就要再写一次内存 |
| 电脑找不到相机 | 相机要在工程模式里，驱动要装在 `04DA:2370` 上。换一根能传数据的线，直接插电脑，关掉其他连相机的软件 |
| `USBTimeoutError` | 不要取电池。关机，重新进工程模式，等满 90 秒，再运行同一条命令 |
| 按回放键只看到照片，没有升级 | 卡里还有别的 `.bin` 文件。不要取电池，换一张在相机里格式化过、只有 `G100DV15.bin` 的卡 |
| 颜色不对 | 照片格调要设为标准或 V-Log L。 |
| 菜单是纯色底，没有材质 | 卡上缺 `GATESKIN.BIN`，或者文件坏了，重新拷一次 |
| 自己的 LUT 没有出现 | 文件名要用英文，不超过 8 个字符加 `.CUB` 或 `.VLT`，放在根目录或 `LUTS` 文件夹。其他格式先用工具箱打包 |

还是不行，请到 [Issues](https://github.com/hhhjames/gate-on-g100d/issues/new/choose) 写下相机型号、机身固件、Gate 版本、安装方式和看到的现象。在卡的根目录放一个空文件 `PROBE.REQ` 再开机，相机会写出一份 `PROBE.TXT`，一起附上更好查。
