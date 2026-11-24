"""Repack the title from its checked-in source illustration (Pillow).

Optional regeneration: run with --generate in the provisioned Saturn media venv.
The model snapshot is loaded locally; nothing is downloaded or installed.
"""
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/signal-title-source.png"
CANDIDATES = ROOT / "build/candidates"
# Tongyi-MAI/Z-Image-Turbo (Apache-2.0); generated locally with no reference art.
REVISION = "f332072aa78be7aecdf3ee76d5c247082da564a6"
PROMPT = ("Painted science-fiction cover, monolithic ivory and black twin-engine survey spacecraft sweeping across a "
          "sunlit copper canyon planet from bottom left toward upper right. Three-quarter closeup on layered, intricate "
          "angular armor plates, cockpit windows, orange hazard stripes, teal exhaust nozzles. Behind it: towering "
          "rust-red mesas falling away into blue mist, small orbital relay spires and a pale ringed moon. Cinematic "
          "1990s Japanese arcade game key art, gouache illustration, rich cobalt shadows against an amber sunset, "
          "heroic sense of scale, crisp detail. Sky in upper quarter for title. Landscape 10:7. No text, no lettering, "
          "no watermark.")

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
        latents = pipe(prompt_embeds=prompt, generator=torch.Generator(device="cuda").manual_seed(734281),
                       num_inference_steps=9, guidance_scale=0., width=800, height=560,
                       output_type="latent").images.cpu()
        processor = pipe.image_processor
        del pipe, prompt
        gc.collect()
        torch.cuda.empty_cache()
        vae = AutoencoderKL.from_pretrained(str(snapshot/"vae"), local_files_only=True)
        pixels = vae.decode(latents / vae.config.scaling_factor + vae.config.shift_factor).sample
        processor.postprocess(pixels, output_type="pil")[0].save(SOURCE)

def wordmark(im):
    # Replace stray generated lettering using the unmarked edges of the
    # painted sky; preserve the natural horizon below the title plate.
    sky = im.crop((0,0,32,130)).resize((800,130),Image.Resampling.BICUBIC)
    im.paste(sky,(0,0))
    # Rasterize the licensed system font; no font data is redistributed.
    font = ImageFont.truetype("impact.ttf", 112)
    mask = Image.new("L", (920, 148))
    ImageDraw.Draw(mask).text((16, -2), "DESERT STRIKE", 255, font=font)
    mask = mask.crop(mask.getbbox()).resize((690, 86), Image.Resampling.LANCZOS)
    slant = mask.transform((723, 86), Image.Transform.AFFINE, (1, .24, -21, 0, 1, 0),
                           resample=Image.Resampling.BICUBIC)
    x, y = 39, 19
    # Lower extrusion and fine chrome edge separate the mark from bright clouds.
    border = Image.new("L", im.size)
    border.paste(slant, (x, y))
    rim = border.filter(ImageFilter.MaxFilter(9))
    im.paste((9, 20, 31), (0, 6, im.width, im.height+6), rim)
    im.paste((24, 47, 54), mask=rim)
    im.paste((234, 220, 168), mask=border.filter(ImageFilter.MaxFilter(3)))
    bands = [(0,(255,253,215)),(.41,(250,216,132)),(.49,(182,123,55)),
             (.50,(111,53,31)),(.56,(204,107,41)),(1,(255,189,78))]
    gradient = Image.new("RGB", slant.size)
    pen = ImageDraw.Draw(gradient)
    for j in range(86):
        t = j/85
        k = next(i for i in range(1,len(bands)) if t <= bands[i][0])
        a,c = bands[k-1]; b,d = bands[k]
        ink = tuple(round(u+(v-u)*(t-a)/(b-a)) for u,v in zip(c,d))
        pen.line((0,j,722,j), fill=ink)
    im.paste(gradient,(x,y),slant)
    d=ImageDraw.Draw(im)
    d.polygon(((223,118),(579,118),(568,145),(212,145)), fill=(11,26,36))
    d.line((233,118,571,118), fill=(95,192,188), width=2)
    d.text((395,131),"T H E   S I G N A L   R U N",font=ImageFont.truetype("arialbd.ttf",20),
           fill=(246,233,193),anchor="mm")

if __name__ == "__main__":
    if "--generate" in sys.argv: generate()
    im = Image.open(SOURCE).convert("RGB").resize((800,560),Image.Resampling.LANCZOS)
    wordmark(im)
    CANDIDATES.mkdir(parents=True,exist_ok=True)
    output = CANDIDATES / "signal-title-final.png"
    im.save(output)
    subprocess.run([sys.executable,str(ROOT/"tools/pack_art.py"),str(output),str(ROOT/"assets/title.pic")],check=True)
