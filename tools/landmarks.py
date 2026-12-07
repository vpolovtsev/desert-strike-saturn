"""Shore machinery. tools/neutral_motion.py bakes the three 32-pose cycles."""
from math import sin,cos,pi
import numpy as np
from meridian_art import Scene, project, DARK, PALE, ARMOR, ORANGE, GLASS, TEAL
from mesh_detail import egg,spindle,hoop,IVORY,GILT,ONYX,CERAMIC,LENS,HORN,SHELL,SAP,VEIN,CHITIN
from wing_art import quantize, render

def survey(p,phase=None):
    s=Scene()
    s.box((0,0,.18),(3.3,2.3,.36),DARK)
    s.box((0,0,.40),(3.15,2.18,.12),ARMOR)
    for x in (-1.05,1.05):
        s.box((x,0,.79),(.72,1.58,.67),ARMOR)
        s.box((x,0,1.15),(.86,1.65,.12),PALE)
        for y in (-.48,0,.48):
            s.box((x,y,1.23),(.42,.25,.07),TEAL)
    s.box((.15,0,.70),(1.18,1.31,.48),DARK)
    s.box((.15,0,.98),(1.04,1.23,.12),PALE)
    for x in (-.22,.10,.42):
        s.box((x,.67,.72),(.20,.06,.24),GLASS)
    for x,y in ((-.82,-.58),(-.82,.58),(.82,-.58),(.82,.58)):
        s.beam((x,y,1.12),(x*.50,y*.50,2.78),.055,PALE,5)
    spindle(s,(0,0,1.04),(0,0,3.20),.18,.12,DARK)
    spindle(s,(0,0,2.90),(0,0,3.12),.34,.34,ARMOR)
    hoop(s,(0,0,3.02),((1,0,0),(0,1,0)),.46,.045,ORANGE)
    for i in range(4):
        a=i*pi/2+(p*pi/4 if phase is None else phase)
        c,d=cos(a),sin(a)
        def v(r,w,z): return (c*r-d*w,d*r+c*w,z)
        s.face((v(.24,-.09,3.18),v(.43,.18,3.18),v(1.52,.14,3.18),
                v(1.73,-.05,3.18),v(.47,-.07,3.18)),PALE)
        s.face((v(1.28,.14,3.19),v(1.52,.14,3.19),
                v(1.73,-.05,3.19),v(1.43,-.05,3.19)),ORANGE)
        s.beam(v(.35,.02,3.22),v(1.40,.02,3.22),.025,DARK,5)
        if phase is not None and i==0:
            # Long polarized receiver; one asymmetrical arm makes rotation legible.
            s.beam(v(.79,-.29,3.27),v(.79,.30,3.27),.055,TEAL,5)
            s.beam(v(1.19,-.21,3.27),v(1.19,.24,3.27),.05,PALE,5)
    egg(s,(0,0,3.23),(.20,.20,.13),TEAL)
    return s

def observatory(p,phase=None):
    s=Scene()
    spindle(s,(0,0,0),(0,0,.30),1.48,1.44,ONYX,8)
    spindle(s,(0,0,.30),(0,0,.47),1.44,1.27,IVORY,8)
    for i in range(4):
        a=i*pi/2+.36;x,y=cos(a),sin(a)
        spindle(s,(x*1.08,y*1.08,.44),(x*.95,y*.95,1.36),.18,.11,CERAMIC,6)
        spindle(s,(x*.95,y*.95,1.36),(x*.95,y*.95,1.53),.17,.11,GILT,6)
    z=2.15
    # The outer rings remain open; a separate, rotating four-blade iris
    # occupies only their centre, so the sky remains visible through them.
    hoop(s,(0,0,z),((1,0,0),(0,1,0)),1.35,.065,GILT,n=18)
    hoop(s,(0,0,z),((1,0,0),(0,0,1)),1.12,.075,IVORY,n=18)
    angle=.22+(p*.55 if phase is None else phase)
    tilt=0 if phase is None else .38*sin(phase)
    u=(cos(angle),sin(angle),0);v=(-sin(angle)*sin(tilt),cos(angle)*sin(tilt),cos(tilt))
    hoop(s,(0,0,z),(u,v),.92 if phase is not None else .71,.060,GILT,n=16)
    for k in range(4):
        a=k*pi/2+(p*.55 if phase is None else -phase+.18)
        def pt(r,t):
            return tuple((z if j==2 else 0)+r*(u[j]*cos(t)+v[j]*sin(t)) for j in range(3))
        s.face((pt(.18,a),pt(.56,a+.18),pt(.56,a+.66),pt(.23,a+.95)),CERAMIC)
        s.beam(pt(.20,a+.05),pt(.52,a+.23),.025,IVORY,5)
    if phase is not None:
        for t in (0,pi):
            egg(s,pt(.93,t),(.14,.14,.18),LENS if t==0 else IVORY)
    egg(s,(0,0,z),(.15,.15,.15),LENS)
    for k in range(4):
        a=k*pi/2+.35
        egg(s,(cos(a)*1.34,sin(a)*1.34,z),(.11,.11,.11),LENS)
    return s

def nursery(p,phase=None):
    s=Scene()
    egg(s,(0,0,.25),(1.58,1.34,.34),CHITIN)
    hoop(s,(0,0,.42),((1,0,0),(0,1,0)),1.08,.08,SHELL)
    spindle(s,(0,0,.38),(0,0,2.75),.47,.18,HORN)
    for k in range(6):
        a=k*pi/3+.2;x,y=cos(a),sin(a)
        breath=p if phase is None else .5+.5*sin(phase-.57*k)
        base=(1.46*x,1.39*y,.16);elbow=(.95*x,.95*y,1.15)
        reach=.69 if phase is None else .66+.24*breath
        end=(reach*x,reach*y,2.42)
        spindle(s,base,elbow,.12,.19,CHITIN)
        spindle(s,elbow,end,.19,.09,SHELL)
        swell=1.0+(.19*p if phase is None else .34*breath)
        center=((.91+.12*breath)*x,(.91+.12*breath)*y,1.87+.12*breath)
        egg(s,center,(.33*swell,.33*swell,.52*swell),VEIN)
        egg(s,(center[0]*1.16,center[1]*1.16,center[2]+.05),
            (.24*swell,.24*swell,.38*swell),SAP)
        s.beam((1.18*x,1.18*y,.70),(.97*x,.97*y,1.43),.035,SAP,5,True)
    egg(s,(0,0,2.67),(.54,.54,.35),SHELL)
    for k in range(5):
        a=k*2*pi/5;x,y=cos(a),sin(a)
        reach=.67 if phase is None else .69+.38*(.5+.5*cos(phase-.46*k))
        lift=.08*p if phase is None else .18*sin(phase-.46*k)
        spindle(s,(x*.28,y*.28,2.75),(x*reach,y*reach,3.19+lift),.12,.028,HORN)
    egg(s,(0,0,2.92),(.18,.18,.21),SAP)
    return s

def shore_strip(index):
    model=(survey,observatory,nursery)[index]
    # Match the camera used to cast the permanent foundation footprint.
    bounds=np.concatenate([project(v) for p in (0,1) for v,_,_ in model(p).faces])
    lo,hi=bounds.min(axis=0),bounds.max(axis=0)
    scale=min(49/(hi[0]-lo[0]),51/(hi[1]-lo[1]))
    offset=np.array([28-(lo[0]+hi[0])*scale/2,60-hi[1]*scale])
    frames=[]
    for k in range(32):
        scene=model(0,2*pi*k/32)
        points=np.concatenate([project(v)*scale+offset for v,_,_ in scene.faces])
        if (points.min(axis=0)<0).any() or (points.max(axis=0)>=(56,64)).any():
            raise ValueError(f'shore {index} phase {k} outside stable camera')
        frames.append(render(scene,0,(scale,offset),(56,64),organic=index==2))
    return quantize(frames)
