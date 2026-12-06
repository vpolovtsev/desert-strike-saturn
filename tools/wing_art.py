"""Bake the fifteen mesh fleets into Saturn 4bpp atlases and livery CLUTs.

The primary and directional banks expand once into VDP1. A shared palette
indexes both bearings, both armory resolutions and the specialist livery.
"""
from pathlib import Path
import struct
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw

import meridian_fleet
import court_fleet
import choir_fleet
import cel_codec
from meridian_art import project, rotated

ROOT = Path(__file__).resolve().parents[1]
W, H = 48, 40
CANDIDATES = ROOT / "build" / "candidates"
FRAME = W * H // 2
SUPERSAMPLE = 3
ANGLES = (0, 45, -90, -135)
POSES = 10
# Fixed VDP1 gaps; fieldCuts stores each palette address relative to 0x40000.
SLOTS = ((0x40000,0x5c380), (0x61c00,0x67600))
FLEETS = (meridian_fleet, court_fleet, choir_fleet)
# Maximum silhouette per chassis; a Tick is one member of a two-body cell.
BOUNDS = (
    ((36, 29), (42, 33), (45, 29), (39, 29), (44, 31)),
    ((34, 34), (41, 32), (44, 33), (39, 34), (42, 31)),
    ((28, 23), (44, 30), (37, 30), (44, 32), (44, 34)),
)
# Specialist material and accent colors, in battle.c race/kind order:
# Interceptor, Bulwark, Breacher, Trauma Wing, Demolition Ram;
# Vanguard, Conductor, Sunlance, Resonator, Hardlight Fang;
# Rippers, Spitter, Bombard, Brood Nurse, Stampede.
LIVERIES = (
    (((78, 139, 181), (255, 151, 55)), ((133, 120, 90), (100, 220, 200)),
     ((175, 100, 62), (255, 191, 62)), ((91, 157, 138), (122, 247, 211)),
     ((168, 91, 54), (255, 184, 75))),
    (((135, 111, 172), (255, 218, 126)), ((92, 128, 177), (134, 239, 235)),
     ((193, 131, 62), (255, 226, 120)), ((109, 156, 153), (154, 255, 222)),
     ((162, 100, 157), (255, 175, 218))),
    (((158, 80, 88), (255, 170, 90)), ((106, 153, 100), (196, 255, 122)),
     ((177, 103, 67), (255, 196, 69)), ((121, 151, 139), (178, 255, 204)),
     ((143, 91, 139), (255, 163, 115))),
)


def fit(scenes, angles, bounds, size=(W,H)):
    points = np.concatenate([project(rotated(vertices, angle))
                             for scene in scenes for angle in angles
                             for vertices, _, _ in scene.faces])
    lo, hi = points.min(axis=0), points.max(axis=0)
    # Center the full motion envelope, not each individual pose. The cell
    # contact is y=36; toes may project in front of the world origin. Moving
    # that origin up avoids shrinking tanks and quadrupeds to fit a 3px gap.
    scale=min(bounds[0]/max(hi[0]-lo[0],.01), bounds[1]/max(hi[1]-lo[1],.01))
    w,h=size
    offset=np.array((np.clip(w/2,1.5-lo[0]*scale,w-1.5-hi[0]*scale),
                     np.clip(h*.85,1.5-lo[1]*scale,h-2-hi[1]*scale)))
    return scale,offset


def render(scene, angle, placement, size=(W,H), organic=False):
    """Rasterize triangles with orthographic per-sample depth, not face sorting."""
    ss = SUPERSAMPLE
    scale,offset=placement
    w,h=size
    depth = np.full((h * ss, w * ss), -np.inf)
    rgba = np.zeros((h * ss, w * ss, 4), dtype=np.uint8)
    luminous=np.zeros(depth.shape,dtype=bool)
    view = np.array((1., 1., .84))
    key = np.array((-.16, .74, 1.06))
    key /= np.linalg.norm(key)
    half=key+view/np.linalg.norm(view);half/=np.linalg.norm(half)
    geometry=[]; joins={}
    for vertices, color, emissive in scene.faces:
        v = rotated(vertices, angle)
        normal = np.cross(v[1] - v[0], v[2] - v[0])
        length = np.linalg.norm(normal)
        if length < 1e-10:
            continue
        normal /= length
        # Mesh helpers do not consistently wind every face. Orient toward the
        # eye so lighting is stable without backface-culling thin details.
        if np.dot(normal, view) < 0:
            normal = -normal
        # Smooth contiguous curves, not armor creases or material boundaries.
        keys=[(tuple(color),*q) for q in np.round(v,5)]
        for q in keys: joins.setdefault(q,[]).append(normal)
        geometry.append((v,color,emissive,normal,keys))
    for v,color,emissive,normal,keys in geometry:
        normals=np.stack([sum((n for n in joins[q] if n@normal>.68),start=np.zeros(3)) for q in keys])
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
        direct=np.maximum(normals@key,0)[:,None]
        base=np.asarray(color,dtype=float)
        # Shell is softly modelled; hard surfaces retain a compact, stable
        # highlight tied to the surface normal rather than the pixel grid.
        specular = (18., 17., 15.) if organic else (51., 48., 40.)
        exponent = 10 if organic else 15
        shades=(np.broadcast_to(base,(len(v),3)) if emissive else
                base*(.48+.63*direct if organic else .42+.72*direct)
                +np.array((3.,7.,12.))*(1-direct)
                +np.array(specular)*np.maximum(normals@half,0)[:,None]**exponent)
        xy = (project(v) * scale + offset) * ss
        z = v[:, 0] + v[:, 1] + .84 * v[:, 2]
        for j in range(1, len(v) - 1):
            a, b, c = xy[[0, j, j + 1]]
            area = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
            if abs(area) < 1e-9:
                continue
            x0 = max(0, int(np.floor(min(a[0], b[0], c[0]))))
            x1 = min(w*ss, int(np.ceil(max(a[0], b[0], c[0]))))
            y0 = max(0, int(np.floor(min(a[1], b[1], c[1]))))
            y1 = min(h*ss, int(np.ceil(max(a[1], b[1], c[1]))))
            if x0 >= x1 or y0 >= y1:
                continue
            y, x = np.mgrid[y0:y1, x0:x1] + .5
            wb = ((x-a[0])*(c[1]-a[1]) - (y-a[1])*(c[0]-a[0])) / area
            wc = ((b[0]-a[0])*(y-a[1]) - (b[1]-a[1])*(x-a[0])) / area
            wa = 1 - wb - wc
            dz = wa*z[0] + wb*z[j] + wc*z[j+1]
            region = depth[y0:y1, x0:x1]
            mask = (wa >= -1e-8) & (wb >= -1e-8) & (wc >= -1e-8) & (dz > region)
            region[mask] = dz[mask]
            pixels = rgba[y0:y1, x0:x1]
            pixels[mask, :3] = np.clip(wa[mask,None]*shades[0]+wb[mask,None]*shades[j]+wc[mask,None]*shades[j+1],0,255)
            pixels[mask, 3] = 255
            luminous[y0:y1,x0:x1][mask]=emissive
    # Bake short contact shadows towards the key. Test projected taps in
    # model units: a forearm shades the chest behind it, but a recess does
    # not darken just because it borders empty sky. No runtime shadow maps.
    solid=np.isfinite(depth)
    z=np.where(solid,depth,0.)
    cast=np.zeros_like(z)
    light_xy=project(key[None,:])[0]*scale*ss
    for distance in (.10,.20,.34,.55,.82):
        dx,dy=np.rint(light_xy*distance).astype(int)
        if dx==dy==0: continue
        near=np.roll(z,(-dy,-dx),(0,1))
        valid=solid & np.roll(solid,(-dy,-dx),(0,1))
        if dx<0: valid[:,:-dx]=False
        elif dx>0: valid[:,-dx:]=False
        if dy<0: valid[:-dy,:]=False
        elif dy>0: valid[-dy:,:]=False
        blocked=np.clip((near-z-distance*(key@view)-.10)*2.6,0,1)
        cast=np.maximum(cast,np.where(valid,blocked*(1-.45*distance),0))
    shade=1.-np.where(luminous,0,cast)*(.26 if organic else .32)
    rgba[:,:,:3]=np.uint8(rgba[:,:,:3]*shade[:,:,None])
    # Half-pixel cool keyline underneath; a bright desert and dark fen
    # must both preserve the silhouette. Not a full-width cartoon border.
    outer=cv2.dilate(solid.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)&~solid
    rgba[outer]=(23,30,41,220)
    return Image.fromarray(rgba).resize(size, Image.Resampling.LANCZOS)


def lab(rgb):
    """OpenCV's float Lab is perceptually useful for palette distances."""
    rgb = np.asarray(rgb, dtype=np.float32) / 255
    return cv2.cvtColor(rgb.reshape(1, -1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3)


def palette_for(frames):
    pixels = np.concatenate([a[:, :, :3][a[:, :, 3] >= 80]
                             for a in map(np.asarray, frames)])
    if not len(pixels):
        raise ValueError("cannot quantize an empty set of sprites")
    values, counts = np.unique(pixels >> 3, axis=0, return_counts=True)
    colors = values.astype(np.float32) * (255 / 31)
    points = lab(colors)
    chroma = np.linalg.norm(points[:, 1:], axis=1)
    # Square-root population weighting gives tiny saturated markings a chance
    # without allowing one antialiased pixel to dominate the palette.
    weights = np.sqrt(counts) * (1 + np.minimum(chroma, 90) / 55)
    centers = [points[np.argmax(weights)]]
    nearest = np.full(len(points), np.inf)
    for _ in range(1, min(15, len(points))):
        nearest = np.minimum(nearest, ((points - centers[-1]) ** 2).sum(axis=1))
        centers.append(points[np.argmax(nearest * weights)])
    centers = np.asarray(centers)
    for _ in range(14):
        distances = ((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        labels = distances.argmin(axis=1)
        for i in range(len(centers)):
            selected = labels == i
            if selected.any():
                centers[i] = np.average(points[selected], axis=0, weights=weights[selected])
    # Select real RGB555 colors rather than inventing gamut-clipped centroids.
    result = []
    for center in centers:
        for index in np.argsort(((points - center) ** 2).sum(axis=1), kind="stable"):
            candidate = values[index].tolist()
            if candidate not in result:
                result.append(candidate)
                break
    return np.asarray(result, dtype=np.uint8)


def clut_bytes(palette):
    data = bytearray(b"\0\0")
    for r, g, b in palette:
        data.extend((0x8000 | int(r) | (int(g) << 5) | (int(b) << 10)).to_bytes(2, "big"))
    data.extend(bytes(32 - len(data)))
    return bytes(data)


def pack_frames(frames, palette):
    palette_lab = lab(palette.astype(np.float32) * (255 / 31))
    packed = bytearray()
    for frame in frames:
        rgba = np.asarray(frame)
        h, w = rgba.shape[:2]
        if w % 2:
            raise ValueError("4bpp frame width must be even")
        colors = lab(rgba[:, :, :3])
        distance = ((colors[:, None, :] - palette_lab[None, :, :]) ** 2).sum(axis=2)
        indices = (distance.argmin(axis=1).reshape(h, w) + 1).astype(np.uint8)
        indices[rgba[:, :, 3] < 80] = 0
        packed.extend(((indices[:, ::2] << 4) | indices[:, 1::2]).tobytes())
    return bytes(packed)


def field_cut(chunks, palette_offset):
    """Describe a common transparent crop and its eventual resident layout."""
    pixels = np.frombuffer(b"".join(chunks), dtype=np.uint8).reshape(POSES, H, W // 2)
    visible = np.empty((POSES, H, W), dtype=bool)
    visible[:, :, ::2] = (pixels >> 4) != 0
    visible[:, :, 1::2] = (pixels & 15) != 0
    _, ys, xs = np.nonzero(visible)
    if not len(xs):
        raise ValueError("empty chassis has no field silhouette")
    left = int(xs.min()) // 4 * 4
    right = int(xs.max()) + 1
    width = (right - left + 7) // 8 * 8
    while left + width > W:
        left -= 4
        width = (right - left + 7) // 8 * 8
    top = int(ys.min())
    height = int(ys.max()) + 1 - top
    frame_step = (width * height // 2 + 7) // 8
    return struct.pack(">BBBBHH", left, top, width, height,
                       palette_offset // 8, frame_step), frame_step


def quantize(frames):
    """Return one CLUT followed by 4bpp frames; also used by landmarks.py."""
    palette = palette_for(frames)
    return clut_bytes(palette) + pack_frames(frames, palette)


def specialist(palette, race, kind):
    material, accent = (np.asarray(c, dtype=float) for c in LIVERIES[race][kind])
    result = []
    for color in palette:
        rgb = color.astype(float) * (255 / 31)
        value = np.dot(rgb, (0.2126, 0.7152, 0.0722))
        if value < 48:
            result.append(color)
            continue
        chroma = max(rgb) - min(rgb)
        target = accent if chroma > 55 and value > 100 else material
        target = target * (value / np.dot(target, (0.2126, 0.7152, 0.0722)))
        strength = .58 if value < 190 else .38
        mixed = np.clip(rgb * (1 - strength) + target * strength, 0, 255)
        result.append(np.rint(mixed * (31 / 255)).astype(np.uint8))
    return np.asarray(result, dtype=np.uint8)


def decode(frame, clut):
    words = np.frombuffer(clut, dtype=">u2").astype(np.uint16)
    bits = np.frombuffer(frame, dtype=np.uint8)
    indices = np.empty(W * H, dtype=np.uint8)
    indices[::2], indices[1::2] = bits >> 4, bits & 15
    colors = words[indices]
    rgba = np.empty((W * H, 4), dtype=np.uint8)
    rgba[:, 0] = (colors & 31) * 255 // 31
    rgba[:, 1] = ((colors >> 5) & 31) * 255 // 31
    rgba[:, 2] = ((colors >> 10) & 31) * 255 // 31
    rgba[:, 3] = np.where(indices, 255, 0)
    return Image.fromarray(rgba.reshape(H, W, 4))


def save_sheet(rows, name, qa):
    sheet = Image.new("RGBA", (W * len(rows[0]), H * len(rows)))
    for y, row in enumerate(rows):
        for x, image in enumerate(row):
            sheet.paste(image, (x * W, y * H))
    sheet.save(qa / (name + ".png"))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.Resampling.NEAREST).save(
        qa / (name + "-2x.png"))


def pack_bank(records, cuts, cursors):
    """All ten poses of a bearing stay together; never straddle a VRAM gap."""
    atlas=bytearray(4*len(records))
    for i,(clut,chunks) in enumerate(records):
        cut,stride=field_cut(chunks,0)
        size=32+POSES*stride*8
        bank=next((j for j,(_,end) in enumerate(SLOTS) if ((cursors[j]+31)&~31)+size<=end),None)
        if bank is None: raise ValueError(f'No contiguous VDP1 slot for {size} bytes')
        # Each 16-word CLUT requires 32-byte alignment, not just the
        # eight-byte units used for pose addresses. Ten cels of odd stride
        # no longer supply that alignment implicitly.
        base=(cursors[bank]+31)&~31
        cuts.extend(cut[:4]+struct.pack('>HH',(base-SLOTS[0][0])//8,stride))
        cursors[bank]=base+size
        record=bytearray(clut+bytes(2*POSES))
        for p,chunk in enumerate(chunks):
            stream=cel_codec.encode(chunk); flag=0
            if p:
                delta=cel_codec.encode(bytes(x^y for x,y in zip(chunk,chunks[0])))
                if len(delta)<len(stream): stream,flag=delta,0x8000
            restored=cel_codec.decode(stream,FRAME)
            if flag: restored=bytes(x^y for x,y in zip(restored,chunks[0]))
            if restored!=chunk: raise ValueError(f'Invalid pose {i}:{p}')
            struct.pack_into('>H',record,32+2*p,len(record)|flag)
            record.extend(stream)
            if len(record)&1: record.append(0)
        struct.pack_into('>I',atlas,4*i,len(atlas))
        atlas.extend(record)
    return atlas

def comparison_sheet(normal_rows, variant_rows, destination):
    """Compare decoded pose zero against the approved field banks at 1:1."""
    atlas = (ROOT / "assets" / "wing-frames.bin").read_bytes()
    variants = (ROOT / "assets" / "specialist-cluts.bin").read_bytes()
    offsets = struct.unpack_from(">15I", atlas)
    sheet = Image.new("RGB", (W * 4 + 16, H * 15 + 20), (65, 72, 78))
    draw = ImageDraw.Draw(sheet)
    for x, label in enumerate(("old", "new", "old spec", "new spec")):
        draw.text((x * W + 4, 2), label, fill=(255, 255, 255))
    for index, offset in enumerate(offsets):
        clut = atlas[offset:offset + 32]
        start, end = struct.unpack_from(">2H", atlas, offset + 32)
        frame = cel_codec.decode(atlas[offset + start:offset + (end & 0x7fff)],
                                 FRAME, word_padded=True)
        images = (decode(frame, clut), normal_rows[index][0],
                  decode(frame, variants[index * 32:(index + 1) * 32]),
                  variant_rows[index][0])
        for x, image in enumerate(images):
            sheet.paste(image, (x * W + 4, 20 + index * H), image)
    sheet.save(destination)


def bake_chassis(index):
    race,kind=divmod(index,5)
    scenes=FLEETS[race].models(kind)
    if len(scenes)!=POSES: raise ValueError(f'chassis {race}:{kind} needs {POSES} poses')
    angles=ANGLES if race==0 and kind<3 else ANGLES[:1]
    scale=fit(scenes,angles,BOUNDS[race][kind])
    batches=[[render(scene,a,scale,organic=race==2) for scene in scenes] for a in angles]
    palette=palette_for([frame for batch in batches for frame in batch])
    banks=[]
    for batch in batches:
        data=pack_frames(batch,palette)
        banks.append([data[i:i+FRAME] for i in range(0,len(data),FRAME)])
    return clut_bytes(palette),clut_bytes(specialist(palette,race,kind)),banks


def main():
    records,turn_records=[],[]
    variants=bytearray()
    normal_rows,variant_rows,turn_rows=[],[],[]
    # Independent meshes. Preserve output order and keep all artifact writes
    # in the parent process.
    with ProcessPoolExecutor(max_workers=6) as workers:
        for clut,variant,(main,*turns) in workers.map(bake_chassis,range(15)):
            variants.extend(variant);records.append((clut,main))
            normal_rows.append([decode(chunk,clut) for chunk in main])
            variant_rows.append([decode(chunk,variant) for chunk in main])
            for turn in turns:
                turn_records.append((clut,turn))
                turn_rows.append([decode(chunk,clut) for chunk in turn])
    cuts=bytearray();cursors=[base for base,_ in SLOTS]
    atlas=pack_bank(records,cuts,cursors)
    turns=pack_bank(turn_records,cuts,cursors)
    CANDIDATES.mkdir(parents=True,exist_ok=True)
    for name, data in (("wing-frames.bin", atlas), ("union-turns.bin", turns),
                       ("specialist-cluts.bin", variants)):
        (CANDIDATES / name).write_bytes(data)
    (CANDIDATES / "field-cuts.bin").write_bytes(cuts)
    print("Resident bank bytes:",[end-base for end,(base,_) in zip(cursors,SLOTS)])
    qa = CANDIDATES
    save_sheet(normal_rows, "wing-frames", qa)
    save_sheet(variant_rows, "wing-specialists", qa)
    save_sheet(turn_rows, "wing-turns", qa)
    comparison_sheet(normal_rows, variant_rows, qa / "wing-comparison.png")
    print("Baked 15 chassis, Meridian turns and specialist CLUTs in build/candidates")


if __name__ == "__main__":
    main()
