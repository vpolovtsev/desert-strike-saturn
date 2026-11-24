"""Render the Meridian fortifications and supply shared polygon primitives.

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
    building_frames = [render(make(), (56, 48), max_size=size) for make, size in
                       zip((sentry, battery, habitat), ((28, 26), (37, 34), (53, 45)))]
    building_path = ROOT / "assets" / "buildings.spr"
    old = building_path.read_bytes()
    frame_bytes = 56 * 48 * 2
    if len(old) != 9 * frame_bytes:
        raise ValueError("buildings.spr must contain exactly nine 56x48 RGB555 frames")
    building_data = pack(building_frames) + old[3*frame_bytes:]
    building_path.write_bytes(building_data)
    sheet([unpack(building_data[i:i+frame_bytes], (56, 48))
           for i in range(0, len(building_data), frame_bytes)], 3, (56, 48), PREVIEW / "meridian_buildings_packed.png")


if __name__ == "__main__":
    main()
