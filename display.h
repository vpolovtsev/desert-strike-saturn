#ifndef DISPLAY_H
#define DISPLAY_H
#include <sgl.h>
#include "battle.h"
enum { ART_PHASE=12 };
extern int camera;
void hideHudForRebuild(void);
void art(int id);
void landscape(int site,int locale);
void backdropMotion(unsigned frame,int inField);
void present(void);
void paintUnits(void);
void arena(int column, int row, int planning, unsigned frame);
void panel(int x, int y, int w, int h, int accent);
void clearText(void);
void meter(int x, int y, int w, int value, int max, int color);
extern const Uint16 accent[3];
Point project(int u, int v, int z);
int depthAt(Point p);
void portrait(int race, int kind, int variant);
const Uint16 *acePalette(int race);
void armoryCard(int race, int kind, int variant, int view, int pose);
void routeChart(int race, int chapter);
void radar(void);
void effectsInit(void);
void effectsBefore(void);
void effectsAfter(void);
void effectsDraw(void);
void commandKeys(int engaged);
#endif
