#include "battle.h"

Vehicle field[2][CAPACITY];
int count[2], base[2], credits, wave, fighting;
const int cost[2]={2,4};
const Point heading[8]={{8,0},{6,6},{0,8},{-6,6},{-8,0},{-6,-6},{0,-8},{6,-6}};
static Slot roster[2][CAPACITY];
static const int armor[2]={4,10}, reach[2]={19,31};
static unsigned tick;

Point cell(int side, int column, int row)
{
    Point p={12+column*16,8+row*16};
    if(side) p.u=LENGTH-p.u;
    return p;
}

int occupied(int side, int column, int row)
{
    for(int i=0;i<count[side];i++)
        if(roster[side][i].column==column && roster[side][i].row==row) return 1;
    return 0;
}

static void add(int side,int column,int row,int kind)
{
    Slot slot={column,row,kind};
    roster[side][count[side]++]=slot;
}

static void deploy(void)
{
    for(int s=0;s<2;s++) for(int i=0;i<count[s];i++) {
        Slot slot=roster[s][i];
        Vehicle v={cell(s,slot.column,slot.row),slot.kind,armor[slot.kind],s*4,0,0,0};
        field[s][i]=v;
    }
}

char *buy(int column,int row,int kind)
{
    if(occupied(0,column,row)) return "Position occupied.";
    if(credits<cost[kind]) return "Insufficient supply.";
    credits-=cost[kind];
    add(0,column,row,kind);
    deploy();
    return "Formation updated.";
}

void reset(void)
{
    count[0]=count[1]=0;
    for(int s=0;s<2;s++) {
        base[s]=12;
        add(s,2,1,0); add(s,1,3,0);
    }
    credits=6; wave=1; fighting=0; tick=0;
    deploy();
}

static int magnitude(int n) { return n<0?-n:n; }

static int direction(int du,int dv)
{
    if(magnitude(du)>2*magnitude(dv)) return du>0?0:4;
    if(magnitude(dv)>2*magnitude(du)) return dv>0?2:6;
    return du>=0?(dv>=0?1:7):(dv>=0?3:5);
}

/* Advance along the major axis. Accumulating minor-axis error keeps
   shallow approaches from snapping to a single row. */
static Point steer(Vehicle *v,int du,int dv)
{
    Point next=v->position;
    int a=magnitude(du), b=magnitude(dv);
    int su=(du>0)-(du<0), sv=(dv>0)-(dv<0);
    if(a>=b) {
        next.u+=su;
        v->stepError+=b;
        if(v->stepError>=a) { next.v+=sv; v->stepError-=a; }
    } else {
        next.v+=sv;
        v->stepError+=a;
        if(v->stepError>=b) { next.u+=su; v->stepError-=b; }
    }
    return next;
}

static void reinforce(void)
{
    /* Seven visits every cell once before the sequence repeats. */
    for(int i=0;i<CAPACITY;i++) {
        int index=((wave+i)*7)%CAPACITY, c=index%COLUMNS, r=index/COLUMNS;
        if(!occupied(1,c,r)) { add(1,c,r,wave&1); break; }
    }
    credits+=4; wave++; fighting=0;
    deploy();
}

void battle(void)
{
    int damage[2][CAPACITY]={{0}}, alive=0;
    Point next[2][CAPACITY];
    tick++;
    for(int s=0;s<2;s++) for(int i=0;i<count[s];i++) {
        Vehicle *v=&field[s][i];
        Point goal={s?0:LENGTH,WIDTH/2};
        int best=-1, distance=0;
        next[s][i]=v->position;
        if(v->hp<=0) continue;
        if(v->cooldown) v->cooldown--;
        if(v->flash) v->flash--;
        for(int j=0;j<count[1-s];j++) {
            Vehicle *enemy=&field[1-s][j];
            int du=enemy->position.u-v->position.u, dv=enemy->position.v-v->position.v;
            int d=du*du+dv*dv;
            if(enemy->hp>0 && (best<0 || d<distance)) {
                best=j; distance=d; goal=enemy->position;
            }
        }
        int du=goal.u-v->position.u, dv=goal.v-v->position.v;
        if(du || dv) v->facing=direction(du,dv);
        if(best>=0 && distance<=reach[v->kind]*reach[v->kind]) {
            if(!v->cooldown) {
                damage[1-s][best]+=1+2*v->kind;
                v->cooldown=v->kind?28:15; v->flash=4;
            }
        } else if(best<0 && du*du+dv*dv<=16) {
            base[1-s]-=1+v->kind;
            damage[s][i]+=v->hp;
        } else if(!v->kind || !(tick&1)) next[s][i]=steer(v,du,dv);
    }
    for(int s=0;s<2;s++) for(int i=0;i<count[s];i++) {
        Vehicle *v=&field[s][i];
        v->position=next[s][i];
        v->hp-=damage[s][i];
        alive+=(v->hp>0);
    }
    if(base[0]<=0 || base[1]<=0) fighting=0;
    else if(!alive) reinforce();
}
