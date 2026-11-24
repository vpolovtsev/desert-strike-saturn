"""Compare a Mednafen Saturn state to tests/geometry.c --dump RACE SCENE FILE.

Checks geometry, texture source and dimensions, colors, draw mode and lighting;
order is deliberately ignored because SGL sorts the CPU list before submission.
"""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,json,struct,sys


def compare(state,reference):
    raw=gzip.decompress(state.read_bytes()); marker=b'\x04VRAM'+struct.pack('<I',0x80000)
    start=raw.index(marker,raw.index(b'VDP1\0'))+len(marker)
    table=struct.iter_unpack('<16H',raw[start:start+0x80000]);actual=Counter()
    for q in table:
        op=q[0]&15
        if q[0]&0x8000:break
        if op in (8,9,10):continue  # SGL system clip, user clip, local origin
        actual[(q[0]&0x0fff,*q[2:15])]+=1
    samples=defaultdict(Counter)
    for t,*params in struct.iter_unpack('<15H',reference.read_bytes()):samples[t][tuple(params)]+=1
    if not actual or not samples:raise ValueError('empty command stream')
    # Subtract from the closest native frame. Separate sky traffic may also
    # exist on VDP1; every requested cinematic primitive must be present.
    result=[]
    for tick,expected in samples.items():
        match=(actual&expected).total();result.append((match/expected.total(),match,tick,expected.total()))
    fraction,match,tick,total=max(result)
    return dict(state=str(state),reference=str(reference),tick=tick,matching=match,expected=total,
                actual=actual.total(),fraction=round(fraction,6))


if __name__=='__main__':
    report=compare(Path(sys.argv[1]),Path(sys.argv[2]));print(json.dumps(report));sys.exit(report['matching']!=report['expected'])
