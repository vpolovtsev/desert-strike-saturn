"""Choose vertical garrison pads on the existing relief, once, at author time.

A constant u-v is a vertical line in the field camera. Pick three feet on that
line: the sentry outside the deployment rows, battery and core behind column
one. Quantize to world units, not to sprite positions: simulation, effects,
shadows and rendering must all read the same hardpoints. No per-tick terrain
search and nothing new to migrate in a saved Match.
"""
from pathlib import Path
from living_relief_proof import height

ROOT=Path(__file__).resolve().parents[1]
SITES=(*range(24),33,34,35)
# Largest moving silhouette over all three fleets relative to each footing.
TOP=(-29,-33,-44); BOTTOM=(3,2,2)  # lower bound exclusive

def pads(site,side):
    camera=506 if side else 78
    order=(0,1,2) if side else (2,1,0)
    a,b,c=order
    best=selected=None
    for front in range(76,131,2):
        def footing(u):
            v=174-front+u
            if side:u,v=600-u,176-v
            x,y=200+u-v,91+(u+v)//2
            return y-height(site,x,y)-(camera+80-40)//2
        line={u:footing(u) for u in [front,*range(34,67,2),*range(6,24,2)]}
        for middle in range(34,67,2):
            for rear in range(6,24,2):
                coords=front,middle,rear
                feet=[line[u] for u in coords]
                gaps=(feet[a]+TOP[a]-26,164-feet[c]-BOTTOM[c],
                      feet[b]+TOP[b]-feet[a]-BOTTOM[a],feet[c]+TOP[c]-feet[b]-BOTTOM[b])
                score=(min(gaps),-sum((g-6)**2 for g in gaps),-front)
                if best is None or score>best:best,selected=score,coords
    if best[0]<1:raise ValueError(f'{site}/{side}: no clear vertical lane')
    return selected

def main():
    lines=['/* Baked by tools/garrison_layout.py: local longitudinal sentry, battery, core. */',
           'static const unsigned char garrisonPads[27][2][3] = {']
    for site in SITES:
        pair=[','.join(map(str,pads(site,s))) for s in (0,1)]
        lines.append('    {{%s},{%s}},' % tuple(pair))
    (ROOT/'garrison_pads.inc').write_text('\n'.join(lines+['};','']),encoding='ascii')

if __name__=='__main__':main()
