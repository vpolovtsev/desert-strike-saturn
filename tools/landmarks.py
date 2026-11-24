"""Bake moving skyline landmarks in native 80x64 RGB555 CLUT pairs."""
from math import sin,cos,pi
from pathlib import Path
import numpy as np
from PIL import Image
from meridian_art import Scene, render, DARK, PALE, ARMOR, ORANGE, GLASS, TEAL
from second_signal_models import egg,spindle,hoop,IVORY,GILT,ONYX,CERAMIC,LENS,HORN,SHELL,SAP,VEIN,CHITIN
from wing_art import quantize
ROOT=Path(__file__).resolve().parents[1]

def survey(p):
    s=Scene();s.box((0,0,.25),(3.1,2.3,.50),DARK);s.box((.05,0,.51),(3.1,2.35,.12),ARMOR)
    for x in (-1,.84):
        s.box((x,.08,1.03),(.94,1.32,1.0),ARMOR);s.box((x,.08,1.56),(1.07,1.43,.12),PALE)
        for k in range(3):s.box((x+(k-1)*.27,.754,1.22),(.14,.055,.23),GLASS)
    s.beam((-1,-.36,1.49),(-.79,-.36,3.63),.13,DARK)
    s.beam((-.80,-.65,3.57),(-.80,-.12,3.57),.26,ARMOR)
    for i in range(3):
        a=i*2*pi/3+p*.73;c=cos(a);d=sin(a);x,y,z=-.8,-.08,3.6
        def v(r,w):return x+c*r-d*w,y,z+d*r+c*w
        s.face((v(.12,0),v(.35,.23),v(1.35,.13),v(1.70,-.025),v(.38,-.048)),PALE);s.face((v(1.22,.14),v(1.56,.03),v(1.60,-.025),v(1.25,-.025)),ORANGE)
    for i in range(4):s.box((.55+i*.17,-.06,1.65),(.085,.82,.19),TEAL)
    return s

def observatory(p):
    s=Scene();spindle(s,(0,0,0),(0,0,.38),1.47,1.43,CERAMIC,8);spindle(s,(0,0,.38),(0,0,.52),1.43,1.30,IVORY,8)
    for i in range(4):
        a=i*pi/2+.36;x,y=cos(a),sin(a);spindle(s,(x,y,.50),(x*.80,y*.80,2.02),.24,.12,IVORY,6)
        spindle(s,(x*.80,y*.80,1.96),(x,y,2.31),.19,.05,GILT,6)
    z=2.42;egg(s,(0,0,z),(.44,.44,.44),LENS)
    hoop(s,(0,0,z),((1,0,0),(0,1,0)),1.32,.075,GILT); angle=.2+p*.6
    hoop(s,(0,0,z),((cos(angle),sin(angle),0),(0,0,1)),1.06,.09,GILT)
    for k in range(5):
        a=k*2*pi/5+.5+p*.28;egg(s,(cos(a)*1.29,sin(a)*1.29,z),(.14,.14,.14),ONYX)
    return s

def nursery(p):
    s=Scene();egg(s,(0,0,.27),(1.65,1.33,.36),CHITIN)
    for k in range(6):
        a=k*pi/3+.2;x,y=cos(a),sin(a);base=(1.51*x,1.43*y,.10);elbow=(.87*x,.87*y,1.03);end=(.54*x,.54*y,2.35)
        spindle(s,base,elbow,.15,.23,SHELL);spindle(s,elbow,end,.25,.14,CHITIN)
        z=2.56+.16*sin(a+p*1.5);c=(.82*x,.82*y,z)
        egg(s,c,(.40,.40,.57),VEIN); egg(s,(c[0]*1.12,c[1]*1.12,z+.16),(.26,.26,.38),SAP)
    spindle(s,(0,0,.68),(0,0,2.9),.58,.21,HORN);egg(s,(0,0,2.80),(.65,.65,.44),SHELL)
    for k in range(5):
        a=k*2*pi/5; x,y=cos(a),sin(a);spindle(s,(x*.33,y*.33,2.83),(x*.72,y*.72,3.22+.14*p),.17,.018,HORN)
    return s

def main():
    out=bytearray();sheet=Image.new('RGB',(80*3,64*2),(27,33,45))
    for b,fn in enumerate((survey,observatory,nursery)):
        # Fixed camera for both poses; a rotor turn must not resize its foundation.
        f=[render(fn(p),(80,64),scale=10.2 if b==0 else 12.3) for p in range(2)]
        record=quantize([im.crop((12,0,68,64)) for im in f])
        assert len(record)==32+2*56*64//2;out+=record
        for p,im in enumerate(f):sheet.paste(im,(80*b,64*p),im)
    (ROOT/'assets/landmarks.bin').write_bytes(out);(ROOT/'build/qa').mkdir(exist_ok=True,parents=True);sheet.save(ROOT/'build/qa/landmarks.png')
if __name__=='__main__':main()
