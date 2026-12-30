"""Technique 19: Waveform-shaped easing.

Uses the actual waveform shape between onsets as the easing curve.

Run:
    python tech_19_waveform_easing.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("waveform_easing")
