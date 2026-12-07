#!/usr/bin/env python3
"""Build the Astral Age Sprint pilot: "The Traveller and the Moth".

End to end, from the eight stills in sources/:
  1. Normalise each still to 1080x1920 JPEG (frames/).
  2. Synthesise an original 60 s synth-pad score with numpy (audio.wav).
     Chord walk Cmaj9 -> Am9 -> Fmaj9 -> G6, layered detuned sine pads
     plus a quiet pentatonic shimmer. No samples, no borrowed music.
  3. Assemble a 57 s vertical video with ffmpeg: slow Ken Burns zoom/pan
     per shot (8 s each), 1 s crossfades, H.264 + AAC, 1080x1920, 24 fps.
  4. Print the video path.

Run from the repository root:  python3 build_video.py
Requires: Pillow, numpy, ffmpeg.
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(ROOT, "sources")
FRAME_DIR = os.path.join(ROOT, "frames")
AUDIO_PATH = os.path.join(ROOT, "audio.wav")
VIDEO_PATH = os.path.join(ROOT, "video.mp4")

WIDTH, HEIGHT = 1080, 1920
FPS = 24
SHOT_SECONDS = 8
FADE_SECONDS = 1
N_SHOTS = 8
# 8 shots of 8 s joined by 1 s crossfades: 64 - 7 = 57 s.
DURATION = N_SHOTS * SHOT_SECONDS - (N_SHOTS - 1) * FADE_SECONDS

# Chords as MIDI note numbers; each chord holds for one 15 s quarter
# of the 60 s score. (Cmaj9, Am9, Fmaj9, G6)
CHORDS = [
    [48, 52, 55, 59, 62],   # C3 E3 G3 B3 D4
    [45, 48, 52, 55, 59],   # A2 C3 E3 G3 B3
    [41, 45, 48, 52, 55],   # F2 A2 C3 E3 G3
    [43, 47, 50, 52, 57],   # G2 B2 D3 E3 A3
]
# Pentatonic shimmer notes (MIDI), one every half second, cycling.
SHIMMER = [72, 76, 79, 81, 84, 81, 79, 76]


def midi_to_freq(midi):
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def normalise_frames():
    """Resize every source still to 1080x1920 JPEG, keeping the 9:16 frame."""
    os.makedirs(FRAME_DIR, exist_ok=True)
    for i in range(1, N_SHOTS + 1):
        src = os.path.join(SRC_DIR, "frame-%02d.webp" % i)
        dst = os.path.join(FRAME_DIR, "frame-%02d.jpg" % i)
        with Image.open(src) as im:
            im = im.convert("RGB")
            # Sources are already 9:16; a straight high-quality resize.
            im = im.resize((WIDTH, HEIGHT), Image.LANCZOS)
            im.save(dst, "JPEG", quality=92)
        print("frame %d -> %s" % (i, dst))


def synth_audio():
    """Write a 60 s stereo synth-pad WAV, 48 kHz, 16-bit."""
    sr = 48000
    total = 60 * sr
    t = np.arange(total, dtype=np.float64) / sr
    mix = np.zeros(total, dtype=np.float64)

    # Pads: each chord crossfades over 2 s at its boundaries.
    chord_len = 15 * sr
    for ci, chord in enumerate(CHORDS):
        start = ci * chord_len
        end = min(start + chord_len, total)
        seg = np.arange(end - start, dtype=np.float64) / sr
        # 2 s raised-cosine attack, 2 s release at the chord's end.
        env = np.ones_like(seg)
        a = int(2 * sr)
        env[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
        env[-a:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(a) / a)
        # Slow breathing LFO so the pad never sits still.
        lfo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * seg + ci)
        pad = np.zeros_like(seg)
        for midi in chord:
            f = midi_to_freq(midi)
            # Two detuned sines per note for a soft chorus.
            pad += np.sin(2 * np.pi * f * 1.0015 * seg)
            pad += np.sin(2 * np.pi * f * 0.9985 * seg)
            # A faint octave shimmer an octave up, half as loud.
            pad += 0.4 * np.sin(2 * np.pi * f * 2 * seg)
        pad *= env * lfo
        mix[start:end] += pad * 0.10

    # Shimmer: quiet plucked sine notes, one every 0.5 s, decaying.
    step = int(0.5 * sr)
    for k, midi in enumerate(SHIMMER * 15):
        start = k * step
        if start >= total:
            break
        n = min(step * 2, total - start)
        tt = np.arange(n, dtype=np.float64) / sr
        decay = np.exp(-tt * 2.2)
        mix[start:start + n] += 0.07 * decay * np.sin(
            2 * np.pi * midi_to_freq(midi) * tt
        )

    # Overall fade in / out and a gentle peak normalise.
    fade_in = int(2 * sr)
    mix[:fade_in] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(fade_in) / fade_in)
    fade_out = int(4 * sr)
    mix[-fade_out:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(fade_out) / fade_out)
    peak = np.max(np.abs(mix))
    mix *= 0.55 / peak
    stereo = np.column_stack([mix, mix])
    pcm = (stereo * 32767).astype(np.int16)
    with open(AUDIO_PATH, "wb") as f:
        import wave

        with wave.open(f, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(pcm.tobytes())
    print("audio -> %s (60 s, 48 kHz stereo)" % AUDIO_PATH)


def build_filter():
    """Ken Burns zoom/pan per shot, then a chain of 1 s crossfades."""
    parts = []
    for i in range(N_SHOTS):
        frames = SHOT_SECONDS * FPS
        # Alternate slow zoom-in and zoom-out; even shots drift right,
        # odd shots drift left, so the camera never feels frozen.
        if i % 2 == 0:
            zoom = "1+0.10*on/%d" % frames
            x = "(iw-iw/zoom)*on/%d" % frames
        else:
            zoom = "1.10-0.10*on/%d" % frames
            x = "(iw-iw/zoom)*(1-on/%d)" % frames
        parts.append(
            "[%d:v]zoompan=z='%s':x='%s':y='ih/2-(ih/zoom/2)':d=%d:s=%dx%d:fps=%d[v%d]"
            % (i, zoom, x, frames, WIDTH, HEIGHT, FPS, i)
        )
    # Chain the crossfades: shot i fades into shot i+1 at 7, 14, 21, ...
    cur = "v0"
    for i in range(1, N_SHOTS):
        offset = i * SHOT_SECONDS - i * FADE_SECONDS
        out = "x%d" % i if i < N_SHOTS - 1 else "vout"
        parts.append(
            "[%s][v%d]xfade=transition=fade:duration=%d:offset=%d[%s]"
            % (cur, i, FADE_SECONDS, offset, out)
        )
        cur = out
    return ";".join(parts)


def assemble_video():
    """Run ffmpeg: 8 stills + crossfades + the synth score.

    Each still enters as ONE image (no -loop): zoompan turns that single
    frame into exactly 192 frames (8 s at 24 fps). Looping the input
    first (-loop 1 -t 8) feeds 200 frames in, and zoompan then stretches
    every one of them — the video came out 62 s instead of 57 s and the
    still-sampling grid skipped the spell shot.
    """
    cmd = ["ffmpeg", "-v", "error", "-y"]
    for i in range(1, N_SHOTS + 1):
        cmd += ["-i", os.path.join(FRAME_DIR, "frame-%02d.jpg" % i)]
    cmd += ["-i", AUDIO_PATH]
    cmd += [
        "-filter_complex", build_filter(),
        "-map", "[vout]", "-map", "%d:a" % N_SHOTS,
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-crf", "20", "-preset", "medium",
        "-c:a", "aac", "-b:a", "160k",
        "-movflags", "+faststart",
        "-shortest", VIDEO_PATH,
    ]
    subprocess.run(cmd, check=True)
    print("video -> %s" % VIDEO_PATH)


def main():
    normalise_frames()
    synth_audio()
    assemble_video()
    print(VIDEO_PATH)


if __name__ == "__main__":
    main()
