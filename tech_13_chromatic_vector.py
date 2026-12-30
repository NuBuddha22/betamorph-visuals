"""Technique 13: Transient direction chromatic aberration.

RGB split direction follows the stereo pan of each transient.

Run:
    python tech_13_chromatic_vector.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("chromatic_vector")
