"""Decode shipped field records and native Saturn screenshots for optical QA."""
from struct import unpack_from
import numpy as np
from PIL import Image
from cel_codec import decode

def records(path,sizes):
    blob=path.read_bytes();pos=0;out=[]
    for size in sizes:
        n,=unpack_from('>H',blob,pos);pos+=2
        out.append(decode(blob[pos:pos+n],size));pos+=n
    if pos!=len(blob):raise ValueError(f'{path}: trailing packed data')
    return out

def image(run,label):
    im=Image.open(run/(label+'.png')).convert('RGB')
    if im.size!=(330,240):raise ValueError(f'{label}: expected native Mednafen snapshot, got {im.size}')
    return im.crop((5,8,325,232))

def sprites(record,w,h,palettes,owner=0):
    clut=np.frombuffer(record,dtype='>u2',count=16,offset=32*owner)
    pixels=np.frombuffer(record[32*palettes:],np.uint8).reshape(-1,h,w//2)
    return clut[np.stack((pixels>>4,pixels&15),axis=-1).reshape(-1,h,w)]

