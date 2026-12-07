"""Groundglass: original indexed VDP1 field paintings, generated offline.

Each panorama is eight adjacent 32x56 panels. Campaign and expedition names
are kept here as the art brief; no game state or save data is authored here.
"""
from pathlib import Path
from math import sin, pi
import struct
from PIL import Image, ImageDraw
from cel_codec import encode, decode
from planet_ecology import scenic_palette

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'build/qa/planetfall'
W, H = 256, 56
NAMES = [
 'Last Light','Vacuum Lease','The Open Band','Dead Reckoning','Night Freight','Weather Eye','Needle Exchange','Black Iris',
 'The First Shard','Glass Witness','Crownless','Votive Watch','The Ninth Bell','Split Canticle','Ransom Glass','Ash Coronation',
 'A Thin Note','Borrowed Breath','Unison','Nursery Tide','Molting Moon','Twin Spores','Shell Crossing','Mouth of Night',
 'Blue Lantern','The Water Train','Aurora Treaty','Names in Glass','The Quiet Bell','No Crown','Small Voices','Pale Ferry','The Second Mouth',
 'Mesa skirmish','Vault skirmish','Fen skirmish']
# Match campaign.c theaterFor, tactics.c tacStart, and skirmish locale.
# This is mechanics, not the independently authored ecosystem map.
BIOMES = [((race + offset) % 3)
          for race in range(3) for offset in (0,1,2,2,0,1,2,0)]
BIOMES += [(race + chapter) % 3 for race in range(3) for chapter in range(3)]
BIOMES += [0,1,2]
# Site-specific architectural vocabulary: dwellings (0), tanks (1), masts
# (2), survey circles (3), ship ribs (4), buoys (5), nets (6), iris (7),
# naves (8), seals (9), shells (10), roots/eggs (11).
MOTIFS = [0,1,2,3,4,5,6,7, 8,9,8,8,9,9,8,7,
          11,10,7,11,10,11,10,7, 2,1,6,8,9,8,11,10,11, 3,8,10]
BASE = [((53,38,36),(175,120,77),(227,177,110)),
        ((35,39,53),(114,120,137),(204,190,167)),
        ((25,44,46),(86,118,105),(166,177,132))]
# Shadow, local stone, grazing light. Ordered by dispatch rather than biome:
# a player should recognize a port before its name is painted on the HUD.
LIGHTS = (
    # Meridian: last sun, coolant station, sea relay, cold drift, iron freight,
    # stormglass, drowned copper, eclipse.
    '382929 AA7652 E0AF78','182F3E 517C89 ADCEBF','1D3332 608D75 BCCE89','292B46 7975A0 C9B6C0',
    '39232B A65746 E49863','262737 727EAA B9B9D4','21372E 718665 CEAE79','202138 5A5978 BD9076',
    # Court: moonstone nave, agate witness pools, broken gold, red watch,
    # rose bell, flooded canticle, malachite exchange, ash-blue coronation.
    '2B2941 887A9A CEBBB9','133541 468D93 AACEC1','3A3025 A79157 D7CA90','3C2435 975F77 D69A94',
    '362B36 A77E78 DCB799','193345 54839B B5C4D2','1E3430 749270 C1C39B','202632 727783 AEBDB2',
    # Choir: peat olive, ferric ribs, fossil blue, night bloom, moonlit mud,
    # sulfur flats, rose shell, black marsh.
    '2C3020 7A874F BAC480','392A21 A27650 D8A66D','253644 638C98 AAC8C2','322440 946684 CAA0B8',
    '1D2D46 596E99 A7AACF','373322 9F904E CBD18C','372E38 997C89 CEB6AA','232B32 586D65 A4B18E',
    # Expeditions: light-bearers, aqueduct, dawn quarry, glass nave, votive
    # gloaming, red court, nursery, brackish crossing, buried teeth.
    '292D43 777F9C D6A773','193B40 4A8D8A A4D2BB','3A252D A76A5F E3A27D',
    '252F44 657F9F BDCEE0','33263B 926A89 D3AE91','393022 9E844F D6BC87',
    '283624 738B61 B9C78A','302F39 787A81 C5AC87','292433 7F596E B79C88',
)
def signature(site):
    raw=bytes.fromhex(LIGHTS[site])
    return raw[:3],raw[3:6],raw[6:9]

def palette(site, material):
    if material==2:
        return scenic_palette(site)
    biome=BIOMES[site]
    if site<33 and material!=1:
        dark,mid,light=signature(site)
        cast=(0,0,0)
    else:
        # Fixed theater pigment for mechanical zones and free skirmishes.
        dark,mid,light=BASE[biome]
        cast=((5,-3,-4),(-7,1,5),(4,0,4))[biome]
    def mix(a,b,t):
        return tuple(max(0,min(248,round((a[k]*(1-t)+b[k]*t+cast[k]+(material-1)*2)/8)*8)) for k in range(3))
    return [(0,0,0)]+[mix(dark,mid,t) for t in (.02,.16,.30,.43,.55,.67,.78,.90)]+[mix(mid,light,t) for t in (.05,.18,.32,.46,.60,.75,.92)]

# Dispatch-specific ground construction, not just a color grade. The entries
# follow NAMES: settlement beds, industrial tracks, relay courses, ice,
# freight rails, buoys, net seams and the Iris; then court and brood sites.
LANE_KIND = [0,1,2,3,1,4,5,6, 7,8,9,7,8,2,9,6,
             10,3,6,10,11,10,11,6, 2,1,0,7,8,9,10,4,11, 0,7,10]

def lane(site):
    kind=LANE_KIND[site]
    im=Image.new('L',(W,H),4)
    d=ImageDraw.Draw(im)
    def line(points, ink=3, width=1):
        # Draw wrapped copies so no joint is cut at the panorama boundary.
        for shift in (-W,0,W):
            d.line([(x+shift,y) for x,y in points],fill=ink,width=width)
    phase=(site*11)%32
    if kind in (0,3,10,11):
        # Distinct meandering sediment, ice, fen channels and roots.
        for k in range(4):
            y=5+13*k+(site%3)
            points=[(x,y+int((2+(kind%3))*sin(2*pi*x/W*(1+k%2)+site*.4+k)))
                    for x in range(-8,W+9,8)]
            line(points,3,2)
            line([(x,v+2) for x,v in points],5)
        if kind in (3,11):
            for j in range(8):
                x=j*32+phase
                y=7+(j*9+site*3)%39
                line([(x-13,y-4),(x-5,y-1),(x,y+3),(x+12,y+6)],2)
                line([(x,y+3),(x+5,y-2),(x+10,y-4)],3)
    elif kind in (1,4,5):
        # Paired haulage tracks, buoy channels or woven cable runs.
        for y in (10+site%4,17+site%4,37-site%3,44-site%3):
            line([(0,y),(W,y)],3,2)
            line([(0,y+2),(W,y+2)],5)
        for j in range(8):
            x=j*32+phase
            if kind==1:
                line([(x,9),(x+5,19)],5,2)
                line([(x+7,35),(x+12,46)],5,2)
            elif kind==4:
                line([(x-8,14),(x,11),(x+8,14),(x,18),(x-8,14)],5)
                line([(x-8,41),(x,37),(x+8,41),(x,45),(x-8,41)],5)
            else:
                line([(x-12,18),(x+12,37)],3)
                line([(x-12,37),(x+12,18)],3)
    elif kind in (2,7,8,9):
        # Different dressed-stone plans with long, offset joints.
        height=(12,14,16,18)[(kind+site)%4]
        pitch=(32,64)[(site//3)%2]
        for row,y in enumerate(range(-height,H+height,height)):
            line([(0,y),(W,y)],3,2)
            if site<33: line([(0,y+2),(W,y+2)],5)
            shift=(phase+(row%2)*(pitch//2))%pitch
            for x in range(-pitch+shift,W+pitch,pitch):
                if kind==8:
                    line([(x,y),(x+8,y+height//2),(x,y+height)],3)
                elif kind==9:
                    line([(x,y),(x+height//2,y+height)],3)
                else:
                    line([(x,y),(x+4,y+height)],3)
    else:
        # Starless door: concentric transverse cut lines, not bright markings.
        for y in (8,13,22,33,42,47):
            line([(0,y),(W,y)],3 if y%2 else 5)
        for x in range(phase, W, 32):
            line([(x,13),(x+8,22),(x+8,33),(x,42)],3)
            line([(x+16,13),(x+8,22)],5)
    if site<33:
        # One roadside relic and its smaller counterpart per eight-panel course.
        # Keep the middle third free of high-frequency detail around unit feet.
        motif=MOTIFS[site]
        for j in range(2):
            x=17+(site*19+j*109)%220;y=(8,47)[j]
            def etch(points,pen):
                line([(x+a,y+b) for a,b in points],pen)
            if motif==7:  # a buried iris, not a navigable portal
                etch([(-13,0),(-8,-4),(5,-4),(12,-1),(6,3),(-7,3),(-13,0)],2)
                etch([(-8,1),(0,-2),(6,0),(-1,2),(-8,1)],7)
            elif motif<8:  # countersunk service trenches, access grates
                etch([(-15,2),(-11,-3),(5,-3),(12,0),(8,4),(-10,4)],2)
                etch([(-12,2),(-9,-1),(4,-1),(9,1)],6)
                for s in range(-7,6,4):etch([(s,1),(s+2,3)],5)
            elif motif<10:  # inset glass fans and an unbroken keystone
                etch([(-15,1),(-6,-4),(0,-5),(7,-3),(14,1),(0,4),(-15,1)],2)
                for s in (-9,0,9):etch([(s,1),(0,-3),(-s,1)],6)
            else:  # ribbed molts washed onto the bank
                etch([(-14,3),(-9,0),(-4,-3),(3,-4),(12,-2),(5,1),(-4,3),(-14,3)],2)
                for s in range(-6,8,4):etch([(s,0),(s+2,-2),(s+4,-1)],6)
    return im

def painting(biome, material, site):
    im=Image.new('L',(W,H),4); d=ImageDraw.Draw(im)
    # Long geological courses continue across panel boundaries and wrap.
    for k in range(-2,9):
        pts=[]
        for x in range(-8,W+9,4):
            y=k*9+int(2*sin(2*pi*x/W*(2+biome))+1.5*sin(2*pi*x/W*5+k))
            pts.append((x,y))
        d.line(pts,fill=3+(k%3),width=3 if material==2 else 2)
        d.line([(x,y-2) for x,y in pts],fill=6,width=1)
    if biome==1:
        # Jointed long ashlar courses, with offset seams and bevels.
        for y in range(0,H,14):
            d.line((0,y,W,y),fill=2,width=2)
            for x in range(-32+(y//14%2)*24,W+32,48):
                d.line((x,y,x+5,y+13),fill=2,width=2)
                d.line((x+2,y+2,x+5,y+11),fill=8)
    elif biome==2:
        # Interlocking silt islands and long channels, rather than noise.
        for j in range(3):
            for x in range(-64+j*31,W+64,95):
                y=6+j*18
                d.polygon([(x,y+5),(x+19,y),(x+48,y+2),(x+67,y+7),(x+43,y+10),(x+12,y+9)],fill=3+j)
                d.line([(x+5,y+5),(x+22,y+2),(x+47,y+4)],fill=8,width=1)
    if material==1:
        # The tactical strip reads as a single uninterrupted inlaid band.
        d.rectangle((0,19,255,36),fill=3)
        d.line((0,19,255,19),fill=11,width=2); d.line((0,36,255,36),fill=11,width=2)
        d.line((0,27,255,27),fill=7,width=2)
        for x in range(0,W,32):
            d.polygon([(x+5,24),(x+13,24),(x+18,28),(x+13,32),(x+5,32),(x+9,28)],fill=9)
    if material==2:
        # Site-authored installations connected by landscape traces.
        kind=MOTIFS[site]
        # Broad cut terraces and paths tie the features into the landscape.
        # Their phase and profile vary by dispatch rather than by panel.
        shift=(site*29)%43
        for n in range(3):
            y=3+n*17+(site+n)%4
            pts=[(0,y),(30+shift,y+3),(57+shift,y+3),
                 (82+shift,y-1),(125+shift,y-1),(151+shift,y+4),
                 (195+shift,y+4),(224+shift,y+1),(256,y+1)]
            d.line(pts,fill=2,width=3)
            d.line([(x,v-2) for x,v in pts],fill=8,width=1)
        for n in range(5):
            x=(site*13+n*47)%256
            y=4+(site*7+n*11)%46
            if kind in (8,9):
                d.polygon([(x-10,y+3),(x-5,y-3),(x+6,y-4),(x+11,y+2),
                           (x+5,y+6),(x-6,y+6)],fill=5,outline=10)
                d.line((x-5,y+3,x+5,y-2),fill=12)
            elif kind in (10,11):
                d.arc((x-12,y-5,x+12,y+7),180,350,fill=10,width=2)
                d.line([(x-11,y+5),(x-4,y+2),(x+3,y+5),(x+11,y+1)],fill=7,width=2)
            else:
                d.polygon([(x-11,y+4),(x-5,y-3),(x+8,y-3),(x+12,y+2),
                           (x+6,y+5)],fill=5,outline=9)
                d.line((x-7,y+2,x+6,y+2),fill=11)
        for index,cx in enumerate((38+(site*7)%30,160+(site*11)%36)):
            cy=16+(site*3+index*13)%22
            d.polygon([(cx-24,cy+8),(cx-13,cy-5),(cx+14,cy-7),(cx+26,cy+2),(cx+13,cy+12),(cx-16,cy+13)],fill=2)
            d.line([(cx-22,cy+7),(cx-12,cy-3),(cx+13,cy-5),(cx+23,cy+2)],fill=10,width=2)
            if kind in (0,1,2): # homestead windows, tanks, or signal masts
                for q in range(3):
                    x=cx-13+q*10
                    d.rectangle((x,cy-3,x+6,cy+5),fill=7,outline=12)
                    d.line((x+1,cy,x+5,cy),fill=14)
                d.line((cx-19,cy+9,cx+20,cy+9),fill=9,width=2)
            elif kind in (3,4,5): # survey, ship ribs, paired buoy rings
                for q in range(3):
                    x=cx-14+q*12
                    d.ellipse((x-4,cy-5,x+4,cy+4),outline=13,width=2)
                    d.line((x,cy+5,x+4,cy+10),fill=9,width=2)
                d.line((cx-18,cy+7,cx+18,cy+7),fill=8)
            elif kind in (6,7): # net / dark iris
                d.ellipse((cx-11,cy-8,cx+11,cy+10),outline=14,width=2)
                d.ellipse((cx-6,cy-4,cx+6,cy+6),fill=3,outline=9)
                for dx,dy in ((-20,-5),(19,-5),(-21,10),(20,10)):
                    d.line((cx+dx,cy+dy,cx+dx//2,cy+dy//2),fill=11,width=2)
            elif kind in (8,9): # glass nave and paired seals
                d.polygon([(cx-18,cy+7),(cx-10,cy-6),(cx,cy-10),(cx+10,cy-6),(cx+18,cy+7)],outline=13,width=2)
                for x in (-10,0,10):
                    d.line((cx+x,cy+6,cx+x,cy-3),fill=10,width=2)
                d.line((cx-19,cy+9,cx+19,cy+9),fill=12,width=2)
            else: # fen shells, roots and egg clusters
                d.arc((cx-19,cy-9,cx+18,cy+12),180,350,fill=13,width=2)
                for x,y in ((-10,2),(0,-1),(10,3)):
                    d.ellipse((cx+x-3,cy+y-3,cx+x+3,cy+y+3),fill=8,outline=12)
                d.line([(cx-21,cy+10),(cx-10,cy+7),(cx,cy+10),(cx+20,cy+6)],fill=10,width=2)
    return im
def installed_bytes(blob, site):
    """Reconstruct exactly the CLUT/panel bytes installed in VDP1 for a site."""
    offsets = set()
    for s in range(36):
        for m in range(3):
            record=s*192+m*64
            offsets.update(p&0x7fffffff for p in struct.unpack_from('>8I',blob,record+32))
    ordered=sorted(offsets)
    ends=dict(zip(ordered,ordered[1:]+[len(blob)]))
    out=bytearray()
    # Every delta anchor is itself directly referenced in the record directory.
    for material in range(3):
        record=site*192+material*64
        out.extend(blob[record:record+32])
        for tag in struct.unpack_from('>8I',blob,record+32):
            at=tag&0x7fffffff
            if tag>>31:
                base=struct.unpack_from('>I',blob,at)[0]
                anchor=decode(blob[base:ends[base]],896)
                delta=decode(blob[at+4:ends[at]],896)
                out.extend(a^b for a,b in zip(anchor,delta))
            else: out.extend(decode(blob[at:ends[at]],896))
    return bytes(out)


def pack_panel(im, column):
    data=bytes(im.crop((column*32,0,column*32+32,H)).getdata())
    return bytes((data[i]<<4)|data[i+1] for i in range(0,len(data),2))

def main():
    QA.mkdir(parents=True,exist_ok=True)
    # Header is 36 records of three (CLUT, eight absolute stream offsets).
    recsize=3*(32+8*4)
    blob=bytearray(36*recsize)
    cache={}
    streams={}
    anchors=[]
    for site,name in enumerate(NAMES):
        for mat in range(3):
            # Only the tactical band is shared by biome.
            key=(BIOMES[site],mat,site if mat!=1 else -1)
            if key not in cache:
                img=lane(site) if mat==0 else painting(BIOMES[site],mat,site)
                offsets=[]
                for col in range(8):
                    raw=pack_panel(img,col)
                    if raw not in streams:
                        # A direct panel or one XOR against a direct panel:
                        # no recursion, no history from a previous field.
                        bits=int.from_bytes(raw,'little')
                        best=encode(raw);tag=len(blob)
                        near=sorted(anchors,key=lambda a:(bits^a[0]).bit_count())[:4]
                        for anchor_bits,at in near:
                            delta=encode((bits^anchor_bits).to_bytes(896,'little'))
                            if len(delta)+8<len(best):
                                best=struct.pack('>I',at)+delta;tag=len(blob)|0x80000000
                        if not tag>>31: anchors.append((bits,tag))
                        streams[raw]=tag
                        blob.extend(best)
                    offsets.append(streams[raw])
                cache[key]=(img,offsets)
            img,offsets=cache[key]
            colors=palette(site,mat)
            off=site*recsize+mat*64
            for j,(r,g,b) in enumerate(colors):
                value=0 if j==0 else 0x8000|(r>>3)|((g>>3)<<5)|((b>>3)<<10)
                struct.pack_into('>H',blob,off+j*2,value)
            for j,value in enumerate(offsets): struct.pack_into('>I',blob,off+32+j*4,value)
    if len(blob)>150*1024: raise ValueError(f'packed terrain exceeds 150 KiB: {len(blob)}')
    (ROOT/'assets/groundglass-ground.bin').write_bytes(blob)
    # Decode the actual packed data, not the source image, for the proof.
    preview=Image.new('RGB',(3*256,36*70),(15,15,20))
    for site,name in enumerate(NAMES):
        installed=installed_bytes(blob,site)
        for mat in range(3):
            start=mat*(32+8*896)
            words=struct.unpack_from('>16H',installed,start)
            colors=[((c&31)*8,((c>>5)&31)*8,((c>>10)&31)*8) for c in words]
            rgb=Image.new('RGB',(W,H))
            pixels=rgb.load()
            for panel in range(8):
                data=installed[start+32+panel*896:start+32+(panel+1)*896]
                for y in range(H):
                    for x in range(32):
                        b=data[y*16+x//2]
                        pixels[panel*32+x,y]=colors[b>>4 if x%2==0 else b&15]
            preview.paste(rgb,(mat*W,site*70+14))
        ImageDraw.Draw(preview).text((2,site*70),f'{site:02d} {name}',fill=(235,235,225))
    preview.save(QA/'groundglass-packed-preview.png')
    print(f'{len(blob)} bytes; {len(cache)} unique panorama paintings; preview {QA / "groundglass-packed-preview.png"}')

if __name__=='__main__': main()
