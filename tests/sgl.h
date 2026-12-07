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
/* VDP2 window/scroll are not part of the host VDP1 collection. */
#define win0_IN 0x03
void slScrWindowModeNbg0(int mode);
void slScrPosNbg0(int32_t x, int32_t y);
void slScrWindow0(Uint16 x0, Uint16 y0, Uint16 x1, Uint16 y1);
#endif
