/* i18n_g100d.c - Simplified Chinese / English i18n + built-in 4-bit RLE CJK glyph packs.
 * Plugs seamlessly into original NOVA gfx.c via tr() and i18n_glyph().
 * cfg.lang: 0 = 简体中文 (default), 1 = English.
 */
#include "i18n.h"
#include "feat.h"
#include "gfx.h"
#include "zh_i18n_data.h"

static u32 gen_no = 1;
static int cur_lang = 0; /* 0 = 简体中文, 1 = English */
int i18n_last_error = 0;

static u32 fnv1a_str(const char *s)
{
    u32 h = 0x811c9dc5u;
    while (*s) h = (h ^ (u8)*s++) * 0x01000193u;
    return h;
}

int i18n_lang(void) { return cur_lang; }
u32 i18n_generation(void) { return gen_no; }

const char *tr(const char *en)
{
    if (cur_lang != 0 || !en || !*en) return en;
    u32 h = fnv1a_str(en);
    u32 lo = 0, hi = ZH_NENTS;
    while (lo < hi) {
        u32 m = (lo + hi) >> 1;
        u32 v = zh_ents[m].id;
        if (v == h) return zh_pool + zh_ents[m].off;
        if (v < h) lo = m + 1;
        else hi = m;
    }
    /* strings newer than zh_i18n_data.h; characters it has no glyphs for are drawn with the camera's own font */
    static const char *const more[][2] = {
        { "Quick bar first", "先打开底部窄条" },
        { "Opens a strip below the live view to pick films and LUTs. DISP there opens this menu", "长按后在画面底部选胶片和 LUT；在窄条里按 DISP 进入完整菜单" },
        { "Rolls first", "先打开五卷胶片" },
        { "Hold DISP: five rolls below the live view, each a film with its adjustments. A tap on DISP there opens this menu", "长按 DISP 先出现五卷胶片，每卷是一种胶片加它的调整；在那里点按 DISP 进入本菜单" },
        { "JPEG only. Film default uses the grain that belongs to the film", "仅 JPEG 照片。“胶片默认”使用胶片自带的颗粒" },
    };
    for (u32 i = 0; i < sizeof more / sizeof more[0]; i++) {
        const char *a = more[i][0], *b = en;
        while (*a && *a == *b) a++, b++;
        if (!*a && !*b) return more[i][1];
    }
    return en;
}

extern const font F_XS, F_SM, F_MD, F_MDB, F_LG, F_ROW, F_XL;

static const glyph *lookup_pack(const u16 *cp_tab, const glyph *metrics, const u16 *off, const u8 *index, const u8 *blob_tab, u32 n, unsigned cp, const u8 **blob)
{
    u32 lo = 0, hi = n;
    while (lo < hi) {
        u32 m = (lo + hi) >> 1;
        if (cp_tab[m] == cp) { *blob = blob_tab + off[m]; return &metrics[index[m]]; }
        if (cp_tab[m] < cp) lo = m + 1;
        else hi = m;
    }
    return 0;
}

const glyph *i18n_glyph(const font *f, unsigned cp, const u8 **blob)
{
    if (cp < 0x100) return 0;
    if (f->g == F_XS.g || f->g == F_SM.g) {
        return lookup_pack(zh_sm_cp, zh_sm_metrics, zh_sm_offset, zh_sm_index, zh_sm_blob, ZH_SM_N, cp, blob);
    }
    const glyph *g = lookup_pack(zh_md_cp, zh_md_metrics, zh_md_offset, zh_md_index, zh_md_blob, ZH_MD_N, cp, blob);
    return g ? g : lookup_pack(zh_sm_cp, zh_sm_metrics, zh_sm_offset, zh_sm_index, zh_sm_blob, ZH_SM_N, cp, blob);
}

int i18n_wanted(void) { return cfg.lang ? 1 : 0; }

void i18n_tick(void)
{
    int w = i18n_wanted();
    if (w != cur_lang) {
        cur_lang = w;
        gen_no++;
    }
}

void i18n_init(void)
{
    cur_lang = i18n_wanted();
    gen_no++;
}

int i18n_nlangs(void) { return 2; }

const char *i18n_lang_name(int i)
{
    if (i == 0) return "\xe7\xae\x80\xe4\xbd\x93\xe4\xb8\xad\xe6\x96\x87"; /* 简体中文 */
    return "English";
}
