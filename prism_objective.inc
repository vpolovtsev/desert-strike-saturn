/* Prism Front's little installations use actual upright faces, not cels.
   Drop the same vertices onto the sampled terrain along the atlas light ray
   (15/16 right, 11/32 down). A slot in the dock remains a slot in its cast. */
enum { POST, RECEIVER, PIER, LINTEL, ALTAR_L, ALTAR_R, ROOT_L, ROOT_R };
static void fixtureFace(int u,int v,int model,Uint16 ink,int depth) {
    static const signed char edge[][8]={
        {-1,0,1,0,1,10,-1,10}, {-9,9,9,9,9,23,-9,23},
        {0,0,5,0,5,28,0,28}, {-15,25,15,25,15,30,-15,30},
        {-10,0,-2,0,-5,23,-7,28}, {2,0,10,0,7,28,5,23},
        {-14,0,-5,0,-2,18,-10,10}, {5,0,14,0,10,10,2,18}
    };
    Point body[4],cast[4];
    for (int i=0;i<4;i++) {
        int x=u+edge[model][2*i], h=edge[model][2*i+1];
        body[i]=project(x,v,h);
        if (!h) cast[i]=body[i];
        else {
            /* Iso dx=du-dv, dy=(du+dv)/2: du=13h/16, dv=-h/8. */
            cast[i]=project(x+((13*h+8)>>4),v-((h+4)>>3),0);
        }
    }
    quad(cast[0],cast[1],cast[2],cast[3],PLANET_GLASS_SHADOW,488);
    quad(body[0],body[1],body[2],body[3],ink,depth);
}
/* Expedition markers live in world space and are rejected before submitting
   any primitives. The site is the simulation's actual interaction point. */
static void tacObjective(unsigned frame) {
    Point pos=tac.site, screen=project(pos.u,pos.v,0);
    if (!intersects(screen,-55,-70,55,35)) return;
    int u=pos.u,v=pos.v,depth=depthAt(pos);
    Uint16 ink=accent[game.race[0]];
    /* Separate quadrature strokes. At native resolution a single sine
       moving three pixels collapses to just seven poses. */
    unsigned phase=((frame>>2)+tac.chapter*5)&31;
    int sine=livingSin[phase],cosine=livingSin[(phase+8)&31];
    int motion=livingScale(sine,4),sweep=livingScale(cosine,6);
    if (tac.stage==2) {
        /* Extraction chevrons and a white landing cross. */
        tile(u-18,v-18,36,2,1,RGB(31,31,31),478);
        tile(u-18,v+16,36,2,1,RGB(31,31,31),478);
        tile(u-2,v-12,4,24,1,ink,477);
        tile(u-12,v-2,24,4,1,ink,477);
    } else if (game.race[0]==0 && tac.chapter==0) {
        /* The receiver's tuning carriage travels across its fixed backing. */
        tile(u-16,v-16,32,2,1,ink,478);
        tile(u-16,v+14,32,2,1,ink,478);
        tile(u-16,v-16,2,32,1,ink,478);
        tile(u+14,v-16,2,32,1,ink,478);
        fixtureFace(u-6,v,POST,RGB(9,13,14),depth-2);
        fixtureFace(u+6,v,POST,RGB(9,13,14),depth-2);
        fixtureFace(u,v,RECEIVER,RGB(6,10,12),depth-3);
        int x=u+sweep;
        quad(project(x-2,v,15+motion),project(x+2,v,16+motion),
             project(x+2,v,19+motion),project(x-2,v,18+motion),RGB(22,31,28),depth-4);
    } else if (game.race[0]==0 && tac.chapter==1) {
        /* A suspended cargo cradle travels within the permanent gantry. */
        tile(u-20,v-15,40,3,1,ink,478);
        tile(u-20,v+12,40,3,1,ink,478);
        fixtureFace(u-15,v,PIER,ink,depth-2);
        fixtureFace(u+10,v,PIER,ink,depth-2);
        fixtureFace(u,v,LINTEL,RGB(31,27,15),depth-3);
        int x=u+sweep;
        quad(project(x-1,v,16+motion),project(x+1,v,16+motion),
             project(x+1,v,25),project(x-1,v,25),RGB(19,19,15),depth-4);
        quad(project(x-5,v,11+motion),project(x+5,v,11+motion),
             project(x+5,v,16+motion),project(x-5,v,16+motion),RGB(26,18,9),depth-4);
    } else if (game.race[0]==1) {
        /* Court altar: open perimeter and a prism on a resonating fork. */
        tile(u-18,v-18,36,2,1,ink,478);
        tile(u-18,v+16,36,2,1,ink,478);
        tile(u-18,v-16,2,32,1,ink,478);
        tile(u+16,v-16,2,32,1,ink,478);
        fixtureFace(u,v,ALTAR_L,ink,depth-2);
        fixtureFace(u,v,ALTAR_R,ink,depth-2);
        /* Low resonant facet leaves the vigil's state light unobstructed. */
        int x=u+livingScale(cosine,4),z=10+motion;
        quad(project(x-3,v,z),project(x,v,z+5),
             project(x+3,v,z+1),project(x,v,z-3),RGB(24,31,31),depth-4);
        if (tac.chapter==1) {
            Uint16 light=(game.tick%240)<120?RGB(31,31,24):RGB(5,8,10);
            quad(project(u-4,v,19),project(u+4,v,19),
                 project(u+4,v,23),project(u-4,v,23),light,depth-4);
        }
    } else if (game.race[0]==2) {
        /* Nest / hunting ground / buried root: a low forked organic form. */
        tile(u-16,v-12,32,2,1,ink,478);
        tile(u-16,v+10,32,2,1,ink,478);
        fixtureFace(u,v,ROOT_L,ink,depth-2);
        fixtureFace(u,v,ROOT_R,ink,depth-2);
        /* A bright packet traces the two lobes rather than blinking. */
        int x=u+sweep,z=8+motion;
        quad(project(x-3,v,z),project(x-1,v,z+3),
             project(x+3,v,z+2),project(x+1,v,z-1),RGB(26,30,12),depth-4);
    } else {
        /* Ordered emitter target is the marked enemy, not a building. */
        tile(u-12,v-12,24,2,1,RGB(31,14,7),478);
        tile(u-12,v+10,24,2,1,RGB(31,14,7),478);
    }
    if (tac.stage==2) {
        quad(project(u-3,v,3),project(u+3,v,3),
             project(u+3+sweep,v,38+motion),project(u-3+sweep,v,38+motion),ink,depth-3);
    }
    tile(u-10,v+19,20,2,1,RGB(7,7,7),477);
    if (tac.charge>=5 && tac.stage<2)
        tile(u-10,v+19,20*tac.charge/100,2,2,ink,476);
}
