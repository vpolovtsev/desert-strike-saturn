"""Read a Prism objective tour: drawn carriage positions in consecutive scanouts.

objective_motion_proof.py RUN OUT NATIVE_MOVIE (lossless 320x224)
"""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from formation_proof import read_commands,signed
from foundation_proof import require
from terrain_proof import rgb555
from watchfire_proof import locate,segment,rgb_image

PARTS={'repair-mast':(22,31,28),'cargo-dock':(26,18,9),'court-altar':(24,31,31),'choir-root':(26,30,12)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('run','out','movie'):p.add_argument(key,type=Path)
    a=p.parse_args();v=cv2.VideoCapture(str(a.movie));require(v.isOpened(),'no movie')
    fps=v.get(cv2.CAP_PROP_FPS);times=locate(v,a.run,PARTS);report={};clips=[]
    for label,(r,g,b) in PARTS.items():
        ink=r+32*g+1024*b
        _,commands=read_commands(a.run/(label+'.mc0'))
        parts=[q for _,q in commands if q[0]&15==4 and q[3]==32768+ink]
        require(len(parts)==1,label+': absent or ambiguous moving part')
        q=parts[0];cx=160+sum(signed(q[i]) for i in (6,8,10,12))//4
        cy=112+sum(signed(q[i]) for i in (7,9,11,13))//4
        x=max(0,min(256,cx-32));y=max(0,min(160,cy-32));track=[];clip=[]
        for i,raw in enumerate(segment(v,times[label]-round(2.6*fps),times[label])):
            crop=raw[y:y+64,x:x+64];mask=(rgb555(crop)==ink).astype('uint8')
            n,_,stats,centres=cv2.connectedComponentsWithStats(mask,8)
            blobs=[(px,py,int(stats[j,4])) for j,(px,py) in enumerate(centres) if j and
                   abs(px+x-cx)<=17 and abs(py+y-cy)<=18 and stats[j,4]>=5]
            track.append(min(blobs,key=lambda t:(t[0]+x-cx)**2+(t[1]+y-cy)**2) if blobs else None)
            if not i%2:clip.append(rgb_image(crop))
        seen=[(round(t[0]),round(t[1])) for t in track if t is not None]
        dx=max((abs(u[0]-w[0]) for u,w in zip(seen,seen[1:])),default=0)
        dy=max((abs(u[1]-w[1]) for u,w in zip(seen,seen[1:])),default=0)
        row=dict(frames=len(track),visible=len(seen),distinct_centres=len(set(seen)),
                 x_span=max((p[0] for p in seen),default=0)-min((p[0] for p in seen),default=0),
                 y_span=max((p[1] for p in seen),default=0)-min((p[1] for p in seen),default=0),
                 max_adjacent_step=[dx,dy],crop=[x,y],movie_end=times[label]);print(label,row,flush=True)
        require(len(seen)==len(track) and len(set(seen))>=12 and row['x_span']>=7 and row['y_span']>=5 and dx<=4 and dy<=4,label+': motion lost, occluded or discontinuous')
        report[label]=row;clips.append(clip)
    v.release();sheet=[]
    for group in zip(*clips):
        frame=Image.new('RGB',(128,128))
        for j,tile in enumerate(group):frame.paste(tile,(j%2*64,j//2*64))
        sheet.append(frame)
    a.out.mkdir(parents=True,exist_ok=True)
    sheet[0].save(a.out/'objectives.webp',save_all=True,append_images=sheet[1:],duration=round(2000/fps),lossless=True,loop=0)
    (a.out/'objective-motion.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':main()
