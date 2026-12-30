"""Shared engine for the 20 audio-reactive effect scripts.

Each tech_XX_*.py script calls run("effect_key") and renders a video where
one audio-reactive effect is applied to a folder of artwork images.

These are full-frame interpretations for still images: "character motion"
becomes image motion. Some original intents (e.g. limb animation) need real
video footage and are approximated here.
"""

import argparse
import bisect
import os
import subprocess
import sys
import tempfile

import numpy as np
import librosa
from scipy import ndimage

from make_video import (
    find_ffmpeg,
    list_images,
    prepare_audio,
    load_image,
)

SR = 22050
HOP = 512


def normalize(x, lo=5.0, hi=98.5):
    x = np.asarray(x, dtype=np.float64)
    if x.size == 0:
        return x
    a, b = np.percentile(x, lo), np.percentile(x, hi)
    if b - a < 1e-9:
        return np.zeros_like(x)
    return np.clip((x - a) / (b - a), 0.0, 1.0)


class Analysis:
    def __init__(self, wav, fps):
        self.fps = fps
        self.y, self.sr = librosa.load(wav, sr=SR, mono=True)
        self.duration = float(librosa.get_duration(y=self.y, sr=self.sr))
        self.stereo, _ = librosa.load(wav, sr=SR, mono=False)
        if self.stereo.ndim == 1:
            self.stereo = np.vstack([self.stereo, self.stereo])
        elif self.stereo.shape[0] == 1:
            self.stereo = np.vstack([self.stereo[0], self.stereo[0]])

        tempo, beat_frames = librosa.beat.beat_track(y=self.y, sr=self.sr)
        self.tempo = float(np.atleast_1d(tempo)[0])
        self.beat_times = librosa.frames_to_time(beat_frames, sr=self.sr)
        if len(self.beat_times) == 0:
            self.tempo = 120.0
            self.beat_times = np.arange(0.0, self.duration, 60.0 / self.tempo)
        self.beat_times = [float(t) for t in self.beat_times]
        self.downbeats = self.beat_times[::4]

        onset_env = librosa.onset.onset_strength(y=self.y, sr=self.sr, hop_length=HOP)
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=onset_env, sr=self.sr, hop_length=HOP, backtrack=False
        )
        self.onset_times = [float(t) for t in librosa.frames_to_time(onset_frames, sr=self.sr, hop_length=HOP)]
        self.onset_strengths = [float(onset_env[f]) for f in onset_frames]
        self.onset_env = onset_env

        S = np.abs(librosa.stft(self.y, n_fft=2048, hop_length=HOP))
        freqs = librosa.fft_frequencies(sr=self.sr, n_fft=2048)
        self.feat_times = librosa.times_like(S, sr=self.sr, hop_length=HOP)
        power = S ** 2

        def band(lo_hz, hi_hz):
            idx = (freqs >= lo_hz) & (freqs < hi_hz)
            return power[idx].mean(axis=0) if idx.any() else np.zeros(S.shape[1])

        self.sub = normalize(band(20, 60))
        self.bass = normalize(band(60, 250))
        self.mids = normalize(band(250, 2000))
        self.highs = normalize(band(2000, 12000))
        self.rms = normalize(librosa.feature.rms(y=self.y, frame_length=2048, hop_length=HOP)[0])
        self.flux = normalize(onset_env)
        self.centroid = normalize(librosa.feature.spectral_centroid(S=S, sr=self.sr)[0])

        self.root_hz = self._root_frequency(freqs, power)
        self.diff_hz = self._difference_frequency()
        self.pan = [self._onset_pan(t) for t in self.onset_times]
        self.waveform = self.y

    def _root_frequency(self, freqs, power):
        idx = (freqs >= 20) & (freqs <= 200)
        if not idx.any():
            return 110.0
        avg = power[idx].mean(axis=1)
        return float(freqs[idx][int(np.argmax(avg))])

    def _difference_frequency(self):
        idx = (librosa.fft_frequencies(sr=self.sr, n_fft=2048) >= 20) & (
            librosa.fft_frequencies(sr=self.sr, n_fft=2048) <= 200
        )
        S = np.abs(librosa.stft(self.y, n_fft=2048, hop_length=HOP))
        env = S[idx].sum(axis=0)
        env = env - env.mean()
        if env.size < 64 or np.std(env) < 1e-6:
            return None
        spectrum = np.abs(np.fft.rfft(env))
        freqs = np.fft.rfftfreq(env.size, d=HOP / self.sr)
        mask = (freqs >= 0.5) & (freqs <= 8.0)
        if not mask.any():
            return None
        masked = np.where(mask, spectrum, 0.0)
        peak = float(freqs[int(np.argmax(masked))])
        if masked.max() < 0.25 * spectrum.max():
            return None
        return peak

    def _onset_pan(self, t):
        center = int(t * self.sr)
        half = int(0.05 * self.sr)
        a = max(0, center - half)
        b = min(self.stereo.shape[1], center + half)
        if b <= a:
            return 0.0
        left = float(np.sqrt(np.mean(self.stereo[0, a:b] ** 2)))
        right = float(np.sqrt(np.mean(self.stereo[1, a:b] ** 2)))
        total = left + right
        if total < 1e-6:
            return 0.0
        return float(np.clip((right - left) / total, -1.0, 1.0))

    def at(self, name, t):
        arr = getattr(self, name)
        times = self.feat_times
        if t <= times[0]:
            return float(arr[0])
        if t >= times[-1]:
            return float(arr[-1])
        return float(np.interp(t, times, arr))

    def beat_info(self, t):
        times = self.beat_times
        i = bisect.bisect_right(times, t) - 1
        if i < 0:
            return 0.0, 0.0, 1.0 / max(self.tempo / 60.0, 0.1), 0
        start = times[i]
        end = times[i + 1] if i + 1 < len(times) else start + 60.0 / self.tempo
        span = max(1e-3, end - start)
        phase = min(1.0, max(0.0, (t - start) / span))
        since = t - start
        until = max(0.0, end - t)
        return phase, since, until, i

    def next_downbeat(self, t):
        for d in self.downbeats:
            if d > t:
                return d
        return None

    def last_downbeat(self, t):
        last = None
        for d in self.downbeats:
            if d <= t:
                last = d
            else:
                break
        return last

    def recent_onset(self, t, window=0.4):
        i = bisect.bisect_right(self.onset_times, t) - 1
        if i < 0 or t - self.onset_times[i] > window:
            return None
        return self.onset_times[i], self.onset_strengths[i], self.pan[i] if i < len(self.pan) else 0.0


class FrameOps:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cache = {}

    def indices(self, zoom, dx=0.0, dy=0.0):
        key = (round(zoom, 3), round(dx, 1), round(dy, 1))
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        z = max(1.0, min(zoom, 4.0))
        w, h = self.width, self.height
        crop_w, crop_h = w / z, h / z
        x0 = (w - crop_w) / 2 + dx
        y0 = (h - crop_h) / 2 + dy
        xs = np.clip((x0 + np.arange(w) * crop_w / w).astype(np.int32), 0, w - 1)
        ys = np.clip((y0 + np.arange(h) * crop_h / h).astype(np.int32), 0, h - 1)
        self.cache[key] = (ys, xs)
        if len(self.cache) > 512:
            self.cache.clear()
        return ys, xs

    def transform(self, base, zoom=1.0, dx=0.0, dy=0.0, rot=0.0):
        if abs(rot) > 0.01:
            base = ndimage.rotate(base, rot, axes=(0, 1), order=1, mode="nearest")
        ys, xs = self.indices(zoom, dx, dy)
        return base[ys][:, xs]

    def hue(self, frame, degrees):
        if abs(degrees) < 0.01:
            return frame
        theta = np.deg2rad(degrees)
        c, s = np.cos(theta), np.sin(theta)
        yiq = np.array([[0.299, 0.587, 0.114], [0.596, -0.274, -0.322], [0.211, -0.523, 0.312]])
        rot = np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
        matrix = np.linalg.inv(yiq) @ rot @ yiq
        return frame @ matrix.T

    def grain(self, frame, amount, rng):
        if amount <= 0:
            return frame
        noise = rng.normal(0.0, amount * 255.0, frame.shape[:2])[..., None]
        return frame + noise

    def chromatic(self, frame, shift):
        if abs(shift) < 0.5:
            return frame
        out = frame.copy()
        s = int(round(shift))
        out[..., 0] = np.roll(frame[..., 0], s, axis=1)
        out[..., 2] = np.roll(frame[..., 2], -s, axis=1)
        return out

    def blob(self, frame, cx, cy, sigma, color, intensity):
        h, w = frame.shape[:2]
        yy, xx = np.mgrid[0:h, 0:w]
        g = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sigma * sigma)))
        return frame + g[..., None] * (np.array(color, dtype=np.float32) * intensity)


def ease_in_quart(x):
    return x ** 4


def ease_out_quad(x):
    return 1 - (1 - x) ** 2


def make_context(analysis, args, t, frame_idx, base):
    phase, since, until, beat_idx = analysis.beat_info(t)
    recent = analysis.recent_onset(t)
    return {
        "t": t,
        "frame_idx": frame_idx,
        "fps": args.fps,
        "base": base,
        "phase": phase,
        "since_beat": since,
        "until_beat": until,
        "beat_idx": beat_idx,
        "rms": analysis.at("rms", t),
        "sub": analysis.at("sub", t),
        "bass": analysis.at("bass", t),
        "mids": analysis.at("mids", t),
        "highs": analysis.at("highs", t),
        "flux": analysis.at("flux", t),
        "centroid": analysis.at("centroid", t),
        "onset": recent,
        "analysis": analysis,
        "args": args,
    }


def effect_drift_snap(base, ctx, state, ops):
    analysis = ctx["analysis"]
    last = analysis.last_downbeat(ctx["t"])
    if last is None:
        return base
    bar = max(0.1, 4 * 60.0 / analysis.tempo)
    p = min(1.0, (ctx["t"] - last) / bar)
    return ops.transform(base, rot=2.0 * p)


def effect_anticipation_zoom(base, ctx, state, ops):
    analysis = ctx["analysis"]
    nxt = analysis.next_downbeat(ctx["t"])
    if nxt is None:
        return base
    window = 5.0 / ctx["fps"]
    start = nxt - window
    if start <= ctx["t"] <= nxt:
        p = (ctx["t"] - start) / window
        return ops.transform(base, zoom=1.0 + 0.015 * ease_in_quart(p))
    return base


def effect_rest_freeze(base, ctx, state, ops):
    if ctx["flux"] < 0.02 and ctx["onset"] is None:
        if state.get("prev") is not None:
            return state["prev"]
    state["prev"] = base
    return base


def effect_tempo_wobble(base, ctx, state, ops):
    analysis = ctx["analysis"]
    intervals = np.diff(analysis.beat_times) if len(analysis.beat_times) > 1 else np.array([0.5])
    drift = min(1.0, float(np.std(intervals)) * 20.0)
    rot = 0.3 * np.sin(2 * np.pi * ctx["phase"]) * drift
    return ops.transform(base, rot=rot)


def effect_plateau_hold(base, ctx, state, ops):
    flux = ctx["flux"]
    state.setdefault("flux_history", []).append(flux)
    history = state["flux_history"][-10:]
    stable = len(history) >= 5 and float(np.std(history)) < 0.02 and flux < 0.1
    if stable and ctx["onset"] is None:
        if state.get("prev") is not None:
            return state["prev"]
    state["prev"] = base
    return base


def effect_pan_push(base, ctx, state, ops):
    onset = ctx["onset"]
    if onset is None:
        return base
    t_on, strength, pan = onset
    if abs(pan) < 0.3:
        return base
    dt = ctx["t"] - t_on
    decay = np.exp(-dt / (4.0 / ctx["fps"]))
    dx = -np.sign(pan) * 3.0 * decay
    return ops.transform(base, dx=dx)


def effect_tilt_position(base, ctx, state, ops):
    target = np.clip((ctx["highs"] - ctx["bass"]) * 24.0 - 12.0, -12.0, 12.0)
    value = state.get("y", target)
    value = value + 0.3 * (target - value)
    state["y"] = value
    return ops.transform(base, dy=-value)


def effect_negative_space(base, ctx, state, ops):
    h, w = base.shape[:2]
    gray = base.mean(axis=2)
    quadrants = [gray[: h // 2, : w // 2], gray[: h // 2, w // 2 :], gray[h // 2 :, : w // 2], gray[h // 2 :, w // 2 :]]
    variances = [float(q.var()) for q in quadrants]
    idx = int(np.argmin(variances))
    cx = (idx % 2) * w / 2 + w / 4
    cy = (idx // 2) * h / 2 + h / 4
    intensity = 0.4 + 0.6 * ctx["highs"]
    return ops.blob(base, cx, cy, min(h, w) / 8.0, (255, 220, 120), intensity)


def effect_onset_mass(base, ctx, state, ops):
    onset = ctx["onset"]
    if onset is None:
        return base
    t_on, strength, _ = onset
    dt = ctx["t"] - t_on
    amplitude = 0.05 + 0.15 * min(1.0, strength)
    period = 0.5 - 0.35 * min(1.0, strength)
    tau = 0.4 - 0.3 * min(1.0, strength)
    scale = 1.0 + amplitude * np.exp(-dt / tau) * np.cos(2 * np.pi * dt / period)
    return ops.transform(base, zoom=scale)


def effect_sustain_decay(base, ctx, state, ops):
    bass = ctx["bass"]
    tau_frames = 4 + 20 * bass
    tau = tau_frames / ctx["fps"]
    value = state.get("v", bass)
    value = value + (1 - np.exp(-1.0 / max(tau, 1e-3))) * (bass - value)
    state["v"] = value
    return ops.transform(base, zoom=1.0 + 0.10 * value)


def effect_cluster_lurch(base, ctx, state, ops):
    analysis = ctx["analysis"]
    t = ctx["t"]
    recent = [ot for ot in analysis.onset_times if 0 <= t - ot <= 0.05]
    if len(recent) >= 2:
        dt = t - max(recent)
        decay = np.exp(-dt / 0.15)
        return ops.transform(base, dx=3.5 * decay, dy=3.5 * decay)
    onset = ctx["onset"]
    if onset is not None:
        dt = t - onset[0]
        decay = np.exp(-dt / 0.1)
        return ops.transform(base, dx=1.5 * decay)
    return base


def effect_flux_grain(base, ctx, state, ops):
    rng = state.setdefault("rng", np.random.default_rng(7))
    amount = 0.12 * ctx["flux"]
    return ops.grain(base, amount, rng)


def effect_chromatic_vector(base, ctx, state, ops):
    onset = ctx["onset"]
    if onset is None:
        return base
    t_on, strength, pan = onset
    dt = ctx["t"] - t_on
    decay = np.exp(-dt / (5.0 / ctx["fps"]))
    direction = np.sign(pan) if abs(pan) > 0.2 else 1.0
    shift = 1.5 * decay * direction
    return ops.chromatic(base, shift)


def effect_root_color(base, ctx, state, ops):
    analysis = ctx["analysis"]
    root = analysis.root_hz or 110.0
    hue = (np.log2(root / 55.0) * 60.0) % 360.0
    drift = (ctx["mids"] - 0.5) * 10.0
    return ops.hue(base, hue + drift)


def effect_phrase_drift(base, ctx, state, ops):
    analysis = ctx["analysis"]
    beat_idx = ctx["beat_idx"]
    phrase_pos = (beat_idx % 16) / 16.0
    rot = 2.0 * phrase_pos
    onset = ctx["onset"]
    dx = 0.0
    if onset is not None and ctx["since_beat"] < 1.0 / ctx["fps"] * 1.5 and onset[1] > 0.6:
        dx = 4.0
    return ops.transform(base, rot=rot, dx=dx)


def effect_adaptive_threshold(base, ctx, state, ops):
    target = 0.1 + 0.5 * ctx["rms"]
    value = state.get("threshold", target)
    rate = 1.0 / 2.0 if target > value else 1.0 / 6.0
    value = value + rate / ctx["fps"] * (target - value)
    value = float(np.clip(value, 0.1, 0.6))
    state["threshold"] = value
    onset = ctx["onset"]
    if onset is not None and onset[1] >= value:
        dt = ctx["t"] - onset[0]
        flash = np.exp(-dt / 0.08)
        return ops.transform(base, zoom=1.0 + 0.08 * flash)
    return base


def effect_phase_opacity(base, ctx, state, ops):
    alpha = 0.94 + 0.06 * np.sin(2 * np.pi * (ctx["phase"] + 0.25))
    return base * alpha


def effect_diff_pulse(base, ctx, state, ops):
    diff = ctx["analysis"].diff_hz
    if diff is None or not (0.5 <= diff <= 8.0):
        return base
    scale = 1.0 + 0.005 * np.sin(2 * np.pi * diff * ctx["t"])
    return ops.transform(base, zoom=scale)


def effect_waveform_easing(base, ctx, state, ops):
    analysis = ctx["analysis"]
    t = ctx["t"]
    i = bisect.bisect_right(analysis.onset_times, t) - 1
    if i < 0 or i + 1 >= len(analysis.onset_times):
        return ops.transform(base, zoom=1.0 + 0.05 * ease_out_quad(ctx["phase"]))
    start, end = analysis.onset_times[i], analysis.onset_times[i + 1]
    a = int(start * analysis.sr)
    b = min(len(analysis.waveform), int(end * analysis.sr))
    segment = np.abs(analysis.waveform[a:b])
    if segment.size < 32 or segment.std() < 1e-4:
        p = ease_out_quad(ctx["phase"])
    else:
        envelope = ndimage.uniform_filter1d(segment, size=64)
        envelope = envelope / (envelope.max() + 1e-9)
        pos = min(envelope.size - 1, int(ctx["phase"] * envelope.size))
        p = float(envelope[pos])
    return ops.transform(base, zoom=1.0 + 0.08 * p)


def effect_ghost_echo(base, ctx, state, ops):
    analysis = ctx["analysis"]
    last = analysis.last_downbeat(ctx["t"])
    if last is not None and abs(ctx["t"] - last) < 1.0 / ctx["fps"] * 1.5:
        state["ghost"] = base.copy()
        state["ghost_time"] = ctx["t"]
    ghost = state.get("ghost")
    if ghost is None:
        return base
    delay = ctx["t"] - state.get("ghost_time", 0.0)
    if delay < 2.0 / ctx["fps"]:
        return base
    shifted = np.roll(ghost, 1, axis=1)
    return 0.7 * base + 0.3 * shifted


EFFECTS = {
    "drift_snap": effect_drift_snap,
    "anticipation_zoom": effect_anticipation_zoom,
    "rest_freeze": effect_rest_freeze,
    "tempo_wobble": effect_tempo_wobble,
    "plateau_hold": effect_plateau_hold,
    "pan_push": effect_pan_push,
    "tilt_position": effect_tilt_position,
    "negative_space": effect_negative_space,
    "onset_mass": effect_onset_mass,
    "sustain_decay": effect_sustain_decay,
    "cluster_lurch": effect_cluster_lurch,
    "flux_grain": effect_flux_grain,
    "chromatic_vector": effect_chromatic_vector,
    "root_color": effect_root_color,
    "phrase_drift": effect_phrase_drift,
    "adaptive_threshold": effect_adaptive_threshold,
    "phase_opacity": effect_phase_opacity,
    "diff_pulse": effect_diff_pulse,
    "waveform_easing": effect_waveform_easing,
    "ghost_echo": effect_ghost_echo,
}


def run(key):
    parser = argparse.ArgumentParser(description=f"Audio-reactive effect: {key}")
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
    print(f"Found {len(images)} artwork images. Effect: {key}")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav = prepare_audio(ffmpeg, args.audio, tmpdir)
        analysis = Analysis(wav, args.fps)
        print(f"Audio: {analysis.duration:.2f}s | Tempo: {analysis.tempo:.2f} BPM | Root: {analysis.root_hz} Hz | Diff: {analysis.diff_hz}")

        start = max(0.0, args.start)
        end = analysis.duration if args.duration is None else min(analysis.duration, start + args.duration)
        total_frames = int(round((end - start) * args.fps))
        ops = FrameOps(args.width, args.height)
        effect = EFFECTS[key]
        state = {}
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
                frame = effect(base, ctx, state, ops)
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
