"""Re-orchestrate the six Red Book tracks. Normal game builds use the finished WAV files."""
from pathlib import Path
import subprocess
import sys
import wave

import argparse

repo = Path(__file__).resolve().parents[1]
studio = repo.parents[1] / "Audio Tools"

render = repo / "build" / "score"
default_out = repo / "build" / "candidates" / "audio"
sf2 = studio / "GeneralUser.sf2"
# name, tempo, bars, key, scale, lead, rhythm, pad, bass
songs = [
    ("02-last-light",124,16,50,"minor",61,30,49,34),
    ("03-copperline",134,16,52,"major",27,105,48,33),
    ("04-procession",110,16,51,"minor",11,46,52,38),
    ("05-the-marrow",148,16,48,"phrygian",87,13,92,39),
    ("06-standard-raised",128,4,55,"major",56,60,48,33),
    ("07-the-long-dark",76,3,50,"minor",42,0,49,43),
]
phrases = [
    [(0,0,.7),(1,4,.45),(1.5,6,.45),(2,7,1.2),(3.5,4,.45)],
    [(0,4,.4),(.55,5,.35),(1,7,.8),(2,6,.35),(2.55,4,.35),(3,2,.7)],
    [(.5,7,.8),(1.5,9,.45),(2,8,.9),(3,4,.85)],
    [(0,0,.23),(.75,1,.22),(1.5,4,.4),(2.5,3,.25),(3,1,.45)],
    [(0,0,.42),(.5,2,.42),(1,4,.8),(2,7,1.8)],
    [(0,7,1.35),(1.5,6,.8),(2.5,3,1.4)],
]
progressions = [[0,0,5,3,0,2,5,4],[0,3,0,4,5,3,4,0],[0,5,2,4,3,5,1,4],
                [0,1,0,3,5,1,4,0],[0,3,4,0],[0,5,0]]
scales={"major":[0,2,4,5,7,9,11],"minor":[0,2,3,5,7,8,10],"phrygian":[0,1,3,5,7,8,10]}

def compose(index, song, out):
    name,bpm,bars,key,mode,*programs=song
    destination = (out / (name + ".wav")).resolve()
    approved = (repo / "assets").resolve()
    if destination == approved or approved in destination.parents:
        raise ValueError(f"refusing to overwrite approved audio: {destination}")
    import numpy as np
    sys.path.insert(0, str(studio / "python"))
    import mido
    render.mkdir(parents=True, exist_ok=True)
    synth = next((studio / "FluidSynth").rglob("fluidsynth.exe"))
    midi=mido.MidiFile(ticks_per_beat=480)
    track=mido.MidiTrack(); midi.tracks.append(track)
    track.append(mido.MetaMessage("set_tempo",tempo=mido.bpm2tempo(bpm)))
    events=[]
    def put(t, msg):
        events.append((round(t*480),msg))
    def note(ch,t,length,pitch,velocity):
        put(t,mido.Message("note_on",channel=ch,note=pitch,velocity=velocity))
        put(t+length,mido.Message("note_off",channel=ch,note=pitch))
    for ch,(program,pan,volume) in enumerate(zip(programs,[57,92,43,64],[100,82,66,102])):
        put(0,mido.Message("program_change",channel=ch,program=program))
        for cc,value in [(10,pan),(7,volume),(91,34 if ch!=3 else 9)]:
            put(0,mido.Message("control_change",channel=ch,control=cc,value=value))
    def pitch(degree):
        octaves,step=divmod(degree,7)
        return key+octaves*12+scales[mode][step]
    for bar in range(bars):
        pos=4*bar; root=progressions[index][bar%len(progressions[index])]
        for degree in [0,2,4]:
            note(2,pos,3.82,pitch(root+degree),58+(bar%4)*2)
        if index==5:
            note(3,pos,3.5,pitch(root-7),74)
        else:
            rhythm=([0,.75,1.5,2,2.75,3.5] if index==3 else
                    [0,1.5,2,3.5] if index!=1 else [0,1,2,3])
            for j,t in enumerate(rhythm):
                degree=root-7+(4 if j%4==2 else 0)
                note(3,pos+t,.42 if index!=2 else .72,pitch(degree),96 if j%2==0 else 79)
        for j,t in enumerate(([0,1,2,3] if index==5 else [0,.5,1,1.5,2,2.5,3,3.5])):
            if index==0 and j%2==0: continue
            off=.07 if index==1 and j%2 else 0
            degree=root+[0,4,2,7,4,2,4,9][j]
            note(1,pos+t+off,.24 if index in (0,1,3) else .45,pitch(degree),67+((j+bar)%3)*6)
        phrase=phrases[index]
        for t,degree,length in phrase:
            if bar%4==1 and t==0: continue
            shift=(2 if bar%4==2 else -2 if bar%4==3 else 0)
            lead=pitch(7+root+degree+shift)
            if bar==bars-1 and index>=4:
                if t>0: continue
                lead=pitch(14 if index==4 else 0);length=3.6
            note(0,pos+t,length,lead,91+(bar%3)*4)
        if index!=5:
            kicks=([0,.75,2,2.75] if index==3 else [0,2,3.5] if index==0 else [0,2])
            for t in kicks: note(9,pos+t,.09,36,105)
            for t in [1,3]: note(9,pos+t,.10,38 if index!=2 else 37,100)
            for j in range(8):
                t=j/2+(.06 if index==1 and j%2 else 0)
                note(9,pos+t,.09,46 if j==7 and bar%2 else 42,51 if j%2 else 72)
            if bar%4==3:
                for j,p in enumerate([48,47,45,43]): note(9,pos+3+j/4,.11,p,77+j*5)
            if bar%8==0: note(9,pos,.35,49,95)
        elif bar==0: note(9,0,1,49,49)
    last=0
    for t,msg in sorted(events,key=lambda e:e[0]):
        track.append(msg.copy(time=t-last));last=t
    track.append(mido.MetaMessage("end_of_track",time=max(0,bars*4*480-last)))
    path=render/(name+".mid");midi.save(path)
    wav=render/(name+".wav")
    subprocess.run([str(synth),"-ni","-g","0.7","-r","44100","-F",str(wav),
                    str(sf2),str(path)],check=True,stdout=subprocess.DEVNULL)
    with wave.open(str(wav),"rb") as f:
        audio=np.frombuffer(f.readframes(f.getnframes()),dtype="<i2").astype(np.float32).reshape(-1,2)/32768
    length=round((bars*4*60/bpm+(1 if index>=4 else 0))*75)*588
    if index<4:
        tail=audio[length:length+11025].copy()
        audio[:len(tail)]+=tail*np.linspace(1,0,len(tail))[:,None]
    audio=audio[:length].copy()
    if len(audio)<length: audio=np.pad(audio,((0,length-len(audio)),(0,0)))
    audio=np.tanh(audio*1.5)
    audio*=.89/max(.01,float(np.max(abs(audio))))
    audio[:160]*=np.linspace(0,1,160)[:,None]
    fade=11025 if index>=4 else 160
    audio[-fade:]*=np.linspace(1,0,fade)[:,None]
    with wave.open(str(destination),"wb") as f:
        f.setparams((2,2,44100,0,"NONE","not compressed"))
        f.writeframes((audio*32767).astype("<i2").tobytes())
    print(name,round(length/44100,1),"seconds")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=default_out)
    parser.add_argument("--track", choices=[song[0] for song in songs])
    args = parser.parse_args()
    args.output_dir = args.output_dir.resolve()
    assets = (repo / "assets").resolve()
    if args.output_dir == assets or assets in args.output_dir.parents:
        parser.error(f"refusing to write under approved assets: {args.output_dir}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for i, song in enumerate(songs):
        if args.track is None or song[0] == args.track:
            compose(i, song, args.output_dir)

if __name__ == "__main__":
    main()
