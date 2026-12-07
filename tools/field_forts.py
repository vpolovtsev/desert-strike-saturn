"""Bake field forts and precomposited 32-phase motion patches."""
from math import cos, sin, pi
from pathlib import Path
from struct import pack
import numpy as np
from PIL import Image
from meridian_art import Scene, project, rotated
from mesh_detail import egg, spindle, hoop
from wing_art import render, quantize
from cel_codec import encode

ROOT_DIR=Path(__file__).resolve().parents[1]
OUT=ROOT_DIR/'build/candidates'
SIZE=(56,48); FRAME=56*48//2
INK=(34,45,49); GUN=(70,91,92); PLATE=(160,182,173); BONE=(223,226,201)
STRIPE=(245,132,45); BLUE=(37,139,149); MINT=(116,249,217)
GOLD=(225,164,65); GOLDHI=(252,220,136); IVORY=(233,217,189); ENAMEL=(101,76,129); NIGHT=(49,40,74); ICE=(115,222,249)
ROOT=(55,37,57); MEAT=(138,60,79); CHITIN=(104,89,77); IVOR=(229,201,151); SAP=(153,227,141); AMBER=(232,150,76)
ASH=(61,57,62); CINDER=(123,100,86); METAL=(138,146,137)


def case(s,x,y,z,w,d,h,c,cut=.20):
    """Cut-corner castings catch the key differently from a square sprite border."""
    a,b=w/2,d/2;k=min(a,b)*cut
    xy=[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)]
    lo=[(x+i,y+j,z) for i,j in xy];hi=[(u,v,z+h) for u,v,_ in lo]
    s.face(hi,c)
    for i in range(8):s.face([lo[i-1],lo[i],hi[i],hi[i-1]],c)

def rail(s,a,b,r,c):s.beam(a,b,r,c,6)

def segment(a,b,frac):return tuple(x+(y-x)*frac for x,y in zip(a,b))

def union(t,p,phase=None):
    s=Scene();w=(1.78,2.42,3.25)[t];d=w*.79
    case(s,0,0,.05,w,d,.22,INK,.48);case(s,0,0,.27,w*.96,d*.94,.14,GUN,.38)
    # Separate shock feet rather than the shared gray platform of the prototype.
    for x in (-.33*w,.33*w):
        for y in (-.36*d,.36*d):
            case(s,x,y,.05,.26*w,.26*d,.23,GUN);case(s,x,y,.27,.24*w,.22*d,.07,STRIPE if p<2 else CINDER)
    if p==2:
        case(s,-.05,0,.36,w*.70,d*.69,.16,ASH)
        if t==0:
            spindle(s,(-.2,0,.5),(-.18,0,.78),.36,.27,GUN);rail(s,(.15,0,.57),(.83,.31,.35),.13,METAL)
        elif t==1:
            for y in (-.28,.32):rail(s,(-.7,y,.51),(.70,y+.21,.39),.14,ASH);s.box((.62,y+.14,.44),(.22,.24,.16),METAL)
            case(s,-.53,-.26,.42,.53,.34,.41,GUN)
        else:
            case(s,-.57,-.15,.45,1.22,.95,.38,GUN);s.beam((-.8,0,.76),(.42,.27,.45),.12,METAL)
            s.face([(-1,.18,.68),(-.54,.58,.57),(.28,.53,.45),(-.39,.30,.83)],CINDER)
        return s
    if t==0:
        spindle(s,(0,0,.40),(0,0,.80),.51,.40,PLATE);spindle(s,(0,0,.79),(0,0,.99),.31,.32,INK)
        head=Scene();case(head,-.06,0,1.0,1.13,.78,.48,PLATE,.38);case(head,-.06,0,1.48,1.15,.81,.09,BONE)
        head.box((-.02,.395,1.27),(.77,.05,.20),BLUE);head.box((.16,.431,1.28),(.25,.024,.085),MINT)
        rail(head,(.33,-.13,1.23),(1.13,-.13,1.35),.11,GUN);rail(head,(.95,-.13,1.32),(1.18,-.13,1.36),.15,STRIPE)
        head.box((-.32,.02,1.65),(.34,.42,.15),INK);head.box((-.32,.02,1.74),(.32,.4,.045),BONE)
        angle=(-13 if p else 8) if phase is None else 8+28*sin(phase)
        for verts,col,em in head.faces:
            shift=0 if phase is None else .08*(1-cos(phase))
            s.face(rotated(verts,angle)+np.array((0,0,shift)),col,em)
    elif t==1:
        case(s,-.27,0,.39,1.55,1.33,.55,PLATE,.38);case(s,-.31,0,.92,1.48,1.31,.19,INK,.38)
        for i in range(4):s.box((-.75+i*.27,.68,.70),(.14,.08,.30),GUN)
        for j,y in enumerate((-.48,.48)):
            reco=(.22 if p==j else 0) if phase is None else .34*(1-cos(phase+j*pi))/2
            # Alternate the two breeches; the muzzle lift trails the slide
            # instead of retracing exactly the same line on the return stroke.
            lift=0 if phase is None else .18*sin(phase+j*pi)
            a=(-.66-reco,y,1.23);b=(1.49-reco,y,1.83+lift)
            rail(s,a,b,.15,INK);s.box((-.53,y,1.14),(.58,.46,.65),GUN)
            for k in (.25,.48,.71):rail(s,segment(a,b,k),segment(a,b,k+.10),.225,PLATE)
            rail(s,segment(a,b,.83),segment(a,b,.97),.21,STRIPE);rail(s,segment(a,b,.97),b,.15,GUN)
            s.box((-.55,y,1.50),(.41,.33,.10),BLUE)
    else:
        # Split aerospace shelter: apron, raised signal bridge, a raked fan of radiator vanes.
        case(s,-.14,0,.38,2.81,1.92,.69,PLATE,.55);case(s,-.18,0,1.05,2.93,2.01,.18,BONE,.48)
        for y in (-1,1):
            case(s,.46,y*.99,.38,1.11,.51,.42,GUN);case(s,.45,y*.99,.79,1.2,.61,.12,PLATE)
            for x in (.10,.42,.74):s.box((x,y*1.265,.64),(.15,.045,.16),STRIPE)
        s.box((.08,.978,.77),(1.26,.047,.33),INK)
        for x in (-.34,.08,.50):s.box((x,1.007,.80),(.35,.03,.18),BLUE)
        case(s,-.42,-.04,1.22,1.25,1.05,.84,GUN,.45);case(s,-.33,-.04,1.56,1.64,1.25,.49,BLUE,.48)
        case(s,-.35,-.04,2.04,1.76,1.31,.14,BONE,.49)
        case(s,-.28,-.03,2.185,.76,.72,.059,GUN,.55)
        for x in (-.54,-.30,-.06):s.box((x,-.04,2.26),(.08,.53,.04),PLATE)
        case(s,.87,.04,1.24,.66,1.22,.05,GUN,.50)
        for y in (-.41,-.16,.09,.34):s.box((.87,y,1.31),(.46,.08,.04),PLATE)
        for x in (-.8,-.32,.16):s.box((x,.592,1.80),(.08,.07,.38),PLATE)
        fold=0 if phase is None else .22*(1-cos(phase))/2
        for x in (-1.26,-1.06,-.86):s.face([(x,-.79,1.35),(x,.29,1.35),(x-.36+fold,.29,2.22-fold*.6),(x-.36+fold,-.79,2.22-fold*.6)],GUN)
        s.beam((-.73,-.35,2.14),(-.73,-.35,2.77),.071,INK);z=2.68
        if phase is None:
            rail(s,(-.73-(.49 if p else .22),-.35-(.1 if p else .40),z),(-.73+(.49 if p else .22),-.35+(.1 if p else .40),z),.10,STRIPE)
        else:
            a=.99+phase
            rail(s,(-.73-.46*cos(a),-.35-.46*sin(a),z),(-.73+.46*cos(a),-.35+.46*sin(a),z),.10,STRIPE)
            # A counterweighted tip distinguishes the two halves of a turn.
            tip=(-.73+.45*cos(a),-.35+.45*sin(a),z)
            head=(-.73+.59*cos(a),-.35+.59*sin(a),z+.09)
            rail(s,tip,head,.107,BONE)
    return s


def court(t,p,phase=None):
    s=Scene();r=(.95,1.22,1.68)[t]
    spindle(s,(0,0,.05),(0,0,.28),r*.91,r,NIGHT,8);spindle(s,(0,0,.28),(0,0,.40),r,r*.94,GOLD,8)
    spindle(s,(0,0,.40),(0,0,.49),r*.95,r*.89,CINDER if p==2 else IVORY,8)
    spindle(s,(0,0,.49),(0,0,.53),r*.81,r*.80,NIGHT if p==2 else ENAMEL,8)
    for i in range(8):
        a=i*pi/4;rail(s,(r*.47*cos(a),r*.47*sin(a),.54),(r*.87*cos(a),r*.87*sin(a),.54),.035,CINDER if p==2 else GOLDHI)
    if p==2:
        spindle(s,(0,0,.47),(0,0,.55),r*.76,r*.60,NIGHT,8)
        for i in range(t+2):
            a=.65+i*2.17;x,y=cos(a)*r*.62,sin(a)*r*.62
            spindle(s,(x,y,.47),(x+.12,y-.13,.72+.12*(i%2)),.17,.12,CINDER,6)
            rail(s,(x,y,.68),(x*.35+.08,y*.30,.54),.074,GOLD)
        egg(s,(-.25,.17,.55),(.32+.09*t,.25,.13),ENAMEL,7);return s
    if t==0:
        # Custodian: split rising crescent around a displaced votive eye.
        for sg in (-1,1):
            a=(0,sg*.72,.45);b=(-.27,sg*.69,1.18);c=(-.43,sg*.27,1.77)
            spindle(s,a,b,.18,.12,IVORY);spindle(s,b,c,.135,.035,GOLD)
        h=1.22+p*.19 if phase is None else 1.30+.16*sin(phase)
        dx=0 if phase is None else .13*sin(phase+.5)
        egg(s,(.04+dx,0,h),(.35,.33,.34),ENAMEL)
        spindle(s,(.19+dx,0,h),(.78+dx,0,h+.09),.19,.05,GOLDHI);egg(s,(.27+dx,.17,h+.08),(.17,.13,.19),ICE)
    elif t==1:
        # Choir of lenses: twin open ribs carrying a suspended diagonal beam.
        for j,x in enumerate((-.61,.35)):
            z=1.54+.23*j;rad=.69-.10*j
            a=0 if phase is None else .28*sin(phase+j*pi/2)
            hoop(s,(x,0,z),((sin(a),cos(a),0),(0,0,1)),rad,.115,GOLD if j else IVORY,n=12)
            for sg in (-1,1):spindle(s,(x,sg*.82,.46),(x,sg*(rad-.05),z),.20,.115,ENAMEL,7)
        dx=.25*p if phase is None else .22*sin(phase)
        spindle(s,(-.79,0,1.52),(.86,0,1.80),.20,.075,GOLDHI);egg(s,(.39+dx,0,1.76),(.37,.22,.25),ICE,7)
    else:
        # A coronet of slender belfries leaves sky between each pier and the suspended sun.
        for i in range(5):
            a=(i*2*pi/5)+.30;x,y=cos(a)*1.27,sin(a)*1.27;h=1.90+(.56 if x+y<0 else 0)
            spindle(s,(x,y,.44),(x*.83,y*.83,1.0),.30,.23,IVORY,7);spindle(s,(x*.83,y*.83,.97),(x*.93,y*.93,h),.24,.13,ENAMEL,6)
            spindle(s,(x*.93,y*.93,h-.14),(x*.92,y*.92,h+.45),.22,.015,GOLDHI,6)
            rail(s,(x*.96+.09,y*.96+.09,1.09),(x*.96+.08,y*.96+.08,h-.20),.046,GOLD)
        dx=0 if phase is None else .18*cos(phase)
        dy=0 if phase is None else .18*sin(phase)
        dz=0 if phase is None else .09*sin(phase)
        spindle(s,(0,0,.48),(0,0,1.36),.44,.21,GOLD);egg(s,(dx,dy,1.92+dz),(.57,.57,.66),ICE,10)
        a=.24+.74*p if phase is None else .24+.60*sin(phase)
        hoop(s,(dx,dy,1.92+dz),((cos(a),sin(a),0),(0,0,1)),.93,.088,GOLDHI,n=16)
        hoop(s,(dx,dy,1.84+dz),((1,0,0),(0,1,0)),.86,.095,GOLD,n=12)
    return s


def choir(t,p,phase=None):
    s=Scene();r=(.84,1.12,1.48)[t];egg(s,(0,0,.27),(r,r*.82,.26),ROOT,11)
    for i in range(7):
        a=i*2*pi/7+.28;c,d=cos(a),sin(a)
        spindle(s,(c*r*1.14,d*r*.94,.10),(c*r*.65,d*r*.54,.35),.055,.16,CHITIN if p!=2 else ASH)
    if p==2:
        egg(s,(-.10,0,.40),(r*.70,r*.61,.19),MEAT if t==2 else ASH)
        for i in range(3+t):
            a=i*2*pi/(3+t)+.17;c,d=cos(a),sin(a)
            spindle(s,(c*r*.75,d*r*.64,.23),(c*r*.63+.09,d*r*.66,.58+.15*(i%2)),.13,.06,IVOR)
        if t==1:spindle(s,(-.54,-.07,.37),(.48,.32,.45),.19,.12,CINDER)
        return s
    if t==0:
        egg(s,(-.17,0,.75),(.55,.42,.56),MEAT,10)
        for sg in (-1,1):
            spindle(s,(.17,sg*.54,.25),(-.06,sg*.39,1.03),.15,.16,IVOR);spindle(s,(-.06,sg*.39,1.0),(.28,sg*.22,1.33),.16,.02,CHITIN)
        flex=p if phase is None else .5+.5*sin(phase)
        sway=0 if phase is None else .09*cos(phase)
        neck=(.23+.15*flex+sway,0,1.23+.13*flex);spindle(s,(-.25,0,.84),neck,.29,.19,MEAT)
        egg(s,neck,(.28,.24,.22),SAP,8);spindle(s,neck,(.92+.10*flex+sway,0,1.00+.27*flex),.16,.017,IVOR)
        if phase is not None:
            spindle(s,neck,(.85+.10*flex,0,.88+.12*flex),.10,.015,CHITIN)
    elif t==1:
        egg(s,(-.09,0,.65),(.82,.68,.49),CHITIN)
        for j,y in enumerate((-.44,.46)):
            h=1.64+(.24 if j==p else 0) if phase is None else 1.64+.24*(1+sin(phase+j*2.1))/2
            x=.30 if j else -.31
            spindle(s,(x-.30,y,.65),(x,y,h),.36,.23,MEAT);b=(x+.28,y,h+.18)
            spindle(s,(x,y,h-.13),b,.23,.34,IVOR,9);spindle(s,b,(b[0]+.012,y,b[2]+.02),.24,.24,ROOT,9)
            egg(s,(x+.12,y+.15,1.0),(.33,.23,.34),AMBER,8)
        for x in (-.64,-.19,.28):spindle(s,(x,.68,.31),(x-.22,.51,.91),.12,.045,IVOR)
    else:
        # Nest with a rib cage, recessed breathing lantern and a fluted crown.
        egg(s,(-.17,0,1.03),(1.09,.86,.97),MEAT,12)
        lift=p if phase is None else .5+.5*sin(phase)
        egg(s,(.30,.27,1.35+.06*lift),(.60,.48,.61+.09*lift),SAP,10)
        for j in range(3):
            a=.05+j*.54;x,y=cos(a),sin(a)
            egg(s,(x*.93,y*.80,.80),(.22,.21,.24),AMBER,8)
            egg(s,(x*.98,y*.86,.86),(.14,.12,.13),IVOR,7)
        for i in range(7):
            a=.10+i*2*pi/7;c,d=cos(a),sin(a);z=1.56+.32*(c+d<0)
            b=(c*r*.71,d*r*.66,1.05);k=(c*r*.42-.14,d*r*.40,z+.40)
            spindle(s,(c*r,d*r*.81,.16),b,.11,.17,IVOR);spindle(s,b,k,.17,.12,CHITIN)
            rib=lift if phase is None else .5+.5*sin(phase+i*.28)
            spindle(s,k,(c*r*.45-.24,d*r*.48,z+.86+.15*rib),.15,.022,IVOR)
        egg(s,(-.23,-.11,2.0),(.48,.40,.37),MEAT,9)
    return s


def rgba(record,k):
    words=np.frombuffer(record[:32],'>u2');pixels=np.frombuffer(record[32+k*FRAME:32+(k+1)*FRAME],np.uint8)
    ix=np.stack((pixels>>4,pixels&15),axis=-1).reshape(48,56);c=words[ix].astype(np.uint32)
    return Image.fromarray(np.uint8(np.stack(((c&31)*255//31,((c>>5)&31)*255//31,((c>>10)&31)*255//31,(ix!=0)*255),axis=-1)))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    records=[];directory=bytearray();motion=bytearray();previews=[]
    sheet=Image.new('RGBA',(504,144),(39,46,53,255))
    for race,model in enumerate((union,court,choir)):
        for tier in range(3):
            # The original three poses define the shadow-compatible camera.
            legacy=[model(tier,p) for p in range(3)]
            pts=np.concatenate([project(v) for sc in legacy for v,_,_ in sc.faces]);lo,hi=pts.min(axis=0),pts.max(axis=0)
            w,h=((31,29),(40,34),(52,44))[tier];scale=min(w/(hi[0]-lo[0]),h/(hi[1]-lo[1]));offset=np.array([28-(lo[0]+hi[0])*scale/2,46-hi[1]*scale])
            scenes=[model(tier,0,2*pi*k/32) for k in range(32)]
            points=np.concatenate([project(v)*scale+offset for sc in scenes for v,_,_ in sc.faces])
            if (points.min(axis=0)<0).any() or (points.max(axis=0)>=SIZE).any():
                raise ValueError(f'fort {race}/{tier} motion clips the legacy camera')
            frames=[render(sc,0,(scale,offset),SIZE,organic=race==2) for sc in scenes+[legacy[2]]]
            packed=quantize(frames)
            live=packed[32:32+32*FRAME];base=live[:FRAME];ruin=packed[32+32*FRAME:]
            record=packed[:32]+base+base+ruin;records.append(record)
            pixels=np.frombuffer(live,np.uint8).reshape(32,48,28)
            changed=np.any(pixels!=pixels[0],axis=0)
            ys,xs=np.where(changed)
            if not len(xs):raise ValueError(f'fort {race}/{tier} has no motion')
            x=(int(xs.min())*2//8)*8;right=min(56,((int(xs.max())*2+2+7)//8)*8)
            y=int(ys.min());bottom=int(ys.max())+1
            crop=pixels[:,y:bottom,x//2:right//2].tobytes()
            directory.extend(pack('>IBBBB',72+len(motion),x,y,right-x,bottom-y))
            motion.extend(crop)
            previews.append([rgba(packed,k) for k in range(32)])
            for pose in range(3):sheet.alpha_composite(rgba(record,pose),((tier*3+pose)*56,race*48))
            print(f'fort {race}/{tier}: crop {x},{y} {right-x}x{bottom-y}; {len(set(live[k*FRAME:(k+1)*FRAME] for k in range(32)))} distinct frames',flush=True)
    if len(directory)+len(motion)>196608:raise ValueError('motion bank exceeds 196608 bytes')
    blocks=[encode(r) for r in records]
    compressed=b''.join(pack('>H',len(b))+b for b in blocks)
    (ROOT_DIR/'assets/field-forts.lz').write_bytes(compressed)
    (ROOT_DIR/'assets/fort-motion.bin').write_bytes(directory+motion)
    (OUT/'field-forts.raw').write_bytes(b''.join(records))
    (OUT/'field-forts.lz').write_bytes(compressed)
    sheet.save(OUT/'field-forts.png')
    animation=[]
    for k in range(32):
        image=Image.new('RGBA',(168,144),(39,46,53,255))
        for i,poses in enumerate(previews):image.alpha_composite(poses[k],((i%3)*56,(i//3)*48))
        animation.append(image.convert('RGB'))
    animation[0].save(OUT/'fort-motion.gif',save_all=True,append_images=animation[1:],duration=80,loop=0)
    print(f'field forts: {len(compressed)} compressed bytes; motion: {len(directory)+len(motion)} bytes')

if __name__=='__main__':main()
