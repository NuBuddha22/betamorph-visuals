# 20 Style Preset Scripts

Each `style_XX_*.py` script renders a video from a **song + artwork folder**
using one complete style preset: cutting density, spectral band mapping,
phrase-level modes, velocity coupling, and off-beat breathing.

## Requirements

Keep these files in the same folder:

- `style_engine.py` — shared style engine
- `effects_engine.py` — shared audio analysis and frame effects (dependency)
- `make_video.py` — image loading helpers (dependency)

## Usage

```powershell
python style_06_standard_drop.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art" --out "C:\BetamorphLocal\standard_drop.mp4" --duration 30
```

Remove `--duration 30` to render the full song. Options: `--fps`, `--width`,
`--height`, `--start`.

## The 20 styles

| # | Script | Preset |
|---|---|---|
| 1 | `style_01_documentary_pulse.py` | Subtle cinematic pulse |
| 2 | `style_02_slow_burn_into_drop.py` | Slow build into the drop |
| 3 | `style_03_minimal_bass_only.py` | Minimal, bass-only motion |
| 4 | `style_04_breathing_room.py` | Calm with breathing room |
| 5 | `style_05_ghost_cuts.py` | Freeze-hold cuts |
| 6 | `style_06_standard_drop.py` | Standard drop (recommended baseline) |
| 7 | `style_07_staccato.py` | Rapid staccato cuts |
| 8 | `style_08_tonal_shift.py` | Color and particle shifts |
| 9 | `style_09_pulse_and_snap.py` | Pulse and snap editing |
| 10 | `style_10_layered_response.py` | Layered bass/mids/highs response |
| 11 | `style_11_full_throttle.py` | Full throttle, rapid cuts |
| 12 | `style_12_strobe_edge.py` | Strobe-edge aggressive cuts |
| 13 | `style_13_chaos_build.py` | Chaos building into drop |
| 14 | `style_14_impact_frames.py` | Impact-frame editing |
| 15 | `style_15_full_spectrum.py` | Full spectrum response |
| 16 | `style_16_reverse_breath.py` | Zoom IN on the off-beat |
| 17 | `style_17_half_time_feel.py` | Long half-time breaths |
| 18 | `style_18_tonal_strobe.py` | Tonal strobe editing |
| 19 | `style_19_asymmetric.py` | Asymmetric phrase modes |
| 20 | `style_20_full_stack_aggressive.py` | Full stack, aggressive |

## Notes

- Full-frame interpretations for still images; real character animation needs
  real video clips.
- All 20 styles were tested end-to-end on a synthetic track and produce valid MP4s.
- For a baseline, try `#6 Standard drop`, then compare `#12 Strobe edge` and
  `#20 Full stack` for contrast.
