"""Measure exact native chassis pixels in the three qa_acting movies.

Usage: python tools/acting_proof.py MERIDIAN_RUN COURT_RUN CHOIR_RUN
The report is evidence of matches, not a substitute for inspecting the movies.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image

from sortie_proof import field_bank

ROOT = Path(__file__).resolve().parents[1]
RACES = ("meridian", "court", "choir")
OUT = ROOT / "build" / "qa" / "groundglass"
FIELD = slice(26, 162)


def native(raw):
    h, w = raw.shape[:2]
    if h < 240 or w < 330:
        raise ValueError(f"movie frame is too small for native sampling: {w}x{h}")
    return raw[::h // 240, ::w // 330][8:232, 5:325]


def rgb555(bgr):
    p = (bgr >> 3).astype(np.uint16)
    return p[:, :, 2] | (p[:, :, 1] << 5) | (p[:, :, 0] << 10)


def anchors(words, mask):
    """Three spatially separate sets of four distinct, locally rare colors."""
    colors, counts = np.unique(words[mask], return_counts=True)
    order = colors[np.argsort(counts)]
    sets = []
    for seed in range(3):
        chosen = []
        for color in np.roll(order, -seed * 3):
            points = np.column_stack(np.nonzero(mask & (words == color)))
            if not len(points):
                continue
            if not chosen:
                # Different first points make the backup sets useful under occlusion.
                targets = ((0, 0), (words.shape[0], words.shape[1]),
                           (0, words.shape[1]))
                target = np.array(targets[seed])
                point = points[np.argmin(((points - target) ** 2).sum(axis=1))]
            else:
                prior = np.array([(a[0], a[1]) for a in chosen])
                distance = ((points[:, None, :] - prior[None, :, :]) ** 2).sum(axis=2)
                point = points[np.argmax(distance.min(axis=1))]
            chosen.append((int(point[0]), int(point[1]), int(color)))
            if len(chosen) == 4:
                break
        if len(chosen) >= 3 and chosen not in sets:
            sets.append(chosen)
    return sets


def make_templates(race, primary, turns, specialists):
    result = []
    for kind in range(5):
        index = race * 5 + kind
        banks = [("primary", primary[index])]
        if race == 0 and kind < 3:
            banks += [(f"turn{a}", turns[kind * 3 + a]) for a in range(3)]
        for bearing, (base, poses) in banks:
            for kit, palette in (("base", base), ("specialist", specialists[index])):
                palette = np.asarray(palette, dtype=np.uint16) & 0x7fff
                for pose, indices in enumerate(poses):
                    for flip in (False, True):
                        image = indices[:, ::-1] if flip else indices
                        yy, xx = np.nonzero(image)
                        if not len(yy):
                            continue
                        top, left = int(yy.min()), int(xx.min())
                        image = image[top:yy.max() + 1, left:xx.max() + 1]
                        mask = image != 0
                        words = palette[image]
                        sets = anchors(words, mask)
                        if not sets:
                            continue
                        y, x = np.nonzero(mask)
                        result.append(dict(kind=kind, pose=pose, bearing=bearing,
                                           kit=kit, flip=flip, y=y, x=x, w=image.shape[1],
                                           h=image.shape[0], top=top, left=left,
                                           values=words[mask], anchors=sets))
    return result


def observe(field, templates):
    # Build each color's coordinate list at most once per frame.
    cache, matches = {}, []
    height, width = field.shape
    for t in templates:
        h, w = t["h"], t["w"]
        origins = set()
        for group in t["anchors"]:
            ay, ax, color = group[0]
            if color not in cache:
                cache[color] = np.nonzero(field == color)
            y, x = cache[color]
            y, x = y - ay, x - ax
            valid = (y >= 0) & (x >= 0) & (y + h <= height) & (x + w <= width)
            y, x = y[valid], x[valid]
            for by, bx, value in group[1:]:
                if not len(y): break
                keep = field[y + by, x + bx] == value
                y, x = y[keep], x[keep]
            origins.update(zip(y.tolist(), x.tolist()))
        support = len(t["values"])
        if support < 32:
            continue
        for y, x in origins:
            same = int(np.count_nonzero(field[y + t["y"], x + t["x"]] == t["values"]))
            fraction = same / support
            if fraction > (0.95 if support < 100 else 0.85) and same >= 32:
                matches.append((fraction, same, y, x, h, w, t))

    # Competing templates for the same sprite must not award indistinguishable poses.
    matches.sort(key=lambda m: (m[0], m[1]), reverse=True)
    accepted = []
    while matches:
        best = matches.pop(0)
        _, _, y, x, h, w, t = best
        rivals, remaining = [], []
        for other in matches:
            _, _, oy, ox, _, _, ot = other
            # Compare poses at the same world foot. Overlapping bounding
            # rectangles alone are not evidence of an ambiguous pose.
            if (ot["kind"] == t["kind"] and abs((ox - ot["left"]) - (x - t["left"])) <= 2
                    and abs((oy - ot["top"]) - (y - t["top"])) <= 2):
                rivals.append(other)
            else:
                remaining.append(other)
        matches = remaining
        if any(r[0] == best[0] and r[6]["pose"] != t["pose"] for r in rivals):
            continue
        accepted.append(best)
    return accepted


def main(runs):
    primary = field_bank((ROOT / "assets/wing-frames.bin").read_bytes(), 15)
    turns = field_bank((ROOT / "assets/union-turns.bin").read_bytes(), 9)
    specialists = np.frombuffer((ROOT / "assets/specialist-cluts.bin").read_bytes(),
                                dtype=">u2").reshape(15, 16)
    report = {"method": "native RGB555 opaque-pixel exact matches; sparse palette anchors",
              "sampling": "every second presentation from the restore input window",
              "races": {}}
    reels=[]
    for race, runarg in enumerate(runs):
        run = Path(runarg).resolve()
        movie = cv2.VideoCapture(str(run / "display.mov"))
        if not movie.isOpened():
            raise ValueError(f"cannot open {run / 'display.mov'}")
        total = int(movie.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = movie.get(cv2.CAP_PROP_FPS)
        if total <= 0 or fps <= 0:
            raise ValueError(f"{run}: movie has no usable frame count or frame rate")
        start = max(0, int(13.5*fps))
        movie.set(cv2.CAP_PROP_POS_FRAMES, start)
        templates = make_templates(race, primary, turns, specialists)
        counts = [Counter() for _ in range(5)]
        examples = [dict() for _ in range(5)]
        sampled, frames, action = 0, [], []
        for n in range(start, total):
            ok, raw = movie.read()
            if not ok:
                raise ValueError(f"{run}: movie ended at frame {n}, expected {total}")
            if (n - start) % 2:
                continue
            frame = native(raw)
            field = frame[FIELD]
            found = observe(rgb555(field), templates)
            sampled += 1
            frames.append(np.ascontiguousarray(field[:,:,::-1]))
            action.append(sum((1 if 1 <= m[6]['pose'] <= 10 else
                               3 if m[6]['pose'] >= 11 else 0) for m in found))
            for fraction, same, y, x, h, w, t in found:
                kind, pose = t["kind"], t["pose"]
                counts[kind][pose] += 1
                examples[kind].setdefault(str(pose), {
                    "frame": n, "seconds": round(n / fps, 3),
                    "field_xy": [x, y], "bearing": t["bearing"], "kit": t["kit"],
                    "flip": t["flip"], "matched_pixels": same,
                    "fraction": round(fraction, 4)})
        movie.release()
        # Choose a real rolling 1.6s take with the most visible acting;
        # consecutive sampled frames only, no interpolation or spliced poses.
        length=48
        if len(frames)<length or not any(action): raise ValueError(f'{run}: no usable take')
        take=int(np.argmax(np.convolve(action,np.ones(length),mode='valid')))
        reels.append(frames[take:take+length])
        chassis = []
        for kind in range(5):
            poses = sorted(counts[kind])
            chassis.append({"kind": kind, "poses": poses,
                            "counts": {str(p): counts[kind][p] for p in poses},
                            "examples": examples[kind]})
        visible_chassis = [kind for kind in range(5) if counts[kind]]
        all_poses=set().union(*counts)
        report["races"][RACES[race]] = {
            "run": str(run), "movie_frames": total, "fps": fps,
            "sample_start": start, "sampled_frames": sampled, "chassis": chassis,
            "visible_chassis": visible_chassis,
            "gait_observed": any(p in all_poses for p in range(1, 11)),
            "attack_observed": any(p in all_poses for p in (11, 12)) and any(p in all_poses for p in (13, 14, 15)),
            "reel_start_frame": start+take*2}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "acting-motion.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    strips=[Image.fromarray(np.concatenate(row,axis=1)) for row in zip(*reels)]
    strips[0].save(OUT/'groundglass-combat.webp',save_all=True,append_images=strips[1:],
                   duration=round(2000/fps),loop=0,lossless=True)
    for name,r in report['races'].items():
        print(name, [c['poses'] for c in r['chassis']])
        if len(r['visible_chassis'])!=5 or not r['gait_observed'] or not r['attack_observed']:
            raise ValueError(name+': incomplete on-field model or action coverage')


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("usage: python tools/acting_proof.py MERIDIAN_RUN COURT_RUN CHOIR_RUN")
    main(sys.argv[1:])
