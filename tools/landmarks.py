"""Bake three two-pose 56x64 RGB555 CLUT landmark candidates."""
from math import sin,cos,pi
from pathlib import Path
import numpy as np
from PIL import Image
from meridian_art import Scene, project, DARK, PALE, ARMOR, ORANGE, GLASS, TEAL
from mesh_detail import egg,spindle,hoop,IVORY,GILT,ONYX,CERAMIC,LENS,HORN,SHELL,SAP,VEIN,CHITIN
from wing_art import quantize, render
ROOT=Path(__file__).resolve().parents[1]

def survey(p):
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
        a=i*pi/2+p*pi/4
        c,d=cos(a),sin(a)
        def v(r,w,z): return (c*r-d*w,d*r+c*w,z)
        s.face((v(.24,-.09,3.18),v(.43,.18,3.18),v(1.52,.14,3.18),
                v(1.73,-.05,3.18),v(.47,-.07,3.18)),PALE)
        s.face((v(1.28,.14,3.19),v(1.52,.14,3.19),
                v(1.73,-.05,3.19),v(1.43,-.05,3.19)),ORANGE)
        s.beam(v(.35,.02,3.22),v(1.40,.02,3.22),.025,DARK,5)
    egg(s,(0,0,3.23),(.20,.20,.13),TEAL)
    return s

def observatory(p):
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
    angle=.22+p*.55
    u=(cos(angle),sin(angle),0);v=(0,0,1)
    hoop(s,(0,0,z),(u,v),.71,.045,GILT,n=16)
    for k in range(4):
        a=k*pi/2+p*.55
        def pt(r,t):
            return (u[0]*r*cos(t),u[1]*r*cos(t),z+r*sin(t))
        s.face((pt(.18,a),pt(.56,a+.18),pt(.56,a+.66),pt(.23,a+.95)),CERAMIC)
        s.beam(pt(.20,a+.05),pt(.52,a+.23),.025,IVORY,5)
    egg(s,(0,0,z),(.15,.15,.15),LENS)
    for k in range(4):
        a=k*pi/2+.35
        egg(s,(cos(a)*1.34,sin(a)*1.34,z),(.11,.11,.11),LENS)
    return s

def nursery(p):
    s=Scene()
    egg(s,(0,0,.25),(1.58,1.34,.34),CHITIN)
    hoop(s,(0,0,.42),((1,0,0),(0,1,0)),1.08,.08,SHELL)
    spindle(s,(0,0,.38),(0,0,2.75),.47,.18,HORN)
    for k in range(6):
        a=k*pi/3+.2;x,y=cos(a),sin(a)
        base=(1.46*x,1.39*y,.16);elbow=(.95*x,.95*y,1.15);end=(.69*x,.69*y,2.42)
        spindle(s,base,elbow,.12,.19,CHITIN)
        spindle(s,elbow,end,.19,.09,SHELL)
        swell=1.0+.19*p
        center=(.91*x,.91*y,1.87+.06*p)
        egg(s,center,(.33*swell,.33*swell,.52*swell),VEIN)
        egg(s,(center[0]*1.16,center[1]*1.16,center[2]+.05),
            (.24*swell,.24*swell,.38*swell),SAP)
        s.beam((1.18*x,1.18*y,.70),(.97*x,.97*y,1.43),.035,SAP,5,True)
    egg(s,(0,0,2.67),(.54,.54,.35),SHELL)
    for k in range(5):
        a=k*2*pi/5;x,y=cos(a),sin(a)
        spindle(s,(x*.28,y*.28,2.75),(x*.67,y*.67,3.19+.08*p),.12,.015,HORN)
    egg(s,(0,0,2.92),(.18,.18,.21),SAP)
    return s

def main():
    out=bytearray();sheet=Image.new('RGBA',(56*3,64*2),(12,18,23,255))
    for b,fn in enumerate((survey,observatory,nursery)):
        # Fixed camera and footprint keep both moving poses grounded identically.
        poses=[fn(p) for p in range(2)]
        bounds=np.concatenate([project(v) for sc in poses for v,_,_ in sc.faces])
        lo,hi=bounds.min(axis=0),bounds.max(axis=0)
        scale=min(49/(hi[0]-lo[0]),51/(hi[1]-lo[1]))
        offset=np.array([28-(lo[0]+hi[0])*scale/2,60-hi[1]*scale])
        f=[render(sc,0,(scale,offset),(56,64),organic=b==2) for sc in poses]
        record=quantize(f)
        assert len(record)==3616
        out+=record
        clut=record[:32]
        for p in range(2):
            packed=record[32+p*56*64//2:32+(p+1)*56*64//2]
            rgba=Image.new('RGBA',(56,64))
            indices=np.empty(56*64,dtype=np.uint8)
            bits=np.frombuffer(packed,dtype=np.uint8)
            indices[::2],indices[1::2]=bits>>4,bits&15
            words=np.frombuffer(clut,dtype=">u2").astype(np.uint16)
            colors=words[indices]
            pixels=np.empty((64,56,4),dtype=np.uint8)
            pixels[:,:,0]=(colors&31).reshape(64,56)*255//31
            pixels[:,:,1]=((colors>>5)&31).reshape(64,56)*255//31
            pixels[:,:,2]=((colors>>10)&31).reshape(64,56)*255//31
            pixels[:,:,3]=np.where(indices.reshape(64,56)==0,0,255)
            rgba=Image.fromarray(pixels)
            sheet.paste(rgba,(56*b,64*p),rgba)
    assert len(out)==10848
    candidate=ROOT/'build'/'candidates'/'landmarks.bin'
    candidate.parent.mkdir(parents=True,exist_ok=True)
    candidate.write_bytes(out)
    sheet.save(candidate.parent/'landmarks-sheet.png')
    print(f'{candidate}: {len(out)} bytes; decoded sheet: landmarks-sheet.png')
if __name__=='__main__':main()
