"""Two original 320x224 VDP2 shots: a terminator sunrise and the Black Iris corona.
Polar clouds/continents are lit on a sphere; the accretion stream is lensed around an eclipse.
Run with Python, NumPy, Pillow and OpenCV. Ships and architecture are live VDP1, not baked.
"""
from pathlib import Path
import math, struct
import cv2
import numpy as np
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]; W,H=320,224
y,x=np.mgrid[:H,:W]; rng=np.random.default_rng(481517); n=rng.random((256,256)).astype('float32')

def noise(u,v):
    return cv2.remap(n,np.asarray(u+v*0,dtype='float32'),np.asarray(v+u*0,dtype='float32'),cv2.INTER_CUBIC,borderMode=cv2.BORDER_WRAP)

def fbm(u,v):return .55*noise(u,v)+.24*noise(2.01*u+19,2.03*v-17)+.135*noise(4.09*u,4.13*v)+.075*noise(8.1*u+9,8.2*v+9)

def tint(color,level):return np.asarray(color)*np.asarray(level)[...,None]

def sky(warm=False):
    f=fbm(x/34,y/31);t=fbm(x/70+80,y/50)
    ribbon=np.exp(-((y-.20*x-41-19*np.sin(x/66))/19)**2)
    arr=tint((5,8,18),1)+tint((22,36,59) if not warm else (49,19,30),ribbon*f*f*1.3+np.maximum(t-.4,0)*.4)
    for i in range(290):
        a,b=rng.integers(W),rng.integers(H); val=rng.uniform(31,165); col=rng.choice([(0.77,.84,1),(.9,.87,.74),(1,.78,.66)])*val
        arr[b,a]+=col
        if i%39==0 and 1<=b<H-1 and 1<=a<W-1:
            arr[b-1:b+2,a]+=col*.19;arr[b,a-1:a+2]+=col*.19
    return arr

def departure():
    a=sky(); xx=(x-119)/260; yy=(y-386)/260; r=np.hypot(xx,yy);d=(r-1)*260
    a+=tint((36,111,171),np.exp(-np.maximum(d,0)/5.8)*.85)
    z=np.sqrt(np.maximum(0,1-r*r));lon=np.arctan2(xx,z+.0001);lat=np.arcsin(np.clip(yy,-1,1))
    u=lon*11+24;v=lat*15+74; land=fbm(u,v); clouds=np.clip((fbm(u*2+9,v*3+land*5)-.48)*3.6,0,1)
    li=np.clip(.67*xx-.52*yy-.33*z+.13,0,1.12);terminator=np.clip((li-.28)*3,0,1)
    sea=tint((23,78,117),.29+li*.70); soil=tint((103,125,99),land*.78+.18); surf=np.where((land>.56)[...,None],soil,sea)
    surf=surf*(1-clouds[...,None])+tint((203,217,211),clouds)
    surf=surf*(.15+.8*terminator[...,None])+tint((4,11,22),1-terminator)
    coast=np.exp(-abs(land-.56)*66)*np.maximum(noise(u*19,v*23)-.56,0)*3.1
    surf+=tint((235,151,67),coast*(1-terminator))
    surf+=tint((37,97,156),np.exp(-abs(d)/6)); a=np.where((r<=1)[...,None],surf,a)
    sx,sy=264,169; ds=np.hypot(x-sx,y-sy); flare=np.exp(-ds/12)+.43*np.exp(-abs(y-sy)/1.4-abs(x-sx)/36)
    a+=tint((253,148,75),flare);return a

def iris():
    a=sky(True);dx=x-214;dy=y-83;r=np.hypot(dx,dy);ang=np.arctan2(dy,dx)
    wob=fbm(9*np.cos(ang)+r/46+27,9*np.sin(ang)+r/52+91);halo=np.exp(-abs(r-29)/(6+wob*12));rays=np.maximum(0,np.sin(ang*41+wob*17))*.27+.74
    a+=tint((220,82,40),halo*rays)+tint((123,82,52),np.exp(-abs(r-29)/3))
    # Dust lanes bend over the far pole, then cross the near equator.
    for far in (True,False):
        curve=dy-.13*dx+(25 if far else -4)*np.exp(-(dx/36)**2); width=2.3+abs(dx)*.029
        gas=np.exp(-(curve/width)**2)*np.exp(-abs(dx)/89)
        grit=.4+.95*fbm(dx/13+122,curve*1.6+31)
        a+=tint((248,145,61),gas*grit)+tint((221,196,130),gas*gas*grit*.60)
        if far:
            a=np.where((r<28)[...,None],tint((9,7,17),1)+tint((38,16,35),np.exp(-(28-r)/3.1)),a)
    return a

def encode(name,a):
    a[:23]=0;a[187:]=0
    im=Image.fromarray(np.uint8(np.clip(a,0,255))).quantize(colors=112,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    out=bytearray(); pal=im.getpalette()+[0]*768
    for i in range(256):
        r,g,b=pal[3*i:3*i+3];out+=struct.pack('>H',0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10))
    # Row-bounded LZ: offsets address rendered pixels, not bytes. The SH-2
    # decodes straight to the strided bitmap; no dictionary or scratch image.
    pix=im.tobytes(); table={}
    for row in range(H):
        i=row*W; end=i+W; literals=bytearray()
        def flush():
            if literals: out.append(len(literals)-1);out.extend(literals);literals.clear()
        while i<end:
            key=pix[i:i+4]; length=0; start=i
            for prev in reversed(table.get(key,())):
                if i-prev>65535:break
                limit=min(end-i,130);n=0
                while n<limit and pix[prev+n]==pix[i+n]:n+=1
                if n>length: length,dist=n,i-prev
                if n==limit:break
            if length>=4:
                flush();out.extend((128+length-3,dist>>8,dist&255));i+=length
            else:
                literals.append(pix[i]);i+=1
                if len(literals)==128:flush()
            for j in range(start,i):
                entries=table.setdefault(pix[j:j+4],[]);entries.append(j)
                if len(entries)>8:del entries[0]
        flush()
    (ROOT/'assets'/f'{name}.lz').write_bytes(out)
    qa=ROOT/'build/qa';qa.mkdir(parents=True,exist_ok=True)
    im.save(qa/f'{name}-plate.png');print(name,len(out))

if __name__=='__main__':
    encode('slipway',departure());encode('iris',iris())
