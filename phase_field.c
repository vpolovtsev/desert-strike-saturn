#include "phase_field.h"

/* A texel addresses a material (high nibble) and a travelling light phase
   (low nibble). Build the polar projection once; never shade the bitmap in
   the flight loop. The tiny sine curve supplies both vault and organic ribs. */
static const signed char wave[32]={0,12,24,36,45,53,59,63,64,63,59,53,45,36,24,12,
    0,-12,-24,-36,-45,-53,-59,-63,-64,-63,-59,-53,-45,-36,-24,-12};
static int mag(int n) { return n<0?-n:n; }
static int sin8(int a) { return wave[((unsigned)a>>3)&31]; }

static unsigned tile(int race,int a,int z,int rad) {
    int m,p=z;
    if (rad<12) {
        /* A quiet pinhole, rim and pilot star keep the pole from aliasing. */
        return (rad<2?15:rad>=10?3:1)*16u;
    }
    if (race==0) {
        /* Fitted induction plates: zipped joints, longitudinal bus bars,
           inset split hatches and pairs of recessed amber telltales. */
        int u=(a+16)&31, panel=(a+16)>>5, v=(z+(panel&1)*7)&31;
        m=4+((panel+((z+(panel&1)*7)>>5))&3);
        if (u<2 || u>30) m=2;
        else if (u<=3 || u==28) m=10;
        else if (u==5 || u==25) m=3;
        else if (v<2) m=3;
        else if (v==2 || v==29) m=8;
        else if (u>=9 && u<=20 && v>=7 && v<=25) {
            int corner=(u==9 || u==20) && (v<10 || v>22);
            if (!corner) m=u==9 || v==7?8:u==20 || v==25?2:6;
            if (u>=12 && u<=17 && v>=12 && v<=17) m=(v&2)?9:3;
        }
        if ((u==6 || u==7) && (v==5 || v==9 || v==10)) m=12;
        p+=((panel&1)<<1)+(u>>4);
    } else if (race==1) {
        /* Counter-twisting ribs make ogival windows. Fine gold cames split
           each pane into three facets around a hanging vitreous lozenge. */
        int az=a+(z>>2), u=az&31, v=z&31, side=mag(u-16);
        int arch=mag((v-3)-((side*side)>>4));
        int cut=(az+z)&31, back=(az-z)&31;
        m=4+(((az>>5)+(z>>5)+(u>16))&3);
        if (side>13) m=side==14?10:2;
        else if (arch<3) m=arch==0?11:10;
        else if (cut<2 || back<2) m=9;
        else if (side*2+mag(v-17)<10) m=u<16?12:13;
        else if (v>16 && side<5) m=8;
        if (side==15 && v>=12 && v<=17) m=14;
        p+=((az>>5)&3)*2+(side>>2);
    } else {
        /* A contracting, asymmetrical shell. Veins bifurcate around oval
           lacunae; sinusoidal ribs follow the bore rather than screen axes. */
        int twist=a+(z>>1)+(sin8(a*3+z*3)>>2);
        int u=twist&31, v=(z+(sin8(a*2+z)>>3))&31;
        int dx=u-16,dy=v-19,egg=dx*dx*2+dy*dy;
        m=4+(((twist>>5)+(z>>5))&3);
        if (egg<89) m=egg<29?2:egg<55?8:9;
        if (v<5) m=v<2?10:v<4?11:3;
        int vein=mag(u-(13+(sin8(z*7)>>3)));
        if (vein<2 && v>5) m=vein?13:12;
        if (v>17 && mag(u-((v-16)/2+4))<2) m=13;
        p+=(sin8(a+z*2)>>3)+(u>>3);
    }
    if (rad<22 && m>=8) m=3; /* suppress subpixel highlights at the far mouth */
    return (unsigned)(m*16+(p&15));
}

void phaseMap(int race,volatile unsigned short *dst) {
    unsigned short inv[320],distance[320];
    inv[0]=0;
    for (int n=0;n<320;n++) {
        distance[n]=(unsigned short)(6432/(n+12));
        if (n) inv[n]=(unsigned short)(8192/n);
    }
    /* Sample the material on 2x2 fragments, like a period chunky tunnel.
       Two aligned word stores cover four pixels; no per-texel division. */
    for (int y=0;y<224;y+=2) {
        int dy=((y-99)*3)>>1, ay=mag(dy);
        volatile unsigned short *row=dst+y*256;
        for (int x=0;x<320;x+=2) {
            int dx=x-188,ax=mag(dx),hi=ax>=ay?ax:ay,lo=ax>=ay?ay:ax;
            int a=(lo*inv[hi])>>8;
            if (ay>ax) a=64-a;
            if (dx<0) a=128-a;
            if (dy<0) a=256-a;
            int r=hi+(lo*3>>3);
            if (race==0) r=hi+(lo>>2);
            if (race==1) r=(ax*3+ay*4)>>2;
            if (race==2) r+=(r*(sin8(a*3+20)+sin8(a*5-35)/2))>>9;
            if (r>=320) r=319;
            unsigned pixel=tile(race,a,distance[r],r);
            unsigned short pair=(unsigned short)(pixel*257);
            row[x>>1]=pair; row[256+(x>>1)]=pair;
        }
    }
}

/* Pigments are endpoints, not RGB additions: the hottest travelling ridge
   remains below the HUD's white. Distinct static albedos keep structure
   readable between pulses, and recesses never strobe with the highlights. */
#define C(r,g,b) ((unsigned short)((r)|((g)<<5)|((b)<<10)|0x8000u))
static const unsigned short pigment[3][16][2]={
 {{0,0},{C(1,2,3),C(1,2,3)},{C(2,4,5),C(3,7,8)},{C(3,7,8),C(5,12,13)},
  {C(4,8,10),C(9,19,20)},{C(4,10,11),C(12,23,23)},{C(5,9,10),C(11,18,18)},{C(6,12,12),C(14,23,22)},
  {C(8,14,15),C(17,25,24)},{C(6,11,12),C(10,25,23)},{C(13,8,5),C(25,16,7)},{C(12,10,5),C(24,18,7)},
  {C(17,12,5),C(30,21,9)},{C(5,9,9),C(8,13,12)},{C(4,6,7),C(8,10,12)},{C(16,24,22),C(16,24,22)}},
 {{0,0},{C(2,1,4),C(2,1,4)},{C(4,3,8),C(7,5,11)},{C(6,5,10),C(9,8,14)},
  {C(7,5,13),C(16,12,23)},{C(9,6,14),C(22,14,23)},{C(5,8,14),C(12,19,24)},{C(10,8,16),C(22,18,27)},
  {C(11,8,18),C(22,17,27)},{C(12,9,10),C(22,17,12)},{C(14,9,6),C(27,19,10)},{C(18,13,7),C(30,23,13)},
  {C(9,14,18),C(18,26,28)},{C(13,11,21),C(24,20,29)},{C(21,16,10),C(29,23,16)},{C(24,22,16),C(24,22,16)}},
 {{0,0},{C(2,2,3),C(2,2,3)},{C(4,3,5),C(7,4,8)},{C(6,5,6),C(10,8,9)},
  {C(7,4,7),C(17,9,13)},{C(9,5,7),C(20,12,12)},{C(5,7,7),C(11,15,12)},{C(10,6,9),C(20,13,17)},
  {C(8,9,7),C(15,17,11)},{C(12,9,8),C(21,16,11)},{C(14,10,9),C(24,19,15)},{C(11,7,8),C(21,14,14)},
  {C(10,14,10),C(20,25,16)},{C(6,11,8),C(13,21,13)},{C(12,9,9),C(16,12,12)},{C(21,21,14),C(21,21,14)}}};

void phaseColors(int race,unsigned tick,volatile unsigned short *out) {
    static const unsigned char pulse[32]={1,0,0,0,1,1,2,2,3,4,5,6,8,10,12,14,16,15,13,11,8,6,4,3,2,2,1,1,1,1,1,1};
    unsigned shift=(tick*3u+(tick*tick>>6))>>1;
    for (int m=0;m<16;m++) {
        unsigned cold=pigment[race][m][0],hot=pigment[race][m][1];
        int r=cold&31,g=(cold>>5)&31,b=(cold>>10)&31;
        int dr=(int)(hot&31)-r,dg=(int)((hot>>5)&31)-g,db=(int)((hot>>10)&31)-b;
        unsigned wavePhase=shift+(m==12?shift>>2:0);
        for (int p=0;p<16;p++) {
            int k=pulse[(2*p+wavePhase)&31];
            out[m*16+p]=C(r+(dr*k>>4),g+(dg*k>>4),b+(db*k>>4));
        }
    }
}
