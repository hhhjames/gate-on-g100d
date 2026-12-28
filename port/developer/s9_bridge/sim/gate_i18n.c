/* The messages of the camera side in Chinese. Everything the Gate screens themselves say is written next to its place in
 * both languages, so this list is short. Generated files are not needed: the letters are outlines (gate_font.inc). */
#include "i18n.h"
#include "feat.h"

static const char *const ZH[][2] = {
    { "COLOUR", "彩色负片" }, { "SLIDE", "反转片" }, { "B&W", "黑白" }, { "CINE", "电影卷" }, { "LUMIX", "LUMIX 格调" }, { "CREATIVE", "创意" }, { "CARD", "我的风格" },
    { "Exposure aids", "曝光辅助" }, { "Negative colour", "彩色负片" }, { "Negative new", "新款负片" }, { "Negative old", "经典负片" }, { "Colour slide", "彩色反转片" },
    { "Print film", "印片" }, { "Instant", "即影胶片" }, { "Fuji X-Trans", "富士 X-Trans" }, { "Black & white", "黑白" }, { "NOVA recipes", "NOVA 配方" }, { "My LUTs", "我的 LUT" }, { "On the card", "卡上的 LUT" },
    { "Could not read that LUT (file missing or not a 3D .cube)", "读不出这个 LUT" }, { "Could not load LUT", "读不出这个 LUT" },
    { "Film LUT not found: copy the build-2 NOVALUTS.BIN to the card", "卡里缺 NOVALUTS.BIN" },
    { "Stop recording first", "先停止录像再改" },
    { "10m / 29:59 limit removed (RAM)", "已去掉录像时长限制" }, { "Recording limit restored", "已恢复原厂时长" }, { "Limit patch site mismatch", "这个固件版本不支持" },
    { "Open Gate active (toggle playback to reload)", "已打开，按一次回放再回来" }, { "4K stock mode restored", "已恢复原厂 4K" }, { "Open Gate patch site mismatch", "这个固件版本不支持" },
    { "Open gate off: 4K Photo selected (shares the sensor window)", "4K 照片开着，不能用 4:3 全高" }, { "Open gate requires MP4 format", "先把录像格式改成 MP4" }, { "4K 200M needs Open Gate off", "先关掉 4:3 全高" },
    { "No SHUTTER.SND on the card", "卡里没有 SHUTTER.SND" }, { "Could not read SHUTTER.SND", "读不出 SHUTTER.SND" }, { "The camera's sounds were not found", "这个固件版本不支持" },
    { "Synchro Scan active (RAM)", "同步扫描已打开" }, { "Synchro Scan off", "同步扫描已关闭" }, { "Synchro Scan hook mismatch", "这个固件版本不支持" },
    { "3rd-party lens EFC enabled", "电子前帘已打开" }, { "3rd-party lens EFC off", "电子前帘已关闭" }, { "3rd-party lens EFC hook mismatch", "这个固件版本不支持" }, { "LiveND hook mismatch", "这个固件版本不支持" },
    { "Video settings could not be applied", "录像设置没有写进去" }, { "NOVA settings reset", "已全部恢复默认" },
    { "Not loaded yet", "还没读到" }, { "SD write failed", "写卡失败" }, { "Saving after the menu closes", "关掉菜单后保存" }, { "Saved", "已保存" }, { "Up to date", "已保存" },
    { "Settings will be saved when the menu closes", "关掉菜单后保存" },
};
static u32 gen_no; static int cur_lang;              /* 0 = Chinese, 1 = English */
int i18n_last_error;
int i18n_lang(void) { return cur_lang; }
u32 i18n_generation(void) { return gen_no; }
int i18n_wanted(void) { return cfg.lang ? 1 : 0; }
void i18n_tick(void) { if (cur_lang != i18n_wanted()) { cur_lang = !cur_lang; gen_no++; } }
void i18n_init(void) { cur_lang = i18n_wanted(); gen_no++; }
int i18n_nlangs(void) { return 2; }
const char *i18n_lang_name(int i) { return i ? "English" : "中文"; }
const glyph *i18n_glyph(const font *f, unsigned cp, const u8 **blob) { (void)f; (void)cp; (void)blob; return 0; }
const char *tr(const char *en)
{
    if (cur_lang || !en) return en;
    for (unsigned i = 0; i < sizeof ZH / sizeof *ZH; i++) { const char *a = ZH[i][0], *b = en; while (*a && *a == *b) a++, b++; if (*a == *b) return ZH[i][1]; }
    return en;
}
