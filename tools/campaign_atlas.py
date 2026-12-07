"""Three native campaign charts. Original astronomical paintings, no outside material.

A fleet record starts with the nine (x,y,clearance) fixes used for both paint
and navigation. Its RGB555 plate uses the title-screen lossless LZ format.
"""
from math import cos, sin, pi, tau
from pathlib import Path
from random import Random
from struct import pack

import numpy as np
from PIL import Image, ImageDraw
from plate_codec import pack as compress

ROOT = Path(__file__).resolve().parents[1]
W, H = 320, 224
# Five story destinations, three contracts, anchorage; order is the saved port ID.
FIX = (
    ((52,90,15),(112,73,16),(171,88,17),(84,129,12),(153,128,15),(217,65,13),(254,121,14),(280,60,18),(16,117,4)),
    ((272,105,15),(236,62,17),(160,61,17),(218,131,12),(177,104,13),(107,87,16),(53,59,14),(57,117,18),(306,131,4)),
    ((66,69,15),(140,55,15),(214,64,17),(73,117,12),(149,99,14),(261,98,14),(291,52,12),(195,128,16),(21,100,4)),
)


def noise(x, y, scale, seed):
    grid = np.random.default_rng(seed).uniform(-1, 1, (97, 97))
    u = x/scale; v = y/scale; i = np.floor(u).astype(int); j = np.floor(v).astype(int)
    a = u-i; b = v-j; a *= a*(3-2*a); b *= b*(3-2*b)
    lo = grid[j%97,i%97]*(1-a)+grid[j%97,(i+1)%97]*a
    hi = grid[(j+1)%97,i%97]*(1-a)+grid[(j+1)%97,(i+1)%97]*a
    return lo*(1-b)+hi*b


def paint(rgb):
    return Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))


def heavens(fleet):
    y,x=np.mgrid[:H,:W]; coarse=noise(x,y,34,317+fleet); grain=noise(x,y,8,91+fleet)
    def layer(base, *pairs):
        a = np.broadcast_to(np.array(base,dtype=float),(H,W,3)).copy()
        for weight, pigment in pairs: a += weight[...,None]*pigment
        return a
    if fleet==0:
        # The Last Mile crosses a cold dust shelf over the flaring limb of a giant.
        ridge=y-(29+.23*x+10*np.sin(x/39)+9*coarse)
        mist=np.exp(-(ridge/20)**2)*np.clip(.53+.44*coarse+.19*grain,0,1)
        radial=np.hypot((x-267)*.77,y-358); alt=radial-236
        rim=np.exp(-np.abs(alt)/3.0); haze=np.exp(-np.abs(alt)/15)
        cloud=(.53+.27*np.sin(alt*.6+.04*x+1.6*coarse)+.16*grain)*(alt<0)
        rgb=layer((6,14,25),(mist,(48,70,78)),(coarse,(5,9,13)),(haze,(20,57,69)),(rim,(99,125,119)),(cloud,(28,38,46)))
    elif fleet==1:
        # Shattered astrolabe in umbra. Diffraction fans extend from a single lost sun.
        dx=x-158; dy=y-195; theta=np.arctan2(dy,dx); rad=np.hypot(dx,dy)
        fan=np.maximum(0,np.cos(theta*21+rad*.014))**19*np.exp(-rad/130)
        mist=np.exp(-((x+1.9*y-378+22*coarse)/63)**2)*(.48+.25*coarse+.13*grain)
        orbit=np.exp(-np.abs(rad-73)/8)
        rgb=layer((14,13,34),(mist,(38,24,65)),(fan,(29,37,50)),(orbit,(53,37,35)),(coarse,(6,4,11)))
    else:
        # Star nursery with stranded plasma filaments, not a dotted star grid.
        axis=y-(97+28*np.sin(x/66+.8)+18*coarse)
        gas=np.exp(-(axis/28)**2)*(.55+.37*coarse+.14*grain)
        edge=np.exp(-np.abs(axis-11*grain)/4)*gas
        knots=np.exp(-((x-32)/125)**2-((y-120)/80)**2)
        rgb=layer((8,12,25),(gas,(25,53,57)),(edge,(28,53,46)),(knots*coarse,(46,12,28)))
    im=paint(rgb); d=ImageDraw.Draw(im); rng=Random(783+fleet*31)
    for i in range((325,162,202)[fleet]):
        x,y=rng.randrange(W),rng.randrange(H); t=rng.randrange(17,90)
        if fleet==0 and y>164:continue
        col=(t,t+7,t+16) if fleet!=2 else (t+6,t+3,t+11)
        d.point((x,y),fill=col)
        if i%67==0:
            d.line((x-2,y,x+2,y),fill=col);d.line((x,y-1,x,y+1),fill=col);d.point((x,y),fill=(177,174,166))
    if fleet==0:
        for k in range(3):
            d.arc((-102+k*5,-72-k*8,394+k*11,172+k*8),197,338,fill=(31,48+k*3,60+k*3))
        for x in range(4,318,8): d.line((x,34,x,35+(x%32==4)*2),fill=(46,59,67))
        for y in range(47,149,10): d.line((3,y,5+(y%30==7)*3,y),fill=(55,73,79))
    elif fleet==1:
        # Part of a huge brass orrery rises from below the dispatch window.
        for r in (61,64,71,82,84,103):
            d.arc((158-r,195-r,158+r,195+r),186,355,fill=(68,56,74) if r!=71 else (104,82,77))
        for k in range(49):
            a=k*tau/96+pi; r=70 if k%4 else 65
            d.line((158+r*cos(a),195+r*sin(a),158+76*cos(a),195+76*sin(a)),fill=(98,81,83))
        for side in (0,1):
            def mirror(x):return W-1-x if side else x
            for h in (40,47,57): d.line([(mirror(2),h+11),(mirror(h-26),33),(mirror(h-19),33)],fill=(59,52,77))
    else:
        # Each tendril branches from a common stalk, with a broken luminous rim.
        for k in range(15):
            rootx=-35 if k<9 else 360; sign=1 if k<9 else -1
            rooty=125 if k<9 else 40; length=rng.randrange(60,141); bend=rng.uniform(-.58,.93)
            points=[]
            for i in range(length):
                t=i/length; xx=rootx+i*sign; yy=rooty+(k%4-1)*4+bend*i+10*sin(t*4+k)*t
                points.append((xx,yy))
                if i>28 and i%15==0:
                    end=(xx+sign*9,yy-6+k%5);d.line(((xx,yy),end),fill=(43,61,65));d.point(end,fill=(95,90,90))
            d.line(points,fill=(33+k%4*5,46+k%5*3,58+k%3*5),width=2 if k%4==0 else 1)
    return im


class Brush:
    """Vector miniatures on a private, supersampled, transparent canvas."""
    S=4
    def __init__(self):
        self.im=Image.new('RGBA',(45*self.S,45*self.S));self.d=ImageDraw.Draw(self.im)
    def coords(self,pts):return [((22+x)*self.S,(22+y)*self.S) for x,y in pts]
    def p(self,pts,col):self.d.polygon(self.coords(pts),fill=col)
    def l(self,pts,col,w=1):self.d.line(self.coords(pts),fill=col,width=max(1,round(w*self.S)),joint='curve')
    def oval(self,x,y,rx,ry,col):self.d.ellipse(self.coords(((x-rx,y-ry),(x+rx,y+ry))),fill=col)
    def arc(self,x,y,rx,ry,a,b,col,w=1):self.d.arc(self.coords(((x-rx,y-ry),(x+rx,y+ry))),a,b,fill=col,width=max(1,round(w*self.S)))
    def native(self):
        return self.im.resize((45,45),Image.Resampling.LANCZOS)


def globe(b,cx,cy,r,mode,light,shade,seed):
    # Ray-lit native miniatures. Surface veins are sampled on the unit sphere, not in screen coordinates.
    s=b.S;y,x=np.mgrid[:45*s,:45*s];nx=(x/s-22-cx)/r;ny=(y/s-22-cy)/r;rr=nx*nx+ny*ny
    nz=np.sqrt(np.maximum(0,1-rr)); lon=np.arctan2(nx,nz);lat=np.arcsin(np.clip(ny,-1,1))
    n=noise(lon*40+seed,lat*55,13,seed)+.42*noise(lon*40,lat*55,5,seed+29)
    v={'band':np.sin(lat*19+lon*1.1+n*1.4),'land':np.tanh(3.2*n),'ice':np.cos(lon*9+lat*12+n),'lava':np.exp(-np.abs(n)*9)*2-1}[mode]
    daylight=np.maximum(0,-.62*nx-.47*ny+.49*nz); limb=np.maximum(0,1-nz)**3
    rgb=np.array(shade)+(np.array(light)-shade)*(daylight**.75*(.77+.22*v))[...,None]
    rgb+=limb[...,None]*np.maximum(0,-nx-ny+.16*nz)[...,None]*np.array([41,48,48]);rgb+=np.maximum(0,-v)[...,None]*daylight[...,None]*[5,0,4]
    fg=paint(rgb).convert('RGBA');fg.putalpha(Image.fromarray(np.uint8(rr<=1)*255));b.im.alpha_composite(fg)


def girder(b,a,c,width,plates):
    x,y=a; u,v=c; dx=u-x;dy=v-y;length=max(1,np.hypot(dx,dy));nx=-dy/length*width;ny=dx/length*width
    b.p([(x+nx,y+ny),(u+nx,v+ny),(u-nx,v-ny),(x-nx,y-ny)],plates[1]);b.l([(x-nx,y-ny),(u-nx,v-ny)],plates[0]);b.l([(x+nx,y+ny),(u+nx,v+ny)],plates[2])
    for i in range(2,int(length),4):
        t=i/length;tt=min(1,(i+3)/length);b.l([(x+dx*t-nx,y+dy*t-ny),(x+dx*tt+nx,y+dy*tt+ny)],plates[0],.65)


def survey(k,b):
    steel=['#a1bec1','#4d6674','#263744']; ember='#f4b671'; glow='#bce9d2'
    if k==0: # Eleven lit homesteads on a terraformed terminator.
        globe(b,0,0,13,'land',[205,142,91],[33,36,47],72)
        for x,y in ((-6,7),(-2,6),(0,7),(2,4),(4,5),(5,1),(8,0),(8,-3),(6,-5),(3,8),(1,9)):b.oval(x,y,.65,.5,ember)
    elif k==1: # Air tankers tethered to a toll yoke.
        girder(b,(-12,6),(11,-5),1.8,steel)
        for x,y in ((-6,0),(0,-3),(6,-6)):
            b.l([(x-2,y-6),(x+3,y+3)],'#354353',5.8);b.l([(x-2,y-6),(x+2,y+2)],'#bad0c8',4);b.l([(x,y-3),(x+1.5,y-.5)],'#bd794e',4)
        girder(b,(-10,4),(-6,11),1.2,steel);b.oval(-9,5,1,1,glow)
    elif k==2: # The Open Band: gigantic offset parabolic reflector.
        b.p([(-14,-7),(-6,-10),(7,-7),(14,-1),(7,5),(-1,5),(-9,1)],'#aac5bd');b.p([(-13,-7),(-7,-6),(4,0),(13,-1),(6,4),(-1,4),(-9,0)],'#536d76');b.l([(-13,-7),(0,0),(12,-1)],'#eee0bb');b.l([(-9,-5),(0,-11),(8,-2)],'#648c93');b.oval(0,-11,1.2,1.2,ember);girder(b,(2,4),(0,12),1.7,steel);b.l([(-5,12),(6,10)],ember,2)
    elif k==3: # A stranded survey capsule, cut thermal foil and a blinking boom.
        b.p([(-10,-3),(-4,-6),(4,-4),(9,2),(5,6),(-2,6),(-8,2)],'#6b8490');b.p([(-9,-3),(-3,-5),(4,-2),(1,1),(-5,1)],'#d1cdc0');b.l([(-6,1),(0,4),(7,2)],ember,2);b.l([(3,-3),(5,-9),(10,-10)],steel[0]);b.l([(-7,2),(-9,8),(-11,8)],steel[1]);b.oval(1,-2,2,1,'#2c5463')
    elif k==4: # A broken freight train of sealed canisters.
        for x,y in ((-9,-4),(-3,-1),(4,2),(11,4)):
            b.p([(x-4,y),(x-2,y-4),(x+4,y-3),(x+4,y+2),(x,y+4)],'#73544c');b.p([(x-4,y),(x-2,y-4),(x+4,y-3),(x+1,y)],'#d6ab76');b.l([(x+2,y-2),(x+1,y+3)],steel[0],1.3)
    elif k==5: # Twin weather balloons with an exposed receiver slung below.
        globe(b,-5,-4,7,'band',[211,232,202],[31,53,57],16);globe(b,5,-2,5,'band',[199,143,103],[48,40,47],12);b.l([(-9,1),(0,10),(7,1)],steel[0]);b.l([(-1,2),(0,9)],steel[1]);b.p([(-3,8),(3,8),(2,12),(-2,12)],ember)
    elif k==6: # Needle Exchange cargo elevator inside an angled planar sail.
        b.p([(-12,4),(-1,-10),(12,-7),(4,-1)],'#456775');b.p([(-10,7),(3,2),(12,-4),(4,10)],'#94725c');girder(b,(-11,9),(10,-9),.9,steel);b.l([(-11,4),(-1,-9),(11,-7)],'#99c3bf');b.l([(4,9),(11,-3)],ember)
    else: # An accretion disc cuts in front of the occluding Iris.
        b.oval(0,0,12,12,'#9b614d');b.oval(0,1,10.8,10.8,'#0e1721');b.arc(0,0,12,12,179,338,'#ffdf9f',1.5);b.l([(-17,3),(-6,1),(5,-1),(17,-4)],'#b77451',2.8);b.l([(-16,2),(3,-1),(15,-4)],'#ffe2aa',.85)


def facet(b,x,y,rx,ry,tilt=0,c=0):
    inks=(('#c2e9ef','#6c9aba','#4e568b','#dad3e5'),('#f2cba4','#9c7392','#5c4676','#f8dfc0'),('#a3c3fb','#7c77bb','#433e78','#ded6fa'))[c]
    top=(x+tilt,y-ry);bottom=(x-tilt*.4,y+ry);left=(x-rx,y-ry*.14);right=(x+rx,y+ry*.08);spine=(x+.18*rx,y+ry*.01)
    b.p([top,right,bottom,left],inks[2]);b.p([top,left,spine],inks[0]);b.p([top,spine,right],inks[1]);b.p([left,bottom,spine],inks[1]);b.l([left,top,right],inks[3],.65)


def crown(k,b):
    brass='#b69b77'; bright='#f5ddb3'; shade='#5d4d69'
    if k==0:
        facet(b,0,0,8,13,4);facet(b,-7,4,4,7,-1,2);b.l([(-11,6),(-3,9),(8,4),(11,0)],brass,1.2)
    elif k==1:
        for x,y,r in ((-6,2,8),(4,-3,10)):
            b.oval(x,y,r,r,'#524361');b.arc(x,y,r,r,122,332,bright,1.8);b.arc(x,y,r-2,r-2,188,300,'#929dcc',1);b.l([(x-4,y+1),(x+3,y-4)],'#bca6c9',1.3)
        b.l([(-9,10),(6,9),(13,-5)],brass)
    elif k==2: # Empty seat, broken halo, backlit ribbed stone.
        b.arc(0,-1,13,13,189,329,brass,1.4);b.p([(-11,-4),(-7,0),(-6,7),(0,11),(7,6),(9,-4),(12,-8),(11,7),(1,14),(-10,10)],'#7a668a');b.l([(-10,-3),(-7,7),(0,11),(8,6),(10,-6)],bright,1.2);facet(b,-7,-4,3,7,-2,2);facet(b,9,-5,3,7,1,0)
    elif k==3:
        for x,y,r in ((-6,3,7),(2,-3,9),(8,2,5)):
            b.p([(x,y-r),(x+2,y+1),(x+3,y+r*.55),(x-3,y+r*.55)],'#ac9baa');b.l([(x,y-r),(x-2,y+r*.4)],bright,.8);b.oval(x,y+r*.45,3,1.3,brass)
    elif k==4: # Hanging bell and clapper, held off the rim by a fork.
        b.l([(-10,4),(-7,-7),(0,-11),(7,-8)],brass,1.6);b.p([(-8,4),(-5,0),(-4,-5),(1,-7),(5,-4),(6,0),(9,3)],'#87779b');b.l([(-8,4),(2,5),(9,3)],bright,1.5);b.oval(1,7,2,2,brass);b.l([(-4,-3),(-6,1)],'#dfc7c3',1.1)
    elif k==5:
        facet(b,-6,-1,5,12,-2,1);facet(b,6,0,5,12,2,0);b.arc(0,0,14,6,17,181,bright);b.arc(0,0,13,5,192,342,shade);b.oval(0,1,1.7,1.7,'#c0f6e9')
    elif k==6: # An inhabited glass reliquary suspended in three slings.
        b.l([(-10,-5),(0,-12),(10,-5),(8,7),(0,12),(-8,7),(-10,-5)],brass,1.3);facet(b,0,0,7,9,0,2);b.oval(0,-2,2,2,'#f3d6bd');b.l([(-2,5),(0,1),(2,4)],'#e1ba9d',1.2)
    else: # Regent's crown in eclipse.
        b.oval(0,-1,11,11,'#2d203e');b.arc(0,-1,12,12,185,348,'#facf9d',1.5);b.p([(-15,-5),(-8,0),(-6,-8),(0,0),(7,-11),(8,-1),(14,-6),(10,8),(0,12),(-11,7)],'#665074');b.l([(-15,-5),(-8,1),(-6,-7),(0,1),(7,-10),(8,0),(14,-6)],bright,1.3);b.l([(-9,7),(0,10),(10,6)],brass,2);facet(b,0,5,2.2,3,0,1)


def brood(k,b):
    pearl='#e1dfb6'; coral='#ce8496'; kelp='#579484'; deep='#354555'
    if k==0: # Comb jelly; alternating rows of cilia visible at one-to-one.
        globe(b,0,-1,10,'ice',[154,197,164],[37,45,58],83)
        for x in (-7,-3,2,6):b.l([(x,5),(x+1,9),(x-2,12),(x-1,14)],kelp,.85)
        for i in range(5):b.oval(-6+i*2,-5+i*.45,.85,.75,pearl)
    elif k==1:
        globe(b,0,0,12,'ice',[172,203,214],[39,43,62],44);b.l([(-10,-6),(-4,-4),(-2,1),(2,3),(3,7),(9,8)],'#3b5666',2.4);b.l([(-9,-6),(-3,-3),(-1,1),(3,3),(4,7),(8,8)],'#9dd5c9',.7)
    elif k==2: # A listening machine, lodged between the jaws of the brood.
        b.oval(0,0,8,8,'#182332');b.arc(-1,0,13,11,92,269,coral,3);b.arc(1,1,13,11,279,73,kelp,3)
        for s in (-1,1):
            for i in range(4):b.p([(s*(10+i%2),-7+4*i),(s*5,-6+4*i),(s*10,-4+4*i)],pearl)
        b.oval(0,0,3.1,3.1,'#486366');b.oval(-.5,-.6,1.5,1.2,'#b5e3c7')
    elif k==3:
        for x,y,r in ((-4,3,5),(2,4,5),(-5,-3,4),(2,-4,5),(7,0,3)):
            b.oval(x,y,r,r+1,deep);b.oval(x-1,y-1,r*.68,r*.72,'#83a998');b.oval(x-2,y-2,1.4,1.1,pearl)
        b.arc(0,0,10,10,12,169,coral,1.6)
    elif k==4:
        globe(b,0,0,11,'land',[167,126,148],[46,36,57],49);b.p([(-9,8),(-4,0),(-1,1),(1,-4),(4,-2),(9,-6),(3,4),(0,4),(-2,8)],deep);b.l([(-8,8),(-4,1),(-1,2),(1,-3),(4,-1),(9,-6)],pearl,.9);b.l([(5,-9),(9,-13),(12,-11)],coral,1.4)
    elif k==5:
        for x,y,r,c in ((-6,-2,5,kelp),(5,2,5,coral)):
            b.oval(x,y,r,r,c);b.oval(x-1,y-1,2,1.8,pearl)
            for j in (-1,1):b.l([(x+j*2,y+3),(x+j*4,y+7),(x+j*3,y+10)],c,.9)
        b.l([(-6,-7),(-3,-10),(1,-8),(3,-5)],kelp,.8)
    elif k==6:
        b.p([(-10,6),(-9,0),(-6,-6),(-1,-10),(7,-8),(10,-2),(5,4),(-1,8)],'#826c82');
        for i in range(4):b.arc(-3+i,-1+i,8-i,8-i,170,347,pearl if not i else coral,1)
        b.l([(-9,7),(-2,9),(6,4),(9,0)],kelp,1.4)
    else: # An anemone with a black throat. Unequal lobes curl toward rather than radiate out of the mouth.
        for i in range(13):
            a=i*tau/13; r=12+(i*5%4); pts=[(8*cos(a-.18),7*sin(a-.18)),(r*cos(a+.12),r*.82*sin(a+.12)),((r+1)*cos(a+.37),(r+1)*.82*sin(a+.37)),(9*cos(a+.21),8*sin(a+.21))];b.p(pts,kelp if i%3 else coral)
        b.oval(0,0,8,6,'#192335');b.arc(0,0,8,6,155,340,pearl,1.2);b.oval(2,-1,2.4,1.2,'#674b66')


def main():
    qa=ROOT/'build/qa/atlas';qa.mkdir(parents=True,exist_ok=True)
    records=[]; silhouettes=set()
    for fleet,style in enumerate((survey,crown,brood)):
        im=heavens(fleet)
        for k,(x,y,r) in enumerate(FIX[fleet][:-1]):
            b=Brush();style(k,b);sprite=b.native()
            mask=sprite.getchannel('A').point(lambda a:255 if a>=128 else 0)
            if not mask.getbbox(): raise ValueError(f'{fleet}:{k} has no visible destination')
            mask=mask.crop(mask.getbbox())
            key=mask.size,mask.tobytes()
            if key in silhouettes: raise ValueError(f'{fleet}:{k} repeats a destination silhouette')
            silhouettes.add(key)
            im.paste(sprite,(x-22,y-22),sprite)
        q=im.quantize(colors=192,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
        pal=np.zeros((256,3),dtype=np.uint16); used=np.array(q.getpalette(),dtype=np.uint16).reshape(-1,3);pal[:len(used)]=used>>3
        words=0x8000|pal[:,0]|(pal[:,1]<<5)|(pal[:,2]<<10)
        plate=compress(words.astype('>u2').tobytes(),q.tobytes()); header=b''.join(pack('>HBB',*fix) for fix in FIX[fleet]); rec=header+plate; records.append(rec+b'\0'*(-len(rec)%4))
        paint((pal[np.asarray(q)]*255+15)//31).save(qa/f'plate-{fleet}.png')
    offsets=[12,12+len(records[0]),12+len(records[0])+len(records[1])];bank=pack('>3I',*offsets)+b''.join(records)
    (ROOT/'assets/route-atlas.bin').write_bytes(bank); print('Chart records',list(map(len,records)),'atlas',len(bank),'bytes')

if __name__=='__main__':main()
