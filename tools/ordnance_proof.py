"""Inspect actual Saturn effect sprites in saved VDP1 states and lossless movies.

Usage: python tools/ordnance_proof.py RUN_DIR [RUN_DIR ...]
Each run directory must contain display.mov and one or more .mc0 files.
"""
from pathlib import Path
import gzip
import json
import struct
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT = 320, 224
VRAM_SIZE = 0x80000
ATLAS = 0x76000
FLIGHT_FRAMES, FLEET_FRAMES = 7, 12
PHYSICAL_FRAMES = FLIGHT_FRAMES + 3*FLEET_FRAMES
ATLAS_END = ATLAS + 96 + PHYSICAL_FRAMES*128
FRAME_NAMES = ('TRACER', 'DUAL', 'LANCE', 'RESONANCE', 'COIL_A', 'COIL_B',
               'GLOB', 'CORE', 'FRONT', 'DEBRIS_A', 'DEBRIS_B', 'SUPPORT',
               'IGNITE','FLASH','SHOCK','PLUME','SHRED','EMBERS','ASH')


def signed(value):
    return value - 0x10000 if value & 0x8000 else value


def native(frame):
    return cv2.resize(frame, (330, 240), interpolation=cv2.INTER_AREA)[8:232, 5:325]


def rgb555(im):
    pix = (im >> 3).astype(np.uint16)
    return pix[:, :, 2] | (pix[:, :, 1] << 5) | (pix[:, :, 0] << 10)


def read_state(path):
    raw = gzip.decompress(path.read_bytes())
    marker = b'\x04VRAM' + struct.pack('<I', VRAM_SIZE)
    start = raw.index(marker, raw.index(b'VDP1\0')) + len(marker)
    vram = raw[start:start + VRAM_SIZE]
    if len(vram) != VRAM_SIZE:
        raise ValueError(f'{path}: truncated VDP1 VRAM')
    commands = []
    for q in struct.iter_unpack('<16H', vram):
        if q[0] & 0x8000:
            break
        commands.append(q)
    else:
        raise ValueError(f'{path}: VDP1 command table has no END')
    return vram, commands


def atlas(vram):
    if ATLAS_END > len(vram):
        raise ValueError('effect atlas outside VDP1 VRAM')
    palettes = [np.frombuffer(vram, dtype='<u2', count=16, offset=ATLAS + race * 32) & 0x7fff
                for race in range(3)]
    sprites = []
    for frame in range(PHYSICAL_FRAMES):
        words = np.frombuffer(vram, dtype='<u2', count=64, offset=ATLAS + 96 + frame*128)
        data = words.astype('>u2').view(np.uint8)
        indices = np.empty(256, dtype=np.uint8)
        indices[::2], indices[1::2] = data >> 4, data & 15
        sprites.append(indices.reshape(16, 16))
    return palettes, sprites


def decode_effects(vram, commands):
    palettes, sprites = atlas(vram)
    found = []
    for number, q in enumerate(commands):
        op = q[0] & 15
        source, clut = q[4] * 8, q[3] * 8
        physical = (source - (ATLAS + 96)) // 128
        race = (clut - ATLAS) // 32
        if not (0 <= physical < PHYSICAL_FRAMES and 0 <= race < 3
                and source == ATLAS + 96 + physical * 128 and clut == ATLAS + race * 32):
            continue
        source_w, source_h = ((q[5] >> 8) & 63) * 8, q[5] & 255
        if op not in (1, 2) or source_w != 16 or source_h != 16:
            continue
        if physical >= FLIGHT_FRAMES:
            bank, local = divmod(physical-FLIGHT_FRAMES, FLEET_FRAMES)
            if bank != race:
                raise ValueError(f'effect frame bank {bank} does not match CLUT fleet {race}')
            frame = FLIGHT_FRAMES + local
        else:
            frame = physical
        color = palettes[race][sprites[physical]]
        if op == 1:
            x, y = signed(q[6]) + 160, signed(q[7]) + 112
            end_x, end_y = signed(q[10]) + 160, signed(q[11]) + 112
            width, height = end_x - x, end_y - y
            if width <= 0 or height <= 0 or width > 4096 or height > 4096:
                continue
            x0, y0, x1, y1 = max(0, x), max(0, y), min(WIDTH, end_x), min(HEIGHT, end_y)
            if x0 >= x1 or y0 >= y1:
                continue
            full = cv2.resize(color.astype(np.uint16), (width, height), interpolation=cv2.INTER_NEAREST)
            crop = full[y0-y:y1-y, x0-x:x1-x]
            rect = (x0, y0, x1, y1)
        elif op == 2:
            corners = np.float32([[signed(q[i]) + 160, signed(q[i+1]) + 112]
                                  for i in (6, 8, 10, 12)])
            x0, y0 = max(0, int(np.floor(corners[:, 0].min()))), max(0, int(np.floor(corners[:, 1].min())))
            x1, y1 = min(WIDTH, int(np.ceil(corners[:, 0].max()))), min(HEIGHT, int(np.ceil(corners[:, 1].max())))
            if x0 >= x1 or y0 >= y1:
                continue
            transform = cv2.getPerspectiveTransform(np.float32([[0,0],[15,0],[15,15],[0,15]]), corners)
            warped = cv2.warpPerspective(color.astype(np.uint16), transform, (WIDTH, HEIGHT),
                                         flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT)
            crop, rect = warped[y0:y1, x0:x1], (x0, y0, x1, y1)
        else:
            continue
        mask = crop != 0
        if not mask.any():
            continue
        found.append({'command': number, 'frame': FRAME_NAMES[frame], 'race': race,
                      'physical_frame': physical,
                      'rect': rect, 'colors': crop, 'mask': mask, 'pixels': int(mask.sum())})
    return found


def snapshot_indices(movie, states):
    # The harness saves state, then takes a PNG. Find that actual PNG in
    # the movie to restrict the search to the same moment of the encounter.
    pending={}
    for state in states:
        png=state.with_suffix('.png')
        if png.is_file():
            pixels=native(cv2.imread(str(png)))[26:162:5,::5].tobytes()
            pending.setdefault(pixels,[]).append(state)
    indices={}
    video=cv2.VideoCapture(str(movie))
    try:
        for i in range(int(video.get(cv2.CAP_PROP_FRAME_COUNT))):
            if not pending: break
            ok,raw=video.read()
            if not ok: break
            key=native(raw)[26:162:5,::5].tobytes()
            for state in pending.pop(key,[]): indices[state]=i
    finally:
        video.release()
    return indices


def match_movie(movie, effects, around=None):
    video = cv2.VideoCapture(str(movie))
    if not video.isOpened():
        raise ValueError(f'cannot open movie: {movie}')
    total = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    first, last = (max(0, around - 90), min(total - 1, around + 24)) if around is not None else (0, total - 1)
    video.set(cv2.CAP_PROP_POS_FRAMES, first)
    best = None
    try:
        for index in range(first, last + 1):
            ok, raw = video.read()
            if not ok:
                break
            frame = rgb555(native(raw))
            matched = expected = 0
            for e in effects:
                x0, y0, x1, y1 = e['rect']
                mask = e['mask']
                expected += int(mask.sum())
                matched += int(((frame[y0:y1, x0:x1] == e['colors']) & mask).sum())
            if expected and (best is None or matched > best[0]):
                best = (matched, expected, index, native(raw))
    finally:
        video.release()
    return best


def inspect(run, sheets):
    movie = run / 'display.mov'
    labeled = sorted(run.glob('*.mc0'))
    states = labeled or sorted((run / 'mcs').glob('*.mc0'))
    if not movie.is_file() or not states:
        raise ValueError(f'{run}: requires display.mov and labeled .mc0 states (or mcs/*.mc0)')
    observations = []
    anchors=snapshot_indices(movie,states)
    source=(Path(__file__).resolve().parents[1]/'assets/ordnance.bin').read_bytes()
    for state in states:
        vram, commands = read_state(state)
        # A restore can take multiple scanouts to install field art. Registry
        # states do not yet own this bank. Start the comparison with the first
        # submitted field list (forts, inlays or the effect bank itself).
        if not any((q[0]&15) in (0,1,2) and
                   (0x6a000 <= q[4]*8 < 0x72ee0 or
                    ATLAS+96 <= q[4]*8 < ATLAS_END or
                    0x77c40 <= q[4]*8 < 0x79840) for q in commands):
            continue
        installed=np.frombuffer(vram[ATLAS:ATLAS_END],dtype='<u2').astype('>u2').tobytes()
        if installed!=source: raise ValueError(f'{state}: effect bank differs from packed art')
        effects = decode_effects(vram, commands)
        if not effects:
            continue
        best = match_movie(movie, effects, anchors.get(state))
        if best is None or not best[0]:
            raise ValueError(f'{state}: atlas effect commands found but no matching pixels in movie')
        matched, expected, index, frame = best
        pixels=rgb555(frame); seen=[]
        for e in effects:
            x0,y0,x1,y1=e['rect']
            hits=int(((pixels[y0:y1,x0:x1]==e['colors']) & e['mask']).sum())
            if hits>=6 and hits>=.35*e['pixels']:
                seen.append((e['frame'],e['race'],e['physical_frame']))
        observations.append({'state': str(state), 'commands_submitted': len(commands),
            'configured_ceiling': 1900, 'effect_commands_live_visible': len(effects),
            'effect_nontransparent_pixels': sum(e['pixels'] for e in effects),
            'submitted_frame_classes': sorted({e['frame'] for e in effects}),
            'submitted_physical_frames': sorted({e['physical_frame'] for e in effects}),
            'scanout_frame_classes': sorted({name for name,_,_ in seen}),
            'scanout_palette_slots': sorted({r for _,r,_ in seen}),
            'scanout_physical_frames':sorted({k for _,_,k in seen}),
            'movie_frame': index, 'pixel_matches': matched, 'expected_pixels': expected,
            'matched_fraction': round(matched / expected, 6), 'movie_image': frame})
    if not observations:
        raise ValueError(f'{run}: no real matched effect pixels in display.mov')
    for item in observations:
        sheets.append((run.name, item['movie_frame'], item.pop('movie_image')))
    return observations
def film(run, center):
    video=cv2.VideoCapture(str(Path(run)/'display.mov'))
    start=max(0,min(int(video.get(cv2.CAP_PROP_FRAME_COUNT))-120,center-60))
    video.set(cv2.CAP_PROP_POS_FRAMES,start)
    frames=[]
    try:
        for i in range(120):
            ok,pix=video.read()
            if not ok: break
            if i%2==0: frames.append(native(pix)[26:162,:,::-1].copy())
    finally:
        video.release()
    return frames




def main(args):
    if not args:
        raise SystemExit('usage: python tools/ordnance_proof.py RUN_DIR [RUN_DIR ...]')
    sheets = []
    report = []
    for arg in args:
        report.append({'run': str(Path(arg).resolve()), 'states': inspect(Path(arg).resolve(), sheets)})
    out = Path(__file__).resolve().parents[1] / 'build' / 'qa'
    out.mkdir(parents=True, exist_ok=True)
    report_path = out / 'ordnance-proof.json'
    report_path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    # Native-size frames as captured; labels are outside each image tile.
    tile_w, tile_h = 320, 242
    sheet = Image.new('RGB', (tile_w * min(3, len(sheets)), tile_h * ((len(sheets)+2)//3)), 'black')
    for n, (name, index, pixels) in enumerate(sheets):
        x, y = (n % 3) * tile_w, (n // 3) * tile_h
        image = Image.fromarray(cv2.cvtColor(pixels, cv2.COLOR_BGR2RGB))
        sheet.paste(image, (x, y + 18))
        ImageDraw.Draw(sheet).text((x + 3, y + 2), f'{name} frame {index}', fill='white')
    sheet.save(out / 'ordnance-contact.webp', 'WEBP', lossless=True, quality=100)
    clips=[film(r['run'],max(r['states'],key=lambda s:s['pixel_matches'])['movie_frame'])
           for r in report[:3]]
    reels=[Image.fromarray(np.concatenate(row,axis=1)) for row in zip(*clips)]
    if reels: reels[0].save(out/'long-signal-fire.webp',save_all=True,append_images=reels[1:],duration=33,loop=0,lossless=True)
    print(json.dumps({'report': str(report_path), 'contact_sheet': str(out / 'ordnance-contact.webp'), 'runs': report}, indent=2))


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, IndexError) as exc:
        raise SystemExit(str(exc))
