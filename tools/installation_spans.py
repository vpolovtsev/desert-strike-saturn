"""Pack the nine RGB555 fortifications for one-time direct VDP1 upload.
Opaque words already have bit 15 set. Low words encode transparent run lengths.
"""
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]

def encode(src):
    result=bytearray(); zeros=0
    for (word,) in struct.iter_unpack('>H',src):
        if word==0 and zeros<32767:
            zeros+=1;continue
        if zeros: result.extend(struct.pack('>H',zeros));zeros=0
        if word==0:zeros=1;continue
        if not word&0x8000:raise ValueError(f'not opaque RGB555: {word:04x}')
        result.extend(struct.pack('>H',word))
    if zeros:result.extend(struct.pack('>H',zeros))
    return result

if __name__=='__main__':
    source=(ROOT/'assets/buildings.spr').read_bytes();data=encode(source)
    restored=b''.join(struct.pack('>H',v) if v&0x8000 else bytes(2*v) for v, in struct.iter_unpack('>H',data))
    if restored!=source:raise ValueError('transparent span roundtrip failed')
    (ROOT/'assets/buildings.spans').write_bytes(data)
    print(f'buildings.spans: {len(data)} bytes; {len(source)}-byte native image reconstructed exactly')
