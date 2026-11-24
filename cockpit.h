#ifndef COCKPIT_H
#define COCKPIT_H
#include <sgl.h>

/* Select before clearing and installing a new screen. */
void cockpitFaction(int race);
/* Draw a faction sigil in a reserved 17 by 17 pixel margin. */
void cockpitSeal(int x, int y);
/* Reconstruct the installed static panel or key-cap surface, or transparency. */
Uint16 uiPaper(int x, int y);
Uint16 uiInk(int role);
#endif
