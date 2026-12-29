/* What the Gate edition's files share: gate_main.c (panel, menu, live view line) and pages_g100d.c (the settings). */
#pragma once
#include "menu.h"
typedef struct {
    int *val, lo, hi, step;                          /* step 0: lo..hi are choices */
    const char *unit;
    void (*changed)(item *);                         /* called with 0 after a change; 0 = nothing to do */
} knob;
typedef struct {
    const char *label[2], *help[2];                  /* Chinese, English */
    const char *const *words[2];                     /* the choices */
    knob k;
    const char *(*text)(item *);                     /* shown instead of the value */
    void (*act)(item *);                             /* SET, twice */
    int *needs;                                      /* the row counts only while this is not 0 */
    u8 mixer;                                        /* SET opens the eight colours */
} gate_row;
typedef struct { const char *title[2]; const gate_row *rows; int n; } gate_tab;
enum { GATE_TABS = 5 };
extern const gate_tab gate_tabs[GATE_TABS];

enum { VIEW_FULL, VIEW_ROW, VIEW_PICTURE };          /* how much of the camera's display stays in the live view */
extern int gate_view, gate_view_key;                 /* the setting; 1 = a short DISP switches it */
extern int gate_hint;                                /* the line that tells what the keys do */
extern int gate_grain_all;                           /* global grain master switch: 0 per-film, 1 all off, 2..4 all low..high */
extern int gate_evf_ui;                              /* EVF 1024x768 layout: 0 auto, 1 off (always LCD 960x640), 2 on (always EVF) */
extern int gate_builtin_mask;                        /* 7-bit mask of built-in NOVA shelves (b0..b5 films, b6 pack LUTs; 127=all) */
