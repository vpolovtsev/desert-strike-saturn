"""Curved mesh primitives and the shared landmark material palette."""
from math import sin, cos, pi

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


