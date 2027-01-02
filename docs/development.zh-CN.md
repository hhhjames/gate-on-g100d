# 开发 · DC-G100D

[首页](../README.zh-CN.md) · [安装](install.zh-CN.md) · [使用手册](guide.zh-CN.md) · [胶片图鉴](luts.zh-CN.md) · **开发** · [English](development.md)

给想编译、修改或移植 Gate 的人。改代码之前先看[不能碰的地方](#不能碰的地方)。

## 仓库结构

| 路径 | 内容 |
|---|---|
| `dist/` | 可以直接拷到卡上的成品，中文版和英文版 |
| `port/developer/s9_bridge/sim/` | 界面和胶片：`gate_films.inc`（选片）、`gate_menu.inc`（菜单）、`gate_rows.inc`（每一行设置）、`gate_recipes.inc`（创意拍法）、`feat_g100d.c`（色彩表） |
| `port/developer/src/` | 载入、钩子、按键、显示层 |
| `port/developer/tests/` | 模拟相机和固件测试 |
| `port/installer/` | USB 安装器，闪存升级包的校验值 |
| `toolbox/` | Gate 工具箱，画文档图片的 `make_screen.py` |
| `tools/` | LUT、快门声、材质、英文版的生成脚本 |
| `core/` | NOVA 的公共代码 |

## 它怎么工作

1. **载入。** 闪存或内存里的引导程序在开机时读取 `G100DLDR.BIN`，核对之后放进一块空闲内存，再启动 Gate 自己的任务。
2. **颜色。** 每款胶片是一张 9×9×9 的色彩表加一条亮度曲线。Gate 算好之后，在相机送出图像设置的时候把它换进去，图像处理器照常工作。
3. **界面。** Gate 把自己的画面叠在原厂显示层上，只重画变了的部分，屏幕和取景器各有排版。
4. **按键。** 打开的时候，按键先给 Gate；关上以后全部还给原厂。
5. **不拖慢相机。** 所有工作切成小段，每一段最长不到六百万条指令。相机在对焦、拍照、写卡的时候，Gate 不读写卡。

## 编译

需要 Python 3.11（numpy、Pillow、unicorn）和 GCC Arm Embedded 10-2020-q4。

```powershell
$env:ARM_PREFIX = "C:\path\to\gcc-arm-none-eabi-10-2020-q4-major\bin\arm-none-eabi-"
python -B port/developer/s9_bridge/gate_font.py            # 改过中文之后
python -B port/developer/s9_bridge/arm.py standard english # 两个版本
Copy-Item port/developer/s9_bridge/arm/standard/G100DLDR.BIN dist/gate-1.3/
python -B tools/english.py                                 # dist/gate-1.3 -> dist/gate-1.3-en
```

## 测试

固件测试把编译好的文件放进一台模拟相机（unicorn）里运行：按键、画面、色彩表、存设置、录像开关，以及每一段工作花多少条指令。

| 范围 | 命令 | 测试 |
|---|---|---|
| 固件 | `python -B port/developer/tests/run.py standard` | 127 |
| 工具箱 | `python -B toolbox/tests/test_toolbox.py` | 38 |
| 安装器 | `python -B port/installer/tests/test_installer.py` | 19 |

模拟相机没有镜头、传感器和图像处理器，所以它能查出程序错误，查不出画质和手感。

## 生成素材

| 做什么 | 命令 |
|---|---|
| 自带的 LUT | `python -B tools/gen_world_luts.py` |
| 自己的 LUT 包 | `python -B tools/make_luts.py <folder> -o MYLUTS.BIN --no-hi17` |
| 快门声 | `python -B tools/make_sound.py <folder> -o SHUTTER.SND` |
| 文档里的图 | `python -B toolbox/make_screen.py --docs` |
| Windows 上免安装的工具箱 | `python -B toolbox/make_release.py <folder> --name "Gate Toolbox"` |

新的 LUT、系列和声音，要在 `tools/english.py` 里有英文名：纯 ASCII，最多 19 个字节。

## 不能碰的地方

- **不要再挂接 `0x04DBD87E`**（存 JPEG 的那一步，红晕效果要用它）。真机上会让相机在关机时死机。
- **不要打开 17³ 软件 LUT。** 真机上一张照片要 15 秒以上。
- **短按 `DISP` 保持原厂功能。**
- **后台读写卡之前，先看 `gd_card_ok()`。**
- **不要改 `flash_manifest.json` 里 `packages` 的校验值。** 它们保护写闪存的那一步。

界面文件和 [gate-on-g100](https://github.com/hhhjames/gate-on-g100) 共用，在这里改，再带过去，两边的测试都要跑。给 AI 编程助手的完整规程在 [AGENTS.md](../AGENTS.md)。

## 和上游的关系

| 项目 | 带来了什么 |
|---|---|
| [frxncyyy/nova](https://github.com/frxncyyy/nova) | NOVA 本体：色彩表、界面引擎、功能框架 |
| [SodaPromise/nova-on-g100d](https://github.com/SodaPromise/nova-on-g100d) | DC-G100D 移植、录像功能、LiveND、柔光 |

上游有而 Gate 没有采用的：

| 功能 | 原因 |
|---|---|
| 胶片红晕 | 要挂接存 JPEG 的那一步，DC-G100D 真机上会死机 |
| LUMIX Lab 传 LUT | 要再写一次闪存 |
| 实况照片 | 回放时后台读写卡 |
| 提高录像码率 | 上游自己也撤回了：停止录像时不稳定 |
