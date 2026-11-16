#ifndef BATTLE_H
#define BATTLE_H

#define COLUMNS 4
#define ROWS 5
#define CAPACITY (COLUMNS * ROWS)
#define LENGTH 204
#define WIDTH 80

typedef struct { int u, v; } Point;
typedef struct {
    Point position;
    int kind, hp, facing, cooldown, flash, stepError;
} Vehicle;
typedef struct { int column, row, kind; } Slot;

extern Vehicle field[2][CAPACITY];
extern int count[2], base[2], credits, wave, fighting;
extern const int cost[2];
extern const Point heading[8];
Point cell(int side, int column, int row);
int occupied(int side, int column, int row);
void reset(void);
char *buy(int column, int row, int kind);
void battle(void);
#endif
