#include "display.h"
#include "sector.h"
#include "sound.h"
void musicInit(void), musicPlay(int), musicTick(void);
char *saveMatch(void);
int loadMatch(void);
char *saveLog(void);
void loadLog(void);

enum Screen { TITLE, FLEET, CHART, FLIGHT, BRIEF, CINEMA, FIELD, LOADOUT, COMMAND, WORKS, RESULT };
static enum Screen screen;
static int race, locale, choice, skirmish, column, row, kind, destination, shoulderFrames;
static int node, dock, travel, variant, moving = -1, dirtyLog;
static int manual, reel, reelPreview;
static int previousKind, previousVariant;
static const char *message = "";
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
    locale = game.locale;
    skirmish = game.mission < 0;
    if (!skirmish) dock = node = game.mission;
    column = 1;
    row = 2;
    kind = 0;
    moving = -1;
    variant = 0;
    camera = destination = game.fighting ? LENGTH / 2 : 85;
    follow = game.fighting;
    paintUnits();
    art(1 + locale);
    musicPlay(game.mission==BLACK_IRIS ? 6 : 1+race);
    change(FIELD);
}
static void restore(void) {
    if (loadMatch()) {
        enterField();
        message = "Checkpoint restored";
    } else
        message = "No readable checkpoint";
}
static void textRow(int x, int y, const char *value, int width) {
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
static void fleet(void) {
    change(FLEET);
    art(4);
    musicPlay(0);
}
static void chart(int selectNext) {
    change(CHART);
    art(4);
    musicPlay(0);
    if (selectNext) {
        node = dock < PORTS ? dock : 0;
        for (int i = 0; i < PORTS; i++)
            if (!(logbook.cleared[race] & (1 << i)) && portOpen(race, i)) { node = i; break; }
    }
}
static void writeLog(void) {
    char *err = saveLog();
    dirtyLog = err != 0;
    message = err ? err : "Pilot log saved";
}
static void toggleGuide(void) {
    logbook.quiet ^= 1 << race;
    writeLog();
    if (!dirtyLog) message = ""; /* Show the new channel state, not a generic save toast. */
}
static void briefing(void) {
    dock = node;
    manual = 0;
    change(BRIEF);
    art(1 + theaterFor(race,node));
}
static void startReel(int scene, int preview) {
    reel=scene; reelPreview=preview; travel=0;
    change(CINEMA);
    art(5+scene);
    playFx(scene ? SFX_CONFIRM : SFX_JUMP);
}
static void deployOperation(void) {
    operation(race, theaterFor(race,node), defenderFor(race,node), node,
              rosterKinds(race), rosterKits(race));
    enterField();
}
static void selectKind(int delta) {
    kind = (kind + delta + game.kinds) % game.kinds;
    variant = 0;
    message = screen==LOADOUT ? "" : units[race][kind].ability;
}
static void control(Uint16 down, Uint16 press) {
    if ((press & (PER_DGT_KL|PER_DGT_KR|PER_DGT_KU|PER_DGT_KD)) &&
        (screen != FIELD || !game.fighting)) playFx(SFX_NAV);
    if (press & PER_DGT_ST) playFx(SFX_CONFIRM);
    if (screen == TITLE) {
        if (press & PER_DGT_ST) fleet();
    } else if (screen == FLEET) {
        if (press & (PER_DGT_KU | PER_DGT_KD)) skirmish = !skirmish;
        if (press & (PER_DGT_KL | PER_DGT_KR)) {
            race = (race + ((press & PER_DGT_KR) ? 1 : 2)) % 3;
            clearText();
            message = "";
        }
        if (skirmish && (press & (PER_DGT_TL | PER_DGT_TR)))
            locale = (locale + ((press & PER_DGT_TR) ? 1 : 2)) % 3;
        if (press & PER_DGT_TC) restore();
        else if (press & PER_DGT_TZ) startReel(0,1);
        else if (press & PER_DGT_TX) toggleGuide();
        else if (press & (PER_DGT_TA | PER_DGT_ST)) {
            if (skirmish) { newMatch(race, locale); enterField(); }
            else { dock = logbook.lastPort[race]; chart(1); }
        }
    } else if (screen == CHART) {
        if (press & PER_DGT_KR) node = (node + 1) % PORTS;
        if (press & PER_DGT_KL) node = (node + PORTS - 1) % PORTS;
        if (press & (PER_DGT_KD | PER_DGT_KU))
            node = branchPort(node);
        if (press) message = "";
        if (press & PER_DGT_TB) fleet();
        else if (press & PER_DGT_TX) toggleGuide();
        else if (press & (PER_DGT_TA | PER_DGT_ST)) {
            if (!portOpen(race, node)) message = "Signal locked / finish prior chapter";
            else if (dock == node) briefing();
            else { travel = 0; playFx(SFX_JUMP); change(FLIGHT); }
        }
    } else if (screen == FLIGHT) {
        if (++travel >= FLIGHT_FRAMES || (press & PER_DGT_ST)) briefing();
    } else if (screen == BRIEF) {
        if (press & PER_DGT_TB) chart(0);
        else if (press & PER_DGT_TX) { toggleGuide(); manual = 0; clearText(); }
        else if (guidance(race) && (press & PER_DGT_TC)) { manual = !manual; clearText(); }
        else if (press & (PER_DGT_TA | PER_DGT_ST)) {
            if (node==0 || node==5 || node==BLACK_IRIS) startReel(0,0);
            else deployOperation();
        }
    } else if (screen == CINEMA) {
        if (++travel>=CINE_FRAMES || (press & PER_DGT_ST)) {
            if (reelPreview) {
                if (!reel && (logbook.cleared[race] & (1<<BLACK_IRIS))) startReel(1,1);
                else fleet();
            } else if (reel) chart(1);
            else deployOperation();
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
                int result = outcome();
                if (result) {
                    change(RESULT);
                    musicPlay(result == 1 ? 4 : 5);
                    if (!skirmish && result == 1) {
                        logVictory(race, node);
                        writeLog();
                    }
                } else {
                    clearText();
                    destination = 85;
                    message = "Wave complete / income received";
                }
            }
        } else {
            if (press & PER_DGT_TC) {
                previousKind = kind;
                previousVariant = variant;
                change(LOADOUT);
                return;
            }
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
            if (press & PER_DGT_TB) selectKind(1);
            if (press & PER_DGT_TZ) {
                if (moving >= 0) {
                    message = relocate(0, moving % COLUMNS, moving / COLUMNS, column, row);
                    moving = -1;
                } else if (occupied(0,column,row)) {
                    moving = row*COLUMNS + column;
                    message = "Unit held / D-pad then Z to swap";
                } else message = "Select an occupied cell to move";
            } else if (press & PER_DGT_TA) {
                destination = 85;
                moving = -1;
                int before = game.credits[0];
                message = recruit(0, column, row, kind, variant);
                if (game.credits[0] < before) playFx(SFX_BUY);
            }
            if (press & PER_DGT_ST) {
                moving = -1;
                clearText();
                follow = 1;
                game.fighting = 1;
                destination = LENGTH / 2;
                message = "";
            }
        }
    } else if (screen == LOADOUT) {
        if (press & PER_DGT_KL) selectKind(-1);
        if (press & PER_DGT_KR) selectKind(1);
        if (press & (PER_DGT_KU | PER_DGT_KD)) {
            if (game.kits & (1 << kind)) { variant = !variant; message = ""; }
            else message = "Contract required for this kit";
        }
        if (press & PER_DGT_TX) {
            int before = game.credits[0];
            message = refit(0,column,row,kind,variant);
            if (game.credits[0] < before) playFx(SFX_BUY);
        }
        if (press & (PER_DGT_TA | PER_DGT_TB | PER_DGT_TC)) {
            if (!(press & PER_DGT_TA)) {
                kind = previousKind;
                variant = previousVariant;
            }
            change(FIELD);
            message = variant ? kitInfo[race][kind] : units[race][kind].ability;
        }
    } else if (screen == WORKS || screen == COMMAND) {
        int n = screen == WORKS ? 5 : 4;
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
                if (skirmish) fleet(); else chart(0);
            }
        }
    } else if (screen == RESULT) {
        if (dirtyLog && (press & PER_DGT_TA)) writeLog();
        if (press & PER_DGT_ST) {
            if (skirmish) fleet();
            else if (node==BLACK_IRIS && outcome()==1 && !dirtyLog) startReel(1,0);
            else chart(outcome() == 1);
        }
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
    meter(231, 20, 72, game.base[1], game.mission==BLACK_IRIS ? 48 : 24, RGB(31, 9, 8));
    panel(0, 164, 320, 60, col);
    portrait(race, kind);
    radar();
    textRow(6, 21, game.fighting ? "FIELD TELEMETRY" :
            variant ? kitName[race][kind] : units[race][kind].name, 24);
    if (game.fighting) {
        textRow(6, 23, game.mission==BLACK_IRIS && game.tick%PULSE_PERIOD>=PULSE_PERIOD-PULSE_WARNING ?
                "DANGER / PULSE ARMED" : game.relayOwner==0 ? "RELAY / ALLY +2" :
                game.relayOwner==1 ? "RELAY / FOE +2" : game.relayCharge ? "RELAY / LINKING" :
                skirmish && game.wave>=12 ? "OVERTIME / CORE DRAIN" : "RELAY / UNCLAIMED",24);
    } else {
        lineText(6, 23, "COST");
        number(10, 23, unitCost(race,kind,variant));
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
    } else if (game.fighting && (game.mission==5 || game.mission==6)) {
        textRow(1,25,game.mission==5 ? "UPLINK SEALS       / 2" : "SIEGE HITS         / 3  BY WAVE 5",38);
        number(16,25,game.seals[0]);
    } else
        textRow(1, 25,
                game.fighting ? (skirmish ? "L/R scan    Start/Y pause" : objective[node])
                : *message    ? message
                              : "D-pad place   C loadout   Z move/swap",
                38);
    commandKeys(game.fighting);
}
static void draw(void) {
    if (screen == TITLE) {
        panel(46,197,228,20,accent[0]);
        lineText(7,25,"BLACK IRIS  /  PRESS START");
    } else if (screen == FLEET) {
        int col = accent[race];
        fleetShip(race,frame);
        panel(8,6,304,22,col);
        lineText(2,1,"BLACK IRIS / FLEET REGISTRY");
        panel(8,134,304,84,col);
        textRow(2,17,skirmish ? "FREE SKIRMISH" : campaignName[race],23);
        textRow(26,17,skirmish ? "L/R WORLD" : "CAMPAIGN",11);
        textRow(2,19,factions[race],17);
        textRow(19,19,skirmish ? locales[locale] : fleetName[race],19);
        textRow(2,21,"Left/right fleet   Up/down mode",35);
        textRow(2,23,*message ? message : guidance(race) ?
                "X guidance on     C load checkpoint" : "X guidance off    C load checkpoint",36);
        textRow(2,25,skirmish ? "Start deploy / shoulders theater" : "Start chart       Z flight theatre",36);
    } else if (screen == CHART || screen == FLIGHT) {
        int flying = screen == FLIGHT;
        plotRoute(race,dock,node,flying ? travel : -1,frame);
        panel(8,6,304,21,accent[race]);
        textRow(2,1,campaignName[race],24);
        lineText(27,1,flying ? "IN TRANSIT" : "STAR CHART");
        panel(8,150,304,68,accent[race]);
        textRow(2,19,dispatches[race][node].call,21);
        textRow(23,19,logbook.cleared[race] & (1<<node) ? "CLEARED" :
                !portOpen(race,node) ? "LOCKED" : sideContract(node) ? "CONTRACT" : "STORY",14);
        textRow(2,21,flying ? fleetName[race] : objective[node],37);
        textRow(2,23,*message ? message : flying ? "Engines lit / vector confirmed" : reward[node],36);
        textRow(2,25,flying ? "Start / skip approach" : "D-pad scan   A fly   B fleet",35);
    } else if (screen == BRIEF) {
        int t=theaterFor(race,node);
        if (manual) {
            panel(4,10,312,203,accent[race]);
            lineText(1,2,"FIELD MANUAL / SIGNAL CHANNEL");
            lineText(1,5,"D-pad picks a cell. A hires a unit.");
            lineText(1,7,"B changes chassis. Z moves or swaps.");
            lineText(1,9,"Start sends the formation to battle.");
            lineText(1,12,"Units redeploy free after each wave.");
            lineText(1,14,"X buys base works and fleet upgrades.");
            lineText(1,16,"C opens the armory for kits and refit.");
            lineText(1,19,"Hold the midfield relay alone for +2.");
            lineText(1,21,terrainNote[t]);
            lineText(1,24,"C briefing     A deploy     X mute");
        } else {
            panel(8,6,304,32,accent[race]);
            lineText(2,1,dispatches[race][node].call);
            lineText(2,3,locales[t]);
            panel(4,94,312,124,accent[race]);
            lineText(1,12,objective[node]);
            lineText(1,14,terrainNote[t]);
            lineText(1,16,captain[race]);
            lineText(1,18,dispatches[race][node].dispatch);
            textRow(1,20,guidance(race) ? dispatches[race][node].reply : " ",38);
            textRow(1,23,*message ? message : guidance(race) ?
                    "X mute guidance     C field manual" : "X enable guidance",38);
            lineText(1,25,"A deploy       B return to orbit");
        }
    } else if (screen == CINEMA) {
        cinematic(race,reel,(unsigned)travel);
        panel(0,0,320,22,accent[race]); panel(0,187,320,37,accent[race]);
        lineText(1,1,reel ? "BLACK IRIS / EXTRACTION" : "FLIGHT DECK / LAUNCH CONTROL");
        textRow(1,24,fleetName[race],20);
        lineText(24,24,"START SKIP");
        textRow(1,26,reel ? (travel<65 ? "Iris fracture / hold your heading" : "Clear of debris / signal restored")
                   : (travel<76 ? "Rails live / departure authorized" : "Free flight / orbital insertion"),38);
    } else if (screen == LOADOUT) {
        static const char *const counters[3][KINDS] = {
            {"Burst downs light scouts and broods", "Plate blunts repeated light volleys", "Range punishes slow siege lines",
             "Pair with a plated frontline", "Screen the Ram to build siege power"},
            {"Shield absorbs the opening barrage", "Arcs punish a packed formation", "Charged volleys crack plated units",
             "Keep close to the opening shield wall", "Bring against shields and plating"},
            {"Two bodies overwhelm single shots", "Recovery outlasts light skirmishers", "Splash trades up against a cluster",
             "Keep wounded brood near the Moth", "Every third strike breaks the line"}};
        panel(5,3,310,31,accent[race]);
        textRow(1,1,units[race][kind].name,20);
        textRow(21,1,variant ? kitName[race][kind] : "STANDARD PATTERN",17);
        lineText(1,3,"ARMORY  /  HIRE");
        number(16,3,unitCost(race,kind,variant));
        lineText(22,3,"TREASURY");
        number(33,3,game.credits[0]);
        panel(5,36,115,87,accent[race]);
        panel(124,36,191,87,accent[race]);
        armoryCard(race,kind,variant,(frame>>3)&7);
        panel(5,125,310,94,accent[race]);
        textRow(1,16,variant ? kitInfo[race][kind] : units[race][kind].ability,38);
        textRow(1,18,counters[race][kind],38);
        textRow(1,20,*message ? message : "Refit: price difference +2 / min 2",38);
        textRow(1,22,(game.kits & (1<<kind)) ? "Up/down / switch standard or kit" :
                kind>=3 ? "Locked kit / clear gauntlet contract" :
                kind==2 ? "Locked kit / clear second contract" : "Locked kit / clear first contract",38);
        lineText(1,24,"X refit cell   A equip   B return");
        lineText(1,26,"Left/right browse   Cycle in ticks");
    } else if (screen == FIELD) {
        arena(column, row, !game.fighting);
        effectsDraw();
        hud();
    } else if (screen == RESULT) {
        arena(column, row, 0);
        effectsDraw();
        int win = outcome() == 1;
        panel(4,56,312,116,accent[race]);
        lineText(1,8,win ? "OPERATION COMPLETE" : outcome()==2 ? "MUTUAL DESTRUCTION" : "OPERATION LOST");
        textRow(1,11,skirmish ? locales[locale] : dispatches[race][node].call,38);
        textRow(1,13,win && !skirmish ? dispatches[race][node].debrief :
                outcome()==2 ? "Neither side controls the field." :
                win ? "Enemy command core destroyed." : "Regroup and revise your formation.",38);
        textRow(1,15,win && !skirmish ? reward[node] : "",38);
        textRow(1,17,*message ? message : "",38);
        lineText(1,19,dirtyLog ? "A retry save    Start return" : "Start / return to orbit");
    } else {
        panel(14, 24, 292, 172, accent[race]);
        lineText(3, 4, screen == WORKS ? "BASE WORKS / PROCUREMENT" : "COMMAND / MATCH PAUSED");
        static char *works[] = {"Outer sentry", "Inner battery", "Requisition relay", "Hull mesh", "Fire control"};
        static char *commands[] = {"Resume operation", "Save checkpoint", "Load checkpoint",
                                   "Return to orbit"};
        for (int i = 0; i < (screen == WORKS ? 5 : 4); i++) {
            int y = 6 + 2 * i;
            lineText(3, y, choice == i ? ">" : " ");
            lineText(5, y, screen == WORKS ? works[i] : commands[i]);
            if (screen == WORKS) {
                int level = i < 2 ? game.fort[0][i].level : i == 2 ? game.income[0] : game.tech[0][i-3];
                lineText(23, y, "L");
                number(24, y, level);
                if (level < (i<3 ? 3 : 2))
                    number(31, y, price(0, i));
                else
                    lineText(31, y, "MAX");
            }
        }
        if (screen == WORKS) {
            lineText(3, 17, "REQ");
            number(7, 17, game.credits[0]);
            if (choice < 2) {
                textRow(13,17,"HP ",3);
                number(16,17,game.fort[0][choice].hp);
                textRow(19,17," BOUNTY",9);
                number(28,17,2*(choice+1)+2*game.fort[0][choice].level);
                textRow(31,17," ",3);
            } else if (choice==2) {
                textRow(13,17,"PER WAVE",15);
                number(28,17,6+2*game.income[0]); textRow(31,17," ",3);
            } else {
                textRow(13,17,choice==3 ? "+2 HULL PER RANK" : "-2 TICKS PER VOLLEY",21);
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
    loadLog();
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
        present();
    }
}
