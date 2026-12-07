"""Check all six neutral machines against native Mednafen scanout, not a preview.

neutral_proof.py RUN OUTPUT NATIVE_MOVIE
Use foundation-shadows.json with a >=5s stop at each midfield view. Movie:
scale=330:240:flags=neighbor,crop=320:224:5:8 (lossless, one frame per scanout).
"""
import argparse
import json
import struct
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from field_proof import records
from formation_proof import read_commands,texture,signed
from foundation_proof import body_info,inspect,atlas,require
from terrain_proof import THEATERS,rgb555
from watchfire_proof import locate,segment,rgb_image

ROOT=Path(__file__).resolve().parents[1]


def source():
    shore=(ROOT/'assets/landmarks.bin').read_bytes()
    groups=[shore[i:i+3616] for i in range(0,len(shore),3616)]
    groups+=records(ROOT/'assets/field-fittings.lz',[2144]*3+[992])[:3]
    bank=(ROOT/'assets/neutral-motion.bin').read_bytes();models=[]
    for i,rec in enumerate(groups):
        sh=i<3;w,h,offset=(56,64,32) if sh else (32,32,96)
        ptr,x,y,rw,rh=struct.unpack_from('>IBBBB',bank,i*8)
        def unpack(b,shape):
            p=np.frombuffer(b,'u1')
            return np.stack((p>>4,p&15),-1).reshape(shape)
        base=unpack(rec[offset:offset+w*h//2],(h,w))
        poses=np.repeat(base[None],32,axis=0)
        poses[:,y:y+rh,x:x+rw]=unpack(bank[ptr:ptr+32*rw*rh//2],(32,rh,rw))
        require(np.array_equal(base,poses[0]) and len({a.tobytes() for a in poses})==32,
                f'{i}: missing poses or boot/cycle disagreement')
        models.append((np.frombuffer(rec[:offset],'>u2').reshape(-1,16),poses))
    return models


def measure(frames,model,vram,q,ident):
    pal,poses=model
    active=np.frombuffer(vram,'<u2',count=16,offset=q[3]*8)
    owners=np.flatnonzero(np.all(pal==active,axis=1))
    require(len(owners)==1,f'{ident}: unexpected owner CLUT')
    live=np.flatnonzero(np.all(poses==texture(vram,q),axis=(1,2)))
    require(len(live)==1,f'{ident}: torn or foreign submitted body')
    x=signed(q[6])+160;y=signed(q[7])+112;h,w=poses.shape[1:]
    yy,xx=np.mgrid[:h,:w];visible=(xx+x>=0)&(xx+x<320)&(yy+y>=26)&(yy+y<164)
    changes=np.any(poses!=poses[0],axis=0)
    sy,sx=np.where(changes & visible)
    if not len(sy):return
    vals=poses[:,sy,sx];opaque=vals!=0;votes=opaque.sum(1)
    expected=active[vals]&32767
    # A transparent texel shows the scene behind it, not CLUT entry zero.
    # Only phase-varying opaque material votes; static housings can't win a match.
    fy,fx=np.where(visible & ~changes & (poses[0]!=0) & (yy>=h*2//3))
    footing=active[poses[0,fy,fx]]&32767;track=[];footmatch=[]
    for screen in frames:
        if len(fy):footmatch.append(int(np.count_nonzero(screen[fy+y,fx+x]==footing)))
        obs=screen[sy+y,sx+x];hits=((expected==obs)&opaque).sum(1)
        score=hits/np.maximum(1,votes);p=int(score.argmax())
        track.append(p if score[p]>=.90 and hits[p]>=10 and np.count_nonzero(score==score[p])==1 else None)
    seq=[p for p in track if p is not None];unique=len(set(seq))
    return dict(x=x,y=y,w=w,h=h,owner=int(owners[0]),resident=int(live[0]),unique=unique,
                matched=len(seq),observable=int(len(sy)),stable_foot_min=min(footmatch,default=0),
                wraps=sum(a==31 and b==0 for a,b in zip(track,track[1:])),
                out_of_sequence=sum(a!=b and (b-a)%32!=1 for a,b in zip(track,track[1:]) if a is not None and b is not None))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path)
    p.add_argument('out',type=Path);p.add_argument('movie',type=Path);a=p.parse_args()
    cap=cv2.VideoCapture(str(a.movie));require(cap.isOpened(),'no movie')
    fps=cap.get(cv2.CAP_PROP_FPS);labels=[t+'-mid' for t in THEATERS]
    times=locate(cap,a.run,labels);models=source();rows,words=atlas()
    report={};clips=[];panels=[]
    for loc,label in enumerate(labels):
        end=times[label];frames=list(segment(cap,end-round(3.1*fps),end))
        native=[rgb555(f) for f in frames]
        vram,commands=read_commands(a.run/(label+'.mc0'))
        ground=inspect(a.run,label,rows,words)['visible_by_kind']
        panels.append(rgb_image(frames[-1][26:164]))
        for kind,ident in (('shore',loc),('relay',loc+3)):
            instances=[]
            for _,q in commands:
                info=body_info(q)
                if not info or info[3]!=kind or info[4]!=loc:continue
                r=measure(native,models[ident],vram,q,ident)
                if r:instances.append(r)
            best=max(instances,key=lambda r:(r['unique'],r['stable_foot_min'],r['observable']),default={})
            require(best.get('unique',0)>=28 and best['wraps']>=1 and best['stable_foot_min']>=8 and
                    best['out_of_sequence']==0 and ground.get(kind,0)>=8,f'{label}/{kind}: {instances}, shadows {ground}')
            report[label+'/'+kind]={**best,'registered_ground':ground[kind],'movie_range':[end-len(frames)+1,end]}
            cx=best['x']+best['w']//2;cy=best['y']+best['h']//2
            x=max(0,min(256,cx-32));y=max(26,min(100,cy-32))
            clips.append([rgb_image(f[y:y+64,x:x+64]) for f in frames[::2]])
    cap.release();a.out.mkdir(parents=True,exist_ok=True)
    montage=Image.new('RGB',(320,138*3))
    for j,panel in enumerate(panels):montage.paste(panel,(0,j*138))
    montage.save(a.out/'midfield.png')
    dance=[]
    for tiles in zip(*clips):
        f=Image.new('RGB',(192,128))
        for j,tile in enumerate(tiles):f.paste(tile,((j//2)*64,(j%2)*64))
        dance.append(f.resize((384,256),Image.Resampling.NEAREST))
    dance[0].save(a.out/'neutral-motion.webp',save_all=True,append_images=dance[1:],duration=round(2000/fps),loop=0,lossless=True)
    (a.out/'neutral-motion.json').write_text(json.dumps(dict(run=str(a.run),movie=str(a.movie),types=report),indent=2))
    print({k:v['unique'] for k,v in report.items()})


if __name__=='__main__':main()
