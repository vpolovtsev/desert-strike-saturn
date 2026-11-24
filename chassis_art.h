#ifndef CHASSIS_ART_H
#define CHASSIS_ART_H

/* Each VDP1 chassis uses one RGB555 palette and eight 48x40 nibble frames.
   The same bytes drive the command-deck portraits without a second atlas. */
#include "display.h"
enum { FRAME_BYTES = 48*40/2, CHASSIS_BYTES = 32+8*FRAME_BYTES, CHASSIS_VRAM = 0x40000 };
extern const Uint16 wingFrames[];
static inline int chassisIndex(int race, int kind) { return race*KINDS + kind; }
static inline const Uint16 *chassisPalette(int race, int kind) {
    return wingFrames + chassisIndex(race,kind)*(CHASSIS_BYTES/2);
}
static inline Uint16 chassisPixel(const Uint16 *clut, const unsigned char *frame, int pixel) {
    int n = frame[pixel>>1];
    return clut[(pixel & 1) ? n & 15 : n >> 4];
}
#endif
