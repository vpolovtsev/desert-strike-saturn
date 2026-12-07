"""Measure dense formation raster coverage from a Mednafen state and movie.

Usage: python tools/formation_proof.py RUN
Writes formation-raster.json and formation-raster.png in RUN. The preview
shows the best movie frame on the left and the composed chassis on black on
the right; the comparison is limited to field rows 26 through 161.
"""
from pathlib import Path
import gzip
import json
import struct
import sys

import cv2
import numpy as np

import groundglass_ground
from sortie_proof import field_bank
from terrain_proof import native, rgb555


WIDTH, HEIGHT = 320, 224
FIELD_TOP, FIELD_BOTTOM = 26, 162
VRAM_SIZE = 0x80000


def signed(value):
    return value - 0x10000 if value & 0x8000 else value


def read_commands(path):
    raw = gzip.decompress(path.read_bytes())
    marker = b'\x04VRAM' + struct.pack('<I', VRAM_SIZE)
    start = raw.index(marker, raw.index(b'VDP1\0')) + len(marker)
    vram = raw[start:start + VRAM_SIZE]
    if len(vram) != VRAM_SIZE:
        raise ValueError('truncated VDP1 VRAM in state')
    commands = []
    for q in struct.iter_unpack('<16H', vram):
        if q[0] & 0x8000:
            break
        src=q[4]*8
        if ((q[0]&15)==0 and q[2]==0x88 and
                (0x40000<=src<0x5c400 or 0x61c00<=src<0x67600 or
                 0x7c3c0<=src<0x7ee00)):
            commands.append(q)
    else:
        raise ValueError('VDP1 command table has no END')
    return vram, commands


def verify_installed(vram,site=35):
    """Match exactly one resident pair's active crops against source cels."""
    from ink_wing import PAIRS, active_records
    assets = Path(__file__).resolve().parents[1] / 'assets'
    memory = np.frombuffer(vram, dtype='<u2').astype('>u2').tobytes()
    cuts = (assets / 'field-cuts.bin').read_bytes()
    if len(cuts) != 3 * 24 * 8:
        raise ValueError('wrong field crop count')
    groups = field_bank((assets / 'wing-frames.bin').read_bytes(), 15)
    groups.extend(field_bank((assets / 'union-turns.bin').read_bytes(), 9))
    matches = []
    for bank, pair in enumerate(PAIRS):
        valid = True
        for record, (palette, keys) in enumerate(groups):
            x, y, w, h, base, step = struct.unpack_from(
                '>4B2H', cuts, (bank * 24 + record) * 8)
            if record not in active_records(pair):
                if any((x, y, w, h, base, step)):
                    valid = False
                    break
                continue
            address = 0x40000 + base * 8
            if not w or not h or address % 32 or step * 8 < w * h // 2:
                valid = False
                break
            if memory[address:address + 32] != palette.astype('>u2').tobytes():
                valid = False
                break
            address += 32
            for key in keys:
                tex = key[y:y+h, x:x+w]
                packed = ((tex[:, ::2] << 4) | tex[:, 1::2]).tobytes()
                if memory[address:address + step * 8] != packed.ljust(step * 8, b'\0'):
                    valid = False
                    break
                address += step * 8
            if not valid:
                break
        if valid:
            matches.append((bank, pair))
    if len(matches) != 1:
        raise ValueError(f'could not identify a unique resident fleet pair: {matches}')
    bank, pair = matches[0]
    counts = {'chassis': 0, 'specialist': 0, 'scenery': 0}
    counts['chassis'] = sum(
        32 + struct.unpack_from('>H', cuts, (bank * 24 + i) * 8 + 6)[0] * 16 * 8
        for i in active_records(pair))
    ground = groundglass_ground.installed_bytes((assets / 'groundglass-ground.bin').read_bytes(),site)
    def check(address, data, label):
        if memory[address:address + len(data)] != data:
            raise ValueError(f'{label} installation differs at {address:#x}')
        counts[label] += len(data)
    check(0x76000, ground, 'scenery')
    check(0x69a20, (assets / 'specialist-cluts.bin').read_bytes(), 'specialist')
    check(0x5c400, (assets / 'landmarks.bin').read_bytes(), 'scenery')
    props = (assets / 'biome-props.bin').read_bytes()
    check(0x68a00, props[:len(props)//2], 'scenery')
    check(0x7ee00, props[len(props)//2:], 'scenery')
    return {'pair': list(pair), 'bank': bank,
            'poses': len(active_records(pair)) * 16, 'exact_bytes': counts}


def compose(vram, commands):
    colors = np.zeros((HEIGHT, WIDTH), dtype=np.uint16)
    owners = np.full((HEIGHT, WIDTH), -1, dtype=np.int32)
    on_screen = 0
    for unit, q in enumerate(commands):
        width, height = ((q[5] >> 8) & 63) * 8, q[5] & 255
        source, clut = q[4] * 8, q[3] * 8
        size = width * height // 2
        if not width or not height or source + size > VRAM_SIZE or clut + 32 > VRAM_SIZE:
            raise ValueError(f'invalid texture or CLUT for chassis command {unit}')
        # State VRAM stores each Saturn word in little-endian byte order.
        palette = np.frombuffer(vram, dtype='<u2', count=16, offset=clut) & 32767
        words = np.frombuffer(vram, dtype='<u2', count=size // 2, offset=source)
        data = words.astype('>u2').view(np.uint8)
        indices = np.empty(size * 2, dtype=np.uint8)
        indices[0::2], indices[1::2] = data >> 4, data & 15
        indices = indices.reshape(height, width)
        if q[0] & 0x10:
            indices = indices[:, ::-1]
        if q[0] & 0x20:
            indices = indices[::-1, :]
        x, y = signed(q[6]) + 160, signed(q[7]) + 112
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(WIDTH, x + width), min(HEIGHT, y + height)
        if x0 >= x1 or y0 >= y1:
            continue
        on_screen += 1
        crop = indices[y0-y:y1-y, x0-x:x1-x]
        opaque = crop != 0
        color_view = colors[y0:y1, x0:x1]
        owner_view = owners[y0:y1, x0:x1]
        color_view[opaque] = palette[crop[opaque]]
        owner_view[opaque] = unit
    return colors, owners, on_screen


def best_frame(path, snapshot, colors, owners):
    mask = owners >= 0
    mask[:FIELD_TOP] = False
    mask[FIELD_BOTTOM:] = False
    expected = int(mask.sum())
    if not expected:
        raise ValueError('no predicted visible chassis pixels in field')
    video = cv2.VideoCapture(str(path))
    if not video.isOpened():
        raise ValueError(f'cannot open movie {path}')
    first, last = max(0, snapshot - 8), snapshot + 90
    video.set(cv2.CAP_PROP_POS_FRAMES, first)
    best = None
    try:
        for frame_number in range(first, last + 1):
            ok, raw = video.read()
            if not ok:
                break
            frame = native(raw)
            matches = (rgb555(frame) == colors) & mask
            count = int(matches.sum())
            if best is None or count > best[0]:
                best = (count, frame_number, frame, matches)
    finally:
        video.release()
    if best is None:
        raise ValueError(f'no movie frames in requested range {first}..{last}')
    return best, mask, expected, (first, last)


def snapshot_frame(run):
    ref=native(cv2.imread(str(run/'02-dense-engagement.png')))[FIELD_TOP:FIELD_BOTTOM:4,::4]
    video=cv2.VideoCapture(str(run/'display.mov'))
    try:
        for index in range(int(video.get(cv2.CAP_PROP_FRAME_COUNT))):
            ok,frame=video.read()
            if not ok:break
            if np.array_equal(native(frame)[FIELD_TOP:FIELD_BOTTOM:4,::4],ref):return index
    finally:
        video.release()
    raise ValueError('engagement snapshot not found in lossless recording')


def main(run):
    snapshot=snapshot_frame(run)
    vram, commands = read_commands(run / '02-dense-engagement.mc0')
    colors, owners, on_screen = compose(vram, commands)
    (matched, frame_number, frame, matches), mask, expected, window = best_frame(
        run / 'display.mov', snapshot, colors, owners)
    units = []
    for unit in range(len(commands)):
        visible = mask & (owners == unit)
        samples = int(visible.sum())
        if samples >= 8:
            hits = int(np.count_nonzero(matches & visible))
            units.append({'command': unit, 'predicted_visible_pixels': samples,
                          'matched': hits, 'coverage': hits / samples})
    coverage = matched / expected
    report = {
        'snapshot_frame': snapshot, 'search_frames_inclusive': list(window),
        'installed': verify_installed(vram),
        'best_frame': frame_number, 'chassis_commands': len(commands),
        'on_screen_chassis_commands': on_screen,
        'field_rows': [FIELD_TOP, FIELD_BOTTOM],
        'expected_visible_color_pixels': expected, 'matched': matched,
        'coverage': coverage, 'units_with_at_least_8_visible_pixels': len(units),
        'units': units,
    }
    # Saturn RGB555 has red in the low bits; OpenCV images are BGR.
    preview = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    for channel, shift in enumerate((10, 5, 0)):
        component = ((colors >> shift) & 31).astype(np.uint8)
        preview[:, :, channel] = (component << 3) | (component >> 2)
    preview[~mask] = 0
    if not cv2.imwrite(str(run / 'formation-raster.png'), np.hstack((frame, preview))):
        raise ValueError('could not write formation-raster.png')
    text = json.dumps(report, indent=2)
    (run / 'formation-raster.json').write_text(text + '\n')
    print(json.dumps({k:v for k,v in report.items() if k!='units'},indent=2))
    if len(commands) != 80 or coverage < 0.94:
        raise SystemExit('formation command count or raster coverage failed')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python tools/formation_proof.py RUN')
    main(Path(sys.argv[1]).resolve())
