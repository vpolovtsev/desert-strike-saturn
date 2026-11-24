"""Render the original, sample-free Event Horizon loop with deterministic CPU synthesis."""
from __future__ import annotations

import argparse
import hashlib
import wave
from pathlib import Path

import numpy as np

RATE = 44_100
BPM = 128
BARS = 16
FRAMES = 30 * RATE
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "build" / "candidates" / "audio" / "08-event-horizon.wav"
# D Phrygian: tense minor seconds against a stable low D pedal.
SCALE = (0, 1, 3, 5, 7, 8, 10)
CHORDS = (0, 5, 3, 6, 0, 2, 5, 3, 0, 5, 3, 6, 0, 2, 5, 0)


def midi_hz(note: int) -> float:
    return 440.0 * 2.0 ** ((note - 69) / 12.0)


def render(output: Path) -> None:
    t = np.arange(FRAMES, dtype=np.float64) / RATE
    mix = np.zeros((FRAMES, 2), dtype=np.float64)
    beat = 60.0 / BPM
    bar_seconds = 4 * beat

    def add_note(start: float, duration: float, note: int, voice: str,
                 amp: float, pan: float = 0.0) -> None:
        begin = round(start * RATE)
        end = min(FRAMES, round((start + duration) * RATE))
        if end <= begin:
            return
        x = np.arange(end - begin, dtype=np.float64) / RATE
        hz = midi_hz(note)
        if voice == "bell":
            # Inharmonic partials and a long exponential decay evoke alien metal.
            y = (np.sin(2*np.pi*hz*x) + .42*np.sin(2*np.pi*hz*2.76*x + .2)
                 + .18*np.sin(2*np.pi*hz*5.4*x + .7)) * np.exp(-x * 2.5)
            y *= np.minimum(1.0, x * 90)
        elif voice == "voice":
            vibrato = .006 * np.sin(2*np.pi*4.7*x)
            phase = 2*np.pi*hz*x + (2*np.pi*hz*vibrato).cumsum()/RATE
            y = (np.sin(phase) + .25*np.sin(2*phase) + .1*np.sin(3*phase))
            env = np.minimum(1, x/.16) * np.minimum(1, (duration-x)/.24)
            y *= np.maximum(env, 0) * np.exp(-x*.24)
        elif voice == "bass":
            y = np.sin(2*np.pi*hz*x) + .23*np.sin(4*np.pi*hz*x)
            y *= np.minimum(1, x/.012) * np.exp(-x*1.2)
        else:  # dark, detuned orchestral synth pad
            y = (np.sin(2*np.pi*hz*x) + .48*np.sin(2*np.pi*hz*1.006*x)
                 + .22*np.sin(4*np.pi*hz*x)) / 1.7
            env = np.minimum(1, x/.35) * np.minimum(1, (duration-x)/.5)
            y *= np.maximum(env, 0)
        left = np.sqrt((1-pan)*.5)
        right = np.sqrt((1+pan)*.5)
        mix[begin:end, 0] += y * amp * left
        mix[begin:end, 1] += y * amp * right

    def pitch(degree: int, octave: int = 0) -> int:
        octs, step = divmod(degree, 7)
        return 50 + (octs + octave) * 12 + SCALE[step]

    for bar, chord in enumerate(CHORDS):
        start = bar * bar_seconds
        # Contrast: first eight bars expose pulse and bells; middle drops away;
        # final four bars widen the sustained, vocal-like counter-melody.
        sparse = 6 <= bar < 8
        root_degree = chord
        chord_notes = (pitch(root_degree, -1), pitch(root_degree+2, -1),
                       pitch(root_degree+4, -1))
        for j, note in enumerate(chord_notes):
            add_note(start, bar_seconds * .95, note, "pad", .105,
                     (-.68, .05, .68)[j])
        for beat_i in range(4):
            at = start + beat_i * beat
            if not sparse:
                add_note(at, .33, pitch(root_degree-7, -2), "bass", .27,
                         -.18 if beat_i % 2 == 0 else .18)
                # Alternating low tom-like tonal thump, entirely oscillator-based.
                if beat_i in (0, 2):
                    add_note(at, .19, 38, "bass", .20, 0)
            if beat_i in (1, 3) and bar not in (6, 7):
                add_note(at, .11, 63, "bell", .09, .55 if beat_i == 1 else -.55)
        if bar in (0, 3, 4, 7, 8, 11, 12, 15):
            add_note(start + .02, 1.0, pitch(root_degree+7, 1), "bell", .16,
                     -.62 if bar % 2 == 0 else .62)
        if bar >= 8:
            degree = (0, 3, 4, 2)[(bar-8) % 4] + root_degree
            add_note(start + .5*beat, 2.7*beat, pitch(degree, 1), "voice",
                     .115, .48 if bar % 2 else -.48)
        elif bar % 2 == 1 and not sparse:
            add_note(start + 2.5*beat, beat, pitch(root_degree+4, 0), "voice",
                     .07, -.35 if bar % 4 else .35)

    # Fold a short, damped stereo delay back across the boundary, making the
    # released final notes and early reflections periodic rather than truncated.
    dry = mix.copy()
    for delay, gain, side in ((.19, .20, 1), (.37, .12, 0), (.61, .065, 1)):
        shift = round(delay * RATE)
        mix[:, 0] += np.roll(dry[:, side], shift) * gain
        mix[:, 1] += np.roll(dry[:, 1-side], shift) * gain
    # Smooth the wrap over 12 ms, preserving the loop's shared endpoint shape.
    edge = round(.012 * RATE)
    blend = np.linspace(0, 1, edge, endpoint=False)[:, None]
    seam = (mix[:edge] * (1-blend) + mix[-edge:] * blend)
    mix[:edge] = seam
    mix[-edge:] = seam
    peak = float(np.max(np.abs(mix)))
    if peak:
        mix *= .88 / peak
    pcm = np.clip(np.rint(mix * 32767), -32768, 32767).astype("<i2")
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(RATE)
        wav.writeframes(pcm.tobytes())
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"{output}: {FRAMES} frames, {FRAMES / RATE:.1f}s, "
          f"{output.stat().st_size} bytes, sha256 {digest}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="destination WAV (default: build/candidates/audio)")
    args = parser.parse_args()
    render(args.output.resolve())


if __name__ == "__main__":
    main()
