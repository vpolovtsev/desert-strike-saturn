"""Generate six seamless 32x64 RGB555 Saturn field materials, in VDP1 order."""
from math import cos, pi, sin
from pathlib import Path
import struct

WIDTH, HEIGHT = 32, 64


def periodic_noise(x, y, ax, ay, seed):
    """A smooth, exactly tiling low-frequency field from wrapped harmonics."""
    return (0.48 * sin(2*pi*(x*ax + y*ay) + seed)
            + 0.31 * cos(2*pi*(2*x*ax - y*ay) + seed*1.7)
            + 0.21 * sin(2*pi*(x*ax + 2*y*ay) - seed*0.6))


def pebble_field(x, y, seed):
    """Muted irregular pebble relief; wrapped centers avoid edge seams."""
    value = 0.0
    for cy in range(0, HEIGHT, 8):
        for cx in range(0, WIDTH, 8):
            # Integer hash supplies repeatable sub-cell center and scale jitter.
            h = (cx * 73856093 ^ cy * 19349663 ^ seed * 83492791) & 0xffffffff
            px = (cx + ((h & 255) / 255 - 0.5) * 4) % WIDTH
            py = (cy + (((h >> 8) & 255) / 255 - 0.5) * 4) % HEIGHT
            dx = min((x-px) % WIDTH, (px-x) % WIDTH)
            dy = min((y-py) % HEIGHT, (py-y) % HEIGHT)
            radius = 2.0 + ((h >> 16) & 255) / 255 * 1.5
            distance = (dx*dx/(radius*radius) + dy*dy/(radius*radius*1.35)) ** 0.5
            if distance < 1.8:
                value += (1.8-distance) * (1.0 if distance < 0.75 else 0.45)
    return value


out = bytearray()
# Ordering is biome-major within each palette: Mesa, Vault, Fen for each zone.
for zone in range(2):
    for biome in range(3):
        for y in range(HEIGHT):
            for x in range(WIDTH):
                broad = periodic_noise(x/WIDTH, y/HEIGHT, 1, 1, 0.8 + biome*2.1)
                weathering = periodic_noise(x/WIDTH, y/HEIGHT, 3, 2, 1.3 + biome*1.7)
                relief = broad*7 + weathering*2.8 + pebble_field(x, y, biome+11)*2.1
                if biome == 0:
                    base = (130, 76, 48) if not zone else (164, 103, 61)
                    # Broad, broken mineral discoloration rather than hard strata.
                    streak = periodic_noise(x/WIDTH, y/HEIGHT, 1, 4, 2.2)
                    relief += streak * 3.2
                    rgb = (base[0] + relief, base[1] + relief*0.79, base[2] + relief*0.57)
                    dust = max(0, periodic_noise(x/WIDTH, y/HEIGHT, 2, 3, 4.6)) * 3
                    rgb = (rgb[0]+dust, rgb[1]+dust, rgb[2]+dust*0.75)
                elif biome == 1:
                    base = (67, 72, 93) if not zone else (91, 83, 103)
                    # Gneiss remains smoky and quiet; sparse, softened seams.
                    vein = periodic_noise(x/WIDTH, y/HEIGHT, 2, 1, 0.35)
                    rgb = (base[0]+relief*0.63, base[1]+relief*0.72, base[2]+relief)
                    if zone and vein > 0.88:
                        rgb = (rgb[0]+7, rgb[1]+5, rgb[2]-1)
                    elif not zone and vein > 0.96:
                        rgb = (rgb[0]+5, rgb[1]+3, rgb[2]-2)
                else:
                    base = (49, 81, 69) if not zone else (61, 111, 91)
                    pool = periodic_noise(x/WIDTH, y/HEIGHT, 2, 2, 5.1)
                    rgb = (base[0]+relief*0.63, base[1]+relief*0.9, base[2]+relief*0.72)
                    # Localized pools and rushes blend into the marsh, not a grid.
                    if pool > 0.67:
                        rgb = (rgb[0]-3, rgb[1]+5, rgb[2]+7)
                    rush = periodic_noise(x/WIDTH, y/HEIGHT, 4, 1, 3.7)
                    if rush > 0.91:
                        rgb = (rgb[0]+1, rgb[1]+4, rgb[2]-2)
                    fungal = periodic_noise(x/WIDTH, y/HEIGHT, 5, 4, 7.3)
                    if zone and fungal > 0.975:
                        rgb = (rgb[0]+8, rgb[1]+3, rgb[2]+8)
                rgb = [max(0, min(255, int(channel))) for channel in rgb]
                color = 0x8000 | (rgb[0] >> 3) | ((rgb[1] >> 3) << 5) | ((rgb[2] >> 3) << 10)
                out.extend(struct.pack('>H', color))
root = Path(__file__).resolve().parents[1]
root.joinpath('assets/ground.spr').write_bytes(out)
candidate = root.joinpath('build/candidates/ground.spr')
candidate.parent.mkdir(parents=True, exist_ok=True)
candidate.write_bytes(out)
candidate.with_suffix('.spr.json').write_text(
    '{"source":"tools/field_ground.py","format":"VDP1 RGB555 big-endian",'
    '"dimensions":[32,64],"frames":6,"ordering":"Mesa,Vault,Fen per zone; zone 0 then zone 1",'
    '"generation":"deterministic periodic procedural mineral/weathering fields"}\n',
    encoding='utf-8')
