"""Pack a 4-pose by 3-unit RGBA atlas as transparent big-endian Saturn RGB555 sprites."""
from pathlib import Path
import sys
from PIL import Image
import numpy as np

width,height=48,40
sheet=Image.open(sys.argv[1]).convert("RGBA")
race=int(sys.argv[3])
# Preserve relative mass within each race (a pair of ticks fits inside one deployment cell).
bounds=[[(35,32),(42,30),(46,27)],[(33,35),(38,33),(45,29)],[(23,19),(34,29),(39,32)]][race]
packed=bytearray()
for row,(w,h) in enumerate(bounds):
    poses=[]
    for col in range(4):
        cell=sheet.crop((col*sheet.width//4,row*sheet.height//3,(col+1)*sheet.width//4,(row+1)*sheet.height//3))
        bounds_alpha=cell.getchannel("A").point(lambda a:255 if a>65 else 0).getbbox()
        poses.append(cell.crop(bounds_alpha))
    scale=min(w/max(p.width for p in poses),h/max(p.height for p in poses))
    for pose in poses:
        pose=pose.resize((max(1,round(pose.width*scale)),max(1,round(pose.height*scale))),Image.Resampling.LANCZOS)
        frame=Image.new("RGBA",(width,height))
        frame.paste(pose,((width-pose.width)//2,height-pose.height-2))
        a=np.asarray(frame).astype(np.uint16)
        rgb=0x8000|(a[:,:,0]>>3)|((a[:,:,1]>>3)<<5)|((a[:,:,2]>>3)<<10)
        rgb[a[:,:,3]<80]=0
        packed.extend(rgb.astype(">u2").tobytes())
Path(sys.argv[2]).write_bytes(packed)
