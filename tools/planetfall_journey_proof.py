"""Audit three real Mednafen journeys, from the pressing's COFF and scanout."""
import concurrent.futures
import json
import gzip
import struct
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image,ImageDraw
import flight_probe
from planetfall_gate import coff_symbols
from planetfall_optics import film_frame,section
from terrain_proof import native

PHASES={7:'Departure',3:'Bridge',4:'Hyperspace',5:'Landing',6:'Briefing',8:'Deployment'}


def inspect(path,s):
    ram=flight_probe.ram_words(path)
    integer=lambda p:int.from_bytes(flight_probe.region(ram,p,4),'big',signed=True)
    return dict(label=path.stem,**{k:integer(s[k]) for k in ('screen','travel','reveal','camera','reliefStageSite','reliefStageStep','reel','node')},race=integer(s['game']),mission=integer(s['game']+40))


def small(frame):return cv2.resize(frame,(40,28),interpolation=cv2.INTER_AREA).astype(np.int16)


def touchdown_reference(run,label):
    # Exclude both HUD panels. Use only pixels that visibly differ from the
    # settled NBG1 floor in the landed ship / escort footprint.
    vdp=section(gzip.decompress((run/(label+'.mc0')).read_bytes()),b'VDP2')
    regs=np.frombuffer(vdp['RawRegs'],'<u2')
    plane=np.frombuffer(vdp['VRAM'],'<u2',count=512*256).reshape(256,512)
    y,x=np.mgrid[74:92,130:193]
    ground=plane[(y+int(regs[0x84//2]))&255,(x+int(regs[0x80//2]))&511]
    bg=np.stack([((ground>>i)&31).astype(np.int16)*8 for i in (10,5,0)],axis=2)
    settled=native(cv2.imread(str(run/(label+'.png'))))[74:92,130:193]
    use=np.max(abs(settled-bg),axis=2)>24
    if use.sum()<30:raise ValueError('too few unobscured grounded actor pixels')
    return bg,use


def proof(qa,fleet):
    summary=json.loads((qa/f'flight-{fleet}-run.json').read_text(encoding='utf-8-sig'));run=Path(summary['run']);s=coff_symbols(Path(summary['cue']).with_suffix('.coff'))
    states=[inspect(p,s) for p in sorted(run.glob('*.mc0'))];unique=list(dict.fromkeys(v['screen'] for v in states))
    if unique!=list(PHASES):raise ValueError(f'fleet {fleet}: sampled {unique}, expected {list(PHASES)}')
    site=fleet*8;relief=(Path(__file__).resolve().parents[1]/'assets/groundglass-relief.bin').read_bytes();off=struct.unpack_from('>I',relief,4*(67+site))[0];expected=43+relief[off+1]
    if not any(v['screen']==4 and v['reliefStageSite']==site and v['reliefStageStep']==expected for v in states):raise ValueError(f'fleet {fleet}: destination not prewarmed in flight')
    end=states[-1]
    if (end['race'],end['mission'],end['node'],end['reveal'])!=(fleet,0,0,0):raise ValueError(f'fleet {fleet}: wrong settled operation {end}')
    phases=[]
    for phase,middle in zip(PHASES,(75,70,45,83,150,150)):
        v=min((r for r in states if r['screen']==phase),key=lambda r:abs(r['travel']-middle))
        phases.append((v,small(native(cv2.imread(str(run/(v['label']+'.png')))))))
    settled=next(r for r in reversed(states) if r['screen']==6 and not r['reveal'])
    bg,use=touchdown_reference(run,settled['label']);actors={}
    cap=cv2.VideoCapture(str(run/'display.mov'));fps=cap.get(cv2.CAP_PROP_FPS);idx=0;spans=[];start=None;frames=[];fingerprints=[]
    while cap.grab():
        if idx>=14*fps:
            ok,raw=cap.retrieve()
            if not ok:raise ValueError(f'fleet {fleet}: failed to decode frame {idx}')
            im=film_frame(raw);probe=im[5:-5:7,3:-3:8];blank=int(np.ptp(probe,axis=(0,1)).max())<14
            actors[idx]=int(np.sum(use & (np.max(abs(im[74:92,130:193]-bg),axis=2)>20)))
            if blank and start is None:start=idx
            if not blank and start is not None:spans.append((start,idx-1));start=None
            if idx%5==0:frames.append((idx,im));fingerprints.append(small(im))
        idx+=1
    cap.release()
    if start is not None:spans.append((start,idx-1))
    if not frames:raise ValueError('empty movie')
    fingers=np.stack(fingerprints);cards={};real=[]
    for v,ref in phases:
        errors=np.mean(abs(fingers-ref),axis=(1,2,3));j=int(np.argmin(errors));k,im=frames[j];name=PHASES[v['screen']]
        if errors[j]>7:raise ValueError(f'fleet {fleet}: no matching movie image for {name}: {errors[j]:.1f}')
        cards[name]={'state':v['label'],'movie_frame':k,'thumbnail_mean_error':round(float(errors[j]),3)};real.append(Image.fromarray(im[:,:,::-1]))
    first,last=(cards[p]['movie_frame'] for p in ('Landing','Briefing'))
    if last<=first:raise ValueError('landing movie frames out of order')
    handoff={'movie_frames':[first,last],'mask_pixels':int(use.sum()),
             'minimum_non_ground_pixels':min(actors[i] for i in range(first,last+1))}
    a=cards['Departure']['movie_frame']-35;b=cards['Briefing']['movie_frame']+20
    picks=[(k,im) for k,im in frames if a<=k<=b and k%10==0];anim=[Image.fromarray(im[:,:,::-1]) for k,im in picks]
    anim[0].save(qa/f'flight-{fleet}.webp',save_all=True,append_images=anim[1:],duration=round(10000/fps),loop=0,lossless=True,method=1)
    return {'fleet':fleet,'run':str(run),'observed_screens':unique,'prepared_step':expected,'states':states,'movie_scanouts':idx,'fps':fps,'flat_intervals_after_14s':spans,'touchdown':handoff,'postcards':cards,'animation_frames':[k for k,im in picks]},real


def main(directory):
    qa=Path(directory);cv2.setNumThreads(1)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as jobs:results=list(jobs.map(lambda i:proof(qa,i),range(3)))
    plate=Image.new('RGB',(320*3,244*5),(9,12,17));draw=ImageDraw.Draw(plate)
    for i,(row,frames) in enumerate(results):
        for j,im in enumerate(frames[1:]):
            x=i*320;y=j*244;plate.paste(im,(x,y+20));draw.text((x+6,y+4),('Meridian','Court','Choir')[i]+' / '+list(PHASES.values())[j+1],fill='white')
    plate.save(qa/'flight-scanout.png');rows=[v for v,_ in results];(qa/'journey-proof.json').write_text(json.dumps(rows,indent=2)+'\n')
    for row in rows:
        print(row['fleet'],row['prepared_step'],row['flat_intervals_after_14s'],row['postcards'])
        if any(b>a for a,b in row['flat_intervals_after_14s']):raise SystemExit('consecutive blank scanouts in cinematic path')
        if row['touchdown']['minimum_non_ground_pixels']<20:raise SystemExit('grounded actors disappeared during the briefing handoff')


if __name__=='__main__':main(sys.argv[1])
