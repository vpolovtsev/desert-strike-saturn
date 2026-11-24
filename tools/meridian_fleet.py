"""Five original Meridian expedition-fleet chassis, modeled in field space (+X forward)."""
from math import cos, sin, pi

from meridian_art import Scene, ARMOR, PALE, DARK, BLACK, TEAL, GLASS, ORANGE, GLOW

# Distinct secondary armor hues survive the Saturn 15-bit palette reduction.
IVORY = (226, 224, 202)
BLUE = (64, 130, 174)
OCHRE = (190, 119, 48)
MINT = (95, 196, 171)
TAU = 2 * pi
GAIT=(0,.80,1.74,2.68,3.74,4.96,.42,-.26)


def ellipsoid(s, center, radii, color, sides=8):
    x, y, z = center
    a, b, c = radii
    rings = []
    for lat in (-pi / 4, 0, pi / 4):
        rings.append([(x + a*cos(lat)*cos(TAU*k/sides),
                       y + b*cos(lat)*sin(TAU*k/sides), z + c*sin(lat))
                      for k in range(sides)])
    s.face(rings[0][::-1], color)
    for r in range(2):
        for k in range(sides):
            s.face((rings[r][k], rings[r][(k+1)%sides],
                    rings[r+1][(k+1)%sides], rings[r+1][k]), color)
    s.face(rings[-1], color)


def swept_wing(s, root, tip, color):
    # Broad tapered, swept planform with a shallow raised center ridge.
    x, y, z = root
    tx, ty, tz = tip
    s.face(((x-.72,y,z), (x+.58,y,z+.06), (tx+.16,ty,tz), (tx-.58,ty,tz-.04)), color)
    s.face(((x-.72,y,z), (x-.58,ty,tz-.04), (tx-.58,ty,tz-.04)), ARMOR)


def kite(p):
    s=Scene(); phase=GAIT[p]
    swept_wing(s,(-.10,0,1.30),(-1.48,.96,1.22),IVORY)
    swept_wing(s,(-.10,0,1.30),(-1.48,-.96,1.22),IVORY)
    ellipsoid(s,(-.05,0,1.34),(.80,.28,.20),PALE)
    ellipsoid(s,(.48,0,1.48),(.47,.30,.13),(48,207,225))
    ellipsoid(s,(.55,-.08,1.55),(.25,.16,.055),GLOW)
    for y in (-.62,.62):
        # Split tail fins and paired aft nacelles with long, readable exhausts.
        s.face(((-1.16,y*.72,1.27),(-.68,y*.72,1.26),(-1.06,y*1.34,1.63),(-1.40,y*1.24,1.60)),BLUE)
        s.beam((-.84,y,1.22),(-1.26,y,1.22),.19,DARK,10)
        s.beam((-1.17,y,1.22),(-1.48,y,1.22),.105,GLOW,emissive=True)
        s.beam((.18,y,1.28),(.78,y,1.28),.09,ORANGE)
    # Bank the complete airframe, not just a feather or tip.
    bank=(.20*sin(phase) if p in (1,2,3,4,5) else .30 if p==6 else -.16 if p==7 else 0)
    rotated_faces=[]
    for vertices, color, emissive in s.faces:
        cz=1.30
        rotated=vertices.copy()
        rotated[:,1]=vertices[:,1]*cos(bank)-(vertices[:,2]-cz)*sin(bank)
        rotated[:,2]=cz+vertices[:,1]*sin(bank)+(vertices[:,2]-cz)*cos(bank)
        rotated[:,0]+= .22 if p==6 else -.10 if p==7 else 0
        rotated_faces.append((rotated,color,emissive))
    s.faces=rotated_faces
    return s


def anchor(p):
    s=Scene(); phase=GAIT[p]
    s.box((-.10,0,1.46),(1.46,1.04,.55),DARK)
    # Faceted shoulder armor, raised orange hood and forward glass eye.
    s.face(((-.92,-.50,1.56),(.54,-.50,1.56),(.74,-.30,1.88),(.36,-.36,2.05),(-.76,-.42,1.99)),ARMOR)
    s.face(((-.92,.50,1.56),(.54,.50,1.56),(.74,.30,1.88),(.36,.36,2.05),(-.76,.42,1.99)),PALE)
    s.box((.51,-.12,1.92),(.42,.64,.30),ORANGE)
    s.box((.77,-.16,1.90),(.12,.38,.19),GLASS)
    s.box((.46,.30,1.91),(.44,.16,.19),DARK)
    s.box((.53,.39,1.93),(.24,.04,.075),GLOW)
    for x in (-.52,-.30,-.08):
        s.box((x,.45,1.90),(.09,.13,.16),PALE)
    # Asymmetric survey boom and chunky camera-facing +Y manipulator.
    s.beam((-.58,.40,1.93),(-.48,.84,2.30),.17,ORANGE)
    s.beam((-.48,.84,2.30),(-.16,.88,2.40),.12,PALE)
    s.beam((-.28,.58,1.58),(.24,1.03,1.40),.22,TEAL)
    s.beam((.24,1.03,1.40),(.52,1.08,1.11),.18,ARMOR)
    s.beam((.52,1.08,1.11),(.72,1.02,.94),.16,ORANGE)
    for side,y in enumerate((-.50,.50)):
        stride=.30*sin(phase+(side*pi)) if p in (1,2,3,4,5) else .34 if p==6 and side==0 else -.22 if p==7 and side==1 else 0
        lift=max(0,.15*sin(phase+(side*pi))) if p in (1,2,3,4,5) else .16 if p==6 and side==0 else 0
        knee=(-.20+stride,y*1.30,.72+lift); foot=(.02+stride*1.3,y*1.55,.16+lift)
        s.beam((-.24,y,1.35),knee,.23,ARMOR)
        s.beam(knee,foot,.18,DARK)
        # Broad greaves on the visible front-facing surfaces.
        s.box((knee[0]+.16,knee[1]+(.12 if y>0 else -.12),knee[2]-.14),(.44,.20,.42),OCHRE)
        s.box(foot,(.78,.54,.19),BLACK)
        s.box((foot[0]+.12,foot[1]+(.28 if y>0 else -.28),foot[2]+.06),(.38,.10,.08),PALE)
    return s


def horizon(p):
    s=Scene(); phase=GAIT[p]
    for y in (-.70,.70):
        s.box((-.08,y,.37),(2.40,.48,.43),BLACK)
        # Open wheel wells between separate rollers leave deep dark cutouts.
        for i in range(6):
            x=-.96+i*.35; a=phase+i
            side=1 if y>0 else -1
            s.beam((x,y+side*.22,.37),(x,y+side*.28,.37),.172,(113,140,143),10)
            s.beam((x,y+side*.28,.37),(x,y+side*.30,.37),.094,DARK,8)
            s.box((x+.065*cos(a),y+side*.31,.37+.065*sin(a)),(.05,.035,.05),PALE)
        s.box((-.08,y,.64),(2.40,.46,.09),ARMOR)
        for x in (-1.10,-.82,.69,.96):
            s.box((x,y,.70),(.12,.45,.045),OCHRE)
    s.face(((-.92,-.47,.63),(.60,-.47,.62),(.40,-.23,1.02),(-.72,-.23,1.04)),BLUE)
    s.face(((-.92,.47,.63),(.60,.47,.62),(.40,.23,1.02),(-.72,.23,1.04)),ARMOR)
    s.box((-.28,0,.94),(.86,.64,.38),TEAL)
    s.box((-.08,0,.63),(2.10,.99,.24),DARK)
    for side in (-1,1):
        s.box((-.77,.67*side,.716),(.37,.31,.07),BLUE)
        for i in range(3): s.box((-.90+i*.12,.67*side,.758),(.05,.23,.025),PALE)
        s.box((.91,.71*side,.726),(.28,.22,.12),DARK)
        s.box((1.06,.71*side,.74),(.04,.16,.065),GLOW)
    sweep=.32*sin(phase) if p in (1,2,3,4,5) else .46 if p==6 else -.26 if p==7 else 0
    s.beam((-.55,0,1.17),(.72+sweep,0,1.17),.12,ORANGE)
    s.beam((-.48+sweep,0,1.38),(2.20+sweep,0,1.38),.135,DARK,10)
    for x in (-.32,.18,.68,1.18,1.68):
        s.beam((x+sweep,0,1.38),(x+.16+sweep,0,1.38),.205,PALE,10)
    s.beam((2.06+sweep,0,1.38),(2.36+sweep,0,1.38),.20,TEAL,10)
    s.beam((2.35+sweep,0,1.38),(2.39+sweep,0,1.38),.122,BLACK,10)
    s.beam((2.38+sweep,0,1.38),(2.40+sweep,0,1.38),.065,GLOW,8)
    return s


def duct(s, center, radius, tube, phase):
    x,y,z=center; n=12; sides=5
    for k in range(n):
        a=TAU*k/n; b=TAU*(k+1)/n
        for j in range(sides):
            v0=TAU*j/sides; v1=TAU*(j+1)/sides
            def pt(t,v):
                r=radius+tube*cos(v)
                return (x+r*cos(t),y+r*sin(t),z+tube*sin(v))
            s.face((pt(a,v0),pt(b,v0),pt(b,v1),pt(a,v1)),DARK if j%2 else ARMOR)
    # Two visibly broad rotor vanes revolve within the open duct.
    for i in range(2):
        a=phase+i*pi
        s.face(((x,y,z),(x+radius*.90*cos(a),y+radius*.90*sin(a),z),
                (x+radius*.42*cos(a+.34),y+radius*.42*sin(a+.34),z+.04)),TEAL)
    s.beam((x-radius*.13,y,z),(x+radius*.13,y,z),.09,ORANGE)


def patchwing(p):
    s=Scene(); phase=GAIT[p]
    ellipsoid(s,(-.12,0,1.12),(.86,.31,.25),MINT)
    rotor=phase*1.5 if p in (1,2,3,4,5) else .9 if p==6 else -.5 if p==7 else 0
    for y in (-.94,.94): duct(s,(-.10,y,1.22),.57,.13,rotor+(pi if y>0 else 0))
    s.box((.37,0,1.34),(1.18,.42,.22),TEAL)
    s.box((.82,0,1.47),(.40,.32,.12),PALE)
    s.box((.92,0,1.54),(.23,.24,.07),GLASS)
    # Big ivory rescue cross, visible on top and camera-facing spine.
    s.box((-.28,0,1.48),(.56,.30,.07),IVORY)
    s.box((-.28,0,1.49),(.18,.56,.075),IVORY)
    s.box((-.36,.22,1.34),(.16,.12,.34),IVORY)
    # Powered winch and articulated pickup hook.
    s.beam((-.58,.28,1.26),(-.58,.28,.74),.09,ORANGE)
    s.beam((-.58,.28,.74),(-.34,.42,.60),.07,TEAL)
    s.beam((-.34,.42,.60),(-.12,.42,.68),.055,PALE)
    bend=.12*sin(phase) if p in (1,2,3,4,5) else .24 if p==6 else -.14 if p==7 else 0
    s.beam((.20,-.28,1.01),(.44+bend,-.43,.68),.09,TEAL)
    s.beam((.44+bend,-.43,.68),(.63+bend,-.43,.56),.065,ORANGE)
    return s


def ram(p):
    s=Scene(); phase=GAIT[p]
    for y in (-.72,.72):
        s.box((-.10,y,.36),(2.52,.48,.43),BLACK)
        for i in range(7):
            a=phase+i*TAU/7 if p in (1,2,3,4,5) else (pi/2 if p==6 else -pi/3 if p==7 else 0)
            x=-.94+i*.31 + .07*cos(a)
            s.box((x,y*1.34,.36+.07*sin(a)),(.22,.07,.29),DARK)
        # Angled faceted ceramic track covers.
        s.face(((-1.12,y-.18,.63),(.58,y-.18,.63),(.40,y-.18,.91),(-.88,y-.18,.90)),PALE)
        s.face(((-1.12,y+.18,.63),(.58,y+.18,.63),(.40,y+.18,.91),(-.88,y+.18,.90)),ARMOR)
        side=1 if y>0 else -1
        for j in range(5):
            x=-1.04+j*.45
            s.beam((x,y+side*.25,.33),(x,y+side*.30,.33),.175,(107,128,124),10)
            s.beam((x,y+side*.30,.33),(x,y+side*.32,.33),.088,DARK,8)
        s.box((-.18,y,.655),(2.08,.44,.08),ARMOR)
        s.face(((-.88,y-.18,.90),(.40,y-.18,.91),(.40,y+.18,.91),(-.88,y+.18,.90)),PALE)
        for x in (-.65,-.46,-.27):
            s.box((x,y,.924),(.08,.29,.04),DARK)
    s.box((-.18,0,.94),(1.42,.88,.38),DARK)
    s.face(((-1.12,-.55,1.02),(.64,-.55,.98),(.46,-.38,1.35),(-.83,-.38,1.38)),OCHRE)
    s.face(((-1.12,.55,1.02),(.64,.55,.98),(.46,.38,1.35),(-.83,.38,1.38)),(210,145,66))
    s.face(((-.83,-.38,1.38),(.46,-.38,1.35),(.46,.38,1.35),(-.83,.38,1.38)),ARMOR)
    s.box((-.59,-.06,1.47),(.40,.54,.18),DARK)
    s.box((-.57,-.05,1.57),(.32,.44,.07),IVORY)
    s.box((-.36,-.05,1.48),(.07,.36,.08),GLOW)
    # Split upright dozer blade, beveled cutting edges and pale teeth.
    for side in (-1,1):
        blade=((1.39,.05*side,.55),(1.11,.91*side,.55),(1.19,.88*side,1.27),(1.42,.05*side,1.42))
        back=tuple((x-.14,y,z+.01) for x,y,z in blade)
        s.face(blade,OCHRE);s.face(back,ARMOR)
        for j in range(4):
            k=(j+1)%4;s.face((blade[j],blade[k],back[k],back[j]),IVORY if j==2 else DARK)
        for i in (0,1):
            y=.24+i*.36
            s.face(((1.40-.30*y,(y-.10)*side,.65),(1.40-.30*y,y*side,.65),
                    (1.45-.30*y,(y+.18)*side,1.19),(1.45-.30*y,(y+.07)*side,1.20)),BLACK)
    for y in (-.43,-.14,.14,.43): s.box((1.23,y,.67),(.26,.17,.18),PALE)
    recoil=.45 if p==6 else -.28 if p==7 else .08*sin(phase) if p in (1,2,3,4,5) else 0
    s.beam((-.34-recoil,0,1.52),(.65-recoil,0,1.52),.13,DARK)
    s.beam((.23-recoil,0,1.52),(.72-recoil,0,1.52),.085,TEAL)
    s.beam((.31-recoil,0,1.16),(.31,0,.94),.085,ARMOR)
    return s




_BUILDERS = (kite, anchor, horizon, patchwing, ram)


def models(kind):
    """Return the eight stable idle/locomotion/action/recovery field-space poses."""
    if not 0 <= kind < len(_BUILDERS):
        raise ValueError("Meridian fleet kind must be 0..4")
    return [_BUILDERS[kind](pose) for pose in range(8)]
