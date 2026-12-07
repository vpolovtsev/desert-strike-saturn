#!/usr/bin/env python3
"""Inspect field-command emulator evidence, without launching the emulator.

Usage: python tools/field_command_proof.py RUN_SUMMARY OUTDIR
RUN_SUMMARY is the emulator runner's report.json; its cue must have a matching
linker map. Images are native-resolution samples, not emulator timing proof.
"""
import argparse
import itertools
import json
import re
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import flight_probe
import qa_backup
from terrain_proof import native
from living_relief_proof import height

MATCH_SIZE = 3392
ORDER_OFFSET = 3232
VERSION = 0x44530004


def require(condition, message):
    if not condition:
        raise ValueError(message)


def symbols_for(cue):
    symbols = flight_probe.load_symbols(cue)
    text = Path(cue).with_suffix('.map').read_text()
    for address, name in re.findall(r'^\s*(0x[0-9a-fA-F]+)\s+(cameraV|camera)\s*$', text, re.M):
        symbols[name] = int(address, 16)
    require(all(k in symbols for k in ('game', 'camera', 'cameraV')), 'map missing game/camera symbols')
    return symbols


def state(path, symbols):
    ram = flight_probe.ram_words(path)
    game = bytes(flight_probe.region(ram, symbols['game'], MATCH_SIZE))
    camera = tuple(struct.unpack('>i', flight_probe.region(ram, symbols[k], 4))[0]
                   for k in ('camera', 'cameraV'))
    return game, camera


def integer(game, offset):
    return struct.unpack_from('>i', game, offset)[0]


def orders(game):
    u = struct.unpack_from('>40h', game, ORDER_OFFSET)
    v = struct.unpack_from('>40h', game, ORDER_OFFSET + 80)
    return list(zip(u, v))


def position(game, index):
    return struct.unpack_from('>ii', game, 264 + 36 * index)


def distance(a, b):
    return sum((x-y)**2 for x, y in zip(a, b))


def project(u, v, camera, site):
    cu,cv=camera; x,y=200+u-v,91+((u+v)>>1)
    return x-cu+cv-40,y-height(site,x,y)-((cu+cv-40)>>1)


def habitat_project(x,y,camera,site):
    cu,cv=camera; x+=48; y+=55
    return ((x-cu+cv)&511)-40,((y-height(site,x,y)-((cu+cv-40)>>1)+24)&255)-24


def fort_mechanisms(race, feet, mirrored=False):
    """Return living fort mechanism bounds from the shipped crop directory."""
    directory = (Path(__file__).resolve().parents[1] / 'assets/fort-motion.bin').read_bytes()[:72]
    result = []
    for tier, (x, y) in enumerate(feet):
        _, crop_x, crop_y, width, height = struct.unpack_from('>IBBBB', directory, (race * 3 + tier) * 8)
        if mirrored:
            crop_x = 56 - crop_x - width
        result.append(rect(x - 28 + crop_x, y - 44 + crop_y, 0, 0, width, height))
    return result


def fort_positions(camera, site):
    from garrison_layout import pads
    row=pads(site,0)
    return [project(u,174-row[0]+u,camera,site) for u in row]


def rect(x, y, left, top, right, bottom):
    return (max(0, x + left), max(27, y + top), min(320, x + right), min(164, y + bottom))


def mask_rect(mask, bounds, value):
    x0, y0, x1, y1 = bounds
    if x0 < x1 and y0 < y1:
        mask[y0:y1, x0:x1] = value


def image(path):
    raw = cv2.imread(str(path), cv2.IMREAD_COLOR)
    require(raw is not None, f'missing or unreadable image: {path}')
    return native(raw)


def biome(run, index, symbols):
    game, camera = state(run / f'biome-{index}-idle.mc0', symbols)
    require(integer(game, 0) == index and integer(game, 44) == index,
            f'biome {index}: fleet and locale do not match')
    require(integer(game, 36) == 0 and integer(game, 40) == -1,
            f'biome {index}: not idle skirmish planning')
    count = integer(game, 96)
    require(0 < count <= 40, f'biome {index}: invalid allied count')
    frames = [image(run / f'biome-{index}-idle-{n}.png') for n in range(1, 5)]
    masks = {}
    site=33+index
    unit = project(*position(game, 0), camera,site)
    feet=fort_positions(camera,site)
    forts=fort_mechanisms(index,feet)
    masks['starting_unit'] = np.zeros((224, 320), dtype=bool)
    masks['fort_tier_2'] = np.zeros((224, 320), dtype=bool)
    mask_rect(masks['starting_unit'], rect(*unit, -25, -39, 26, 9), True)
    # Tick Twins are purchased together and their two bodies overlap. Measure
    # that purchased formation, excluding all other formations, not its twin.
    for i in range(2 if index==2 else 1,count):
        mask_rect(masks['starting_unit'], rect(*project(*position(game, i), camera,site), -25, -39, 26, 9), False)
    mask_rect(masks['fort_tier_2'],forts[2],True)
    for bounds in forts[:2]:
        mask_rect(masks['fort_tier_2'],bounds,False)
    # Use the actual habitat stamps' projected footings, not the entire screen.
    # Overlay motion here cannot be a unit pose, fort, radar or status change.
    from groundglass_relief import itinerary
    masks['environment']=np.zeros((224,320),dtype=bool)
    for obj,x,y in itinerary(33+index):
        if obj<19: continue
        x,y=habitat_project(x,y,camera,site)
        mask_rect(masks['environment'],rect(x,y,-23,-29,24,12),True)
    for i in range(count):
        mask_rect(masks['environment'], rect(*project(*position(game, i), camera,site), -28, -42, 29, 12), False)
    for p in feet:
        mask_rect(masks['environment'], rect(*p, -30, -46, 30, 14), False)
    results = {}
    for name, mask in masks.items():
        require(mask.any(), f'biome {index}: empty {name} measurement region')
        pairs = []
        for a, b in itertools.combinations(range(4), 2):
            changed = np.any(frames[a] != frames[b], axis=2)
            pairs.append({'frames': [a + 1, b + 1], 'changed_pixels': int(np.count_nonzero(changed & mask))})
        ys, xs = np.nonzero(mask)
        require(max(p['changed_pixels'] for p in pairs)>=3,
                f'biome {index}: no visible motion at {name}')
        results[name] = {'bounds_xyxy': [int(xs.min()), int(ys.min()), int(xs.max()+1), int(ys.max()+1)],
                         'pixels_compared': int(mask.sum()), 'pairs': pairs}
    return {'race': integer(game, 0), 'locale': integer(game, 44), 'camera_uv': camera,
            'regions': results}, frames


def backup(run):
    images = list((run / 'sav').glob('*.bkr'))
    require(len(images) == 1, 'expected exactly one backup RAM image')
    image_data = images[0].read_bytes()
    slots, newest = qa_backup.inspect(image_data, 'match')
    records = []
    for name, serial, positions, size in slots:
        data = bytes(image_data[p] for p in positions)
        version = struct.unpack_from('>I', data)[0]
        require(version == VERSION and size == 12 + MATCH_SIZE, f'{name}: expected Match v4')
        records.append({'name': name, 'serial': serial, 'payload': data[12:]})
    return records, newest


def command_evidence(run, symbols):
    snapshots = {label: state(run / f'{label}.mc0', symbols)[0]
                 for label in ('recruited', 'tracking', 'posted', 'held', 'wing', 'released', 'restored')}
    recruited = snapshots['recruited']
    slots = integer(recruited, 88)
    require(0 < slots <= 20, 'invalid recruited roster count')
    roster = [tuple(recruited[104+4*i:108+4*i]) for i in range(slots)]
    require((3, 5, 2, 0) in roster and integer(recruited, 36) == 0, 'array not recruited in planning')
    count = integer(snapshots['wing'], 96)
    require(1 < count <= 40, 'wing must contain multiple units')
    require(integer(snapshots['wing'], 36) == 1, 'wing is not a live-wave checkpoint')
    single = orders(snapshots['posted'])
    require(single[0][0] > 0 and all(u == 0 for u, _ in single[1:]), 'posted order is not individual')
    require(orders(snapshots['held']) == single, 'individual post changed while holding')
    target = (single[0][0]-1, single[0][1])
    tracking, posted, held = (position(snapshots[k], 0) for k in ('tracking', 'posted', 'held'))
    require(all(a != b for a, b in zip(tracking, held)), 'selected unit did not change both axes since tracking')
    before, after = distance(posted, target), distance(held, target)
    require(after < before or after == 0, 'held unit neither reached nor moved closer to its post')
    group = orders(snapshots['wing'])
    live=[i for i in range(count) if struct.unpack_from('>h',snapshots['wing'],284+36*i)[0]>0]
    require(len(live)>=2 and all(group[i][0]>0 for i in live),'wing missed a living member')
    require(all(i in live or group[i]==single[i] for i in range(count)),
            'new order assigned to a casualty')
    if len(live)<=5:
        require(all(group[i][0]-group[live[0]][0]==12*j and group[i][1]==group[live[0]][1]
                    for j,i in enumerate(live)), 'living wing did not fan out about the cursor')
    require(orders(snapshots['released']) == [(0, 0)] * 40, 'whole wing was not released')
    require(orders(snapshots['restored']) == group, 'restored orders differ from paused wing')
    records, newest = backup(run)
    saved = records[newest]
    require(orders(saved['payload']) == group, 'newest v4 backup orders differ from wing')
    require(orders(records[1-newest]['payload']) == [(0, 0)] * 40,
            'older planning generation unexpectedly contains orders')
    require(integer(records[1-newest]['payload'], 36) == 0, 'older generation was not saved in planning')
    return {'roster': roster, 'tracking': tracking, 'posted': posted, 'held': held, 'target': target,
            'distance_squared_posted': before, 'distance_squared_held': after,
            'wing_orders': group[:count], 'backup_generation': saved['name'], 'backup_serial': saved['serial'],
            'backup_version': hex(VERSION), 'release_and_restore_exact': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_summary', type=Path)
    parser.add_argument('outdir', type=Path)
    args = parser.parse_args()
    summary = json.loads(args.run_summary.read_text(encoding='utf-8-sig'))
    require('field-command.json' in str(summary.get('scenario', '')), 'not the field-command scenario')
    require(str(summary.get('status', '')).startswith('captured'), 'run did not complete capture')
    run = Path(summary['run'])
    if not run.is_absolute():
        run = args.run_summary.parent / run
    symbols = symbols_for(Path(summary['cue']))
    commands = command_evidence(run, symbols)
    results, all_frames = [], []
    for i in range(3):
        result, frames = biome(run, i, symbols)
        results.append(result)
        all_frames.append(frames)
    args.outdir.mkdir(parents=True, exist_ok=True)
    sheet = Image.new('RGB', (4 * 320, 3 * 244), 'black')
    draw = ImageDraw.Draw(sheet)
    for i, frames in enumerate(all_frames):
        for j, frame in enumerate(frames):
            sheet.paste(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), (j * 320, i * 244 + 20))
            draw.text((j * 320 + 5, i * 244 + 3), f'biome {i} / idle {j+1}', fill='white')
    sheet.save(args.outdir / 'idle-contact.png')
    movie = [Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
             for frames in all_frames for frame in frames]
    movie[0].save(args.outdir / 'idle.webp', save_all=True, append_images=movie[1:], duration=700, loop=0, lossless=True)
    report = {'run': str(run), 'commands': commands, 'biomes': results,
              'interpretation': 'Pixel differences are localized observations, not proof of distinct per-role art. Screenshots follow their state capture; phase at the exact screenshot is not recorded. Camera is sampled once per biome. Emulator evidence is not hardware evidence.'}
    (args.outdir / 'field-command-proof.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
