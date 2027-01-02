<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="片门 GATE，DC-G100D" src="docs/images/logo-dark.svg" width="460" />
  </picture>
</p>

<p align="center"><a href="README.md">English</a> · <b>简体中文</b></p>

<h3 align="center">把胶片风格放进松下 LUMIX DC-G100D 的实时取景和 JPEG</h3>

<p align="center">
  <img alt="相机：DC-G100D，机身固件 1.5" src="https://img.shields.io/badge/%E7%9B%B8%E6%9C%BA-DC--G100D%20%C2%B7%20%E5%9B%BA%E4%BB%B6%201.5-14160c?style=flat-square" />
  <img alt="Gate 1.2" src="https://img.shields.io/badge/Gate-1.2-c8ff2e?style=flat-square" />
  <img alt="测试：模拟相机里 173 项通过" src="https://img.shields.io/badge/%E6%B5%8B%E8%AF%95-173%20%E9%A1%B9%E9%80%9A%E8%BF%87%EF%BC%88%E6%A8%A1%E6%8B%9F%E7%9B%B8%E6%9C%BA%EF%BC%89-2ea043?style=flat-square" />
  <img alt="许可：MIT + Commons Clause" src="https://img.shields.io/badge/%E8%AE%B8%E5%8F%AF-MIT%20%2B%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center"><img src="docs/media/gate12-overview.jpg" alt="四张画面：在取景画面上选片，调数值，只留一盒在右下角，带相机线稿的菜单" width="99%" /></p>

Gate 是从 SD 卡运行的社区固件。长按 `DISP`，直接在画面上选一款胶片，按 `SET`，拍：看到什么颜色，JPEG 就是什么颜色。

> [!IMPORTANT]
> **只适用于 DC-G100D，机身固件 1.5。** 初代 DC-G100（固件 1.3）请用 **[gate-on-g100](https://github.com/hhhjames/gate-on-g100)**。两台相机的文件绝不能混用。

**目录：** [能做什么](#能做什么) · [验证到哪一步](#验证到哪一步) · [文件：中文版和英文版](#文件中文版和英文版) · [安装](#安装) · [按键](#按键) · [112 款 LUT](#112-款-lut) · [做不到的](#做不到的) · [编译和测试](#编译和测试)

## 能做什么

- **112 款胶片和相机风格，都有盒面：** 柯达 CP200、Portra 400、Velvia 50、经典负片、CineStill 800T、哈苏、徕卡、理光 GR 等 14 个系列。自己的 `.cube`、`.cub`、`.vlt` 也能用。
- **选片时画面是干净的。** 上沿一行系列名，左边是胶片，下沿是参数，只压到画面的约 13%。按 `SET`，只留一盒在右下角。
- **数值直接在画面上调：** 浓度、冷暖、对比、高光、阴影、饱和、颗粒。
- **菜单是一座相机展示台：** DC-G100D 的线稿上标着电量、快门次数、镜头、开机次数和时间。拨前拨轮把相机转过来，背面的屏幕里是实时画面。
- **创意拍法，八种：** 夜晚车流、流水成丝、只有一个人不动、星轨等。每种有前后对照图、四步做法和参数，按 `SET` 一次设好胶片、数值和实时减光。
- **八套主题，真机快门声**（徕卡 M11、哈苏 500C……），65:24 构图框，收藏用的片匣。

<p align="center"><img src="docs/media/gate12-creative.jpg" alt="相机背面的屏幕里是实时画面，创意拍法的列表，夜晚车流，只有一个人不动" width="99%" /></p>
<p align="center"><img src="docs/media/gate12-themes.jpg" alt="菜单的八套主题" width="99%" /></p>

<sub>画面都由固件自己在模拟相机里画出，背景是画的风景。创意拍法的对照图是为这个项目画的模拟图，不是照片。</sub>

## 验证到哪一步

| | |
|---|---|
| 两种装法（只写内存；写闪存并恢复） | 用较早的 Gate 版本在真实的 DC-G100D 上跑通过 |
| **Gate 1.2 本身** | **目前只在模拟相机里运行过：** 173 项自动测试全部通过（固件 116、工具箱 38、安装器 19） |
| 创意拍法的曝光参数 | 在桌上算出来的起点，没有在真机上试拍过 |

在自己的相机上试过 1.2 的朋友，请到 Issues 说一声结果。

## 文件：中文版和英文版

两个版本功能和颜色完全一样。下载本仓库（**Code → Download ZIP**），取其中一个文件夹里的五个文件。

| 版本 | 文件夹 | 开机语言 | LUT 和快门声的名字 |
|---|---|---|---|
| **中文版** | [`dist/gate-1.2`](dist/gate-1.2) | 中文 | 中文 |
| 英文版 | [`dist/gate-1.2-en`](dist/gate-1.2-en) | 英文 | 英文 |

| 文件 | 是什么 |
|---|---|
| `G100DLDR.BIN` | Gate 本体 |
| `GATESKIN.BIN` | 菜单的材质和创意拍法的图 |
| `MYLUTS.BIN` | 112 款 LUT |
| `NOVALUTS.BIN` | 内置胶片 |
| `SHUTTER.SND` | 快门声 |

两个版本都能在 **显示 → 语言** 里换菜单语言。从一个版本换到另一个，设置都在，只是 112 款 LUT 的收藏和调过的数值要重新设，因为它们是按名字记的。

## 安装

**相机里已经有 Gate？** 把五个文件拷到 SD 卡根目录，覆盖旧的，就好了。

**第一次装？** 有两种装法，先用第一种试。

| | 只写内存 | 写入闪存 |
|---|---|---|
| 相机里改了什么 | 没有永久改动 | 写入一段 92 字节的引导程序 |
| 能用多久 | 到取下电池为止 | 到用 `1.53` 恢复原厂为止 |
| 风险 | 目前没有发现：取下电池 5 秒就没了 | **写入时断电，相机可能再也开不了机** |

<details>
<summary><b>用工具箱（有窗口一步步带着做）</b></summary>

Gate 工具箱 1.7 负责写卡、备份原来的文件、管理 LUT 和快门声，也带着走完两种装法。需要 Python 3.11 或更新版本：

```powershell
python -m pip install -r toolbox/requirements.txt
python -B toolbox/gate_toolbox.py
```

第一页的 **相机上的文字** 决定写中文版还是英文版。[Releases](https://github.com/hhhjames/gate-on-g100d/releases) 页面上现成的 Windows 包还是 Gate 1.0 的（`v1.0.0`），1.2 请用本仓库里的工具箱。

</details>

<details>
<summary><b>手动：只写内存</b></summary>

1. 在相机里确认 **版本显示** 是机身 **1.5**。把 `Fn4` 设为 **AF/AE LOCK**，照片格调设为 **标准**，关掉省电。
2. Windows 只做一次：用 [Zadig](https://zadig.akeo.ie/)（Options → List All Devices）给 **`04DA:2370`** 装 **WinUSB**。不要动 `04DA:2372`。
3. 把文件拷到卡上（`E:\` 换成你的卡）：
   ```powershell
   python -m pip install -r port/installer/requirements.txt
   Copy-Item dist\gate-1.2\*.BIN, dist\gate-1.2\SHUTTER.SND E:\
   ```
4. 卡插回相机，关机，接上 USB，按住 `Fn4 + WB + DISP` 开机。等 90 秒，然后：
   ```powershell
   python -B port/installer/g100d_installer.py ram
   ```
   中途 USB 断了，不要取电池，关机，把这一步再做一遍，会接着写。
5. 显示 `installed` 之后：拔掉 USB，关机再开机，**电池不要取**。屏幕顶部出现“Gate 已就绪”，长按 `DISP`。

</details>

<details>
<summary><b>手动：写入闪存</b></summary>

> ⚠️ **用充满的电池，写的时候不要碰相机。** `1.51`、`1.52`、`1.53` 写入途中断电，相机可能报废，目前没有别的办法救回来。风险自负。

从 [v0.6.0](https://github.com/hhhjames/gate-on-g100d/releases/tag/v0.6.0) 下载 `flash-assets-v1.5-key.zip`、`-loader.zip`、`-restore.zip` 并解压，让 `port/installer/flash_assets/key/G100DV15.bin` 存在，`loader` 和 `restore` 里也一样。

**第 1 步和第 3 步之前，先在相机里格式化 SD 卡。** 卡上只能有 `G100DV15.bin` 这一个 `.bin` 文件。

1. 把第一个升级文件写到卡上：
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step key --sd E:\
   ```
2. 卡插回相机，像上面那样进工程模式（按住 `Fn4 + WB + DISP` 开机，等 90 秒），然后：
   ```powershell
   python -B port/installer/g100d_installer.py flash-key
   ```
   **不要关机**，拔掉 USB，按回放键，确认 `Ver 1.51`，等相机自己重启。
3. 重新格式化之后，把第二个升级文件写到卡上：
   ```powershell
   python -B port/installer/g100d_installer.py flash-card --step loader --sd E:\
   ```
   正常开机，按回放键，确认 `Ver 1.52`，等它重启。
4. 把 Gate 放到卡上：
   ```powershell
   Remove-Item E:\G100DV15.bin
   Copy-Item dist\gate-1.2\*.BIN, dist\gate-1.2\SHUTTER.SND E:\
   ```

恢复原厂：电池充满，在相机里格式化 SD 卡，`flash-card --step restore --sd E:\`，开机，按回放键，确认 `Ver 1.53`。只想暂时不用 Gate，把 `G100DLDR.BIN` 改名为 `G100DLDR.OFF`。

</details>

完整的步骤（AI agent 也照这个做）在 [AGENTS.md](AGENTS.md)。

## 按键

长按 `DISP` 0.4 秒打开 Gate。在 **显示** 里可以换成别的键或短按。

| | 选片 | 调数值 | 菜单 |
|---|---|---|---|
| **后拨轮、▲ ▼** | 换胶片 | 后拨轮改数值，▲ ▼ 换一项 | 换口袋，换一行 |
| **◀ ▶** | 换系列 | 改数值 | 换口袋，改设置 |
| **前拨轮** | 去调数值 | 换一项 | 把相机转过来；在口袋里换口袋 |
| **SET** | 就用这一款；长按放进或拿出片匣 | 好了 | 打开，改设置 |
| **DISP** | 菜单 | 菜单 | 回到选片；按住看画面 |
| **Fn1** | 和原图对比 | 恢复默认 | 恢复默认 |
| **Fn2** | 退回原来那款并关闭 | 回到选片 | 退一步 |
| **半按快门** | 用这一款并对焦 | 同左 | 同左 |
| **触屏** | 点系列、胶片或文字；停在胶片上是收进片匣 | 拖动刻度 | 点口袋和每一行 |

6 秒不动，Gate 自己收起，胶片留着。菜单不会自己关。

## 112 款 LUT

它们是照着各款胶片和相机公认的味道，为这台相机调的风格，不是测量。名字只说明风格。

<details>
<summary>完整列表（中文版里的名字）</summary>

| 系列 | LUT |
|---|---|
| **LUMIX 精选** | 夏日糖果、大地青绿、安大略湖、晴天薄荷、灰烬纪实、芙蓉暖彩、落日蓝调、街头集市、雨伞微凉、青绿苔痕 |
| **哈苏影调** | 哈苏 XPan 彩、哈苏 XPan 黑白、哈苏 人像、哈苏 自然色、哈苏 鲜艳、飞思 商业色 |
| **富士胶片** | 富士 Acros 红、富士 Eterna、富士 Provia 100F、富士 Reala Ace、富士 Velvia 50、富士 古巴负片、富士 太平洋蓝、富士 漂白电影、富士 盛夏暖阳、富士 苏格兰、富士 银盐黄滤、富士 雷吉人像、怀旧负片 NN、经典正片 CC、经典负片 NC |
| **徕卡色彩** | 徕卡 M9 CCD、徕卡 当代、徕卡 永恒、徕卡 硒调黑白、徕卡 经典、徕卡 黄铜 |
| **摄影大师** | 亚历克斯 韦伯、何藩 夕照、恩斯特 哈斯、托德 希多、斯蒂芬 肖尔、格雷格 霓虹、艾格尔斯顿、莱特 纽约 |
| **日系清透** | 东京 胶片夜、京都 抹茶雾、奥山由之、川内伦子 微光、樱花 柔粉、滨田英明 蓝、镰仓 夏日 |
| **机型色彩** | 佳能 人像、尼康 RED 影调、松下 S9 日常、索尼 FL 胶片、索尼 IN 日系、索尼 电影感、适马 粉蓝 |
| **柯达胶卷** | CineStill 400D、CineStill 800T、圣诞彩负 100、柯达 400 街拍、柯达 Portra 400、柯达 金 200、柯达克罗姆 64 |
| **森山大道** | 森山 挑衅黑白、森山 新宿彩色、森山 暗夜霓虹、森山 闪光街拍 |
| **理光 GR** | GR 复古、GR 正片、GR 漂白、GR 负片、GR 跨冲、GR 高对比黑白 |
| **电影色调** | 16mm 胶片感、ARRI 自然影调、堕落天使、富士 3513 印片、幽灵 电影白、德州 巴黎、柯达 2383 冷、柯达 2383 暖、柯达 5219 电影、花样年华、韦斯安德森 |
| **经典胶卷** | Lomo 紫调、Lomo 都市灰绿、伊尔福 HP5、哈曼 凤凰 200、宝丽来 SX-70、富士 400H、富士 Natura、意大利 P30、爱克发 一次性 |
| **国民胶卷** | 柯达 CP200、富士 C200、柯达 Pro 100、富士 Premium400、乐凯 C200、柯尼卡 Centuria、爱克发 Ultra100、Lomo 800 |
| **传奇胶卷** | 富士 Fortia SP、柯达 E100VS、富士 160NS、富士 Instax、柯达 Plus-X 125、乐凯 SHD 100、伊尔福 Delta3200、罗莱 IR 400 |

</details>

## 做不到的

- **模式、快门、光圈和 ISO 要自己拨。** 还不知道这台相机把它们存在哪儿，所以创意拍法只写出这四个数，套用之后在取景画面上再提醒 9 秒。
- **线稿背面的屏幕只显示实时画面的一部分**，原尺寸。还没有办法把整幅画面缩小放进去。
- **没有一键传图。** 热点的函数目前只在 DC-G100 上找到。
- 展示台上没有焦段、模式拨盘和快门方式。

## 编译和测试

<details>
<summary>命令</summary>

Python 3.11，装 numpy、Pillow、unicorn；GCC Arm Embedded 10-2020-q4。

```powershell
python -B port/developer/s9_bridge/gate_font.py                  # 改过中文之后
python -B port/developer/s9_bridge/arm.py standard english       # 两个版本
python -B tools/english.py                                       # dist/gate-1.2 -> dist/gate-1.2-en
python -B port/developer/tests/run.py standard                   # 116
python -B toolbox/tests/test_toolbox.py                          # 38
python -B port/installer/tests/test_installer.py                 # 19
python -B toolbox/make_release.py <空文件夹> --name "Gate Toolbox"
```

</details>

改代码要守的规矩在 [AGENTS.md](AGENTS.md)，变更记录在 [CHANGES.md](CHANGES.md)。

## 许可与致谢

在 [frxncyyy/nova](https://github.com/frxncyyy/nova) 和 [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d)（V0.914）的基础上做成。**MIT + Commons Clause**（[LICENSE](LICENSE)）：可以用、可以改、可以分享，不能拿去卖。另见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 和[快门声的来源](tools/shutter/CREDITS.md)。

独立的社区项目，与松下及其他厂商无关。LUMIX 等名字属于各自的所有者。
