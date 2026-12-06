#!/usr/bin/env python3
"""Find RAM-sampled Saturn ordnance sounds in Mednafen audio recordings.

Reports normalized high-pass template correlation against each recording and a
reversed-template control. Match scores are evidence, not an automatic verdict.
"""
import argparse
import gzip
import json
import struct
import wave
from pathlib import Path

import numpy as np

from scipy.signal import oaconvolve
SOURCE_RATE = 11025
TEMPLATE_OFFSET = 0x10000
TEMPLATE_LENGTH = 2048
CUES = {4: "meridian", 5: "court", 6: "choir", 7: "breach", 14: "defeat"}


def slot_commands(run):
    """KYONB plus an exact resident sample address, end, and octave."""
    keyed = set()
    for state in run.glob("*.mc0"):
        raw = gzip.decompress(state.read_bytes())
        marker = b"\x08SlotRegs" + struct.pack("<I", 1024)
        start = raw.index(marker,raw.index(b"SCSP\0")) + len(marker)
        for voice in range(4):
            w = struct.unpack_from("<16H",raw,start+voice*32)
            if not w[0]&0x800 or w[3]!=TEMPLATE_LENGTH-1 or w[8]!=0x7000: continue
            addr = ((w[0]&15)<<16) | w[1]
            for cue,name in CUES.items():
                if addr==TEMPLATE_OFFSET+cue*4096: keyed.add(name)
    return sorted(keyed)


def sound_ram(run):
    states = sorted(run.glob("*.mc0"))
    if not states:
        raise ValueError(f"{run}: no .mc0 state found")
    raw = gzip.decompress(states[0].read_bytes())
    marker = b"SCSP\0"
    start = raw.index(marker) + len(marker)
    ram_marker = b"\x03RAM" + struct.pack("<I", 0x80000)
    ram_start = raw.index(ram_marker, start) + len(ram_marker)
    return np.frombuffer(raw, dtype="<i2", count=0x40000, offset=ram_start)


def read_audio(path):
    with wave.open(str(path), "rb") as wav:
        channels, width, rate, frames = (wav.getnchannels(), wav.getsampwidth(),
                                         wav.getframerate(), wav.getnframes())
        if width not in (1, 2, 3, 4):
            raise ValueError(f"{path}: unsupported PCM sample width {width}")
        data = wav.readframes(frames)
    if channels < 1:
        raise ValueError(f"{path}: no audio channels")
    if width == 1:
        samples = (np.frombuffer(data, dtype=np.uint8).astype(np.float64) - 128) / 128
    elif width == 2:
        samples = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768
    elif width == 3:
        packed = np.frombuffer(data, dtype=np.uint8).reshape(-1, 3)
        values = packed[:, 0].astype(np.int32) | (packed[:, 1].astype(np.int32) << 8) | (packed[:, 2].astype(np.int32) << 16)
        values = (values ^ 0x800000) - 0x800000
        samples = values.astype(np.float64) / 8388608
    else:
        samples = np.frombuffer(data, dtype="<i4").astype(np.float64) / 2147483648
    return samples.reshape(-1, channels).mean(axis=1), rate


def whiten(signal):
    """Difference after resampling; avoids DC and low-frequency score energy."""
    return np.diff(signal, prepend=signal[0])


def correlate(signal, template, window, rate):
    template = whiten(template)
    energy = float(np.dot(template, template))
    if not np.isfinite(energy) or energy <= 1e-12:
        raise ValueError("empty SCSP template")
    dots = oaconvolve(signal, template[::-1], mode="valid")
    scores = dots / (window * np.sqrt(energy))
    index = int(np.argmax(np.abs(scores)))
    return {"seconds": index / rate, "match": float(scores[index])}


def inspect_audio(path, run):
    audio, rate = read_audio(path)
    signal = whiten(audio)
    ram = sound_ram(run)
    pos = np.arange(0, TEMPLATE_LENGTH-1, SOURCE_RATE/rate)
    if len(signal) < len(pos): raise ValueError("recording shorter than the cue")
    cum = np.r_[0, np.cumsum(signal * signal)]
    energy = np.maximum(cum[len(pos):] - cum[:-len(pos)], 0)
    floor = max(1e-12, energy.max()*1e-8)
    window = np.sqrt(np.where(energy > floor, energy, np.inf))
    results = {}
    for cue, name in CUES.items():
        offset = TEMPLATE_OFFSET//2 + cue*TEMPLATE_LENGTH
        template = np.interp(pos, np.arange(TEMPLATE_LENGTH), ram[offset:offset+TEMPLATE_LENGTH])
        result = correlate(signal, template, window, rate)
        control = correlate(signal, template[::-1], window, rate)
        results[name] = {"cue": cue, "match": result, "reversed_control": control}
    return {"audio": str(path), "sample_rate": rate, "duration_seconds": len(audio)/rate,
            "cues": results}


def analyze(run):
    run = Path(run)
    audios = sorted(p for p in run.glob("*.wav") if p.is_file())
    if not audios:
        raise ValueError(f"{run}: no WAV audio found")
    return [inspect_audio(audio, run) for audio in audios]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path, help="extracted-disc Mednafen run directories")
    parser.add_argument("--output", type=Path, help="write report JSON to this path")
    args = parser.parse_args()
    report = {"runs": [{"run": str(run), "sampled_key_ons":slot_commands(run), "audio": analyze(run)} for run in args.runs],
              "method": "first-difference normalized correlation; signed absolute peak and reverse-template control",
              "source_rate_hz": SOURCE_RATE}
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
