"""Compare the shipped 4bpp forts and uplinks to field-foundry.json captures.

Use the camera endpoints, known feet and foreground masks, never image search.
"""
from pathlib import Path
from struct import unpack_from
import json, sys
import numpy as np
from PIL import Image
from cel_codec import decode
from terrain_proof import THEATERS, rgb555

ROOT=Path(__file__).resolve().parents[1]

def records(path,sizes):
    blob=path.read_bytes();pos=0;out=[]
    for size in sizes:
        n,=unpack_from('>H',blob,pos);pos+=2
        out.append(decode(blob[pos:pos+n],size));pos+=n
    if pos!=len(blob):raise ValueError(f'{path}: trailing packed data')
    return out

def image(run,label):
    im=Image.open(run/(label+'.png')).convert('RGB')
    if im.size!=(330,240):raise ValueError(f'{label}: expected native Mednafen snapshot, got {im.size}')
    return im.crop((5,8,325,232))

def projected(u,v,camera):return 160+u-v+40-camera,111+((u+v-40)//2)-camera//2

def sprites(record,w,h,palettes,owner=0):
    clut=np.frombuffer(record,dtype='>u2',count=16,offset=32*owner)
    pixels=np.frombuffer(record[32*palettes:],np.uint8).reshape(-1,h,w//2)
    return clut[np.stack((pixels>>4,pixels&15),axis=-1).reshape(-1,h,w)]

def score(observed,frames,x,y,hidden):
    h,w=frames.shape[1:];crop=np.s_[y:y+h,x:x+w]
    scores=[]
    for i,frame in enumerate(frames):
        use=(frame!=0)&(~hidden[crop]);n=int(use.sum())
        if n==0: raise ValueError('No visible source pixels at projected coordinate')
        hits=int(np.count_nonzero(((frame&32767)==observed[crop])&use))
        scores.append((hits/n,hits,n,i))
    fraction,hits,n,pose=max(scores)
    return dict(pose=pose,matched=hits,compared=n,fraction=round(fraction,5))

def main(run):
    a=ROOT/'assets';fort=records(a/'field-forts.lz',[4064]*9);fitting=records(a/'field-fittings.lz',[2144]*3+[992]);out=ROOT/'build/qa'
    wing=(a/'wing-frames.bin').read_bytes();offsets=unpack_from('>15I',wing)
    result={};sheet=Image.new('RGB',(960,310))
    for race,name in enumerate(THEATERS):
        base=image(run,name+'-home');mid=image(run,name+'-mid');live=image(run,name+'-live')
        hidden=np.zeros((224,320),bool);hidden[:24]=True;hidden[164:]=True
        found=[];pix=rgb555(np.asarray(base)[:,:,::-1]);summary=result[name]={}
        # Skirmish starts with two occupied cells (double bodies for Twins).
        # Score the actual foreground art, then mask exactly its opaque pixels,
        # not a rectangle or a set of mismatching colors, before scoring forts.
        i=offsets[5*race];start,end=unpack_from('>2H',wing,i+32)
        idle=decode(wing[i+start:i+(end&32767)],960,word_padded=True)
        actor=sprites(wing[i:i+32]+idle,48,40,1)
        cells=[(u,v+dy) for u,v in ((86,24),(70,56)) for dy in ((-3,3) if race==2 else (0,))]
        for j,(u,v) in enumerate(sorted(cells,key=sum,reverse=True)):
            x,y=projected(u,v,85);x-=24;y-=36
            summary['unit'+str(j)]=score(pix,actor,x,y,hidden)
            hidden[y:y+40,x:x+48]|=actor[0]!=0
        # The sentry is in front. Exclude both possible outlines before comparing
        # the next building; we don't remove mismatches based on observed color.
        for t,u in enumerate((42,23,7)):
            x,y=projected(u,40,85);x-=28;y-=44;fs=sprites(fort[race*3+t],56,48,1)[:2]
            found.append(score(pix,fs,x,y,hidden));hidden[y:y+48,x:x+56]|=np.any(fs!=0,axis=0)
        summary['sentry'],summary['battery'],summary['core']=found
        x,y=projected(300,16+24*race,300);fs=sprites(fitting[race],32,32,3)
        summary['uplink']=score(rgb555(np.asarray(mid)[:,:,::-1]),fs,x-16,y-26,np.zeros_like(hidden))
        sheet.paste(base.crop((44,24,204,113)).resize((320,178),Image.Resampling.NEAREST),(race*320,0))
        sheet.paste(live.crop((0,29,320,161)),(race*320,178))
    (out/'foundry-field.json').write_text(json.dumps({'run':str(run),'observations':result},indent=2));sheet.save(out/'foundry-field.png')
    print(json.dumps(result,indent=2))
    if any(s['fraction']<.94 or s['compared']<65 for objs in result.values() for s in objs.values()):
        raise ValueError('A building or transponder does not match the shipped art')

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
