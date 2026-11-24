"""Check native planning-pan texture registration in terrain-survey Mednafen footage.

python tools/terrain_proof.py <capture directory>. Compare observed pixels after
integer translation; never derive a rendered frame from the art generator.
"""
from pathlib import Path
import json
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
THEATERS = ('mesa', 'vault', 'fen')


def native(frame):
    return cv2.resize(frame, (330, 240), interpolation=cv2.INTER_AREA)[8:232, 5:325]


def rgb555(im):
    pix = (im >> 3).astype(np.uint16)
    return pix[:,:,2] | (pix[:,:,1] << 5) | (pix[:,:,0] << 10)


def picture(run, theater, shot):
    return native(cv2.imread(str(run / f'{theater}-{shot}.png')))


def measure(run, race, theater, video, fps, duration, atlas):
    begin, end = (picture(run, theater, s) for s in ('home', 'mid'))
    yy, xx = np.mgrid[:224, :320]
    v = 40 + yy - 111 - (xx-160)/2
    field = (yy>34)&(yy<153)&(xx>18)&(xx<301)
    lane = field & (v>4) & (v<74)
    # Probe both shoulders well inside the projected shore silhouette.
    shore = field & (((v>-37)&(v<-12)) | ((v>88)&(v<177)))
    lut = np.zeros(32768, np.bool_)
    for group in range(race*3,race*3+3):
        colors = np.frombuffer(atlas[group*2720:group*2720+32], dtype='>u2')[1:]
        lut[colors & 32767] = True
    begin, end = rgb555(begin), rgb555(end)
    base = lane & lut[begin]
    dest = lane & lut[end]
    if min(base.sum(),dest.sum()) < 6000 or np.mean(begin[base] != end[base]) < .35:
        raise ValueError(f'{theater}: snapshots do not show two different positions on its road')
    movie = run/'display.mov'; stamp = movie.stat()
    # Snapshot mtime is from the emulator. Use it only to find the shot;
    # its start and end must then agree with the native captured road pixels.
    birth = getattr(stamp,'st_birthtime',stamp.st_ctime)
    estimate = ((run/f'{theater}-home.png').stat().st_mtime-birth)*duration/(stamp.st_mtime-birth)
    start = max(0, int((estimate-2.8)*fps)); video.set(cv2.CAP_PROP_POS_FRAMES, start)
    prev = None; best = []; frames = []; finished = False
    bank_count=bank_total=0
    for index in range(start,int((estimate+7)*fps)):
        ok, raw = video.read()
        if not ok: break
        frame = native(raw); cur = rgb555(frame)
        if prev is None:
            if (cur[base] == begin[base]).mean() < .992: continue
        else:
            if np.array_equal(cur[lane],prev[lane]): continue
            # Search for the world translation, not camera telemetry. Pair whole
            # colors; count every source terrain pixel even if the destination
            # turns into a crack, sky color or a different material.
            use = (lane & lut[prev])[32:155,16:304]
            source = prev[32:155,16:304]
            if use.sum()<6000: raise ValueError(f'{theater}: lost its playfield')
            candidates=[]
            for dx in range(-8,1):
                for dy in {dx//2,(dx+1)//2}:
                    target=cur[32+dy:155+dy,16+dx:304+dx]
                    matches=np.count_nonzero((target==source)&use)
                    candidates.append((matches,dx,dy))
            matches,dx,dy=max(candidates)
            if dx:
                bank=(shore & lut[prev])[32:155,16:304]
                target=cur[32+dy:155+dy,16+dx:304+dx]
                bank_count+=int(np.count_nonzero(bank & (source==target)))
                bank_total+=int(bank.sum())
                best.append((matches,int(use.sum()),index,dx,dy))
                frames.append(Image.fromarray(cv2.cvtColor(frame[27:164],cv2.COLOR_BGR2RGB)))
            if len(best)>10 and (cur[dest]==end[dest]).mean()>.992:
                finished=True;break
        prev=cur
    if not finished: raise ValueError(f'{theater}: could not follow home-to-mid shot ({len(best)} motions)')
    count,total=sum(q[0] for q in best),sum(q[1] for q in best)
    return {'native_matches':count,'compared':total,'matched_fraction':round(count/total,6),
            'worst_translation_match':round(min(q[0]/q[1] for q in best),6),
            'shore_matches':bank_count,'shore_compared':bank_total,
            'shore_fraction':round(bank_count/bank_total,6),
            'moving_presentations':len(best),'x_travel':-sum(q[3] for q in best),
            'movie_frames':[best[0][2],best[-1][2]]}, frames


def main():
    run=Path(sys.argv[1]).resolve(); out=ROOT/'build/qa'
    video=cv2.VideoCapture(str(run/'display.mov')); fps=video.get(cv2.CAP_PROP_FPS)
    if not fps: raise ValueError('Mednafen -VideoCapture required')
    duration=video.get(cv2.CAP_PROP_FRAME_COUNT)/fps
    atlas=(ROOT/'assets/ground.spr').read_bytes(); results={}; galleries=[]
    gallery=Image.new('RGB',(960,274))
    for j,name in enumerate(THEATERS):
        res,frames=measure(run,j,name,video,fps,duration,atlas); results[name]=res; galleries.append(frames)
        for i,shot in enumerate(('mid','live')):
            f=picture(run,name,shot)[27:164]
            gallery.paste(Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB)),(j*320,137*i))
    video.release(); gallery.save(out/'survey-terrain.png')
    report={'run':str(run),'recorded_fps':fps,'home_to_mid':results}
    print(json.dumps(report,indent=2)); (out/'survey-pans.json').write_text(json.dumps(report,indent=2))
    # A motion contact sheet: sampled actual game presentations, not a timing benchmark.
    strips=[]
    for n in range(max(map(len,galleries))):
        im=Image.new('RGB',(960,137))
        for j,seq in enumerate(galleries):im.paste(seq[min(n,len(seq)-1)],(j*320,0))
        strips.append(im)
    strips[0].save(out/'survey-pans.webp',save_all=True,append_images=strips[1:],duration=55,loop=0,quality=95,method=3)
    if any(r['matched_fraction']<.985 or r['worst_translation_match']<.96 or r['shore_fraction']<.985
           for r in results.values()):
        raise SystemExit('field geometry or texture moved relative to its world position')


if __name__=='__main__':
    main()
