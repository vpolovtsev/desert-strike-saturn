#include "display.h"

/* Reconstruct the static panel beneath a dirty character instead of keeping
   a full-screen shadow bitmap in work RAM. */
typedef struct { int x, y, w, h, color, cap; } Panel;
static Panel drawn[16];
static int panels, portraitKey = -1;
static unsigned char letters[28][40];
static volatile Uint16 *const hud = (volatile Uint16 *)VDP2_VRAM_B0;
extern const Uint16 unitFrames[];

/* Original squared-off 5x7 cockpit lettering. Each row is a five-bit mask. */
static const char alphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 >/<+-:.,!?";
static const unsigned char glyph[][7] = {
    {14, 17, 17, 31, 17, 17, 17}, {30, 17, 17, 30, 17, 17, 30}, {15, 16, 16, 16, 16, 16, 15},
    {30, 17, 17, 17, 17, 17, 30}, {31, 16, 16, 30, 16, 16, 31}, {31, 16, 16, 30, 16, 16, 16},
    {15, 16, 16, 19, 17, 17, 15}, {17, 17, 17, 31, 17, 17, 17}, {31, 4, 4, 4, 4, 4, 31},
    {7, 2, 2, 2, 2, 18, 12},      {17, 18, 20, 24, 20, 18, 17}, {16, 16, 16, 16, 16, 16, 31},
    {17, 27, 21, 21, 17, 17, 17}, {17, 25, 25, 21, 19, 19, 17}, {14, 17, 17, 17, 17, 17, 14},
    {30, 17, 17, 30, 16, 16, 16}, {14, 17, 17, 17, 21, 18, 13}, {30, 17, 17, 30, 20, 18, 17},
    {15, 16, 16, 14, 1, 1, 30},   {31, 4, 4, 4, 4, 4, 4},       {17, 17, 17, 17, 17, 17, 14},
    {17, 17, 17, 17, 10, 10, 4},  {17, 17, 17, 21, 21, 27, 17}, {17, 17, 10, 4, 10, 17, 17},
    {17, 17, 10, 4, 4, 4, 4},     {31, 1, 2, 4, 8, 16, 31},     {14, 17, 19, 21, 25, 17, 14},
    {4, 12, 4, 4, 4, 4, 14},      {30, 1, 1, 14, 16, 16, 31},   {30, 1, 1, 14, 1, 1, 30},
    {18, 18, 18, 31, 2, 2, 2},    {31, 16, 16, 30, 1, 1, 30},   {14, 16, 16, 30, 17, 17, 14},
    {31, 1, 2, 4, 4, 4, 4},       {14, 17, 17, 14, 17, 17, 14}, {14, 17, 17, 15, 1, 1, 14},
    {0, 0, 0, 0, 0, 0, 0},        {16, 8, 4, 2, 4, 8, 16},      {1, 2, 2, 4, 8, 8, 16},
    {1, 2, 4, 8, 4, 2, 1},        {0, 4, 4, 31, 4, 4, 0},       {0, 0, 0, 31, 0, 0, 0},
    {0, 0, 4, 0, 4, 0, 0},        {0, 0, 0, 0, 0, 0, 4},        {0, 0, 0, 0, 0, 4, 8},
    {4, 4, 4, 4, 4, 0, 4},        {14, 17, 1, 2, 4, 0, 4}};
static void pixel(int x, int y, Uint16 color) {
    if (x >= 0 && x < 320 && y >= 0 && y < 224)
        hud[y * 512 + x] = color;
}
static void solid(int x, int y, int w, int h, Uint16 color, int keep) {
    (void)keep;
    int x0 = x < 0 ? 0 : x, y0 = y < 0 ? 0 : y;
    int x1 = x + w > 320 ? 320 : x + w;
    int y1 = y + h > 224 ? 224 : y + h;
    for (int j = y0; j < y1; j++)
        for (int i = x0; i < x1; i++)
            hud[j * 512 + i] = color;
}
static Uint16 background(int x, int y) {
    Uint16 color = 0;
    for (int i = 0; i < panels; i++) {
        Panel *p = &drawn[i];
        int dx = x - p->x, dy = y - p->y;
        if (dx < 0 || dy < 0 || dx >= p->w || dy >= p->h)
            continue;
        if (p->cap) {
            color = dy == 0 ? RGB(14, 17, 18)
                    : dy == 13 ? RGB(1, 2, 3) : RGB(5, 8, 10);
            continue;
        }
        color = dy == 0 ? RGB(20, 23, 24)
              : dy == 1 ? RGB(10, 13, 15)
              : dy == p->h - 1 ? RGB(2, 3, 4)
              : dy < 5 || dy >= p->h - 4 ? RGB(6, 9, 11)
              : (dy & 3) == 0 ? RGB(3, 5, 7) : RGB(3, 4, 6);
        if (dx < 2 && dy >= 2 && dy < p->h - 2)
            color = p->color;
        for (int n = 0; n < 4; n++)
            if (dx >= p->w - 29 + n * 6 && dx < p->w - 26 + n * 6 &&
                dy >= 1 && dy < 3)
                color = p->color;
        if (dx >= p->w - 3 && dx < p->w - 1 &&
            dy >= p->h - 4 && dy < p->h - 2)
            color = RGB(18, 20, 21);
    }
    return color;
}
void clearText(void) {
    panels = 0;
    portraitKey = -1;
    slBitMapNbg0(COL_TYPE_32768, BM_512x256, (void *)VDP2_VRAM_B0);
    slPriorityNbg0(7);
    for (int y = 0; y < 28; y++)
        for (int x = 0; x < 40; x++)
            letters[y][x] = 0;
    solid(0, 0, 320, 224, 0, 1);
}
void panel(int x, int y, int w, int h, int color) {
    for (int i = 0; i < panels; i++)
        if (!drawn[i].cap && drawn[i].x == x && drawn[i].y == y)
            return;
    if (panels < 16)
        drawn[panels++] = (Panel){x, y, w, h, color, 0};
    for (int j = 0; j < h; j++) {
        int c = j == 0                ? RGB(20, 23, 24)
                : j == 1              ? RGB(10, 13, 15)
                : j == h - 1          ? RGB(2, 3, 4)
                : j < 5 || j >= h - 4 ? RGB(6, 9, 11)
                                      : ((j & 3) == 0 ? RGB(3, 5, 7) : RGB(3, 4, 6));
        solid(x, y + j, w, 1, c, 1);
    }
    solid(x, y + 2, 2, h - 4, color, 1);
    for (int i = 0; i < 4; i++)
        solid(x + w - 29 + i * 6, y + 1, 3, 2, color, 1);
    solid(x + w - 3, y + h - 4, 2, 2, RGB(18, 20, 21), 1);
}
static void letter(int col, int row, unsigned char ch) {
    if (ch >= 'a' && ch <= 'z')
        ch -= 32;
    if (letters[row][col] == ch)
        return;
    letters[row][col] = ch;
    int index = 0;
    while (alphabet[index] && alphabet[index] != ch)
        index++;
    if (!alphabet[index])
        index = 36;
    for (int y = 0; y < 8; y++)
        for (int x = 0; x < 8; x++) {
            int px = col * 8 + x, py = row * 8 + y;
            Uint16 ink = background(px, py);
            /* Keep each five-pixel glyph upright inside its eight-pixel cell. */
            int sx = x - 1;
            if (y < 7 && sx >= 0 && sx < 5 && (glyph[index][y] & (16 >> sx)))
                ink = RGB(30, 31, 28);
            pixel(px, py, ink);
        }
}
void lineText(int x, int y, char *s) {
    while (*s && x < 40)
        letter(x++, y, *s++);
}
void meter(int x, int y, int w, int value, int max, int color) {
    int filled = value > 0 ? (value * w + max - 1) / max : 0;
    for (int i = 0; i < w; i++)
        for (int j = 0; j < 3; j++)
            pixel(x + i, y + j, i % 6 == 5 ? RGB(4, 6, 7) : i < filled ? color : RGB(9, 10, 12));
}
void portrait(int race, int kind) {
    int key = race * 3 + kind;
    if (portraitKey == key)
        return;
    portraitKey = key;
    const Uint16 *src = unitFrames + (race * 3 + kind) * 4 * 48 * 40;
    for (int y = 0; y < 32; y++)
        for (int x = 0; x < 39; x++) {
            Uint16 c = src[(y * 40 / 32) * 48 + x * 48 / 39];
            if (!c)
                c = (x == 0 || y == 0 || x == 38 || y == 31)
                        ? accent[race]
                        : ((x % 8 == 0 || y % 8 == 0) ? RGB(6, 11, 11) : RGB(3, 7, 8));
            pixel(5 + x, 169 + y, c);
        }
}
void armoryCard(int race, int kind, int variant) {
    int key = 16 + (race*3 + kind)*2 + variant;
    if (key == portraitKey) return;
    portraitKey = key;
    int ink = accent[race];
    const Uint16 *src = unitFrames + ((race*3+kind)*4 + (variant ? 3 : 0))*48*40;
    /* Copy each scanline twice: the magnified, native-pixel specimen is
       drawn only when the selected loadout changes, not every video frame. */
    for (int y=0;y<40;y++) {
        volatile Uint16 *out = hud + (39+y*2)*512 + 16;
        for (int x=0;x<48;x++) {
            int c=*src++;
            if (!c) c=(x%8==0 || y%8==0) ? RGB(6,11,13) : RGB(3,6,9);
            out[0]=out[1]=out[512]=out[513]=c;
            out += 2;
        }
    }
    Ratings r=ratings(race,kind,variant);
    int val[]={r.hull,r.shot,r.reach}, max[]={21,8,54};
    char *label[]={"HULL","SHOT","REACH"};
    for (int i=0;i<3;i++) {
        int y=6+i*3;
        lineText(17,y,label[i]);
        number(34,y,val[i]);
        meter(138,y*8+10,155,val[i],max[i],ink);
    }
}
void radar(void) {
    const int x = 247, y = 170, w = 66, h = 29;
    solid(x, y, w, h, RGB(2, 7, 7), 0);
    for (int i = 0; i < w; i += 8)
        solid(x + i, y, 1, h, RGB(4, 10, 10), 0);
    for (int i = 0; i < h; i += 7)
        solid(x, y + i, w, 1, RGB(4, 10, 10), 0);
    int left = (camera - 82) * w / LENGTH, right = (camera + 82) * w / LENGTH;
    if (left < 0) left = 0;
    if (left >= w) left = w - 1;
    if (right < 0) right = 0;
    if (right >= w) right = w - 1;
    solid(x + left, y, right - left, 1, RGB(18, 23, 19), 0);
    solid(x + left, y + h - 1, right - left, 1, RGB(18, 23, 19), 0);
    solid(x + left, y, 1, h, RGB(18, 23, 19), 0);
    solid(x + right, y, 1, h, RGB(18, 23, 19), 0);
    for (int s = 0; s < 2; s++) {
        Uint16 c = s ? RGB(31, 9, 6) : RGB(9, 29, 21);
        solid(x + (s ? w - 4 : 1), y + 12, 3, 5, c, 0);
        for (int i = 0; i < game.count[s]; i++) {
            Vehicle *v = &game.field[s][i];
            if (v->hp > 0) {
                int u = v->position.u * (w - 2) / LENGTH;
                int vpos = v->position.v * (h - 2) / WIDTH;
                if (u < 0) u = 0;
                if (u > w - 2) u = w - 2;
                if (vpos < 0) vpos = 0;
                if (vpos > h - 2) vpos = h - 2;
                solid(x + u, y + vpos, 2, 2, c, 0);
            }
        }
    }
}
void commandKeys(int engaged) {
    static const char *labels[2][4] = {{"A BUY", "B TYPE", "X WORKS", "START GO"},
                                       {"L / R PAN", "Y PAUSE", "ALLY GRN", "FOE RED"}};
    for (int i = 0; i < 4; i++) {
        int x = 4 + i * 79;
        /* Pressed-metal key caps occupy the final command row. */
        int known = 0;
        for (int j = 0; j < panels; j++)
            if (drawn[j].cap && drawn[j].x == x)
                known = 1;
        if (!known && panels < 16) {
            drawn[panels++] = (Panel){x, 207, 76, 14, 0, 1};
            solid(x, 207, 76, 14, RGB(5, 8, 10), 1);
            solid(x, 207, 76, 1, RGB(14, 17, 18), 1);
            solid(x, 220, 76, 1, RGB(1, 2, 3), 1);
        }
        lineText(1 + i * 10, 26, (char *)labels[engaged != 0][i]);
    }
}
