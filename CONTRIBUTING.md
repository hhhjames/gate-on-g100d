# Contributing

**English** · [简体中文](#中文)

## Did you try it on a camera?

That is what the project needs most. Use the template “Tried on my camera” under [Issues](https://github.com/hhhjames/gate-on-g100d/issues/new/choose) and say which firmware the body has, which Gate you used, how you installed it, what you tried and what you saw. Good and bad results both help.

## Changing code

- Read [What must not be touched](docs/development.md#what-must-not-be-touched) first. Some of these rules were learned from cameras that froze.
- One change, one purpose. Say on what camera and how you checked it. The emulated camera alone is fine as long as you say so.
- Run [all tests](docs/development.md#tests) before you send it.
- The interface files are shared with [gate-on-g100](https://github.com/hhhjames/gate-on-g100); a change has to work in both.
- Every page exists in English and Chinese; please change both.

## Please do not send

Firmware files of Panasonic, decrypted images, signing keys, or LUTs, photographs and recordings that you may not share.

---

## 中文

### 在真机上试过了？

这是现在最需要的。请用 [Issues](https://github.com/hhhjames/gate-on-g100d/issues/new/choose) 里的「真机结果」模板，写下机身固件、Gate 版本、安装方式、试了什么和看到了什么。成功和失败都有用。

### 改代码

- 先看[不能碰的地方](docs/development.zh-CN.md#不能碰的地方)。其中几条是真机死机换来的。
- 一个改动只做一件事。说清楚在什么机器上、用什么方法验证过。只在模拟相机里跑过也可以，写明就行。
- 提交之前跑完[全部测试](docs/development.zh-CN.md#测试)。
- 界面文件和 [gate-on-g100](https://github.com/hhhjames/gate-on-g100) 共用，改动要在两边都能用。
- 文档有中文和英文两份，两份一起改。

### 请不要提交

松下的固件文件、解密后的镜像、签名密钥，以及你没有权利分享的 LUT、照片或录音。
