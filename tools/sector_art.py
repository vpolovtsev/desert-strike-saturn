"""Bake the original Signal Run navigation plate. Python 3 + Pillow; no outside art."""
from math import sin, cos, sqrt, atan2, asin, exp, pi, floor
from pathlib import Path
from random import Random
from struct import pack
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
W, H = 320, 224
rng = Random(1977)
grid = [[rng.random() for _ in range(128)] for _ in range(128)]

def noise(x, y):
    i, j = floor(x), floor(y)
    u, v = x-i, y-j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    a, b = grid[j % 128], grid[(j+1) % 128]
    return ((1-v)*(a[i%128]*(1-u) + a[(i+1)%128]*u) + v*(b[i%128]*(1-u) + b[(i+1)%128]*u))

def rgb(values): return tuple(int(max(0, min(255, k))) for k in values)

im = Image.new('RGB', (W, H))
p = im.load()
for y in range(H):
    for x in range(W):
        f = noise(x/70, y/70) + .45*noise(x/22, y/22) + .18*noise(x/9, y/9)
        ribbon = exp(-abs(y-158+.31*x-16*sin(x/90))/26)
        a = max(0, f-.44)*ribbon
        p[x, y] = rgb((5+34*a, 11+38*a, 24+57*a))
d = ImageDraw.Draw(im)
for i in range(520):
    x, y = rng.randrange(W), rng.randrange(H)
    l = rng.choice([34, 45, 61, 87, 117, 154]); c=(l-7,l,l+14)
    d.point((x,y), fill=c)
    if i < 9:
        d.line((x-2,y,x+2,y),fill=(40,61,89)); d.line((x,y-2,x,y+2),fill=(40,61,89)); d.point((x,y),fill=(191,217,236))
# Star-fix crosses, marginal scales, faint curving orbital ephemerides.
for x in range(8,W,24):
    for y in range(10,H,24):
        d.line((x-1,y,x+1,y),fill=(23,39,52)); d.point((x,y-1), fill=(23,39,52))
for n in range(3):
    d.arc((-68-n*22,4-n*18,306+n*30,161+n*25),184,347,fill=(29,46,60))
for x in range(4,W-4,5): d.line((x,3,x,5+(x%25==4)*2),fill=(48,69,79))

def sphere(cx,cy,r,base,mode,seed):
    for y in range(max(0,cy-r-2),min(H,cy+r+3)):
        for x in range(max(0,cx-r-2),min(W,cx+r+3)):
            a, b = (x-cx)/r, (y-cy)/r
            dist = a*a+b*b
            if dist >= 1:
                if dist < (1+1.15/r)**2 and a+b<.8:
                    p[x,y] = rgb([v*.39+20 for v in base])
                continue
            z=sqrt(1-dist); lon, lat=atan2(a,z),asin(b)
            u,v=lon*3.1+seed, lat*3.1+seed*2
            f=noise(u,v)+.47*noise(2.7*u,2.7*v)+.25*noise(6*u,6*v)
            if mode=='gas':
                f=.6+.2*sin(lat*17+2*f+a)+.2*sin(lat*54+5*f+a)+.14*noise(4*u,4*v)
            elif mode=='moon':
                f=.69+.29*f
                for dx,dy,rad in [(-.43,-.27,.23),(.14,.21,.36),(-.38,.48,.15),(.28,-.56,.13)]:
                    q=((a-dx)**2+(b-dy)**2)/rad**2
                    if q<1.15: f+=.24 if q>.75 else -.27+.2*(b-dy)/rad
            else: f=(.45+f*.52 if f<.88 else .99+f*.15)
            light=max(0,-.69*a-.55*b+.41*z)
            rim=(1-z)**3 * (.6+.4*light)
            p[x,y]=rgb([k*f*(.11+light*.94)+rim*(k*.52+36)+ambient for k,ambient in zip(base,(3,7,15))])

# Eight destinations; the approach below them shows the curvature of home.
sphere(40,439,270,(56,123,149),'rock',21)
sphere(64,84,15,(231,135,67),'rock',3)
sphere(159,63,17,(131,194,215),'gas',11)
sphere(109,126,10,(156,154,151),'moon',5)
sphere(218,124,12,(196,124,159),'rock',7)
# Ring passes behind the terminator and back in front of the near hemisphere.
def rings(front):
    for rad in range(25,38):
        if rad in (29,34,35): continue
        l=(.45+.25*sin(rad*2.7))*(1.25 if front else .79)
        pts=[]
        for step in range(121):
            t=step*pi/120+(0 if front else pi); a,b=rad*cos(t),rad*.23*sin(t)
            pts.append((264+a*.957+b*.29,73-a*.29+b*.957))
        d.line(pts,fill=rgb([l*k for k in (175,192,148)]))
rings(False); sphere(264,73,21,(130,194,143),'gas',9); rings(True)

# A broken freighter, a bright relay station, and a rust-red outpost.
# Their silhouettes stay within the route-clearance radii in sector.c.
d.polygon([(34,124),(39,119),(48,120),(53,124),(50,129),(42,131),(38,128)],
          fill=(58,68,73), outline=(142,155,151))
d.line([(37,124),(48,126),(51,124)], fill=(218,171,102), width=2)
d.line([(42,119),(40,115)], fill=(154,164,161), width=2)
d.line([(45,127),(48,132)], fill=(99,113,117), width=2)
d.ellipse((198,69,208,79), fill=(68,114,128), outline=(164,220,222))
d.polygon([(203,63),(205,70),(203,74),(201,70)], fill=(157,209,215))
d.polygon([(203,85),(205,78),(203,74),(201,78)], fill=(94,167,178))
d.line((193,74,213,74), fill=(166,213,209), width=2)
d.rectangle((201,72,205,76), fill=(243,222,151))
sphere(286,121,8,(210,102,76),'rock',17)
d.line((277,117,282,119), fill=(173,184,173), width=2)
d.line((290,124,295,127), fill=(116,131,134), width=2)
d.ellipse((283,118,286,121), fill=(250,199,124))

# Fixed palette, simple per-scanline packets, directly expandable into strided VDP2 VRAM.
q=im.quantize(colors=144,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
pal=q.getpalette(); data=bytearray()
for i in range(256):
    r,g,b=(pal+[0]*768)[3*i:3*i+3]
    data.extend(pack('>H',0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10)))
pix=q.tobytes()
for y in range(H):
    line=pix[y*W:(y+1)*W]; x=0
    while x<W:
        n=1
        while x+n<W and n<128 and line[x+n]==line[x]: n+=1
        if n>=3:
            data.extend((127+n,line[x])); x+=n
        else:
            start=x; x+=1
            while x<W and x-start<128 and not (x+2<W and line[x]==line[x+1]==line[x+2]): x+=1
            data.append(x-start-1); data.extend(line[start:x])
(ROOT/'assets/sector.rle').write_bytes(data)
qa=ROOT/'build/qa'; qa.mkdir(parents=True,exist_ok=True); q.save(qa/'sector-plate.png')
print(len(data),'packed bytes')
