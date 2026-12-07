/* Groundglass site records: 3 x (32-byte RGB555 CLUT, eight BE32
   absolute stream offsets). High bit selects a BE32 anchor plus XOR stream.
   Installed once at the hidden scene cut, never in the arena loop. */
#define groundglassGround ((const unsigned char *)0x00200000)
enum { GG_BASE=0x76000, GG_PANEL_BYTES=896, GG_PANELS=8,
       GG_GROUP_BYTES=32+GG_PANELS*GG_PANEL_BYTES,
       GG_RECORD_BYTES=3*64, GG_END=GG_BASE+3*GG_GROUP_BYTES };
typedef char GroundglassVramBounds[(GG_END<=0x7bfa0 &&
                                    GG_BASE%32==0 && GG_GROUP_BYTES%32==0)?1:-1];
static Uint32 panelTag(const unsigned char *s) {
    return ((Uint32)s[0]<<24)|((Uint32)s[1]<<16)|((Uint32)s[2]<<8)|s[3];
}
static void groundInstall(int site) {
    const unsigned char *record=groundglassGround+site*GG_RECORD_BYTES;
    for (int material=0;material<3;material++,record+=64) {
        volatile Uint16 *dst=(volatile Uint16 *)(SpriteVRAM+GG_BASE+material*GG_GROUP_BYTES);
        for (int i=0;i<16;i++) dst[i]=(record[i*2]<<8)|record[i*2+1];
        dst+=16;
        for (int panel=0;panel<GG_PANELS;panel++) {
            Uint32 tag=panelTag(record+32+panel*4);
            const unsigned char *p=groundglassGround+(tag&0x7fffffff);
            if (tag>>31) {
                Uint16 *delta=celScratch+GG_PANEL_BYTES/2;
                unpackCel(groundglassGround+panelTag(p),celScratch,GG_PANEL_BYTES);
                unpackCel(p+4,delta,GG_PANEL_BYTES);
                for (int i=0;i<GG_PANEL_BYTES/2;i++) *dst++=celScratch[i]^delta[i];
            } else {
                unpackCel(p,celScratch,GG_PANEL_BYTES);
                for (int i=0;i<GG_PANEL_BYTES/2;i++) *dst++=celScratch[i];
            }
        }
    }
}
/* column is the signed world column, not the former three-frame phase.
   row and rows crop the original 56-row panel at exact 16-byte boundaries. */
static void groundPanel(SPRITE *sprite,int material,int column,int row,int rows) {
    int phase=column%GG_PANELS;
    if (phase<0) phase+=GG_PANELS;
    int addr=GG_BASE+material*GG_GROUP_BYTES;
    sprite->COLR=addr/8;
    sprite->SIZE=(4<<8)|rows;
    sprite->SRCA=(addr+32+phase*GG_PANEL_BYTES+row*16)/8;
}
