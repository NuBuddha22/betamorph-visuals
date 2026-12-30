# 60 Concept Scripts

Each `concept_XX_*.py` script renders a video from a **song + artwork folder**
using a combination of canvas, color, motion, texture, hit, rest, rhythm, and
overlay operations driven by the song. These come from the extended idea list
(letterbox/iris, spectrogram overlays, waveform wipes, inverse impacts,
triptychs, pixelation, trails, reverse phrases, and more).

## Requirements

Keep these files in the same folder:

- `concept_engine.py` — shared concept engine
- `effects_engine.py` — shared audio analysis and frame effects (dependency)
- `make_video.py` — image loading helpers (dependency)

## Usage

```powershell
python concept_02_spectral_triptych.py --audio "C:\BetamorphLocal\assets\audio\leave2.mp3" --art "C:\BetamorphLocal\assets\art" --out "C:\BetamorphLocal\triptych.mp4" --duration 30
```

Remove `--duration 30` to render the full song. Options: `--fps`, `--width`,
`--height`, `--start`.

## The 60 concepts

```
concept_01_silence_cuts.py            concept_31_stroboscopic_blend.py
concept_02_spectral_triptych.py       concept_32_tresillo_drop.py
concept_03_waveform_wipes.py          concept_33_reverse_phrase.py
concept_04_inverse_impacts.py         concept_34_resolution_breathing.py
concept_05_timbre_match_cuts.py       concept_35_solid_color_rests.py
concept_06_reverse_breakdowns.py      concept_36_motion_trail_gate.py
concept_07_changing_canvas.py         concept_37_focus_pump.py
concept_08_spectrogram_double_exposure.py  concept_38_crop_rhythm.py
concept_09_syncopated_frame_rate.py   concept_39_spectral_negative.py
concept_10_stereo_split.py            concept_40_frame_rate_rhythm.py
concept_11_focus_rack_edit.py         concept_41_audio_reactive_collage.py
concept_12_spectral_pixel_density.py  concept_42_exposure_breath.py
concept_13_snare_negative.py          concept_43_chromatic_bands.py
concept_14_trail_gate.py              concept_44_interpolation_ramp.py
concept_15_root_note_color_cards.py   concept_45_luma_collage.py
concept_16_exposure_ducking.py        concept_46_polar_warp.py
concept_17_band_to_channel.py         concept_47_match_cuts.py
concept_18_motion_resolution_ramp.py  concept_48_anamorphic_breath.py
concept_19_luma_key_collage.py        concept_49_dynamic_iris.py
concept_20_polar_phrase_warp.py       concept_50_spectral_split_screen.py
concept_21_match_color_cuts.py        concept_51_waveform_overlay.py
concept_22_letterbox_iris.py          concept_52_spectrogram_morph.py
concept_23_anamorphic_pillarbox.py    concept_53_onset_inverse_flash.py
concept_24_onset_negative.py          concept_54_dynamic_frame_stutter.py
concept_25_palette_swap.py            concept_55_timbre_cuts.py
concept_26_dynamic_vignette.py        concept_56_time_remap.py
concept_27_sidechain_duck.py          concept_57_audio_texture.py
concept_28_channel_separation.py      concept_58_dynamic_crop.py
concept_29_spectrogram_background.py  concept_59_stereo_width_visual.py
concept_30_waveform_mask_transitions.py  concept_60_silence_black_cuts.py
```

## Notes and limitations

- Full-frame interpretations for still images. Effects that originally meant
  video processing (reverse, temporal trails, frame interpolation) are
  approximated with image sequences and frame blending.
- Some concepts are variations of each other; they are separate ready-made
  scripts so you can A/B them.
- All 60 scripts were tested end-to-end on a synthetic track and produce valid
  MP4s. Together with the 20 technique and 20 style scripts, that is **100
  separate scripts**.
