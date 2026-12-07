"""Build an isolated v4 checkpoint: three posted Kites, one at each enemy installation.

A Kite on the core starts ready to fire. The two outpost gunners fire later.
Each must wait until its own target opens. Use --check on the captured run.
Use qa_acting's real checksummed SH-2 record writer. No running game is patched.
"""
import argparse
import json
import struct
from pathlib import Path
from garrison_layout import pads
from qa_acting import seed
from flight_probe import ram_words, region
from planetfall_gate import coff_symbols


def recipe():
    row=pads(33,1);sites=[(600-u,176-(174-row[0]+u)) for u in row]
    sites.append((90,80)); fields=[]
    # Separate the two kill frames on the movie without holding the core gunner
    # back: early damage to the core remains observable at every earlier tick.
    for i,(u,v) in enumerate(sites):
        fields.append('{.position={%d,%d},.aim={%d,%d},.hp=7,.kind=0,.cooldown=%d}'%(u,v,u,v,(100,210,0,0)[i]))
    # A second battery wave isn't necessary: the gate must reject both the
    # point-blank core gunner and overflow from the sentry/battery shots.
    return '''#include "battle.h"
__attribute__((section(".data"))) const struct { unsigned int bytes; Match game; } checkpoint={sizeof(Match),{
.race={0,1},.base={24,24},.wave=3,.fighting=1,.mission=-1,.locale=0,.kinds=5,.kits=31,.relayOwner=-1,
.count={4,0},.slots={4,0},.roster={{{0,1,0,0},{2,1,0,0},{4,1,0,0},{6,1,0,0}}},
.fort={{{11,1,32000},{15,1,32000}},{{1,1,32000},{1,1,32000}}},.field={{%s}},.orderU={%s},.orderV={%s}
}};
''' % (','.join(fields),','.join(str(u+1) for u,v in sites),','.join(str(v) for u,v in sites))


def check(run,coff):
    addr=coff_symbols(coff)
    rows=[];progress=[];visible=set()
    row=pads(33,1)
    core=(600-row[2],176-(174-row[0]+row[2]))
    from watchfire_proof import picture
    for path in sorted(run.glob('breach-*.mc0')):
        ram=ram_words(path)
        scene=int.from_bytes(region(ram,addr['screen'],4),'big')
        # The first async snapshot may still be inside the registry/restore.
        if scene!=8 and not progress: continue
        data=region(ram,addr['game'],3392)
        if scene!=8 or struct.unpack_from('>ii',data,36)!=(1,-1):
            raise ValueError(f'{path.name}: not the restored live skirmish')
        s,b=(struct.unpack_from('>h',data,i)[0] for i in (3176,3192))
        hp=struct.unpack_from('>i',data,28)[0]
        tick=struct.unpack_from('>I',data,60)[0]
        unit=264+2*36
        pos=struct.unpack_from('>ii',data,unit)
        shots=struct.unpack_from('>h',data,unit+32)[0]
        if pos!=core or (s>0 and b!=1) or ((s>0 or b>0) and (hp!=24 or shots)):
            raise ValueError(f'{path.name}: flank bypass or displaced gunner: {s}/{b}/{hp}, {pos}/{shots}')
        stage=0 if s>0 else 1 if b>0 else 2 if hp==24 else 3
        if stage==3 and not shots:raise ValueError(path.name+': core was not hit by the posted gunner')
        # PNG follows the state hotkey; don't demand agreement exactly on
        # a kill frame, but require an actual matching HUD for all three stages.
        img=picture(run,path.stem)
        lamps=[tuple(int(c) for c in img[20,x,::-1]) for x in (227,234)]
        dim=(56,120,120)
        if lamps==[(248,192,112) if s>0 else dim,(248,136,80) if b>0 else dim]:
            visible.add(stage)
        rows.append(dict(state=path.name,tick=tick,sentry=s,battery=b,core=hp,core_gunner_position=pos,core_gunner_volleys=shots))
        progress.append(stage)
    if progress!=sorted(progress) or not {0,1,3}.issubset(visible):
        raise ValueError(f'Missing successive sentry, battery and core stages: {progress}, HUD {visible}')
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('dest',type=Path);p.add_argument('disc_save',type=Path,nargs='?');p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.check: result=check(a.source,a.dest)
    else:
        if not a.disc_save:p.error('seed requires source-save, destination and disc-save')
        result=seed(a.source,a.dest,a.disc_save,[recipe()])
    print(json.dumps(result,indent=2))
