#!/usr/bin/env python3
"""Build Astral Age Sprint: One Minute of Star Magic.

Generates video.mp4 (1080x1920, H.264 + AAC, 52 s) from the eight
original stills in assets/shot-01.jpg .. assets/shot-08.jpg plus an
original synth-pad soundtrack made with ffmpeg alone (layered sine
oscillators, no samples, no borrowed music).

Each still becomes one 6.5 s shot (slow zoom/pan via zoompan, hard
cuts between shots), so the eight sampling times (i+0.5)*d/8 used by
the keyframes commands land mid-shot, never inside a transition.
Then it builds keyframes.jpg with the EXACT commands from
competition.yaml.

Usage: python3 build_video.py   (run from the repo root)
Requires: ffmpeg / ffprobe on PATH.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = [os.path.join(ROOT, "assets", f"shot-{i:02d}.jpg") for i in range(1, 9)]
SHOT_LEN = 6.5            # seconds per shot
FPS = 30
DURATION = SHOT_LEN * 8   # 52 s
TMP = os.path.join(ROOT, ".build-tmp")
os.makedirs(TMP, exist_ok=True)

# Two slow chord pads (A minor 9 -> F major 7), each 26 s.
CHORD_A = [110.00, 164.81, 220.00, 261.63, 329.63]
CHORD_B = [87.31, 174.61, 220.00, 261.63, 349.23]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def build_shot(i, src):
    """One 6.5 s zoompan segment from a still."""
    out = os.path.join(TMP, f"seg-{i}.mp4")
    frames = int(SHOT_LEN * FPS)
    if i % 2 == 1:  # odd shots: slow zoom in
        z = "min(zoom+0.00062,1.12)"
    else:           # even shots: slow zoom out from 1.12
        z = "if(eq(on,0),1.12,max(zoom-0.00062,1.0))"
    vf = (
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d={frames}:s=1080x1920:fps={FPS}"
    )
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", src,
         "-vf", vf, "-frames:v", str(frames),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS), out])
    return out


def build_pad(freqs, out, fade_in, fade_out_at):
    """One 26 s synth-pad segment from layered sine oscillators."""
    inputs = []
    for f in freqs:
        inputs += ["-f", "lavfi",
                   "-i", f"sine=frequency={f}:sample_rate=44100:duration=26"]
    links = "".join(f"[{n}]" for n in range(len(freqs)))
    filt = (
        f"{links}amix=inputs={len(freqs)}"
        ":normalize=0,volume=0.16,tremolo=f=0.1:d=0.35,"
        "lowpass=f=1400,aecho=0.8:0.7:60|90:0.3|0.2,"
        f"afade=t=in:st=0:d={fade_in},afade=t=out:st={fade_out_at}:d=3[a]"
    )
    run(["ffmpeg", "-v", "error", "-y", *inputs,
         "-filter_complex", filt, "-map", "[a]",
         "-c:a", "aac", "-b:a", "128k", out])


def main():
    for i, src in enumerate(SHOTS, 1):
        if not os.path.exists(src):
            sys.exit(f"missing still: {src}")
    segs = [build_shot(i, src) for i, src in enumerate(SHOTS, 1)]

    # Concat the 8 shots (hard cuts).
    lst = os.path.join(TMP, "concat.txt")
    with open(lst, "w") as fh:
        for s in segs:
            fh.write(f"file '{s}'\n")
    video_only = os.path.join(TMP, "video-only.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", video_only])

    # Original synth-pad soundtrack: two chords crossfaded.
    pad_a = os.path.join(TMP, "pad-a.m4a")
    pad_b = os.path.join(TMP, "pad-b.m4a")
    build_pad(CHORD_A, pad_a, fade_in=3, fade_out_at=23)
    build_pad(CHORD_B, pad_b, fade_in=0, fade_out_at=23)
    audio = os.path.join(TMP, "audio.m4a")
    run(["ffmpeg", "-v", "error", "-y", "-i", pad_a, "-i", pad_b,
         "-filter_complex", "[0:a][1:a]acrossfade=d=1:c1=tri:c2=tri[a]",
         "-map", "[a]", "-c:a", "aac", "-b:a", "128k", audio])

    # Mux picture + sound.
    out = os.path.join(ROOT, "video.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", video_only, "-i", audio,
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
         "-b:a", "128k", "-movflags", "+faststart", "-shortest", out])

    # keyframes.jpg with the EXACT commands from competition.yaml.
    d = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out], check=True, capture_output=True,
        text=True).stdout.strip()
    print("duration:", d)
    for i in range(8):
        t = subprocess.run(
            ["awk", "-v", f"i={i}", "-v", f"d={d}",
             "BEGIN { printf \"%.3f\", (i + 0.5) * d / 8 }"],
            check=True, capture_output=True, text=True).stdout.strip()
        run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", out,
             "-frames:v", "1", "-vf",
             "scale=248:441:force_original_aspect_ratio=decrease,"
             "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
             os.path.join(ROOT, f"still-{i}.png")])
    run(["ffmpeg", "-v", "error", "-y", "-i",
         os.path.join(ROOT, "still-%d.png"),
         "-vf", "tile=4x2:padding=4:color=black", "-frames:v", "1",
         "-q:v", "3", os.path.join(ROOT, "keyframes.jpg")])

    for f in ("video.mp4", "keyframes.jpg"):
        p = os.path.join(ROOT, f)
        print(f, os.path.getsize(p), "bytes")
    print("BUILD OK")


if __name__ == "__main__":
    main()
