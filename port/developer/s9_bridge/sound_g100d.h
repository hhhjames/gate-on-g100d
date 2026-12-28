/* Another sound for the electronic shutter, see sound_g100d.c. */
#pragma once
#include "plat.h"
extern int gate_shutter;                             /* 0 = the camera's own, 1.. = a sound of SHUTTER.SND */
void g100d_sound_tick(void);                         /* now and then while nothing else happens */
const char *g100d_sound_choose(void);                /* after gate_shutter was changed; what went wrong, or 0 */
const char *g100d_sound_name(void);                  /* of the choice; 0 = the camera's own */
void g100d_sound_card(void);                         /* the card was away */
void g100d_sound_probe(u32 out[18]);                 /* the table's address, its length, 12 sizes, 4 places that refer to it */
