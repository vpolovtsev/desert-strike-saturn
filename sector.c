#include "display.h"
#include "sector.h"

extern const unsigned char sectorPlate[];
static void hullArtInit(void);

void sectorBackdrop(void) {
    hullArtInit();

    const unsigned char *p = sectorPlate + 512;
    /* assets.s aligns the packed big-endian RGB555 table for direct SH-2 reads. */
    const Uint16 *colors = (const Uint16 *)sectorPlate;
    for (int y = 0; y < 224; y++) {
        volatile Uint16 *v = (volatile Uint16 *)VDP2_VRAM_A0 + y*512;
        for (int x = 0; x < 320;) {
            int tag = *p++, n = (tag & 127) + 1;
            x += n;
            if (tag & 128) {
                Uint16 c = colors[*p++];
                do { *v++ = c; } while (--n);
            } else do { *v++ = colors[*p++]; } while (--n);
        }
    }
}

/* Chart coordinates follow tools/sector_art.py; anchorage is the last fix. */
static const Point fix[] = {{64,84},{159,63},{264,73},{109,126},{218,124},
                            {44,126},{203,74},{286,121},{20,114}};
static const int radius[] = {19,21,26,14,16,12,12,12,4};
static const int sine[32] = {0,50,98,142,181,213,237,251,256,251,237,213,181,142,98,50,
                             0,-50,-98,-142,-181,-213,-237,-251,-256,-251,-237,-213,-181,-142,-98,-50};
typedef struct { int x,y,z; } Vertex;
static void face(Vertex a, Vertex b, Vertex c, Vertex d, int color, int depth) {
    SPRITE q = {0}; q.CTRL=4; q.PMOD=0xc0; q.COLR=color;
    q.XA=a.x-160; q.YA=a.y-112; q.XB=b.x-160; q.YB=b.y-112;
    q.XC=c.x-160; q.YC=c.y-112; q.XD=d.x-160; q.YD=d.y-112;
    slSetSprite(&q,depth*65536);
}
static void stroke(int x,int y,int u,int v,int col,int depth) {
    SPRITE q={0}; q.CTRL=6; q.PMOD=0xc0; q.COLR=col;
    q.XA=x-160; q.YA=y-112; q.XB=u-160; q.YB=v-112;
    slSetSprite(&q,depth*65536);
}

typedef struct { int x,y,cs,sn,scale,bank; } View;
static Vertex projectShip(const View *v,int x,int y,int z) {
    int cross=(x*v->sn+y*v->cs)>>8, up=z+((y*v->bank)>>8);
    Vertex p={v->x+(((x*v->cs-y*v->sn)*v->scale)>>16),
              v->y+(((cross-up*2)*v->scale)>>9),cross+up};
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
typedef char HullVramBounds[(HULL_VRAM%8 == 0 && HULL_CLUT%8 == 0 &&
                             HULL_END <= 0x68000) ? 1 : -1];
enum { SKIN0, SKIN1, SKIN2, GLASS0, GLASS1, GLASS2, GOLD, ENGINE };
static void hullFace(Vertex a,Vertex b,Vertex c,Vertex d,int pattern,int palette,int depth) {
    SPRITE q={0}; q.CTRL=2; q.PMOD=0x88;
    q.SRCA=(HULL_VRAM+pattern*128)/8;
    q.COLR=(HULL_CLUT+palette*32)/8;
    q.SIZE=(2<<8)|16;
    q.XA=a.x-160; q.YA=a.y-112; q.XB=b.x-160; q.YB=b.y-112;
    q.XC=c.x-160; q.YC=c.y-112; q.XD=d.x-160; q.YD=d.y-112;
    slSetSprite(&q,depth*65536);
}
static int hullPattern(int material,int section,int facet) {
    if (material==ENGINE) return 3;
    if (material>=GLASS0 && material<=GLASS2) return 2;
    if (material==SKIN2) return 6+((section+facet)&1);
    if (material==SKIN1 || material==GOLD) return 4+((section+facet)&1);
    return (section+facet)&1;
}

static int facing(Vertex a,Vertex b,Vertex c) {
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)>0;
}
static void panel3(Vertex a,Vertex b,Vertex c,Vertex d,int color,int twoSided) {
    if (!facing(a,b,d)) {
        if (!twoSided || !facing(d,c,a)) return;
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
        if (facing(a,b,d)) hullFace(a,b,c,d,pattern,palette,260-(a.z+b.z+c.z+d.z)/8);
        if (rear) { b=f; c=a; d=r[0]; a=e; }
        else { a=e; b=f; c=r[4]; d=r[5]; }
        if (facing(a,b,d)) hullFace(a,b,c,d,pattern,palette,260-(a.z+b.z+c.z+d.z)/8);
    }
}
static void hull(const View *v,const Rib *r,int count,int offset,Finish coat,int material) {
    Vertex ring[2][6];
    for (int j=0;j<count;j++) {
        Vertex *next=ring[j&1];
        ringAt(v,&r[j],offset,next);
        if (!j) { cap(next,1,coat.belly,material,v->scale>180); continue; }
        Vertex *prev=ring[(j-1)&1];
        for (int k=0;k<6;k++) {
            Vertex a=prev[k],b=next[k],c=next[(k+1)%6],d=prev[(k+1)%6];
            if (!facing(a,b,d)) continue;
            /* A fixed light above and to the left moves across the turning
               facets, rather than tinting the entire ship by faction. */
            int light=k==0 ? 2 : k==3 ? -2 :
                ((k==1 || k==2 ? v->cs : -v->cs)+v->sn/2)/128;
            int shade=light>=2?0:light>=0?1:light>=-1?2:3;
            int ink=shade==0?coat.top:shade==1?coat.side:shade==2?coat.trim:coat.belly;
            int depth=260-(a.z+b.z+c.z+d.z)/8;
            if (v->scale>180)
                hullFace(a,b,c,d,hullPattern(material,j,k),material*4+shade,depth);
            else face(a,b,c,d,ink,depth);
        }
        if (j==count-1) cap(next,0,coat.side,material,v->scale>180);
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
    initialized=1;
}
static void surface(const View *v,int x1,int y1,int z1,int x2,int y2,int z2,
                    int x3,int y3,int z3,int x4,int y4,int z4,int color) {
    panel3(projectShip(v,x1,y1,z1),projectShip(v,x2,y2,z2),
           projectShip(v,x3,y3,z3),projectShip(v,x4,y4,z4),color,1);
}
static void drawShip(int race,int x,int y,int scale,int yaw,int tilt,unsigned frame) {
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
    View v={x,y,sine[(yaw+8)&31],sine[yaw&31],scale,tilt};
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
        }
        /* A segmented, free-standing aureole around the raised bridge. */
        for (int i=0;i<32;i+=2) {
            Vertex a=projectShip(&v,sine[(i+8)&31]*17/256,sine[i]*13/256,14);
            Vertex b=projectShip(&v,sine[(i+10)&31]*17/256,sine[(i+2)&31]*13/256,14);
            stroke(a.x,a.y,b.x,b.y,gold.top,260-(a.z+b.z)/4);
        }
    } else {
        /* Unequal swept fins make the Choir readable even in silhouette. */
        surface(&v,-24,-7,0,-30,-27,1,-10,-30,2,18,-8,2,skin[2].side);
        surface(&v,-22,7,0,-27,23,-1,-7,25,1,20,8,2,skin[2].trim);
        for (int side=-1;side<=1;side+=2) {
            int tip=side<0?27:23;
            for (int j=0;j<3;j++) {
                int bx=-20+j*8;
                surface(&v,bx,side*8,3,bx-5,side*(tip-3),2,
                        bx-3,side*(tip-3),2,bx+2,side*8,3,skin[2].top);
            }
            hull(&v,gland,4,side*9,glass[2],GLASS2);
        }
    }
}
void fleetShip(int race,unsigned frame) {
    drawShip(race,162,89,635,(frame/10)&31,40+sine[(frame/4)&31]/4,frame);
}
static void linkPorts(int a,int b,int open,unsigned frame) {
    Point p=fix[a],q=fix[b]; int color=open?RGB(12,23,24):RGB(6,9,12);
    for (int t=0;t<32;t+=2) {
        int x=p.u+(q.u-p.u)*t/32,y=p.v+(q.v-p.v)*t/32;
        int u=p.u+(q.u-p.u)*(t+1)/32,v=p.v+(q.v-p.v)*(t+1)/32;
        int blocked=0;
        for (int i=0;i<PORTS+1;i++) {
            int dx=x-fix[i].u,dy=y-fix[i].v;
            int ex=u-fix[i].u,ey=v-fix[i].v;
            if (dx*dx+dy*dy<radius[i]*radius[i] ||
                ex*ex+ey*ey<radius[i]*radius[i]) { blocked=1; break; }
        }
        if (!blocked) stroke(x,y,u,v,
               open && ((frame/4)&30)==(unsigned)t ? RGB(28,31,26) : color,390);
    }
}
void plotRoute(int race,int dock,int target,int travel,unsigned frame) {
    static const unsigned char prev[PORTS]={ANCHORAGE,0,1,0,1,2,5,5};
    for(int i=0;i<PORTS;i++) {
        Point p=fix[i]; int r=radius[i]+2;
        linkPorts(prev[i],i,portOpen(race,i),frame);
        if (logbook.cleared[race]&(1<<i)) {
            stroke(p.u-3,p.v+r,p.u,p.v+r+2,RGB(11,31,22),370);
            stroke(p.u,p.v+r+2,p.u+5,p.v+r-3,RGB(11,31,22),370);
        }
        if(i!=target) continue;
        int ink=portOpen(race,i)?RGB(31,23,11):RGB(18,15,17);
        r+=((frame/24)&1);
        for(int side=-1;side<=1;side+=2) {
            stroke(p.u+side*r,p.v-5,p.u+side*r,p.v+5,ink,370);
            stroke(p.u+side*r,p.v-5,p.u+side*(r-3),p.v-7,ink,370);
            stroke(p.u+side*r,p.v+5,p.u+side*(r-3),p.v+7,ink,370);
        }
    }
    Point a=fix[dock],b=fix[target];
    if (travel<0) { drawShip(race,a.u+4,a.v-11,130,28,36,frame); return; }
    int t=travel*256/FLIGHT_FRAMES, arch=(t*(256-t))>>8;
    int mix=t*t*(768-2*t)>>16, swell=arch*arch>>6;
    int scale=130+swell*6;
    int x=a.u+(b.u-a.u)*mix/256+((160-(a.u+b.u)/2)*swell>>6);
    int y=a.v+(b.v-a.v)*mix/256-11-swell/2;
    /* Reserve the lower briefing panel for text throughout the enlarged pass. */
    int ceiling=153-(scale*64>>9);
    if (y>ceiling) y=ceiling;
    drawShip(race,x,y,scale,((b.u<a.u?16:0)+28+(travel*8/FLIGHT_FRAMES))&31,
             36,frame);
}

/* Cinematic camera looks down +Z. Clip at the near plane before projecting,
   then confine the projected geometry to the caption-safe stage. */
static int cineClamp(int n,int lo,int hi) {
    return n<lo?lo:n>hi?hi:n;
}
static Vertex cineNear(Vertex a,Vertex b) {
    Vertex p;
    int dz=b.z-a.z;
    p.x=a.x+(b.x-a.x)*(64-a.z)/dz;
    p.y=a.y+(b.y-a.y)*(64-a.z)/dz;
    p.z=64;
    return p;
}
/* A small per-frame cache shares reciprocals across coplanar machinery. */
static int cineZ[64],cineInv[64];
static int cineReciprocal(int z) {
    int slot=z&63;
    if (cineZ[slot]!=z) {
        cineZ[slot]=z;
        cineInv[slot]=32768/z;
    }
    return cineInv[slot];
}
static void cineQuad(Vertex a,Vertex b,Vertex c,Vertex d,int color,int texture) {
    Vertex in[4],out[5],p[5];
    int count=0,depth=0,xmin=32767,xmax=-32767,ymin=32767,ymax=-32767;
    in[0]=a; in[1]=b; in[2]=c; in[3]=d;
    for (int i=0;i<4;i++) {
        Vertex u=in[i],v=in[(i+1)&3];
        if (u.z>=64) out[count++]=u;
        if ((u.z>=64)!=(v.z>=64)) out[count++]=cineNear(u,v);
    }
    if (count<3) return;
    for (int i=0;i<count;i++) {
        int inv=cineReciprocal(out[i].z);
        int x=160+((out[i].x*inv*120)>>15);
        int y=105+((out[i].y*inv*120)>>15);
        if (x<xmin) xmin=x; if (x>xmax) xmax=x;
        if (y<ymin) ymin=y; if (y>ymax) ymax=y;
        p[i].x=cineClamp(x,0,319); p[i].y=cineClamp(y,23,186);
        p[i].z=out[i].z;
        depth+=out[i].z;
    }
    if (xmax<0 || xmin>319 || ymax<23 || ymin>186) return;
    depth=cineClamp(160+depth/(count*2),1,510);
    if (count==3) p[3]=p[2];
    if (texture>=0)
        hullFace(p[0],p[1],p[2],p[3],texture,ENGINE*4+1,depth);
    else face(p[0],p[1],p[2],p[3],color,depth);
    if (count==5) face(p[0],p[3],p[4],p[4],color,depth);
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
        cineQuad(cinePoint(inner,42,z),cinePoint(outer,42,z),
                 cinePoint(outer,42,far),cinePoint(inner,42,far),metal,-1);
        cineQuad(cinePoint(inner,42,z),cinePoint(inner,78,z),
                 cinePoint(inner,78,far),cinePoint(inner,42,far),edge,-1);
        cineQuad(cinePoint(side*115,40,z+12),cinePoint(side*164,40,z+12),
                 cinePoint(side*164,40,far-12),cinePoint(side*115,40,far-12),
                 metal,3);
        /* Paired inset runway lamps and their substantial mounting feet. */
        for (int j=0;j<2;j++) {
            int lamp=z+24+j*62;
            int glow=((tick/7+section+j)&1)?RGB(20,30,31):RGB(8,19,24);
            cineQuad(cinePoint(side*97,39,lamp),cinePoint(side*107,39,lamp),
                     cinePoint(side*107,39,lamp+18),cinePoint(side*97,39,lamp+18),
                     glow,-1);
        }
        /* Vertical baffles and dark recessed machinery bays. */
        cineQuad(cinePoint(side*120,-54,z),cinePoint(side*170,-54,z),
                 cinePoint(side*170,42,z),cinePoint(side*120,42,z),metal,3);
        cineQuad(cinePoint(side*112,-62,z),cinePoint(side*122,-62,z),
                 cinePoint(side*122,42,z),cinePoint(side*112,42,z),edge,-1);
    }
    cineQuad(cinePoint(-122,-62,z),cinePoint(122,-62,z),
             cinePoint(122,-53,z),cinePoint(-122,-53,z),edge,-1);
    cineQuad(cinePoint(-78,-53,z-1),cinePoint(78,-53,z-1),
             cinePoint(78,-50,z-1),cinePoint(-78,-50,z-1),
             RGB(16,27,28),-1);
}
static void irisRing(int z,int ring,unsigned tick) {
    int breakup=tick>48?(int)(tick-48):0;
    for (int i=0;i<12;i++) {
        int a=(i*32/12+(int)tick/14+ring*3)&31;
        int b=((i+1)*32/12+(int)tick/14+ring*3)&31;
        int spin=((int)tick/6+i*7+ring*5)&31;
        int tilt=breakup? (sine[spin]>90?12:sine[spin]<-90?-12:0):0;
        int spread=breakup*(1+i%3)/5;
        int inner=76+spread,outer=103+spread;
        int ca=sine[(a+8)&31],sa=sine[a],cb=sine[(b+8)&31],sb=sine[b];
        int light=(i+ring+(int)tick/10)&3;
        Vertex p=cinePoint(ca*inner/256,sa*inner/256,z-tilt);
        Vertex q=cinePoint(ca*outer/256,sa*outer/256,z+tilt);
        Vertex r=cinePoint(cb*outer/256,sb*outer/256,z+tilt);
        Vertex s=cinePoint(cb*inner/256,sb*inner/256,z-tilt);
        int col=light==0?RGB(27,14,8):light==1?RGB(17,10,13):RGB(10,12,17);
        cineQuad(p,q,r,s,col,-1);
        /* Thick, illuminated inner bevel exposes the fragment's depth. */
        Vertex u=cinePoint(ca*(inner+7)/256,sa*(inner+7)/256,z+18-tilt);
        Vertex v=cinePoint(cb*(inner+7)/256,sb*(inner+7)/256,z+18-tilt);
        cineQuad(p,s,v,u,light==0?RGB(31,21,10):RGB(19,13,12),-1);
    }
}
void cinematic(int race,int scene,unsigned tick) {
    if (tick>=CINE_FRAMES) tick=CINE_FRAMES-1;
    hullArtInit();
    for (int i=0;i<64;i++) cineZ[i]=0;
    if (!scene) {
        for (int i=0;i<4;i++) {
            int z=120+i*150-(int)tick*4;
            if (z+150>=64) slipSection(z,tick,i);
        }
        int bank=sine[(tick/5)&31]/3;
        /* Start close to the ship's shoulder, peel off the carrier, then
           let it pull away. Keep the silhouette above the bright limb. */
        int x=111+(int)tick/2+sine[(tick/8)&31]/20;
        int y=103-(int)tick/17;
        drawShip(race,x,y,570-(int)tick*2,22+(int)tick/16,bank,tick);
    } else {
        int ascent=tick>105?(int)tick-105:0;
        for (int i=0;i<3;i++) {
            int z=170+i*155-(int)tick*3;
            if (z+30>=64) irisRing(z,i,tick);
        }
        int x=117+sine[(tick/7)&31]/8+(int)tick/3;
        int y=117-ascent/2+sine[(tick/9)&31]/32;
        int scale=430+(int)tick/2;
        drawShip(race,x,y,scale,24+(int)tick/21,
                 sine[(tick/5+4)&31]/3,tick);
    }
}
