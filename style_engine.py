"""Shared engine for the 20 style scripts.

Each style_XX_*.py script calls run_style("style_key") and renders a video
using one style preset: energy-scaled cutting, spectral band mapping,
phrase-level modes, velocity coupling, and off-beat breathing.

Full-frame interpretations for still images.
"""

import argparse
import bisect
import os
import subprocess
import sys
import tempfile

import numpy as np

from make_video import find_ffmpeg, list_images, prepare_audio, load_image
from effects_engine import Analysis, FrameOps

CONFIGS = {
    "documentary_pulse": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp"},
        "phrases": ["push_in", "hold", "push_in", "pull_out"],
        "velocity": False, "offbeat": 4,
    },
    "slow_burn_into_drop": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion"},
        "phrases": ["hold", "hold", "push_in", "accelerate"],
        "velocity": True, "offbeat": 5,
    },
    "minimal_bass_only": {
        "cut_density": "uniform",
        "mapping": {"bass": "body_motion"},
        "phrases": ["push_in", "push_in", "push_in", "push_in"],
        "velocity": True, "offbeat": 0,
    },
    "breathing_room": {
        "cut_density": "energy_scaled",
        "mapping": {"mids": "color_temp", "highs": "particles"},
        "phrases": ["hold", "push_in", "hold", "pull_out"],
        "velocity": False, "offbeat": 6,
    },
    "ghost_cuts": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "highs": "particles"},
        "phrases": ["freeze_holds", "push_in", "freeze_holds", "accelerate"],
        "velocity": False, "offbeat": 3,
    },
    "standard_drop": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "particles"},
        "phrases": ["push_in", "rapid_cuts", "freeze_holds", "accelerate"],
        "velocity": True, "offbeat": 3,
    },
    "staccato": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "highs": "particles"},
        "phrases": ["rapid_cuts", "rapid_cuts", "freeze_holds", "rapid_cuts"],
        "velocity": True, "offbeat": 2,
    },
    "tonal_shift": {
        "cut_density": "uniform",
        "mapping": {"mids": "color_temp", "highs": "particles"},
        "phrases": ["push_in", "hold", "pull_out", "accelerate"],
        "velocity": False, "offbeat": 4,
    },
    "pulse_and_snap": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion"},
        "phrases": ["hold", "rapid_cuts", "hold", "accelerate"],
        "velocity": True, "offbeat": 2,
    },
    "layered_response": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "screen_shake"},
        "phrases": ["push_in", "rapid_cuts", "push_in", "accelerate"],
        "velocity": True, "offbeat": 3,
    },
    "full_throttle": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "particles"},
        "phrases": ["rapid_cuts", "rapid_cuts", "rapid_cuts", "accelerate"],
        "velocity": True, "offbeat": 1,
    },
    "strobe_edge": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "highs": "screen_shake"},
        "phrases": ["freeze_holds", "rapid_cuts", "freeze_holds", "accelerate"],
        "velocity": True, "offbeat": 1,
    },
    "chaos_build": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "particles"},
        "phrases": ["hold", "push_in", "rapid_cuts", "accelerate"],
        "velocity": True, "offbeat": 2,
    },
    "impact_frames": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "highs": "screen_shake"},
        "phrases": ["push_in", "freeze_holds", "rapid_cuts", "accelerate"],
        "velocity": True, "offbeat": 0,
    },
    "full_spectrum": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "particles"},
        "phrases": ["push_in", "rapid_cuts", "freeze_holds", "accelerate"],
        "velocity": True, "offbeat": 2,
    },
    "reverse_breath": {
        "cut_density": "uniform",
        "mapping": {"bass": "body_motion", "highs": "particles"},
        "phrases": ["pull_out", "hold", "pull_out", "accelerate"],
        "velocity": False, "offbeat": -3,
    },
    "half_time_feel": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion"},
        "phrases": ["hold", "hold", "push_in", "hold"],
        "velocity": True, "offbeat": 8,
    },
    "tonal_strobe": {
        "cut_density": "uniform",
        "mapping": {"mids": "color_temp", "highs": "screen_shake"},
        "phrases": ["rapid_cuts", "freeze_holds", "rapid_cuts", "freeze_holds"],
        "velocity": False, "offbeat": 2,
    },
    "asymmetric": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp"},
        "phrases": ["accelerate", "hold", "rapid_cuts", "push_in"],
        "velocity": True, "offbeat": 4,
    },
    "full_stack_aggressive": {
        "cut_density": "energy_scaled",
        "mapping": {"bass": "body_motion", "mids": "color_temp", "highs": "particles"},
        "phrases": ["accelerate", "rapid_cuts", "freeze_holds", "accelerate"],
        "velocity": True, "offbeat": 1,
    },
}


def build_shots(analysis, cfg):
    beats = analysis.beat_times
    duration = analysis.duration
    interval = 60.0 / analysis.tempo

    def time_at_beat(pos):
        if pos <= 0:
            return 0.0
        i = int(np.floor(pos))
        if i >= len(beats) - 1:
            return beats[-1] + (pos - (len(beats) - 1)) * interval
        frac = pos - i
        return beats[i] + frac * (beats[i + 1] - beats[i])

    shots = []
    pos = 0.0
    while True:
        t0 = time_at_beat(pos)
        if t0 >= duration:
            break
        bar = int(pos // 4)
        bar_beats = beats[bar * 4: bar * 4 + 4]
        if bar_beats:
            energy = float(np.mean([analysis.at("rms", t) for t in bar_beats]))
        else:
            energy = analysis.at("rms", t0)
        if cfg["cut_density"] == "uniform":
            step = 4.0
        else:
            step = 8.0 if energy < 0.3 else (2.0 if energy < 0.7 else 0.5)
        phrase = int(pos // 16) % 4
        mode = cfg["phrases"][phrase]
        progress = (pos % 16) / 16.0
        if mode == "rapid_cuts":
            step = min(step, 1.0)
        elif mode == "accelerate":
            step = max(0.5, step * (1.0 - 0.5 * progress))
        elif mode == "hold":
            step = 16.0
        t1 = time_at_beat(pos + step)
        shots.append((t0, min(t1, duration), pos))
        pos += step
    if not shots:
        shots = [(0.0, duration, 0.0)]
    return shots


def run_style(key):
    cfg = CONFIGS[key]
    parser = argparse.ArgumentParser(description=f"Style preset: {key}")
    parser.add_argument("--audio", required=True)
    parser.add_argument("--art", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--ffmpeg", default=None)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--duration", type=float, default=None)
    args = parser.parse_args()

    ffmpeg = find_ffmpeg(args.ffmpeg)
    images = list_images(args.art)
    print(f"Found {len(images)} artwork images. Style: {key}")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav = prepare_audio(ffmpeg, args.audio, tmpdir)
        analysis = Analysis(wav, args.fps)
        print(f"Audio: {analysis.duration:.2f}s | Tempo: {analysis.tempo:.2f} BPM")
        shots = build_shots(analysis, cfg)
        shot_starts = [s[0] for s in shots]

        start = max(0.0, args.start)
        end = analysis.duration if args.duration is None else min(analysis.duration, start + args.duration)
        total_frames = int(round((end - start) * args.fps))
        ops = FrameOps(args.width, args.height)
        image_cache = {}
        state = {"prev_shot": -1, "prev_image": None, "prev_frame": None}
        rng = np.random.default_rng(11)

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
                shot_idx = max(0, bisect.bisect_right(shot_starts, t) - 1)
                shot_start, shot_end, shot_pos = shots[shot_idx]
                image_idx = shot_idx % len(images)
                if image_idx not in image_cache:
                    if len(image_cache) >= 6:
                        image_cache.clear()
                    image_cache[image_idx] = load_image(ffmpeg, images[image_idx], args.width, args.height).astype(np.float32)
                base = image_cache[image_idx]

                if shot_idx != state["prev_shot"]:
                    state["prev_image"] = image_cache.get(state["prev_shot"] % len(images)) if state["prev_shot"] >= 0 else None
                    state["prev_shot"] = shot_idx
                    state["shot_time"] = t

                phase, since, until, beat_idx = analysis.beat_info(t)
                beat_pos = beat_idx + phase
                phrase = int(beat_pos // 16) % 4
                mode = cfg["phrases"][phrase]
                phrase_progress = (beat_pos % 16) / 16.0
                shot_progress = min(1.0, max(0.0, (t - shot_start) / max(0.05, shot_end - shot_start)))

                if mode == "freeze_holds" and since < 2.0 / args.fps and state.get("prev_frame") is not None:
                    frame = state["prev_frame"]
                else:
                    if mode == "push_in":
                        zoom = 1.0 + 0.15 * phrase_progress
                    elif mode == "pull_out":
                        zoom = 1.15 - 0.15 * phrase_progress
                    elif mode == "hold":
                        zoom = 1.0
                    else:
                        zoom = 1.0 + 0.05 * shot_progress

                    mapping = cfg["mapping"]
                    if mapping.get("bass") == "body_motion":
                        zoom *= 1.0 + 0.10 * analysis.at("bass", t)
                    dx = dy = 0.0
                    if mapping.get("highs") == "screen_shake":
                        shake = 4.0 * analysis.at("highs", t)
                        dx = float(rng.uniform(-shake, shake))
                        dy = float(rng.uniform(-shake, shake))
                    frame = ops.transform(base, zoom=zoom, dx=dx, dy=dy)

                    if mapping.get("mids") == "color_temp":
                        frame = ops.hue(frame, (analysis.at("mids", t) - 0.5) * 60.0)
                    if mapping.get("highs") == "particles":
                        highs = analysis.at("highs", t)
                        for _ in range(3):
                            cx = float(rng.uniform(0, args.width))
                            cy = float(rng.uniform(0, args.height))
                            frame = ops.blob(frame, cx, cy, 12.0, (180, 220, 255), highs)

                    if cfg["velocity"]:
                        onset = analysis.recent_onset(t)
                        if onset is not None:
                            strength = min(1.0, onset[1])
                            frames = 6 - 4 * strength
                            dt = t - onset[0]
                            if dt < frames / args.fps and state["prev_image"] is not None:
                                a = min(1.0, dt / max(1e-3, frames / args.fps))
                                frame = (1 - a) * state["prev_image"] + a * frame
                    else:
                        energy = analysis.at("rms", t)
                        if energy < 0.3 and state["prev_image"] is not None:
                            dt = t - state.get("shot_time", t)
                            if dt < 0.5:
                                a = dt / 0.5
                                frame = (1 - a) * state["prev_image"] + a * frame

                    offbeat = cfg["offbeat"]
                    if offbeat:
                        interval = 60.0 / analysis.tempo
                        off_time = t - since - interval / 2
                        if 0 <= t - off_time < 0.06:
                            if offbeat > 0 and state.get("prev_frame") is not None and t - off_time < offbeat / args.fps:
                                frame = state["prev_frame"]
                            else:
                                zoom_fix = -0.01 * offbeat
                                frame = ops.transform(frame, zoom=1.0 + zoom_fix)
                state["prev_frame"] = frame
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
