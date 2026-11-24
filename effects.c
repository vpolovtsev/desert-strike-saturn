#include "display.h"
#include "sound.h"
#define LIMIT 90
#define FX_BASE 0x68000
enum { FLAME, DUST, PLASMA, SPORE, SPARK };
typedef struct {
    int u, v, z, du, dv, dz, ttl, life, kind, start, end;
} Particle;
static Particle particles[LIMIT];
static int nextSlot;
static unsigned seed = 42;
static short hp[2][MAX_UNITS], wall[2][2], base[2];
static unsigned char previousShield[2][MAX_UNITS];
static Point previousPosition[2][MAX_UNITS];
static int oldCount[2], oldWave;
static int randomPart(int max) {
    seed = seed * 1664525u + 1013904223u;
    return (seed >> 16) % max;
}
void effectsInit(void) {
    static int resident;
    for (int i=0;i<LIMIT;i++) particles[i].ttl=0;
    if (resident) return;
    resident=1;
    volatile Uint16 *out = (volatile Uint16 *)(SpriteVRAM + FX_BASE);
    for (int k = 0; k < 5; k++)
        for (int y = -8; y < 8; y++)
            for (int x = -8; x < 8; x++) {
                int d = x * x + y * y, noise = (x * x + 3 * y * y + 7 * x * y) & 7;
                Uint16 c = 0;
                if (k == FLAME && d < 49 + noise)
                    c = d < 9 ? RGB(31, 30, 23) : d < 26 ? RGB(31, 22, 6) : RGB(27, 8, 2);
                if (k == DUST && d < 44 + noise && ((x + y) & 1))
                    c = d < 23 ? RGB(12, 12, 13) : RGB(8, 8, 10);
                if (k == PLASMA && d < 48)
                    c = d < 10 ? RGB(31, 31, 31) : d > 30 ? RGB(12, 23, 31) : RGB(21, 13, 30);
                if (k == SPORE && d < 40 + noise)
                    c = d < 14 ? RGB(28, 31, 12) : RGB(11, 23, 6);
                if (k == SPARK && (d < 8 || (x == 0 || y == 0) && d < 47))
                    c = RGB(31, 27, 15);
                *out++ = c;
            }
}
static void emit(Point p, int z, int kind, int life, int start, int end, int scatter) {
    Particle *q = &particles[nextSlot];
    nextSlot = (nextSlot + 1) % LIMIT;
    q->u = p.u * 16;
    q->v = p.v * 16;
    q->z = z * 16;
    q->du = randomPart(2 * scatter + 1) - scatter;
    q->dv = randomPart(2 * scatter + 1) - scatter;
    q->dz = kind == DUST ? 6 : 4 + randomPart(14);
    q->kind = kind;
    q->ttl = q->life = life;
    q->start = start;
    q->end = end;
}
static void burst(Point p, int race, int large) {
    int size = large ? 27 : 17;
    emit(p, 6, race == 2 ? SPORE : race == 1 ? PLASMA : FLAME, 12, 4, size, 0);
    for (int i = 0; i < (large ? 9 : 5); i++)
        emit(p, 5, i % 3 ? SPARK : DUST, 11 + randomPart(12), 3, i % 3 ? 1 : 12, 15);
    emit(p, 5, DUST, 24, 5, size - 3, 4);
}
void effectsBefore(void) {
    oldWave = game.wave;
    for (int s = 0; s < 2; s++) {
        base[s] = game.base[s];
        oldCount[s] = game.count[s];
        for (int i = 0; i < game.count[s]; i++) {
            hp[s][i] = game.field[s][i].hp;
            previousShield[s][i]=game.field[s][i].shield;
            previousPosition[s][i] = game.field[s][i].position;
        }
        for (int t = 0; t < 2; t++)
            wall[s][t] = game.fort[s][t].hp;
    }
}
void effectsAfter(void) {
    int shot[2] = {0,0}, breach = 0;
    for (int s = 0; s < 2; s++) {
        for (int i = 0; i < oldCount[s]; i++) {
            Vehicle *v = &game.field[s][i];
            if (hp[s][i] <= 0)
                continue;
            if (oldWave==game.wave && v->hp>0) {
                if (v->hp>hp[s][i]) {
                    emit(v->position,12,game.race[s]==2?SPORE:SPARK,12,7,2,2);
                } else if (v->shield>previousShield[s][i])
                    emit(v->position,9,PLASMA,10,10,2,0);
            }
            if (oldWave != game.wave || v->hp <= 0)
                burst(previousPosition[s][i], game.race[s], 0);
            else if (v->flash == 6) {
                Point p = v->position, aim = v->aim;
                if (p.u >= camera-130 && p.u <= camera+130) shot[s] = 1;
                if (v->kind==3) {
                    emit(p,14,game.race[s]==0?SPARK:game.race[s]==1?PLASMA:SPORE,10,4,13,0);
                    emit(aim,5,SPARK,6,3,6,3);
                } else if (game.race[s] == 0) {
                    if (v->kind == 0) {
                        emit(p, 8, PLASMA, 6, 5, 2, 1);
                        emit(aim, 6, SPARK, 8, 3, 8, 2);
                    } else if (v->kind == 1) {
                        emit(p, 5, DUST, 14, 6, 13, 5);
                        emit(aim, 5, SPARK, 10, 4, 11, 4);
                    } else {
                        emit(p, 10, PLASMA, 9, 10, 3, 1);
                        emit(aim, 6, FLAME, 12, 6, 19, 2);
                        emit(aim, 5, DUST, 18, 5, 16, 5);
                    }
                } else {
                    emit(aim, 6, game.race[s] == 2 ? SPORE : PLASMA, 8, 3, 10, 1);
                }
            }
        }
        for (int t = 0; t < 2; t++)
            if (wall[s][t] > 0 && game.fort[s][t].hp <= 0) {
                burst(building(s, t), game.race[s], 1);
                breach = 1;
            }
        if (base[s] > 0 && game.base[s] <= 0) {
            burst(building(s, 2), game.race[s], 1);
            breach = 1;
        }
    }
    if (breach) playFx(SFX_BREACH);
    else for (int s=0; s<2; s++)
        if (shot[s] && (!s || !shot[0] || game.race[0] != game.race[1]))
            playFx(SFX_UNION + game.race[s]);
}
void effectsDraw(void) {
    for (int i = 0; i < LIMIT; i++) {
        Particle *q = &particles[i];
        if (!q->ttl)
            continue;
        int size = q->end + (q->start - q->end) * q->ttl / q->life;
        Point p = project(q->u / 16, q->v / 16, q->z / 16);
        if (p.u >= -24 && p.u <= 344 && p.v >= -24 && p.v <= 248) {
            SPRITE sprite = {0};
            sprite.CTRL = 1;
            sprite.PMOD = 0xa8;
            sprite.SIZE = (2 << 8) | 16;
            sprite.SRCA = (FX_BASE + q->kind * 512) / 8;
            sprite.XA = p.u - 160 - size / 2;
            sprite.YA = p.v - 112 - size / 2;
            sprite.XC = sprite.XA + size;
            sprite.YC = sprite.YA + size;
            slSetSprite(&sprite, (depthAt((Point){q->u / 16, q->v / 16}) - 8) * 65536);
        }
        q->u += q->du;
        q->v += q->dv;
        q->z += q->dz;
        if (q->kind == SPARK)
            q->dz -= 2;
        q->ttl--;
    }
}
