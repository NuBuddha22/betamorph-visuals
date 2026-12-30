"""Technique 5: Spectral plateau hold.

Holds the frame while the spectrum stays narrow, releases on onset.

Run:
    python tech_05_plateau_hold.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("plateau_hold")
