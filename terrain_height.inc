/* Periodic screen-plane heights, in eighths of a pixel at 32px nodes.
   The visible grid remains intact while another site is staged. */
static unsigned char reliefGrid[8][16], visibleRelief[8][16];
static void reliefPrepare(int site,int biome) {
    static const unsigned char wave[16]={0,1,2,5,8,11,14,15,16,15,14,11,8,5,2,1};
    for (int y=0;y<8;y++) for (int x=0;x<16;x++) {
        int a=wave[(x+2*y+site*3)&15];
        int b=wave[(x-2*y+site*5+3)&15];
        int c=wave[(2*x+2*y+site+biome*3)&15];
        int h=7*a+5*b+3*c;
        if (!biome) {
            /* Windward talus breaks into a broad bench. */
            if (h>112) h-=32;
            else if (h>80) h=80;
            h=h*3/4;
        } else if (biome==1) {
            /* Cut terraces share level nodes, joined by walkable ramps. */
            h=(h+12)&~31;
            h=h*3/4;
        } else {
            /* A flat saturated bed, with the higher banks left intact. */
            h=h<96?8+(h>>4):14+h-96;
        }
        reliefGrid[y][x]=h;
    }
}
static int reliefHeightAt(unsigned char grid[8][16],int x,int y) {
    int ix=(x>>5)&15,iy=(y>>5)&7,fx=x&31,fy=y&31;
    int a=grid[iy][ix],b=grid[iy][(ix+1)&15];
    int c=grid[(iy+1)&7][ix],d=grid[(iy+1)&7][(ix+1)&15];
    int top=(a<<5)+(b-a)*fx, bottom=(c<<5)+(d-c)*fx;
    return ((top<<5)+(bottom-top)*fy)>>13;
}
static int reliefHeight(int x,int y) { return reliefHeightAt(visibleRelief,x,y); }
/* The staged plane holds pigment indices until directional light is resolved. */
static Uint16 reliefInk[5][64];
static void reliefLight(const unsigned char *stone,const Uint16 *facies) {
    for (int i=0;i<64;i++) for (int j=0;j<5;j++) {
        int c=i<16?((stone[2*i]<<8)|stone[2*i+1]):facies[i-16];
        int r=(c&31)+j-2,g=((c>>5)&31)+j-2,b=((c>>10)&31)+j-2;
        reliefInk[j][i]=0x8000|(r<0?0:r>31?31:r)|((g<0?0:g>31?31:g)<<5)|((b<0?0:b>31?31:b)<<10);
    }
}
static void reliefWarp(Uint16 *plane,int first) {
    Uint16 *column=celScratch;
    for (int x=first;x<first+16;x++) {
        int ix=x>>5,fx=x&31,node[9],slope[9];
        for (int k=0;k<8;k++) {
            int a=reliefGrid[k][ix];
            slope[k]=reliefGrid[k][(ix+1)&15]-a;
            node[k]=32*a+slope[k]*fx;
        }
        node[8]=node[0]; slope[8]=slope[0];
        for (int y=0;y<256;y++) column[y]=plane[y*512+x];
        int previous=-1-((node[7]+31*node[0])>>13);
        for (int k=0;k<8;k++) {
            int dh=node[k+1]-node[k],h=node[k]<<5,dl=slope[k+1]-slope[k];
            int light=32*slope[k]+dh;
            for (int y=k*32;y<(k+1)*32;y++,h+=dh,light+=dl) {
                int dest=y-(h>>13),t=((x*13+y*7)&31)*8+80;
                int shade=light>t?(light>t+610?4:3):light< -t?(light< -t-610?0:1):2;
                int index=column[y];
                /* A stretched foreground face exposes a darker break in
                   the strata. No line is painted on perfectly level ground. */
                if (previous+1<dest) plane[(++previous&255)*512+x]=reliefInk[shade?shade-1:0][index];
                if (previous<dest) plane[(++previous&255)*512+x]=reliefInk[shade][index];
            }
        }
    }
}
