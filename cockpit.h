#ifndef COCKPIT_H
#define COCKPIT_H
#include <sgl.h>

/* Select before clearing and installing a new screen. */
void cockpitFaction(int race);
/* Draw a faction sigil in a reserved 17 by 17 pixel margin. */
void cockpitSeal(int x, int y);
/* Install a faction keycap with its label centered in the full cap. */
void cockpitKey(int x, int y, int w, int h, const char *text);
/* Move focus brackets within the reserved outer five pixels of a row. */
void cockpitFocus(int x, int y, int w, int h);
/* Draw the selected Works study in the reserved 62 by 52 picture area. */
void worksStudy(int race, int item, int kind, int variant);
/* Two 2-pixel lanes plus separator: previous above, proposal below. */
void comparisonBar(int x, int y, int w, int a, int b, int scale, int lowerBetter);
/* Reconstruct the installed static panel or key-cap surface, or transparency. */
Uint16 uiPaper(int x, int y);
Uint16 uiInk(int role);
#endif
