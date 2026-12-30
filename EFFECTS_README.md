# 20 Audio-Reactive Effect Scripts

Each `tech_XX_*.py` script renders a video from a **song + artwork folder** with
one audio-reactive effect applied. All 20 share `effects_engine.py` — keep that
file in the same folder as the scripts.

## Usage

```powershell
python tech_01_drift_snap.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art" --out "C:\BetamorphLocal\tech01.mp4" --duration 30
```

Remove `--duration 30` to render the full song. Other options: `--fps`,
`--width`, `--height`, `--beats-per-image`, `--start`.

## The 20 scripts

| # | Script | Effect |
|---|---|---|
| 1 | `tech_01_drift_snap.py` | Drifts behind between hits, snaps on the downbeat |
| 2 | `tech_02_anticipation_zoom.py` | Small zoom-in completes exactly on the downbeat |
| 3 | `tech_03_rest_freeze.py` | Freezes all motion during rests/silence |
| 4 | `tech_04_tempo_wobble.py` | Subtle rotational wobble from measured tempo drift |
| 5 | `tech_05_plateau_hold.py` | Holds frame while spectrum stays narrow |
| 6 | `tech_06_pan_push.py` | Panned transients push image opposite direction |
| 7 | `tech_07_tilt_position.py` | Bass = lower, treble = higher vertical position |
| 8 | `tech_08_negative_space.py` | Glowing element placed in the emptiest quadrant |
| 9 | `tech_09_onset_mass.py` | Heavy kicks move with mass; light hats are instant |
| 10 | `tech_10_sustain_decay.py` | Motion decay follows bass sustain |
| 11 | `tech_11_cluster_lurch.py` | Transients within 50ms combine into one diagonal lurch |
| 12 | `tech_12_flux_grain.py` | Film grain intensity follows spectral flux |
| 13 | `tech_13_chromatic_vector.py` | RGB split direction follows stereo pan |
| 14 | `tech_14_root_color.py` | Bass root frequency mapped to hue |
| 15 | `tech_15_phrase_drift.py` | Slow rotation per 4-bar phrase, jumps on accents |
| 16 | `tech_16_adaptive_threshold.py` | Onset threshold adapts to loudness |
| 17 | `tech_17_phase_opacity.py` | Gentle opacity breathing with beat phase |
| 18 | `tech_18_diff_pulse.py` | Slow scale pulse from bass envelope beating |
| 19 | `tech_19_waveform_easing.py` | Easing curve shaped by the actual waveform |
| 20 | `tech_20_ghost_echo.py` | Faded afterimage trails on each downbeat |

## Notes and limitations

- These are **full-frame interpretations for still images**: "character motion"
  becomes image motion (zoom, pan, rotation, color, grain, ghosting).
- The original intent of some techniques was character limb/body animation;
  that requires real video clips of the character, not still pictures.
- `#18 diff_pulse` is only active when a bass envelope beat (0.5–8 Hz) is detected.
- `#6 pan_push` and `#13 chromatic_vector` need **stereo** audio to detect panning;
  with mono audio they fall back to a default direction.
- All 20 scripts were tested end-to-end on a synthetic track and produce valid MP4s.
