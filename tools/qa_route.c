#include <stdio.h>
#include "../battle.h"
#include "../campaign.h"

static int first = 1;
static void step(const char *key, const char *capture, int wait, int hold) {
    if (!first) putchar(',');
    first = 0;
    printf("\n  {");
    int field = 0;
    if (wait) { printf("\"wait_ms\":%d", wait); field = 1; }
    if (key) { printf("%s\"key\":\"%s\"", field ? "," : "", key); field = 1; }
    if (hold) { printf("%s\"hold_ms\":%d", field ? "," : "", hold); field = 1; }
    if (capture) printf("%s\"capture\":\"%s\"", field ? "," : "", capture);
    printf("}");
}
static void press(const char *key) { step(key, NULL, 0, 0); }
static void capture(const char *name) { step(NULL, name, 0, 0); }
static void wait_ms(int ms) { step(NULL, NULL, ms, 0); }
static void fast(int ms) { step("FAST", NULL, 0, ms); }
static void gridMove(int *col, int *row, int c, int r) {
    while (*col < c) { press("RIGHT"); ++*col; }
    while (*col > c) { press("LEFT"); --*col; }
    while (*row < r) { press("DOWN"); ++*row; }
    while (*row > r) { press("UP"); --*row; }
}
static int recruitInput(int kind, int variant, int col, int row) {
    int before = game.credits[0];
    recruit(0, col, row, kind, variant);
    return game.credits[0] < before;
}
static int flyMission(int race,int mission) {
        int c=1,r=2,selected=0,equipped=0,shown=0;
        if (!portOpen(race,mission)) return 0;
        operation(race, theaterFor(race, mission), defenderFor(race, mission), mission,
                  rosterKinds(race), rosterKits(race));
        for (int wave = 0; wave < 48 && !outcome(); wave++) {
            for (int n = 0; n < CAPACITY; n++) {
                int col = n % COLUMNS, row = n / COLUMNS;
                if (!occupied(0, col, row)) {
                    int kind = mission == 4 ? 0 : race == 2 && mission == 2 ? n % 3 : (n + wave) % game.kinds;
                    int variant = mission != 4 && !(race == 2 && mission == 2) &&
                                  (game.kits & (1 << kind)) && (n & 1);
                    if (recruitInput(kind, variant, col, row)) {
                        /* UI selection persists between hires and waves. */
                        gridMove(&c, &r, col, row);
                        while (selected != kind) {
                            press("B"); selected=(selected+1)%game.kinds; equipped=0;
                        }
                        if (variant != equipped) {
                            press("C"); press("UP"); equipped=variant;
                            if (variant && !shown) {
                                char label[48];
                                snprintf(label,sizeof(label),"r%d-n%d-specialist",race,mission);
                                capture(label); shown=1;
                            }
                            press("A");
                        }
                        press("A");
                    }
                }
            }
            press("START");
            if (!wave) {
                char label[48]; snprintf(label,sizeof(label),"r%d-n%d-field",race,mission);
                step(NULL,label,3600,0);
            }
            int ticks = 0;
            game.fighting = 1;
            while (game.fighting && ticks < 8000) { battle(); ++ticks; }
            if (game.fighting) return 0;
            char name[48];
            snprintf(name, sizeof(name), "r%d-n%d-w%d", race, mission, wave + 1);
            /* Native ticks bound the needed run time; slack accounts for
               missing vblanks on the debug host under dense sprite loads. */
            fast(4000 + ticks*1000/100);
            capture(name);
        }
        if (outcome() != 1) return 0;
        logVictory(race, mission);
        return 1;
}
int main(int argc, char **argv) {
    if (argc != 2 || argv[1][0] < '0' || argv[1][0] > '2' || argv[1][1]) {
        fprintf(stderr, "usage: qa-route.exe RACE (0, 1, or 2)\n");
        return 2;
    }
    int race = argv[1][0] - '0';
    printf("[");
    wait_ms(14000); capture("title"); press("START");
    for (int i=0;i<race;i++) press("RIGHT");
    capture("fleet"); press("START"); capture("chart");
    int node = 0;
    for (int stop = 0; stop < PORTS; stop++) {
        int target[] = {0, 3, 1, 4, 2};
        while (node != target[stop]) {
            int right = (target[stop] - node + PORTS) % PORTS;
            int left = (node - target[stop] + PORTS) % PORTS;
            press(right <= left ? "RIGHT" : "LEFT");
            node = (node + (right <= left ? 1 : PORTS - 1)) % PORTS;
        }
        press("A"); wait_ms(3600);
        char label[48];
        snprintf(label, sizeof(label), "r%d-n%d-brief", race, node); capture(label);
        press("A");
        snprintf(label, sizeof(label), "r%d-n%d-deploy", race, node); capture(label);
        if (!flyMission(race,node)) { fprintf(stderr,"unwon native sortie %d/%d\n",race,node); return 1; }
        press("START");
        for (int i=0;i<PORTS;i++)
            if (!(logbook.cleared[race] & (1<<i)) && portOpen(race,i)) { node=i; break; }
    }
    capture("all-ports-cleared"); press("B"); capture("postgame-guidance");
    printf("\n]\n");
    return 0;
}
