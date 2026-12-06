/* Opaque textured cutaways. Their footprint is the simulation's blocked strip,
   not a decorative model that can disagree with where a vehicle can drive. */
#define PRISM_BASE 0x75000
#define PRISM_FACE_BYTES 416
extern const Uint32 prismPlates[1024];
typedef char PrismBudget[(CONTACT_ART+CONTACT_BYTES<=PRISM_BASE &&
                          PRISM_BASE+sizeof(prismPlates)==ROAD_ART)?1:-1];
static void prismInstall(void) {
    volatile Uint32 *dst=(volatile Uint32 *)(SpriteVRAM+PRISM_BASE);
    for (unsigned i=0;i<sizeof(prismPlates)/sizeof(*dst);i++) dst[i]=prismPlates[i];
}
static void prismShelf(int u,int end,int lo,int hi,int plate,unsigned frame) {
    static const unsigned char height[]={7,3,10,7,3,9,3,5,8};
    static const Uint16 cut[]={RGB(9,6,6),RGB(3,8,10),RGB(8,6,8), RGB(7,7,10),RGB(5,7,13),RGB(8,8,10), RGB(3,7,9),RGB(5,8,7),RGB(9,5,8)};
    static const Uint16 edge[]={RGB(20,15,11),RGB(12,19,19),RGB(20,13,11),RGB(19,18,16),RGB(15,16,22),RGB(19,17,13),RGB(11,17,16),RGB(14,17,12),RGB(19,14,15)};
    if (hi<=lo) return;
    int h=height[plate], addr=PRISM_BASE+plate*PRISM_FACE_BYTES;
    Point a=project(u,lo,h),b=project(end,lo,h),c=project(end,hi,h),d=project(u,hi,h);
    if (c.u<0 && b.u<0 || d.u>=320 && a.u>=320 || c.v+h<26 || a.v>164) return;
    /* Two lit faces and narrow baffle shadow ground the top. Actors and their
       crests sort ahead of these surfaces, even on the foreground shoulder. */
    Point footB=b, footC=c, footD=d;footB.v+=h;footC.v+=h;footD.v+=h;
    quad(b,c,footC,footB,edge[plate],483);
    quad(d,c,footC,footD,cut[plate],483);
    /* Long decks repeat a plate at its intended pixel scale; interpolate the
       shared world edge rather than stretching one 32px painting to 150px. */
    SPRITE s={0};s.CTRL=2;s.PMOD=0xc8;s.COLR=addr/8;s.SRCA=(addr+32)/8;s.SIZE=(4<<8)|24;
    for (int start=u;start<end;) {
        int next=start+48;if (next>end) next=end;
        b=project(next,lo,h);c=project(next,hi,h);
        s.XA=a.u-160;s.YA=a.v-112;s.XB=b.u-160;s.YB=b.v-112;
        s.XC=c.u-160;s.YC=c.v-112;s.XD=d.u-160;s.YD=d.v-112;
        slSetSprite(&s,482*65536);a=b;d=c;start=next;
    }
    int w=end-u,v=(lo+hi)>>1;
    if (hi-lo>=13) {
        /* Guide fittings sit on the obstruction, never in the open lane. */
        if (plate<3) {
            tile(u+3,v-3,6,6,h+1,cut[plate],481);
            tile(u+4,v-2,4,3,h+2,edge[plate],480);
        } else if (plate<6) {
            tile(u+2,lo+2,3,hi-lo-4,h+1,edge[plate],481);
            tile(end-5,lo+2,3,hi-lo-4,h+1,edge[plate],481);
        } else {
            int j=(frame>>5)&1;
            tile(u+(w>>1)-5,v,6,2,h+1,edge[plate],481);
            tile(u+(w>>1)+4,v+3,3+j,1,h+1,edge[plate],481);
        }
    }
}
static void prismGates(unsigned frame) {
    int race=game.race[0],plate=race*3+tac.chapter;
    const TacGate *g=tacGates[race][tac.chapter];
    for (int i=0;i<2;i++,g++) {
        if (g->u1<camera-220 || g->u0>camera+220) continue;
        if (g->split) prismShelf(g->u0,g->u1+1,g->lo,g->hi+1,plate,frame);
        else {
            prismShelf(g->u0,g->u1+1,0,g->lo,plate,frame);
            prismShelf(g->u0,g->u1+1,g->hi+1,WIDTH,plate,frame);
        }
    }
}
