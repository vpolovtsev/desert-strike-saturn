"""Small seamless road materials authored for the Saturn's distorted-sprite ground strips."""
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw
rng=np.random.default_rng(499)
packed=bytearray()
for race,base in enumerate([(130,78,47),(69,70,92),(50,76,57)]):
    y,x=np.mgrid[0:64,0:32]
    grit=rng.normal(0,1,(64,32))
    broad=gaussian_filter(grit,3,mode="wrap")*66
    tone=broad+grit*3
    if race==0: tone+=np.sin(y*.52+np.sin(x*.30)*2)*4
    if race==1: tone+=((x//8+y//8)%2)*7
    if race==2: tone+=np.cos(x*.30+np.sin(y*.21)*3)*6
    im=Image.fromarray(np.clip(np.array(base)+tone[:,:,None],0,255).astype("uint8"))
    d=ImageDraw.Draw(im)
    if race==1:
        for j in range(0,64,16):
            offset=8 if j%32 else 0
            d.line((0,j,31,j),fill=(49,48,66))
            for i in range(offset,32,16):
                d.line((i,j,i,j+15),fill=(49,48,66))
                d.point((i+2,j+2),fill=(156,131,80))
        d.line([(0,4),(11,4),(14,7),(25,7),(28,4),(31,4)],fill=(167,138,83))
    elif race==0:
        for _ in range(15):
            i,j=rng.integers([0,0],[32,64]);d.line((i,j,i+2,j),fill=(164,108,67))
    else:
        for j in [4,56]:
            d.line([(i,j+int(2*np.sin(i/5))) for i in range(32)],fill=(88,101,61))
            for i in [4,16,24]:d.line((i,j,i+3,j+4),fill=(76,91,57))
    a=np.asarray(im).astype(np.uint16)
    color=0x8000|(a[:,:,0]>>3)|((a[:,:,1]>>3)<<5)|((a[:,:,2]>>3)<<10)
    packed.extend(color.astype(">u2").tobytes())
Path(__file__).resolve().parents[1].joinpath("assets/ground.spr").write_bytes(packed)
