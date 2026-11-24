"""Five animated Aurelian Court forms, modeled in field space (+X forward)."""
from math import sin, cos, pi

from meridian_art import Scene
from mesh_detail import egg, spindle, hoop

IVORY = (235, 224, 195)
GOLD = (221, 174, 83)
SHADE = (67, 49, 83)
VIOLET = (112, 72, 144)
PLUM = (48, 33, 69)
MINT = (72, 221, 199)
PALEGOLD = (246, 211, 132)
PHASES = (0.0, .72, 1.55, 2.42, 3.30, 4.18, 5.12, 5.86)


def _guard(p, t):
    s=Scene(); bob=.04*sin(t*2); brace=.25 if p==6 else -.12 if p==7 else .04*sin(t)
    egg(s,(-.08,0,1.12+bob),(.43,.40,.63),SHADE)
    spindle(s,(-.22,0,1.52+bob),(.08,0,1.88+bob),.34,.22,IVORY,6)
    s.beam((.20,0,1.64+bob),(.44,0,1.62+bob),.035,PLUM)
    spindle(s,(-.08,0,1.32+bob),(.32,0,1.53+bob),.10,.06,GOLD)
    for y in (-.40,.40):
        spindle(s,(-.10,y,1.48+bob),(.10,y*1.18,1.18+bob),.22,.14,IVORY,6)
        s.beam((-.12,y,.88+bob),(-.18+.18*sin(t+y*3),y,.20),.14,SHADE)
        s.beam((-.18+.18*sin(t+y*3),y,.20),(.08,y,.10),.11,GOLD)
    hoop(s,(-.31,0,2.00+bob),((0,1,0),(0,0,1)),.45,.055,GOLD,t*.06,16)
    shield=[(.06,.40,1.45+bob),(.72,.40,1.55+bob),(.77,.40,.94+bob),(.40,.40,.68+bob),(.04,.40,.98+bob)]
    s.face(shield,IVORY)
    for a,b in (((.06,.40,1.45+bob),(.77,.40,.94+bob)),((.72,.40,1.55+bob),(.04,.40,.98+bob))):
        s.beam(a,b,.035,GOLD,5)
    egg(s,(.40,.425,1.12+bob),(.13,.035,.13),VIOLET)
    s.beam((.36,-.38,1.40+bob),(.66+brace,-.42,.69+bob),.09,PLUM)
    spindle(s,(.64+brace,-.42,.71+bob),(1.02+brace,-.42,.58+bob),.10,.004,PALEGOLD)
    return s


def _harp(p,t):
    s=Scene(); lift=.88+.075*sin(t*2); flare=.15 if p==6 else -.08 if p==7 else .045*sin(t)
    def at(l,h,a=0):
        return (.68*l+.73*a,-.73*l+.68*a,lift+h)
    egg(s,at(0,.04),(.38,.32,.31),IVORY)
    spindle(s,at(0,-.64),at(0,-.08),.09,.25,GOLD,8)
    for k in range(3):
        hoop(s,at(0,-.60+k*.11),((1,0,0),(0,1,0)),.32-k*.034,.043,PALEGOLD,0,12)
    for side in (-1,1):
        outline=[at(side*l,h) for l,h in ((.14,.03),(.58,.26),(.78,.67),(.74+flare,1.14),(.60+flare,1.28))]
        for j,(a,b) in enumerate(zip(outline,outline[1:])):
            spindle(s,a,b,.125-j*.016,.115-j*.016,GOLD,8)
        egg(s,outline[-1],(.14,.12,.16),VIOLET)
    spindle(s,at(-.66-flare,1.12),at(.66+flare,1.26),.09,.07,IVORY,8)
    for i,l in enumerate((-.46,-.16,.16,.46)):
        hi=at(l*(1+flare),1.19+l*.10)
        lo=at(l*.78,.15+abs(l)*.25)
        mid=at(l+.055*sin(t*2+i)*(.6 if p<6 else 1.6),.69,.03)
        s.beam(lo,mid,.025,MINT,6,True); s.beam(mid,hi,.025,MINT,6,True)
    egg(s,at(0,.13,.22),(.19,.15,.22),VIOLET)
    return s


def _lance(p,t):
    s=Scene(); bob=.035*sin(t*2); thrust=.50 if p==6 else -.25 if p==7 else .10*sin(t)
    egg(s,(-.12,0,.91+bob),(.69,.45,.42),PLUM)
    egg(s,(.42,0,1.13+bob),(.37,.34,.34),SHADE)
    spindle(s,(.35,0,1.30+bob),(.72,0,1.48+bob),.27,.08,IVORY,6)
    spindle(s,(.60,0,1.30+bob),(.98,0,1.38+bob),.18,.008,GOLD,6)
    for x in (-.48,.35):
        for y in (-.30,.30):
            stride=.13*sin(t*2+(x+y)*3) if 1<=p<=5 else 0
            s.beam((x,y,.80+bob),(x+stride,y,.22),.105,SHADE)
            s.beam((x+stride,y,.22),(x+.16+stride,y,.11),.09,GOLD)
    egg(s,(-.06,0,1.43+bob),(.29,.29,.34),IVORY)
    hoop(s,(-.34,0,1.68+bob),((0,1,0),(0,0,1)),.27,.04,GOLD,t*.07,12)
    for side in (-1,1):
        spindle(s,(.51,side*.25,1.23+bob),(.77,side*.25,1.28+bob),.105,.045,MINT,7)
        s.face(((-.68,side*.32,1.12+bob),(-.18,side*.48,1.26+bob),
                (.12,side*.43,1.03+bob),(-.33,side*.54,.87+bob)),IVORY)
        spindle(s,(-.72,side*.32,1.08+bob),(-.31,side*.54,.87+bob),.050,.033,GOLD,6)
    s.beam((.06,0,1.50+bob),(1.62+thrust,0,1.60+bob),.075,PALEGOLD,7)
    spindle(s,(1.55+thrust,0,1.60+bob),(1.94+thrust,0,1.63+bob),.14,.002,VIOLET,6)
    for y in (-.34,.34):
        s.face([(-.62,y,.96),(-.18,y,.78),(-.32,y,.38),(-.78,y,.52)],(111,48,75))
    return s


def _warden(p,t):
    s=Scene(); z=1.22+.08*sin(t*1.8); swing=.16 if p==6 else -.11 if p==7 else .10*sin(t*1.5)
    egg(s,(-.08,0,z+.32),(.55,.49,.45),PLUM)
    egg(s,(-.12,0,z+.70),(.46,.48,.36),IVORY)
    for i in range(6):
        a=i*pi/3
        def rib(r,h): return (-.12+r*cos(a),r*sin(a),z+h)
        spindle(s,rib(.07,1.06),rib(.36,.93),.047,.05,GOLD,7)
        spindle(s,rib(.36,.93),rib(.475,.74),.049,.045,GOLD,7)
    spindle(s,(-.12,0,z+1.00),(-.12,0,z+1.20),.12,.035,VIOLET,8)
    spindle(s,(-.10,0,z+.49),(-.10,0,z+.12),.37,.62,GOLD,10)
    hoop(s,(-.10,0,z+.10),((1,0,0),(0,1,0)),.60,.07,PALEGOLD,0,14)
    egg(s,(.20,.44,z+.38),(.29,.12,.31),MINT)
    hoop(s,(.20,.51,z+.38),((1,0,0),(0,0,1)),.27,.035,GOLD,0,12)
    for i in range(7):
        a=2*pi*i/7
        spindle(s,(-.10+.48*cos(a),.48*sin(a),z+.17),(-.10+.44*cos(a),.44*sin(a),z-.05),.060,.032,VIOLET,7)
    for side in (-1,1):
        x=.62+side*.18+swing; y=-.58
        hoop(s,(x,y,z+.56),((0,1,0),(0,0,1)),.23,.04,GOLD,t*.5+side,10)
        spindle(s,(x,y,z+.38),(x,y,z+.69),.13,.05,PALEGOLD,6)
        egg(s,(x,y,z+.32),(.15,.15,.10),GOLD)
    return s


def _fang(p,t):
    s=Scene(); z=.78+.06*sin(t*2); openjaw=.10+.12*(1+sin(t*2.2))
    egg(s,(-.14,0,z),(.76,.39,.32),PLUM)
    egg(s,(.42,0,z+.10),(.34,.33,.25),SHADE)
    for y in (-.29,.29):
        spindle(s,(-.36,y,z+.27),(.20,y*1.12,z+.35),.16,.11,VIOLET,6)
        egg(s,(-.02,y,z+.37),(.28,.20,.17),SHADE)
        spindle(s,(.48,y,z+.23+openjaw),(.99,y*.68,z+.31+openjaw),.17,.008,MINT,6)
        spindle(s,(.49,y,z+.12-openjaw),(.92,y*.65,z+.02-openjaw),.13,.006,IVORY,6)
        stride=.15*sin(t*2.3+y*4) if 1<=p<=5 else (.18 if p==6 else -.12 if p==7 else 0)
        s.beam((-.43,y,.58),(-.54+stride,y,.13),.11,SHADE)
        s.beam((-.54+stride,y,.13),(-.22+stride,y,.08),.08,GOLD)
        s.beam((.12,y,.59),(.18+stride,y,.14),.10,PLUM)
        s.beam((.18+stride,y,.14),(.42+stride,y,.08),.075,GOLD)
    s.beam((-.68,0,z+.13),(-1.02,-.06,z+.35),.09,VIOLET)
    s.beam((-1.02,-.06,z+.35),(-1.17,.02,z+.62+.08*sin(t*2)),.06,GOLD)
    return s


FORMS=(_guard,_harp,_lance,_warden,_fang)


def models(kind):
    """Return eight animated Scene instances for Court kind 0..4."""
    if kind<0 or kind>=len(FORMS):
        raise ValueError("Court kind must be 0..4")
    form=FORMS[kind]
    return [form(p,t) for p,t in enumerate(PHASES)]
