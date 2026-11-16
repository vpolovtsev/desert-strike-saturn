#include "display.h"
void musicInit(void), musicPlay(int), musicTick(void);
char *saveMatch(void);
int loadMatch(void);

enum Screen { TITLE, CHART, FIELD, COMMAND, WORKS, RESULT };
static enum Screen screen;
static int race, locale, choice, chartRow, column, row, kind, destination, shoulderFrames;
static char *message = "";
static unsigned frame;
static int follow;

static void change(enum Screen next) {
    screen = next;
    choice = 0;
    message = "";
    clearText();
}
static void enterField(void) {
    race = game.race[0];
    locale = game.race[1];
    column = 1;
    row = 2;
    kind = 0;
    camera = destination = game.fighting ? LENGTH / 2 : 85;
    follow = game.fighting;
    paintUnits();
    art(1 + locale);
    musicPlay(1 + race);
    change(FIELD);
}
static void restore(void) {
    if (loadMatch()) {
        enterField();
        message = "Checkpoint restored";
    } else
        message = "No readable checkpoint";
}
static void textRow(int x, int y, char *value, int width) {
    char str[41];
    int i = 0;
    while (i < width && value[i]) {
        str[i] = value[i];
        i++;
    }
    while (i < width)
        str[i++] = ' ';
    str[i] = 0;
    lineText(x, y, str);
}
static void cameraInput(Uint16 down, Uint16 press) {
    int left = down & PER_DGT_TL, right = down & PER_DGT_TR;
    if (left || right)
        follow = 0;
    if (follow && game.fighting) {
        int front[2] = {-1, LENGTH + 1};
        for (int side = 0; side < 2; side++)
            for (int i = 0; i < game.count[side]; i++) {
                Vehicle *v = &game.field[side][i];
                if (v->hp > 0 && (side ? v->position.u < front[side] : v->position.u > front[side]))
                    front[side] = v->position.u;
            }
        if (front[0] >= 0 || front[1] <= LENGTH) {
            destination = front[0] < 0        ? front[1]
                          : front[1] > LENGTH ? front[0]
                                              : (front[0] + front[1]) / 2;
            if (destination < 85)
                destination = 85;
            if (destination > LENGTH - 85)
                destination = LENGTH - 85;
        }
    }
    if (press & PER_DGT_TL)
        destination = camera > 322 ? 300 : 85;
    if (press & PER_DGT_TR)
        destination = camera < 278 ? 300 : LENGTH - 85;
    if (left || right) {
        if (++shoulderFrames > 14)
            destination = left ? 85 : LENGTH - 85;
    } else
        shoulderFrames = 0;
    int d = destination - camera;
    if (d > 8)
        d = 8;
    if (d < -8)
        d = -8;
    camera += d;
}
static void control(Uint16 down, Uint16 press) {
    if (screen == TITLE) {
        if (press & PER_DGT_ST) {
            change(CHART);
            art(1 + locale);
        }
    } else if (screen == CHART) {
        if (press & (PER_DGT_KU | PER_DGT_KD))
            chartRow = 1 - chartRow;
        int delta = (press & PER_DGT_KR) ? 1 : (press & PER_DGT_KL) ? 2 : 0;
        if (chartRow)
            race = (race + delta) % 3;
        else if (delta) {
            locale = (locale + delta) % 3;
            art(1 + locale);
            clearText();
        }
        if (press & PER_DGT_TC)
            restore();
        else if (press & PER_DGT_ST) {
            newMatch(race, locale);
            enterField();
        }
    } else if (screen == FIELD) {
        cameraInput(down, press);
        if ((press & PER_DGT_TY) || (game.fighting && (press & PER_DGT_ST))) {
            change(COMMAND);
            return;
        }
        if (game.fighting) {
            effectsBefore();
            battle();
            effectsAfter();
            if (!game.fighting) {
                if (game.base[0] <= 0 || game.base[1] <= 0) {
                    change(RESULT);
                    musicPlay(game.base[0] > 0 ? 4 : 5);
                } else {
                    clearText();
                    destination = 85;
                    message = "Wave complete / income received";
                }
            }
        } else {
            if (press & PER_DGT_TX) {
                change(WORKS);
                return;
            }
            if (press & PER_DGT_KL && column > 0)
                column--;
            if (press & PER_DGT_KR && column < COLUMNS - 1)
                column++;
            if (press & PER_DGT_KU && row > 0)
                row--;
            if (press & PER_DGT_KD && row < ROWS - 1)
                row++;
            if (press & (PER_DGT_KL | PER_DGT_KR | PER_DGT_KU | PER_DGT_KD))
                destination = 85;
            if (press & PER_DGT_TB) {
                kind = (kind + 1) % 3;
                message = units[race][kind].ability;
            }
            if (press & PER_DGT_TA) {
                destination = 85;
                message = buy(0, column, row, kind);
            }
            if (press & PER_DGT_ST) {
                clearText();
                follow = 1;
                game.fighting = 1;
                destination = LENGTH / 2;
                message = "";
            }
        }
    } else if (screen == WORKS || screen == COMMAND) {
        int n = screen == WORKS ? 3 : 4;
        if (press & PER_DGT_KU)
            choice = (choice + n - 1) % n;
        if (press & PER_DGT_KD)
            choice = (choice + 1) % n;
        if (press & (PER_DGT_TB | PER_DGT_TY)) {
            change(FIELD);
            return;
        }
        if (press & PER_DGT_TA) {
            if (screen == WORKS)
                message = improve(0, choice);
            else if (choice == 0)
                change(FIELD);
            else if (choice == 1)
                message = saveMatch();
            else if (choice == 2)
                restore();
            else {
                change(CHART);
                art(1 + locale);
                musicPlay(0);
            }
        }
    } else if (screen == RESULT && (press & PER_DGT_ST)) {
        change(CHART);
        art(1 + locale);
        musicPlay(0);
    }
}
static void hud(void) {
    int col = accent[race];
    panel(0, 0, 320, 28, col);
    lineText(1, 1, "HQ");
    number(3, 1, game.base[0]);
    lineText(8, 1, "WAVE");
    number(12, 1, game.wave);
    lineText(17, 1, "REQ");
    number(20, 1, game.credits[0]);
    lineText(27, 1, "ENEMY HQ");
    number(35, 1, game.base[1]);
    meter(8, 20, 42, game.base[0], 24, RGB(7, 28, 23));
    meter(231, 20, 72, game.base[1], 24, RGB(31, 9, 8));
    panel(0, 164, 320, 60, col);
    portrait(race, kind);
    radar();
    textRow(6, 21, game.fighting ? "FIELD TELEMETRY" : units[race][kind].name, 24);
    if (game.fighting) {
        textRow(6, 23, locales[locale], 24);
    } else {
        lineText(6, 23, "COST");
        number(10, 23, units[race][kind].cost);
        lineText(15, 23, "INCOME");
        number(21, 23, 6 + 2 * game.income[0]);
    }
    if (game.noticeTime && game.fighting) {
        textRow(1, 25,
                game.noticeWinner
                    ? (game.noticeTier ? "BATTERY LOST / FOE BOUNTY" : "SENTRY LOST / FOE BOUNTY")
                    : (game.noticeTier ? "BATTERY DOWN / BOUNTY" : "SENTRY DOWN / BOUNTY"),
                30);
        number(32, 25, game.noticeValue);
    } else
        textRow(1, 25,
                game.fighting ? "L/R SCAN    START/Y PAUSE"
                : *message    ? message
                              : "D-PAD PLACE   B TYPE   A RECRUIT",
                38);
    commandKeys(game.fighting);
}
static void draw(void) {
    if (screen == TITLE) {
        panel(100, 191, 120, 18, accent[0]);
        lineText(14, 25, (frame / 45) % 2 ? "           " : "PRESS START");
    } else if (screen == CHART) {
        panel(9, 8, 220, 23, accent[locale]);
        lineText(2, 2, "FRONTIER / OPERATION CHART");
        panel(8, 103, 304, 113, accent[locale]);
        textRow(2, 14, chartRow ? "  THEATER" : "> THEATER", 12);
        textRow(16, 14, locales[locale], 20);
        lineText(4, 16, "Defender");
        textRow(16, 16, factions[locale], 19);
        textRow(2, 18, chartRow ? "> COMMAND" : "  COMMAND", 12);
        textRow(16, 18, factions[race], 19);
        textRow(2, 20,
                race == 0   ? "Riders, haulers and rail rifles"
                : race == 1 ? "Shielded elites and arc weapons"
                            : "Cheap broods and corrosive swarms",
                35);
        textRow(2, 23, *message ? message : "D-pad select    C load checkpoint", 35);
        lineText(2, 25, "START  /  ENTER THEATER");
    } else if (screen == FIELD) {
        arena(column, row, !game.fighting);
        effectsDraw();
        hud();
    } else if (screen == RESULT) {
        arena(column, row, 0);
        effectsDraw();
        panel(24, 67, 272, 85, accent[race]);
        lineText(5, 10,
                 game.base[0] <= 0
                     ? (game.base[1] <= 0 ? "MUTUAL DESTRUCTION" : "COMMAND CORE LOST")
                     : "ENEMY CORE DESTROYED");
        lineText(5, 13, game.base[0] > 0 ? "VICTORY" : game.base[1] <= 0 ? "DRAW" : "DEFEAT");
        lineText(5, 17, "START / OPERATION CHART");
    } else {
        panel(14, 24, 292, 172, accent[race]);
        lineText(3, 4, screen == WORKS ? "BASE WORKS / PROCUREMENT" : "COMMAND / MATCH PAUSED");
        static char *works[] = {"Outer sentry", "Inner battery", "Requisition relay"};
        static char *commands[] = {"Resume operation", "Save checkpoint", "Load checkpoint",
                                   "Operation chart"};
        for (int i = 0; i < (screen == WORKS ? 3 : 4); i++) {
            int y = 8 + 2 * i;
            lineText(3, y, choice == i ? ">" : " ");
            lineText(5, y, screen == WORKS ? works[i] : commands[i]);
            if (screen == WORKS) {
                int level = i == 2 ? game.income[0] : game.fort[0][i].level;
                lineText(23, y, "L");
                number(24, y, level);
                if (level < 3)
                    number(31, y, price(0, i));
                else
                    lineText(31, y, "MAX");
            }
        }
        if (screen == WORKS) {
            textRow(3, 15, "", 33);
            lineText(3, 15, "REQ");
            number(7, 15, game.credits[0]);
            if (choice < 2) {
                lineText(13, 15, "HP");
                number(15, 15, game.fort[0][choice].hp);
                lineText(21, 15, "BOUNTY");
                number(28, 15, 2 * (choice + 1) + 2 * game.fort[0][choice].level);
            } else {
                textRow(13, 15, "PER WAVE", 12);
                number(28, 15, 6 + 2 * game.income[0]);
            }
        }
        textRow(3, 19, message, 34);
        lineText(3, 22, screen == WORKS ? "A UPGRADE       B RETURN" : "A SELECT        B RETURN");
    }
}
int main(void) {
    Uint16 previous = 0;
    slInitSystem(TV_320x224, 0, 1);
    slBack1ColSet((void *)0x25e7fffe, RGB(2, 3, 5));
    musicInit();
    musicPlay(0);
    art(0);
    change(TITLE);
    for (;;) {
        Uint16 down = ~Smpc_Peripheral[0].data, press = down & ~previous;
        previous = down;
        control(down, press);
        draw();
        musicTick();
        frame++;
        slSynch();
    }
}
