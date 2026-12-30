# Betamorph Visuals — make_video.py

Makes a beat-synced music video from a song and a folder of artwork images.

- Analyzes the song with **librosa** (detects BPM, beats, and percussive onsets).
- Shows your artwork images, changing them along the beat.
- Pulses zoom on each beat, slowly zooms within each image, and flashes brightness on drum hits.
- Outputs **MP4 (H.264 + AAC), 1280x720, 30 fps**, with your original audio.

Everything runs locally on your PC. No internet services, no accounts, no costs.

## What you need

- Python 3.10+ with `numpy`, `librosa`, and `soundfile`
- `ffmpeg` on your PATH

Your PC may already have these (the AEON music-video script uses the same tools).
If something is missing, install it once:

```powershell
py -m pip install numpy librosa soundfile
```

If `ffmpeg` is missing:

```powershell
winget install Gyan.FFmpeg
```

Then close and reopen PowerShell.

## Quick test (30 seconds)

```powershell
python make_video.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art\Betamorph Logo Related" --out "C:\BetamorphLocal\leave2_test.mp4" --duration 30
```

## Full song

```powershell
python make_video.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art\Betamorph Logo Related" --out "C:\BetamorphLocal\leave2_video.mp4"
```

A full song takes a few minutes to render. Progress is printed while it works.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--beats-per-image` | 4 | How many beats each artwork image stays on screen |
| `--pulse` | 0.10 | Zoom pulse strength on each beat |
| `--drift` | 0.12 | Slow zoom growth within each image |
| `--start` | 0 | Start time in seconds |
| `--duration` | whole song | Render length in seconds |
| `--width` / `--height` | 1280x720 | Output resolution |
| `--fps` | 30 | Output frame rate |

## Example: slow, calm version

```powershell
python make_video.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art\Betamorph Logo Related" --out "C:\BetamorphLocal\leave2_calm.mp4" --beats-per-image 8 --pulse 0.04 --drift 0.05
```

## Chopping videos into clips

`slice_video.py` cuts a video into separate MP4 clips.

Split a video into equal parts:

```powershell
python slice_video.py --input "C:\path\to\video.mp4" --out-folder "C:\BetamorphLocal\clips" --parts 6
```

Cut one custom clip (starts at 10s, lasts 5s):

```powershell
python slice_video.py --input "C:\path\to\video.mp4" --out-folder "C:\BetamorphLocal\clips" --start 10 --duration 5
```

## Notes

- Images are sorted by file name, so `01_...png` appears first, then `02_...png`, and so on.
- Images are scaled to fit and then cropped full-frame by the zoom effect.
- Still images can pulse and change on the beat, but they cannot create new character movement. Real character motion needs real video clips as input.
