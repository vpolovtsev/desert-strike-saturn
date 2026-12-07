/* Underlay uses project(u,v,0) at camera zero. Pan the entire 512x256 torus
   by the SAME pixel and half-pixel-rounded offsets as the VDP1 world. */
extern const Uint32 groundglassRelief[];
static const unsigned char *reliefRecord(int index) {
    return (const unsigned char *)groundglassRelief+groundglassRelief[index];
}
/* Sample two intersecting brush strokes in world coordinates, not screen
   rectangles: wheel ruts, fitted stone walks, or braided silt and water. */
static void reliefTrails(volatile Uint16 *plane,const volatile Uint16 *stone,int site,int biome) {
    static const signed char bend[16]={0,6,17,20,14,5,-3,-10,-6,3,13,22,19,8,-2,-7};
    Uint16 ink[16];for (int i=0;i<16;i++) ink[i]=stone[i];
    for (int branch=0;branch<2;branch++) {
        int segments=branch?5:10;
        const volatile Uint16 *bank=(volatile Uint16 *)(SpriteVRAM+GG_BASE+(branch?2:0)*GG_GROUP_BYTES)+16;
        for (int seg=0;seg<segments;seg++) {
            int k=(site+seg+3*branch)&15, a=bend[k],b=bend[(k+1)&15];
            for (int j=0;j<32;j++) {
                int t=seg*32+j,along=18+(site*7&63)+t;
                int across=(branch?108:57)+(site*11%43)+a+((b-a)*j>>5);
                int w=(branch?4:7)+((a+10)>>3);
                if (t<w) w=t;
                if (segments*32-t<w) w=segments*32-t;
                for (int h=-w;h<=w;h++) {
                    int u=branch?across+h:along,v=branch?along:across+h;
                    unsigned noise=(unsigned)(u*97+v*37+site*83);
                    int rim=h==w || h==-w;
                    if (rim && (noise&3)) continue;
                    int index=(((site+seg)&7)*448)+(26+h)*8+(j>>2);
                    int grain=(bank[index]>>(12-4*(j&3)))&15;
                    int shade;
                    if (!biome) {
                        int track=h==w-2 || h==2-w;
                        if (!track && (noise&7)<5) continue;
                        shade=track?2+(grain>>3):4+(grain>>2);
                    } else if (biome==1) {
                        int seam=((j+((h+16)>>2)*7)&15)==0 || ((h+16)&7)==0;
                        shade=seam?3:rim?7:5+(grain>>3);
                        if ((noise&63)<4) continue;
                    } else shade=rim?6:2+(grain>>3)+(((t+h*3)&31)<2);
                    int x=(200+u-v)&511,y=(91+((u+v)>>1))&255;
                    plane[y*512+x]=ink[shade];
                }
            }
        }
    }
}
static void reliefInstall(int site) {
    const unsigned char *scene=reliefRecord(67+site);
    const Uint16 *paint=(const Uint16 *)(scene+2);
    const volatile Uint16 *shore=(volatile Uint16 *)(SpriteVRAM+GG_BASE+2*GG_GROUP_BYTES);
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
    reliefTrails(plane,shore,site,currentArt-1);
    const unsigned char *cmd=scene+34;
    for (int j=0;j<scene[1];j++,cmd+=4) {
        int x0=(cmd[2]<<8)|cmd[3],y0=cmd[1];
        int id=cmd[0];
        unpackCel(reliefRecord(id<19?48+id:103+id-19),celScratch,96*76/2);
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
