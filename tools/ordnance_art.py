"""Bake authored indexed 16x16 ordnance effects and a decoded contact sheet."""
from pathlib import Path
import hashlib
import json
import struct

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "candidates"
SIZE = 16
FRAME_BYTES = 128
NAMES = (
    "tracer", "dual", "lance", "resonance", "coil_a", "coil_b",
    "glob", "core", "front", "debris_a", "debris_b", "support",
    "split_ignition", "boiling_flash", "aftershock", "billowing_plume",
    "shredded_afterimage", "fading_cinders_a", "fading_cinders_b",
)
# RGB (five bits/channel); all visible LUT entries must select direct RGB.
# Edge, shadow, residue, shell, metal, body, rim, heat, ion, sparks, core.
RAMPS = (
    ((3,2,3),(7,4,5),(10,6,6),(15,7,4),(20,9,3),(27,12,3),(31,16,4),(31,20,6),(31,25,9),(30,11,2),(31,25,14),(31,29,21),(31,31,26),(12,25,29),(31,31,31)),
    ((2,3,8),(5,5,13),(8,7,15),(11,9,20),(15,11,25),(18,14,29),(13,21,30),(17,25,31),(22,28,31),(24,16,31),(25,28,31),(28,24,31),(30,31,31),(8,30,29),(31,31,31)),
    ((3,4,2),(5,8,3),(8,11,4),(9,15,4),(13,19,3),(16,23,4),(20,28,5),(24,30,8),(27,31,11),(31,11,6),(30,27,12),(30,31,17),(31,31,23),(31,13,9),(31,31,29)),
)
PALETTES = [(0,*(0x8000|r|(g<<5)|(b<<10) for r,g,b in ramp)) for ramp in RAMPS]


def polygon(draw, points, color):
    draw.polygon(points, fill=color)


def line(draw, points, color, width=1):
    draw.line(points, fill=color, width=width)


def shape(frame):
    """Small hand-authored indexed cel motifs; each cel has its own choreography."""
    im = Image.new("L", (SIZE, SIZE), 0)
    d = ImageDraw.Draw(im)
    if frame < 12:
        if frame == 0:  # needle tracer
            polygon(d,[(0,8),(6,7),(11,6),(15,8),(11,10),(6,9)],6)
            line(d,[(6,8),(12,8)],12); d.point((13,8),fill=15)
        elif frame == 1:
            for y in (5,10):
                polygon(d,[(0,y),(7,y-1),(13,y-1),(15,y),(11,y+1),(5,y+1)],6)
                line(d,[(6,y),(12,y)],12); d.point((13,y),fill=15)
        elif frame == 2:
            polygon(d, [(1, 8), (9, 6), (15, 7), (10, 8), (15, 9), (9, 10)], 5)
            line(d, [(2, 8), (13, 8)], 13)
        elif frame == 3:
            polygon(d, [(2, 8), (5, 5), (8, 6), (11, 2), (14, 8), (11, 14), (8, 10), (5, 12)], 5)
            polygon(d, [(5, 8), (8, 6), (11, 8), (8, 11)], 12)
        elif frame in (4, 5):
            side = -1 if frame == 4 else 1
            line(d,[(0,8),(3,8+side*3),(6,8-side*3),(9,8+side*2),(12,8-side*2),(15,8)],7,2)
            line(d,[(3,8+side*3),(6,8-side*3),(9,8+side*2)],12)
            d.ellipse((11,6,15,10),fill=5); d.point((13,7),fill=14)
        elif frame in (6, 7):
            r = 4 if frame == 6 else 3
            d.ellipse((8-r, 8-r, 8+r, 8+r), fill=4)
            polygon(d, [(8, 2), (10, 6), (8, 8), (6, 6)], 11)
            polygon(d, [(8, 14), (6, 10), (8, 8), (10, 10)], 2)
            d.point((8, 8), fill=14)
        elif frame == 8:
            d.ellipse((1,3,14,12),outline=7,width=2)
            line(d,[(1,7),(4,5),(7,4)],12); line(d,[(9,12),(13,10)],4)
        elif frame in (9, 10):
            off = frame - 9
            polygon(d, [(3+off, 4), (9+off, 2), (12, 6+off), (9, 9), (5, 8)], 5)
            polygon(d, [(5, 6), (9+off, 4), (10, 6+off), (7, 8)], 12)
            line(d, [(4, 11), (2, 13), (1, 14)], 3)
        else:
            for box in ((1,3,13,11),(5,1,11,14)): d.arc(box,20,287,fill=7,width=1)
            line(d,[(5,8),(11,8)],12); line(d,[(8,5),(8,11)],12)
        return im
    # New impact sequence. Deliberately angular lobes, forks and torn tails.
    cel = frame - 12
    if cel == 0:  # branching split ignition blossom
        polygon(d, [(7, 8), (4, 6), (2, 2), (6, 4), (8, 6), (10, 1), (11, 6), (15, 4), (12, 8), (15, 12), (10, 10), (8, 15), (6, 10), (1, 12), (4, 8)], 5)
        polygon(d, [(6, 8), (8, 5), (10, 8), (8, 11)], 12)
        line(d, [(3, 3), (5, 5)], 13); line(d, [(12, 5), (10, 7)], 9)
    elif cel == 1:  # near-white angular boiling flash
        polygon(d, [(7, 1), (9, 4), (13, 2), (12, 6), (15, 8), (11, 9), (13, 14), (9, 12), (7, 15), (6, 11), (2, 13), (4, 9), (1, 7), (5, 6), (4, 3)], 7)
        polygon(d, [(7, 4), (10, 6), (9, 8), (12, 9), (9, 11), (7, 9), (5, 10), (6, 7)], 13)
        d.point((8, 8), fill=15)
    elif cel == 2:  # collapsing aftershock, broken asymmetric ring
        polygon(d, [(3, 4), (7, 2), (10, 4), (13, 3), (12, 6), (15, 8), (11, 9), (12, 12), (8, 11), (6, 14), (5, 10), (2, 11), (4, 8), (1, 6)], 4)
        polygon(d, [(5, 5), (8, 4), (10, 6), (8, 7), (6, 7)], 0)
        polygon(d, [(9, 9), (11, 8), (10, 10)], 0)
        line(d, [(4, 5), (6, 6)], 12)
    elif cel == 3:  # billowing plume with curled forks
        polygon(d, [(7, 15), (5, 12), (6, 10), (3, 9), (4, 6), (2, 3), (6, 5), (7, 2), (9, 6), (12, 3), (11, 7), (15, 6), (12, 10), (14, 12), (10, 11), (9, 15)], 4)
        polygon(d, [(7, 12), (8, 9), (6, 7), (8, 5), (10, 8), (9, 11)], 8)
        line(d, [(3, 4), (5, 6)], 2); line(d, [(13, 7), (11, 9)], 3)
    elif cel == 4:  # shredded afterimage, metallic splinters through smoke
        polygon(d, [(2, 10), (5, 7), (8, 8), (11, 3), (13, 4), (10, 9), (14, 11), (9, 10), (6, 14), (6, 10)], 3)
        polygon(d, [(1, 6), (6, 5), (9, 2), (8, 6), (4, 8)], 5)
        polygon(d, [(11, 12), (13, 8), (14, 9)], 9)
        line(d, [(3, 7), (7, 6), (10, 4)], 13)
    else:  # ember trails contract and disperse in distinct final cels
        if cel == 5:
            polygon(d, [(3, 9), (6, 6), (9, 7), (12, 4), (13, 6), (10, 9), (7, 8), (5, 12)], 3)
            polygon(d, [(5, 8), (8, 7), (10, 8)], 10)
            d.point((12, 3), fill=12); d.point((2, 4), fill=7); d.point((14, 12), fill=5)
        else:
            polygon(d, [(5, 10), (7, 8), (10, 9), (11, 7), (9, 11), (6, 12)], 2)
            d.point((8, 7), fill=8); d.point((12, 5), fill=4); d.point((3, 8), fill=6)
            d.point((13, 11), fill=3)
    return im


def glass(frame):
    """Court impact: a split prism rings, sheds facets, then loses coherence."""
    im = Image.new("L", (16,16)); d = ImageDraw.Draw(im)
    def crystal(x,y,w,h,ink):
        d.polygon([(x,y-h),(x+w,y),(x,y+h),(x-w,y)],fill=ink)
        d.polygon([(x,y-h),(x,y+1),(x-w,y)],fill=min(13,ink+4))
        d.line([(x-w,y),(x,y-h)],fill=15 if ink>7 else 9)
    if frame==7:
        crystal(8,8,4,6,8);d.line((2,8,5,8),fill=7);d.point((14,8),fill=12)
    elif frame==8:
        d.line([(1,8),(8,2),(14,7),(8,12),(1,8)],fill=7,width=2)
        d.line([(2,7),(8,2),(13,6)],fill=13);d.line([(8,5),(10,7),(8,9),(5,7)],fill=9)
    elif frame in (9,10):
        if frame==9:
            crystal(9,5,3,4,7);crystal(4,11,1,2,4);d.point((12,12),fill=6)
        else:
            d.polygon([(4,4),(12,6),(5,10),(3,9)],fill=6)
            d.line([(4,4),(11,6),(5,7)],fill=12);d.line([(9,11),(12,10)],fill=7)
    elif frame==11:  # The open lower edge distinguishes the ward from a hit.
        d.line([(2,10),(2,6),(7,2),(13,5),(13,9),(10,12)],fill=9)
        d.line([(4,6),(8,4),(11,6)],fill=13);crystal(8,9,2,4,6)
    elif frame==12:
        crystal(8,8,3,5,10);crystal(3,7,2,2,6);crystal(13,6,1,3,7)
        d.line((7,0,8,3),fill=13);d.point((9,14),fill=10)
    elif frame==13:
        crystal(8,8,6,7,9);d.line((0,8,15,7),fill=13);d.line((7,1,8,14),fill=15)
        for pt in ((2,3),(14,11),(2,12)):d.point(pt,fill=9)
    elif frame==14:
        d.line([(0,8),(7,1),(12,4)],fill=12);d.line([(15,6),(15,9),(8,15),(2,12)],fill=8)
        crystal(8,7,3,3,5)
    elif frame==15:
        crystal(3,5,2,4,7);crystal(12,4,2,3,8);crystal(8,10,3,5,5)
        d.line((13,12,15,14),fill=7);d.point((1,11),fill=12)
    elif frame==16:
        d.polygon([(1,1),(6,6),(4,9)],fill=7);d.line((1,1,4,6),fill=11)
        d.polygon([(14,3),(11,9),(9,10)],fill=6);crystal(8,12,1,2,5)
    elif frame==17:
        d.line([(2,4),(4,6),(3,8)],fill=7);d.line((12,7,10,10),fill=8);d.point((7,14),fill=5)
    else:
        d.line((3,9,4,10),fill=5);d.point((11,11),fill=7);d.point((7,14),fill=3)
    return im


def spore(frame):
    """Choir impact: a membrane stretches, tears and disperses into bright ova."""
    im = Image.new("L", (16,16)); d = ImageDraw.Draw(im)
    def seed(x,y,r,color):
        d.ellipse((x-r,y-r,x+r,y+r),fill=color);d.point((x-1,y-1),fill=min(15,color+4))
    if frame==7:
        d.ellipse((4,3,11,12),fill=5);seed(7,7,2,11);d.line([(10,10),(13,11),(14,9)],fill=8)
    elif frame==8:
        d.arc((1,2,14,12),105,294,fill=9,width=2);d.arc((2,3,15,13),316,72,fill=7,width=2)
        for x,y in ((2,5),(6,2),(12,4),(12,12),(6,13)):d.point((x,y),fill=12)
    elif frame in (9,10):
        if frame==9:
            d.line([(2,13),(3,10),(7,9),(8,6)],fill=6);seed(9,5,3,8)
        else:
            d.line([(2,7),(4,10),(8,10),(10,8)],fill=7);seed(11,7,2,9);d.point((3,5),fill=6)
    elif frame==11:
        d.arc((3,2,13,12),127,316,fill=8,width=2);d.arc((1,5,10,13),12,143,fill=5)
        for x,y,r in ((7,8,2),(12,4,1),(3,12,1)):seed(x,y,r,10)
    elif frame==12:
        for x,y,r in ((5,6,3),(9,5,3),(10,9,3),(6,10,3)):seed(x,y,r,7)
        seed(8,8,2,13);d.point((13,4),fill=8)
    elif frame==13:
        for x,y,r in ((5,5,3),(11,4,3),(11,10,4),(5,10,3)):seed(x,y,r,9)
        d.ellipse((5,4,10,11),fill=13);d.point((6,6),fill=15);d.point((14,2),fill=10)
    elif frame==14:
        d.arc((0,2,13,12),78,251,fill=9,width=2);d.arc((4,0,15,12),260,94,fill=7,width=2)
        seed(9,2,2,8);seed(3,12,2,6);d.line([(6,10),(8,6),(11,5)],fill=10)
    elif frame==15:
        for x,y,r in ((2,5,2),(10,2,2),(12,9,2),(6,12,2)):seed(x,y,r,8)
        d.line([(2,6),(3,9),(6,10)],fill=5);d.line([(11,3),(9,5),(12,8)],fill=6)
    elif frame==16:
        d.arc((1,2,8,9),80,277,fill=6,width=2);d.arc((8,5,14,12),283,106,fill=7)
        seed(8,3,1,9);seed(4,12,1,6);d.point((13,2),fill=7)
    elif frame==17:
        seed(3,5,1,7);seed(11,8,1,6);seed(6,13,1,4);d.point((14,4),fill=8)
    else:
        d.point((4,8),fill=7);d.line((10,11,11,11),fill=6);d.point((7,14),fill=3)
    return im


def pack(frame):
    raw = bytearray(FRAME_BYTES)
    for y in range(SIZE):
        for x in range(0, SIZE, 2):
            raw[(y * SIZE + x) // 2] = (frame.getpixel((x, y)) << 4) | frame.getpixel((x + 1, y))
    return raw


def finish(frame):
    # Keep transparent space between detached fragments. Model a dark
    # undersurface and rim light from upper left, using integer palette keys.
    out = frame.copy()
    for y in range(1,15):
        for x in range(1,15):
            value=frame.getpixel((x,y))
            if 3<=value<=9:
                if not frame.getpixel((x-1,y)) or not frame.getpixel((x,y-1)):
                    out.putpixel((x,y),min(12,value+2))
                elif not frame.getpixel((x+1,y+1)):
                    out.putpixel((x,y),max(2,value-2))
            elif not value and frame.getpixel((x-1,y-1))>=4:
                out.putpixel((x,y),1)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Travel art is already exclusive to its weapon/fleet. All twelve later
    # keys are mechanically shared, but each now reads its own set of pixels.
    travel = [finish(shape(i)) for i in range(7)]
    impacts = [[finish(artist(i)) for i in range(7,19)] for artist in (shape,glass,spore)]
    records = travel + [f for fleet in impacts for f in fleet]
    # Ignore pigments: recoloring another fleet's cel does not make it new.
    masks = [f.point(lambda v: 255 if v else 0) for f in records]
    if len({m.tobytes() for m in masks}) != len(records):
        raise ValueError("two weapon keys have the same silhouette")
    data = b"".join(struct.pack(">16H", *pal) for pal in PALETTES) + b"".join(pack(f) for f in records)
    assert len(data) == 5600
    binary = OUT / "ordnance.bin"
    binary.write_bytes(data)
    contact = Image.new("RGB",(19*40,3*48),(24,24,30))
    draw=ImageDraw.Draw(contact)
    for race,palette in enumerate(PALETTES):
        colors=[tuple(((w>>shift)&31)*255//31 for shift in (0,5,10)) for w in palette]
        for idx,frame in enumerate(travel+impacts[race]):
            if idx < 7 and idx not in ((0,1),(2,3),(4,5,6))[race]:
                continue
            tile=Image.new("RGB",(16,16))
            tile.putdata([colors[v] if v else (24,24,30) for v in frame.tobytes()])
            contact.paste(tile.resize((32,32),Image.Resampling.NEAREST),(idx*40+4,race*48))
            draw.text((idx*40+12,race*48+32),str(idx),fill=(220,220,220))
    sheet=OUT/'ordnance.png'
    contact.save(sheet)
    provenance = {"generator":"tools/ordnance_art.py", "method":"Original indexed pixel motifs; no external media",
                  "travel":NAMES[:7], "fleet_sequences":dict.fromkeys(("Meridian","Court","Choir"),NAMES[7:]),
                  "sha256":hashlib.sha256(data).hexdigest(), "bytes":len(data)}
    (OUT / "ordnance.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"{binary} {len(data)} bytes sha256={provenance['sha256']}\n{sheet} {contact.width}x{contact.height}")


if __name__ == "__main__":
    main()
