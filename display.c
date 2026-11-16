#include "display.h"

#define TEX_BASE 0x40000
#define BASE_ART 0x6a000
#define ROAD_ART 0x76000
extern const Uint16 buildings[], roads[];
#define FRAME_PIXELS (48 * 40)
extern const Uint16 unitFrames[];
extern const unsigned char pictures[];
const Uint16 accent[] = {RGB(30, 18, 7), RGB(13, 26, 30), RGB(16, 27, 10)};
static const Uint16 ground[] = {RGB(19, 11, 7), RGB(10, 11, 17), RGB(9, 15, 12)};
static const Uint16 shade[] = {RGB(12, 7, 5), RGB(6, 7, 12), RGB(5, 9, 8)};
int camera;
static int currentArt = -1;
void art(int id) {
    if (id == currentArt)
        return;
    currentArt = id;
    const unsigned char *paletteBytes = pictures + id * (512 + 320 * 224),
                        *pix = paletteBytes + 512;
    Uint16 colors[256];
    for (int i = 0; i < 256; i++)
        colors[i] = (paletteBytes[i * 2] << 8) | paletteBytes[i * 2 + 1];
    slBitMapNbg1(COL_TYPE_32768, BM_512x256, (void *)VDP2_VRAM_A0);
    slPriorityNbg1(1);
    slPrioritySpr0(4);
    slPriorityNbg0(7);
    slScrAutoDisp(NBG0ON | NBG1ON);
    volatile Uint16 *v = (volatile Uint16 *)VDP2_VRAM_A0;
    for (int y = 0; y < 224; y++)
        for (int x = 0; x < 320; x++)
            v[y * 512 + x] = colors[*pix++];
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
void number(int x, int y, int n) {
    char t[4] = "   ";
    if (n < 0)
        n = 0;
    if (n > 999)
        n = 999;
    if (n >= 100)
        t[0] = '0' + n / 100;
    if (n >= 10)
        t[1] = '0' + n / 10 % 10;
    t[2] = '0' + n % 10;
    lineText(x, y, t);
}
static int absval(int n) { return n < 0 ? -n : n; }
void paintUnits(void) {
    volatile Uint16 *v = (volatile Uint16 *)(SpriteVRAM + TEX_BASE);
    for (int i = 0; i < 9 * 4 * FRAME_PIXELS; i++)
        v[i] = unitFrames[i];
    v = (volatile Uint16 *)(SpriteVRAM + BASE_ART);
    for (int i = 0; i < 9 * 56 * 48; i++)
        v[i] = buildings[i];
    v = (volatile Uint16 *)(SpriteVRAM + ROAD_ART);
    for (int i = 0; i < 3 * 32 * 64; i++)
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
    tile(pos.u - 5, pos.v - 3, 12, 8, 0, shade[game.race[1]], 464);
    tile(pos.u - 4, pos.v + 4, 7, 2, 0, s ? RGB(31, 9, 8) : RGB(7, 28, 23), 460);
    int pose = 0;
    if (v->flash)
        pose = 3;
    else if (game.fighting && !v->cooldown)
        pose = 1 + ((game.tick / 8 + i) & 1);
    int index = (race * 3 + k) * 4 + pose;
    SPRITE sprite = {0};
    Point facing = heading[v->facing];
    sprite.CTRL = (facing.u - facing.v < 0 || (facing.u == facing.v && s)) ? 0x10 : 0;
    sprite.PMOD = 0xa8;
    sprite.SIZE = (6 << 8) | 40;
    sprite.SRCA = (TEX_BASE + index * FRAME_PIXELS * 2) / 8;
    sprite.XA = p.u - 160 - 24;
    sprite.YA = p.v - 112 - 36;
    if (race == 1 && k > 0 && game.fighting)
        sprite.YA -= 1 + ((game.tick / 9 + i) & 1);
    if (v->flash > 3)
        sprite.XA += (sprite.CTRL & 0x10) ? 1 : -1;
    slSetSprite(&sprite, depth * 65536);
    if (v->flash && (race == 1 || (race == 0 && k == 2)))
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
static void road(int u, int loc) {
    Point a = project(u, 0, 0), b = project(u + 40, 0, 0), c = project(u + 40, WIDTH, 0),
          d = project(u, WIDTH, 0);
    SPRITE sprite = {0};
    sprite.CTRL = 2;
    sprite.PMOD = 0xe8;
    sprite.SIZE = (4 << 8) | 64;
    sprite.SRCA = (ROAD_ART + loc * 32 * 64 * 2) / 8;
    sprite.XA = a.u - 160;
    sprite.YA = a.v - 112;
    sprite.XB = b.u - 160;
    sprite.YB = b.v - 112;
    sprite.XC = c.u - 160;
    sprite.YC = c.v - 112;
    sprite.XD = d.u - 160;
    sprite.YD = d.v - 112;
    slSetSprite(&sprite, 490 * 65536);
}
void arena(int column, int row, int planning) {
    int loc = game.race[1];
    for (int u = 0; u < LENGTH; u += 40) {
        if (absval(u + 20 - camera) > 226)
            continue;
        slab(u, 0, 40, WIDTH, 5, -5, ground[loc], shade[loc], shade[loc], 494);
        road(u, loc);
    }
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
