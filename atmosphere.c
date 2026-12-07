#include <sgl.h>
#include "atmosphere.h"
#include "display.h"

extern const Uint16 skyObjects[];
enum { DUST, TENDER, VEIL, GLIDER, SEED, MOTHS, SATELLITE, COMET };
static int triangle(unsigned t) {
    int n=t&127;
    return (n<64?n:127-n)-32;
}
static void sprite(int k,int x,int y,int w,int h,int lean,int roll,int flip,int depth) {
    if (x+w+8<0 || x-8>319 || y+h+8<0 || y-8>223) return;
    int addr=SKY_BASE+k*SKY_BYTES;
    SPRITE p={0};p.CTRL=2|(flip?0x10:0);p.PMOD=0x88;
    p.SRCA=(addr+32)/8;p.COLR=addr/8;p.SIZE=(8<<8)|32;
    p.XA=x-160+lean;p.YA=y-112-roll;p.XB=x+w-160+lean;p.YB=y-112+roll;
    p.XC=x+w-160;p.YC=y+h-112+roll;p.XD=x-160;p.YD=y+h-112-roll;
    slSetSprite(&p,depth*65536);
}
/* Each route wraps only after its sprite is entirely off screen. */
static int drift(unsigned t,int speed,unsigned offset) {return 383-(int)(((t>>speed)+offset)&511);}
static void stroke(int x, int y, int u, int v, Uint16 color) {
    SPRITE p = {0};
    p.CTRL = 6;
    p.PMOD = 0xc0;
    p.COLR = color;
    p.XA = x - 160;
    p.YA = y - 112;
    p.XB = u - 160;
    p.YB = v - 112;
    slSetSprite(&p, 511 * 65536);
}

static void theaterSky(int biome,unsigned t) {
    int x=drift(t,2,118), far=drift(t,4,163);
    if (biome==0) {
        sprite(DUST,far,49,98,19,4,0,0,511);
        sprite(DUST,far-148,55,67,12,2,0,1,511);
        sprite(TENDER,x,39+triangle(t>>2)/16,41,18,0,0,0,510);
        sprite(TENDER,x+49,37,24,11,0,0,0,510);
    } else if (biome==1) {
        int billow=triangle(t>>1);
        sprite(VEIL,far-21,36,74,16+billow/12,6+billow/8,0,0,511);
        sprite(GLIDER,x,55+triangle(t>>1)/6,38+billow/8,22,2,billow/14,0,510);
        sprite(GLIDER,x+36,47+triangle(t/2+34)/8,22,13,1,-1,0,510);
    } else {
        sprite(SEED,far-62,45+triangle(t>>2)/6,28,23,triangle(t)/16,0,1,511);
        sprite(SEED,x,38+triangle(t>>1)/5,48,31,triangle(t>>1)/8,1,0,510);
        sprite(MOTHS,x+51,62+triangle(t+27)/8,36,13,1,triangle(t)/11,0,510);
    }
}
/* A local flight line, not a horizon fixed to screen Y. A pattern repeats
   every 512 world units, the same interval as the noninteractive settlement. */
static void fieldTraffic(int biome,unsigned t,int view) {
    static const unsigned char craft[]={TENDER,GLIDER,MOTHS},span[]={24,22,18};
    int u=view+(((int)(t>>3)-view+327)&511)-327;
    Point p=project(u,-82,6+triangle(t>>2)/16);
    sprite(craft[biome],p.u-10,p.v-8,span[biome],10,1,0,0,510);
}
static void stars(unsigned t) {
    static const short xx[]={18,91,156,240,302,226,109,75};
    static const unsigned char yy[]={46,36,128,116,39,62,109,122};
    for (int i=0;i<8;i++) {
        unsigned phase=t+i*83;
        int x=352-(int)(((t>>(4+(i&1)))+xx[i])&511);
        if (x<0 || x>=320) continue;
        int c=(triangle(phase>>1)+32)/7;
        stroke(x,yy[i],x+1,yy[i],RGB(10+c,13+c,17+c));
        if (c>=8) stroke(x,yy[i]-1,x,yy[i]+1,RGB(16,20,25));
    }
}
void atmosphere(int artId,unsigned frame,int camera,int activeField) {
    static int last=-1,resident;
    static unsigned since;
    if (last!=artId) { last=artId; since=frame; }
    if (artId<=0) return;
    if (!resident) {
        volatile Uint16 *dst=(volatile Uint16 *)(SpriteVRAM+SKY_BASE);
        for (int i=0;i<SKY_COUNT*SKY_BYTES/2;i++) dst[i]=skyObjects[i];
        resident=1;
    }
    unsigned t=frame-since;
    if (artId<=3) {
        if (activeField) fieldTraffic(artId-1,t,camera);
        else theaterSky(artId-1,t);
    } else if (artId==6) {
        /* Luminous knots follow the plate's inclined accretion band. No opaque
           geometry over the dark event horizon: the far arc passes behind it. */
        static const signed char sin16[]={0,49,90,117,127,117,90,49,0,-49,-90,-117,-127,-117,-90,-49};
        for (int k=0;k<8;k++) {
            int a=(t+41*k)&255, i=a>>4, f=a&15;
            int co=sin16[(i+4)&15]+((sin16[(i+5)&15]-sin16[(i+4)&15])*f>>4);
            int si=sin16[i]+((sin16[(i+1)&15]-sin16[i])*f>>4);
            int x=co*(58+(k&1)*7)>>7,y=(si*11>>7)+x/8;
            if (si<0 && x*x+y*y<31*31) continue;
            stroke(214+x,83+y,216+x,83+y,si<0?RGB(24,13,7):RGB(31,22,13));
        }
        sprite(COMET,drift(t,1,74),39+t/18,30,10,0,0,1,511);
    } else if (artId==5) {
        /* The orbital flyby has traffic; navigation charts do not fly
           unrelated scenery across the painted destination fixes. */
        stars(t);
        sprite(SATELLITE,drift(t,1,97),35+triangle(t>>1)/10,40,20,1,triangle(t>>1)/16,0,511);
        sprite(COMET,drift(t,0,301),53,26,9,0,-1,1,511);
    } else {
        /* Harbor traffic sits well behind the hero, intentionally slower than
           the rotating hull. Each berth has its own scale and local motion. */
        int x=drift(t,2,127), lift=triangle(t>>1);
        if (artId==7) { sprite(TENDER,x,54,39,15,0,0,0,510);sprite(SATELLITE,drift(t,3,330),108,25,12,1,0,1,511); }
        if (artId==8) { sprite(GLIDER,x,48+lift/8,34+lift/9,21,0,lift/16,0,510);sprite(GLIDER,x+26,66+lift/12,21,12,0,1,0,511); }
        if (artId==9) { sprite(SEED,x,53+lift/7,32,21,lift/10,0,0,510);sprite(MOTHS,drift(t,3,298),99+lift/9,38,17,2,1,0,511); }
    }
}
