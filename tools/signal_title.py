"""Totality: generate a local canyon matte (--generate), then paint and pack the title.

Only the optional matte generation uses a model. Lettering, eclipse and grading
are reproducible from the checked-in source without it.
"""
from pathlib import Path
import sys
import numpy as np
from plate_codec import pack
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/signal-title-source.png"
CANDIDATES = ROOT / "build/candidates"
# Tongyi-MAI/Z-Image-Turbo (Apache-2.0); generated locally with no reference art.
REVISION = "f332072aa78be7aecdf3ee76d5c247082da564a6"
PROMPT = ("Create an exquisitely painted widescreen 1996 science-fiction videogame opening matte, landscape 10:7. "
          "View from a shadowed clifftop across an immense desert canyon on a far planet at total solar eclipse. "
          "Sky fills the upper 55 percent: mostly dark empty deep petrol blue, warm copper haze at the horizon. "
          "NO sun, moon, disks, stars, text or logos. Lower half: imposing staggered angular sandstone buttresses and "
          "stepped basalt escarpments, windblown apricot sand in the far valley, a pale winding service road, long blue shadows. "
          "At far right, a very tall slim weathered futuristic radio array on a rocky outcrop with guy wires, "
          "stacked antenna dishes and tiny amber signal lights. Strong near/mid/far separation. Lower left foreground: "
          "inky irregular rock silhouettes. Restrained turquoise, indigo, pale gold and burnt sienna palette; bold light and "
          "shadow shapes, crisp artisanal highlights, illustrated gouache, oil pastel, evocative Japanese science fiction. "
          "Empty air above the valley for an approaching aircraft. No people, ships, lettering, borders, HUD, watermarks.")

def generate():
    import torch
    import gc
    from diffusers import AutoencoderKL, ZImagePipeline
    snapshot = Path("M:/SaturnDev/cache/huggingface/hub/models--Tongyi-MAI--Z-Image-Turbo/snapshots") / REVISION
    # Materialize only one set of weights at a time, including on the host.
    opts = dict(local_files_only=True, torch_dtype=torch.bfloat16)
    with torch.inference_mode():
        encoder = ZImagePipeline.from_pretrained(str(snapshot), transformer=None, vae=None, **opts)
        encoder.text_encoder.to("cuda")
        prompt, _ = encoder.encode_prompt(PROMPT, device="cuda", do_classifier_free_guidance=False)
        del encoder
        gc.collect()
        torch.cuda.empty_cache()
        pipe = ZImagePipeline.from_pretrained(str(snapshot), text_encoder=None, tokenizer=None, vae=None, **opts)
        pipe.transformer.to("cuda")
        latents = pipe(prompt_embeds=prompt, generator=torch.Generator(device="cuda").manual_seed(618042),
                       num_inference_steps=9, guidance_scale=0., width=800, height=560,
                       output_type="latent").images.cpu()
        processor = pipe.image_processor
        del pipe, prompt
        gc.collect()
        torch.cuda.empty_cache()
        vae = AutoencoderKL.from_pretrained(str(snapshot/"vae"), local_files_only=True)
        pixels = vae.decode(latents / vae.config.scaling_factor + vae.config.shift_factor).sample
        processor.postprocess(pixels, output_type="pil")[0].save(SOURCE)

# The bespoke display face uses chamfered outlines and open counters. All
# points are in a 16x20 design cell; a common shear leans both words forward.
GLYPH={
 'D': ([(0,0),(12,0),(16,4),(16,15),(11,20),(0,20)], [[(5,4),(10,4),(11,6),(11,14),(9,16),(5,16)]]),
 'E': ([(0,0),(16,0),(16,4),(5,4),(5,8),(14,8),(14,12),(5,12),(5,16),(16,16),(16,20),(0,20)],[]),
 'S': ([(4,0),(16,0),(16,4),(6,4),(5,5),(5,7),(13,8),(16,11),(16,16),(12,20),(0,20),(0,16),(10,16),(11,15),(11,13),(3,12),(0,9),(0,4)],[]),
 'R': ([(0,0),(12,0),(16,4),(16,9),(12,13),(16,20),(10,20),(6,13),(5,13),(5,20),(0,20)], [[(5,4),(10,4),(11,5),(11,8),(10,9),(5,9)]]),
 'T': ([(0,0),(17,0),(16,5),(11,5),(11,20),(6,20),(6,5),(0,5)],[]),
 'I': ([(1,0),(8,0),(8,20),(1,20)],[]),
 'K': ([(0,0),(5,0),(5,8),(11,0),(17,0),(10,10),(16,20),(10,20),(6,13),(5,14),(5,20),(0,20)],[])
}

def lettering(im,word,x,y,gold):
    mask=Image.new('L',im.size);d=ImageDraw.Draw(mask);base=x
    for c in word:
        outer,holes=GLYPH[c]
        def pts(path):
            return [(round(4*(base+(a+(20-b)*.18)*1.36)),round(4*(y+b*1.22))) for a,b in path]
        d.polygon(pts(outer),fill=255)
        for h in holes:d.polygon(pts(h),fill=0)
        base+=1.36*(10 if c=='I' else 19)
    edge=mask.filter(ImageFilter.MaxFilter(9))
    im.paste((7,18,28),(4,8,im.width+4,im.height+8),edge)
    im.paste((94,55,32) if gold else (56,80,85),mask=edge)
    im.paste((255,235,165) if gold else (221,236,225),mask=mask)
    # One change of value across the lower bevel, not a striped gradient.
    shade=mask.copy();ImageDraw.Draw(shade).rectangle((0,0,im.width,int((y+17)*4)),fill=0)
    im.paste((231,149,67) if gold else (154,190,190),mask=shade)

def compose(source):
    w,h=1280,896
    matte=np.asarray(source.convert('RGB').resize((w,h),Image.Resampling.LANCZOS),dtype=float)
    y,x=np.mgrid[0:h,0:w]/4
    # Hold the dark sky behind the logotype; below it the painted escarpment
    # comes through progressively rather than ending at a hard matte line.
    t=np.clip(y/142,0,1)**1.65
    sky=np.stack((9+73*t,20+68*t,36+50*t),axis=-1)
    mix=np.clip((y-80)/24,0,1);mix=mix*mix*(3-2*mix)
    im0=sky*(1-mix[:,:,None])+matte*mix[:,:,None]
    dx,dy=x-236,y-66;rad=np.hypot(dx,dy);a=np.arctan2(dy,dx)
    width=4+1.8*np.cos(3*a+.6)+.8*np.sin(9*a)
    dist=np.maximum(0,rad-36)
    rays=(.65+.35*(.5+.5*np.cos(19*a+np.sin(5*a)*3))**3)
    for lum,colors in [(np.exp(-dist/16)*rays,(34,25,10)),(np.exp(-dist/width),(169,107,39)),(np.exp(-dist/1.0),(186,169,116))]:
        im0+=lum[:,:,None]*colors
    shade=np.clip((rad-33.0)/3,0,1)
    disk=np.stack((5+10*shade,10+10*shade,21+8*shade),axis=-1)
    im0=np.where((rad<35.5)[:,:,None],disk,im0)
    flare=np.exp(-((dx+25)**2/30+(dy+26)**2/9))
    im0+=flare[:,:,None]*(164,132,82)
    # Keep the actual antenna and guy wires in front of the replaced sky.
    # A per-scanline key follows the source's changing horizon color.
    sky_key=np.median(matte[:,60:580:10,:],axis=1)
    key=np.max(np.abs(matte-sky_key[:,None,:]),axis=-1)
    mast=np.clip((key-9)/31,0,1)*((x>253)&(x<309)&(y>40)&(y<105))
    im0=im0*(1-mast[:,:,None])+matte*mast[:,:,None]
    im=Image.fromarray(np.clip(im0,0,255).astype('uint8'))
    pen=ImageDraw.Draw(im); font=ImageFont.truetype('arialbd.ttf',27)
    pen.text((80,81),'T H E   S I G N A L   R U N',font=font,fill=(171,206,203),stroke_width=1,stroke_fill=(20,34,44))
    lettering(im,'DESERT',18,33,False);lettering(im,'STRIKE',20,61,True)
    pen=ImageDraw.Draw(im);pen.line((80,371,166,371),fill=(227,168,95),width=3)
    pen.text((183,355),'B L A C K   I R I S',font=font,fill=(244,204,153),stroke_width=2,stroke_fill=(20,34,40))
    return im.resize((320,224),Image.Resampling.LANCZOS)

def main():
    if '--generate' in sys.argv: generate()
    pic=compose(Image.open(SOURCE)).quantize(256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    palette=np.array(pic.getpalette(),np.uint16).reshape(256,3)//8
    words=(0x8000|palette[:,0]|palette[:,1]<<5|palette[:,2]<<10).astype('>u2').tobytes()
    raw=pic.tobytes();(ROOT/'assets/title.pic').write_bytes(words+raw)
    packed=pack(words,raw);(ROOT/'assets/title.lz').write_bytes(packed)
    CANDIDATES.mkdir(parents=True,exist_ok=True)
    pic.convert('RGB').save(CANDIDATES/'signal-title-final.png')
    print('Totality title:',len(packed),'bytes')

if __name__=='__main__':main()
