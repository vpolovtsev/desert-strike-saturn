#include "chassis_art.h"
#include "atmosphere.h"
#include "phase_field.h"
#include "tactics.h"
#define BASE_ART 0x6a000
#define ROAD_ART 0x76000
#define FORT_BYTES (32+3*56*48/2)
#define RELAY_BYTES (3*32+4*32*32/2)
#define CONTACT_BYTES (32+5*32*12/2)
#define RELAY_ART (BASE_ART+9*FORT_BYTES)
#define CONTACT_ART (RELAY_ART+3*RELAY_BYTES)
#define CREST_CLUT 0x75ea0
#define CREST_ART 0x75ec0
#define CREST_BYTES (32+5*64)
typedef char FieldVramBounds[(CONTACT_ART+CONTACT_BYTES<=CREST_CLUT &&
                              CREST_ART==CREST_CLUT+32 &&
                              CREST_CLUT+CREST_BYTES==ROAD_ART)?1:-1];
enum { PANEL_WIDTH=40 };
/* Cropped bearings occupy the chassis slot and the gap before sector hulls. */
#define TURN_A 0x61c00
#define PROP_A 0x68a00
#define PROP_B 0x7ee00
#define RIVAL_CLUT_BASE 0x7c000
#define RIVAL_CLUT_END (RIVAL_CLUT_BASE+3*KINDS*2*32)
typedef char MapVramBounds[(ROAD_ART+3*(32+8*896)<=RIVAL_CLUT_BASE &&
                            RIVAL_CLUT_BASE%32==0 &&
                            RIVAL_CLUT_END<=PROP_B)?1:-1];
#define PROP_BYTES 1376
extern const unsigned char fieldSheets[];
extern const Uint32 meridianTurns[];
extern const unsigned char fieldForts[], fieldFittings[];
/* Three 32-byte elite CLUTs occupy the reserved gap after the field cuts. */
#define ELITE_CLUT_BASE 0x5c380
#define ELITE_CLUT_END (ELITE_CLUT_BASE+3*32)
typedef char EliteVramBounds[(ELITE_CLUT_BASE%32==0 &&
                               ELITE_CLUT_END<=0x5c3e0 &&
                               ELITE_CLUT_END<=0x5c400)?1:-1];
#define LANDMARK_BASE 0x5c400
#define LANDMARK_BYTES (32+2*56*64/2)
typedef char ChassisVramBounds[(CHASSIS_VRAM<LANDMARK_BASE &&
                                LANDMARK_BASE+3*LANDMARK_BYTES<=SKY_BASE &&
                                SKY_BASE+SKY_COUNT*SKY_BYTES<=TURN_A) ? 1 : -1];
typedef char SpecialistVramBounds[(PROP_A+3*PROP_BYTES<=SPECIALIST_VRAM &&
                                   SPECIALIST_VRAM+SPECIALIST_BYTES<=BASE_ART) ? 1 : -1];
extern const unsigned char titlePlate[];
extern const Uint32 portraitPorts[];
extern const unsigned char slipwayPlate[], irisPlate[];
static void unpackPlate(const unsigned char *data) {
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
static int fieldSite, residentSite=-1, visibleSite=-1;
static int submittedCamera;
#include "groundglass_ground.inc"
#include "groundglass_relief.inc"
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
void landscape(int site,int locale) {
    fieldSite=site;
    submittedCamera=camera;
    art(1+locale);
}
void art(int id) {
    int wasPhase=currentArt>=ART_PHASE && currentArt<ART_PHASE+3;
    slScrPosNbg1(0, 0);
    int land=id>=1 && id<=3;
    if (id==currentArt && (!land || visibleSite==fieldSite))
        return;
    if (land) {
        static const signed char grade[3][3]={{-19,-18,-7},{-15,-13,3},{-18,-8,-9}};
        slColOffsetAUse(NBG1ON);
        slColOffsetA(grade[id-1][0],grade[id-1][1],grade[id-1][2]);
        slColOffsetOn(NBG1ON);
    } else slColOffsetOff(NBG1ON);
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
    if (land) {
        if (fieldSite!=residentSite) { groundInstall(fieldSite); residentSite=fieldSite; }
        reliefInstall(fieldSite); visibleSite=fieldSite;
        return;
    }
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
        unpackPlate((const unsigned char *)portraitPorts+portraitPorts[id-7]);
        return;
    }
    if (id>=5) {
        unpackPlate(id==5 ? slipwayPlate : irisPlate);
        return;
    }
    unpackPlate(titlePlate);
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
    int x=160+u-v+WIDTH/2-camera;
    int sum=u+v-WIDTH/2;
    int y=111+(sum>>1)-(camera>>1)-z;
    Point a={x,y}, b={x+w,y+((sum+w)>>1)-(sum>>1)};
    Point c={x+w-d,y+((sum+w+d)>>1)-(sum>>1)};
    Point e={x-d,y+((sum+d)>>1)-(sum>>1)};
    quad(a,b,c,e,color,depth);
}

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

static const unsigned char *installSheets(const unsigned char *p,int addr,int count,int bytes) {
    volatile Uint16 *dst=(volatile Uint16 *)(SpriteVRAM+addr);
    while (count--) {
        int n=(p[0]<<8)|p[1];
        unpackCel(p+2,celScratch,bytes);
        for (int j=0;j<bytes/2;j++) *dst++=celScratch[j];
        p+=2+n;
    }
    return p;
}

/* CPU copy is also consumed by the armory and portrait. */
const Uint16 *acePalette(int race) {
    static Uint16 palettes[3][16];
    static int ready;
    static const unsigned char tone[3][3]={{12,21,31},{29,20,8},{23,10,27}};
    if (!ready) {
        for (int fleet=0;fleet<3;fleet++) {
            const Uint16 *src=chassisPalette(fleet,0);
            palettes[fleet][0]=src[0];
            for (int i=1;i<16;i++) {
                Uint16 c=src[i];
                int r=c&31,g=(c>>5)&31,b=(c>>10)&31;
                int light=(r*3+g*6+b)/10;
                if (!(c&0x8000) || light<4) { palettes[fleet][i]=c; continue; }
                int hi=r>g?r:g, lo=r<g?r:g;
                if (b>hi) hi=b;
                if (b<lo) lo=b;
                if (hi-lo>7 && light>12) {
                    r=fleet==0?14:31;
                    g=fleet==0?31:fleet==1?27:13;
                    b=fleet==0?31:fleet==1?12:24;
                } else {
                    r=(r+tone[fleet][0]*light/17)/2;
                    g=(g+tone[fleet][1]*light/17)/2;
                    b=(b+tone[fleet][2]*light/17)/2;
                    if (r>31) r=31;
                    if (g>31) g=31;
                    if (b>31) b=31;
                }
                palettes[fleet][i]=RGB(r,g,b);
            }
        }
        ready=1;
    }
    return palettes[race];
}

static void prismInstall(void);

/* Preserve clear pixels, ink and near-white highlights. The amber ramp is
   blended with a quarter of the source color so specialist materials retain
   some of their individual character without losing the rival silhouette. */
static void installRivalCluts(void) {
    static const unsigned char red[32]={
        0,1,3,4,6,7,9,10,12,13,15,16,18,19,21,22,
        24,25,27,28,30,31,31,31,31,31,31,31,31,31,31,31
    };
    volatile Uint16 *dst=(volatile Uint16 *)(SpriteVRAM+RIVAL_CLUT_BASE);
    for (int race=0;race<3;race++) for (int kind=0;kind<KINDS;kind++)
        for (int variant=0;variant<2;variant++) {
            const Uint16 *src=unitPalette(race,kind,variant);
            for (int i=0;i<16;i++) {
                Uint16 c=src[i];
                int r=c&31,g=(c>>5)&31,b=(c>>10)&31;
                int light=(2*r+5*g+b)>>3;
                if (i && (c&0x8000) && light>3 && light<28)
                    c=RGB((3*red[light]+r)>>2,(3*light+g)>>2,
                          (3*(light>>2)+b)>>2);
                *dst++=c;
            }
        }
}

static void fieldFurniture(void) {
    static int resident;
    if (resident) return;
    resident = 1;
    prismInstall();
    const unsigned char *sheet=installSheets(fieldSheets,PROP_A,3,PROP_BYTES);
    sheet=installSheets(sheet,PROP_B,3,PROP_BYTES);
    installSheets(sheet,LANDMARK_BASE,3,LANDMARK_BYTES);
    installRivalCluts();
    volatile Uint16 *v;
    v = (volatile Uint16 *)(SpriteVRAM + SPECIALIST_VRAM);
    for (int i = 0; i < SPECIALIST_BYTES/2; i++) v[i] = specialistCluts[i];
    v=(volatile Uint16 *)(SpriteVRAM+ELITE_CLUT_BASE);
    for (int race=0;race<3;race++) {
        const Uint16 *src=acePalette(race);
        for (int i=0;i<16;i++) *v++=src[i];
    }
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
}
/* Banks never change while a match is running. A third fleet cannot enter
   an existing battle; its memory can safely host the active fleet's cels. */
static const unsigned char *activeCuts;
void paintUnits(void) {
    fieldFurniture();
    effectsInit();
    int a=game.race[0],b=game.race[1];
    int pair=(a==2 || b==2)?((a==1 || b==1)?2:1):0;
    const unsigned char *cuts=fieldCuts+pair*(3*KINDS+9)*8;
    if (activeCuts==cuts) return;
    activeCuts=cuts;
    volatile Uint16 *v;
    for (int k=0;k<3*KINDS+9;k++) {
        const unsigned char *cut=cuts+8*k;
        if (!cut[2]) continue;
        const Uint32 *bank=k<3*KINDS?wingFrames:meridianTurns;
        const Uint16 *record=(const Uint16 *)((const unsigned char *)bank+bank[k<3*KINDS?k:k-3*KINDS]);
        int stride=fieldUnits(cut,6)*8, rowWords=cut[2]/4;
        v=(volatile Uint16 *)(SpriteVRAM+CHASSIS_VRAM+fieldUnits(cut,4)*8);
        for (int i=0;i<16;i++) *v++=record[i];
        Uint16 *idle=celScratch+FRAME_BYTES/2;
        expandField(record,0,idle);
        for (int pose=0;pose<FIELD_POSES;pose++) {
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
}
/* Sort world footprints, not view-relative quotients. Panning must never
   change the order of two stationary actors which overlap on screen. */
int depthAt(Point p) {
    return 416 - ((p.u + p.v) >> (game.mission==-2 ? 2 : 1));
}
static int intersects(Point p,int left,int top,int right,int bottom) {
    return p.u+right>=0 && p.u+left<320 && p.v+bottom>=0 && p.v+top<224;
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
/* Crests sort behind every chassis, but in front of ground contacts. */
static void crest(int index,int x,int y) {
    SPRITE sprite={0};
    sprite.PMOD=0x88;
    sprite.COLR=CREST_CLUT/8;
    sprite.SRCA=(CREST_ART+64*index)/8;
    sprite.SIZE=(2<<8)|8;
    sprite.XA=x-160-8;
    sprite.YA=y-112;
    slSetSprite(&sprite,458*65536);
}
static void unitMarks(int side,int index,Point p,int top) {
    int x=p.u, y=p.v-36+top-6;
    int lead=!side && index==tac.lead;
    crest(side?1:0,x,y);
    if (game.mission!=-2) return;
    if (lead) crest(2,x,y-7);
    if ((!side && game.race[0]==0 && tac.chapter==1 && index==2) ||
        (side && tac.stage<2 && tac.chapter==2 && game.race[0]==0 &&
         index==tac.stage*2) ||
        (side && tac.stage<2 && tac.chapter==1 && game.race[0]==2 &&
         (index==tac.stage*2 ||
          (index==tac.stage*2+1 && game.field[1][tac.stage*2].hp<=0))))
        crest(side?4:3,x+(lead?16:0),y-7);
}
static void drawVehicle(int s, int i) {
    Vehicle *v = &game.field[s][i];
    Point pos = v->position;
    if (v->hp <= 0)
        return;
    int race = game.race[s], k = v->kind, depth = depthAt(pos);
    Point p = project(pos.u, pos.v, 0);
    if (!intersects(p,-25,-38,25,8)) return;
    static const unsigned char shadow[3][KINDS]={
        {0,1,2,3,2}, {1,0,0,0,1}, {4,3,0,3,1}
    };
    contact(p,shadow[race][k]);
    if (v->variant)
        tile(pos.u + 3, pos.v + 4, 3, 2, 1, RGB(31, 22, 6), 459);
    /* A reloading chassis can still be pursuing a new target. Drive its
       gait from the simulation's range decision, not a guessed cooldown. */
    static const unsigned char stride[3][KINDS]={{0,1,1,0,1},{1,0,1,1,0},{0,0,1,0,1}};
    /* Ten keys sampled over 32 ticks, without an integer division in the
       80-body render loop. Successive keys describe one complete gait. */
    int pose=0;
    if (v->flash) {
        static const unsigned char discharge[]={15,15,14,13,12,12,11};
        pose=discharge[v->flash>6?6:v->flash];
    } else if (game.fighting && pursuing[s][i]) {
        unsigned phase=((game.tick>>(stride[race][k]))+i*7)&31;
        pose=1+((phase*10)>>5);
    } else if (game.fighting && v->cooldown>0 && v->cooldown<=4) pose=11;
    int idx=chassisIndex(race,k), bearing=idx;
    if (!race && k<3) {
        static const signed char angle[]={-1,0,-1,1,1,2,1,-1};
        int a=angle[v->facing];
        if (a>=0) bearing=3*KINDS+k*3+a;
    }
    const unsigned char *cut=activeCuts+8*bearing;
    int addr=CHASSIS_VRAM+fieldUnits(cut,4)*8;
    SPRITE sprite = {0};
    Point facing = heading[v->facing];
    sprite.CTRL = (facing.u - facing.v < 0 || (facing.u == facing.v && s)) ? 0x10 : 0;
    sprite.PMOD = 0x88;
    sprite.COLR = (s && game.race[0]==game.race[1]
                   ? RIVAL_CLUT_BASE+(idx*2+(v->variant!=0))*32
                   : !s && k==0 && !v->variant && (game.kits&ACE_LICENSE)
                     ? ELITE_CLUT_BASE+race*32
                     : v->variant ? SPECIALIST_VRAM+idx*32 : addr)/8;
    sprite.SIZE = ((cut[2]/8) << 8) | cut[3];
    sprite.SRCA = (addr + 32 + pose*fieldUnits(cut,6)*8)/8;
    sprite.XA = p.u - 160 - 24 + ((sprite.CTRL & 0x10) ? 48-cut[0]-cut[2] : cut[0]);
    sprite.YA = p.v - 112 - 36 + cut[1];
    slSetSprite(&sprite, depth * 65536);
    unitMarks(s,i,p,cut[1]);
}
static void structures(int s,unsigned frame) {
    int race = game.race[s];
    for (int t = 0; t < 3; t++) {
        Point p = building(s, t);
        Point pos = project(p.u, p.v, 0);
        if (!intersects(pos,-28,-44,28,12))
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
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0xc8;   /* opaque RGB lookup, no end codes */
    groundPanel(&sprite,material,phase,row,rows);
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
    if ((game.mission==-2 ? (u%400>=200) : (u>=200 && u<400))) {
        int v = loc == 0 ? 0 : loc == 1 ? 28 : 48;
        int width = loc == 0 ? 32 : loc == 1 ? 24 : 32;
        road(u,v,width,1,phase,486);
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
        mapPanel(a,b,c,d,2,phase,crop[0],crop[1],502+i);
        a=d;b=c;
    }
}
/* Connect the raised VDP1 berm to a foundation painted on the VDP2 plain.
   Each shared contour is sampled at both edges of the access way. */
static void approach(int center,int loc) {
    if (center<camera-285 || center>camera+165) return;
    int left=center-5,right=center+5,cl=left/PANEL_WIDTH,cr=right/PANEL_WIDTH;
    Point a=project(left,1,0),b=project(right,1,0);
    for (int band=1;band<=4;band++) {
        int vl=-78,vr=-78,h=0;
        if (band<4) {
            vl=shoreLine(cl,left-cl*PANEL_WIDTH,band,0);
            vr=shoreLine(cr,right-cr*PANEL_WIDTH,band,0);
            h=shoreZ[loc][0][band];
        }
        Point c=project(right,vr,h),d=project(left,vl,h);
        quad(a,b,c,d,spurBed,484);
        Point p={a.u+2,a.v+1},q={d.u+2,d.v+1};
        quad(a,p,q,d,spurRim,483);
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
/* Expedition markers live in world space and are rejected before submitting
   any primitives. The site is the simulation's actual interaction point. */
static void tacObjective(unsigned frame) {
    Point pos=tac.site, screen=project(pos.u,pos.v,0);
    if (!intersects(screen,-55,-70,55,35)) return;
    int u=pos.u,v=pos.v,depth=depthAt(pos);
    Uint16 ink=accent[game.race[0]];
    if (tac.stage==2) {
        /* Extraction chevrons and a white landing cross. */
        tile(u-18,v-18,36,2,1,RGB(31,31,31),478);
        tile(u-18,v+16,36,2,1,RGB(31,31,31),478);
        tile(u-2,v-12,4,24,1,ink,477);
        tile(u-12,v-2,24,4,1,ink,477);
    } else if (game.race[0]==0 && tac.chapter==0) {
        /* Repair receiver. */
        tile(u-16,v-16,32,2,1,ink,478);
        tile(u-16,v+14,32,2,1,ink,478);
        tile(u-16,v-16,2,32,1,ink,478);
        tile(u+14,v-16,2,32,1,ink,478);
        quad(project(u-9,v,9),project(u+9,v,9),
             project(u+9,v,23),project(u-9,v,23),RGB(6,10,12),depth-2);
        quad(project(u-7,v,15),project(u+7,v,15),
             project(u+7,v,18),project(u-7,v,18),ink,depth-4);
    } else if (game.race[0]==0 && tac.chapter==1) {
        /* Cargo dock. */
        tile(u-20,v-15,40,3,1,ink,478);
        tile(u-20,v+12,40,3,1,ink,478);
        quad(project(u-15,v,2),project(u-10,v,2),
             project(u-10,v,28),project(u-15,v,28),ink,depth-2);
        quad(project(u+10,v,2),project(u+15,v,2),
             project(u+15,v,28),project(u+10,v,28),ink,depth-2);
        quad(project(u-15,v,25),project(u+15,v,25),
             project(u+15,v,30),project(u-15,v,30),RGB(31,27,15),depth-3);
    } else if (game.race[0]==1) {
        /* Choir ground and altar: open perimeter and a split crystal. */
        tile(u-18,v-18,36,2,1,ink,478);
        tile(u-18,v+16,36,2,1,ink,478);
        tile(u-18,v-16,2,32,1,ink,478);
        tile(u+16,v-16,2,32,1,ink,478);
        quad(project(u-10,v,3),project(u-2,v,3),
             project(u-5,v,23),project(u-7,v,28),ink,depth-2);
        quad(project(u+2,v,3),project(u+10,v,3),
             project(u+7,v,28),project(u+5,v,23),ink,depth-2);
        if (tac.chapter==1) {
            Uint16 light=(game.tick%240)<120?RGB(31,31,24):RGB(5,8,10);
            quad(project(u-4,v,19),project(u+4,v,19),
                 project(u+4,v,23),project(u-4,v,23),light,depth-4);
        }
    } else if (game.race[0]==2) {
        /* Nest / hunting ground / buried root: a low forked organic form. */
        tile(u-16,v-12,32,2,1,ink,478);
        tile(u-16,v+10,32,2,1,ink,478);
        quad(project(u-14,v,2),project(u-5,v,2),
             project(u-2,v,18),project(u-10,v,10),ink,depth-2);
        quad(project(u+5,v,2),project(u+14,v,2),
             project(u+10,v,10),project(u+2,v,18),ink,depth-2);
    } else {
        /* Ordered emitter target is the marked enemy, not a building. */
        tile(u-12,v-12,24,2,1,RGB(31,14,7),478);
        tile(u-12,v+10,24,2,1,RGB(31,14,7),478);
    }
    (void)frame;
    if (tac.stage==2) {
        quad(project(u-3,v,3),project(u+3,v,3),
             project(u+3,v,38),project(u-3,v,38),ink,depth-3);
    }
    tile(u-10,v+19,20,2,1,RGB(7,7,7),477);
    if (tac.charge>=5 && tac.stage<2)
        tile(u-10,v+19,20*tac.charge/100,2,2,ink,476);
}

#include "prism_land.inc"
void arena(int column, int row, int planning, unsigned frame) {
    int loc = game.locale;
    /* NBG1 registers latch one presentation BEFORE the VDP1 list built
       below reaches scanout. Feed the matching previously submitted camera. */
    slScrPosNbg1((submittedCamera&511)*65536,((submittedCamera>>1)&255)*65536);
    submittedCamera=camera;
    /* Inverse isometric x/y bounds: all visible ground, even beyond either
       base cap. Offscreen portions are rejected with the projected corners. */
    int first=(camera-260)/PANEL_WIDTH-1, last=(camera+225)/PANEL_WIDTH+1;
    for (int col=first;col<=last;col++) {
        int u=col*PANEL_WIDTH;
        road(u,0,WIDTH,0,col,490);
        for (int side=0;side<2;side++) {
            shore(u,col,side,loc,col);
            if (u>=0 && u<(game.mission==-2?TAC_LENGTH:LENGTH) &&
                ((col+side+fieldSite)&3)==0) basinProp(u,side,loc);
        }
        if (game.mission!=-2) terrainDetail(u,loc,col);
        if (game.mission==7) irisGrid(u);
    }
    int junction=20+(2+(fieldSite*3)%7)*40;
    approach(junction,loc);
    if (junction+512<(game.mission==-2?TAC_LENGTH:LENGTH)) approach(junction+512,loc);
    int anchor=102+(fieldSite*29%90);
    installation(anchor,loc,frame); installation(anchor+321,loc,frame);
    if (game.mission==-2) {
        installation(anchor+651,loc,frame);
        prismGates(frame);
        tacObjective(frame);
    } else {
        relay(frame);
    }
    if (game.mission!=-2 && planning && camera <= 325) {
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
        if (game.mission!=-2) structures(s,frame);
        for (int i = 0; i < game.count[s]; i++)
            drawVehicle(s, i);
    }
}
