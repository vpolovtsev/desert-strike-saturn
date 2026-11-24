#ifndef GEOMETRY_HOST_SGL_H
#define GEOMETRY_HOST_SGL_H
#include <stdint.h>
typedef uint16_t Uint16;
typedef struct {
    Uint16 CTRL, LINK, PMOD, COLR, SRCA, SIZE;
    int16_t XA, YA, XB, YB, XC, YC, XD, YD;
    Uint16 GRDA;
} SPRITE;
#define RGB(r,g,b) ((Uint16)(0x8000 | (r) | ((g)<<5) | ((b)<<10)))
extern uint16_t geometrySpriteVRAM[];
extern uint16_t geometryVdp2VRAM[];
#define SpriteVRAM ((unsigned char *)geometrySpriteVRAM)
#define VDP2_VRAM_A0 ((unsigned char *)geometryVdp2VRAM)
void slSetSprite(SPRITE *sprite, int depth);
#endif
