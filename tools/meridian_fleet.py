"""Five original Meridian expedition-fleet chassis, modeled in field space (+X forward)."""
from math import cos, sin, pi

from meridian_art import Scene, ARMOR, PALE, DARK, BLACK, TEAL, GLASS, ORANGE, GLOW

# Distinct secondary armor hues survive the Saturn 15-bit palette reduction.
IVORY = (226, 224, 202)
BLUE = (64, 130, 174)
OCHRE = (190, 119, 48)
MINT = (95, 196, 171)
TAU = 2 * pi
GAIT=(0, .38, .38+TAU/5, .38+2*TAU/5, .38+3*TAU/5, .38+4*TAU/5, .55,-.7,.9,-.25)


def stroke(p, stride, strike, recoil, brace, settle):
    if 1<=p<=5: return stride*sin(GAIT[p])
    return (strike,recoil,brace,settle)[p-6] if p>=6 else 0


def pitch(s, start, pivot, angle):
    """Move a complete bolted assembly about its transverse trunnion."""
    cx,cz=pivot; c,sn=cos(angle),sin(angle)
    for v,_,_ in s.faces[start:]:
        x=v[:,0]-cx; z=v[:,2]-cz
        v[:,0]=cx+x*c-z*sn; v[:,2]=cz+x*sn+z*c


def fairing(s,stations,paint,roof):
    """Closed longitudinal shell with a broad top, chamfered shoulders and chin."""
    hoops=[]
    for x,w,lo,hi in stations:
        d=hi-lo
        hoops.append([(x,-w*.70,hi),(x,w*.70,hi),(x,w,hi-.26*d),
                      (x,w,lo+.22*d),(x,w*.59,lo),(x,-w*.59,lo),
                      (x,-w,lo+.22*d),(x,-w,hi-.26*d)])
    colors=(roof,PALE,paint,DARK,BLACK,DARK,paint,ARMOR)
    for a,b in zip(hoops,hoops[1:]):
        for j,color in enumerate(colors):
            k=(j+1)%8;s.face((a[j],a[k],b[k],b[j]),color)
    s.face(hoops[0],DARK);s.face(hoops[-1][::-1],paint)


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
    sweep=stroke(p,.20,-.42,.28,.36,-.12)
    for sign in (-1,1):
        tip=(-1.26-sweep,sign*(1.16-.42*sweep),1.18+.22*sweep)
        swept_wing(s,(-.10,0,1.30),tip,IVORY)
        # Split forward chine and the long negative slot of the outer panel.
        s.face(((.55,sign*.15,1.35),(.90,sign*.29,1.33),
                (-.60-sweep,sign*.95,1.23),(-.99-sweep,sign*1.05,1.22)),BLUE)
        s.face(((-.52,sign*.15,1.35),(-.12,sign*.18,1.36),
                (tip[0]-.12,tip[1],tip[2]),(tip[0]-.43,tip[1],tip[2])),TEAL)
    fairing(s,[(-1.13,.16,1.16,1.38),(-.29,.32,1.15,1.58),(.52,.23,1.22,1.55),
               (1.10,.055,1.30,1.35)],BLUE,IVORY)
    ellipsoid(s,(.27,0,1.52),(.46,.22,.17),GLASS)
    s.face(((.10,.18,1.62),(.37,.20,1.63),(.61,.10,1.59),(.38,.09,1.66)),GLOW)
    for y in (-.62,.62):
        # Split tail fins and paired aft nacelles with long, readable exhausts.
        s.face(((-1.16,y*.72,1.27),(-.68,y*.72,1.26),(-1.06,y*1.34,1.63),(-1.40,y*1.24,1.60)),BLUE)
        g=stroke(p,.11,-.30,.19,.28,-.08)
        s.beam((-.76,y,1.24),(-1.28,y,1.21+g),.185,DARK,8)
        s.beam((-1.21,y,1.22+g),(-1.57-.16*(p==6),y,1.17+g),.105,GLOW,emissive=True)
        s.beam((.08,y,1.28),(.84+.50*sweep,y,1.28),.10,ORANGE)
    # Bank the complete airframe, not just a feather or tip.
    bank=stroke(p,.35,.32,-.22,-.39,.11)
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
    # Sloping pressure cabin, recessed instrument brow and radiator behind
    # the pilot, instead of a roofless pair of shoulder polygons.
    fairing(s,[(-.92,.35,1.22,1.70),(-.50,.57,1.15,1.94),
               (.32,.52,1.23,1.96),(.80,.31,1.37,1.68)],TEAL,IVORY)
    fairing(s,[(-.39,.25,1.89,2.09),(.03,.36,1.90,2.28),
               (.59,.27,1.72,2.08),(.82,.18,1.68,1.87)],OCHRE,PALE)
    s.face(((.10,.38,2.17),(.51,.30,2.01),(.75,.22,1.86),(.31,.34,1.96)),GLASS)
    s.face(((.50,-.26,2.08),(.50,.26,2.08),(.75,.20,1.91),(.75,-.20,1.91)),GLASS)
    s.beam((.73,-.18,1.89),(.73,.18,1.89),.05,GLOW,6,True)
    for x in (-.77,-.60,-.43): s.box((x,-.26,1.94),(.08,.32,.14),DARK)
    # Asymmetric survey boom and chunky camera-facing +Y manipulator.
    drive=stroke(p,.19,.62,-.31,-.46,-.09)
    s.beam((-.58,.40,1.93),(-.58,.75,2.37),.16,ORANGE)
    s.box((-.39,.76,2.40),(.47,.24,.22),PALE)
    socket=(-.30,.57,1.60); elbow=(.09+drive*.50,1.01,1.39+drive*.4)
    wrist=(.55+drive,1.02,1.15+drive*.74)
    s.beam(socket,elbow,.22,TEAL);s.beam(elbow,wrist,.18,ARMOR)
    s.beam((-.29,.72,1.87),elbow,.085,ORANGE)
    s.box(wrist,(.49,.39,.28),DARK)
    s.box((wrist[0]+.20,wrist[1],wrist[2]+.03),(.22,.42,.22),OCHRE)
    for side,y in enumerate((-.50,.50)):
        stride=(.42*sin(phase+side*pi) if 1<=p<=5 else
                (1 if side else -1)*stroke(p,0,.25,-.13,.30,.08))
        lift=.23*max(0,cos(phase+side*pi)) if 1<=p<=5 else 0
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
    sweep=stroke(p,.15,.37,-.54,-.21,-.09)
    first=len(s.faces)
    fairing(s,[(-1.34-.5*sweep,.18,1.19,1.47),(-.98-.5*sweep,.38,1.16,1.69),
               (-.48-.5*sweep,.30,1.23,1.59)],BLUE,IVORY)
    s.beam((-.92,-.37,1.33),(-.92,.37,1.33),.24,DARK,10)
    for side in (-1,1):
        s.beam((-.55,side*.24,1.20),(.87+sweep,side*.24,1.26),.105,ORANGE)
    # Twin rails leave a negative channel across the muzzle; the central
    # runner stops short of their ceramic fork.
    s.beam((-.48+sweep,0,1.38),(1.97+sweep,0,1.38),.094,ORANGE,8)
    for side in (-1,1):
        y=side*.17
        s.beam((-.31+sweep,y,1.37),(2.31+sweep,y,1.44),.09,ARMOR,6)
        for x in (.01,.86):
            s.box((x+sweep,y,1.39),(.32,.19,.24),DARK)
        s.beam((1.83+sweep,y,1.43),(2.36+sweep,y,1.46),.115,TEAL,8)
        s.beam((2.33+sweep,y,1.46),(2.38+sweep,y,1.46),.074,GLOW,6,True)
    pitch(s,first,(-.37,1.15),stroke(p,.045,.09,-.07,.18,.04))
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
    rotor=phase
    cant=stroke(p,.19,-.36,.29,.44,.09)
    for y in (-.94,.94):
        first=len(s.faces);duct(s,(-.10,y,1.22),.57,.13,rotor+(pi if y>0 else 0))
        pitch(s,first,(-.10,1.22),cant)
        s.beam((-.16,0,1.19),(-.10,y,1.22),.083,ORANGE)
    s.box((.37,0,1.34),(1.18,.42,.22),TEAL)
    s.box((.82,0,1.47),(.40,.32,.12),PALE)
    s.box((.92,0,1.54),(.23,.24,.07),GLASS)
    # Big ivory rescue cross, visible on top and camera-facing spine.
    s.box((-.28,0,1.48),(.56,.30,.07),IVORY)
    s.box((-.28,0,1.49),(.18,.56,.075),IVORY)
    s.box((-.36,.22,1.34),(.16,.12,.34),IVORY)
    # Powered winch and articulated pickup hook.
    arm=stroke(p,.20,.62,-.14,-.32,.12)
    joint=(-.24+.36*arm,.43,.81-.27*arm); jaw=(.22+arm,.48,.66-.24*arm)
    s.beam((-.55,.29,1.18),joint,.115,OCHRE);s.beam(joint,jaw,.085,TEAL)
    for sign in (-1,1):
        s.beam(jaw,(jaw[0]+.28,jaw[1]+sign*(.16+.06*arm),jaw[2]+.10),.065,IVORY)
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
    # Raised wedge-shaped cabin, its tinted brow exposed behind the split blade.
    s.face(((-.90,.38,1.35),(-.54,.34,1.78),(-.07,.30,1.78),(.22,.39,1.36)),TEAL)
    s.face(((-.54,-.34,1.78),(-.07,-.30,1.78),(-.07,.30,1.78),(-.54,.34,1.78)),IVORY)
    s.face(((-.07,-.30,1.78),(.22,-.39,1.36),(.22,.39,1.36),(-.07,.30,1.78)),GLASS)
    first=len(s.faces)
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
    for y in (-.64,-.29,.29,.64):
        s.face(((1.12,y-.095,.67),(1.50,y-.095,.49),(1.64,y+.09,.40),(1.13,y+.09,.68)),IVORY)
    reach=stroke(p,.14,.64,-.18,-.40,.13)
    for vertices,_,_ in s.faces[first:]:
        vertices[:,0]+=reach
    pitch(s,first,(.68,.68),stroke(p,.11,.03,-.20,.48,.09))
    for side in (-1,1):
        s.beam((.36,.62*side,.69),(1.27+reach,.58*side,.86),.13,TEAL)
    recoil=stroke(p,.10,.44,-.28,-.39,.10)
    s.beam((-.34-recoil,0,1.52),(.65-recoil,0,1.52),.13,DARK)
    s.beam((.23-recoil,0,1.52),(.72-recoil,0,1.52),.085,TEAL)
    s.beam((.31-recoil,0,1.16),(.31,0,.94),.085,ARMOR)
    return s




_BUILDERS = (kite, anchor, horizon, patchwing, ram)


def models(kind):
    """Five locomotion keys plus neutral, strike, release, brace and settle."""
    if not 0 <= kind < len(_BUILDERS):
        raise ValueError("Meridian fleet kind must be 0..4")
    return [_BUILDERS[kind](pose) for pose in range(10)]
