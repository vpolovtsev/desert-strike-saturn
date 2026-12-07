/* Presentation-only articulation. Include after quad(), before drawVehicle().
   The caller supplies the already selected resident cel and its actual CLUT. */

/* One turn, sampled at 32 positions. The extra half-cycle on the breathing
   clock makes the return stroke just as gradual as the outward stroke. */
static const signed char livingSin[32]={
     0, 3, 6, 9,11,13,15,16,16,16,15,13,11, 9, 6, 3,
     0,-3,-6,-9,-11,-13,-15,-16,-16,-16,-15,-13,-11,-9,-6,-3
};
static int livingScale(int value,int amplitude) {
    int n=value*amplitude;
    return n<0 ? -((-n+8)/16) : (n+8)/16;
}

/* Cached once after fieldFurniture has installed its CLUTs. */
static Uint16 livingUnitPigment[2][3][KINDS][2];
static Uint16 livingElitePigment[3],livingFortPigment[3][3][2];
static const unsigned char livingLift[3][KINDS]={
    {3,1,1,3,1}, {2,2,2,2,2}, {2,2,1,4,2}
};
static const unsigned char livingSkew[3][KINDS]={
    {2,1,1,2,1}, {1,2,1,2,1}, {1,2,1,3,2}
};
static Uint16 livingInk(const volatile Uint16 *p,int target) {
    Uint16 best=p[1];
    int distance=1000;
    for (int n=1;n<16;n++) {
        Uint16 c=p[n];
        int light=(c&31)+((c>>5)&31)+((c>>10)&31);
        int d=light-target;
        if (d<0) d=-d;
        if (d<distance) { distance=d; best=c; }
    }
    return best;
}

/* Call after fieldFurniture(), including on the activeCuts early-return path.
   Normal, specialist and elite palettes are already available in work/ROM;
   rival and fort palettes are read once, never during actor submission. */
static void livingPrepare(void) {
    static int ready;
    if (ready) return;
    for (int race=0;race<3;race++) {
        livingElitePigment[race]=livingInk(acePalette(race),52);
        for (int k=0;k<KINDS;k++) for (int variant=0;variant<2;variant++) {
            int idx=chassisIndex(race,k);
            const volatile Uint16 *rival=(const volatile Uint16 *)
                (SpriteVRAM+RIVAL_CLUT_BASE+(idx*2+variant)*32);
            livingUnitPigment[0][race][k][variant]=
                livingInk(unitPalette(race,k,variant),52);
            livingUnitPigment[1][race][k][variant]=livingInk(rival,52);
        }
        for (int tier=0;tier<3;tier++) {
            const volatile Uint16 *p=(const volatile Uint16 *)
                (SpriteVRAM+BASE_ART+(race*3+tier)*FORT_BYTES);
            livingFortPigment[race][tier][0]=livingInk(p,36);
            livingFortPigment[race][tier][1]=livingInk(p,65);
        }
    }
    ready=1;
}
static Uint16 livingBodyInk(const SPRITE *base,int race,int k) {
    int idx=chassisIndex(race,k),clut=base->COLR;
    int rival=clut>=RIVAL_CLUT_BASE/8 && clut<RIVAL_CLUT_END/8;
    int variant=rival
        ? clut==(RIVAL_CLUT_BASE+(idx*2+1)*32)/8
        : clut==(SPECIALIST_VRAM+idx*32)/8;
    if (clut==(ELITE_CLUT_BASE+race*32)/8)
        return livingElitePigment[race];
    return livingUnitPigment[rival][race][k][variant];
}

/* Re-address the original pose, not a copied or repacked image. Each half
   keeps PMOD/COLR/flip; an even split makes the lower source eight-byte
   aligned even when the width is an odd number of eight-pixel cells. */
static void restingBody(const SPRITE *base,int race,int k,int side,int i,
                        unsigned frame,int depth) {
    int width=((base->SIZE>>8)&63)*8, height=base->SIZE&255;
    int split=(height/2)&~1;
    unsigned phase=(frame+(unsigned)(i*11+k*7+side*23+race*13))&63;
    int wave=livingSin[phase>>1];
    int rise=livingScale(wave,livingLift[race][k]);
    int lean=livingScale(livingSin[((phase+16)&63)>>1],livingSkew[race][k]);
    int seamX=livingScale(wave,1);
    int seamY=livingScale(wave,1);
    int x=base->XA,y=base->YA,mirror=(base->CTRL&0x10)?-1:1;
    SPRITE upper=*base,lower=*base;
    /* Both commands use the very same two seam vertices. The foot edge is
       fixed, including on the heavy grounded chassis. */
    upper.CTRL=(base->CTRL&~7)|2;
    upper.SIZE=(base->SIZE&0xff00)|split;
    upper.XA=x+mirror*lean;       upper.YA=y-rise;
    upper.XB=x+width-1+mirror*lean; upper.YB=y-rise;
    upper.XC=x+width-1+mirror*seamX; upper.YC=y+split-seamY;
    upper.XD=x+mirror*seamX;       upper.YD=y+split-seamY;
    lower.CTRL=upper.CTRL;
    lower.SIZE=(base->SIZE&0xff00)|(height-split);
    lower.SRCA=base->SRCA+(split*width/2)/8;
    lower.XA=upper.XD; lower.YA=upper.YD;
    lower.XB=upper.XC; lower.YB=upper.YC;
    lower.XC=x+width-1; lower.YC=y+height-1;
    lower.XD=x;         lower.YD=y+height-1;
    slSetSprite(&upper,depth*65536);
    slSetSprite(&lower,depth*65536);
}

/* One jointed counterweight, piston or feeler per body. It rotates about its
   attachment rather than blinking between two drawn poses. Coordinates are
   in the cel's cropped rectangle, reflected about its centre when flipped.
   state: 0 idle, 1 gait, 2 discharge/recovery. */
static void livingUnit(const SPRITE *base,int race,int k,int side,int i,
                       unsigned frame,int depth,int state) {
    int width=((base->SIZE>>8)&63)*8, height=base->SIZE&255;
    unsigned phase=(frame+(unsigned)(i*11+k*7+side*23+race*13))&63;
    int s=livingSin[phase>>1], c=livingSin[((phase+16)&63)>>1];
    int mirror=(base->CTRL&0x10)?-1:1;
    int x=base->XA+160+width/2, y=base->YA+112+height/3;
    int dx,dy,thick;
    if (state==0) {
        int topX=livingScale(c,livingSkew[race][k]);
        int seamX=livingScale(s,1);
        int topY=livingScale(s,livingLift[race][k]);
        int seamY=livingScale(s,1);
        /* Eleven sixteenths approximates the attachment's two-thirds
           position without dividing by the cropped cel height. */
        x+=mirror*(topX+livingScale(seamX-topX,11));
        y-=topY+livingScale(seamY-topY,11);
    }
    if (race==0) {
        /* Instrument arm on aircraft; short shock piston on the rigs. */
        dx=3+livingScale(s,(k==0||k==3)?3:1);
        dy=-2+livingScale(c,(k==0||k==3)?2:1);
        thick=1;
    } else if (race==1) {
        /* Gilt suspended counterweight travels across its support. */
        dx=3+livingScale(s,2); dy=-2+livingScale(c,2); thick=1;
    } else {
        /* Tapered feeler, especially mobile on the nurse's wing. */
        dx=3+livingScale(s,k==3?3:2);
        dy=-3+livingScale(c,k==3?3:2); thick=1;
    }
    if (state==1) { dx+=livingScale(s,1); dy+=livingScale(c,1); }
    if (state==2) { dx+=2; dy-=2; }
    dx*=mirror;
    Point a={x,y},b={x+dx,y+dy},c1={x+dx,y+dy+thick},
          d={x,y+thick+1};
    quad(a,b,c1,d,livingBodyInk(base,race,k),depth-1);
}

/* Each mechanism sits on a feature of the authored 56x48 fort cel: turret
   optic/coil and HQ aerial, Court suspended eye/lenses/sun, Choir head,
   chimney and nest lantern. The side reflection is around the cel centre,
   exactly like CTRL's horizontal flip, not around an arbitrary roof point. */
static void livingFort(int race,int tier,int side,Point feet,unsigned frame,
                       int depth,int flash) {
    static const signed char anchorX[3][3]={{1,3,-1},{2,2,0},{3,2,1}};
    static const signed char anchorY[3][3]={{-25,-27,-36},{-21,-25,-28},{-23,-27,-22}};
    static const unsigned char radius[3][3]={{3,4,4},{3,4,5},{3,4,5}};
    int mirror=side?-1:1;
    int x=feet.u+mirror*anchorX[race][tier];
    int y=feet.v+anchorY[race][tier];
    unsigned phase=((frame+(unsigned)(tier*13+side*19+race*7))>>2)&31;
    int cs=livingSin[(phase+8)&31];
    int r=radius[race][tier];
    Uint16 shade=livingFortPigment[race][tier][0];
    Uint16 light=livingFortPigment[race][tier][1];
    /* Four overlapping vanes around a central bearing. Project the rotating
       disk as an ellipse; Choir's membrane opens and closes along its ribs.
       The sixteen-position clock yields at least eight different spatial
       configurations without changing the underlying fort pose. */
    for (int j=0;j<4;j++) {
        int a=(phase+j*8)&31,b=(a+6)&31;
        int ax=livingScale(livingSin[(a+8)&31],r);
        int ay=livingScale(livingSin[a],r);
        int bx=livingScale(livingSin[(b+8)&31],r);
        int by=livingScale(livingSin[b],r);
        int inner=race==2 ? 1+livingScale(cs,1) : 2;
        Point p={x+mirror*livingScale(ax,inner*4),y+livingScale(ay,inner*2)};
        Point q={x+mirror*ax,y+ay/2};
        Point t={x+mirror*bx,y+by/2};
        Point u={x+mirror*livingScale(bx,inner*4),y+livingScale(by,inner*2)};
        quad(p,q,t,u,(j&1)?light:shade,depth-1);
    }
    /* The flash briefly advances the bearing; it is not a persistent beam. */
    int offset=flash ? mirror : 0;
    Point a={x-1+offset,y-1},b={x+1+offset,y-1};
    Point c={x+1+offset,y+1},d={x-1+offset,y+1};
    quad(a,b,c,d,light,depth-2);
}
