"""Pack build/field-bank.lz for one-time installation into VDP1 texture RAM."""
from pathlib import Path
from cel_codec import encode, decode

ROOT=Path(__file__).resolve().parents[1]
# Same installation order as paintUnits; every record fits shared celScratch.
SHEETS=(('biome-props.bin',6,1376),('landmarks.bin',3,3616))

def main():
    packed=bytearray()
    for name,count,size in SHEETS:
        raw=(ROOT/'assets'/name).read_bytes()
        if len(raw)!=count*size: raise ValueError(f'{name}: wrong sheet dimensions')
        for offset in range(0,len(raw),size):
            record=raw[offset:offset+size]
            stream=encode(record)
            if decode(stream,size)!=record: raise ValueError(f'{name}: lossy field texture at {offset}')
            packed.extend(len(stream).to_bytes(2,'big'));packed.extend(stream)
    (ROOT/'build/field-bank.lz').write_bytes(packed)
    print(f'{len(packed)} bytes for {sum(n for _,n,_ in SHEETS)} lossless field sheets')

if __name__=='__main__': main()
