"""Lossless row-bounded LZ for a 320x224 indexed Saturn bitmap and RGB555 CLUT."""
from pathlib import Path
import struct

W,H=320,224
ROOT=Path(__file__).resolve().parents[1]

def pack(palette: bytes, pixels: bytes) -> bytes:
    if len(palette)!=512 or len(pixels)!=W*H: raise ValueError('not a Saturn 320x224 plate')
    out=bytearray(palette); table={}
    for row in range(H):
        i=row*W; end=i+W; literals=bytearray()
        def flush():
            if literals: out.append(len(literals)-1);out.extend(literals);literals.clear()
        while i<end:
            key=pixels[i:i+4]; length=0; start=i
            for prev in reversed(table.get(key,())):
                if i-prev>65535: break
                limit=min(end-i,130); n=0
                while n<limit and pixels[prev+n]==pixels[i+n]: n+=1
                if n>length: length,dist=n,i-prev
                if n==limit: break
            if length>=4:
                flush();out.extend((128+length-3,dist>>8,dist&255));i+=length
            else:
                literals.append(pixels[i]);i+=1
                if len(literals)==128:flush()
            for j in range(start,i):
                entries=table.setdefault(pixels[j:j+4],[]);entries.append(j)
                if len(entries)>8:del entries[0]
        flush()
    return bytes(out)

if __name__=='__main__':
    atlas=bytearray(16)
    for i,name in enumerate(('title','mesa','vault','fen')):
        src=(ROOT/'assets'/(name+'.pic')).read_bytes()
        if len(atlas)&1:atlas.append(0)
        struct.pack_into('>I',atlas,4*i,len(atlas))
        data=pack(src[:512],src[512:]);atlas.extend(data);print(name,len(data))
    path=ROOT/'assets/vistas.lz';path.write_bytes(atlas);print(path,len(atlas))
