/* The rows of the Gate menu. Included at the end of pages_g100d.c, next to the callbacks. */
#include "gate.h"
#include "sound_g100d.h"

int gate_view, gate_view_key, gate_hint, gate_grain_all, gate_evf_ui, gate_builtin_mask = 127;
static int gate_builtin_preset;

#define ON_OFF { OFF_ON_ZH, OFF_ON_EN }
static const char *const OFF_ON_ZH[] = { "关", "开" }, *const OFF_ON_EN[] = { "Off", "On" };
static const char *const ND_ZH[] = { "关", "不限", "ND4", "ND8", "ND16", "ND32", "ND64" }, *const ND_EN[] = { "Off", "Unlimited", "ND4", "ND8", "ND16", "ND32", "ND64" };
static const char *const FRAME_ZH[] = { "关", "2.39:1", "2:1", "1.85:1", "16:9", "4:3", "1:1", "4:5", "9:16", "65:24 XPan" }, *const FRAME_EN[] = { "Off", "2.39:1", "2:1", "1.85:1", "16:9", "4:3", "1:1", "4:5", "9:16", "65:24 XPan" };
static const char *const SHADE_ZH[] = { "不压暗", "20%", "40%", "60%", "80%", "全黑" }, *const SHADE_EN[] = { "Clear", "20%", "40%", "60%", "80%", "Black" };
static const char *const SAFE_ZH[] = { "关", "90%", "80%" }, *const SAFE_EN[] = { "Off", "90%", "80%" };
static const char *const TIME_ZH[] = { "原厂限制", "不限" }, *const TIME_EN[] = { "As built", "No limit" };
static const char *const OG_ZH[] = { "关", "3328×2496" }, *const OG_EN[] = { "Off", "3328×2496" };
static const char *const SHOW_ZH[] = { "不显示", "显示" }, *const SHOW_EN[] = { "Hidden", "Shown" };
static const char *const OPEN_ZH[] = { "MENU", "DISP", "Fn1", "Fn2", "Fn3 (LVF)", "Fn4 (AF/AE)" }, *const OPEN_EN[] = { "MENU", "DISP", "Fn1", "Fn2", "Fn3 (LVF)", "Fn4 (AF/AE)" };
static const char *const TRIG_ZH[] = { "长按", "短按" }, *const TRIG_EN[] = { "Hold", "Short press" };
extern int nova_trig_mode;
static const char *const THEME_ZH[] = { "经典青柠", "皮口袋", "摄影包", "点阵", "首饰盒", "草编篮", "小蛋糕" };
static const char *const THEME_EN[] = { "Gate Lime", "Leather", "Camera Bag", "Dot Matrix", "Jewelry", "Straw Bag", "Cake Box" };
static const char *const GRAIN_ALL_ZH[] = { "按胶片", "全部关闭", "全部弱", "全部中", "全部强" };
static const char *const GRAIN_ALL_EN[] = { "Per film", "All off", "All low", "All mid", "All high" };
static const char *const EVF_UI_ZH[] = { "自动", "关 (仅屏幕)", "开 (EVF 居中)" };
static const char *const EVF_UI_EN[] = { "Auto", "Off (LCD)", "On (EVF)" };
static const char *const BUILTIN_ZH[] = { "全部显示", "仅 LUMIX", "全部隐藏" };
static const char *const BUILTIN_EN[] = { "Show all", "LUMIX only", "Hide all" };
static const char *const LANG[] = { "中文", "English" };
extern void gate_theme_changed(void);
extern void gate_shelves_changed(void);
extern void g100d_evf_sync_now(void);
static void gate_skin_changed(item *it) { (void)it; gate_theme_changed(); }
static void evf_ui_changed(item *it) { (void)it; g100d_evf_sync_now(); gate_theme_changed(); }
static void builtin_changed(item *it)
{
    static const u8 MASKS[3] = { 127, 16, 0 };
    (void)it;
    int p = gate_builtin_preset; if (p < 0) p = 0; if (p > 2) p = 2;
    gate_builtin_mask = MASKS[p];
    gate_shelves_changed();
}
static const char *txt_builtin(item *it)
{
    (void)it;
    if (gate_builtin_mask == 127) { gate_builtin_preset = 0; return i18n_lang() ? BUILTIN_EN[0] : BUILTIN_ZH[0]; }
    if (gate_builtin_mask == 16)  { gate_builtin_preset = 1; return i18n_lang() ? BUILTIN_EN[1] : BUILTIN_ZH[1]; }
    if (gate_builtin_mask == 0)   { gate_builtin_preset = 2; return i18n_lang() ? BUILTIN_EN[2] : BUILTIN_ZH[2]; }
    gate_builtin_preset = 1;
    return i18n_lang() ? "Custom" : "自定义";
}
static void grain_all_changed(item *it) { (void)it; feat_grain_changed(); }
static void guide_changed(item *it) { (void)it; if (cfg.guides > 0 && cfg.guide_dim == 0) cfg.guide_dim = 4; }
static const char *txt_mixer(item *it)
{
    (void)it; static char b[24]; int n = 0; const int *s = &cfg.cm_s0, *h = &cfg.cm_h0;
    for (int i = 0; i < 8; i++) n += s[i] || h[i];
    b[0] = 0; if (!n) return i18n_lang() ? "None" : "未调";
    if (!i18n_lang()) s_cat(b, "已调 ");
    { int k = 0; while (b[k]) k++; fmt_int(b + k, n); }
    return s_cat(b, i18n_lang() ? " set" : " 色"), b;
}
static void shutter_changed(item *it) { (void)it; const char *why = g100d_sound_choose(); if (why) menu_toast(tr(why), 2500); }
static const char *txt_shutter(item *it) { (void)it; const char *s = g100d_sound_name(); return s ? s : i18n_lang() ? "As built" : "原厂"; }
static const char *txt_app(item *it) { (void)it; return i18n_lang() ? "GATE" : "片门 GATE"; }
static const char *txt_core(item *it) { (void)it; return NOVA_VERSION " · frxncyyy"; }

static const gate_row ROW_PICTURE[] = {
 { {"绿品偏色", "Tint"}, {"正数偏绿，负数偏品红。所有胶片都生效。", "Plus is green, minus is magenta. For every film."}, {0, 0}, {&wb_shift_gm, -12, 12, 1, 0, look_changed} },
 { {"中间调", "Midtones"}, {"整体提亮或压暗，最黑和最白不动。所有胶片都生效。", "Lighter or darker, black and white stay. For every film."}, {0, 0}, {&cfg.t_mid, -50, 50, 5, 0, look_changed} },
 { {"黑位", "Black level"}, {"抬高最暗处，暗部发灰，像褪色的老照片。", "Lifts the darkest tones, like a faded print."}, {0, 0}, {&cfg.t_black, 0, 30, 1, "%", look_changed} },
 { {"白位", "White level"}, {"压低最亮处，高光更柔。", "Lowers the brightest tones for softer highlights."}, {0, 0}, {&cfg.t_white, 0, 30, 1, "%", look_changed} },
 { {"胶片自带白平衡", "Film white balance"}, {"每款胶片自带的冷暖偏向。关掉后颜色更中性。", "The colour cast that belongs to each film. Off is more neutral."}, ON_OFF, {&film_wb_on, 0, 1, 0, 0, look_changed} },
 { {"分色", "Eight colours"}, {"八种颜色分别调饱和度和色相。按 SET 进入。", "Saturation and hue of eight colours. Press SET."}, {0, 0}, {0}, txt_mixer, 0, 0, 1 },
 { {"全局颗粒", "Global grain"}, {"统一控制所有胶片的颗粒；选全部关闭可避免连拍写卡变慢。", "Master grain switch for all films; All off keeps burst writing fast."}, {GRAIN_ALL_ZH, GRAIN_ALL_EN}, {&gate_grain_all, 0, 4, 0, 0, grain_all_changed} },
};
static const gate_row ROW_SHOOT[] = {
 { {"实时减光", "LiveND"}, {"在实时视图合成里连拍多张再平均，像加了减光镜。用 M 档，要上三脚架。", "Averages many frames in Live View Composite, like an ND filter. M mode, on a tripod."}, {ND_ZH, ND_EN}, {&livend_mode, 0, 6, 0, 0, livend_changed} },
 { {"副厂镜头电子前帘", "EFC for other lenses"}, {"让副厂电子镜头也能用电子前帘快门，最快 1/500 秒。", "Electronic front curtain with lenses of other makers, up to 1/500 s."}, ON_OFF, {&efc_unlock, 0, 1, 0, 0, efc_changed} },
 { {"快门声", "Shutter sound"}, {"换掉电子快门的声音，选原厂就还原。声音放在卡里的 SHUTTER.SND。", "For the electronic shutter. The sounds are in SHUTTER.SND on the card."}, {SHOW_ZH, SHOW_EN}, {&gate_shutter, 0, 8, 0, 0, shutter_changed}, txt_shutter },
 { {"构图框", "Frame guide"}, {"实时电影宽幅取景框（含 65:24 哈苏宽幅，配合 LUT 更沉浸），原片不裁切。", "Cinema & 65:24 XPan frame lines in live view. Photos and videos are not cropped."}, {FRAME_ZH, FRAME_EN}, {&cfg.guides, 0, 9, 0, 0, guide_changed} },
 { {"框外压暗", "Outside the frame"}, {"构图框以外的画面调暗多少。", "How dark it gets outside the frame guide."}, {SHADE_ZH, SHADE_EN}, {&cfg.guide_dim, 0, 5, 0, 0, 0}, 0, 0, &cfg.guides },
 { {"安全区", "Safe area"}, {"离画面边缘留一圈，录像配字幕时用。", "A margin inside the picture, for titles in videos."}, {SAFE_ZH, SAFE_EN}, {&cfg.safe, 0, 2, 0, 0, 0} },
};
static const gate_row ROW_VIDEO[] = {
 { {"录制时长", "Recording time"}, {"去掉 4K 和全高清的时长限制。拔电池就恢复。", "Removes the 10 min (4K) and 29:59 limits. Comes back when the battery is out."}, {TIME_ZH, TIME_EN}, {&cfg.rec_limit_off, 0, 1, 0, 0, g100d_rec_limit_changed} },
 { {"4:3 全高", "4:3 open gate"}, {"用于 MP4 的 4K 24p / 25p / 30p。改完按一次回放再回来，才会生效。", "For 4K 24p / 25p / 30p in MP4. Press playback once after switching."}, {OG_ZH, OG_EN}, {&cfg.open_gate, 0, 1, 0, 0, g100d_og_changed} },
 { {"同步扫描", "Synchro scan"}, {"消除屏幕和灯光的滚动条纹。录像用 M 或 S 档。", "Removes bands from screens and lamps. Video in M or S."}, ON_OFF, {&edit_scan, 0, 1, 0, 0, g100d_sscan_changed} },
 { {"扫描频率", "Frequency"}, {"每格 0.1 Hz，按住左右键会越走越快。", "0.1 Hz a step, faster while left or right is held."}, {0, 0}, {&edit_hz, 2400, 100000, 10, 0, g100d_sscan_hz_changed}, inf_g100d_sshz },
};
static const gate_row ROW_DISPLAY[] = {
 { {"胶片名", "Film name"}, {"取景时一直显示胶片名。关着也会在换片后提示一下。", "Always show the film name in live view. Off by default; brief toast on change."}, {SHOW_ZH, SHOW_EN}, {&cfg.hud, 0, 1, 0, 0, 0} },
 { {"按键提示", "Key hints"}, {"胶片页最下面那行小字。用熟了可以关掉。", "The small line at the foot of the film page."}, {SHOW_ZH, SHOW_EN}, {&gate_hint, 0, 1, 0, 0, 0} },
 { {"打开 Gate", "Open Gate"}, {"选入口键（MENU/DISP/Fn1-Fn4），另一种按法保留给原厂。", "Entry key (MENU/DISP/Fn1-Fn4); the other press stays stock."}, {OPEN_ZH, OPEN_EN}, {&cfg.open_combo, 0, 5, 0, 0, 0} },
 { {"触发方式", "Trigger mode"}, {"短按仅实时取景生效；MENU 固定长按，Fn4+快门或长按 0.38s 交回原厂。", "Short press on live view; MENU stays Hold, hold >=0.38s or combos stay stock."}, {TRIG_ZH, TRIG_EN}, {&nova_trig_mode, 0, 1, 0, 0, 0} },
 { {"语言", "Language"}, {"只改 Gate 的文字，相机菜单不变。", "For Gate only, not for the camera's menu."}, {LANG, LANG}, {&cfg.lang, 0, 1, 0, 0, lang_changed} },
 { {"主题皮肤", "Theme skin"}, {"片门六大相机包主题：皮口袋、摄影包、点阵、首饰盒、草编篮、小蛋糕。", "Six tactile GATE camera-bag themes: Leather, Camera Bag, Dot, Jewelry, Straw, Cake."}, {THEME_ZH, THEME_EN}, {&cfg.theme, 0, 6, 0, 0, gate_skin_changed} },
 { {"内置胶卷", "Built-in films"}, {"控制固件自带的负片/反转片/电影卷/黑白是否显示，工具箱也可分组开关。", "Show or hide built-in NOVA film shelves; per-group toggles are also in Toolbox."}, {BUILTIN_ZH, BUILTIN_EN}, {&gate_builtin_preset, 0, 2, 0, 0, builtin_changed}, txt_builtin },
 { {"EVF 居中", "EVF layout"}, {"取景器 1024×768 居中；只用屏幕拍可设关，防止底部选条偏移。", "Center UI on 1024x768 EVF; set Off for LCD-only lock so the bottom dock never shifts."}, {EVF_UI_ZH, EVF_UI_EN}, {&gate_evf_ui, 0, 2, 0, 0, evf_ui_changed} },
};
static const gate_row ROW_ABOUT[] = {
 { {"版本", "Version"}, {"从卡里读进内存运行。拿掉卡再开机，就是原厂界面。", "Loaded from the card into memory. Without the card the camera is as built."}, {0, 0}, {0}, inf_ver },
 { {"快门次数", "Shutter count"}, {"相机自己记的数。", "Counted by the camera itself."}, {0, 0}, {0}, inf_shots },
 { {"开机次数", "Power-ons"}, {"相机自己记的数。", "Counted by the camera itself."}, {0, 0}, {0}, inf_pwrs },
 { {"设置文件", "Settings file"}, {"自动存进卡里的 NOVA.CFG。", "Kept in NOVA.CFG on the card, by itself."}, {0, 0}, {0}, inf_cfg },
 { {"恢复默认", "Reset all"}, {"片匣、每卷的调校和所有设置回到最初。按两次 SET。", "Your case, the values of every film and all settings. Press SET twice."}, {0, 0}, {0}, 0, act_reset },
 { {"基于 NOVA", "Based on NOVA"}, {"Gate 建立在 NOVA 的开源固件上。", "Gate is built on the open NOVA firmware."}, {0, 0}, {0}, txt_core },
 { {"G100D 移植", "G100D port"}, {"把 NOVA 带到这台相机上的人。", "Brought NOVA to this camera."}, {0, 0}, {0}, inf_port },
 { {"手机 App", "Phone app"}, {"同一套胶片和手感，给手机里的照片用。", "The same films for the photos on your phone."}, {0, 0}, {0}, txt_app },
};
#define TAB(zh, en, rows) { {zh, en}, rows, N(rows) }
const gate_tab gate_tabs[GATE_TABS] = {
    TAB("画面", "Picture", ROW_PICTURE), TAB("拍摄", "Shoot", ROW_SHOOT), TAB("录像", "Video", ROW_VIDEO), TAB("显示", "Display", ROW_DISPLAY), TAB("关于", "About", ROW_ABOUT)
};

void pages_luts_changed(void) {}
void pages_lang_names(void) {}
void pages_init(void) { sync_video_controls(); menu_init(0, 0); }
