"""Technique 2: Pre-hit anticipation.

Starts a small zoom-in 5 frames before each downbeat, completing on the hit.

Run:
    python tech_02_anticipation_zoom.py --audio song.mp3 --art ./art --out out.mp4
"""

from effects_engine import run

if __name__ == "__main__":
    run("anticipation_zoom")
