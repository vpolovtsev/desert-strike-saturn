#include "chassis_art.h"
#include "atmosphere.h"
#define BASE_ART 0x6a000
#define ROAD_ART 0x76000
/* The two gaps straddling effects/ground hold 36 four-bit directional frames.
   All poses of one chassis share its RGB555 lookup table. SRCA/COLR use 8-byte units. */
#define TURN_A 0x61c00
#define TURN_B 0x7c000
#define TURN_BYTES (48 * 40 / 2)
#define PROP_A 0x68a00
#define PROP_B 0x7ee00
#define PROP_BYTES 1376
extern const Uint16 biomeProps[];
extern const Uint16 meridianTurns[];
extern const Uint16 installationSpans[], roads[];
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
static const Uint16 ground[] = {RGB(19, 11, 7), RGB(10, 11, 17), RGB(9, 15, 12)};
static const Uint16 shade[] = {RGB(12, 7, 5), RGB(6, 7, 12), RGB(5, 9, 8)};
int camera;
static int currentArt = -1;
static int revealArt;
void art(int id) {
    slScrPosNbg1(0, 0);
    if (id == currentArt)
        return;
    currentArt = id;
    /* VDP2 is scanned while the SH-2 writes its bitmap. Hold the cut until
       the matching VDP1 list and complete HUD have reached scanout. */
    slTVOff();
    slSynch();
    revealArt = 1;
    slBitMapNbg1(COL_TYPE_32768,BM_512x256,(void *)VDP2_VRAM_A0);
    slPriorityNbg1(1);
    slPrioritySpr0(4);
    slPriorityNbg0(7);
    slScrAutoDisp(NBG0ON | NBG1ON);
    if (id == 4) {
        sectorBackdrop();
        return;
    }
    if (id==10 || id==11) { orbitPlate(id-10); return; }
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
    atmosphere(currentArt,frame,camera,inField);
}
void present(void) {
    slSynch();
    if (revealArt) {
        revealArt = 0;
        slTVOn();
    }
}
Point project(int u, int v, int z) {
    Point p = {160 + u - camera - v + WIDTH / 2, 111 + (u - camera + v - WIDTH / 2) / 2 - z};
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

static void slab(int u, int v, int w, int d, int h, int z, Uint16 top, Uint16 left, Uint16 right,
                 int depth) {
    Point a = project(u + w, v, z + h), b = project(u + w, v + d, z + h),
          c = project(u, v + d, z + h);
    quad(a, b, project(u + w, v + d, z), project(u + w, v, z), right, depth);
    quad(b, c, project(u, v + d, z), project(u + w, v + d, z), left, depth);
    tile(u, v, w, d, z + h, top, depth - 1);
}
static int absval(int n) { return n < 0 ? -n : n; }
Uint16 celScratch[96*80/4];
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
    v=(volatile Uint16 *)(SpriteVRAM+CHASSIS_VRAM);
    for (int k=0;k<3*KINDS;k++) {
        const Uint16 *record=(const Uint16 *)((const unsigned char *)wingFrames+wingFrames[k]);
        for (int i=0;i<16;i++) *v++=record[i];
        Uint16 *idle=celScratch+FRAME_BYTES/2;
        expandField(record,0,idle);
        for (int i=0;i<FRAME_BYTES/2;i++) *v++=idle[i];
        for (int pose=1; pose<8; pose++) {
            expandField(record,pose,celScratch);
            for (int i=0; i<FRAME_BYTES/2; i++) *v++=celScratch[i];
        }
    }
    v=(volatile Uint16 *)(SpriteVRAM+LANDMARK_BASE);
    for (int i=0;i<3*LANDMARK_BYTES/2;i++) v[i]=fieldLandmarks[i];
    v = (volatile Uint16 *)(SpriteVRAM + BASE_ART);
    /* Opaque RGB555 words are literals; every low word is a transparent
       span. Expand directly to its native slot, including every clear pixel. */
    const Uint16 *src=installationSpans;
    volatile Uint16 *end=v+9*56*48;
    while (v<end) {
        Uint16 word=*src++;
        if (word&0x8000) *v++=word;
        else do { *v++=0; } while (--word);
    }
    v = (volatile Uint16 *)(SpriteVRAM + ROAD_ART);
    for (int i = 0; i < 6 * 32 * 64; i++)
        v[i] = roads[i];
    effectsInit();
}
int depthAt(Point p) { return 370 - (p.u - camera + p.v - WIDTH / 2) / 3; }
static int visible(Point p) {
    Point q = project(p.u, p.v, 0);
    return q.u >= -24 && q.u <= 344 && q.v >= -12 && q.v <= 251;
}
static void beam(Point from, Point to, int color, int depth, int size) {
    Point a = project(from.u, from.v, 6), b = project(to.u, to.v, 4), c = b, d = a;
    c.v += size;
    d.v += size;
    quad(a, b, c, d, color, depth);
}
static void drawVehicle(int s, int i) {
    Vehicle *v = &game.field[s][i];
    Point pos = v->position;
    if (v->hp <= 0 || !visible(pos))
        return;
    int race = game.race[s], k = v->kind, depth = depthAt(pos);
    Point p = project(pos.u, pos.v, 0);
    tile(pos.u - 5, pos.v - 3, 12, 8, 0, shade[game.locale], 464);
    tile(pos.u - 4, pos.v + 4, 7, 2, 0, s ? RGB(31, 9, 8) : RGB(7, 28, 23), 460);
    if (v->variant)
        tile(pos.u + 3, pos.v + 4, 3, 2, 1, RGB(31, 22, 6), 459);
    int pose = v->flash ? (v->flash >= 4 ? 6 : 7)
               : game.fighting && !v->cooldown ? 1 + ((game.tick >> 2) + i) % 5 : 0;
    int addr = CHASSIS_VRAM + chassisIndex(race,k)*CHASSIS_BYTES;
    SPRITE sprite = {0};
    Point facing = heading[v->facing];
    sprite.CTRL = (facing.u - facing.v < 0 || (facing.u == facing.v && s)) ? 0x10 : 0;
    sprite.PMOD = 0x88;
    sprite.COLR = (v->variant ? SPECIALIST_VRAM + chassisIndex(race,k)*32 : addr)/8;
    sprite.SIZE = (6 << 8) | 40;
    sprite.SRCA = (addr + 32 + pose*FRAME_BYTES)/8;
    if (!race && k < 3) {
        /* Meridian is rendered from the model's actual bearing rather than
           making a head-on advance look like a sideways slide. */
        static const signed char angle[8] = {-1,0,-1,1,1,2,1,-1};
        int a = angle[v->facing];
        if (a >= 0) {
            int addr = a == 2 ? TURN_B : TURN_A + a*12*TURN_BYTES;
            static const unsigned char turnPose[8] = {0,1,1,2,2,1,3,0};
            sprite.SRCA = (addr + (4*k+turnPose[pose])*TURN_BYTES)/8;
        }
    }
    sprite.XA = p.u - 160 - 24;
    sprite.YA = p.v - 112 - 36;
    if (race == 1 && k > 0 && game.fighting)
        sprite.YA -= 1 + ((game.tick / 9 + i) & 1);
    if (v->flash > 3)
        sprite.XA += (sprite.CTRL & 0x10) ? 1 : -1;
    slSetSprite(&sprite, depth * 65536);
    if (v->flash && race == 0 && k == 0) {
        Point from = {pos.u, pos.v + 2}, to = {v->aim.u, v->aim.v + 2};
        beam(pos, v->aim, RGB(10, 29, 27), depth - 2, 1);
        beam(from, to, RGB(31, 21, 9), depth - 3, 1);
    } else if (v->flash && (race == 1 || (race == 0 && k == 2)))
        beam(pos, v->aim, accent[race], depth - 2, k == 2 ? 2 : 1);
}
static void structures(int s) {
    int race = game.race[s];
    for (int t = 0; t < 3; t++) {
        Point p = building(s, t);
        if (!visible(p))
            continue;
        Defense *d = t < 2 ? &game.fort[s][t] : 0;
        int w = t == 2 ? 22 : 12, depth = depthAt(p), x = p.u - w / 2, y = p.v - w / 2;
        slab(x, y, w, w, 3, 0, shade[race], RGB(5, 6, 7), RGB(8, 9, 10), depth + 3);
        if (d && d->hp <= 0) {
            tile(x + 2, y + 3, 6, 4, 4, RGB(5, 5, 5), depth);
            continue;
        }
        if (!d && game.base[s] <= 0)
            continue;
        Point pos = project(p.u, p.v, 0);
        SPRITE sprite = {0};
        sprite.CTRL = s ? 0x10 : 0;
        sprite.PMOD = 0xa8;
        sprite.SIZE = (7 << 8) | 48;
        sprite.SRCA = (BASE_ART + (race * 3 + t) * 56 * 48 * 2) / 8;
        sprite.XA = pos.u - 160 - 28;
        sprite.YA = pos.v - 112 - 44;
        slSetSprite(&sprite, depth * 65536);
        if (d) {
            for (int n = 0; n < d->level; n++)
                tile(x + 2 + 3 * n, y + w - 2, 2, 2, 1, accent[race], depth - 4);
            if (d->flash)
                beam(p, d->aim, accent[race], depth - 5, 2);
        }
    }
}
static void road(int u, int v, int width, int texture, int depth) {
    Point a = project(u, v, 0), b = project(u + 40, v, 0);
    Point c = project(u + 40, v + width, 0), d = project(u, v + width, 0);
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0xe8;
    sprite.SIZE = (4 << 8) | 64;
    sprite.SRCA = (ROAD_ART + texture * 32 * 64 * 2) / 8;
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

static void terrainDetail(int u, int loc) {
    static const Uint16 marking[] = {RGB(29, 19, 10), RGB(25, 24, 12), RGB(14, 28, 22)};
    if (u >= 200 && u < 400) {
        int v = loc == 0 ? 0 : loc == 1 ? 28 : 48;
        int width = loc == 0 ? 32 : loc == 1 ? 24 : 32;
        road(u, v, width, loc + 3, 486);
        if (loc == 1) {
            tile(u, v + 4, 40, 1, 1, marking[loc], 483);
            tile(u, v + width - 5, 40, 1, 1, marking[loc], 483);
        } else {
            for (int n = 0; n < 2; n++)
                tile(u + 5 + n * 19, loc == 0 ? v + width - 2 : v + 2,
                     10, 1, 1, marking[loc], 483);
        }
    }
}

/* Shared staggered edges keep adjacent basin patches watertight. */
static int basinEdge(int u, int band, int side) {
    static const int edges[2][4] = {{0, 12, 28, 48}, {0, 18, 43, 72}};
    int jitter = band ? ((u / 40 * 11 + band * 7) % 19) - 9 : 0;
    return side ? WIDTH + edges[side][band] + jitter : -edges[side][band] - jitter;
}

static void basinPatch(int u, int band, int side, int loc) {
    static const int heights[2][4] = {{-4, -2, 1, -5}, {-4, -6, -11, -18}};
    const int *z = heights[side];
    int a = basinEdge(u, band, side), b = basinEdge(u + 40, band, side);
    int c = basinEdge(u + 40, band + 1, side), d = basinEdge(u, band + 1, side);
    Point p = project(u, a, z[band]), q = project(u + 40, b, z[band]);
    Point r = project(u + 40, c, z[band + 1]), s = project(u, d, z[band + 1]);
    /* Each pair spans a complete 40-unit panel. Allow room for its cliff face. */
    if ((p.u < 0 && q.u < 0 && r.u < 0 && s.u < 0) ||
        (p.u > 319 && q.u > 319 && r.u > 319 && s.u > 319) ||
        (p.v < 5 && q.v < 5 && r.v < 5 && s.v < 5) ||
        (p.v > 224 && q.v > 224 && r.v > 224 && s.v > 224)) return;
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0xe8;
    sprite.SIZE = (4 << 8) | 64;
    sprite.SRCA = (ROAD_ART + loc * 32 * 64 * 2) / 8;
    sprite.XA = p.u - 160; sprite.YA = p.v - 112;
    sprite.XB = q.u - 160; sprite.YB = q.v - 112;
    sprite.XC = r.u - 160; sprite.YC = r.v - 112;
    sprite.XD = s.u - 160; sprite.YD = s.v - 112;
    slSetSprite(&sprite, (506 + band) * 65536);
    if (side && band == 2)
        quad(s, r, project(u + 40, c, z[3] - 16),
             project(u, d, z[3] - 16), shade[loc], 510);
}

static void basinProp(int u, int side, int loc) {
    int seed = u / 40;
    /* The near shore stays far enough from the lane that even the tallest
       sprite cannot project over it; the far shore can sit closer. */
    int v = side ? WIDTH + 62 + (seed * 5 % 12) : -23 - (seed * 7 % 17);
    Point pos = {u + 18, v}, p = project(pos.u, pos.v, side ? -15 : -1);
    int frame = loc * 2 + ((seed / 3 + side) & 1);
    int addr = frame < 3 ? PROP_A + frame * PROP_BYTES : PROP_B + (frame - 3) * PROP_BYTES;
    int w = 30 + (seed % 3) * 5, h = w * 56 / 48;
    if (p.u + w / 2 < 0 || p.u - w / 2 > 319 || p.v < 25 || p.v - h > 224) return;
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
static void installation(int u,int loc) {
    Point pos={u,-21}, p=project(u,-21,0);
    if (p.u < -40 || p.u > 360 || p.v < 16 || p.v > 265) return;
    int addr=LANDMARK_BASE+loc*LANDMARK_BYTES;
    int pose=(game.tick>>4)&1;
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
static void relay(void) {
    Point p = relaySite(game.locale);
    if (!visible(p)) return;
    int u=p.u, v=p.v, depth=depthAt(p);
    int ink=game.relayOwner==0 ? RGB(5,31,24) : game.relayOwner==1 ? RGB(31,10,8) : RGB(31,23,10);
    /* Ground transponder: keep the moving beacon above the mast but below
       nearby units in the depth sort. Four corner markers frame its radius. */
    for (int i=-1;i<=1;i+=2) for (int j=-1;j<=1;j+=2) {
        tile(u+i*16-2,v+j*16,5,1,1,ink,478);
        tile(u+i*16,v+j*16-2,1,5,1,ink,478);
    }
    slab(u-4,v-4,8,8,3,0,RGB(17,20,19),RGB(7,8,10),RGB(9,11,13),depth);
    slab(u-1,v-1,2,2,13,2,ink,RGB(9,13,15),RGB(13,16,17),depth-2);
    int z=17+((game.tick>>3)&1);
    Point a=project(u,v,z+4), b=project(u+3,v,z), c=project(u,v,z-3), d=project(u-3,v,z);
    quad(a,b,c,d,ink,depth-6);
}
void arena(int column, int row, int planning) {
    int loc = game.locale;
    slScrPosNbg1((camera / 96) * 65536, 0);
    for (int u = 0; u < LENGTH; u += 40)
        for (int side = 0; side < 2; side++) {
            if (absval(u + 20 - camera) > 315) continue;
            for (int band = 0; band < 3; band++) basinPatch(u, band, side, loc);
            if ((u / 40 + side) % 2 == 0) basinProp(u, side, loc);
        }
    for (int u = 0; u < LENGTH; u += 40) {
        if (absval(u + 20 - camera) > 226)
            continue;
        slab(u, 0, 40, WIDTH, 5, -5, ground[loc], shade[loc], shade[loc], 494);
        road(u, 0, WIDTH, loc, 490);
        terrainDetail(u, loc);
        if (game.mission==7) irisGrid(u);
    }
    installation(157,loc); installation(344,loc); installation(518,loc);
    relay();
    if (planning && camera < 290) {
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
        structures(s);
        for (int i = 0; i < game.count[s]; i++)
            drawVehicle(s, i);
    }
}
