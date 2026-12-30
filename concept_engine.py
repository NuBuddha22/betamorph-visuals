"""Shared engine for 60 concept scripts.

Each concept_XX_*.py script calls run_concept("key") and renders a video with
a combination of canvas, color, motion, texture, hit, rest, rhythm and overlay
operations driven by the song.
"""

import argparse
import bisect
import colorsys
import os
import subprocess
import sys
import tempfile

import numpy as np
import librosa
from scipy import ndimage

from make_video import find_ffmpeg, list_images, prepare_audio, load_image
from effects_engine import Analysis, FrameOps


def C(**kw):
    cfg = dict(cuts="beats", canvas=None, color=None, motion=None, overlay=None,
               texture=None, hits=None, rests=None, rhythm=None, reverse=False,
               anamorphic=False)
    cfg.update(kw)
    return cfg


CONCEPTS = {
    "silence_cuts": C(rests="black", color="mono", motion="push", cuts="phrase"),
    "spectral_triptych": C(overlay="triptych", cuts="phrase"),
    "waveform_wipes": C(overlay="waveform", cuts="novelty"),
    "inverse_impacts": C(hits="duck", color="mono", cuts="beats"),
    "timbre_match_cuts": C(cuts="novelty"),
    "reverse_breakdowns": C(reverse=True, cuts="phrase", color="mono"),
    "changing_canvas": C(canvas="cycle", cuts="phrase"),
    "spectrogram_double_exposure": C(overlay="spectrogram", cuts="beats"),
    "syncopated_frame_rate": C(rhythm="tresillo", color="mono"),
    "stereo_split": C(anamorphic=True, cuts="phrase"),
    "focus_rack_edit": C(texture="focus", cuts="phrase"),
    "spectral_pixel_density": C(texture="pixelate", cuts="phrase"),
    "snare_negative": C(hits="invert", color="mono", cuts="beats"),
    "trail_gate": C(texture="trails", cuts="phrase"),
    "root_note_color_cards": C(rests="color_card", cuts="phrase"),
    "exposure_ducking": C(hits="duck_continuous", cuts="beats"),
    "band_to_channel": C(color="band_channels", cuts="phrase"),
    "motion_resolution_ramp": C(rhythm="stutter", texture="focus", cuts="phrase"),
    "luma_key_collage": C(overlay="luma_key", cuts="phrase"),
    "polar_phrase_warp": C(motion="polar", cuts="phrase"),
    "match_color_cuts": C(cuts="novelty", color="palette"),
    "letterbox_iris": C(canvas="iris"),
    "anamorphic_pillarbox": C(canvas="2.39:1"),
    "onset_negative": C(hits="invert"),
    "palette_swap": C(color="palette"),
    "dynamic_vignette": C(texture="vignette"),
    "sidechain_duck": C(hits="duck_continuous"),
    "channel_separation": C(color="band_channels", anamorphic=True),
    "spectrogram_background": C(overlay="spectrogram_low"),
    "waveform_mask_transitions": C(overlay="waveform", cuts="novelty"),
    "stroboscopic_blend": C(texture="trails", hits="flash"),
    "tresillo_drop": C(rhythm="tresillo"),
    "reverse_phrase": C(reverse=True, cuts="phrase"),
    "resolution_breathing": C(texture="pixelate"),
    "solid_color_rests": C(rests="color_card"),
    "motion_trail_gate": C(texture="trails"),
    "focus_pump": C(texture="focus"),
    "crop_rhythm": C(canvas="cycle", cuts="phrase"),
    "spectral_negative": C(hits="invert", color="mono"),
    "frame_rate_rhythm": C(rhythm="stutter"),
    "audio_reactive_collage": C(overlay="triptych", cuts="phrase"),
    "exposure_breath": C(hits="duck_continuous", motion="push"),
    "chromatic_bands": C(color="band_channels"),
    "interpolation_ramp": C(texture="focus", rhythm="stutter"),
    "luma_collage": C(overlay="luma_key"),
    "polar_warp": C(motion="polar"),
    "match_cuts": C(cuts="phrase", color="palette"),
    "anamorphic_breath": C(anamorphic=True),
    "dynamic_iris": C(canvas="iris"),
    "spectral_split_screen": C(overlay="triptych", color="band_channels"),
    "waveform_overlay": C(overlay="waveform"),
    "spectrogram_morph": C(overlay="spectrogram"),
    "onset_inverse_flash": C(hits="invert"),
    "dynamic_frame_stutter": C(rhythm="stutter"),
    "timbre_cuts": C(cuts="novelty"),
    "time_remap": C(motion="speed_ramp"),
    "audio_texture": C(overlay="spectrogram", texture="grain"),
    "dynamic_crop": C(canvas="cycle"),
    "stereo_width_visual": C(anamorphic=True, color="band_channels"),
    "silence_black_cuts": C(rests="black", cuts="phrase"),
}


def resize_exact(frame, tw, th):
    tw = max(1, int(tw))
    th = max(1, int(th))
    ys = np.clip((np.arange(th) * frame.shape[0] / th).astype(np.int32), 0, frame.shape[0] - 1)
    xs = np.clip((np.arange(tw) * frame.shape[1] / tw).astype(np.int32), 0, frame.shape[1] - 1)
    return frame[ys][:, xs]


def blur(frame, sigma):
    return ndimage.gaussian_filter(frame, sigma=(sigma, sigma, 0))


def unsharp(frame, amount=1.5):
    return frame + amount * (frame - blur(frame, 2.0))


def pixelate(frame, factor):
    h, w = frame.shape[:2]
    factor = max(1, int(factor))
    small = resize_exact(frame, max(1, w // factor), max(1, h // factor))
    return resize_exact(small, w, h)


def letterbox(frame, aspect, width, height):
    tw, th = width, int(round(width / aspect))
    if th > height:
        th = height
        tw = int(round(height * aspect))
    resized = resize_exact(frame, tw, th)
    canvas = np.zeros((height, width, 3), dtype=frame.dtype)
    y0 = (height - th) // 2
    x0 = (width - tw) // 2
    canvas[y0:y0 + th, x0:x0 + tw] = resized
    return canvas


def triptych(frame):
    h, w = frame.shape[:2]
    pw = w // 3
    left = resize_exact(frame, pw, h)
    mid = resize_exact(blur(frame, 3.0), pw, h)
    right = resize_exact(unsharp(frame), w - 2 * pw, h)
    return np.concatenate([left, mid, right], axis=1)


def vignette(frame, strength):
    h, w = frame.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    mask = np.clip(1.0 - strength * np.clip(r - 0.4, 0, 1), 0, 1)
    return frame * mask[..., None]


def lens_warp(frame, amount=0.25):
    h, w = frame.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    dx, dy = xx - cx, yy - cy
    r2 = (dx ** 2 + dy ** 2) / max(1.0, (w / 2) ** 2 + (h / 2) ** 2)
    scale = 1.0 + amount * r2
    sx = np.clip((cx + dx * scale).astype(np.int32), 0, w - 1)
    sy = np.clip((cy + dy * scale).astype(np.int32), 0, h - 1)
    return frame[sy, sx]


def make_spectrogram_image(analysis, width, height):
    S = np.abs(librosa.stft(analysis.y, n_fft=2048, hop_length=512))
    spec = np.log1p(S)
    spec = (spec - spec.min()) / (spec.max() - spec.min() + 1e-9)
    spec = resize_exact(spec, width, height)
    rgb = np.stack([spec, spec ** 2, 1.0 - spec], axis=-1)
    return rgb * 255.0


def make_waveform_image(analysis, width, height):
    env = np.abs(analysis.waveform)
    env = resize_exact(env.reshape(1, -1), width, 1)[0]
    env = env / (env.max() + 1e-9)
    img = np.zeros((height, width, 3), dtype=np.float32)
    yy = np.arange(height)[:, None]
    half = env[None, :] * height / 2
    mask = np.abs(yy - height / 2) < half
    img[mask] = [120, 200, 255]
    return img


def novelty_cuts(analysis):
    cent = analysis.centroid
    times = analysis.feat_times
    cuts = [0.0]
    for i in range(1, len(cent)):
        if abs(cent[i] - cent[i - 1]) > 0.15:
            cuts.append(float(times[i]))
    merged = [cuts[0]]
    for c in cuts[1:]:
        if c - merged[-1] > 0.5:
            merged.append(c)
    merged.append(analysis.duration)
    return merged


def phrase_cuts(analysis):
    beats = analysis.beat_times
    cuts = [0.0]
    for i in range(16, len(beats), 16):
        cuts.append(beats[i])
    cuts.append(analysis.duration)
    return cuts


def beat_cuts(analysis):
    beats = analysis.beat_times
    cuts = [float(b) for b in beats[::4]]
    cuts.append(analysis.duration)
    return cuts


def run_concept(key):
    cfg = CONCEPTS[key]
    parser = argparse.ArgumentParser(description=f"Concept: {key}")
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
    print(f"Found {len(images)} artwork images. Concept: {key}")

    with tempfile.TemporaryDirectory() as tmpdir:
        wav = prepare_audio(ffmpeg, args.audio, tmpdir)
        analysis = Analysis(wav, args.fps)
        print(f"Audio: {analysis.duration:.2f}s | Tempo: {analysis.tempo:.2f} BPM")

        if cfg["cuts"] == "novelty":
            cuts = novelty_cuts(analysis)
        elif cfg["cuts"] == "phrase":
            cuts = phrase_cuts(analysis)
        else:
            cuts = beat_cuts(analysis)

        start = max(0.0, args.start)
        end = analysis.duration if args.duration is None else min(analysis.duration, start + args.duration)
        total_frames = int(round((end - start) * args.fps))
        ops = FrameOps(args.width, args.height)
        image_cache = {}
        state = {"prev_frame": None, "trail": None, "last_shot": -1}
        rng = np.random.default_rng(5)

        need_spec = cfg["overlay"] in ("spectrogram", "spectrogram_low", "luma_key")
        spec_img = make_spectrogram_image(analysis, args.width, args.height) if need_spec else None
        wave_img = make_waveform_image(analysis, args.width, args.height) if cfg["overlay"] == "waveform" else None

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
                shot_idx = max(0, bisect.bisect_right(cuts, t) - 1)
                n = len(images)
                image_idx = shot_idx % n
                if cfg["reverse"] and analysis.at("rms", t) < 0.4:
                    image_idx = n - 1 - image_idx
                if image_idx not in image_cache:
                    if len(image_cache) >= 6:
                        image_cache.clear()
                    image_cache[image_idx] = load_image(ffmpeg, images[image_idx], args.width, args.height).astype(np.float32)
                frame = image_cache[image_idx].copy()

                flux = analysis.at("flux", t)
                rms = analysis.at("rms", t)
                bass = analysis.at("bass", t)
                mids = analysis.at("mids", t)
                highs = analysis.at("highs", t)
                centroid = analysis.at("centroid", t)
                phase, since, until, beat_idx = analysis.beat_info(t)
                phrase = (beat_idx // 16) % 4

                if cfg["rests"] and flux < 0.05:
                    if cfg["rests"] == "black":
                        frame = np.zeros_like(frame)
                    elif cfg["rests"] == "color_card":
                        root = analysis.root_hz or 110.0
                        hue = ((np.log2(root / 55.0) * 60.0) % 360.0) / 360.0
                        r, g, b = colorsys.hsv_to_rgb(hue, 0.8, 0.6)
                        frame = np.zeros_like(frame) + np.array([r * 255, g * 255, b * 255], dtype=np.float32)
                    elif cfg["rests"] == "freeze" and state["prev_frame"] is not None:
                        frame = state["prev_frame"]

                if cfg["motion"] == "push":
                    frame = ops.transform(frame, zoom=1.0 + 0.10 * phrase / 4.0)
                elif cfg["motion"] == "speed_ramp":
                    frame = ops.transform(frame, zoom=1.0 + 0.15 * rms)
                elif cfg["motion"] == "polar":
                    frame = lens_warp(frame, 0.25 + 0.25 * phrase / 4.0)

                if cfg["anamorphic"]:
                    width = frame.shape[1]
                    squeeze = 1.0 + 0.2 * (analysis.pan[0] if analysis.pan else 0.0) + 0.2 * highs
                    frame = resize_exact(frame, max(1, int(width * squeeze)), frame.shape[0])
                    frame = resize_exact(frame, width, frame.shape[0] if False else frame.shape[0])
                    if frame.shape[0] != args.height:
                        frame = resize_exact(frame, width, args.height)

                if cfg["canvas"] == "cycle":
                    aspect = ["4:3", "16:9", "2.39:1"][phrase]
                    aspect = {"4:3": 4 / 3, "16:9": 16 / 9, "2.39:1": 2.39}[aspect]
                    frame = letterbox(frame, aspect, args.width, args.height)
                elif cfg["canvas"] == "iris":
                    aspect = 16 / 9 * (0.5 + 0.5 * rms)
                    frame = letterbox(frame, max(0.5, aspect), args.width, args.height)
                elif cfg["canvas"] == "2.39:1":
                    frame = letterbox(frame, 2.39, args.width, args.height)
                elif cfg["canvas"] == "4:3":
                    frame = letterbox(frame, 4 / 3, args.width, args.height)

                if cfg["color"] == "mono":
                    gray = frame.mean(axis=2, keepdims=True)
                    frame = np.repeat(gray, 3, axis=2)
                elif cfg["color"] == "palette":
                    frame = np.round(frame / 64.0) * 64.0
                    if since < 0.1:
                        frame = frame[..., ::-1]
                elif cfg["color"] == "band_channels":
                    frame = frame.copy()
                    frame[..., 0] *= 0.3 + 0.7 * bass
                    frame[..., 1] *= 0.3 + 0.7 * mids
                    frame[..., 2] *= 0.3 + 0.7 * highs

                if cfg["texture"] == "grain":
                    frame = frame + rng.normal(0, 12 * flux, frame.shape[:2])[..., None]
                elif cfg["texture"] == "pixelate":
                    flat = 1.0 - centroid
                    frame = pixelate(frame, 1 + int(8 * flat))
                elif cfg["texture"] == "focus":
                    if since < 0.15:
                        frame = blur(frame, 3.0)
                    else:
                        frame = unsharp(frame)
                elif cfg["texture"] == "trails":
                    if state["trail"] is None:
                        state["trail"] = frame.copy()
                    onset = analysis.recent_onset(t)
                    if onset is not None:
                        state["trail"] = frame.copy()
                    else:
                        state["trail"] = 0.85 * state["trail"] + 0.15 * frame
                    frame = np.maximum(frame, state["trail"] * 0.6)
                elif cfg["texture"] == "vignette":
                    frame = vignette(frame, 0.3 + 0.5 * (1 - rms))

                onset = analysis.recent_onset(t)
                if cfg["hits"] and onset is not None:
                    dt = t - onset[0]
                    if cfg["hits"] == "invert" and dt < 2.0 / args.fps:
                        frame = 255.0 - frame
                    elif cfg["hits"] == "duck" and dt < 0.12:
                        frame = frame * (1.0 - 0.6 * np.exp(-dt / 0.05))
                    elif cfg["hits"] == "flash" and dt < 0.1:
                        frame = frame * (1.0 + 0.4 * np.exp(-dt / 0.05))
                if cfg["hits"] == "duck_continuous":
                    frame = frame * (1.0 - 0.35 * bass)

                if cfg["rhythm"] == "tresillo":
                    pattern = [2, 3, 2]
                    hold = pattern[beat_idx % 3]
                    if since < hold / args.fps and state["prev_frame"] is not None:
                        frame = state["prev_frame"]
                elif cfg["rhythm"] == "stutter":
                    if beat_idx % 2 == 0 and since < 2.0 / args.fps and state["prev_frame"] is not None:
                        frame = state["prev_frame"]

                if cfg["overlay"] == "triptych":
                    frame = triptych(frame)
                elif cfg["overlay"] == "spectrogram":
                    alpha = 0.25 + 0.5 * flux
                    frame = (1 - alpha) * frame + alpha * spec_img
                elif cfg["overlay"] == "spectrogram_low":
                    frame = 0.7 * frame + 0.3 * spec_img
                elif cfg["overlay"] == "waveform":
                    frame = np.maximum(frame, wave_img * (0.4 + 0.6 * flux))
                elif cfg["overlay"] == "luma_key":
                    gray = frame.mean(axis=2, keepdims=True)
                    mask = np.clip((80.0 - gray) / 80.0, 0, 1)
                    frame = frame * (1 - mask) + spec_img * mask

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
