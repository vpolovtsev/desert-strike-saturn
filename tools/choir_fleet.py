"""Choir Fleet faction: five articulated ten-pose alien chassis (+X forward)."""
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
PHASES = (.22, .74, 1.70, 2.64, 3.74, 4.99, 5.61, 6.12, 6.43, 6.87)


def _beat(p, values, gait=0.0):
    """Pose-specific articulation, with cyclic motion confined to locomotion."""
    return values[p] if p >= 6 else gait


def _limb(s, a, b, radius, color=IVORY):
    spindle(s, a, b, radius, radius * .68, color, 6)


def _eye(s, at, color=AMBER, r=.105):
    egg(s, at, (r, r * .63, r), color, 7)


def tick_twins(p, t):
    s = Scene()
    z = 1.12 + .09*cos(t)
    reach = _beat(p, (.0,)*6 + (.34, -.12, -.23, .10), .05*sin(t))
    recovery = _beat(p, (.0,)*6 + (.0, .12, .04, -.06), .035*cos(t))
    egg(s, (-.04, 0, z), (.78, .57, .47), PLUM)
    egg(s, (.04, 0, z+.06), (.59, .50, .40), IVORY)
    egg(s, (.59+reach, 0, z-.06+recovery), (.38, .36, .29), CELADON)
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
        dash=reach
        front_lift = _beat(p, (.0,)*6 + (.04, -.02, .02, .0), .025*sin(t+side))
        egg(s,(.72+dash,y,z+.15),(.16,.13,.16),SHADOW,8)
        _eye(s,(.80+dash,y-.035,z+.17),MINT,.10)
        _eye(s,(.72+reach,y-side*.20,z+.02),AMBER,.085)
        spindle(s, (.75+reach,y,z-.12), (1.10+reach,y,z-.29), .18,.13,CORAL,7)
        spindle(s, (1.10+reach,y,z-.29), (1.01+reach,y,z-.54+front_lift), .13,.035,IVORY,7)
        for leg in range(3):
            x = -.48 + leg*.39
            swing = _beat(p, (.0,)*6 + (.20, -.12, -.16, .06), .22*sin(t+leg*pi/2+side*pi))
            lift = _beat(p, (.0,)*6 + (.18, -.02, .02, -.04), max(0,.10*sin(t+leg*pi/2)))
            hip=(x,y*.8,z-.17)
            knee=(x-.18+swing,y+side*.30,.56+.04*cos(t+leg)+lift)
            foot=(x+.12-swing,y+side*.49,.12+lift*.38)
            _limb(s,hip,knee,.115,IVORY); _limb(s,knee,foot,.085,CELADON)
    return s


def briar_eel(p, t):
    s=Scene()
    head_drive = _beat(p, (.0,)*6 + (.30, -.12, -.20, .08), 0.0)
    wave = _beat(p, (.0,)*6 + (.0, .20, .12, -.08), .34)
    points=[]
    # Dense overlapping segments read as one continuous tapered, flexing trunk.
    for i in range(13):
        u=i/12
        x=-1.08+u*1.75
        y=.34*sin(t+u*2.3)+wave*sin(t*1.25-u*3.8)*u + head_drive*u
        z=.57+.12*cos(t+u*2.4)+.10*sin(t*1.25-u*3.8)*u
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
    # Broad wedge skull with a recessed dark jaw pocket and paired sickle fins.
    hx,hy,hz=points[-1]
    s.face(((hx-.12,hy-.26,hz+.24),(hx+.18,hy-.29,hz+.48),
            (hx+.56,hy-.20,hz+.39),(hx+.78,hy-.08,hz+.22),
            (hx+.30,hy-.08,hz+.16)),IVORY)
    s.face(((hx-.12,hy+.26,hz+.24),(hx+.18,hy+.29,hz+.48),
            (hx+.56,hy+.20,hz+.39),(hx+.78,hy+.08,hz+.22),
            (hx+.30,hy+.08,hz+.16)),CELADON)
    egg(s,(hx+.43,hy,hz+.18),(.30,.20,.075),SHADOW,8)
    for side in (-1,1):
        spindle(s,(hx+.10,hy+side*.25,hz+.27),(hx+.52,hy+side*.39,hz+.14),.12,.025,PLUM,7)
        spindle(s,(hx+.52,hy+side*.39,hz+.14),(hx+.70,hy+side*.34,hz-.04),.09,.008,CORAL,7)
        _eye(s,(hx+.39,hy+side*.23,hz+.42),AMBER,.10)
        # Paired sickle fins project behind the jaw.
        spindle(s,(hx-.20,hy+side*.22,hz+.18),(hx-.38,hy+side*.48,hz+.52),.13,.018,IVORY,7)
        spindle(s,(hx-.38,hy+side*.48,hz+.52),(hx-.14,hy+side*.51,hz+.37),.085,.01,CORAL,6)
    # Raised dorsal crest sits above the exposed dark segment channels.
    for i in range(2,11,2):
        x,y,z=points[i]
        spindle(s,(x-.08,y,z+.18),(x-.23,y,z+.43),.14,.018,BONE,6)
    for j in range(4):
        _limb(s,(points[j+2][0],points[j+2][1],points[j+2][2]),
              (points[j+2][0]-.12,points[j+2][1]+.38,.12),.085,IVORY)
    return s


def side_sign(i):
    return -1 if i%2 else 1




def blister_pod(p, t):
    surge=_beat(p, (.0,)*6 + (.34, -.20, -.29, .11), .10*sin(t))
    inflate=1.0+_beat(p, (.0,)*6 + (.22, -.10, -.17, .07), .05*sin(t))
    throat=_beat(p, (.0,)*6 + (.25, -.12, -.22, .08), .025*sin(t))
    z=.72+.07*cos(t); s=Scene()
    egg(s,(-.10,0,z),(.77,.67,.47),PLUM)
    egg(s,(.02,0,z+.11),(.65,.57,.40),CORAL)
    # Three large crimson sacs beneath a bright, sculpted amber mantle.
    for x,y,r in ((-.43,-.34,.31),(-.41,.34,.31),(.10,0,.34)):
        egg(s,(x,y,z+.38),(r*inflate,r*.88*inflate,r*.91*inflate),CORAL,9)
        # Raised segmented collar anchors each sac into the body.
        for side in (-1,1):
            spindle(s,(x-.16,y+side*r*.60,z+.29),(x+.12,y+side*r*.61,z+.48),.065,.025,PLUM,6)
            spindle(s,(x-.12,y+side*r*.61,z+.49),(x+.15,y+side*r*.54,z+.57),.05,.018,IVORY,6)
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
        spindle(s,(.57,side*.22,z+.03),(.94+surge,side*.30,z-.18-throat),.15,.10,IVORY,7)
        spindle(s,(.94+surge,side*.30,z-.18-throat),(.83+surge,side*.34,z-.40-throat*.35),.11,.025,CORAL,7)
    egg(s,(.61+surge,0,z+.09),(.30,.34,.27),IVORY)
    egg(s,(.75+surge,0,z+.15),(.22,.23,.13),SHADOW,8)
    spindle(s,(.57+surge,-.17,z+.18),(.84+surge,0,z+.12-throat),.09,.025,BONE,6)
    spindle(s,(.57+surge,.17,z+.18),(.84+surge,0,z+.12-throat),.09,.025,BONE,6)
    spindle(s,(.49,0,z+.10),(.78+surge,0,z+.07-throat),.13,.07,PLUM,7)
    for side in (-1,1): _eye(s,(.78+surge,side*.20,z+.14),AMBER,.09)
    return s


def nurse_moth(p, t):
    flap=_beat(p, (.0,)*6 + (.48, -.26, -.48, .20), .42*sin(t))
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
    thrust=_beat(p, (.0,)*6 + (.42, -.20, -.30, .14), .11*sin(t))
    crouch=_beat(p, (.0,)*6 + (.0, .18, .09, -.04), .06*abs(sin(t)))
    antler_reach=_beat(p, (.0,)*6 + (.20, -.08, -.16, .08), .025*sin(t))
    z=1.07-crouch; s=Scene()
    egg(s,(-.16,0,z),(.83,.48,.43),PLUM)
    egg(s,(-.06,0,z+.08),(.67,.41,.34),IVORY)
    # Split brow plates frame a dark central seam rather than a single log face.
    s.face(((.38,-.30,z+.66),(.78,-.31,z+.82),(.91,-.08,z+.77),(.55,-.08,z+.62)),BONE)
    s.face(((.38,.30,z+.66),(.78,.31,z+.82),(.91,.08,z+.77),(.55,.08,z+.62)),BONE)
    # Ribbed shoulder and hip cladding adds a segmented flank silhouette.
    for side in (-1,1):
        for x in (-.58,-.26,.06):
            spindle(s,(x,side*.35,z+.10),(x+.10,side*.47,z+.34),.075,.028,CELADON,6)
            spindle(s,(x+.10,side*.47,z+.34),(x+.25,side*.35,z+.19),.06,.02,PLUM,6)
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
    s.face(((.53+thrust+antler_reach,-.30,z+.83),(1.00+thrust+antler_reach,-.27,z+.89),
            (1.05+thrust+antler_reach,0,z+.79),(.53+thrust+antler_reach,0,z+.91)),BONE)
    s.face(((.53+thrust+antler_reach,0,z+.91),(1.05+thrust+antler_reach,0,z+.79),
            (1.00+thrust+antler_reach,.27,z+.89),(.53+thrust+antler_reach,.30,z+.83)),BONE)
    for side in (-1,1):
        _eye(s,(.86+thrust+antler_reach,side*.27,z+.70),AMBER,.105)
        root=(.70+thrust+antler_reach,side*.19,z+.89)
        fork=(.93+thrust+antler_reach,side*.46,z+1.18)
        outer=(1.12+thrust+antler_reach,side*.74,z+1.48)
        _limb(s,root,fork,.116,BONE)
        _limb(s,fork,outer,.086,BONE)
        _limb(s,fork,(.71+thrust+antler_reach,side*.72,z+1.39),.075,BONE)
        spindle(s,outer,(1.29+thrust+antler_reach,side*.80,z+1.55),.059,.008,CORAL,7)
        _limb(s,(1.01+thrust+antler_reach,side*.55,z+1.27),(.98+thrust+antler_reach,side*.53,z+1.60),.065,BONE)
    for side in (-1,1):
        for front in (True,False):
            x=.42 if front else -.65
            if p==6 and front and side<0:
                knee=(x+.05,side*.42,.29); hoof=(x+.52+thrust,side*.50,.10)
            elif p==7 and front:
                knee=(x-.18,side*.40,.27); hoof=(x-.36,side*.49,.10)
            elif p==8:
                knee=(x+(.12 if front else -.22),side*.40,.35 if front else .48)
                hoof=(x+(.30 if front else -.18)+thrust,side*.49,.10)
            elif p==9:
                knee=(x+(.08 if front else -.13),side*.40,.49)
                hoof=(x+(.06 if front else -.04)+thrust*.25,side*.49,.10)
            else:
                phase=t+(0 if front else pi)+side*pi/2
                stride=.29*sin(phase)+thrust*(1 if front else -.30)
                knee=(x+(.17 if front else -.19),side*.40,.53+.08*sin(phase))
                hoof=(x+stride,side*.49,.10)
            hip=(x,side*.29,z-.12)
            hock=(knee[0]-.15 if front else knee[0]+.16,side*.48,.25)
            _limb(s,hip,knee,.16,PLUM)
            _limb(s,knee,hock,.12,IVORY)
            spindle(s,hock,(hoof[0]+.04,hoof[1],.11),.105,.055,CORAL,6)
            for toe in (-1,1):
                egg(s,(hoof[0]+.13,hoof[1]+toe*.065,.10),(.13,.065,.075),BONE,6)
    return s


BUILDERS=(tick_twins,briar_eel,blister_pod,nurse_moth,rift_stag)

def models(kind):
    """Return ten independent actual-pose Scenes for faction kind 0..4."""
    if not 0 <= kind < len(BUILDERS):
        raise ValueError(f"unknown Choir Fleet kind: {kind}")
    builder=BUILDERS[kind]
    return [builder(p,t) for p,t in enumerate(PHASES)]
