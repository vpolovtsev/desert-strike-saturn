"""Bake the six two-key, indexed bridge portraits and inspection sheets.

Each BE32 table entry points to a four-byte-aligned record: 16 BE16 RGB555
colors, two BE16 record-relative stream offsets, then two cel_codec streams.
Each stream expands to a 64x64, high-nibble-first 4bpp image.
"""
from pathlib import Path
import struct

from PIL import Image, ImageDraw
import cel_codec

ROOT = Path(__file__).resolve().parents[1]
# Ink, seat shadow, seat light, uniform shadow/mid/light, warm shadow/mid/
# light, deep glass, cool bounce, luminous glass, metal shadow/mid/light.
RAMPS = [
    '111820 25313d 425362 273948 425f70 7794a1 754639 b87b59 e9b98a 15333e 548c9a a6e5dc 6b4b38 c68b51 f5d899',
    '141820 30333c 555960 343c42 5f6d68 a4aaa0 654638 9d6b50 d4a47b 19333c 577f87 9acbd0 695947 b29a69 e8d6a6',
    '1b1623 382a3c 61506a 3f304a 705473 aa8ca1 654338 a77b58 e5c892 242940 627c92 b1dfdc 775237 c49b58 f3dfa5',
    '171724 302b40 58516a 353849 606475 9c9caa 57433e 927467 ccb09b 202b40 597987 9dd5d0 705641 b69665 ebd8ab',
    '111d21 203b40 3e6263 254a49 3b7770 76aa96 435956 78a697 b5d8ad 193841 568e97 b8e7cc 665a3c b8a75f e5daa0',
    '141923 303544 53596a 343d51 596b7e 95a6ad 4b5961 829797 bed0c2 182e40 4d8296 a6d7d0 66584f ac8f75 e5c8a0',
]


def draw_person(race, station, key):
    im = Image.new('L', (64, 64), 0)
    d = ImageDraw.Draw(im)
    # Coordinates describe an inward-looking helm; engineering has independently
    # drawn anatomy and equipment, reflected only to keep its gaze inward.
    def x(v):
        return 63-v if station else v
    def poly(points, c):
        d.polygon([(x(a), b) for a, b in points], fill=c)
    def line(points, c, width=1):
        d.line([(x(a), b) for a, b in points], fill=c, width=width)
    def dot(a, b, c):
        d.point((x(a), b), fill=c)
    def oval(box, c):
        a, b, e, f = box
        d.ellipse((min(x(a), x(e)), b, max(x(a), x(e)), f), fill=c)

    # Seat back and rim give the portrait an anchored upper-body silhouette.
    poly([(5,20),(9,13),(21,12),(25,18),(24,52),(10,58),(4,51)], 1)
    poly([(7,21),(11,16),(18,15),(20,19),(18,48),(8,51)], 2)
    line([(7,27),(8,19),(12,15),(18,14)], 3)
    line([(8,31),(8,46),(11,49)], 11)

    if station == 0:
        # Navigator: high shoulder, long neck and open gesturing arm.
        poly([(8,55),(10,44),(15,39),(25,36),(35,37),(43,41),(49,52),(48,59),(9,61)], 1)
        poly([(10,53),(13,44),(19,41),(27,39),(35,40),(42,43),(45,55),(40,60),(10,59)], 4)
        poly([(12,45),(18,41),(25,40),(23,47),(17,50),(10,50)], 5)
        line([(12,44),(18,41),(24,40)], 6)
        poly([(24,31),(37,31),(38,42),(33,46),(25,42)], 7)
        poly([(29,33),(37,32),(37,40),(33,43),(29,41)], 8)
        line([(26,42),(33,46),(39,42)], 13)
        poly([(19,48),(26,47),(31,55),(25,61),(12,59),(10,53)], 3)
        line([(14,49),(20,47),(25,48)], 11)
    else:
        # Engineer: wider, lower shoulders and a bulky apron.
        poly([(5,57),(7,46),(13,40),(23,37),(38,38),(46,44),(50,58),(46,62),(6,62)], 1)
        poly([(7,55),(10,46),(16,42),(25,40),(38,41),(44,46),(46,59),(8,60)], 4)
        poly([(9,47),(14,42),(22,40),(26,44),(21,49),(10,51)], 5)
        line([(10,46),(15,42),(22,40)], 6)
        poly([(23,31),(38,32),(39,41),(34,45),(23,42)], 7)
        poly([(29,33),(37,33),(37,40),(34,42),(29,40)], 8)
        poly([(23,45),(32,43),(40,46),(42,60),(21,61)], 3)
        line([(24,46),(31,44),(38,47)], 13, 2)
        line([(27,49),(27,58)], 11)

    # Shift the head, not the whole character, on the response key.
    h = key
    def hp(points, c):
        poly([(a+h, b) for a, b in points], c)
    def hl(points, c, width=1):
        line([(a+h, b) for a, b in points], c, width)

    if race == 0 and station == 0:
        # Young Meridian navigator: swept dark hair, exposed cheek and headset.
        hp([(19,15),(21,10),(27,7),(35,8),(40,12),(42,19),(45,23),(42,25),(41,31),(37,36),(29,37),(22,33),(19,27)], 1)
        hp([(22,16),(26,11),(34,11),(39,15),(39,20),(43,23),(40,25),(40,30),(36,34),(30,35),(24,32),(22,27)], 8)
        hp([(24,18),(27,14),(34,13),(38,16),(37,20),(32,22),(32,30),(27,32),(23,28)], 9)
        hp([(19,19),(19,13),(24,8),(32,7),(38,10),(40,15),(35,13),(31,16),(27,16),(24,20)], 3)
        hl([(21,14),(24,10),(30,9)], 11)
        hl([(33,21),(37,20)], 1, 2)
        dot(39+h, 23, 14)
        hl([(35,29),(39,29),(37,31)], 7)
        oval((19+h,19,24+h,27), 13)
        hl([(20,20),(21,24),(24,27),(29,29)], 15)
        dot(30+h, 29, 1)
    elif race == 0:
        # Older engineer: receding silver hair, heavy brow and respirator.
        hp([(17,18),(19,11),(25,8),(34,9),(40,14),(41,20),(44,23),(41,26),(41,33),(36,37),(27,36),(20,31),(17,26)], 1)
        hp([(20,17),(23,12),(31,11),(38,15),(39,21),(42,23),(39,27),(39,32),(35,35),(27,34),(21,30)], 8)
        hp([(21,15),(22,11),(27,9),(34,10),(38,14),(33,14),(29,13),(26,17)], 6)
        hl([(23,13),(28,11),(33,12)], 15)
        hl([(31,20),(37,20)], 7, 2)
        hl([(32,21),(36,21)], 1)
        hl([(25,19),(27,20)], 7)
        hp([(27,25),(39,24),(41,27),(39,33),(34,35),(27,32),(24,29)], 3)
        hp([(29,26),(39,26),(38,31),(34,33),(28,31)], 5)
        hl([(30,28),(37,28)], 11)
        hl([(30,30),(36,30)], 1)
        hl([(22,25),(26,27)], 13, 2)
    elif race == 1 and station == 0:
        # Court navigator: tall, forward-raked prism and offset rear fins.
        hp([(18,20),(12,8),(20,12),(24,4),(28,10),(33,2),(41,10),(43,20),(46,24),(41,32),(34,38),(25,34),(19,29)], 1)
        hp([(19,19),(15,10),(23,15),(25,9),(29,13),(33,4),(40,11),(41,21),(43,24),(39,30),(33,35),(26,32),(21,27)], 5)
        hp([(33,5),(38,11),(38,20),(31,24),(26,19),(28,12)], 6)
        hp([(21,20),(27,14),(31,24),(28,31),(23,28)], 13)
        hp([(32,23),(40,20),(42,24),(38,29),(32,34),(29,30)], 14)
        hl([(33,7),(32,16),(27,19)], 15)
        hl([(26,23),(31,24),(39,21)], 10, 2)
        hl([(33,25),(39,23)], 12)
        hl([(30,31),(33,34),(38,30)], 1)
    elif race == 1:
        # Court engineer: hollow, cut-away mask, swept-back rear vanes.
        hp([(18,19),(10,11),(20,14),(13,5),(25,12),(31,8),(38,11),(41,18),(43,23),(40,31),(36,36),(27,37),(20,32),(17,26)], 1)
        hp([(19,20),(15,9),(23,16),(19,8),(28,14),(32,10),(38,13),(40,20),(41,24),(38,31),(34,34),(27,34),(21,30)], 5)
        hp([(25,17),(31,13),(37,16),(39,22),(36,29),(31,32),(25,29),(22,23)], 13)
        hp([(26,19),(31,16),(36,18),(37,23),(34,27),(30,29),(26,26),(24,22)], 1)
        hp([(28,19),(31,18),(30,25),(27,25)], 10)
        hp([(34,19),(37,20),(36,24),(33,25)], 11)
        hl([(23,16),(27,13),(31,12)], 15)
        hl([(25,30),(30,33),(35,31)], 15)
    elif race == 2 and station == 0:
        # Choir navigator: mantis profile, asymmetrical eye and wing mantle.
        hp([(18,19),(13,12),(9,9),(15,10),(20,15),(23,11),(27,7),(33,9),(39,13),(42,19),(45,22),(41,27),(39,32),(34,35),(26,34),(20,29)], 1)
        hp([(19,20),(22,14),(27,10),(33,11),(39,15),(40,20),(43,22),(39,26),(37,31),(33,33),(26,32),(21,28)], 8)
        hp([(20,20),(23,15),(28,12),(32,13),(31,19),(26,23),(21,24)], 9)
        hp([(32,17),(37,16),(39,20),(37,23),(33,22)], 10)
        hp([(34,18),(37,18),(38,20),(36,21),(33,20)], 12)
        hl([(24,18),(27,16),(29,17)], 1, 2)
        hl([(31,25),(38,24),(35,29),(33,32)], 1)
        hl([(23,13),(20,7),(17,5),(14,5)], 11)
        hl([(34,12),(36,6),(40,3),(43,3)], 12)
        hp([(11,33),(6,26),(7,40),(15,46),(21,41)], 5)
        hl([(8,30),(12,38),(17,41)], 12)
        hl([(9,35),(13,39)], 11)
    else:
        # Choir engineer: soft cuttlefish hood, one large eye and conduits.
        hp([(17,18),(19,11),(25,7),(33,8),(39,12),(42,19),(44,23),(41,27),(41,33),(37,38),(29,37),(22,33),(18,28)], 1)
        hp([(19,18),(21,12),(26,9),(33,10),(38,14),(40,20),(42,23),(39,27),(39,32),(36,35),(29,34),(23,31),(20,27)], 8)
        hp([(21,16),(23,12),(28,10),(33,11),(34,15),(28,18),(21,21)], 9)
        hp([(30,17),(35,16),(38,19),(38,23),(35,25),(30,23),(28,20)], 10)
        hp([(32,18),(35,18),(37,20),(36,22),(33,22),(31,20)], 12)
        dot(35+h,20,1)
        hl([(22,22),(25,21)], 1, 2)
        hl([(30,27),(35,28),(38,26)], 7)
        hl([(25,32),(24,37),(20,40),(18,45)], 8, 2)
        hl([(30,34),(30,39),(27,42),(27,47)], 11, 2)
        hl([(35,33),(36,38),(33,42),(33,47)], 9, 2)
        hl([(23,13),(20,8),(21,5),(24,3)], 11)
        hl([(33,12),(37,7),(40,7)], 12)
        for a, b in [(23,16),(26,14),(28,17),(23,25),(26,29)]:
            dot(a+h,b,11)

    if race == 1:
        # Ceremonial layered collar crosses both shoulder and neck planes.
        poly([(15,39),(22,36),(31,42),(39,37),(46,42),(42,47),(32,45),(24,48)], 1)
        poly([(17,39),(23,38),(31,44),(39,39),(44,42),(41,45),(32,43),(24,46)], 13)
        line([(17,40),(24,44),(31,45),(40,41),(44,42)], 15)
        line([(20,44),(25,47),(32,47),(40,44)], 14)
    elif race == 0:
        line([(15,43),(20,42),(23,43)], 14, 2)
        line([(16,45),(19,44)], 15)
    else:
        line([(15,43),(20,41),(23,42)], 11, 2)
        dot(18,45,12)

    # Arm and hand are separate from the console. The helm gestures upwards;
    # the engineer's fingers advance eight pixels onto a live control.
    if station == 0:
        poly([(35,44),(41,43),(46,47),(49,50),(53,46),(56,48),(54,54),(49,57),(43,54),(38,52)], 1)
        poly([(37,45),(41,45),(46,49),(49,52),(53,48),(55,49),(53,53),(49,55),(44,52),(39,51)], 5)
        if key:
            poly([(52,49),(50,45),(50,40),(52,39),(53,44),(54,37),(56,37),(56,44),(58,41),(60,42),(58,49),(55,51)], 8)
            line([(53,44),(54,38)], 9)
        else:
            poly([(51,49),(52,45),(55,43),(58,44),(59,46),(56,49),(54,51)], 8)
            line([(54,45),(58,45)], 9)
    else:
        poly([(35,45),(41,44),(45,48),(48,52),(54,51),(56,54),(53,58),(46,58),(40,54),(36,52)], 1)
        poly([(37,46),(41,46),(44,49),(47,54),(53,53),(54,55),(52,57),(46,56),(40,52)], 5)
        reach = 8 if key else 0
        poly([(43+reach,51),(46+reach,50),(49+reach,51),(50+reach,53),(47+reach,55),(44+reach,54)], 8)
        line([(46+reach,51),(51+reach,50)], 9)
        line([(46+reach,53),(51+reach,52)], 9)

    # Perspective foreground station: navigation plotting table vs drive bank.
    poly([(2,58),(14,53),(39,54),(63,59),(63,63),(0,63)], 1)
    poly([(3,58),(15,54),(38,55),(60,59),(50,62),(11,62)], 3)
    line([(3,58),(15,54),(38,55),(60,59)], 13)
    if station == 0:
        poly([(11,58),(17,55),(34,56),(40,59),(33,61),(13,61)], 10)
        line([(15,59),(20,57),(31,57),(36,59)], 11)
        line([(21,60),(26,57),(31,60)], 12)
        dot(26+key*4,58,15)
        line([(43,58),(49,59),(52,60)], 14, 2)
        dot(46,59,12 if key else 15)
    else:
        poly([(9,58),(16,55),(30,56),(35,59),(30,61),(12,61)], 10)
        line([(14,58),(19,57),(23,58),(28,57),(31,59)], 12 if key else 11)
        poly([(38,57),(46,58),(53,60),(45,62),(37,60)], 13)
        for a in (40,43,46,49):
            dot(a,59+(a-40)//5,12 if key and a == 46 else 15)
    return im


def main():
    data = bytearray(24)
    # Both animation keys are visible together at native resolution.
    preview = Image.new('RGB', (384, 128), (7, 11, 18))
    for race in range(3):
        for station in range(2):
            idx = race * 2 + station
            ramp = [tuple(bytes.fromhex(c)) for c in RAMPS[idx].split()]
            words = [0] + [0x8000 | (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10)
                           for r, g, b in ramp]
            record = bytearray(struct.pack('>16H', *words))
            streams = []
            for key in range(2):
                image = draw_person(race, station, key)
                pixels = image.tobytes()
                packed = bytes((pixels[i] << 4) | pixels[i+1] for i in range(0, 4096, 2))
                streams.append(cel_codec.encode(packed))
                indexed = image.convert('P')
                palette = [(7, 11, 18)] + ramp
                indexed.putpalette([v for color in palette for v in color] + [0] * (768 - 3 * len(palette)))
                preview.paste(indexed.convert('RGB'), (race * 128 + key * 64, station * 64))
            record.extend(struct.pack('>HH', 36, 36 + len(streams[0])))
            record.extend(streams[0])
            record.extend(streams[1])
            data.extend(b'\0' * (-len(data) % 4))
            struct.pack_into('>I', data, idx * 4, len(data))
            data.extend(record)
            print(f'portrait {idx}: record {len(record)} bytes, frames {len(streams[0])}/{len(streams[1])} bytes')
    out = ROOT / 'assets/bridge-crew.bin'
    out.write_bytes(data)
    qa = ROOT / 'build/qa/planetfall'
    qa.mkdir(parents=True, exist_ok=True)
    preview.save(qa / 'bridge-crew-native.png')
    preview.resize((1536, 512), Image.Resampling.NEAREST).save(qa / 'bridge-crew.png')
    print(f'{out}: {len(data)} bytes')


if __name__ == '__main__':
    main()
