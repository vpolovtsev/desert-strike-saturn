#ifndef PHASE_FIELD_H
#define PHASE_FIELD_H

/* NBG1 512x256, 8-bit pixels packed left-to-right in native words.
 * Writes the visible 320x224 rectangle; the remainder is untouched. */
void phaseMap(int race, volatile unsigned short *bitmap);
/* Writes all 256 native RGB555 entries for a flight tick. */
void phaseColors(int race, unsigned tick, volatile unsigned short *palette);

#endif
