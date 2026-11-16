#include <sgl.h>
#include "battle.h"

#define LAYERS 6
#define TEX_BASE 0x60000
#define TILE_BYTES (24*14*2)
typedef char TexturesFit[(TEX_BASE+2*2*8*LAYERS*TILE_BYTES<=0x80000)?1:-1];

static int column,row,kind;
static char *message;

static Point project(int u,int v,int height)
{
    Point p={160+u-LENGTH/2-v+WIDTH/2,108+(u+v-(LENGTH+WIDTH)/2)/2-height};
    return p;
}

static void quad(Point a,Point b,Point c,Point d,Uint16 color,int depth)
{
    SPRITE p={0};
    p.CTRL=4; p.PMOD=0xc0; p.COLR=color;
    p.XA=a.u-160; p.YA=a.v-112;
    p.XB=b.u-160; p.YB=b.v-112;
    p.XC=c.u-160; p.YC=c.v-112;
    p.XD=d.u-160; p.YD=d.v-112;
    slSetSprite(&p,depth*65536);
}

static void tile(int u,int v,int w,int d,int z,Uint16 color,int depth)
{
    quad(project(u,v,z),project(u+w,v,z),project(u+w,v+d,z),
         project(u,v+d,z),color,depth);
}

static void slab(int u,int v,int w,int d,int h,int z,
                 Uint16 top,Uint16 left,Uint16 right,int depth)
{
    Point a=project(u+w,v,z+h), b=project(u+w,v+d,z+h), c=project(u,v+d,z+h);
    quad(a,b,project(u+w,v+d,z),project(u+w,v,z),right,depth);
    quad(b,c,project(u,v+d,z),project(u+w,v+d,z),left,depth);
    tile(u,v,w,d,z+h,top,depth-1);
}

static int absolute(int n) { return n<0?-n:n; }

/* Invert the isometric projection at each texel, then sample the
   cross-section along the vehicle's forward and sideways axes. */
static Uint16 slice(int side,int kindId,int angle,int layer,int x,int y)
{
    Point axis=heading[angle];
    int u=x+2*y,v=2*y-x;
    int along=(u*axis.u+v*axis.v)/16, across=(v*axis.u-u*axis.v)/16;
    int a=absolute(along), b=absolute(across);
    Uint16 dark=side?RGB(15,6,4):RGB(3,11,13);
    Uint16 paint=side?RGB(25,11,5):RGB(5,20,20);
    Uint16 light=side?RGB(31,19,8):RGB(15,28,24);
    if(layer<=1 && a<=6+kindId && b>=3 && b<=4+kindId)
        return layer && ((along+8)&2)?RGB(12,12,10):RGB(5,6,6);
    if(layer==2 && a<=6+kindId && b<=4 && a+b<=9+kindId) return dark;
    if(layer==3 && a<=5+kindId && b<=3 && a+b<=7+kindId)
        return along< -2 && (along&1)?dark:paint;
    if(layer>=4 && a<=2+kindId && b<=2 && a+b<=3+kindId)
        return layer==4?dark:light;
    if(layer==5 && along>0 && along<=7+kindId && across==0) return light;
    return 0;
}

static void textures(void)
{
    volatile Uint16 *out=(volatile Uint16 *)(0x25c00000+TEX_BASE);
    for(int s=0;s<2;s++) for(int k=0;k<2;k++) for(int a=0;a<8;a++)
        for(int h=0;h<LAYERS;h++) for(int y=-7;y<7;y++) for(int x=-12;x<12;x++)
            *out++=slice(s,k,a,h,x,y);
}

static void vehicle(int side,Vehicle *v)
{
    Point pos=v->position, p=project(pos.u,pos.v,0);
    int depth=385-(pos.u+pos.v);
    int index=((side*2+v->kind)*8+v->facing)*LAYERS;
    SPRITE sprite={0};
    if(v->hp<=0) return;
    tile(pos.u-4,pos.v-3,12,8,0,RGB(10,8,6),413);
    sprite.PMOD=0xa8; sprite.SIZE=(3<<8)|14;
    sprite.XA=p.u-160-12;
    for(int h=0;h<LAYERS;h++) {
        sprite.SRCA=(TEX_BASE+(index+h)*TILE_BYTES)/8;
        sprite.YA=p.v-112-7-h;
        /* A fractional depth keeps the six slices grouped by ground position. */
        slSetSprite(&sprite,depth*65536-h*8192);
    }
    if(v->flash) {
        Point d=heading[v->facing];
        tile(pos.u+d.u-1,pos.v+d.v-1,3,3,5,RGB(31,28,13),depth-1);
    }
}

static void terrain(void)
{
    slab(0,0,LENGTH,WIDTH,6,-6,RGB(20,15,9),RGB(12,8,5),RGB(15,10,6),495);
    for(int i=0;i<46;i++) {
        int u=4+(i*67)%194,v=4+(i*43)%70;
        tile(u,v,2+i%5,1,0,RGB(17,12,7),480);
    }
    for(int s=0;s<2;s++) {
        int u=s?LENGTH-4:0;
        tile(u,0,4,WIDTH,0,s?RGB(24,12,7):RGB(8,18,15),468);
        slab(u-2,WIDTH/2-6,8,12,6,0,RGB(23,21,15),RGB(11,10,9),RGB(15,13,11),
             381-u-WIDTH/2);
    }
    if(fighting || base[0]<=0 || base[1]<=0) return;
    for(int c=0;c<COLUMNS;c++) for(int r=0;r<ROWS;r++) {
        Point p=cell(0,c,r);
        tile(p.u-1,p.v-1,2,2,0,RGB(26,23,16),452);
    }
    Point p=cell(0,column,row);
    Uint16 ink=occupied(0,column,row)?RGB(31,16,9):RGB(23,31,23);
    tile(p.u-7,p.v-7,14,1,0,ink,428);
    tile(p.u-7,p.v+6,14,1,0,ink,428);
    tile(p.u-7,p.v-7,1,14,0,ink,428);
    tile(p.u+6,p.v-7,1,14,0,ink,428);
}

static void number(int x,int y,int n)
{
    char text[4]="   ";
    if(n<0)n=0;
    if(n>999)n=999;
    text[0]=n>=100?'0'+n/100:' ';
    text[1]=n>=10?'0'+(n/10)%10:' ';
    text[2]='0'+n%10;
    slPrint(text,slLocate(x,y));
}

static void draw(void)
{
    slPrint("DESERT STRIKE",slLocate(1,1));
    slPrint("HQ    WAVE    ENEMY",slLocate(16,1));
    number(18,1,base[0]); number(26,1,wave); number(35,1,base[1]);
    terrain();
    for(int s=0;s<2;s++) for(int i=0;i<count[s];i++) vehicle(s,&field[s][i]);
    slPrint("SUPPLY",slLocate(2,23)); number(8,23,credits);
    slPrint(kind?"HEAVY  4 CR":"SCOUT  2 CR",slLocate(16,23));
    slPrint("                                    ",slLocate(2,24));
    if(base[0]<=0 || base[1]<=0)
        slPrint(base[0]<=0?(base[1]<=0?"DRAW / START TO REPLAY":"DEFEAT / START TO REPLAY"):"VICTORY / START TO REPLAY",slLocate(2,24));
    else slPrint(fighting?"Engaging enemy formation.":message,slLocate(2,24));
    slPrint("D-pad MOVE  B TYPE  A BUY  START GO",slLocate(2,26));
}

static void restart(void)
{
    reset();
    column=1; row=2; kind=0; message="Choose a deployment position.";
}

int main(void)
{
    Uint16 previous=0;
    slInitSystem(TV_320x224,0,1);
    slBack1ColSet((void *)0x25e7fffe,RGB(5,6,7));
    textures(); restart();
    for(;;) {
        Uint16 down=~Smpc_Peripheral[0].data, press=down & ~previous;
        previous=down;
        if(base[0]<=0 || base[1]<=0) {
            if(press & PER_DGT_ST) restart();
        } else if(fighting) {
            battle();
            if(!fighting) message="Income +4. Update your formation.";
        } else {
            if((press&PER_DGT_KL) && column>0) column--;
            if((press&PER_DGT_KR) && column<COLUMNS-1) column++;
            if((press&PER_DGT_KU) && row>0) row--;
            if((press&PER_DGT_KD) && row<ROWS-1) row++;
            if(press&PER_DGT_TB) kind=1-kind;
            if(press&PER_DGT_TA) message=buy(column,row,kind);
            if(press&PER_DGT_ST) fighting=1;
        }
        draw(); slSynch();
    }
}
