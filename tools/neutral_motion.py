"""Bake six independent 32-phase machines with stable mounts and owner CLUTs.

Run from any directory. The 56x64 shore scenes use the foundation camera. The
32x32 hand-indexed uplinks share their geometry across all three owner colors.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from struct import pack

import numpy as np
from PIL import Image
from cel_codec import encode
from field_fittings import colors, contact, frame, nibbles
from landmarks import shore_strip

ROOT=Path(__file__).resolve().parents[1]


def bake(shores):
    records=[];shore_bodies=[];directory=bytearray();patches=bytearray();views=[]
    for i in range(6):
        if i<3:
            w,h=56,64;palette,data=shores[i][:32],shores[i][32:]
        else:
            w=h=32;palette=b''.join(colors(i-3,owner)[1] for owner in range(3))
            data=b''.join(nibbles(frame(i-3,k)) for k in range(32))
        rows=np.frombuffer(data,'u1').reshape(32,h,w//2).copy()
        if i<3:
            # Preserve stationary housings: distant AO taps from the rotating
            # heads must not make floor panels or anchored roots crawl.
            foot=(28,39,46)[i];rows[:,foot:]=rows[0,foot:]
        if len({r.tobytes() for r in rows})!=32: raise ValueError(f'duplicate phase for {i}')
        y,x=np.where(np.any(rows!=rows[0],axis=0))
        x0=int(x.min())&~3;x1=(int(x.max())+4)&~3;y0=int(y.min());y1=int(y.max())+1
        directory+=pack('>IBBBB',48+len(patches),2*x0,y0,2*(x1-x0),y1-y0)
        patches+=rows[:,y0:y1,x0:x1].tobytes()
        base=rows[0].tobytes()
        if i<3: shore_bodies.append(palette+base*2)
        else: records.append(palette+base*4)
        ix=np.stack((rows>>4,rows&15),axis=-1).reshape(32,h,w)
        lut=np.frombuffer(palette[:32],'>u2').astype('u4');rgb=np.stack(((lut&31)*8,((lut>>5)&31)*8,((lut>>10)&31)*8),-1).astype('u1')
        rgb[0]=[26,34,41];views.append(rgb[ix]);print(f'{i}: {2*(x1-x0)}x{y1-y0}, 32 poses')
    bank=directory+patches
    if len(bank)>0x16000:raise ValueError(f'{len(bank)} exceeds neutral animation reservation')
    records.append(pack('>2H',0,0x8000)+bytes(28)+b''.join(contact(k) for k in range(5)))
    streams=[encode(r) for r in records];assets=ROOT/'assets'
    (assets/'field-fittings.lz').write_bytes(b''.join(pack('>H',len(r))+r for r in streams))
    (assets/'landmarks.bin').write_bytes(b''.join(shore_bodies));(assets/'neutral-motion.bin').write_bytes(bank)
    loop=[]
    for k in range(32):
        im=Image.new('RGB',(168,96),(26,34,41))
        for i,strip in enumerate(views):im.paste(Image.fromarray(strip[k]),((i%3)*56+(12 if i>=3 else 0),64 if i>=3 else 0))
        loop.append(im.resize((336,192),Image.Resampling.NEAREST))
    out=ROOT/'build/candidates';out.mkdir(parents=True,exist_ok=True)
    loop[0].save(out/'neutral-motion.webp',save_all=True,append_images=loop[1:],lossless=True,loop=0,duration=65)
    print(f'{len(bank)} bytes motion, {sum(len(r)+2 for r in streams)} bytes fittings')


if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:bake(list(pool.map(shore_strip,range(3))))
