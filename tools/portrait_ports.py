"""Deterministic native-resolution scenic portrait berth plates."""
from pathlib import Path
import math
import struct

import numpy as np
from PIL import Image, ImageDraw

from plate_codec import pack

ROOT = Path(__file__).resolve().parents[1]
W, H = 320, 224


def vista(kind):
    """Distant terrain seen through the berth: same world, different light."""
    data=(ROOT/'assets'/('mesa.pic','vault.pic','fen.pic')[kind]).read_bytes()
    words=np.frombuffer(data[:512],dtype='>u2').astype(np.uint32)
    rgb=np.stack([(words>>shift&31)*255//31 for shift in (0,5,10)],axis=-1)
    pixels=np.frombuffer(data[512:],dtype=np.uint8).reshape(H,W)
    # Reframe and grade the established skyline under each port's local sky.
    boxes=((0,32,205,120),(83,0,306,115),(62,12,315,132))
    plate=Image.fromarray(rgb[pixels].astype(np.uint8)).crop(boxes[kind])
    return np.asarray(plate.resize((320,114),Image.Resampling.BILINEAR),dtype=float)

def scene(kind):
    y0, y1 = 26, 140
    yy, xx = np.mgrid[0:y1-y0, 0:W]
    tops=((6,17,39),(13,12,38),(5,22,29))
    bots=((18,47,68),(39,33,73),(20,53,50))
    t=(yy/(y1-y0))[...,None]
    glow=np.exp(-(((xx-160)/145)**2+((yy-55)/80)**2)*1.3)[...,None]
    arr=np.array(tops[kind])*(1-t)+np.array(bots[kind])*t+glow*np.array((17,16,22))
    land=vista(kind)
    if kind==0: land=land@np.array([[.28,.28,.28],[.18,.28,.32],[.04,.14,.28]])
    elif kind==1: land=land*np.array([.56,.51,.61])
    else: land=land@np.array([[.11,.28,.22],[.28,.58,.40],[.13,.15,.22]])
    arr=arr*.48+land
    im=Image.new('RGB',(W,H),(5,7,17))
    im.paste(Image.fromarray(np.uint8(np.clip(arr,0,255))),(0,y0))
    d=ImageDraw.Draw(im)
    if kind==0:
        # Gas giant: limb-lit atmosphere, spherical falloff, and curved cloud bands.
        yy2,xx2=np.mgrid[33:121,183:281]
        nx=(xx2-232)/44; ny=(yy2-77)/44; rr=nx*nx+ny*ny
        sphere=np.sqrt(np.maximum(0,1-rr))
        bands=np.sin(ny*23+nx*nx*4+np.sin(nx*8+ny*5)*.55)+.38*np.sin(ny*48+nx**2*6)
        sunlight=np.clip(.15+.73*sphere-.5*nx-.35*ny,0,1)
        tex=np.stack((36+54*sunlight+bands*18,75+69*sunlight+bands*14,103+75*sunlight+bands*8),axis=-1)
        tex=tex*(.33+.67*sunlight[...,None])
        patch=np.asarray(im.crop((183,33,281,121))).copy()
        patch[rr<=1]=np.uint8(np.clip(tex[rr<=1],0,255))
        im.paste(Image.fromarray(patch),(183,33))
        d.arc((188,33,276,121),145,295,fill=(173,205,203),width=1)
        # Distant industrial skyline parallax and windows.
        d.polygon([(0,103),(21,92),(35,98),(51,84),(69,97),(84,88),(104,101),(121,92),(146,105),(0,117)],fill=(10,22,36))
        for x,h,w in ((4,18,10),(28,28,12),(48,16,9),(68,31,13),(91,20,9),(110,24,13),(270,24,13),(290,32,11),(309,18,10)):
            d.rectangle((x,111-h,x+w,115),fill=(17,32,45))
            d.rectangle((x+2,112-h,x+w-2,113-h),fill=(47,76,88))
            for wx in range(x+2,x+w-2,4):
                for wy in range(114-h,111,6):
                    if (wx+wy)%3: d.point((wx,wy),fill=(222,158,75))
        # Layered gantry trusses, perspective catwalks, amber work lamps.
        for x in (4,17,33,49,276,292,309,318):
            d.line((x,27,x,124),fill=(73,104,119),width=3)
            d.line((x+2,31,x+2,122),fill=(31,55,70),width=1)
        for a,b,y in ((0,56,43),(0,65,68),(260,320,45),(269,320,72)):
            d.line((a,y,b,y+2),fill=(114,143,145),width=3)
            for x in range(a,b,14): d.line((x,y,x+13,y+2),fill=(64,94,108),width=1)
            for t in range(a,b-5,12):
                d.line((t,y+1,t+11,y+20),fill=(27,49,61),width=3)
                d.line((t,y,t+11,y+19),fill=(89,116,124))
            d.line((a,y-6,b,y-4),fill=(74,93,100))
            for t in range(a,b,8):d.line((t,y-5,t,y),fill=(100,114,112))
        for x,y in ((13,39),(38,64),(286,43),(306,68)):
            d.ellipse((x-2,y-2,x+2,y+2),fill=(255,161,66))
        d.polygon([(0,116),(45,109),(85,116),(136,109),(191,117),(247,108),(320,114),(320,140),(0,140)],fill=(37,47,54))
        d.line((0,119,320,118),fill=(171,160,127),width=2)
        d.polygon([(0,131),(83,125),(158,132),(244,124),(320,130),(320,140),(0,140)],fill=(16,25,36))
        for x in range(4,320,18): d.line((x,136,x+10,135),fill=(212,131,57),width=2)
    elif kind==1:
        # Crescent-eclipsed cratered moon; violet shadows and a warm rim.
        d.ellipse((219,34,279,94),fill=(174,182,214))
        d.ellipse((228,30,284,88),fill=(20,19,49))
        for x,y,r in ((235,49,5),(250,68,3),(266,42,4),(241,80,2),(271,70,2)):
            d.ellipse((x-r,y-r,x+r,y+r),fill=(133,139,179))
            d.arc((x-r,y-r,x+r,y+r),190,325,fill=(227,218,229),width=1)
        d.arc((215,31,282,98),125,285,fill=(236,213,171),width=2)
        # Receding observatory turrets, stained glass, tracery on flanks.
        for side in (0,1):
            x0=0 if side==0 else 246
            for j in range(3):
                x=x0+j*(13 if side==0 else 15); height=42+j*9
                d.polygon([(x,119-height),(x+8,103-height),(x+17,119-height),(x+17,128),(x,128)],fill=(29+j*5,36+j*4,73+j*5))
                d.polygon([(x+3,114-height),(x+8,105-height),(x+13,114-height)],fill=(190,163,119))
                d.line((x+8,117-height,x+8,124),fill=(232,199,142),width=1)
            x1,x2=(5,76) if side==0 else (244,315)
            d.polygon([(x1,136),(x1,73),(x1+34,33),(x2,73),(x2,136)],fill=(38,39,88))
            d.polygon([(x1+7,125),(x1+7,76),(x1+34,45),(x2-7,76),(x2-7,125)],fill=(44,47,111))
            d.line((x1+34,42,x1+34,132),fill=(207,177,127),width=2)
            d.line((x1+4,99,x2-4,99),fill=(179,157,139),width=2)
            for k in range(4):
                xx=x1+13+k*12
                d.line((xx,78,xx+20,98),fill=(104,130,196),width=1)
                d.line((xx,120,xx+20,-4+120),fill=(178,143,192),width=1)
            d.ellipse((x1+28,34,x1+40,46),fill=(255,224,159))
            # A rose window with sixteen individually leaded panes.
            cx,cy=x1+34,72
            for k in range(16):
                a,b=k*math.pi/8,(k+1)*math.pi/8
                def pt(t,r):return (cx+round(math.cos(t)*r),cy+round(math.sin(t)*r))
                d.polygon([pt(a,6),pt(a,16),pt(b,16),pt(b,6)],
                          fill=((84,71,119),(54,88,125),(137,91,119),(45,104,117))[k%4],
                          outline=(129,114,125))
            for r in (4,7,16,18):
                d.ellipse((cx-r,cy-r,cx+r,cy+r),outline=(181,155,113))
            d.polygon([(cx-3,cy),(cx,cy-4),(cx+3,cy),(cx,cy+4)],fill=(220,191,132))
            for u in (x1+6,x1+18,x2-18,x2-6):
                d.line((u,100,u,124),fill=(102,90,129));d.line((u+1,101,u+1,123),fill=(63,78,111))
        d.polygon([(0,126),(55,119),(102,125),(158,119),(210,124),(267,118),(320,126),(320,140),(0,140)],fill=(24,25,48))
        d.line((0,126,320,126),fill=(208,181,132),width=2)
        d.polygon([(37,137),(84,132),(235,132),(283,137),(283,140),(37,140)],fill=(43,39,66))
    else:
        # Deep grotto: irregular layered shell ribs frame jade/violet mist.
        rng=np.random.default_rng(73)
        # Distant foliage silhouettes, stippled spores and firefly glow.
        for x in range(96,225,9):
            y=93+int(7*math.sin(x*.15))
            d.ellipse((x-7,y-9,x+8,y+8),fill=(12,46,44))
            d.line((x,y,x+int(rng.integers(-6,7)),y+18),fill=(22,61,53),width=2)
        for x,y in ((113,63),(202,77),(94,102),(226,51),(80,83),(238,112),(126,43),(190,110)):
            d.ellipse((x-1,y-1,x+1,y+1),fill=(149,242,191))
            d.ellipse((x-3,y-3,x+3,y+3),outline=(70,153,142))
        # Asymmetric arcing ribs; warm rim light and jade underside.
        for side in (0,1):
            for j in range(6):
                offset=j*13
                if side==0: box=(-151+offset,14+offset//3,146+offset,214); angles=(267,88)
                else: box=(174-offset,18+offset//3,471-offset,218); angles=(92,273)
                color=((39,91,76) if j%2 else (61,107,86))
                d.arc(box,*angles,fill=color,width=6 if j==0 else 3)
                d.arc((box[0]+2,box[1]+2,box[2]-2,box[3]-2),*angles,fill=(146,177,128),width=1)
        # Luminous seed lanterns, varied clusters tucked into the ceiling.
        for x,y,s in ((27,72,1),(53,97,0),(291,67,1),(265,103,0),(18,112,0),(304,91,1)):
            d.line((x,y-23,x+2,y-8),fill=(124,158,126),width=2)
            d.polygon([(x,y-9),(x+7*s+4,y),(x+4,y+13),(x,y+18),(x-5,y+12),(x-8,y)],fill=(145,90,55))
            d.ellipse((x-3,y-4,x+4,y+8),fill=(255,195,96))
            d.ellipse((x-6,y-8,x+7,y+12),outline=(123,201,142))
        d.polygon([(0,126),(53,119),(96,125),(131,122),(190,125),(240,119),(320,126),(320,140),(0,140)],fill=(18,43,42))
        d.line((0,127,320,127),fill=(129,172,131),width=2)
        d.polygon([(39,138),(103,132),(216,132),(280,138),(280,140),(39,140)],fill=(31,55,53))
    # Hard clipping is deliberate: no pixels can enter the upper/lower UI bands.
    rgb=np.asarray(im).copy()
    rgb[:26]=(5,7,17); rgb[140:]=(5,7,17)
    return Image.fromarray(rgb)


def rgb555_preview(indices, palette):
    colors=[]
    for i in range(0,768,3):
        r,g,b=palette[i:i+3]
        value=0x8000|(b>>3)<<10|(g>>3)<<5|(r>>3)
        colors.append(((value&31)*255//31,((value>>5)&31)*255//31,((value>>10)&31)*255//31))
    return Image.fromarray(np.asarray(colors,dtype=np.uint8)[np.frombuffer(indices,dtype=np.uint8).reshape(H,W)])

def main():
    stages=[scene(i) for i in range(3)]
    atlas=bytearray(12)
    previews=[]
    for i,im in enumerate(stages):
        q=im.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal=q.getpalette()[:144]
        pal += [0]*(768-len(pal))
        clut=bytearray()
        for j in range(0,768,3):
            r,g,b=pal[j:j+3]
            clut.extend(struct.pack('>H',0x8000|((r>>3))|((g>>3)<<5)|((b>>3)<<10)))
        pixels=q.tobytes()
        # Reconstruct the visible pixels through the exact packed RGB555 CLUT.
        quantized=rgb555_preview(pixels,pal)
        quantized=quantized.crop((0,26,320,140))
        previews.append(quantized)
        record=pack(bytes(clut),pixels)
        if len(atlas)&1: atlas.append(0)
        struct.pack_into('>I',atlas,i*4,len(atlas))
        atlas.extend(record)
    out=ROOT/'assets'/'portrait-ports.lz'; out.parent.mkdir(exist_ok=True)
    out.write_bytes(atlas)
    preview=Image.new('RGB',(320,114*3),(5,7,17))
    for i,im in enumerate(previews): preview.paste(im,(0,114*i))
    p=ROOT/'build'/'qa'/'portrait-ports.png';p.parent.mkdir(parents=True,exist_ok=True);preview.save(p)
    print(f'{out}: {len(atlas)} bytes; preview {p}')
if __name__=='__main__': main()

