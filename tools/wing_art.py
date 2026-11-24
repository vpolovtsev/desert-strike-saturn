"""Generate the Second Signal 15-chassis, eight-pose 4bpp unit atlas.

CPU-only deterministic Pillow/NumPy renderer; source .spr files are read-only.
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from meridian_art import render, unit_scale, rig
from second_signal_models import poses

ROOT = Path(__file__).resolve().parents[1]
W, H = 48, 40
FRAME = W * H // 2
POSES = 8
# Existing approved RGB555 atlases, three chassis and four legacy poses each.
LEGACY = ("union.spr", "court.spr", "choir.spr")


def rgb555_image(raw):
    words=np.frombuffer(raw,dtype='>u2').reshape(H,W)
    rgba=np.zeros((H,W,4),dtype=np.uint8)
    rgba[:,:,:3]=np.stack(((words&31)*255//31,((words>>5)&31)*255//31,((words>>10)&31)*255//31),axis=2)
    rgba[:,:,3]=np.where(words!=0,255,0)
    return Image.fromarray(rgba)


def legacy_frames(race, kind):
    if (race,kind)==(0,1):
        models=[rig(0,stride=t) for t in (0,.17,.35,.10,-.24,-.43,.43,-.11)]
        scale=unit_scale(models,(0,45,-90,-135),(42,30))
        return [render(s,(W,H),scale=scale) for s in models]
    raw=(ROOT/'assets'/LEGACY[race]).read_bytes()
    poses=[rgb555_image(raw[(kind*4+p)*W*H*2:(kind*4+p+1)*W*H*2]) for p in range(4)]
    # Keep the original key drawings. Estimate local limb motion offline,
    # then warp both key poses into the same in-between, including silhouette.
    def between(a,b,t):
        a,b=[cv2.resize(np.asarray(im),None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST) for im in (a,b)]
        gray=[cv2.cvtColor(im,cv2.COLOR_RGBA2GRAY) for im in (a,b)]
        flows=[cv2.calcOpticalFlowFarneback(gray[i],gray[1-i],None,.5,3,17,3,5,1.2,0) for i in (0,1)]
        y,x=np.mgrid[:a.shape[0],:a.shape[1]].astype(np.float32)
        def warp(im,f,s):
            return cv2.remap(im,x-s*f[:,:,0],y-s*f[:,:,1],cv2.INTER_LINEAR)
        mid=cv2.addWeighted(warp(a,flows[0],t),1-t,warp(b,flows[1],1-t),t,0)
        return Image.fromarray(cv2.resize(mid,(W,H),interpolation=cv2.INTER_AREA))
    idle,left,right,fire=poses
    return [idle,left,between(left,right,.43),right,between(right,idle,.38),
            between(idle,left,.54),fire,between(fire,idle,.56)]


def new_frames(race,kind):
    models=poses(race,kind)
    scale=unit_scale(models,[0],(W-2,H))
    return [render(s,(W,H),scale=scale) for s in models]


def quantize(frames):
    pixels=np.concatenate([a[:,:,:3][a[:,:,3]>=80] for a in map(np.asarray,frames)])
    quant=Image.fromarray(pixels.reshape(1,-1,3)).quantize(colors=15,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    raw_palette=quant.getpalette()[:45]
    raw_palette += [0]*(45-len(raw_palette))
    palette=np.asarray(raw_palette,dtype=np.uint8).reshape(15,3)>>3
    uniq=[]
    for c in palette.tolist():
        if c not in uniq: uniq.append(c)
    rgb555=pixels>>3
    values,counts=np.unique(rgb555,axis=0,return_counts=True)
    for ix in np.argsort(-counts):
        if len(uniq)>=15: break
        c=values[ix].tolist()
        if c not in uniq: uniq.append(c)
    palette=np.asarray(uniq[:15],dtype=np.int16)
    packed=bytearray()
    for im in frames:
        rgba=np.asarray(im); rgb=(rgba[:,:,:3]>>3).astype(np.int16)
        dist=((rgb[:,:,None,:]-palette[None,None,:,:])**2).sum(axis=3)
        idx=np.argmin(dist,axis=2).astype(np.uint8)+1
        idx[rgba[:,:,3]<80]=0
        packed.extend(((idx[:,::2]<<4)|idx[:,1::2]).tobytes())
    clut=bytearray(b'\0\0')
    for r,g,b in palette:
        clut.extend((0x8000|int(r)|(int(g)<<5)|(int(b)<<10)).to_bytes(2,'big'))
    clut.extend(bytes(32-len(clut)))  # fewer than 15 opaque RGB555 colors still occupy one CLUT
    return bytes(clut+packed)


def main():
    all_data=bytearray(); previews=[]
    for race in range(3):
        for kind in range(5):
            frames=legacy_frames(race,kind) if kind<3 else new_frames(race,kind-3)
            record=quantize(frames)
            if len(record)!=32+POSES*FRAME: raise ValueError('bad chassis record size')
            all_data.extend(record)
            # Decode quantized atlas for preview so it reflects actual shipped colors.
            clut=np.frombuffer(record[:32],dtype='>u2')[1:]
            rgba=np.zeros((W*H*POSES,4),dtype=np.uint8)
            for p in range(POSES):
                bits=np.frombuffer(record[32+p*FRAME:32+(p+1)*FRAME],dtype=np.uint8)
                ix=np.empty(W*H,dtype=np.uint8); ix[::2]=bits>>4; ix[1::2]=bits&15
                for i in range(1,16):
                    mask=ix==i; word=int(clut[i-1]); rgba[p*W*H+np.flatnonzero(mask),:3]=((word&31)*255//31,((word>>5)&31)*255//31,((word>>10)&31)*255//31); rgba[p*W*H+np.flatnonzero(mask),3]=255
            previews.extend(Image.fromarray(rgba[p*W*H:(p+1)*W*H].reshape(H,W,4)) for p in range(POSES))
    out=ROOT/'assets'/'wing-frames.bin'; out.write_bytes(all_data)
    cand=ROOT/'build'/'candidates'; cand.mkdir(parents=True,exist_ok=True)
    (cand/'wing-frames.bin').write_bytes(all_data)
    sheet=Image.new('RGBA',(W*8,H*15))
    for i,im in enumerate(previews): sheet.paste(im,((i%8)*W,(i//8)*H))
    (ROOT/'build'/'qa').mkdir(parents=True,exist_ok=True)
    sheet.save(ROOT/'build'/'qa'/'wing-frames.png')
    print(f'{out}: {len(all_data)} bytes; preview: build/qa/wing-frames.png')

if __name__=='__main__': main()
