# Betamorph Visuals — Project Plan

## Goal

Build a local tool that turns a song plus a folder of artwork images into a
beat-synced MP4 music video, running entirely on the user's Windows PC.
No paid services, accounts, or AI generation credits required.

## Locked decisions

- **Song:** `C:\BetamorphLocal\assets\audio\leave2.mp3` (about 4 minutes; detected ~123 BPM)
- **Artwork:** `C:\BetamorphLocal\assets\art\Betamorph Logo Related` (86 images)
- **Tool:** `make_video.py` — Python + numpy + librosa + ffmpeg (already installed on the PC)
- **Delivery:** GitHub repository `NuBuddha22/betamorph-visuals`
- **Output:** MP4, H.264 video + AAC audio, 1280x720, 30 fps, original audio preserved

## Plan and progress

1. [x] Lock inputs (song + artwork folder)
2. [x] Build first version of the tool and test it end-to-end
       (beat detection, image cycling, zoom pulses, brightness flashes, MP4 validation)
3. [x] Deliver the tool to the GitHub repository
4. [ ] First test render on the user's PC — 30-second test producing `leave2_test.mp4` (in progress)
5. [ ] User watches the result and gives feedback on the look
6. [ ] Add features one at a time, only after each previous step works
       (candidate ideas: energy-based cutting, color variants, different effects)

## How to run

See `README.md`. Quick test:

```powershell
cd "C:\BetamorphLocal\betamorph-visuals-main"
python make_video.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art\Betamorph Logo Related" --out "C:\BetamorphLocal\leave2_test.mp4" --duration 30
```

Full song: same command without `--duration 30`, output `leave2_video.mp4`.

## Known limitations

- Still images can pulse, zoom, and change on the beat, but they cannot create
  new character movement. Real character motion requires real video clips as input.
- Full-song renders take a few minutes; progress is printed while rendering.
