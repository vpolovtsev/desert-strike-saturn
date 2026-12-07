#ifndef EXPEDITION_H
#define EXPEDITION_H
#include <sgl.h>
void expeditionOpen(int fleet,unsigned berthEpoch);
int expeditionInput(Uint16 down, Uint16 press);
void expeditionDraw(unsigned frame);
#endif
