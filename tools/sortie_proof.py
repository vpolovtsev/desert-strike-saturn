#!/usr/bin/env python3
"""Verify captured Saturn sortie armory art against the packed source assets."""
from pathlib import Path
import json
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw

import cel_codec

ROOT = Path(__file__).resolve().parents[1]
SIZE = (96, 80)
FRAME_BYTES = 3840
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


def word_span(blob, pos, size):
    raw=bytearray()
    while len(raw)<size:
        if pos+2>len(blob): raise ValueError("truncated word-run tag")
        tag=struct.unpack_from(">H",blob,pos)[0];pos+=2
        n=(tag&32767)*2
        if not n or len(raw)+n>size: raise ValueError("invalid word-run size")
        if tag&32768:
            raw.extend(bytes(n))
        else:
            if pos+n>len(blob): raise ValueError("truncated literal words")
            raw.extend(blob[pos:pos+n]);pos+=n
    return bytes(raw),pos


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

    poses_for_live = []
    field_counts = []
    spans = []
    for idx, start in enumerate(wing_offsets):
        stop = wing_offsets[idx + 1] if idx + 1 < len(wing_offsets) else len(wing)
        if start + 48 > stop or stop > len(wing):
            raise ValueError(f"invalid field chassis span {idx}: {start}:{stop}")
        record = wing[start:stop]
        if len(record) < 48:
            raise ValueError(f"truncated field chassis record {idx}")
        tags=struct.unpack_from(">8H",record,32)
        frame_offsets=[n&32767 for n in tags]
        if frame_offsets[0] != 48 or any(a >= b for a, b in zip(frame_offsets, frame_offsets[1:])):
            raise ValueError(f"invalid eight-pose offsets in field chassis {idx}")
        hashes=set();bounds=[]
        for p,(a,b) in enumerate(zip(frame_offsets,(*frame_offsets[1:],len(record)))):
            if (a|b|start)&1: raise ValueError(f"unaligned record {idx}:{p}")
            frame=cel_codec.decode(record[a:b],960,word_padded=True)
            if p==0: idle=frame
            elif tags[p]&32768: frame=bytes(l^r for l,r in zip(frame,idle))
            hashes.add(frame)
            tex=unpack4(frame,48,40); yy,xx=np.nonzero(tex)
            bounds.append([int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)])
            if idx==3: poses_for_live.append(np.repeat(np.repeat(tex,2,axis=1),2,axis=0))
        spans.append({"chassis": NAMES[idx // 5][idx % 5], "start": start, "end": stop,
                      "bytes": stop - start, "poses": 8})
        field_counts.append({"chassis": NAMES[idx // 5][idx % 5], "unique_frames": len(hashes),
                             "bounds": bounds})

    motion = {}
    for name in ("live","motion"):
        actual=sample(run / f"r0-k3-{name}.png")
        fraction,p,matched,count=max((s[2],p,s[0],s[1]) for p,tex in enumerate(poses_for_live)
                                     for s in [score(actual,tex,palettes[3][0])])
        if fraction<MIN_MATCH: raise ValueError(f"{name}: no matching Patchwing pose ({fraction:.3%})")
        motion[name]=dict(pose=p,matching_opaque=matched,opaque=count,fraction=round(fraction,6))

    turn_blob=(ROOT/"assets/union-turns.bin").read_bytes()
    turns,pos=word_span(turn_blob,0,24*960)
    aft,end=word_span(turn_blob,pos,12*960)
    if end!=len(turn_blob): raise ValueError("unexpected trailing direction data")
    turns+=aft
    expected=np.asarray(Image.open(ROOT/"build/candidates/wing-turns.png").convert("RGB"),dtype=np.int16)
    for a in range(3):
        for k in range(3):
            for p in range(4):
                frame=(a*3+k)*4+p;box=(k*3+a)*40
                tex=unpack4(turns[frame*960:(frame+1)*960],48,40)
                sample_rgb=expected[box:box+40,p*48:(p+1)*48]
                if score(sample_rgb,tex,palettes[k][0])[2]<.99:
                    raise ValueError(f"direction bank disagrees with baked pose {k}:{a}:{p}")

    output = ROOT / "build" / "qa"
    output.mkdir(parents=True, exist_ok=True)
    gallery.save(output / "sortie-roster.png")
    report = {"run": str(run), "source_assets": {"studio_views": str(studio_path),
              "wing_frames": str(wings_path), "specialist_cluts": str(specialists_path)},
              "opaque_pixel_tolerance": TOLERANCE, "required_match_fraction": MIN_MATCH,
              "armory": matches, "additional_views": extra, "motion": motion,
              "field_spans": spans, "field_frames": field_counts, "directional_frames":36,
              "gallery": str(output / "sortie-roster.png")}
    (output / "sortie-proof.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(matches)} armory captures; wrote {output / 'sortie-proof.json'}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python tools/sortie_proof.py RUN")
    main(sys.argv[1])
