<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/images/logo-light.svg" />
    <img alt="片门 GATE，DC-G100D" src="docs/images/logo-light.svg" width="460" />
  </picture>
</p>

<h3 align="center">松下 LUMIX DC-G100D 的胶片固件</h3>

<p align="center">在实时画面上选一款胶片。取景器里是什么颜色，JPEG 就是什么颜色。</p>

<p align="center">
  <img alt="相机：DC-G100D，机身固件 1.5" src="https://img.shields.io/badge/%E7%9B%B8%E6%9C%BA-DC--G100D%20%C2%B7%20%E5%9B%BA%E4%BB%B6%201.5-14160c?style=flat-square" />
  <img alt="Gate 1.3" src="https://img.shields.io/badge/Gate-1.3-c8ff2e?style=flat-square" />
  <img alt="测试：模拟相机里 184 项通过" src="https://img.shields.io/badge/%E6%B5%8B%E8%AF%95-184%20%E9%A1%B9%E9%80%9A%E8%BF%87%EF%BC%88%E6%A8%A1%E6%8B%9F%E7%9B%B8%E6%9C%BA%EF%BC%89-2ea043?style=flat-square" />
  <img alt="许可：MIT + Commons Clause" src="https://img.shields.io/badge/%E8%AE%B8%E5%8F%AF-MIT%20+%20Commons%20Clause-555?style=flat-square" />
</p>

<p align="center"><a href="docs/install.zh-CN.md">安装</a> · <a href="docs/guide.zh-CN.md">使用手册</a> · <a href="docs/luts.zh-CN.md">胶片图鉴</a> · <a href="docs/development.zh-CN.md">开发</a> · <a href="README.md">English</a> · <b>简体中文</b></p>

<p align="center"><img src="docs/media/films.jpg" alt="在实时画面上选胶片：上沿是系列名，左侧是胶片，下沿是参数" width="880" /></p>

Gate 是一套社区固件，放在 SD 卡里，开机时载入相机内存，和原厂系统一起运行。它把 **145 款胶片和相机风格**放进实时取景，直接在画面上选、在画面上调，并带来一套重新设计的菜单、八种创意拍法的教学，以及原厂没有开放的录像和显示功能。取出卡再开机，相机就是原厂的样子。

> [!IMPORTANT]
> **只适用于 DC-G100D（MC3231），机身固件 1.5。** 初代 DC-G100（固件 1.3）请用 [gate-on-g100](https://github.com/hhhjames/gate-on-g100)。两台相机的文件不能混用。

## 功能

### 选片，不挡画面

系列名在上沿，胶片在左侧，参数在下沿，中间留给画面。停在哪一款，画面就是哪一款的颜色。按 `SET`，只留一盒胶片在右下角。

<table>
  <tr>
    <td width="50%"><img src="docs/media/values.jpg" alt="调数值：刻度直接立在画面上" width="100%" /><br /><sub>调冷暖，刻度直接立在画面上</sub></td>
    <td width="50%"><img src="docs/media/box.jpg" alt="拍摄时：只有一盒胶片在右下角" width="100%" /><br /><sub>拍摄时</sub></td>
  </tr>
</table>

### 145 款风格，14 个系列

柯达、富士、徕卡、哈苏、理光 GR、电影、黑白、拍立得和摄影师。同一款胶片只出现一次。浓度、冷暖、对比、高光、阴影、饱和、颗粒都能调，每款胶片记住自己的数值。也可以放进自己的 `.cube`、`.cub`、`.vlt`。全部名单和说明在[胶片图鉴](docs/luts.zh-CN.md)。

<p align="center"><img src="docs/media/looks.jpg" alt="同一张照片：原图和十一款风格" width="100%" /></p>

<p align="center"><sub>照片由作者拍摄，颜色用固件里的同一张色彩表算出。每个系列的例子见<a href="docs/luts.zh-CN.md">胶片图鉴</a>。</sub></p>

### 菜单画的是你的相机

线稿上标着电量、快门次数、开机次数、镜头和当前胶片，每一项设置都用一根细线连到它管的部件。拨前拨轮把相机转过来，背面的屏幕里是带着胶片的实时画面。

<table>
  <tr>
    <td width="50%"><img src="docs/media/menu.jpg" alt="菜单：相机正面的线稿和它的状态" width="100%" /></td>
    <td width="50%"><img src="docs/media/menu-back.jpg" alt="菜单：转到背面，屏幕里是实时画面" width="100%" /></td>
  </tr>
</table>

### 八种创意拍法

夜晚车流、流水成丝、只有一个人不动、把人清空、追着拍、星轨、用灯画画、变焦拉线。每种有前后对照图、四步做法和参数。按 `SET`，胶片、数值和实时减光一次设好，要手动拨的四个数在取景画面上再提醒几秒。

<table>
  <tr>
    <td width="50%"><img src="docs/media/shots-trails.jpg" alt="创意拍法：夜晚车流的四步和参数" width="100%" /></td>
    <td width="50%"><img src="docs/media/shots-still.jpg" alt="创意拍法：只有一个人不动" width="100%" /></td>
  </tr>
</table>

### 八套主题

材料、扣带、字体、刻度和线稿的画法一起换。默认的经典青柠最简单。

<p align="center"><img src="docs/media/themes.jpg" alt="菜单的八套主题：经典青柠、皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕、徕卡红" width="100%" /></p>

### 还有

| 功能 | 说明 |
|---|---|
| **V-Log L** | 相机设为 V-Log L 格调时，胶片和 LUT 的颜色仍然准确 |
| **柔光** | 像加了黑柔滤镜，五档，写进 JPEG |
| **胶片颗粒** | 随胶片，或者统一设一种，写进 JPEG |
| **实时减光 LiveND** | 多帧平均，相当于 ND4 到 ND64，RAW 和 JPEG 都存（Beta） |
| **4:3 全高录像** | 4K 24p/25p/30p 用上传感器的整个高度：3968×2976 采集，3328×2496 输出 |
| **录像** | 去掉录制时长限制，同步扫描消除屏幕和灯光的条纹 |
| **快门声** | 换掉电子快门的声音，自带徕卡 M11、哈苏 500C 等真机录音 |
| **构图框** | 2.39:1 到 9:16，以及 65:24 XPan；框外可以压暗 |
| **电量数字** | 在原厂电池图标下写出 100%、75%、50%、20%、5% |
| **屏幕和取景器** | 两边都是全屏，各有自己的排版 |
| **中文和英文** | 两个版本，功能一样，LUT 的名字和开机语言不同 |

<sub>界面由固件自己在模拟相机里画出，背景是作者拍的照片，颜色用固件的色彩表算出，不是相机直出。创意拍法的对照图是模拟图，不是照片。</sub>

## 兼容性和验证状态

| 项目 | 状态 |
|---|---|
| 相机 | DC-G100D（MC3231），机身固件 1.5。其他型号和版本一律不支持 |
| 两种安装方式 | **真机验证。** 用较早的 Gate 版本在 DC-G100D 上跑通过，包括写入闪存和恢复原厂 |
| Gate 1.3 | **模拟验证。** 目前只在模拟相机里运行过，184 项自动测试全部通过（固件 127、工具箱 38、安装器 19） |
| 创意拍法的参数 | **未验证。** 算出来的起点，还没有实拍过 |

在自己的相机上试过的朋友，请[告诉我们结果](https://github.com/hhhjames/gate-on-g100d/issues/new/choose)，成功和失败都有用。

## 快速开始

1. **下载**：Code → Download ZIP，解压。中文版在 [`dist/gate-1.3`](dist/gate-1.3)，英文版在 [`dist/gate-1.3-en`](dist/gate-1.3-en)。
2. **拷卡**：把文件夹里的五个文件（`G100DLDR.BIN` `GATESKIN.BIN` `MYLUTS.BIN` `NOVALUTS.BIN` `SHUTTER.SND`）放进 SD 卡根目录。
3. **开机**：屏幕顶部出现「Gate 已就绪」，长按 `DISP` 打开。

**第一次用 Gate 的相机**，要先装一次引导程序，有两种方式：

|  | 只写内存（先试这个） | 写入闪存 |
|---|---|---|
| 相机里的永久改动 | 没有 | 一段 92 字节的引导程序 |
| 能用多久 | 到取下电池为止，开关机不影响 | 到恢复原厂为止 |
| 风险 | 目前没有发现 | **写入途中断电，相机可能再也开不了机** |

完整步骤、图形界面的 **Gate 工具箱**和排错都在[安装说明](docs/install.zh-CN.md)。

| 按键 | 选片时 | 按键 | 选片时 |
|---|---|---|---|
| 后拨轮、▲ ▼ | 换胶片 | SET | 就用这一款；长按收进片匣 |
| ◀ ▶ | 换系列 | DISP | 打开菜单 |
| 前拨轮 | 去调数值 | 半按快门 | 用这一款并对焦 |

全部按键和每一项设置见[使用手册](docs/guide.zh-CN.md)。

## 工作原理

```mermaid
flowchart LR
    SD["SD 卡<br/>G100DLDR.BIN<br/>MYLUTS.BIN"] --> L["引导程序"]
    L --> G["Gate<br/>在相机内存里"]
    G -- "9×9×9 色彩表" --> P["相机自己的<br/>图像处理器"]
    S["传感器"] --> P
    P --> V["实时取景"]
    P --> J["JPEG 和录像"]
    S --> R["RAW，不改动"]
```

Gate 不自己渲染照片。它把每款胶片换算成相机硬件认得的色彩表，交给相机自己的图像处理器，所以取景是实时的，取景和成片用的是同一张表。界面画在原厂显示层上；快门、对焦和曝光仍由原厂系统负责。

## 安全

- **日常更新只换 SD 卡上的文件。** 只有「写入闪存」的安装方式和恢复原厂会改写相机，由相机自己的升级程序完成。
- **先核对，再写入。** 安装器先核对机身版本和内存内容，对不上就停；写完逐一读回。
- **出错会自己让开。** 上一次开机没有走完，下一次就跳过 Gate，直接进原厂系统。
- **这是非官方固件，风险自负。** 它可能影响保修。

## 常见问题

<details>
<summary><b>RAW 会变吗？</b></summary>

不会。胶片、颗粒和柔光只作用于 JPEG 和取景。例外是实时减光：它合成的结果本来就存成一张新的 RAW。

</details>

<details>
<summary><b>录像也有胶片的颜色吗？</b></summary>

有，录像用的是同一张色彩表。颗粒和柔光只写进 JPEG。

</details>

<details>
<summary><b>照片格调要怎么设？</b></summary>

标准，或者 V-Log L。胶片和 LUT 是按这两种校准的，设成别的格调颜色会偏。

</details>

<details>
<summary><b>关机以后还在吗？</b></summary>

在。只写内存的安装方式，取下电池才会消失；写入闪存的一直都在。

</details>

<details>
<summary><b>松下出了新固件，能升级吗？</b></summary>

先不要。Gate 只认机身固件 1.5。

</details>

<details>
<summary><b>为什么模式、快门、光圈和 ISO 要自己拨？</b></summary>

还没有找到这台相机存放它们的位置，所以 Gate 只提醒，不代劳。

</details>

<details>
<summary><b>能加胶片红晕（Halation）吗？</b></summary>

目前不能。它需要在存 JPEG 的那一步里插手，这一步在 DC-G100D 真机上试过，会让相机在关机时死机。柔光用的是相机自带的滤镜，不需要碰这一步。

</details>

## 文档

| 文档 | 内容 |
|---|---|
| [安装](docs/install.zh-CN.md) | 两种安装方式、工具箱、更新、恢复原厂、排错 |
| [使用手册](docs/guide.zh-CN.md) | 按键、每一项设置、八种创意拍法的全部步骤 |
| [胶片图鉴](docs/luts.zh-CN.md) | 145 款的盒面、名字和特点，怎样加自己的 LUT |
| [开发](docs/development.zh-CN.md) | 代码结构、编译、测试、不能碰的地方 |
| [CHANGES.md](CHANGES.md) | 版本记录（英文） |
| [AGENTS.md](AGENTS.md) | 给 AI 编程助手的操作规程（英文） |

## 参与

最需要的是真机结果：哪台相机、哪个版本、试了什么、发生了什么。请用 [Issues](https://github.com/hhhjames/gate-on-g100d/issues/new/choose) 里的模板。改代码之前先看 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 致谢和许可

Gate 建立在 [frxncyyy/nova](https://github.com/frxncyyy/nova) 和 [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d)的工作之上。没有他们，就没有这个项目。

**MIT + Commons Clause**（[LICENSE](LICENSE)）：可以使用、修改和分享，不能出售。第三方的许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)，快门声的来源见 [CREDITS.md](tools/shutter/CREDITS.md)。照片（`design/photos`、`docs/media`）版权归作者所有，不在这份许可之内，请不要另作他用。

独立的社区项目，与松下及其他厂商无关。LUMIX、Kodak、Fujifilm、Leica、Hasselblad 等名字属于各自的所有者，在这里只用来说明风格。
