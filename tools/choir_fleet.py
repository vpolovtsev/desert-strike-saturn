"""Choir Fleet faction: five articulated eight-pose alien chassis (+X forward)."""
from math import cos, sin, pi

import numpy as np
from meridian_art import Scene
from mesh_detail import egg, spindle

SHADOW = (49, 37, 57)
PLUM = (91, 55, 83)
IVORY = (226, 216, 183)
CELADON = (123, 190, 155)
CORAL = (218, 117, 112)
AMBER = (255, 190, 67)
MINT = (157, 245, 203)
BONE = (244, 224, 171)
PHASES = (.22, .74, 1.70, 2.64, 3.74, 4.99, 5.61, 6.12)


def _limb(s, a, b, radius, color=IVORY):
    spindle(s, a, b, radius, radius * .68, color, 6)


def _eye(s, at, color=AMBER, r=.105):
    egg(s, at, (r, r * .63, r), color, 7)


def tick_twins(p, t):
    s = Scene(); z = 1.12 + .09*cos(t); dash = .28 if p == 6 else -.16 if p == 7 else .05*sin(t)
    egg(s, (-.04, 0, z), (.78, .57, .47), PLUM)
    egg(s, (.04, 0, z+.06), (.59, .50, .40), IVORY)
    egg(s, (.59+dash, 0, z-.06), (.38, .36, .29), CELADON)
    # Raised, overlapping triangular carapace scutes sit proud of the shell.
    for x, width in ((-.43,.35),(-.04,.40),(.34,.32)):
        for side in (-1,1):
            y=side*.31
            s.face(((x-.28,y,z+.24),(x+.18,y-.08,z+.38),
                    (x+.18,y+.08,z+.38),(x+.29,y,z+.12)), CORAL if x<0 else IVORY)
            spindle(s,(x-.18,y,z+.23),(x+.20,y,z+.29),.075,.035,CELADON,5)
    # Two pairs of near-facing luminous eyes on the forward cheek plates.
    for side in (-1,1):
        y = side*.28
        egg(s,(.72+dash,y,z+.15),(.16,.13,.16),SHADOW,8)
        _eye(s,(.80+dash,y-.035,z+.17),MINT,.10)
        _eye(s,(.72+dash,y-side*.20,z+.02),AMBER,.085)
        spindle(s, (.75+dash,y,z-.12), (1.10+dash,y,z-.29), .18,.13,CORAL,7)
        spindle(s, (1.10+dash,y,z-.29), (1.01+dash,y,z-.54), .13,.035,IVORY,7)
        for leg in range(3):
            x = -.48 + leg*.39
            swing = .22*sin(t+leg*pi/2+side*pi)
            hip=(x,y*.8,z-.17)
            knee=(x-.18+swing,y+side*.30,.56+.04*cos(t+leg))
            foot=(x+.12-swing,y+side*.49,.12)
            _limb(s,hip,knee,.115,IVORY); _limb(s,knee,foot,.085,CELADON)
    return s


def briar_eel(p, t):
    s=Scene(); surge=.25 if p==6 else -.16 if p==7 else 0
    points=[]
    # Dense overlapping segments read as one continuous tapered, flexing trunk.
    for i in range(13):
        u=i/12
        x=-1.08+u*1.75
        y=.34*sin(t+u*2.3)+(surge*u)
        z=.57+.12*cos(t+u*2.4)
        points.append((x,y,z))
    for i,(x,y,z) in enumerate(points):
        u=i/12; r=.28-.11*u
        egg(s,(x,y,z),(r*1.55,r,r*.92),CELADON if i%4 else CORAL,9)
        if i:
            _limb(s,points[i-1],(x,y,z),r*.96,PLUM)
        # Tall swept ivory thorns, backed by a dark crimson frill.
        if 1<=i<=10:
            length=.48*(1-.28*u)
            spindle(s,(x-.05,y,z+.10),(x-.23,y,z+length),.14,.018,IVORY,6)
            spindle(s,(x-.02,y-side_sign(i)*.05,z+.02),(x-.20,y-side_sign(i)*.10,z+.26),.10,.01,CORAL,5)
    # Raised neck and broad head, with split fangs and visible acid frill.
    hx,hy,hz=points[-1]
    spindle(s,(hx-.12,hy,hz),(hx+.08,hy,hz+.55),.25,.22,CORAL,8)
    egg(s,(hx+.20,hy,hz+.53),(.40,.34,.30),IVORY,9)
    spindle(s,(hx+.38,hy,hz+.66),(hx+.68,hy-.09,hz+.77),.16,.045,PLUM,7)
    for side in (-1,1):
        _eye(s,(hx+.34,hy+side*.25,hz+.62),AMBER,.10)
        spindle(s,(hx+.48,hy+side*.16,hz+.48),(hx+.58,hy+side*.20,hz+.23),.09,.015,BONE,6)
        spindle(s,(hx+.40,hy+side*.31,hz+.35),(hx+.28,hy+side*.46,hz+.13),.12,.025,CORAL,6)
    for j in range(4):
        _limb(s,(points[j+2][0],points[j+2][1],points[j+2][2]),
              (points[j+2][0]-.12,points[j+2][1]+.38,.12),.085,IVORY)
    return s


def side_sign(i):
    return -1 if i%2 else 1




def blister_pod(p, t):
    surge=.34 if p==6 else -.24 if p==7 else .10*sin(t)
    inflate=1.0+(.22 if p==6 else -.12 if p==7 else .05*sin(t))
    z=.72+.07*cos(t); s=Scene()
    egg(s,(-.10,0,z),(.77,.67,.47),PLUM)
    egg(s,(.02,0,z+.11),(.65,.57,.40),CORAL)
    # Three large crimson sacs beneath a bright, sculpted amber mantle.
    for x,y,r in ((-.43,-.34,.31),(-.41,.34,.31),(.10,0,.34)):
        egg(s,(x,y,z+.38),(r*inflate,r*.88*inflate,r*.91*inflate),CORAL,9)
        egg(s,(x-.025,y-.015,z+.45),(r*.76*inflate,r*.66*inflate,r*.72*inflate),AMBER,9)
        egg(s,(x+.04,y-.04,z+.51),(r*.26,r*.20,r*.31),MINT,7)
    # Near-side abdomen overlaps the sacs, with visible ribs and a plated pincer.
    egg(s,(.20,-.49,z+.08),(.55,.26,.33),IVORY,9)
    for j in range(4):
        x=-.24+j*.20
        spindle(s,(x,-.68,z-.05),(x+.05,-.69,z+.28),.045,.025,PLUM,5)
    for side in (-1,1):
        for j in range(2):
            x=.34-j*.48; kick=.25*sin(t+j*pi+side*pi/2)+surge
            hip=(x,side*.39,z-.17)
            knee=(x+(.20 if side<0 else -.17),side*.59,.46+.08*sin(t+j))
            foot=(x+kick,side*.69,.10)
            _limb(s,hip,knee,.17,IVORY); _limb(s,knee,foot,.13,CELADON)
        spindle(s,(.57,side*.22,z+.03),(.94+surge,side*.30,z-.18),.15,.10,IVORY,7)
        spindle(s,(.94+surge,side*.30,z-.18),(.83+surge,side*.34,z-.40),.11,.025,CORAL,7)
    egg(s,(.61+surge,0,z+.09),(.30,.34,.27),IVORY)
    for side in (-1,1): _eye(s,(.78+surge,side*.20,z+.14),AMBER,.09)
    return s


def nurse_moth(p, t):
    flap=.42*sin(t) if p<6 else (.40 if p==6 else -.38)
    z=1.18+.08*cos(t); s=Scene()
    # The span crosses the camera rather than running into it. Every fan
    # has actual area, a cambered leading edge and an occlusion-safe eyespot.
    def at(l,a,h):
        return (.58*l+.815*a,-.815*l+.58*a,z+h)
    for side in (-1,1):
        def surface(l,a):
            return at(side*l,a,.10+(flap+.18)*l-.54*a)
        def panel(center,outline,colors):
            for i,pt in enumerate(outline):
                s.face((surface(*center),surface(*pt),surface(*outline[(i+1)%len(outline)])),colors[i%len(colors)])
        panel((.58,-.30),[(.09,.20),(.87,.10),(1.20,-.30),(1.11,-.63),(.82,-.73),
                            (.62,-1.03),(.53,-.74),(.27,-.68),(.08,-.28)],(CORAL,(191,89,104),(235,144,110)))
        panel((.68,.34),[(.09,-.04),(.36,.69),(1.16,1.18),(1.48,1.16),(1.52,.93),
                           (1.34,.49),(1.26,.34),(1.21,.07),(.82,-.12),(.43,-.17)],(CELADON,(84,176,169),(163,213,176)))
        for radius,rise,color in ((.33,.018,PLUM),(.245,.033,AMBER),(.147,.046,SHADOW),(.061,.060,IVORY)):
            ring=[]
            for k in range(12):
                a=2*pi*k/12; l=.96+radius*cos(a); v=.49+radius*1.08*sin(a)
                x,y,h=surface(l,v);ring.append((x,y,h+rise))
            s.face(ring,color)
        _limb(s,surface(.10,.0),surface(1.42,1.13),.052,IVORY)
        for v in (-.27,-.51):
            _limb(s,surface(.32,-.18),surface(1.04,v),.035,IVORY)
    egg(s,at(0,-.37,.15),(.29,.36,.22),PLUM)
    spindle(s,at(0,-.34,.17),at(0,-1.06,-.15),.23,.06,IVORY,9)
    egg(s,at(0,.13,.22),(.26,.29,.27),CORAL)
    egg(s,at(0,.42,.30),(.22,.24,.22),AMBER)
    for side in (-1,1):
        _eye(s,at(side*.145,.52,.32),SHADOW,.090)
        _limb(s,at(side*.12,.43,.41),at(side*.36,.72,.74),.046,BONE)
        _limb(s,at(side*.36,.72,.74),at(side*.48,.85,.70),.052,CELADON)
        _limb(s,at(side*.12,-.09,.03),at(side*.24,-.18,-.28),.063,IVORY)
    return s


def rift_stag(p, t):
    thrust=.42 if p==6 else -.22 if p==7 else .11*sin(t)
    crouch=.23 if p==7 else .08 if p==6 else .06*abs(sin(t))
    z=1.07-crouch; s=Scene()
    egg(s,(-.16,0,z),(.83,.48,.43),PLUM)
    egg(s,(-.06,0,z+.08),(.67,.41,.34),IVORY)
    # External angular dorsal armor, layered above rather than submerged in torso.
    for x,w in ((-.65,.28),(-.27,.33),(.10,.30)):
        s.face(((x-.24,-.40,z+.30),(x+.10,-.34,z+.58),
                (x+.31,0,z+.47),(x+.10,.34,z+.58),(x-.24,.40,z+.30)),
               CELADON if x<0 else PLUM)
        spindle(s,(x-.14,-.39,z+.34),(x+.17,0,z+.51),.055,.035,CORAL,5)
    # Raised forward neck, with exposed ivory brow and amber eyes.
    spindle(s,(.30,0,z+.16),(.62,0,z+.62),.30,.25,CORAL,8)
    egg(s,(.70+thrust,0,z+.66),(.39,.34,.31),PLUM,9)
    egg(s,(.78+thrust,0,z+.73),(.34,.29,.25),IVORY,9)
    s.face(((.53+thrust,-.30,z+.83),(1.00+thrust,-.27,z+.89),
            (1.05+thrust,0,z+.79),(.53+thrust,0,z+.91)),BONE)
    s.face(((.53+thrust,0,z+.91),(1.05+thrust,0,z+.79),
            (1.00+thrust,.27,z+.89),(.53+thrust,.30,z+.83)),BONE)
    for side in (-1,1):
        _eye(s,(.86+thrust,side*.27,z+.70),AMBER,.105)
        root=(.70+thrust,side*.19,z+.89)
        fork=(.93+thrust,side*.46,z+1.18)
        outer=(1.12+thrust,side*.74,z+1.48)
        _limb(s,root,fork,.116,BONE)
        _limb(s,fork,outer,.086,BONE)
        _limb(s,fork,(.71+thrust,side*.72,z+1.39),.075,BONE)
        spindle(s,outer,(1.29+thrust,side*.80,z+1.55),.059,.008,CORAL,7)
        _limb(s,(1.01+thrust,side*.55,z+1.27),(.98+thrust,side*.53,z+1.60),.065,BONE)
    for side in (-1,1):
        for front in (True,False):
            x=.42 if front else -.65
            if p==6 and front and side<0:
                knee=(x+.05,side*.42,.29); hoof=(x+.52+thrust,side*.50,.10)
            elif p==7 and front:
                knee=(x-.18,side*.40,.27); hoof=(x-.36,side*.49,.10)
            else:
                phase=t+(0 if front else pi)+side*pi/2
                stride=.29*sin(phase)+thrust*(1 if front else -.30)
                knee=(x+(.17 if front else -.19),side*.40,.53+.08*sin(phase))
                hoof=(x+stride,side*.49,.10)
            hip=(x,side*.29,z-.12)
            _limb(s,hip,knee,.16,PLUM)
            _limb(s,knee,hoof,.12,IVORY)
            egg(s,(hoof[0]+.08,hoof[1],.10),(.20,.15,.10),CORAL,7)
    return s


BUILDERS=(tick_twins,briar_eel,blister_pod,nurse_moth,rift_stag)

def models(kind):
    """Return eight independent actual-pose Scenes for faction kind 0..4."""
    if not 0 <= kind < len(BUILDERS):
        raise ValueError(f"unknown Choir Fleet kind: {kind}")
    builder=BUILDERS[kind]
    return [builder(p,t) for p,t in enumerate(PHASES)]
