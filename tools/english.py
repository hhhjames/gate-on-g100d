"""The English edition: the same firmware and the same LUTs, but it starts in English, and the series, LUTs and shutter sounds have
English names.

    python -B tools/english.py            dist/gate-1.3* -> dist/gate-1.3*-en

Build the firmware first (see AGENTS.md). The colour tables and the boxes of MYLUTS.BIN stay as they are, byte for byte; only the
names in it are others. Every name has 19 bytes at most, is there once, and is not a name in NOVALUTS.BIN, because Gate finds a LUT
again by its name. The series are called as in SERIES of gate_g100d.inc. Gate Toolbox uses the same names.
"""
import hashlib
import shutil
import struct
import sys
from pathlib import Path

TOP = Path(__file__).resolve().parents[1]

# the series of world-luts.zip, and its LUTs in their order
PACK = {
    'LUMIX': ('LUMIX', {'安大略湖': 'Ontario', '大地青绿': 'Earth', '落日蓝调': 'Sunset Hour', '芙蓉暖彩': 'Hibiscus', '灰烬纪实': 'Ash', '雨伞微凉': 'Umbrella', '街头集市': 'Street Fair',
                        '青绿苔痕': 'Moss Forest', '晴天薄荷': 'Sunny Mint', '夏日糖果': 'Summer Candy', '松下 S9 日常': 'Lumix S9 Street'}),
    '柯达': ('Kodak', {'柯达 CP200': 'Kodak ColorPlus 200', '柯达 Pro 100': 'Kodak Pro Image 100', '柯达 E100VS': 'Ektachrome E100VS', '柯达克罗姆 64': 'Kodachrome 64'}),
    '富士胶卷': ('Fuji Film', {'富士 C200': 'Fujicolor C200', '富士 Premium400': 'Fuji Premium 400', '富士 Natura': 'Natura 1600', '富士 160NS': 'Fuji Pro 160NS',
                               '富士 Fortia SP': 'Fortia SP', '富士 Velvia 50': 'Velvia 50', '富士 Provia 100F': 'Provia 100F'}),
    '富士直出': ('Fuji X', {'怀旧负片 NN': 'Nostalgic Neg', '富士 Reala Ace': 'Reala Ace', '富士 Eterna': 'Eterna Cinema', '富士 漂白电影': 'Eterna Bleach',
                            '富士 Acros 红': 'Acros + Red', '富士 银盐黄滤': 'Acros + Yellow', '富士 古巴负片': 'Cuban Neg', '富士 太平洋蓝': 'Pacific Blues',
                            '富士 盛夏暖阳': 'Bright Summer', '富士 苏格兰': 'Reala Scotland', '富士 雷吉人像': "Reggie's Portra"}),
    '小众胶卷': ('Rare Film', {'CineStill 400D': 'CineStill 400D', '乐凯 C200': 'Lucky C200', '柯尼卡 Centuria': 'Konica Centuria', '爱克发 Ultra100': 'Agfacolor Ultra 100',
                               '爱克发 一次性': 'Agfa LeBox', 'Lomo 800': 'Lomo 800', 'Lomo 紫调': 'LomoChrome Purple', 'Lomo 都市灰绿': 'Lomo Metropolis',
                               '哈曼 凤凰 200': 'Harman Phoenix 200', '圣诞彩负 100': 'SantaColor 100'}),
    '拍立得': ('Instant', {'宝丽来 SX-70': 'Polaroid SX-70', '富士 Instax': 'Fuji Instax'}),
    '黑白': ('Black & White', {'柯达 Plus-X 125': 'Kodak Plus-X 125', '伊尔福 Delta3200': 'Delta 3200 Pro', '乐凯 SHD 100': 'Lucky SHD 100',
                               '罗莱 IR 400': 'Rollei Infrared 400', '意大利 P30': 'Ferrania P30'}),
    '电影': ('Cinema', {'CineStill 800T': 'CineStill 800T', '柯达 2383 冷': 'Kodak 2383 Cool', '16mm 胶片感': 'CinePrint 16mm', 'ARRI 自然影调': 'ARRI Reveal', '幽灵 电影白': 'Phantom Neutral',
                        '花样年华': 'Mood for Love', '堕落天使': 'Fallen Angels', '德州 巴黎': 'Paris Texas', '韦斯安德森': 'Wes Anderson'}),
    '徕卡': ('Leica', {'徕卡 M9 CCD': 'Leica M9 CCD', '徕卡 经典': 'Leica Classic', '徕卡 永恒': 'Leica Eternal', '徕卡 当代': 'Leica Contemporary', '徕卡 黄铜': 'Leica Brass',
                       '徕卡 硒调黑白': 'Leica Selenium'}),
    '哈苏': ('Hasselblad', {'哈苏 自然色': 'HNCS Natural', '哈苏 人像': 'HNCS Portrait', '哈苏 鲜艳': 'HNCS Vivid', '哈苏 XPan 彩': 'XPan Color', '哈苏 XPan 黑白': 'XPan B&W'}),
    '理光 GR': ('Ricoh GR', {'GR 正片': 'GR Positive', 'GR 负片': 'GR Negative', 'GR 高对比黑白': 'GR Hi-Contrast B&W', 'GR 复古': 'GR Retro', 'GR 漂白': 'GR Bleach Bypass',
                             'GR 跨冲': 'GR Cross Process'}),
    '相机直出': ('Camera Looks', {'佳能 人像': 'Canon Portrait', '尼康 RED 影调': 'Nikon x RED', '索尼 电影感': 'Sony S-Cinetone', '索尼 FL 胶片': 'Sony FL', '索尼 IN 日系': 'Sony IN',
                                  '适马 粉蓝': 'Sigma Powder Blue', '飞思 商业色': 'Phase One IQ4'}),
    '摄影师': ('Photographers', {'莱特 纽约': 'Saul Leiter', '艾格尔斯顿': 'William Eggleston', '斯蒂芬 肖尔': 'Stephen Shore', '恩斯特 哈斯': 'Ernst Haas', '托德 希多': 'Todd Hido',
                                 '格雷格 霓虹': 'Greg Girard', '何藩 夕照': 'Fan Ho', '亚历克斯 韦伯': 'Alex Webb', '森山 挑衅黑白': 'Provoke B&W', '森山 新宿彩色': 'Shinjuku Color',
                                 '森山 暗夜霓虹': 'Night Neon', '森山 闪光街拍': 'Flash Snap'}),
    '日系': ('Japanese', {'滨田英明 蓝': 'Hamada Blue', '川内伦子 微光': 'Kawauchi Light', '樱花 柔粉': 'Sakura Pastel', '镰仓 夏日': 'Kamakura Summer', '东京 胶片夜': 'Tokyo Film Night',
                          '奥山由之': 'Okuyama Soft', '京都 抹茶雾': 'Kyoto Matcha'}),
}
# the 29 films of the app GATE: its drawers, and the four films that are not called in English there already
DRAWERS = {'晴天': 'Sunny', '日常': 'Everyday', '相纸': 'Photo Paper', '夜灯': 'Night', '北方': 'North', '黑白': 'B&W'}
FILMS = {'乡间小屋': 'Dacha', '白夜': 'White Nights', '集市': 'Fairground', '寂静': 'Silence', 'Дача': 'Dacha', 'Белые ночи': 'White Nights', 'Ярмарка': 'Fairground', 'Тишина': 'Silence'}
SOUNDS = {'徕卡 M11': 'Leica M11', '徕卡 M11 短': 'Leica M11 Short', '哈苏 500C': 'Hasselblad 500C', '镜间快门': 'Leaf Shutter', '富士 X-T3': 'Fujifilm X-T3', '尼康 Z f': 'Nikon Z f',
          '索尼 A7 IV': 'Sony A7 IV', '索尼 A7 III': 'Sony A7 III', '佳能 R10': 'Canon R10', '奥林巴斯 E-PL1': 'Olympus E-PL1'}

SERIES = {**DRAWERS, **{zh: en for zh, (en, _) in PACK.items()}}
LUTS = {**FILMS, **{zh: en for _, luts in PACK.values() for zh, en in luts.items()}}
NAMES = {**SERIES, **LUTS, **SOUNDS}


def name(text):
    """One of our names in English; any other stays as it is."""
    return NAMES.get(text, text)


def field(text):
    b = text.encode('ascii')
    assert 0 < len(b) <= 19, text
    return b + bytes(20 - len(b))


def luts(d):
    """MYLUTS.BIN with English names. Nothing but the names changes, and a name that is not one of ours stays."""
    d, (n, g) = bytearray(d), struct.unpack_from('<2H', d, 6)
    for table, first, step, many in ((SERIES, 16, 20, g), (LUTS, 16 + 20 * g, 32, n)):
        at = [first + step * i for i in range(many)]
        said = [d[a:a + 20].split(b'\0')[0].decode('utf8', 'replace') for a in at]
        for a, text in zip(at, said):
            if text in table and table[text] not in said:
                d[a:a + 20] = field(table[text])
    return bytes(d)


def sounds(d):
    """SHUTTER.SND with English names."""
    d = bytearray(d)
    for i in range(struct.unpack_from('<H', d, 6)[0]):
        text = d[16 + 64 * i:36 + 64 * i].split(b'\0')[0].decode('utf8', 'replace')
        if text in SOUNDS:
            d[16 + 64 * i:36 + 64 * i] = field(SOUNDS[text])
    return bytes(d)


def main():
    for src in sorted(p for p in (TOP / 'dist').glob('gate-1.3*') if p.is_dir() and not p.name.endswith('-en')):
        out = src.with_name(src.name + '-en')
        out.mkdir(exist_ok=True)
        built = {'G100DLDR.BIN': ('port/developer/s9_bridge/arm/english', 'port/developer/g100/obj/131-en'), 'G100DL30.BIN': ('port/developer/g100/obj/130-en',)}
        for p in sorted(src.glob('*.*')):
            if p.name in built:
                made = next((TOP / d / p.name for d in built[p.name] if (TOP / d / p.name).is_file()), None)
                if not made:
                    sys.exit(f'{p.name}: the English edition is not built yet')
                shutil.copyfile(made, out / p.name)
            elif p.name != 'SHA256SUMS.txt':
                d = p.read_bytes()
                (out / p.name).write_bytes(luts(d) if p.name == 'MYLUTS.BIN' else sounds(d) if p.name == 'SHUTTER.SND' else d)
        files = sorted(p for p in out.iterdir() if p.name != 'SHA256SUMS.txt')
        (out / 'SHA256SUMS.txt').write_bytes(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\r\n' for p in files).encode())
        print(out.name, [p.name for p in files])


if __name__ == '__main__':
    main()
