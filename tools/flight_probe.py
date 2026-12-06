#!/usr/bin/env python3
"""Read a Mednafen expedition. Use the linker map from the same disc."""
import argparse
import gzip
import json
import re
import struct
from pathlib import Path


def load_symbols(link_map):
    text = Path(link_map).with_suffix(".map").read_text()
    return {name: int(addr, 16) for addr, name in re.findall(
        r"^\s*(0x[0-9a-fA-F]+)\s+(game|tac|logbook|tacGates)\s*$", text, re.M)}


def ram_words(state):
    raw = gzip.decompress(Path(state).read_bytes())
    marker = b"\x08WorkRAMH" + struct.pack("<I", 1 << 20)
    begin = raw.index(marker) + len(marker)
    return memoryview(raw)[begin:begin+(1<<20)]


def region(ram, address, size):
    pos = address - 0x06000000
    if pos < 0 or pos + size > len(ram):
        raise ValueError("symbol outside WorkRAMH")
    src = bytes(ram[pos:pos+size])
    out = bytearray(size)
    out[::2], out[1::2] = src[1::2], src[::2]
    return out


def probe(state, symbols):
    ram = ram_words(state)
    g = region(ram, symbols["game"], 3232)
    lead, stage, charge, pulse, u, v, chapter = struct.unpack(">7i", region(ram, symbols["tac"], 28))
    race = struct.unpack_from(">i",g)[0]
    mission, locale, _, _, result, tick = struct.unpack_from(">5iI", g, 40)
    if mission != -2 or (race not in range(3) or lead not in range(3)
                          or stage not in range(3) or chapter not in range(3)):
        raise ValueError("state is not an expedition on this build")
    # offsetof(Match,field)=264, sizeof(Vehicle)=36, offsetof(Vehicle,hp)=20.
    def vehicle(side, index):
        p = 264 + 36*(40*side+index)
        x, y = struct.unpack_from(">ii", g, p)
        return x, y, struct.unpack_from(">h", g, p+20)[0]
    wing = [vehicle(0,i) for i in range(3)]
    x,y,_ = wing[lead]
    # Two 8-byte TacGate records: SH ABI tail padding follows the split flag.
    gates=region(ram,symbols['tacGates']+(race*3+chapter)*16,16)
    crossings=[struct.unpack_from('>hhBBB',gates,k) for k in (0,8)]
    nearest = min(((a-x)**2+(b-y)**2 for a,b,h in (vehicle(1,i) for i in range(6)) if h>0), default=1<<30)
    if not (0<=x<1080 and 0<=y<80 and 0<=charge<=100):
        raise ValueError("flight coordinates/progress are outside the game contract")
    return dict(tac_stage=stage,lead=lead,pulse=pulse,charge=charge,chapter=chapter,site=dict(u=u,v=v),
                result=result,tick=tick,ship=dict(u=x,v=y),hp=[p[2] for p in wing],race=race,
                locale=locale,nearby=nearest<=55**2,at_site=(u-x)**2+(v-y)**2<=24**2,
                at_gate=any(a-38<=x<=b+38 for a,b,lo,hi,split in crossings))


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("state",type=Path); ap.add_argument("link_map",type=Path)
    args=ap.parse_args()
    print(json.dumps(probe(args.state,load_symbols(args.link_map))))
