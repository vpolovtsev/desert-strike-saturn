/* Hold the outgoing NBG0 while the SH-2 draws the next RGB interface. A 512-wide
   RGB row ends with 384 unused bytes: six 8-bit 8x8 cells. The name page sits
   below the 224 displayed rows. Neither aliases any pixel the painter writes.
   Two-word names contain a CRAM bank and an absolute 32-byte character number
   (VDP2 manual 4.6); no DMA deadline or framebuffer readback from VDP1. */
#define SHUTTER_PAGE ((volatile Uint32 *)(VDP2_VRAM_B0+224*1024))
#define SHUTTER_CLUT ((volatile Uint16 *)VDP2_COLRAM+0x300)
#define SHUTTER_LOOKUP ((unsigned char *)0x00248000)
static int shutterReady;

static void hudShutter(void) {
    static Uint16 colors[256];
    int used=0;
    volatile Uint16 *const bitmap=(volatile Uint16 *)VDP2_VRAM_B0;
    if (!shutterReady) {
        Uint32 *clear=(Uint32 *)SHUTTER_LOOKUP;
        for (int i=0;i<32768/4;i++) clear[i]=0;
        /* Six cells per gutter. Increment pointers instead of dividing by six. */
        unsigned address=0x40000+640, lane=0;
        for (int y=0;y<28;y++) for (int x=0;x<40;x++) {
            SHUTTER_PAGE[y*64+x]=(0x30UL<<16)|(address>>5);
            address+=64;
            if (++lane==6) { lane=0; address+=640; }
        }
        shutterReady=1;
    }
    volatile Uint16 *tile=bitmap+320;
    unsigned lane=0;
    for (int y=0;y<224;y+=8) for (int x=0;x<320;x+=8) {
        for (int j=0;j<8;j++) {
            const volatile Uint32 *src=(const volatile Uint32 *)(bitmap+(y+j)*512+x);
            for (int i=0;i<4;i++) {
                unsigned pair=*src++, code=0;
                if (pair) for (int shift=16;shift>=0;shift-=16) {
                    unsigned c=(pair>>shift)&65535, k=0;
                    if (c&0x8000) {
                        c&=32767; k=SHUTTER_LOOKUP[c];
                        if (!k) {
                            /* A future full-color illustration can exceed an indexed
                               page. Never use a wrong pigment or wrap to transparent. */
                            if (used==255) goto overflow;
                            k=++used; colors[k]=c; SHUTTER_LOOKUP[c]=k;
                            SHUTTER_CLUT[k]=0x8000|c;
                        }
                    }
                    code=(code<<8)|k;
                }
                *tile++=code;
            }
        }
        if (++lane==6) { lane=0; tile+=320; }
    }
    slCharNbg0(COL_TYPE_256,CHAR_SIZE_1x1);
    slPageNbg0((void *)VDP2_VRAM_B0,(void *)SHUTTER_CLUT,PNB_2WORD);
    slPlaneNbg0(PL_SIZE_1x1);
    slMapNbg0((void *)SHUTTER_PAGE,(void *)SHUTTER_PAGE,(void *)SHUTTER_PAGE,(void *)SHUTTER_PAGE);
    /* A: four RGB terrain fetches. B: NBG0 name first, then cel fetches;
       identical idle/CPU slots in each bank let the bitmap painter proceed. */
    slScrCycleSet(0x5555feee,0x5555feee,0xf44ffeee,0x044ffeee);
    goto release;
overflow:
    slPriorityNbg0(0);
release:
    while (used) SHUTTER_LOOKUP[colors[used--]]=0;
}
