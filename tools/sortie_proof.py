#!/usr/bin/env python3
"""Verify captured Saturn sortie armory art against the packed source assets."""
from pathlib import Path
import json
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

import cel_codec
from ink_wing import PAIRS, RECORDS, SLOTS, active_records

ROOT = Path(__file__).resolve().parents[1]
SIZE = (96, 80)
FRAME_BYTES = 3840
POSES = 16
PANEL = (16, 42, 112, 122)
NAMES = (
    ("Survey Kite", "Anchor Rig", "Horizon Array", "Patchwing", "Beacon Ram"),
    ("Halo Guard", "Vesper Harp", "Crown Lance", "Chime Warden", "Prism Fang"),
    ("Tick Twins", "Briar Eel", "Blister Pod", "Nurse Moth", "Rift Stag"),
)
RACES = ("Meridian", "Court", "Choir")
TOLERANCE = 8
MIN_MATCH = .99


def rgb_from_clut(words):
    words = np.asarray(words, dtype=np.uint16)
    return np.stack(((words & 31) * 8, ((words >> 5) & 31) * 8,
                     ((words >> 10) & 31) * 8), axis=-1).astype(np.uint8)


def unpack4(frame, w=96, h=80):
    packed = np.frombuffer(frame, dtype=np.uint8).reshape(h,w//2)
    indices = np.empty((h,w), dtype=np.uint8)
    indices[:, 0::2] = packed >> 4
    indices[:, 1::2] = packed & 15
    return indices


def sample(path):
    image = Image.open(path).convert("RGB")
    if image.size != (330,240):
        raise ValueError(f"expected native 330x240 Mednafen snapshot: {path} ({image.size})")
    return np.asarray(image.crop(tuple(n+d for n,d in zip(PANEL,(5,8,5,8)))))


def score(actual, indices, clut):
    opaque = indices != 0
    expected = rgb_from_clut(clut)[indices]
    delta = np.abs(actual.astype(np.int16) - expected.astype(np.int16))
    matches = np.all(delta <= TOLERANCE, axis=2) & opaque
    count = int(opaque.sum())
    return int(matches.sum()), count, (float(matches.sum()) / count if count else 0.0)


def require_match(path, frame, clut):
    indices = unpack4(frame)
    actual = sample(path)
    good, count, fraction = score(actual, indices, clut)
    result = {"capture": path.name, "matching_opaque": good, "opaque": count,
              "fraction": round(fraction, 6), "tolerance": TOLERANCE}
    if count == 0 or fraction < MIN_MATCH:
        raise ValueError(f"{path.name}: opaque source match {fraction:.3%} below 99%")
    return result, actual


def field_bank(blob,count):
    offsets=struct.unpack_from(f'>{count}I',blob)
    if offsets[0]!=count*4: raise ValueError('invalid bearing table')
    groups=[]
    for start,stop in zip(offsets,(*offsets[1:],len(blob))):
        record=blob[start:stop]
        clut=np.frombuffer(record,dtype='>u2',count=16)
        tags=struct.unpack_from(f'>{POSES}H',record,32)
        pos=[t&32767 for t in tags]+[len(record)]
        if pos[0]!=32+2*POSES or tags[0]&32768: raise ValueError('invalid anchor cel')
        frames=[]
        for i,(a,b) in enumerate(zip(pos,pos[1:])):
            if not a<b or (a|b|start)&1: raise ValueError('invalid cel span')
            frame=cel_codec.decode(record[a:b],960,word_padded=True)
            if i==0: idle=frame
            if tags[i]&32768: frame=bytes(x^y for x,y in zip(frame,idle))
            frames.append(unpack4(frame,48,40))
        groups.append((clut,frames))
    return groups


def main(run):
    run = Path(run).resolve()
    studio_path = ROOT / "assets" / "studio-views.bin"
    wings_path = ROOT / "assets" / "wing-frames.bin"
    specialists_path = ROOT / "assets" / "specialist-cluts.bin"
    studio = studio_path.read_bytes()
    wing = wings_path.read_bytes()
    specialists = specialists_path.read_bytes()
    studio_offsets = struct.unpack_from(">60I", studio)
    wing_offsets = struct.unpack_from(">15I", wing)
    if len(specialists) != 15 * 32:
        raise ValueError("specialist-cluts.bin must contain exactly fifteen CLUTs")

    views, palettes = [], []
    for idx in range(15):
        clut_pos = wing_offsets[idx]
        if clut_pos + 32 > len(wing):
            raise ValueError(f"wing CLUT {idx} outside wing-frames.bin")
        base_clut = np.frombuffer(wing[clut_pos:clut_pos + 32], dtype=">u2")
        variant_clut = np.frombuffer(specialists[idx * 32:(idx + 1) * 32], dtype=">u2")
        palettes.append((base_clut, variant_clut))
        for view in range(4):
            offset = studio_offsets[idx * 4 + view]
            end = studio_offsets[idx * 4 + view + 1] if idx * 4 + view + 1 < 60 else len(studio)
            if offset < 240 or end <= offset or end > len(studio):
                raise ValueError(f"invalid studio view span {idx}:{view} ({offset}:{end})")
            views.append(cel_codec.decode(studio[offset:end], FRAME_BYTES))

    matches = []
    gallery = Image.new("RGB", (5 * 112, 3 * 112), (24, 31, 42))
    draw = ImageDraw.Draw(gallery)
    for race in range(3):
        for kind in range(5):
            idx = race * 5 + kind
            base_path = run / f"r{race}-k{kind}-base.png"
            variant_path = run / f"r{race}-k{kind}-variant.png"
            for view in range(2):
                path = base_path if view == 0 else variant_path
                clut = palettes[idx][view]
                report, crop = require_match(path, views[idx * 4], clut)
                report.update({"race": RACES[race], "chassis": NAMES[race][kind],
                               "kind": kind, "variant": bool(view)})
                matches.append(report)
                if view == 0:
                    x, y = kind * 112 + 8, race * 112 + 5
                    gallery.paste(Image.fromarray(crop), (x, y))
                    draw.text((x, y + 82), NAMES[race][kind], fill=(232,229,207))

    extra = {}
    for view,suffix in enumerate(("flank","rear","action"),1):
        path=run / f"r0-k3-{suffix}.png"
        extra[suffix],_=require_match(path,views[3*4+view],palettes[3][0])

    banks=field_bank(wing,15)
    poses_for_live=[np.repeat(np.repeat(tex,2,axis=1),2,axis=0) for tex in banks[3][1]]
    field_counts=[]
    for idx,(_,frames) in enumerate(banks):
        unique=len({tex.tobytes() for tex in frames})
        if unique!=POSES: raise ValueError(f'chassis {idx} has only {unique} distinct poses')
        field_counts.append(dict(chassis=NAMES[idx//5][idx%5],unique_frames=unique))

    motion = {}
    for name in ("live","motion"):
        actual=sample(run / f"r0-k3-{name}.png")
        fraction,p,matched,count=max((s[2],p,s[0],s[1]) for p,tex in enumerate(poses_for_live)
                                     for s in [score(actual,tex,palettes[3][0])])
        if fraction<MIN_MATCH: raise ValueError(f"{name}: no matching Patchwing pose ({fraction:.3%})")
        motion[name]=dict(pose=p,matching_opaque=matched,opaque=count,fraction=round(fraction,6))

    bearings=field_bank((ROOT/'assets/union-turns.bin').read_bytes(),9)
    cuts=(ROOT/'assets/field-cuts.bin').read_bytes()
    if len(cuts)!=len(PAIRS)*RECORDS*8: raise ValueError('wrong field crop count')
    groups=banks+bearings
    for g,(clut,frames) in enumerate(groups):
        if g>=15 and not np.array_equal(clut,banks[(g-15)//3][0]):
            raise ValueError('turns must share their main chassis palette')
        if len({tex.tobytes() for tex in frames})!=POSES:
            raise ValueError(f'bearing {g} does not have {POSES} distinct poses')
    dimensions={}
    for pair_no,pair in enumerate(PAIRS):
        occupied=[]
        active=set(active_records(pair))
        for g,(_,frames) in enumerate(groups):
            cut=cuts[(pair_no*RECORDS+g)*8:(pair_no*RECORDS+g+1)*8]
            if g not in active:
                if cut!=bytes(8): raise ValueError(f'pair {pair}: inactive bearing {g} has a cut')
                continue
            x,y,w,h,base,step=struct.unpack('>4B2H',cut)
            a=0x40000+8*base;b=a+32+POSES*step*8
            if a%32: raise ValueError(f'pair {pair}: bearing {g} has an unaligned VDP1 CLUT')
            if not w or not h or not step or step*8<w*h//2 or w%8 or x%4 or x+w>48 or y+h>40:
                raise ValueError(f'pair {pair}: invalid bearing crop {g}')
            if not any(lo<=a<b<=hi for lo,hi in SLOTS):
                raise ValueError(f'pair {pair}: bearing {g} overruns its VDP1 gap')
            if any(a<d and c<b for c,d in occupied):
                raise ValueError(f'pair {pair}: bearings overlap at {g}')
            occupied.append((a,b))
            dim=(x,y,w,h,step)
            if g in dimensions and dimensions[g]!=dim:
                raise ValueError(f'pair {pair}: inconsistent crop for bearing {g}')
            dimensions[g]=dim
            cropped=[]
            for tex in frames:
                crop=tex[y:y+h,x:x+w]
                if np.count_nonzero(tex)!=np.count_nonzero(crop):
                    raise ValueError(f'pair {pair}: cropped away visible ink in bearing {g}')
                cropped.append(crop.tobytes())
            if len(set(cropped))!=POSES:
                raise ValueError(f'pair {pair}: cropped bearing {g} has duplicate poses')

    gallery.save(run / "sortie-roster.png")
    report = {"run": str(run), "source_assets": {"studio_views": str(studio_path),
              "wing_frames": str(wings_path), "specialist_cluts": str(specialists_path)},
              "opaque_pixel_tolerance": TOLERANCE, "required_match_fraction": MIN_MATCH,
              "armory": matches, "additional_views": extra, "motion": motion,
              "field_frames": field_counts, "directional_frames":9*POSES,
              "gallery": str(run / "sortie-roster.png")}
    (run / "sortie-proof.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(matches)} armory captures, {15*POSES} poses and {9*POSES} directional frames; {run/'sortie-proof.json'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python tools/sortie_proof.py RUN")
    main(sys.argv[1])
