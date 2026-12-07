#!/usr/bin/env python3
"""Measure deployment animation in an existing field-command movie.

Usage: python tools/field_motion_proof.py commands.json OUTDIR
No emulator is launched. Results describe captured emulator scanout only.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import field_command_proof as proof
from groundglass_relief import itinerary
from terrain_proof import native


WIDTH, HEIGHT = 320, 224
FIELD_TOP, FIELD_BOTTOM = 27, 164


def movie_native(frame):
    # Some recordings already contain exactly the active native raster.
    return frame if frame.shape[:2] == (HEIGHT, WIDTH) else native(frame)


def fingerprint(frame):
    # Use the native tactical field, not borders, HUD, or the scaling padding.
    return frame[FIELD_TOP:FIELD_BOTTOM:3, 12:308:3]


def capture_estimate(movie, picture, fps, count):
    st = movie.stat()
    birth = getattr(st, 'st_birthtime', st.st_ctime)
    duration = st.st_mtime - birth
    if duration <= 0:
        return None
    return max(0, min(count - 1, (picture.stat().st_mtime - birth) / duration * count))


def locate(movie, run):
    pictures = [[run / f'biome-{i}-idle-{j}.png' for j in range(1, 5)]
                for i in range(3)]
    refs = [[fingerprint(proof.image(p)) for p in row] for row in pictures]
    video = cv2.VideoCapture(str(movie))
    proof.require(video.isOpened(), f'cannot open movie: {movie}')
    fps = video.get(cv2.CAP_PROP_FPS)
    count = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
    proof.require(fps > 0 and count > 0, 'movie has no usable frame rate or frame count')
    estimates = [[capture_estimate(movie, p, fps, count) for p in row] for row in pictures]
    # Search the recording once. Timestamps break ties only; matching itself is
    # always against the cropped native pixels, not filesystem clock estimates.
    best = [[None] * 4 for _ in range(3)]
    index = 0
    try:
        while True:
            ok, raw = video.read()
            if not ok:
                break
            sample = fingerprint(movie_native(raw))
            for i in range(3):
                for j in range(4):
                    diff = cv2.absdiff(sample, refs[i][j])
                    changed = int(np.count_nonzero(np.any(diff != 0, axis=2)))
                    error = int(np.sum(diff, dtype=np.uint64))
                    estimate = estimates[i][j]
                    rank = (changed, error, abs(index - estimate) if estimate is not None else index)
                    if best[i][j] is None or rank < best[i][j][0]:
                        best[i][j] = (rank, index)
            index += 1
    finally:
        video.release()
    proof.require(index > 0, 'movie contains no decodable frames')
    matches = [[{'screenshot': str(pictures[i][j]), 'movie_frame': best[i][j][1],
                 'different_sampled_native_pixels': best[i][j][0][0],
                 'absolute_channel_error': best[i][j][0][1],
                 'sampled_native_pixels': int(refs[i][j].shape[0] * refs[i][j].shape[1]),
                 'exact_fingerprint': best[i][j][0][0] == 0}
                for j in range(4)] for i in range(3)]
    return fps, index, matches


def get_segment(movie, first, length):
    video = cv2.VideoCapture(str(movie))
    proof.require(video.isOpened(), f'cannot open movie: {movie}')
    video.set(cv2.CAP_PROP_POS_FRAMES, first)
    frames = []
    try:
        for _ in range(length):
            ok, raw = video.read()
            if not ok:
                break
            frames.append(movie_native(raw))
    finally:
        video.release()
    proof.require(len(frames) == length, f'movie ended while reading frame {first}')
    return frames


def rect_mask(bounds):
    mask = np.zeros((HEIGHT, WIDTH), dtype=bool)
    proof.mask_rect(mask, bounds, True)
    return mask


def region(x, y, offsets):
    return proof.rect(x, y, *offsets)


def habitat_sweep(obj, x, y):
    # Bounds include the stroke endpoints and a rasterization pixel. These are
    # moving VDP1 pieces, not the much larger painted NBG1 habitat.
    offsets = {
        19: (-15, -3, 18, 8), 21: (-15, -3, 18, 8),
        20: (-1, -23, 13, -15),
        22: (-3, -25, 14, -6), 29: (-3, -30, 14, -11),
        23: (-9, -6, 12, 5), 26: (-9, -6, 12, 5),
        24: (-14, -19, -2, -9),
        25: (-15, -15, 6, -3), 27: (-7, -6, 14, 6),
        28: (-11, -13, 12, 1),
    }
    return region(x, y, offsets.get(obj, (-11, -13, 12, 1)))


def scene_candidates(game, camera, biome):
    count = proof.integer(game, 96)
    slots = proof.integer(game, 88)
    proof.require(0 < count <= 40 and 0 < slots <= 20,
                  f'biome {biome}: invalid allied count or roster')
    units = [proof.project(*proof.position(game, i), camera) for i in range(count)]
    # deploy() emits both Tick Twins consecutively for one roster slot.
    assemblies, cursor = [], 0
    for slot in range(slots):
        kind = game[104 + slot * 4 + 2]
        copies = 2 if biome == 2 and kind == 0 else 1
        proof.require(cursor + copies <= count, f'biome {biome}: roster/count mismatch')
        assemblies.append(list(range(cursor, cursor + copies)))
        cursor += copies
    proof.require(cursor == count, f'biome {biome}: roster/count mismatch')
    forts = [proof.project(u, 88, camera) for u in (42, 23, 7)]
    habitats, landmarks = [], []
    for obj, x, y in itinerary(33 + biome):
        x = ((x + 48 - camera[0] + camera[1] - 40 + 40) & 511) - 40
        y = ((y + 55 - ((camera[0] + camera[1] - 40) >> 1) + 24) & 255) - 24
        if obj >= 19:
            habitats.append((obj, x, y))
        elif obj in (3, 4):
            landmarks.append(region(x + 13, y - 22, (-4, -2, 6, 15)))
    unit_occlusion = [region(x, y, (-28, -45, 29, 12)) for x, y in units]
    # livingFort's vanes are centred on the authored upper feature, not the
    # feet or the full 56x48 sprite. Add a pixel around the swept ellipse.
    anchors_x = ((1, 3, -1), (2, 2, 0), (3, 2, 1))
    anchors_y = ((-25, -27, -36), (-21, -25, -28), (-23, -27, -22))
    radii = ((3, 4, 4), (3, 4, 5), (3, 4, 5))
    fort_sweeps = []
    for tier, (x, y) in enumerate(forts):
        r = radii[biome][tier]
        fort_sweeps.append(region(x + anchors_x[biome][tier],
                                  y + anchors_y[biome][tier],
                                  (-r-1, -(r//2)-2, r+2, r//2+3)))
    land_sweeps = [habitat_sweep(obj, x, y) for obj, x, y in habitats]
    candidates = []
    for category, positions in (('unit', assemblies), ('fort', forts), ('habitat', habitats)):
        for i, entry in enumerate(positions):
            mask = np.zeros((HEIGHT, WIDTH), dtype=bool)
            if category == 'habitat':
                obj, x, y = entry
                bounds = land_sweeps[i]
                proof.mask_rect(mask, bounds, True)
                exclusions = unit_occlusion + fort_sweeps + landmarks + [r for j, r in enumerate(land_sweeps) if i != j]
                label = f'habitat {obj} at ({x},{y})'
            elif category == 'fort':
                x, y = entry
                bounds = fort_sweeps[i]
                proof.mask_rect(mask, bounds, True)
                exclusions = unit_occlusion + land_sweeps + landmarks + [r for j, r in enumerate(fort_sweeps) if i != j]
                label = f'{"HQ" if i == 2 else "fort " + str(i)} mechanism at ({x},{y})'
            else:
                members = entry
                parts = [region(*units[j], (-23, -24, 24, 6)) for j in members]
                bounds = (min(r[0] for r in parts), min(r[1] for r in parts),
                          max(r[2] for r in parts), max(r[3] for r in parts))
                for part in parts:
                    proof.mask_rect(mask, part, True)
                exclusions = fort_sweeps + land_sweeps + landmarks + [r for j, r in enumerate(unit_occlusion) if j not in members]
                label = f'purchase {i} units {",".join(map(str, members))}'
                # Crests can overlap the body and vary with the cel crop.
                for j in members:
                    x, y = units[j]
                    proof.mask_rect(mask, region(x, y, (-8, -45, 8, 8)), False)
            for other in exclusions:
                proof.mask_rect(mask, other, False)
            candidates.append((category, i, label, bounds, mask))
    return candidates


def analyze(frames, candidates):
    # Exact native pixel comparisons, not screen-wide counts attributed to an actor.
    base = frames[0]
    moving = np.zeros((HEIGHT, WIDTH), dtype=bool)
    for frame in frames[1:]:
        moving |= np.any(frame != base, axis=2)
    chosen = {}
    for category, index, label, bounds, mask in candidates:
        pixels = int(np.count_nonzero(moving & mask))
        score = (pixels, int(mask.sum()))
        if category not in chosen or score > chosen[category][0]:
            chosen[category] = (score, index, label, bounds, mask)
    for category in ('unit', 'fort', 'habitat'):
        proof.require(category in chosen, f'no {category} candidates')
    return moving, chosen


def pose_indices(frames, mask):
    # Choose real scanouts with the largest native differences, never interpolants.
    first = frames[0]
    second = max(range(len(frames)), key=lambda n: np.count_nonzero(np.any(frames[n] != first, axis=2) & mask))
    third = max(range(len(frames)), key=lambda n: min(
        np.count_nonzero(np.any(frames[n] != frames[k], axis=2) & mask) for k in (0, second)))
    return [0, second, third]


def cadence(frames, fps):
    # Hash complete native scanouts, with an exact comparison on adjacent runs.
    distinct = set()
    longest = current = 0
    previous = None
    for frame in frames:
        distinct.add(hashlib.sha256(frame.tobytes()).digest())
        current = current + 1 if previous is not None and np.array_equal(frame, previous) else 1
        longest = max(longest, current)
        previous = frame
    return {'scanouts': len(frames), 'distinct_native_scanouts_sha256': len(distinct),
            'longest_identical_scanout_run': longest,
            'longest_identical_scanout_seconds': round(longest / fps, 6)}


def draw_sheet(outdir, rows):
    # Three categories per fleet, each with three native-pixel-nearest poses.
    cell_w, cell_h, scale = 150, 140, 2
    sheet = Image.new('RGB', (cell_w * 9, cell_h * 3), '#141920')
    draw = ImageDraw.Draw(sheet)
    for row, (frames, chosen) in enumerate(rows):
        for col, category in enumerate(('unit', 'fort', 'habitat')):
            score, _, label, bounds, mask = chosen[category]
            x0, y0, x1, y1 = bounds
            if not mask.any() or not score[0]:
                x = col * 3 * cell_w
                y = row * cell_h
                draw.text((x + 3, y + 2), f'fleet {row} {category}', fill='white')
                draw.text((x + 3, y + 15), 'No isolated motion sample', fill='#f0b0a0')
                continue
            for p, n in enumerate(pose_indices(frames, mask)):
                x = (col * 3 + p) * cell_w
                y = row * cell_h
                draw.text((x + 3, y + 2), f'fleet {row} {category} / frame +{n}', fill='white')
                draw.text((x + 3, y + 15), label, fill='#b9cad9')
                crop = frames[n][y0:y1, x0:x1].copy()
                if crop.size:
                    crop[~mask[y0:y1, x0:x1]] //= 4
                    image = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                    image = image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST)
                    sheet.paste(image, (x + (cell_w - image.width) // 2, y + 29))
    sheet.save(outdir / 'motion-sheet.png')


def write_preview(outdir, rows, fps):
    length = min(len(frames) for frames, _ in rows)
    images = []
    for n in range(length):
        panel = Image.new('RGB', (320, 360))
        for i, (frames, _) in enumerate(rows):
            crop = frames[n][27:147, :]
            panel.paste(Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)), (0, i * 120))
        images.append(panel)
    images[0].save(outdir / 'motion-preview.webp', save_all=True, append_images=images[1:],
                   duration=max(1, round(1000 / fps)), loop=0, lossless=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('commands', type=Path)
    parser.add_argument('outdir', type=Path)
    args = parser.parse_args()
    summary = json.loads(args.commands.read_text(encoding='utf-8-sig'))
    proof.require('field-command.json' in str(summary.get('scenario', '')), 'not the field-command scenario')
    proof.require(str(summary.get('status', '')).startswith('captured'), 'run did not complete capture')
    run = Path(summary['run'])
    if not run.is_absolute():
        run = args.commands.parent / run
    movie = Path(summary.get('video', run / 'display.mov'))
    if not movie.is_absolute():
        movie = args.commands.parent / movie
    symbols = proof.symbols_for(Path(summary['cue']))
    fps, total, matches = locate(movie, run)
    args.outdir.mkdir(parents=True, exist_ok=True)
    results, rows = [], []
    for i in range(3):
        game, camera = proof.state(run / f'biome-{i}-idle.mc0', symbols)
        proof.require(proof.integer(game, 0) == i and proof.integer(game, 44) == i,
                      f'biome {i}: fleet and locale do not match')
        proof.require(proof.integer(game, 36) == 0 and proof.integer(game, 40) == -1,
                      f'biome {i}: not idle skirmish planning')
        length = max(2, round(1.5 * fps))
        start = max(0, min(total - length, matches[i][0]['movie_frame'] - round(.2 * fps)))
        frames = get_segment(movie, start, length)
        candidates = scene_candidates(game, camera, i)
        moving, chosen = analyze(frames, candidates)
        regions, caveats = {}, []
        for category, index, label, bounds, mask in candidates:
            changed = moving & mask
            output = args.outdir / f'fleet-{i}-{category}-{index}-moving.png'
            Image.fromarray((changed * 255).astype(np.uint8), 'L').save(output)
            selected = chosen[category][1] == index
            entry = {'anchor': label, 'index': index, 'bounds_xyxy': bounds,
                     'unoccluded_pixels': int(mask.sum()),
                     'native_moving_pixels': int(changed.sum()), 'moving_mask': str(output),
                     'selected_for_sheet': selected}
            if selected:
                isolated = args.outdir / f'fleet-{i}-{category}-selected-isolated.png'
                Image.fromarray((mask * 255).astype(np.uint8), 'L').save(isolated)
                entry['isolated_mask'] = str(isolated)
                if not mask.any():
                    caveats.append(f'{category}: no visible unoccluded sample')
                elif not changed.any():
                    caveats.append(f'{category}: no isolated moving pixels observed in segment')
            if mask.any() and changed.any():
                entry['pose_movie_frames'] = [start + n for n in pose_indices(frames, mask)]
            regions.setdefault(category, []).append(entry)
        results.append({'fleet': i, 'camera_uv': camera, 'screenshot_matches': matches[i],
                        'segment_movie_frames_inclusive': [start, start + length - 1],
                        'segment_seconds': round(length / fps, 6),
                        'cadence': cadence(frames, fps), 'regions': regions, 'caveats': caveats})
        rows.append((frames, chosen))
    draw_sheet(args.outdir, rows)
    write_preview(args.outdir, rows, fps)
    report = {'movie': str(movie), 'movie_fps_metadata': fps, 'decoded_movie_frames': total,
              'fleets': results,
              'interpretation': 'Matches compare cropped native tactical-field pixels; a nonzero nearest match is not exact. Segments start 0.2 seconds before the first matched idle screenshot and may include adjacent activity; inspect the preview. Selected isolated masks show projected moving-part sweeps after overlap exclusions; sheet pixels outside those masks are darkened. Motion is exact temporal pixel difference, not semantic segmentation: underlying alternating fort cels, occlusion, other scene activity or movie artifacts can contribute. Static HUD is clipped and unit crest areas excluded. HQ and actors can be partially cropped. No isolated motion is not evidence that an actor is static. Repeat durations describe emulator movie scanout only, not SH profiling or physical hardware FPS.'}
    (args.outdir / 'motion-proof.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
