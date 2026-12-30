"""Technique 8: Negative space seeking.

Finds the emptiest quadrant and places a glowing element there.

Run:
    python tech_08_negative_space.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("negative_space")
