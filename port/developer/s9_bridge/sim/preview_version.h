#pragma once
/* Application release, independent of the camera firmware version. */
#define NOVA_MAJOR 0
#define NOVA_MINOR 91
#define NOVA_PATCH 4
/* the standard edition with the film shelf is called Gate; NOVA stays in its version and in the credits */
#ifdef GATE_UI
#define NOVA_VERSION "V0.914 mod 14"
#define NOVA_NAME "Gate"
#define SHOWN_VERSION "Gate 1.2"
#define CAMERA_NAME "DC-G100D"                       /* the name plate of the menu */
#define CAMERA_FIRMWARE "1.5"
#else
#define NOVA_VERSION "V0.914 mod 14"
#define NOVA_NAME "NOVA"
#define SHOWN_VERSION NOVA_VERSION
#endif
#define NOVA_VERSION_CODE ((NOVA_MAJOR << 16) | (NOVA_MINOR << 8) | NOVA_PATCH)
