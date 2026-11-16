#ifndef BATTLE_H
#define BATTLE_H
#define COLUMNS 4
#define ROWS 5
#define CAPACITY 20
#define MAX_UNITS 40
#define LENGTH 600
#define WIDTH 80
typedef struct {
    int u, v;
} Point;
typedef struct {
    Point position, aim;
    short kind, hp, facing, cooldown, flash, stepError, shield, volleys;
} Vehicle;
typedef struct {
    unsigned char column, row, kind;
} Slot;
typedef struct {
    short hp, level, cooldown, flash;
    Point aim;
} Defense;
typedef struct {
    int race[2], credits[2], income[2], base[2], wave, fighting;
    unsigned tick;
    int noticeTime, noticeWinner, noticeTier, noticeValue;
    int slots[2], count[2];
    Slot roster[2][CAPACITY];
    Vehicle field[2][MAX_UNITS];
    Defense fort[2][2];
} Match;
typedef struct {
    char *name, *ability;
    int cost, hp, power, range, delay, pace;
} Unit;
extern Match game;
extern const Unit units[3][3];
extern const Point heading[8];
extern char *factions[3], *locales[3];
Point cell(int side, int c, int r);
Point building(int side, int tier);
int occupied(int side, int c, int r);
void newMatch(int race, int locale);
char *buy(int side, int c, int r, int kind);
char *improve(int side, int item);
int price(int side, int item);
void battle(void);
#endif
