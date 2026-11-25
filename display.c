#include "chassis_art.h"
#include "atmosphere.h"
#include "phase_field.h"
#define BASE_ART 0x6a000
#define ROAD_ART 0x76000
#define FORT_BYTES (32+3*56*48/2)
#define RELAY_BYTES (3*32+4*32*32/2)
#define CONTACT_BYTES (32+5*32*12/2)
#define RELAY_ART (BASE_ART+9*FORT_BYTES)
#define CONTACT_ART (RELAY_ART+3*RELAY_BYTES)
typedef char FieldVramBounds[(CONTACT_ART+CONTACT_BYTES<=ROAD_ART)?1:-1];
enum { PANEL_WIDTH=40, MAP_FRAME_BYTES=32*56/2, MAP_GROUP_BYTES=32+3*MAP_FRAME_BYTES,
       MAP_BYTES=9*MAP_GROUP_BYTES };
/* The two gaps straddling effects/ground hold 36 four-bit directional frames.
   All poses of one chassis share its RGB555 lookup table. SRCA/COLR use 8-byte units. */
#define TURN_A 0x61c00
#define TURN_B 0x7c000
#define TURN_BYTES (48 * 40 / 2)
typedef char MapVramBounds[(ROAD_ART+MAP_BYTES<=TURN_B)?1:-1];
#define PROP_A 0x68a00
#define PROP_B 0x7ee00
#define PROP_BYTES 1376
extern const Uint16 biomeProps[];
extern const Uint16 meridianTurns[];
extern const unsigned char fieldForts[], fieldFittings[];
extern const Uint16 roads[];
#define LANDMARK_BASE 0x5c400
#define LANDMARK_BYTES (32+2*56*64/2)
extern const Uint16 fieldLandmarks[];
typedef char ChassisVramBounds[(CHASSIS_VRAM+3*KINDS*CHASSIS_BYTES<=LANDMARK_BASE &&
                                LANDMARK_BASE+3*LANDMARK_BYTES<=SKY_BASE &&
                                SKY_BASE+SKY_COUNT*SKY_BYTES<=TURN_A) ? 1 : -1];
typedef char SpecialistVramBounds[(PROP_A+3*PROP_BYTES<=SPECIALIST_VRAM &&
                                   SPECIALIST_VRAM+SPECIALIST_BYTES<=BASE_ART) ? 1 : -1];
extern const Uint32 vistaPack[];
extern const Uint32 portraitPorts[];
extern const unsigned char slipwayPlate[], irisPlate[];
static void unpackPlate(const unsigned char *data,int mirror) {
    const Uint16 *colors=(const Uint16 *)data;
    const unsigned char *p=data+512;
    volatile Uint16 *base=(volatile Uint16 *)VDP2_VRAM_A0;
    for (int y=0;y<224;y++) {
        volatile Uint16 *dst=base+y*512;
        for (int x=0;x<320;) {
            int code=*p++, n=(code&127)+(code&128 ? 3 : 1);
            if (code&128) {
                int off=(p[0]<<8)|p[1], from=y*320+x-off;
                p+=2;
                volatile Uint16 *src=base+(from/320)*512+from%320;
                int left=320-from%320;
                for (int i=0;i<n;i++) {
                    *dst++=*src++;
                    if (!--left) { src+=192; left=320; }
                }
            } else for (int i=0;i<n;i++) *dst++=colors[*p++];
            x+=n;
        }
        if (mirror) for (int x=320;x<512;x++) base[y*512+x]=base[y*512+639-x];
    }
}
extern const Uint32 fleetOrbits[];
static void orbitPlate(int race) {
    const Uint16 *inks=(const Uint16 *)fleetOrbits+race*16;
    volatile Uint16 *v=(volatile Uint16 *)VDP2_VRAM_A0;
    for (int y=0;y<224;y++) if (y<16 || y>=192)
        for (int x=0;x<320;x++) v[y*512+x]=RGB(1,1,2);
    for (int j=0;j<2;j++) {
        unpackCel((const unsigned char *)fleetOrbits+fleetOrbits[16+race*2+j],celScratch,3520);
        const unsigned char *tex=(const unsigned char *)celScratch;
        for (int y=0;y<44;y++) {
            volatile Uint16 *row=v+(16+j*88+y*2)*512;
            for (int x=0;x<320;x+=4) {
                int b=*tex++;Uint16 a=inks[b>>4],c=inks[b&15];
                row[x]=row[x+1]=row[512+x]=row[513+x]=a;
                row[x+2]=row[x+3]=row[514+x]=row[515+x]=c;
            }
        }
    }
    unsigned int rng=race?0x87024u:0x230311u;
    for (int i=0;i<235;i++) {
        rng=rng*1664525u+1013904223u;int x=1+((rng>>8)%318);
        rng=rng*1664525u+1013904223u;int y=24+((rng>>12)%161);
        volatile Uint16 *star=v+y*512+x;
        if ((*star&31)>6 || ((*star>>5)&31)>5) continue;
        int hot=5+(rng>>28);
        *star=race?RGB(hot,hot-2,hot-1):RGB(hot-2,hot-1,hot);
        if (hot==20) star[-1]=star[1]=star[-512]=star[512]=RGB(6,5,8);
    }
}
extern void sectorBackdrop(void);
const Uint16 accent[] = {RGB(30, 18, 7), RGB(13, 26, 30), RGB(16, 27, 10)};
int camera;
static int currentArt = -1;
static int revealArt, revealHud;
static unsigned phaseTick, phaseBank;
/* SGL calls this after transferring its VDP2 scroll registers at VBlank. */
static volatile unsigned phaseVblank;
static unsigned phaseSelectedAt;
static int phasePending;
static void phaseTransferred(void) { ++phaseVblank; }
void hideHudForRebuild(void) {
    if (!revealArt && !revealHud) {
        /* NBG0 has one bitmap, not two. Latch it off before the SH-2
           clears it; NBG1 scenery and VDP1 sprites remain visible. */
        slPriorityNbg0(0);
        slSynch();
    }
    revealHud=1;
}
void art(int id) {
    int wasPhase=currentArt>=ART_PHASE && currentArt<ART_PHASE+3;
    slScrPosNbg1(0, 0);
    if (id == currentArt)
        return;
    currentArt = id;
    if (wasPhase) slIntFunction(0);
    /* VDP2 is scanned while the SH-2 writes its bitmap. Hold the cut until
       the matching VDP1 list and complete HUD have reached scanout. */
    slTVOff();
    slSynch();
    revealArt = 1;
    slBitMapNbg1(COL_TYPE_32768,BM_512x256,(void *)VDP2_VRAM_A0);
    if (wasPhase || (id>=ART_PHASE && id<ART_PHASE+3)) {
        slBMPaletteNbg1(0);
        slColRAMOffsetNbg1(0);
    }
    slPriorityNbg1(1);
    slPrioritySpr0(4);
    slPriorityNbg0(7);
    slScrAutoDisp(NBG0ON | NBG1ON);
    if (id == 4) {
        sectorBackdrop();
        return;
    }
    if (id==10 || id==11) { orbitPlate(id-10); return; }
    if (id>=ART_PHASE && id<ART_PHASE+3) {
        slBitMapNbg1(COL_TYPE_256,BM_512x256,(void *)VDP2_VRAM_A0);
        phaseMap(id-ART_PHASE,(volatile unsigned short *)VDP2_VRAM_A0);
        phaseColors(id-ART_PHASE,0,(volatile unsigned short *)VDP2_COLRAM);
        phaseTick=0;
        phaseBank=0;
        phasePending=0;
        slIntFunction(phaseTransferred);
        return;
    }
    if (id>=7) {
        unpackPlate((const unsigned char *)portraitPorts+portraitPorts[id-7],0);
        return;
    }
    if (id>=5) {
        unpackPlate(id==5 ? slipwayPlate : irisPlate,0);
        return;
    }
    unpackPlate((const unsigned char *)vistaPack+vistaPack[id],id!=0);
}
void backdropMotion(unsigned frame,int inField) {
    if (currentArt>=ART_PHASE && currentArt<ART_PHASE+3) {
        /* Never overwrite a bank until a VBlank has transferred the last
           selection. If rendering overruns, drop the intermediate palette
           rather than wait or write a potentially visible bank. */
        if (phaseTick && phaseTick<=111 &&
            (!phasePending || phaseVblank!=phaseSelectedAt)) {
            phaseBank ^= 1;
            phaseColors(currentArt-ART_PHASE,phaseTick,
                        (volatile unsigned short *)(VDP2_COLRAM+phaseBank*512));
            slBMPaletteNbg1(phaseBank);
            /* Sampling after the call is conservative if interrupted within
               it: in that case wait for the following transfer instead. */
            phaseSelectedAt=phaseVblank;
            phasePending=1;
        }
        if (phaseTick<=111) ++phaseTick;
        return;
    }
    atmosphere(currentArt,frame,camera,inField);
}
void present(void) {
    if (revealHud) {
        slPriorityNbg0(7);
        revealHud=0;
    }
    slSynch();
    if (revealArt) {
        revealArt = 0;
        slTVOn();
    }
}
Point project(int u, int v, int z) {
    /* Snap world and camera independently. Odd camera positions must translate
       the whole field, not reshape every other edge of the tessellation. */
    Point p = {160 + u - v + WIDTH/2 - camera,
               111 + ((u + v - WIDTH/2) >> 1) - (camera >> 1) - z};
    return p;
}
static void quad(Point a, Point b, Point c, Point d, Uint16 color, int depth) {
    SPRITE p = {0};
    p.CTRL = 4;
    p.PMOD = 0xc0;
    p.COLR = color;
    p.XA = a.u - 160;
    p.YA = a.v - 112;
    p.XB = b.u - 160;
    p.YB = b.v - 112;
    p.XC = c.u - 160;
    p.YC = c.v - 112;
    p.XD = d.u - 160;
    p.YD = d.v - 112;
    slSetSprite(&p, depth * 65536);
}

static void tile(int u, int v, int w, int d, int z, Uint16 color, int depth) {
    quad(project(u, v, z), project(u + w, v, z), project(u + w, v + d, z), project(u, v + d, z),
         color, depth);
}

static int absval(int n) { return n < 0 ? -n : n; }
Uint16 celScratch[FORT_BYTES/2];
void unpackCel(const unsigned char *p,Uint16 *dst,int bytes) {
    unsigned char *out=(unsigned char *)dst,*end=out+bytes;
    while (out<end) {
        int tag=*p++;
        if (tag<128) {
            int n=tag+1;
            do { *out++=*p++; } while (--n);
        } else {
            int n=(tag&127)+3,distance=(p[0]<<8)|p[1];p+=2;
            do { *out=out[-distance];out++; } while (--n);
        }
    }
}
static void expandField(const Uint16 *record,int pose,Uint16 *dst) {
    int tag=record[16+pose];
    unpackCel((const unsigned char *)record+(tag&32767),dst,FRAME_BYTES);
    if (tag&32768) for (int i=0;i<FRAME_BYTES/2;i++) dst[i]^=celScratch[FRAME_BYTES/2+i];
}
const Uint16 *loadFieldPose(const Uint16 *record,int pose) {
    if (record[16+pose]&32768) expandField(record,0,celScratch+FRAME_BYTES/2);
    expandField(record,pose,celScratch);
    return celScratch;
}
static int fieldUnits(const unsigned char *cut,int offset) {
    return (cut[offset]<<8)|cut[offset+1];
}

void paintUnits(void) {
    static int resident;
    if (resident) { effectsInit(); return; }
    resident = 1;
    const Uint16 *turn=unpackWords(meridianTurns,(volatile Uint16 *)(SpriteVRAM+TURN_A),24*TURN_BYTES/2);
    unpackWords(turn,(volatile Uint16 *)(SpriteVRAM+TURN_B),12*TURN_BYTES/2);
    volatile Uint16 *v;
    const Uint16 *prop = biomeProps;
    v = (volatile Uint16 *)(SpriteVRAM + PROP_A);
    for (int i = 0; i < 3 * PROP_BYTES / 2; i++) v[i] = *prop++;
    v = (volatile Uint16 *)(SpriteVRAM + PROP_B);
    for (int i = 0; i < 3 * PROP_BYTES / 2; i++) v[i] = *prop++;
    v = (volatile Uint16 *)(SpriteVRAM + SPECIALIST_VRAM);
    for (int i = 0; i < SPECIALIST_BYTES/2; i++) v[i] = specialistCluts[i];
    for (int k=0;k<3*KINDS;k++) {
        const unsigned char *cut=fieldCuts+8*k;
        const Uint16 *record=(const Uint16 *)((const unsigned char *)wingFrames+wingFrames[k]);
        int stride=fieldUnits(cut,6)*8, rowWords=cut[2]/4;
        v=(volatile Uint16 *)(SpriteVRAM+CHASSIS_VRAM+fieldUnits(cut,4)*8);
        for (int i=0;i<16;i++) *v++=record[i];
        Uint16 *idle=celScratch+FRAME_BYTES/2;
        expandField(record,0,idle);
        for (int pose=0;pose<8;pose++) {
            const Uint16 *frame=idle;
            if (pose) {
                expandField(record,pose,celScratch);
                frame=celScratch;
            }
            frame+=cut[1]*12+cut[0]/4;
            for (int y=0;y<cut[3];y++,frame+=12)
                for (int x=0;x<rowWords;x++) *v++=frame[x];
            for (int i=rowWords*cut[3];i<stride/2;i++) *v++=0;
        }
    }
    v=(volatile Uint16 *)(SpriteVRAM+LANDMARK_BASE);
    for (int i=0;i<3*LANDMARK_BYTES/2;i++) v[i]=fieldLandmarks[i];
    v = (volatile Uint16 *)(SpriteVRAM + BASE_ART);
    const unsigned char *src=fieldForts;
    for (int record=0;record<13;record++) {
        int bytes=record<9 ? FORT_BYTES : record<12 ? RELAY_BYTES : CONTACT_BYTES;
        int packed=(src[0]<<8)|src[1];
        src+=2;
        unpackCel(src,celScratch,bytes);
        src+=packed;
        for (int i=0;i<bytes/2;i++) *v++=celScratch[i];
        if (record==8) src=fieldFittings;
    }
    v = (volatile Uint16 *)(SpriteVRAM + ROAD_ART);
    for (int i = 0; i < MAP_BYTES/2; i++)
        v[i] = roads[i];
    effectsInit();
}
/* Sort world footprints, not view-relative quotients. Panning must never
   change the order of two stationary actors which overlap on screen. */
int depthAt(Point p) { return 416 - ((p.u + p.v) >> 1); }
static int intersects(Point p,int left,int top,int right,int bottom) {
    return p.u+right>=0 && p.u+left<320 && p.v+bottom>=0 && p.v+top<224;
}
static void beam(Point from, Point to, int color, int depth, int size) {
    Point a = project(from.u, from.v, 6), b = project(to.u, to.v, 4), c = b, d = a;
    if ((a.u<0 && b.u<0) || (a.u>=320 && b.u>=320) ||
        (a.v<0 && b.v<0) || (a.v>=224 && b.v>=224)) return;
    if (absval(a.u-b.u)>=absval(a.v-b.v)) { c.v+=size; d.v+=size; }
    else { c.u+=size; d.u+=size; }
    quad(a, b, c, d, color, depth);
}
/* Ground-only blend layer: all actor sprites sort in front of depth 464. */
static void contact(Point screen,int shape) {
    static const unsigned char cuts[5][4]={
        {4,4,24,6}, {4,3,24,9}, {0,2,32,10}, {0,2,32,9}, {8,5,16,5}
    };
    SPRITE sprite={0};
    sprite.PMOD=0x89;
    sprite.COLR=CONTACT_ART/8;
    sprite.SRCA=(CONTACT_ART+32+shape*32*12/2)/8;
    sprite.SIZE=((cuts[shape][2]/8)<<8)|cuts[shape][3];
    sprite.XA=screen.u-160-16+cuts[shape][0];
    sprite.YA=screen.v-112-6+cuts[shape][1];
    slSetSprite(&sprite,464*65536);
}
static void drawVehicle(int s, int i) {
    Vehicle *v = &game.field[s][i];
    Point pos = v->position;
    if (v->hp <= 0)
        return;
    int race = game.race[s], k = v->kind, depth = depthAt(pos);
    Point p = project(pos.u, pos.v, 0);
    if (v->flash && race == 0 && k == 0) {
        Point from = {pos.u, pos.v + 2}, to = {v->aim.u, v->aim.v + 2};
        beam(pos, v->aim, RGB(10, 29, 27), depth - 2, 1);
        beam(from, to, RGB(31, 21, 9), depth - 3, 1);
    } else if (v->flash && (race == 1 || (race == 0 && k == 2)))
        beam(pos, v->aim, accent[race], depth - 2, k == 2 ? 2 : 1);
    if (!intersects(p,-25,-38,25,8)) return;
    static const unsigned char shadow[3][KINDS]={
        {0,1,2,3,2}, {1,0,0,0,1}, {4,3,0,3,1}
    };
    contact(p,shadow[race][k]);
    tile(pos.u - 4, pos.v + 4, 7, 2, 0, s ? RGB(31, 9, 8) : RGB(7, 28, 23), 460);
    if (v->variant)
        tile(pos.u + 3, pos.v + 4, 3, 2, 1, RGB(31, 22, 6), 459);
    int pose = v->flash ? (v->flash >= 4 ? 6 : 7)
               : game.fighting && !v->cooldown ? 1 + ((game.tick >> 2) + i) % 5 : 0;
    const unsigned char *cut=fieldCuts+8*chassisIndex(race,k);
    int addr = CHASSIS_VRAM + fieldUnits(cut,4)*8;
    SPRITE sprite = {0};
    Point facing = heading[v->facing];
    sprite.CTRL = (facing.u - facing.v < 0 || (facing.u == facing.v && s)) ? 0x10 : 0;
    sprite.PMOD = 0x88;
    sprite.COLR = (v->variant ? SPECIALIST_VRAM + chassisIndex(race,k)*32 : addr)/8;
    sprite.SIZE = ((cut[2]/8) << 8) | cut[3];
    sprite.SRCA = (addr + 32 + pose*fieldUnits(cut,6)*8)/8;
    sprite.XA = p.u - 160 - 24 + ((sprite.CTRL & 0x10) ? 48-cut[0]-cut[2] : cut[0]);
    sprite.YA = p.v - 112 - 36 + cut[1];
    if (!race && k < 3) {
        /* Meridian is rendered from the model's actual bearing rather than
           making a head-on advance look like a sideways slide. */
        static const signed char angle[8] = {-1,0,-1,1,1,2,1,-1};
        int a = angle[v->facing];
        if (a >= 0) {
            int addr = a == 2 ? TURN_B : TURN_A + a*12*TURN_BYTES;
            static const unsigned char turnPose[8] = {0,1,1,2,2,1,3,0};
            sprite.SRCA = (addr + (4*k+turnPose[pose])*TURN_BYTES)/8;
            sprite.SIZE = (6 << 8) | 40;
            sprite.XA = p.u - 160 - 24;
            sprite.YA = p.v - 112 - 36;
        }
    }
    if (race == 1 && k > 0 && game.fighting)
        sprite.YA -= 1 + ((game.tick / 9 + i) & 1);
    if (v->flash > 3)
        sprite.XA += (sprite.CTRL & 0x10) ? 1 : -1;
    slSetSprite(&sprite, depth * 65536);
}
static void structures(int s,unsigned frame) {
    int race = game.race[s];
    for (int t = 0; t < 3; t++) {
        Point p = building(s, t);
        Point pos = project(p.u, p.v, 0);
        if (!intersects(pos,-28,-44,28,12) && !(t<2 && game.fort[s][t].flash))
            continue;
        Defense *d = t < 2 ? &game.fort[s][t] : 0;
        int w = t == 2 ? 22 : 12, depth = depthAt(p), x = p.u - w / 2, y = p.v - w / 2;
        int dead = d ? d->hp <= 0 : game.base[s] <= 0;
        int pose = dead ? 2 : d && d->flash ? 1 : (((frame + 11*t + 23*s) >> 5) & 1);
        int addr = BASE_ART+(race*3+t)*FORT_BYTES;
        contact(pos,2);
        SPRITE sprite = {0};
        sprite.CTRL = s ? 0x10 : 0;
        sprite.PMOD = 0x88;
        sprite.COLR = addr/8;
        sprite.SIZE = (7 << 8) | 48;
        sprite.SRCA = (addr+32+pose*56*48/2)/8;
        sprite.XA = pos.u - 160 - 28;
        sprite.YA = pos.v - 112 - 44;
        slSetSprite(&sprite, depth * 65536);
        if (d && !dead) {
            for (int n = 0; n < d->level; n++)
                tile(x + 2 + 3 * n, y + w - 2, 2, 2, 1, accent[race], depth - 4);
            if (d->flash)
                beam(p, d->aim, accent[race], depth - 5, 2);
        }
    }
}
/* Consecutive world columns are adjacent strips of one painted material.
   Each strip is independently addressable; every column shares its vertices
   with its neighbour, including the two outside the playable base endpoints. */
static void mapPanel(Point a,Point b,Point c,Point d,int material,int phase,int row,int rows,int depth) {
    if ((a.u<0 && b.u<0 && c.u<0 && d.u<0) ||
        (a.u>=320 && b.u>=320 && c.u>=320 && d.u>=320) ||
        (a.v<0 && b.v<0 && c.v<0 && d.v<0) ||
        (a.v>=224 && b.v>=224 && c.v>=224 && d.v>=224)) return;
    int addr=ROAD_ART+material*MAP_GROUP_BYTES;
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0xc8;   /* opaque RGB lookup, no end codes */
    sprite.COLR = addr/8;
    sprite.SIZE = (4 << 8) | rows;
    sprite.SRCA = (addr+32+phase*MAP_FRAME_BYTES+row*16)/8;
    sprite.XA = a.u - 160;
    sprite.YA = a.v - 112;
    sprite.XB = b.u - 160;
    sprite.YB = b.v - 112;
    sprite.XC = c.u - 160;
    sprite.YC = c.v - 112;
    sprite.XD = d.u - 160;
    sprite.YD = d.v - 112;
    slSetSprite(&sprite, depth * 65536);
}
static void road(int u,int v,int width,int material,int phase,int depth) {
    mapPanel(project(u,v,0),project(u+PANEL_WIDTH,v,0),
             project(u+PANEL_WIDTH,v+width,0),project(u,v+width,0),material,phase,0,56,depth);
}

static void terrainDetail(int u,int loc,int phase) {
    static const Uint16 marking[] = {RGB(23,16,9),RGB(22,20,13),RGB(12,20,18)};
    if (u >= 200 && u < 400) {
        int v = loc == 0 ? 0 : loc == 1 ? 28 : 48;
        int width = loc == 0 ? 32 : loc == 1 ? 24 : 32;
        road(u,v,width,loc*3+1,phase,486);
        /* Broken survey marks describe the perimeter without painting over
           the induction inlay, stone berm or flooded shelf that they mark. */
        int edge=loc==2?v:v+width-1;
        tile(u+3,edge,7,1,0,marking[loc],483);
        if (loc==1) tile(u+3,v,7,1,0,marking[loc],483);
    }
}

/* Farther banks silhouette the vistas; the near alluvial fan runs under
   the bottom of the viewport. There is no exposed back side of a board. */
static int basinEdge(int col,int band,int side) {
    static const short edges[2][4]={{0,12,28,45},{0,23,62,189}};
    static const signed char drift[]={-2,-4,-3,-1,2,4,5,3,0,-3,-6,-5,-1,3,4,1};
    int jitter=(drift[(col+band+side*7)&15]*band)>>1;
    return side?WIDTH+edges[side][band]+jitter:-edges[side][band]-jitter;
}
static const signed char shoreZ[3][2][4]={
    {{0,3,8,5},{0,-4,-10,-13}}, {{0,2,4,8},{0,-2,-7,-9}},
    {{0,-2,0,1},{0,-3,-6,-8}}};
static int shoreLine(int col,int step,int band,int side) {
    int a=basinEdge(col,band,side);
    return a+(basinEdge(col+1,band,side)-a)*step/PANEL_WIDTH;
}
static void shore(int u,int col,int side,int loc,int phase) {
    /* Cut one painting across adjoining slopes; do not squeeze the whole
       56-row image into each thin contour. The outer near apron starts a new bank. */
    static const unsigned char crops[2][3][2]={{{0,15},{15,20},{35,21}},{{0,20},{20,36},{0,56}}};
    const signed char *z=shoreZ[loc][side];
    int bandV=side?WIDTH:0;
    Point a=project(u,bandV,0),b=project(u+PANEL_WIDTH,bandV,0);
    for (int i=1;i<=3;i++) {
        Point c=project(u+PANEL_WIDTH,basinEdge(col+1,i,side),z[i]);
        Point d=project(u,basinEdge(col,i,side),z[i]);
        const unsigned char *crop=crops[side][i-1];
        mapPanel(a,b,c,d,loc*3+2,phase,crop[0],crop[1],502+i);
        a=d;b=c;
    }
}

static void basinProp(int u, int side, int loc) {
    int seed = u / 40;
    /* The near shore stays far enough from the lane that even the tallest
       sprite cannot project over it; the far shore can sit closer. */
    /* Anchor to the mesh itself: exact near edge, midpoint of far strip. */
    int v=shoreLine(seed,18,2,side),z=shoreZ[loc][side][2];
    if (!side) {
        v=(v+shoreLine(seed,18,3,0))>>1;
        z=(z+shoreZ[loc][0][3])>>1;
    }
    Point pos={u+18,v},p=project(pos.u,v,z);
    int frame = loc * 2 + ((seed / 3 + side) & 1);
    int addr = frame < 3 ? PROP_A + frame * PROP_BYTES : PROP_B + (frame - 3) * PROP_BYTES;
    int w = 30 + (seed % 3) * 5, h = w * 56 / 48;
    if (!intersects(p,-w/2,-h,(w+1)/2,0)) return;
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0x88;
    sprite.COLR = addr / 8;
    sprite.SRCA = (addr + 32) / 8;
    sprite.SIZE = (6 << 8) | 56;
    sprite.XA = p.u - 160 - w / 2; sprite.YA = p.v - 112 - h;
    sprite.XB = sprite.XA + w; sprite.YB = sprite.YA;
    sprite.XC = sprite.XB; sprite.YC = sprite.YA + h;
    sprite.XD = sprite.XA; sprite.YD = sprite.YC;
    slSetSprite(&sprite, depthAt(pos) * 65536);
}

/* Shore installations are scenery, not targets. Keep the road-side sightline
   clear, including when the camera follows the leading vehicle. */
static void installation(int u,int loc,unsigned frame) {
    int col=u/PANEL_WIDTH,v=shoreLine(col,u-col*PANEL_WIDTH,2,0);
    Point pos={u,v},p=project(u,v,shoreZ[loc][0][2]);
    if (!intersects(p,-28,-56,27,7)) return;
    int addr=LANDMARK_BASE+loc*LANDMARK_BYTES;
    int pose=((frame+(unsigned)u)>>4)&1;
    SPRITE spr={0};
    spr.PMOD=0x88; spr.SIZE=(7<<8)|64;
    spr.SRCA=(addr+32+pose*(56*64/2))/8; spr.COLR=addr/8;
    spr.XA=p.u-160-28; spr.YA=p.v-112-56;
    slSetSprite(&spr,depthAt(pos)*65536);
}
static void irisGrid(int u) {
    if (u<PULSE_MIN_U || u>=PULSE_MAX_U) return;
    int t=game.tick%PULSE_PERIOD;
    int impact=game.fighting && game.tick>=PULSE_PERIOD && t<14;
    int warn=game.fighting && t>=PULSE_PERIOD-PULSE_WARNING;
    Uint16 ink=impact ? RGB(31,28,16) : warn && ((t>>2)&1) ? RGB(31,16,4) : RGB(19,8,7);
    tile(u,1,38,2,1,ink,479);
    tile(u,WIDTH-3,38,2,1,ink,479);
    if (u==PULSE_MIN_U || u+40==PULSE_MAX_U)
        tile(u==PULSE_MIN_U?u:u+38,1,2,WIDTH-2,1,ink,478);
    if (warn || impact) {
        int scan=impact ? t*3 : (t&15)*2;
        tile(u+scan,3,2,WIDTH-6,1,ink,480);
    }
}
static void relay(unsigned frame) {
    Point p = relaySite(game.locale), screen=project(p.u,p.v,0);
    if (!intersects(screen,-34,-26,34,18)) return;
    int u=p.u, v=p.v, depth=depthAt(p);
    int ink=game.relayOwner==0 ? RGB(5,31,24) : game.relayOwner==1 ? RGB(31,10,8) : RGB(31,23,10);
    int owner=game.relayOwner==0 ? 1 : game.relayOwner==1 ? 2 : 0;
    int addr=RELAY_ART+game.locale*RELAY_BYTES;
    for (int i=-1;i<=1;i+=2) for (int j=-1;j<=1;j+=2) {
        tile(u+i*16-2,v+j*16,5,1,1,ink,478);
        tile(u+i*16,v+j*16-2,1,5,1,ink,478);
    }
    SPRITE sprite={0};
    sprite.PMOD=0x88;
    sprite.COLR=(addr+owner*32)/8;
    sprite.SRCA=(addr+3*32+((frame/12)&3)*32*32/2)/8;
    sprite.SIZE=(4<<8)|32;
    sprite.XA=screen.u-160-16;
    sprite.YA=screen.v-112-26;
    slSetSprite(&sprite,depth*65536);
}
void arena(int column, int row, int planning, unsigned frame) {
    int loc = game.locale;
    slScrPosNbg1((camera-85)*4096,0);
    /* Inverse isometric x/y bounds: all visible ground, even beyond either
       base cap. Offscreen portions are rejected with the projected corners. */
    int first=(camera-260)/PANEL_WIDTH-1, last=(camera+225)/PANEL_WIDTH+1;
    int phase=(first+30)%3;
    for (int col=first;col<=last;col++) {
        int u=col*PANEL_WIDTH;
        road(u,0,WIDTH,loc*3,phase,490);
        for (int side=0;side<2;side++) {
            shore(u,col,side,loc,phase);
            if (u>=0 && u<LENGTH && ((col+side)&1)==0) basinProp(u,side,loc);
        }
        terrainDetail(u,loc,phase);
        if (game.mission==7) irisGrid(u);
        if (++phase==3) phase=0;
    }
    installation(157,loc,frame); installation(344,loc,frame); installation(518,loc,frame);
    relay(frame);
    if (planning && camera <= 325) {
        for (int c = 0; c < COLUMNS; c++)
            for (int r = 0; r < ROWS; r++) {
                Point p = cell(0, c, r);
                tile(p.u - 1, p.v - 1, 2, 2, 0, RGB(26, 23, 16), 452);
            }
        Point p = cell(0, column, row);
        int ink = occupied(0, column, row) ? RGB(31, 16, 9) : RGB(24, 31, 24);
        tile(p.u - 7, p.v - 7, 14, 1, 0, ink, 450);
        tile(p.u - 7, p.v + 6, 14, 1, 0, ink, 450);
        tile(p.u - 7, p.v - 7, 1, 14, 0, ink, 450);
        tile(p.u + 6, p.v - 7, 1, 14, 0, ink, 450);
    }
    for (int s = 0; s < 2; s++) {
        structures(s,frame);
        for (int i = 0; i < game.count[s]; i++)
            drawVehicle(s, i);
    }
}
