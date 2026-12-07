"""Verify grade, lasting weapon depressions and native pixels on the Aftershock disc.

python tools/aftershock_proof.py meridian.json court.json choir.json OUTDIR
Inputs are emulator.ps1 summaries from the aftershock scenario; game.map and
the matched SH-COFF game.coff must be alongside its extracted cue.
"""
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

import field_command_proof as field
import flight_probe
import formation_proof as vdp1
from groundglass_tour import state_vram
from living_relief_proof import bitmap,height
from terrain_proof import rgb555

FIRST=0x7b520
TITLES=('Copper Mesa','Gilded Vault','Suture Fen')
# 'approach' records the restore cut, before the NBG1 upload is complete.
# 'strikes' is the live gun line, before the first projectile lands.
PHASES=('strikes','aftermath','away','return')
require=field.require


def pool_symbols(cue):
    root=Path(__file__).resolve().parents[1]
    kit=json.loads((root/'saturn-dev.json').read_text())['kit']
    compiler=root/kit/'SH_COFF/sh-coff'
    nm=compiler/'libexec/gcc/sh-elf/bin/sh-elf-nm.exe'
    listing=subprocess.check_output([nm,'--target=coff-sh','-n',cue.with_suffix('.coff')],text=True,
        env={**os.environ,'PATH':str(compiler/'bin')+os.pathsep+os.environ['PATH']})
    symbols={s:int(a,16) for a,s in re.findall(r'^([0-9a-fA-F]+)\s+[bB]\s+_(scars|scarCount)\s*$',listing,re.M)}
    require(len(symbols)==2,'need the exact release COFF, including local symbols')
    return symbols


def read_pool(state,symbols):
    ram=flight_probe.ram_words(state)
    # WorkRAMH stores CPU words little-endian; fetch full words at even addresses.
    def bytes_at(a,n):
        start=a&~1; size=(n+(a&1)+1)&~1
        return flight_probe.region(ram,start,size)[a&1:(a&1)+n]
    n=bytes_at(symbols['scarCount'],1)[0]
    require(n<=40,'invalid resident impact count')
    return {(u,v):(radius,depth) for u,v,_,radius,depth in
            struct.iter_unpack('>hhBBBx',bytes_at(symbols['scars'],n*8))}


def panel_pixels(frame,plane,camera,vram,command,xy):
    """Use only interior texels whose expected scar color differs from the
    unbroken ground. Real VDP1 quads are not OpenCV homographies at the edge."""
    q=command
    tex=vdp1.texture(vram,q)
    palette=np.frombuffer(vram,dtype='<u2',count=16,offset=q[3]*8)&32767
    u0=max(0,int(xy[:,0].min())); u1=min(320,1+int(xy[:,0].max()))
    v0=max(26,int(xy[:,1].min())); v1=min(162,1+int(xy[:,1].max()))
    if u0>=u1 or v0>=v1: return (0,0,0)
    shape=(u1-u0,v1-v0)
    local=xy-np.float32((u0,v0))
    mat=cv2.getPerspectiveTransform(np.float32([(0,0),(31,0),(31,15),(0,15)]),local)
    projected=cv2.warpPerspective(tex,mat,shape,flags=cv2.INTER_NEAREST)
    y,x=np.ogrid[v0:v1,u0:u1]; cu,cv=camera
    bg=plane[(y+((cu+cv-40)>>1))&255,(x+cu-cv+40)&511]&32767
    pix=rgb555(frame[v0:v1,u0:u1]); hits=eligible=inks=0
    for i in range(1,9):
        mask=cv2.erode((projected==i).astype(np.uint8),np.ones((3,3),np.uint8),
                       borderType=cv2.BORDER_CONSTANT,borderValue=0).astype(bool)
        if not mask.any(): continue
        # Signed atmospheric offset can change unbroken pigment by a step.
        # Require separation of at least three levels in one RGB555 channel.
        c=int(palette[i])
        distinct=np.maximum.reduce([abs(((bg>>k)&31).astype(int)-((c>>k)&31)) for k in (0,5,10)])>=3
        mask &= distinct
        n=int(np.count_nonzero(mask & (pix==c)))
        hits+=n; eligible+=int(mask.sum()); inks+=int(n>0)
    return hits,eligible,inks


def measure(run,label,locale,symbols,ps,expected):
    state=run/(label+'.mc0'); frame=field.image(run/(label+'.png'))
    g,cam=field.state(state,symbols); site=33+locale
    require(field.integer(g,40)==-1 and field.integer(g,44)==locale and field.integer(g,0)==locale,
            f'{label}: wrong skirmish/site/fleet')
    plane=np.frombuffer(state_vram(state)[1],dtype='<u2',count=512*256).reshape(256,512)
    require(np.array_equal(plane,expected),f'{label}: VDP2 terrain differs from grade and stamp reference')
    pool=read_pool(state,ps)
    vram,commands=vdp1.read_commands(state)
    # Reconstruct expected corners independently from the CPU's world marks.
    corners={}
    for (u,v),(r,depth) in pool.items():
        d=r*3//2
        quad=tuple(field.project(a,b,cam,site) for a,b in ((u-d,v),(u,v-d),(u+d,v),(u,v+d)))
        corners[quad]=(u,v)
    local=(0,0); visible={}; shadows=set()
    for _,q in commands:
        op=q[0]&15
        if op==10: local=(vdp1.signed(q[6]),vdp1.signed(q[7])); continue
        source=q[4]*8
        if op==0 and q[3]==0x4a80 and source in range(0x74820,0x74820+5*192,192):
            shape=(source-0x74820)//192
            x0,y0=((4,4),(4,3),(0,2),(0,2),(8,5))[shape]
            shadows.add((vdp1.signed(q[6])+local[0]+16-x0,vdp1.signed(q[7])+local[1]+6-y0))
        if op!=2 or not FIRST<=source<FIRST+9*256: continue
        require(q[3]*8==0x7b500 and q[5]==0x410 and (source-FIRST)//768==locale,
                f'{label}: wrong scar texture or material')
        quad=tuple((vdp1.signed(q[i])+local[0],vdp1.signed(q[i+1])+local[1]) for i in (6,8,10,12))
        if quad not in corners: continue  # moving camera or one-frame-old submission
        p=corners[quad]; grade=(source-FIRST)//256%3
        if min(2,pool[p][1]-1)!=grade: continue
        hits,compared,inks=panel_pixels(frame,plane,cam,vram,q,np.float32(quad))
        visible[p]=(hits,compared,inks)
    contacts=[]
    for s in range(2):
        for i in range(field.integer(g,96+4*s)):
            off=264+36*(40*s+i)
            if struct.unpack_from('>h',g,off+20)[0]<=0: continue
            u,v=struct.unpack_from('>ii',g,off); x,y=field.project(u,v,cam,site)
            dent=0
            for (a,b),(r,d) in pool.items():
                dist=(a-u)**2+(b-v)**2
                if dist<r*r: dent=max(dent,d if 4*dist<r*r else (d+1)//2)
            if (x,y+dent) in shadows:
                contacts.append(dict(unit_uv=[u,v],height=height(site,200+u-v,91+((u+v)>>1)),dent=dent))
    row=dict(label=label,tick=field.integer(g,60),camera_uv=cam,scar_count=len(pool),
             exact_matching_quads=len(visible),ground_contacts=contacts)
    return row,pool,visible,Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))


def main(paths,out):
    sheet=Image.new('RGB',(660,3*129),(17,22,26)); text=ImageDraw.Draw(sheet)
    report=[]; disc=None
    for race,arg in enumerate(paths):
        summary=json.loads(Path(arg).read_text(encoding='utf-8-sig')); cue=Path(summary['cue'])
        require('aftershock.json' in summary['scenario'] and summary['status'].startswith('captured'),'wrong capture')
        if disc is None: disc=cue; symbols=field.symbols_for(cue); ps=pool_symbols(cue)
        require(disc==cue,'different release CUEs')
        plane=bitmap(33+race); run=Path(summary['run'])
        phases=[measure(run,k,race,symbols,ps,plane) for k in PHASES]
        before,after,away,returned=phases
        require(not before[1],f'{race}: pre-impact phase already scarred')
        stable=after[1].keys() & away[1].keys() & returned[1].keys()
        candidates=[p for p in stable if p in after[2] and p in returned[2] and
                    after[1][p]==away[1][p]==returned[1][p]]
        require(candidates,f'{race}: no same world-space scar after camera excursion')
        best=max(candidates,key=lambda p:min(after[2][p][0],returned[2][p][0]))
        hits=min(after[2][best][0],returned[2][best][0])
        require(hits>=6,f'{race}: no stable isolated scar colors in scanout ({hits})')
        require(max(abs(x-y) for x,y in zip(after[0]['camera_uv'],away[0]['camera_uv']))>=20,
                f'{race}: no camera excursion')
        require(any(c['height']>0 for phase in phases for c in phase[0]['ground_contacts']),
                f'{race}: no elevated unit contact verified')
        bottom=race*129
        for j,(name,phase) in enumerate((('Before fire',before),('After impact',after),('Return to site',returned))):
            x,y=field.project(*best,phase[0]['camera_uv'],33+race)
            crop=phase[3].crop((x-52,y-25,x+53,y+26)).resize((210,102),Image.Resampling.NEAREST)
            sheet.paste(crop,(j*220,bottom+21))
            text.text((j*220+3,bottom+3),TITLES[race]+' / '+name,fill='#e0dac7')
        report.append(dict(locale=race,run=str(run),world_uv=best,radius_depth=after[1][best],
                           same_world_marks_across_pan=len(stable),visible_pixel_evidence_after_return=[after[2][best],returned[2][best]],
                           phases=[p[0] for p in phases],terrain_texels_per_phase=512*256))
    require(any(c['dent']>0 for r in report for p in r['phases'] for c in p['ground_contacts']),
            'no living ground contact followed a weapon depression')
    out=Path(out);out.mkdir(parents=True,exist_ok=True);sheet.save(out/'impact-scanout.png')
    (out/'impact-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    print([(r['world_uv'],r['same_world_marks_across_pan'],r['visible_pixel_evidence_after_return']) for r in report])


if __name__=='__main__':
    if len(sys.argv)!=5: raise SystemExit('aftershock_proof.py MERIDIAN.json COURT.json CHOIR.json OUTDIR')
    main(sys.argv[1:4],sys.argv[4])
