"""Local audit, review, packing, and candidate-generation tools for Desert Strike Saturn."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import subprocess
import sys
import wave
from array import array
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ROOT / "build" / "candidates"
SIX_TRACKS = ["02-last-light", "03-copperline", "04-procession", "05-the-marrow", "06-standard-raised", "07-the-long-dark"]


def output_path(value: str | Path) -> Path:
    path = Path(value).resolve()
    assets = (ROOT / "assets").resolve()
    if path == assets or assets in path.parents:
        raise ValueError(f"refusing to write under approved assets: {path}")
    return path


def provenance(path: Path, details: dict) -> None:
    details["output"] = str(path)
    details["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    sidecar = output_path(path.with_suffix(path.suffix + ".json"))
    sidecar.write_text(json.dumps(details, indent=2) + "\n", encoding="utf-8")


def wav_report(path: Path) -> dict:
    with wave.open(str(path), "rb") as wav:
        channels, rate, width, frames = wav.getnchannels(), wav.getframerate(), wav.getsampwidth(), wav.getnframes()
        if wav.getcomptype() != "NONE":
            raise ValueError(f"unsupported compressed WAV: {path}")
        data = wav.readframes(frames)
    alignment = channels * width
    if alignment == 0 or len(data) % alignment or len(data) != frames * alignment:
        raise ValueError(f"invalid frame alignment: {path}")
    if width not in (1, 2, 3, 4):
        raise ValueError(f"unsupported PCM width ({width} bytes): {path}")
    if width == 3:
        values = (int.from_bytes(data[i:i+3], "little", signed=True) for i in range(0, len(data), 3))
    elif width == 1:
        values = (sample - 128 for sample in data)
    else:
        samples = array("h" if width == 2 else "i")
        samples.frombytes(data)
        if sys.byteorder != "little": samples.byteswap()
        values = iter(samples)
    peak = total = count = 0
    for sample in values:
        peak = max(peak, abs(sample)); total += sample * sample; count += 1
    scale = float(1 << (width * 8 - 1))
    return {"file": str(path), "channels": channels, "sample_rate": rate, "pcm_width_bytes": width,
            "frames": frames, "frame_alignment_bytes": alignment, "duration_seconds": frames / rate if rate else 0,
            "peak": peak / scale, "rms": math.sqrt(total / count) / scale if count else 0}


def audit() -> int:
    valid = True
    manifest = json.loads((ROOT / "saturn-dev.json").read_text(encoding="utf-8"))
    for name, size in manifest["assets"].items():
        path = ROOT / name
        found = path.exists() and path.stat().st_size == size
        print(f"{'OK' if found else 'INVALID'} packed {path}: {path.stat().st_size if path.exists() else 'missing'} bytes (expected {size})")
        valid &= found
    for name in manifest["tracks"]:
        path = ROOT / "assets" / "music" / f"{name}.wav"
        try:
            report = wav_report(path)
            correct = (report["channels"] == 2 and report["sample_rate"] == 44100
                       and report["pcm_width_bytes"] == 2 and report["frames"] > 0
                       and report["frames"] % 588 == 0)
            report["red_book_valid"] = correct
            print(json.dumps(report, sort_keys=True))
            valid &= correct
        except (OSError, EOFError, wave.Error, ValueError) as exc:
            valid = False; print(f"INVALID WAV {path}: {exc}")
    return 0 if valid else 1


def run_packer(script: str, args: list[str], destination: Path, trailing: list[str] | None = None) -> None:
    dst = output_path(destination)
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "tools" / script), *args, str(dst), *(trailing or [])], check=True)
    source = Path(args[0]).resolve()
    provenance(dst, {"operation": script, "source": str(source),
                     "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                     "script_sha256": hashlib.sha256((ROOT / "tools" / script).read_bytes()).hexdigest(),
                     "arguments": trailing or []})


def decode(path: Path, kind: str):
    from PIL import Image
    raw = path.read_bytes()
    if kind == "picture":
        if len(raw) != 512 + 320*224: raise ValueError(f"unexpected picture byte size: {path}")
        palette = raw[:512]
        colors=[]
        for i in range(0,512,2):
            w=int.from_bytes(palette[i:i+2],"big"); colors.extend((((w&31)*255//31),(((w>>5)&31)*255//31),(((w>>10)&31)*255//31)))
        im=Image.frombytes("P",(320,224),raw[512:]); im.putpalette(colors+[0]*(768-len(colors)))
        return im.convert("RGB")
    if kind == "rgb555":
        if len(raw)%2: raise ValueError(f"odd RGB555 asset size: {path}")
        if len(raw)==3*3*56*48*2: w,h=56,48
        elif len(raw)==6*32*64*2: w,h=32,64
        elif len(raw)%(48*40*2)==0: w,h=48,40
        else: raise ValueError(f"unexpected RGB555 size: {path}")
        result=[]
        for off in range(0,len(raw),w*h*2):
            words=struct.unpack(f">{w*h}H",raw[off:off+w*h*2]); pixels=[]
            for v in words:
                pixels.extend((((v&31)*255//31),(((v>>5)&31)*255//31),(((v>>10)&31)*255//31),255 if v&0x8000 else 0))
            result.append(Image.frombytes("RGBA",(w,h),bytes(pixels)))
        return result
    raise ValueError(kind)


def preview(paths: list[Path], out: Path) -> None:
    from PIL import Image, ImageDraw
    out = output_path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in paths:
        decoded = decode(path, "picture" if path.suffix.lower() == ".pic" else "rgb555")
        images = decoded if isinstance(decoded, list) else [decoded]
        tile_width = max(160, max(im.width for im in images))
        tile_height = max(im.height for im in images) + 24
        columns = min(4, len(images))
        group = Image.new("RGB", (tile_width * columns,
                                 tile_height * math.ceil(len(images) / columns)), (32, 32, 32))
        draw = ImageDraw.Draw(group)
        for index, im in enumerate(images):
            x, y = (index % columns) * tile_width, (index // columns) * tile_height
            draw.text((x + 4, y + 5), f"{path.name} {index}", fill="white")
            group.paste(im.convert("RGB"), (x, y + 24), im.getchannel("A") if im.mode == "RGBA" else None)
        rows.append(group)
    sheet = Image.new("RGB", (max(row.width for row in rows), sum(row.height for row in rows)), (24, 24, 24))
    y = 0
    for row in rows:
        sheet.paste(row, (0, y))
        y += row.height
    sheet.save(out)
    print(out)


def image(args) -> None:
    out = output_path(args.output)
    if args.width <= 0 or args.height <= 0 or args.width % 16 or args.height % 16:
        raise ValueError("image width and height must be positive multiples of 16")
    import os
    os.environ["HF_HOME"] = str(Path("M:/SaturnDev/cache/huggingface"))
    import torch
    from diffusers import ZImagePipeline
    from huggingface_hub import model_info
    revision = model_info("Tongyi-MAI/Z-Image-Turbo", revision=args.revision).sha
    # Ollama is optional, but if it responds we must release its resident GPU models before loading diffusion.
    import urllib.error
    import urllib.request
    try:
        req=urllib.request.Request("http://127.0.0.1:11434/api/ps")
        with urllib.request.urlopen(req,timeout=3) as response: models=json.loads(response.read()).get("models",[])
    except urllib.error.URLError as exc:
        if not isinstance(exc.reason, ConnectionRefusedError) and getattr(exc.reason, "winerror", None) != 10061:
            raise RuntimeError(f"could not inspect Ollama resident models: {exc}") from exc
        models=[]
    for model in models:
        body=json.dumps({"model":model["name"],"keep_alive":0}).encode()
        req=urllib.request.Request("http://127.0.0.1:11434/api/generate",data=body,headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=30) as response: response.read()
    if not torch.cuda.is_available(): raise RuntimeError("CUDA is required for Z-Image-Turbo")
    pipe=ZImagePipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo",revision=revision,torch_dtype=torch.bfloat16)
    if args.cpu_offload: pipe.enable_model_cpu_offload()
    else: pipe.to("cuda")
    generator=torch.Generator(device="cuda").manual_seed(args.seed)
    result=pipe(prompt=args.prompt,num_inference_steps=9,guidance_scale=0.0,generator=generator,width=args.width,height=args.height).images[0]
    out.parent.mkdir(parents=True,exist_ok=True)
    result.save(out)
    provenance(out, {"prompt":args.prompt,"model":"Tongyi-MAI/Z-Image-Turbo","revision":revision,"seed":args.seed,
                    "parameters":{"steps":9,"guidance_scale":0.0,"dtype":"bfloat16","cpu_offload":args.cpu_offload,"width":args.width,"height":args.height},
                    "torch_version": torch.__version__})
    del pipe


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("audit")
    p=sub.add_parser("image"); p.add_argument("prompt"); p.add_argument("-o","--output",type=Path,default=CANDIDATES/"image.png"); p.add_argument("--seed",type=int,default=1); p.add_argument("--revision",default="main"); p.add_argument("--width",type=int,default=512); p.add_argument("--height",type=int,default=512); p.add_argument("--cpu-offload",action="store_true")
    p=sub.add_parser("background"); p.add_argument("source",type=Path); p.add_argument("-o","--output",type=Path,default=CANDIDATES/"background.pic")
    p=sub.add_parser("units"); p.add_argument("source",type=Path); p.add_argument("faction",type=int,choices=range(3)); p.add_argument("-o","--output",type=Path,default=CANDIDATES/"units.spr")
    p=sub.add_parser("bases"); p.add_argument("source",type=Path); p.add_argument("-o","--output",type=Path,default=CANDIDATES/"bases.spr")
    p=sub.add_parser("preview"); p.add_argument("assets",nargs="+",type=Path); p.add_argument("-o","--output",type=Path,default=CANDIDATES/"contact-sheet.png")
    p=sub.add_parser("audio"); p.add_argument("--track",choices=SIX_TRACKS,required=True); p.add_argument("--output-dir",type=Path,default=CANDIDATES/"audio")
    args=parser.parse_args()
    try:
        if args.command=="audit": return audit()
        if args.command=="image": image(args)
        elif args.command=="background": run_packer("pack_art.py",[str(args.source)],args.output)
        elif args.command=="units": run_packer("pack_units.py",[str(args.source)],args.output,[str(args.faction)])
        elif args.command=="bases": run_packer("pack_bases.py",[str(args.source)],args.output)
        elif args.command=="preview": preview(args.assets,args.output)
        elif args.command=="audio":
            dst=output_path(args.output_dir); dst.mkdir(parents=True,exist_ok=True)
            subprocess.run([sys.executable,str(ROOT/"tools"/"score.py"),"--track",args.track,"--output-dir",str(dst)],check=True)
            track = dst / (args.track + ".wav")
            provenance(track, {"operation": "score.py", "track": args.track,
                               "script_sha256": hashlib.sha256((ROOT / "tools" / "score.py").read_bytes()).hexdigest(),
                               "soundfont_sha256": hashlib.sha256((ROOT.parents[1] / "Audio Tools" / "GeneralUser.sf2").read_bytes()).hexdigest(),
                               "audio": wav_report(track)})
        return 0
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as exc:
        print(f"media: {exc}",file=sys.stderr); return 1

if __name__=="__main__": raise SystemExit(main())
