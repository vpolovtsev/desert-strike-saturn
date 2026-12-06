#!/usr/bin/env python3
"""Audit one completed tools/flight_tour.py run.

Usage: python tools/flight_proof.py RUN [--map build/game.map] [--output RUN/flight-proof.json]
Requires the nine flight logs, rN-ace.mc0/png captures and an ordinary Mednafen
pilot journal in RUN/sav. Writes a compact report and three-fleet palette sheet.
"""
import argparse
import gzip
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

import flight_probe
import qa_backup
from sortie_proof import field_bank, require_match, score, unpack4, FRAME_BYTES
import cel_codec

ROOT = Path(__file__).resolve().parents[1]
RACES = ("Meridian", "Court", "Choir")
VRAM_SIZE = 0x80000
ELITE_BASE = 0x5C380


def vdp1(path):
    raw = gzip.decompress(path.read_bytes())
    marker = b'\x04VRAM' + struct.pack('<I', VRAM_SIZE)
    start = raw.index(marker, raw.index(b'VDP1\0')) + len(marker)
    data = raw[start:start + VRAM_SIZE]
    if len(data) != VRAM_SIZE:
        raise ValueError(f'{path}: truncated VDP1 VRAM')
    # Mednafen stores Saturn words byte-swapped in its state stream.
    return np.frombuffer(data, dtype='<u2').astype('>u2')


def pilot_journal(sav):
    files = list(Path(sav).glob('*.bkr'))
    if len(files) != 1:
        raise ValueError(f'{sav}: expected one ordinary BUP image, found {len(files)}')
    image = files[0].read_bytes()
    slots, newest = qa_backup.inspect(image, 'pilot')
    name = slots[newest][0]
    entry = qa_backup.record(image, next(i for i in range(2, len(image)//64)
        if image[i*64] & 0x80 and qa_backup.record(image, i)[0] == name))
    payload = entry[3]
    if len(payload) != 22 or struct.unpack_from('>I', payload)[0] != 0x53470003:
        raise ValueError('pilot journal is not persisted v3')
    book = payload[12:]
    if len(book) != 10:
        raise ValueError('pilot v3 Logbook size is not ten bytes')
    return {'file': files[0].name, 'generation': name, 'sorties': list(book[7:10]),
            'cleared': list(book[0:3]), 'last_port': list(book[3:6])}


def flight_logs(run):
    reports=[]
    for race in range(3):
        for chapter in range(3):
            path=run/f'r{race}-c{chapter}.jsonl'
            rows=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
            if not rows:
                raise ValueError(f'{path}: empty flight log')
            if any(row['race'] != race or row['chapter'] != chapter for row in rows):
                raise ValueError(f'{path}: mission identity changed')
            stages=list(dict.fromkeys(row['tac_stage'] for row in rows))
            if stages != [0,1,2] or any(r['locale']!=(race+chapter)%3 for r in rows):
                raise ValueError(f'{path}: incorrect sector sequence/locale: {stages}')
            moving=len({(row['ship']['u'],row['ship']['v']) for row in rows}) > 1
            if not moving:
                raise ValueError(f'{path}: no ship movement observed')
            final=rows[-1]
            west=(race,chapter)==(1,1)
            reached=final['ship']['u']<150 if west else final['ship']['u']>900
            if final['result']!=1 or not reached:
                raise ValueError(f'{path}: wrong extraction or result')
            if (race,chapter)==(2,0) and not any(r['tac_stage']==1 and r['site']['u']<150 for r in rows):
                raise ValueError(f'{path}: brood never received the homeward order')
            reports.append({'race':race,'chapter':chapter,'samples':len(rows),
                            'stages':sorted(stages),'moving_positions':len({(r['ship']['u'],r['ship']['v']) for r in rows}),
                            'result':final['result'],'tick':final['tick'],'locale':final['locale']})
    if len({x['locale'] for x in reports}) != 3:
        raise ValueError('three locale values were not observed')
    return reports


def armory(run, link_map):
    symbols=flight_probe.load_symbols(link_map)
    out=[]
    sheet=Image.new('RGB',(3*320,224))
    assets=ROOT/'assets'
    groups=field_bank((assets/'wing-frames.bin').read_bytes(),15)
    studio=(assets/'studio-views.bin').read_bytes()
    offsets=struct.unpack_from('>60I',studio)
    for race in range(3):
        state=run/f'r{race}-ace.mc0'; image=run/f'r{race}-ace.png'
        if not state.is_file() or not image.is_file(): raise ValueError(f'missing finale armory capture for race {race}')
        vram=vdp1(state)
        actual=vram[ELITE_BASE//2+race*16:ELITE_BASE//2+(race+1)*16]
        if actual.size != 16: raise ValueError('elite CLUT is truncated')
        idx=race*5
        clut,_=groups[idx]
        hero=cel_codec.decode(studio[offsets[idx*4]:offsets[idx*4+1]],FRAME_BYTES)
        elite_score,crop=require_match(image,hero,actual)
        _,_,stock_score=score(crop,unpack4(hero),clut)
        if stock_score>=.75: raise ValueError(f'{image}: indistinguishable from unlicensed stock')
        sheet.paste(Image.open(image).convert('RGB').crop((5,8,325,232)),(race*320,0))
        ram=flight_probe.ram_words(state)
        game=flight_probe.region(ram,symbols['game'],3232)
        race_live=struct.unpack_from('>i',game)[0]
        credits,income=struct.unpack_from('>i4xi',game,8)
        mission,_,_,kits=struct.unpack_from('>4i',game,40)
        if (race_live!=race or mission!=0 or not kits&32 or income!=1 or credits!=(12,8,14)[race]):
            raise ValueError(f'{state}: incorrect campaign provisioning')
        out.append({'race':race,'match':{'kits':kits,'starting_credits':credits,'income':income},
                    'elite_pixels':elite_score,'stock_match_fraction':round(stock_score,4),
                    'elite_clut_words':[int(x) for x in actual],
                    'stock_clut_words':[int(x) for x in clut],
                    'elite_palette_differs_from_stock':True})
    return out,sheet


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path); parser.add_argument('--map',type=Path,default=ROOT/'build/game.map')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(); run=args.run.resolve()
    try:
        flights=flight_logs(run)
        journal=pilot_journal(run/'sav')
        if journal['sorties'] != [3,3,3]: raise ValueError(f"pilot journal ranks are not complete: {journal['sorties']}")
        elites,sheet=armory(run,args.map.resolve())
        report={'flights':flights,'pilot_journal':journal,'final_armories':elites,
                'evidence':'ordinary campaign captures and persisted BUP pilot journal'}
        output=(args.output or run/'flight-proof.json').resolve()
        output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        sheet.save(run/'flight-proof.png')
        print(f'Wrote {output} and {run / "flight-proof.png"}')
    except (OSError,ValueError,KeyError,IndexError,struct.error) as exc:
        raise SystemExit(f'flight proof failed: {exc}')

if __name__=='__main__': main()
