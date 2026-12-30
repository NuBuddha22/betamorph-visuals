"""Grok recipe: six-technique stack.

Combines, in one video:
  #2  pre-hit anticipation (zoom completes on the downbeat)
  #7  spectral tilt position (bass = lower, treble = higher)
  #9  onset mass (hit strength changes motion weight)
  #12 flux grain (grain follows spectral flux, on top)
  #15 phrase drift (slow rotation per 4-bar phrase, jumps on accents)
  #20 ghost echo (faded afterimage on downbeats)

Composite order: motion effects -> ghost echo -> grain overlay on top.

Run:
    python grok_stack.py --audio song.mp3 --art ./art --out out.mp4
"""

import argparse
import bisect
import subprocess
import sys
import tempfile

import numpy as np

from make_video import find_ffmpeg, list_images, prepare_audio, load_image
from effects_engine import (
    Analysis,
    FrameOps,
    make_context,
    effect_anticipation_zoom,
    effect_tilt_position,
    effect_onset_mass,
    effect_flux_grain,
    effect_phrase_drift,
    effect_ghost_echo,
)


def grok_stack_effect(base, ctx, state, ops):
    frame = effect_phrase_drift(base, ctx, state, ops)
    frame = effect_tilt_position(frame, ctx, state, ops)
    frame = effect_onset_mass(frame, ctx, state, ops)
    frame = effect_anticipation_zoom(frame, ctx, state, ops)
    frame = effect_ghost_echo(frame, ctx, state, ops)
    frame = effect_flux_grain(frame, ctx, state, ops)
    return frame


def main():
    parser = argparse.ArgumentParser(description="Grok recipe: six-technique stack.")
    parser.add_argument("--audio", required=True)
    parser.add_argument("--art", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ffmpeg", default=None)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--beats-per-image", type=int, default=4)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--duration", type=float, default=None)
    args = parser.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    images = list_images(args.art)
    print(f"Found {len(images)} artwork images. Effect: grok six-technique stack")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav = prepare_audio(ffmpeg, args.audio, tmpdir)
        analysis = Analysis(wav, args.fps)
        print(f"Audio: {analysis.duration:.2f}s | Tempo: {analysis.tempo:.2f} BPM")

        start = max(0.0, args.start)
        end = analysis.duration if args.duration is None else min(analysis.duration, start + args.duration)
        total_frames = int(round((end - start) * args.fps))
        ops = FrameOps(args.width, args.height)
        image_cache = {}
        state = {}

        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{args.width}x{args.height}", "-r", str(args.fps), "-i", "pipe:0",
            "-ss", str(start), "-t", str(end - start), "-i", args.audio,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            args.out,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for frame_idx in range(total_frames):
                t = start + frame_idx / args.fps
                beat_idx = max(0, bisect.bisect_right(analysis.beat_times, t) - 1)
                shot = beat_idx // max(1, args.beats_per_image)
                image_idx = shot % len(images)
                if image_idx not in image_cache:
                    if len(image_cache) >= 6:
                        image_cache.clear()
                    image_cache[image_idx] = load_image(ffmpeg, images[image_idx], args.width, args.height)
                base = image_cache[image_idx].astype(np.float32)
                ctx = make_context(analysis, args, t, frame_idx, base)
                frame = grok_stack_effect(base, ctx, state, ops)
                proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
                if frame_idx % max(1, total_frames // 10) == 0:
                    print(f"  {frame_idx}/{total_frames} frames")
        except BrokenPipeError:
            pass
        finally:
            try:
                proc.stdin.close()
            except BrokenPipeError:
                pass
        error = proc.stderr.read().decode()
        code = proc.wait()
        if code != 0:
            print(f"ERROR: ffmpeg failed: {error[:600]}", file=sys.stderr)
            sys.exit(1)
    print(f"DONE: {args.out}")


if __name__ == "__main__":
    main()
