#!/usr/bin/env python3
"""Groundglass controller tour and capture audit.

The pilot is an isolated all-clear QA fixture, not evidence of earned wins.
Generate a scenario with `scenario`, seed a new save directory with `seed`,
and audit completed emulator runs with `proof`. No game state is injected.
"""
import argparse
import gzip
import json
import shutil
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import flight_probe
import flight_recovery
import groundglass_ground
import cel_codec
import qa_backup
from terrain_proof import native, rgb555

ROOT = Path(__file__).resolve().parents[1]
BASE, GROUP, SIZE = 0x76000, 7200, 21600
VERSION = 0x53470003


def require(condition, message):
    if not condition:
        raise ValueError(message)


def scenario():
    steps = [{'wait_ms': 14000, 'key': 'START'}]
    def key(name, delay=180):
        steps.append({'wait_ms': delay, 'key': name})
    for fleet in range(3):
        if fleet:
            key('RIGHT')
        key('START', 550)  # registry to chart; all-clear anchorage selects node 0
        for port in range(8):
            if port:
                key('RIGHT')
            key('A', 500)       # chart -> flight (dock differs at every node)
            key('START', 500)   # skip flight before its 112-frame timeout
            key('A', 700)       # briefing -> reel or ordinary field
            if port in (0, 5, 7):
                key('START', 650)
            label = f'p{fleet}-{port}'
            steps.append({'wait_ms': 650, 'state': label, 'capture': label})
            key('Y'); key('UP'); key('A', 350)  # command -> return to chart
        key('B', 500)
    return steps


def one_image(directory):
    images = list(directory.glob('*.bkr'))
    require(len(images) == 1, f'{directory}: expected exactly one .bkr, found {len(images)}')
    return images[0]


def seed(source, target, destination):
    source, target, destination = (p.resolve() for p in (source, target, destination))
    require(source.is_dir() and target.is_dir(), 'source and target key must be save directories')
    require(not destination.exists(), 'destination must not already exist')
    require(source not in destination.parents and target not in destination.parents,
            'destination must not be inside either input')
    source_image, target_image = one_image(source), one_image(target)
    image = bytearray(source_image.read_bytes())
    _, selected = flight_recovery.pilot_slots(source)
    require(selected['version'] == VERSION,
            'newest valid pilot must be v3 with a 10-byte payload')
    name, serial, positions = selected['name'], selected['serial'], selected['positions']
    data = bytearray(image[p] for p in positions)
    data[12:18] = bytes((255, 255, 255, 8, 8, 8))
    struct.pack_into('>I', data, 8, flight_recovery.checksum(VERSION, serial, data[12:]))
    for pos, byte in zip(positions, data):
        image[pos] = byte
    destination.mkdir(parents=True)
    # Preserve every source save byte except the selected pilot record; re-key
    # all Mednafen companion files to the target disc's existing save basename.
    for file in source.iterdir():
        if file.is_file() and file.suffix.lower() in qa_backup.EXTENSIONS:
            require(file.stem == source_image.stem, f'unexpected unrelated save key: {file.name}')
            out = destination / (target_image.stem + file.suffix)
            if file == source_image:
                out.write_bytes(image)
            else:
                shutil.copy2(file, out)
    print(json.dumps({'fixture': 'all-clear pilot; not earned wins', 'slot': name,
                      'serial': serial, 'destination': str(destination)}, indent=2))


def run_directory(path):
    if path.is_file():
        report = json.loads(path.read_text(encoding='utf-8-sig'))
        return Path(report['run']), Path(report['cue']).with_suffix('.map')
    report = json.loads((path / 'report.json').read_text(encoding='utf-8-sig'))
    return path, Path(report['cue']).with_suffix('.map')


def state_vram(path):
    raw = gzip.decompress(path.read_bytes())
    marker = b'\x04VRAM' + struct.pack('<I', 0x80000)
    def memory(chip):
        start=raw.index(marker,raw.index(chip))+len(marker)
        return memoryview(raw)[start:start+0x80000]
    return memory(b'VDP1\0'),memory(b'VDP2\0')


def relief_bitmap(blob,site,ground):
    """Independently compose a full native underlay from the pressed art records."""
    offsets=(*struct.unpack_from('>103I',blob),len(blob))
    def record(i): return blob[offsets[i]:offsets[i+1]]
    def pixels(i,w,h):
        raw=np.frombuffer(cel_codec.decode(record(i),w*h//2,word_padded=True),np.uint8)
        return np.column_stack((raw>>4,raw&15)).reshape(h,w)
    scene=record(67+site)
    mineral=np.frombuffer(ground,dtype='>u2',count=16,offset=2*GROUP)
    enamel=np.frombuffer(scene,dtype='>u2',count=16,offset=2)
    grain=np.vstack([pixels(scene[0]*4+i,128,16) for i in range(4)])
    plane=np.tile(mineral[grain.repeat(2,0).repeat(2,1)],(2,2))
    for obj,y,x in struct.iter_unpack('>BBH',scene[34:34+4*scene[1]]):
        stamp=pixels(48+obj,96,76)
        sy,sx=np.nonzero(stamp)
        plane[(y+sy)%256,(x+sx)%512]=enamel[stamp[sy,sx]]
    return plane


def inspect_capture(run, label, site, expected, relief, symbols, expedition=False):
    state, shot = run / (label + '.mc0'), run / (label + '.png')
    ram = flight_probe.ram_words(state)
    game = flight_probe.region(ram, symbols['game'], 3232)
    race = struct.unpack_from('>i', game)[0]
    mission = struct.unpack_from('>i', game, 40)[0]
    if expedition:
        info = flight_probe.probe(state, symbols)
        require(mission == -2 and race == (site-24)//3 and info['chapter'] == (site-24)%3
                and info['result'] == 0, f'{label}: not the requested active expedition')
    else:
        fighting = struct.unpack_from('>i', game, 36)[0]
        require(race == site//8 and mission == site%8 and fighting == 0,
                f'{label}: not the requested ordinary planning field')
    vram, vdp2 = state_vram(state)
    native_plane=np.frombuffer(vdp2,dtype='<u2',count=512*256).reshape(256,512)
    require(np.array_equal(native_plane,relief_bitmap(relief,site,expected)),
            f'{label}: scanned backdrop differs from the authored 512x256 scene')
    words = np.frombuffer(vram, dtype='<u2').astype('>u2').tobytes()
    require(words[BASE:BASE+SIZE] == expected, f'{label}: installed ground bytes differ from site {site}')
    selected = []
    for q in struct.iter_unpack('<16H', vram):
        if q[0] & 0x8000:
            break
        src, clut = q[4]*8, q[3]*8
        if (q[0] & 15) == 2 and q[2] == 0xc8 and clut == BASE:
            require(BASE+32 <= src < BASE+GROUP and (src-(BASE+32)) % 896 == 0
                    and q[5] == (4 << 8 | 56), f'{label}: invalid lane panel command')
            selected.append((src-BASE-32)//896)
    else:
        raise ValueError(f'{label}: VDP1 command table has no END')
    require(selected, f'{label}: no VDP1 commands select the lane slot')
    frame = cv2.imread(str(shot))
    require(frame is not None, f'{label}: missing capture')
    frame = native(frame)
    colors = rgb555(frame[35:155, 18:302])
    palette = np.frombuffer(expected[:32], dtype='>u2')[1:] & 0x7fff
    counts = {int(c): int(np.count_nonzero(colors == c)) for c in set(palette.tolist())}
    visible = {c: n for c, n in counts.items() if n >= 10}
    require(len(visible) >= 3 and sum(visible.values()) >= 100,
            f'{label}: insufficient actual lane RGB555 colors in captured field: {visible}')
    return {'site': site, 'name': groundglass_ground.NAMES[site], 'installed_bytes': SIZE,
            'verified_backdrop_texels':512*256,
            'lane_panels': sorted(set(selected)), 'visible_lane_colors': len(visible),
            'visible_lane_pixels': sum(visible.values()), 'state': str(state), 'capture': str(shot)}, frame


def proof(campaign, expedition, output):
    campaign, cmap = run_directory(campaign)
    expedition, emap = run_directory(expedition)
    cs, es = flight_probe.load_symbols(cmap), flight_probe.load_symbols(emap)
    require('game' in cs and all(k in es for k in ('game', 'tac', 'tacGates')),
            'disc linker maps lack required symbols')
    blob = (ROOT / 'assets/groundglass-ground.bin').read_bytes()
    relief=(ROOT/'assets/groundglass-relief.bin').read_bytes()
    installed = [groundglass_ground.installed_bytes(blob, site) for site in range(36)]
    require(all(len(x) == SIZE for x in installed), 'packed ground has incorrect installed size')
    # Compare decoded indices, not CLUT bytes: different pigment is not geometry.
    maps = [x[32:GROUP] for x in installed]
    seen = {}
    for site, pixels in enumerate(maps):
        require(pixels not in seen, f'duplicate packed lane pixel arrays: {seen.get(pixels)} and {site}')
        seen[pixels] = site
    records, frames = [], []
    for fleet in range(3):
        for port in range(8):
            site = fleet*8+port
            row, frame = inspect_capture(campaign, f'p{fleet}-{port}', site, installed[site], relief, cs)
            records.append(row); frames.append(frame)
    for fleet in range(3):
        for chapter in range(3):
            site = 24+fleet*3+chapter
            row, _ = inspect_capture(expedition, f'r{fleet}-c{chapter}-gate', site, installed[site], relief, es, True)
            records.append(row)
    output.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGB', (8*320, 3*(224+18)), (12, 12, 16))
    draw = ImageDraw.Draw(sheet)
    for i, frame in enumerate(frames):
        x, y = (i%8)*320, (i//8)*242
        sheet.paste(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), (x, y+18))
        draw.text((x+4, y+2), f'p{i//8}-{i%8} {groundglass_ground.NAMES[i]}', fill='white')
    sheet.save(output/'campaign-contact.png')
    report = {'fixture': 'all-clear pilot for navigation only; no campaign wins claimed',
              'method': 'exact VDP1 lane banks and VDP2 RGB555 bitmaps; distorted-sprite commands and native field pixels; lane uniqueness excludes palettes',
              'unique_packed_lane_maps': len(seen), 'fields': records,
              'visual_acceptance': 'pending human inspection', 'hardware_verified': False}
    (output/'groundglass-proof.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'report': str(output/'groundglass-proof.json'),
                      'contact_sheet': str(output/'campaign-contact.png'), 'fields': len(records)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('scenario', help='print controller-only scenario JSON')
    s = sub.add_parser('seed', help='create isolated all-clear v3 pilot fixture')
    s.add_argument('source_sav', type=Path); s.add_argument('target_key_sav', type=Path); s.add_argument('dest', type=Path)
    p = sub.add_parser('proof', help='audit campaign and expedition captures')
    p.add_argument('campaign_run', type=Path); p.add_argument('expedition_run', type=Path); p.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'scenario':
        print(json.dumps(scenario(), indent=2))
    elif args.command == 'seed':
        seed(args.source_sav, args.target_key_sav, args.dest)
    else:
        proof(args.campaign_run, args.expedition_run, args.output)


if __name__ == '__main__':
    main()
