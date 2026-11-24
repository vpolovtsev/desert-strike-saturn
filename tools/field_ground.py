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
    ('452c28 623735 81453d 955645 aa6650 be805a cb996b d9ae84 644136 795041 95684b b28a64 c39e77 957660 6c5350',
     '51322d 6b3b32 864b3d a45e43 bc7851 d38e5e dba873 e6bc8a 795148 91634f ac7b58 c1936b d1af8a 9a8168 715654',
     '483237 653b3d 834944 9d5b4b b66c51 cb865e d79f72 e3b789 684343 7e504a 93644e af815d c49c76 91806d 725d57'),
    ('252635 343544 414454 4c5165 575c72 626880 777e91 9296a3 373741 524a49 6c5e50 8b765d a08e75 70707d 55505e',
     '282637 3a344c 48415a 574d6a 635b75 736987 857e97 a297a6 50404a 6a5050 957455 b39866 d3b77c 9891a4 71637b',
     '282733 373945 474856 56586b 606477 73778b 828a9b 9ca5ad 46414b 5b504e 756455 998168 b39e7b 73747f 605863'),
    ('202e35 293b3c 354943 425a4d 506553 60785e 758565 909779 27363f 2d434e 38565a 466969 637e77 7f8060 62604d',
     '1d2a35 293540 34424c 42545a 536466 697974 879087 9ea49a 232c44 293955 354a61 445e72 647e88 8a8663 67684f',
     '202b31 293737 394b42 485948 57664f 6b7657 818963 9c9e76 273640 31464b 3b5659 506a67 698378 86855e 6c674a'),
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
