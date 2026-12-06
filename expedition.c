#include "expedition.h"
#include "tactics.h"
#include "campaign.h"
#include "display.h"
#include "cockpit.h"
#include "sound.h"
#include "typography.h"
#include "sector.h"
void musicPlay(int);
char *saveLog(void);

/* Flight desk, live command, suspension and debrief belong to the same
   short sortie. Leaving it never replaces the player's battle checkpoint. */
enum { DESK, LIVE, SUSPENDED, DEBRIEF };
static int mode, fleet, chapter, course, result;
static int lastCharge;
static int reveal;
static const char *notice;
typedef struct { const char *call, *signal, *payoff; } Dispatch;
static const Dispatch orders[3][3] = {
    {{"Blue Lantern", "Two homesteads are calling on dead air.", "Eleven lamps answer the survey ship."},
     {"The Water Train", "Walk the pump hauler to both wellheads.", "Water flows past the company meter."},
     {"Aurora Treaty", "Cut the twin toll beams above the pass.", "The settlers paint your Kite in dawn colors."}},
    {{"Names in Glass", "Two reliquaries still know the exiles' names.", "The lost names are sung at first light."},
     {"The Quiet Bell", "Guide the last bell through both shrines.", "Its true note opens the pilgrims' stores."},
     {"No Crown", "Silence the two voices of the false regent.", "The freed glassblowers forge a new halo."}},
    {{"Small Voices", "Find both broods before the reeds go quiet.", "The hatchlings return their mother's song."},
     {"Pale Ferry", "Lead the seed bearer to both feeding pools.", "The living ferry opens a nursery channel."},
     {"The Second Mouth", "Break the two teeth pinning the deep shut.", "The freed brood molts into ember armor."}}
};
static const char *const stageType[]={"RECOVERY", "CONVOY", "BREACH"};
static const char *const task[]={"Hold inside both signal rings", "Bring the courier to both docks", "Destroy both emitter stations"};
static const char *const boon[]={"Supply cache: +2 opening requisition", "Supply route: +2 income per wave", "Ace pattern: +2 hull and +1 shot"};
static const char *const skill[]={"Field repair", "Prism ward", "Brood rupture"};
static void box(int x,int y,int w,int h) { panel(x,y,w,h,accent[fleet]); }
static void text(int x,int y,int w,int role,const char *s) { uiText(x,y,w,role,UI_LEFT,s); }
static void label(int x,int y,int w,int h,int role,const char *s) { uiCaption(x,y,w,h,role,s); }
static void page(int next) { mode=next; notice=0; lastCharge=-1; clearText(); }
static void desk(void) {
    chapter=expeditionRank(fleet); if (chapter>2) chapter=2;
    page(DESK); art(7+fleet); musicPlay(0);
}
void expeditionOpen(int race) { fleet=race; desk(); }
static void launch(void) {
    tacStart(fleet,chapter); course=0; result=0;
    camera=85; paintUnits(); art(1+game.locale); musicPlay(1+fleet); page(LIVE);
}
static int sign(int n) { return (n>0)-(n<0); }
int expeditionInput(Uint16 down,Uint16 press) {
    if (mode==DESK) {
        if (press & (PER_DGT_KL|PER_DGT_KU)) { chapter=(chapter+2)%3; notice=0; }
        if (press & (PER_DGT_KR|PER_DGT_KD)) { chapter=(chapter+1)%3; notice=0; }
        if (press & PER_DGT_TB) return 1;
        if (press & (PER_DGT_ST|PER_DGT_TA)) {
            if (chapter>expeditionRank(fleet)) notice="Clear the previous expedition first";
            else launch();
        }
    } else if (mode==SUSPENDED) {
        if (press & PER_DGT_TB) desk();
        else if (press & (PER_DGT_ST|PER_DGT_TY|PER_DGT_TA)) page(LIVE);
    } else if (mode==DEBRIEF) {
        if (result>0 && notice && (press&PER_DGT_TA)) notice=saveLog();
        else if (result<0 && (press&PER_DGT_TA)) launch();
        else if (press & (PER_DGT_ST|PER_DGT_TB)) desk();
    } else {
        if (press & (PER_DGT_ST|PER_DGT_TY)) { page(SUSPENDED); return 0; }
        int u=!!(down&PER_DGT_KR)-!!(down&PER_DGT_KL), v=!!(down&PER_DGT_KD)-!!(down&PER_DGT_KU);
        int previous=tac.stage, lead=tac.lead;
        if (press&PER_DGT_TC) course=!course;
        if (u || v || (press&PER_DGT_TB)) course=0;
        if (course) {
            Point p=game.field[0][lead].position;
            u=sign(tac.site.u-p.u); v=sign(tac.site.v-p.v);
        }
        effectsBefore(); result=tacStep(u,v,!!(press&PER_DGT_TB),!!(press&PER_DGT_TA)); effectsAfter();
        if (previous!=tac.stage || lead!=tac.lead) course=0;
        if (previous!=tac.stage) playFx(SFX_CONFIRM);
        int aim=game.field[0][tac.lead].position.u;
        if (aim<85) aim=85; else if (aim>TAC_LENGTH-85) aim=TAC_LENGTH-85;
        int d=aim-camera; camera+=d>5?5:d< -5?-5:d;
        if (result) {
            page(DEBRIEF); reveal=24; musicPlay(result>0?4:5);
            if (result>0) { logExpedition(fleet,chapter); notice=saveLog(); }
        }
    }
    return 0;
}
static void catalog(void) {
    const Dispatch *op=&orders[fleet][chapter]; int rank=expeditionRank(fleet);
    box(7,4,306,28); cockpitSeal(15,9); label(44,4,173,28,UI_TITLE,"Long Signal"); label(219,6,83,24,UI_LABEL,"EXPEDITIONS");
    box(7,89,306,131);
    for (int i=0;i<3;i++) {
        int x=17+i*96;
        cockpitKey(x,96,90,15,i<rank?"Cleared":i>rank?"Locked":stageType[i]);
        if (i==chapter) cockpitFocus(x,96,90,15);
    }
    text(18,119,196,UI_TITLE,op->call); uiText(215,121,87,UI_LABEL,UI_RIGHT,stageType[chapter]);
    text(18,137,284,UI_BODY,op->signal);
    text(18,153,284,UI_BODY,task[chapter]);
    text(18,170,284,UI_VALUE,notice?notice:boon[chapter]);
    text(18,185,284,UI_HINT,"D-pad steer   A ability   B lead   C plot order");
    cockpitKey(18,199,90,16,"D-pad / Scan"); cockpitKey(115,199,90,16,"A / Deploy"); cockpitKey(212,199,90,16,"B / Return");
}
static void telemetry(void) {
    Vehicle *v=&game.field[0][tac.lead]; int stage=tac.stage;
    box(0,0,320,26); text(8,5,135,UI_TITLE,orders[fleet][chapter].call);
    text(148,6,80,UI_LABEL,stage==2?"EXTRACTION":stageType[chapter]);
    text(236,6,44,UI_LABEL,"SITE"); uiNumber(282,6,26,stage+1,UI_VALUE);
    if (lastCharge!=tac.charge) { meter(9,19,302,tac.charge,100,accent[fleet]); lastCharge=tac.charge; }
    box(0,164,320,60); portrait(fleet,v->kind,v->variant); radar();
    text(51,168,145,UI_TITLE,units[fleet][v->kind].name);
    text(193,169,19,UI_LABEL,"HP"); uiNumber(211,169,25,v->hp,UI_VALUE);
    text(51,183,121,UI_BODY,stage==2?"Reach extraction":chapter==1?"Escort to marker":chapter==2?"Break emitter":"Recover signal");
    text(173,183,66,UI_VALUE,course?"On course":"Helm free");
    text(51,196,119,UI_HINT,skill[fleet]); text(175,196,61,UI_LABEL,tac.pulse?"Charging":"Ready");
    label(6,205,308,17,UI_HINT,"D-pad helm    A ability    B lead    C order    Start pause");
}
void expeditionDraw(unsigned frame) {
    if (mode==DESK) { fleetShip(fleet,frame); catalog(); return; }
    arena(0,0,0,frame);
    if (mode!=SUSPENDED) effectsDraw();
    if (mode==LIVE) { telemetry(); return; }
    if (mode==DEBRIEF && reveal>0) { reveal--; return; }
    box(12,60,296,108); cockpitSeal(22,69);
    if (mode==SUSPENDED) {
        label(48,65,248,24,UI_TITLE,"Holding position");
        text(24,101,272,UI_BODY,"Return to the desk to abandon this run.");
        text(24,120,272,UI_HINT,"Your battle checkpoint will not change.");
        cockpitKey(26,140,128,18,"Start / Resume"); cockpitKey(164,140,128,18,"B / Abort"); return;
    }
    label(48,65,248,24,UI_TITLE,result>0?"Signal recovered":"Signal lost");
    text(24,96,272,UI_BODY,result>0?orders[fleet][chapter].payoff:chapter==1?"The courier did not reach safe harbor.":"The wing went dark before extraction.");
    text(24,112,272,UI_VALUE,result>0?(chapter==2?aceName[fleet]:boon[chapter]):"Switch lead or use your wing ability.");
    text(24,126,272,UI_HINT,notice?notice:result>0?"Wing record saved":"Reinforcements await your command.");
    cockpitKey(29,145,262,16,result<0?"A / Retry     Start / Flight desk":notice?"A / Retry save     Start / Flight desk":"Start / Flight desk");
}
