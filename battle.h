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
    short kind, variant, hp, facing, cooldown, flash, stepError, shield, volleys;
} Vehicle;
typedef struct {
    unsigned char column, row, kind, variant;
} Slot;
typedef struct {
    short hp, level, cooldown, flash;
    Point aim;
} Defense;
typedef struct {
    int race[2], credits[2], income[2], base[2], wave, fighting;
    int mission, locale, kinds, kits, result;
    unsigned tick;
    int noticeTime, noticeWinner, noticeTier, noticeValue;
    int relayCharge, relayOwner;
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
extern const char *kitName[3][3], *kitInfo[3][3];
extern char *factions[3], *locales[3];
Point cell(int side, int c, int r);
Point building(int side, int tier);
Point relaySite(int locale);
int occupied(int side, int c, int r);
void newMatch(int race, int locale);
void operation(int race, int locale, int defender, int mission, int kinds, int kits);
int outcome(void);
int terrainAt(int locale, Point p);
int unitCost(int race, int kind, int variant);
typedef struct { short hull, shot, reach; } Ratings;
Ratings ratings(int race, int kind, int variant);
char *recruit(int side, int c, int r, int kind, int variant);
char *refit(int side, int c, int r, int kind, int variant);
char *relocate(int side, int fromC, int fromR, int toC, int toR);
char *buy(int side, int c, int r, int kind);
char *improve(int side, int item);
int price(int side, int item);
void battle(void);
#endif
