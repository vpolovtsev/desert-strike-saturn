"""Check groundglass study art, transaction values and comparison symbols."""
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
    body, caps = fonts()
    report = {'run': str(run), 'fort_pixels': {}, 'fields': {}, 'directions': {}}

    @lru_cache(None)
    def frame(name):
        return np.asarray(image(run, name))

    def field(name, x, y, w, value, color, right=False, tabular=False, title=False):
        # Typeset the expected text into the entire nine-row cell. Blank
        # cells and shorter replacements also have to be entirely clean.
        text = str(value)
        def glyph(ch):
            return caps[ch.upper()] if title and ch.isalpha() else body[ch]
        width = sum(6 if tabular and ch.isdigit() else glyph(ch)[0]+1 for ch in text)
        pen = w-width+1 if right else 0
        expected = np.zeros((9, w), bool)
        for ch in text:
            k, rows = glyph(ch)
            step = 6 if tabular and ch.isdigit() else k+1
            for j, bits in enumerate(rows):
                for i in range(k):
                    if bits & (1 << (k-1-i)):
                        expected[j, pen+step-1-k+i] = True
            pen += step
        pixels = frame(name)[y:y+9, x:x+w]
        actual = np.all(pixels == color, axis=2)
        if not np.array_equal(expected, actual):
            raise ValueError(f'{name}: {text!r} differs at ({x},{y}), {np.count_nonzero(expected ^ actual)} ink pixels')
        # A stale field may have been painted with a different text role.
        for other in (*INK, *MUTED, ALERT):
            if other != color and np.any(np.all(pixels == other, axis=2)):
                raise ValueError(f'{name}: unexpected text pigment in field at ({x},{y})')
        report['fields'].setdefault(name, []).append(text)

    def direction(name, x, y, value, race):
        # Compare the entire dedicated 3x8 indicator, not its color alone.
        expected = np.zeros((8, 3), bool)
        if value > 0:
            expected[0, 1] = True
            expected[1, :] = True
            expected[2:7, 1] = True
        elif value < 0:
            expected[1:6, 1] = True
            expected[6, :] = True
            expected[7, 1] = True
        else:
            expected[3, :] = True
            expected[5, :] = True
        color = INK[race] if value else MUTED[race]
        pixels = frame(name)[y+3:y+11, x+11:x+14]
        actual = np.all(pixels == color, axis=2)
        if not np.array_equal(actual, expected):
            raise ValueError(f'{name}: wrong direction {value} at ({x},{y})')
        other = MUTED[race] if value else INK[race]
        if np.any(np.all(pixels == other, axis=2)):
            raise ValueError(f'{name}: stale direction pigment at ({x},{y})')
        report['directions'].setdefault(name, []).append(value)

    # Match each enlarged study to the independently unpacked battlefield
    # source. Exclude only the authored reticle, not observed mismatches.
    packed = records(ROOT/'assets/field-forts.lz', [4064]*9)
    y, x = np.mgrid[:52, :62]
    for race, fleet in enumerate(FLEETS):
        for tier, (kind, left, top, step) in enumerate((('sentry',7,15,172), ('battery',5,9,194), ('relay',-3,-2,256))):
            name = f'{fleet}-{kind}'
            if name == 'union-relay':
                name = 'union-relay-funded'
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

    works = {
        'union-sentry': (0, 1, 6, 10, [(11,15),(1,2),(34,38)]),
        'union-battery': (1, 1, 8, 10, [(15,19),(2,3),(42,46)]),
        'union-relay-funded': (2, 0, 6, 10, [(6,8),('',''),('','')]),
        'union-relay-bought': (2, 1, 9, 4, [(8,10),('',''),('','')]),
        'union-doctrine-funded': (4, 0, 6, 10, [(7,7),(22,20),(2,2)]),
        'union-doctrine-unfunded': (4, 0, 6, 4, [(7,7),(22,20),(2,2)]),
    }
    for name,(item,rank,price,funds,stats) in works.items():
        field(name,120,64+20*item,13,rank,INK[0],True,True)
        field(name,277,46,27,price,INK[0],True,True)
        field(name,277,62,27,funds,INK[0],True,True)
        field(name,224,78,53,'SHORT' if price>funds else 'LEFT',MUTED[0])
        field(name,277,78,27,abs(funds-price),ALERT if price>funds else INK[0],True,funds>=price)
        for i,(now,nxt) in enumerate(stats):
            field(name,228,116+17*i,25,now,MUTED[0],True)
            field(name,276,116+17*i,28,nxt,INK[0],True,True)
            if now != '':
                sign = (nxt > now) - (nxt < now)
                if item == 4 and i == 1:
                    sign = -sign
                direction(name,156,114+17*i,sign,0)

    armory = {
        'union-empty': (0, [(7,7),(2,2),(22,22),(22,22)]),
        'union-mixed-bulwark': (0, [(7,20),(2,3),(22,27),(22,38)]),
        'union-bulwark-installed': (0, [(20,20),(3,3),(27,27),(38,38)]),
        'union-lower-cycle': (0, [(20,15),(3,3),(27,27),(38,30)]),
        'court-armory': (1, [(10,10),(3,3),(25,25),(25,25)]),
        'court-mixed-kit': (1, [(10,10),(3,4),(36,28),(33,33)]),
        'choir-armory': (2, [(3,3),(1,1),(12,12),(19,19)]),
        'choir-mixed-kit': (2, [(7,5),(2,2),(27,35),(26,26)]),
    }
    for name,(race,stats) in armory.items():
        for i,(old,new) in enumerate(stats):
            field(name,213,57+16*i,38,old,MUTED[race],True)
            field(name,266,57+16*i,38,new,INK[race],True,True)
            sign = (new > old) - (new < old)
            direction(name,131,55+16*i,-sign if i==3 else sign,race)
    identities = {
        'union-empty': ('Survey Kite', 'Standard pattern', 'STOCK', 'Stock comparison'),
        'union-mixed-bulwark': ('Anchor Rig', 'Bulwark', 'IN CELL', 'Survey Kite'),
        'union-bulwark-installed': ('Anchor Rig', 'Bulwark', 'IN CELL', 'Bulwark'),
        'union-lower-cycle': ('Anchor Rig', 'Standard pattern', 'IN CELL', 'Bulwark'),
        'court-armory': ('Halo Guard', 'Standard pattern', 'STOCK', 'Stock comparison'),
        'court-mixed-kit': ('Vesper Harp', 'Conductor', 'STOCK', 'Stock comparison'),
        'choir-armory': ('Tick Twins', 'Standard pattern', 'STOCK', 'Stock comparison'),
        'choir-mixed-kit': ('Briar Eel', 'Spitter', 'STOCK', 'Stock comparison'),
    }
    for name, (unit, kit, comparison, installed) in identities.items():
        race = armory[name][0]
        field(name,40,8,160,unit,INK[race],title=True)
        field(name,202,9,100,kit,INK[race],True)
        field(name,209,44,42,comparison,MUTED[race],True)
        field(name,73,161,121,installed,INK[race])
    field('union-mixed-bulwark',197,161,78,'Refit cost',MUTED[0],True)
    field('union-mixed-bulwark',278,161,24,5,INK[0],True,True)
    field('union-bulwark-installed',197,161,78,'Installed',MUTED[0],True)
    field('union-bulwark-installed',278,161,24,'',INK[0],True,True)
    field('union-lower-cycle',197,161,78,'Refit cost',MUTED[0],True)
    field('union-lower-cycle',278,161,24,2,INK[0],True,True)

    out = ROOT/'build/qa'
    (out/'dossier-proof.json').write_text(json.dumps(report,indent=2)+'\n')
    sheet = Image.new('RGB',(960,448))
    for i,name in enumerate(('union-sentry','court-battery','choir-relay','union-doctrine-funded','union-mixed-bulwark','union-lower-cycle')):
        sheet.paste(Image.fromarray(frame(name)),(i%3*320,i//3*224))
    sheet.save(out/'groundglass-dossiers.png')
    print(f'{sum(report["fort_pixels"].values())} opaque illustration pixels; {sum(map(len,report["fields"].values()))} value fields and {sum(map(len,report["directions"].values()))} direction symbols matched')


if __name__=='__main__':
    verify(Path(sys.argv[1]).resolve())
