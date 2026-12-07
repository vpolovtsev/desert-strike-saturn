"""Orthographic outcrops and plant stands. All coordinates/pigments are original.

The foot is at (48,55); indices 1..11 are local value, 12..15 the second
material (snow, sun-facing needles, mineral lip or organ membrane).
"""
from math import sin, cos, exp, atan2, sqrt, pi
from random import Random
from PIL import Image, ImageDraw


def scenic(family, companion=False):
    rng=Random(5171+family*801+companion*43)
    im=Image.new('L',(96,76)); d=ImageDraw.Draw(im)
    def poly(p,c): d.polygon(p,fill=c)
    def ln(p,c,w=1): d.line(p,fill=c,width=w)
    def oval(x,y,rx,ry,c): d.ellipse((int(x-rx),int(y-ry),int(x+rx),int(y+ry)),fill=c)
    def shadow(x,y,r):
        oval(x+4,y+1,r,max(2,r//4),2);oval(x+2,y,r-2,max(1,r//6),1)
    def talus(x,y,w):
        h=max(2,w*.48);shadow(x,y,w//2+1)
        pts=[(x-w*.53,y-1),(x-w*.27,y-h*.83),(x+w*.13,y-h),(x+w*.47,y-h*.42),(x+w*.52,y),(x+w*.11,y+1)]
        poly(pts,5);poly([pts[0],pts[1],pts[2],(x+w*.04,y-h*.38)],9)
        ln([pts[1],pts[2],(x+w*.27,y-h*.7)],12);ln([(x+w*.08,y),(x+w*.33,y-h*.37)],3)
    def massif(x,y,scale,kind):
        # A real 2:1 projection. Neither the foot nor a level stratum is
        # a horizontal screen edge. Front facets occlude those behind.
        phase=rng.random()*4; n=22; step=2
        def vertex(i,j):
            u=(i-n/2)*step; v=(j-n/2)*step
            a=u/21; b=v/18
            wob=.07*sin(a*10+phase)*cos(b*6)+.035*sin(b*17+a*8)
            rr=(abs(a+.21*b)**2.7+abs(b-.11*a)**2.7)**(1/2.7)+wob
            if kind==0:
                h=max(0,1-rr)*59
                h=min(34,max(0,h-3)); h=(int(h/5.5)*4.1+.18*h) if h>4 else h*.7
                h+=max(0,1-rr)*2*sin(a*7-b*3)
            elif kind==2:
                h=max(0, 1-rr)*19+max(0,1-abs(a+.16)*1.2-abs(b-.12)*1.1)*33
                h+=max(0,1-abs(a-.55)*2.2-abs(b+.35)*2)*19
                h+=max(0,1-rr)*4*sin(14*a+3*b+phase)
            else:
                h=max(0,min(1,(1-rr)*4))*(17+4*a-5*b)
                crack=abs(a+.36*b-.07*sin(b*9)-.035*sin(b*26+phase))
                h-=max(0,1-crack*6)*h*.84
                h+=max(0,1-rr)*7*abs(sin(a*6-b*4+phase))
            px=x+(u-v)*scale; py=y+(.5*(u+v)-h)*scale
            return (round(px),round(py)),h
        verts=[[vertex(i,j) for j in range(n+1)] for i in range(n+1)]
        for depth in range(2*n-1):
            for i in range(max(0,depth-n+1),min(n-1,depth)+1):
                j=depth-i; corners=[verts[a][b] for a,b in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                for ids in ((0,1,3),(1,2,3)):
                    points=[corners[k][0] for k in ids]; zs=[corners[k][1] for k in ids]; h=sum(zs)/3
                    if h<.65:continue
                    za,zb,zc,zd=[v[1] for v in corners]; du,dv=(zb-za,zd-za) if ids[0]==0 else (zc-zd,zc-zb)
                    lighting=(2.4+du*.85+dv*.35)/sqrt(4+du*du+dv*dv)
                    noise=rng.random(); tone=round(4+3.8*lighting+noise*1.6)
                    if kind==0:tone+=int(h/4)%3-1
                    elif kind==2 and h>26+7*sin(i*.6+j*.39) and lighting>.32:
                        tone=12+min(3,int(lighting*1.8+noise))
                    elif kind==6:
                        tone=12+int(noise+min(2,lighting*1.5)) if lighting>.85 and h>13 else tone+1
                    poly(points,max(2,min(15,tone)))
        for i in range(12):
            xx=x+rng.uniform(-22,24)*scale; yy=y+rng.uniform(5,12)*scale
            if i%3:talus(int(xx),int(yy),rng.randrange(3,9))
    def pine(x,y,h):
        shadow(x,y,max(4,h//4));ln([(x+1,y),(x-1,y-h*.7)],3,max(1,h//15));ln([(x-1,y),(x-1,y-h*.63)],7)
        # Lowest skirt first. Faceted boughs overlap in depth; small gaps
        # show trunk, sky and the adjacent trees through the canopy.
        for tier in range(7):
            f=tier/7; cy=y-h*(.19+.75*f); rad=h*(.275*(1-f)+.025)
            for twig in range(8):
                a=2*pi*twig/8+(.3 if tier&1 else 0);bx=x+cos(a)*rad*(.82+rng.random()*.27);by=cy+sin(a)*rad*.33+rad*.17
                base=(x+cos(a)*rad*.2,cy-rad*.77)
                ink=(4 if cos(a)>.25 else 8)+(twig+tier)%2
                poly([base,(bx-2,by-2),(bx,by+1),(bx+2,by-1),(x,cy+1)],ink)
                if cos(a)<.45:
                    ln([(bx-2,by-1),((base[0]+bx)/2,(base[1]+by)/2)],12 if tier%3==1 else 10)
                if twig%3==0:d.point((bx,by+2),fill=7)
        ln([(x-1,y-h*.86),(x,y-h),(x+1,y-h+5)],11)
    def grass(x,y,h):
        for i in range(7):
            xx=x+rng.randint(-h,h); hh=rng.randint(max(2,h//2),h); r=rng.randint(2,7)
            ln([(xx,y),(xx+r*.3,y-hh*.63),(xx+r,y-hh)],rng.choice((5,8,9,10)))
            if not i%3:ln([(xx+r,y-hh),(xx+r+2,y-hh-1)],13)
    def umbrella(x,y,h,w):
        shadow(x,y,w//2+3);curve=[(x+1,y),(x-3,y-5),(x+2,y-h*.48),(x-2,y-h+2)]
        ln(curve,3,4);ln([(a-1,b) for a,b in curve],9,2)
        for k in (-1,1): ln([(x+k*6,y+1),(x+k*3,y-2),(x,y-7)],6)
        cy=y-h; hub=(x-2,cy+2);rim=[]
        for i in range(18):
            a=2*pi*i/18; wing=(1 if i%3 else .83);rim.append((round(x+w*cos(a)*wing),round(cy+sin(a)*w*.30-3+2*sin(3*a+.5))))
        for i in range(18):
            a=2*pi*(i+.5)/18; p=rim[i];q=rim[(i+1)%18]
            poly([hub,p,q],(7 if sin(a)<0 else 4)+i%3)
            ln([p,q],12 if sin(a)>.1 else 10)
            if i%2==0:ln([p,((p[0]+hub[0])/2,(p[1]+hub[1])/2-1),hub],13 if i%4==0 else 9)
        oval(hub[0],hub[1]-1,2,1,15)
        for i in (2,5,7):
            a,b=rim[i];ln([(a,b+1),(a-1,b+3+i%3)],6);d.point((a-1,b+4+i%3),fill=14)
    def sail(x,y,w,h,k):
        shadow(x,y,max(3,w//3));root=(x,y);spine=(x+k*w*.35,y-h*.55);tip=(x+k*w,y-h)
        poly([root,(x-k*w*.3,y-h*.3),(x+k*w*.03,y-h*.65),tip,spine],5)
        poly([root,spine,tip,(x+k*w*1.14,y-h*.68),(x+k*w*.7,y-h*.33)],9)
        ln([root,spine,tip],14);ln([(x+k*w*.04,y-h*.62),tip],12)
        for i in range(3):
            f=.27+i*.15;ln([(x+k*w*f*.74,y-h*f),(x+k*w*(f+.24),y-h*(f+.09))],7)
    if family in (0,2,6):
        if companion:
            massif(42,51,.57,family);talus(65,53,14);talus(26,57,8)
        else:massif(46,50,.99,family)
    elif family==3:
        coords=[(21,49,31),(32,46,38),(64,46,36),(79,50,28),(46,54,46),(61,57,29),(28,56,22)] if not companion else [(36,50,24),(53,53,32),(62,55,18)]
        for x,y,h in coords:pine(x,y,h)
        for x,y in ((28,58),(64,60)):grass(x,y,4)
    elif family==4:
        for x,y,h,w in ([(25,47,24,13),(56,43,34,17),(73,51,25,14),(42,55,39,22),(60,57,19,12)] if not companion else [(39,52,19,12),(53,54,27,14),(63,55,12,8)]):umbrella(x,y,h,w)
    elif family==5:
        for x,y,w,h,k in ([(28,46,11,22,-1),(50,48,14,35,1),(63,48,8,24,1),(36,54,15,37,-1),(56,56,10,25,1),(69,58,7,13,1)] if not companion else [(40,53,10,21,-1),(49,55,12,27,1),(59,56,6,12,1)]):sail(x,y,w,h,k)
        for x,y in ((25,54),(45,58),(66,54)):grass(x,y,4)
    else:
        if not companion:
            # Bent trunk, asymmetric wind-pruned crown and exposed dark limbs.
            shadow(41,53,17);ln([(39,54),(37,46),(40,33),(52,23)],4,5)
            for j in range(6):
                x=37+j*5+rng.randrange(-3,3);y=30-int(sin(j*.53)*6)+rng.randrange(-2,3)
                ln([(39,42),(45,32),(x,y)],5,2)
                for k in range(6):
                    xx=x+rng.randrange(-7,7);yy=y+rng.randrange(-3,3)
                    oval(xx,yy,6,4,5);oval(xx-1,yy-2,5,3,rng.choice((8,9,12)));ln([(xx-3,yy-3),(xx,yy-4)],13)
        for j in range(19 if not companion else 13):grass(24+rng.randrange(44),48+j//2,rng.randrange(4,9))
        talus(37,56,10);talus(54,59,7)
    return im
