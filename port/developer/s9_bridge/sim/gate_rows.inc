/* The rows of the Gate menu. Included at the end of pages_g100d.c, next to the callbacks. */
#include "gate.h"
#include "sound_g100d.h"

int gate_view, gate_view_key, gate_hint, gate_grain_all, gate_evf_ui, gate_films = 255, gate_corner = 1, gate_side, gate_soft, gate_batt = 1;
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
static const char *const CORNER_ZH[] = { "不显示", "一盒胶片", "胶片名" }, *const CORNER_EN[] = { "Nothing", "Film box", "Film name" };
static const char *const WB_ZH[] = { "不用", "用" }, *const WB_EN[] = { "Off", "On" };
static const char *const OPEN_ZH[] = { "MENU", "DISP", "Fn1", "Fn2", "Fn3 (LVF)", "Fn4 (AF/AE)" }, *const OPEN_EN[] = { "MENU", "DISP", "Fn1", "Fn2", "Fn3 (LVF)", "Fn4 (AF/AE)" };
static const char *const TRIG_ZH[] = { "长按", "短按" }, *const TRIG_EN[] = { "Hold", "Short press" };
extern int nova_trig_mode;
static const char *const THEME_ZH[] = { "经典青柠", "皮口袋", "摄影包", "点阵", "首饰盒", "草编篮", "小蛋糕", "徕卡红" };
static const char *const THEME_EN[] = { "Gate Lime", "Leather", "Camera Bag", "Dot Matrix", "Jewelry", "Straw Bag", "Cake Box", "Leica Red" };
static const char *const GRAIN_ALL_ZH[] = { "按胶片", "全部关闭", "全部弱", "全部中", "全部强" };
static const char *const GRAIN_ALL_EN[] = { "Per film", "All off", "All low", "All mid", "All high" };
static const char *const SOFT_ZH[] = { "关", "25%", "37%", "50%", "62%", "75%" }, *const SOFT_EN[] = { "Off", "25%", "37%", "50%", "62%", "75%" };   /* how much of the picture is the soft one */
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
    (void)it; gate_films = gate_builtin_preset <= 0 ? 255 : gate_builtin_preset == 1;       /* all eight series, LUMIX alone, none */
    gate_shelves_changed();
}
static const char *txt_builtin(item *it)
{
    (void)it;
    int p = gate_builtin_preset = gate_films == 255 ? 0 : gate_films ? 1 : 2;
    return gate_films > 1 && gate_films < 255 ? (i18n_lang() ? "Custom" : "自定义") : (i18n_lang() ? BUILTIN_EN : BUILTIN_ZH)[p];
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
 { {"绿品偏色", "Tint"}, {"正数偏绿，负数偏品红。所有胶片都生效。", "Plus is green, minus is magenta. For every film."}, {0, 0}, {&wb_shift_gm, -12, 12, 1, 0, look_changed}, .part = P_SENSOR },
 { {"中间调", "Midtones"}, {"整体提亮或压暗，最黑和最白不动。所有胶片都生效。", "Lighter or darker, black and white stay. For every film."}, {0, 0}, {&cfg.t_mid, -50, 50, 5, 0, look_changed}, .part = P_SENSOR },
 { {"黑位", "Black level"}, {"抬高最暗处，暗部发灰，像褪色的老照片。", "Lifts the darkest tones, like a faded print."}, {0, 0}, {&cfg.t_black, 0, 30, 1, "%", look_changed}, .part = P_SENSOR },
 { {"白位", "White level"}, {"压低最亮处，高光更柔。", "Lowers the brightest tones for softer highlights."}, {0, 0}, {&cfg.t_white, 0, 30, 1, "%", look_changed}, .part = P_SENSOR },
 { {"胶片自带白平衡", "Film white balance"}, {"每款胶片自带的冷暖偏向。关掉后颜色更中性。", "The colour cast that belongs to each film. Off is more neutral."}, {WB_ZH, WB_EN}, {&film_wb_on, 0, 1, 0, 0, look_changed}, .part = P_SENSOR },
 { {"分色", "Eight colours"}, {"八种颜色，各自调饱和、色相。", "Saturation and hue of eight colours, one by one."}, {0, 0}, {0}, txt_mixer, 0, 0, 1, .part = P_SENSOR },
 { {"全局颗粒", "Global grain"}, {"所有胶片用同一种颗粒。全部关闭，连拍写卡更快。", "One grain for all films. All off keeps bursts fast."}, {GRAIN_ALL_ZH, GRAIN_ALL_EN}, {&gate_grain_all, 0, 4, 0, 0, grain_all_changed}, .part = P_SENSOR },
 { {"柔光", "Soft light"}, {"像加了黑柔滤镜，灯光晕开。只写进 JPEG，取景里看不到。和颗粒只能选一样。", "Like a mist filter: lights bloom. In the JPEG only, not in the live view. Takes the place of grain."}, {SOFT_ZH, SOFT_EN}, {&gate_soft, 0, 5, 0, 0, 0}, .part = P_GLASS },
};
static const gate_row ROW_SHOOT[] = {
 { {"创意拍法", "Creative shots"}, {"八种长曝光的拍法：效果图、每一步、要拨的参数。按一下，胶片和数值就设好。", "Eight long exposures: what comes out, the steps, the settings. One key sets the film and its values."}, {0, 0}, {0}, gate_recipe_text, 0, 0, 2, .part = P_MODE },
 { {"实时减光", "LiveND"}, {"在实时视图合成里连拍再平均，像加了减光镜。ND 后面的数字是张数，拍满自动停。用 M 档，上三脚架。Beta。", "Averages the frames of Live View Composite, like an ND filter. ND4 takes 4 and stops by itself. M mode, on a tripod. Beta."}, {ND_ZH, ND_EN}, {&livend_mode, 0, 6, 0, 0, livend_changed}, .part = P_GLASS },
 { {"副厂镜头电子前帘", "EFC for other lenses"}, {"让副厂电子镜头也能用电子前帘快门，最快 1/500 秒。", "Electronic front curtain with lenses of other makers, up to 1/500 s."}, ON_OFF, {&efc_unlock, 0, 1, 0, 0, efc_changed}, .part = P_MOUNT },
 { {"快门声", "Shutter sound"}, {"换掉电子快门的声音，选原厂就还原。声音放在卡里的 SHUTTER.SND。", "For the electronic shutter. The sounds are in SHUTTER.SND on the card."}, {SHOW_ZH, SHOW_EN}, {&gate_shutter, 0, 8, 0, 0, shutter_changed}, txt_shutter, .part = P_SHUTTER },
 { {"构图框", "Frame guide"}, {"取景时画出框线，拍下来的还是整个画面。", "Frame lines in the live view. Photos and videos are not cropped."}, {FRAME_ZH, FRAME_EN}, {&cfg.guides, 0, 9, 0, 0, guide_changed}, .part = P_SCREEN },
 { {"框外压暗", "Outside the frame"}, {"构图框以外的画面调暗多少。", "How dark it gets outside the frame guide."}, {SHADE_ZH, SHADE_EN}, {&cfg.guide_dim, 0, 5, 0, 0, 0}, 0, 0, &cfg.guides, .part = P_SCREEN },
 { {"安全区", "Safe area"}, {"离画面边上留一圈，录像配字幕时用。", "A margin inside the picture, for titles in videos."}, {SAFE_ZH, SAFE_EN}, {&cfg.safe, 0, 2, 0, 0, 0}, .part = P_SCREEN },
};
static const gate_row ROW_VIDEO[] = {
 { {"录制时长", "Recording time"}, {"去掉 4K 和全高清的时长限制。取出电池就恢复。", "Removes the 10 min (4K) and 29:59 limits. Comes back when the battery is out."}, {TIME_ZH, TIME_EN}, {&cfg.rec_limit_off, 0, 1, 0, 0, g100d_rec_limit_changed}, .part = P_REC },
 { {"4:3 全高", "4:3 open gate"}, {"MP4 的 4K 24p / 25p / 30p 用上传感器的整个高度（3968×2976）。改完按一次回放或半按快门才生效。", "4K 24p / 25p / 30p in MP4 from the full height of the sensor (3968×2976). Press playback once or half-press after switching."}, {OG_ZH, OG_EN}, {&cfg.open_gate, 0, 1, 0, 0, g100d_og_changed}, .part = P_SENSOR },
 { {"同步扫描", "Synchro scan"}, {"屏幕和灯光拍出来不再闪。录像用 M 或 S 档。", "Removes bands from screens and lamps. Video in M or S."}, ON_OFF, {&edit_scan, 0, 1, 0, 0, g100d_sscan_changed}, .part = P_SHUTTER },
 { {"扫描频率", "Frequency"}, {"每格 0.1 Hz，按住左右键走得更快。", "0.1 Hz a step, faster while left or right is held."}, {0, 0}, {&edit_hz, 2400, 100000, 10, 0, g100d_sscan_hz_changed}, inf_g100d_sshz, .part = P_SHUTTER },
};
static const gate_row ROW_DISPLAY[] = {
 { {"角标", "In the corner"}, {"取景时，角上留着这支胶片。也可以只写名字，或者空着。", "What stays in the live view: the box of the film, its name, or nothing."}, {CORNER_ZH, CORNER_EN}, {&gate_corner, 0, 2, 0, 0, 0}, 0, 0, 0, 0, P_SCREEN },
 { {"电量数字", "Battery in figures"}, {"取景时，在相机的电池图标下面写上 100%、75%、50%、20% 或 5%。", "Under the camera's battery sign in the live view: 100%, 75%, 50%, 20% or 5%."}, {SHOW_ZH, SHOW_EN}, {&gate_batt, 0, 1, 0, 0, 0}, .part = P_SCREEN },
 { {"打开 Gate", "Open Gate"}, {"选入口键（MENU/DISP/Fn1-Fn4），另一种按法保留给原厂。", "Entry key (MENU/DISP/Fn1-Fn4); the other press stays stock."}, {OPEN_ZH, OPEN_EN}, {&cfg.open_combo, 0, 5, 0, 0, 0}, .part = P_KEY },
 { {"触发方式", "Trigger mode"}, {"短按只在取景时有效。MENU 总是长按。", "Short press works in live view only. MENU is always held."}, {TRIG_ZH, TRIG_EN}, {&nova_trig_mode, 0, 1, 0, 0, 0}, .part = P_KEY },
 { {"语言", "Language"}, {"只改 Gate 的文字，相机菜单不变。", "For Gate only, not for the camera's menu."}, {LANG, LANG}, {&cfg.lang, 0, 1, 0, 0, lang_changed}, .part = P_SCREEN },
 { {"主题皮肤", "Theme skin"}, {"材料、小物件、扣子、字、刻度，连相机图的画法一起换。胶片盒不变。", "Cloth, clasp, marks, letters and even the drawing of the camera change. The film boxes stay."}, {THEME_ZH, THEME_EN}, {&cfg.theme, 0, 7, 0, 0, gate_skin_changed} },
 { {"内置胶片", "Built-in films"}, {"固件自带的胶片要不要列出来。工具箱里能一组一组地选。", "The films that are part of the firmware. In Gate Toolbox they can be chosen series by series."}, {BUILTIN_ZH, BUILTIN_EN}, {&gate_builtin_preset, 0, 2, 0, 0, builtin_changed}, txt_builtin, .part = P_SCREEN },
 { {"EVF 居中", "EVF layout"}, {"取景器里界面居中。只用屏幕拍的，可以关掉。", "Centres Gate in the viewfinder. Off if you only use the screen."}, {EVF_UI_ZH, EVF_UI_EN}, {&gate_evf_ui, 0, 2, 0, 0, evf_ui_changed}, .part = P_EYE },
};
static const gate_row ROW_ABOUT[] = {
 { {"版本", "Version"}, {"从卡里读进内存。取出卡再开机，就是原厂界面。", "Loaded from the card into memory. Without the card the camera is as built."}, {0, 0}, {0}, inf_ver },
 { {"快门次数", "Shutter count"}, {"相机自己记的数。", "Counted by the camera itself."}, {0, 0}, {0}, inf_shots, .part = P_SHUTTER },
 { {"开机次数", "Power-ons"}, {"相机自己记的数。", "Counted by the camera itself."}, {0, 0}, {0}, inf_pwrs, .part = P_POWER },
 { {"设置文件", "Settings file"}, {"自动存进卡里的 NOVA.CFG。", "Kept in NOVA.CFG on the card, by itself."}, {0, 0}, {0}, inf_cfg, .part = P_CARD },
 { {"恢复默认", "Reset all"}, {"片匣、每支胶片的参数和所有设置回到最初。按两次 SET。", "Your case, the values of every film and all settings. Press SET twice."}, {0, 0}, {0}, 0, act_reset },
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
