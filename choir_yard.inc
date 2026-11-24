/* The Choir's launch chamber is a living throat, not a hangar.  Rings are
   in cinema space; the dark gaps between the lobes stay open to the mouth. */
static void choirThroatBand(int z,int rx,int ry,int width,int phase,int color) {
    for (int k=0;k<16;k++) {
        int a=k*2, b=(k+1)*2;
        int ax=sine[(a+8)&31], ay=sine[a&31];
        int bx=sine[(b+8)&31], by=sine[b&31];
        int wa=shipSin(phase+k*410)/40;
        int wb=shipSin(phase+((k+1)&15)*410)/40;
        cineQuad(P(ax*rx/256,ay*ry/256,z),
                 P(bx*rx/256,by*ry/256,z),
                 P(bx*(rx+width+wb)/256,by*(ry+width+wb)/256,z),
                 P(ax*(rx+width+wa)/256,ay*(ry+width+wa)/256,z),color,-1);
    }
}

static void choirBerth(int t) {
    int release=t>SORTIE_RELEASE?t-SORTIE_RELEASE:0;
    int opening=release*2;
    if (opening>90) opening=90;
    camX=shipSin(t*34)/30;
    camY=shipSin(t*27)/48;
    camRoll=shipSin(t*31)/32;

    /* Curved longitudinal leaves taper towards the dark mouth. Retain gaps
       between the leaves; the open sky behind is the destination. */
    for (int j=0;j<3;j++) {
        int z=79+j*108-release*release/64;
        int r=112+j*6, h=72+j*2;
        int flex=shipSin(t*52-j*740)/54;
        for (int k=0;k<12;k++) {
            int a=k*8192/12+72,b=(k+1)*8192/12-72;
            int ca=shipSin(a+2048),sa=shipSin(a),cb=shipSin(b+2048),sb=shipSin(b);
            cineQuad(P(ca*r/256,sa*h/256,z),P(cb*r/256,sb*h/256,z),
                P(cb*(r+8+flex)/256,sb*(h+5)/256,z+98),
                P(ca*(r+8+flex)/256,sa*(h+5)/256,z+98),
                k%3?RGB(10+j,5+j,11+j):RGB(17,8,14),k%3==0?NACRE:-1);
        }
    }
    /* Gill arches recede towards the mouth; pale bone against purple flesh. */
    for (int j=0;j<3;j++) {
        int z=91+j*108-release*release/64;
        choirThroatBand(z,109+j*5,68+j*2,6,t*43-j*460,
                        j==0?RGB(21,15,16):j==1?RGB(17,12,14):RGB(15,9,12));
    }
    /* Six paired folds pull back from the mouth. */
    for (int k=0;k<12;k++) {
        int a=k*32/12, b=(k+1)*32/12;
        int ax=sine[(a+8)&31],ay=sine[a&31];
        int bx=sine[(b+8)&31],by=sine[b&31];
        int inner=28+opening;
        int outer=145;
        cineQuad(P(ax*inner/256,ay*inner*3/4/256,420),
                 P(bx*inner/256,by*inner*3/4/256,420),
                 P(bx*outer/256,by*outer*3/4/256,420),
                 P(ax*outer/256,ay*outer*3/4/256,420),
                 (k&1)?RGB(17,8,17):RGB(23,12,20),NACRE);
    }
    /* A luminous peristaltic wave runs from the rear towards the viewer. */
    for (int j=0;j<5;j++) {
        int z=460-((t*6+j*70)%350);
        int pulse=10+((t+j*5)&7);
        for (int s=-1;s<=1;s+=2) {
            int x=s*(105+(460-z)/6);
            cineQuad(P(x-7,-28,z),P(x+7,-28,z),P(x+7,-14,z),P(x-7,-14,z),
                     RGB(31,pulse,9),-1);
        }
    }
    launchCraft(2,132+release*2/3,108-release/3,
                570-release*4,29*256-release*14,
                release?shipSin(release*60)/4:12,
                release?12+release/4:0,(unsigned)t);
}

/* Bone strips follow the crown of the arched shell, leaving dark openings
   between them.  All exterior pieces share the far depth band. */
static void choirRib(const View *v,int x,int width,int height) {
    for (int s=-1;s<=1;s+=2) {
        surface(v,x-2,0,height,x+2,0,height,
                x+3,s*width/2,height-4,x-3,s*width/2,height-4,RGB(26,23,21));
        surface(v,x-3,s*width/2,height-4,x+3,s*width/2,height-4,
                x+2,s*width,height/3,x-2,s*width,height/3,RGB(19,16,17));
        surface(v,x-2,s*width,height/3,x+2,s*width,height/3,
                x+1,s*(width-3),-height/3,x-1,s*(width-3),-height/3,RGB(13,10,13));
    }
}

static void choirCarrier(int t,unsigned tick) {
    static const Rib body[]={
        {-88,0,-1,7,5},{-70,0,1,12,8},{-45,0,4,15,10},
        {-15,0,6,17,12},{18,0,5,18,14},{48,0,3,18,12},
        {72,0,2,15,13},{88,0,0,12,9}};
    static const Finish flesh={RGB(16,10,17),RGB(10,5,12),RGB(4,2,7),RGB(7,3,9)};
    int yaw=30*256+t*3;
    View v={164-t/20,136-t/24,shipSin(yaw+2048),shipSin(yaw),250-t/10,16,-280};
    /* In the open ribcage the organ is dark; do not use the green courier
       skin on the mother vessel. For this loft use the authored flat finish. */
    static const Rib mantle[]={{-88,0,-2,11,7},{-66,0,1,18,12},{-40,0,4,25,16},
        {-14,0,6,27,17},{14,0,6,28,18},{41,0,4,25,17},{66,0,3,22,16},{85,0,2,15,13}};
    hull(&v,body,8,0,flesh,-1);
    for (int s=-1;s<=1;s+=2) for (int j=0;j<7;j++) {
        const Rib *a=&mantle[j],*b=a+1;
        clad(&v,NACRE,P(a->x,0,a->z+a->h),P(b->x,0,b->z+b->h),
             P(b->x,s*b->w,b->z+3),P(a->x,s*a->w,a->z+3));
    }

    /* A raised crown and recessed dark fenestrations create an arched cage. */
    for (int j=0;j<6;j++) {
        int x=-57+j*23;
        int w=j==0?20:j==5?23:31;
        int h=j==0?17:j==5?20:28;
        h+=3;
        choirRib(&v,x,w,h);
        /* Side cavities remain open; the thin keel is visible between bones. */
    }
    /* Asymmetric dorsal fin and broad lower fluke. */
    surface(&v,-58,-8,13,-37,-10,21,-46,-27,35,-75,-22,16,RGB(19,13,19));
    surface(&v,-58,-8,13,-46,-27,35,-65,-20,20,-75,-22,16,RGB(27,22,21));
    surface(&v,-73,8,-4,-55,21,-4,-78,43,-12,-98,30,-10,RGB(14,8,16));
    surface(&v,-73,8,-3,-78,43,-12,-85,30,-5,-88,13,1,RGB(24,17,20));

    /* The mouth is framed by long crescent horns, unequal in reach. */
    for (int s=-1;s<=1;s+=2) {
        int reach=s<0?45:37;
        surface(&v,70,s*12,4,86,s*12,7,99,s*25,14,88,s*23,10,RGB(23,19,19));
        surface(&v,88,s*23,10,99,s*25,14,105,s*reach,20,96,s*(reach-8),15,RGB(28,25,22));
        surface(&v,96,s*(reach-8),15,105,s*reach,20,100,s*(reach+9),27,96,s*reach,20,RGB(22,19,20));
        surface(&v,87,s*11,4,89,s*11,4,89,s*9,-5,87,s*9,-5,RGB(28,16,12));
    }
    surface(&v,89,-9,5,89,9,5,89,9,-5,89,-9,-5,RGB(4,1,5));
    surface(&v,90,-6,1,90,6,1,90,4,-3,90,-4,-3,RGB(25,8,9));

    /* Amber spawning sacs nestle beneath the ribs; each has a small hot core. */
    static const Rib egg[]={{-8,0,-3,2,3},{-5,0,-2,5,8},{0,0,-1,7,10},{6,0,-2,5,7},{9,0,-2,1,2}};
    for (int j=0;j<4;j++) {
        int x=-44+j*23, glow=shipSin((int)tick*65-j*430)/32;
        View sac=component(&v,x,24,-2+glow/4);
        hull(&sac,egg,5,0,glass[2],GLASS2);
        surface(&sac,0,6,2,3,6,3,4,6,0,1,6,-1,RGB(31,22+glow/2,13));
    }
    /* Independent, phase-lagged articulated fronds move the silhouette. */
    for (int f=0;f<3;f++) {
        int py=(f-1)*10, pz=3-f*5;
        int px=-78;
        for (int j=0;j<4;j++) {
            int nx=-94-j*14;
            int ny=(f-1)*(12+j*5)+shipSin((int)tick*55-j*520-f*630)*(j+1)/100;
            int nz=3-f*5+shipSin((int)tick*42-j*490-f*320)*(j+1)/180;
            int w=5-j;
            surface(&v,px,py-w,pz,px,py+w,pz,
                    nx,ny+w-1,nz,nx,ny-w+1,nz,
                    j&1?RGB(19,12,18):RGB(24,18,20));
            px=nx; py=ny; pz=nz;
        }
    }

    /* The courier climbs on a distinct banked diagonal, shedding motes. */
    int x=160+t*3/5, y=116-t/3;
    for (int j=0;j<5;j++) {
        int mx=x-12-j*5, my=y+5+j*3;
        int size=j<2?2:1;
        Vertex a={mx-size,my-size,0},b={mx+size,my-size,0};
        Vertex c={mx+size,my+size,0},d={mx-size,my+size,0};
        face(a,b,c,d,j<2?RGB(31,27,18):RGB(25,14,14),125+j);
    }
    launchCraft(2,x,y,145+t*2,29*256-t*7,
                -45+shipSin(t*45)/5,12+t/10,tick);
}
