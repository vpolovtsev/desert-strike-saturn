"""Native 4bpp material sheets for three carrier surfaces and the Black Iris.
Original pixel work. Every index, including zero, is opaque on these solids.
"""
from pathlib import Path
import struct
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
STEEL=['080f19','101c29','192c39','203845','2c4351','35515d','476471','577a83','719198','98acaa','343234','584331','996b37','c9984d','498c92','a0dada']
IRIS=['16121b','231a24','35232a','4d3233','60423c','7d5544','9c7056','b68a65','d3a977','eacb95','44313b','614554','91615b','c97952','e4a361','ffda92']

def material(kind):
    w=32 if kind==3 else 64; h=24
    im=Image.new('P',(w,h),3); d=ImageDraw.Draw(im)
    if kind==0:  # Service gallery. Two recessed hangar doors, framed catwalk.
        d.rectangle((0,2,63,20),fill=1);d.line((0,0,63,0),fill=8);d.line((0,1,63,1),fill=5)
        for x in (1,32):
            d.rectangle((x,3,x+28,18),fill=2,outline=4)
            d.polygon([(x+2,7),(x+6,4),(x+26,4),(x+26,15),(x+21,17),(x+2,17)],fill=0,outline=6)
            d.rectangle((x+4,8,x+23,14),fill=3);d.line((x+5,8,x+21,8),fill=5)
            for t in range(0,17,5):d.rectangle((x+5+t,5,x+8+t,6),fill=14 if t!=10 else 15)
            for t in range(0,18,4):d.line((x+4+t,12,x+7+t,10),fill=4)
            d.line((x+2,18,x+27,18),fill=5);d.line((x+3,19,x+27,19),fill=8)
            d.polygon([(x+26,4),(x+28,4),(x+28,17),(x+24,17)],fill=4)
            d.line((x+27,5,x+25,15),fill=7)
            d.rectangle((x+1,9,x+2,10),fill=13)
        d.rectangle((0,21,63,23),fill=2);d.line((0,22,63,22),fill=5)
        for x in range(0,64,8):d.line((x,20,x,22),fill=7)
    elif kind==1: # Angled lane stripes, trunk rails, inspection hatches.
        d.rectangle((0,0,63,23),fill=4);d.rectangle((0,0,63,3),fill=2);d.line((0,0,63,0),fill=8)
        for x in range(-4,64,8):d.polygon([(x,1),(x+4,1),(x+2,3),(x-2,3)],fill=12)
        d.line((0,5,63,5),fill=6);d.line((0,19,63,19),fill=1);d.line((0,20,63,20),fill=7)
        for x in (2,34):
            d.polygon([(x,8),(x+3,6),(x+26,6),(x+28,8),(x+28,17),(x,17)],fill=3,outline=2)
            d.line((x+1,16,x+27,16),fill=6);d.line((x+4,7,x+24,7),fill=5)
            for t in range(0,15,3):d.line((x+5+t,10,x+7+t,9),fill=1)
            d.rectangle((x+19,12,x+23,13),fill=11);d.point((x+19,12),fill=13)
            d.rectangle((x+26,21,x+29,22),fill=14)
    elif kind==2: # Girder in elevation: dark cutouts, diagonal gussets, top lip.
        d.rectangle((0,0,63,23),fill=1)
        for x in range(-8,64,16):
            d.polygon([(x,3),(x+3,3),(x+15,18),(x+12,18)],fill=5)
            d.line((x,3,x+12,18),fill=8);d.line((x+15,3,x+4,16),fill=3)
            d.line((x+6,3,x+7,3),fill=15)
        d.rectangle((0,0,63,2),fill=6);d.line((0,0,63,0),fill=9)
        d.rectangle((0,18,63,23),fill=4);d.line((0,18,63,18),fill=7);d.line((0,22,63,22),fill=2)
        for x in range(6,64,16):d.rectangle((x,19,x+6,20),fill=12); d.point((x+1,19),fill=13)
    else: # Petal armour: radial ceramic ribs and emissive inner filigree.
        d.rectangle((0,0,31,23),fill=3);d.polygon([(1,1),(29,1),(27,19),(25,22),(5,22),(3,20)],fill=5,outline=7)
        d.polygon([(4,3),(27,3),(24,17),(20,20),(9,20),(6,17)],fill=4,outline=2)
        d.line((5,4,26,4),fill=6);d.line((6,5,10,16,15,19,20,16,25,5),fill=7,width=1)
        d.polygon([(15,4),(20,9),(15,17),(10,9)],fill=3,outline=6);d.line((15,6,15,13),fill=13)
        for x in (2,27):d.line((x,1,x+2,1),fill=9)
        d.line((6,21,24,21),fill=14);d.line((10,21,19,21),fill=15)
    pal=IRIS if kind==3 else STEEL
    rgb=[tuple(bytes.fromhex(c)) for c in pal];im.putpalette([v for c in rgb for v in c]+[0]*720)
    hdr=b''.join(struct.pack('>H',0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10)) for r,g,b in rgb)
    pix=im.tobytes();return hdr+bytes((a<<4)|b for a,b in zip(pix[::2],pix[1::2])),im

if __name__=='__main__':
    sheets=[material(i) for i in range(4)]
    (ROOT/'assets/yard-materials.bin').write_bytes(b''.join(blob for blob,_ in sheets))
    print('yard-materials.bin:',sum(len(blob) for blob,_ in sheets),'bytes')
