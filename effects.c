#include "chassis_art.h"
#include "sound.h"

/* Shared flight cels followed by twelve impact cels per fleet. */
#define FX_BASE 0x76000
#define FX_CLUTS 96
enum { FX_FLIGHT_FRAMES=7, FX_FLEET_FRAMES=12,
       FX_BYTES=FX_CLUTS+(FX_FLIGHT_FRAMES+3*FX_FLEET_FRAMES)*128 };
typedef char EffectFits[(FX_BASE+FX_BYTES<=0x77c20)?1:-1];
extern const Uint32 ordnanceAtlas[FX_BYTES/4];
#define LIMIT 64
enum { TRACER, DUAL, LANCE, RESONANCE, COIL_A, COIL_B, GLOB,
       CORE, FRONT, DEBRIS_A, DEBRIS_B, SUPPORT, IGNITE, FLASH, SHOCK,
       PLUME, SHRED, EMBERS, ASH };
enum { TRAVEL, BLAST, MOTE, AURA };
typedef struct {
    /* 1/16 world units: even the 1080-unit expedition fits in a short. */
    short u,v,du,dv;
    unsigned char type, race, frame, age, life, size, active, height;
    signed char dirX, dirY;
} Effect;
static Effect effects[LIMIT];
static short hp[2][MAX_UNITS], wall[2][2], base[2];
static unsigned char previousShield[2][MAX_UNITS];
static struct {short u,v;} previousPosition[2][MAX_UNITS];
static int oldCount[2], oldWave, shotDelay, deathDelay;
/* Tactical inlays end before the scar bank; rival CLUTs start at 0x7c000. */
enum { SCAR_BASE=0x7b500, SCAR_CLUT=32, SCAR_IMAGE=256, SCAR_IMAGES=9,
       SCAR_END=SCAR_BASE+SCAR_CLUT+SCAR_IMAGES*SCAR_IMAGE,
       SCAR_LIMIT=40, SCAR_COLS=34, SCAR_ROWS=6 };
typedef char ScarVramBounds[(SCAR_BASE>=0x77c20+7200 &&
                             SCAR_BASE%32==0 && SCAR_END==PLANET_LIGHT_BASE)?1:-1];
typedef struct {
    short u,v;
    unsigned char next,radius,depth;
} Scar;
static Scar scars[SCAR_LIMIT];
/* Index plus one; zero terminates a bucket chain. Cells are 32 world units. */
static unsigned char scarCells[SCAR_COLS*SCAR_ROWS], scarCount, scarReplace;
extern const unsigned char impactBasins[];

static int scarCell(int u,int v) {
    if (u<0 || v<0 || u>=SCAR_COLS*32 || v>=SCAR_ROWS*32) return -1;
    return (v>>5)*SCAR_COLS+(u>>5);
}

static void scarImpact(Point p,int force) {
    int cell=scarCell(p.u,p.v), radius=force==2?17:force?12:7;
    int cx=p.u>>5, cy=p.v>>5;
    if (cell<0) return;
    /* Consolidate repeated hits instead of rapidly evicting an active site. */
    for (int y=cy-1;y<=cy+1;y++) for (int x=cx-1;x<=cx+1;x++) {
        if (x<0 || x>=SCAR_COLS || y<0 || y>=SCAR_ROWS) continue;
        for (int n=scarCells[y*SCAR_COLS+x];n;n=scars[n-1].next) {
            Scar *s=&scars[n-1];
            int du=p.u-s->u,dv=p.v-s->v;
            if (du*du+dv*dv<=36) {
                if (s->radius<radius) s->radius=radius;
                if (s->depth<4) {
                    s->depth++;
                    if (s->radius<17) s->radius++;
                }
                return;
            }
        }
    }
    int index;
    if (scarCount<SCAR_LIMIT) index=scarCount++;
    else {
        index=scarReplace;
        if (++scarReplace==SCAR_LIMIT) scarReplace=0;
        Scar *old=&scars[index];
        int previous=scarCell(old->u,old->v);
        unsigned char *link=&scarCells[previous];
        while (*link && *link!=index+1) link=&scars[*link-1].next;
        if (*link) *link=old->next;
    }
    Scar *s=&scars[index];
    s->u=p.u; s->v=p.v; s->radius=radius; s->depth=force+1;
    s->next=scarCells[cell]; scarCells[cell]=index+1;
}

int terrainDent(int u,int v) {
    if (!scarCount || scarCell(u,v)<0) return 0;
    int dent=0,lo=(u-17)>>5,hi=(u+17)>>5,top=(v-17)>>5,end=(v+17)>>5;
    if (lo<0) lo=0;
    if (hi>=SCAR_COLS) hi=SCAR_COLS-1;
    if (top<0) top=0;
    if (end>=SCAR_ROWS) end=SCAR_ROWS-1;
    for (int y=top;y<=end;y++) for (int x=lo;x<=hi;x++) {
        for (int n=scarCells[y*SCAR_COLS+x];n;n=scars[n-1].next) {
            Scar *s=&scars[n-1];
            int du=u-s->u,dv=v-s->v, d=du*du+dv*dv;
            int r=s->radius, value;
            if (d>=r*r) continue;
            value=d*4<r*r ? s->depth : (s->depth+1)/2;
            if (value>dent) dent=value;
        }
    }
    return dent;
}

/* Match the exposed layers to this location's minerals, not just its biome. */
void terrainScarsPalette(const volatile Uint16 *stone) {
    static const unsigned char rank[]={0,1,1,2,3,5,7,9,4};
    volatile Uint16 *out=(volatile Uint16 *)(SpriteVRAM+SCAR_BASE);
    out[0]=0;
    for (int i=1;i<=8;i++) {
        Uint16 c=stone[rank[i]];
        if (i<=2) {
            Uint16 half=(c&0x7bde)>>1;
            c=0x8000|(i==1?half:half+((half&0x7bde)>>1));
        }
        out[i]=c;
    }
}

void terrainScarsDraw(void) {
    for (int i=0;i<scarCount;i++) {
        Scar *s=&scars[i];
        Point p=projectSurface(s->u,s->v,0);
        int d=s->radius*3/2;
        if (p.u+d<0 || p.u-d>=320 || p.v+d/2+4<0 || p.v-d/2-4>=224) continue;
        /* The four corners follow the hillside but not their own depression. */
        Point a=projectSurface(s->u-d,s->v,0),b=projectSurface(s->u,s->v-d,0);
        Point c=projectSurface(s->u+d,s->v,0),e=projectSurface(s->u,s->v+d,0);
        int grade=s->depth>=3?2:s->depth-1;
        SPRITE sprite={0};
        sprite.CTRL=2; sprite.PMOD=0x88;
        sprite.COLR=SCAR_BASE/8;
        sprite.SRCA=(SCAR_BASE+SCAR_CLUT+(game.locale*3+grade)*SCAR_IMAGE)/8;
        sprite.SIZE=(4<<8)|16;
        sprite.XA=a.u-160; sprite.YA=a.v-112; sprite.XB=b.u-160; sprite.YB=b.v-112;
        sprite.XC=c.u-160; sprite.YC=c.v-112; sprite.XD=e.u-160; sprite.YD=e.v-112;
        /* Over tactically painted soil (487), not over a solid gate (482). */
        slSetSprite(&sprite,485*65536);
    }
}
static unsigned seed = 42;

static unsigned randomPart(void) {
    seed = seed * 1664525u + 1013904223u;
    return seed >> 16;
}

void effectsInit(void) {
    static int resident;
    for (int i=0; i<LIMIT; i++) effects[i].active=0;
    for (int i=0;i<SCAR_COLS*SCAR_ROWS;i++) scarCells[i]=0;
    scarCount=scarReplace=0;
    shotDelay=deathDelay=0;
    if (resident) return;
    resident=1;
    unpackCel(impactBasins,celScratch,SCAR_IMAGES*SCAR_IMAGE);
    volatile Uint16 *ink=(volatile Uint16 *)(SpriteVRAM+SCAR_BASE+SCAR_CLUT);
    for (int i=0;i<SCAR_IMAGES*SCAR_IMAGE/2;i++) ink[i]=celScratch[i];
    volatile Uint32 *out=(volatile Uint32 *)(SpriteVRAM+FX_BASE);
    for (int i=0;i<FX_BYTES/4;i++) out[i]=ordnanceAtlas[i];
}

/* Primary shots and blasts may reclaim settling motes, never each other. */
static Effect *allocate(int primary) {
    Effect *mote=0;
    for (int i=0; i<LIMIT; i++) {
        if (!effects[i].active) return &effects[i];
        if (!mote && effects[i].type==MOTE) mote=&effects[i];
    }
    return primary ? mote : 0;
}
static void spawn(Point p, int type, int race, int frame, int life, int size) {
    Effect *q=allocate(type!=MOTE);
    if (!q) return;
    q->u=p.u*16; q->v=p.v*16; q->du=q->dv=0;
    q->type=type; q->race=race; q->frame=frame;
    q->age=0; q->life=life; q->size=size; q->active=1;
}
static void burst(Point p, int race, int large) {
    scarImpact(p,large?2:1);
    spawn(p, BLAST, race, CORE, large ? 24 : 18, large ? 36 : 23);
    for (int i=0; i<(large ? 4 : 2); i++) {
        Effect *q=allocate(0);
        if (!q) break;
        q->u=p.u*16; q->v=p.v*16;
        q->du=(int)(randomPart()&31)-15;
        q->dv=(int)(randomPart()&31)-15;
        q->type=MOTE; q->race=race; q->frame=DEBRIS_A;
        q->age=0; q->life=large ? 28 : 20;
        q->size=large ? 15 : 10; q->active=1;
    }
}
static void fire(Point from, Point to, int race, int kind, int height) {
    Effect *q;
    Point a, b;
    int dx, dy, ax, ay;
    if (kind==3) {
        spawn(from, AURA, race, SUPPORT, 14, 22);
        return;
    }
    if (height==10 && game.mission!=-2 && isMelee(race,kind)) {
        scarImpact(to,0);
        spawn(to,BLAST,race,CORE,14,12);
        return;
    }
    q=allocate(1);
    if (!q) return;
    q->u=from.u*16; q->v=from.v*16;
    q->du=(to.u-from.u)*2; q->dv=(to.v-from.v)*2;
    a=project(from.u,from.v,height);
    b=project(to.u,to.v,7);
    dx=b.u-a.u; dy=b.v-a.v;
    ax=dx<0 ? -dx : dx; ay=dy<0 ? -dy : dy;
    q->dirX=dx<0 ? -1 : 1; q->dirY=dy<0 ? -1 : 1;
    if (ay*2<ax) q->dirY=0;
    else if (ax*2<ay) q->dirX=0;
    q->height=height;
    q->type=TRAVEL; q->race=race;
    q->frame=race==0 ? (kind==0 ? DUAL : TRACER) :
             race==1 ? (kind==2 ? RESONANCE : LANCE) :
             (kind==2 ? GLOB : COIL_A);
    q->age=0; q->life=8; q->size=kind==2 ? 18 : 13; q->active=1;
}
void effectsBefore(void) {
    oldWave=game.wave;
    for (int s=0; s<2; s++) {
        base[s]=game.base[s];
        oldCount[s]=game.count[s];
        for (int i=0; i<game.count[s]; i++) {
            hp[s][i]=game.field[s][i].hp;
            previousShield[s][i]=game.field[s][i].shield;
            previousPosition[s][i].u=game.field[s][i].position.u;
            previousPosition[s][i].v=game.field[s][i].position.v;
        }
        for (int t=0; t<2; t++) wall[s][t]=game.fort[s][t].hp;
    }
}
void effectsAfter(void) {
    int shot[2]={0,0}, breach=0, death=0;
    if (shotDelay) shotDelay--;
    if (deathDelay) deathDelay--;
    for (int s=0; s<2; s++) {
        /* deploy() reuses the array only after alive reaches zero. Old-live
           entries on that tick really died; the replacement slots didn't. */
        for (int i=0; i<oldCount[s]; i++) {
            Vehicle *v=&game.field[s][i];
            if (hp[s][i]<=0) continue;
            if (oldWave==game.wave && v->flash==6) {
                /* A Pod or a simultaneous casualty still gets its last shot. */
                fire(v->position,v->aim,game.race[s],v->kind,10);
                if (v->position.u>=camera-130 && v->position.u<=camera+130) shot[s]=1;
            }
            if (oldWave!=game.wave || v->hp<=0) {
                burst((Point){previousPosition[s][i].u,previousPosition[s][i].v},game.race[s],0);
                if (previousPosition[s][i].u>=camera-130 &&
                    previousPosition[s][i].u<=camera+130) death=1;
            } else if (v->hp>hp[s][i] || v->shield>previousShield[s][i])
                spawn(v->position,AURA,game.race[s],SUPPORT,10,14);
        }
        for (int t=0; t<2; t++) {
            Defense *d=&game.fort[s][t];
            if (wall[s][t]>0 && d->hp<=0) {
                burst(building(s,t),game.race[s],1);
                breach=1;
            }
            if (wall[s][t]>0 && d->flash==5) {
                Point p=building(s,t);
                fire(p,d->aim,game.race[s],2,22);
                if (p.u>=camera-130 && p.u<=camera+130) shot[s]=1;
            }
        }
        if (base[s]>0 && game.base[s]<=0) {
            burst(building(s,2),game.race[s],1);
            breach=1;
        }
    }
    if (breach) { playFx(SFX_BREACH); deathDelay=12; }
    else if (death && !deathDelay) { playFx(SFX_DEATH); deathDelay=12; }
    else if (!shotDelay) for (int s=0; s<2; s++)
        if (shot[s] && (!s || !shot[0] || game.race[0]!=game.race[1])) {
            playFx(SFX_UNION+game.race[s]);
            shotDelay=5;
        }
}
void effectsDraw(int advance) {
    for (int i=0; i<LIMIT; i++) {
        Effect *q=&effects[i];
        Point world, p;
        int frame, size;
        if (!q->active) continue;
        world.u=q->u>>4; world.v=q->v>>4;
        p=project(world.u,world.v,q->type==TRAVEL ?
                  7+(((q->height-7)*(8-q->age))>>3) : 5);
        frame=q->frame; size=q->size;
        if (q->type==TRAVEL && frame==COIL_A && (q->age&1)) frame=COIL_B;
        if (q->type==BLAST) {
            if (q->age<10) groundLight((Point){p.u,p.v+5},q->race,
                                       size/2+(q->age<4?q->age:9-q->age));
            static const unsigned char bloom[24]={CORE,CORE,IGNITE,IGNITE,FLASH,FLASH,
                FLASH,FRONT,FRONT,SHOCK,SHOCK,PLUME,PLUME,PLUME,SHRED,SHRED,
                SHRED,EMBERS,EMBERS,EMBERS,ASH,ASH,ASH,ASH};
            int key=q->life==14?(q->age*7>>2):q->life==18?(q->age*11>>3):q->age;
            frame=bloom[key];
            size=(size*(key<8?7+key*2:key<14?22:19))>>4;
            p.v-=key>>2;
        } else if (q->type==AURA) groundLight((Point){p.u,p.v+5},q->race,10+(q->age&7));
        else if (q->type==MOTE) frame=(q->age&4) ? DEBRIS_A : DEBRIS_B;
        if (p.u>=-48 && p.u<368 && p.v>=-48 && p.v<272) {
            SPRITE sprite={0};
            sprite.CTRL=1; sprite.PMOD=0x88;
            sprite.COLR=(FX_BASE+q->race*32)/8;
            sprite.SRCA=(FX_BASE+FX_CLUTS+(frame+(frame>=CORE?q->race*FX_FLEET_FRAMES:0))*128)/8;
            sprite.SIZE=(2<<8)|16;
            if (q->type==TRAVEL) {
                int half=size>>1, dx, dy;
                if (q->dirX && q->dirY) half=(half*3)>>2;
                dx=q->dirX*half; dy=q->dirY*half;
                sprite.CTRL=2;
                sprite.XA=p.u-160-dx+dy; sprite.YA=p.v-112-dy-dx;
                sprite.XB=p.u-160+dx+dy; sprite.YB=p.v-112+dy-dx;
                sprite.XC=p.u-160+dx-dy; sprite.YC=p.v-112+dy+dx;
                sprite.XD=p.u-160-dx-dy; sprite.YD=p.v-112-dy+dx;
            } else {
                sprite.XA=p.u-160-(size>>1); sprite.YA=p.v-112-(size>>1);
                sprite.XC=sprite.XA+size; sprite.YC=sprite.YA+size;
            }
            slSetSprite(&sprite,(depthAt(world)-8)*65536);
        }
        /* A held glass overlay resubmits the same shot without moving it,
           consuming it or stamping another crater. */
        if (!advance) continue;
        q->u+=q->du; q->v+=q->dv;
        if (++q->age>=q->life) {
            if (q->type==TRAVEL) {
                /* Eight equal fixed-point steps end exactly at the firing aim. */
                Point target={q->u>>4,q->v>>4};
                int race=q->race;
                scarImpact(target,q->size>=18);
                q->active=0;
                spawn(target,BLAST,race,CORE,14,14);
            } else q->active=0;
        }
    }
}
