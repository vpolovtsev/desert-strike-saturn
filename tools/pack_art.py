"""Pack a landscape into a 320x224 indexed Saturn image with a BGR555 palette."""
import sys
from pathlib import Path
from PIL import Image, ImageOps
image = ImageOps.fit(Image.open(sys.argv[1]).convert("RGB"), (320,224), method=Image.Resampling.LANCZOS)
indexed = image.quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
palette = indexed.getpalette()
packed = bytearray()
for offset in range(0,768,3):
    r,g,b = palette[offset:offset+3]
    packed.extend((0x8000 | (r>>3) | ((g>>3)<<5) | ((b>>3)<<10)).to_bytes(2,"big"))
Path(sys.argv[2]).write_bytes(packed + indexed.tobytes())
