/* Court shipyard: the Votive Gate and the Corona of Hours.  This file is
   included once, after the cinematic and hull projection helpers. */
static Vertex courtPolar(int a,int rx,int ry,int z) {
    return P(shipSin(a+2048)*rx/256,shipSin(a)*ry/256,z);
}

static void courtBerth(int t) {
    /* The pavilion is viewed obliquely, then the camera follows the ascent. */
    int release=t>SORTIE_RELEASE?t-SORTIE_RELEASE:0;
    int opening=release<30?release:30;
    camX=-12+release/5;
    camY=8-release/8;
    camRoll=-12+release/3;

    /* Onion-shaped arches, with independent coloured glass between their
       gold ribs.  Their open centres frame, rather than cover, the courier. */
    for (int j=0;j<3;j++) {
        int z=88+j*108-release*release/28;
        for (int s=-1;s<=1;s+=2) {
            static const signed char ax[]={115,115,97,65,28,0};
            static const signed char ay[]={70,-17,-46,-63,-71,-84};
            for (int k=0;k<5;k++) {
                Vertex a=P(s*ax[k],ay[k],z),b=P(s*ax[k+1],ay[k+1],z);
                Vertex c=P(s*(ax[k+1]+5),ay[k+1]+2,z);
                Vertex d=P(s*(ax[k]+5),ay[k]+2,z);
                cineQuad(a,b,c,d,RGB(27,19,7),-1);
                if (k<4) {
                    cineQuad(P(s*(ax[k]+7),ay[k]+3,z+4),
                             P(s*(ax[k+1]+7),ay[k+1]+3,z+4),
                             P(s*(ax[k+1]+19),ay[k+1]+6,z+4),
                             P(s*(ax[k]+19),ay[k]+6,z+4),
                             RGB(9,7,20),CHAMPLEVE);
                }
                if (k==0 || k==1) {
                    cineQuad(P(s*(ax[k]+4),ay[k],z),P(s*(ax[k+1]+4),ay[k+1],z),
                             P(s*(ax[k+1]+18),ay[k+1]+3,z+108),
                             P(s*(ax[k]+18),ay[k]+6,z+108),RGB(13,10,24),CHAMPLEVE);
                }
            }
        }
        for (int side=-1;side<=1;side+=2) {
            int x=side*74;
            cineQuad(P(x,50,z),P(side*124,50,z),P(side*124,50,z+104),P(x,50,z+104),
                     RGB(18,11,21),CHAMPLEVE);
            cineQuad(P(x,49,z),P(x+side*4,49,z),P(x+side*4,49,z+104),P(x,49,z+104),
                     RGB(25,21,12),-1);
        }
    }

    /* Two counter-rotating sets of overlapping blades withdraw radially.
       No opaque disc is drawn behind them: the opening really clears. */
    for (int ring=0;ring<2;ring++) {
        int z=350+ring*26;
        int spin=(ring? -1:1)*(t*24+opening*30);
        int inner=12+opening*2, outer=76+opening/2;
        for (int i=0;i<10;i++) {
            int a=i*8192/10+spin,b=(i+1)*8192/10+spin;
            Vertex p=courtPolar(a,inner,inner,z);
            Vertex q=courtPolar(a,outer,outer,z);
            Vertex r=courtPolar(b,outer,outer,z);
            Vertex s=courtPolar(b+330,inner,inner,z);
            cineQuad(p,q,r,s,RGB(20,13,7),CHAMPLEVE);
            cineQuad(p,s,P(s.x,s.y,z+5),P(p.x,p.y,z+5),RGB(31,23,11),-1);
        }
    }

    /* Suspended prism charges and a travelling highlight on each setting. */
    for (int s=-1;s<=1;s+=2) for (int j=0;j<3;j++) {
        int z=205+j*66, x=s*(57+j*2), y=-35;
        int glow=(t+j*7+(s+1)*3)&31;
        cineQuad(P(x,y-13,z),P(x+6,y,z),P(x,y+14,z),P(x-6,y,z),
                 glow<8?RGB(31,28,19):RGB(19,15,25),-1);
        cineQuad(P(x,y-13,z-1),P(x+3,y,z-1),P(x,y+10,z-1),P(x,y-13,z-1),
                 RGB(28,27,31),-1);
    }
    /* The field is a broken outline, never a solid veil across the ship. */
    if (release<20) {
        int w=28+release*2, z=275;
        for (int s=-1;s<=1;s+=2)
            cineQuad(P(s*w,-35,z),P(s*(w+2),-35,z),
                     P(s*(w+2),35,z),P(s*w,35,z),
                     RGB(18,22,31),-1);
    }
    {
        int rise=release*release/90;
        int x=154+release/3, y=119-rise;
        int scale=340-release*2;
        launchCraft(1,x,y,scale,29*256-release*8,-14-release/2,
                    release?12+release/3:0,(unsigned)t);
    }
}

/* The belfry has a stone drum, a continuous glass clerestory and an onion
   roof. It is on the aft rim; the procession can fly through the centre. */
static void belfry(const View *parent,int x,int y,int scale) {
    static const signed char radius[]={13,14,10,11,14,9,3,0};
    static const signed char height[]={1,7,11,22,25,33,38,50};
    static const Uint16 lit[]={RGB(24,19,12),RGB(28,24,18),RGB(12,18,27),
        RGB(29,22,10),RGB(30,28,25),RGB(23,21,25),RGB(31,26,14)};
    static const Uint16 dim[]={RGB(13,9,12),RGB(16,13,15),RGB(6,9,17),
        RGB(19,13,7),RGB(22,18,21),RGB(15,12,18),RGB(23,18,11)};
    View v=component(parent,x,y,4);
    Vertex rings[2][8];
    for (int j=0;j<8;j++) {
        Vertex *q=rings[j&1],*p=rings[(j+1)&1];
        int rr=(radius[j]*scale+128)>>8,hh=(height[j]*scale+128)>>8;
        for (int k=0;k<8;k++) q[k]=projectShip(&v,sine[(k*4+8)&31]*rr/256,
                                               sine[k*4]*rr/256,hh);
        if (!j) continue;
        for (int k=0;k<8;k++) {
            int n=(k+1)&7;
            if (area(p[k],p[n],q[n],q[k])<=0) continue;
            int depth=260-(p[k].z+p[n].z+q[n].z+q[k].z)/8;
            face(p[k],p[n],q[n],q[k],k<3 || k==7?lit[j-1]:dim[j-1],depth);
            if (j==3) stroke(p[k].x,p[k].y,q[k].x,q[k].y,RGB(24,20,12),depth-1);
        }
    }
}

static void courtCarrier(int t,unsigned tick) {
    /* A free-standing annulus: every face stops at the inner rim. */
    int yaw=29*256+t*4;
    View v={157-t/20,125-t/30,shipSin(yaw+2048),shipSin(yaw),277-t/10,22,-280};
    static const Rib organ[]={{-101,0,-7,4,5},{-95,0,-6,9,9},{-72,0,-5,10,10},
        {-54,0,-4,9,10},{-30,0,-2,7,7},{-14,0,0,3,2}};
    for (int s=-1;s<=1;s+=2) {
        hull(&v,organ,6,s*32,skin[1],SKIN1);
        surface(&v,-100,s*31-3,-5,-100,s*31+3,-5,-112,s*31,-8,-116,s*31,-9,RGB(24,16,30));
    }
    for (int i=0;i<16;i++) {
        int a=i*512,b=(i+1)*512;
        Vertex oa=courtPolar(a,86,52,4),ob=courtPolar(b,86,52,4);
        int ra=(i&1)?42:48, rb=(i&1)?48:42;
        int ya=(i&1)?22:27, yb=(i&1)?27:22;
        Vertex ia=courtPolar(a,ra,ya,4),ib=courtPolar(b,rb,yb,4);
        Vertex la=courtPolar(a,80,49,-11),lb=courtPolar(b,80,49,-11);
        Vertex ja=courtPolar(a,ra,ya,-5),jb=courtPolar(b,rb,yb,-5);
        if ((i&3)==0) clad(&v,CHAMPLEVE,oa,ob,ib,ia);
        else surface(&v,oa.x,oa.y,4,ob.x,ob.y,4,ib.x,ib.y,4,ia.x,ia.y,4,
                     i&1?RGB(22,19,22):RGB(27,24,21));
        surface(&v,oa.x,oa.y,oa.z,ob.x,ob.y,ob.z,
                lb.x,lb.y,lb.z,la.x,la.y,la.z,
                i&1?RGB(23,16,5):RGB(29,22,9));
        Vertex wa=courtPolar(a+72,85,52,0),wb=courtPolar(b-72,85,52,0);
        surface(&v,wa.x,wa.y,0,wb.x,wb.y,0,wb.x,wb.y,-3,wa.x,wa.y,-3,RGB(8,10,17));
        Vertex lamp=courtPolar(a+170,85,52,-1);
        surface(&v,wa.x,wa.y,0,lamp.x,lamp.y,0,lamp.x,lamp.y,-2,wa.x,wa.y,-2,RGB(21,27,27));
        surface(&v,ia.x,ia.y,ia.z,ja.x,ja.y,ja.z,
                jb.x,jb.y,jb.z,ib.x,ib.y,ib.z,RGB(15,9,5));
        /* A second narrow bright lip gives the aperture a faceted outline. */
        {
            Vertex ma=courtPolar(a,ra+5,ya+4,7),mb=courtPolar(b,rb+5,yb+4,7);
            Vertex na=courtPolar(a,ra,ya,7),nb=courtPolar(b,rb,yb,7);
            surface(&v,ma.x,ma.y,ma.z,mb.x,mb.y,mb.z,
                    nb.x,nb.y,nb.z,na.x,na.y,na.z,RGB(31,25,11));
        }
        /* Moving enamel glyphs are confined to the ring itself. */
        if (((i+(t/5))&7)==0) {
            Vertex g=courtPolar(a+180,68,41,8);
            surface(&v,g.x-2,g.y,8,g.x,g.y-2,8,g.x+2,g.y,8,g.x,g.y+2,8,
                    RGB(28,20,31));
        }
    }
    belfry(&v,-65,-1,272);
    belfry(&v,30,-39,152);belfry(&v,28,39,152);
    /* Detached processional arches stand along the two long flanks. */
    for (int s=-1;s<=1;s+=2) for (int j=0;j<2;j++) {
        int x=-31+j*24,y=s*44;
        surface(&v,x-7,y,5,x-5,y,5,x-3,y,19,x-5,y,19,RGB(25,18,7));
        surface(&v,x-5,y,19,x-3,y,19,x,y,24,x,y,21,RGB(31,24,10));
        surface(&v,x,y,21,x,y,24,x+3,y,19,x+5,y,19,RGB(31,24,10));
        surface(&v,x+3,y,19,x+5,y,19,x+7,y,5,x+5,y,5,RGB(21,14,6));
    }
    {
        int u=t*256/95, ease=u*u/256;
        int x=125+(103*ease/256), y=126-(54*u/256);
        launchCraft(1,x,y,135+180*ease/256,29*256+u*3,
                    -20-u/6,14+u/12,tick);
    }
}
