/* Underlay uses project(u,v,0) at camera zero. Pan the entire 512x256 torus
   by the SAME pixel and half-pixel-rounded offsets as the VDP1 world. */
extern const Uint32 groundglassRelief[];
static Uint16 spurBed,spurRim;
static const unsigned char *reliefRecord(int index) {
    return (const unsigned char *)groundglassRelief+groundglassRelief[index];
}
static void reliefInstall(int site) {
    const unsigned char *scene=reliefRecord(67+site);
    const Uint16 *paint=(const Uint16 *)(scene+2);
    const volatile Uint16 *shore=(volatile Uint16 *)(SpriteVRAM+GG_BASE+2*GG_GROUP_BYTES);
    spurBed=shore[3];spurRim=shore[7];
    volatile Uint16 *plane=(volatile Uint16 *)VDP2_VRAM_A0;
    /* Doubled mineral-grain texels; landmarks retain native one-pixel lines. */
    Uint32 pairs[16];
    for (int n=0;n<16;n++) pairs[n]=((Uint32)shore[n]<<16)|shore[n];
    for (int strip=0;strip<4;strip++) {
        unpackCel(reliefRecord(scene[0]*4+strip),celScratch,1024);
        const unsigned char *s=(unsigned char *)celScratch;
        for (int y=0;y<16;y++) {
            volatile Uint32 *dst=(volatile Uint32 *)plane+(strip*16+y)*512;
            for (int x=0;x<128;x+=2) {
                int b=*s++;
                for (int k=0;k<2;k++) {
                    Uint32 word=pairs[k?(b&15):(b>>4)];int at=x+k;
                    dst[at]=dst[at+128]=dst[at+256]=dst[at+384]=word;
                    dst[at+32768]=dst[at+32896]=dst[at+33024]=dst[at+33152]=word;
                }
            }
        }
    }
    const unsigned char *cmd=scene+34;
    for (int j=0;j<scene[1];j++,cmd+=4) {
        int x0=(cmd[2]<<8)|cmd[3],y0=cmd[1];
        unpackCel(reliefRecord(48+cmd[0]),celScratch,96*76/2);
        const unsigned char *s=(unsigned char *)celScratch;
        for (int y=0;y<76;y++) {
            volatile Uint16 *dst=plane+((y0+y)&255)*512;
            for (int x=0;x<96;x+=2) {
                int v=*s++; if (!v) continue;
                if (v>>4) dst[(x0+x)&511]=paint[v>>4];
                if (v&15) dst[(x0+x+1)&511]=paint[v&15];
            }
        }
    }
}
