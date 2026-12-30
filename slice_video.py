"""Chop a video into separate clips with ffmpeg.

Examples:
    python slice_video.py --input clip.mp4 --out-folder slices --parts 6
    python slice_video.py --input clip.mp4 --out-folder slices --start 10 --duration 5
"""

import argparse
import os
import re
import shutil
import subprocess
import sys


def fail(message):
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(1)


def find_ffmpeg(explicit):
    if explicit:
        return explicit
    path = shutil.which("ffmpeg")
    if not path:
        fail("ffmpeg was not found on PATH. Install ffmpeg and reopen PowerShell.")
    return path


def probe_duration(ffmpeg, path):
    if not os.path.isfile(path):
        fail(f"Video file not found: {path}")
    result = subprocess.run([ffmpeg, "-i", path], capture_output=True)
    text = result.stderr.decode(errors="replace")
    match = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", text)
    if not match:
        fail(f"Could not read video duration: {path}")
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def cut_clip(ffmpeg, input_path, start, length, out_path):
    cmd = [
        ffmpeg, "-v", "error", "-y",
        "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", input_path,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        out_path,
    ]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode != 0:
        fail(f"ffmpeg failed for {out_path}: {result.stderr.decode()[:400]}")
    print(f"  {out_path}  ({length:.2f}s)")


def main():
    parser = argparse.ArgumentParser(description="Chop a video into separate clips.")
    parser.add_argument("--input", required=True, help="Path to the video file.")
    parser.add_argument("--out-folder", required=True, help="Folder to save the clips into.")
    parser.add_argument("--parts", type=int, default=None, help="Split into N equal parts.")
    parser.add_argument("--start", type=float, default=0.0, help="Start time in seconds (single clip mode).")
    parser.add_argument("--duration", type=float, default=None, help="Length in seconds (single clip mode).")
    parser.add_argument("--ffmpeg", default=None, help="Path to ffmpeg binary (default: on PATH).")
    args = parser.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    os.makedirs(args.out_folder, exist_ok=True)
    duration = probe_duration(ffmpeg, args.input)
    print(f"Input duration: {duration:.2f}s")

    if args.parts:
        if args.parts < 2:
            fail("--parts must be at least 2.")
        part_length = duration / args.parts
        for i in range(args.parts):
            start = i * part_length
            out_path = os.path.join(args.out_folder, f"part_{i + 1:02d}.mp4")
            cut_clip(ffmpeg, args.input, start, part_length, out_path)
        print(f"DONE: {args.parts} clips in {args.out_folder}")
    else:
        start = max(0.0, args.start)
        length = args.duration if args.duration else duration - start
        if length <= 0:
            fail("Nothing to cut: check --start and --duration.")
        out_path = os.path.join(args.out_folder, "clip.mp4")
        cut_clip(ffmpeg, args.input, start, length, out_path)
        print(f"DONE: {out_path}")


if __name__ == "__main__":
    main()
