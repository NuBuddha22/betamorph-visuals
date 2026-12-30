"""Technique 9: Onset strength to motion mass.

Heavy kicks move with mass and overshoot; light hats are instant.

Run:
    python tech_09_onset_mass.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("onset_mass")
