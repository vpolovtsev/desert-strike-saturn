"""Bake three indexed 320x64 bridge flight consoles and native inspection art."""
from pathlib import Path
import struct

from PIL import Image, ImageDraw
import cel_codec

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'build/qa/planetfall'
# Index zero is the only transparent color. Other colors are ordered by value.
RAMPS = [
    '101820 1c2930 293a42 3c5158 526b6d 71847c 9bb29e c4c6a3 344b61 527d91 78aeb1 b4d9c8 765b39 b58b4f e4c985',
    '181522 282137 403354 5b4775 786396 9b81ad c4a9c0 e6d1c2 574568 826995 b497b0 d8bec9 8e754e c2a363 ebd296',
    '101d20 1b3030 254341 345b54 4c7765 6d9979 9cba85 c9c78e 385c60 588d85 87b9a4 b3d6ac 815a38 b48a4e e1bd76',
]


def polygon(d, xy, fill, outline=None):
    d.polygon(xy, fill=fill)
    if outline is not None:
        d.line(xy + [xy[0]], fill=outline, width=1)


def line(d, xy, fill, width=1):
    d.line(xy, fill=fill, width=width)


def meridian(im):
    d = ImageDraw.Draw(im)
    # Floating, chamfered twin work surfaces; central seat/charge aperture stays clear.
    polygon(d, [(0, 39), (17, 35), (28, 38), (48, 33), (90, 37), (108, 43), (108, 63), (0, 63)], 2, 4)
    polygon(d, [(211, 42), (232, 34), (259, 37), (280, 32), (319, 38), (319, 63), (211, 63)], 2, 4)
    polygon(d, [(0, 48), (32, 43), (52, 47), (88, 41), (107, 47), (107, 51), (50, 53), (18, 57), (0, 56)], 3, 5)
    polygon(d, [(214, 48), (245, 42), (277, 45), (319, 42), (319, 55), (275, 54), (242, 57), (214, 54)], 3, 5)
    # Underslung bevels and exposed load-bearing diagonals.
    for pts in [[(8, 54), (18, 62), (27, 62)], [(42, 53), (52, 62), (67, 62)], [(245, 54), (237, 62), (226, 62)], [(284, 53), (277, 62), (263, 62)]]:
        line(d, pts, 1, 2); line(d, pts[1:], 4)
    # Left helm: inset map glass with a route and angular controls.
    polygon(d, [(20, 39), (43, 36), (66, 39), (63, 46), (24, 49)], 8, 9)
    line(d, [(25, 45), (34, 40), (43, 44), (53, 38), (61, 41)], 10)
    for x, y in [(73, 40), (83, 42), (93, 44), (35, 51), (47, 50)]:
        d.rectangle((x, y, x+4, y+2), fill=1, outline=5)
        d.point((x+2, y), fill=13 if x % 2 else 11)
    # Right power desk: clustered guarded toggles and throttle rail.
    polygon(d, [(226, 39), (251, 36), (274, 39), (270, 46), (230, 48)], 8, 9)
    line(d, [(231, 43), (238, 40), (245, 44), (254, 39), (266, 42)], 10)
    for x, y in [(278, 39), (288, 38), (298, 39), (277, 47), (288, 46), (299, 47)]:
        d.rectangle((x, y, x+4, y+3), fill=1, outline=5)
        d.point((x+2, y+1), fill=13 if y < 43 else 11)
    line(d, [(221, 51), (250, 50), (272, 49), (307, 51)], 1, 2)
    line(d, [(236, 49), (238, 45)], 14, 2); line(d, [(254, 50), (256, 46)], 14, 2)
    # Piercing, grounded strips and minute status lamps.
    for x in range(4, 105, 12):
        d.rectangle((x, 59, x+5, 60), fill=5)
    for x, y in [(12, 44), (69, 49), (217, 44), (310, 46)]:
        d.point((x, y), fill=12)


def court(im):
    d = ImageDraw.Draw(im)
    # Separate ivory horn desks flare inward, each with a unique sweeping split horn.
    polygon(d, [(0, 44), (14, 39), (27, 34), (36, 36), (26, 41), (12, 46), (0, 51)], 2, 6)
    polygon(d, [(0, 53), (14, 46), (26, 43), (37, 44), (27, 48), (17, 53), (0, 59)], 3, 7)
    polygon(d, [(319, 44), (305, 39), (292, 34), (283, 36), (293, 41), (307, 46), (319, 51)], 2, 6)
    polygon(d, [(319, 53), (305, 46), (293, 43), (282, 44), (292, 48), (302, 53), (319, 59)], 3, 7)
    # Under-structure follows horn curvature, not a flat bar.
    for pts in [[(3, 57), (21, 55), (39, 59), (53, 63)], [(316, 57), (298, 55), (280, 59), (266, 63)], [(37, 46), (48, 51), (57, 60)], [(282, 46), (271, 51), (262, 60)]]:
        line(d, pts, 1, 2); line(d, pts[1:], 5)
    # Two distinct stained-glass star charts with sweeping orbital arcs.
    polygon(d, [(43, 39), (57, 35), (74, 38), (81, 44), (71, 49), (51, 47)], 8, 9)
    polygon(d, [(276, 39), (262, 35), (245, 38), (238, 44), (248, 49), (268, 47)], 8, 9)
    line(d, [(48, 45), (54, 39), (61, 44), (68, 38), (77, 42)], 10)
    line(d, [(271, 45), (265, 39), (258, 44), (251, 38), (242, 42)], 10)
    d.arc((44, 32, 84, 55), 195, 338, fill=14); d.arc((235, 32, 275, 55), 202, 345, fill=14)
    # Small arc instruments and recessed jewel controls.
    for cx in (93, 226):
        d.arc((cx-10, 38, cx+10, 56), 190, 350, fill=6, width=2)
        d.arc((cx-7, 41, cx+7, 53), 200, 340, fill=12)
        d.line((cx, 47, cx+4, 42), fill=14)
        for x, y in [(cx-13, 43), (cx+12, 46), (cx-5, 55)]:
            d.rectangle((x, y, x+3, y+2), fill=1, outline=7)
            d.point((x+1, y), fill=13)
    # A slender gold split spine remains below the live center aperture.
    polygon(d, [(99, 51), (109, 48), (118, 52), (106, 63), (100, 63)], 2, 6)
    polygon(d, [(220, 51), (210, 48), (201, 52), (213, 63), (219, 63)], 2, 6)
    line(d, [(5, 61), (31, 58), (44, 63)], 5); line(d, [(314, 61), (288, 58), (275, 63)], 5)


def choir(im):
    d = ImageDraw.Draw(im)
    # Fleshy paired tide pools: asymmetric lobed rims with radial cilia.
    for cx, cy, mirror in [(58, 47, False), (262, 47, True)]:
        box = (cx-20, cy-11, cx+20, cy+9)
        d.ellipse(box, fill=2, outline=5, width=2)
        d.ellipse((cx-14, cy-7, cx+14, cy+5), fill=8, outline=10)
        d.arc((cx-12, cy-6, cx+12, cy+5), 195 if not mirror else 205, 338, fill=11, width=2)
        # Amber spores and a pair of luminous pool reflections.
        d.ellipse((cx-4, cy-2, cx-1, cy+1), fill=14)
        d.point((cx+5, cy-3), fill=13); d.point((cx+8, cy+1), fill=12)
        for x, y in [(cx-17, cy-7), (cx-13, cy-11), (cx-6, cy-12), (cx+5, cy-12), (cx+14, cy-9), (cx+18, cy-3)]:
            d.line((x, y+3, x-2 if x < cx else x+2, y), fill=6)
            d.point((x-2 if x < cx else x+2, y), fill=12)
    # Living rib canopy forks into the desk edges, with curling paired tendrils.
    for start, end in [((0, 37), (25, 43)), ((0, 45), (37, 50)), ((319, 37), (294, 43)), ((319, 45), (282, 50)), ((38, 55), (48, 63)), ((281, 55), (270, 63))]:
        line(d, [start, end], 1, 3); line(d, [start, end], 4)
    for pts in [[(17, 39), (27, 35), (33, 39), (29, 43), (24, 42)], [(302, 39), (292, 35), (286, 39), (290, 43), (295, 42)], [(98, 51), (91, 55), (95, 59), (102, 57)], [(221, 51), (228, 55), (224, 59), (217, 57)]]:
        d.line(pts, fill=5, width=2)
        d.line(pts[1:], fill=11)
    # Small ciliated control nodules along both outer stations; keep central opening empty.
    for x, y in [(8, 53), (19, 56), (84, 53), (98, 57), (221, 57), (235, 53), (300, 56), (311, 53)]:
        d.ellipse((x, y, x+5, y+3), fill=3, outline=6)
        d.point((x+2, y+1), fill=14)
        d.line((x+1, y, x, y-2), fill=12)
    # Ribbed lower lip leaves an organic silhouette against the cockpit.
    for x in range(12, 309, 21):
        d.arc((x, 56, x+15, 68), 195, 335, fill=5)


def plinth(im, fleet):
    d=ImageDraw.Draw(im)
    if fleet==0:
        for mirror in range(2):
            def pts(v): return [(319-x if mirror else x,y) for x,y in v]
            polygon(d,pts([(0,19),(26,11),(58,10),(102,18),(112,30),(101,48),(0,59)]),3,6)
            polygon(d,pts([(8,23),(28,14),(55,14),(84,19),(86,32),(40,37),(3,34)]),4,5)
            polygon(d,pts([(21,24),(32,17),(53,16),(72,20),(70,27),(33,31)]),8,9)
            for j in range(5):
                line(d,pts([(32+j*5,26),(35+j*5,19+(j*3+mirror*2)%6)]),10 if j&1 else 11)
            for j in range(4):
                line(d,pts([(87+j*4,21+j),(92+j*4,26+j)]),1,2)
        polygon(d,[(92,53),(118,36),(193,36),(222,53),(207,63),(112,63)],2,5)
        for j in range(13):
            x=117+j*7;line(d,[(x,51),(x+2,44)],6 if j%3 else 9)
        line(d,[(109,54),(211,54)],1,2)
    elif fleet==1:
        for side in range(2):
            def pts(v): return [(319-x if side else x,y) for x,y in v]
            polygon(d,pts([(0,17),(30,13),(60,8),(85,11),(103,23),(79,36),(41,40),(0,59)]),3,7)
            polygon(d,pts([(8,23),(34,19),(61,12),(78,14),(92,22),(67,29),(39,33)]),8,6)
            for j in range(3):
                line(d,pts([(11,31+j*4),(39,21+j*3),(63,17+j),(82,20+j)]),7 if j==1 else 5)
            for px,py in ((37,23),(57,18),(71,22),(80,20)):
                u=319-px if side else px
                d.line((u-2,py,u+2,py),fill=13);d.line((u,py-2,u,py+2),fill=14)
        polygon(d,[(93,63),(112,38),(136,32),(160,37),(184,32),(208,38),(227,63)],2,5)
        for j in range(4):
            d.arc((120+j*5,38+j*2,200-j*5,73-j*2),184,356,fill=6 if j%2 else 9)
        polygon(d,[(156,48),(160,42),(164,48),(160,54)],14,6)
    else:
        for s in range(2):
            def pts(v): return [(319-x if s else x,y) for x,y in v]
            polygon(d,pts([(0,22),(24,14),(51,13),(68,9),(89,13),(102,23),(96,38),(72,49),(29,53),(0,61)]),2,5)
            for j in range(6):
                x=7+j*14
                line(d,pts([(x-6,40),(x,30-j%3),(x+8,27-j%4),(x+17,14+j%3)]),4,3)
                line(d,pts([(x-5,38),(x,31-j%3),(x+8,27-j%4)]),6)
            px=255 if s else 64
            d.ellipse((px-16,16,px+16,30),fill=8,outline=6,width=2)
            d.ellipse((px-9,19,px+8,26),fill=10);d.ellipse((px-2,17,px+1,28),fill=2)
        for j in range(4):
            d.arc((90+j*5,27+j*3,230-j*5,76+j*2),188,352,fill=4+j%2,width=2)
    d.rectangle((111,17,209,28),fill=0)


def pack_strip(im, y):
    pixels = im.crop((0, y, 320, y+8)).tobytes()
    return bytes((pixels[i] << 4) | pixels[i+1] for i in range(0, len(pixels), 2))


def main():
    QA.mkdir(parents=True, exist_ok=True)
    drawers = (meridian, court, choir)
    images = []
    for fleet, draw in enumerate(drawers):
        im = Image.new('L', (320, 64), 0)
        plinth(im,fleet)
        draw(im)
        images.append(im)

    table = bytearray(27 * 4)
    cursor = len(table)
    records = []
    for fleet, im in enumerate(images):
        colors = [tuple(bytes.fromhex(c)) for c in RAMPS[fleet].split()]
        clut = struct.pack('>16H', 0, *[0x8000 | (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) for r, g, b in colors])
        strips = [cel_codec.encode_min(pack_strip(im, y)) for y in range(0, 64, 8)]
        record = bytearray(clut)
        struct.pack_into('>I', table, fleet * 9 * 4, cursor)
        for strip, stream in enumerate(strips):
            offset_index = fleet * 9 + 1 + strip
            struct.pack_into('>I', table, offset_index * 4, cursor + len(record))
            record.extend(stream)
        if len(record)&1: record.append(0)  # SH-2 halfword-aligned next CLUT
        records.append(record)
        cursor += len(record)
        print(f'fleet {fleet}: compressed strips {[len(s) for s in strips]} bytes')
    blob = table + b''.join(records)
    (ROOT / 'assets/bridge-consoles.bin').write_bytes(blob)
    preview = Image.new('RGB', (320, 192), (5, 8, 13))
    for i, im in enumerate(images):
        palette = [(0, 0, 0)] + [tuple(bytes.fromhex(c)) for c in RAMPS[i].split()]
        alpha=im.point(lambda p: 255 if p else 0)
        im.putpalette([v for rgb in palette for v in rgb] + [0] * (768 - 16 * 3))
        rgb = im.convert('RGBA')
        rgb.putalpha(alpha)
        preview.paste(rgb, (0, i * 64), rgb)
    preview.save(QA / 'bridge-consoles-native.png')
    print(f'assets/bridge-consoles.bin: {len(blob)} bytes')


if __name__ == '__main__':
    main()
