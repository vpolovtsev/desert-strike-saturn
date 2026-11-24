#ifndef DISPLAY_H
#define DISPLAY_H
#include <sgl.h>
#include "battle.h"
extern int camera;
void art(int id);
void present(void);
void paintUnits(void);
void arena(int column, int row, int planning);
void panel(int x, int y, int w, int h, int accent);
void lineText(int x, int y, char *text);
void clearText(void);
void number(int x, int y, int n);
void meter(int x, int y, int w, int value, int max, int color);
extern const Uint16 accent[3];
Point project(int u, int v, int z);
int depthAt(Point p);
void portrait(int race, int kind);
void armoryCard(int race, int kind, int variant, int pose);
void radar(void);
void effectsInit(void);
void effectsBefore(void);
void effectsAfter(void);
void effectsDraw(void);
void commandKeys(int engaged);
#endif
