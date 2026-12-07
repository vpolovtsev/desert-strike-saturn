#!/usr/bin/env python3
"""Compare a captured VDP2 plane with the authored living landscape.

Usage: python tools/living_relief_proof.py SITE CAPTURE.mc0
The capture must be taken after the matching scene cut has completed.
"""
import argparse
import gzip
import struct
from functools import lru_cache
from pathlib import Path

import numpy as np
import cel_codec
import groundglass_ground

ROOT = Path(__file__).resolve().parents[1]
GROUP = 7200


@lru_cache(maxsize=36)
def height_grid(site):
    """The 32-pixel periodic node cache, in eighths of a pixel."""
    wave = (0, 1, 2, 5, 8, 11, 14, 15, 16, 15, 14, 11, 8, 5, 2, 1)
    biome = groundglass_ground.BIOMES[site]
    def node(x, y):
        h = (7*wave[(x+2*y+site*3)&15]
             + 5*wave[(x-2*y+site*5+3)&15]
             + 3*wave[(2*x+2*y+site+biome*3)&15])
        if biome==0: return (h-32 if h>112 else min(h,80))*3//4
        if biome==1: return ((h+12)&~31)*3//4
        return 8+h//16 if h<96 else 14+h-96
    return tuple(tuple(node(x, y) for x in range(16)) for y in range(8))


def height(site, x, y):
    """Height in pixels at a flat, wrapping screen-plane coordinate."""
    grid = height_grid(site)
    ix, iy, fx, fy = (x >> 5) & 15, (y >> 5) & 7, x & 31, y & 31
    a, b = grid[iy][ix], grid[iy][(ix+1)&15]
    c, d = grid[(iy+1)&7][ix], grid[(iy+1)&7][(ix+1)&15]
    return ((a*(32-fx)+b*fx)*(32-fy)+(c*(32-fx)+d*fx)*fy) >> 13


def warp(plane, site):
    """Reproduce the cut-only, toroidal column splat and directional light."""
    grid = height_grid(site)
    for x in range(512):
        ix, fx = x >> 5, x & 31
        nodes = [grid[k][ix]*(32-fx)+grid[k][(ix+1)&15]*fx
                 for k in range(8)]
        nodes.append(nodes[0])
        column = plane[:, x].copy()
        previous = -(nodes[0] >> 8)
        for y in range(1, 257):
            iy, f = (y >> 5) & 7, y & 31
            iy1 = (iy+1)&7
            h = (nodes[iy]*(32-f)+nodes[iy+1]*f) >> 13
            dest = y-h
            color = int(column[y & 255])
            gx = ((grid[iy][(ix+1)&15]-grid[iy][ix])*(32-f)
                  +(grid[iy1][(ix+1)&15]-grid[iy1][ix])*f)
            light = gx+nodes[iy1]-nodes[iy]
            t=((x*13+y*7)&31)*8+80
            shade=2 if light>t+610 else 1 if light>t else -2 if light< -t-610 else -1 if light< -t else 0
            while previous < dest:
                previous += 1
                d=max(-2,shade-int(previous<dest))
                plane[previous&255,x]=0x8000|sum(min(31,max(0,((color>>k)&31)+d))<<k for k in (0,5,10))


def bitmap(site, blob=None, ground=None):
    if blob is None:
        blob = (ROOT / 'assets/groundglass-relief.bin').read_bytes()
    if ground is None:
        ground = groundglass_ground.installed_bytes(
            (ROOT / 'assets/groundglass-ground.bin').read_bytes(), site)
    offsets=(*struct.unpack_from('>266I',blob),len(blob))
    def record(i):
        return blob[offsets[i]:offsets[i+1]]
    def pixels(i, w, h):
        raw = np.frombuffer(cel_codec.decode(record(i), w*h//2, word_padded=True), np.uint8)
        return np.column_stack((raw >> 4, raw & 15)).reshape(h, w)
    scene = record(67+site)
    mineral = np.frombuffer(ground, dtype='>u2', count=16, offset=2*GROUP)
    paint = np.frombuffer(scene, dtype='>u2', count=16, offset=2)
    grain = np.vstack([pixels(scene[0]*4+i, 128, 16) for i in range(4)])
    plane = np.tile(grain.repeat(2, 0).repeat(2, 1), (2, 2))
    bend=(0,6,17,20,14,5,-3,-10,-6,3,13,22,19,8,-2,-7)
    biome=groundglass_ground.BIOMES[site]
    for branch,segments in enumerate((10,5)):
        start=branch*2*GROUP+32
        packed=np.frombuffer(ground[start:start+8*896],dtype=np.uint8)
        tex=np.column_stack((packed>>4,packed&15)).reshape(8,56,32)
        for t in range(segments*32):
            seg,j=divmod(t,32)
            k=(site+seg+3*branch)%16
            center=(108 if branch else 57)+site*11%43+bend[k]+(bend[(k+1)%16]-bend[k])*j//32
            along=18+site*7%64+t
            w=min((4 if branch else 7)+(bend[k]+10)//8,t,segments*32-t)
            for h in range(-w,w+1):
                u,v=(center+h,along) if branch else (along,center+h)
                noise=u*97+v*37+site*83
                rim=abs(h)==w
                if rim and noise%4: continue
                grain=int(tex[(site+seg)%8,26+h,j])
                if biome==0:
                    rut=h==w-2 or h==2-w
                    if not rut and noise%8<5: continue
                    shade=2+grain//8 if rut else 4+grain//4
                elif biome==1:
                    if noise%64<4: continue
                    seam=(j+(h+16)//4*7)%16==0 or (h+16)%8==0
                    shade=3 if seam else 7 if rim else 5+grain//8
                else:
                    shade=6 if rim else 2+grain//8+int((t+h*3)%32<2)
                plane[(91+(u+v)//2)%256,(200+u-v)%512]=shade
    strips=[]
    for i in range(4):
        packed=np.frombuffer(cel_codec.decode(record(122+4*site+i),2048,word_padded=True),np.uint8)
        strips.append(np.column_stack([(packed>>k)&3 for k in (6,4,2,0)]).reshape(32,256))
    facies=np.frombuffer(scene,dtype='>u2',count=48,offset=34+4*scene[1])
    plane=np.concatenate((mineral,facies))[plane+16*np.vstack(strips).repeat(2,0).repeat(2,1)]
    warp(plane, site)
    for obj, y0, x0 in struct.iter_unpack('>BBH', scene[34:34+4*scene[1]]):
        y0 -= height(site, x0+48, y0+55)
        stamp=pixels(48+obj if obj<19 else 103+obj-19,96,76)
        sy, sx = np.nonzero(stamp)
        plane[(y0+sy)%256, (x0+sx)%512] = paint[stamp[sy, sx]]
    return plane


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=int, choices=range(36))
    parser.add_argument('state', type=Path)
    args = parser.parse_args()
    raw = gzip.decompress(args.state.read_bytes())
    marker = b'\x04VRAM'+struct.pack('<I', 0x80000)
    start = raw.index(marker, raw.index(b'VDP2\0'))+len(marker)
    actual = np.frombuffer(raw, dtype='<u2', count=512*256, offset=start).reshape(256, 512)
    expected = bitmap(args.site)
    mismatch = actual != expected
    count = int(np.count_nonzero(mismatch))
    if count:
        y, x = np.argwhere(mismatch)[0]
        raise SystemExit(f'{count} mismatched texels; first ({x},{y}): '
                         f'{actual[y,x]:04x} != {expected[y,x]:04x}')
    print(f'site {args.site}: all 131072 VDP2 texels match')


if __name__ == '__main__':
    main()
