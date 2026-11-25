"""Original 32px field transponders and ground-contact masks. No external art.

Each uplink has neutral/friendly/hostile palettes followed by four head positions.
The shadow is a mask: VDP1 darkens the underlying RGB555 road, not a painted tile.
"""
from pathlib import Path
from struct import pack
from PIL import Image, ImageDraw
from cel_codec import encode

OUT=Path(__file__).resolve().parents[1]/'build/candidates'
# Shared instrument language: ink, recess, ground, shadow metal, body, upper
# body, edge, ivory, dark glass, glass, rim, white; last three are ownership.
BASE=(('171b23','1d3337','374441','455352','536a6a','7d9080','a1b09f','dddcc1','183941','276365','b87a43','f5edd1'),
      ('211c31','30263b','49384a','51465c','75647b','9c918d','c5b694','f2dfae','251e49','575184','be9155','fff1d1'),
      ('20232c','212e37','303d38','444a46','665b50','857b68','a7a185','d2ceb0','203843','435c64','a78a68','e6debd'))
LIGHT=(('a86025','f3aa43','fff0ab'),('16857b','55dcbf','dcfff0'),('a83f48','fd6965','ffe1bd'))

def colors(b,owner):
    rgb=[(0,0,0)]+[tuple(bytes.fromhex(s)) for s in BASE[b]+LIGHT[owner]]
    return rgb,b''.join(pack('>H',0 if i==0 else 0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10)) for i,(r,g,b) in enumerate(rgb))

def frame(b,k):
    im=Image.new('P',(32,32));d=ImageDraw.Draw(im);P=d.polygon;L=d.line;E=d.ellipse
    # Four seats around a hex plinth. Base center is (16,26) for every mount.
    P([(3,24),(13,20),(26,21),(30,24),(28,27),(18,31),(4,27)],2)
    P([(4,24),(15,19),(28,23),(17,28)],6);P([(4,24),(17,28),(17,30),(4,26)],4)
    P([(17,28),(28,23),(28,26),(17,30)],3);L([(6,24),(16,27),(25,24)],8)
    if b==0:
        # Service vanes shelter a black optical well; polarized scanner rotates above it.
        P([(8,18),(13,16),(23,18),(22,24),(17,26),(8,23)],3)
        P([(8,18),(16,20),(16,25),(8,22)],5);P([(8,18),(13,15),(23,17),(16,21)],8)
        for x in (9,12):L([(x,20),(x+1,23)],9)
        for x,y in ((7,21),(24,23)):P([(x-2,y+3),(x,y-6),(x+2,y-7),(x+1,y+2)],7)
        d.rectangle((14,8,17,18),fill=3);L([(14,9),(14,17)],7);E((10,12,21,16),fill=4);L([(11,13),(16,15),(20,13)],11)
        dx,dy=((8,0),(6,2),(2,3),(-5,2))[k];a=(16-dx,8-dy);z=(16+dx,8+dy)
        L([a,z],1,5);L([(a[0],a[1]-1),(z[0],z[1]-1)],6,3);L([a,(16,8)],8);L([(16,8),z],14,2)
        E((14,5,18,9),fill=13);d.point((16,6),fill=15)
    elif b==1:
        # A suspended lens inside a split ceramic tuning fork.
        for x,sgn in ((8,-1),(23,1)):
            P([(x-2,24),(x-2,16),(x+sgn,9),(x+sgn*3,5),(x+2,15),(x+3,22)],4)
            L([(x-1,21),(x-1,15),(x+sgn*2,7)],7,2);L([(x+1,22),(x+2,17)],11)
        P([(12,23),(16,13),(20,23),(17,25)],6);L([(16,15),(16,23)],8)
        E((9,7,23,16),outline=11,width=2);xs=(1,3,5,3)[k]
        E((16-xs,5,16+xs,17),outline=7);P([(16,7),(20,10),(18,14),(14,15),(12,11)],13)
        P([(16,8),(18,10),(15,13),(13,11)],14);d.point((16,9),fill=15)
    else:
        # Salvaged sensor seated in a fan of native conductive roots.
        for x,y in ((4,24),(8,26),(15,28),(24,25),(28,23)):
            P([(x-1,y),(x+1,y),(18,18),(19,11),(16,13),(14,19)],4)
            L([(x,y-1),((x+16)//2,21),(16,16)],7)
        P([(9,21),(9,15),(13,11),(15,6),(19,4),(21,9),(20,14),(24,16),(23,21),(17,25)],3)
        for x,y in ((11,16),(20,16),(13,21)):
            L([(x,y+2),(x-1,y-1),(x+1,y-4)],6,2)
        L([(13,16),(15,13),(15,8),(18,5)],8,2);L([(20,14),(22,10),(22,7)],11)
        w=(3,4,5,4)[k];E((17-w,8,17+w,15),fill=9);E((18-w,9,16+w,14),fill=13)
        L([(16,13),(17,10),(18,10)],14,2);d.point((17,10),fill=15)
    # Two embedded repeater strips read the same ownership hue in every theater.
    L([(7,26),(10,27)],14);L([(22,26),(25,25)],13)
    return im

def nibbles(im):
    p=im.tobytes();return bytes((a<<4)|b for a,b in zip(p[::2],p[1::2]))

def contact(kind):
    im=Image.new('P',(32,12));d=ImageDraw.Draw(im)
    if kind==0: d.ellipse((6,4,25,9),fill=1)       # hover pod
    if kind==1:                                     # set of heavy feet
        d.ellipse((6,3,23,8),fill=1)
        for x,y in ((4,5),(12,8),(20,3),(21,6)): d.ellipse((x,y,x+6,y+3),fill=1)
    if kind==2: d.polygon([(3,5),(14,2),(28,6),(28,8),(16,11),(3,8)],fill=1)
    if kind==3: d.polygon([(3,4),(13,5),(22,2),(28,5),(23,6),(18,6),(11,10),(8,9),(11,7)],fill=1)
    if kind==4: d.ellipse((10,5,21,9),fill=1)      # small separated twins
    x,y,w,h=((4,4,24,6),(4,3,24,9),(0,2,32,10),(0,2,32,9),(8,5,16,5))[kind]
    # VDP1 must not spend the dense fight scanning the empty field of each mask.
    return nibbles(im.crop((x,y,x+w,y+h))).ljust(192,b'\0')

def main():
    OUT.mkdir(parents=True,exist_ok=True);records=[];sheet=Image.new('RGB',(128,96),(45,48,49))
    for b in range(3):
        fs=[frame(b,k) for k in range(4)];records.append(b''.join(colors(b,i)[1] for i in range(3))+b''.join(map(nibbles,fs)))
        for k,im in enumerate(fs):
            rgb,_=colors(b,(0,1,2,0)[k]);mask=Image.frombytes('L',im.size,im.tobytes()).point(lambda n:255 if n else 0)
            im.putpalette(bytes(v for c in rgb for v in c));sheet.paste(im.convert('RGB'),(32*k,32*b),mask)
    records.append(pack('>2H',0,0x8000)+bytes(28)+b''.join(contact(k) for k in range(5)))
    blocks=[encode(r) for r in records];(OUT/'field-fittings.lz').write_bytes(b''.join(pack('>H',len(b))+b for b in blocks));sheet.save(OUT/'field-fittings.png')

if __name__=='__main__':main()
