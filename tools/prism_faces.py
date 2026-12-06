"""Bake occupied field shoulders as nine 32x24 RGB555 engraving plates."""
from pathlib import Path
import struct
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
# Each ramp runs from recess through reflected fill to one restrained edge light.
RAMPS = ['242233 363644 514650 705556 89695c 617886 93a5a0 d1ad70',
         '172c39 253e4a 305560 3e7377 61958c 74624d 947359 c6ad75',
         '302730 44333c 59454b 745252 946c5c 555565 7a8287 d2a569',
         '252539 363449 474158 5d526e 75718c 777364 a29275 bdb691',
         '1c2843 2d3855 424969 585c78 67658c 75889c 92969f b3a092',
         '282937 373546 474554 5e596b 77717d 726954 928369 b9a983',
         '1d2936 253c44 2f5054 3c6262 506e69 726479 9c8191 bdac94',
         '1e2c36 2b3e42 3c524f 506253 67725e 4b6871 738c83 b2aa89',
         '282433 3d3444 544354 695260 805f68 776c66 938578 bba88e']

def plate(n):
    im=Image.new('L',(32,24),2); d=ImageDraw.Draw(im)
    def line(p,ink,w=1): d.line(p,fill=ink,width=w)
    def box(p,ink): d.rectangle(p,fill=ink)
    def oval(p,ink): d.ellipse(p,fill=ink)
    if n==0:  # survey cut: descending beds and the cable peg set into rock
        for x,y in ((-4,0),(6,5),(0,14),(18,18)):
            for off,k in ((0,1),(1,3),(3,4)): line([(x,y+off),(x+7,y+off),(x+12,y+off+2),(x+26,y+off+3)],k)
        line([(1,21),(8,16),(19,16),(26,9),(30,9)],1,3); line([(1,20),(8,15),(19,15),(26,8),(30,8)],6)
        for x,y in ((8,15),(26,8)): box((x-1,y-1,x+1,y+1),5);d.point((x,y-1),8)
    elif n==1:  # aqueduct and pressure mains
        for y in (1,12):
            box((0,y,31,y+7),1);box((0,y,31,y+1),5);box((0,y+2,31,y+4),4);line([(0,y+6),(31,y+6)],3)
            for x in (4,20):box((x,y,x+2,y+7),6);line([(x,y),(x,y+4)],7)
        for x in (11,28):box((x,8,x+1,12),5)
        line([(1,20),(13,20),(16,21),(24,21)],4)
    elif n==2:  # fractured abutment, slumped shear blocks
        for x,y in ((-8,1),(6,-2),(22,0),(-3,11),(14,9),(26,17),(6,21)):
            p=[(x,y+4),(x+3,y),(x+11,y+1),(x+13,y+6),(x+8,y+9),(x+1,y+8)]; d.polygon(p,fill=4);line(p[:3],5);line(p[3:],1)
        for x in (6,22):line([(x,2),(x+3,6),(x,9),(x+2,14)],6); d.point((x,2),8)
    elif n in (3,4,5):  # grout and individual architectural inlays
        for y in range(0,24,7):
            line([(0,y),(31,y)],1);line([(0,y+1),(31,y+1)],3)
            for x in range((y%2)*6,32,13):line([(x,y),(x,y+6)],1)
        if n==3:
            for x in (0,16,32):
                for r,k in ((9,3),(7,5),(5,1),(3,4)): d.polygon([(x-r,12),(x,12-r),(x+r,12),(x,12+r)],fill=k)
                line([(x-6,12),(x,6),(x+5,11)],6)
        if n==4:
            for r,k in ((14,3),(12,6),(10,1),(8,4),(5,2),(2,7)):d.ellipse((16-r,12-r,16+r,12+r),outline=k)
            for x,y in ((3,12),(16,1),(28,12),(16,22)):d.point((x,y),8)
        if n==5:
            line([(4,0),(10,5),(8,8),(17,14),(15,17),(25,23)],1,3);line([(5,0),(11,5),(9,8),(18,14)],5)
            for x,y in ((1,15),(14,0),(24,8)): d.polygon([(x,y),(x+7,y+1),(x+2,y+5)],fill=6);line([(x,y),(x+6,y+1)],7)
    else:
        for x,y in ((-3,4),(4,18),(20,0),(24,16)):
            line([(x,y),(x+4,y+2),(x+9,y+2),(x+14,y)],3)
        if n==6:
            for x,y,sz in ((7,6,4),(22,15,5),(3,22,3),(30,3,3)):
                oval((x-sz,y-sz,x+sz,y+sz),1);d.arc((x-sz,y-sz,x+sz,y+sz),175,330,5);oval((x-1,y-2,x+1,y+1),6);d.point((x-1,y-2),7)
        if n==7:
            for x,y in ((1,12),(7,20),(17,8),(24,18),(29,5)):
                for dx,h in ((-3,4),(1,6),(4,3)):line([(x,y),(x+dx,y-h)],4);d.point((x+dx,y-h),6)
            line([(6,11),(11,12),(16,12)],7);line([(20,21),(26,20)],5)
        if n==8:
            for x,y in ((-3,1),(5,4),(14,1),(22,2),(2,15),(13,14),(22,14)):
                d.polygon([(x,y),(x+8,y+1),(x+7,y+4),(x+2,y+8)],fill=3);line([(x+7,y+1),(x+6,y+4),(x+2,y+8)],6);line([(x+7,y+1),(x+6,y+3)],7)
    return im

def marks():
    # All five symbols fit one CLUT. A dark keyline separates them from bright armor.
    colors=[(0,0,0),(2,4,6),(6,24,24),(13,31,29),(31,12,7),(31,22,11),
            (31,31,25),(31,23,4),(31,30,12)]
    tex=bytearray(struct.pack('>16H',0,*[0x8000|r|(g<<5)|(b<<10) for r,g,b in colors[1:]],*([0]*7)))
    rows=(('01110001110','01210001210','01331013310','00133033100','00011011000'),
          ('01111111110','01444444410','00145554100','00014541000','00001410000','00000100000'),
          ('000111000','001666100','016101610','161000161','016101610','001666100','000111000'),
          ('011111110','017777710','017101710','017777710','011111110'),
          ('110000011','181000181','018101810','001181100','018101810','181000181','110000011'))
    for shape in rows:
        im=Image.new('L',(16,8));x=(16-len(shape[0]))//2;y=(8-len(shape))//2
        for j,row in enumerate(shape):
            for i,s in enumerate(row): im.putpixel((x+i,y+j),int(s))
        pix=im.tobytes();tex.extend((a<<4)|b for a,b in zip(pix[::2],pix[1::2]))
    return tex

def main():
    data=bytearray();preview=Image.new('RGB',(96,72))
    for i,ramp in enumerate(RAMPS):
        rgb=[(0,0,0)]+[tuple(bytes.fromhex(c)) for c in ramp.split()]; words=[0]+[0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10) for r,g,b in rgb[1:]]
        data.extend(struct.pack('>16H',*(words+[words[1]]*(16-len(words)))))
        pic=plate(i);pix=pic.tobytes();data.extend((a<<4)|b for a,b in zip(pix[::2],pix[1::2]));pic.putpalette(bytes(v for c in rgb for v in c));preview.paste(pic.convert('RGB'),((i%3)*32,(i//3)*24))
    assert len(data)==3744
    data.extend(marks())
    assert len(data)==4096
    (ROOT/'assets/prism-faces.bin').write_bytes(data);out=ROOT/'build/qa/prism';out.mkdir(parents=True,exist_ok=True);preview.resize((384,288),Image.Resampling.NEAREST).save(out/'plates.png')

if __name__=='__main__': main()
