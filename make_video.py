"""Make a beat-synced music video from a song and a folder of artwork.

Example:
    python make_video.py --audio song.mp3 --art ./art --out video.mp4
    python make_video.py --audio song.mp3 --art ./art --out test.mp4 --duration 30
"""

import argparse
import bisect
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import librosa

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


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


def list_images(folder):
    if not os.path.isdir(folder):
        fail(f"Artwork folder not found: {folder}")
    images = [
        os.path.join(folder, name)
        for name in sorted(os.listdir(folder))
        if os.path.splitext(name)[1].lower() in IMAGE_EXTS
    ]
    if not images:
        fail(f"No image files found in: {folder}")
    return images


def prepare_audio(ffmpeg, audio, tmpdir):
    if not os.path.isfile(audio):
        fail(f"Audio file not found: {audio}")
    wav = os.path.join(tmpdir, "audio.wav")
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-y", "-i", audio, "-ac", "1", "-ar", "22050", wav],
        capture_output=True,
    )
    if result.returncode != 0:
        fail(f"Could not read audio with ffmpeg: {result.stderr.decode()[:400]}")
    return wav


def analyze(wav):
    y, sr = librosa.load(wav, sr=22050, mono=True)
    duration = float(librosa.get_duration(y=y, sr=sr))
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    tempo = float(np.atleast_1d(tempo)[0])
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    onset_times = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, units="time")
    if len(beat_times) == 0:
        tempo = 120.0
        beat_times = np.arange(0.0, duration, 60.0 / tempo)
    return duration, tempo, beat_times, onset_times


def load_image(ffmpeg, path, width, height):
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,format=rgb24"
    )
    result = subprocess.run(
        [ffmpeg, "-v", "error", "-i", path, "-vf", vf, "-f", "rawvideo", "pipe:1"],
        capture_output=True,
    )
    if result.returncode != 0:
        fail(f"Could not read image {path}: {result.stderr.decode()[:300]}")
    data = np.frombuffer(result.stdout, dtype=np.uint8)
    expected = width * height * 3
    if data.size != expected:
        fail(f"Unexpected image size for {path}: {data.size} != {expected}")
    return data.reshape(height, width, 3)


class ZoomCache:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cache = {}

    def indices(self, zoom):
        key = round(zoom, 3)
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        z = max(1.0, min(zoom, 3.0))
        crop_w = self.width / z
        crop_h = self.height / z
        x0 = (self.width - crop_w) / 2
        y0 = (self.height - crop_h) / 2
        xs = np.clip((x0 + np.arange(self.width) * crop_w / self.width).astype(np.int32), 0, self.width - 1)
        ys = np.clip((y0 + np.arange(self.height) * crop_h / self.height).astype(np.int32), 0, self.height - 1)
        self.cache[key] = (ys, xs)
        if len(self.cache) > 256:
            self.cache.clear()
        return ys, xs


def recent_decay(times, t, decay, window, limit=4):
    value = 0.0
    i = bisect.bisect_right(times, t) - 1
    count = 0
    while i >= 0 and count < limit:
        dt = t - times[i]
        if dt > window:
            break
        value += math_exp(-dt / decay)
        i -= 1
        count += 1
    return value


def math_exp(x):
    return float(np.exp(-x)) if x < 50 else 0.0


def main():
    parser = argparse.ArgumentParser(description="Beat-synced music video from a song and artwork folder.")
    parser.add_argument("--audio", required=True, help="Path to the song (mp3, wav, m4a, flac...).")
    parser.add_argument("--art", required=True, help="Folder containing artwork images.")
    parser.add_argument("--out", required=True, help="Output MP4 path.")
    parser.add_argument("--ffmpeg", default=None, help="Path to ffmpeg binary (default: on PATH).")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--beats-per-image", type=int, default=4, help="Beats shown per artwork image.")
    parser.add_argument("--pulse", type=float, default=0.10, help="Zoom pulse strength on each beat.")
    parser.add_argument("--drift", type=float, default=0.12, help="Slow zoom growth across each image.")
    parser.add_argument("--start", type=float, default=0.0, help="Start time in seconds.")
    parser.add_argument("--duration", type=float, default=None, help="Render length in seconds (default: whole song).")
    args = parser.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    images = list_images(args.art)
    print(f"Found {len(images)} artwork images.")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav = prepare_audio(ffmpeg, args.audio, tmpdir)
        duration, tempo, beat_times, onset_times = analyze(wav)
        print(f"Audio duration: {duration:.2f}s | Detected tempo: {tempo:.2f} BPM | Beats: {len(beat_times)}")

        start = max(0.0, args.start)
        end = duration if args.duration is None else min(duration, start + args.duration)
        if end <= start:
            fail("Nothing to render: check --start and --duration.")
        total_frames = int(round((end - start) * args.fps))
        beat_list = [float(t) for t in beat_times]
        onset_list = [float(t) for t in onset_times]
        zoom_cache = ZoomCache(args.width, args.height)
        image_cache = {}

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

        next_report = 0
        try:
            for frame_idx in range(total_frames):
                t = start + frame_idx / args.fps
                beat_idx = max(0, bisect.bisect_right(beat_list, t) - 1)
                shot = beat_idx // max(1, args.beats_per_image)
                shot_beat = shot * max(1, args.beats_per_image)
                shot_start = beat_list[shot_beat] if shot_beat < len(beat_list) else start
                next_beat = (shot + 1) * max(1, args.beats_per_image)
                shot_end = beat_list[next_beat] if next_beat < len(beat_list) else end
                span = max(0.05, shot_end - shot_start)
                progress = min(1.0, max(0.0, (t - shot_start) / span))

                image_idx = shot % len(images)
                if image_idx not in image_cache:
                    if len(image_cache) >= 6:
                        image_cache.clear()
                    image_cache[image_idx] = load_image(ffmpeg, images[image_idx], args.width, args.height)
                base = image_cache[image_idx]

                pulse = recent_decay(beat_list, t, 0.10, 0.40)
                zoom = 1.0 + args.drift * progress + args.pulse * pulse
                ys, xs = zoom_cache.indices(zoom)
                frame = base[ys][:, xs].astype(np.float32)

                flash = recent_decay(onset_list, t, 0.07, 0.20, limit=2)
                if flash > 0.01:
                    frame *= 1.0 + 0.35 * flash

                proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())

                if frame_idx >= next_report:
                    next_report = frame_idx + max(1, total_frames // 20)
                    print(f"  rendered {frame_idx}/{total_frames} frames ({100.0 * frame_idx / total_frames:.0f}%)")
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
            fail(f"ffmpeg failed: {error[:600]}")

    print(f"DONE: {args.out}")


if __name__ == "__main__":
    main()
