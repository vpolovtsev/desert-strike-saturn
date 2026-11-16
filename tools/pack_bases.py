"""Crop three faction rows of sentry, battery and HQ art into 56x48 native sprites."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
atlas=Image.open(sys.argv[1]).convert("RGBA")
output=bytearray()
for row in range(3):
    for col in range(3):
        im=atlas.crop((col*atlas.width//3,row*atlas.height//3,(col+1)*atlas.width//3,(row+1)*atlas.height//3))
        im=im.crop(im.getchannel("A").point(lambda a:255 if a>62 else 0).getbbox())
        im.thumbnail([(26,25),(33,33),(53,45)][col],Image.Resampling.LANCZOS)
        canvas=Image.new("RGBA",(56,48));canvas.paste(im,((56-im.width)//2,47-im.height))
        p=np.asarray(canvas).astype(np.uint16)
        words=0x8000|(p[:,:,0]>>3)|((p[:,:,1]>>3)<<5)|((p[:,:,2]>>3)<<10)
        words[p[:,:,3]<80]=0;output.extend(words.astype(">u2").tobytes())
Path(sys.argv[2]).write_bytes(output)
