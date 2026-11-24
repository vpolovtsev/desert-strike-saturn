"""Bake high-resolution native studio views for the fifteen fleet sculpts.

Run from any directory with the project's media requirements installed:
    python tools/model_studio.py
The source mesh and rendering stay in tools/wing_art.py and its fleet modules.
"""
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw

import cel_codec
import wing_art

ROOT = Path(__file__).resolve().parents[1]
SIZE = (96, 80)
FRAME_BYTES = SIZE[0] * SIZE[1] // 2
# Each portrait uses a different pose and bearing to show motion and structure.
VIEWS = ((0, 15), (1, -48), (3, 171), (6, 94))
STUDIO_BOUNDS = (86, 68)


def _base_palettes():
    data = (ROOT / "assets" / "wing-frames.bin").read_bytes()
    offsets = struct.unpack_from(">15I", data)
    palettes = []
    for offset in offsets:
        clut = data[offset:offset + 32]
        if len(clut) != 32:
            raise ValueError("wing-frames.bin has an incomplete base CLUT")
        words = np.frombuffer(clut, dtype=">u2").astype(np.uint16)
        if words[0] != 0 or np.any((words[1:] & 0x8000) == 0):
            raise ValueError("base CLUT must reserve index zero and mark colors 1..15")
        palettes.append(clut)
    return palettes





def _quantized_preview(frame, palette):
    packed = np.frombuffer(frame, dtype=np.uint8).reshape(SIZE[1], SIZE[0] // 2)
    indices = np.empty((SIZE[1], SIZE[0]), dtype=np.uint8)
    indices[:, 0::2] = packed >> 4
    indices[:, 1::2] = packed & 15
    colors = np.frombuffer(palette, dtype=">u2").astype(np.uint16)
    rgb = np.empty((SIZE[1], SIZE[0], 3), dtype=np.uint8)
    rgb[:, :, 0] = (colors[indices] & 31) * 255 // 31
    rgb[:, :, 1] = ((colors[indices] >> 5) & 31) * 255 // 31
    rgb[:, :, 2] = ((colors[indices] >> 10) & 31) * 255 // 31
    return Image.fromarray(rgb), indices != 0


def main():
    palettes = _base_palettes()
    frames = []
    labels = []
    for race, fleet in enumerate(wing_art.FLEETS):
        for kind in range(5):
            poses = fleet.models(kind)
            if len(poses) != 8:
                raise ValueError("each fleet model must provide eight poses")
            palette = palettes[race * 5 + kind]
            words = np.frombuffer(palette, dtype=">u2").astype(np.uint16)[1:]
            colors = np.column_stack((words & 31, (words >> 5) & 31,
                                      (words >> 10) & 31)).astype(np.uint8)
            for view, (pose, angle) in enumerate(VIEWS):
                if view==0:
                    angle=((-16,4,-18,6,-10),(-11,0,-21,5,-18),(-11,-23,4,-7,-20))[race][kind]
                scene = poses[pose]
                placement = wing_art.fit([scene], [angle], STUDIO_BOUNDS, size=SIZE)
                projected = np.concatenate([
                    wing_art.project(wing_art.rotated(vertices, angle))
                    for vertices, _, _ in scene.faces
                ])
                low, high = projected.min(axis=0), projected.max(axis=0)
                scale = placement[0]
                offset = np.array(SIZE, dtype=float) / 2 - (low + high) * (scale / 2)
                image = wing_art.render(scene, angle, (scale, offset), size=SIZE)
                frames.append(wing_art.pack_frames([image], colors))
                labels.append((race, kind, view))

    if len(frames) != 60 or any(len(frame) != FRAME_BYTES for frame in frames):
        raise ValueError("unexpected studio frame count or dimensions")
    streams = [cel_codec.encode(frame) for frame in frames]
    for frame, stream in zip(frames, streams):
        if cel_codec.decode(stream, FRAME_BYTES) != frame:
            raise ValueError("studio frame compression roundtrip failed")
    header_bytes = 60 * 4
    offsets = []
    cursor = header_bytes
    for stream in streams:
        offsets.append(cursor)
        cursor += len(stream)
    packed = struct.pack(">60I", *offsets) + b"".join(streams)
    if len(packed) > 85 * 1024:
        raise ValueError(f"studio atlas exceeds 85 KiB: {len(packed)} bytes")
    # Validate absolute offsets and independently decode every emitted record.
    for index, offset in enumerate(offsets):
        end = offsets[index + 1] if index + 1 < len(offsets) else len(packed)
        if cel_codec.decode(packed[offset:end], FRAME_BYTES) != frames[index]:
            raise ValueError("packed atlas offset/roundtrip validation failed")

    asset = ROOT / "assets" / "studio-views.bin"
    asset.write_bytes(packed)
    qa = ROOT / "build" / "qa"
    qa.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (5 * 104, 12 * 96), (19, 25, 34))
    draw = ImageDraw.Draw(sheet)
    for index, (frame, (race, kind, view)) in enumerate(zip(frames, labels)):
        rgb, solid = _quantized_preview(frame, palettes[race * 5 + kind])
        background = Image.new("RGB", SIZE, (24, 31, 42))
        background.paste(rgb, mask=Image.fromarray((solid * 255).astype(np.uint8)))
        x, y = (index % 5) * 104 + 4, (index // 5) * 96 + 4
        sheet.paste(background, (x, y))
        draw.text((x + 2, y + 81), f"{race}:{kind} view {view}", fill=(174, 188, 194))
    sheet.save(qa / "studio-views.png")
    print(f"Wrote {asset.relative_to(ROOT)} ({len(packed)} bytes) and build/qa/studio-views.png")


if __name__ == "__main__":
    main()
