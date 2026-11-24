#include "display.h"
#include "cockpit.h"
#include "typography.h"
#include "typeface.h"

/* All screens submit persistent strings (dispatch table, unit catalog, or
   literals). Numerals carry their value separately; never cache stack text.
   Fields are keyed by origin so changing alignment or length removes old ink. */
typedef struct {
    const char *text;
    short x,width,left,right;
    unsigned char y,face,align,used;
    int value;
} Field;
static Field boxes[64];
static volatile Uint16 *const inkPlane=(volatile Uint16 *)VDP2_VRAM_B0;

void uiTypeReset(void) {
    for (unsigned i=0;i<64;i++) boxes[i].used=0;
}
static Field *boxAt(int x,int y) {
    unsigned i=((unsigned)x*17u+(unsigned)y*13u)&63u;
    while (boxes[i].used && (boxes[i].x!=x || boxes[i].y!=y)) i=(i+1)&63u;
    return &boxes[i];
}
static const Glyph *shape(unsigned char c,int face) {
    if (face==UI_TITLE) {
        if (c>='a' && c<='z') c-=32;
        if (c>='A' && c<='Z') return &deckCaps[c-'A'];
    }
    return c>=32 && c<127 && textFace[c-32].w ? &textFace[c-32] : &textFace['?'-32];
}
static int advance(const Glyph *g,int face,unsigned char c) {
    return face==UI_VALUE && c>='0' && c<='9' ? 6 : g->w+1;
}
static void drawGlyph(const Glyph *g,int x,int y,Uint16 ink) {
    for (int j=0;j<9;j++) {
        unsigned row=g->row[j];
        volatile Uint16 *end=inkPlane+(y+j)*512+x+g->w;
        while (row) {
            --end;
            if (row&1) *end=ink;
            row>>=1;
        }
    }
}
static void field(int x,int y,int w,int face,int align,const char *key,int value) {
    if (x<0 || y<0 || y+9>224 || w<=0 || x>=320) return;
    if (w>320-x) w=320-x;
    Field *b=boxAt(x,y);
    if (b->used && b->text==key && b->value==value && b->face==face && b->align==align && b->width==w) return;
    if (b->used) for (int j=y;j<y+9;j++) {
        volatile Uint16 *d=inkPlane+j*512+b->left;
        for (int i=b->left;i<b->right;i++) *d++=uiPaper(i,j);
    }
    char digits[12];
    const char *s=key;
    if (!key) {
        char *p=digits+sizeof(digits)-1; *p=0;
        unsigned n=value<0?0u-(unsigned)value:(unsigned)value;
        do { *--p=(char)('0'+n%10u); n/=10u; } while (n);
        if (value<0) *--p='-';
        s=p;
    }
    int width=0,count=0,trail=0;
    while (s[count]) {
        unsigned char c=s[count];int a=advance(shape(c,face),face,c);
        if (width+a-1>w) {
            while (count && width+5>w) { c=s[--count];width-=advance(shape(c,face),face,c); }
            trail=(width+5<=w);break;
        }
        width+=a; count++;
    }
    width=trail?width+5:width?width-1:0;
    int start=x+(align==UI_RIGHT?w-width:align==UI_CENTER?(w-width)/2:0),pen=start;
    Uint16 ink=uiInk(face);
    for (int i=0;i<count;i++) {
        unsigned char c=s[i]; const Glyph *g=shape(c,face);
        int a=advance(g,face,c);
        drawGlyph(g,pen+(a-g->w-1),y,ink);
        pen+=a;
    }
    if (trail) {
        volatile Uint16 *dots=inkPlane+(y+6)*512+pen;
        dots[0]=dots[2]=dots[4]=ink;
    }
    b->text=key; b->value=value; b->x=x; b->y=y; b->width=w; b->face=face; b->align=align;
    b->left=start; b->right=start+width; b->used=1;
}
void uiText(int x,int y,int w,int face,int align,const char *s) { field(x,y,w,face,align,s,0); }
void uiNumber(int x,int y,int w,int value,int face) { field(x,y,w,face,UI_RIGHT,0,value); }
