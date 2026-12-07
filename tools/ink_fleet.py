"""Original native-resolution, indexed-pixel designs for the fifteen fleets."""
from PIL import Image, ImageDraw
import struct
import ink_survey, ink_votive, ink_brood


def palette(clut):
    words = struct.unpack('>16H', clut)
    rgb = [tuple((w >> s) & 31 for s in (0, 5, 10)) for w in words]
    lum = lambda i: 3*rgb[i][0] + 6*rgb[i][1] + rgb[i][2]
    order = sorted(range(1, 16), key=lum)
    accent = max(range(1,16), key=lambda i: 4*(max(rgb[i])-min(rgb[i])) + lum(i)//10)
    cool=max(order[3:],key=lambda i:2*(rgb[i][1]+rgb[i][2]-2*rgb[i][0])+lum(i)//18)
    return (*[order[j] for j in (0,3,7,12)],accent,order[2],order[9],order[-1],cool)


class Canvas:
    def __init__(self, clut, bearing, key):
        self.im = Image.new('L', (48,40), 0)
        self.d = ImageDraw.Draw(self.im)
        (self.ink,self.shade,self.mid,self.light,self.accent,self.low,
         self.steel,self.glint,self.cool)=palette(clut)
        # Mass travels through the hull instead of translating the whole cel.
        # Feet keep their contact while torsos compress, lunge and settle.
        self.lean=(0,-1,0,1,2,2,1,0,-1,-2,-2,-3,5,3,-5,-1)[key]
        self.spring=(0,0,1,1,0,-1,-1,-1,0,1,0,3,-2,-1,2,1)[key]
        self.bearing = bearing

    def pt(self, p):
        x,y = p
        height=max(0,35-y)
        x+=(self.lean*height+8)//16
        y+=(self.spring*height+8)//16
        if self.bearing == 1:
            return 24+(x-24)*3//4+(y-26)//3, y
        if self.bearing == 2:
            return 48-x, y+(x-24)//5
        if self.bearing == 3:
            return 24-(x-24)*3//4-(y-26)//3, y+(24-x)//6
        return x,y

    def poly(self, points, fill, outline=True):
        p = [self.pt(q) for q in points]
        self.d.polygon(p, fill=fill)
        if outline: self.d.line(p+[p[0]], fill=self.ink)

    def line(self, points, fill=None, width=1):
        self.d.line([self.pt(p) for p in points], fill=self.ink if fill is None else fill, width=width)

    def oval(self, box, fill, outline=True):
        x,y = self.pt(box[:2]); xx,yy = self.pt(box[2:])
        self.d.ellipse((min(x,xx),min(y,yy),max(x,xx),max(y,yy)), fill=fill,
                       outline=self.ink if outline else None)


def pose(n, key, clut, bearing=0):
    c = Canvas(clut,bearing,key)
    # Two independently articulated cycles supply the ten locomotion phases.
    phase = key-1 if 1 <= key <= 10 else 0
    g = (-2,-1,0,1,2,2,1,0,-1,-2)[phase] if key else 0
    h = (-1,-2,-2,-1,0,1,2,2,1,0)[phase] if key else 0
    if key >= 11:
        g,h = ((-1,1),(-2,2),(2,-2),(1,-1),(0,1))[key-11]
    recoil = (0,-2,2,1,0)[key-11] if key >= 11 else 0
    (ink_survey.draw,ink_votive.draw,ink_brood.draw)[n//5](c,n%5,key,g,h,recoil)
    return c.im
