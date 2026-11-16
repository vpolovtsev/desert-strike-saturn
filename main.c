#include <sgl.h>

#define LANES 3
#define SLOTS 4
#define SIDES 2
#define SHEETS 4
#define TEX_BASE 0x60000

typedef struct { int kind, hp, x, cooldown, flash; } Vehicle;
static Vehicle field[SIDES][LANES][SLOTS];
static int roster[SIDES][LANES][SLOTS], counts[SIDES][LANES];
static int base[SIDES], credits, wave, lane, kind, fighting, tick;
static char *status;
static const int armor[] = {4, 10}, cost[] = {2, 4}, reach[] = {23, 38};

static void deploy(void)
{
    int s,l,i;
    for(s=0;s<SIDES;s++) for(l=0;l<LANES;l++) for(i=0;i<counts[s][l];i++) {
        Vehicle *v=&field[s][l][i];
        v->kind=roster[s][l][i];
        v->hp=armor[v->kind];
        v->x=s ? 262+i*13 : 58-i*13;
        v->cooldown=v->flash=0;
    }
}

static void reset(void)
{
    int s,l;
    for(s=0;s<SIDES;s++) for(l=0;l<LANES;l++) {
        counts[s][l]=1;
        roster[s][l][0]=0;
    }
    base[0]=base[1]=12;
    credits=6; wave=1; lane=1; kind=fighting=tick=0;
    status="Choose a lane and reinforce.";
    deploy();
}

static void battle(void)
{
    int s,l,i,j,alive=0,damage[SIDES][LANES][SLOTS]={0};
    tick++;
    for(l=0;l<LANES;l++) for(s=0;s<SIDES;s++) for(i=0;i<counts[s][l];i++) {
        Vehicle *v=&field[s][l][i];
        int nearest=-1, distance=1000, direction=s ? -1 : 1;
        if(v->hp<=0) continue;
        alive++;
        if(v->cooldown) v->cooldown--;
        if(v->flash) v->flash--;
        for(j=0;j<counts[1-s][l];j++) {
            Vehicle *other=&field[1-s][l][j];
            int d=(other->x-v->x)*direction;
            if(other->hp>0 && d>=0 && d<distance) {distance=d; nearest=j;}
        }
        if(distance<=reach[v->kind]) {
            if(!v->cooldown) {
                damage[1-s][l][nearest]+=1+2*v->kind;
                v->cooldown=v->kind ? 28 : 15;
                v->flash=5;
            }
        } else if(v->x<=12 || v->x>=308) {
            base[1-s]-=1+v->kind;
            v->hp=0;
        } else if(!v->kind || !(tick&1)) v->x+=direction;
    }
    for(s=0;s<SIDES;s++) for(l=0;l<LANES;l++) for(i=0;i<counts[s][l];i++)
        field[s][l][i].hp-=damage[s][l][i];
    if(base[0]<=0 || base[1]<=0) { fighting=0; return; }
    if(!alive) {
        l=(wave-1)%LANES;
        if(counts[1][l]<SLOTS) {
            roster[1][l][counts[1][l]++]=(wave%2);
        }
        credits+=4; wave++; fighting=0;
        status="Income +4. Reinforce for next wave.";
        deploy();
    }
}

/* Four transparent 24x12 cross-sections per vehicle, stored in VDP1 VRAM. */
static void textures(void)
{
    volatile Uint16 *out=(volatile Uint16 *)(0x25c00000+TEX_BASE);
    int s,k,h,x,y;
    for(s=0;s<SIDES;s++) for(k=0;k<2;k++) for(h=0;h<SHEETS;h++)
        for(y=-6;y<6;y++) for(x=-12;x<12;x++) {
            int ax=x<0?-x:x, ay=y<0?-y:y;
            Uint16 c=0;
            if(h==0 && ax<9+2*k && ay<5 && ay>1)
                c=(x&2)?RGB(6,6,5):RGB(10,10,8);
            if(h==1 && ax<8+2*k && ay<5 && ax+ay<11+2*k)
                c=s?RGB(16,6,4):RGB(4,12,13);
            if(h==2 && ax<7+2*k && ay<4 && ax+ay<9+2*k)
                c=s?RGB(24,10,5):RGB(5,20,20);
            if(h==3 && ((ax<3+k && ay<3) || (x>=0 && x<8+3*k && y==0)))
                c=s?RGB(31,19,8):RGB(16,28,25);
            *out++=c;
        }
}

static void vehicle(int s,int l,int i)
{
    Vehicle *v=&field[s][l][i];
    SPRITE sprite={0};
    int h, y=70+l*41+(i&1)*6;
    if(v->hp<=0) return;
    sprite.CTRL=s?0x10:0;
    sprite.PMOD=0xa8;
    sprite.SIZE=(3<<8)|12;
    for(h=0;h<SHEETS;h++) {
        sprite.SRCA=(TEX_BASE+(((s*2+v->kind)*SHEETS+h)*24*12*2))/8;
        sprite.XA=v->x-160-12;
        sprite.YA=y-112-6-h*2;
        slSetSprite(&sprite,(420-y-h)*65536);
    }
    if(v->flash) {
        int x=sprite.XA+(s?-2:23);
        sprite.CTRL=4; sprite.PMOD=0xc0; sprite.COLR=RGB(31,28,12);
        sprite.XA=sprite.XD=x; sprite.XB=sprite.XC=x+4;
        sprite.YA=sprite.YB=y-118; sprite.YC=sprite.YD=y-116;
        slSetSprite(&sprite,(410-y)*65536);
    }
}

static void box(int x,int y,int w,int h,Uint16 color,int depth)
{
    SPRITE p={0};
    p.CTRL=4; p.PMOD=0xc0; p.COLR=color;
    p.XA=p.XD=x-160; p.XB=p.XC=p.XA+w-1;
    p.YA=p.YB=y-112; p.YC=p.YD=p.YA+h-1;
    slSetSprite(&p,depth*65536);
}

static void number(int x,int y,int n)
{
    char text[4];
    if(n<0)n=0;
    if(n>999)n=999;
    text[0]=n>=100?'0'+n/100:' ';
    text[1]=n>=10?'0'+(n/10)%10:' ';
    text[2]='0'+n%10; text[3]=0;
    slPrint(text,slLocate(x,y));
}

static void draw(void)
{
    int l,s,i;
    slPrint("DESERT STRIKE   /   SATURN",slLocate(2,1));
    slPrint("HQ     / 12     WAVE     ENEMY",slLocate(2,3));
    number(4,3,base[0]); number(22,3,wave); number(33,3,base[1]);
    for(l=0;l<LANES;l++) {
        int y=70+l*41;
        box(0,y-14,320,31,RGB(12+l,9+l,6),480);
        for(i=0;i<15;i++) box(11+i*22,y+10,6,1,RGB(18,14,9),470);
        box(3,y-9,5,18,l==lane?RGB(19,29,23):RGB(5,14,13),450);
        box(312,y-9,5,18,RGB(22,10,5),450);
        for(s=0;s<SIDES;s++) for(i=0;i<counts[s][l];i++) vehicle(s,l,i);
    }
    slPrint("SUPPLY     ",slLocate(2,22)); number(8,22,credits);
    slPrint(kind?"HEAVY  4 CR":"SCOUT  2 CR",slLocate(16,22));
    slPrint("                                    ",slLocate(2,24));
    if(base[0]<=0 || base[1]<=0)
        slPrint(base[0]<=0?(base[1]<=0?"DRAW  /  START TO REPLAY":"DEFEAT  /  START TO REPLAY"):"VICTORY  /  START TO REPLAY",slLocate(2,24));
    else slPrint(fighting?"Wave deployed.":status,slLocate(2,24));
    slPrint("D-pad:lane/type  A:buy  Start:deploy",slLocate(2,26));
}

int main(void)
{
    Uint16 previous=0;
    slInitSystem(TV_320x224,0,1);
    slBack1ColSet((void *)0x25e7fffe,RGB(6,6,5));
    textures(); reset();
    for(;;) {
        Uint16 down=~Smpc_Peripheral[0].data, press=down & ~previous;
        previous=down;
        if(base[0]<=0 || base[1]<=0) {
            if(press & PER_DGT_ST) reset();
        } else if(fighting) battle();
        else {
            if(press & PER_DGT_KU) lane=(lane+2)%LANES;
            if(press & PER_DGT_KD) lane=(lane+1)%LANES;
            if(press & (PER_DGT_KR|PER_DGT_KL)) kind=1-kind;
            if(press & PER_DGT_TA) {
                if(counts[0][lane]>=SLOTS) status="Lane full.";
                else if(credits<cost[kind]) status="Insufficient supply.";
                else {
                    credits-=cost[kind];
                    roster[0][lane][counts[0][lane]++]=kind;
                    status="Added to every future wave.";
                    deploy();
                }
            }
            if(press & PER_DGT_ST) { fighting=1; tick=0; }
        }
        draw(); slSynch();
    }
}
