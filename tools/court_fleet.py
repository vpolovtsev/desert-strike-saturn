"""Five animated Aurelian Court forms, modeled in field space (+X forward)."""
from math import sin, cos, pi

from meridian_art import Scene
from mesh_detail import egg, spindle, hoop

IVORY = (239, 229, 207)
GOLD = (218, 172, 79)
SHADE = (79, 57, 87)
VIOLET = (112, 72, 144)
PLUM = (39, 24, 54)
MINT = (72, 221, 199)
PALEGOLD = (246, 211, 132)
PHASES = (0.0, .72, 1.55, 2.42, 3.30, 4.18, 5.12, 5.86, 6.38, 6.72)


def _guard(p, t):
    s=Scene(); bob=.035*sin(t*2); brace={6:.30,7:-.22,8:-.26,9:-.08}.get(p,.05*sin(t))
    egg(s,(-.08,0,1.12+bob),(.43,.40,.63),SHADE)
    spindle(s,(-.22,0,1.52+bob),(.08,0,1.88+bob),.34,.22,IVORY,6)
    s.beam((.20,0,1.64+bob),(.44,0,1.62+bob),.035,PLUM)
    # Gilded visor socket crowns the mask above its dark plum lens.
    hoop(s,(-.04,-.265,1.73+bob),((1,0,0),(0,0,1)),.19,.055,GOLD,0,10)
    egg(s,(-.01,-.30,1.73+bob),(.16,.035,.09),PLUM)
    spindle(s,(.04,-.34,1.73+bob),(.18,-.36,1.73+bob),.035,.003,PALEGOLD,6)
    spindle(s,(-.08,0,1.32+bob),(.32,0,1.53+bob),.10,.06,GOLD)
    for y in (-.40,.40):
        spindle(s,(-.10,y,1.48+bob),(.10,y*1.18,1.18+bob),.22,.14,IVORY,6)
        stride=.20*sin(t*2+y*3) if 1<=p<=5 else .035*sin(t+y)
        s.beam((-.12,y,.88+bob),(-.18+stride,y,.20),.14,SHADE)
        s.beam((-.18+stride,y,.20),(.08+stride*.45,y,.10),.11,GOLD)
    hoop(s,(-.31,0,2.00+bob),((0,1,0),(0,0,1)),.45,.055,GOLD,t*.06,16)
    shield=[(.06+brace*.35,.40,1.45+bob),(.72+brace,.40,1.55+bob),(.77+brace,.40,.94+bob),(.40+brace*.6,.40,.68+bob),(.04+brace*.2,.40,.98+bob)]
    s.face(shield,IVORY)
    for a,b in (((.06+brace*.35,.40,1.45+bob),(.77+brace,.40,.94+bob)),((.72+brace,.40,1.55+bob),(.04+brace*.2,.40,.98+bob))):
        s.beam(a,b,.025,GOLD,5)
    egg(s,(.40+brace*.5,.425,1.12+bob),(.13,.035,.13),VIOLET)
    # Pointed boss sits proud of the shield; layered faulds read below the torso.
    spindle(s,(.40,.40,1.42+bob),(.49,.40,1.08+bob),.12,.005,GOLD,7)
    egg(s,(.39,.42,1.34+bob),(.14,.045,.18),PALEGOLD)
    for side in (-1,1):
        s.face([(-.25,side*.30,1.03+bob),(.16,side*.32,1.02+bob),(.25,side*.34,.68+bob),(-.20,side*.34,.70+bob)],IVORY)
        s.beam((-.20,side*.35,.70+bob),(.20,side*.35,.69+bob),.035,GOLD,5)
    s.beam((.36,-.38,1.40+bob),(.66+brace,-.42,.69+bob),.09,PLUM)
    spindle(s,(.64+brace,-.42,.71+bob),(1.02+brace,-.42,.58+bob),.10,.004,PALEGOLD)
    return s


def _harp(p,t):
    s=Scene(); lift=.88+.055*sin(t*2); flare={6:.32,7:-.18,8:-.34,9:-.12}.get(p,.06*sin(t))
    def at(l,h,a=0):
        return (.68*l+.73*a,-.73*l+.68*a,lift+h)
    egg(s,at(0,.04),(.38,.32,.31),IVORY)
    spindle(s,at(0,-.64),at(0,-.08),.09,.25,GOLD,8)
    for k in range(3):
        hoop(s,at(0,-.60+k*.11),((1,0,0),(0,1,0)),.32-k*.034,.043,PALEGOLD,0,12)
    for side in (-1,1):
        tip=1.14+flare
        outline=[at(side*l,h) for l,h in ((.14,.03),(.58,.26),(.78,.67),(.74+flare,tip),(.60+flare,tip+.14))]
        for j,(a,b) in enumerate(zip(outline,outline[1:])):
            spindle(s,a,b,.14-j*.018,.125-j*.018,IVORY if j==0 else GOLD,8)
        egg(s,outline[-1],(.14,.12,.16),VIOLET)
    spindle(s,at(-.66-flare,1.12),at(.66+flare,1.26),.09,.07,IVORY,8)
    # Layered chisel-like emitters frame a deep open central void.
    for side in (-1,1):
        spindle(s,at(side*.34,.18),at(side*.68,.65),.19,.14,IVORY,7)
        spindle(s,at(side*.68,.65),at(side*.80,1.02+flare),.14,.07,PALEGOLD,7)
    for i,l in enumerate((-.46,-.16,.16,.46)):
        hi=at(l*(1+flare),1.19+l*.10)
        lo=at(l*.78,.15+abs(l)*.25)
        mid=at(l+.08*sin(t*2+i)*(.7 if p<6 else 1.4),.69,.03)
        s.beam(lo,mid,.025,PALEGOLD,6,True); s.beam(mid,hi,.025,MINT,6,True)
    egg(s,at(0,.13,.22),(.19,.15,.22),VIOLET)
    # Deep central iris is the resonator; thick curved emitters frame its void.
    egg(s,at(.02,.22,.04),(.24,.19,.29),PLUM)
    hoop(s,at(.02,.22,.20),((1,0,0),(0,0,1)),.19,.05,GOLD,0,12)
    egg(s,at(.02,.22,.20),(.10,.075,.13),SHADE)
    return s


def _lance(p,t):
    s=Scene(); bob=.03*sin(t*2); thrust={6:.76,7:-.38,8:-.62,9:-.20}.get(p,.13*sin(t))
    egg(s,(-.12,0,.91+bob),(.69,.45,.42),PLUM)
    egg(s,(.42,0,1.13+bob),(.37,.34,.34),SHADE)
    spindle(s,(.35,0,1.30+bob),(.72,0,1.48+bob),.27,.08,IVORY,6)
    # Sculpted prow, articulated hocks, plated haunches and broad feet.
    egg(s,(.64,0,1.20+bob),(.34,.37,.29),IVORY)
    for x in (-.48,.35):
        for y in (-.30,.30):
            stride=.19*sin(t*2+(x+y)*3) if 1<=p<=5 else .025*sin(t+x+y)
            knee=(x+stride*.55,y,.48+bob)
            ankle=(x+stride,y,.22)
            egg(s,(x,y,.72+bob),(.20,.19,.22),SHADE)
            spindle(s,(x,y,.76+bob),knee,.15,.095,PLUM,6)
            egg(s,knee,(.12,.12,.13),GOLD)
            spindle(s,knee,ankle,.12,.075,IVORY,6)
            egg(s,(ankle[0]+.08,y,.12),(.22,.15,.09),PALEGOLD)
    spindle(s,(.60,0,1.30+bob),(.98,0,1.38+bob),.18,.008,GOLD,6)
    egg(s,(-.06,0,1.43+bob),(.29,.29,.34),IVORY)
    hoop(s,(-.34,0,1.68+bob),((0,1,0),(0,0,1)),.27,.04,GOLD,t*.07,12)
    for side in (-1,1):
        spindle(s,(.51,side*.25,1.23+bob),(.77,side*.25,1.28+bob),.105,.045,MINT,7)
        s.face(((-.68,side*.32,1.12+bob),(-.18,side*.48,1.26+bob),
                (.12,side*.43,1.03+bob),(-.33,side*.54,.87+bob)),IVORY)
        spindle(s,(-.72,side*.32,1.08+bob),(-.31,side*.54,.87+bob),.050,.033,GOLD,6)
    s.beam((.06,0,1.50+bob),(1.62+thrust,0,1.60+bob),.075,PALEGOLD,7)
    spindle(s,(1.55+thrust,0,1.60+bob),(1.94+thrust,0,1.63+bob),.14,.002,IVORY,6)
    for y in (-.34,.34):
        s.face([(-.62,y,.96),(-.18,y,.78),(-.32,y,.38),(-.78,y,.52)],(111,48,75))
    return s


def _warden(p,t):
    s=Scene(); z=1.22+.06*sin(t*1.8); swing={6:.34,7:-.22,8:-.34,9:-.12}.get(p,.11*sin(t*1.5))
    egg(s,(-.08,0,z+.32),(.55,.49,.45),PLUM)
    # Open bell sail: broad enamel panels leave unmistakable plum voids between ribs.
    for side in (-1,1):
        sail=swing*.55
        s.face([(-.12,side*.12,z+.98),(.38+sail,side*.28,z+.91),(.52+sail,side*.34,z+.52),(-.10,side*.18,z+.63)],IVORY)
    def rib(r,h):
        return (-.12+r*cos(a)+sail*(h-.45),r*sin(a),z+h)
    for i in range(4):
        a=-.72+i*.48
        spindle(s,rib(.08,1.06),rib(.42,.80),.055,.055,GOLD,7)
    spindle(s,(-.12,0,z+1.00),(-.12,0,z+1.20),.12,.035,VIOLET,8)
    for side in (-1,1):
        for x in (-.48,.35):
            y=side*.30
            stride=.17*sin(t*2+x*3+side) if 1<=p<=5 else .025*sin(t+x)
            s.beam((x,y,z+.08),(x+stride,y,z-.55),.12,PLUM)
            s.beam((x+stride,y,z-.55),(x+.14+stride,y,z-.67),.09,GOLD)
    spindle(s,(-.10,0,z+.49),(-.10,0,z+.12),.37,.62,GOLD,10)
    hoop(s,(-.10,0,z+.10),((1,0,0),(0,1,0)),.60,.07,PALEGOLD,0,14)
    egg(s,(.20,.44,z+.38),(.29,.12,.31),MINT)
    hoop(s,(.20,.51,z+.38),((1,0,0),(0,0,1)),.27,.035,GOLD,0,12)
    for side in (-1,1):
        x=.62+side*.18+swing; y=-.58
        hoop(s,(x,y,z+.56),((0,1,0),(0,0,1)),.23,.04,GOLD,t*.5+side,10)
        spindle(s,(x,y,z+.38),(x,y,z+.69),.13,.05,PALEGOLD,6)
        egg(s,(x,y,z+.32),(.15,.15,.10),GOLD)
    # Hanging bell cheeks add broad enamel mass while leaving the sail open.
    for side in (-1,1):
        s.face([(-.50,side*.30,z+.55),(-.12,side*.34,z+.52),(.02,side*.32,z+.02),(-.40,side*.30,z-.10)],IVORY)
        spindle(s,(-.42,side*.33,z+.54),(-.36,side*.35,z-.08),.07,.04,GOLD,6)
    return s


def _fang(p,t):
    s=Scene(); z=.78+.035*sin(t*2); openjaw={6:.40,7:.10,8:.025,9:.18}.get(p,.08+.10*(1+sin(t*2.2)))
    egg(s,(-.14,0,z),(.76,.39,.32),PLUM)
    egg(s,(.42,0,z+.10),(.34,.33,.25),SHADE)
    egg(s,(-.34,0,z+.04),(.39,.43,.34),IVORY)
    egg(s,(.24,0,z+.02),(.38,.42,.31),SHADE)
    spindle(s,(-.18,0,z+.18),(.30,0,z+.30),.22,.10,PALEGOLD,6)
    for side in (-1,1):
        s.face([(-.56,side*.30,z+.04),(-.12,side*.34,z+.08),(.08,side*.33,z-.25),(-.48,side*.32,z-.28)],IVORY)
    for x in (-.43,.18):
        for y in (-.29,.29):
            stride=.18*sin(t*2.3+y*4+x) if 1<=p<=5 else (.20 if p==6 else -.14 if p==7 else -.07 if p==8 else -.03 if p==9 else 0)
            knee=(x+.06+stride*.55,y,.39); ankle=(x+stride,y,.14)
            egg(s,(x,y,.57),(.18,.17,.17),GOLD)
            spindle(s,(x,y,.57),knee,.12,.085,PLUM,6)
            egg(s,knee,(.11,.11,.12),PALEGOLD)
            spindle(s,knee,ankle,.10,.065,SHADE,6)
            egg(s,(ankle[0]+.12,y,.09),(.23,.15,.085),IVORY)
    for y in (-.29,.29):
        spindle(s,(-.36,y,z+.27),(.20,y*1.12,z+.35),.16,.11,IVORY,6)
        egg(s,(-.02,y,z+.37),(.28,.20,.17),SHADE)
        hinge=.46
        spindle(s,(hinge,y,z+.25),(1.00,y*.68,z+.31+openjaw),.17,.008,PALEGOLD,6)
        spindle(s,(hinge,y,z+.18),(.92,y*.65,z+.02-openjaw*.65),.13,.006,IVORY,6)
        s.beam((hinge,y,z+.24),(hinge+.05,y,z+.20),.045,GOLD,6)
    s.beam((-.68,0,z+.13),(-1.02,-.06,z+.35),.09,VIOLET)
    s.beam((-1.02,-.06,z+.35),(-1.17,.02,z+.62+.08*sin(t*2)),.06,GOLD)
    return s


FORMS=(_guard,_harp,_lance,_warden,_fang)


def models(kind):
    """Return ten animated Scene instances for Court kind 0..4."""
    if kind<0 or kind>=len(FORMS):
        raise ValueError("Court kind must be 0..4")
    form=FORMS[kind]
    return [form(p,t) for p,t in enumerate(PHASES)]
