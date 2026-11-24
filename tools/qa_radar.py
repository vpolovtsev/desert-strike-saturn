#!/usr/bin/env python3
"""Measure radar HUD stores in a native dense-match simulation (not hardware FPS)."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "qa"


def radar_source() -> str:
    source = (ROOT / "console.c").read_text(encoding="utf-8")
    start = source.index("void radar(void) {")
    brace = source.index("{", start)
    depth = 0
    for end in range(brace, len(source)):
        if source[end] == "{":
            depth += 1
        elif source[end] == "}":
            depth -= 1
            if depth == 0:
                break
    function = source[start:end + 1]
    pattern = r"hud\[\(170\+y\)\*512\+247\+x\]\s*=\s*(.*?);"
    function, count = re.subn(pattern, r"radar_write(x, y, \1);", function, count=1, flags=re.S)
    if count != 1:
        raise ValueError("could not identify sole radar HUD word assignment")
    return function


def harness() -> str:
    return r'''#include <stdio.h>
#include <stdlib.h>
#include "battle.h"
typedef unsigned short Uint16;
typedef unsigned int Uint32;
#define RGB(r,g,b) ((Uint16)(0x8000 | (r) | ((g)<<5) | ((b)<<10)))
extern Match game;
int camera;
static int radarFresh=1;
static Uint16 screen[29][66];
static unsigned long stores;
static void radar_write(int x, int y, Uint16 color) { screen[y][x]=color; ++stores; }
''' + radar_source() + r'''
static Uint16 oracle[29][66];
static void reference(void) {
    for (int y=0;y<29;y++) for (int x=0;x<66;x++) {
        int color;
        int a=0,b=0;
        if (y>=12 && y<17) {
            a=x>=1 && x<=3;
            b=x>=62 && x<=64;
        }
        for (int s=0;s<2;s++) for (int i=0;i<game.count[s];i++) {
            Vehicle *v=&game.field[s][i]; if (v->hp<=0) continue;
            int px=v->position.u*64/LENGTH, py=v->position.v*27/WIDTH;
            if(px<0)px=0; else if(px>64)px=64; if(py<0)py=0; else if(py>27)py=27;
            if ((x==px || x==px+1) && (y==py || y==py+1)) {
                if(s) b=1; else a=1;
            }
        }
        int left=(camera-82)*66/LENGTH, right=(camera+82)*66/LENGTH;
        if (left<0) left=0; if (right>=66) right=65;
        int view=(x==left || x==right) ? 1 : x>left && x<right ? 2 : 0;
        color=b ? RGB(31,9,6) : a ? RGB(9,29,21) :
              view==1 ? RGB(18,23,19) : view==2 && (y==0 || y==28) ? RGB(18,23,19) :
              ((x%8==0 || y%7==0)?RGB(4,10,10):RGB(2,7,7));
        oracle[y][x]=(Uint16)color;
    }
}
static void compare(void) { reference(); for(int y=0;y<29;y++)for(int x=0;x<66;x++)if(screen[y][x]!=oracle[y][x]){fprintf(stderr,"radar mismatch %d,%d got %u expected %u\n",x,y,screen[y][x],oracle[y][x]);exit(2);} }
int main(void) {
    newMatch(2,2);
    game.wave=12; game.credits[0]=game.credits[1]=100;
    for(int s=0;s<2;s++) for(int n=0;n<20;n++) {
        int c=n%4,r=n/4;
        if(!occupied(s,c,r)) recruit(s,c,r,0,(c+r)&1);
    }
    if(game.slots[0]!=20 || game.slots[1]!=20 || game.count[0]!=40 || game.count[1]!=40) return 4;
    game.fighting=1; camera=300;
    radar(); compare(); unsigned long fresh=stores, total=0, min=~0UL, max=0;
    for(int frame=0;frame<420;frame++) {
        if(frame) battle();
        camera=300 + (frame%120<60 ? frame%60 : 59-frame%60)*2;
        unsigned long before=stores; radar(); compare(); unsigned long writes=stores-before;
        if(writes<min)min=writes; if(writes>max)max=writes; total+=writes;
        if(frame==0 && writes!=0) { fprintf(stderr,"identical frame wrote %lu words\n",writes);return 5; }
        if(frame==1) { before=stores; radar(); compare(); if(stores!=before)return 6; }
    }
    printf("{\"frames\":420,\"radar_pixels\":1914,\"fresh_writes\":%lu,\"total_writes\":%lu,\"min_writes\":%lu,\"max_writes\":%lu,\"average_writes\":%.3f,\"naive_full_redraw_lower_bound\":%lu,\"note\":\"native host store counts; not hardware FPS\"}\n",fresh,total,min,max,(double)total/420,420UL*1914UL);
    return 0;
}
'''


def vcvars() -> Path | None:
    found = shutil.which("cl.exe")
    if found:
        return None
    candidates = [Path(os.environ.get("VSINSTALLDIR", "")) / "VC/Auxiliary/Build/vcvars64.bat"]
    for root in (Path(os.environ.get("ProgramFiles", r"C:\Program Files")), Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))):
        candidates.extend(root.glob("Microsoft Visual Studio/*/*/VC/Auxiliary/Build/vcvars64.bat"))
    return next((p for p in candidates if p.is_file()), None)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    source = OUT / "qa_radar.c"
    exe = OUT / "qa_radar.exe"
    source.write_text(harness(), encoding="utf-8")
    setup = vcvars()
    command = OUT / "measure_radar.cmd"
    command.write_text('@echo off\n' + (f'call "{setup}" >nul || exit /b 1\n' if setup else '')
                       + f'cl /nologo /O2 /std:c11 /I"{ROOT}" "{source}" "{ROOT/"battle.c"}" /Fe:"{exe}" || exit /b 1\n'
                       + '"%~dp0qa_radar.exe" > "%~dp0radar-writes.json"\n',encoding="utf-8")
    subprocess.run(["cmd.exe","/d","/c",str(command)],cwd=OUT,check=True)
    report=json.loads((OUT/"radar-writes.json").read_text())
    print(json.dumps(report,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
