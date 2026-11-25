#ifndef CHASSIS_ART_H
#define CHASSIS_ART_H

/* Packed records expand to uncropped 48x40 frames for CPU-side consumers. */
#include "display.h"
enum { FRAME_BYTES = 48*40/2, CHASSIS_BYTES = 32+8*FRAME_BYTES, CHASSIS_VRAM = 0x40000 };
enum { SPECIALIST_VRAM = 0x69a20, SPECIALIST_BYTES = 3*KINDS*32 };
extern const Uint32 wingFrames[];
/* Per chassis: left, top, width, height, then big-endian palette offset
   and pose stride, both in eight-byte units. */
extern const unsigned char fieldCuts[];
extern const Uint32 studioViews[];
extern const Uint16 specialistCluts[];
/* Shared by mutually exclusive asset installation and UI expansion.
   Saturn VRAM is word-written; the LZ window is always ordinary work RAM. */
extern Uint16 celScratch[(32+3*56*48/2)/2];
void unpackCel(const unsigned char *p,Uint16 *dst,int bytes);
const Uint16 *loadFieldPose(const Uint16 *record,int pose);
static inline int chassisIndex(int race, int kind) { return race*KINDS + kind; }
static inline const Uint16 *chassisPalette(int race, int kind) {
    return (const Uint16 *)((const unsigned char *)wingFrames +
                            wingFrames[chassisIndex(race,kind)]);
}
/* Packets contain either a run of zero words or literal words. */
static inline const Uint16 *unpackWords(const Uint16 *src, volatile Uint16 *dst, int words) {
    volatile Uint16 *end = dst + words;
    while (dst < end) {
        int tag = *src++, n = tag & 0x7fff;
        if (tag & 0x8000) do { *dst++ = 0; } while (--n);
        else do { *dst++ = *src++; } while (--n);
    }
    return src;
}
static inline const Uint16 *unitPalette(int race, int kind, int variant) {
    return variant ? specialistCluts + chassisIndex(race,kind)*16 : chassisPalette(race,kind);
}
static inline Uint16 chassisPixel(const Uint16 *clut, const unsigned char *frame, int pixel) {
    int n = frame[pixel>>1];
    return clut[(pixel & 1) ? n & 15 : n >> 4];
}
#endif
