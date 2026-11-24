"""Second Signal's six animated chassis. Geometry in field space (+X forward)."""
from math import sin, cos, pi
from meridian_art import Scene, ARMOR, PALE, DARK, BLACK, TEAL, GLASS, ORANGE, GLOW

GILT=(222,171,79); IVORY=(235,219,178); CERAMIC=(143,119,153); ONYX=(53,44,75); LENS=(120,216,255)
CHITIN=(100,82,74); SHELL=(141,130,78); HORN=(232,194,140); VEIN=(192,78,79); SAP=(129,241,164)
TAU=2*pi


def egg(s, center, radii, color, sides=8):
    x,y,z=center; a,b,c=radii
    def point(lat,lon): return x+a*cos(lat)*cos(lon),y+b*cos(lat)*sin(lon),z+c*sin(lat)
    for j in range(4):
        lo=-pi/2+j*pi/4; hi=lo+pi/4
        for k in range(sides):
            u=k*TAU/sides; v=(k+1)*TAU/sides
            if j==0: p=[point(hi,u),point(hi,v),point(lo,u)]
            elif j==3: p=[point(lo,u),point(lo,v),point(hi,u)]
            else: p=[point(lo,u),point(lo,v),point(hi,v),point(hi,u)]
            s.face(p,color)


def spindle(s,start,end,r1,r2,color,n=7):
    import numpy as np
    a,b=np.array(start),np.array(end); d=b-a; d=d/np.linalg.norm(d)
    h=np.array((0.,0.,1.)) if abs(d[2])<.85 else np.array((0.,1.,0.))
    u=np.cross(d,h);u/=np.linalg.norm(u);v=np.cross(d,u)
    ring=[u*cos(TAU*i/n)+v*sin(TAU*i/n) for i in range(n)]; r=[a+t*r1 for t in ring]; q=[b+t*r2 for t in ring]
    s.face(r[::-1],color); s.face(q,color)
    for k in range(n): s.face((r[k],r[(k+1)%n],q[(k+1)%n],q[k]),color)


def hoop(s,center,axes,radius,thick,color,phase=0,n=14):
    import numpy as np
    c=np.array(center); u,v=np.array(axes[0]),np.array(axes[1]);pts=[c+radius*(cos(phase+k*TAU/n)*u+sin(phase+k*TAU/n)*v) for k in range(n)]
    for k in range(n): s.beam(pts[k],pts[(k+1)%n],thick,color,5)


def patchwing(p,t):
    s=Scene(); lift=1.43+.07*sin(t); egg(s,(0,0,lift),(1.23,.45,.37),PALE)
    egg(s,(.65,0,lift+.23),(.48,.33,.17),GLASS)
    for y in (-1,1):
        hub=(-.22,1.08*y,lift+.06); s.beam((.20,0,lift),hub,.11,DARK)
        hoop(s,hub,((1,0,0),(0,1,0)),.54,.081,ARMOR,n=14)
        for k in range(3):
            a=t+k*TAU/3+.4; x,y0,z=hub
            s.face([(x,y0,z),(x+.49*cos(a),y0+.49*sin(a),z),(x+.49*cos(a+.29),y0+.49*sin(a+.29),z+.035)],TEAL,True)
        s.box((-.67,y*.48,lift-.27),(.85,.34,.43),ORANGE)
        s.box((-.67,y*.66,lift-.26),(.24,.045,.31),PALE)
        tip=(1.28 if p==6 else .9,y*(.85+.14*cos(t)),.72 if p==6 else .93+.12*sin(t))
        mid=(.53,y*.85,lift-.08); s.beam((.2,y*.38,lift),mid,.10,BLACK); s.beam(mid,tip,.075,ARMOR)
        egg(s,tip,(.12,.12,.12),GLOW)
    s.beam((-.76,0,lift),(-1.36,0,lift+.48),.09,DARK);s.box((-1.39,0,lift+.47),(.33,.59,.10),PALE)
    return s


def ram(p,t):
    s=Scene(); l=.86+.055*cos(t); thrust=.42 if p==6 else -.16 if p==7 else .04*sin(t)
    for y in (-.91,.91):
        s.box((-.09,y,.48),(2.68,.64,.68),BLACK);s.box((-.27,y,.88),(2.28,.68,.17),ARMOR)
        for k in range(6):
            x=-1.16+k*.42+.09*sin(t);s.box((x,y*1.32,.49),(.19,.11,.39),DARK)
        for k in range(3):s.box((-.92+k*.54,y,.98),(.25,.69,.08),ORANGE)
    s.box((-.18,0,l),(2.44,1.22,.70),ARMOR);s.box((-.71,0,l+.48),(1.08,.95,.43),PALE);s.box((-.23,0,l+.49),(.17,.95,.22),GLASS)
    for y in (-.53,.53):s.beam((.43,y,l),(1.29+thrust,y,l+.08),.17,TEAL,8)
    x=1.28+thrust; s.face([(x,-1.08,l-.36),(x+1,0,l-.38),(x,1.08,l-.36),(x+.09,0,l+.63)],ORANGE)
    for side in (-1,1):s.face([(x,side*1.08,l-.36),(x+1,0,l-.38),(x+.09,0,l+.63)],PALE)
    s.beam((-.96,.22,l+.59),(-.96,.22,l+1.11),.044,DARK);egg(s,(-.96,.22,l+1.13),(.11,.11,.11),GLOW)
    return s


def warden(p,t):
    s=Scene();z=1.68+.09*cos(t); spindle(s,(0,0,.22),(0,0,z-.22),.64,.29,ONYX)
    for k in range(3):
        a=k*TAU/3+t*.12; x,y=.66*cos(a),.66*sin(a)
        spindle(s,(x*1.18,y*1.18,.25),(x*.57,y*.57,z),.15,.075,GILT)
    egg(s,(0,0,z),(.46,.44,.57),LENS);spindle(s,(0,0,z+.39),(0,0,z+.99),.24,.02,IVORY)
    ang=t*.43;axis=(cos(ang),sin(ang),0); hoop(s,(0,0,z),((0,0,1),axis),.91,.063,GILT,n=16)
    for k in range(4):
        a=t*.45+k*pi/2; x,y=cos(a)*1.02,sin(a)*1.02
        spindle(s,(x,y,z-.31),(x,y,z+.27),.08,.22,CERAMIC);spindle(s,(x,y,z+.27),(x,y,z+.55),.22,.012,IVORY)
    return s


def fang(p,t):
    s=Scene();z=1.53+.12*cos(t);egg(s,(0,0,z),(.69,.50,.51),CERAMIC);spindle(s,(-.12,0,z+.26),(.41,0,z+.93),.3,.08,IVORY)
    egg(s,(.34,0,z+.57),(.23,.29,.15),LENS)
    for side in (-1,1):
        step=.52*sin(t+side*pi/2);hip=(-.21,side*.39,z-.19);knee=(.27+step,side*.63,.74+max(0,step)*.44); toe=(.11+step*1.4,side*.81,.16+max(0,step)*.41)
        spindle(s,hip,knee,.24,.15,ONYX);spindle(s,knee,toe,.19,.08,GILT);spindle(s,toe,(toe[0]+.45,toe[1],toe[2]-.04),.13,.025,IVORY)
        elbow=(-.33,side*.88,z+.07);hand=(.40+step*.45,side*1.05,z-.18);s.beam((.07,side*.44,z+.22),elbow,.15,IVORY);s.beam(elbow,hand,.12,ONYX)
        ext=.52 if p==6 else .16*cos(t);spindle(s,hand,(1.60+ext,side*1.24,z+.35+step),.17,.012,LENS if side>0 else IVORY,4)
    s.face([(-.40,-.35,z+.37),(-.40,.35,z+.37),(-1.03,.66,.56),(-1.26,-.25,.70)],(135,55,86));return s


def moth(p,t):
    s=Scene();z=1.62+.08*sin(t);egg(s,(-.35,0,z),(.87,.26,.28),VEIN);egg(s,(.50,0,z+.07),(.34,.32,.31),HORN)
    for side in (-1,1):
        flap=.33+.51*sin(t);w=1.66-.32*abs(flap);root=(.13,side*.18,z+.08)
        for fore in (True,False):
            xs=(.18,1.12,.64,-.44) if fore else (-.33,-.52,-1.23,-1.38)
            pts=[root,(xs[1],side*w,z+.61+flap),(xs[2],side*(w+.37),z+.42+flap),(xs[3],side*(w-.21),z+.12+flap)]
            hub=(sum(v[0] for v in pts)/4,sum(v[1] for v in pts)/4,z+.48+flap*.64)
            for k in range(4):s.face([pts[k],pts[(k+1)%4],hub],(171,179,97) if (k+fore)%2 else (90,140,98))
            s.beam(root,pts[1],.045,HORN);s.beam(root,pts[2],.035,VEIN);egg(s,hub,(.15,.18,.06),SAP)
        for j in range(2):s.beam((.06-j*.29,side*.2,z-.04),(-.2-j*.27,side*.52,z-.65+.14*sin(t+j)),.035,CHITIN)
        s.beam((.61,side*.14,z+.19),(1.01,side*.51,z+.57),.048,HORN);egg(s,(.70,side*.21,z+.10),(.11,.09,.09),SAP)
    return s


def stag(p,t):
    s=Scene();z=1.30+.08*cos(t);egg(s,(-.16,0,z),(1.05,.53,.54),CHITIN);egg(s,(.75,0,z+.39),(.52,.37,.39),SHELL)
    for j in range(4):egg(s,(-.93+j*.40,0,z+.27),(.32,.48,.28),SHELL if j!=2 else VEIN)
    for side in (-1,1):
        for j in range(2):
            x=-.79+j*1.15;stride=.38*sin(t+side*1.5+j*pi);knee=(x-.21+stride,side*.63,.70);foot=(x+.17+stride,side*.77,.13+max(0,stride)*.65)
            spindle(s,(x,side*.29,z),knee,.22,.13,CHITIN);spindle(s,knee,foot,.13,.055,HORN);egg(s,foot,(.19,.10,.095),CHITIN)
        dip=-.30 if p==6 else .11*cos(t);base=(.84,side*.25,z+.43);joint=(1.28,side*.82,z+.81+dip);tip=(1.94,side*.94,z+1.23+dip)
        spindle(s,base,joint,.15,.09,HORN);spindle(s,joint,tip,.10,.011,HORN)
        spindle(s,joint,(1.05,side*1.19,z+1.36+dip),.075,.011,HORN);egg(s,(1.04,side*.27,z+.40),(.12,.10,.11),SAP)
    return s


MODELS=((patchwing,ram),(warden,fang),(moth,stag))
def poses(race,kind):
    fn=MODELS[race][kind]; phases=(.22,.74,1.70,2.64,3.74,4.99,5.61,6.12)
    return [fn(i,t) for i,t in enumerate(phases)]
