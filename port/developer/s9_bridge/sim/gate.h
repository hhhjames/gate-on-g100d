/* What the Gate edition's files share: gate_main.c (panel, menu, live view line) and pages_g100d.c (the settings). */
#pragma once
#include "menu.h"
enum { P_WHOLE, P_SENSOR, P_GLASS, P_MOUNT, P_SHUTTER, P_REC, P_MODE, P_FINDER, P_CARD, P_SCREEN, P_EYE, P_DISP, P_MENU, P_DEL, P_POWER, P_FN3, P_FN1, P_SEND, P_BACK /* all of it, from behind */, P_KEY /* the one that opens Gate */, P_N = P_KEY };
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
    u8 mixer;                                        /* SET opens 1 the eight colours, 2 the recipes */
    u8 part;                                         /* the place in the camera it works on, P_... */
} gate_row;
typedef struct { const char *title[2]; const gate_row *rows; int n; } gate_tab;
/* What differs from camera to camera. Gate's files are the same in both repositories; the DC-G100 is built with G100_MODEL.
 * LAYER_W, LAYER_H: the layer of the viewfinder; VIEW_X, VIEW_Y: how much wider and higher it is on every side than the
 * canvas of 960 x 640; CELL: the width of a cell, 32 of them in a row of the layer */
#ifdef G100_MODEL
enum { GATE_TABS = 4, TAB_SHOW = 2, TAB_ABOUT = 3, LAYER_W = 1280, LAYER_H = 960, VIEW_X = 160, VIEW_Y = 160, CELL = 40 };
#define CAMERA_COUNTS 0                              /* where it keeps its counts and the lens is not known: neither is drawn */
extern int g100_shape, g100_open_key, g100_vlog;     /* the shape of the picture; 0 = Fn1 opens Gate, 1 = Fn4; 1 = the camera's Photo Style is V-Log L */
#else
enum { GATE_TABS = 5, TAB_SHOW = 3, TAB_ABOUT = 4, LAYER_W = 1024, LAYER_H = 768, VIEW_X = 32, VIEW_Y = 64, CELL = 32 };
#define CAMERA_COUNTS 1
#endif
extern const gate_tab gate_tabs[GATE_TABS];

enum { VIEW_FULL, VIEW_ROW, VIEW_PICTURE };          /* how much of the camera's display stays in the live view */
extern int gate_view, gate_view_key;                 /* the setting; 1 = a short DISP switches it */
extern int gate_hint;                                /* kept in NOVA.CFG for the versions up to 1.1 */
extern int gate_side;                                /* the side of the camera the menu shows: 0 the front, 1 the back */
extern int gate_corner;                              /* the corner of the live view: 0 nothing, 1 the box of the film, 2 its name along the top */
extern int gate_grain_all;                           /* global grain master switch: 0 per-film, 1 all off, 2..4 all low..high */
extern int gate_soft;                                /* soft light: 0 off, 1..5 = level 0..4 of the camera's own soft filter */
extern int gate_batt;                                /* the charge in figures in the live view */
extern int gate_evf_ui;                              /* the layout in the viewfinder: 0 auto, 1 off (always LCD 960x640), 2 on (always EVF) */
extern int gate_films;                               /* which series show their built-in films: bits S_LUMIX .. S_CINE, 255 = all */
/* the work memory of the interface: while Gate is open the boxes of the films or the stuff of the menu; behind it, always
 * there, the box that stands in the corner of the live view, twice */
enum { GATE_ARENA = 106496, GATE_POOL = 118784 };
/* where that box stands, in pixels of the canvas; alt: the camera itself writes in the corner, so a little higher and further in */
#ifdef G100_MODEL                                    /* its viewfinder is much larger than the canvas: there the corner of the picture */
static inline int rest_x(int evf, int alt) { return evf ? alt ? 997 : 1045 : alt ? 856 : 892; }
static inline int rest_y(int evf, int alt) { return evf ? alt ? 587 : 656 : alt ? 504 : 556; }
#else
static inline int rest_x(int evf, int alt) { return evf ? alt ? 884 : 922 : alt ? 856 : 892; }
static inline int rest_y(int evf, int alt) { return evf ? alt ? 520 : 576 : alt ? 504 : 556; }
#endif
unsigned char *gate_pool(void);                      /* plat */
unsigned char *gate_shot_mem(void);                  /* plat: 22,528 bytes, for one picture of the recipes */
const char *gate_recipe_text(item *);                /* the recipe that is set, or how many there are */
int gd_rest_alt(void);                               /* plat: 1 = the camera itself writes where the box would stand */
const unsigned short *gate_rest(void);               /* the box, 48 x 64 pixels RGB565; 0 = there is none */
int gate_rest_make(void);                            /* make it if another film is in the camera */
