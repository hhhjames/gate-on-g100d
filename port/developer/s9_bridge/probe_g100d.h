#pragma once
/* probe_g100d.h - Pure read-only real-camera diagnostic probe for DC-G100D V1.5.
 *
 * Completely dormant unless A:\PROBE.REQ (strict 8.3) exists on the SD card.
 * Never writes camera registers or firmware tables; writes A:\PROBE.TXT only when
 * nova_fs_ok() && !p_recording(), using existing nova_scratch (0 static BSS).
 */
#include "plat.h"

/* Called from nova_task idle loop when ready && nova_fs_ok() && !p_recording().
 * Returns 1 when A:\PROBE.TXT was written, 0 otherwise. */
int g100d_probe_poll(u32 now_ms, u32 hook_mask, int (*oem_alloc_probe)(u32, u32 *, u32 *));
