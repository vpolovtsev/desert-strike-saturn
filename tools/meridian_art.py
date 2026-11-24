"""Render Meridian's units and buildings with a deterministic CPU mesh renderer.

Run from any directory: python tools/meridian_art.py
Requires Pillow and NumPy; no renderer, network, GPU, or external artwork.
"""
from pathlib import Path
import math

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / "build" / "candidates"
SCALE = 4
LIGHT = np.array((-0.35, -0.45, 0.82))
LIGHT /= np.linalg.norm(LIGHT)
ARMOR = (164, 180, 166)
PALE = (211, 216, 195)
DARK = (49, 65, 67)
BLACK = (25, 36, 41)
TEAL = (42, 167, 155)
GLASS = (42, 125, 129)
ORANGE = (235, 124, 48)
GLOW = (92, 245, 207)


class Scene:
    """Small opaque polygon mesh, painter sorted in orthographic camera space."""
    def __init__(self):
        self.faces = []

    def face(self, vertices, color, emissive=False):
        self.faces.append((np.asarray(vertices, dtype=float), color, emissive))

    def box(self, center, size, color):
        x, y, z = center
        a, b, c = (n / 2 for n in size)
        p = [(x-a,y-b,z-c), (x+a,y-b,z-c), (x+a,y+b,z-c), (x-a,y+b,z-c),
             (x-a,y-b,z+c), (x+a,y-b,z+c), (x+a,y+b,z+c), (x-a,y+b,z+c)]
        for indices in ((0,1,2,3), (0,1,5,4), (1,2,6,5),
                        (2,3,7,6), (3,0,4,7), (4,5,6,7)):
            self.face([p[i] for i in indices], color)

    def beam(self, start, end, radius, color, sides=8, emissive=False):
        start, end = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
        axis = end - start
        axis /= np.linalg.norm(axis)
        helper = np.array((0., 0., 1.)) if abs(axis[2]) < .9 else np.array((0., 1., 0.))
        u = np.cross(axis, helper)
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        ring = [radius * (u * math.cos(2*math.pi*i/sides) +
                          v * math.sin(2*math.pi*i/sides)) for i in range(sides)]
        a = [start + p for p in ring]
        b = [end + p for p in ring]
        self.face(a[::-1], color, emissive)
        self.face(b, color, emissive)
        for i in range(sides):
            j = (i + 1) % sides
            self.face((a[i], a[j], b[j], b[i]), color, emissive)


def kite(pose):
    s = Scene()
    # Forward is +X in every pose; pod pitch and exhaust length animate separately.
    s.box((0, 0, 1.20), (2.35, 1.05, .45), ARMOR)
    s.box((.35, 0, 1.48), (1.12, .82, .20), PALE)
    s.box((.60, 0, 1.62), (.64, .65, .12), GLASS)
    s.box((1.15, 0, 1.19), (.42, .58, .27), ORANGE)
    for y in (-.85, .85):
        s.box((-.25, y, 1.08), (2.65, .20, .18), DARK)
        s.box((-.48, y, 1.15 + (.08 if pose == 1 else -.05 if pose == 3 else 0)),
              (1.42, .50, .37), ARMOR)
        s.box((-.45, y, 1.37), (.72, .52, .08), PALE)
        s.beam((-1.30, y, 1.12), (-1.04, y, 1.12), .21, BLACK)
        s.beam((-1.31 - (.28 if pose == 2 else .12), y, 1.12),
               (-1.31, y, 1.12), .11, GLOW, emissive=True)
        s.box((.72, y, 1.08), (.28, .32, .12), ORANGE)
    s.box((-.35, 0, 1.79), (.55, .13, .28), PALE)
    return s


def rig(pose, stride=None):
    s = Scene()
    s.box((0, 0, 1.65), (1.55, 1.18, .95), DARK)
    s.box((.08, 0, 1.91), (1.45, 1.28, .45), ARMOR)
    s.box((.20, 0, 2.17), (1.10, 1.05, .12), PALE)
    s.box((.80, 0, 1.88), (.12, .70, .35), GLASS)
    s.box((-.18, 0, 2.30), (.38, .44, .17), ORANGE)
    for x in (-.58, .58):
        for y in (-.62, .62):
            # Alternating articulated legs, rather than flipping the whole sprite.
            step = ((0, .20, 0, -.20)[pose] if stride is None else stride) * (1 if x*y > 0 else -1)
            hip = (x, y, 1.48)
            knee = (x + step, y * 1.45, .80 + abs(step)*.3)
            foot = (x + step*1.6, y * 1.65, .18)
            s.beam(hip, knee, .18, ARMOR)
            s.beam(knee, foot, .13, DARK)
            s.beam((x+.12, y, 1.43), (knee[0]+.12, knee[1], knee[2]), .045, PALE)
            s.beam((knee[0], knee[1]-.13, knee[2]),
                   (knee[0], knee[1]+.13, knee[2]), .17, ORANGE)
            s.box(foot, (.62, .42, .16), BLACK)
    for y in (-.5, .5):
        s.box((-.22, y, 1.97), (.55, .12, .25), PALE)
    return s


def crawler(pose):
    s = Scene()
    for y in (-.73, .73):
        s.box((0, y, .35), (2.75, .52, .52), BLACK)
        s.box((0, y, .59), (2.60, .53, .10), DARK)
        for x in (-.92, -.46, 0, .46, .92):
            s.box((x, y*1.37, .36), (.10, .05, .34), ARMOR)
    s.box((-.12, 0, .72), (2.35, 1.15, .45), ARMOR)
    s.box((-.25, 0, .98), (1.55, .92, .18), PALE)
    s.box((-.70, 0, 1.18), (.65, .75, .34), DARK)
    s.box((-.75, 0, 1.39), (.45, .58, .12), TEAL)
    recoil = (.0, -.26, -.45, -.12)[pose]
    start = (-.65 + recoil, 0, 1.40)
    end = (1.70 + recoil, 0, 1.66)
    s.beam(start, end, .16, DARK, 10)
    s.beam((1.60+recoil, 0, 1.65), (1.83+recoil, 0, 1.68), .23, ORANGE)
    for x in (-.35, .05, .45, .85, 1.25):
        z = 1.40 + (x+.65)*.26/2.35
        s.beam((x+recoil, 0, z), (x+.10+recoil, 0, z+.01), .235, TEAL, 10)
    return s


def foundation(s, width, depth):
    s.box((0, 0, .14), (width, depth, .28), DARK)
    s.box((0, 0, .31), (width*.92, depth*.92, .10), ARMOR)
    for x in (-width*.35, width*.35):
        for y in (-depth*.35, depth*.35):
            s.box((x, y, .38), (.22, .22, .06), ORANGE)


def sentry():
    s = Scene()
    foundation(s, 1.9, 1.7)
    s.box((0, 0, .66), (1.05, .90, .62), ARMOR)
    s.beam((0, 0, .95), (0, 0, 1.30), .23, DARK)
    s.box((.08, 0, 1.36), (1.05, .85, .42), PALE)
    s.box((.35, 0, 1.59), (.38, .56, .08), TEAL)
    s.beam((.30, 0, 1.38), (1.23, 0, 1.49), .12, DARK)
    s.beam((1.17, 0, 1.48), (1.37, 0, 1.50), .16, ORANGE)
    return s


def battery():
    s = Scene()
    foundation(s, 2.6, 2.2)
    s.box((-.1, 0, .66), (1.95, 1.60, .55), ARMOR)
    s.box((-.24, 0, .98), (1.35, 1.26, .16), PALE)
    for y in (-.43, .43):
        s.box((-.45, y, 1.20), (.75, .38, .40), DARK)
        s.beam((-.45, y, 1.30), (1.45, y, 1.65), .13, ARMOR)
        for x in (.0, .46, .92):
            z = 1.30 + (x+.45)*.35/1.9
            s.beam((x, y, z), (x+.12, y, z+.02), .19, TEAL)
        s.beam((1.37, y, 1.63), (1.57, y, 1.67), .18, ORANGE)
    return s


def habitat():
    s = Scene()
    foundation(s, 3.5, 2.9)
    s.box((-.28, 0, .89), (2.18, 1.75, 1.05), ARMOR)
    s.box((-.28, 0, 1.46), (2.25, 1.82, .12), PALE)
    s.box((.83, 0, .89), (.13, 1.38, .65), DARK)
    for y in (-.48, 0, .48):
        s.box((.91, y, 1.03), (.06, .32, .28), GLASS)
    for y in (-1.00, 1.00):
        s.box((-.38, y, .79), (1.62, .36, .72), DARK)
        s.box((-.38, y, 1.18), (1.50, .38, .09), PALE)
        for x in (-.85, -.35, .15):
            s.box((x, y*1.19, .84), (.28, .04, .28), TEAL)
    s.box((-.45, 0, 1.78), (.92, .90, .58), ARMOR)
    s.box((-.45, 0, 2.10), (.98, .96, .09), PALE)
    s.box((.03, 0, 1.83), (.07, .64, .32), GLASS)
    s.beam((-.63, .15, 2.15), (-.63, .15, 2.80), .045, DARK)
    s.beam((-.63, .15, 2.70), (-.63, .15, 2.83), .09, ORANGE)
    return s


def project(vertices):
    x, y, z = vertices.T
    return np.column_stack(((x-y)*.866, (x+y)*.42-z))


def rotated(vertices, angle):
    theta = math.radians(angle)
    c, s = math.cos(theta), math.sin(theta)
    matrix = np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))
    return vertices @ matrix.T


def unit_scale(scenes, angles, bounds):
    """Fit every pose and bearing around the same projected world origin."""
    points = np.concatenate([project(rotated(v, angle))
                             for scene in scenes for angle in angles
                             for v, _, _ in scene.faces])
    w, h = bounds
    left = max(0.01, -points[:, 0].min())
    right = max(0.01, points[:, 0].max())
    above = max(0.01, -points[:, 1].min())
    below = max(0.01, points[:, 1].max())
    return min((w/2-1)/left, (w/2-1)/right, (h-6)/above, 6/below)


def render(scene, size, angle=0, scale=None, max_size=None):
    # Rotate actual geometry, not a flattened sprite; all bearings retain their origin.
    faces = [(rotated(v, angle), color, emissive) for v, color, emissive in scene.faces]
    projected = [project(v) for v, _, _ in faces]
    w, h = size
    if scale is None:
        points = np.concatenate(projected)
        lo, hi = points.min(axis=0), points.max(axis=0)
        bw, bh = max_size
        scale = min((bw-2)/(hi[0]-lo[0]), (bh-3)/(hi[1]-lo[1]))
        offset = np.array((w/2-(lo[0]+hi[0])*scale/2, h-2-hi[1]*scale))
        shadow_width = bw*.36
    else:
        offset = np.array((w/2, h-8))
        shadow_width = min(w*.32, scale*1.55)
    image = Image.new("RGBA", (w*SCALE, h*SCALE))
    draw = ImageDraw.Draw(image)
    ground = offset
    draw.ellipse(((ground[0]-shadow_width)*SCALE, (ground[1]-.8)*SCALE,
                  (ground[0]+shadow_width)*SCALE, (ground[1]+1)*SCALE),
                 fill=(20, 29, 30, 130))
    ordered = sorted(zip(faces, projected),
                     key=lambda item: np.mean(item[0][0][:, 0] + item[0][0][:, 1] +
                                              item[0][0][:, 2]*.15))
    for (vertices, color, emissive), points in ordered:
        normal = np.cross(vertices[1]-vertices[0], vertices[2]-vertices[0])
        length = np.linalg.norm(normal)
        if not length:
            continue
        intensity = 1.0 if emissive else .46 + .54*abs(np.dot(normal/length, LIGHT))
        shade = tuple(min(255, int(c*intensity)) for c in color)
        xy = (points*scale+offset)*SCALE
        draw.polygon([tuple(p) for p in xy], fill=(*shade, 255))
    return image.resize(size, Image.Resampling.LANCZOS)


def pack(images):
    data = bytearray()
    for image in images:
        a = np.asarray(image).astype(np.uint16)
        words = 0x8000 | (a[:, :, 0] >> 3) | ((a[:, :, 1] >> 3) << 5) | ((a[:, :, 2] >> 3) << 10)
        words[a[:, :, 3] < 80] = 0
        data.extend(words.astype(">u2").tobytes())
    return bytes(data)


def pack_turns(frames):
    """Three bearings, three kinds, four poses; then one 16-word CLUT per kind."""
    palettes = []
    for kind in range(3):
        pixels = []
        for angle in range(3):
            for pose in range(4):
                a = np.asarray(frames[angle][kind][pose])
                pixels.append(a[:, :, :3][a[:, :, 3] >= 80])
        pixels = np.concatenate(pixels)
        sample = Image.fromarray(pixels.reshape(1, -1, 3))
        quantized = sample.quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        raw = np.asarray(quantized.getpalette()[:45], dtype=np.uint8).reshape(15, 3) >> 3
        # Quantization in 8-bit space can collapse two colors in RGB555.
        colors = []
        for color in raw.tolist():
            if color not in colors:
                colors.append(color)
        unique, counts = np.unique(pixels >> 3, axis=0, return_counts=True)
        for i in np.argsort(-counts):
            if len(colors) == 15:
                break
            color = unique[i].tolist()
            if color not in colors:
                colors.append(color)
        if len(colors) != 15:
            raise ValueError("not enough distinct opaque RGB555 colors")
        palettes.append(np.asarray(colors, dtype=np.int16))

    data = bytearray()
    for angle in range(3):
        for kind in range(3):
            palette = palettes[kind]
            for frame in frames[angle][kind]:
                rgba = np.asarray(frame)
                rgb = (rgba[:, :, :3] >> 3).astype(np.int16)
                distance = ((rgb[:, :, None, :] - palette[None, None, :, :]) ** 2).sum(axis=3)
                indices = np.argmin(distance, axis=2).astype(np.uint8) + 1
                indices[rgba[:, :, 3] < 80] = 0
                data.extend(((indices[:, 0::2] << 4) | indices[:, 1::2]).tobytes())
    for palette in palettes:
        data.extend(b"\0\0")
        for r, g, b in palette:
            word = 0x8000 | int(r) | (int(g) << 5) | (int(b) << 10)
            data.extend(word.to_bytes(2, "big"))
    return bytes(data)


def unpack_turns(data):
    """Decode the actual VDP1 bytes, including CLUTs, for the preview sheet."""
    frame_size = 48 * 40 // 2
    palette_offset = 36 * frame_size
    result = []
    for i in range(36):
        packed = np.frombuffer(data[i*frame_size:(i+1)*frame_size], dtype=np.uint8)
        indices = np.empty(packed.size * 2, dtype=np.uint8)
        indices[0::2], indices[1::2] = packed >> 4, packed & 15
        kind = (i // 4) % 3
        palette = np.frombuffer(data[palette_offset+kind*32:palette_offset+(kind+1)*32], dtype=">u2")
        words = palette[indices].reshape(40, 48)
        rgba = np.empty((40, 48, 4), dtype=np.uint8)
        rgba[:, :, 0] = (words & 31) * 255 // 31
        rgba[:, :, 1] = ((words >> 5) & 31) * 255 // 31
        rgba[:, :, 2] = ((words >> 10) & 31) * 255 // 31
        rgba[:, :, 3] = np.where(indices.reshape(40, 48), 255, 0)
        result.append(Image.fromarray(rgba))
    return result


def unpack(data, size):
    w, h = size
    words = np.frombuffer(data, dtype=">u2").reshape(h, w)
    rgba = np.empty((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = (words & 31) * 255 // 31
    rgba[:, :, 1] = ((words >> 5) & 31) * 255 // 31
    rgba[:, :, 2] = ((words >> 10) & 31) * 255 // 31
    rgba[:, :, 3] = np.where(words != 0, 255, 0)
    return Image.fromarray(rgba)


def sheet(frames, columns, size, path):
    w, h = size
    image = Image.new("RGBA", (w*columns, h*((len(frames)+columns-1)//columns)))
    for i, frame in enumerate(frames):
        image.paste(frame, ((i % columns)*w, (i // columns)*h))
    image.save(path)


def main():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    angles = (0, 45, -90, -135)
    models = [[make(pose) for pose in range(4)] for make in (kite, rig, crawler)]
    scales = [unit_scale(scenes, angles, bounds) for scenes, bounds in
              zip(models, ((35, 32), (42, 30), (46, 27)))]
    all_frames = [[[render(scene, (48, 40), angle, scales[kind])
                    for scene in scenes]
                   for kind, scenes in enumerate(models)] for angle in angles]
    unit_frames = [frame for kind in all_frames[0] for frame in kind]
    turns_data = pack_turns(all_frames[1:])
    building_frames = [render(make(), (56, 48), max_size=size) for make, size in
                       zip((sentry, battery, habitat), ((28, 26), (37, 34), (53, 45)))]
    unit_data = pack(unit_frames)
    building_path = ROOT / "assets" / "buildings.spr"
    old = building_path.read_bytes()
    frame_bytes = 56 * 48 * 2
    if len(old) != 9 * frame_bytes:
        raise ValueError("buildings.spr must contain exactly nine 56x48 RGB555 frames")
    building_data = pack(building_frames) + old[3*frame_bytes:]
    (ROOT / "assets" / "union.spr").write_bytes(unit_data)
    (ROOT / "assets" / "union-turns.bin").write_bytes(turns_data)
    building_path.write_bytes(building_data)
    sheet([unpack(unit_data[i:i+48*40*2], (48, 40))
           for i in range(0, len(unit_data), 48*40*2)], 4, (48, 40), PREVIEW / "meridian_units_packed.png")
    sheet(unpack_turns(turns_data), 4, (48, 40), PREVIEW / "meridian_turns_packed.png")
    sheet([unpack(building_data[i:i+frame_bytes], (56, 48))
           for i in range(0, len(building_data), frame_bytes)], 3, (56, 48), PREVIEW / "meridian_buildings_packed.png")


if __name__ == "__main__":
    main()
