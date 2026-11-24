#ifndef ATMOSPHERE_H
#define ATMOSPHERE_H

enum { SKY_BASE=0x5ef00, SKY_COUNT=8, SKY_BYTES=32+64*32/2 };
void atmosphere(int artId, unsigned frame, int camera, int activeField);

#endif
