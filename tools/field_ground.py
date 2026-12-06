"""Paint nine periodic field materials and pack each as three VDP1 CLUT panels."""
from pathlib import Path
from math import cos, pi, sin
from random import Random
import struct

import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 96, 56
PANEL_WIDTH = 32
ROOT = Path(__file__).resolve().parents[1]

# A shared family of pigments per world, but different ramps in the three
# environments. All material decisions happen before native RGB555 quantization.
PIGMENTS = (
    ('382a2b 4c302e 603833 744337 88503a 9b6042 a87550 b98b66 573b35 69463a 7b5140 906348 a27a59 806955 65534d',
     '49302c 60372e 784331 90513a a86140 bd744a cd8b5c dba475 6b4638 80533e 956345 aa7950 bd9467 8d7056 71554b',
     '3d2c30 543438 6c3e3c 824b43 985b49 ad7050 bf875e d1a078 5f3b3a 714947 875d4b 9e7556 b18d68 806d5d 67564e'),
    ('292d3b 2f3344 373b4d 3e4457 464c60 4e5569 596174 676f7f 363946 45444d 545053 655f5f 766f69 5c5e6d 4c4d5d',
     '222639 303448 3d4058 4b4c66 585a74 686a83 7b7f94 9295a3 403944 54454b 705b53 8a725e a08a6d 77788b 5d596b',
     '202532 2c3042 383d51 454b60 525970 626a80 747e91 8b96a2 393641 4b4148 61534f 7a685b 94816e 6b6d7b 555563'),
    ('192d34 20383b 294344 32504a 3c5d52 4a6b59 5c795f 71886d 21343c 29404a 345259 416366 577675 6d775f 535c4d',
     '192934 22323d 2b3e4a 354e58 425d63 52716f 67827d 80978d 202d42 27394f 314b60 3e5f70 59808a 778267 5b654f',
     '1b2b31 243638 304544 3c5248 4c604d 607356 758361 899071 23343a 2c4148 365052 466460 5c7974 787c59 5e6249'),
)
S = 3


def paint(world, layer, inks):
    rng = Random(8357 + 103*world + 317*layer)
    y, x = np.mgrid[:HEIGHT*S, :WIDTH*S] / S
    theta = x*(2*pi/WIDTH)
    grain = (np.sin(theta*2+y*.07+np.cos(theta+y*.2))*.74 +
             np.cos(theta*3-y*.11)*.44 + np.sin(theta*8+y*.35)*.19)
    base = 3.2 + grain
    if world == 0:
        fold=y + 3.1*np.sin(theta+y*.09) + 1.8*np.sin(theta*3-y*.16)
        # Weathered beds cut across one another; the survey lane is quieter.
        bed=np.mod(fold,12.0)
        base += np.where(bed<1.8,-1.4,np.where(bed<3.7,.9,0))*(.48 if layer==0 else 1)
    elif world == 2:
        base += .8*np.sin(theta+np.sin(y*.19)+y*.31)
    im=Image.fromarray(inks[np.clip(np.rint(base),1,6).astype(int)])
    d=ImageDraw.Draw(im)
    def mark(pts,ink,width=0):
        for dx in (-WIDTH,0,WIDTH):
            q=[(round((xx+dx)*S),round(yy*S)) for xx,yy in pts]
            if width: d.line(q,fill=tuple(inks[ink]),width=max(1,round(width*S)),joint='curve')
            else: d.polygon(q,fill=tuple(inks[ink]))
    def slab(cx,cy,w,h,t):
        outline=[(cx-w,cy),(cx-w*.5,cy-h),(cx+w*.65,cy-h*.6),
                 (cx+w,cy-.3*h),(cx+w*.66,cy+h*.5),(cx-w*.55,cy+h*.65)]
        mark([(xx+1,yy+2) for xx,yy in outline],1)
        mark(outline,t)
        mark(outline[:4],min(7,t+1),.85)
        if w>5: mark([(cx-w*.48,cy+h*.2),(cx,cy),(cx+w*.35,cy)],max(1,t-1),.75)
    if world==0:
        for i in range((8,12,18)[layer]):
            cx,cy=rng.randrange(WIDTH),rng.randrange(HEIGHT)
            w=rng.uniform(2,7) if layer!=2 else rng.uniform(3,10)
            slab(cx,cy,w,w*rng.uniform(.27,.48),rng.choice((3,4,9,10)))
        if layer==0:
            for n in (12,37):
                pts=[(i,n+sin(2*pi*i/WIDTH+.7)*1.6) for i in range(0,WIDTH+1,3)]
                mark(pts,9,1.4); mark([(a,b+1.2) for a,b in pts],10,.7)
        elif layer==1:
            for i in range(12):
                xx=i*8+rng.randrange(-2,3)
                slab(xx,9+rng.randrange(-3,4),rng.randrange(4,9),3,rng.choice((4,5,10,11)))
            for xx in (17,58,89): mark([(xx,27),(xx+4,26),(xx+7,28)],12,.7)
    elif world==1:
        # Dressed slabs have individually chipped corners and only a restrained
        # highlight on the uphill edge. The induction strip is joined end to end.
        for row in range(-1,5):
            cy=row*16+3; shift=(row&1)*16
            for i in range(3):
                xx=i*32+shift; h=rng.randrange(1,5); t=rng.choice((3,4,4,5))
                q=[(xx+1,cy+4),(xx+4,cy+1),(xx+28,cy+1),
                   (xx+31,cy+h),(xx+31,cy+12),(xx+27,cy+15),(xx+2,cy+15)]
                mark(q,t);mark(q[:3],t+1,.9);mark(q[4:],2,.9)
                if (row+i)%3==0: mark([(xx+6,cy+6),(xx+9,cy+6),(xx+9,cy+8)],t-1,.7)
        if layer==1:
            for sign in (-1,1):
                yy=28+sign*13
                pts=[(0,yy),(12,yy),(16,yy-sign*4),(31,yy-sign*4),(35,yy),
                     (55,yy),(59,yy+sign*4),(78,yy+sign*4),(82,yy),(96,yy)]
                mark(pts,8,3.4);mark(pts,11,1.4)
                for xx in (24,69): mark([(xx-3,yy),(xx,yy-2),(xx+3,yy),(xx,yy+2)],12)
            mark([(43,28),(48,24),(53,28),(48,32),(43,28)],11,1)
        elif layer==2:
            for xx,yy in ((10,13),(61,42),(82,23)):
                mark([(xx,yy+7),(xx+2,yy+1),(xx+9,yy),(xx+13,yy+3)],10,1.2)
                mark([(xx+2,yy+6),(xx+4,yy+3),(xx+9,yy+2)],11,.7)
    else:
        # Periodic banks enclose the pools. Never stretch a blue stripe across
        # a tile and call it water: use shore cutbacks, silt bars and glints.
        for k in range(2 if layer==0 else 3):
            bank=[];other=[]
            for xx in range(0,WIDTH+1,2):
                a=xx*2*pi/WIDTH
                yy=7+k*(25 if layer==0 else 18)+4*cos(a+k)+2*sin(a*3+k)
                w=(1.15 if layer==0 else 3.3)+(.5+.5*cos(a*2+k))*(2 if layer==0 else 4)
                bank.append((xx,yy));other.append((xx,yy+w))
            mark(bank+other[::-1],9 if layer!=1 else 10);mark(bank,8,1.35)
            mark(other,4 if layer!=1 else 11,1.1)
        for i in range((12,9,18)[layer]):
            xx,yy=rng.randrange(WIDTH),rng.randrange(HEIGHT)
            if i%3==0:
                mark([(xx-3,yy+1),(xx,yy),(xx-2,yy-3),(xx+1,yy-1),(xx+2,yy-3),(xx+2,yy+1)],13)
            else:
                mark([(xx-2,yy),(xx,yy-1),(xx+4,yy-1),(xx+2,yy)],12 if layer==1 else 5)
    # Quantize the filtered native view to exactly the pigments the Saturn uses.
    native=np.asarray(im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS),dtype=np.int32)
    indices=np.square(native[:,:,None,:]-inks.astype(np.int32)).sum(axis=3).argmin(axis=2)
    return indices.astype(np.uint8)


def main():
    output = bytearray()
    preview = Image.new('RGB', (WIDTH * 3, HEIGHT * 3), (18, 18, 22))
    for biome in range(3):
        for layer in range(3):
            inks=np.array([tuple(bytes.fromhex(c)) for c in PIGMENTS[biome][layer].split()],dtype=np.uint8)&248
            colors=[0]+[0x8000|(int(r)>>3)|((int(g)>>3)<<5)|((int(b)>>3)<<10) for r,g,b in inks]
            output.extend(struct.pack('>16H',*colors))
            indices=paint(biome,layer,inks)
            preview.paste(Image.fromarray(inks[indices]),(biome*WIDTH,layer*HEIGHT))
            for x in range(0,WIDTH,PANEL_WIDTH):
                panel=indices[:,x:x+PANEL_WIDTH]+1
                output.extend(((panel[:,::2]<<4)|panel[:,1::2]).tobytes())
    assert len(output) == 9 * (32 + 3 * 896)
    production = ROOT / 'assets/ground.spr'
    production.write_bytes(output)
    candidate = ROOT / 'build/candidates/ground.spr'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_bytes(output)
    (ROOT / 'build/qa').mkdir(parents=True, exist_ok=True)
    preview.resize((WIDTH * 6, HEIGHT * 6), Image.Resampling.NEAREST).save(
        ROOT / 'build/qa/ground-contact.png')
    candidate.with_suffix('.spr.json').write_text(
        '{"source":"tools/field_ground.py","format":"VDP1 4bpp high-nibble-first RGB555 BE",'
        '"dimensions":[32,56],"painting":[96,56],"groups":9,"frames_per_group":3,'
        '"ordering":"Mesa,Vault,Fen; transit surface,tactical zone,shore",'
        '"generation":"original deterministic periodic painted motifs; RGB555 CLUT index 0 reserved"}\n',
        encoding='utf-8')


if __name__ == '__main__':
    main()
