#include <stdio.h>
#include <string.h>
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
        int c=2,r=4,selected=0,equipped=0,shown=0;
        if (!portOpen(race,mission)) return 0;
        operation(race, theaterFor(race, mission), defenderFor(race, mission), mission,
                  rosterKinds(race), rosterKits(race));
        for (int wave = 0; wave < 48 && !outcome(); wave++) {
            if (mission==BLACK_IRIS && game.tech[0][0]<(race==2?2:1) &&
                game.credits[0]>=price(0,3)) {
                improve(0,3);
                press("X");press("DOWN");press("DOWN");press("DOWN");press("A");press("B");
            }
            for (int n = 0; n < COLUMNS * ROWS && game.slots[0] < CAPACITY; n++) {
                int col = n % COLUMNS, row = n / COLUMNS;
                if (!occupied(0, col, row)) {
                    int kind = mission == 4 ? 0 : race == 2 && mission == 2 ? n % 3 :
                        race==2 && mission==BLACK_IRIS ? 1 : (n + wave) % game.kinds;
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
            if (!wave && mission==BLACK_IRIS) {
                /* Keep a genuinely recruited boss lineup for pulse and score QA. */
                press("Y");press("DOWN");press("A");press("B");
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
    int firstStop=argc==3 && !strcmp(argv[2],"--act2") ? 5 :
                  argc==3 && !strcmp(argv[2],"--iris") ? 7 : 0;
    if ((argc!=2 && !firstStop) || argv[1][0]<'0' || argv[1][0]>'2' || argv[1][1]) {
        fprintf(stderr,"usage: qa-route.exe RACE [--act2 | --iris]; supply a real five/seven-clear pilot\n");
        return 2;
    }
    int race = argv[1][0] - '0';
    printf("[");
    wait_ms(14000); capture("title"); press("START");
    for (int i=0;i<race;i++) press("RIGHT");
    if (firstStop==5) press("X"); /* Five-clear V1 pilot is quiet: enable the guide for Act II. */
    capture("fleet"); press("START"); capture("chart");
    /* Describe a supplied pilot only; earn every new clear through input. */
    static const int target[PORTS]={0,3,1,4,2,5,6,7};
    int node=firstStop;
    logbook.cleared[race]=(1<<firstStop)-1;
    for (int stop=firstStop;stop<PORTS;stop++) {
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
        if (node==0 || node==5 || node==BLACK_IRIS) {
            snprintf(label,sizeof(label),"r%d-n%d-launch",race,node);
            step(NULL,label,420,0); press("START");wait_ms(550);
        }
        snprintf(label, sizeof(label), "r%d-n%d-deploy", race, node); capture(label);
        if (!flyMission(race,node)) { fprintf(stderr,"unwon native sortie %d/%d\n",race,node); return 1; }
        press("START");
        if (node==BLACK_IRIS) {
            step(NULL,"iris-contact",360,0);
            step(NULL,"iris-breakup",620,0);
            step(NULL,"iris-ascent",540,0);
            wait_ms(3000);
        }
        for (int i=0;i<PORTS;i++)
            if (!(logbook.cleared[race] & (1<<i)) && portOpen(race,i)) { node=i; break; }
    }
    capture("all-ports-cleared"); press("B"); capture("postgame-guidance");
    printf("\n]\n");
    return 0;
}
