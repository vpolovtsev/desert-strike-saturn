"""VDP2 orbital studies: Court's ring shepherd and the Choir's illuminated nursery.
Only the visible bands are stored. All planet lighting and occlusion are baked;
the spacecraft, launch docks and lighting cues remain real VDP1 geometry.
"""
import struct
from pathlib import Path
import numpy as np
from PIL import Image
from orbital_art import fbm, tint
from cel_codec import encode, decode

ROOT=Path(__file__).resolve().parents[1]
y,x=np.mgrid[16:192,:320]

def court():
    # Gilt ice rings, running behind the pole and in front of the equator.
    xx=x-225; yy=y-79; r=np.hypot(xx,yy)/36; z=np.sqrt(np.maximum(0,1-r*r))
    sky=tint((5,5,20),1)+tint((42,32,77),np.exp(-((y+.18*x-115)/38)**2)*(.25+fbm(x/57+9,y/38)))
    lat=yy/36; lon=np.arctan2(xx/36,z+.001)
    bands=.51+.17*np.sin(lat*29+np.sin(lon*6)*.52)+.13*np.sin(lat*12+lon)+.19*fbm(x/7,y/2)
    li=np.clip(-.54*xx/36-.58*lat+.48*z,0,1)
    cloud=tint((36,24,59),1)+tint((180,117,79),(.33+bands*.73)*li)+tint((72,77,95),li*li)
    dx=xx*.963-yy*.27; dy=xx*.27+yy*.963; radius=np.hypot(dx,dy*4.2)
    ring=(radius>46)&(radius<82); lanes=.55+.24*np.sin(radius*1.75)+.13*np.sin(radius*4.1)
    ice=tint((226,188,132),lanes*(.54+.38*np.clip(-dy/14,0,1)));ring &= ~((radius>62)&(radius<66))
    a=np.where(ring[...,None],ice,sky);a=np.where((r<=1)[...,None],cloud,a)
    return np.where((ring&(dy>0))[...,None],ice,a)

def choir():
    # Back-lit dust cavity: filaments bend around the star instead of crossing its face.
    u=(x-228)/100;v=(y-68)/52; noise=fbm(x/29+41,y/25+62)
    rr=np.hypot(u,v); fil=np.exp(-((rr+.34*(noise-.5)-.82)/.15)**2)
    path=np.exp(-((y-.20*x-15-12*np.sin(x/40))/20)**2)
    a=tint((9,6,17),1)+tint((88,24,72),fil*(.25+noise))+tint((40,71,73),path*noise**2*1.6)
    for cx,cy,r in ((246,63,23),(199,87,10)):
        dx=(x-cx)/r;dy=(y-cy)/r;rad=np.hypot(dx,dy);z=np.sqrt(np.maximum(0,1-rad*rad))
        key=np.clip(.80*dx-.46*dy-.12*z,0,1)
        body=tint((20,11,24),1)+tint((156,94,55),key*(.65+.46*noise))+tint((67,53,47),key**3)
        a+=tint((157,58,77),np.exp(-abs(rad-1)*16)*.48)
        a=np.where((rad<=1)[...,None],body,a)
    return a

def main():
    # 2 palettes and 4 compressed 160x44 half-resolution fields. The native
    # star catalog is drawn separately, so small hard lights stay one pixel.
    atlas=bytearray(64+4*4)
    ramps=(('080818','100d25','201a36','332641','563953','76516b','956c83','b28199',
            'cf9bb3','efb4c8','302a27','503f2c','715b3d','967b52','bf9e6e','e7ca99'),
           ('090911','160e1b','241325','36182d','4d1d3d','6b2b50','913f60','ae5968',
            '20202d','293138','344545','485955','573b3d','765449','a17759','ce9b72'))
    for race,fn in enumerate((court,choir)):
        pixels=np.uint8(np.clip(fn(),0,255))
        rgb=np.asarray(Image.fromarray(pixels).resize((160,88),Image.Resampling.LANCZOS),dtype=np.float32)
        colors=np.asarray([tuple(bytes.fromhex(s)) for s in ramps[race]],dtype=np.uint16)
        indices=((rgb[:,:,None]-colors)**2).sum(axis=3).argmin(axis=2).astype(np.uint8)
        im=Image.fromarray(indices).convert('P');im.putpalette(colors.astype(np.uint8).tobytes())
        for i,(r,g,b) in enumerate(colors>>3):struct.pack_into('>H',atlas,race*32+i*2,int(32768|r|(g<<5)|(b<<10)))
        inds=np.asarray(im);raw=(inds[:,::2]<<4)|inds[:,1::2]
        for j in range(2):
            stream=raw[j*44:(j+1)*44].tobytes(); code=encode(stream)
            assert decode(code,3520)==stream
            struct.pack_into('>I',atlas,64+(race*2+j)*4,len(atlas));atlas.extend(code)
        im.save(ROOT/'build/qa'/('votive-orbit.png' if race==0 else 'brood-orbit.png'))
    (ROOT/'assets/fleet-orbits.bin').write_bytes(atlas)
    print(f'fleet-orbits.bin: {len(atlas)} bytes')

if __name__=='__main__':main()
