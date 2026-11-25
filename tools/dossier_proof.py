"""Check illustrations and transaction readouts from scenarios/phaseworks.json."""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from field_proof import image, records, sprites
from letterpress_proof import INK, MUTED, fonts
from terrain_proof import rgb555

ROOT = Path(__file__).resolve().parents[1]
ALERT = (248, 96, 64)
FLEETS = ('union', 'court', 'choir')


def verify(run):
    body, _ = fonts()
    report = {'run': str(run), 'fort_pixels': {}, 'fields': {}}

    @lru_cache(None)
    def frame(name):
        return np.asarray(image(run, name))

    def field(name, x, y, w, value, color, right=False, tabular=False):
        # Typeset the expected text into the entire nine-row cell. Blank
        # cells and shorter replacements also have to be entirely clean.
        text = str(value)
        width = sum(6 if tabular else body[ch][0]+1 for ch in text)
        pen = w-width+1 if right else 0
        expected = np.zeros((9, w), bool)
        for ch in text:
            k, rows = body[ch]
            step = 6 if tabular else k+1
            for j, bits in enumerate(rows):
                for i in range(k):
                    if bits & (1 << (k-1-i)):
                        expected[j, pen+step-1-k+i] = True
            pen += step
        actual = np.all(frame(name)[y:y+9, x:x+w] == color, axis=2)
        if not np.array_equal(expected, actual):
            raise ValueError(f'{name}: {text!r} differs at ({x},{y}), {np.count_nonzero(expected ^ actual)} ink pixels')
        report['fields'].setdefault(name, []).append(text)

    # Match each enlarged study to the independently unpacked battlefield
    # source. Exclude only the authored reticle, not observed mismatches.
    packed = records(ROOT/'assets/field-forts.lz', [4064]*9)
    y, x = np.mgrid[:52, :62]
    for race, fleet in enumerate(FLEETS):
        for tier, (kind, left, top, step) in enumerate((('sentry',7,15,172), ('battery',5,9,194), ('relay',-3,-2,256))):
            name = f'{fleet}-{kind}'
            source = sprites(packed[race*3+tier], 56, 48, 1)[0]
            u, v = left+x*step//256, top+y*step//256
            pixels = source[v.clip(0,47), u.clip(0,55)]
            visible = (u>=0) & (u<56) & (v>=0) & (v<48) & (pixels!=0)
            if tier==2:
                for j in range(9):
                    visible[3+abs(j-4)//2,25+j] = False
                    visible[6+abs(j-4)//2,22+j] = False
            observed = rgb555(frame(name)[43:95,155:217,::-1])
            if visible.sum()<500 or not np.array_equal(observed[visible], pixels[visible]&32767):
                raise ValueError(f'{name}: {(visible & (observed!=(pixels&32767))).sum()} differing building pixels')
            report['fort_pixels'][name] = int(visible.sum())

    rows = {
        'sentry': (1,6,10, [(11,15),(1,2),(34,38)]),
        'sentry-bought': (2,8,4, [(15,19),(2,3),(38,42)]),
        'unfunded': (2,8,4, [(15,19),(2,3),(38,42)]),
        'battery': (1,8,4, [(15,19),(2,3),(42,46)]),
        'relay': (0,6,4, [(6,8),('',''),('','')]),
        'mesh': (0,6,4, [(7,9),(22,22),(2,2)]),
        'fire': (0,6,4, [(7,7),(22,20),(2,2)]),
    }
    for label,(rank,price,funds,stats) in rows.items():
        name = 'union-'+label
        item = ['sentry','battery','relay','mesh','fire'].index(label if label in ('battery','relay','mesh','fire') else 'sentry')
        field(name,120,64+20*item,13,rank,INK[0],True,True)
        field(name,277,46,27,price,INK[0],True,True)
        field(name,277,62,27,funds,INK[0],True,True)
        field(name,224,78,53,'SHORT' if price>funds else 'LEFT',MUTED[0])
        field(name,277,78,27,abs(funds-price),ALERT if price>funds else INK[0], True, funds>=price)
        for i,(now,nxt) in enumerate(stats):
            field(name,228,116+17*i,25,now,MUTED[0],True)
            field(name,276,116+17*i,28,nxt,INK[0],True,True)
    field('union-unfunded',18,181,196,'Need more requisition',INK[0])

    for label,baseline,hull,candidate,installed,action,fee,treasury in (
            ('empty','STOCK',7,7,'Stock comparison','Hire on field','',4),
            ('cell','IN CELL',7,5,'Survey Kite','Refit cost','3',4),
            ('refit','IN CELL',5,5,'Interceptor','Installed','',1)):
        name = 'union-'+label
        field(name,209,44,42,baseline,MUTED[0],True)
        for i,(old,new) in enumerate(((hull,candidate),(2,2),(22,22),(22,22))):
            field(name,213,57+16*i,38,old,MUTED[0],True)
            field(name,266,57+16*i,38,new,INK[0],True,True)
        field(name,73,161,121,installed,INK[0])
        field(name,197,161,78,action,MUTED[0],True)
        field(name,278,161,24,fee,INK[0],True,True)
        field(name,274,23,28,treasury,INK[0],True,True)

    out = ROOT/'build/qa'
    (out/'dossier-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    sheet = Image.new('RGB',(960,448))
    for i,name in enumerate(('union-sentry','court-battery','choir-relay','union-fire','union-cell','union-refit')):
        sheet.paste(Image.fromarray(frame(name)),(i%3*320,i//3*224))
    sheet.save(out/'phase-dossiers.png')
    print(f'{sum(report["fort_pixels"].values())} opaque illustration pixels; {sum(map(len,report["fields"].values()))} transaction fields matched')


if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve())
