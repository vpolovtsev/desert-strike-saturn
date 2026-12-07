/* Animated parts belong to their painted habitat. Project its footing on
   the NBG1 torus, then submit only the moving pieces to VDP1. */
static void landStroke(int x,int y,int dx,int dy,int thick,Uint16 ink) {
    Point a={x,y},b={x+dx,y+dy},c={b.u,b.v+thick},d={x,y+thick};
    if (dx<2 && dx>-2) {c.u+=thick;d.u+=thick;}
    quad(a,b,c,d,ink,482);
}
static void livingLand(int site,unsigned frame) {
    const unsigned char *scene=reliefRecord(67+site),*cmd=scene+34;
    const Uint16 *ink=(const Uint16 *)(scene+2);
    int ox=scrollX(),oy=scrollY();
    for (int i=0;i<scene[1];i++,cmd+=4) {
        int id=cmd[0];
        if (id>=31) continue; /* Nonanimated companion landforms. */
        int x=((((cmd[2]<<8)|cmd[3])+48-ox+40)&511)-40;
        int y=((cmd[1]+55-reliefHeight(((cmd[2]<<8)|cmd[3])+48,cmd[1]+55)-oy+24)&255)-24;
        if (x< -23 || x>342 || y<23 || y>201) continue;
        unsigned t=frame+i*29+site*7;
        int a=livingSin[(t>>1)&31],b=livingSin[((t>>1)+8)&31];
        if (id<19) {
            if (id==3 || id==4) {
                int h=5+((a+16)>>2);
                landStroke(x+13,y-22,0,h,1,ink[4]);landStroke(x+11,y-22+h,4,0,2,ink[9]);
            }
            continue;
        }
        switch (id-19) {
        case 0: case 2: /* windblown dust uncurls past the cliff */
            for (int j=0;j<2;j++) {
                int age=(t/2+j*16)&31;
                if (age<24) landStroke(x-14+age,y+2+j*3-(age>>3),2+(age>>2),-1,1,ink[5+j]);
            }
            break;
        case 1: { /* two-joint pennant */
            int h=a>>3;
            landStroke(x,y-20,5,h,2,ink[12]);
            landStroke(x+5,y-20+h,6,b>>3,1,ink[13]);break;
        }
        case 3: case 10: /* a vent coughs into the crosswind; caps shed spores */
            for (int j=0;j<3;j++) {
                int age=((t>>1)+11*j)&31;
                int drift=(age>>2)+(livingSin[(age+j*9)&31]>>3);
                landStroke(x+drift,y-(id==22?8:13)-(age>>1),
                           1+(age>>3),-1,1,ink[age<9?12:age<21?8:6]);
            }
            break;
        case 4: case 7: { /* moving caustic on a fitted rosette */
            int phase=(t>>1)&63;
            if (phase<32) landStroke(x+(livingSin[(phase+8)&31]>>1),y-1+(livingSin[phase]>>2),2,0,1,ink[13]);
            break;
        }
        case 5: { /* bell pivots at the arch's front keystone */
            int swing=a>>2;
            landStroke(x-7,y-18,swing,6,1,ink[6]);
            landStroke(x-9+swing,y-12,4,0,2,ink[13]);break;
        }
        case 6: case 8: { /* expanding ripples */
            int phase=(t>>1)&15,cx=x+(id==25?-5:3),cy=y-(id==25?9:0);
            int w=2+(phase>>1),h=1+(phase>>2);
            landStroke(cx-w,cy,w,-h,1,ink[phase<9?11:7]);
            landStroke(cx+1,cy+h,w-1,-h,1,ink[phase<9?10:6]);break;
        }
        default: /* a moth hovers over a shell bed or root bridge */
            x+=a>>1;y-=6+(b>>2);
            landStroke(x-2,y,2,-1-((t>>2)&1),1,ink[10]);
            landStroke(x,y-1,2,((t>>2)&1),1,ink[13]);break;
        }
    }
}
