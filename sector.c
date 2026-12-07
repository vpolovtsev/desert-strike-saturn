#include "display.h"
#include "sector.h"
#include "terrain_store.h"

static void hullArtInit(void);
/* Decode once per fleet switch; all chart geometry uses the same atlas fixes. */
static Point fix[PORTS+1];
static int radius[PORTS+1], fixRace=-1;
static void chartFixes(int race) {
    if (race==fixRace) return;
    const unsigned char *p=campaignAtlas(race);
    for (int i=0;i<=PORTS;i++,p+=4) {
        fix[i].u=(p[0]<<8)|p[1];
        fix[i].v=p[2];
        radius[i]=p[3];
    }
    fixRace=race;
}
static const int sine[32] = {0,50,98,142,181,213,237,251,256,251,237,213,181,142,98,50,
                             0,-50,-98,-142,-181,-213,-237,-251,-256,-251,-237,-213,-181,-142,-98,-50};
/* Angles use eight fractional bits per table step. */
static int shipSin(int phase) {
    int i=(phase>>8)&31, f=phase&255;
    return sine[i]+((sine[(i+1)&31]-sine[i])*f>>8);
}
typedef struct { int x,y,z; } Vertex;
static void face(Vertex a, Vertex b, Vertex c, Vertex d, int color, int depth) {
    if (depth<1) depth=1; else if (depth>510) depth=510;
    SPRITE q = {0}; q.CTRL=4; q.PMOD=0xc0; q.COLR=color;
    q.XA=a.x-160; q.YA=a.y-112; q.XB=b.x-160; q.YB=b.y-112;
    q.XC=c.x-160; q.YC=c.y-112; q.XD=d.x-160; q.YD=d.y-112;
    slSetSprite(&q,depth*65536);
}
static void stroke(int x,int y,int u,int v,int col,int depth) {
    SPRITE q={0}; q.CTRL=6; q.PMOD=0xc0; q.COLR=col;
    if (depth<1) depth=1; else if (depth>510) depth=510;
    q.XA=x-160; q.YA=y-112; q.XB=u-160; q.YB=v-112;
    slSetSprite(&q,depth*65536);
}

typedef struct { int x,y,cs,sn,scale,bank,depthBias,originX,originY,originZ; } View;
static Vertex projectShip(const View *v,int x,int y,int z) {
    /* Keep component origins fractional until the final projection. */
    int cross=x*v->sn+y*v->cs, up=z*256+y*v->bank;
    Vertex p={v->x+(((x*v->cs-y*v->sn)*v->scale+v->originX+32768)>>16),
              v->y+(((cross-2*up)*v->scale+v->originY+65536)>>17),
              ((cross+up+v->originZ+128)>>8)+v->depthBias};
    return p;
}
/* The hulls are lofted along X.  Their end caps matter when the ship turns
   broadside to the camera: an open loft otherwise becomes a paper silhouette. */
typedef struct { signed char x,y,z,w,h; } Rib;
typedef struct { Uint16 top,side,belly,trim; } Finish;
/* Eight 16x16 4bpp motifs followed by four light CLUTs for each finish. */
#define HULL_VRAM 0x67600
#define HULL_PATTERNS 8
#define HULL_FINISHES 8
#define HULL_CLUT (HULL_VRAM + HULL_PATTERNS*128)
#define HULL_END (HULL_CLUT + HULL_FINISHES*4*32)
#define HULL_GOURAUD 0x67e00
#define HULL_GOURAUD_END (HULL_GOURAUD+64*8)
typedef char HullVramBounds[(HULL_VRAM%8 == 0 && HULL_CLUT%8 == 0 &&
                             HULL_END <= HULL_GOURAUD &&
                             HULL_GOURAUD_END <= 0x68000) ? 1 : -1];
enum { SKIN0, SKIN1, SKIN2, GLASS0, GLASS1, GLASS2, GOLD, ENGINE };
enum { GALLERY, DECK, GIRDER, PETAL, BAY_MARK, CHAMPLEVE, NACRE,
       YARD_BASE=0x61000, YARD_BYTES=3072, ALT_YARD=0x69c00, ENAMEL_BYTES=416 };
typedef char YardSlot[(YARD_BASE+YARD_BYTES<=0x61c00 && ALT_YARD+2*ENAMEL_BYTES<=0x6a000)?1:-1];
static const int yardAddr[]={YARD_BASE,YARD_BASE+800,YARD_BASE+1600,YARD_BASE+2400,
                            YARD_BASE+2816,ALT_YARD,ALT_YARD+ENAMEL_BYTES};
static const Uint16 yardSize[]={0x818,0x818,0x818,0x418,0x40e,0x418,0x418};
extern const Uint16 yardMaterials[];
static void textured(Vertex a,Vertex b,Vertex c,Vertex d,int tex,int clut,int size,int depth,int table) {
    if (depth<1) depth=1; else if (depth>510) depth=510;
    SPRITE q={0}; q.CTRL=2; q.PMOD=0xc8; /* opaque RGB CLUT, no end codes */
    if (table>=0) { q.PMOD|=4; q.GRDA=(HULL_GOURAUD+table*8)/8; }
    q.SRCA=tex/8; q.COLR=clut/8; q.SIZE=size;
    q.XA=a.x-160; q.YA=a.y-112; q.XB=b.x-160; q.YB=b.y-112;
    q.XC=c.x-160; q.YC=c.y-112; q.XD=d.x-160; q.YD=d.y-112;
    slSetSprite(&q,depth*65536);
}
static void hullFace(Vertex a,Vertex b,Vertex c,Vertex d,int pattern,int palette,int depth,int table) {
    textured(a,b,c,d,HULL_VRAM+pattern*128,HULL_CLUT+palette*32,0x210,depth,table);
}
static int hullPattern(int material,int section,int facet) {
    int inset=(section==2 || section==5) && facet!=0;
    if (material==ENGINE) return 3;
    if (material>=GLASS0 && material<=GLASS2) return 2;
    if (material==SKIN2) return inset?7:6;
    if (material==SKIN1 || material==GOLD) return inset?5:4;
    return inset?1:0;
}

/* Use the complete projected polygon: a quantized first triangle can vanish
   while the other half remains visible, including for c == d triangles. */
static int area(Vertex a,Vertex b,Vertex c,Vertex d) {
    return (c.x-a.x)*(d.y-b.y)-(c.y-a.y)*(d.x-b.x);
}
static int facing(Vertex a,Vertex b,Vertex c) {
    return area(a,b,c,c)>0;
}
static void panel3(Vertex a,Vertex b,Vertex c,Vertex d,int color,int twoSided) {
    int winding=area(a,b,c,d);
    if (!winding || (winding<0 && !twoSided)) return;
    if (winding<0) {
        Vertex t=a; a=d; d=t; t=b; b=c; c=t;
    }
    face(a,b,c,d,color,260-(a.z+b.z+c.z+d.z)/8);
}
static void ringAt(const View *v,const Rib *r,int offset,Vertex *ring) {
    static const signed char yy[]={-1,1,2,1,-1,-2}, zz[]={2,2,0,-1,-1,0};
    for (int k=0;k<6;k++)
        ring[k]=projectShip(v,r->x,offset+r->y+yy[k]*r->w/2,r->z+zz[k]*r->h/2);
}
static void cap(Vertex *r,int rear,int color,int material,int textured) {
    Vertex a,b,c,d,e,f;
    if (rear) { a=r[3]; b=r[2]; c=r[1]; d=r[0]; e=r[5]; f=r[4]; }
    else { a=r[0]; b=r[1]; c=r[2]; d=r[3]; e=r[0]; f=r[3]; }
    if (!textured) {
        panel3(a,b,c,d,color,0);
        if (rear) panel3(e,f,a,d,color,0);
        else panel3(e,f,r[4],r[5],color,0);
    } else {
        int palette=material*4+(rear?3:1), pattern=hullPattern(material,0,3);
        if (area(a,b,c,d)>0) hullFace(a,b,c,d,pattern,palette,260-(a.z+b.z+c.z+d.z)/8,-1);
        if (rear) { b=f; c=a; d=r[0]; a=e; }
        else { a=e; b=f; c=r[4]; d=r[5]; }
        if (area(a,b,c,d)>0) hullFace(a,b,c,d,pattern,palette,260-(a.z+b.z+c.z+d.z)/8,-1);
    }
}
static void hull(const View *v,const Rib *r,int count,int offset,Finish coat,int material) {
    Vertex ring[2][6];
    int detailed=material>=0;
    for (int j=0;j<count;j++) {
        Vertex *next=ring[j&1];
        ringAt(v,&r[j],offset,next);
        if (!j) { cap(next,1,coat.belly,material,detailed); continue; }
        Vertex *prev=ring[(j-1)&1];
        for (int k=0;k<6;k++) {
            Vertex a=prev[k],b=next[k],c=next[(k+1)%6],d=prev[(k+1)%6];
            if (area(a,b,c,d)<=0) continue;
            /* Each bevel has a different world-space normal. Rotate the
               directional light with the ship; top and underside retain fill. */
            int side=(v->cs*3+v->sn*2)/4;
            int light=k==0?190:k==3?-190:
                (k==1?side+80:k==2?side-70:k==4?-side-70:-side+80);
            int shade=light>150?0:light>15?1:light>-120?2:3;
            int ink=shade==0?coat.top:shade==1?coat.side:shade==2?coat.trim:coat.belly;
            int depth=260-(a.z+b.z+c.z+d.z)/8;
            if (detailed) {
                int level=(light+256)*15/512;
                int gradient=k==0?0:k==3?3:(k<3?1:2);
                if (level<0) level=0; else if (level>15) level=15;
                hullFace(a,b,c,d,hullPattern(material,j,k),material*4+1,
                         depth,gradient*16+level);
            }
            else face(a,b,c,d,ink,depth);
        }
        if (j==count-1) cap(next,0,coat.side,material,detailed);
    }
}
#define F(A,B,C,D) {A,B,C,D}
static const Finish skin[]={
    F(RGB(26,27,24),RGB(17,20,20),RGB(6,9,11),RGB(11,14,15)),
    F(RGB(29,25,18),RGB(19,16,15),RGB(7,6,10),RGB(13,10,12)),
    F(RGB(21,22,16),RGB(13,16,13),RGB(5,8,8),RGB(9,11,10))};
static const Finish glass[]={
    F(RGB(17,28,28),RGB(7,17,20),RGB(3,7,10),RGB(5,12,15)),
    F(RGB(23,25,29),RGB(12,14,21),RGB(5,6,11),RGB(8,9,15)),
    F(RGB(29,20,9),RGB(19,11,5),RGB(7,5,4),RGB(13,7,4))};
static const Finish gold=F(RGB(31,25,11),RGB(22,16,6),RGB(8,6,4),RGB(15,10,4));
static const Finish engine=F(RGB(17,20,20),RGB(10,13,14),RGB(3,5,7),RGB(7,9,10));
/* Hand-shaped motifs, not tiled grids: the long seam and the inset plate
   alternate on Meridian, while Court uses filigree and Choir curved veins. */
static int hullTexel(int p,int x,int y) {
    int n=8;
    switch (p) {
    case 0: /* long plating seam, with sparse raised fasteners */
        if (y==4 && x>1 && x<15) n=3;
        if (y==5 && x>1 && x<15) n=11;
        if ((x==3 || x==12) && (y==2 || y==7)) n=14;
        if (y>10 && x>7) n=9;
        break;
    case 1: /* staggered access plate and pin heads */
        if ((y==3 || y==12) && x>=3 && x<=12) n=3;
        if ((x==3 || x==12) && y>=3 && y<=12) n=4;
        if (y==4 && x>3 && x<12) n=11;
        if ((x==5 || x==10) && (y==5 || y==10)) n=14;
        break;
    case 2: /* a broad, offset reflection across the glass */
        if (x+y>=7 && x+y<=9) n=14;
        else if (x+y>=10 && x+y<=12) n=11;
        else if (x+y>22) n=5;
        break;
    case 3: /* inset machinery and grille */
        if (x>=3 && x<=12 && y>=3 && y<=12) {
            n=4;
            if (y>=5 && y<=10 && (y&1)) n=12;
            if (x==4 || x==11) n=10;
        }
        if ((x==2 || x==13) && (y==2 || y==13)) n=14;
        break;
    case 4: /* gilded, tapered central inlay */
        if (y>=3 && y<=12 && (x==7-(y-3)/4 || x==8+(y-3)/4)) n=13;
        if (y>=5 && y<=10 && (x==7 || x==8)) n=10;
        if ((y==3 || y==12) && (x==7 || x==8)) n=15;
        break;
    case 5: /* asymmetric engraved flourish */
        if (x==2+y/3 || x==13-y/3) n=12;
        if (y>=6 && y<=9 && x>=6 && x<=9) n=(x==7 || x==8)?15:5;
        if (y==13 && x>=5 && x<=10) n=4;
        break;
    case 6: /* branching organic veins, deliberately without straight seams */
        if (x==3+y/4 || x==12-y/5) n=5;
        if (y>5 && y<12 && x==3+y/4+(y-5)/2) n=11;
        if (y>3 && y<9 && x==12-y/5-(y-3)/2) n=12;
        if (x==7 && y==8) n=14;
        break;
    default: /* irregular cellular membrane */
        if ((x-5)*(x-5)+(y-6)*(y-6)>=12 &&
            (x-5)*(x-5)+(y-6)*(y-6)<=20) n=5;
        if ((x-12)*(x-12)+(y-12)*(y-12)>=6 &&
            (x-12)*(x-12)+(y-12)*(y-12)<=12) n=11;
        if ((x==4 && y==5) || (x==11 && y==11)) n=13;
        break;
    }
    return n;
}
static int hullChannel(int base,int delta) {
    int n=base+delta;
    return n<0?0:n>31?31:n;
}
static void hullArtInit(void) {
    static int initialized;
    static const signed char delta[16]={0,-9,-7,-6,-4,-3,-2,-1,0,1,2,3,4,6,8,10};
    const Finish *finishes[HULL_FINISHES]={
        &skin[0],&skin[1],&skin[2],&glass[0],&glass[1],&glass[2],&gold,&engine
    };
    if (initialized) return;
    volatile Uint16 *wall=(volatile Uint16 *)(SpriteVRAM+YARD_BASE);
    for (int i=0;i<YARD_BYTES/2;i++) wall[i]=yardMaterials[i];
    wall=(volatile Uint16 *)(SpriteVRAM+ALT_YARD);
    for (int i=0;i<ENAMEL_BYTES;i++) wall[i]=yardMaterials[YARD_BYTES/2+i];
    volatile Uint16 *tex=(volatile Uint16 *)(SpriteVRAM+HULL_VRAM);
    for (int p=0;p<HULL_PATTERNS;p++)
        for (int y=0;y<16;y++)
            for (int x=0;x<16;x+=4)
                *tex++=(hullTexel(p,x,y)<<12)|(hullTexel(p,x+1,y)<<8)|
                       (hullTexel(p,x+2,y)<<4)|hullTexel(p,x+3,y);
    volatile Uint16 *clut=(volatile Uint16 *)(SpriteVRAM+HULL_CLUT);
    for (int f=0;f<HULL_FINISHES;f++) {
        const Finish *coat=finishes[f];
        Uint16 shades[4]={coat->top,coat->side,coat->trim,coat->belly};
        for (int s=0;s<4;s++) {
            int color=shades[s];
            for (int i=0;i<16;i++)
                *clut++=RGB(hullChannel(color&31,delta[i]),
                            hullChannel((color>>5)&31,delta[i]),
                            hullChannel((color>>10)&31,delta[i]));
        }
    }
    /* Immutable VDP1 RGB offsets: 16 is neutral. Four bevel gradients
       share sixteen directional light levels; A/B precede C/D on a loft. */
    volatile Uint16 *gouraud=(volatile Uint16 *)(SpriteVRAM+HULL_GOURAUD);
    for (int g=0;g<4;g++) for (int level=0;level<16;level++)
        for (int corner=0;corner<4;corner++) {
            int upper=g==0 || (g==1 && corner<2) || (g==2 && corner>=2);
            int value=9+level+(upper?2:-2);
            *gouraud++=RGB(hullChannel(value,upper?2:-1),
                           hullChannel(value,0),
                           hullChannel(value,upper?-1:2));
        }
    initialized=1;
}
static void surface(const View *v,int x1,int y1,int z1,int x2,int y2,int z2,
                    int x3,int y3,int z3,int x4,int y4,int z4,int color) {
    panel3(projectShip(v,x1,y1,z1),projectShip(v,x2,y2,z2),
           projectShip(v,x3,y3,z3),projectShip(v,x4,y4,z4),color,1);
}
static void drawHull(int race,View v,unsigned frame) {
    static const Rib body[][7]={
        {{-30,0,0,5,4},{-25,0,0,9,6},{-13,0,0,11,7},{-3,0,0,11,7},
         {12,0,0,9,6},{25,0,0,5,3},{35,0,0,1,1}},
        {{-29,0,0,2,2},{-22,0,1,6,4},{-12,0,2,8,6},{0,0,3,10,8},
         {13,0,2,7,6},{25,0,1,3,3},{37,0,1,1,1}},
        {{-33,0,0,3,2},{-25,0,1,7,4},{-13,0,2,10,6},{0,0,3,13,8},
         {12,0,2,12,7},{24,0,0,7,4},{33,0,-1,1,1}}};
    static const Rib bridge[][5]={
        {{-9,0,6,3,1},{-5,0,7,4,3},{2,0,7,4,3},{9,0,6,3,2},{14,0,4,1,1}},
        {{-10,0,7,2,1},{-5,0,9,3,3},{2,0,10,3,4},{9,0,8,2,3},{15,0,5,1,1}},
        {{-10,0,8,2,1},{-5,0,9,3,2},{2,0,10,4,3},{8,0,8,3,2},{13,0,6,1,1}}};
    static const Rib pod[]={{-32,0,0,4,4},{-27,0,0,5,5},{-17,0,1,5,5},
                            {-6,0,1,4,4},{4,0,0,3,2},{10,0,0,1,1}};
    static const Rib prong[]={{-24,0,2,2,2},{-17,0,3,4,4},{-4,0,4,3,4},
                              {13,0,6,2,3},{30,0,9,1,1}};
    static const Rib gland[]={{-7,0,3,1,1},{-3,0,4,3,3},{3,0,4,3,3},{8,0,3,1,1}};
    hull(&v,body[race],7,0,skin[race],SKIN0+race);
    hull(&v,bridge[race],5,0,glass[race],GLASS0+race);
    /* Dark transverse frames break the canopy into individual panes. */
    for (int j=0;j<2;j++) {
        int bx=-3+j*6, z=race==0?10:race==1?13:12;
        surface(&v,bx,-3,z,bx+1,-3,z,bx+1,3,z,bx,3,z,skin[race].belly);
    }
    if (race==0) {
        for (int side=-1;side<=1;side+=2) {
            surface(&v,-21,side*6,0,-25,side*18,1,-8,side*20,1,9,side*6,1,skin[0].side);
            hull(&v,pod,6,side*18,engine,ENGINE);
            /* Armoured upper nacelle, recessed intake and exhaust lip. */
            surface(&v,-27,side*15,4,-23,side*14,7,-8,side*14,7,0,side*16,4,skin[0].top);
            surface(&v,-25,side*22,1,-25,side*22,4,-12,side*22,4,-9,side*21,1,skin[0].belly);
            surface(&v,-29,side*15,-2,-29,side*21,-2,-29,side*21,2,-29,side*15,2,RGB(6,16,19));
            surface(&v,3,side*16,-1,3,side*20,-1,3,side*20,2,3,side*16,2,RGB(4,9,11));
            /* Raised tail fins and narrow warning bars, not whole orange panels. */
            surface(&v,-26,side*17,4,-23,side*18,13,-13,side*18,10,-10,side*17,4,skin[0].side);
            surface(&v,-20,side*10,2,-18,side*15,2,-16,side*15,2,-18,side*10,2,RGB(28,16,5));
            surface(&v,-15,side*10,2,-13,side*15,2,-11,side*15,2,-13,side*10,2,RGB(28,16,5));
            Vertex rim[6];
            ringAt(&v,&pod[0],side*18,rim);
            if (facing(rim[3],rim[2],rim[0])) {
                Vertex a=projectShip(&v,-32,side*18-3,0),b=projectShip(&v,-32,side*18+3,0);
                Vertex c=projectShip(&v,-39-(int)(frame&3),side*18,0);
                panel3(a,b,c,c,RGB(10,25,27),1);
            }
        }
    } else if (race==1) {
        for (int side=-1;side<=1;side+=2) {
            surface(&v,-17,side*5,1,-22,side*21,3,-4,side*20,4,14,side*5,2,gold.side);
            hull(&v,prong,5,side*21,gold,GOLD);
            surface(&v,-15,side*20,5,-10,side*22,15,3,side*21,14,11,side*19,6,gold.trim);
            surface(&v,-10,side*22,15,-8,side*24,11,4,side*23,10,3,side*21,14,gold.top);
        }
        /* A segmented, free-standing aureole around the raised bridge. */
        for (int i=0;i<32;i+=2) {
            Vertex a=projectShip(&v,sine[(i+8)&31]*17/256,sine[i]*13/256,14);
            Vertex b=projectShip(&v,sine[(i+10)&31]*17/256,sine[(i+2)&31]*13/256,14);
            stroke(a.x,a.y,b.x,b.y,gold.top,260-(a.z+b.z)/4);
        }
        {
            int lift=18+shipSin((int)(frame%128)*64)/128;
            Vertex top=projectShip(&v,2,0,lift+7);
            Vertex left=projectShip(&v,-3,-3,lift);
            Vertex right=projectShip(&v,7,3,lift);
            Vertex front=projectShip(&v,7,-3,lift);
            Vertex bottom=projectShip(&v,2,0,lift-5);
            panel3(top,left,front,front,glass[1].top,1);
            panel3(top,front,right,right,gold.top,1);
            panel3(bottom,front,left,left,gold.trim,1);
            panel3(bottom,right,front,front,glass[1].side,1);
        }
    } else {
        /* Unequal swept fins make the Choir readable even in silhouette. */
        surface(&v,-24,-7,0,-30,-27,1,-10,-30,2,18,-8,2,skin[2].side);
        surface(&v,-22,7,0,-27,23,-1,-7,25,1,20,8,2,skin[2].trim);
        for (int side=-1;side<=1;side+=2) {
            int tip=side<0?27:23;
            int flex=shipSin((int)(frame%128)*64+side*512)/80;
            /* A hinged inner membrane follows the raised shell ribs. */
            surface(&v,-18,side*9,3,-22,side*(tip-5),3+flex,
                    2,side*(tip-4),4+flex,12,side*9,4,skin[2].trim);
            surface(&v,-5,side*9,7,-2,side*11,9,4,side*11,9,7,side*9,7,glass[2].top);
            for (int j=0;j<3;j++) {
                int bx=-20+j*8;
                surface(&v,bx,side*8,3,bx-5,side*(tip-3),2,
                        bx-3,side*(tip-3),2,bx+2,side*8,3,skin[2].top);
            }
            hull(&v,gland,4,side*9,glass[2],GLASS2);
        }
    }
}
static void drawShip(int race,int x,int y,int scale,int yaw,int tilt,unsigned frame) {
    View v={x,y,shipSin(yaw+2048),shipSin(yaw),scale,tilt,0};
    drawHull(race,v,frame);
}
void fleetShip(int race,unsigned frame) {
    hullArtInit();
    static const short berth[3][2]={{94,488},{97,480},{87,528}};
    drawShip(race,160,berth[race][0]+shipSin((frame&255)*32)/160,berth[race][1],
             28*256+(int)(frame&511)*16,32+shipSin((frame&255)*32)/5,frame);
}
/* Reject a whole short segment if it intersects any painted clearance disc. */
static int chartBlocked(int x,int y,int u,int v) {
    int dx=u-x,dy=v-y,len=dx*dx+dy*dy;
    for (int i=0;i<=PORTS;i++) {
        int r=radius[i]+1, ex=fix[i].u-x,ey=fix[i].v-y;
        if ((ex < -r && ex-dx < -r) || (ex > r && ex-dx > r) ||
            (ey < -r && ey-dy < -r) || (ey > r && ey-dy > r)) continue;
        int dot=ex*dx+ey*dy;
        if (len && dot>0 && dot<len) {
            int cross=ex*dy-ey*dx;
            if (cross*cross<=r*r*len) return 1;
        } else {
            if (dot>0) { ex-=dx; ey-=dy; }
            if (ex*ex+ey*ey<=r*r) return 1;
        }
    }
    return 0;
}
static void linkPorts(int a,int b,int ink,unsigned packet) {
    Point p=fix[a],q=fix[b];
    for (int t=0;t<32;t+=2) {
        int x=p.u+(q.u-p.u)*t/32,y=p.v+(q.v-p.v)*t/32;
        int u=p.u+(q.u-p.u)*(t+1)/32,v=p.v+(q.v-p.v)*(t+1)/32;
        if (!chartBlocked(x,y,u,v)) {
            /* Only the selected course carries a running packet. Keep the
               other open roads readable, without eight competing beacons. */
            int c=ink;
            if (packet && (((packet>>2)-t)&31)<5) c=RGB(31,28,20);
            stroke(x,y,u,v,c,390);
        }
    }
}
static void chartShip(int race,int x,int y,int scale,int yaw,unsigned frame) {
    /* Both ends of the approach and the enlarged pass fit between the mast
       and dispatch. The envelope includes the aureole, exhaust and wing tips. */
    int w=(46*scale+255)>>8, top=(47*scale+255)>>8, foot=(28*scale+255)>>8;
    if (x<2+w) x=2+w; else if (x>317-w) x=317-w;
    if (y<32+top) y=32+top; else if (y>149-foot) y=149-foot;
    drawShip(race,x,y,scale,yaw,36,frame);
}
/* Reject whole short segments at the painted discs and caption bands. */
static void astrolabeLine(int x,int y,int u,int v,int color) {
    if (x<1 || x>318 || u<1 || u>318 || y<32 || y>149 || v<32 || v>149) return;
    if (!chartBlocked(x,y,u,v)) stroke(x,y,u,v,color,370);
}
static void astrolabe(int race,int target,unsigned frame) {
    Point p=fix[target];
    int r=radius[target]+5, phase=(int)(frame&255)*32;
    int open=portOpen(race,target);
    int ink=open?accent[race]:RGB(20,18,20);
    int light=open?RGB(31,30,22):RGB(22,22,23);
    if (race==0) {
        /* Independent corner jaws and one moving vernier, like the head of
           the tender's optical survey bench. Leave the workpiece exposed. */
        int h=(r*3)>>2;
        for (int sx=-1;sx<=1;sx+=2) for (int sy=-1;sy<=1;sy+=2) {
            int x=p.u+sx*h,y=p.v+sy*h;
            astrolabeLine(x-sx*5,y,x,y,ink);
            astrolabeLine(x,y,x,y-sy*5,ink);
        }
        int x=p.u+(shipSin(phase)*h>>8);
        astrolabeLine(x,p.v-r,x,p.v-r+2,light);
    } else if (race==1) {
        /* Separate gold leaf points, not a diamond through the reliquary. */
        int d=r+1+(shipSin(phase)>>7);
        for (int i=0;i<4;i++) {
            static const signed char normals[4][2]={{1,0},{0,-1},{-1,0},{0,1}};
            int nx=normals[i][0],ny=normals[i][1];
            int x=p.u+nx*d,y=p.v+ny*d;
            astrolabeLine(x-nx*4-ny*5,y-ny*4+nx*5,x,y,ink);
            astrolabeLine(x,y,x-nx*4+ny*5,y-ny*4-nx*5,light);
        }
    } else {
        /* Two successive sonar arrivals on either side of the specimen.
           The young, bright wave emerges inside its fading predecessor. */
        for (int echo=0;echo<2;echo++) {
            int age=((int)frame+echo*24)%48;
            int reach=r-2+age/8, spread=4+age/6;
            for (int side=-1;side<=1;side+=2) {
                int x=p.u+side*reach;
                astrolabeLine(x-side*3,p.v-spread,x,p.v-spread/2,age<24?light:ink);
                astrolabeLine(x,p.v-spread/2,x,p.v+spread/2,age<24?light:ink);
                astrolabeLine(x,p.v+spread/2,x-side*3,p.v+spread,age<24?light:ink);
            }
        }
    }
    /* Locked ports have paired bars rather than the open port's single
       radial pointers, so the state survives a monochrome display. */
    for (int side=-1;side<=1;side+=2) {
        int x=p.u+side*(r+2);
        astrolabeLine(x,p.v-3,x,p.v+3,ink);
        if (!open) astrolabeLine(x+side*3,p.v-3,x+side*3,p.v+3,ink);
    }
}
static void launchPlume(const View *v,int race,int length,unsigned tick);
static void corridorShip(int race,int dock,int target,int travel,unsigned frame) {
    int t=travel, x,y,scale,yaw,bank,mirror=fix[target].u<fix[dock].u;
    if (t<0) t=0; else if (t>FLIGHT_FRAMES) t=FLIGHT_FRAMES;
    /* Enter, hold a readable crossing, then shrink toward the optical gate. */
    if (t<32) {
        x=62+70*t/32; y=112-13*t/32; scale=180+90*t/32;
        yaw=28*256+3*256*t/32; bank=28+40*t/32;
    } else if (t<72) {
        int q=t-32;
        x=132+29*q/40; y=99-3*q/40; scale=270-20*q/40;
        yaw=31*256+2*256*q/40; bank=68-35*q/40;
    } else {
        int q=t-72;
        x=161+27*q/40; y=96+3*q/40; scale=250-140*q/40;
        yaw=33*256+3*256*q/40; bank=33-25*q/40;
    }
    if (mirror) { x=376-x; yaw=16*256-yaw; bank=-bank; }
    /* Includes the longest wake, wings, aureole and raised canopy. */
    int w=(64*scale+255)>>8, top=(52*scale+255)>>8, foot=(35*scale+255)>>8;
    if (x<1+w) x=1+w; else if (x>318-w) x=318-w;
    if (y<32+top) y=32+top; else if (y>149-foot) y=149-foot;
    View view={x,y,shipSin(yaw+2048),shipSin(yaw),scale,bank,0};
    launchPlume(&view,race,t<32?8:t<72?12:6,frame);
    drawHull(race,view,frame);
}
void plotRoute(int race,int dock,int target,int travel,unsigned frame) {
    static const unsigned char prev[PORTS]={ANCHORAGE,0,1,0,1,2,5,5};
    chartFixes(race);
    hullArtInit();
    if (travel>=0) { corridorShip(race,dock,target,travel,frame); return; }
    for(int i=0;i<PORTS;i++) {
        Point p=fix[i]; int r=radius[i]+2;
        int open=portOpen(race,i), selected=i==target;
        int ink=selected?(open?accent[race]:RGB(16,16,18)):
                         (open?RGB(12,23,24):RGB(6,9,12));
        linkPorts(prev[i],i,ink,selected && open ? frame+1 : 0);
        if (logbook.cleared[race]&(1<<i)) {
            stroke(p.u-3,p.v+r,p.u,p.v+r+2,RGB(11,31,22),370);
            stroke(p.u,p.v+r+2,p.u+5,p.v+r-3,RGB(11,31,22),370);
        }
        if (i==target) astrolabe(race,target,frame);
    }
    Point a=fix[dock];
    chartShip(race,a.u+4,a.v-11,130,28*256,frame);
}

/* Clip at the near plane; VDP1 clips the projected geometry to the raster.
   Caption and HUD panels must be opaque and drawn over the cinematic. */
static int cineClamp(int n,int lo,int hi) {
    return n<lo?lo:n>hi?hi:n;
}
/* Canonical endpoint order makes a shared edge intersect identically in both
   traversal directions. Endpoints exactly on the plane are already inside. */
static Vertex cineNear(Vertex a,Vertex b) {
    Vertex p;
    if (a.z>b.z) { Vertex t=a; a=b; b=t; }
    p.x=a.x+(b.x-a.x)*(64-a.z)/(b.z-a.z);
    p.y=a.y+(b.y-a.y)*(64-a.z)/(b.z-a.z);
    p.z=64;
    return p;
}
static int camX,camY,camRoll;
/* All authored sheets project at 64..688 (the last deck ends at 88+4*150).
   The SH-2 can look up Q14 focal lengths directly instead of dividing per vertex. */
#define FOCUS(z) ((120<<14)/(z))
#define FOCUS4(z) FOCUS(z),FOCUS(z+1),FOCUS(z+2),FOCUS(z+3)
#define FOCUS16(z) FOCUS4(z),FOCUS4(z+4),FOCUS4(z+8),FOCUS4(z+12)
#define FOCUS64(z) FOCUS16(z),FOCUS16(z+16),FOCUS16(z+32),FOCUS16(z+48)
static const Uint16 cineFocal[]={FOCUS64(64),FOCUS64(128),FOCUS64(192),FOCUS64(256),
    FOCUS64(320),FOCUS64(384),FOCUS64(448),FOCUS64(512),FOCUS64(576),FOCUS64(640)};
#undef FOCUS64
#undef FOCUS16
#undef FOCUS4
#undef FOCUS
static Vertex cineProject(Vertex v) {
    int x=v.x+camX,y=v.y+camY,k=cineFocal[v.z-64];
    Vertex p={160+(((x*32-((y*camRoll)>>3))*k+(1<<18))>>19),
              105+(((y*32+((x*camRoll)>>3))*k+(1<<18))>>19),v.z};
    return p;
}
static int outside(Vertex a,Vertex b,Vertex c,Vertex d) {
    return (a.x<0 && b.x<0 && c.x<0 && d.x<0) ||
           (a.y<0 && b.y<0 && c.y<0 && d.y<0) ||
           (a.x>319 && b.x>319 && c.x>319 && d.x>319) ||
           (a.y>223 && b.y>223 && c.y>223 && d.y>223);
}
static Vertex rowPoint(Vertex a,Vertex b,int row,int rows) {
    Vertex p={a.x+(b.x-a.x)*row/rows,a.y+(b.y-a.y)*row/rows,a.z+(b.z-a.z)*row/rows};
    return p;
}
static void sheetBand(const Vertex *al,const Vertex *ar,const Vertex *br,const Vertex *bl,
                      int material,int first,int rows,int light) {
    int depth=cineClamp(160+(al->z+br->z)/4,1,510);
    Vertex a=cineProject(*al),b=cineProject(*ar),c=cineProject(*br),d=cineProject(*bl);
    if (outside(a,b,c,d) || !area(a,b,c,d)) return;
    int size=yardSize[material],clut=yardAddr[material];
    textured(a,b,c,d,clut+32+first*((size>>8)*4),clut,(size&0xff00)|rows,depth,16+light);
}
/* Textured faces are ruled strips: A/B share one depth, D/C the other.
   Crop in SOURCE rows, keeping left/right and winding even when A/B are
   behind the eye. The fractional boundary row gets its own one-row command;
   neither the photo nor its Gouraud edge is remapped onto a leftover fan. */
static void sheet(Vertex a,Vertex b,Vertex c,Vertex d,int texture,int color) {
    int h=yardSize[texture]&255,dz=c.z-a.z;
    if (a.z<64 && c.z<64) return;
    int light=texture>=PETAL?6+(color&31)/4:8;
    int first=0,end=h;
    Vertex da=d,cb=c,ab=a,bb=b;
    if (a.z<64 || c.z<64) {
        int num=(64-a.z)*h;
        int row=num/dz,partial=num%dz;
        Vertex left=cineNear(a,d),right=cineNear(b,c);
        if (a.z<64) {
            first=row+(partial!=0);
            ab=partial?rowPoint(a,d,first,h):left;
            bb=partial?rowPoint(b,c,first,h):right;
            if (partial) sheetBand(&left,&right,&bb,&ab,texture,row,1,light);
        } else {
            end=row;
            da=partial?rowPoint(a,d,end,h):left;
            cb=partial?rowPoint(b,c,end,h):right;
            if (partial) sheetBand(&da,&cb,&right,&left,texture,row,1,light);
        }
    }
    if (end<=first) return;
    /* Fixed material-space midpoint reduces affine swimming on long deck and
       throat surfaces. It does not move or appear/disappear at a camera LOD. */
    int mid=h/2;
    if ((dz>=90 || dz<=-90) && first<mid && end>mid) {
        Vertex l={(a.x+d.x)>>1,(a.y+d.y)>>1,(a.z+d.z)>>1};
        Vertex r={(b.x+c.x)>>1,(b.y+c.y)>>1,(b.z+c.z)>>1};
        sheetBand(&ab,&bb,&r,&l,texture,first,mid-first,light);
        ab=l;bb=r;first=mid;
    }
    sheetBand(&ab,&bb,&cb,&da,texture,first,end-first,light);
}
static void cineQuad(Vertex a,Vertex b,Vertex c,Vertex d,int color,int texture) {
    if (texture>=0) { sheet(a,b,c,d,texture,color); return; }
    Vertex in[4],out[6],p[6];
    int count=0;
    int depth=cineClamp(160+(a.z+b.z+c.z+d.z)/8,1,510);
    in[0]=a; in[1]=b; in[2]=c; in[3]=d;
    for (int i=0;i<4;i++) {
        Vertex u=in[i],v=in[(i+1)&3];
        if (u.z>=64) out[count++]=u;
        if ((u.z<64 && v.z>64) || (u.z>64 && v.z<64))
            out[count++]=cineNear(u,v);
    }
    if (count<3) return;
    for (int i=0;i<count;i++) p[i]=cineProject(out[i]);
    if (count==3) p[3]=p[2];
    if (!outside(p[0],p[1],p[2],p[3]) && area(p[0],p[1],p[2],p[3])) {
        face(p[0],p[1],p[2],p[3],color,depth);
    }
    for (int i=4;i<count;i++) if (area(p[0],p[i-1],p[i],p[i]))
        face(p[0],p[i-1],p[i],p[i],color,depth);
}
static Vertex cinePoint(int x,int y,int z) {
    Vertex p={x,y,z}; return p;
}
/* Solid longitudinal platforms and inset machine plates, seen in perspective. */
static void slipSection(int z,unsigned tick,int section) {
    int far=z+150;
    int metal=RGB(8,13,17),edge=RGB(13,21,24);
    for (int side=-1;side<=1;side+=2) {
        int inner=side*94,outer=side*180;
        cineQuad(cinePoint(inner,42,far),cinePoint(outer,42,far),
                 cinePoint(outer,42,z),cinePoint(inner,42,z),metal,DECK);
        cineQuad(cinePoint(inner,42,far),cinePoint(inner,64,far),
                 cinePoint(inner,64,z),cinePoint(inner,42,z),edge,GIRDER);
        /* Paired inset runway lamps and their substantial mounting feet. */
        for (int j=0;j<2;j++) {
            int lamp=z+24+j*62;
            int glow=((tick/5+section*2+j)%8<2)?RGB(26,31,30):RGB(8,19,24);
            cineQuad(cinePoint(side*97,39,lamp),cinePoint(side*107,39,lamp),
                     cinePoint(side*107,39,lamp+18),cinePoint(side*97,39,lamp+18),
                     glow,-1);
        }
        /* Vertical baffles and dark recessed machinery bays. */
        cineQuad(cinePoint(side*120,-54,z),cinePoint(side*170,-54,z),
                 cinePoint(side*170,42,z),cinePoint(side*120,42,z),metal,GALLERY);
        cineQuad(cinePoint(side*112,-62,z),cinePoint(side*122,-62,z),
                 cinePoint(side*122,42,z),cinePoint(side*112,42,z),edge,-1);
        /* Chamfered uprights have a side and a recessed longitudinal return. */
        cineQuad(cinePoint(side*112,-62,z),cinePoint(side*104,-54,z+12),
                 cinePoint(side*104,34,z+12),cinePoint(side*112,42,z),metal,-1);
        cineQuad(cinePoint(side*104,-54,far),cinePoint(side*104,34,far),
                 cinePoint(side*104,34,z+12),cinePoint(side*104,-54,z+12),
                 RGB(5,9,13),GALLERY);
    }
    cineQuad(cinePoint(-122,-62,z),cinePoint(122,-62,z),
             cinePoint(122,-53,z),cinePoint(-122,-53,z),edge,GIRDER);
    cineQuad(cinePoint(-122,-62,z),cinePoint(-110,-72,z+12),
             cinePoint(110,-72,z+12),cinePoint(122,-62,z),metal,-1);
    cineQuad(cinePoint(-110,-72,z+12),cinePoint(-110,-72,z+25),
             cinePoint(110,-72,z+25),cinePoint(110,-72,z+12),
             RGB(5,9,13),-1);
    cineQuad(cinePoint(-78,-53,z-1),cinePoint(78,-53,z-1),
             cinePoint(78,-50,z-1),cinePoint(-78,-50,z-1),
             RGB(16,27,28),-1);
}
static void irisRing(int z,int ring,unsigned tick) {
    int breakup=tick>48?(int)(tick-48):0;
    for (int i=0;i<12;i++) {
        int a=i*32*256/12+(int)tick*256/14+ring*3*256;
        int b=(i+1)*32*256/12+(int)tick*256/14+ring*3*256;
        int spin=(int)tick*256/6+(i*7+ring*5)*256;
        int tilt=shipSin(spin)*(breakup<30?breakup:30)/640;
        int spread=breakup*(1+i%3)/5;
        int inner=76+spread,outer=103+spread;
        int ca=shipSin(a+8*256),sa=shipSin(a);
        int cb=shipSin(b+8*256),sb=shipSin(b);
        int light=(ca+cb-sa-sb+1024)/256;
        Vertex p=cinePoint(ca*inner/256,sa*inner/256,z-tilt);
        Vertex q=cinePoint(ca*outer/256,sa*outer/256,z+tilt);
        Vertex r=cinePoint(cb*outer/256,sb*outer/256,z+tilt);
        Vertex s=cinePoint(cb*inner/256,sb*inner/256,z-tilt);
        int col=RGB(10+light*2,8+light,10+light/2);
        cineQuad(q,r,s,p,col,PETAL);
        /* Thick, illuminated inner bevel exposes the fragment's depth. */
        Vertex u=cinePoint(ca*(inner+7)/256,sa*(inner+7)/256,z+18-tilt);
        Vertex v=cinePoint(cb*(inner+7)/256,sb*(inner+7)/256,z+18-tilt);
        cineQuad(p,s,v,u,RGB(16+light*2,11+light,9+light/2),-1);
        if (breakup) {
            /* The fractured radial edge recedes with the same plate. */
            Vertex w=cinePoint(ca*(outer-4)/256,sa*(outer-4)/256,z+18+tilt);
            cineQuad(p,q,w,u,RGB(12,9,11),-1);
        }
    }
}
/* The flight deck is solid under the aircraft. The two catapult jaws part
   before the camera accelerates; their light runs toward the bay opening. */
static void launchDeck(int z,int section,unsigned tick) {
    if (z+150<64) return;
    slipSection(z,tick,section);
    int far=z+150;
    for (int s=-1;s<=1;s+=2) {
        cineQuad(cinePoint(0,45,far),cinePoint(s*94,45,far),
                 cinePoint(s*94,45,z),cinePoint(0,45,z),RGB(6,9,11),DECK);
        int rail=s*24;
        cineQuad(cinePoint(rail,44,z),cinePoint(rail,44,far),
                 cinePoint(rail+s*3,44,far),cinePoint(rail+s*3,44,z),
                 tick<22?RGB(21,12,4):RGB(8,21,22),-1);
        int lamp=z+((tick*5+section*31)&63);
        cineQuad(cinePoint(rail,43,lamp),cinePoint(rail,43,lamp+21),
                 cinePoint(rail+s*3,43,lamp+21),cinePoint(rail+s*3,43,lamp),
                 tick<22?RGB(31,20,5):RGB(22,31,30),-1);
    }
}
static void bayDoors(unsigned tick) {
    int gap=tick<8?0:cineClamp(((int)tick-8)*4,0,127);
    if (gap>115) return;
    for (int s=-1;s<=1;s+=2) {
        int edge=s*gap,far=s*130,z=310;
        cineQuad(cinePoint(edge,-65,z),cinePoint(far,-65,z),
                 cinePoint(far,44,z),cinePoint(edge,44,z),RGB(5,8,12),GALLERY);
        cineQuad(cinePoint(edge,-65,z-1),cinePoint(edge+s*4,-65,z-1),
                 cinePoint(edge+s*4,44,z-1),cinePoint(edge,44,z-1),RGB(30,19,6),-1);
    }
}
static void launchPlume(const View *v,int race,int length,unsigned tick) {
    static const Uint16 shell[]={RGB(5,17,25),RGB(22,12,5),RGB(13,6,21)};
    static const Uint16 glow[]={RGB(11,28,31),RGB(31,23,10),RGB(28,13,26)};
    static const Uint16 hot[]={RGB(27,31,31),RGB(31,30,22),RGB(31,26,24)};
    for (int s=-1;s<=1;s+=2) {
        int x=race==0?-32:race==1?-25:-23;
        int y=s*(race==0?18:race==1?21:8), z=race==1?2:0;
        int tip=x-length-((tick+s+2)&3);
        surface(v,x,y-3,z,x,y+3,z,tip+3,y+1,z,tip,y,z,shell[race]);
        surface(v,x,y,z+3,x,y,z-3,tip,y,z,tip,y,z,glow[race]);
        surface(v,x-1,y-2,z+1,x-1,y+2,z+1,x-length/2,y,z+1,x-length/2,y,z+1,hot[race]);
    }
}
static void launchCraft(int race,int x,int y,int scale,int yaw,int tilt,int power,unsigned tick) {
    View view={x,y,shipSin(yaw+2048),shipSin(yaw),scale,tilt,216};
    if (power) launchPlume(&view,race,power,tick);
    drawHull(race,view,tick);
}

/* Totality: a real patrol crosses the painted canyon under the eclipse.
   Race and direction change only out of frame; the prompt never moves. */
void openingPatrol(unsigned tick) {
    unsigned clock=tick+154, pass=clock>>9, u=clock&511;
    int race=pass%3, x=(pass&1)?415-(int)u:(int)u-96;
    for (int i=0;i<3;i++) {
        int a=((int)(tick&1023)*8+i*2671)&8191;
        int dx=shipSin(a+2048),dy=shipSin(a);
        int sx=236+((36*dx+128)>>8), sy=66+((36*dy+128)>>8);
        stroke(sx,sy,sx-(dy>>7),sy+(dx>>7),RGB(31,25,16),501);
    }
    if (x < -52 || x > 372) return;
    int bank=shipSin((int)(tick&255)*32), rise=shipSin((int)u*16);
    int y=122-(x>>5)+(rise>>6), yaw=(pass&1)?4224:96;
    hullArtInit();
    /* The rising near nacelle shows the bank from the ground, rather than
       sliding a pre-rendered profile over the matte. */
    launchCraft(race,x,y,212+(rise>>4),yaw+(bank>>1),48+(bank>>1),
                12+(shipSin((int)(tick&31)*256)>>7),tick);
}
/* One world-space installation, not an enlargement of a fleet ship. All
   exterior surfaces sort in a band behind the departing courier. */
static void clad(const View *v,int material,Vertex a,Vertex b,Vertex c,Vertex d) {
    a=projectShip(v,a.x,a.y,a.z); b=projectShip(v,b.x,b.y,b.z);
    c=projectShip(v,c.x,c.y,c.z); d=projectShip(v,d.x,d.y,d.z);
    int addr=yardAddr[material];
    textured(a,b,c,d,addr+32,addr,yardSize[material],
             260-(a.z+b.z+c.z+d.z)/8,27);
}
#define P(x,y,z) (Vertex){x,y,z}
static View component(const View *v,int x,int y,int z) {
    int cross=x*v->sn+y*v->cs,up=z*256+y*v->bank;
    View q=*v;
    q.originX+=(x*v->cs-y*v->sn)*v->scale;
    q.originY+=(cross-2*up)*v->scale;
    q.originZ+=cross+up;
    return q;
}
#include "court_yard.inc"
#include "choir_yard.inc"
static void unionCarrier(int t,unsigned tick) {
    static const Rib keel[]={{-94,0,-2,13,6},{-81,0,-3,24,13},{-49,0,-3,28,15},
        {8,0,-4,27,14},{62,0,-3,22,11},{88,0,-1,13,6},{94,0,-1,5,3}};
    static const Rib boom[]={{-85,0,4,4,4},{-72,0,4,8,6},{-38,0,4,8,6},
        {23,0,4,7,6},{75,0,5,5,4},{102,0,6,2,2}};
    static const Rib tower[]={{-66,0,13,5,4},{-57,0,16,10,10},{-30,0,17,9,10},
        {-17,0,15,7,5},{-11,0,13,4,2}};
    static const Rib bridge[]={{-57,0,27,7,2},{-54,0,28,11,4},{-39,0,28,10,4},{-31,0,27,4,2}};
    int yaw=29*256+t*6,scale=300-t/8;
    View v={158-t/12,135-t/9,shipSin(yaw+2048),shipSin(yaw),scale,10,-280};
    hull(&v,keel,7,0,engine,ENGINE);
    hull(&v,tower,5,-14,engine,ENGINE); hull(&v,bridge,4,-14,glass[0],GLASS0);
    for (int s=-1;s<=1;s+=2) {
        hull(&v,boom,6,s*24,engine,ENGINE);
        for (int j=0;j<3;j++) {
            int a=-70+46*j,b=a+46;
            clad(&v,DECK,P(a,2*s,11),P(b,2*s,11),P(b,20*s,11),P(a,20*s,11));
            clad(&v,GALLERY,P(a,30*s,8),P(b,30*s,8),P(b,30*s,-2),P(a,30*s,-2));
        }
        /* Long raised optical lane and pairs of thermal radiators aft. */
        surface(&v,-66,s*4,12,74,s*4,12,77,s*6,12,-66,s*6,12,accent[0]);
        for (int j=0;j<3;j++) {
            int bx=-72+j*12;
            clad(&v,GIRDER,P(bx,s*25,4),P(bx+9,s*25,4),P(bx+6,s*38,0),P(bx-7,s*38,0));
        }
        surface(&v,-86,s*19,4,-87,s*29,4,-98,s*25,3,-100,s*24,3,RGB(9,20,26));
    }
    clad(&v,BAY_MARK,P(28,30,8),P(57,28,8),P(57,28,-3),P(28,30,-3));
    clad(&v,GIRDER,P(-56,-3,25),P(-30,-3,25),P(-30,-3,21),P(-56,-3,21));
    surface(&v,-70,-16,16,-65,-16,36,-64,-16,36,-65,-16,16,RGB(12,17,19));
    surface(&v,-74,-16,31,-59,-16,31,-59,-16,32,-74,-16,32,RGB(19,23,21));
    /* Island mast, lit sweep scanner and the small scale-giving bridge row. */
    surface(&v,-53,-14,30,-51,-14,45,-49,-14,45,-49,-14,30,RGB(16,21,22));
    int sweep=shipSin(t*110)/32;
    surface(&v,-52-sweep,-17,40,-52+sweep,-10,40,-50+sweep,-10,43,-50-sweep,-17,43,RGB(24,19,12));
    for (int j=0;j<4;j++) {
        int a=-55+j*5;
        surface(&v,a,-3,26,a+3,-3,26,a+3,-3,28,a,-3,28,RGB(13,28,26));
    }
    int u=t*256/(SORTIE_FRAMES-SORTIE_CLEAR-1),e=u*u>>8;
    int x=161+(65*u>>8),y=108-(34*u>>8)-shipSin(u*13)/15;
    launchCraft(0,x,y,150+(178*e>>8),27*256+u*4,
                -28+shipSin(u*23)/3,14+(u>>4),tick);
}
#undef P
static void departure(int race,int t) {
    if (t>=SORTIE_CLEAR) {
        int shot=t-SORTIE_CLEAR;
        if (!race) unionCarrier(shot,t);
        else if (race==1) courtCarrier(shot,t);
        else choirCarrier(shot,t);
        return;
    }
    if (race==1) { courtBerth(t); return; }
    if (race==2) { choirBerth(t); return; }
    int burn=t>SORTIE_RELEASE?t-SORTIE_RELEASE:0;
    int travel=burn?18+burn*burn/5:t/2;
    camX=burn?18-burn/2:20-t/5; camY=burn?9-burn/12:9;
    camRoll=burn?shipSin(burn*78)/12:-9;
    for (int i=-1;i<4;i++) launchDeck(88+i*150-travel,i+1,t);
    if (!burn) bayDoors(t);
    int yaw=burn?28*256-cineClamp(burn*19,0,820):30*256-t*13;
    int scale=burn?596-burn*6:616-t/2, y=burn?104-burn/3:106;
    int x=burn?132+burn/2:121+t/3;
    launchCraft(race,x,y,scale,yaw,burn?shipSin(burn*69)/4:16,
                burn?14+burn/3:t>=21?4:0,t);
    if (t<SORTIE_RELEASE) {
        /* Clamps are attached to the deck, not the ship. Pivot the fork
           heads down as their pistons retract away from the hull. */
        int r=cineClamp(t-12,0,22);
        for (int s=-1;s<=1;s+=2) {
            int px=128+s*(42+r*2),py=126+r/2;
            Vertex a={px+s*4,py+20,0},b={px+s*12,py+20,0};
            Vertex c={px+s*4,py,0},d={px-s*4,py,0};
            face(a,b,c,d,RGB(14,16,16),116);
            face(d,c,(Vertex){px+s*3,py-9,0},(Vertex){px-s*7,py-7,0},RGB(26,17,5),115);
            stroke(px+s*5,py+16,px,py+2,RGB(22,25,23),114);
        }
    }
}
void cinematic(int race,int scene,unsigned tick) {
    unsigned last=(scene?CINE_FRAMES:SORTIE_FRAMES)-1;
    if (tick>last) tick=last;
    hullArtInit();
    if (!scene) {
        departure(race,(int)tick);
    } else {
        camX=shipSin((int)tick*39)/12;
        camY=shipSin((int)tick*27)/30;
        camRoll=shipSin((int)tick*50)/8;
        int ascent=tick>105?(int)tick-105:0;
        for (int i=0;i<3;i++) {
            int z=170+i*155-(int)tick*3;
            if (z+30>=64) irisRing(z,i,tick);
        }
        int x=117+shipSin((int)tick*256/7)/8+(int)tick/3;
        int y=117-ascent/2+shipSin((int)tick*256/9)/32;
        int scale=430+(int)tick/2;
        drawShip(race,x,y,scale,24*256+(int)tick*256/21,
                 shipSin((int)tick*256/5+1024)/3,tick);
    }
}

/* Station portraits flank a projected navigation instrument. */
static void transitPoly(int x,int y,int u,int v,int w,int z,int a,int b,int col,int depth) {
    face((Vertex){x,y,0},(Vertex){u,v,0},(Vertex){w,z,0},(Vertex){a,b,0},col,depth);
}
void transitBridge(int race,unsigned tick) {
    static const Uint16 uniform[]={RGB(11,17,19),RGB(18,13,20),RGB(10,18,15)};
    static const Uint16 trim[]={RGB(27,19,8),RGB(28,23,13),RGB(17,28,17)};
    int charge=cineClamp((int)tick-30,0,85), pulse=(int)(tick/5)%6;
    int radius=25-charge/9, phase=(int)tick*45;
    /* Planet, orbit and ship vector sit between the two real crew stations. */
    for (int i=0;i<16;i++) {
        int a=i*512, b=(i+1)*512;
        int x=160+shipSin(a+2048)*radius/256;
        int y=90+shipSin(a)*radius/512;
        int u=160+shipSin(b+2048)*radius/256;
        int v=90+shipSin(b)*radius/512;
        stroke(x,y,u,v,trim[race],174);
    }
    stroke(160-radius-7,90,160+radius+7,90,uniform[race],175);
    stroke(160,90-radius/2-7,160,90+radius/2+7,uniform[race],175);
    for (int i=0;i<3;i++) {
        int a=phase+i*2730;
        int x=160+shipSin(a+2048)*(radius+8)/256;
        int y=90+shipSin(a)*(radius+8)/512;
        stroke(x-2,y,x+2,y,trim[race],173);
    }
    stroke(150,101,160,77,trim[race],172);
    stroke(160,77,170,101,trim[race],172);
    stroke(150,101,160,97,trim[race],172);
    stroke(160,97,170,101,trim[race],172);
    /* Converging window streaks intensify with the common drive charge. */
    for (int i=0;i<8;i++) {
        int x=111+(i*37+(int)tick*(1+charge/28))%98;
        int y=43+(i*23+(int)tick*(1+charge/42))%25;
        int dx=(x-160)*(4+charge/10)/64;
        int dy=(y-88)*(4+charge/10)/64;
        stroke(x,y,x-dx,y-dy,trim[race],192);
    }
    transitPoly(14,135,306,135,320,181,0,181,uniform[race],160);
    transitPoly(36,137,284,137,299,158,21,158,RGB(3,8,10),155);
    for (int i=0;i<12;i++) {
        int x=42+i*20;
        transitPoly(x,143,x+12,143,x+12,147,x,147,
                    i<pulse+6?trim[race]:uniform[race],150);
    }
    for (int i=0;i<3;i++) {
        int x=54+i*86;
        stroke(x,153,x+24,153,trim[race],149);
        stroke(x+12,150,x+12,157,trim[race],149);
    }
    if (tick>115) {
        int n=(tick-115)*3;
        if (n>92) n=92;
        transitPoly(160-n,35,160+n,35,160+n,38,160-n,38,trim[race],148);
    }
}
/* World-space footprints follow the landing ship and sample the relief at
   each corner, rather than leaving a screen-space diamond under every hull. */
static void landingShadowQuad(int u,int v,int x0,int y0,int x1,int y1,
                              int x2,int y2,int x3,int y3) {
    Point a=project(u+x0,v+y0,1), b=project(u+x1,v+y1,1);
    Point c=project(u+x2,v+y2,1), d=project(u+x3,v+y3,1);
    face((Vertex){a.u,a.v,0},(Vertex){b.u,b.v,0},
         (Vertex){c.u,c.v,0},(Vertex){d.u,d.v,0},PLANET_GLASS_SHADOW,470);
}
static void landingShadow(int race,int u,int v) {
    if (race==0) {
        landingShadowQuad(u,v,-22,-4,12,-5,25,0,12,5);
        landingShadowQuad(u,v,-17,-4,-24,-19,-14,-18,8,-4);
        landingShadowQuad(u,v,8,4,-14,18,-24,19,-17,4);
    } else if (race==1) {
        landingShadowQuad(u,v,-21,-18,2,-9,23,0,-14,0);
        landingShadowQuad(u,v,-14,0,23,0,2,9,-21,18);
        landingShadowQuad(u,v,-3,-4,10,-5,25,0,10,5);
    } else {
        landingShadowQuad(u,v,-18,-4,-22,-18,-8,-20,13,-3);
        landingShadowQuad(u,v,13,3,-8,20,-22,18,-18,4);
        landingShadowQuad(u,v,-17,-4,9,-6,23,0,9,6);
    }
}

void transitLanding(int race,int u,int v,unsigned tick) {
    int t=tick>LANDING_FRAMES?LANDING_FRAMES:(int)tick;
    int left=LANDING_FRAMES-t;
    int ease=left*left;
    int height=ease*90/(LANDING_FRAMES*LANDING_FRAMES);
    int approach=u-120*ease/(LANDING_FRAMES*LANDING_FRAMES);
    Point p=project(approach,v,0), site=project(u,v,0);
    landingShadow(race,approach,v);
    if (t>65 && t<LANDING_FRAMES) {
        int strength=t<105?t-65:LANDING_FRAMES-t;
        int spread=8+(t-65)/3, len=5+strength/3;
        transitPoly(site.u-spread,site.v+3,site.u-spread-len,site.v+1,
                    site.u-spread-len,site.v+3,site.u-spread,site.v+6,PLANET_GLASS_WAKE,460);
        transitPoly(site.u+spread,site.v+3,site.u+spread+len,site.v+1,
                    site.u+spread+len,site.v+3,site.u+spread,site.v+6,PLANET_GLASS_WAKE,460);
    }
    hullArtInit();
    drawShip(race,p.u,p.v-height-12,240-60*ease/(LANDING_FRAMES*LANDING_FRAMES),
             30*256-1024*ease/(LANDING_FRAMES*LANDING_FRAMES),
             12+shipSin(tick*40)*left/(LANDING_FRAMES*4),tick);
}
void transitReveal(int race,unsigned tick) {
    int t=tick>REVEAL_FRAMES?REVEAL_FRAMES:(int)tick;
    int left=REVEAL_FRAMES-t;
    int amount=left*left;
    if (!left) {
        slScrPosNbg0(0,0);
        slScrWindowModeNbg0(0);
        return;
    }
    slScrWindowModeNbg0(win0_IN);
    if (race==0) {
        int x=319*amount/(REVEAL_FRAMES*REVEAL_FRAMES);
        slScrPosNbg0(((512-x)&511)*65536,0);
        slScrWindow0(x,0,319,223);
        stroke(x,0,x,223,RGB(23,16,7),99);
    } else if (race==1) {
        int x=159*amount/(REVEAL_FRAMES*REVEAL_FRAMES);
        int y=20*amount/(REVEAL_FRAMES*REVEAL_FRAMES);
        slScrPosNbg0(0,((256-y)&255)*65536);
        slScrWindow0(x,y,319-x,223);
        stroke(x,30,x/2,112,RGB(24,20,12),99);
        stroke(x/2,112,x,190,RGB(24,20,12),99);
        stroke(319-x,30,319-x/2,112,RGB(24,20,12),99);
        stroke(319-x/2,112,319-x,190,RGB(24,20,12),99);
    } else {
        int x=319*amount/(REVEAL_FRAMES*REVEAL_FRAMES);
        slScrPosNbg0(x*65536,0);
        slScrWindow0(0,0,319-x,223);
        for (int i=0;i<6;i++) {
            int y=20+i*37, reach=(left*(i%3+2))/3;
            stroke(319-x,y,319-x-reach,y+12,RGB(12,22,14),99);
        }
    }
}
