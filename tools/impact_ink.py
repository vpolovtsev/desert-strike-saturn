"""Author nine indexed, isometric ground-wound cels and a linked LZ stream.

Palette indices are material values; zero remains transparent. The PPM preview
is intentionally uncompressed and is only a visual QA artifact.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
from cel_codec import encode, decode

W, H = 32, 16
PALETTES = (
    ((0,0,0),(30,23,19),(69,48,34),(111,82,51),(151,113,68),(177,130,77),(212,160,95),(235,193,127),(0,0,0)),
    ((0,0,0),(27,24,27),(65,57,57),(104,94,88),(147,133,119),(169,151,132),(202,184,158),(226,211,185),(0,0,0)),
    ((0,0,0),(15,31,23),(35,58,39),(58,83,49),(94,111,62),(122,132,71),(155,157,83),(178,177,105),(24,66,53)),
)
# Hand-laid angular fracture plans in native pixel coordinates; increasing
# grades enlarge and deepen each irregular tear, not concentric rings.
PLANS = (
    (((5,7),(10,4),(15,5),(18,8),(15,10),(10,11),(6,9)),
     ((2,8),(7,4),(13,3),(18,5),(23,4),(29,8),(25,11),(20,10),(16,13),(10,11),(5,12)),
     ((1,7),(6,3),(12,4),(17,2),(22,5),(29,4),(31,8),(26,10),(24,14),(17,12),(12,14),(7,11),(3,13))),
    (((6,8),(10,5),(15,6),(19,8),(15,11),(10,10)),
     ((2,7),(8,4),(13,6),(17,3),(23,5),(29,8),(24,11),(19,10),(15,13),(9,11),(4,12)),
     ((1,8),(5,4),(11,6),(15,2),(20,5),(26,3),(31,8),(26,12),(20,10),(17,14),(11,11),(6,14),(3,11))),
    (((6,7),(10,5),(15,6),(19,9),(15,11),(9,10)),
     ((2,8),(7,4),(13,5),(17,3),(22,6),(29,7),(25,11),(19,10),(15,13),(9,11),(4,12)),
     ((1,7),(6,3),(12,5),(16,2),(21,5),(27,3),(31,8),(26,11),(22,14),(16,11),(11,14),(6,11),(3,13))),
)

def paint_poly(pixels, points, value):
    ymin=max(0,min(y for _,y in points)); ymax=min(H-1,max(y for _,y in points))
    for y in range(ymin,ymax+1):
        xs=[]
        for i,(x1,y1) in enumerate(points):
            x2,y2=points[(i+1)%len(points)]
            if y1<=y<y2 or y2<=y<y1:
                xs.append(x1+(y-y1)*(x2-x1)/(y2-y1))
        xs.sort()
        for a,b in zip(xs[::2],xs[1::2]):
            for x in range(max(0,int(a)),min(W,int(b)+1)):
                pixels[y*W+x]=value

def line(pixels, a, b, value):
    x,y=a; tx,ty=b; dx=abs(tx-x); sx=1 if x<tx else -1; dy=-abs(ty-y); sy=1 if y<ty else -1; err=dx+dy
    while True:
        if 0<=x<W and 0<=y<H: pixels[y*W+x]=value
        if (x,y)==(tx,ty): break
        e=2*err
        if e>=dy: err+=dy; x+=sx
        if e<=dx: err+=dx; y+=sy

def wound(biome, grade):
    p=bytearray(W*H); outline=PLANS[biome][grade]
    # A broken, offset fan of spoil lies down-right of the upper-left light.
    dx,dy=((3,2),(2,2),(1,2))[grade]
    fan=[(x+dx,y+dy) for x,y in outline]
    paint_poly(p,fan,5)
    paint_poly(p,outline,6)
    # Shadow sits inside the lit lip; exposed floor is irregularly offset.
    inner=[(x+(1 if x<16 else -1),y+1) for x,y in outline]
    paint_poly(p,inner,2)
    floor=[(x+(2 if x<16 else -2),y+2) for x,y in outline]
    paint_poly(p,floor,3 if grade<2 else 1)
    # Material-specific shattered edges and directional facets.
    if biome==0:
        for a,b in (((8,7),(13,5)),((17,7),(21,9)),((11,10),(15,12))): line(p,a,b,4)
        line(p,(7,6),(13,4),7)
        for q in ((4,12),(25,5),(27,12)): p[q[1]*W+q[0]]=5
    elif biome==1:
        for a,b in (((5,6),(11,9)),((12,4),(16,8)),((20,5),(17,9)),((24,9),(19,11))): line(p,a,b,4)
        # Displaced angular paving fragments around the split joints.
        paint_poly(p,[(2,4),(5,3),(7,5),(5,7),(3,6)],5)
        paint_poly(p,[(25,11),(28,9),(30,11),(27,13)],5)
        line(p,(7,4),(12,3),7)
    else:
        for a,b in (((7,6),(11,8)),((13,5),(16,9)),((19,7),(23,9)),((10,10),(14,12))): line(p,a,b,4)
        if grade:
            paint_poly(p,[(14,7),(19,6),(22,8),(20,10),(16,9)],8)
            for a,b in (((8,9),(5,12)),((18,10),(23,12)),((12,8),(10,5))): line(p,a,b,4)
        line(p,(7,5),(12,4),7)
    # Sparse spoil chips preserve a torn silhouette without a circular halo.
    for x,y in ((3,4),(27,5),(29,10),(5,13),(23,13)):
        if (x*3+y+grade+biome)%3==0: p[y*W+x]=5
    return bytes(p)

def pack4(p):
    return bytes((p[i]<<4)|p[i+1] for i in range(0,len(p),2))

def main():
    frames=[wound(b,g) for b in range(3) for g in range(3)]
    decoded=b''.join(map(pack4,frames))
    packed=encode(decoded)
    if len(decoded)!=2304: raise ValueError('unexpected source dimensions')
    if len(packed)>int(1.35*1024): raise ValueError(f'packed stream exceeds target: {len(packed)}')
    if decode(packed,2304)!=decoded: raise ValueError('codec round-trip mismatch')
    out=ROOT/'assets'/'impact-basins.bin'; out.write_bytes(packed)
    preview=ROOT/'build'/'qa'/'aftershock'/'impact-basins.ppm'; preview.parent.mkdir(parents=True,exist_ok=True)
    colors=PALETTES
    rgb=bytearray()
    for i,pix in enumerate(frames):
        palette=colors[i//3]
        rgb.extend(channel for index in pix for channel in palette[index])
    scaled=bytearray()
    for y in range(H*3):
        for x in range(W*3):
            base=((y//H*3+x//W)*W*H+(y%H)*W+x%W)*3
            scaled.extend(rgb[base:base+3])
    preview.write_bytes(f'P6\n{W*3} {H*3}\n255\n'.encode()+scaled)
    print(f'{len(decoded)} decoded bytes; {len(packed)} linked bytes; generated preview {preview.relative_to(ROOT)}')

if __name__=='__main__': main()
