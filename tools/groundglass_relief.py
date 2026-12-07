"""Author Groundglass's world-locked VDP2 terrain and settlement stamp bank.

Projection is identical to display.c: (+u)=(+1,+1/2), (+v)=(-1,+1/2),
height points up. Art is composed once at a scene cut, never during a pan.
"""
from pathlib import Path
import math, random, struct
import numpy as np
from PIL import Image, ImageDraw
from cel_codec import encode_min, decode
from groundglass_ground import BASE, BIOMES, NAMES, palette, signature
from habitat_art import habitat
from planet_ecology import ECOSYSTEMS, FAMILIES, scenic
from planet_watersheds import mask, material_ramps, pack_strip, stamp_palette

ROOT=Path(__file__).resolve().parents[1]
QA=ROOT/'build/qa/planetfall'
# Bedforms, occupied landscapes, and accent minerals are selected by the dispatch.
# 0-3 dust pavement / salt pan / quarry / floodwash; 4-7 cloister / cracked slate /
# canal / processional steps; 8-11 tidal creek / spawning beds / peat / shell reef.
SITES=[(0,0),(6,2),(8,1),(10,3),(2,4),(5,5),(11,4),(1,6),
       (4,7),(8,8),(2,9),(1,10),(7,11),(9,12),(0,7),(5,6),
       (9,13),(1,14),(6,15),(4,13),(10,16),(3,17),(7,15),(11,18),
       (0,1),(6,2),(11,4),(4,8),(8,10),(2,9),(9,13),(3,14),(5,18),
       (2,0),(7,11),(8,16)]


def bedform(style):
    # Decouple mineral scale from watershed scale. Large periodic folds
    # painted into every terrain tile read as a floating patchwork.
    y,x=np.mgrid[:64,:128];rng=np.random.default_rng(4409+style*311)
    def noise(nx,ny):
        cell=rng.uniform(-1,1,(ny,nx)); fx=x*nx/128;fy=y*ny/64
        ix=fx.astype(int);iy=fy.astype(int);fx-=ix;fy-=iy
        fx*=fx*(3-2*fx);fy*=fy*(3-2*fy)
        return ((1-fy)*((1-fx)*cell[iy,ix]+fx*cell[iy,(ix+1)%nx])+
                fy*((1-fx)*cell[(iy+1)%ny,ix]+fx*cell[(iy+1)%ny,(ix+1)%nx]))
    broad=noise(4,4);small=noise(17,13)
    ripple=np.sin((x/128+(y/64)*(1 if style&1 else -1))*math.tau*3+broad*1.8)
    native=Image.fromarray(np.clip(np.rint(5+1.6*broad+small+.48*ripple),2,9).astype('uint8'))
    grain=np.array(native)
    # Each pair of polylines is a cut and its light-facing lip. Work in
    # clusters, leaving broad areas clear around the silhouette of a unit.
    cuts=(
        (((-6,2),(-3,0),(2,-1),(6,-1)), ((-3,1),(1,0))),       # wind lip
        (((-4,0),(-2,-2),(2,-2),(4,0),(2,2)), ((-3,0),(-1,-1))),
        (((-3,0),(0,-2),(4,0),(2,1),(-2,1)), ((-2,-1),(0,-2),(2,-1))),
        (((-5,-1),(-2,0),(-1,2),(3,2)), ((-4,-2),(-2,-1))),
        (((-4,1),(-1,-1),(3,1)), ((-3,1),(-1,0))),           # chipped inlay
        (((-5,-2),(-3,0),(-1,0),(0,2),(5,3)), ((1,2),(3,2))),
        (((-5,1),(0,-2),(4,0)), ((-2,0),(0,-1),(2,0))),
        (((-5,1),(-1,-1),(4,1),(2,2)), ((0,0),(3,1))),
        (((-5,1),(-2,-1),(2,-1),(5,-2)), ((-1,0),(2,0))),   # braided channels
        (((-3,1),(-3,-1),(0,-2),(3,0),(2,1)), ((-1,-1),(1,-1))),
        (((-5,2),(-2,0),(0,-2),(2,-2)), ((-2,0),(1,0),(3,1))),
        (((-3,0),(-2,-2),(1,-3),(4,-1),(4,0)), ((-1,0),(1,-2),(2,-1))),
    )
    rng=random.Random(2179+style*577)
    for patch in range(6):
        px,py=rng.randrange(128),rng.randrange(64)
        for chip in range(2+(patch&1)):
            x=(px+rng.randrange(-9,10))&127; y=(py+rng.randrange(-5,6))&63
            tone=int(grain[y,x])
            for line,delta in zip(cuts[style],(-2,2)):
                value=max(1,min(11,tone+delta))
                for (ax,ay),(bx,by) in zip(line,line[1:]):
                    n=max(abs(bx-ax),abs(by-ay))
                    for k in range(n+1):
                        grain[(y+ay+round((by-ay)*k/n))&63,(x+ax+round((bx-ax)*k/n))&127]=value
    return Image.fromarray(grain)


class Stamp:
    def __init__(self):
        self.im=Image.new('L',(96,76)); self.d=ImageDraw.Draw(self.im)
    def p(self,u,v,z=0):return (48+u-v,55+(u+v)//2-z)
    def face(self,pts,ink):self.d.polygon([self.p(*a) for a in pts],fill=ink)
    def line(self,pts,ink,w=1):self.d.line([self.p(*a) for a in pts],fill=ink,width=w)
    def slab(self,u,v,w,l,z,h,top=8,front=4,right=5):
        P=((u,v,z+h),(u+w,v,z+h),(u+w,v+l,z+h),(u,v+l,z+h))
        self.face([P[1],(u+w,v,z),(u+w,v+l,z),P[2]],right)
        self.face([P[3],(u,v+l,z),(u+w,v+l,z),P[2]],front)
        self.face(P,top);self.line([P[3],P[2],P[1]],min(15,top+1))
    def oval(self,u,v,z,rx,ry,ink):
        x,y=self.p(u,v,z);self.d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=ink)
    def drum(self,u,v,z,w,h,paint=8):
        x,y=self.p(u,v,z);inner=max(2,w//2)
        self.d.rectangle((x-w,y-h,x+w,y),fill=4);self.oval(u,v,z,w,inner,4)
        self.d.rectangle((x-w+2,y-h,x-w+4,y-1),fill=6);self.d.line((x+w-3,y-h,x+w-3,y),fill=2)
        self.oval(u,v,z+h,w,inner,paint);self.d.arc((x-w,y-h-inner,x+w,y-h+inner),0,160,fill=paint+1)
    def plate(self,r=18):self.slab(-r,-r,r*2,r*2,0,2,6,3,4)
    def shadow(self,r=14):self.oval(6,4,0,r,max(2,r//3),2)


def object_art(k):
    s=Stamp();s.shadow(23)
    if k in (0,1): # insulated habitat blocks with a console/front door, banked solar roof
        s.plate(13);s.slab(-11,-9,20,17,2,10,10,5,7);s.slab(-11,-10,20,16,12,2,8,4,6)
        for i in range(-9,8,4):s.line([(i,-8,15),(i,4,15)],5)
        for i in (-8,-4,0,4):s.line([(i,8,9),(i+2,8,9)],14,2)
        s.slab(1,8,4,3,2,7,7,2,3);s.slab(-8,5,3,3,13,4,10)
        if k==1:s.line([(-9,-7,13),(-9,-7,30)],11);s.line([(-13,-7,28),(-5,-7,28)],13)
    elif k==2: # paired reservoir silos, pressure collars & overhead bypass
        s.plate(15)
        for u,v,h,w in ((-7,-6,16,8),(6,4,13,9)):
            s.drum(u,v,2,w,h,9);s.drum(u,v,h+2,w-2,2,10);s.oval(u,v,h+5,2,1,14)
        s.line([(-8,-6,8),(-8,7,8),(6,7,8)],3,3);s.line([(-8,-6,9),(-8,7,9),(6,7,9)],11)
    elif k in (3,4): # survey rig / loading crane on a pair of foundation runners
        for u in (-9,6):s.slab(u,-13,4,25,0,3,7)
        s.slab(-8,-6,17,15,3,5,8);s.drum(-2,0,8,5,4,9)
        for i in (-5,5):s.line([(i,0,9),(0,-1,31)],7,3)
        if k==4:
            s.line([(-8,-8,21),(1,0,30),(16,2,31)],11,3);s.line([(1,0,20),(16,2,30)],5);s.line([(16,2,30),(16,2,13)],4);s.slab(13,0,6,5,8,4,10)
        else:
            for z in (17,22,27):s.line([(-4,0,z),(4,0,z)],10)
            s.oval(0,0,31,5,2,14)
    elif k in (5,6,7): # solar petals / resonant lens / Iris observatory
        s.plate(14);s.drum(-1,-1,2,10,4,7);s.drum(-1,-1,6,5,9,8)
        if k==5:
            for v in (-9,2):
                s.face([(-13,v,13),(11,v,21),(11,v+8,20),(-13,v+8,12)],12)
                for u in range(-11,12,4):s.line([(u,v,13+(u+13)//3),(u,v+8,12+(u+13)//3)],8)
        else:
            x,y=s.p(-1,-1,21);s.d.ellipse((x-11,y-13,x+11,y+12),fill=4);s.d.ellipse((x-9,y-12,x+9,y+9),fill=11);s.d.ellipse((x-6,y-8,x+6,y+6),fill=3);s.d.ellipse((x-4,y-7,x+3,y+3),fill=12 if k==6 else 5);s.d.point((x-4,y-6),fill=15)
    elif k in (8,9,10,11,12): # votive architecture: arch, colonnade, chime, spire, cloister
        s.plate(14); s.slab(-11,-10,23,20,2,2,9)
        for u,v in ((-9,-8),(8,-8),(-9,7),(8,7)):
            h=18 if k!=11 else 11;s.slab(u-1,v-1,3,3,4,h,10,5,7);s.slab(u-2,v-2,5,5,4+h,2,11)
        if k in (8,9,12):
            for v in (-8,7):
                s.face([(-10,v,21),(-6,v,27),(0,v,32),(7,v,27),(10,v,21),(7,v,21),(3,v,26),(0,v,28),(-4,v,25),(-7,v,21)],10)
                s.line([(-10,v,22),(0,v,32),(10,v,22)],13)
            if k!=8:s.slab(-10,-9,20,18,26,2,8 if k==9 else 12)
        elif k==10:
            s.slab(-10,-9,21,17,22,2,11);s.drum(0,0,12,5,7,10);s.oval(0,0,11,6,2,13)
        else:
            s.drum(0,0,4,8,7,8);s.face([(-5,0,11),(0,0,35),(5,0,11),(0,5,9)],12);s.face([(0,0,35),(0,5,9),(-5,0,11)],9);s.line([(0,0,35),(5,0,11)],14)
    elif k in (13,14,15,16,17,18): # wetland life: clutches, vent, shell bridge, crown, reeds, jaw cairn
        if k==13:
            for u,v,r in ((-6,-6,7),(6,-4,5),(-3,7,8),(6,5,4)):
                s.oval(u,v,2,r+1,r,3);s.oval(u-1,v,4,r-1,r,10);s.oval(u-2,v,6,max(1,r//3),max(1,r//3),13)
        elif k in (14,16,17):
            for i in range(6):
                u=(-11,6,-8,0,7,13)[i];v=(-6,-8,4,2,6,0)[i];h=(13,17,11,25,16,9)[i];s.line([(u,v,0),(u-2,v,6),(u-1,v,h)],4,3)
                if k==14:s.drum(u,v,h,3+i%3,3,9);s.oval(u,v,h+4,2,1,3)
                elif k==16:
                    s.oval(u,v,h,7+i%3,4,5);s.oval(u-1,v,h+2,6,3,10);s.line([(u-4,v,h+4),(u+2,v,h+4)],13)
                else:s.face([(u-1,v,h-6),(u-7,v,h+3),(u-5,v,h-4)],9);s.line([(u,v,h),(u+3,v,h+3)],12)
        else:
            for j in range(6):
                u=-13+j*5;h=8+(7-abs(j*3-7))*(2 if k==18 else 1)
                s.face([(u,-4,0),(u-1,-2,h),(u+3,0,h+2),(u+4,4,2),(u+2,4,0)],8);s.line([(u+3,0,h+1),(u+4,4,2)],12)
    # Tight bounds retain the projected footing; no palette-zero black rectangle.
    return s.im


def pack4(im):
    a=np.asarray(im,dtype=np.uint8);return ((a[:,::2]<<4)|a[:,1::2]).tobytes()


def words(colors):return struct.pack('>16H',*[0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10) for r,g,b in colors])


def casts(site):
    return stamp_palette(site)


def itinerary(site):
    style,signature=SITES[site];rng=random.Random(1193*site+237)
    family=ECOSYSTEMS[site]
    result=[]
    # Two irregular stands frame the opening view, rather than a repeated
    # row on the far bank. Additional clusters continue around the field.
    for u,v in ((78,-8),(65,178),(247,-24),(361,177)):
        u+=rng.randrange(-12,13); v+=rng.randrange(-8,9)
        for obj,du,dv in ((12+family,0,0),(31+family,-23,8),
                          (31+family,24,-7)):
            if obj>=31 and rng.randrange(5)==0: continue
            uu=u+du; vv=v+dv
            x=(200+uu-vv-48)%512;y=(91+(uu+vv)//2-55)%256
            result.append((obj,x,y))
    for i in range(2):
        u=(site*19+75+i*256)%512
        v=-64
        obj=(signature if signature<12 else (7 if signature==12 else 6))
        x=(200+u-v-48)%512;y=(91+(u+v)//2-55)%256
        result.append((obj,x,y))
    # Distribute low terrain furniture in both axes, not on the linear shore.
    for i in range(10):
        u=(site*17+i*53+rng.randrange(-12,13))&511
        v=16+((i*63+site*13)%181)+rng.randrange(-8,9)
        obj=19+BIOMES[site]*4+(i+site)%4
        result.append((obj,(200+u-v-48)&511,(91+(u+v)//2-55)&255))
    return sorted(result,key=lambda a:(a[2]+55)%256)



def main():
    QA.mkdir(parents=True,exist_ok=True);bases=[bedform(i) for i in range(12)]
    stamps=[object_art(i) for i in range(12)]+[scenic(i) for i in range(7)]
    companions=[scenic(i,True) for i in range(7)]
    # Native-resolution source contact sheet, colored with each site's CLUT.
    sheet=Image.new('RGB',(192,7*100),(20,22,24));draw=ImageDraw.Draw(sheet)
    for family,name in enumerate(FAMILIES):
        site=ECOSYSTEMS.index(family);colors=np.asarray(casts(site),dtype=np.uint8)
        for col,stamp in enumerate((stamps[12+family],companions[family])):
            a=np.asarray(stamp); rgb=colors[a].copy();rgb[a==0]=(48,48,48)
            sheet.paste(Image.fromarray(rgb),(col*96,family*100+20))
        draw.text((4,family*100+2),f'{family}: {name}',fill=(240,240,230))
    sheet.save(QA/'groundglass-ecosystems.png')
    preview=Image.new('RGB',(256*3,128*4))
    for i,b in enumerate(bases):
        site=next(s for s,recipe in enumerate(SITES) if recipe[0]==i)
        rgb=np.array(palette(site,2),dtype=np.uint8)[np.asarray(b)]
        preview.paste(Image.fromarray(rgb).resize((256,128),Image.Resampling.NEAREST),((i%3)*256,(i//3)*128))
    preview.save(QA/'groundglass-relief-tiles.png')
    def packed(image):
        src=pack4(image); stream=encode_min(src)
        if decode(stream,len(src))!=src: raise ValueError('terrain cel failed round trip')
        return stream
    tables=122+36*4;blob=bytearray(tables*4)
    def record(i,data):
        if len(blob)&1:blob.append(0)
        struct.pack_into('>I',blob,i*4,len(blob));blob.extend(data)
    for i,b in enumerate(bases):
        for part in range(4):record(i*4+part,packed(b.crop((0,part*16,128,part*16+16))))
    for k,s in enumerate(stamps):record(48+k,packed(s))
    for site,(style,_) in enumerate(SITES):
        entries=itinerary(site);part=bytearray([style,len(entries)])+words(casts(site))
        for obj,x,y in entries:part.extend(struct.pack('>BBH',obj,y,x))
        grade=signature(site) if site<33 else BASE[BIOMES[site]]
        for ramp in material_ramps(site,grade):part.extend(words(ramp))
        record(67+site,part)
    for k in range(12): record(103+k,packed(habitat(k,Stamp)))
    for k,s in enumerate(companions): record(115+k,packed(s))
    material_preview=Image.new('RGB',(256*3,128*12))
    for site in range(36):
        terrain=mask(site)
        grade=signature(site) if site<33 else BASE[BIOMES[site]]
        colors=[palette(site,2)]+material_ramps(site,grade)
        shade=np.asarray(bases[SITES[site][0]].resize((256,128),Image.Resampling.NEAREST))
        rgb=np.asarray(colors,dtype=np.uint8)[terrain,shade]
        material_preview.paste(Image.fromarray(rgb),((site%3)*256,(site//3)*128))
        for strip in range(4):
            src=pack_strip(terrain,strip); stream=encode_min(src)
            if len(src)!=2048 or decode(stream,len(src))!=src:
                raise ValueError('material strip failed round trip')
            record(122+site*4+strip,stream)
    material_preview.save(QA/'groundglass-watersheds.png')
    if len(blob)>=0x1000000: raise ValueError('relief asset exceeds 24-bit bounds')
    (ROOT/'assets/groundglass-relief.bin').write_bytes(blob)
    print(f'{len(blob)} relief bytes, {len(SITES)} sites, 19 landmarks, 12 habitats, 7 scenic companions; preview {QA / "groundglass-ecosystems.png"}')

if __name__=='__main__':main()
